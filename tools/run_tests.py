"""The tests, run at three levels, and CI's shards: one script, with an entry for each use.

    .venv/Scripts/python tools/run_tests.py near [base]            # the tests near a change
    .venv/Scripts/python tools/run_tests.py standard               # all but the full-size walks
    .venv/Scripts/python tools/run_tests.py full                   # every test
    .venv/Scripts/python tools/run_tests.py nightly                # what `standard` leaves out
    .venv/Scripts/python tools/run_tests.py scaling                # the scaling tests, no CI's
    .venv/Scripts/python tools/run_tests.py plan [shards]          # each push shard's files
    .venv/Scripts/python tools/run_tests.py plan nightly [shards]  # each nightly shard's files
    .venv/Scripts/python tools/run_tests.py measure <log>...       # rewrite the files' seconds
    .venv/Scripts/python tools/run_tests.py history <folder>       # rewrite ci-history/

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

Where CI runs them: a push runs `standard` (`.github/workflows/dev.yml`), on all four
configurations. The nightly (`.github/workflows/nightly.yml`, which the export ships to main,
the branch a schedule runs from) runs `nightly`, the test files `standard` leaves out (every
full-size walk's readers among them) but the memory test and the scaling tests, on the same
four configurations, and the memory test in a job of its own. No CI job runs the scaling tests
(every test marked `scaling`, `tests/toolbox/test_scaling.py`'s by its module's `pytestmark`):
they time and trace growth, which a shared runner tells too little about, so `scaling` runs
them on request, for a change to a step's cost or memory (`tests/toolbox/performance.md`).
CI's runs and `scaling` together run every test `full` runs. A level names only the files with
a test it keeps: one whose module's `pytestmark` marks every test of it with a mark the level
leaves out (the memory test's, the scaling bounds') is none of its, so no shard is dealt it.
Each entry passes the arguments after it, as `--shard I/K` and `--durations=0`, on to pytest.

CI's shards: each test file goes whole to one of `.github/workflows/dev.yml`'s jobs (or the
nightly walks job's, `nightly.yml`), balanced by CI's own times, and the files that read the
same own walk go to one shard together. The one
exception is a test marked `per_model` (one case for each Model library row, on a small shared
fixture): each of its cases is a group of its own, dealt by its test id, so a row added to the
library spreads one case's time over the shards instead of lengthening one file.

A walk is a run of a Study a fixture builds once per process tree and copies into each test
that reads it (`tests/toolbox/walked_runs.py`'s `copied_build`), each registered by name in the
test registry's `WALKS`. Every CI job starts cold, so a shard holding any file that reads a walk
pays for the whole walk, and for every walk it is built on. `walks_read` finds the registered
walks each test file reads: it follows the calls from the test file through the helpers it
imports to each `copied_build`, the build's name evaluated with the constants the call sites
pass (so a reader of the small example is not counted a reader of the full one), and the
walks each walk's build builds first, the walks it is built on (`built_on`). Files that share
an own walk (`own_walks`) are one group: the group goes to one shard, so each walk is built
once per job. A walk a Workflow's walk is built on, as each Workflow's full walk is built on
prepare's, is no file's own walk where that Workflow's walk is read: it joins no groups, so
each Workflow's full walk is a group of its own, and prepare's walk is built on each shard
that holds one. A variant or planted Study keeps the walk it is built on, as its readers read
that walk too.

A group's time is its walks once plus each file's own tests. CI's logs give them: the jobs run
`pytest --durations=0`, which lists every test's set-up, call and tear-down. In one log, the
longest set-up of a file that reads a walk is its first test waiting for the walks it reads,
built there or by another worker, and counts as the file's walk; the rest of its lines are its
own. A group's walk is the longest of its files' walks, as the last of them ends once every
walk they read is built. A `per_model` test's cases are timed by their test ids, apart from
their file's own seconds. A file's own seconds, its walk and a case's seconds are the most any
log gave, so the plan is for the slowest job. The memory test runs on a job of its own and
counts there; the scaling tests run on none.

A job's minutes are estimated as its start, then the time its last worker ends, its files dealt
to its WORKERS workers as `tests/conftest.py`'s `ShardScheduling` deals them: whole, slowest
first (`Plan.order`), the next to the worker freed first. So the time a file spends waiting for
a worker, while every worker waits on a walk, counts, and a walk is waited for once: a file
started after it is built runs at once. A worker left with HANDED_ON_AT tests or fewer is given
another file at once, so a file of one test holds the file behind it even while another worker
is free. The shards are found the same way every time: the groups,
slowest first (by their first file's name where two take as long), each to the shard whose
estimate is least with it (the lowest number where two tie). A file no log measured counts as
the median measured file, and a case no log measured the median measured case of those
dealt. `slow_plan_message` fails a plan whose slowest job passes its workflow's most
minutes, MOST_JOB_MINUTES for a push's and MOST_NIGHTLY_JOB_MINUTES for the nightly walks
job's, and a repo test holds each workflow's count to it. `plan` prints a push's shards, and
`plan nightly` the nightly walks job's, each at its workflow's count where none is given.

A log is a CI job's log (`gh run view <id> --log`, downloaded first: no tool here reaches the
network) or a local `pytest --durations=0` run's output. `tests/conftest.py`'s `--shard I/K`
keeps the tests of shard I of K; `.github/workflows/dev.yml` runs each shard as a job of its
own.

CI's run history: `history <folder>` rewrites `ci-history/` from the runs downloaded to
`folder`, by `tools/ci_history.py`, which holds what it reads and draws.
"""

