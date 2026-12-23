# CodeAtlas final acceptance

| YUNIQ capability | Status | Evidence |
| --- | --- | --- |
| Repository-aware AI pairing and architectural reasoning | Verified on two controlled fixtures | [Index](../codeatlas/index.py), [LangChain retrieval](../codeatlas/retrieval.py), [recorded grounded answer](screenshots/grounded-answer.png) |
| Reviewable AI changes, logical defects, independent verification | Verified on controlled workflows | [Change service](../codeatlas/changes.py), [runner](../codeatlas/verify.py), [review](screenshots/patch-review.png), [automated trial results](../evaluation/change_results.json) |
| Security and technical debt checks | Partial | [Deterministic AST and Ruff checks](../codeatlas/changes.py) and [source-level test](../tests/test_final_acceptance.py). Limited patterns and branch count. Semgrep was not integrated. |
| Versioned engineering prompts | Verified locally | [Versioned records](../codeatlas/workflows.py), [genuine prompt runs](../evaluation/automation_results.json) |
| AI-generated unit tests | Failed behavioral acceptance | [Initial results](../evaluation/final_artifacts_followup.json), [bounded repair](../evaluation/final_repair.json). First candidate repeated imports. Repaired candidate ran in Docker but passed the flawed baseline and failed the corrected reference. |
| AI-generated documentation | Partial | [Repaired patch](../evaluation/final_repair.json) passed structural checks and accurately describes the current inclusive retry condition. Exact revision awaits human approval. |
| AI-generated SQLite migration | Verified mechanically, human review pending | [Original unintended backfill](../evaluation/automation_results.json), [final actual model SQL](../evaluation/final_artifacts_followup.json). Independent intent checks permitted one nullable TEXT addition. Two rows survived, integrity passed and rollback was verified. |
| Developer velocity benchmark | Automated verified, human pending | [Frozen tasks](../evaluation/change_tasks.json), [trial results](../evaluation/change_results.json), [participant instructions](participation.md) |
| GitHub Copilot and Cursor | Pending usage | Candidate exercise prepared. No experience claim from installation or access checks. |
| Claude Desktop and MCP | Stdio verified, desktop exercise pending | [Protocol check](../evaluation/check_mcp.py). Local CodeAtlas entry added alongside the existing entry. |
| Frontend acceptance | Verified for the exercised browser and axe scope | [Screenshots](screenshots), [real recording](demo/codeatlas-workbench.webm), [browser timing](demo/browser-performance.json) |

## Measurements

Lexical, semantic and hybrid each retrieved the expected file in the top five for 19/20 questions. MRR@5 was 0.80, 0.79 and 0.82, respectively. Direct generation passed 0/2 tasks. Grounded generation and grounded generation with repair each passed 1/2. Neither top-five recall nor repair success increased in this pilot. Human timing remains unmeasured.

Lighthouse 13.9.1 desktop measured performance 100, accessibility 100, LCP 571 ms and total blocking time 0 ms on one local production-build navigation. A first run flagged 22 px source-line controls. The 24 px correction passed the targeted audit and the browser suite. These measurements cover the default Explore view. [Lighthouse summary](demo/lighthouse-summary.json)

## Résumé entry

**CodeAtlas · AI Codebase Intelligence and Developer Productivity Workbench**
Python, FastAPI, React, TypeScript, LangChain, Ollama, Tree-sitter, SQLite, Docker, MCP, Playwright

- Built LangChain and Ollama codebase RAG for Python and TypeScript with AST-aware indexing, exact source citations, and static dependency exploration.
- Implemented repository-aware AI patch generation, Git applicability checks, isolated Docker verification, and digest-bound human approval on disposable workspaces.
- Built versioned prompts for test design, technical documentation, and code review, and verified model-generated additive SQLite SQL against a typed intent and rollback checks.
- Benchmarked three retrieval methods across 20 frozen questions and three change-generation workflows across two controlled tasks, preserving failed runs and denominators.
- Verified a seven-tool MCP server over stdio for repository search, symbol and dependency context, prompt retrieval, and review evidence.

See [local startup and operations](operations.md) and the [human participation checkpoint](participation.md).
