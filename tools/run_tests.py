"""The tests, run at three levels, and CI's shards: one script, with an entry for each use.

    .venv/Scripts/python tools/run_tests.py near [base]       # the tests near a change
    .venv/Scripts/python tools/run_tests.py standard          # all but the full-size walks
    .venv/Scripts/python tools/run_tests.py full              # everything a push's CI runs
    .venv/Scripts/python tools/run_tests.py plan [shards]     # each CI shard's files
    .venv/Scripts/python tools/run_tests.py measure <log>...  # rewrite the files' seconds
    .venv/Scripts/python tools/run_tests.py history <folder>  # rewrite ci-history/

The levels (`tools/test_registry.py`'s `LEVELS`) each hold the one before it:

- `near`: the test files the import graph reaches from the files changed since `base` (HEAD
  where none is given: `git diff --merge-base` and the untracked files), the registry's tests
  of each changed non-Python Toolbox file, and the cheap repo checks (`CHEAP_CHECKS`), less
  every file that reads a walk and those `standard` leaves out. The graph follows each Toolbox
  module's imports of the others, then each module of tests/ and tools/ importing a reached
  Toolbox module, test module or tool.
- `standard`: every test file but those reading a full-size walk and the registry's
  `LEFT_OUT_OF_STANDARD_FILES`, without the tests its `LEFT_OUT_OF_STANDARD_MARKS` mark.
- `full`: every test file, with `--full`.

CI's shards: each test file goes whole to one of `.github/workflows/dev.yml`'s jobs, balanced by
CI's own times, and the files that read the same walk go to one shard together. The one
exception is a test marked `per_model` (one case for each Model library row, on a small shared
fixture): each of its cases is a group of its own, dealt by its test id, so a row added to the
library spreads one case's time over the shards instead of lengthening one file.

A walk is a run of a Study a fixture builds once per process tree and copies into each test
that reads it (`tests/toolbox/walked_runs.py`'s `copied_build`), each registered by name in the
test registry's `WALKS`. Every CI job starts cold, so a shard holding any file that reads a walk
pays for the whole walk, and for every walk it is built on. `walks_read` finds the registered
walks each test file reads: it follows the calls from the test file through the helpers it
imports to each `copied_build`, the build's name evaluated with the constants the call sites
pass (so a reader of the small example is not counted a reader of the full one). Files that
share a walk are one group: the group goes to one shard, so each walk is built once per job.

A group's time is its walks once plus each file's own tests. CI's logs give them: the jobs run
`pytest --durations=0`, which lists every test's set-up, call and tear-down. In one log, the
longest set-up of a file that reads a walk is its first test waiting for the walks it reads,
built there or by another worker, and counts as the file's walk; the rest of its lines are its
own. A group's walk is the longest of its files' walks, as the last of them ends once every
walk they read is built. A `per_model` test's cases are timed by their test ids, apart from
their file's own seconds. A file's own seconds, its walk and a case's seconds are the most any
log gave, so the plan is for the slowest job. The memory and scaling tests run on one job each
and count there.

A job's minutes are estimated as its start, then the longer of its WORKERS workers' share of
its groups' time and its slowest file: that file's wait for its walks and its own tests, all on
the one worker pytest-xdist's `--dist loadscope` gives a file. A job hands its files to its
workers slowest first (`Plan.order`, kept by `tests/conftest.py`'s `ShardScheduling`), so the
slowest start at once, and a worker whose file is still waiting on its walks holds only the
quickest file left behind it. The shards are found the same way every time: the groups,
slowest first (by their first file's name where two take as long), each to the shard whose
estimate is least with it (the lowest number where two tie). A file no log measured counts as
the median measured file, and a case no log measured the median measured case of those
dealt. `slow_plan_message` fails a plan whose slowest job passes
MOST_JOB_MINUTES, and a repo test holds dev.yml's count to it.

A log is a CI job's log (`gh run view <id> --log`, downloaded first: no tool here reaches the
network) or a local `pytest --durations=0` run's output. `tests/conftest.py`'s `--shard I/K`
keeps the tests of shard I of K; `.github/workflows/dev.yml` runs each shard as a job of its
own.

CI's run history: `history <folder>` reads every run the download step left in `folder` and
rewrites, whole, `ci-history/runs.csv` (one row per run and job: its commit, date,
configuration, shard, minutes, conclusion, the minutes the plan at that commit's seconds gave
its shard, and its slowest file and walk wait) and `ci-history/report.html`, the page drawing
it. A run no longer in `folder` keeps the rows runs.csv held. The download step is the
maintainer's, outside the repo's code, and makes the one network call; from a scratch folder:

    for run in $(gh run list -b dev -L 1000 --json databaseId --jq '.[].databaseId'); do
      mkdir -p "$run"
      gh run view "$run" --json databaseId,headSha,createdAt,jobs > "$run/run.json"
      for job in $(gh run view "$run" --json jobs --jq '.jobs[].databaseId'); do
        gh run view --job "$job" --log > "$run/$job.log"
      done
    done
"""

from __future__ import annotations

import ast
import csv
import dataclasses
import json
import math
import os
import re
import statistics
import sys
from collections import defaultdict
from collections.abc import Iterable, Iterator
from datetime import datetime
from functools import cache
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
# Run as a script, only tools/ is on the path: the repo's top is added for the Toolbox the test
# registry imports, and .claude/hooks for git.
for folder in (ROOT, ROOT / ".claude" / "hooks"):
    if str(folder) not in sys.path:
        sys.path.append(str(folder))

import test_registry  # noqa: E402
import toolbox_registry  # noqa: E402
from drift_list import git  # noqa: E402

TESTS = ROOT / "tests"
TOOLS = ROOT / "tools"
TOOLBOX = ROOT / toolbox_registry.FOLDER
SECONDS_FILE = TESTS / "file_seconds.json"
WORKFLOW = ROOT / ".github" / "workflows" / "dev.yml"

# The pytest-xdist workers a CI job runs (its 4 CPUs; tests/conftest.py's MOST_WORKERS caps it).
WORKERS = 4
# The minutes a CI job takes before its tests start: checkout, Python, installs, collection.
JOB_START_MINUTES = 1.5
# The most minutes a CI job's estimate may take before the shard count is raised.
MOST_JOB_MINUTES = 15
# The function every walk is built by, in the module that defines it.
BUILDER = ("walked_runs", "copied_build")
# A line `pytest --durations=0` writes: "12.34s setup    tests/x/test_y.py::test_z[...]".
DURATION = re.compile(r"(\d+(?:\.\d+)?)s (setup|call|teardown)\s+(tests/\S+?\.py)::(\S+)")
# The mark naming the tests whose cases are dealt to the shards by test id (tests/conftest.py).
PER_MODEL = "per_model"
# dev.yml's pytest option giving each job its shard of the count.
SHARD_OPTION = re.compile(r"--shard \$\{\{ matrix\.shard \}\}/(\d+)")
# The repo checks `near` always runs: quick, reading no walk, and holding rules any change can
# break (no local path, no network, the standard, the registries, one way to do each thing).
CHEAP_CHECKS = ("tests/repo/test_local_paths.py", "tests/repo/test_no_planning_references.py",
                "tests/repo/test_offline_policy.py", "tests/repo/test_one_way.py",
                "tests/repo/test_standard.py", "tests/repo/test_test_registry.py",
                "tests/repo/test_toolbox_registry.py")


