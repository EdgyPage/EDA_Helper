"""The one way the Toolbox refuses, `eda_helper/refusals.py`: `refuse(message)` stops with the
message, as a `Refused` the caller can tell from a bug in the Toolbox; and the Report's modules
refuse that way, in rules.json's words, wherever a person can act."""

from __future__ import annotations

import ast
import re
from pathlib import Path
from string import Formatter

import pytest

from eda_helper import refusals
from eda_helper.rules import RULES, sentence_of


def test_a_refusal_stops_with_its_message_word_for_word() -> None:
    message = "orders.txt isn't a CSV file or a zip of CSV files, so it can't be read."
    with pytest.raises(refusals.Refused) as refused:
        refusals.refuse(message)
    assert str(refused.value) == message


def test_a_refusal_is_not_one_of_python_s_own_errors() -> None:
    # A caller catching ValueError or TypeError for a bug never swallows a refusal.
    assert issubclass(refusals.Refused, Exception)
    for builtin in (ValueError, TypeError, KeyError, RuntimeError, OSError):
        assert not issubclass(refusals.Refused, builtin)


# The Report's modules that publish, share and keep a Report: a person-fixable stop in them is
# a refusal worded in rules.json, and a ValueError is left only for a bug in the Toolbox.
REPORT_MODULES = [Path(refusals.__file__).parent / f"report_{name}.py" for name in
                  ("publish", "share", "exposure", "history", "pages", "library",
                   "effects")]
# Words that tell a person what to do, which a bug's ValueError never needs.
ADVICE = ("run.go()", "Choose ", "Include ")


def worded_in_rules(message: str) -> bool:
    """Whether `message` is one of rules.json's sentences, each placeholder filled."""
    for section in RULES.values():
        for sentence in section.get("sentences", {}).values():
            pattern = "".join(re.escape(literal) + ("(.+?)" if field is not None else "")
                              for literal, field, _, _ in Formatter().parse(sentence))
            if re.fullmatch(pattern, message, re.DOTALL):
                return True
    return False


def _calls_named(tree: ast.AST, name: str) -> list[ast.Call]:
    return [node for node in ast.walk(tree) if isinstance(node, ast.Call)
            and (getattr(node.func, "id", None) == name
                 or getattr(node.func, "attr", None) == name)]


def test_worded_in_rules_reads_a_filled_sentence() -> None:
    filled = sentence_of("run_file", "listed_twice", label="suite.add", name="lasso")
    assert worded_in_rules(filled)
    assert not worded_in_rules(filled + " Call run.go() again.")


@pytest.mark.parametrize("module", REPORT_MODULES, ids=lambda path: path.name)
def test_each_report_refusal_takes_its_sentence_from_rules(module: Path) -> None:
    tree = ast.parse(module.read_text(encoding="utf-8"))
    for call in _calls_named(tree, "refuse"):
        message, = call.args
        worded = (isinstance(message, ast.Call)
                  and message in _calls_named(message, "sentence_of"))
        assert worded, (
            f"{module.name}:{call.lineno} refuses with wording of its own, not rules.json's")


@pytest.mark.parametrize("module", REPORT_MODULES, ids=lambda path: path.name)
def test_no_report_value_error_tells_a_person_what_to_do(module: Path) -> None:
    tree = ast.parse(module.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call)
                and getattr(node.exc.func, "id", None) == "ValueError"):
            continue
        words = "".join(part.value for part in ast.walk(node.exc)
                        if isinstance(part, ast.Constant) and isinstance(part.value, str))
        assert not any(advice in words for advice in ADVICE), (
            f"{module.name}:{node.lineno} raises ValueError for what a person can fix: "
            f"{words!r}")


def test_a_requested_graph_s_training_only_refusal_takes_its_sentence_from_rules() -> None:
    # A Graph request this analysis can't draw on Training alone is refused in rules.json's
    # words, as the other Graph request refusals are.
    source = (Path(refusals.__file__).parent / "report_figures.py").read_text(encoding="utf-8")
    assert "eligible Training rows only" not in source
    assert any("eligible Training rows only" in sentence for section in RULES.values()
               for sentence in section.get("sentences", {}).values())
