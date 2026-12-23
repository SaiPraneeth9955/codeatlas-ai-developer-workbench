"""Run local model smoke checks for planning, engineering prompts and migrations."""

import json
from pathlib import Path

from httpx import HTTPError
from ollama import RequestError, ResponseError

from codeatlas.changes import plan
from codeatlas.index import snapshot
from codeatlas.state import Store
from codeatlas.workflows import Migration, migration_check, model_migration, run_prompt

store = Store()
index = snapshot("parcel-ledger")
results = {}
operations = {
    "plan": lambda: plan(
        store,
        snapshot("relay-console"),
        "Prevent failed deliveries from retrying when attempts equal maxAttempts.",
        "qwen2.5-coder:3b",
    ),
    "regression_tests": lambda: run_prompt(store, index, "builtin-0", {"symbol": "quote_parcel"}),
    "documentation": lambda: run_prompt(store, index, "builtin-1", {"symbol": "quote_parcel"}),
    "migration": lambda: migration_check(
        store,
        model_migration(
            store,
            "Add a nullable TEXT column named tracking_note to parcels.",
            "qwen2.5-coder:3b",
            Migration(operation="add_column", name="tracking_note"),
        )["id"],
    ),
}
for name, operation in operations.items():
    try:
        result = operation()
        results[name] = result
        print(name, "completed", flush=True)
    except (ConnectionError, HTTPError, RequestError, ResponseError, ValueError) as error:
        results[name] = {"error": type(error).__name__, "detail": str(error)}
        print(name, str(error), flush=True)

Path(__file__).with_name("automation_results.json").write_text(
    json.dumps(results, indent=2) + "\n", encoding="utf-8"
)