@dataclasses.dataclass(frozen=True)
class Measured:
    """Each test file's own seconds, and, for a file that reads a walk, the seconds its first
    test waited for the walks: both by the file's path from the repo's top, as `tests/...`; and
    `tests`, each case of a `per_model` test by its test id, `tests/...py::test[case]`."""
    own: dict[str, float]
    walk: dict[str, float]
    tests: dict[str, float] = dataclasses.field(default_factory=dict)


def read_measured() -> Measured:
    """The times SECONDS_FILE holds."""
    held = json.loads(SECONDS_FILE.read_text(encoding="utf-8"))
    return Measured(own=held["own"], walk=held["walk"], tests=held["tests"])


def test_files() -> list[str]:
    """Every test file in the repo, by its path from the repo's top."""
    return sorted(path.relative_to(ROOT).as_posix() for path in TESTS.rglob("test_*.py"))


def _is_per_model(decorator: ast.expr) -> bool:
    """Whether `decorator` is `pytest.mark.per_model`."""
    return (isinstance(decorator, ast.Attribute) and decorator.attr == PER_MODEL
            and isinstance(decorator.value, ast.Attribute) and decorator.value.attr == "mark")


@cache
def per_model_tests() -> frozenset[str]:
    """Every test the repo marks `per_model`, as `tests/...py::test`."""
    marked = set()
    for name in test_files():
        for node in _parsed(ROOT / name).body:
            if isinstance(node, ast.FunctionDef) and any(
                    _is_per_model(decorator) for decorator in node.decorator_list):
                marked.add(f"{name}::{node.name}")
    return frozenset(marked)


def test_of(case: str) -> str:
    """The test a case's id `file::test[case]` is a case of, as `file::test`."""
    return case.split("[", 1)[0]


def is_case(unit: str) -> bool:
    """Whether `unit`, a test file or a `per_model` case a plan deals, is the case, by its test
    id `file::test[case]`."""
    return "::" in unit


def shard_count() -> int:
    """The shards dev.yml splits each configuration's tests across."""
    (count,) = SHARD_OPTION.findall(WORKFLOW.read_text(encoding="utf-8"))
    return int(count)


# --- the walks each test file reads ---------------------------------------------------------


@cache
def _parsed(path: Path) -> ast.Module:
    """The module at `path`, parsed once."""
    return ast.parse(path.read_text(encoding="utf-8"))


def _module_path(name: str, beside: Path) -> Path | None:
    """The module of tests/ or tools/ `import name` reaches from a module in `beside`'s folder:
    its first part's module in that folder, else at the top of tests/, else in tests/toolbox/
    (which a test outside it puts on sys.path to reach the shared walks), else in tools/
    (pyproject.toml's pythonpath), or None."""
    first = name.split(".")[0]
    for folder in (beside.parent, TESTS, TESTS / "toolbox", TOOLS):
        path = folder / f"{first}.py"
        if path.is_file():
            return path
    return None


def _bound_name(alias: ast.alias) -> str:
    """The name an import's `alias` binds."""
    if alias.asname is None:
        return alias.name
    return alias.asname


@cache
def _names_in(path: Path) -> dict[str, tuple[Path, str] | Path]:
    """What each top-level name of the module at `path` is: a function defined there or
    imported from another test module (its module and name), or a test module imported whole."""
    names: dict[str, tuple[Path, str] | Path] = {}
    for module, statement in toolbox_registry.imported(_parsed(path)):
        source = _module_path(module, path)
        if source is None:
            continue
        for alias in statement.names:
            if isinstance(statement, ast.ImportFrom):
                names[_bound_name(alias)] = (source, alias.name)
            elif alias.name == module:
                names[_bound_name(alias)] = source
    for node in _parsed(path).body:
        if isinstance(node, ast.FunctionDef):
            names[node.name] = (path, node.name)
    return names


def _function_def(path: Path, name: str) -> tuple[Path, ast.FunctionDef] | None:
    """The function `name` names in the module at `path`, followed through its imports."""
    seen = set()
    while (path, name) not in seen:
        seen.add((path, name))
        for node in _parsed(path).body:
            if isinstance(node, ast.FunctionDef) and node.name == name:
                return path, node
        found = _names_in(path).get(name)
        if not isinstance(found, tuple):
            return None
        path, name = found
    return None


# The calls `_built_by` is reading, each a function's module, name and its parameters bound
# to the constants the call gives them, so a function calling itself is read once.
_calling: set[tuple[Path, str, tuple[tuple[str, frozenset[object]], ...]]] = set()


@cache
def _built_by(path: Path, name: str,
              bound: tuple[tuple[str, frozenset[object]], ...]) -> frozenset[str]:
    """The walks a call of function `name` of the module at `path` builds, its parameters
    bound to the constants `bound` gives each, through every call it makes."""
    found = _function_def(path, name)
    if found is None:
        return frozenset()
    where, function = found
    _calling.add((path, name, bound))
    try:
        assigned: dict[str, ast.expr] = {}
        return frozenset().union(*(_built_in(statement, where, dict(bound), assigned)
                                   for statement in function.body))
    finally:
        _calling.discard((path, name, bound))


def _built_in(node: ast.AST, path: Path, bound: dict[str, frozenset[object]],
              assigned: dict[str, ast.expr]) -> frozenset[str]:
    """The walks `node`, in the module at `path`, builds: a branch on a constant read only where
    it runs, a name assigned before read as what it was given."""
    if isinstance(node, (ast.If, ast.IfExp)):
        test = _value(node.test, bound, assigned)
        if isinstance(node, ast.If):
            body, orelse = node.body, node.orelse
        else:
            body, orelse = [node.body], [node.orelse]
        taken = {frozenset([True]): body, frozenset([False]): orelse}
        branches = taken.get(test, body + orelse)
        return frozenset().union(*(_built_in(child, path, bound, assigned)
                                   for child in [node.test, *branches]))
    found: frozenset[str] = frozenset()
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(
            node.targets[0], ast.Name):
        assigned[node.targets[0].id] = node.value
    if isinstance(node, ast.Call):
        found = _built_by_call(node, path, bound, assigned)
    return found.union(*(_built_in(child, path, bound, assigned)
                         for child in ast.iter_child_nodes(node)))


