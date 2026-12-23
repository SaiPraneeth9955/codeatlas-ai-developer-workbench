"""Check real runner isolation and baseline comparison with known edits."""

import tempfile
from pathlib import Path

from codeatlas.changes import Edit, PatchOutput, record_candidate
from codeatlas.index import snapshot
from codeatlas.state import Store
from codeatlas.verify import inspect_candidate

CASES = [
    (
        "parcel-ledger",
        "app/rules.py",
        "    billable_kg = weight_grams // 1000\n",
        "    billable_kg = (weight_grams + 999) // 1000\n",
    ),
    (
        "relay-console",
        "src/retry.ts",
        '  return delivery.status === "failed" && delivery.attempts <= maxAttempts;\n',
        '  return delivery.status === "failed" && delivery.attempts < maxAttempts;\n',
    ),
]

Path(".codeatlas").mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(prefix="runner-check-", dir=Path(".codeatlas").resolve()) as root:
    store = Store(Path(root) / "test.sqlite3")
    for repo, path, old, new in CASES:
        index = snapshot(repo)
        proposal = PatchOutput(
            summary="Deterministic runner check", edits=[Edit(path=path, old=old, new=new)]
        )
        candidate = record_candidate(store, index, "runner-test", {path}, proposal, {})
        result = inspect_candidate(store, index, candidate["id"])["verification"]
        assert result["baseline"]["status"] == "failed", result["baseline"]
        assert result["status"] == "passed", result
        print(
            repo,
            "baseline exit:",
            result["baseline"]["exit_code"],
            "candidate exit:",
            result["candidate"]["exit_code"],
        )
