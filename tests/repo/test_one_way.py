"""One way per recurring choice (docs/agents/standards.md, the one-way rows marked "Test").

Where the Toolbox makes the same choice again and again, there is one allowed way to make it.
This test reads every Toolbox file's code and holds the rows a test can:

- **A record** is `@dataclass(frozen=True, kw_only=True)`, `dataclass` imported by that name
  from `dataclasses`: no other decorator spelling, no `NamedTuple`, `TypedDict` or
  `namedtuple`, and no `make_dataclass`.
- **An error** is raised only as `ValueError` (a bug in the code); a person's mistake goes
  through `refusals.refuse`, whose one `raise Refused` is the only other `raise`, with a bare
  `raise` that re-raises after cleaning up.
- **A path:** only `paths.py` finds the Toolbox's folder (reads `__file__`) or writes one of
  the fixed names it holds (`run.json`, `lineage.json`, `packet`, `version.txt`, the
  Study's folders and pages), as a whole string in the code.
- **An HTML table:** `<table` is written only in `page.py`, whose `data_table` builds every
  table.
- **An Artifact id** is built only by `artifacts.artifact_id_of`: no f-string, `+` or
  `.format` starting `table:`, `graph:`, `test:` or `check:` anywhere else. A whole id written
  as one string, such as `"table:run-plan"`, builds nothing and passes.

Docstrings are left out: prose may name a file or a tag. Each row's break is planted below, and
each planted example must be found.
"""

from __future__ import annotations

import ast
from collections import Counter
from pathlib import Path

import pytest

from eda_helper import paths

TOOLBOX = Path(__file__).resolve().parents[2] / "eda_helper"
# The one spelling of a record, as its decorator is written.
RECORD = "dataclass(frozen=True, kw_only=True)"
# The other ways to write a record: a class it is based on, and a function that makes one.
OTHER_RECORD_BASES = ("NamedTuple", "typing.NamedTuple", "TypedDict", "typing.TypedDict")
OTHER_RECORD_MAKERS = ("namedtuple", "collections.namedtuple", "make_dataclass",
                       "dataclasses.make_dataclass")
# The fixed names only paths.py writes: each name it holds, but the word that starts a run's
# folder's name ("run"), which is also a word a sentence or a JSON key may hold.
FIXED_NAMES = {value for name, value in vars(paths).items()
               if name.isupper() and isinstance(value, str) and name != "RUN_PREFIX"}
# The one of them that is also a JSON key, of the raw counts behind a score: it is a folder's
# name where it is joined to a path.
NAMES_ALSO_KEYS = {paths.RAW_FOLDER}
# What starts an Artifact id built by hand: the prefix of a Data packet folder, and of a check.
ID_PREFIXES = ("table:", "graph:", "test:", "check:")
# Each row's one file, which may make its choice the way every other file may not.
ROW_HOMES = {"a path": "paths.py", "an HTML table": "page.py",
             "an Artifact id": "artifacts.py"}

# Breaks a sweep left, each for its file's next ticket to fix (ticket 09's Comments say which
# and how): the test allows each at this count only, and fails once the count changes, so the
# list only shrinks.
LEFT_FOR_THEIR_TICKETS: Counter[tuple[str, str]] = Counter()


def toolbox_trees() -> list[tuple[str, ast.Module]]:
    """Each Toolbox file's name and its code's tree."""
    return [(path.relative_to(TOOLBOX).as_posix(), ast.parse(path.read_text(encoding="utf-8")))
            for path in sorted(TOOLBOX.rglob("*.py"))]


def docstrings_of(tree: ast.Module) -> set[ast.Constant]:
    """Every docstring of a module, its classes and its functions."""
    docstrings = set()
    for node in ast.walk(tree):
        is_documented = isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef,
                                          ast.AsyncFunctionDef))
        if is_documented and node.body and isinstance(node.body[0], ast.Expr):
            first = node.body[0].value
            if isinstance(first, ast.Constant) and isinstance(first.value, str):
                docstrings.add(first)
    return docstrings


def code_strings_of(tree: ast.Module) -> list[ast.Constant]:
    """Every string the code holds, an f-string's parts included, docstrings left out."""
    docstrings = docstrings_of(tree)
    return [node for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
            and node not in docstrings]


