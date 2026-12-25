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
from pathlib import Path

import pytest
from xdist.remote import Producer
from xdist.scheduler import LoadScopeScheduling
from xdist.scheduler.protocol import Scheduling
from xdist.workermanage import WorkerController

import run_tests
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
from eda_helper import workflows  # noqa: E402

# Every test, and every library a test calls, reaches nothing off this computer.
offline_trap.install()
# No git file-system monitor for a repo a test makes: where git's own config turns it on, each
# test repo started a daemon that outlived it, thousands of them holding the machine's memory.
os.environ["GIT_CONFIG_PARAMETERS"] = "'core.fsmonitor=false'"

# The most workers `-n auto` starts, each one Python: 12 ran the fast suite in 7 minutes where 4
# took 15, the rest being one file's setup no worker count shortens. CI's 4 CPUs start 4.
MOST_WORKERS = 12

# The test files too heavy to run on every ticket: the million-row runs and whole Studies end
# to end. With the tests using SLOW_FIXTURES and those marked `slow` (timed scaling bounds, fits
# at a million rows), plain `pytest` leaves them out, and `pytest --full` runs everything, as
# CI's push and nightly runs, plus `tools/run_tests.py scaling`, together do.
SLOW_FILES = ("test_memory_budget.py",
              *(f"test_end_to_end_{workflow}.py" for workflow in workflows.WORKFLOWS))
# The Workflow memory test runs only where a process's peak memory can be read: Linux, as on
# CI. Elsewhere (Windows) its peak checks would skip, so even `--full` leaves the whole file out
# because it cannot measure the whole process there (the user, 2026-12-05).
MEMORY_FILE = "test_memory_budget.py"
PEAK_READABLE = os.path.isfile("/proc/self/status")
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
    parser.addoption("--slow-only", action="store_true",
                     help="with --full, run only the slow tests (the plain ones have passed)")
    parser.addoption("--shard", default=None, metavar="I/K",
                     help="run only shard I of K, as CI's jobs do (tools/run_tests.py)")
    parser.addoption("--workflow-growth-out", metavar="PROFILE.json",
                     help="with --full -n 0, write a serial Workflow growth profile")
    parser.addoption("--workflow-growth-revision", metavar="COMMIT",
                     help="record the caller-provided Git commit in the growth profile")
    parser.addoption("--workflow-growth-scale", type=float, default=0.125, metavar="SCALE",
                     help="multiply example order rates by SCALE, then double twice")
    parser.addoption("--workflow-growth-resamples", type=int, metavar="COUNT",
                     help="use a reduced resample count for a verification profile")
    parser.addoption("--workflow-growth-accept-model-additions", action="store_true",
                     help="measure Explore with accepted model and fill proposals")
    parser.addoption("--workflow-growth-every-model", action="store_true",
                     help="measure Explore naming every model, a Target of each type, "
                          "with its model proposals accepted and each model timed")
    parser.addoption("--workflow-growth-bound", action="append", default=[],
                     metavar="WORKFLOW=RATIO", help="assert an expected doubling bound")


def pytest_configure(config: pytest.Config) -> None:
    """Register the `slow`, `scaling`, `memory` and `per_model` marks."""
    config.addinivalue_line("markers", "slow: left out of a plain run; `pytest --full` runs it")
    config.addinivalue_line(
        "markers", "scaling: times or traces a job's growth as its size doubles; no CI job "
        "runs these, `tools/run_tests.py scaling` runs them on request")
    config.addinivalue_line(
        "markers", "memory: the Workflow memory test; CI runs it once a night and on request, "
        "never on a push (.github/workflows/nightly.yml)")
    config.addinivalue_line(
        "markers", f"{run_tests.PER_MODEL}: one case for each Model library row; CI's shards "
        "take its cases by test id, not with their file (tools/run_tests.py)")


def pytest_report_header(config: pytest.Config) -> str | None:
    """Say so when the memory test is left out, since `-rs` reports only skips."""
    if PEAK_READABLE:
        return None
    return f"{MEMORY_FILE} is left out: it runs where peak memory can be read (CI's Linux)"


