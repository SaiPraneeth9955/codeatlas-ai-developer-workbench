"""Prepare or check the frozen disposable developer study fixtures."""

import argparse
import json
from pathlib import Path

from codeatlas.index import snapshot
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
    result = container(source, target)
    report = ROOT / (args.task + "-verification.json")
    report.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(result["log"])
    raise SystemExit(0 if result["status"] == "passed" else 1)


if __name__ == "__main__":
    main()