from __future__ import annotations

import ast
import dataclasses
import heapq
import json
import os
import re
import statistics
import sys
from collections import defaultdict, deque
from collections.abc import Iterable, Iterator
from functools import cache
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
# No .pyc, as in tests/conftest.py: the test registry imports the Toolbox before pytest loads
# conftest, and would otherwise write its `__pycache__` into the Toolbox's folder.
sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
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
NIGHTLY_WORKFLOW = ROOT / ".github" / "workflows" / "nightly.yml"

# The pytest-xdist workers a CI job runs (its 4 CPUs; tests/conftest.py's MOST_WORKERS caps it).
WORKERS = 4
# pytest-xdist's loadscope hands a worker another file once it holds this many tests or fewer.
HANDED_ON_AT = 2
# The minutes a CI job takes before its tests start: checkout, Python, installs, collection.
JOB_START_MINUTES = 1.5
# The most minutes a CI job's estimate may take before the shard count is raised: half of
# dev.yml's 30-minute timeout, as a job runs past its estimate (its start, a slow runner).
MOST_JOB_MINUTES = 15
# The same for the nightly walks job: half of nightly.yml's 60-minute timeout.
MOST_NIGHTLY_JOB_MINUTES = 30
# The function every walk is built by, in the module that defines it.
BUILDER = ("walked_runs", "copied_build")
# A line `pytest --durations=0` writes: "12.34s setup    tests/x/test_y.py::test_z[...]".
DURATION = re.compile(r"(\d+(?:\.\d+)?)s (setup|call|teardown)\s+(tests/\S+?\.py)::(\S+)")
# The mark naming the tests whose cases are dealt to the shards by test id (tests/conftest.py).
PER_MODEL = "per_model"
# A workflow's pytest option giving each job its shard of the count.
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


def _marks_named(value: ast.expr) -> set[str]:
    """The marks `value`, `pytest.mark.name` or a list or tuple of them, names."""
    if isinstance(value, (ast.List, ast.Tuple)):
        return set().union(*map(_marks_named, value.elts))
    if (isinstance(value, ast.Attribute) and isinstance(value.value, ast.Attribute)
            and value.value.attr == "mark"):
        return {value.attr}
    return set()


def module_marks(name: str) -> frozenset[str]:
    """The marks test file `name`'s module `pytestmark` gives every test of it."""
    marks: set[str] = set()
    for node in _parsed(ROOT / name).body:
        if isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == "pytestmark"
                for target in node.targets):
            marks |= _marks_named(node.value)
    return frozenset(marks)


