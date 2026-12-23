"""Versioned prompts, disposable SQLite migrations and study records."""

import re
import sqlite3
from typing import Literal

from pydantic import Field, field_validator

from .changes import Strict, infer
from .index import Snapshot
from .retrieval import Model, cite, context_for
from .state import Store, utc_now

TEMPLATES = (
    (
        "Regression tests",
        "Testing",
        "Design tests that cover normal and boundary behavior for {symbol}.",
    ),
    ("Document a symbol", "Documentation", "Draft maintainer documentation for {symbol}."),
    ("Additive SQLite migration", "Migration", "Plan an additive SQLite migration for {symbol}."),
    ("Review a change", "Review", "List review concerns and required checks for {symbol}."),
    ("Security review", "Security", "Identify defensive review checks relevant to {symbol}."),
    (
        "Refactor a module",
        "Refactoring",
        "Propose behavior-preserving refactoring steps for {symbol}.",
    ),
    ("Investigate a bug", "Investigation", "Identify evidence and possible causes for {symbol}."),
    ("Explain architecture", "Architecture", "Explain how this repository implements {symbol}."),
)
PROMPT_PATTERN = re.compile(r"\{([a-z][a-z0-9_]*)\}")
STUDY_TASKS = {
    "parcel-rating": "Correct fractional parcel weight billing",
    "relay-retry": "Enforce the delivery retry boundary",
}


class PromptOutput(Strict):
    summary: str = Field(max_length=600)
    items: list[str] = Field(max_length=8)
    evidence_ids: list[str] = Field(min_length=1, max_length=6)


def builtin_prompts() -> list[dict]:
    return [
        {
            "id": f"builtin-{i}",
            "family": f"builtin-{i}",
            "parent": None,
            "version": 1,
            "name": name,
            "category": category,
            "template": content,
            "variables": ["symbol"],
            "model": "qwen2.5-coder:3b",
            "output_schema": PromptOutput.model_json_schema(),
            "example": {"symbol": "quote_parcel"},
            "created": None,
        }
        for i, (name, category, content) in enumerate(TEMPLATES)
    ]


def prompt_list(store: Store) -> list[dict]:
    return store.list("prompt") + builtin_prompts()


def get_prompt(store: Store, key: str) -> dict:
    if key.startswith("builtin-"):
        result = next((item for item in builtin_prompts() if item["id"] == key), None)
        if result is None:
            raise KeyError(key)
        return result
    return store.find("prompt", key)


def save_prompt(
    store: Store, name: str, category: str, template: str, model: Model, parent: str | None = None
) -> dict:
    previous = get_prompt(store, parent) if parent else None
    variables = sorted(set(PROMPT_PATTERN.findall(template)))
    if not variables or len(variables) > 8:
        raise ValueError("Add one to eight named variables such as {symbol}")
    return store.add(
        "prompt",
        {
            "family": (previous["family"] or previous["id"]) if previous else None,
            "parent": parent,
            "version": (previous["version"] + 1) if previous else 1,
            "name": name,
            "category": category,
            "template": template,
            "variables": variables,
            "model": model,
            "output_schema": PromptOutput.model_json_schema(),
            "example": {},
        },
    )


def run_prompt(store: Store, index: Snapshot, identity: str, variables: dict[str, str]) -> dict:
    template = get_prompt(store, identity)
    if set(variables) != set(template["variables"]) or any(
        not value.strip() or len(value) > 350 for value in variables.values()
    ):
        raise ValueError("Provide exactly the variables required by this version")
    text = PROMPT_PATTERN.sub(lambda match: variables[match.group(1)], template["template"])
    context = context_for(index, text, "hybrid")
    result, inference = infer(
        PromptOutput,
        "Provide a structured engineering artifact grounded in indexed source. "
        "Cite only supplied evidence IDs. Do not provide or execute shell commands.",
        {"template": text, "evidence": context["context"]},
        template["model"],
    )
    if any(key not in context["evidence"] for key in result.evidence_ids):
        raise ValueError("Prompt output referenced unknown evidence")
    return store.add(
        "prompt_run",
        {
            "template_id": identity,
            "template_version": template["version"],
            "variables": variables,
            "repo": index.repo,
            "base": index.revision,
            "output": result.model_dump(),
            "evidence": [cite(index, context["evidence"][key]) for key in result.evidence_ids],
            "inference": inference,
        },
    )


