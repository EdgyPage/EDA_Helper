"""The test map: which tests run each function of the Toolbox, measured, to pick the tests
near a change, kept in step with the code it describes.

Picking tests by name (`tests/toolbox/test_<module>.py` for a changed `eda_helper/<module>.py`)
misses every test that reaches a module through another one. The map records what each test
actually ran instead:

    .venv/Scripts/python tools/test_map.py build [--workers N]
    .venv/Scripts/python tools/test_map.py status
    .venv/Scripts/python tools/test_map.py update [--workers N]
    git diff -U0 <base> | .venv/Scripts/python tools/test_map.py select [--new FILE] [--nodes]

`build` runs the plain suite (not `--full`) under coverage, on pytest-xdist's workers, and
writes `.test-map/map.json` (git-ignored). Coverage reaches the workers through its own startup
file in the virtual environment, which `COVERAGE_PROCESS_START` turns on for this run only, and
this file, loaded as a pytest plugin (`-p test_map`), names each test's coverage by its node id
from its setup to its teardown, so a fixture's work counts for the test that built it.
Coverage's data goes to a temporary folder, since the code audit reads every file of the repo.

The map holds, for every function and method of `eda_helper/` and `tests/` (found with `ast`,
by file and name, the innermost function owning a line) and each file's top-level code
(`<module>`), the node ids that ran any of its lines, and a hash of its syntax tree; a hash of
each top-level name's statement; and a hash of each file's tree and of its text. A hash of the
tree leaves out formatting and comments, so only a change to the code counts. The map holds no
time, commit or absolute path, and its keys, tests and indexes are sorted: the same tree and
the same coverage give the same bytes.

`status` runs no test: it hashes the tree again and prints how it has drifted from the map,
each new, changed and deleted function and each changed, new or deleted test file, exiting 1
on any drift, 0 where the map matches the tree, and 2 where there is no map of this format.
A file whose text is unchanged is not parsed, so it takes a second or two.

`update` corrects the drift: under the map's lock it reads the status again (another updater
may have just corrected it), runs under coverage only the test files the drift needs (those
holding the tests the map ties to each changed or deleted function or changed top-level name,
each changed or new test file, and the by-name test file of each new Toolbox function), drops
every test of those files and of deleted ones from the map, adds their fresh coverage, and
rewrites every hash. A new function no test reaches is kept with its hash and no tests: it is
listed as unreached, but is no longer drift. The map is written to a temporary file and renamed
into place; the lock is a file created only if absent, which a second updater waits on.

`select` reads a diff (`git diff -U0 <base>`) on stdin, and with `--new` the untracked files,
and prints, one per line, the test files that ran the functions the diff changes, each changed
or new test file, each changed module's test file by name, and `tests/repo`. A changed
top-level line (a constant, a class attribute, an import) runs only on import, outside any
test, so it is followed by the names it binds instead: to each function using one, in its
module or any importing it, and each test file using one. A new or deleted Toolbox file adds
`FOLDER_TESTS`. The map's entries are checked against the base, the tree with the diff undone:
an entry that has drifted from it is said so on stderr and its module's test file by name is
taken in its place, never the stale entry alone. With `--nodes` it prints the node ids that
ran changed code: fewer, but a test that only reads what a module-scoped fixture built is not
among them, so run the files. On stderr it also says which changed code no test reached.
Running git here would start a process, which the offline policy allows only at reviewed
sites, so the diff comes in.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import sys
import tempfile
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

import coverage
import pytest

ROOT = Path(__file__).resolve().parent.parent
MAP = ROOT / ".test-map" / "map.json"
FORMAT = 2
MEASURED = ("eda_helper/", "tests/")
TOOLBOX = "eda_helper/"
REPO_TESTS = "tests/repo"
# The name a module's top-level lines are kept under.
MODULE = "<module>"
HUNK = re.compile(r"^@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
# The tests that read the Toolbox's list of files, which a new or deleted file changes, and
# which coverage can't see: that each of its files is imported by `eda_helper`.
FOLDER_TESTS = ("tests/toolbox/test_public_names.py",)
TEST_FILE = re.compile(r"^tests/.*/test_[^/]*\.py$")
TOOLBOX_MODULE = re.compile(r"^eda_helper/([^/]*)\.py$")
# How long an updater waits between looks at the lock, and how old a lock is before it is
# taken for one a stopped updater left behind (a whole build runs for about two hours).
LOCK_WAIT = 5.0
LOCK_STALE = 4 * 60 * 60


# --- Where each line belongs, and what each part of a file is ------------------------------


def definitions(tree: ast.Module) -> list[tuple[str, ast.FunctionDef | ast.AsyncFunctionDef]]:
    """Each function and method in a parsed file, with its name; a nested one is named after
    those holding it (`Class.method`, `outer.inner`). Only statements are looked in, since an
    expression holds no function definition."""
    found: list[tuple[str, ast.FunctionDef | ast.AsyncFunctionDef]] = []

    def visit(node: ast.AST, prefix: str) -> None:
        for child in ast.iter_child_nodes(node):
            if not isinstance(child, ast.stmt | ast.excepthandler | ast.match_case):
                continue
            if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
                name = f"{prefix}{child.name}"
                if not isinstance(child, ast.ClassDef):
                    found.append((name, child))
                visit(child, f"{name}.")
            else:
                visit(child, prefix)

    visit(tree, "")
    return found


def spans_of(tree: ast.Module) -> list[tuple[str, int, int]]:
    """Each function and method in a parsed file, as (name, first line, last line), its
    decorators included."""
    spans = []
    for name, node in definitions(tree):
        first = min([node.lineno, *(decorator.lineno for decorator in node.decorator_list)])
        spans.append((name, first, node.end_lineno or node.lineno))
    return spans


def owner_of(line: int, spans: list[tuple[str, int, int]]) -> str:
    """The innermost function holding `line`, or MODULE for a top-level line."""
    holding = [(last - first, name) for name, first, last in spans if first <= line <= last]
    if not holding:
        return MODULE
    return min(holding)[1]


def digest(text: str) -> str:
    """A short hash of `text`."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def text_digest(source: str) -> str:
    """A hash of a file's text, the same whichever line ends git checked it out with."""
    return digest(source.replace("\r\n", "\n"))