def is_a_record_break(node: ast.AST) -> bool:
    """Whether `node` writes a record any way but the one: a dataclass decorator spelt
    otherwise, a class based on `NamedTuple` or `TypedDict`, a record made by a function, or
    `dataclass` imported under another name."""
    if isinstance(node, ast.ClassDef):
        decorators = [ast.unparse(decorator) for decorator in node.decorator_list]
        if any("dataclass" in decorator and decorator != RECORD for decorator in decorators):
            return True
        return any(ast.unparse(base) in OTHER_RECORD_BASES for base in node.bases)
    if isinstance(node, ast.Call):
        return ast.unparse(node.func) in OTHER_RECORD_MAKERS
    if isinstance(node, ast.ImportFrom) and node.module == "dataclasses":
        return any(alias.name == "dataclass" and alias.asname is not None
                   for alias in node.names)
    return False


def refusal_raises_of(file_name: str, tree: ast.Module) -> set[ast.Raise]:
    """The one `raise Refused(...)` allowed: inside `refuse`, in `refusals.py`."""
    if file_name != "refusals.py":
        return set()
    allowed = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "refuse":
            allowed |= {inner for inner in ast.walk(node) if isinstance(inner, ast.Raise)}
    return allowed


def is_a_value_error(raised: ast.expr | None) -> bool:
    """Whether a `raise` raises a `ValueError`, or re-raises (a bare `raise`)."""
    if raised is None:
        return True
    if isinstance(raised, ast.Call):
        raised = raised.func
    return isinstance(raised, ast.Name) and raised.id == "ValueError"


def error_breaks_of(file_name: str, tree: ast.Module) -> int:
    """How many `raise`s raise anything but a `ValueError`, a bare re-raise or `refuse`'s own
    `Refused`."""
    allowed = refusal_raises_of(file_name, tree)
    return sum(1 for node in ast.walk(tree) if isinstance(node, ast.Raise)
               and node not in allowed and not is_a_value_error(node.exc))


def path_breaks_of(tree: ast.Module) -> int:
    """How many places find the Toolbox's folder (`__file__`) or write a fixed name."""
    reads_of_file = [node for node in ast.walk(tree)
                     if (isinstance(node, ast.Name) and node.id == "__file__")
                     or (isinstance(node, ast.Attribute) and node.attr == "__file__")]
    joined = {side for node in ast.walk(tree)
              if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div)
              for side in (node.left, node.right)}
    fixed_names = [node for node in code_strings_of(tree) if node.value in FIXED_NAMES
                   and (node.value not in NAMES_ALSO_KEYS or node in joined)]
    return len(reads_of_file) + len(fixed_names)


def table_breaks_of(tree: ast.Module) -> int:
    """How many strings of the code write an HTML table's `<table`."""
    return sum(1 for node in code_strings_of(tree) if "<table" in node.value.lower())


def starts_an_id(node: ast.expr) -> bool:
    """Whether `node` is a string starting with an Artifact id's prefix."""
    return (isinstance(node, ast.Constant) and isinstance(node.value, str)
            and node.value.startswith(ID_PREFIXES))


def is_an_id_built_by_hand(node: ast.AST) -> bool:
    """Whether `node` builds an Artifact id by hand: an f-string, a `+` or a `.format` that
    starts with an id's prefix."""
    if isinstance(node, ast.JoinedStr):
        return bool(node.values) and starts_an_id(node.values[0])
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return starts_an_id(node.left)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        return node.func.attr == "format" and starts_an_id(node.func.value)
    return False


def breaks_by_row_of(file_name: str, tree: ast.Module) -> dict[str, int]:
    """How many times a Toolbox file's code breaks each one-way row, its own row's home
    left out of that row."""
    found = {
        "a record": sum(1 for node in ast.walk(tree) if is_a_record_break(node)),
        "an error": error_breaks_of(file_name, tree),
        "a path": path_breaks_of(tree),
        "an HTML table": table_breaks_of(tree),
        "an Artifact id": sum(1 for node in ast.walk(tree) if is_an_id_built_by_hand(node)),
    }
    for row, home in ROW_HOMES.items():
        if file_name == home:
            found[row] = 0
    return found


def one_way_breaks_in(file_name: str, tree: ast.Module) -> list[str]:
    """Each break of a one-way row in a Toolbox file's code, as the row it breaks."""
    found = []
    for row, count in breaks_by_row_of(file_name, tree).items():
        found += [row] * count
    return found