def test_of(case: str) -> str:
    """The test a case's id `file::test[case]` is a case of, as `file::test`."""
    return case.split("[", 1)[0]


def is_case(unit: str) -> bool:
    """Whether `unit`, a test file or a `per_model` case a plan deals, is the case, by its test
    id `file::test[case]`."""
    return "::" in unit


def shard_count(workflow: Path = WORKFLOW) -> int:
    """The shards `workflow`, dev.yml where none is given, splits each configuration's tests
    across: 1 where it runs them in one job."""
    counts = SHARD_OPTION.findall(workflow.read_text(encoding="utf-8"))
    if len(counts) > 1:
        raise ValueError(f"{workflow.name} gives more than one shard count: {counts}.")
    return int(counts[0]) if counts else 1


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
# What code builds: each registered walk it builds, with the walks that walk's build builds
# first, the walks it is built on.
Built = frozenset[tuple[str, frozenset[str]]]


def _names(built: Built) -> frozenset[str]:
    """The walks `built` names, those built on others among them."""
    return frozenset(walk for walk, _under in built)


@cache
def _built_by(path: Path, name: str,
              bound: tuple[tuple[str, frozenset[object]], ...]) -> Built:
    """The walks a call of function `name` of the module at `path` builds, its parameters
    bound to the constants `bound` gives each, through every call it makes."""
    found = _function_def(path, name)
    if found is None:
        return frozenset()
    where, function = found
    _calling.add((path, name, bound))
    try:
        assigned: dict[str, ast.AST] = {}
        return frozenset().union(*(_built_in(statement, where, dict(bound), assigned)
                                   for statement in function.body))
    finally:
        _calling.discard((path, name, bound))


def _built_in(node: ast.AST, path: Path, bound: dict[str, frozenset[object]],
              assigned: dict[str, ast.AST]) -> Built:
    """The walks `node`, in the module at `path`, builds: a branch on a constant read only where
    it runs, a name assigned before read as what it was given, a function defined before
    called as its body."""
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
    found: Built = frozenset()
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(
            node.targets[0], ast.Name):
        assigned[node.targets[0].id] = node.value
    if isinstance(node, ast.FunctionDef):
        assigned[node.name] = node
    if isinstance(node, ast.Call):
        found = _built_by_call(node, path, bound, assigned)
    return found.union(*(_built_in(child, path, bound, assigned)
                         for child in ast.iter_child_nodes(node)))


def _built_by_call(node: ast.Call, path: Path, bound: dict[str, frozenset[object]],
                   assigned: dict[str, ast.AST]) -> Built:
    """The walks call `node` builds: BUILDER's the name it is given, built on those its build
    builds first; another function's those its body builds with the constants the call gives
    it."""
    callee = _callee_of(node.func, path)
    if callee is None:
        return frozenset()
    callee_path, name = callee
    function = _function_def(callee_path, name)
    if function is None:
        return frozenset()
    where, definition = function
    if (where.stem, definition.name) == BUILDER:
        under = _names(_built_first(node, path, bound, assigned))
        return frozenset((walk, under) for walk in _walks_named(node, bound, assigned))
    given = _bound_to(definition, node, bound, assigned)
    key = tuple(sorted(given.items(), key=lambda item: item[0]))
    if (callee_path, name, key) in _calling:
        return frozenset()
    return _built_by(callee_path, name, key)


def _built_first(node: ast.Call, path: Path, bound: dict[str, frozenset[object]],
                 assigned: dict[str, ast.AST]) -> Built:
    """The walks the build BUILDER's call `node` is given (its third argument) builds before
    its own: a lambda's body, a function the caller defined before, or a test module's
    function; none where it can't be read."""
    if len(node.args) < 3:
        return frozenset()
    build = node.args[2]
    if isinstance(build, ast.Lambda):
        return _built_in(build.body, path, bound, dict(assigned))
    local = assigned.get(build.id) if isinstance(build, ast.Name) else None
    if isinstance(local, ast.FunctionDef):
        inner = dict(assigned)
        return frozenset().union(*(_built_in(statement, path, bound, inner)
                                   for statement in local.body))
    callee = _callee_of(build, path)
    if callee is None or (*callee, ()) in _calling:
        return frozenset()
    return _built_by(*callee, ())