def without_functions(source: str) -> ast.Module:
    """`source`'s tree with every function and method taken out: its top-level code."""
    tree = ast.parse(source)
    for node in ast.walk(tree):
        for part in ("body", "orelse", "finalbody"):
            statements = getattr(node, part, None)
            if isinstance(statements, list):
                statements[:] = [statement for statement in statements if not isinstance(
                    statement, ast.FunctionDef | ast.AsyncFunctionDef)]
    return tree


@dataclass
class Fingerprint:
    """A file's hashes: of its text, its tree, each function's tree (MODULE for its top-level
    code), and each top-level name's statement."""

    text: str
    tree: str
    functions: dict[str, str]
    names: dict[str, str]


def fingerprint(source: str) -> Fingerprint:
    """The hashes of one file's `source`. Functions or names given twice (a property and its
    setter) hash all their definitions together."""
    tree = ast.parse(source)
    dumps: dict[str, list[str]] = {}
    for name, node in definitions(tree):
        dumps.setdefault(name, []).append(ast.dump(node))
    top = without_functions(source)
    dumps[MODULE] = [ast.dump(top)]
    statements: dict[str, list[str]] = {}
    for statement in top.body:
        for name in bound_names(statement, set()):
            statements.setdefault(name, []).append(ast.dump(statement))
    return Fingerprint(text_digest(source), digest(ast.dump(tree)),
                       {name: digest("\n".join(parts)) for name, parts in dumps.items()},
                       {name: digest("\n".join(parts)) for name, parts in statements.items()})


# --- The map: built from coverage, written whole -------------------------------------------


def tests_by_function(lines: dict[str, dict[int, list[str]]],
                      source_of: Callable[[str], str | None]) -> dict[str, set[str]]:
    """For each `file::function`, the tests that ran any of its lines, from `lines`: each
    file's lines with the tests (coverage's contexts) that ran each one. A line run outside a
    test (an import while collecting) has the empty context, which is left out."""
    found: dict[str, set[str]] = {}
    for file, contexts_by_line in lines.items():
        source = source_of(file)
        if source is None:
            continue
        spans = spans_of(ast.parse(source))
        for line, contexts in contexts_by_line.items():
            tests = {context for context in contexts if context}
            if tests:
                found.setdefault(f"{file}::{owner_of(line, spans)}", set()).update(tests)
    return found


