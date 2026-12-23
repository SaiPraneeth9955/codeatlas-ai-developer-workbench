# CodeAtlas

CodeAtlas is a local repository intelligence and change review workbench. Explore source and static dependencies, ask repository questions with line citations, generate a candidate change, compare baseline and candidate behavior in Docker, and review the exact revision before exporting it.

![CodeAtlas with a genuine source-grounded answer](docs/screenshots/grounded-answer.png)

## Run locally

```powershell
uv sync --locked
npm.cmd --prefix web ci
npm.cmd --prefix web run build
uv run --locked uvicorn codeatlas.api:app --host 127.0.0.1 --port 8000
```

Open [the workbench](http://127.0.0.1:8000). Lexical search works directly from the source index. For model features, start Ollama locally with `qwen2.5-coder:3b` and `nomic-embed-text`. For restricted behavioral verification, start Docker and prepare the images in the [operations guide](docs/operations.md).

## Workspaces

| Workspace | What it supports |
| --- | --- |
| Explore | Python AST and TypeScript Tree-sitter, search, source citations, static imports and source navigation |
| Changes | Grounded plans, scoped line-level candidates, deterministic patch validation, restricted baseline and candidate checks, and digest-bound approval |
| Prompts | Versioned engineering templates, input variables, output schema, provenance, and execution history |
| Migrations | Typed SQLite operations, schema comparison, row and integrity assertions, transaction rollback and approval |
| Velocity | Task-level automated results and separate manual-versus-assisted human session instrumentation |

The fixtures are **Parcel Ledger**, a FastAPI tariff and manifest service, and **Relay Console**, a TypeScript delivery retry service. Revisions derive from the indexed source content. The local stdio MCP server offers seven read-only tools for fixture inspection and recorded evidence. [Architecture, boundaries and Claude Desktop setup](docs/operations.md)

## Evidence

- [Patch review](docs/screenshots/patch-review.png) · [Independent verification](docs/screenshots/verification.png) · [Migration Studio](docs/screenshots/migrations.png) · [Velocity Lab](docs/screenshots/velocity.png) · [Mobile Explore](docs/screenshots/explore-mobile.png)
- [Real browser demo](docs/demo/codeatlas-workbench.webm) · [Refined design review](docs/design-review.md)
- The frozen retrieval pilot found the reference file in the top five for **19/20** questions under all three methods. File MRR@5 was **0.80 lexical**, **0.79 semantic**, and **0.82 hybrid**. [Retrieval evidence](evaluation/retrieval_results.json)
- The automated patch pilot passed **0/2 direct**, **1/2 grounded**, and **1/2 grounded with verification and repair**. Both passes corrected Relay Console's retry boundary. Human productivity results are pending. [Automated patch results](evaluation/change_results.json)
- The migration verifier passed row preservation, integrity and rollback for the typed nullable-column workflow. The genuine model proposal chose an extra backfill, so it did not satisfy the original migration intent. [Local automation evidence](evaluation/automation_results.json)

These are controlled local pilot results. The fixtures are the supported execution targets. The API is designed for one trusted local operator. Reviewers should check model intent and the actual diff even when source citations and automatic checks pass.

[Final acceptance matrix and résumé evidence](docs/final-acceptance.md) · [Participant checkpoint](docs/participation.md)