def every_one_way_break() -> Counter[tuple[str, str]]:
    """Every break of a one-way row in the Toolbox, by its file and row, and how many times."""
    found: Counter[tuple[str, str]] = Counter()
    for file_name, tree in toolbox_trees():
        for row in one_way_breaks_in(file_name, tree):
            found[(file_name, row)] += 1
    return found


def test_the_toolbox_makes_each_choice_one_way_but_the_breaks_left() -> None:
    assert every_one_way_break() == LEFT_FOR_THEIR_TICKETS


def test_the_fixed_names_include_the_ones_a_study_holds() -> None:
    assert {"run.json", "lineage.json", "packet", "version.txt"} <= FIXED_NAMES


# A planted example of each break, and the row it breaks.
PLANTED = [
    ("@dataclass\nclass A:\n    x: int\n", "a record"),
    ("@dataclass(frozen=True)\nclass A:\n    x: int\n", "a record"),
    ("@dataclasses.dataclass(frozen=True, kw_only=True)\nclass A:\n    x: int\n", "a record"),
    ("class A(NamedTuple):\n    x: int\n", "a record"),
    ("class A(TypedDict):\n    x: int\n", "a record"),
    ("A = namedtuple('A', 'x')\n", "a record"),
    ("from dataclasses import dataclass as record\n", "a record"),
    ("raise TypeError('x')\n", "an error"),
    ("raise KeyError\n", "an error"),
    ("raise Refused('x')\n", "an error"),
    ("raise RuntimeError('x') from None\n", "an error"),
    ("folder = Path(__file__).parent\n", "a path"),
    ("folder = eda_helper.__file__\n", "a path"),
    ("run_file = folder / 'run.json'\n", "a path"),
    ("packet = folder / 'packet'\n", "a path"),
    ("raw_data = folder / 'raw' / batch\n", "a path"),
    ("version = (folder / 'version.txt').read_text(encoding='utf-8')\n", "a path"),
    ("html = '<table>'\n", "an HTML table"),
    ("html = f'<TABLE class=\"{name}\">'\n", "an HTML table"),
    ("name = f'table:{column}'\n", "an Artifact id"),
    ("name = f'graph:{first}-{second}'\n", "an Artifact id"),
    ("name = 'test:' + column\n", "an Artifact id"),
    ("name = 'check:{}'.format(number)\n", "an Artifact id"),
]


@pytest.mark.parametrize(("source", "row"), PLANTED)
def test_each_break_is_found_in_a_planted_example(source: str, row: str) -> None:
    assert one_way_breaks_in("planted.py", ast.parse(source)) == [row]


# What makes each choice the one way: a record, a bug, a re-raise, the fixed names read from
# paths, a docstring naming a file or a tag, a whole id written as one string, and an id built
# by artifact_id_of.
PASSING = [
    "@dataclass(frozen=True, kw_only=True)\nclass A:\n    x: int\n",
    "class Refused(Exception):\n    pass\n",
    "b = dataclasses.replace(a, x=1)\n",
    "raise ValueError('a bug')\n",
    "try:\n    pass\nexcept OSError:\n    raise\n",
    "run_file = folder / paths.RUN_FILE\n",
    "counts = held['raw']\n",
    'def f() -> None:\n    """Reads run.json and writes a <table> with Path(__file__)."""\n',
    "name = f'{prefix}:{column}'\n",
    "name = 'table:run-plan'\n",
    "name = artifact_id_of('table:fits', column)\n",
    "text = f'Table: {column}'\n",
]


@pytest.mark.parametrize("source", PASSING)
def test_the_one_way_passes(source: str) -> None:
    assert one_way_breaks_in("planted.py", ast.parse(source)) == []


def test_refuse_alone_raises_refused() -> None:
    source = "def refuse(message: str) -> NoReturn:\n    raise Refused(message)\n"
    assert one_way_breaks_in("refusals.py", ast.parse(source)) == []
    assert one_way_breaks_in("planted.py", ast.parse(source)) == ["an error"]


@pytest.mark.parametrize(("row", "source"), [
    ("a path", "folder = Path(__file__).parent\nname = 'run.json'\n"),
    ("an HTML table", "html = '<table>'\n"),
    ("an Artifact id", "name = f'table:{column}'\n"),
])
def test_each_row_s_home_makes_its_choice(row: str, source: str) -> None:
    assert one_way_breaks_in(ROW_HOMES[row], ast.parse(source)) == []
    assert row in one_way_breaks_in("planted.py", ast.parse(source))
