"""Local transactional project records shared by HTTP and MCP."""

import json
import os
import sqlite3
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


class Store:
    def __init__(self, path: Path | None = None):
        self.path = path or Path(os.getenv("CODEATLAS_STATE", ".codeatlas/workbench.sqlite3"))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS records ("
                "kind TEXT, id TEXT, created TEXT, body TEXT, PRIMARY KEY(kind, id))"
            )

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(self.path, timeout=10)
        try:
            with db:
                yield db
        finally:
            db.close()

    def add(self, kind: str, body: dict) -> dict:
        record = {**body, "id": uuid4().hex, "created": utc_now()}
        with self.connect() as db:
            db.execute(
                "INSERT INTO records VALUES (?, ?, ?, ?)",
                (kind, record["id"], record["created"], json.dumps(record)),
            )
        return record

    def find(self, kind: str, key: str) -> dict:
        with self.connect() as db:
            row = db.execute(
                "SELECT body FROM records WHERE kind=? AND id=?", (kind, key)
            ).fetchone()
        if row is None:
            raise KeyError(key)
        return json.loads(row[0])

    def list(self, kind: str, limit: int = 100) -> list[dict]:
        with self.connect() as db:
            rows = db.execute(
                "SELECT body FROM records WHERE kind=? ORDER BY created DESC LIMIT ?",
                (kind, limit),
            ).fetchall()
        return [json.loads(row[0]) for row in rows]

    def update(self, kind: str, key: str, operation: Callable[[dict], dict]) -> dict:
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT body FROM records WHERE kind=? AND id=?", (kind, key)
            ).fetchone()
            if row is None:
                raise KeyError(key)
            record = operation(json.loads(row[0]))
            db.execute(
                "UPDATE records SET body=? WHERE kind=? AND id=?",
                (json.dumps(record), kind, key),
            )
            return record
