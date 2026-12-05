"""No Python loop over rows (docs/agents/standards.md, "No Python loop over rows").

The Toolbox works on 1,000,000 rows, so a job done on every row is a numpy or pandas
operation. This test reads every Toolbox file's code and refuses the forms that call Python
once per row:

- `.iterrows()`, `apply(axis=1)`, `applymap`, `np.vectorize` and `np.frompyfunc`, found by
  name wherever they are reached;
- `.map(...)` given a callable (a lambda, a function, a method such as `str.strip`, a
  `partial`), which is `DataFrame.map` and `Series.map` with a callable. With a dict or a
  Series, pandas looks each value up instead, so that `.map` passes;
- a comprehension or a `for` loop straight over a Series or a column: over a name hinted
  `pd.Series`, a column of a name hinted `pd.DataFrame` (`table["value"]`, `table[name]`), or
  a name set to such a column, alone, through `zip` or `enumerate`, or as its `.values`,
  `.array`, `.to_numpy()`, `.tolist()`, `.to_list()` or `.items()`;
- `.itertuples()`.

`page.py` and the two chart modules step over summary tables (a table's rows written into a
page, a mark drawn for each bin or pair), so `.itertuples()` and a loop over a column pass in
those three files alone.

A loop over a column the hints don't name (a table an Artifact holds, read back) is the
reviewer's, as are `.str` on every value, a loop over distinct values and `.tolist()` feeding a
loop. Each form is planted below, and each planted example must be found.
"""

from __future__ import annotations

import ast
from collections import Counter
from pathlib import Path

import pytest

TOOLBOX = Path(__file__).resolve().parents[2] / "eda_helper"
# The forms found by the name of what is reached, wherever it is reached.
FORMS_BY_NAME = {"iterrows": "iterrows", "applymap": "applymap",
                 "vectorize": "np.vectorize", "frompyfunc": "np.frompyfunc"}
# The files that step over a summary table's rows, with .itertuples() or a loop over a column:
# the page module, which writes a table's rows, and the two chart modules, which draw a mark for
# each.
SUMMARY_TABLE_FILES = ("page.py", "charts_distributions.py", "charts_findings.py")
# Python's own functions a `.map` might be given, each called once per value.
PYTHON_FUNCTIONS = ("str", "int", "float", "bool", "len", "repr", "round", "abs", "format",
                    "type", "hash")
# The hints that name a Series and a DataFrame.
SERIES_HINTS = ("pd.Series", "pd.Series | None", "Series", "Series | None")
FRAME_HINTS = ("pd.DataFrame", "pd.DataFrame | None", "DataFrame", "DataFrame | None")
# What gives a Series' own values to step over, as an attribute and as a method.
VALUES_ATTRIBUTES = ("values", "array")
VALUES_METHODS = ("to_numpy", "tolist", "to_list", "items")
# What steps over the values it is given, side by side.
PAIRINGS = ("zip", "enumerate")
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
SCOPES = (*FUNCTIONS, ast.ClassDef)
SERIES_LOOP = "a loop over a Series or a column"

# Breaks a sweep left, each for its file's next ticket to fix (ticket 09's Comments say which
# and how): the test allows each at this count only, and fails once the count changes, so the
# list only shrinks.
LEFT_FOR_THEIR_TICKETS = Counter({
    ("suite_tests.py", "itertuples"): 1,
    ("example.py", SERIES_LOOP): 3,
})


def toolbox_trees() -> list[tuple[str, ast.Module]]:
    """Each Toolbox file's name and its code's tree."""
    return [(path.name, ast.parse(path.read_text(encoding="utf-8")))
            for path in sorted(TOOLBOX.glob("*.py"))]


def method_name_of(call: ast.Call) -> str | None:
    """The name of the method `call` calls, such as "map" for `values.map(...)`, or None
    where it calls no method."""
    if isinstance(call.func, ast.Attribute):
        return call.func.attr
    return None