def _walks_named(node: ast.Call, bound: dict[str, frozenset[object]],
                 assigned: dict[str, ast.AST]) -> frozenset[str]:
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
              assigned: dict[str, ast.AST]) -> dict[str, frozenset[object]]:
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
           assigned: dict[str, ast.AST]) -> frozenset[object] | None:
    """The constants `node` may be: a constant, a bound parameter, a name assigned one, or
    either branch of a conditional; None where it can't be read."""
    if isinstance(node, ast.Constant):
        return frozenset([node.value])
    if isinstance(node, ast.Name) and node.id in bound:
        return bound[node.id]
    if isinstance(node, ast.Name) and isinstance(assigned.get(node.id), ast.expr):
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
    return {name: _names(_built_by_file(name)) for name in files}


@cache
def _built_by_file(name: str) -> Built:
    """What the test file `name`, by its path from the repo's top, builds."""
    path = ROOT / name
    return _built_in(_parsed(path), path, {}, {}) if _may_build(path) else frozenset()


@cache
def built_on() -> dict[str, frozenset[str]]:
    """Each registered walk a test file of the repo builds, with the walks its build builds
    first, the walks it is built on: none for a walk built from nothing."""
    found: dict[str, frozenset[str]] = defaultdict(frozenset)
    for name in test_files():
        for walk, under in _built_by_file(name):
            found[walk] |= under
    return dict(found)


def own_walks(read: frozenset[str]) -> frozenset[str]:
    """The walks of `read`, a file's, that it reads for themselves: all but those a Workflow's
    walk of `read` (the test registry's kind `walk`) is built on, as each Workflow's full walk
    is built on prepare's. A variant or planted Study keeps the walk it is built on, which its
    readers read too, so the two are built once, on one shard."""
    under = frozenset().union(*(built_on().get(walk, frozenset()) for walk in read
                                if walk in test_registry.WALKS
                                and test_registry.WALKS[walk].kind == "walk"))
    return read - under


def groups_of(walks: dict[str, frozenset[str]]) -> list[list[str]]:
    """The files of `walks`, each with every file that shares an own walk (`own_walks`) with
    it, directly or through another file: each group's files sorted, the groups by their first
    file. A walk a Workflow's walk is built on joins no files, so it may be built in several
    groups."""
    group_of = {name: {name} for name in walks}
    reader_of: dict[str, str] = {}
    for name in sorted(walks):
        for walk in sorted(own_walks(walks[name])):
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


def _slowest_first(groups: list[Group]) -> list[str]:
    """The files of `groups`, the one holding its worker longest first (by name where two take
    as long): the order a job hands its files to its workers, so the slowest start first."""
    seconds = {}
    for group in groups:
        seconds |= {name: group.on_its_worker(name) for name in group.files}
    return sorted(seconds, key=lambda name: (-seconds[name], name))


@cache
def _test_count_of(name: str) -> int:
    """The tests file or case `name` counts as when a worker is handed files: one for a case,
    else the test functions it defines or imports, without those CI's jobs leave out by mark,
    and more than HANDED_ON_AT where that count isn't known: a file with a parametrized test,
    or one this tree doesn't hold (a past commit's)."""
    if is_case(name):
        return 1
    path = ROOT / name
    if not path.exists():
        return HANDED_ON_AT + 1
    nodes = list(ast.walk(_parsed(path)))
    if any(isinstance(node, ast.Attribute) and node.attr == "parametrize" for node in nodes):
        return HANDED_ON_AT + 1
    left_out = set(test_registry.LEFT_OUT_OF_STANDARD_MARKS)
    count = 0
    for node in nodes:
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
            count += not any(_marks_named(mark) & left_out for mark in node.decorator_list)
        elif isinstance(node, ast.ImportFrom):
            count += sum(alias.name.startswith("test_") for alias in node.names)
    return count


