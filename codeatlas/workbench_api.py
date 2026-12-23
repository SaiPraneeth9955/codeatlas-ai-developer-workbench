"""HTTP entry points for local workbench mutations and evidence."""

import sqlite3
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from httpx import HTTPError
from ollama import RequestError, ResponseError
from pydantic import Field

from .changes import Strict, decision, plan, proposed_patch
from .index import snapshot
from .retrieval import Method, Model
from .state import Store, utc_now
from .verify import export_approved, inspect_candidate
from .workflows import (
    STUDY_TASKS,
    Migration,
    create_migration,
    demo_database,
    migration_check,
    migration_decision,
    model_migration,
    prompt_list,
    run_prompt,
    save_prompt,
    schema,
)

router = APIRouter(prefix="/workbench")


class Task(Strict):
    repo: str
    text: str = Field(min_length=3, max_length=1000)
    model: Model = "qwen2.5-coder:3b"
    method: Method = "hybrid"


class Generate(Strict):
    paths: list[str] = Field(min_length=1, max_length=4)
    previous: str | None = Field(default=None, max_length=40)
    feedback: str = Field(default="", max_length=600)


class Review(Strict):
    digest: str = Field(pattern=r"^[a-f0-9]{64}$")
    action: Literal["approve", "reject", "revise"]
    note: str = Field(default="", max_length=600)


class ExactCandidate(Strict):
    digest: str = Field(pattern=r"^[a-f0-9]{64}$")


class PromptWrite(Strict):
    name: str = Field(min_length=2, max_length=80)
    category: str = Field(min_length=2, max_length=55)
    template: str = Field(min_length=8, max_length=2500)
    model: Model = "qwen2.5-coder:3b"
    parent: str | None = Field(default=None, max_length=40)


class PromptRun(Strict):
    repo: str
    variables: dict[str, str]


class MigrationTask(Strict):
    intent: Migration
    task: str = Field(min_length=4, max_length=500)
    model: Model = "qwen2.5-coder:3b"


class MigrationReview(Strict):
    approve: bool


class StudyStart(Strict):
    participant: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,32}$")
    task: Literal["parcel-rating", "relay-retry"]
    condition: Literal["manual", "assisted"]


class StudyFinish(Strict):
    outcome: Literal["completed", "abandoned"]
    review_seconds: int = Field(default=0, ge=0, le=86400)
    revisions: int = Field(default=0, ge=0, le=100)
    candidate: str | None = Field(default=None, max_length=40)


def store_for(request: Request) -> Store:
    return request.app.state.store


def controlled_snapshot(repo: str):
    try:
        return snapshot(repo)
    except ValueError as exc:
        raise HTTPException(404, "Unknown or unavailable repository") from exc


def service(operation, *args):
    try:
        return operation(*args)
    except KeyError:
        raise HTTPException(404, "Record not found") from None
    except (ValueError, sqlite3.OperationalError) as exc:
        raise HTTPException(422, str(exc)) from None
    except (ConnectionError, HTTPError, RequestError, ResponseError):
        raise HTTPException(503, "Local model or embedding provider unavailable") from None


@router.get("/changes")
def changes(request: Request, repo: str) -> dict:
    controlled_snapshot(repo)
    store = store_for(request)
    return {
        kind: [item for item in store.list(record) if item["repo"] == repo]
        for kind, record in (("plans", "plan"), ("patches", "patch"))
    }


@router.post("/changes/plans")
def make_plan(request: Request, data: Task) -> dict:
    return service(
        plan, store_for(request), controlled_snapshot(data.repo), data.text, data.model, data.method
    )


@router.post("/changes/plans/{key}/generate")
def generate(request: Request, key: str, data: Generate) -> dict:
    store = store_for(request)
    entry = service(store.find, "plan", key)
    return service(
        proposed_patch,
        store,
        controlled_snapshot(entry["repo"]),
        key,
        data.paths,
        data.previous,
        data.feedback,
    )