def _built_by_call(node: ast.Call, path: Path, bound: dict[str, frozenset[object]],
                   assigned: dict[str, ast.expr]) -> frozenset[str]:
    """The walks call `node` builds: BUILDER's the name it is given, another function's those
    its body builds with the constants the call gives it."""
    callee = _callee_of(node.func, path)
    if callee is None:
        return frozenset()
    callee_path, name = callee
    function = _function_def(callee_path, name)
    if function is None:
        return frozenset()
    where, definition = function
    if (where.stem, definition.name) == BUILDER:
        return _walks_named(node, bound, assigned)
    given = _bound_to(definition, node, bound, assigned)
    key = tuple(sorted(given.items(), key=lambda item: item[0]))
    if (callee_path, name, key) in _calling:
        return frozenset()
    return _built_by(callee_path, name, key)


def _walks_named(node: ast.Call, bound: dict[str, frozenset[object]],
                 assigned: dict[str, ast.expr]) -> frozenset[str]:
    """The registered walks BUILDER's call `node` may build: those its second argument names."""
    if len(node.args) < 2:
        return frozenset()
    names = _value(node.args[1], bound, assigned)
    if names is None:
        return frozenset()
    return frozenset(name for name in names if name in test_registry.WALKS)


def _callee_of(func: ast.expr, path: Path) -> tuple[Path, str] | None:
    """The module and name of the test-module function `func` calls, or None."""
    if isinstance(func, ast.Name):
        return path, func.id
    if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
        module = _names_in(path).get(func.value.id)
        if isinstance(module, Path):
            return module, func.attr
    return None


def _bound_to(function: ast.FunctionDef, node: ast.Call, bound: dict[str, frozenset[object]],
              assigned: dict[str, ast.expr]) -> dict[str, frozenset[object]]:
    """The constants call `node` gives `function`'s parameters, a default where it gives none:
    those it can read."""
    arguments = function.args
    positional = [*arguments.posonlyargs, *arguments.args]
    defaults = dict(zip([argument.arg for argument in positional][
        len(positional) - len(arguments.defaults):], arguments.defaults))
    defaults |= {argument.arg: default for argument, default
                 in zip(arguments.kwonlyargs, arguments.kw_defaults) if default is not None}
    given = {name: _value(default, {}, {}) for name, default in defaults.items()}
    for parameter, argument in zip(positional, node.args):
        if not isinstance(argument, ast.Starred):
            given[parameter.arg] = _value(argument, bound, assigned)
    for keyword in node.keywords:
        if keyword.arg is not None:
            given[keyword.arg] = _value(keyword.value, bound, assigned)
    return {name: values for name, values in given.items() if values is not None}


def _value(node: ast.expr, bound: dict[str, frozenset[object]],
           assigned: dict[str, ast.expr]) -> frozenset[object] | None:
    """The constants `node` may be: a constant, a bound parameter, a name assigned one, or
    either branch of a conditional; None where it can't be read."""
    if isinstance(node, ast.Constant):
        return frozenset([node.value])
    if isinstance(node, ast.Name) and node.id in bound:
        return bound[node.id]
    if isinstance(node, ast.Name) and node.id in assigned:
        return _value(assigned[node.id], bound, {})
    if isinstance(node, ast.IfExp):
        test = _value(node.test, bound, assigned)
        if test in ({True}, {False}):
            return _value(node.body if test == {True} else node.orelse, bound, assigned)
        body, orelse = _value(node.body, bound, assigned), _value(node.orelse, bound, assigned)
        return None if body is None or orelse is None else body | orelse
    return None


# Each module `_may_build` has read, and whether it may build a walk.
_may_build_found: dict[Path, bool] = {}


def _may_build(path: Path) -> bool:
    """Whether the module at `path` is BUILDER's or imports, directly or through other modules
    of tests/ and tools/, the one that is: read from its imports alone, so only the modules
    that may build are traced."""
    if path not in _may_build_found:
        _may_build_found[path] = path.stem == BUILDER[0]  # what an import cycle reads
        imported = (_module_path(name, path)
                    for name, _statement in toolbox_registry.imported(_parsed(path)))
        _may_build_found[path] |= any(module is not None and _may_build(module)
                                      for module in imported)
    return _may_build_found[path]


def walks_read(files: list[str]) -> dict[str, frozenset[str]]:
    """Each of `files`, by its path from the repo's top, with the registered walks its tests
    read, built by it or by a walk it reads: none for a file that reads no walk."""
    return {name: _built_in(_parsed(ROOT / name), ROOT / name, {}, {})
            if _may_build(ROOT / name) else frozenset() for name in files}


def groups_of(walks: dict[str, frozenset[str]]) -> list[list[str]]:
    """The files of `walks`, each with every file that shares a walk with it, directly or
    through another file: each group's files sorted, the groups by their first file."""
    group_of = {name: {name} for name in walks}
    reader_of: dict[str, str] = {}
    for name in sorted(walks):
        for walk in sorted(walks[name]):
            other = reader_of.setdefault(walk, name)
            if group_of[other] is not group_of[name]:
                merged = group_of[other] | group_of[name]
                for member in merged:
                    group_of[member] = merged
    unique = {id(group): group for group in group_of.values()}
    return sorted((sorted(group) for group in unique.values()), key=lambda group: group[0])


# --- the shards -----------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Group:
    """Files that go to one shard together, and their seconds on one CI job: `walk`, their
    walks built once; `own`, each file's own tests; and `waits`, how long each file's first
    test waits for the walks it reads."""
    files: list[str]
    walk: float
    own: dict[str, float]
    waits: dict[str, float]

    @property
    def seconds(self) -> float:
        """The worker-seconds the group takes: its walks once, then each file's tests."""
        return self.walk + sum(self.own.values())

    def on_its_worker(self, name: str) -> float:
        """The seconds file `name` holds the one worker it runs on: its wait, then its tests."""
        return self.waits[name] + self.own[name]

    @property
    def longest(self) -> float:
        """The seconds its slowest file holds its worker."""
        return max(self.on_its_worker(name) for name in self.files)


