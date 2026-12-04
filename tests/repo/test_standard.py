"""The standard's rules a test can hold (docs/agents/standards.md, "Simple over short").

ruff holds the rules `pyproject.toml` selects, and this file runs it over the repo. The rest it
reads from the code tree of the Toolbox, `tools/` and the hooks:

- a function's body is at most 50 lines, its docstring left out;
- no conditional expression holds another;
- no `next(...)` with a default: a plain loop, or a named function;
- a comprehension has one `for`, at most one `if`, and no comprehension inside it;
- no walrus;
- a lambda only as a `key=`.

Any break fails: there is no list of known breaks to shrink. Ported from SQL-Composer's test of
the same name.
"""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import offline_policy

ROOT = Path(__file__).resolve().parents[2]
# What the tree rules read: the Toolbox, its tools and the hooks.
READ = (*offline_policy.TOOLBOX, "tools", ".claude/hooks")
LONGEST_BODY = 50
COMPREHENSIONS = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)


def body_lines(function: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    """How many lines a function's body takes, its docstring left out."""
    body = function.body
    if ast.get_docstring(function) is not None:
        body = body[1:]
    if not body:
        return 0
    return body[-1].end_lineno - body[0].lineno + 1


def has_a_comprehension(node: ast.AST) -> bool:
    """Whether a part of a comprehension, or a part of that, is a comprehension itself."""
    return any(isinstance(part, COMPREHENSIONS) for part in ast.walk(node))


def comprehension_parts(
        node: ast.ListComp | ast.SetComp | ast.DictComp | ast.GeneratorExp) -> list[ast.expr]:
    """What a comprehension is made of: its element (a dict's key and value), and its one
    loop's iterable and conditions."""
    if isinstance(node, ast.DictComp):
        parts = [node.key, node.value]
    else:
        parts = [node.elt]
    for generator in node.generators:
        parts += [generator.iter, *generator.ifs]
    return parts


def is_dense_comprehension(
        node: ast.ListComp | ast.SetComp | ast.DictComp | ast.GeneratorExp) -> bool:
    """Whether a comprehension has two `for`s, two `if`s on one, or a comprehension inside."""
    if len(node.generators) > 1:
        return True
    if any(len(generator.ifs) > 1 for generator in node.generators):
        return True
    return any(has_a_comprehension(part) for part in comprehension_parts(node))


def is_chained_conditional(node: ast.IfExp) -> bool:
    """Whether a conditional expression holds another, in any of its three parts."""
    for part in (node.test, node.body, node.orelse):
        if any(isinstance(inner, ast.IfExp) for inner in ast.walk(part)):
            return True
    return False


def is_long_function(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    """Whether a function's body, its docstring left out, is longer than the standard allows."""
    return body_lines(node) > LONGEST_BODY


def is_next_with_a_default(node: ast.Call) -> bool:
    """Whether a call is `next(...)` given a default."""
    return isinstance(node.func, ast.Name) and node.func.id == "next" and len(node.args) == 2


# Each tree rule but the walrus's and the lambda's, which every one of its nodes breaks: the
# nodes it reads, and the test that finds a break.
CHECKS = (
    ((ast.FunctionDef, ast.AsyncFunctionDef), "long body", is_long_function),
    ((ast.IfExp,), "chained conditional", is_chained_conditional),
    ((ast.Call,), "next with a default", is_next_with_a_default),
    (COMPREHENSIONS, "dense comprehension", is_dense_comprehension),
)


def key_lambdas(tree: ast.AST) -> set[ast.Lambda]:
    """Every lambda given as a `key=`, the one place a lambda may stand."""
    allowed = set()
    for node in ast.walk(tree):
        is_a_key = isinstance(node, ast.keyword) and node.arg == "key"
        if is_a_key and isinstance(node.value, ast.Lambda):
            allowed.add(node.value)
    return allowed


def tree_breaks(tree: ast.AST) -> Counter[str]:
    """Each tree rule a module breaks, and how many times."""
    found: Counter[str] = Counter()
    allowed = key_lambdas(tree)
    for node in ast.walk(tree):
        for kinds, rule, breaks in CHECKS:
            if isinstance(node, kinds) and breaks(node):
                found[rule] += 1
        if isinstance(node, ast.NamedExpr):
            found["walrus"] += 1
        if isinstance(node, ast.Lambda) and node not in allowed:
            found["lambda"] += 1
    return found


def every_tree_break() -> list[str]:
    """Every break of the tree rules, as "file: rule (count)"."""
    found = []
    for folder in READ:
        for path in sorted((ROOT / folder).rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for rule, count in sorted(tree_breaks(tree).items()):
                found.append(f"{path.relative_to(ROOT).as_posix()}: {rule} ({count})")
    return found


def test_the_tree_rules_hold() -> None:
    found = every_tree_break()
    assert found == [], "Breaks of docs/agents/standards.md:\n" + "\n".join(found)


def test_each_tree_rule_finds_what_it_is_for() -> None:
    source = ('def long():\n    """A docstring."""\n' + "    x = 1\n" * 51 +
              "a = 1 if b else 2 if c else 3\n"
              "d = next(iter(e), None)\n"
              "f = [g for h in i for g in h]\n"
              "j = {k: [l for l in k] for k in m}\n"
              "n = [o for o in p if o if q]\n"
              "if (r := 1):\n    pass\n"
              "s = lambda t: t\n"
              "u = sorted(v, key=lambda w: w)\n")
    assert tree_breaks(ast.parse(source)) == Counter({
        "long body": 1, "chained conditional": 1, "next with a default": 1,
        "dense comprehension": 3, "walrus": 1, "lambda": 1})


def test_a_function_of_fifty_lines_and_a_docstring_passes() -> None:
    source = 'def long():\n    """A docstring."""\n' + "    x = 1\n" * 50
    assert tree_breaks(ast.parse(source)) == Counter()


def test_ruff_passes_with_the_standard_s_rules() -> None:
    """ruff passes over the whole repo, with the rules pyproject.toml selects."""
    done = subprocess.run(
        [sys.executable, "-m", "ruff", "check", "--no-cache", "--output-format", "json", "."],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    # 1 is ruff's code for "found something"; anything else is ruff failing to run.
    assert done.returncode in (0, 1), done.stderr
    found = [f"{Path(finding['filename']).relative_to(ROOT).as_posix()}:"
             f"{finding['location']['row']} {finding['code']} {finding['message']}"
             for finding in json.loads(done.stdout)]
    assert found == [], "ruff finds breaks of the standard:\n" + "\n".join(found)
    settings = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"C901"' in settings and "max-complexity = 10" in settings