def map_of(found: dict[str, set[str]], sources: dict[str, str],
           previous: dict | None = None) -> dict[str, object]:
    """The map of the tree `sources` (each measured file's text, by its path from the repo),
    where `found` gives each function's tests: every function of the tree, with its hash and
    its tests as indexes into `tests`, which holds each test once. A function `found` has but
    the tree hasn't is left out. A file whose text the `previous` map hashed the same keeps
    its hashes from there, unparsed."""
    known = fingerprints_in(previous) if previous else {}
    prints = {}
    for file, source in sorted(sources.items()):
        same = file in known and known[file].text == text_digest(source)
        prints[file] = known[file] if same else fingerprint(source)
    functions: dict[str, dict[str, object]] = {}
    for file, one in prints.items():
        for name, hashed in one.functions.items():
            functions[f"{file}::{name}"] = {"hash": hashed,
                                             "tests": sorted(found.get(f"{file}::{name}", ()))}
    tests = sorted(set().union(*(entry["tests"] for entry in functions.values())))
    index = {test: number for number, test in enumerate(tests)}
    for entry in functions.values():
        entry["tests"] = [index[test] for test in entry["tests"]]
    names = {}
    for file, one in prints.items():
        names |= {f"{file}::{name}": hashed for name, hashed in one.names.items()}
    return {"format": FORMAT, "files": {file: one.tree for file, one in prints.items()},
            "texts": {file: one.text for file, one in prints.items()},
            "functions": functions, "names": dict(sorted(names.items())), "tests": tests}


def fingerprints_in(test_map: dict) -> dict[str, Fingerprint]:
    """Each file's hashes as the map holds them."""
    functions = entries_by_file(test_map, "functions")
    names = entries_by_file(test_map, "names")
    return {file: Fingerprint(test_map["texts"][file], tree, functions.get(file, {}),
                              names.get(file, {}))
            for file, tree in test_map["files"].items()}


def map_text(test_map: dict) -> str:
    """The map as written: sorted, compact JSON, the same bytes for the same map."""
    return json.dumps(test_map, sort_keys=True, separators=(",", ":")) + "\n"


def read_map(path: Path) -> dict | None:
    """The map at `path`, or None where there is none of this format."""
    if not path.is_file():
        return None
    test_map = json.loads(path.read_text(encoding="utf-8"))
    return test_map if test_map.get("format") == FORMAT else None


def write_map(path: Path, test_map: dict) -> None:
    """Write the map whole, through a temporary file renamed into place, so a reader never
    sees half of it."""
    temporary = path.with_suffix(".tmp")
    temporary.write_text(map_text(test_map), encoding="utf-8", newline="\n")
    os.replace(temporary, path)


