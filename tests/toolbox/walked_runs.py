"""A walked run's folder, built once and copied into each fixture reading it.

Walking a Study through a Workflow takes a while, and several fixtures walk the same Study the
same way: prepare's Clean dataset of the example Study is under every describe and explore
fixture, and test_steps_explore's and test_report_explore's files read the same explore runs.
Here the first fixture to ask builds it, and every fixture, that one included, gets a copy of
its own: a test may change its copy's files without reaching another file's tests.

A build is kept on disk between test sessions, outside the repo, where the repo's own checks
never read it: in the folder the CACHE_VARIABLE environment variable names, or else in
DEFAULT_FOLDER in the computer's temporary folder. Only a walk the test registry
(`tools/test_registry.py`) holds is built. It is named by its name and a fingerprint of
everything that makes it: every file of the Toolbox (`eda_helper/`), the test modules that walk
it (its sources, the registry's `sources_of`, this one always among them) and the versions of
Python and the libraries the Toolbox runs on. A change to any of these gives a new fingerprint,
so a build is never read by code it was not made by, and checkouts of the same code share one
build. A build is copied in under a name of its own and renamed into place whole, so no reader
sees half of one; within a test session a lock folder lets one pytest-xdist worker build it
while the others wait. A build no session has read in UNUSED_DAYS days is removed when a new one
is written.
"""

from __future__ import annotations

import hashlib
import importlib.metadata
import os
import shutil
import sys
import tempfile
import time
import uuid
from collections.abc import Callable
from functools import cache
from pathlib import Path

import pytest

import test_registry

# The file written once a build's folder is whole; its time is the build's last use.
DONE_FILE = "done"
# The folder in a build's folder that the build writes and each fixture copies.
TREE = "tree"
# How long a fixture waits between looks at a build another worker is making.
WAIT_SECONDS = 1.0
# The environment variable naming the builds' folder, and the folder in the computer's
# temporary folder they are kept in without it.
CACHE_VARIABLE = "EDA_HELPER_WALKED_RUNS"
DEFAULT_FOLDER = "eda-helper-walked-runs"
# The Toolbox's folder, whose every file a build's fingerprint reads.
TOOLBOX = Path(__file__).resolve().parents[2] / "eda_helper"
# The libraries whose versions a build's fingerprint reads.
LIBRARIES = ("numpy", "pandas", "scipy", "scikit-learn", "statsmodels")
# A build unread this long is removed, and a half-written one left a day.
UNUSED_DAYS = 14
LEFT_DAYS = 1


def copied_build(factory: pytest.TempPathFactory, name: str, build: Callable[[Path], object],
                 into: Path) -> Path:
    """`into`, a copy of the folder `build(folder)` writes at `folder`, which is not there
    before: built the first time a fixture asks for `name` made by this code, the Toolbox and
    the test modules that walk it (`test_registry.sources_of`), and kept for later sessions.
    A ValueError where the test registry holds no walk `name`."""
    if name not in test_registry.WALKS:
        raise ValueError(test_registry.unregistered_message(name))
    key = f"{name}-{fingerprint_of(test_registry.sources_of(name))}"
    built = _built(cache_folder(), key, _session_folder(factory), build)
    shutil.copytree(built / TREE, into, dirs_exist_ok=True)
    return into


@cache
def fingerprint_of(sources: tuple[Path, ...]) -> str:
    """The first 16 hex digits of a hash of every file of the Toolbox, of `sources` and this
    module, by their names and their text with Windows line ends read as Unix ones, and of the
    versions of Python and LIBRARIES."""
    digest = hashlib.sha256()
    files = [path for path in sorted(TOOLBOX.rglob("*"))
             if path.is_file() and "__pycache__" not in path.parts]
    for path in [*files, *sorted(set(sources) | {Path(__file__).resolve()})]:
        name = (path.relative_to(TOOLBOX.parent) if path.is_relative_to(TOOLBOX.parent)
                else Path(path.name)).as_posix()
        digest.update(name.encode("utf-8") + b"\0")
        digest.update(path.read_bytes().replace(b"\r\n", b"\n") + b"\0")
    versions = [sys.version, *(importlib.metadata.version(name) for name in LIBRARIES)]
    digest.update("\n".join(versions).encode("utf-8"))
    return digest.hexdigest()[:16]


def cache_folder() -> Path:
    """The folder the builds are kept in: the one CACHE_VARIABLE names, else DEFAULT_FOLDER in
    the computer's temporary folder."""
    named = os.environ.get(CACHE_VARIABLE)
    return Path(named) if named else Path(tempfile.gettempdir()) / DEFAULT_FOLDER


def _session_folder(factory: pytest.TempPathFactory) -> Path:
    """The folder this test session's workers share: under xdist each worker's base folder is
    in the session's own; without it the base folder is the session's."""
    base = factory.getbasetemp()
    shared = base.parent if os.environ.get("PYTEST_XDIST_WORKER") else base
    return shared / "walked-runs"


def _built(cache_folder: Path, key: str, session: Path, build: Callable[[Path], object]
           ) -> Path:
    """The folder `key` in `cache_folder`, holding `build`'s tree: read as it is when an
    earlier build left it whole, else built here by whichever worker of the session takes the
    session's lock first, the others waiting for it. A build that fails leaves the lock to the
    next to ask."""
    folder = cache_folder / key
    lock = session / f"{key}.lock"
    session.mkdir(parents=True, exist_ok=True)
    while not (folder / DONE_FILE).exists():
        try:
            lock.mkdir()
        except FileExistsError:
            time.sleep(WAIT_SECONDS)
            continue
        try:
            if not (folder / DONE_FILE).exists():
                _build_whole(folder, session / key, build)
        finally:
            lock.rmdir()
    (folder / DONE_FILE).touch()
    return folder


def _build_whole(folder: Path, scratch: Path, build: Callable[[Path], object]) -> None:
    """`build`'s tree in `folder`: built in the session's `scratch` folder, then copied beside
    `folder` under a name of its own and renamed into place whole. A walk can leave its files
    open, which Windows won't rename a folder holding; the copy holds none. Where another
    checkout renamed its own first, that one is kept. Builds unread in UNUSED_DAYS days, and
    half-written ones LEFT_DAYS old, are removed first."""
    _remove_old(folder.parent)
    shutil.rmtree(scratch, ignore_errors=True)
    build(scratch / TREE)
    part = folder.with_name(f"{folder.name}.part-{uuid.uuid4().hex}")
    try:
        shutil.copytree(scratch / TREE, part / TREE)
        (part / DONE_FILE).touch()
        try:
            part.rename(folder)
        except OSError:
            if not (folder / DONE_FILE).exists():
                raise
    finally:
        shutil.rmtree(part, ignore_errors=True)


def _remove_old(cache_folder: Path) -> None:
    """Remove the builds in `cache_folder` unread in UNUSED_DAYS days and the half-written ones
    LEFT_DAYS old. One that another session removes first is already gone, as wanted."""
    if not cache_folder.is_dir():
        return
    now = time.time()
    for folder in cache_folder.iterdir():
        done = folder / DONE_FILE
        try:
            if ".part-" in folder.name:
                old = now - folder.stat().st_mtime > LEFT_DAYS * 86_400
            else:
                old = not done.exists() or now - done.stat().st_mtime > UNUSED_DAYS * 86_400
        except FileNotFoundError:
            continue
        if old:
            shutil.rmtree(folder, ignore_errors=True)
