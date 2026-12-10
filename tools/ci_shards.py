"""CI's shards: each test file goes whole to one of SHARDS jobs, balanced by CI's own times, and
the files that read the same walk go to one shard together.

A walk is a run of a Study a fixture builds once per process tree and copies into each test
that reads it (`tests/toolbox/walked_runs.py`'s `copied_build`, called from
`tests/toolbox/explore_walks.py` and the test files). Every CI job starts cold, so a shard
holding any file that reads a walk pays for the whole walk, and for every walk it is built on.
`walks_read` finds the walks each test file reads from the code itself: it follows the calls
from the test file through the helpers it imports to each `copied_build`, the build's name
evaluated with the constants the call sites pass (so a reader of the small example is not
counted a reader of the full one). Files that share a walk are one group: the group goes to one
shard, so each walk is built once per job.

A group's time is its walks once plus each file's own tests. CI's logs give them: the jobs run
`pytest --durations=0`, which lists every test's set-up, call and tear-down. In one log, the
longest set-up of a file that reads a walk is its first test waiting for the walks it reads,
built there or by another worker, and counts as the file's walk; the rest of its lines are its
own. A group's walk is the longest of its files' walks, as the last of them ends once every
walk they read is built. A file's own seconds and walk are the most any log gave, so the plan
is for the slowest job. The memory and scaling tests run on one job each and count there.

A job's minutes are estimated as its start, then the longer of its WORKERS workers' share of
its groups' time and its slowest file: that file's wait for its walks and its own tests, all on
the one worker pytest-xdist's `--dist loadscope` gives a file. A job hands its files to its
workers slowest first (`Plan.order`, kept by `tests/conftest.py`'s `ShardScheduling`), so the
slowest start at once, and a worker whose file is still waiting on its walks holds only the
quickest file left behind it. The shards are found the
same way every time: the groups, slowest first (by their first file's name where two take as
long), each to the shard whose estimate is least with it (the lowest number where two tie). A
file no log measured counts as the median measured file.

    .venv/Scripts/python tools/ci_shards.py measure-log <log>...   # rewrite the times
    .venv/Scripts/python tools/ci_shards.py plan [shards]           # each shard's files

A log is a CI job's log (`gh run view <id> --log`, downloaded first: no tool here reaches the
network) or a local `pytest --durations=0` run's output. `tests/repo/test_ci_shards.py` fails
while a test file has no measured time or a measured file is gone, so a new file is measured
before it is committed. `tests/conftest.py`'s `--shard I/K` keeps the tests of shard I of K;
`.github/workflows/dev.yml` runs each shard as a job of its own.
"""

from __future__ import annotations

import ast
import dataclasses
import json
import re
import statistics
import sys
from collections import defaultdict
from collections.abc import Iterator
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / "tests"
SECONDS_FILE = TESTS / "file_seconds.json"
# How many jobs each Python and library version's tests are split across (0.4 ticket 37, Q36).
SHARDS = 4
# The pytest-xdist workers a CI job runs (its 4 CPUs; tests/conftest.py's MOST_WORKERS caps it).
WORKERS = 4
# The minutes a CI job takes before its tests start: checkout, Python, installs, collection.
JOB_START_MINUTES = 1.5
# The function every walk is built by, in the module that defines it.
BUILDER = ("walked_runs", "copied_build")
# A line `pytest --durations=0` writes: "12.34s setup    tests/x/test_y.py::test_z[...]".
DURATION = re.compile(r"(\d+(?:\.\d+)?)s (setup|call|teardown)\s+(tests/\S+?\.py)::")


@dataclasses.dataclass(frozen=True)
class Measured:
    """Each test file's own seconds, and, for a file that reads a walk, the seconds its first
    test waited for the walks: both by the file's path from the repo's top, as `tests/...`."""
    own: dict[str, float]
    walk: dict[str, float]


def measured() -> Measured:
    """The times SECONDS_FILE holds."""
    held = json.loads(SECONDS_FILE.read_text(encoding="utf-8"))
    return Measured(own=held["own"], walk=held["walk"])


def test_files() -> list[str]:
    """Every test file in the repo, by its path from the repo's top."""
    return sorted(path.relative_to(ROOT).as_posix() for path in TESTS.rglob("test_*.py"))


# --- the walks each test file reads ---------------------------------------------------------