@contextmanager
def locked(path: Path) -> Iterator[None]:
    """Hold the map's lock, a file beside it created only if absent: wait while another
    updater holds it, and take over one older than LOCK_STALE, which a stopped one left."""
    lock = path.with_suffix(".lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    while True:
        try:
            handle = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            try:
                if time.time() - lock.stat().st_mtime > LOCK_STALE:
                    lock.unlink()
                    continue
            except FileNotFoundError:
                continue
            time.sleep(LOCK_WAIT)
    os.write(handle, str(os.getpid()).encode("ascii"))
    os.close(handle)
    try:
        yield
    finally:
        lock.unlink(missing_ok=True)


def tree_sources(root: Path) -> dict[str, str]:
    """Each measured Python file under `root`, by its path from `root`, with its text."""
    sources = {}
    for folder in MEASURED:
        for path in sorted((root / folder).rglob("*.py")):
            if "__pycache__" not in path.parts:
                sources[path.relative_to(root).as_posix()] = path.read_text(encoding="utf-8")
    return sources


# A run of tests under coverage: given test files (none for the plain suite), each measured
# file's lines with the node ids that ran each one.
Measure = Callable[[list[str]], dict[str, dict[int, list[str]]]]


def build(root: Path, path: Path, measure: Measure) -> dict:
    """Run the plain suite under `measure` and write the map of the tree at `root`."""
    with locked(path):
        sources = tree_sources(root)
        test_map = map_of(tests_by_function(measure([]), sources.get), sources)
        write_map(path, test_map)
    return test_map


# --- Drift, and correcting it --------------------------------------------------------------


@dataclass
class Drift:
    """How a tree differs from the map: functions (`file::name`) new, changed and deleted, and
    test files changed, new or deleted, with each file's changed top-level names."""

    new: list[str] = field(default_factory=list)
    changed: list[str] = field(default_factory=list)
    deleted: list[str] = field(default_factory=list)
    test_files: list[str] = field(default_factory=list)
    names: dict[str, set[str]] = field(default_factory=dict)

    def lines(self) -> list[str]:
        """The drift, one line each, as `status` prints it."""
        return ([f"new: {key}" for key in self.new]
                + [f"changed: {key}" for key in self.changed]
                + [f"deleted: {key}" for key in self.deleted]
                + [f"test file: {file}" for file in self.test_files])

    def keys(self) -> set[str]:
        """Every function whose map entry doesn't hold for the tree."""
        return {*self.new, *self.changed, *self.deleted}


def entries_by_file(test_map: dict, part: str) -> dict[str, dict[str, str]]:
    """The map's hashes of `part` ("functions" or "names"), by file, then by name."""
    found: dict[str, dict[str, str]] = {}
    for key, value in test_map[part].items():
        file, name = key.split("::", 1)
        found.setdefault(file, {})[name] = value["hash"] if isinstance(value, dict) else value
    return found


def drift(test_map: dict, sources: dict[str, str]) -> Drift:
    """How the tree `sources` has drifted from the map. A file whose text or tree hash is the
    map's has not; a test file that has is listed whole; any other is compared by function."""
    found = Drift()
    functions = entries_by_file(test_map, "functions")
    names = entries_by_file(test_map, "names")
    for file in sorted(set(test_map["files"]) | set(sources)):
        source = sources.get(file)
        if source is not None and test_map["texts"].get(file) == text_digest(source):
            continue
        now = fingerprint(source) if source is not None else Fingerprint("", "", {}, {})
        if test_map["files"].get(file) == now.tree:
            continue
        if TEST_FILE.match(file):
            found.test_files.append(file)
            continue
        compare(file, functions.get(file, {}), now.functions, found)
        changed_names = differing(names.get(file, {}), now.names)
        if changed_names:
            found.names[file] = changed_names
    return found


def differing(before: dict[str, str], now: dict[str, str]) -> set[str]:
    """The names whose hash differs between `before` and `now`, or that only one has."""
    return {name for name in set(before) | set(now) if before.get(name) != now.get(name)}


def compare(file: str, before: dict[str, str], now: dict[str, str], found: Drift) -> None:
    """Add to `found` each function of `file` new, deleted or changed from `before` (the map's
    hashes) to `now` (the tree's)."""
    for name in sorted(differing(before, now)):
        if name not in before:
            found.new.append(f"{file}::{name}")
        elif name not in now:
            found.deleted.append(f"{file}::{name}")
        else:
            found.changed.append(f"{file}::{name}")


def tests_of(file: str, function: str, test_map: dict) -> set[str] | None:
    """The tests that ran `function` of `file`, or None where the map has no such function."""
    entry = test_map["functions"].get(f"{file}::{function}")
    if entry is None:
        return None
    return {test_map["tests"][number] for number in entry["tests"]}


def rerun_files(test_map: dict, found: Drift, sources: dict[str, str]) -> list[str]:
    """The test files `update` runs again for `found`: those holding the tests the map ties to
    each changed or deleted function or changed top-level name, each changed or new test file,
    and the by-name test file of each new Toolbox function; each one still in the tree."""
    nodes: set[str] = set()
    for key in found.changed + found.deleted:
        nodes |= tests_of(*key.split("::", 1), test_map) or set()
    files = {node.split("::", 1)[0] for node in nodes} | set(found.test_files)
    files |= by_name({key.split("::", 1)[0] for key in found.new})
    if found.names:
        read = {file: parsed(source) for file, source in sources.items()}
        for file, names in found.names.items():
            reached, test_files, _ = reached_by_name(file, names, read, test_map, set())
            files |= {node.split("::", 1)[0] for node in reached} | test_files
    return sorted(file for file in files if file in sources)


def merged(test_map: dict, fresh: dict[str, set[str]], rerun: list[str],
           sources: dict[str, str]) -> dict:
    """The map of the tree `sources` after `rerun` ran again: every test of those files, and of
    test files gone from the tree, dropped, and `fresh`, their new coverage, added."""
    gone = set(rerun)
    found: dict[str, set[str]] = {}
    for key, entry in test_map["functions"].items():
        tests = {test_map["tests"][number] for number in entry["tests"]}
        kept = {test for test in tests if test.split("::", 1)[0] in sources}
        found[key] = {test for test in kept if test.split("::", 1)[0] not in gone}
    for key, tests in fresh.items():
        found.setdefault(key, set()).update(tests)
    return map_of(found, sources, test_map)


def update(root: Path, path: Path, measure: Measure) -> tuple[Drift, list[str]]:
    """Correct the map at `path` to the tree at `root`, under its lock, running under
    `measure` only the test files its drift needs: the drift found, and the files run."""
    with locked(path):
        test_map = read_map(path)
        if test_map is None:
            raise SystemExit(f"No map of this format at {path}: run `build` first.")
        sources = tree_sources(root)
        found = drift(test_map, sources)
        if not found.lines() and not found.names:
            return found, []
        rerun = rerun_files(test_map, found, sources)
        fresh = tests_by_function(measure(rerun), sources.get) if rerun else {}
        write_map(path, merged(test_map, fresh, rerun, sources))
    return found, rerun


def coverage_lines(root: Path, files: list[str],
                   workers: str) -> dict[str, dict[int, list[str]]]:
    """Run `files` (none for the plain suite) under coverage on pytest-xdist's workers, and
    return each measured file's lines with the node ids that ran each one."""
    data = Path(tempfile.mkdtemp(prefix="test-map-"))
    config = data / "coveragerc"
    sources = "\n    ".join(str(root / folder) for folder in MEASURED)
    config.write_text(f"[run]\nsource =\n    {sources}\ndata_file = {data / 'coverage'}\n"
                      "parallel = true\n", encoding="utf-8")
    os.environ["COVERAGE_PROCESS_START"] = str(config)
    os.environ["PYTHONPATH"] = os.pathsep.join([str(root / "tools"),
                                                os.environ.get("PYTHONPATH", "")])
    os.chdir(root)
    pytest.main(["-p", "test_map", "-p", "no:cacheprovider", "-n", workers, *files])
    measured = coverage.Coverage(config_file=str(config))
    measured.combine()
    combined = measured.get_data()
    lines = {}
    for file in combined.measured_files():
        relative = Path(file).resolve().relative_to(root.resolve()).as_posix()
        lines[relative] = combined.contexts_by_lineno(file)
    return lines


# --- The plugin a build loads into each worker ---------------------------------------------


def pytest_runtest_logstart(nodeid: str, location: tuple[str, int | None, str]) -> None:
    """A test starts: what runs now, from its setup on, is this test's."""
    switch_to(nodeid)


def pytest_runtest_logfinish(nodeid: str, location: tuple[str, int | None, str]) -> None:
    """A test is done, its teardown too: what runs now is no test's."""
    switch_to("")


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    """Save this process's coverage as its run ends, before a worker's process stops."""
    current = coverage.Coverage.current()
    if current is not None:
        current.stop()
        current.save()


def switch_to(context: str) -> None:
    """Name what coverage records next, where coverage is running."""
    current = coverage.Coverage.current()
    if current is not None:
        current.switch_context(context)


# --- Reading a diff ------------------------------------------------------------------------


@dataclass
class Change:
    """One file's change in a diff: whether the diff creates or deletes it, and its hunks,
    each (first line in the new file, lines there, the lines it replaced)."""

    created: bool
    deleted: bool
    hunks: list[tuple[int, int, list[str]]] = field(default_factory=list)


def changes_of(diff: str) -> dict[str, Change]:
    """Each file a `git diff` changes, by its new path (a deleted file by its old one). Each
    hunk's lines are counted from its header, so a removed line that looks like a header
    (`--- x`) is read as the line it is."""
    changes: dict[str, Change] = {}
    old = None
    change = None
    left = 0
    for line in diff.splitlines():
        if left > 0:
            left -= hunk_line(line, change)
            continue
        hunk = HUNK.match(line)
        if hunk and change is not None:
            change.hunks.append((int(hunk.group(2)), int(hunk.group(3) or "1"), []))
            left = int(hunk.group(1) or "1") + int(hunk.group(3) or "1")
        elif line.startswith("--- "):
            old = line[6:] if line.startswith("--- a/") else None
        elif line.startswith("+++ "):
            created, deleted = old is None, not line.startswith("+++ b/")
            change = changes.setdefault(line[6:] if not deleted else old,
                                        Change(created, deleted))
    return changes


def hunk_line(line: str, change: Change) -> int:
    """Read one line of a hunk into `change`, and say how many of the hunk's counted lines it
    was: a removed or added line one, a context line two (one old, one new), a
    "\\ No newline" note none."""
    if line.startswith("\\"):
        return 0
    if line.startswith("+"):
        return 1
    change.hunks[-1][2].append(line[1:])
    return 1 if line.startswith("-") else 2


def changed_lines(diff: str) -> dict[str, set[int]]:
    """Each file `diff` (a `git diff -U0`) changes, with its changed lines in the new file. A
    deletion counts as a change to the line before it (the first line, at a file's start); a
    deleted file is kept by its old name."""
    changed: dict[str, set[int]] = {}
    for file, change in changes_of(diff).items():
        lines = changed.setdefault(file, set())
        for start, count, _ in change.hunks:
            lines.update(range(start, start + count) if count else {max(start, 1)})
    return changed


def base_of(source: str | None, change: Change) -> str | None:
    """A file's text before `change`: `source`, its text after, with the change undone; None
    for a file the change created."""
    if change.created:
        return None
    if change.deleted or source is None:
        removed = []
        for _, _, old in change.hunks:
            removed += old
        return "".join(f"{line}\n" for line in removed)
    lines = source.replace("\r\n", "\n").split("\n")
    for start, count, old in sorted(change.hunks, reverse=True):
        at = start if count == 0 else start - 1
        lines[at:at + count] = old
    return "\n".join(lines)


# --- Selecting the tests near a change -----------------------------------------------------


def changed_functions(changed: dict[str, set[int]],
                      source_of: Callable[[str], str | None]) -> dict[str, set[str]]:
    """Each measured Python file's changed functions (MODULE for a top-level line), with its
    lines placed in the file as `source_of` gives it; a deleted file has no functions."""
    functions: dict[str, set[str]] = {}
    for file, lines in changed.items():
        source = source_of(file)
        if file.endswith(".py") and file.startswith(MEASURED) and source is not None:
            spans = spans_of(ast.parse(source))
            functions[file] = {owner_of(line, spans) for line in lines}
    return functions


# --- Top-level names, followed through the files that import them --------------------------
# Coverage sees a module's top-level lines run only as it is imported, outside any test, and a
# changed constant (a dict of the Workflows, say) changes what every function using it does,
# in its own module and in each one importing it. So a top-level change is followed by name.


def top_level_names(source: str, lines: set[int]) -> set[str]:
    """The names bound by the top-level statements of `source` that hold `lines`, leaving out
    the lines of its functions, which the map follows itself."""
    tree = ast.parse(source)
    spans = spans_of(tree)
    top = {line for line in lines if owner_of(line, spans) == MODULE}
    names: set[str] = set()
    for statement in tree.body:
        held = {line for line in top if statement.lineno <= line <= (statement.end_lineno or 0)}
        if held:
            names |= bound_names(statement, held)
    return names


def bound_names(statement: ast.stmt, lines: set[int]) -> set[str]:
    """The names a top-level statement binds, changed on `lines`: its targets, the class it
    defines, or what it imports on those lines (all it imports, where none is on them)."""
    if isinstance(statement, ast.ClassDef):
        return {statement.name}
    if isinstance(statement, ast.Import | ast.ImportFrom):
        on_lines = [alias for alias in statement.names if alias.lineno in lines]
        return {(alias.asname or alias.name).split(".")[0]
                for alias in on_lines or statement.names}
    targets = getattr(statement, "targets", None) or [getattr(statement, "target", None)]
    found = set()
    for target in filter(None, targets):
        found |= {node.id for node in ast.walk(target) if isinstance(node, ast.Name)}
    return found


def module_of(file: str) -> str:
    """A Python file's module name: `eda_helper/workflows.py` is `eda_helper.workflows`."""
    return file.removesuffix(".py").removesuffix("/__init__").replace("/", ".")


@dataclass
class Parsed:
    """What following names needs of one file, read once: its text, functions, imports, and
    the lines using each name, bare or as an attribute of a name (`module.NAME`)."""

    source: str
    spans: list[tuple[str, int, int]]
    imports: list[ast.Import | ast.ImportFrom] = field(default_factory=list)
    names: dict[str, set[int]] = field(default_factory=dict)
    attributes: dict[tuple[str, str], set[int]] = field(default_factory=dict)


def parsed(source: str) -> Parsed:
    """`source` read for following names."""
    tree = ast.parse(source)
    read = Parsed(source, spans_of(tree))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import | ast.ImportFrom):
            read.imports.append(node)
        elif isinstance(node, ast.Name):
            read.names.setdefault(node.id, set()).add(node.lineno)
        elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            read.attributes.setdefault((node.value.id, node.attr), set()).add(node.lineno)
    return read


