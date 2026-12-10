"""The test map, `tools/test_map.py`: where each line of a file belongs, what a diff changes,
and which tests a change selects. Its build runs the whole suite, so only its parts are
tested here, on sources and diffs written for the test.
"""

from __future__ import annotations

from collections.abc import Callable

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


def sources(files: dict[str, str]) -> Callable[[str], str | None]:
    """A reader of the repo's files that holds only `files`."""
    return files.get


def test_a_function_spans_its_decorators_and_a_nested_one_is_named_inside_its_holder() -> None:
    assert test_map.spans_of(SOURCE) == [
        ("decorated", 6, 8), ("Shape.area", 14, 17), ("Shape.area.helper", 15, 16),
        ("plain", 20, 21)]


def test_a_line_belongs_to_the_innermost_function_holding_it_or_else_to_the_module() -> None:
    spans = test_map.spans_of(SOURCE)
    owners = [test_map.owner_of(line, spans) for line in (1, 6, 12, 14, 16, 17, 21)]
    assert owners == ["<module>", "decorated", "<module>", "Shape.area", "Shape.area.helper",
                      "Shape.area", "plain"]


DIFF = """\
diff --git a/eda_helper/a.py b/eda_helper/a.py
--- a/eda_helper/a.py
+++ b/eda_helper/a.py
@@ -3 +3,2 @@ x
@@ -10,2 +11,0 @@ y
@@ -1,0 +1 @@
diff --git a/eda_helper/new.py b/eda_helper/new.py
--- /dev/null
+++ b/eda_helper/new.py
@@ -0,0 +1,2 @@
diff --git a/eda_helper/gone.py b/eda_helper/gone.py
--- a/eda_helper/gone.py
+++ /dev/null
@@ -1,4 +0,0 @@
"""


def test_a_diff_gives_each_file_s_changed_lines_in_the_new_file() -> None:
    # A deletion marks the line before it, or the first line at a file's start; a deleted file
    # keeps its old name.
    assert test_map.changed_lines(DIFF) == {
        "eda_helper/a.py": {1, 3, 4, 11}, "eda_helper/new.py": {1, 2},
        "eda_helper/gone.py": {1}}


def test_each_function_s_tests_are_those_that_ran_any_of_its_lines_outside_collection() -> None:
    lines = {"eda_helper/a.py": {14: ["t1"], 16: ["t2", ""], 21: ["t3"], 3: [""], 1: ["t4"]}}
    found = test_map.tests_by_function(lines, sources({"eda_helper/a.py": SOURCE}))
    assert found == {"eda_helper/a.py::Shape.area": {"t1"},
                     "eda_helper/a.py::Shape.area.helper": {"t2"},
                     "eda_helper/a.py::plain": {"t3"}, "eda_helper/a.py::<module>": {"t4"}}


FOUND = {
    "eda_helper/a.py::plain": {"tests/toolbox/test_b.py::test_plain"},
    "eda_helper/a.py::Shape.area": {"tests/toolbox/test_c.py::test_area[1]",
                                    "tests/toolbox/test_b.py::test_plain"},
}
FILES = {"eda_helper/a.py": SOURCE, "eda_helper/rules.json": "{}",
         "tests/toolbox/test_a.py": "", "tests/toolbox/test_b.py": "",
         "tests/toolbox/test_c.py": ""}


def diff_of(file: str, *hunks: str) -> str:
    """A `git diff -U0` of `file` with `hunks`."""
    return "\n".join([f"--- a/{file}", f"+++ b/{file}", *hunks]) + "\n"


def test_the_map_keeps_each_test_once_and_each_function_s_tests_as_indexes() -> None:
    written = test_map.map_of("abc123", FOUND, 0)
    assert written["tests"] == ["tests/toolbox/test_b.py::test_plain",
                                "tests/toolbox/test_c.py::test_area[1]"]
    assert written["functions"] == {"eda_helper/a.py::Shape.area": [0, 1],
                                    "eda_helper/a.py::plain": [0]}
    assert test_map.tests_of("eda_helper/a.py", "plain", written) == {
        "tests/toolbox/test_b.py::test_plain"}


def test_a_changed_function_selects_the_tests_that_ran_it_and_its_module_s_by_name() -> None:
    written = test_map.map_of("abc123", FOUND, 0)
    files, nodes, unreached = test_map.select(
        diff_of("eda_helper/a.py", "@@ -21 +21 @@"), [], sources(FILES), written)
    assert files == ["tests/toolbox/test_a.py", "tests/toolbox/test_b.py", "tests/repo"]
    assert nodes == ["tests/toolbox/test_b.py::test_plain"]
    assert unreached == []


def test_a_top_level_change_selects_the_tests_of_every_function_of_its_module() -> None:
    written = test_map.map_of("abc123", FOUND, 0)
    files, _, _ = test_map.select(diff_of("eda_helper/a.py", "@@ -3 +3 @@"), [],
                                  sources(FILES), written)
    assert files == ["tests/toolbox/test_a.py", "tests/toolbox/test_b.py",
                     "tests/toolbox/test_c.py", "tests/repo"]


def test_changed_code_no_test_reached_is_named() -> None:
    written = test_map.map_of("abc123", FOUND, 0)
    diff = diff_of("eda_helper/a.py", "@@ -7 +7 @@") + diff_of("eda_helper/rules.json",
                                                              "@@ -1 +1 @@")
    files, nodes, unreached = test_map.select(diff, [], sources(FILES), written)
    assert (files, nodes) == (["tests/toolbox/test_a.py", "tests/repo"], [])
    assert unreached == ["eda_helper/a.py::decorated: no test reaches it",
                         "eda_helper/rules.json: not measured (not Python, or deleted)"]


def test_an_untracked_test_file_is_selected_whole() -> None:
    written = test_map.map_of("abc123", FOUND, 0)
    new = {**FILES, "tests/toolbox/test_new.py": "x\n"}
    files, _, unreached = test_map.select("", ["tests/toolbox/test_new.py"], sources(new),
                                          written)
    assert (files, unreached) == (["tests/toolbox/test_new.py", "tests/repo"], [])