def timed_groups(times: Measured, walks: dict[str, frozenset[str]],
                 cases: Iterable[str] = ()) -> list[Group]:
    """The groups of `walks`' files with their times, then each of `cases` (the ids of a
    `per_model` test's cases) a group of its own. A file `times` doesn't hold counts as its
    median file, a case as its median case of `cases`, and a walk-reading file with no measured
    wait waits as long as the longest measured wait of a file reading the same walks, or else
    its group's walk."""
    known = [times.own[name] for name in walks if name in times.own]
    unmeasured = statistics.median(known) if known else 1.0
    groups = []
    for files in groups_of(walks):
        walk = max(times.walk.get(name, 0.0) for name in files)
        groups.append(Group(files=files, walk=walk,
                            own={name: times.own.get(name, unmeasured) for name in files},
                            waits={name: _wait_of(name, files, walk, times, walks)
                                   for name in files}))
    cases = sorted(set(cases))
    timed = [times.tests[case] for case in cases if case in times.tests]
    typical = statistics.median(timed) if timed else unmeasured
    groups.extend(Group(files=[case], walk=0.0, own={case: times.tests.get(case, typical)},
                        waits={case: 0.0}) for case in cases)
    return groups


def _wait_of(name: str, files: list[str], walk: float, times: Measured,
             walks: dict[str, frozenset[str]]) -> float:
    """The seconds file `name`'s first test waits for its walks, `files` its group and `walk`
    the group's walk: none for a file reading no walk, else its measured wait, else the longest
    measured wait of a file of its group reading the same walks, else `walk`."""
    if not walks[name]:
        return 0.0
    if name in times.walk:
        return times.walk[name]
    alike = [times.walk[other] for other in files
             if other in times.walk and walks[other] == walks[name]]
    return max(alike, default=walk)


def job_minutes(groups: list[Group]) -> float:
    """A CI job's estimated minutes for `groups`: its start, then its WORKERS workers' share of
    the work, or its slowest file's wait and tests where they take longer (the job starts the
    slowest files first: `Plan.order`)."""
    work = sum(group.seconds for group in groups) / WORKERS
    longest = max((group.longest for group in groups), default=0.0)
    return JOB_START_MINUTES + max(work, longest) / 60


@dataclasses.dataclass(frozen=True)
class Plan:
    """Each test file's shard, 1 to `count`, and each `per_model` case's by its test id, and
    the groups in each."""
    count: int
    groups: list[Group]
    shard: dict[str, int]

    def groups_in(self, shard: int) -> list[Group]:
        """Shard `shard`'s groups, the slowest first."""
        return sorted((group for group in self.groups if self.shard[group.files[0]] == shard),
                      key=lambda group: (-group.seconds, group.files[0]))

    def order(self) -> list[str]:
        """Every file, the one holding its worker longest first (by name where two take as
        long): the order a job hands its files to its workers, so the slowest start first."""
        held = {}
        for group in self.groups:
            held |= {name: group.on_its_worker(name) for name in group.files}
        return sorted(held, key=lambda name: (-held[name], name))


def plan_of(groups: list[Group], count: int) -> Plan:
    """`groups` in `count` shards: the slowest group first, each to the shard whose estimated
    minutes (`job_minutes`) are least with it, the lowest number where two tie."""
    shards: list[list[Group]] = [[] for _ in range(count)]
    for group in sorted(groups, key=lambda group: (-max(group.seconds / WORKERS,
                                                         group.longest), group.files[0])):
        best = min(range(count), key=lambda at: (job_minutes([*shards[at], group]), at))
        shards[best].append(group)
    shard = {}
    for at, held in enumerate(shards, start=1):
        for group in held:
            shard |= dict.fromkeys(group.files, at)
    return Plan(count=count, groups=groups, shard=shard)


def repo_plan(files: list[str], count: int, cases: Iterable[str] = ()) -> Plan:
    """`files` and `cases` (the ids of `per_model` cases) in `count` shards, by SECONDS_FILE's
    times and the walks each file reads."""
    return plan_of(timed_groups(read_measured(), walks_read(files), cases), count)


def slow_plan_message(plan: Plan) -> str:
    """Why `plan`'s slowest job takes too long, or "" where each fits in MOST_JOB_MINUTES."""
    minutes = {shard: job_minutes(plan.groups_in(shard))
               for shard in range(1, plan.count + 1)}
    slowest = max(minutes, key=lambda shard: (minutes[shard], -shard))
    if minutes[slowest] <= MOST_JOB_MINUTES:
        return ""
    alone = max((job_minutes([group]) for group in plan.groups), default=0.0)
    message = (f"CI's shard {slowest} of {plan.count} takes about {minutes[slowest]:.1f} "
               f"minutes, more than {MOST_JOB_MINUTES}: raise the shard count in "
               ".github/workflows/dev.yml (its matrix's shards and `--shard I/K`) until "
               "`tools/run_tests.py plan` gives each job no more.")
    if alone > MOST_JOB_MINUTES:
        message += (f" Its slowest group takes about {alone:.1f} minutes on a job of its own, "
                    "which no count shortens: its walks or its files are split first.")
    return message


# --- CI's times -----------------------------------------------------------------------------


def seconds_in(log: str, walks: dict[str, frozenset[str]],
               marked: frozenset[str] = frozenset()) -> Measured:
    """Each test file's own seconds and walk in one job's `--durations` lines: the sum of its
    tests' set-ups, calls and tear-downs, a walk-reading file's longest set-up taken out as its
    walk; and each case of a `marked` test (as `file::test`) by its test id, apart."""
    lines: dict[str, list[tuple[str, float]]] = defaultdict(list)
    tests: dict[str, float] = defaultdict(float)
    for found in DURATION.finditer(log):
        case = f"{found.group(3)}::{found.group(4)}"
        if test_of(case) in marked:
            tests[case] += float(found.group(1))
        else:
            lines[found.group(3)].append((found.group(2), float(found.group(1))))
    own, walk = {}, {}
    for name, timed in lines.items():
        total = sum(seconds for _, seconds in timed)
        if walks.get(name):
            walk[name] = max((seconds for phase, seconds in timed if phase == "setup"),
                             default=0.0)
        own[name] = total - walk.get(name, 0.0)
    return Measured(own=own, walk=walk, tests=dict(tests))


def measured_from(logs: list[str], walks: dict[str, frozenset[str]], before: Measured,
                  marked: frozenset[str] = frozenset()) -> Measured:
    """The times of `walks`' files and of the `marked` tests' cases from the `logs`' text,
    each the most any log gave: a file or case no log reached keeping its times from
    `before`, a case only while its test is marked."""
    found = Measured(own={}, walk={})
    for log in logs:
        one = seconds_in(log, walks, marked)
        for held, given in ((found.own, one.own), (found.walk, one.walk),
                            (found.tests, one.tests)):
            for name, seconds in given.items():
                held[name] = max(held.get(name, 0.0), seconds)
    times = Measured(own={}, walk={}, tests={})
    for case in sorted({*found.tests, *before.tests}):
        if case in found.tests or test_of(case) in marked:
            times.tests[case] = round(found.tests.get(case, before.tests.get(case, 0.0)), 1)
    for name in sorted(walks):
        source = found if name in found.own else before
        if name in source.own:
            times.own[name] = round(source.own[name], 1)
        if name in source.walk and walks[name]:
            times.walk[name] = round(source.walk[name], 1)
    return times


