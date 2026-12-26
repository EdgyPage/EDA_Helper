"""The shared rule data, `eda_helper/rules.json`, and its one reader, `eda_helper/rules.py`.

The Dashboard's script restates rules the Toolbox's Python holds: the Run file's check, the
Causal graph's rules and the Run plan's shape. Their data (field lists, the values each option
may take, limits, patterns and sentences) is written once, in `rules.json`; Python reads it
through `rules.py`, and the Dashboard embeds it whole for its script. The rule logic stays
written twice, held together by the parity tests in `test_dashboard.py` and
`test_dashboard_graph_and_plan.py`."""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

import pytest

import export_main
from eda_helper import graph, page, rules, run_file, run_plan, text, wording

TOOLBOX = Path(rules.__file__).parent
RULES_PATH = TOOLBOX / "rules.json"
# The modules that read their data from rules.json, one for each section in its order: those
# whose rules the Dashboard restates, costs.py, whose stated costs it will fill in,
# suite_models.py, whose Model library rows the Statistics guide lists, graph_menu.py, whose
# Graph menu the Dashboard offers, and the Report modules whose refusals a person can act on.
READERS = ("run_file.py", "graph.py", "run_plan.py", "costs.py", "suite_models.py",
           "graph_menu.py", "report_publish.py", "report_share.py", "report_history.py")
# What a sentence's braces may be: a placeholder filled from a value, or a brace written twice
# to stand for one.
PLACEHOLDER_OR_BRACE = re.compile(r"\{\w+\}|\{\{|\}\}")


def every_sentence() -> list[tuple[str, str, str]]:
    """Each sentence of the shared rule data, as (its section, its name, its text)."""
    return [(section, name, sentence)
            for section, data in rules.RULES.items()
            for name, sentence in data["sentences"].items()]


# Each sentence's text, and its section and name to tell its test case by.
SENTENCES = [sentence for _, _, sentence in every_sentence()]
SENTENCE_IDS = [f"{section}.{name}" for section, name, _ in every_sentence()]


# --- The file and its reader ---------------------------------------------------------------

def test_the_rule_data_is_one_json_object_of_named_sections() -> None:
    data = json.loads(RULES_PATH.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    assert {"run_file", "graph", "run_plan"} <= set(data)
    for section, values in data.items():
        assert re.fullmatch(r"[a-z_]+", section), section
        assert isinstance(values, dict), section


def test_the_reader_holds_what_the_file_holds() -> None:
    assert rules.RULES == json.loads(RULES_PATH.read_text(encoding="utf-8"))


def test_the_file_is_written_as_the_one_way_writes_json() -> None:
    written = RULES_PATH.read_text(encoding="utf-8")
    assert written == json.dumps(rules.RULES, ensure_ascii=False, indent=1) + "\n"


def test_no_other_toolbox_file_names_the_rule_data_s_file() -> None:
    found = []
    for path in sorted(TOOLBOX.rglob("*.py")):
        if path.name == "rules.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        found += [f"{path.name}:{node.lineno}" for node in ast.walk(tree)
                  if isinstance(node, ast.Constant) and node.value == rules.RULES_FILE]
    assert found == []


# --- Sentences -----------------------------------------------------------------------------

def test_a_sentence_is_filled_from_its_values() -> None:
    assert rules.sentence_of("run_file", "listed_twice", label="suite.add",
                             name="lasso") == 'suite.add: "lasso" is listed more than once.'


def test_a_brace_written_twice_is_one_brace_in_the_sentence() -> None:
    filled = rules.sentence_of("run_file", "not_a_run_file", value="[]")
    assert filled == "The Run file needs to be a JSON object of sections, {...}, not []."


def test_a_value_is_written_as_it_is_not_read_again_as_a_placeholder() -> None:
    filled = rules.sentence_of("run_file", "listed_twice", label="{name}", name="{label}")
    assert filled == '{name}: "{label}" is listed more than once.'


def test_an_unknown_sentence_or_a_missing_value_is_a_value_error() -> None:
    with pytest.raises(ValueError, match="no_such_sentence"):
        rules.sentence_of("run_file", "no_such_sentence")
    with pytest.raises(ValueError, match="name"):
        rules.sentence_of("run_file", "listed_twice", label="suite.add")


@pytest.mark.parametrize("sentence", SENTENCES, ids=SENTENCE_IDS)
def test_a_sentence_s_braces_are_only_placeholders(sentence: str) -> None:
    """So the page's script fills a sentence exactly as Python's str.format does."""
    assert "{" not in PLACEHOLDER_OR_BRACE.sub("", sentence)
    assert "}" not in PLACEHOLDER_OR_BRACE.sub("", sentence)


