"""Bounded local-model evidence for executable tests, documentation and SQL."""

import argparse
import json
from pathlib import Path

from pydantic import Field

from codeatlas.changes import Edit, PatchOutput, Strict, infer, record_candidate
from codeatlas.index import snapshot
from codeatlas.staging import docker_staging_directory
from codeatlas.state import Store
from codeatlas.verify import container, write_snapshot
from codeatlas.workflows import Migration, migration_check, model_migration

MODEL = "qwen2.5-coder:3b"
relay = snapshot("relay-console")
store = Store()


class AppendedArtifact(Strict):
    body: str = Field(min_length=8, max_length=2300)


def append_candidate(path, instruction, check):
    source = {file.path: file.text for file in relay.files}
    body, run = infer(AppendedArtifact, instruction, source, MODEL)
    original = source[path]
    output = body.body.strip()
    last = original.splitlines(keepends=True)[-1]
    patch = record_candidate(
        store,
        relay,
        store.add(
            "plan",
            {
                "repo": relay.repo,
                "base": relay.revision,
                "task": instruction,
                "inference": run,
                "plan": {
                    "objective": "Generate evidence for " + path,
                    "steps": [instruction],
                    "checks": ["Review independently verified output"],
                    "risks": [],
                },
                "evidence": [
                    {
                        "path": "src/retry.ts",
                        "start": 1,
                        "end": 8,
                        "revision": relay.revision,
                        "symbol": "canRetry",
                    }
                ],
            },
        )["id"],
        {path},
        PatchOutput(
            summary="Model-generated addition to " + path,
            edits=[Edit(path=path, old=last, new=last + "\n" + output + "\n")],
        ),
        run,
    )
    return {"patch": patch, "model_output": body.model_dump(), "checks": check(source, patch)}


def test_candidate(source, patch):
    path = "src/retry.ts"
    original = source[path]
    reference = original.replace(
        "delivery.attempts <= maxAttempts", "delivery.attempts < maxAttempts"
    )
    assert original != reference
    with docker_staging_directory(store.path.parent) as parent:
        baseline = parent / "baseline"
        corrected = parent / "corrected"
        write_snapshot(relay, baseline, patch["files"])
        write_snapshot(relay, corrected, {**patch["files"], path: reference})
        before = container(relay, baseline, fixture_tests=True)
        after = container(relay, corrected, fixture_tests=True)
    passed = (before["status"], after["status"]) == ("failed", "passed")
    return {"status": "passed" if passed else "failed", "baseline": before, "corrected": after}


def documentation(source, patch):
    extra = patch["files"]["README.md"][len(source["README.md"]) :]
    signature = "canRetry(delivery: Delivery, maxAttempts = 3): boolean"
    facts = {
        "signature_exists": signature in source["src/retry.ts"],
        "names_symbol": "canRetry" in extra,
        "names_arguments": all(word in extra for word in ("delivery", "maxAttempts")),
        "states_return_type": "boolean" in extra.lower(),
        "names_default": "3" in extra,
    }
    return {
        "status": "structural checks passed" if all(facts.values()) else "failed",
        "facts": facts,
        "semantic_review": "pending",
    }


def run_migration():
    candidate = model_migration(
        store,
        "Add only the nullable TEXT tracking_note column. Preserve every stored row.",
        MODEL,
        Migration(operation="add_column", name="tracking_note"),
    )
    return migration_check(store, candidate["id"])


def main():
    operations = {
        "unit_test": lambda: append_candidate(
            "tests/queue.test.ts",
            "Return only an appendable Node test in body. Write a test using existing test, "
            "assert and DeliveryQueue imports. Assert enqueue returns false when a failed "
            "delivery has already attempted exactly three times. Do not repeat imports.",
            test_candidate,
        ),
        "documentation": lambda: append_candidate(
            "README.md",
            "Write one complete sentence in body, at most 35 words. Document current "
            "canRetry(delivery, maxAttempts) implementation, both argument names and types, "
            "default 3, and boolean return. Distinguish the implementation's inclusive "
            "comparison from the desired business rule.",
            documentation,
        ),
        "migration": run_migration,
    }
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        default="final_artifacts.json",
        choices=[
            "final_artifacts.json",
            "final_artifacts_followup.json",
        ],
    )
    args = parser.parse_args()
    report = {}
    for key, operation in operations.items():
        try:
            report[key] = operation()
            print(key, "recorded", flush=True)
        except (ValueError, OSError) as exc:
            report[key] = {"error": str(exc)}
            print(key, str(exc), flush=True)
        Path(__file__).with_name(args.output).write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8"
        )


if __name__ == "__main__":
    main()
