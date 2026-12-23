"""Workspace-local disposable directories for Docker bind mounts."""

import os
import shutil
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4


@contextmanager
def docker_staging_directory(parent: Path) -> Iterator[Path]:
    parent = parent.absolute()
    if ".." in parent.parts or any(
        part.is_symlink() or part.is_junction() for part in (*parent.parents, parent)
    ):
        raise ValueError("Docker staging requires a plain workspace directory")
    if not parent.is_dir():
        raise ValueError("Docker staging parent must already exist")

    directory = parent / f"docker-stage-{uuid4().hex}"
    # Python 3.12's TemporaryDirectory requests mode 0700, which on Windows
    # applies a restricted ACL that can prevent Docker Desktop from mounting it.
    # A normal mkdir inherits the workspace ACL. POSIX still uses owner-only mode.
    if os.name == "nt":
        directory.mkdir()
    else:
        directory.mkdir(mode=0o700)
    created = directory.stat()
    try:
        yield directory
    finally:
        if directory.is_symlink() or directory.is_junction():
            raise ValueError("Docker staging directory was replaced")
        try:
            current = directory.stat()
        except FileNotFoundError:
            current = None
        if current is not None:
            if not os.path.samestat(created, current):
                raise ValueError("Docker staging directory was replaced")
            shutil.rmtree(directory)