def aliases(read: Parsed, file: str, module_file: str,
            names: frozenset[str]) -> tuple[set[str], set[str]]:
    """The names `file` uses for `names` of `module_file`, and for that module itself: by its
    own definitions, `from ... import`, relative or not, its package's re-export, or `import
    ... as`."""
    module = module_of(module_file)
    package, _, last = module.rpartition(".")
    local = set(names) if file == module_file else set()
    modules = set()
    for node in read.imports:
        if isinstance(node, ast.Import):
            modules |= {alias.asname for alias in node.names
                        if alias.name == module and alias.asname}
            continue
        source = node.module or ""
        if node.level:
            base = module_of(file).rsplit(".", node.level)[0]
            source = f"{base}.{source}".rstrip(".")
        for alias in node.names:
            if source in (module, package) and alias.name in names:
                local.add(alias.asname or alias.name)
            if source == package and alias.name == last:
                modules.add(alias.asname or alias.name)
    return local, modules


def referring_lines(read: Parsed, local: set[str], modules: set[str],
                    names: frozenset[str]) -> set[int]:
    """The lines of a file that use one of `names`, as a `local` name or an attribute of one of
    `modules`."""
    lines: set[int] = set()
    for name in local:
        lines |= read.names.get(name, set())
    for module in modules:
        for name in names:
            lines |= read.attributes.get((module, name), set())
    return lines


