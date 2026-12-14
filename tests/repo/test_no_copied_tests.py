"""No test is a copy of another: a contract held per module is one parametrized test over the
test registry's list, never the same body pasted into each module's file.

The same-body check is the test inventory's (`.scratch/testing/inventory.py` calls it from
here): two tests are copies when their bodies are identical once the name and docstring are
left out. A group of copies fails here unless T08
(`.scratch/testing/issues/08-which-tests-go.md`) allowed it, and `ALLOWED_COPIES` holds each
allowed group with its reason.
"""

from __future__ import annotations

import ast
import textwrap
from collections import defaultdict
from collections.abc import Iterable
from functools import cache
from pathlib import Path

import pytest

import ci_shards
import test_registry

ROOT = Path(__file__).resolve().parents[2]
INVENTORY = ROOT / ".scratch" / "testing" / "inventory.py"

# The contract lists in tools/test_registry.py, each read by one parametrized test.
CONTRACT_LISTS = ("CHART_MODULES", "WORKFLOW_REPORTS", "WORKFLOW_STEPS", "GUIDE_ENTRIES",
                  "COPILOT_FILES", "COPILOT_INDEXES")


# T08's three groups of copies, same body and different cases, that stay, each with why.
ALLOWED_COPIES: dict[tuple[str, ...], str] = {
    ("test_build_guide.py::test_the_graph_menu_s_files_are_among_the_page_s_sources",
     "test_build_guide.py::test_the_models_table_s_files_are_among_the_page_s_sources"):
        "Same body, different cases: each is parametrized over its own page's files, the "
        "models table's or the graph menu's, and each name states its own promise.",
    ("test_offline_policy.py::test_a_disguised_form_is_found_too",
     "test_offline_policy.py::test_each_forbidden_form_is_found_in_the_toolbox"):
        "Same body, different cases: each is parametrized over its own forms, plain and "
        "disguised, and each name states its own promise.",
    ("test_text.py::test_prose_groups_numbers_that_round_to_a_thousand",
     "test_text.py::test_prose_states_the_magnitude_of_tiny_numbers"):
        "Same body, different cases: each is parametrized over its own numbers, and each "
        "name states its own promise.",
}


def collected_tests(tree: ast.Module) -> list[ast.FunctionDef]:
    """The module's test functions, those of its Test classes included."""
    found = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test"):
            found.append(node)
        elif isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
            found += [inner for inner in node.body
                      if isinstance(inner, ast.FunctionDef) and inner.name.startswith("test")]
    return found


def _body(test: ast.FunctionDef) -> str:
    """The test's body with its docstring left out, as one dump; empty for a body of only a
    docstring."""
    body = test.body
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
            and isinstance(body[0].value.value, str):
        body = body[1:]
    return "\n".join(ast.dump(node, annotate_fields=False) for node in body)


def same_body_groups(paths: Iterable[Path]) -> list[list[str]]:
    """The groups of tests in `paths` whose bodies are identical once the name and docstring
    are left out, each a sorted list of `<file name>::<test>` labels, sorted."""
    by_body: dict[str, list[str]] = defaultdict(list)
    for path in paths:
        for test in collected_tests(ast.parse(Path(path).read_text(encoding="utf-8"))):
            body = _body(test)
            if body:
                by_body[body].append(f"{Path(path).name}::{test.name}")
    return sorted(sorted(labels) for labels in by_body.values() if len(set(labels)) > 1)


@cache
def _all_groups() -> list[list[str]]:
    """The groups of copies among every test file of the repo."""
    return same_body_groups(ROOT / name for name in ci_shards.test_files())


@cache
def _read_by_a_parametrize() -> frozenset[str]:
    """The test registry's names some parametrize mark of the repo's tests reads."""
    return frozenset().union(*(
        _parametrized_over(ast.parse((ROOT / file).read_text(encoding="utf-8")))
        for file in ci_shards.test_files()))


def _plant(folder: Path, name: str, source: str) -> Path:
    """A test file `name` in `folder` holding `source`, dedented."""
    path = folder / name
    path.write_text(textwrap.dedent(source), encoding="utf-8")
    return path


def test_no_test_is_a_copy_of_another_but_the_groups_t08_allowed() -> None:
    copies = [group for group in _all_groups() if tuple(group) not in ALLOWED_COPIES]
    assert copies == [], ("These tests have the same body: make the contract one "
                          "parametrized test over a list in tools/test_registry.py, or drop "
                          f"the copy: {copies}")


def test_a_planted_copy_is_found_whatever_its_name_and_docstring(tmp_path: Path) -> None:
    first = _plant(tmp_path, "test_first.py", '''
        def test_one():
            """One promise."""
            assert sum([1, 2]) == 3
        ''')
    second = _plant(tmp_path, "test_second.py", '''
        class TestHeld:
            def test_two(self):
                """Another promise, worded otherwise."""
                assert sum([1, 2]) == 3
        ''')
    assert same_body_groups([first, second]) == [
        ["test_first.py::test_one", "test_second.py::test_two"]]


def test_tests_whose_bodies_differ_are_no_copy(tmp_path: Path) -> None:
    only = _plant(tmp_path, "test_only.py", '''
        def test_one():
            assert sum([1, 2]) == 3

        def test_two():
            assert sum([1, 3]) == 4

        def helper():
            assert sum([1, 2]) == 3
        ''')
    assert same_body_groups([only]) == []


def test_the_allowed_groups_are_t08_s_three_each_with_its_reason() -> None:
    assert len(ALLOWED_COPIES) == 3
    for group, reason in ALLOWED_COPIES.items():
        assert reason.strip(), group


def test_each_allowed_group_is_still_a_group_of_copies() -> None:
    groups = {tuple(group) for group in _all_groups()}
    assert set(ALLOWED_COPIES) <= groups, set(ALLOWED_COPIES) - groups


def _parametrized_over(tree: ast.Module) -> set[str]:
    """The test registry's names a parametrize mark in `tree` reads its cases from."""
    read = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                and node.func.attr == "parametrize":
            for inner in ast.walk(node):
                if isinstance(inner, ast.Attribute) and isinstance(inner.value, ast.Name) \
                        and inner.value.id == "test_registry":
                    read.add(inner.attr)
    return read


@pytest.mark.parametrize("name", CONTRACT_LISTS)
def test_each_contract_list_is_read_by_a_parametrized_test(name: str) -> None:
    assert hasattr(test_registry, name)
    assert name in _read_by_a_parametrize(), (
        f"No test is parametrized over test_registry.{name}: a module joins its contracts by "
        "being registered there.")


def test_the_inventory_calls_this_check() -> None:
    tree = ast.parse(INVENTORY.read_text(encoding="utf-8"))
    named = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)} | {
        node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)} | {
        alias.name for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
        for alias in node.names}
    assert "same_body_groups" in named
