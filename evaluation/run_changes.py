"""Run or resume a small controlled model workflow comparison."""

import argparse
import json
import time
from pathlib import Path

from httpx import HTTPError
from ollama import RequestError, ResponseError

from codeatlas.changes import PatchOutput, infer, record_candidate
from codeatlas.index import snapshot
from codeatlas.retrieval import context_for
from codeatlas.state import Store
from codeatlas.verify import inspect_candidate

CONDITIONS = ("direct", "grounded", "grounded_verified")
PROTOCOL = "fixture-change-pilot-1"
MODEL = "qwen2.5-coder:3b"
CASES = Path(__file__).with_name("change_tasks.json")
EXPECTED_ERRORS = (ValueError, OSError, HTTPError, RequestError, ResponseError)


def trial(store, task, condition):
    index = snapshot(task["repo"])
    started = time.perf_counter()
    path, goal = task["path"], task["objective"]
    evidence = context_for(index, goal, "hybrid") if condition != "direct" else {}
    source = next(file.text for file in index.files if file.path == path)
    metadata = {"model": MODEL, "prompt_version": PROTOCOL}
    plan = store.add(
        "plan",
        {
            "repo": index.repo,
            "base": index.revision,
            "task": goal,
            "inference": metadata,
            "plan": {
                "objective": goal,
                "steps": ["Modify " + path],
                "checks": ["Run independent fixture checks"],
                "risks": ["Preserve validation and existing behavior"],
            },
            "evidence": [],
        },
    )
    entry = {
        "protocol": PROTOCOL,
        "task": task["id"],
        "repo": index.repo,
        "base": index.revision,
        "condition": condition,
        "status": "invalid",
        "patch": None,
        "attempts": 0,
        "runs": [],
    }
    feedback = ""
    for attempt in range(2 if condition == "grounded_verified" else 1):
        entry["attempts"] = attempt + 1
        run: dict = {}
        try:
            inputs = {"task": goal, "target_path": path, "allowed_files": [path]}
            if condition != "direct":
                inputs.update(
                    source=source, related_evidence=evidence["context"], prior_feedback=feedback
                )
            result, run = infer(
                PatchOutput,
                "Implement the task as one exact full-line replacement per file. "
                "Both old and nonempty new text must end with a newline. Return only the structured patch.",
                inputs,
                MODEL,
            )
            candidate = record_candidate(
                store, index, plan["id"], {path}, result, run, entry["patch"]
            )
            entry["patch"] = candidate["id"]
            checked = inspect_candidate(store, index, candidate["id"])
            verification = checked["verification"]
            feedback = verification["candidate"]["log"][-2500:]
            entry["status"] = verification["status"]
            entry["detail"] = "Applicable patch · baseline " + verification["baseline"]["status"]
            run["finding_count"] = len(verification["findings"])
            run["candidate_exit"] = verification["candidate"]["exit_code"]
            if entry["status"] != "failed":
                entry["runs"].append(run)
                break
        except EXPECTED_ERRORS as error:
            feedback = str(error)[:400]
            entry["detail"] = feedback
            entry["status"] = "invalid"
            run["error"] = type(error).__name__
        entry["runs"].append(run)
    entry["duration_ms"] = round((time.perf_counter() - started) * 1000)
    return store.add("trial", entry)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=2, choices=[1, 2])
    args = parser.parse_args()
    store = Store()
    tasks = json.loads(CASES.read_text(encoding="utf-8"))
    existing = {
        (run["task"], run["condition"], run["base"])
        for run in store.list("trial", 200)
        if run.get("protocol") == PROTOCOL
    }
    for task in tasks[: args.limit]:
        revision = snapshot(task["repo"]).revision
        for condition in CONDITIONS:
            if (task["id"], condition, revision) in existing:
                continue
            row = trial(store, task, condition)
            print(row["task"], row["condition"], row["status"], row["duration_ms"], flush=True)
    results = [run for run in store.list("trial", 200) if run.get("protocol") == PROTOCOL]
    Path(__file__).with_name("change_results.json").write_text(
        json.dumps({"protocol": PROTOCOL, "model": MODEL, "trials": results}, indent=2) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