class Migration(Strict):
    operation: Literal["add_column", "create_index", "create_related_table", "backfill"]
    name: str = Field(pattern=r"^[a-z][a-z0-9_]{0,39}$")
    data_type: Literal["TEXT", "INTEGER"] = "TEXT"
    source_column: Literal["destination", "weight_grams"] = "destination"
    value: str = Field(default="", max_length=80)

    @field_validator("name")
    @classmethod
    def names(cls, value):
        if value.startswith("sqlite_"):
            raise ValueError("Internal SQLite names are reserved")
        return value


def migration_sql(proposal: Migration) -> tuple[list[tuple[str, tuple]], str]:
    name = f'"{proposal.name}"'
    if proposal.operation == "add_column":
        return [(f"ALTER TABLE parcels ADD COLUMN {name} {proposal.data_type}", ())], "additive"
    if proposal.operation == "create_index":
        return [(f'CREATE INDEX {name} ON parcels("{proposal.source_column}")', ())], "additive"
    if proposal.operation == "create_related_table":
        return [
            (
                (
                    f"CREATE TABLE {name} (id INTEGER PRIMARY KEY, parcel_id INTEGER NOT NULL "
                    "REFERENCES parcels(id), note TEXT)"
                ),
                (),
            )
        ], "additive"
    if proposal.name in {"id", "destination", "weight_grams"}:
        raise ValueError("Backfill must use a new nullable column")
    return [
        (f"ALTER TABLE parcels ADD COLUMN {name} TEXT", ()),
        (f"UPDATE parcels SET {name}=? WHERE {name} IS NULL", (proposal.value,)),
    ], "data change on disposable snapshot"


def create_migration(store: Store, proposal: Migration, provenance: dict | None = None) -> dict:
    statements, risk = migration_sql(proposal)
    return store.add(
        "migration",
        {
            "proposal": proposal.model_dump(),
            "sql": [statement for statement, _ in statements],
            "risk": risk,
            "inference": provenance,
            "verification": None,
            "decision": None,
        },
    )


class GeneratedMigration(Strict):
    sql: str = Field(min_length=5, max_length=400)


def validate_model_sql(sql: str, intent: Migration) -> str:
    if intent.operation != "add_column" or intent.value:
        raise ValueError("Model SQL generation supports nullable additions only")
    name = re.escape(intent.name)
    expected = (
        rf'ALTER[ \t]+TABLE[ \t]+(?:parcels|"parcels")[ \t]+ADD[ \t]+COLUMN[ \t]+'
        rf'(?:{name}|"{name}")[ \t]+{intent.data_type}[ \t]*;?'
    )
    if not re.fullmatch(expected, sql.strip(), flags=re.IGNORECASE | re.ASCII):
        raise ValueError("SQL exceeds the confirmed nullable-column intent")
    return sql.strip()