def write_measured(logs: list[Path]) -> None:
    """Rewrite SECONDS_FILE from `logs`, for every test file the repo holds."""
    before = read_measured() if SECONDS_FILE.exists() else Measured(own={}, walk={})
    times = measured_from([log.read_text(encoding="utf-8", errors="replace") for log in logs],
                          walks_read(test_files()), before, per_model_tests())
    held = {"own": times.own, "walk": times.walk, "tests": times.tests}
    SECONDS_FILE.write_text(json.dumps(held, ensure_ascii=False, indent=1) + "\n",
                            encoding="utf-8", newline="\n")


def plan_lines(count: int) -> Iterator[str]:
    """Each shard's estimated CI minutes, its groups and their files, as `plan` prints them,
    then why the plan is too slow, where it is. The `per_model` cases are those SECONDS_FILE
    times, as a job collects its cases only once it runs."""
    marked = per_model_tests()
    cases = [case for case in read_measured().tests if test_of(case) in marked]
    plan = repo_plan(test_files(), count, cases)
    for shard in range(1, count + 1):
        here = plan.groups_in(shard)
        work = sum(group.seconds for group in here)
        cases_here = sum(is_case(group.files[0]) for group in here)
        files_here = sum(len(group.files) for group in here) - cases_here
        yield (f"shard {shard}: about {job_minutes(here):.1f} min on CI "
               f"({work / 60:.1f} worker-min), {files_here} files, {cases_here} cases")
        for group in here:
            if len(group.files) > 1 or group.walk:
                yield f"  group {group.seconds:7.1f} s, its walks {group.walk:.1f} s once:"
                yield from (f"    {group.own[name]:7.1f} s  {name} (waits "
                            f"{group.waits[name]:.1f} s)" for name in group.files)
            else:
                yield f"  {group.seconds:9.1f} s  {group.files[0]}"
    message = slow_plan_message(plan)
    if message:
        yield message


# --- CI's run history -----------------------------------------------------------------------

# The folder `history` rewrites, dev-only like usage/, and its two files.
HISTORY = ROOT / "ci-history"
RUNS_NAME = "runs.csv"
REPORT_NAME = "report.html"
# runs.csv's columns, one row per run and job.
HISTORY_COLUMNS = ("run", "commit", "date", "configuration", "shard", "wall_minutes",
                   "conclusion", "planned_minutes", "slowest_file", "walk_wait")
# dev.yml's `timeout-minutes`: GitHub cancels a job that runs this long.
LIMIT_MINUTES = 30
# What a job's log says where GitHub stopped it at the limit.
AT_THE_LIMIT = "exceeded the maximum execution time"
STOPPED = "cancelled at the limit"
# A job's name in dev.yml, "EDA Helper (Python 3.12, requirements.txt, shard 1)": its
# configuration and, once the jobs were sharded, its shard.
JOB_NAME = re.compile(r"\((Python [^,()]+, [^,()]+)(?:, shard (\d+))?\)")


def _job_minutes_of(job: dict[str, object]) -> float | None:
    """The minutes `job`, as `gh run view --json jobs` lists it, ran from start to end, or None
    where it holds no times."""
    if not job.get("startedAt") or not job.get("completedAt"):
        return None
    start = datetime.fromisoformat(str(job["startedAt"]))
    return (datetime.fromisoformat(str(job["completedAt"])) - start).total_seconds() / 60


def planned_at(commit: str, walks: dict[str, frozenset[str]]) -> dict[int, float]:
    """Each shard's estimated minutes (`job_minutes`) at `commit`, planned from the seconds file
    and shard count it held: `walks` the walks each test file reads today, and a file gone
    since that waited on a walk read a walk of its own. Empty at a commit the repo doesn't hold
    or before the seconds file; an early seconds file is one file's seconds each."""
    seconds_text = git(ROOT, "show", f"{commit}:{SECONDS_FILE.relative_to(ROOT).as_posix()}")
    if not seconds_text:
        return {}
    seconds = json.loads(seconds_text)
    if "own" not in seconds:
        seconds = {"own": seconds}
    times = Measured(own=seconds["own"], walk=seconds.get("walk", {}),
                     tests=seconds.get("tests", {}))
    found = SHARD_OPTION.search(git(ROOT, "show",
                                    f"{commit}:{WORKFLOW.relative_to(ROOT).as_posix()}"))
    count = int(found.group(1)) if found else 1
    files: dict[str, frozenset[str]] = {}
    for name in times.own:
        if name in walks:
            files[name] = walks[name]
        elif name in times.walk:
            files[name] = frozenset({name})
        else:
            files[name] = frozenset()
    plan = plan_of(timed_groups(times, files, times.tests), count)
    return {shard: job_minutes(plan.groups_in(shard)) for shard in range(1, count + 1)}


def _csv_number(value: float | None) -> str:
    """`value` as runs.csv holds it: one decimal place, empty for none."""
    if value is None:
        return ""
    return f"{value:.1f}"


def _number_or_none(value: str) -> float | None:
    """A number runs.csv holds, None where its cell is empty."""
    if not value:
        return None
    return float(value)


def _shard_number(shard: str) -> int:
    """A job's shard as a number, 0 for a job of no shard."""
    if not shard:
        return 0
    return int(shard)


def job_row(run: dict[str, object], job: dict[str, object], log: str,
            planned: dict[int, float]) -> dict[str, str]:
    """runs.csv's row of `job` in `run`, read from `run.json` and the job's `log`, `planned`
    the shards' minutes at the run's commit. The slowest file is the one whose `--durations`
    lines add to the most seconds; the walk wait is the longest set-up, a file's first test
    waiting for the walks it reads. Nothing of the runner is kept."""
    named = JOB_NAME.search(str(job["name"]))
    configuration, shard = "", ""
    if named:
        configuration = named.group(1)
        if named.group(2):
            shard = named.group(2)
    wall = _job_minutes_of(job)
    conclusion = ""
    for field in ("conclusion", "status"):
        if job.get(field):
            conclusion = str(job[field])
            break
    if AT_THE_LIMIT in log or (conclusion == "cancelled" and wall is not None
                               and wall >= LIMIT_MINUTES):
        conclusion = STOPPED
    whole = seconds_in(log, {}).own
    slowest = max(whole, key=lambda name: (whole[name], name)) if whole else ""
    setups = [float(found.group(1)) for found in DURATION.finditer(log)
              if found.group(2) == "setup"]
    longest_setup = max(setups) if setups else None
    # An unsharded job ran the whole plan, its one shard.
    planned_shard = 1
    if shard:
        planned_shard = int(shard)
    return {"run": str(run["databaseId"]), "commit": str(run["headSha"]),
            "date": str(run["createdAt"]), "configuration": configuration, "shard": shard,
            "wall_minutes": _csv_number(wall), "conclusion": conclusion,
            "planned_minutes": _csv_number(planned.get(planned_shard)),
            "slowest_file": slowest, "walk_wait": _csv_number(longest_setup)}


