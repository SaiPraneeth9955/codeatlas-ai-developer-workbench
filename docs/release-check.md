# Local release check

## Verified locally

- Reproducible dependency lockfiles for Python 3.12 and Node 24.
- Backend integration and adversarial tests, fixture tests, and frontend type checking and linting.
- Real Docker checks on both controlled repositories. For the independently authored fixture corrections, both baselines exited 1 and both candidate runs exited 0.
- A real MCP client initialized the stdio connection, discovered seven tools, retrieved a source citation, and rejected an unknown path.
- Chrome exercised keyboard navigation, repository switching, lexical source search, citation navigation, prompt previews, SQLite verification, and experiment views. The browser suite tested Explore at 1920×1080, 1440×900, 1280×720, 1024×768 and 390×844. Axe checks covered the Explore workflow and the human study view.
- Genuine local Ollama prompts appear in the browser recording and the checked-in evaluation files. No human productivity timing data is included.
- npm audit and pip-audit reported no known vulnerabilities for the installed dependencies during the local checks. Redacted Gitleaks found no secrets in the publication candidates scanned. The final history scan is part of publication verification.
- Browser timing for the recorded navigation is a single local Chrome sample. [Timing evidence](demo/browser-performance.json)

## Scope and pending checks

- Publication target is `SaiPraneeth9955/codeatlas-ai-developer-workbench`. See the final acceptance report for current artifact status.
- The implementation supports controlled Python and TypeScript fixtures. It does not import arbitrary local repositories.
- Browser acceptance covered the functional flows above. Full screen-reader validation, exhaustive responsive permutations, Lighthouse scoring, React profiling and multi-device latency checks remain open.
- Claude Desktop application interaction remains pending. The independent stdio client verifies the protocol.
- The static scanner is deliberately narrow. Docker verification is a constrained local runner, and application security and accessibility checks do not certify broader deployment.
- Generated tests and documentation currently provide source-grounded drafts. Review and validation are required before use as production test code or documentation.
- Private interview preparation and local SQLite state are ignored by Git. A project distribution license is still to be selected before publication.

## Interview and résumé evidence

- Built an AST-aware repository workbench across Python and TypeScript, using LangChain and Ollama for source-grounded responses with revision-pinned code citations.
- Implemented scope-validated AI patch candidates, isolated Docker checks, and human review tied to exact patch digests and disposable snapshot exports.
- Built versioned engineering prompts and a disposable SQLite migration workflow with schema comparison, row preservation and rollback verification.
- Evaluated lexical, semantic and hybrid retrieval on 20 frozen questions and compared three AI change workflows on paired fixture tasks, recording failures and denominators.