def model_migration(store: Store, task: str, model: Model, intent: Migration) -> dict:
    if intent.operation != "add_column" or intent.value:
        raise ValueError("Confirm a nullable-column intent before generating SQL")
    failure = ""
    for attempt in range(1, 3):
        try:
            proposal, provenance = infer(
                GeneratedMigration,
                "Return one SQLite ALTER TABLE statement. Follow the confirmed intent "
                "exactly. Produce a single plain SQL line in the form ALTER TABLE parcels ADD COLUMN "
                '"column_name" TEXT. Do not append a default, constraint, or UPDATE.',
                {"task": task, "confirmed_intent": intent.model_dump(), "prior_error": failure},
                model,
            )
            store.add(
                "migration_attempt",
                {
                    "intent": intent.model_dump(),
                    "sql": proposal.sql,
                    "inference": provenance,
                    "attempt": attempt,
                },
            )
            sql = validate_model_sql(proposal.sql, intent)
        except ValueError as exc:
            failure = str(exc)
            continue
        return store.add(
            "migration",
            {
                "proposal": intent.model_dump(),
                "sql": [sql],
                "risk": "additive",
                "inference": provenance,
                "generated_sql": True,
                "verification": None,
                "decision": None,
            },
        )
    raise ValueError(failure or "SQL generation could not be validated")


def schema(db: sqlite3.Connection) -> list[dict]:
    return [
        {"type": kind, "name": name, "sql": sql}
        for kind, name, sql in db.execute(
            "SELECT type,name,sql FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name"
        )
    ]


def demo_database() -> sqlite3.Connection:
    db = sqlite3.connect(":memory:")
    db.execute("PRAGMA foreign_keys=ON")
    db.execute(
        "CREATE TABLE parcels(id INTEGER PRIMARY KEY, destination TEXT NOT NULL, "
        "weight_grams INTEGER NOT NULL CHECK(weight_grams > 0))"
    )
    db.executemany("INSERT INTO parcels VALUES(?, ?, ?)", [(1, "local", 500), (2, "remote", 1001)])
    db.commit()
    return db


def migration_check(store: Store, identity: str) -> dict:
    def verify(record: dict) -> dict:
        if record["decision"]:
            raise ValueError("Verification is frozen after a review decision")
        proposal = Migration.model_validate(record["proposal"])
        statements, _ = migration_sql(proposal)
        if record.get("generated_sql"):
            if len(record["sql"]) != 1:
                raise ValueError("Expected exactly one generated migration statement")
            statements = [(validate_model_sql(record["sql"][0], proposal), ())]
        db = demo_database()
        try:
            before = schema(db)
            original = list(
                db.execute("SELECT id,destination,weight_grams FROM parcels ORDER BY id")
            )
            db.execute("BEGIN")
            try:
                for statement, values in statements:
                    db.execute(statement, values)
                after = schema(db)
                actual = list(
                    db.execute("SELECT id,destination,weight_grams FROM parcels ORDER BY id")
                )
                integrity = db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
                foreign_keys = not db.execute("PRAGMA foreign_key_check").fetchall()
                backfill = True
                if proposal.operation == "backfill":
                    values = db.execute(f'SELECT "{proposal.name}" FROM parcels').fetchall()
                    backfill = values == [(proposal.value,)] * len(original)
            finally:
                db.rollback()
            recovered = (
                schema(db) == before
                and list(db.execute("SELECT id,destination,weight_grams FROM parcels ORDER BY id"))
                == original
            )
        finally:
            db.close()
        return {
            **record,
            "verification": {
                "status": "passed"
                if all((actual == original, integrity, foreign_keys, backfill, recovered))
                else "failed",
                "before": before,
                "after": after,
                "rows_before": len(original),
                "rows_after": len(actual),
                "original_data_preserved": actual == original,
                "integrity": integrity,
                "foreign_keys": foreign_keys,
                "backfill_verified": backfill,
                "rollback_verified": recovered,
                "at": utc_now(),
            },
        }

    return store.update("migration", identity, verify)


def migration_decision(store: Store, identity: str, approve: bool) -> dict:
    def update(record: dict) -> dict:
        if record["decision"]:
            raise ValueError("This migration already has a decision")
        if approve and (record.get("verification") or {}).get("status") != "passed":
            raise ValueError("Run disposable migration verification before approving")
        return {**record, "decision": {"approved": approve, "at": utc_now()}}

    return store.update("migration", identity, update)