@pytest.mark.parametrize("sentence", SENTENCES, ids=SENTENCE_IDS)
def test_a_sentence_passes_the_banned_wording_check(sentence: str) -> None:
    """Held as an effects run's text outside "If the drawn graph is right", the strictest
    reading, as the Dashboard's own words are."""
    words = re.sub(r"\{\w+\}", "X", sentence)
    assert wording.banned_phrases_in(words, is_effects=True, inside_conditional=False) == []


def test_every_sentence_is_one_its_python_reader_uses() -> None:
    """Each sentence's name is a string the module reading its section writes, as the name
    it asks `sentence_of` for: no sentence is left in the file that nothing says."""
    for section, reader in zip(rules.RULES, READERS, strict=True):
        tree = ast.parse((TOOLBOX / reader).read_text(encoding="utf-8"))
        written = {node.value for node in ast.walk(tree)
                   if isinstance(node, ast.Constant) and isinstance(node.value, str)}
        unused = [name for name in rules.RULES[section]["sentences"] if name not in written]
        assert unused == [], f"{reader} uses no sentence {unused} of {section}"


# --- What the file holds, and what it doesn't ---------------------------------------------

def test_the_file_holds_no_colour() -> None:
    written = RULES_PATH.read_text(encoding="utf-8")
    assert page.WRITTEN_COLOUR.search(written) is None
    assert "var(--" not in written
    for value in text.COLOURS.values():
        assert value not in written.lower()


def test_the_file_names_no_planning_record() -> None:
    written = RULES_PATH.read_text(encoding="utf-8")
    assert export_main.planning_references(written, "eda_helper/rules.json") == []


# --- Python reads its rule data from the file ----------------------------------------------

def test_the_run_file_s_field_lists_and_limits_are_the_file_s() -> None:
    data = rules.RULES["run_file"]
    assert run_file.SECTIONS == tuple(data["sections"])
    assert run_file.SECTION_KEYS == {section: tuple(keys)
                                     for section, keys in data["section_keys"].items()}
    assert run_file.INPUTS_KEYS == (*run_file.INPUT_KEYS, "notes")
    assert run_file.TARGET_KEYS == tuple(data["keys"]["target"])
    assert run_file.PARTS == tuple(data["keys"]["parts"])
    assert run_file.WORKFLOWS == tuple(data["allowed_values"]["workflows"])
    assert run_file.SPLIT_METHODS == tuple(data["allowed_values"]["split_methods"])
    assert run_file.LARGEST_WHOLE_NUMBER == 2**53 - 1 == data["largest_whole_number"]
    assert run_file.SHARES_TOLERANCE == data["shares_tolerance"]
    assert {key: (pattern.pattern, example)
            for key, (pattern, example) in run_file.VERSION_NAMES.items()} == {
        key: tuple(value) for key, value in data["version_names"].items()}
    assert run_file.CLEANING_SCRIPT_NAME.pattern == data["cleaning_script_name"]


def test_the_graph_s_keys_and_version_name_are_the_file_s() -> None:
    data = rules.RULES["graph"]
    assert graph.GRAPH_KEYS == tuple(data["keys"]["graph"])
    assert graph.NODE_KEYS == tuple(data["keys"]["node"])
    assert graph.DATASET_KEYS == tuple(data["keys"]["dataset"])
    assert graph.EDGE_KEYS == tuple(data["keys"]["edge"])
    assert graph.VERSION_PATTERN.pattern == data["version_pattern"]
    assert graph.AGAIN == data["sentences"]["again"]
    assert graph.FILE_PARTS == data["parts"]


def test_the_run_plan_s_shape_is_the_file_s() -> None:
    data = rules.RULES["run_plan"]
    assert run_plan.WORKFLOWS == tuple(data["workflows"])
    assert run_plan.COUNTS == tuple(data["counts"])
    assert run_plan.MAKES == data["makes"]


def string_literals_of(source: str) -> list[str]:
    """Every string literal of a Python `source`, an f-string's literal parts each one, its
    lines joined as Python joins them."""
    return [node.value for node in ast.walk(ast.parse(source))
            if isinstance(node, ast.Constant) and isinstance(node.value, str)]


def long_pieces_of(sentence: str) -> list[str]:
    """The pieces of `sentence` between its placeholders long enough to name it: 30
    characters or more."""
    written = sentence.replace("{{", "{").replace("}}", "}")
    return [piece for piece in re.split(r"\{\w+\}", written) if len(piece) >= 30]


@pytest.mark.parametrize("name", READERS)
def test_no_sentence_of_the_file_is_written_again_in_python(name: str) -> None:
    literals = string_literals_of((TOOLBOX / name).read_text(encoding="utf-8"))
    for section, sentence_name, sentence in every_sentence():
        for piece in long_pieces_of(sentence):
            assert not any(piece in literal for literal in literals), (
                f"{name} restates {section}.{sentence_name}")
