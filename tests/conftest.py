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

# The workers that said they ran without the offline trap.
workers_without_the_trap: list[str] = []


def pytest_xdist_auto_num_workers(config: pytest.Config) -> int:
    """How many workers `-n auto` starts: one per CPU, up to MOST_WORKERS."""
    cpus = os.cpu_count()
    if cpus is None:
        return 1
    return min(cpus, MOST_WORKERS)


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