def is_apply_by_row(call: ast.Call) -> bool:
    """Whether `call` is `.apply(...)` given `axis=1` or `axis="columns"`, by name or as its
    second argument."""
    if method_name_of(call) != "apply":
        return False
    axes = [keyword.value for keyword in call.keywords if keyword.arg == "axis"]
    if len(call.args) >= 2:
        axes.append(call.args[1])
    return any(isinstance(axis, ast.Constant) and axis.value in (1, "columns") for axis in axes)


def is_a_callable(given: ast.expr, functions: set[str]) -> bool:
    """Whether `given` is a callable: a lambda, a method such as `str.strip`, a `partial`, a
    function the file defines or imports, or one of Python's own."""
    if isinstance(given, (ast.Lambda, ast.Attribute)):
        return True
    if isinstance(given, ast.Call):
        return ast.unparse(given.func) in ("partial", "functools.partial")
    if isinstance(given, ast.Name):
        return given.id in functions or given.id in PYTHON_FUNCTIONS
    return False


def is_map_with_a_callable(call: ast.Call, functions: set[str]) -> bool:
    """Whether `call` is `.map(...)` given a callable, which calls Python once per value."""
    return (method_name_of(call) == "map" and len(call.args) >= 1
            and is_a_callable(call.args[0], functions))


def call_form_of(call: ast.Call, file_name: str, functions: set[str]) -> str | None:
    """The row loop `call` is, of the forms a call takes, or None."""
    if is_apply_by_row(call):
        return "apply(axis=1)"
    if is_map_with_a_callable(call, functions):
        return "map with a callable"
    if method_name_of(call) == "itertuples" and file_name not in SUMMARY_TABLE_FILES:
        return "itertuples"
    return None


def name_forms_of(node: ast.AST) -> list[str]:
    """The row loops `node` reaches by name: an attribute, or a name imported."""
    if isinstance(node, ast.Attribute) and node.attr in FORMS_BY_NAME:
        return [FORMS_BY_NAME[node.attr]]
    if isinstance(node, ast.ImportFrom):
        return [FORMS_BY_NAME[alias.name] for alias in node.names
                if alias.name in FORMS_BY_NAME]
    return []


def own_nodes(function: ast.FunctionDef | ast.AsyncFunctionDef) -> list[ast.AST]:
    """Every node of `function`'s body, but those of a function or class defined in it, which
    have names of their own."""
    nodes = []
    waiting = list(ast.iter_child_nodes(function))
    while waiting:
        node = waiting.pop()
        nodes.append(node)
        if not isinstance(node, SCOPES):
            waiting.extend(ast.iter_child_nodes(node))
    return nodes


def hinted_names(function: ast.FunctionDef | ast.AsyncFunctionDef, nodes: list[ast.AST],
                 hints: tuple[str, ...]) -> set[str]:
    """The names `function` hints as one of `hints`: its arguments, and names it hints as it
    sets them."""
    arguments = function.args
    every_argument = [*arguments.posonlyargs, *arguments.args, *arguments.kwonlyargs]
    names = {argument.arg for argument in every_argument
             if argument.annotation is not None and ast.unparse(argument.annotation) in hints}
    for node in nodes:
        is_hinted = isinstance(node, ast.AnnAssign) and ast.unparse(node.annotation) in hints
        if is_hinted and isinstance(node.target, ast.Name):
            names.add(node.target.id)
    return names


def is_a_column(node: ast.expr, frames: set[str]) -> bool:
    """Whether `node` is a column of a table: `table["value"]` or `table[name]`, `table` a
    name hinted `pd.DataFrame`."""
    if not isinstance(node, ast.Subscript) or not isinstance(node.value, ast.Name):
        return False
    by_name = isinstance(node.slice, ast.Name)
    by_text = isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str)
    return node.value.id in frames and (by_name or by_text)