@pytest.hookimpl(trylast=True)
def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Leave out every slow test without `--full`, every plain one with `--slow-only`, and the
    memory test where peak memory can't be read, reporting them as deselected; then, with
    `--shard`, every test of the other shards. It runs last, after `-m` has deselected, so the
    shards are dealt only the tests the run keeps."""
    full = config.getoption("--full")
    slow_only = config.getoption("--slow-only")
    kept = []
    slow = []
    for item in items:
        left_out_here = item.path.name == MEMORY_FILE and not PEAK_READABLE
        if left_out_here or (is_slow(item) and not full) or (slow_only and not is_slow(item)):
            slow.append(item)
        else:
            kept.append(item)
    if slow:
        config.hook.pytest_deselected(items=slow)
        items[:] = kept
    shard = config.getoption("--shard")
    if shard is not None:
        keep_one_shard(config, items, shard)


def keep_one_shard(config: pytest.Config, items: list[pytest.Item], shard: str) -> None:
    """Keep the tests of shard I of K (`shard`, as "I/K"), each test file whole in the one
    shard `run_tests.repo_plan` gives it and each case of a `per_model` test in the shard its
    test id gets, reporting the rest as deselected, and put the files and cases that hold their
    worker longest first, so the job starts them first."""
    number, count = (int(part) for part in shard.split("/"))
    root = Path(str(config.rootpath))

    def unit_of(item: pytest.Item) -> str:
        if item.get_closest_marker(run_tests.PER_MODEL) is not None:
            return item.nodeid
        return item.path.relative_to(root).as_posix()

    units = {unit_of(item) for item in items}
    plan = run_tests.repo_plan(sorted(unit for unit in units if not run_tests.is_case(unit)),
                               count, sorted(filter(run_tests.is_case, units)))
    elsewhere = [item for item in items if plan.shard[unit_of(item)] != number]
    if elsewhere:
        config.hook.pytest_deselected(items=elsewhere)
    place = {name: at for at, name in enumerate(plan.order())}
    items[:] = sorted((item for item in items if plan.shard[unit_of(item)] == number),
                      key=lambda item: place[unit_of(item)])


@pytest.hookimpl(optionalhook=True)
def pytest_xdist_make_scheduler(config: pytest.Config, log: Producer) -> Scheduling | None:
    """With `--shard`, under `--dist loadscope`, the files go to the workers in the order
    `keep_one_shard` gives them (`ShardScheduling`)."""
    if config.getoption("--shard") is None or config.getvalue("dist") != "loadscope":
        return None
    return ShardScheduling(config, log)


class ShardScheduling(LoadScopeScheduling):
    """`--dist loadscope` (each test file whole on one worker) handing a shard's files out in
    the order `keep_one_shard` gives them, the slowest first, and the quickest file left to a
    worker whose file has yet to finish a test.

    loadscope as it stands would sort the files by their count of tests, putting a file of one
    test that waits twenty minutes for its walks last. And a worker runs a test only once it
    holds the next one (pytest's `nextitem`), so loadscope gives a worker whose file has two
    tests or fewer left another file at once, which waits behind them: behind a test that waits
    on a walk, the next slowest file waited on CI too, the two in a row longer than the job.

    `run_tests.job_minutes` plays this out to estimate a job: change the two together."""

    def __init__(self, config: pytest.Config, log: Producer | None = None) -> None:
        super().__init__(config, log)
        config.option.loadscopereorder = False

    def _split_scope(self, nodeid: str) -> str:
        """A `per_model` case is a work unit of its own, as the plan deals it; every other test
        goes with its file."""
        if run_tests.test_of(nodeid) in run_tests.per_model_tests():
            return nodeid
        return super()._split_scope(nodeid)

    def _assign_work_unit(self, node: WorkerController) -> None:
        """Give `node` the first file waiting, or the last (the quickest) when the files it
        holds have yet to finish a test."""
        held = [work for work in self.assigned_work.get(node, {}).values()
                if not all(work.values())]
        if held and not any(any(work.values()) for work in held):
            self.workqueue.move_to_end(next(reversed(self.workqueue)), last=False)
        super()._assign_work_unit(node)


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
