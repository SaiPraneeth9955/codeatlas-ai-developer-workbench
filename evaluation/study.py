"""Prepare or check the frozen disposable developer study fixtures."""

import argparse
import json
import tempfile
from pathlib import Path

from codeatlas.index import FILE_LIMIT, snapshot
from codeatlas.state import Store
from codeatlas.verify import container, write_snapshot

ROOT = Path(".codeatlas/study").resolve()
TASKS = {"parcel-rating": "parcel-ledger", "relay-retry": "relay-console"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "check", "export"])
    parser.add_argument("task", choices=TASKS, nargs="?")
    args = parser.parse_args()
    if args.action == "export":
        ROOT.mkdir(exist_ok=True, parents=True)
        target = ROOT / "human-sessions.json"
        target.write_text(json.dumps(Store().list("study"), indent=2), encoding="utf-8")
        print(target.name)
        return
    if args.task is None:
        parser.error("Select a task")
    repo = TASKS[args.task]
    source = snapshot(repo)
    target = ROOT / args.task
    if args.action == "prepare":
        target.mkdir(parents=True, exist_ok=False)
        write_snapshot(source, target, {})
        print(args.task, source.revision)
        return
    if not target.is_dir():
        parser.error("Prepare that task first")
    path = "app/rules.py" if repo == "parcel-ledger" else "src/retry.ts"
    candidate = target / path
    workspace_nodes = (target, candidate.parent, candidate)
    if any(node.is_symlink() or node.is_junction() for node in workspace_nodes):
        parser.error("Study checkout must contain plain local workspace files")
    if not candidate.is_file() or candidate.stat().st_size > FILE_LIMIT:
        parser.error("The expected editable source file is missing or too large")
    with tempfile.TemporaryDirectory(prefix="study-check-", dir=ROOT) as working:
        stage = Path(working)
        write_snapshot(source, stage, {path: candidate.read_text(encoding="utf-8")})
        result = container(source, stage)
    report = ROOT / (args.task + "-verification.json")
    report.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(result["log"])
    raise SystemExit(0 if result["status"] == "passed" else 1)


if __name__ == "__main__":
    main()
