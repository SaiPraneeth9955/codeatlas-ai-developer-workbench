from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from codeatlas.api import app
from codeatlas.changes import Edit, PatchOutput, apply_edits, decision, record_candidate
from codeatlas.index import snapshot
from codeatlas.state import Store
from codeatlas.verify import export_approved
from codeatlas.workflows import (
    Migration,
    create_migration,
    migration_check,
    migration_decision,
    save_prompt,
)


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "state.sqlite3")


def candidate(store):
    index = snapshot("parcel-ledger")
    edit = Edit(
        path="app/rules.py",
        old="    billable_kg = weight_grams // 1000\n",
        new="    billable_kg = (weight_grams + 999) // 1000\n",
    )
    patch = record_candidate(
        store,
        index,
        "plan-test",
        {edit.path},
        PatchOutput(summary="Correct rounding", edits=[edit]),
        {},
    )
    return patch, index


@pytest.mark.parametrize(
    "path", ["../app/rules.py", "app\\rules.py", "migrations/001_initial.sql", ".env"]
)
def test_protected_patch_paths(path):
    index = snapshot("parcel-ledger")
    prop = PatchOutput(summary="Change", edits=[Edit(path=path, old="a\n", new="b\n")])
    with pytest.raises(ValueError, match="out-of-scope"):
        apply_edits(index, prop, {path})


def test_exact_revision_approval(store):
    patch, index = candidate(store)
    with pytest.raises(ValueError, match="exact"):
        decision(store, patch["id"], "0" * 64, "approve", "", index)
    with pytest.raises(ValueError, match="passing"):
        decision(store, patch["id"], patch["digest"], "approve", "", index)
    with pytest.raises(ValueError, match="requires approval"):
        export_approved(store, index, patch["id"], patch["digest"])
    store.update(
        "patch",
        patch["id"],
        lambda record: {
            **record,
            "verification": {"status": "passed", "digest": patch["digest"]},
        },
    )
    decision(store, patch["id"], patch["digest"], "approve", "", index)
    receipt = export_approved(store, index, patch["id"], patch["digest"])
    target = store.path.parent / receipt["workspace"] / "app/rules.py"
    assert "+ 999" in target.read_text()
    assert Path(target).is_relative_to(store.path.parent)
    assert all("+ 999" not in file.text for file in index.files)


@pytest.mark.parametrize(
    "operation", ["add_column", "create_index", "create_related_table", "backfill"]
)
def test_migration_preserves_data_and_rollback(store, operation):
    row = create_migration(
        store, Migration(operation=operation, name="review_note", value="O'Neil")
    )
    with pytest.raises(ValueError, match="before approving"):
        migration_decision(store, row["id"], True)
    result = migration_check(store, row["id"])["verification"]
    assert result["status"] == "passed"
    assert result["rollback_verified"]
    assert result["rows_before"] == result["rows_after"] == 2
    assert migration_decision(store, row["id"], True)["decision"]["approved"]


def test_migration_rejects_raw_identifier():
    with pytest.raises(ValidationError):
        Migration(operation="add_column", name="notes;DROP TABLE parcels")


def test_template_provenance(store):
    first = save_prompt(
        store, "Review", "Review", "Inspect {symbol} for maintainability.", "qwen2.5-coder:3b"
    )
    second = save_prompt(
        store,
        "Review",
        "Review",
        "Check {symbol} for regressions.",
        "qwen2.5-coder:3b",
        first["id"],
    )
    assert second["parent"] == first["id"]
    assert second["version"] == 2
    assert store.find("prompt", first["id"]) == first


def test_cross_origin_mutation_denied(monkeypatch, tmp_path):
    monkeypatch.setenv("CODEATLAS_STATE", str(tmp_path / "test.sqlite3"))
    with TestClient(app) as client:
        assert (
            client.post(
                "/workbench/migrations",
                json={"name": "x"},
                headers={"Origin": "https://example.org"},
            ).status_code
            == 403
        )
        assert client.post("/workbench/migrations", data={"name": "x"}).status_code == 415
        assert client.get("/health", headers={"Host": "example.org"}).status_code == 400
