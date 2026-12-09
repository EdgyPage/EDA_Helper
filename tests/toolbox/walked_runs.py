"""A walked run's folder, built once per test session and copied into each fixture reading it.

Walking the example Study through a Workflow takes a while. pytest-xdist sends each test file to
one worker, so a module-scoped fixture is built once per file, but several files walk the same
Study the same way: prepare's Clean dataset of the example Study is under every describe and
explore fixture. Here the first fixture to ask builds it in a folder every worker of the session
shares, guarded by a lock folder, and every fixture, that one included, gets a copy of its own:
a test may change its copy's files without reaching another file's tests.
"""

from __future__ import annotations

import os
import shutil
import time
from collections.abc import Callable
from pathlib import Path

import pytest

# The file written once a build's folder is whole.
DONE_FILE = "done"
# The folder in a build's folder that the build writes and each fixture copies.
TREE = "tree"
# How long a fixture waits between looks at a build another worker is making.
WAIT_SECONDS = 1.0


def copied_build(factory: pytest.TempPathFactory, name: str, build: Callable[[Path], object],
                 into: Path) -> Path:
    """`into`, a copy of the folder `build(folder)` writes at `folder`, which is not there
    before: built once per test session, the first time a fixture asks for `name`."""
    built = _built(_session_folder(factory) / name, build)
    shutil.copytree(built / TREE, into, dirs_exist_ok=True)
    return into


def _session_folder(factory: pytest.TempPathFactory) -> Path:
    """The folder this test session's workers share: under xdist each worker's base folder is
    in the session's own; without it the base folder is the session's."""
    base = factory.getbasetemp()
    shared = base.parent if os.environ.get("PYTEST_XDIST_WORKER") else base
    return shared / "walked-runs"


def _built(folder: Path, build: Callable[[Path], object]) -> Path:
    """`folder`, holding `build`'s tree: built here by whichever worker takes the lock first,
    the others waiting for it. A build that fails leaves the lock to the next to ask."""
    lock = folder.with_name(f"{folder.name}.lock")
    folder.parent.mkdir(parents=True, exist_ok=True)
    while not (folder / DONE_FILE).exists():
        try:
            lock.mkdir()
        except FileExistsError:
            time.sleep(WAIT_SECONDS)
            continue
        try:
            if not (folder / DONE_FILE).exists():
                shutil.rmtree(folder, ignore_errors=True)
                folder.mkdir()
                build(folder / TREE)
                (folder / DONE_FILE).touch()
        finally:
            lock.rmdir()
    return folder
