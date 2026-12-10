"""The test map, `tools/test_map.py`: where each line of a file belongs, what a diff changes,
how the map is built, how it drifts from the tree and is corrected, and which tests a change
selects. Its real runs measure the whole suite under coverage, so here a tiny package is
written to a temporary folder and "measured" by a stand-in that says which functions each
test ran.
"""

from __future__ import annotations

import ast
import threading
import time
from collections.abc import Callable
from pathlib import Path

import pytest

import test_map

SOURCE = '''\
import os

LIMIT = 3


@staticmethod
def decorated() -> None:
    pass


class Shape:
    sides = 4

    def area(self) -> int:
        def helper() -> int:
            return 1
        return helper()


def plain() -> int:
    return LIMIT
'''


def test_a_function_spans_its_decorators_and_a_nested_one_is_named_inside_its_holder() -> None:
    assert test_map.spans_of(ast.parse(SOURCE)) == [
        ("decorated", 6, 8), ("Shape.area", 14, 17), ("Shape.area.helper", 15, 16),
        ("plain", 20, 21)]


def test_a_line_belongs_to_the_innermost_function_holding_it_or_else_to_the_module() -> None:
    spans = test_map.spans_of(ast.parse(SOURCE))
    owners = [test_map.owner_of(line, spans) for line in (1, 6, 12, 14, 16, 17, 21)]
    assert owners == ["<module>", "decorated", "<module>", "Shape.area", "Shape.area.helper",
                      "Shape.area", "plain"]


# --- Reading a diff ------------------------------------------------------------------------

BEFORE = "a\nb\nc\nd\n"
AFTER = "z\na\nB1\nB2\nc\n"
DIFF = """\
diff --git a/eda_helper/x.py b/eda_helper/x.py
--- a/eda_helper/x.py
+++ b/eda_helper/x.py
@@ -0,0 +1 @@
+z
@@ -2 +3,2 @@
-b
+B1
+B2
@@ -4 +5,0 @@
-d
diff --git a/eda_helper/y.py b/eda_helper/y.py
--- a/eda_helper/y.py
+++ b/eda_helper/y.py
@@ -1 +0,0 @@
--- a removed line that reads like a header
diff --git a/eda_helper/new.py b/eda_helper/new.py
--- /dev/null
+++ b/eda_helper/new.py
@@ -0,0 +1,2 @@
+x = 1
+y = 2
diff --git a/eda_helper/gone.py b/eda_helper/gone.py
--- a/eda_helper/gone.py
+++ /dev/null
@@ -1,2 +0,0 @@
-p = 1
-q = 2
"""


def test_a_diff_gives_each_file_s_changed_lines_in_the_new_file() -> None:
    # A deletion marks the line before it, or the first line at a file's start; a deleted file
    # keeps its old name; a removed line that reads like a header is read as a line.
    assert test_map.changed_lines(DIFF) == {
        "eda_helper/x.py": {1, 3, 4, 5}, "eda_helper/y.py": {1},
        "eda_helper/new.py": {1, 2}, "eda_helper/gone.py": {1}}


def test_undoing_a_diff_gives_each_file_s_text_before_it() -> None:
    changes = test_map.changes_of(DIFF)
    assert test_map.base_of(AFTER, changes["eda_helper/x.py"]) == BEFORE
    assert test_map.base_of("", changes["eda_helper/y.py"]) == (
        "-- a removed line that reads like a header\n")
    assert test_map.base_of("x = 1\ny = 2\n", changes["eda_helper/new.py"]) is None
    assert test_map.base_of(None, changes["eda_helper/gone.py"]) == "p = 1\nq = 2\n"


# --- A tiny package, its tests, and a stand-in for coverage ---------------------------------