def reached_by_name(file: str, names: set[str], read: dict[str, Parsed], test_map: dict,
                    stale: set[str]) -> tuple[set[str], set[str], set[str]]:
    """The node ids and test files that use `names`, top-level names of `file`, among the
    files `read`: a test file using one is chosen whole, a Toolbox function using one by the
    tests that ran it, and a top-level statement using one is followed in turn by the names it
    binds. Third, each function using one whose map entry is `stale`, whose tests aren't
    taken."""
    nodes: set[str] = set()
    test_files: set[str] = set()
    used: set[str] = set()
    queue, seen = [(file, frozenset(names))], set()
    while queue:
        item = queue.pop()
        if item in seen:
            continue
        seen.add(item)
        for other, one in read.items():
            lines = referring_lines(one, *aliases(one, other, *item), item[1])
            if lines and other.startswith("tests/"):
                test_files.add(other)
            owners = {line: owner_of(line, one.spans) for line in lines}
            for owner in set(owners.values()) - {MODULE}:
                if f"{other}::{owner}" in stale:
                    used.add(f"{other}::{owner}")
                else:
                    nodes |= tests_of(other, owner, test_map) or set()
            top = {line for line, owner in owners.items() if owner == MODULE}
            if top:
                queue.append((other, frozenset(top_level_names(one.source, top))))
    return nodes, test_files, used


