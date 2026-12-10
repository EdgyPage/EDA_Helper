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
or new test file, each changed module's test file by name, and `tests/repo`. A changed
top-level line (a constant, a class attribute, an import) runs only on import, outside any
test, so it is followed by the names it binds instead: to each function using one, in its
module or any importing it, and each test file using one. A new or deleted Toolbox file adds
`FOLDER_TESTS`. With `--nodes` it prints the node ids that ran changed code: fewer, but a test
that only reads what a module-scoped fixture built is not among them, so run the files. On
stderr it says which changed code no test reached: a new function, a function no plain test
runs, a file the map doesn't measure (`rules.json`, a page). Running git here would start a
process, which the offline policy allows only at reviewed sites, so the diff comes in.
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
from dataclasses import dataclass, field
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
# The tests that read the Toolbox's list of files, which a new or deleted file changes, and
# which coverage can't see: that each of its files is imported by `eda_helper`.
FOLDER_TESTS = ("tests/toolbox/test_public_names.py",)
TEST_FILE = re.compile(r"^tests/.*/test_[^/]*\.py$")
TOOLBOX_MODULE = re.compile(r"^eda_helper/([^/]*)\.py$")


# --- Where each line belongs ---------------------------------------------------------------


def spans_of(tree: ast.Module) -> list[tuple[str, int, int]]:
    """Each function and method in a parsed file, as (name, first line, last line), decorators
    included; a nested one is named after those holding it (`Class.method`, `outer.inner`).
    Only statements are looked in, since an expression holds no function definition."""
    spans: list[tuple[str, int, int]] = []

    def visit(node: ast.AST, prefix: str) -> None:
        for child in ast.iter_child_nodes(node):
            if not isinstance(child, ast.stmt | ast.excepthandler | ast.match_case):
                continue
            if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
                name = f"{prefix}{child.name}"
                if not isinstance(child, ast.ClassDef):
                    first = min([child.lineno, *(d.lineno for d in child.decorator_list)])
                    spans.append((name, first, child.end_lineno or child.lineno))
                visit(child, f"{name}.")
            else:
                visit(child, prefix)

    visit(tree, "")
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
        spans = spans_of(ast.parse(source))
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
            spans = spans_of(ast.parse(source))
            functions[file] = {owner_of(line, spans) for line in lines}
    return functions


def tests_of(file: str, function: str, test_map: dict) -> set[str] | None:
    """The tests that ran `function` of `file`, or None where the map has none."""
    numbers = test_map["functions"].get(f"{file}::{function}")
    if numbers is None:
        return None
    return {test_map["tests"][number] for number in numbers}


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


def reached_by_name(file: str, names: set[str], read: dict[str, Parsed],
                    test_map: dict) -> tuple[set[str], set[str]]:
    """The node ids and test files that use `names`, top-level names of `file`, among the
    files `read`: a test file using one is chosen whole, a Toolbox function using one by the
    tests that ran it, and a top-level statement using one is followed in turn by the names it
    binds."""
    nodes: set[str] = set()
    test_files: set[str] = set()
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
                nodes |= tests_of(other, owner, test_map) or set()
            top = {line for line, owner in owners.items() if owner == MODULE}
            if top:
                queue.append((other, frozenset(top_level_names(one.source, top))))
    return nodes, test_files


def python_files(test_map: dict, changed: dict[str, set[int]]) -> list[str]:
    """The measured Python files: those the map's functions are in, and those changed."""
    in_map = {key.split("::", 1)[0] for key in test_map["functions"]}
    return sorted(in_map | {file for file in changed if file.endswith(".py")})


def selection(changed: dict[str, set[int]], source_of: Callable[[str], str | None],
              test_map: dict) -> tuple[set[str], set[str], list[str]]:
    """The node ids that ran the changed functions or use the changed top-level names, the
    test files that use those names, and a line for each changed part outside a test file that
    no test reached."""
    nodes: set[str] = set()
    test_files: set[str] = set()
    unreached = []
    functions = changed_functions(changed, source_of)
    read = {}
    if any(MODULE in owners for owners in functions.values()):
        sources = {file: source_of(file) for file in python_files(test_map, changed)}
        read = {file: parsed(source) for file, source in sources.items() if source}
    for file in sorted(changed):
        if file not in functions and file.startswith(TOOLBOX):
            unreached.append(f"{file}: not measured (not Python, or deleted)")
        for function in sorted(functions.get(file, set()) - {MODULE}):
            tests = tests_of(file, function, test_map)
            if tests is None and not TEST_FILE.match(file):
                unreached.append(f"{file}::{function}: no test reaches it")
            nodes |= tests or set()
        if MODULE in functions.get(file, set()):
            names = top_level_names(source_of(file) or "", changed[file])
            reached = reached_by_name(file, names, read, test_map)
            nodes |= reached[0]
            test_files |= reached[1]
    return nodes, test_files, unreached


def in_map(file: str, test_map: dict) -> bool:
    """Whether the map measured `file`: a new or deleted file it can't have."""
    return any(key.startswith(f"{file}::") for key in test_map["functions"])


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
    nodes, test_files, unreached = selection(changed, source_of, test_map)
    files = {node.split("::", 1)[0] for node in nodes} | test_files | by_name(set(changed))
    if any(file.startswith(TOOLBOX) and file.endswith(".py") and not in_map(file, test_map)
           for file in changed):
        files |= set(FOLDER_TESTS)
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
