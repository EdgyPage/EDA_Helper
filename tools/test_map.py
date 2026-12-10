"""The test map: which tests run each function of the Toolbox, measured, to pick the tests
near a change.

Picking tests by name (`tests/toolbox/test_<module>.py` for a changed `eda_helper/<module>.py`)
misses every test that reaches a module through another one. The map records what each test
actually ran instead:

    .venv/Scripts/python tools/test_map.py build "$(git rev-parse HEAD)" [--workers N]
    git diff -U0 <base> | .venv/Scripts/python tools/test_map.py select [--new FILE] [--nodes]

`build` runs the plain suite (not `--full`) under coverage, on pytest-xdist's workers, and
writes `.test-map/map.json` (git-ignored), stamped with the commit given, which should be the
checked-out commit with nothing changed. Coverage reaches the workers through its own startup
file in the virtual environment, which `COVERAGE_PROCESS_START` turns on for this run only, and
this file, loaded as a pytest plugin (`-p test_map`), names each test's coverage by its node id
from its setup to its teardown, so a fixture's work counts for the test that built it. The map
holds, for each function or method of `eda_helper/` and `tests/` (found with `ast`, by file and
name, the innermost function owning a line), the node ids that ran any of its lines. Coverage's
data goes to a temporary folder, since the code audit reads every file of the repo.

`select` reads a diff (`git diff -U0 <base>`) on stdin, and with `--new` the untracked files,
and prints, one per line, the test files that ran the functions the diff changes, each changed
or new test file, each changed module's test file by name, and `tests/repo`; with `--nodes`,
node ids in place of the map's files. A change to a module's top-level lines counts as a change
to every function of the module. On stderr it says which changed code no test reached: a new
function, a function no plain test runs, a file the map doesn't measure. Running git here would
start a process, which the offline policy allows only at reviewed sites, so the diff comes in.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
import tempfile
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import coverage
import pytest

ROOT = Path(__file__).resolve().parent.parent
MAP = ROOT / ".test-map" / "map.json"
MEASURED = ("eda_helper/", "tests/")
TOOLBOX = "eda_helper/"
REPO_TESTS = "tests/repo"
# The name a module's top-level lines are kept under.
MODULE = "<module>"
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")
TEST_FILE = re.compile(r"^tests/.*/test_[^/]*\.py$")
TOOLBOX_MODULE = re.compile(r"^eda_helper/([^/]*)\.py$")


# --- Where each line belongs ---------------------------------------------------------------


def spans_of(source: str) -> list[tuple[str, int, int]]:
    """Each function and method in `source`, as (name, first line, last line), its decorators
    included; a nested one is named after those holding it (`Class.method`, `outer.inner`)."""
    spans: list[tuple[str, int, int]] = []

    def visit(node: ast.AST, prefix: str) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
                name = f"{prefix}{child.name}"
                if not isinstance(child, ast.ClassDef):
                    first = min([child.lineno, *(d.lineno for d in child.decorator_list)])
                    spans.append((name, first, child.end_lineno or child.lineno))
                visit(child, f"{name}.")
            else:
                visit(child, prefix)

    visit(ast.parse(source), "")
    return spans


def owner_of(line: int, spans: list[tuple[str, int, int]]) -> str:
    """The innermost function holding `line`, or MODULE for a top-level line."""
    holding = [(last - first, name) for name, first, last in spans if first <= line <= last]
    if not holding:
        return MODULE
    return min(holding)[1]


# --- Building the map ----------------------------------------------------------------------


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
        spans = spans_of(source)
        for line, contexts in contexts_by_line.items():
            tests = {context for context in contexts if context}
            if tests:
                found.setdefault(f"{file}::{owner_of(line, spans)}", set()).update(tests)
    return found


def map_of(commit: str, found: dict[str, set[str]], exit_code: int) -> dict[str, object]:
    """The map as written: each test once, in `tests`, and each function's tests as indexes
    into it, which keeps the file small."""
    tests = sorted(set().union(*found.values()))
    index = {test: number for number, test in enumerate(tests)}
    functions = {}
    for key in sorted(found):
        functions[key] = sorted(index[test] for test in found[key])
    return {"commit": commit, "built": datetime.now(UTC).isoformat(timespec="seconds"),
            "suite_exit": exit_code, "tests": tests, "functions": functions}


def build(commit: str, workers: str) -> Path:
    """Run the plain suite under coverage and write the map, stamped `commit`."""
    data = Path(tempfile.mkdtemp(prefix="test-map-"))
    config = data / "coveragerc"
    sources = "\n    ".join(str(ROOT / folder) for folder in MEASURED)
    config.write_text(f"[run]\nsource =\n    {sources}\ndata_file = {data / 'coverage'}\n"
                      "parallel = true\n", encoding="utf-8")
    os.environ["COVERAGE_PROCESS_START"] = str(config)
    os.environ["PYTHONPATH"] = os.pathsep.join([str(ROOT / "tools"),
                                                os.environ.get("PYTHONPATH", "")])
    os.chdir(ROOT)
    exit_code = int(pytest.main(["-p", "test_map", "-p", "no:cacheprovider", "-n", workers]))
    measured = coverage.Coverage(config_file=str(config))
    measured.combine()
    combined = measured.get_data()
    lines = {}
    for file in combined.measured_files():
        relative = Path(file).resolve().relative_to(ROOT).as_posix()
        lines[relative] = combined.contexts_by_lineno(file)
    found = tests_by_function(lines, read_source)
    MAP.parent.mkdir(exist_ok=True)
    MAP.write_text(json.dumps(map_of(commit, found, exit_code)), encoding="utf-8")
    return MAP


def read_source(file: str) -> str | None:
    """A repo file's text, or None where there is no such file."""
    path = ROOT / file
    return path.read_text(encoding="utf-8") if path.is_file() else None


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