@cache
def _module(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"))


def _module_path(name: str, beside: Path) -> Path | None:
    """The test module `import name` reaches from a module in `beside`'s folder: one in that
    folder, or one at the top of tests/ (pyproject.toml's pythonpath), or None."""
    for folder in (beside.parent, TESTS):
        path = folder / f"{name}.py"
        if path.is_file():
            return path
    return None


@cache
def _names_in(path: Path) -> dict[str, tuple[Path, str] | Path]:
    """What each top-level name of the module at `path` is: a function defined there or
    imported from another test module (its module and name), or a test module imported whole."""
    names: dict[str, tuple[Path, str] | Path] = {}
    for node in ast.walk(_module(path)):
        if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            source = _module_path(node.module, path)
            if source is not None:
                for alias in node.names:
                    names[alias.asname or alias.name] = (source, alias.name)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                source = _module_path(alias.name, path)
                if source is not None:
                    names[alias.asname or alias.name] = source
    for node in _module(path).body:
        if isinstance(node, ast.FunctionDef):
            names[node.name] = (path, node.name)
    return names


def _function(path: Path, name: str) -> tuple[Path, ast.FunctionDef] | None:
    """The function `name` names in the module at `path`, followed through its imports."""
    seen = set()
    while (path, name) not in seen:
        seen.add((path, name))
        for node in _module(path).body:
            if isinstance(node, ast.FunctionDef) and node.name == name:
                return path, node
        found = _names_in(path).get(name)
        if not isinstance(found, tuple):
            return None
        path, name = found
    return None


# An expression's possible constant values, or None where they can't be read.
Values = frozenset[object] | None
# A function's parameters bound to the constants a call gives them, as a key.
Bound = tuple[tuple[str, frozenset[object]], ...]


@cache
def _built_by(path: Path, name: str, bound: Bound) -> frozenset[str]:
    """The walks a call of function `name` of the module at `path` builds, its parameters
    bound as `bound` says, through every call it makes."""
    found = _function(path, name)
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


# The calls `_built_by` is reading, so a function calling itself is read once.
_calling: set[tuple[Path, str, Bound]] = set()


def _built_in(node: ast.AST, path: Path, bound: dict[str, frozenset[object]],
              assigned: dict[str, ast.expr]) -> frozenset[str]:
    """The walks `node`, in the module at `path`, builds: a branch on a constant read only where
    it runs, a name assigned before read as what it was given."""
    if isinstance(node, (ast.If, ast.IfExp)):
        test = _value(node.test, bound, assigned)
        body = node.body if isinstance(node.body, list) else [node.body]
        orelse = node.orelse if isinstance(node.orelse, list) else [node.orelse]
        taken = {frozenset([True]): body, frozenset([False]): orelse}
        branches = taken.get(test, body + orelse)
        return frozenset().union(*(_built_in(child, path, bound, assigned)
                                   for child in [node.test, *branches]))
    found: frozenset[str] = frozenset()
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(
            node.targets[0], ast.Name):
        assigned[node.targets[0].id] = node.value
    if isinstance(node, ast.Call):
        found = _called(node, path, bound, assigned)
    return found.union(*(_built_in(child, path, bound, assigned)
                         for child in ast.iter_child_nodes(node)))


def _called(node: ast.Call, path: Path, bound: dict[str, frozenset[object]],
            assigned: dict[str, ast.expr]) -> frozenset[str]:
    """The walks call `node` builds: BUILDER's the name it is given, another function's those
    its body builds with the constants the call gives it."""
    callee = _callee(node.func, path)
    if callee is None:
        return frozenset()
    callee_path, name = callee
    function = _function(callee_path, name)
    if function is None:
        return frozenset()
    where, definition = function
    if (where.stem, definition.name) == BUILDER:
        names = _value(node.args[1], bound, assigned) if len(node.args) >= 2 else None
        return frozenset(name for name in names or () if isinstance(name, str))
    given = _bound_to(definition, node, bound, assigned)
    key = tuple(sorted(given.items(), key=lambda item: item[0]))
    if (callee_path, name, key) in _calling:
        return frozenset()
    return _built_by(callee_path, name, key)


def _callee(func: ast.expr, path: Path) -> tuple[Path, str] | None:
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
           assigned: dict[str, ast.expr]) -> Values:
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


# An import line: the module it names first.
IMPORT = re.compile(r"^\s*(?:from|import)\s+(\w+)", re.MULTILINE)


def _may_build(path: Path) -> bool:
    """Whether the module at `path` is BUILDER's or imports, directly or through other test
    modules, the one that is: read from its import lines alone, so only those are parsed."""
    if path not in _may_build_found:
        _may_build_found[path] = path.stem == BUILDER[0]  # what an import cycle reads
        imported = (_module_path(name, path) for name in
                    IMPORT.findall(path.read_text(encoding="utf-8")))
        _may_build_found[path] |= any(module is not None and _may_build(module)
                                      for module in imported)
    return _may_build_found[path]


# Each module `_may_build` has read, and whether it may build a walk.
_may_build_found: dict[Path, bool] = {}


def walks_read(files: list[str], root: Path = ROOT) -> dict[str, frozenset[str]]:
    """Each of `files`, by its path from `root`, with the names of the walks its tests read,
    built by it or by a walk it reads: none for a file that reads no walk."""
    return {name: _built_in(_module(root / name), root / name, {}, {})
            if _may_build(root / name) else frozenset() for name in files}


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


