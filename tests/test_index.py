import pytest

from codeatlas.index import snapshot
from codeatlas.retrieval import search


def test_fixture_index_resolves_imports_and_exports():
    parcel = snapshot("parcel-ledger")
    relay = snapshot("relay-console")
    assert any(edge.target == "app/rules.py" for edge in parcel.edges)
    assert any(edge.label == "GET /quote" for edge in parcel.edges)
    retry = next(file for file in relay.files if file.path == "src/retry.ts")
    assert retry.parser == "tree-sitter"
    assert any(symbol.name == "canRetry" and symbol.exported for symbol in retry.symbols)
    assert any(edge.target == "src/retry.ts" for edge in relay.edges)


@pytest.mark.parametrize(
    "repo, identifier, expected",
    [
        ("parcel-ledger", "quote_parcel", "app/rules.py"),
        ("relay-console", "canRetry", "src/retry.ts"),
    ],
)
def test_symbol_search_leads_with_source(repo, identifier, expected):
    index = snapshot(repo)
    result = search(index, identifier, limit=1)[0]
    assert result.path == expected
    assert result.symbol == identifier
    source = next(item for item in index.files if item.path == result.path)
    assert result.text == "\n".join(source.text.splitlines()[result.start - 1 : result.end])


def test_filtering_and_snapshot_identity(tmp_path):
    root = tmp_path / "parcel-ledger"
    root.mkdir()
    source = root / "module.py"
    source.write_text("def total():\n    return 1\n")
    (root / ".env").write_text("fixture marker")
    (root / "private_key.py").write_text("fixture marker")
    (root / "binary.py").write_bytes(b"\x00fixture")
    (root / "large.py").write_bytes(b"x" * (100 * 1024))
    (root / "node_modules").mkdir()
    (root / "node_modules/skip.ts").write_text("export let skip = true;")
    result = snapshot("parcel-ledger", tmp_path)
    assert [item.path for item in result.files] == ["module.py"]
    assert result.revision == snapshot("parcel-ledger", tmp_path).revision
    source.write_text("def total():\n    return 2\n")
    assert result.revision != snapshot("parcel-ledger", tmp_path).revision


def test_unregistered_repository_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="Unknown repository"):
        snapshot("../parcel-ledger", tmp_path)