def python_files(test_map: dict, changed: dict[str, set[int]]) -> list[str]:
    """The measured Python files: those of the map, and those changed."""
    return sorted(set(test_map["files"]) | {file for file in changed if file.endswith(".py")})


@dataclass
class Selected:
    """What the map chose for a change: the node ids that ran its changed functions or use its
    changed top-level names, the test files using those names, the changed parts outside a
    test file no test reached, and the stale entries it would have used."""

    nodes: set[str] = field(default_factory=set)
    test_files: set[str] = field(default_factory=set)
    unreached: list[str] = field(default_factory=list)
    stale: set[str] = field(default_factory=set)


def selection(changed: dict[str, set[int]], source_of: Callable[[str], str | None],
              test_map: dict, stale: set[str]) -> Selected:
    """What the map chooses for the `changed` lines of each file, as `source_of` gives it,
    taking no entry that is `stale`."""
    chosen = Selected()
    functions = changed_functions(changed, source_of)
    read = {}
    if any(MODULE in owners for owners in functions.values()):
        sources = {file: source_of(file) for file in python_files(test_map, changed)}
        read = {file: parsed(source) for file, source in sources.items() if source}
    for file in sorted(changed):
        if file not in functions and file.startswith(TOOLBOX):
            chosen.unreached.append(f"{file}: not measured (not Python, or deleted)")
        for function in sorted(functions.get(file, set()) - {MODULE}):
            if f"{file}::{function}" in stale:
                chosen.stale.add(f"{file}::{function}")
                continue
            tests = tests_of(file, function, test_map)
            if not tests and not TEST_FILE.match(file):
                chosen.unreached.append(f"{file}::{function}: no test reaches it")
            chosen.nodes |= tests or set()
        if MODULE in functions.get(file, set()):
            names = top_level_names(source_of(file) or "", changed[file])
            nodes, test_files, used = reached_by_name(file, names, read, test_map, stale)
            chosen.nodes |= nodes
            chosen.test_files |= test_files
            chosen.stale |= used
    return chosen