class _GroupOnAJob:
    """One group's files as a job runs them, each of its walks built once."""

    def __init__(self, group: Group) -> None:
        self.group = group
        self.longest_wait = 0.0  # Of the files started so far, in seconds.
        self.longest_wait_ends = 0.0  # The second of the job at which it ends.

    def run_file(self, name: str, start: float) -> float:
        """Run file `name` from the job's second `start`, and return the second it ends: it
        waits only for what the files started before it haven't built."""
        wait = self.group.waits[name]
        if wait > self.longest_wait:
            self.longest_wait_ends = (max(start, self.longest_wait_ends)
                                      + wait - self.longest_wait)
            self.longest_wait = wait
        walks_built = self.longest_wait_ends - (self.longest_wait - wait)
        return max(start, walks_built) + self.group.own[name]


def job_minutes(groups: list[Group]) -> float:
    """A CI job's estimated minutes for `groups`: its start, then the time its last worker
    ends, the files handed out as `tests/conftest.py`'s `ShardScheduling` hands them."""
    group_of = {}
    for group in groups:
        group_of |= dict.fromkeys(group.files, _GroupOnAJob(group))
    left = deque(_slowest_first(groups))
    worker_files = [deque([left.popleft()]) for _ in range(min(WORKERS, len(left)))]
    last_end = 0.0
    # Each worker with the second it starts the first file it holds.
    starts = [(0.0, worker) for worker in range(len(worker_files))]
    while starts:
        now, worker = heapq.heappop(starts)
        files = worker_files[worker]
        while left and sum(map(_test_count_of, files)) <= HANDED_ON_AT:
            if files:
                # The quickest file left goes behind one yet to finish a test.
                files.append(left.pop())
            else:
                files.append(left.popleft())
        if files:
            name = files.popleft()
            heapq.heappush(starts, (group_of[name].run_file(name, now), worker))
        else:
            last_end = max(last_end, now)
    return JOB_START_MINUTES + last_end / 60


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
        """Every file in the order a job hands them to its workers (`_slowest_first`)."""
        return _slowest_first(self.groups)


def plan_of(groups: list[Group], count: int) -> Plan:
    """`groups` in `count` shards: the slowest group first, each to the shard whose estimated
    minutes (`job_minutes`) are least with it, the lowest number where two tie."""
    shards: list[list[Group]] = [[] for _ in range(count)]
    for group in sorted(groups, key=lambda group: (-job_minutes([group]), group.files[0])):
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


def slow_plan_message(plan: Plan, most: float = MOST_JOB_MINUTES,
                      workflow: Path = WORKFLOW) -> str:
    """Why `plan`'s slowest job, a job of `workflow`, takes too long, or "" where each fits in
    `most` minutes."""
    minutes = {shard: job_minutes(plan.groups_in(shard))
               for shard in range(1, plan.count + 1)}
    slowest = max(minutes, key=lambda shard: (minutes[shard], -shard))
    if minutes[slowest] <= most:
        return ""
    alone = max((job_minutes([group]) for group in plan.groups), default=0.0)
    message = (f"CI's shard {slowest} of {plan.count} takes about {minutes[slowest]:.1f} "
               f"minutes, more than {most:g}: raise the shard count in "
               f"{workflow.relative_to(ROOT).as_posix()} (its matrix's shards and "
               "`--shard I/K`) until `tools/run_tests.py plan` gives each job no more.")
    if alone > most:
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


def plan_lines(count: int, nightly: bool = False) -> Iterator[str]:
    """Each shard's estimated CI minutes, its groups and their files, as `plan` prints them,
    then why the plan is too slow, where it is: a push's, or, where `nightly`, the nightly
    walks job's. The `per_model` cases are those of its files SECONDS_FILE times, as a job
    collects its cases only once it runs."""
    arguments = nightly_arguments() if nightly else pytest_arguments("standard")
    files = files_named(arguments)
    marked = per_model_tests()
    cases = [case for case in read_measured().tests
             if test_of(case) in marked and test_of(case).split("::")[0] in files]
    plan = repo_plan(files, count, cases)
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
    message = (slow_plan_message(plan, MOST_NIGHTLY_JOB_MINUTES, NIGHTLY_WORKFLOW) if nightly
               else slow_plan_message(plan))
    if message:
        yield message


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
    """Each Toolbox module, with the Toolbox modules it imports. A folder inside the Toolbox is
    one module, since importing any of its files runs its `__init__`."""
    graph = toolbox_registry.sibling_imports(TOOLBOX)
    for path in TOOLBOX.rglob("*.py"):
        graph[_module_of(path.relative_to(TOOLBOX))] |= _toolbox_imports(_parsed(path),
                                                                         set(graph))
    return graph


