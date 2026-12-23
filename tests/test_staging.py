import os
import re
from pathlib import Path
from uuid import UUID

import pytest

from codeatlas import staging


def test_docker_staging_mkdir_permissions_and_unique_cleanup(tmp_path, monkeypatch):
    mkdir = Path.mkdir
    options = []

    def record_mkdir(path, *args, **kwargs):
        options.append(kwargs)
        return mkdir(path, *args, **kwargs)

    monkeypatch.setattr(Path, "mkdir", record_mkdir)
    with staging.docker_staging_directory(tmp_path) as first:
        with staging.docker_staging_directory(tmp_path) as second:
            assert first.parent == second.parent == tmp_path
            assert first != second
            assert re.fullmatch(r"docker-stage-[0-9a-f]{32}", first.name)
            (second / "source.txt").write_text("fixture", encoding="utf-8")
        assert not second.exists()
        assert first.is_dir()
    assert not first.exists()
    expected = {} if os.name == "nt" else {"mode": 0o700}
    assert options == [expected, expected]


def test_docker_staging_cleans_up_after_failure(tmp_path):
    with (
        pytest.raises(RuntimeError, match="runner failure"),
        staging.docker_staging_directory(tmp_path) as directory,
    ):
        (directory / "source.txt").touch()
        raise RuntimeError("runner failure")
    assert not directory.exists()


def test_docker_staging_collision_preserves_existing_directory(tmp_path, monkeypatch):
    identity = UUID(int=0)
    monkeypatch.setattr(staging, "uuid4", lambda: identity)
    existing = tmp_path / f"docker-stage-{identity.hex}"
    existing.mkdir()
    with pytest.raises(FileExistsError), staging.docker_staging_directory(tmp_path):
        pytest.fail("An existing directory must never be reused")
    assert existing.is_dir()


def test_docker_staging_rejects_traversal_and_redirected_ancestor(tmp_path, monkeypatch):
    with (
        pytest.raises(ValueError, match="plain workspace"),
        staging.docker_staging_directory(tmp_path / ".."),
    ):
        pytest.fail("Traversal must never be accepted")
    child = tmp_path / "workspace"
    child.mkdir()
    monkeypatch.setattr(Path, "is_junction", lambda path: path == tmp_path)
    with (
        pytest.raises(ValueError, match="plain workspace"),
        staging.docker_staging_directory(child),
    ):
        pytest.fail("A junction ancestor must never be accepted")