@router.post("/changes/patches/{key}/verify")
def verify(request: Request, key: str, data: ExactCandidate) -> dict:
    store = store_for(request)
    patch = service(store.find, "patch", key)
    if patch["digest"] != data.digest:
        raise HTTPException(409, "Candidate digest mismatch")
    return service(inspect_candidate, store, controlled_snapshot(patch["repo"]), key)


@router.post("/changes/patches/{key}/review")
def review(request: Request, key: str, data: Review) -> dict:
    store = store_for(request)
    patch = service(store.find, "patch", key)
    return service(
        decision,
        store,
        key,
        data.digest,
        data.action,
        data.note,
        controlled_snapshot(patch["repo"]),
    )


@router.post("/changes/patches/{key}/export")
def export(request: Request, key: str, data: ExactCandidate) -> dict:
    store = store_for(request)
    patch = service(store.find, "patch", key)
    return service(export_approved, store, controlled_snapshot(patch["repo"]), key, data.digest)


@router.get("/prompts")
def prompts(request: Request) -> dict:
    store = store_for(request)
    return {"templates": prompt_list(store), "runs": store.list("prompt_run")}


@router.post("/prompts")
def write_prompt(request: Request, data: PromptWrite) -> dict:
    return service(
        save_prompt,
        store_for(request),
        data.name,
        data.category,
        data.template,
        data.model,
        data.parent,
    )


@router.post("/prompts/{key}/run")
def execute_prompt(request: Request, key: str, data: PromptRun) -> dict:
    return service(
        run_prompt, store_for(request), controlled_snapshot(data.repo), key, data.variables
    )


@router.get("/migrations")
def migrations(request: Request) -> dict:
    database = demo_database()
    try:
        return {"schema": schema(database), "proposals": store_for(request).list("migration")}
    finally:
        database.close()


@router.post("/migrations")
def new_migration(request: Request, data: Migration) -> dict:
    return service(create_migration, store_for(request), data)


@router.post("/migrations/generate")
def generate_migration(request: Request, data: MigrationTask) -> dict:
    return service(model_migration, store_for(request), data.task, data.model, data.intent)


@router.post("/migrations/{key}/verify")
def verify_migration(request: Request, key: str, _data: Strict) -> dict:
    return service(migration_check, store_for(request), key)


@router.post("/migrations/{key}/review")
def review_migration(request: Request, key: str, data: MigrationReview) -> dict:
    return service(migration_decision, store_for(request), key, data.approve)


@router.get("/velocity")
def velocity(request: Request) -> dict:
    store = store_for(request)
    return {
        "automated": store.list("trial", limit=200),
        "human": store.list("study"),
        "tasks": STUDY_TASKS,
    }


@router.post("/velocity/start")
def start_study(request: Request, data: StudyStart) -> dict:
    return store_for(request).add("study", {**data.model_dump(), "outcome": None})


@router.post("/velocity/{key}/finish")
def finish_study(request: Request, key: str, data: StudyFinish) -> dict:
    store = store_for(request)
    candidate = service(store.find, "patch", data.candidate) if data.candidate else None
    expected = {"parcel-rating": "parcel-ledger", "relay-retry": "relay-console"}

    def finish(record: dict) -> dict:
        if record["outcome"]:
            raise ValueError("Session is already closed")
        if candidate and candidate["repo"] != expected[record["task"]]:
            raise ValueError("Candidate belongs to a different study task")
        finished = utc_now()
        duration = datetime.fromisoformat(finished) - datetime.fromisoformat(record["created"])
        return {
            **record,
            **data.model_dump(),
            "finished": finished,
            "elapsed_seconds": round(duration.total_seconds()),
            "candidate_outcome": (candidate["verification"] or {}).get("status")
            if candidate
            else None,
        }

    return service(store.update, "study", key, finish)