def series_names(nodes: list[ast.AST], hinted: set[str], frames: set[str]) -> set[str]:
    """The names that hold a Series: those `hinted` so, and those set to a column."""
    names = set(hinted)
    for node in nodes:
        is_one_name = isinstance(node, ast.Assign) and len(node.targets) == 1
        if is_one_name and isinstance(node.targets[0], ast.Name) and is_a_column(node.value,
                                                                                  frames):
            names.add(node.targets[0].id)
    return names


def is_a_series(node: ast.expr, series: set[str], frames: set[str]) -> bool:
    """Whether `node` is a Series by one of the names `series`, or a column of a table
    named in `frames`."""
    return (isinstance(node, ast.Name) and node.id in series) or is_a_column(node, frames)


def stepped_over_of(iterable: ast.expr) -> list[ast.expr]:
    """What a loop over `iterable` steps over the values of: each thing `zip` or `enumerate`
    is given, and a Series itself where the loop reads its values or items."""
    is_call = isinstance(iterable, ast.Call)
    if is_call and isinstance(iterable.func, ast.Name) and iterable.func.id in PAIRINGS:
        inner = []
        for given in iterable.args:
            inner += stepped_over_of(given)
        return inner
    if isinstance(iterable, ast.Attribute) and iterable.attr in VALUES_ATTRIBUTES:
        return [iterable.value]
    if is_call and method_name_of(iterable) in VALUES_METHODS:
        return [iterable.func.value]
    return [iterable]


def loop_iterables(nodes: list[ast.AST]) -> list[ast.expr]:
    """What each comprehension and `for` loop among `nodes` steps over."""
    iterables = []
    for node in nodes:
        if isinstance(node, (ast.comprehension, ast.For, ast.AsyncFor)):
            iterables.append(node.iter)
    return iterables