TREE = {
    "eda_helper/a.py": "LIMIT = 3\n\n\ndef f() -> int:\n    return LIMIT\n\n\n"
                       "def g() -> int:\n    return 2\n",
    "eda_helper/b.py": "from .a import g\n\n\ndef h() -> int:\n    return g()\n",
    "tests/toolbox/test_a.py": "from eda_helper.a import f\n\n\n"
                               "def test_f() -> None:\n    assert f() == 3\n",
    "tests/toolbox/test_b.py": "from eda_helper.b import h\n\n\n"
                               "def test_h() -> None:\n    assert h() == 2\n",
}
# Which functions each test runs, by test file.
RAN = {
    "tests/toolbox/test_a.py": {"tests/toolbox/test_a.py::test_f": ["eda_helper/a.py::f"]},
    "tests/toolbox/test_b.py": {"tests/toolbox/test_b.py::test_h": ["eda_helper/b.py::h",
                                                                    "eda_helper/a.py::g"]},
}


def written(root: Path, files: dict[str, str]) -> Path:
    """`root` holding `files`, each path with its text."""
    for file, text in files.items():
        (root / file).parent.mkdir(parents=True, exist_ok=True)
        (root / file).write_text(text, encoding="utf-8")
    return root


def stand_in(root: Path, ran: dict[str, dict[str, list[str]]],
             runs: list[list[str]]) -> test_map.Measure:
    """A stand-in for a run under coverage: each test in the files asked for (all, for none)
    "runs" the first line of each function `ran` gives it, in the tree as it is at `root`.
    Each run's files are added to `runs`."""

    def measure(files: list[str]) -> dict[str, dict[int, list[str]]]:
        runs.append(files)
        lines: dict[str, dict[int, list[str]]] = {}
        for test_file in files or sorted(ran):
            for node, keys in ran.get(test_file, {}).items():
                for key in keys:
                    file, name = key.split("::")
                    spans = test_map.spans_of(ast.parse((root / file).read_text("utf-8")))
                    line = next(first for found, first, _ in spans if found == name)
                    lines.setdefault(file, {}).setdefault(line, []).append(node)
        return lines

    return measure


@pytest.fixture
def package(tmp_path: Path) -> tuple[Path, Path]:
    """The tiny package's folder, and where its map is, built."""
    root = written(tmp_path / "repo", TREE)
    path = root / ".test-map" / "map.json"
    test_map.build(root, path, stand_in(root, RAN, []))
    return root, path


def drift_of(root: Path, path: Path) -> test_map.Drift:
    """How the tree at `root` has drifted from the map at `path`."""
    return test_map.drift(test_map.read_map(path), test_map.tree_sources(root))


def test_building_twice_gives_the_same_bytes_with_no_path_of_this_computer(
        package: tuple[Path, Path], tmp_path: Path) -> None:
    root, path = package
    again = tmp_path / "again.json"
    test_map.build(root, again, stand_in(root, RAN, []))
    assert again.read_bytes() == path.read_bytes()
    assert str(tmp_path) not in path.read_text(encoding="utf-8")
    assert drift_of(root, path).lines() == []


def test_editing_one_function_drifts_exactly_it(package: tuple[Path, Path]) -> None:
    root, path = package
    written(root, {"eda_helper/a.py": TREE["eda_helper/a.py"].replace("return 2", "return 5")})
    assert drift_of(root, path).lines() == ["changed: eda_helper/a.py::g"]


def test_a_formatting_change_outside_a_function_is_not_drift(
        package: tuple[Path, Path]) -> None:
    root, path = package
    text = TREE["eda_helper/a.py"].replace("LIMIT = 3", "# The cap.\nLIMIT=3  # three\n\n")
    written(root, {"eda_helper/a.py": text})
    found = drift_of(root, path)
    assert (found.lines(), found.names) == ([], {})


