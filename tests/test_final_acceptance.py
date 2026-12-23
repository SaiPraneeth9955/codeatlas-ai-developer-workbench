import pytest
from fastapi.testclient import TestClient

from codeatlas.api import app
from codeatlas.changes import static_findings
from codeatlas.workflows import Migration, validate_model_sql


@pytest.mark.parametrize(
    "sql",
    [
        'ALTER TABLE parcels ADD COLUMN "tracking_note" TEXT; UPDATE parcels SET tracking_note = NULL',
        "ALTER TABLE parcels ADD COLUMN tracking_note TEXT DEFAULT 'present'",
        "ALTER TABLE parcels ADD COLUMN tracking_note INTEGER",
        "ALTER TABLE parcels ADD COLUMN second_note TEXT",
    ],
)
def test_generated_sql_rejects_unapproved_operations(sql):
    with pytest.raises(ValueError, match="confirmed"):
        validate_model_sql(sql, Migration(operation="add_column", name="tracking_note"))


def test_generated_sql_is_preserved():
    sql = 'alter table "parcels" ADD COLUMN tracking_note TEXT;'
    assert validate_model_sql(sql, Migration(operation="add_column", name="tracking_note")) == sql


def test_refresh_keeps_exact_source_provenance():
    with TestClient(app) as client:
        before = client.get("/repositories/parcel-ledger").json()
        refreshed = client.post("/repositories/parcel-ledger/refresh", json={})
        assert refreshed.status_code == 200
        assert refreshed.json()["revision"] == before["revision"]
        assert client.post("/repositories/unregistered/refresh", json={}).status_code == 404


def test_static_rules_report_evidence_without_executing_input():
    findings = static_findings({"app/rules.py": "def inspect(data):\n    return eval(data)\n"})
    assert [(item["path"], item["line"], item["rule"]) for item in findings] == [
        ("app/rules.py", 2, "security-call")
    ]