def by_name(changed: set[str]) -> set[str]:
    """The test files near `changed` by name: each changed test file, and each changed Toolbox
    module's `tests/toolbox/test_<module>.py`."""
    files = {file for file in changed if TEST_FILE.match(file)}
    for file in changed:
        module = TOOLBOX_MODULE.match(file)
        if module:
            files.add(f"tests/toolbox/test_{module.group(1)}.py")
    return files


def base_sources(test_map: dict, changes: dict[str, Change], new: list[str],
                 source_of: Callable[[str], str | None]) -> dict[str, str]:
    """Each measured file's text at the base of a change: the tree with `changes` undone and
    without the `new` untracked files."""
    files = set(test_map["files"]) | {file for file in changes if file.endswith(".py")
                                      and file.startswith(MEASURED)}
    sources = {}
    for file in sorted(files - set(new)):
        source = source_of(file)
        if file in changes:
            source = base_of(source, changes[file])
        if source is not None:
            sources[file] = source
    return sources


def select(diff: str, new: list[str], source_of: Callable[[str], str | None],
           test_map: dict) -> tuple[list[str], list[str], list[str]]:
    """The test files to run for `diff` and the `new` untracked files, the node ids the map
    chose, and notes: the changed code no test reached, and the map's drift from the base. A
    drifted entry the change needs is not used: its module's test file by name is taken
    instead. Files are those the map's tests are in, those near the change by name, and
    tests/repo, each one that exists."""
    changed = changed_lines(diff)
    for file in new:
        source = source_of(file) or ""
        changed.setdefault(file, set()).update(range(1, source.count("\n") + 2))
    at_base = drift(test_map, base_sources(test_map, changes_of(diff), new, source_of))
    chosen = selection(changed, source_of, test_map, at_base.keys())
    files = {node.split("::", 1)[0] for node in chosen.nodes} | chosen.test_files
    files |= by_name(set(changed) | {key.split("::", 1)[0] for key in chosen.stale})
    if any(file.startswith(TOOLBOX) and file.endswith(".py") and file not in test_map["files"]
           for file in changed):
        files |= set(FOLDER_TESTS)
    kept = sorted(file for file in files if source_of(file) is not None)
    notes = [f"unreached: {line}" for line in chosen.unreached]
    notes += [f"stale map: {line}" for line in at_base.lines()]
    notes += [f"stale map, so by name: {key}" for key in sorted(chosen.stale)]
    return [*kept, REPO_TESTS], sorted(chosen.nodes), notes


# --- The command line ----------------------------------------------------------------------


def main(argv: list[str]) -> int:
    """Build, check or correct the map, or select the tests for a diff on stdin."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (("build", "run the plain suite and write the map"),
                       ("update", "rerun what the map's drift needs and correct it")):
        commands.add_parser(name, help=text).add_argument("--workers", default="auto")
    commands.add_parser("status", help="how the tree has drifted from the map; runs no test")
    selecting = commands.add_parser("select", help="the tests for a diff read on stdin")
    selecting.add_argument("--map", type=Path, default=MAP, help="the map to read")
    selecting.add_argument("--new", nargs="*", default=[], help="untracked files")
    selecting.add_argument("--nodes", action="store_true", help="print node ids, not files")
    arguments = parser.parse_args(argv)
    if arguments.command in ("build", "update"):
        return measured_command(arguments.command, arguments.workers)
    test_map = read_map(getattr(arguments, "map", MAP))
    if test_map is None:
        print("No test map of this format: run `build`.", file=sys.stderr)
        return 2
    if arguments.command == "status":
        found = drift(test_map, tree_sources(ROOT))
        print("\n".join(found.lines() or ["The map matches the tree."]))
        return 1 if found.lines() else 0
    files, nodes, notes = select(sys.stdin.read(), arguments.new, read_source, test_map)
    print("\n".join(nodes if arguments.nodes else files))
    for line in notes:
        print(line, file=sys.stderr)
    return 0


def measured_command(command: str, workers: str) -> int:
    """Run `build` or `update` on this checkout, under coverage."""

    def measure(files: list[str]) -> dict[str, dict[int, list[str]]]:
        return coverage_lines(ROOT, files, workers)

    if command == "build":
        build(ROOT, MAP, measure)
        print(f"wrote {MAP}")
        return 0
    found, rerun = update(ROOT, MAP, measure)
    print("\n".join(found.lines() or ["The map matched the tree: nothing to correct."]))
    print(f"reran {len(rerun)} test files: {' '.join(rerun)}")
    return 0


def read_source(file: str) -> str | None:
    """A repo file's text, or None where there is no such file."""
    path = ROOT / file
    return path.read_text(encoding="utf-8") if path.is_file() else None


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
