"""Compare two installed models on the same grounded repository question."""

import json
from pathlib import Path

from codeatlas.index import snapshot
from codeatlas.retrieval import grounded_answer

QUESTION = "What does quote_parcel do for unsupported destinations?"
MODELS = ("qwen2.5-coder:3b", "qwen3:4b")


def main():
    index = snapshot("parcel-ledger")
    results = []
    for model in MODELS:
        try:
            results.append(grounded_answer(index, QUESTION, model, "hybrid"))
        except (RuntimeError, ValueError, OSError) as error:
            results.append({"model": model, "error": type(error).__name__, "detail": str(error)})
    report = {"question": QUESTION, "answer_runs": results}
    output = Path(__file__).with_name("answer_model_pilot.json")
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print([(row["model"], row.get("duration_ms"), row.get("error")) for row in results])


if __name__ == "__main__":
    main()