def runs_in(folder: Path) -> list[dict[str, str]]:
    """runs.csv's rows of every run the download step left in `folder`: `<run>/run.json` and
    `<run>/<job>.log`."""
    walks = walks_read(test_files())
    planned: dict[str, dict[int, float]] = {}
    rows = []
    for run_folder in sorted(path.parent for path in folder.glob("*/run.json")):
        run = json.loads((run_folder / "run.json").read_text(encoding="utf-8"))
        commit = str(run["headSha"])
        if commit not in planned:
            planned[commit] = planned_at(commit, walks)
        for job in run["jobs"]:
            log = run_folder / f"{job['databaseId']}.log"
            text = log.read_text(encoding="utf-8", errors="replace") if log.is_file() else ""
            rows.append(job_row(run, job, text, planned[commit]))
    return rows


def read_history(path: Path) -> list[dict[str, str]]:
    """runs.csv's rows at `path`, none where it isn't."""
    if not path.is_file():
        return []
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def write_history(folder: Path, out: Path) -> None:
    """Rewrite `out`'s runs.csv and report.html, whole, from the runs in `folder`, keeping the
    rows runs.csv held of each run `folder` no longer holds."""
    fresh_rows = runs_in(folder)
    fresh_runs = {row["run"] for row in fresh_rows}
    kept_rows = [row for row in read_history(out / RUNS_NAME) if row["run"] not in fresh_runs]
    rows = sorted([*kept_rows, *fresh_rows],
                  key=lambda row: (row["date"], int(row["run"]), row["configuration"],
                                   _shard_number(row["shard"])))
    out.mkdir(parents=True, exist_ok=True)
    with (out / RUNS_NAME).open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, HISTORY_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (out / REPORT_NAME).write_text(history_page(rows), encoding="utf-8", newline="\n")


# The page's charts: their width, the labels' column, a job's row and the gap below the axis
# for its labels.
CHART_WIDTH, LABEL_WIDTH, ROW_HEIGHT, AXIS_HEIGHT = 760, 270, 16, 22
# The space above a chart's first mark, a text's baseline below its row's top or its tick,
# the gap between a text and what it labels, and the trend chart's height.
CHART_TOP, TEXT_DROP, TEXT_GAP, TREND_HEIGHT = 6, 11, 5, 220
# The minutes between a chart's grid lines.
GRID_MINUTES = 5
HISTORY_CSS = """\
.jobs{display:block;width:100%;max-width:760px;height:auto;margin:8px 0}
.jobs .bar{fill:var(--primary-fill);stroke:var(--axis)} .jobs .bar.stopped{fill:var(--flagged)}
.jobs .planned{stroke:var(--text);stroke-width:2}
.jobs .limit{stroke:var(--limit);stroke-width:1.5;stroke-dasharray:6 3}
.jobs .target{stroke:var(--reference);stroke-width:1.5}
.jobs .grid{stroke:var(--grid)} .jobs .trend{fill:none;stroke:var(--axis);stroke-width:1.5}
.jobs .point{fill:var(--reference)} .jobs .point.stopped{fill:var(--flagged)}
.jobs text{fill:var(--text);font-size:11px} .jobs text.tick{fill:var(--text-muted)}"""


@dataclasses.dataclass(frozen=True)
class MinuteScale:
    """A chart's minutes axis: 0 minutes drawn at `start` and `minutes` at `end`, across or
    up the chart."""

    start: float
    end: float
    minutes: float

    def at(self, minutes: float) -> float:
        return self.start + (self.end - self.start) * minutes / self.minutes

    def lines(self) -> Iterator[tuple[float, str]]:
        """The minutes of each line the axis draws, and its class: the grid, the target and
        the limit."""
        for minutes in range(0, int(self.minutes) + 1, GRID_MINUTES):
            yield minutes, "grid"
        yield MOST_JOB_MINUTES, "target"
        yield LIMIT_MINUTES, "limit"


def _longest_minutes(rows: list[dict[str, str]]) -> float:
    """The minutes every chart's axis runs to: past the limit, and past the longest job."""
    longest = float(LIMIT_MINUTES + GRID_MINUTES)
    for row in rows:
        for column in ("wall_minutes", "planned_minutes"):
            minutes = _number_or_none(row[column])
            if minutes is not None:
                longest = max(longest, minutes)
    return GRID_MINUTES * math.ceil(longest / GRID_MINUTES)


def _svg(marks: list[str], height: float) -> str:
    return (f'<svg class="jobs" role="img" viewBox="0 0 {CHART_WIDTH} {height}" '
            f'width="{CHART_WIDTH}" height="{height}">{"".join(marks)}</svg>')


def _run_chart(jobs: list[dict[str, str]], longest: float) -> str:
    """One run's jobs as bars of their minutes, each with a tick at its planned minutes,
    against the target and the limit."""
    from eda_helper import page, text

    across = MinuteScale(LABEL_WIDTH, CHART_WIDTH - 60, longest)
    bottom = CHART_TOP + ROW_HEIGHT * len(jobs)
    marks = []
    for minutes, kind in across.lines():
        x = across.at(minutes)
        marks.append(f'<line class="{kind}" x1="{x:.1f}" y1="2" x2="{x:.1f}" y2="{bottom}"/>')
        if kind == "grid":
            marks.append(f'<text class="tick" x="{x:.1f}" y="{bottom + TEXT_DROP + 3}" '
                         f'text-anchor="middle">{minutes}</text>')
    for at, row in enumerate(jobs):
        top = CHART_TOP + ROW_HEIGHT * at
        label = row["configuration"]
        if row["shard"]:
            label = f"{label}, shard {row['shard']}"
        marks.append(f'<text x="{across.start - TEXT_GAP}" y="{top + TEXT_DROP}" '
                     f'text-anchor="end">{page.escaped_text(label)}</text>')
        wall = _number_or_none(row["wall_minutes"])
        if wall is not None:
            end = across.at(wall)
            kind = "bar stopped" if row["conclusion"] == STOPPED else "bar"
            said = f"{text.duration_text(wall, 'minute')}, {row['conclusion']}"
            marks.append(f'<rect class="{kind}" x="{across.start}" y="{top + 2}" '
                         f'width="{end - across.start:.1f}" height="{ROW_HEIGHT - 4}"/>'
                         f'<text x="{end + TEXT_GAP:.1f}" y="{top + TEXT_DROP}">'
                         f"{page.escaped_text(said)}</text>")
        planned = _number_or_none(row["planned_minutes"])
        if planned is not None:
            x = across.at(planned)
            marks.append(f'<line class="planned" x1="{x:.1f}" y1="{top + 1}" x2="{x:.1f}" '
                         f'y2="{top + ROW_HEIGHT - 1}"/>')
    return _svg(marks, bottom + AXIS_HEIGHT)