def test_a_changed_top_level_name_and_a_changed_test_file_are_drift(
        package: tuple[Path, Path]) -> None:
    root, path = package
    written(root, {"eda_helper/a.py": TREE["eda_helper/a.py"].replace("= 3", "= 4"),
                   "tests/toolbox/test_b.py": TREE["tests/toolbox/test_b.py"] + "\nX = 1\n"})
    found = drift_of(root, path)
    assert found.lines() == ["changed: eda_helper/a.py::<module>",
                             "test file: tests/toolbox/test_b.py"]
    assert found.names == {"eda_helper/a.py": {"LIMIT"}}


def test_update_reruns_only_what_the_drift_needs_and_replaces_only_those_tests(
        package: tuple[Path, Path]) -> None:
    root, path = package
    written(root, {"eda_helper/a.py": TREE["eda_helper/a.py"].replace("return 2", "return 5")})
    runs: list[list[str]] = []
    # Rerun, test_h no longer reaches g.
    now = {**RAN, "tests/toolbox/test_b.py": {
        "tests/toolbox/test_b.py::test_h": ["eda_helper/b.py::h"]}}
    found, rerun = test_map.update(root, path, stand_in(root, now, runs))
    assert found.lines() == ["changed: eda_helper/a.py::g"]
    assert runs == [["tests/toolbox/test_b.py"]] and rerun == ["tests/toolbox/test_b.py"]
    corrected = test_map.read_map(path)
    assert test_map.tests_of("eda_helper/a.py", "g", corrected) == set()
    assert test_map.tests_of("eda_helper/a.py", "f", corrected) == {
        "tests/toolbox/test_a.py::test_f"}
    assert test_map.tests_of("eda_helper/b.py", "h", corrected) == {
        "tests/toolbox/test_b.py::test_h"}
    assert drift_of(root, path).lines() == []


def test_a_new_function_no_test_reaches_is_kept_as_unreached_not_as_drift(
        package: tuple[Path, Path]) -> None:
    root, path = package
    written(root, {"eda_helper/a.py": TREE["eda_helper/a.py"] + "\n\ndef k() -> int:\n"
                                                                "    return 1\n"})
    runs: list[list[str]] = []
    found, _ = test_map.update(root, path, stand_in(root, RAN, runs))
    assert found.lines() == ["new: eda_helper/a.py::k"]
    assert runs == [["tests/toolbox/test_a.py"]]
    assert test_map.tests_of("eda_helper/a.py", "k", test_map.read_map(path)) == set()
    assert drift_of(root, path).lines() == []
    again: list[list[str]] = []
    test_map.update(root, path, stand_in(root, RAN, again))
    assert again == []


def test_a_second_updater_waits_for_the_lock(package: tuple[Path, Path],
                                             monkeypatch: pytest.MonkeyPatch) -> None:
    _, path = package
    monkeypatch.setattr(test_map, "LOCK_WAIT", 0.05)
    lock = path.with_suffix(".lock")
    lock.write_text("1", encoding="utf-8")
    threading.Timer(0.3, lock.unlink).start()
    started = time.monotonic()
    with test_map.locked(path):
        waited = time.monotonic() - started
        assert lock.exists()
    assert waited >= 0.25 and not lock.exists()


# --- Selecting the tests near a change -----------------------------------------------------


def reader(root: Path) -> Callable[[str], str | None]:
    """A reader of the files under `root`."""

    def source_of(file: str) -> str | None:
        path = root / file
        return path.read_text(encoding="utf-8") if path.is_file() else None

    return source_of


def g_returns(before: str, after: str) -> str:
    """A `git diff -U0` changing what `g` of a.py returns."""
    return ("--- a/eda_helper/a.py\n+++ b/eda_helper/a.py\n@@ -9 +9 @@\n"
            f"-    return {before}\n+    return {after}\n")


