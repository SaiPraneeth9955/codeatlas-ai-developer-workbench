"""Bounded repair of the test and documentation artifact formats."""

import json
from pathlib import Path

from codeatlas.changes import infer
from evaluation.final_artifacts import (
    MODEL,
    AppendedArtifact,
    append_candidate,
    documentation,
    relay,
    test_candidate,
)


def main():
    source = {file.path: file.text for file in relay.files}
    artifact, provenance = infer(
        AppendedArtifact,
        "Generate only the code inside a Node test body. Do not include imports or a test "
        "wrapper. Existing names: assert, DeliveryQueue. Instantiate the queue and assert "
        "that enqueue rejects a failed delivery with exactly three attempts.",
        {"test_file": source["tests/queue.test.ts"], "policy": source["src/retry.ts"]},
        MODEL,
    )
    results = {"test_body": artifact.model_dump(), "test_body_inference": provenance}
    # The wrapper is authored here. Only the assertion body is model-authored.
    if any(line.lstrip().startswith("import ") for line in artifact.body.splitlines()):
        results["unit_test"] = {"error": "Model repeated imports inside the generated test body"}
    else:
        import evaluation.final_artifacts as runner

        original_infer = runner.infer
        try:
            runner.infer = lambda *_args: (
                AppendedArtifact(
                    body='test("rejects an exhausted delivery", () => {\n'
                    + artifact.body.strip()
                    + "\n});"
                ),
                provenance,
            )
            results["unit_test"] = append_candidate(
                "tests/queue.test.ts",
                "Test that three attempts exhaust the retry limit.",
                test_candidate,
            )
        finally:
            runner.infer = original_infer
    results["documentation"] = append_candidate(
        "README.md",
        "Write exactly one sentence of at most 32 words. Begin with "
        "canRetry(delivery: Delivery, maxAttempts: number = 3): boolean in backticks. "
        "State the implemented failed-status requirement and inclusive comparison.",
        documentation,
    )
    Path(__file__).with_name("final_repair.json").write_text(
        json.dumps(results, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