def _slowest_job(jobs: list[dict[str, str]]) -> tuple[float, str]:
    """The minutes and conclusion of the longest of a run's `jobs`; 0 minutes where none
    holds its minutes."""
    slowest = (0.0, "")
    for row in jobs:
        wall = _number_or_none(row["wall_minutes"])
        if wall is not None and wall > slowest[0]:
            slowest = (wall, row["conclusion"])
    return slowest


def _date_of(jobs: list[dict[str, str]]) -> str:
    """The day a run's `jobs` ran."""
    return jobs[0]["date"][:10]


def _trend_chart(runs: list[tuple[str, list[dict[str, str]]]], longest: float) -> str:
    """The slowest job of each run, oldest first, against the target and the limit."""
    left, right = 40, CHART_WIDTH - 20
    bottom = CHART_TOP + TREND_HEIGHT
    up = MinuteScale(bottom, CHART_TOP, longest)
    marks = []
    for minutes, kind in up.lines():
        y = up.at(minutes)
        marks.append(f'<line class="{kind}" x1="{left}" y1="{y:.1f}" x2="{right}" '
                     f'y2="{y:.1f}"/>')
        if kind == "grid":
            marks.append(f'<text class="tick" x="{left - TEXT_GAP}" y="{y + 4:.1f}" '
                         f'text-anchor="end">{minutes}</text>')
    step = (right - left) / max(len(runs) - 1, 1)
    points = []
    for at, (_, jobs) in enumerate(runs):
        wall, conclusion = _slowest_job(jobs)
        x, y = left + step * at, up.at(wall)
        points.append(f"{x:.1f},{y:.1f}")
        kind = "point stopped" if conclusion == STOPPED else "point"
        marks.append(f'<circle class="{kind}" cx="{x:.1f}" cy="{y:.1f}" r="3"/>')
    if runs:
        marks.insert(0, f'<polyline class="trend" points="{" ".join(points)}"/>')
        for at in sorted({0, len(runs) - 1}):
            marks.append(f'<text class="tick" x="{left + step * at:.1f}" '
                         f'y="{bottom + TEXT_DROP + 5}" text-anchor="middle">'
                         f"{_date_of(runs[at][1])}</text>")
    return _svg(marks, bottom + AXIS_HEIGHT + 4)


def _run_charts(runs: list[tuple[str, list[dict[str, str]]]], longest: float) -> str:
    """Each run's jobs as one captioned chart, newest first."""
    from eda_helper import page

    charts = []
    for run, jobs in reversed(runs):
        stopped = sum(row["conclusion"] == STOPPED for row in jobs)
        caption = (f"Run {run}, {jobs[0]['date'][:16].replace('T', ' ')} UTC, commit "
                   f"{jobs[0]['commit'][:7]}: {len(jobs)} jobs, {stopped} {STOPPED}")
        charts.append(f'<figure><figcaption>{page.escaped_text(caption)}</figcaption>'
                      f"{_run_chart(jobs, longest)}</figure>")
    return "".join(charts)


def _holders_table(rows: list[dict[str, str]]) -> str:
    """The table of each shard's slowest files, with how many jobs each held and the longest
    walk wait among them."""
    import pandas as pd

    from eda_helper import page

    waits_by_shard_and_file: dict[tuple[str, str], list[float]] = defaultdict(list)
    for row in rows:
        if row["slowest_file"]:
            wait = _number_or_none(row["walk_wait"])
            if wait is None:
                wait = 0.0
            waits_by_shard_and_file[row["shard"], row["slowest_file"]].append(wait)
    holders = []
    for (shard, name), waits in sorted(waits_by_shard_and_file.items(), key=lambda item: (
            _shard_number(item[0][0]), -len(item[1]), item[0][1])):
        shown_shard = shard
        if not shard:
            shown_shard = "none"
        holders.append([shown_shard, name, len(waits), max(waits)])
    return page.data_table(pd.DataFrame(
        holders, columns=["Shard", "Slowest file", "Jobs", "Longest walk wait (s)"]))


def _every_job_table(rows: list[dict[str, str]]) -> str:
    """runs.csv's every row as a table, its number columns read as numbers."""
    import pandas as pd

    from eda_helper import page

    every_row = pd.DataFrame(rows, columns=list(HISTORY_COLUMNS))
    for column in ("shard", "wall_minutes", "planned_minutes", "walk_wait"):
        every_row[column] = pd.to_numeric(every_row[column].replace("", math.nan))
    return page.data_table(every_row)


def history_page(rows: list[dict[str, str]]) -> str:
    """report.html, drawn from runs.csv's `rows` alone: each run's jobs against the limit and
    the target, planned beside actual; the slowest job's trend across runs; and the files and
    walk waits holding each shard longest."""
    from eda_helper import page

    longest = _longest_minutes(rows)
    by_run: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        by_run[row["run"]].append(row)
    runs = sorted(by_run.items(), key=lambda item: (item[1][0]["date"], int(item[0])))
    chart_key = ("<p class=\"muted\">Minutes from each job's start to its end. The solid "
                 f"line is the {MOST_JOB_MINUTES}-minute target a plan keeps each job to, the "
                 f"dashed one the {LIMIT_MINUTES}-minute limit GitHub stops a job at; a job "
                 "stopped there is drawn in orange, and the dark tick on a bar is the minutes "
                 "the plan at that commit's seconds gave its shard.</p>")
    holders_key = ("<p class=\"muted\">Each job's slowest file, by its tests' seconds, "
                   "counted by shard; the walk wait is the longest set-up in those jobs, a "
                   "file's first test waiting for the walks it reads.</p>")
    sections = [
        ("trend", "The slowest job of each run",
         f"{chart_key}{_trend_chart(runs, longest)}"),
        ("runs", "Each run's jobs", _run_charts(runs, longest)),
        ("holders", "What holds each shard longest", f"{holders_key}{_holders_table(rows)}"),
        ("every-job", "Every job",
         page.collapsed(f"runs.csv's {len(rows)} rows", _every_job_table(rows))),
    ]
    dates = ""
    if runs:
        dates = f"{_date_of(runs[0][1])} to {_date_of(runs[-1][1])}"
    body = ("<header><h1>CI's run history</h1><p class=\"muted\">"
            f"{len(runs)} runs of dev's CI, {page.escaped_text(dates)}, from "
            "tools/run_tests.py history.</p></header>\n<main>"
            f"{page.article(sections)}</main>")
    return page.page("CI's run history", body, [HISTORY_CSS], [])