def loops_over_series_in(function: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    """How many loops of `function`'s own body step over a Series or a column."""
    nodes = own_nodes(function)
    frames = hinted_names(function, nodes, FRAME_HINTS)
    series = series_names(nodes, hinted_names(function, nodes, SERIES_HINTS), frames)
    found = 0
    for iterable in loop_iterables(nodes):
        if any(is_a_series(values, series, frames) for values in stepped_over_of(iterable)):
            found += 1
    return found


def function_names_of(tree: ast.Module) -> set[str]:
    """The names of the functions a file defines, and of those it imports: each name it
    imports but an UPPERCASE one, which names a constant, such as a dict to look a value up
    in."""
    names = {node.name for node in ast.walk(tree) if isinstance(node, FUNCTIONS)}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            names |= {alias.asname or alias.name for alias in node.names
                      if not (alias.asname or alias.name).isupper()}
    return names


def row_loops_in(file_name: str, tree: ast.Module) -> list[str]:
    """Each row loop of a Toolbox file's code, as the form it takes."""
    functions = function_names_of(tree)
    found = []
    for node in ast.walk(tree):
        found += name_forms_of(node)
        if isinstance(node, ast.Call):
            form = call_form_of(node, file_name, functions)
            if form is not None:
                found.append(form)
        is_function = isinstance(node, FUNCTIONS)
        if is_function and file_name not in SUMMARY_TABLE_FILES:
            found += [SERIES_LOOP] * loops_over_series_in(node)
    return found


def every_row_loop() -> Counter[tuple[str, str]]:
    """Every row loop of the Toolbox, by its file and form, and how many times."""
    found: Counter[tuple[str, str]] = Counter()
    for file_name, tree in toolbox_trees():
        for form in row_loops_in(file_name, tree):
            found[(file_name, form)] += 1
    return found


def test_the_toolbox_has_no_row_loop_but_those_left_for_their_tickets() -> None:
    assert every_row_loop() == LEFT_FOR_THEIR_TICKETS


SERIES_FUNCTION = "def f(values: pd.Series, table: pd.DataFrame, name: str) -> None:\n    "
# A planted example of each form the test refuses, and the form it is found as.
PLANTED = [
    ("for _, row in table.iterrows():\n    pass\n", "iterrows"),
    ("table.apply(score, axis=1)\n", "apply(axis=1)"),
    ('table.apply(score, axis="columns")\n', "apply(axis=1)"),
    ("table.apply(score, 1)\n", "apply(axis=1)"),
    ("table.applymap(str)\n", "applymap"),
    ("table.map(len)\n", "map with a callable"),
    ("values.map(lambda value: value * 2)\n", "map with a callable"),
    ("values.map(str.strip)\n", "map with a callable"),
    ("values.map(partial(round, ndigits=2))\n", "map with a callable"),
    ("def double(x: float) -> float:\n    return x * 2\nvalues.map(double)\n",
     "map with a callable"),
    ("from .text import number_text\nvalues.map(number_text)\n", "map with a callable"),
    ("np.vectorize(score)\n", "np.vectorize"),
    ("from numpy import vectorize\n", "np.vectorize"),
    ("np.frompyfunc(score, 1, 1)\n", "np.frompyfunc"),
    ("for row in table.itertuples():\n    pass\n", "itertuples"),
    (f"{SERIES_FUNCTION}return [str(value) for value in values]\n", SERIES_LOOP),
    (f'{SERIES_FUNCTION}return [str(value) for value in table["value"]]\n', SERIES_LOOP),
    (f"{SERIES_FUNCTION}return {{value for value in table[name].to_numpy()}}\n", SERIES_LOOP),
    (f"{SERIES_FUNCTION}return [a for a, b in zip(values.tolist(), range(3))]\n", SERIES_LOOP),
    (f"{SERIES_FUNCTION}for key, value in values.items():\n        pass\n", SERIES_LOOP),
    (f'{SERIES_FUNCTION}column = table["value"]\n    return [v for v in column.values]\n',
     SERIES_LOOP),
    ("def f(values: pd.Series | None) -> None:\n    for i, v in enumerate(values):\n"
     "        pass\n", SERIES_LOOP),
    ("def f(values: Series) -> None:\n    return [v for v in values]\n", SERIES_LOOP),
]


@pytest.mark.parametrize(("source", "form"), PLANTED)
def test_each_form_is_found_in_a_planted_example(source: str, form: str) -> None:
    assert row_loops_in("planted.py", ast.parse(source)) == [form]


# What looks like a row loop and isn't: a lookup, a loop over columns or a few names, a fitted
# tree's apply, a dict of Series, and a function defined inside, which has its own names.
PASSING = [
    'values.map({"a": 1, "b": 2})\n',
    "values.map(LEVEL_NAMES)\n",
    "from .units import LEVEL_NAMES\nvalues.map(LEVEL_NAMES)\n",
    "table.apply(np.sum)\n",
    "tree.apply(design)\n",
    f"{SERIES_FUNCTION}return [str(column) for column in table]\n",
    f"{SERIES_FUNCTION}return [column for column in table.columns]\n",
    f'{SERIES_FUNCTION}return [part for part in ["a", "b"]]\n',
    "def f(values: dict[str, pd.Series]) -> None:\n    for name, v in values.items():\n"
    "        pass\n",
    "def f(values: pd.Series) -> None:\n    def g(values: list[str]) -> None:\n"
    "        return [v for v in values]\n",
]


@pytest.mark.parametrize("source", PASSING)
def test_what_is_not_a_row_loop_passes(source: str) -> None:
    assert row_loops_in("planted.py", ast.parse(source)) == []


def test_a_summary_table_s_rows_pass_in_the_page_and_chart_modules() -> None:
    for source in ("for row in table.itertuples():\n    pass\n",
                   f'{SERIES_FUNCTION}return [a for a, b in zip(table["a"], table["b"])]\n'):
        for file_name in SUMMARY_TABLE_FILES:
            assert row_loops_in(file_name, ast.parse(source)) == []


def test_a_loop_over_two_columns_at_once_is_one_row_loop() -> None:
    source = f'{SERIES_FUNCTION}return [a for a, b in zip(table["a"], values)]\n'
    assert row_loops_in("planted.py", ast.parse(source)) == [SERIES_LOOP]