def timed_groups(times: Measured, walks: dict[str, frozenset[str]]) -> list[Group]:
    """The groups of `walks`' files with their times. A file `times` doesn't hold counts as
    its median file, and a walk-reading file with no measured wait waits as long as the
    longest measured wait of a file reading the same walks, or else its group's walk."""
    known = [times.own[name] for name in walks if name in times.own]
    unmeasured = statistics.median(known) if known else 1.0
    groups = []
    for files in groups_of(walks):
        walk = max(times.walk.get(name, 0.0) for name in files)

        def wait(name: str, files: list[str] = files, walk: float = walk) -> float:
            if not walks[name]:
                return 0.0
            if name in times.walk:
                return times.walk[name]
            alike = [times.walk[other] for other in files
                     if other in times.walk and walks[other] == walks[name]]
            return max(alike, default=walk)

        groups.append(Group(files=files, walk=walk,
                            own={name: times.own.get(name, unmeasured) for name in files},
                            waits={name: wait(name) for name in files}))
    return groups


def job_minutes(groups: list[Group]) -> float:
    """A CI job's estimated minutes for `groups`: its start, then its WORKERS workers' share of
    the work, or its slowest file's wait and tests where they take longer (the job starts the
    slowest files first: `Plan.order`)."""
    work = sum(group.seconds for group in groups) / WORKERS
    longest = max((group.longest for group in groups), default=0.0)
    return JOB_START_MINUTES + max(work, longest) / 60


@dataclasses.dataclass(frozen=True)
class Plan:
    """Each test file's shard, 1 to `count`, and the groups in each."""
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


def repo_plan(files: list[str], count: int) -> Plan:
    """`files` in `count` shards, by SECONDS_FILE's times and the walks each file's code
    reads."""
    return plan_of(timed_groups(measured(), walks_read(files)), count)


# --- CI's times -----------------------------------------------------------------------------


def seconds_in(log: str, walks: dict[str, frozenset[str]]) -> Measured:
    """Each test file's own seconds and walk in one job's `--durations` lines: the sum of its
    tests' set-ups, calls and tear-downs, a walk-reading file's longest set-up taken out as its
    walk."""
    lines: dict[str, list[tuple[str, float]]] = defaultdict(list)
    for found in DURATION.finditer(log):
        lines[found.group(3)].append((found.group(2), float(found.group(1))))
    own, walk = {}, {}
    for name, timed in lines.items():
        total = sum(seconds for _, seconds in timed)
        if walks.get(name):
            walk[name] = max((seconds for phase, seconds in timed if phase == "setup"),
                             default=0.0)
        own[name] = total - walk.get(name, 0.0)
    return Measured(own=own, walk=walk)


def measured_from(logs: list[str], walks: dict[str, frozenset[str]],
                  before: Measured) -> Measured:
    """The times of `walks`' files from the `logs`' text, each file's own seconds and walk
    the most any log gave: a file no log reached keeping its times from `before`."""
    found = Measured(own={}, walk={})
    for log in logs:
        one = seconds_in(log, walks)
        for name, seconds in one.own.items():
            found.own[name] = max(found.own.get(name, 0.0), seconds)
        for name, seconds in one.walk.items():
            found.walk[name] = max(found.walk.get(name, 0.0), seconds)
    times = Measured(own={}, walk={})
    for name in sorted(walks):
        source = found if name in found.own else before
        if name in source.own:
            times.own[name] = round(source.own[name], 1)
        if name in source.walk and walks[name]:
            times.walk[name] = round(source.walk[name], 1)
    return times


def write_measured(logs: list[Path]) -> None:
    """Rewrite SECONDS_FILE from `logs`, for every test file the repo holds."""
    before = measured() if SECONDS_FILE.exists() else Measured(own={}, walk={})
    times = measured_from([log.read_text(encoding="utf-8", errors="replace") for log in logs],
                          walks_read(test_files()), before)
    held = {"own": times.own, "walk": times.walk}
    SECONDS_FILE.write_text(json.dumps(held, ensure_ascii=False, indent=1) + "\n",
                            encoding="utf-8", newline="\n")


def plan_lines(count: int = SHARDS) -> Iterator[str]:
    """Each shard's estimated CI minutes, its groups and their files, as `plan` prints them."""
    plan = repo_plan(test_files(), count)
    for shard in range(1, count + 1):
        here = plan.groups_in(shard)
        work = sum(group.seconds for group in here)
        yield (f"shard {shard}: about {job_minutes(here):.1f} min on CI "
               f"({work / 60:.1f} worker-min), {sum(len(g.files) for g in here)} files")
        for group in here:
            if len(group.files) > 1 or group.walk:
                yield f"  group {group.seconds:7.1f} s, its walks {group.walk:.1f} s once:"
                yield from (f"    {group.own[name]:7.1f} s  {name} (waits "
                            f"{group.waits[name]:.1f} s)" for name in group.files)
            else:
                yield f"  {group.seconds:9.1f} s  {group.files[0]}"


def main(arguments: list[str]) -> int:
    """`measure-log <log>...` or `plan [shards]`."""
    if arguments[:1] == ["measure-log"] and len(arguments) >= 2:
        write_measured([Path(argument) for argument in arguments[1:]])
        return 0
    if arguments[:1] == ["plan"] and len(arguments) <= 2:
        print("\n".join(plan_lines(*(int(count) for count in arguments[1:]))))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