# --- the levels -----------------------------------------------------------------------------


def changed_since(base: str, root: Path = ROOT) -> list[str]:
    """The files of the git repo at `root` changed since `base` (from where the working tree's
    branch left it) and the untracked ones, by their paths from its top."""
    diff = git(root, "diff", "--name-only", "-z", "--merge-base", base)
    untracked = git(root, "ls-files", "-z", "--others", "--exclude-standard")
    return sorted(set(filter(None, (diff + "\0" + untracked).split("\0"))))


def _toolbox_imports(tree: ast.Module, modules: set[str]) -> set[str]:
    """The Toolbox modules a module imports by the Toolbox's name, the package itself as
    `__init__`."""
    found = set()
    for name, statement in toolbox_registry.imported(tree):
        parts = name.split(".")
        if parts[0] != toolbox_registry.FOLDER:
            continue
        if len(parts) > 1:
            found.add(parts[1])
        elif isinstance(statement, ast.ImportFrom):
            found |= {alias.name if alias.name in modules else "__init__"
                      for alias in statement.names}
        else:
            found.add("__init__")
    return found & modules


def _toolbox_graph() -> dict[str, set[str]]:
    """Each Toolbox module, with the Toolbox modules it imports."""
    modules = {path.stem for path in TOOLBOX.glob("*.py")}
    graph = {}
    for path in TOOLBOX.glob("*.py"):
        tree = _parsed(path)
        found = _toolbox_imports(tree, modules)
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.level == 1:
                found |= ({alias.name for alias in node.names} if node.module is None
                          else {node.module.split(".")[0]})
        graph[path.stem] = found & modules
    return graph


def _side_graph(modules: set[str]) -> dict[str, tuple[set[str], set[str]]]:
    """Each module of tests/ and tools/, by its path from the repo's top, with the Toolbox
    modules it imports and the modules of tests/ and tools/ it imports, each found in its own
    folder, else in tests/, else in tools/ (pyproject.toml's pythonpath)."""
    graph = {}
    for path in [*TESTS.rglob("*.py"), *TOOLS.glob("*.py")]:
        tree = _parsed(path)
        helpers = set()
        for name, _statement in toolbox_registry.imported(tree):
            helper = _module_path(name, path)
            if helper is not None:
                helpers.add(helper.relative_to(ROOT).as_posix())
        graph[path.relative_to(ROOT).as_posix()] = (_toolbox_imports(tree, modules), helpers)
    return graph


def _reached(changed: set[str]) -> set[str]:
    """The modules of tests/ and tools/ the import graph reaches from `changed`."""
    toolbox = _toolbox_graph()
    touched = {Path(name).stem for name in changed
               if name.startswith(f"{toolbox_registry.FOLDER}/") and name.endswith(".py")}
    while True:
        more = {module for module, found in toolbox.items() if found & touched} - touched
        if not more:
            break
        touched |= more
    side = _side_graph(set(toolbox))
    reached = set(side) & changed
    while True:
        more = {name for name, (modules, helpers) in side.items()
                if modules & touched or helpers & reached} - reached
        if not more:
            break
        reached |= more
    return reached


def near_files(changed: Iterable[str]) -> list[str]:
    """The test files near `changed`, the files changed by their paths from the repo's top:
    those the import graph reaches, the registry's tests of a changed non-Python Toolbox file
    and CHEAP_CHECKS, less every file that reads a walk and those `standard` leaves out."""
    changed = set(changed)
    picked = _reached(changed) | set(CHEAP_CHECKS)
    for name in changed:
        folder, _, file = name.partition("/")
        if folder == toolbox_registry.FOLDER and not file.endswith(".py"):
            picked |= set(test_registry.NON_PYTHON_TESTS.get(file, ()))
    picked = sorted(picked & set(test_files()))
    walks = walks_read(picked)
    return [name for name in picked
            if not walks[name] and name not in test_registry.LEFT_OUT_OF_STANDARD_FILES]


def files_at(level: str, changed: Iterable[str] = ()) -> list[str]:
    """The test files `level` runs, `changed` the files `near` starts from."""
    if level not in test_registry.LEVELS:
        raise ValueError(f"No level is named {level!r}: the levels are {test_registry.LEVELS}.")
    if level == "near":
        return near_files(changed)
    files = test_files()
    if level == "full":
        return files
    walks = walks_read(files)
    small = test_registry.walks_in(level)
    return [name for name in files if walks[name] <= small
            and name not in test_registry.LEFT_OUT_OF_STANDARD_FILES]


def pytest_arguments(level: str, changed: Iterable[str] = ()) -> list[str]:
    """The pytest arguments that run `level`'s tests, `changed` the files `near` starts from."""
    if level == "full":
        return ["--full"]
    if level == "near":
        return files_at(level, changed)
    marks = " and ".join(f"not {mark}" for mark in test_registry.LEFT_OUT_OF_STANDARD_MARKS)
    return ["--full", "-m", marks, *files_at(level)]


def run_level(level: str, changed: Iterable[str] = ()) -> int:
    """Run `level`'s tests from the repo's top, `changed` the files `near` starts from: pytest's
    exit code."""
    os.chdir(ROOT)
    return int(pytest.main(pytest_arguments(level, changed)))


def main(arguments: list[str]) -> int:
    """`near [base]`, `standard` or `full`, each running its tests; `plan [shards]`;
    `measure <log>...`; or `history <folder>`."""
    if not arguments:
        print(__doc__)
        return 2
    entry, given = arguments[0], arguments[1:]
    if entry == "near" and len(given) <= 1:
        base = "HEAD"
        if given:
            base = given[0]
        return run_level(entry, changed_since(base))
    if entry in test_registry.LEVELS and entry != "near" and not given:
        return run_level(entry)
    if entry == "plan" and len(given) <= 1:
        print("\n".join(plan_lines(int(given[0]) if given else shard_count())))
    elif entry == "measure" and given:
        write_measured([Path(argument) for argument in given])
    elif entry == "history" and len(given) == 1:
        write_history(Path(given[0]), HISTORY)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
