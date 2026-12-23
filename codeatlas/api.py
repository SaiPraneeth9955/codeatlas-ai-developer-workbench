"""Local HTTP entry point for repository inspection."""

import logging
from contextlib import asynccontextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.staticfiles import StaticFiles
from httpx import HTTPError
from ollama import RequestError, ResponseError
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import JSONResponse

from .index import REPOSITORIES, Snapshot, snapshot
from .retrieval import Method, Model, cite, grounded_answer, search
from .state import Store
from .workbench_api import router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.indexes = {repo: snapshot(repo) for repo in REPOSITORIES}
    app.state.store = Store()
    yield


app = FastAPI(title="CodeAtlas", version="0.2.0", lifespan=lifespan)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "[::1]", "testserver"]
)
app.include_router(router)


@app.middleware("http")
async def local_mutations(request: Request, call_next):
    if request.scope["path"].startswith("/api/"):
        request.scope["path"] = request.scope["path"][4:]
        request.scope["raw_path"] = request.scope.get("raw_path", b"")[4:]
    if request.method == "POST":
        try:
            origin = urlsplit(request.headers.get("origin", ""))
            if origin.netloc and origin.hostname not in {"localhost", "127.0.0.1", "::1"}:
                return JSONResponse({"detail": "Local origins only"}, status_code=403)
        except ValueError:
            return JSONResponse({"detail": "Invalid origin"}, status_code=403)
        if request.headers.get("origin") == "null":
            return JSONResponse({"detail": "Local origins only"}, status_code=403)
        content_type = request.headers.get("content-type", "").split(";", 1)[0].strip()
        if content_type != "application/json":
            return JSONResponse({"detail": "JSON requests only"}, status_code=415)
        data = await request.body()
        if len(data) > 32_768:
            return JSONResponse({"detail": "Request body is too large"}, status_code=413)
    return await call_next(request)


class Question(BaseModel):
    text: str = Field(min_length=1, max_length=1200)
    model: Model = "qwen2.5-coder:3b"
    method: Method = "hybrid"


def index_for(request: Request, repo: str) -> Snapshot:
    index = request.app.state.indexes.get(repo)
    if index is None:
        raise HTTPException(404, "Unknown repository")
    return index


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "scope": "codeatlas-local"}


@app.get("/repositories")
def repositories(request: Request) -> list[dict]:
    return [
        {
            "id": index.repo,
            "revision": index.revision,
            "files": len(index.files),
            "symbols": sum(len(file.symbols) for file in index.files),
        }
        for index in request.app.state.indexes.values()
    ]


@app.post("/repositories/{repo}/refresh")
def refresh(request: Request, repo: str, _payload: dict) -> dict:
    previous = index_for(request, repo)
    try:
        current = snapshot(repo)
    except (ValueError, OSError) as exc:
        raise HTTPException(422, "Could not refresh the controlled snapshot") from exc
    request.app.state.indexes[repo] = current
    return {
        "id": repo,
        "revision": current.revision,
        "changed": current.revision != previous.revision,
    }


@app.get("/repositories/{repo}")
def repository(request: Request, repo: str) -> dict:
    index = index_for(request, repo)
    return {
        "id": index.repo,
        "revision": index.revision,
        "files": [
            {key: value for key, value in asdict(file).items() if key != "text"}
            for file in index.files
        ],
        "relationships": [asdict(edge) for edge in index.edges],
    }


@app.get("/repositories/{repo}/source")
def source(request: Request, repo: str, path: Annotated[str, Query(max_length=260)]) -> dict:
    index = index_for(request, repo)
    file = next((file for file in index.files if file.path == path), None)
    if file is None:
        raise HTTPException(404, "Path is outside the indexed snapshot")
    return {**asdict(file), "repository": repo, "revision": index.revision}


@app.get("/repositories/{repo}/search")
def repository_search(
    request: Request,
    repo: str,
    q: Annotated[str, Query(min_length=1, max_length=1200)],
    method: Method = "lexical",
    limit: Annotated[int, Query(ge=1, le=20)] = 8,
) -> list[dict]:
    index = index_for(request, repo)
    try:
        matches = search(index, q, method, limit)
    except (ConnectionError, HTTPError, RequestError, ResponseError) as exc:
        logger.warning("Retrieval failed for %s (%s)", repo, type(exc).__name__)
        raise HTTPException(503, "Search provider unavailable or returned invalid data") from None
    return [{**cite(index, chunk), "text": chunk.text} for chunk in matches]


@app.post("/repositories/{repo}/answer")
def repository_answer(request: Request, repo: str, question: Question) -> dict:
    index = index_for(request, repo)
    try:
        return grounded_answer(index, question.text, question.model, question.method)
    except ValueError:
        raise HTTPException(422, "Answer failed evidence or schema validation") from None
    except (ConnectionError, HTTPError, RequestError, ResponseError) as exc:
        logger.warning("Answer provider failed for %s (%s)", repo, type(exc).__name__)
        raise HTTPException(503, "Local model or embedding provider unavailable") from None


dist = Path(__file__).resolve().parents[1] / "web" / "dist"
if dist.is_dir():
    app.mount("/", StaticFiles(directory=dist, html=True), name="workbench")
