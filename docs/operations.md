# CodeAtlas operations and evidence

## Local startup

Use Python 3.12.14, Node 24, uv and npm. Build the frontend and launch the API from the repository root.

```powershell
uv sync --locked
npm.cmd --prefix web ci
npm.cmd --prefix web run build
uv run --locked uvicorn codeatlas.api:app --host 127.0.0.1 --port 8000
```

Open [CodeAtlas](http://127.0.0.1:8000) or the [API reference](http://127.0.0.1:8000/docs). Ollama must be available at 127.0.0.1:11434 with `qwen2.5-coder:3b` and `nomic-embed-text` for the default grounded workflow. `qwen3:4b` is also supported. For code execution, prepare `python:3.12-slim` and `node:24-alpine` with Docker. The runner uses its existing images without fetching during a verification run.

Set `CODEATLAS_STATE` to a workspace-local SQLite file to share plans, revisions, templates, migrations, and experiment records across invocations. The default is `.codeatlas/workbench.sqlite3` relative to the launch directory. Exports are new directories beside this database. Keep the service bound to loopback.

## Review and isolation

A plan pins citations and the base snapshot. The candidate generator receives the selected files as bounded data and returns whole-line edits. The service checks exact old text, file scope, duplicate paths, syntax, and diff size. Candidate content is immutable through the API. The reviewer decision stores its digest and only an independently verified candidate can be approved. Export revalidates the base and digest. Revisions retain their parents, so a previous decision cannot be carried to different content.

```mermaid
flowchart LR
  Source["Controlled source snapshot"] --> Plan["Grounded plan"]
  Plan --> Candidate["Scoped model-generated candidate"]
  Candidate --> Validate["Exact match, syntax and scope checks"]
  Validate --> Runner["Baseline and candidate · restricted Docker"]
  Runner --> Decision["Human decision · exact digest"]
  Decision --> Export["New disposable workspace"]
```

The runner uses no network, a read-only root filesystem and fixture inputs, non-root execution, dropped capabilities, process and memory limits, bounded output and a deadline. A missing runner blocks approval. Tests and entry points are fixed by repository ID. Ruff checks and a small Python AST rule set surface specific review findings. They provide bounded coverage. Candidate code can deliberately interfere with language runtime assertions; this workflow trusts the reviewer to inspect the patch, and tests do not authenticate its intent. Run only controlled fixtures. Docker's host daemon and runtime remain in the trust boundary. [Docker run reference](https://docs.docker.com/reference/cli/docker/container/run/)

### Threat boundaries

| Concern | Control and residual risk |
| --- | --- |
| Repository ingestion | Registered fixtures only. Caps, symlink and sensitive-name screening. No user-provided repository path. Sensitive literals may still exist in an allowed source file. |
| Source prompt injection | Source enters model prompts as untrusted evidence. The provider has no tools. Output shapes and citation IDs are independently validated. A valid citation can still support a weak answer. |
| Unsafe candidates | Checked file scope and exact line edits. Source stays unchanged. Docker-only execution runs fixed commands against copied input. Runtime and static analysis coverage are limited. |
| Review and evidence | Digests and snapshot checks bind review and export. The SQLite database is local and writeable by its operator. It provides provenance without tamper resistance against that operator. |
| API and MCP | Local HTTP with host and origin checks. MCP exposes read-only workflows to the launching user. Multi-user deployments require authentication, authorization, rate limiting, and a separate isolated execution service. |
| SQLite migrations | The service constructs SQL from an operation enum, validated identifiers, and bound values. Disposable in-memory snapshots verify rows, integrity, foreign keys, and rollback before decision. Intent remains a reviewer check. |

## Verification commands

On Windows, Docker staging uses UUID-named directories created with ordinary
`Path.mkdir()` under the configured workspace. These directories inherit the
workspace ACL. Python 3.12's `TemporaryDirectory` can apply a restricted ACL
that causes Docker Desktop to reject a bind mount with exit code 125. On Unix,
staging directories use mode 0700. The shared helper rejects redirected parent
paths and removes its own staging tree on exit, including when a run fails.
Container restrictions and existing human-study workspaces are unaffected.

```powershell
uv run --locked ruff check codeatlas evaluation tests verification fixtures/parcel-ledger
uv run --locked pytest
uv run --locked python -m evaluation.check_runner
uv run --locked python -m evaluation.check_mcp
npm.cmd --prefix web run lint
npm.cmd --prefix web run build
npm.cmd --prefix web run test:browser
```

To repeat the live recording, use the existing real pilot evidence in the shared database, verify a migration candidate, install Playwright's FFmpeg helper if needed, and set `CODEATLAS_RECORD=1` before running the browser suite. The recording is an actual browser session, with evidence taken from the live app.

## Experiment methodology

- Retrieval references were frozen before ranking. [Questions](../evaluation/retrieval_cases.json) · [Results](../evaluation/retrieval_results.json)
- The two-model answer pilot used the same question. Qwen2.5-Coder returned a correct answer in 4.61 seconds. Qwen3 returned a placeholder claim in 15.11 seconds with valid citation IDs. The model selection is provisional. [Raw paired output](../evaluation/answer_model_pilot.json)
- Six automated change trials share two source snapshots and one local model. Direct generation sees the objective and eligible path. Grounded generation receives indexed source and related evidence. The third condition may make one repair attempt using validation or runner feedback. All applicable candidates are scored by the same independent fixtures. [Task definitions](../evaluation/change_tasks.json) · [Run records](../evaluation/change_results.json)
- Direct generation passed 0/2. Grounded generation and grounded generation with verification each passed 1/2. They both fixed the relay retry boundary. Parcel candidates did not satisfy exact whole-line patch validation. The sample provides a smoke comparison on two fixtures and does not establish developer productivity gains.
- Genuine prompt executions returned structured test suggestions and documentation outlines. These are draft artifacts pending developer review and executable test or documentation changes through the patch stage. The migration model added the requested column but chose a backfill containing the string `NULL`; verification confirmed its database mechanics, and the proposal did not match nullable-column-only intent. Manual typed migration inputs passed the corresponding workflow. [Automation records](../evaluation/automation_results.json)
- Human study instrumentation records condition, participant alias, task, wall time, review duration, revision count, outcome and optional verified candidate. No human study has been run. A paired comparison should counterbalance task order and report participant and task counts.

## Claude Desktop and MCP

The seven-tool server uses stdio and the same fixture and evidence boundaries as the API. The [protocol smoke client](../evaluation/check_mcp.py) verifies discovery, exact source retrieval, and denial of an out-of-scope path. Claude Desktop itself has not been exercised.

Add a separate `codeatlas` entry to your existing Claude Desktop configuration. Preserve the other MCP entries. Use an absolute uv command or the project's Python executable, and set the SQLite state path to the same location used by the API.

```json
{
  "mcpServers": {
    "codeatlas": {
      "command": "uv",
      "args": ["--directory", "<absolute-codeatlas-path>", "run", "--locked", "python", "-m", "codeatlas.mcp_server"],
      "env": {"CODEATLAS_STATE": "<absolute-codeatlas-path>/.codeatlas/workbench.sqlite3"}
    }
  }
}
```

Example investigation: “Use CodeAtlas to locate `quote_parcel`, show file and line evidence, and find which module calls the pricing policy.” No workstation path or Claude configuration is stored in the public-ready files.
