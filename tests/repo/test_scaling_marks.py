"""Every scaling test carries the `scaling` mark (tests/conftest.py).

CI runs the tests marked `scaling` on one job and leaves them out of the other three
(`.github/workflows/dev.yml`), so a test that times or traces a job's growth as its size
doubles, by `scaling.check_time_scales` or `scaling.check_peak_flat`, is marked
`@pytest.mark.scaling`, or its module's `pytestmark` holds the mark. This test reads each test
file under `tests/toolbox` and finds each test that reaches one of the two checks, straight
or through a function of its own file, without the mark. `test_scaling.py` tests the two
checks themselves on small jobs, so it is left out. A planted file shows both ways in.
"""

from __future__ import annotations

import ast
from pathlib import Path

TOOLBOX_TESTS = Path(__file__).resolve().parents[1] / "toolbox"
CHECKS = ("check_time_scales", "check_peak_flat")
# The file that tests the two checks themselves, on small jobs.
HELPER_TESTS = "test_scaling.py"


def unmarked_scaling_tests(source: str) -> list[str]:
    """The names of the tests in `source` that reach a scaling check, straight or through a
    function of the same file, with no `scaling` mark of their own or of their module."""
    tree = ast.parse(source)
    if _module_marked(tree):
        return []
    functions = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
    calls = {name: _called_names(node) for name, node in functions.items()}
    reaching = {name for name, called in calls.items() if called & set(CHECKS)}
    while True:
        more = {name for name, called in calls.items() if called & reaching} - reaching
        if not more:
            break
        reaching |= more
    return [name for name in sorted(reaching)
            if name.startswith("test_") and not _marked(functions[name].decorator_list)]


def _called_names(function: ast.FunctionDef) -> set[str]:
    """The names each call in `function` reaches: `f(...)` and `module.f(...)` alike."""
    names = set()
    for node in ast.walk(function):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                names.add(node.func.id)
            elif isinstance(node.func, ast.Attribute):
                names.add(node.func.attr)
    return names


def _marked(decorators: list[ast.expr]) -> bool:
    """Whether a decorator is `pytest.mark.scaling`."""
    return any("mark.scaling" in ast.unparse(decorator) for decorator in decorators)


def _module_marked(tree: ast.Module) -> bool:
    """Whether the module's `pytestmark` holds `pytest.mark.scaling`."""
    return any(isinstance(node, ast.Assign)
               and any(isinstance(target, ast.Name) and target.id == "pytestmark"
                       for target in node.targets)
               and "mark.scaling" in ast.unparse(node.value) for node in tree.body)


PLANTED = '''
import pytest
import scaling


def helper():
    scaling.check_peak_flat(job, (4, 8))


def test_straight():
    scaling.check_time_scales(job, scaling.ROWS)


def test_through_a_helper():
    helper()


@pytest.mark.scaling
def test_marked():
    scaling.check_time_scales(job, scaling.ROWS)


def test_no_check():
    job()
'''


def test_a_planted_file_s_unmarked_scaling_tests_are_found() -> None:
    assert unmarked_scaling_tests(PLANTED) == ["test_straight", "test_through_a_helper"]


def test_a_module_marked_scaling_passes() -> None:
    assert unmarked_scaling_tests("pytestmark = pytest.mark.scaling\n" + PLANTED) == []


def test_every_scaling_test_carries_the_scaling_mark() -> None:
    found = {path.name: unmarked_scaling_tests(path.read_text(encoding="utf-8"))
             for path in sorted(TOOLBOX_TESTS.glob("test_*.py")) if path.name != HELPER_TESTS}
    assert {name: tests for name, tests in found.items() if tests} == {}
