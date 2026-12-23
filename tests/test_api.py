from fastapi.testclient import TestClient

from codeatlas.api import app


def test_source_is_snapshot_scoped():
    with TestClient(app) as client:
        repositories = client.get("/repositories").json()
        assert {item["id"] for item in repositories} == {"parcel-ledger", "relay-console"}
        response = client.get("/repositories/parcel-ledger/source", params={"path": "app/rules.py"})
        assert response.status_code == 200
        assert "def quote_parcel" in response.json()["text"]
        response = client.get(
            "/repositories/parcel-ledger/source", params={"path": "../relay-console/src/retry.ts"}
        )
        assert response.status_code == 404


def test_search_links_to_source_at_exact_revision():
    with TestClient(app) as client:
        matches = client.get("/repositories/relay-console/search", params={"q": "canRetry"}).json()
        first = matches[0]
        source = client.get(
            "/repositories/relay-console/source", params={"path": first["path"]}
        ).json()
        assert source["revision"] == first["revision"]
        assert first["text"] == "\n".join(
            source["text"].splitlines()[first["start"] - 1 : first["end"]]
        )
