"""Snapshot-only verification with a restricted local container runner."""

import json
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from uuid import uuid4

from .changes import allowed, fingerprint, static_findings
from .index import Snapshot
from .state import Store, utc_now

IMAGE = {"parcel-ledger": "python:3.12-slim", "relay-console": "node:24-alpine"}
COMMAND = {
    "parcel-ledger": ["python", "-I", "/checks/check_parcel.py"],
    "relay-console": ["node", "--test", "/checks/check_relay.mjs"],
}
CHECKS = Path(__file__).resolve().parents[1] / "verification"
OUTPUT_LIMIT = 32768


def validate_record(index: Snapshot, record: dict) -> None:
    if (
        index.repo != record["repo"]
        or index.revision != record["base"]
        or record["digest"] != fingerprint(index.revision, record["files"])
        or any(not allowed(index, path) for path in record["files"])
    ):
        raise ValueError("Candidate content or base snapshot changed")


def bounded_command(command: list[str], timeout: int) -> dict:
    log = bytearray()
    over_limit = threading.Event()
    try:
        with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as proc:
            assert proc.stdout is not None

            def drain():
                with proc.stdout:
                    while out := proc.stdout.read1(4096):
                        remaining = OUTPUT_LIMIT - len(log)
                        log.extend(out[:remaining])
                        if len(out) > remaining:
                            over_limit.set()
                            proc.kill()
                            return

            thread = threading.Thread(target=drain, daemon=True)
            thread.start()
            timed_out = False
            try:
                code = proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
                proc.kill()
                code = proc.wait(timeout=5)
            thread.join(timeout=3)
            return {
                "exit_code": code,
                "log": log.decode("utf-8", errors="replace"),
                "timed_out": timed_out,
                "output_limit": over_limit.is_set(),
            }
    except OSError as error:
        return {"exit_code": None, "log": str(error), "timed_out": False, "output_limit": False}


def write_snapshot(index: Snapshot, directory: Path, edits: dict) -> None:
    for file in index.files:
        target = directory / file.path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(edits.get(file.path, file.text), encoding="utf-8", newline="\n")


def container(index: Snapshot, directory: Path, *, fixture_tests: bool = False) -> dict:
    target = COMMAND[index.repo]
    if fixture_tests:
        if index.repo != "relay-console":
            raise ValueError("Fixture-test runner is available for Relay Console only")
        target = ["node", "--test", "/source/tests/queue.test.ts"]
    docker = shutil.which("docker")
    if not docker:
        return {"status": "unavailable", "exit_code": None, "log": "Docker CLI unavailable."}
    # Docker's mount grammar treats commas as separators even when the shell did not.
    if any("," in str(path) for path in (directory, CHECKS)):
        raise ValueError("Verification requires workspace paths without commas")
    name = f"codeatlas-check-{uuid4().hex}"
    command = [
        docker,
        "run",
        "--rm",
        "--name",
        name,
        "--pull=never",
        "--network=none",
        "--read-only",
        "--user",
        "65534:65534",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--memory=256m",
        "--cpus=1",
        "--pids-limit=40",
        "--log-driver=local",
        "--log-opt=max-size=1m",
        "--tmpfs",
        "/tmp:rw,noexec,nosuid,nodev,size=16m",
        "--workdir",
        "/source",
        "--mount",
        f"type=bind,source={directory},target=/source,readonly",
        "--mount",
        f"type=bind,source={CHECKS},target=/checks,readonly",
        "--entrypoint",
        target[0],
        IMAGE[index.repo],
        *target[1:],
    ]
    result = bounded_command(command, 40)
    if result["timed_out"] or result["output_limit"]:
        bounded_command([docker, "container", "rm", "--force", name], 8)
    exit_code = result["exit_code"]
    if exit_code is None or exit_code in {125, 126, 127}:
        status = "unavailable"
    else:
        status = "passed" if exit_code == 0 and not result["timed_out"] else "failed"
    return {
        **result,
        "status": status,
        "image": IMAGE[index.repo],
        "command": target,
        "network": "none",
    }


def lint_python(files: dict) -> tuple[list[dict], str]:
    binary = Path(sys.executable).with_name("ruff.exe" if sys.platform == "win32" else "ruff")
    ruff = shutil.which("ruff") or (str(binary) if binary.is_file() else None)
    if not ruff:
        return [], "unavailable"
    findings = []
    for path, text in files.items():
        if not path.endswith(".py"):
            continue
        try:
            output = subprocess.run(
                [
                    ruff,
                    "check",
                    "--isolated",
                    "--no-cache",
                    "--select",
                    "E9,F63,F7,F82,F401",
                    "--output-format",
                    "json",
                    "--stdin-filename",
                    path,
                    "-",
                ],
                input=text,
                encoding="utf-8",
                capture_output=True,
                timeout=5,
                check=False,
            )
            if output.returncode not in {0, 1}:
                return findings, "unavailable"
            findings.extend(
                {
                    "path": path,
                    "line": item["location"]["row"],
                    "level": "warning",
                    "rule": item["code"],
                    "message": item["message"],
                }
                for item in json.loads(output.stdout)
            )
        except (OSError, ValueError, subprocess.TimeoutExpired):
            return findings, "unavailable"
    return findings, "completed"


def inspect_candidate(store: Store, index: Snapshot, identity: str) -> dict:
    record = store.find("patch", identity)
    validate_record(index, record)
    if record["decision"]:
        raise ValueError("Verification is frozen after a review decision")
    base_files = {file.path: file.text for file in index.files if file.path in record["files"]}
    baseline_static = static_findings(base_files)
    findings = static_findings(record["files"])
    lint, lint_status = lint_python(record["files"])
    findings.extend(lint)
    root = store.path.parent.resolve()
    with tempfile.TemporaryDirectory(prefix="verify-", dir=root) as staging:
        work = Path(staging)
        reference = work / "baseline"
        candidate = work / "candidate"
        write_snapshot(index, reference, {})
        write_snapshot(index, candidate, record["files"])
        baseline = container(index, reference)
        candidate_result = (
            container(index, candidate)
            if baseline["status"] != "unavailable"
            else {
                "status": "unavailable",
                "exit_code": None,
                "log": "Baseline runner unavailable.",
            }
        )
    new_warnings = any(
        finding["level"] == "warning"
        and not any(
            all(old[k] == finding[k] for k in ("path", "rule", "message"))
            for old in baseline_static
        )
        for finding in findings
    )
    if candidate_result["status"] == "unavailable" or lint_status == "unavailable":
        status = "unavailable"
    else:
        status = (
            "passed" if candidate_result["status"] == "passed" and not new_warnings else "failed"
        )
    verification = {
        "digest": record["digest"],
        "status": status,
        "baseline": baseline,
        "candidate": candidate_result,
        "findings": findings,
        "baseline_findings": baseline_static,
        "lint": lint_status,
        "at": utc_now(),
    }

    def save(current: dict) -> dict:
        validate_record(index, current)
        if current["decision"]:
            raise ValueError("A reviewer decided while verification was running")
        return {**current, "verification": verification}

    return store.update("patch", identity, save)


def export_approved(store: Store, index: Snapshot, identity: str, digest: str) -> dict:
    record = store.find("patch", identity)
    validate_record(index, record)
    decision = record["decision"] or {}
    if decision.get("action") != "approve" or decision.get("digest") != digest:
        raise ValueError("This exact patch requires approval")
    directory = Path(tempfile.mkdtemp(prefix="approved-", dir=store.path.parent.resolve()))
    write_snapshot(index, directory, record["files"])
    return store.add("export", {"patch": identity, "digest": digest, "workspace": directory.name})
