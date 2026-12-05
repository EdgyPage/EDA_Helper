"""The test setup every test shares.

A run collects the Toolbox's tests in `tests/toolbox/`, the offline trap's in `tests/`, and the
repo's own checks in `tests/repo/`.

Every test runs under the offline trap, `offline_trap`, installed as this file loads: its Python
refuses any lookup or connection that would leave this computer. pytest-xdist's workers each
load this file, so each installs the trap, and says so when it is done: a worker without it
fails the run.

No Python of the run writes a `.pyc`: the code audit reads every folder that ships,
`__pycache__` included.
"""

from __future__ import annotations

import os
import sys

import pytest
from xdist.workermanage import WorkerController

import offline_trap

# No .pyc, here or in a Python a test starts, set before the Toolbox's import below, which
# would otherwise write its `__pycache__` into the folder the code audit reads.
sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

# The Toolbox next, before any test or library imports numpy (pytest, pytest-xdist and the
# trap don't), as a notebook imports it: its import sets numpy's thread variables, and warns
# (an error in a test run) when numpy came first. tests/toolbox/test_threads.py holds both in
# a fresh Python.
import eda_helper  # noqa: E402, F401 - imported for what its import does

# Every test, and every library a test calls, reaches nothing off this computer.
offline_trap.install()
# No git file-system monitor for a repo a test makes: where git's own config turns it on, each
# test repo started a daemon that outlived it, thousands of them holding the machine's memory.
os.environ["GIT_CONFIG_PARAMETERS"] = "'core.fsmonitor=false'"

# The most workers `-n auto` starts: the suite is small, and each worker costs a Python's start.
MOST_WORKERS = 4

# The test files too heavy to run on every ticket: the million-row runs and whole Studies end
# to end. With the tests using SLOW_FIXTURES and those marked `slow` (timed scaling bounds, fits
# at a million rows), plain `pytest` leaves them out, and `pytest --full` runs everything, as
# CI and the check after each build stage do (CLAUDE.md, "Checks").
SLOW_FILES = ("test_memory_budget.py", "test_end_to_end.py")
# The fixtures that each walk a whole example Study through several Workflows: a test using
# one is slow too (the README's tutorial walk, periods' three years of a recurring Period).
SLOW_FIXTURES = ("walked", "three_years")

# The workers that said they ran without the offline trap.
workers_without_the_trap: list[str] = []


def pytest_xdist_auto_num_workers(config: pytest.Config) -> int:
    """How many workers `-n auto` starts: one per CPU, up to MOST_WORKERS."""
    cpus = os.cpu_count()
    if cpus is None:
        return 1
    return min(cpus, MOST_WORKERS)


def pytest_addoption(parser: pytest.Parser) -> None:
    """`--full` runs the slow tests too."""
    parser.addoption("--full", action="store_true",
                     help="run the slow tests too (SLOW_FILES and tests marked slow)")


def pytest_configure(config: pytest.Config) -> None:
    """Register the `slow` mark."""
    config.addinivalue_line("markers", "slow: left out of a plain run; `pytest --full` runs it")


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Without `--full`, leave out every slow test, reporting them as deselected."""
    if config.getoption("--full"):
        return
    kept = []
    slow = []
    for item in items:
        if is_slow(item):
            slow.append(item)
        else:
            kept.append(item)
    if slow:
        config.hook.pytest_deselected(items=slow)
        items[:] = kept


def is_slow(item: pytest.Item) -> bool:
    """Whether `item` is in SLOW_FILES, uses a SLOW_FIXTURES fixture, or is marked slow."""
    if item.path.name in SLOW_FILES or item.get_closest_marker("slow") is not None:
        return True
    return any(name in SLOW_FIXTURES for name in getattr(item, "fixturenames", ()))


@pytest.hookimpl(optionalhook=True)
def pytest_testnodedown(node: WorkerController, error: object) -> None:
    """A worker is done: note whether it ran under the offline trap. A worker that crashed sent
    nothing, so it counts as one without the trap."""
    worker_output = getattr(node, "workeroutput", {})
    if not worker_output.get("offline_trap", False):
        workers_without_the_trap.append(node.gateway.id)


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    """A worker says whether it carried the trap. The process that started the workers fails the
    run if one didn't."""
    config = session.config
    if hasattr(config, "workerinput"):
        config.workeroutput["offline_trap"] = offline_trap.is_installed()
        return
    if not workers_without_the_trap:
        return
    reporter = config.pluginmanager.get_plugin("terminalreporter")
    if reporter is not None:
        reporter.write_line(f"ERROR the offline trap: {', '.join(workers_without_the_trap)} "
                            "ran without it", red=True)
    session.exitstatus = pytest.ExitCode.TESTS_FAILED
