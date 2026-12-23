"""Run the frozen retrieval comparison against the controlled snapshots."""

import argparse
import json
import statistics
import time
from pathlib import Path

from codeatlas.index import REPOSITORIES, snapshot
from codeatlas.retrieval import cite, search, vectors


def rank(items, path, symbol=None):
    return next(
        (
            i
            for i, item in enumerate(items, 1)
            if item.path == path and (symbol is None or item.symbol == symbol)
        ),
        0,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lexical-only", action="store_true")
    arguments = parser.parse_args()
    cases = json.loads(Path(__file__).with_name("retrieval_cases.json").read_text())
    indexes = {}
    setup = {}
    for repo in REPOSITORIES:
        start = time.perf_counter()
        index = indexes[repo] = snapshot(repo)
        setup[repo] = {
            "revision": index.revision,
            "index_ms": round((time.perf_counter() - start) * 1000, 3),
        }
    methods = ["lexical"] if arguments.lexical_only else ["lexical", "semantic", "hybrid"]
    details = {}
    for method in methods:
        if method == "semantic":
            for repo, index in indexes.items():
                start = time.perf_counter()
                vectors(index.chunks)
                setup[repo]["embed_documents_ms"] = round((time.perf_counter() - start) * 1000, 3)
        rows = []
        for repo, query, path, symbol in cases:
            index = indexes[repo]
            source = next(item for item in index.files if item.path == path)
            if symbol and not any(item.name == symbol for item in source.symbols):
                raise ValueError(f"Invalid reference symbol: {path}::{symbol}")
            start = time.perf_counter()
            results = search(index, query, method, 5)
            elapsed = (time.perf_counter() - start) * 1000
            files = {item.path: item.text.splitlines() for item in index.files}
            rows.append(
                {
                    "repository": repo,
                    "query": query,
                    "expected_file": path,
                    "expected_symbol": symbol,
                    "file_rank": rank(results, path),
                    "symbol_rank": rank(results, path, symbol) if symbol else None,
                    "latency_ms": round(elapsed, 3),
                    "citations": [cite(index, item) for item in results],
                    "valid_citations": sum(
                        "\n".join(files[item.path][item.start - 1 : item.end]) == item.text
                        for item in results
                    ),
                }
            )
        symbol_rows = [row for row in rows if row["symbol_rank"] is not None]
        details[method] = {
            "cases": len(rows),
            "file_recall_at_5": sum(bool(row["file_rank"]) for row in rows) / len(rows),
            "file_mrr_at_5": sum(1 / row["file_rank"] for row in rows if row["file_rank"])
            / len(rows),
            "symbol_cases": len(symbol_rows),
            "symbol_recall_at_5": sum(bool(row["symbol_rank"]) for row in symbol_rows)
            / len(symbol_rows),
            "citation_validity": [
                sum(row["valid_citations"] for row in rows),
                sum(len(row["citations"]) for row in rows),
            ],
            "median_query_ms": statistics.median(row["latency_ms"] for row in rows),
            "queries": rows,
        }
    print(json.dumps({"repositories": setup, "methods": details}, indent=2))


if __name__ == "__main__":
    main()