# --- Selecting the tests near a change -----------------------------------------------------


def changed_lines(diff: str) -> dict[str, set[int]]:
    """Each file `diff` (a `git diff -U0`) changes, with its changed lines in the new file. A
    deletion counts as a change to the line before it (the first line, at a file's start); a
    deleted file is kept by its old name."""
    changed: dict[str, set[int]] = {}
    old = file = None
    for line in diff.splitlines():
        if line.startswith("--- "):
            old = line[6:] if line.startswith("--- a/") else None
        elif line.startswith("+++ "):
            file = line[6:] if line.startswith("+++ b/") else old
        hunk = HUNK.match(line)
        if hunk and file is not None:
            start, count = int(hunk.group(1)), int(hunk.group(2) or "1")
            changed.setdefault(file, set()).update(range(start, start + count) if count
                                                   else {max(start, 1)})
    return changed


def changed_functions(changed: dict[str, set[int]],
                      source_of: Callable[[str], str | None]) -> dict[str, set[str]]:
    """Each measured Python file's changed functions (MODULE for a top-level line), with its
    lines placed in the file as `source_of` gives it; a deleted file has no functions."""
    functions: dict[str, set[str]] = {}
    for file, lines in changed.items():
        source = source_of(file)
        if file.endswith(".py") and file.startswith(MEASURED) and source is not None:
            spans = spans_of(source)
            functions[file] = {owner_of(line, spans) for line in lines}
    return functions


def tests_of(file: str, function: str, test_map: dict) -> set[str] | None:
    """The tests that ran `function` of `file`: for MODULE, those of every function of the
    file; None where the map has none."""
    functions = test_map["functions"]
    if function == MODULE:
        keys = [key for key in functions if key.startswith(f"{file}::")]
    else:
        keys = [f"{file}::{function}"] if f"{file}::{function}" in functions else []
    if not keys:
        return None
    numbers = set().union(*(functions[key] for key in keys))
    return {test_map["tests"][number] for number in numbers}


def selection(changed: dict[str, set[int]], source_of: Callable[[str], str | None],
              test_map: dict) -> tuple[set[str], list[str]]:
    """The node ids that ran the changed functions, and a line for each changed part outside
    a test file that no test reached."""
    nodes: set[str] = set()
    unreached = []
    functions = changed_functions(changed, source_of)
    for file in sorted(changed):
        if file not in functions and file.startswith(TOOLBOX):
            unreached.append(f"{file}: not measured (not Python, or deleted)")
        for function in sorted(functions.get(file, ())):
            tests = tests_of(file, function, test_map)
            if tests is None and not TEST_FILE.match(file):
                unreached.append(f"{file}::{function}: no test reaches it")
            elif tests is not None:
                nodes |= tests
    return nodes, unreached


def by_name(changed: set[str]) -> set[str]:
    """The test files near `changed` by name: each changed test file, and each changed Toolbox
    module's `tests/toolbox/test_<module>.py`."""
    files = {file for file in changed if TEST_FILE.match(file)}
    for file in changed:
        module = TOOLBOX_MODULE.match(file)
        if module:
            files.add(f"tests/toolbox/test_{module.group(1)}.py")
    return files


def select(diff: str, new: list[str], source_of: Callable[[str], str | None],
           test_map: dict) -> tuple[list[str], list[str], list[str]]:
    """The test files to run for `diff` and the `new` untracked files, the node ids the map
    chose, and the changed code no test reached. Files are those the map's tests are in, those
    near the change by name, and tests/repo, each one that exists."""
    changed = changed_lines(diff)
    for file in new:
        source = source_of(file) or ""
        changed.setdefault(file, set()).update(range(1, source.count("\n") + 2))
    nodes, unreached = selection(changed, source_of, test_map)
    files = {node.split("::", 1)[0] for node in nodes} | by_name(set(changed))
    kept = sorted(file for file in files if source_of(file) is not None)
    return [*kept, REPO_TESTS], sorted(nodes), unreached


def main(argv: list[str]) -> int:
    """Build the map, or select the tests for a diff on stdin."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    building = commands.add_parser("build", help="run the plain suite and write the map")
    building.add_argument("commit", help="the checked-out commit the map is stamped with")
    building.add_argument("--workers", default="auto", help="pytest-xdist's -n")
    selecting = commands.add_parser("select", help="the tests for a diff read on stdin")
    selecting.add_argument("--new", nargs="*", default=[], help="untracked files")
    selecting.add_argument("--nodes", action="store_true", help="print node ids, not files")
    stamp = commands.add_parser("commit", help="print the commit the map was built at")
    for command in (selecting, stamp):
        command.add_argument("--map", type=Path, default=MAP, help="the map to read")
    arguments = parser.parse_args(argv)
    if arguments.command == "build":
        print(f"wrote {build(arguments.commit, arguments.workers)}")
        return 0
    test_map = json.loads(arguments.map.read_text(encoding="utf-8"))
    if arguments.command == "commit":
        print(test_map["commit"])
        return 0
    files, nodes, unreached = select(sys.stdin.read(), arguments.new, read_source, test_map)
    print("\n".join(nodes if arguments.nodes else files))
    for line in unreached:
        print(f"unreached: {line}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