def _module_of(path: Path) -> str:
    """The Toolbox module the file at `path`, from the Toolbox's folder, is in: its own, or its
    folder's."""
    return path.with_suffix("").parts[0]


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
    touched = {_module_of(Path(name).relative_to(toolbox_registry.FOLDER)) for name in changed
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
    return _leaving_out(files_at(level), test_registry.LEFT_OUT_OF_STANDARD_MARKS)


def _leaving_out(files: Iterable[str], marks: Iterable[str]) -> list[str]:
    """The pytest arguments that run `files` with every test but those `marks` mark, naming
    only the files with a test left to run: a file whose module marks every test of it with
    one of `marks` runs none here, so no shard is dealt it."""
    left_out = frozenset(marks)
    expression = " and ".join(f"not {mark}" for mark in sorted(left_out))
    return ["--full", "-m", expression,
            *(name for name in files if not module_marks(name) & left_out)]


def nightly_arguments() -> list[str]:
    """The pytest arguments the nightly's walks job runs: every test file `standard` leaves out,
    every full-size walk's readers among them, with every test of theirs but those `standard`
    leaves out by mark: the memory test, which the nightly's memory job runs alone, and the
    scaling tests, which `scaling` runs."""
    standard = set(files_at("standard"))
    return _leaving_out((name for name in test_files() if name not in standard),
                        test_registry.LEFT_OUT_OF_STANDARD_MARKS)


def files_named(arguments: list[str]) -> list[str]:
    """The test files pytest `arguments` name."""
    return [argument for argument in arguments if argument.endswith(".py")]


def pytest_arguments_for(entry: str, given: list[str]) -> list[str] | None:
    """The pytest arguments the entry `entry`, given `given`, runs, or None where it runs no
    tests or isn't given as it may be. `scaling` runs every test marked `scaling`, in every test
    file."""
    if entry == "near" and len(given) <= 1:
        return pytest_arguments(entry, changed_since(given[0] if given else "HEAD"))
    if entry == "standard":
        return [*pytest_arguments(entry), *given]
    if entry == "full" and not given:
        return pytest_arguments(entry)
    if entry == "nightly":
        return [*nightly_arguments(), *given]
    if entry == "scaling":
        return ["--full", "-m", "scaling", *given]
    return None


def run_pytest(arguments: list[str]) -> int:
    """Run pytest with `arguments` from the repo's top: its exit code."""
    os.chdir(ROOT)
    return int(pytest.main(arguments))


def main(arguments: list[str]) -> int:
    """`near [base]`, `standard [pytest options]`, `full`, `nightly [pytest options]` or
    `scaling [pytest options]`, each running its tests; `plan [nightly] [shards]`;
    `measure <log>...`; or `history <folder>`."""
    if not arguments:
        print(__doc__)
        return 2
    entry, given = arguments[0], arguments[1:]
    tests = pytest_arguments_for(entry, given)
    if tests is not None:
        return run_pytest(tests)
    nightly = given[:1] == ["nightly"]
    shards = given[nightly:]
    if entry == "plan" and len(shards) <= 1:
        workflow = NIGHTLY_WORKFLOW if nightly else WORKFLOW
        count = int(shards[0]) if shards else shard_count(workflow)
        print("\n".join(plan_lines(count, nightly)))
    elif entry == "measure" and given:
        write_measured([Path(argument) for argument in given])
    elif entry == "history" and len(given) == 1:
        # Imported here: ci_history imports this module for the plan it draws beside.
        import ci_history

        ci_history.write_history(Path(given[0]), ci_history.HISTORY)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