def test_a_changed_function_selects_the_tests_that_ran_it_and_its_module_s_by_name(
        package: tuple[Path, Path]) -> None:
    root, path = package
    written(root, {"eda_helper/a.py": TREE["eda_helper/a.py"].replace("return 2", "return 7")})
    files, nodes, notes = test_map.select(g_returns("2", "7"), [], reader(root),
                                          test_map.read_map(path))
    assert files == ["tests/toolbox/test_a.py", "tests/toolbox/test_b.py", "tests/repo"]
    assert nodes == ["tests/toolbox/test_b.py::test_h"]
    assert notes == []


def test_an_entry_drifted_from_the_change_s_base_is_not_used_but_named_and_taken_by_name(
        package: tuple[Path, Path]) -> None:
    # The map was built with g returning 2; the base has it return 5, the change 7.
    root, path = package
    written(root, {"eda_helper/a.py": TREE["eda_helper/a.py"].replace("return 2", "return 7")})
    files, nodes, notes = test_map.select(g_returns("5", "7"), [], reader(root),
                                          test_map.read_map(path))
    assert (files, nodes) == (["tests/toolbox/test_a.py", "tests/repo"], [])
    assert notes == ["stale map: changed: eda_helper/a.py::g",
                     "stale map, so by name: eda_helper/a.py::g"]


def test_a_changed_top_level_name_is_followed_to_each_use_in_any_file_importing_it(
        package: tuple[Path, Path]) -> None:
    root, path = package
    written(root, {"eda_helper/c.py": "from . import a\n\nTWICE = a.LIMIT * 2\n\n\n"
                                      "def twice() -> int:\n    return TWICE\n"})
    ran = {**RAN, "tests/toolbox/test_c.py": {
        "tests/toolbox/test_c.py::test_twice": ["eda_helper/c.py::twice"]}}
    written(root, {"tests/toolbox/test_c.py": "def test_twice() -> None:\n    pass\n"})
    test_map.build(root, path, stand_in(root, ran, []))
    written(root, {"eda_helper/a.py": TREE["eda_helper/a.py"].replace("= 3", "= 4")})
    diff = "--- a/eda_helper/a.py\n+++ b/eda_helper/a.py\n@@ -1 +1 @@\n-LIMIT = 3\n+LIMIT = 4\n"
    files, _, notes = test_map.select(diff, [], reader(root), test_map.read_map(path))
    # LIMIT reaches f in its own module and, through TWICE, twice; not g or h.
    assert files == ["tests/toolbox/test_a.py", "tests/toolbox/test_c.py", "tests/repo"]
    assert notes == []


def test_a_new_toolbox_file_selects_the_tests_that_read_the_toolbox_s_files(
        package: tuple[Path, Path]) -> None:
    root, path = package
    written(root, {"eda_helper/new.py": "x = 1\n",
                   **dict.fromkeys(test_map.FOLDER_TESTS, "")})
    files, _, notes = test_map.select("", ["eda_helper/new.py"], reader(root),
                                      test_map.read_map(path))
    assert files == [*test_map.FOLDER_TESTS, "tests/repo"]
    assert notes == []


def test_changed_code_no_test_reached_is_named(package: tuple[Path, Path]) -> None:
    root, path = package
    written(root, {"eda_helper/rules.json": "{}\n"})
    diff = "--- a/eda_helper/rules.json\n+++ b/eda_helper/rules.json\n@@ -1 +1 @@\n-{ }\n+{}\n"
    files, _, notes = test_map.select(diff, [], reader(root), test_map.read_map(path))
    assert files == ["tests/repo"]
    assert notes == ["unreached: eda_helper/rules.json: not measured (not Python, or deleted)"]


def test_top_level_names_are_those_a_changed_top_level_line_binds() -> None:
    source = ("from x import (\n    a,\n    b,\n)\n\nC = 1\n\n\nclass D:\n    e = 2\n\n"
              "    def f(self) -> None:\n        pass\n")
    # A changed method line is the map's to follow; an import binds only its changed names.
    assert test_map.top_level_names(source, {3, 13}) == {"b"}
    assert test_map.top_level_names(source, {1, 6, 10}) == {"a", "b", "C", "D"}
