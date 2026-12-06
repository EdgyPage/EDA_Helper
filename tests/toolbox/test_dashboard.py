"""The Dashboard, `eda_helper/dashboard.py`, and the page it builds,
`eda_helper/dashboard.html`: one offline page for every Workflow that opens a Run file, edits
everything in it but code, checks it as `run_file.problems_in_run_file` does, and saves
`run.edit.json`.

The tests read the page `dashboard.py` builds. What its script does was run in Node 22 on the
same page; the values Node printed are held here, as `test_run_file.py` holds what
`JSON.stringify` writes."""

from __future__ import annotations

import csv
import dataclasses
import functools
import io
import json
import re
import zipfile
from pathlib import Path

import pytest

import eda_helper as eh
import offline_policy
from test_report_prepare import decide_billing_date, edit_run_file, printed_by
from eda_helper import artifacts, dashboard, graph, page, rules, run_file, wording
from eda_helper import workflows

BUILT = dashboard.dashboard_page()
DATA_SCRIPT = re.compile(r'<script type="application/json" id="dashboard-data">(.*?)</script>',
                         re.DOTALL)
CODE_SCRIPT = re.compile(r"<script>\n(.*?)\n</script>", re.DOTALL)
# The sections no one edits in the Dashboard: the run keeps its Workflow, and only the Toolbox
# writes Proposals (ticket 05).
NOT_EDITED = ("workflow", "proposals")


def page_data() -> dict[str, object]:
    """The data the built page embeds for its script."""
    return json.loads(DATA_SCRIPT.search(BUILT).group(1))


def page_script() -> str:
    """The built page's own script."""
    return CODE_SCRIPT.search(BUILT).group(1)


def panels_by_section() -> dict[str, dict[str, object]]:
    """Each panel's field, by the Run file section it edits."""
    return {panel["section"]: panel["field"] for panel in page_data()["panels"]}


def fields_by_key(field: dict[str, object]) -> dict[str, dict[str, object]]:
    """The fields inside `field`, by key."""
    return {inner["key"]: inner for inner in field["fields"]}


# --- The page ---------------------------------------------------------------------------------

def test_the_committed_page_is_what_dashboard_py_builds() -> None:
    committed = (Path(dashboard.__file__).parent / "dashboard.html").read_text(encoding="utf-8")
    assert committed == BUILT, ("eda_helper/dashboard.html is out of date: run "
                                ".venv/Scripts/python -m eda_helper.dashboard")


def test_the_page_keeps_the_page_rules_and_loads_nothing_from_outside_it() -> None:
    assert page.problems_in_page(BUILT) == []
    assert offline_policy.external_references(BUILT) == []


def test_the_script_writes_no_markup_from_text() -> None:
    script = page_script()
    for writes_markup in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write"):
        assert writes_markup not in script


def test_the_page_holds_its_own_script_and_its_data_and_nothing_else_runs() -> None:
    assert BUILT.count("<script") == 2
    assert "</" not in DATA_SCRIPT.search(BUILT).group(1)
    assert 'id="run-file-picker"' in BUILT and 'type="file"' in BUILT


def test_the_page_says_it_needs_scripts_when_they_are_off() -> None:
    assert "<noscript>" in BUILT


# --- One source for the Run file's shape ------------------------------------------------------

def test_the_page_embeds_the_rule_data_python_reads() -> None:
    """One source: the page reads rules.json whole, the same data run_file.py, graph.py and
    run_plan.py read."""
    assert page_data()["rules"] == rules.RULES


def test_the_page_orders_keys_as_the_run_file_does() -> None:
    data = page_data()
    held = data["rules"]["run_file"]
    assert held["sections"] == list(run_file.SECTIONS)
    assert held["section_keys"] == json.loads(json.dumps(run_file.SECTION_KEYS))
    for name, keys in [("input", run_file.INPUT_KEYS), ("target", run_file.TARGET_KEYS),
                       ("optional_target", run_file.OPTIONAL_TARGET_KEYS),
                       ("hypothesis", run_file.HYPOTHESIS_KEYS), ("kind", run_file.KIND_KEYS),
                       ("combination", run_file.COMBINATION_KEYS),
                       ("floors", run_file.FLOORS_KEYS), ("rebalance", run_file.REBALANCE_KEYS),
                       ("cluster_strata", run_file.CLUSTER_STRATA_KEYS),
                       ("parts", run_file.PARTS)]:
        assert held["keys"][name] == list(keys), name
    # A Proposal's and a Decision's keys come from their records' fields.
    assert data["record_keys"] == {"proposal": list(run_file.PROPOSAL_KEYS),
                                   "decision": list(run_file.DECISION_KEYS)}


def test_the_page_offers_the_values_the_check_allows() -> None:
    assert page_data()["rules"]["run_file"]["allowed_values"] == json.loads(json.dumps({
        "workflows": run_file.WORKFLOWS, "split_methods": run_file.SPLIT_METHODS,
        "time_split_methods": run_file.TIME_SPLIT_METHODS, "cycles": run_file.CYCLES,
        "blocks": run_file.BLOCKS, "kinds": run_file.KINDS, "operations": run_file.OPERATIONS,
        "two_column_operations": run_file.TWO_COLUMN_OPERATIONS, "grains": run_file.GRAINS,
        "answers": run_file.ANSWERS, "directions": run_file.DIRECTIONS,
        "fills": run_file.FILLS, "graph_parts": run_file.GRAPH_PARTS,
        "if_failing": run_file.IF_FAILING, "models": run_file.MODELS}))


def test_the_page_checks_with_the_run_file_s_own_rules() -> None:
    data = page_data()
    held = data["rules"]["run_file"]
    assert held["largest_whole_number"] == run_file.LARGEST_WHOLE_NUMBER
    assert held["shares_tolerance"] == run_file.SHARES_TOLERANCE
    assert held["version_names"] == {
        key: [pattern.pattern, example]
        for key, (pattern, example) in run_file.VERSION_NAMES.items()}
    assert held["cleaning_script_name"] == run_file.CLEANING_SCRIPT_NAME.pattern
    assert data["patterns"]["artifact_id"] == artifacts.ARTIFACT_ID.pattern.replace("(?P<",
                                                                                    "(?<")


def test_the_script_writes_no_sentence_of_the_rule_data() -> None:
    """The check's, the graph rules' and the Run plan's sentences are read from rules.json:
    no long piece of one is written again in the script."""
    script = page_script()
    for section in rules.RULES.values():
        for name, sentence in section["sentences"].items():
            for piece in re.split(r"\{\{|\}\}|\{\w+\}", sentence):
                if len(piece) >= 30:
                    assert piece not in script, f"{name}: {piece}"


def test_the_script_makes_elements_only_with_the_page_module_s_builder() -> None:
    script = page_script()
    assert script.count("createElement(") == page.ELEMENT_SCRIPT.count("createElement(")
    assert script.count("function make(") == 1
    assert script.count("function svgElement(") == 1


def test_the_script_draws_every_kind_of_field_the_panels_name() -> None:
    kinds = set()
    stack = [panel["field"] for panel in page_data()["panels"]]
    while stack:
        field = stack.pop()
        stack += field.get("fields", [])
        kinds.add(field["kind"])
    drawn = re.search(r"const FIELD_ELEMENTS = \{(.*?)\};", page_script(), re.DOTALL).group(1)
    assert kinds <= set(re.findall(r"(\w+): \w+Field", drawn))


def test_every_one_of_field_names_a_list_of_allowed_values() -> None:
    data = page_data()
    one_of_fields = []
    stack = [panel["field"] for panel in data["panels"]]
    while stack:
        field = stack.pop()
        stack += field.get("fields", [])
        if field["kind"] in ("one_of", "pairs", "choices"):
            assert field["allowed"] in data["rules"]["run_file"]["allowed_values"]
        if field["kind"] == "one_of":
            one_of_fields.append(field)
    assert {field["key"] for field in one_of_fields} == {"method", "cycle", "block", "kind",
                                                         "operation", "grain", "direction",
                                                         "if_failing"}
    allowed_values = data["rules"]["run_file"]["allowed_values"]
    assert all(field["allowed"] in allowed_values for field in one_of_fields)


# --- Everything in a Run file but code --------------------------------------------------------

def test_every_section_but_the_workflow_and_the_proposals_has_a_panel() -> None:
    panels = panels_by_section()
    assert list(panels) == [section for section in run_file.SECTIONS
                            if section not in NOT_EDITED]


def test_every_key_of_every_object_section_has_a_field_in_order() -> None:
    panels = panels_by_section()
    for section, keys in run_file.SECTION_KEYS.items():
        assert panels[section]["kind"] == "object"
        assert list(fields_by_key(panels[section])) == list(keys)


# The keys of an object a Run file may leave out, by the field that holds the object.
OPTIONAL_KEYS = {"targets": run_file.OPTIONAL_TARGET_KEYS}
# Each field that holds objects, by its section and key, and the keys each object holds.
NESTED_KEYS = [
    ("objective", "targets", "rows", run_file.TARGET_KEYS),
    ("objective", "hypotheses", "rows", run_file.HYPOTHESIS_KEYS),
    ("columns", "kinds", "rows", run_file.KIND_KEYS),
    ("split", "floors", "object_or_null", run_file.FLOORS_KEYS),
    ("split", "rebalance", "object_or_null", run_file.REBALANCE_KEYS),
    ("split", "cluster_strata", "object_or_null", run_file.CLUSTER_STRATA_KEYS),
    ("split", "partition_map", "object_or_null", run_file.PARTS),
]


@pytest.mark.parametrize(("section", "key", "kind", "keys"), NESTED_KEYS)
def test_a_field_holding_objects_edits_every_key_and_starts_new_ones_in_order(
        section: str, key: str, kind: str, keys: tuple[str, ...]) -> None:
    field = fields_by_key(panels_by_section()[section])[key]
    assert field["kind"] == kind
    assert list(fields_by_key(field)) == list(keys)
    # A key that may be left out, such as a Target's units, starts left out.
    optional = OPTIONAL_KEYS.get(key, ())
    assert list(field["new"]) == [name for name in keys if name not in optional]


def test_combinations_and_cleaning_scripts_are_edited_whole() -> None:
    panels = panels_by_section()
    for section, keys in [("combinations", run_file.COMBINATION_KEYS),
                          ("quality_rules", run_file.QUALITY_RULE_KEYS),
                          ("graphs", run_file.GRAPH_REQUEST_KEYS)]:
        assert panels[section]["kind"] == "rows"
        assert list(fields_by_key(panels[section])) == list(keys)
        assert list(panels[section]["new"]) == list(keys)
    assert panels["compare_with"]["kind"] == "name_or_null"
    assert panels["cleaning_scripts"]["kind"] == "names"
    assert panels["decisions"]["kind"] == "decisions"


def test_a_new_object_starts_as_a_new_run_file_starts_it() -> None:
    split = fields_by_key(panels_by_section()["split"])
    starting = run_file.starting_run_file("prepare")["split"]
    assert split["floors"]["new"] == starting["floors"]
    assert split["rebalance"]["new"] == starting["rebalance"]


def test_every_field_says_what_it_is_in_words() -> None:
    stack = [panel["field"] for panel in page_data()["panels"]]
    while stack:
        field = stack.pop()
        stack += field.get("fields", [])
        assert field["label"].strip() != ""


def test_the_page_s_words_pass_the_banned_wording_check() -> None:
    """Held as an effects run's text outside "If the drawn graph is right", the strictest
    reading, since one page serves every Workflow."""
    words = [re.sub(r"<[^>]+>", "", dashboard.BODY)]
    stack = []
    for panel in page_data()["panels"]:
        words += [panel["title"], panel["intro"]]
        stack.append(panel["field"])
    while stack:
        field = stack.pop()
        stack += field.get("fields", [])
        words += [field["label"], field["help"]]
    words += re.findall(r"'([^'\n]{25,})'", page_script())
    for text in words:
        found = wording.banned_phrases_in(text, is_effects=True, inside_conditional=False)
        assert found == [], text


def test_each_workflow_shows_the_sections_its_steps_and_report_read() -> None:
    shown = page_data()["sections_of_workflows"]
    for workflow in workflows.WORKFLOWS.values():
        reads = {read.partition(".")[0] for read in workflow.report_reads}
        for step in workflow.steps:
            reads |= {read.partition(".")[0] for read in step.reads}
        assert shown[workflow.name] == [section for section in run_file.SECTIONS
                                        if section in reads and section not in NOT_EDITED]
    assert list(shown) == list(run_file.WORKFLOWS)


# --- What the script wrote, run in Node 22 ----------------------------------------------------

def proposal() -> dict[str, object]:
    """A Proposal as the Toolbox writes one, with a Run plan's warning."""
    return {"id": "type:order_date", "step": "type_proposals", "columns": ["order_date"],
            "change": {"type": "date", "format": "%Y-%m-%d"},
            "evidence": "Every value of order_date reads as a date.",
            "artifact_ids": ["table:order-date-values"], "refuse": [], "warn": []}


def opened_run_file() -> dict[str, object]:
    """The Run file the Dashboard opened in Node: a new explore run with one Proposal."""
    opened = run_file.starting_run_file("explore")
    opened["proposals"] = [proposal()]
    return opened


def edited_run_file() -> dict[str, object]:
    """What the person made of `opened_run_file` in the Dashboard: a question, a Target with
    two Predictors, a Grouping column, a seed, and an answer to the Proposal."""
    edited = opened_run_file()
    edited["objective"]["question"] = "What drives revenue per order?"
    edited["objective"]["targets"] = [{"target": "revenue", "predictors": ["site", "staff"],
                                       "notes": ""}]
    edited["columns"]["grouping_columns"] = ["site"]
    edited["split"]["seed"] = 7
    edited["decisions"] = {"type:order_date": NODE_DECISION}
    return edited


# What the page's script printed in Node 22 for `opened_run_file` and its edit: the hash it
# computed of the opened Run file, the hash of the Run file it saved, and the Decision its
# `decisionOf` wrote for "change" to a date read as day first, on 2026-12-03.
NODE_BASE_HASH = "8de410c1272d7253882cb3dcd008f100410fb21aa22912def1573244dacfa693"
NODE_PROPOSED_HASH = "5d601b92382e4e890ab64baa98e7e84d45844eafd4972af41f2e79c95c55cb5d"
NODE_DECISION = {"answer": "change", "reason": "The site writes days first.",
                 "date": "2026-12-03", "new_value": {"type": "date", "format": "%d/%m/%Y"},
                 "made_in_bulk": False, "stale": False}


def test_the_page_hashes_a_run_file_as_the_toolbox_does() -> None:
    assert run_file.hash_of(opened_run_file()) == NODE_BASE_HASH


def test_the_page_saves_the_same_run_file_text_the_toolbox_writes() -> None:
    assert run_file.hash_of(edited_run_file()) == NODE_PROPOSED_HASH


def test_an_edit_the_page_saves_applies_with_its_base_hash(tmp_path: Path) -> None:
    run_path = tmp_path / "run.json"
    run_file.write_run_file(opened_run_file(), run_path)
    edit_path = tmp_path / "run.edit.json"
    edit = {"base_hash": NODE_BASE_HASH, "run_file": edited_run_file()}
    edit_path.write_text(json.dumps(edit, indent=2), encoding="utf-8")
    assert run_file.read_edit(edit_path, run_path) == edited_run_file()
    assert list(run_file.changes_between(opened_run_file(), edited_run_file())) == [
        "objective", "columns", "split", "decisions"]


# What the page's script printed in Node 22 for `edited_run_file` with its Target's units,
# "dollars", named (its keys given out of order), and for units of 7 (0.2 ticket 19 Q16).
NODE_UNITS_HASH = "af6a3e0ce6bc2b0de07ddc724fe1758d270d92bf607995b43ef310d2b537750f"
NODE_UNITS_PROBLEMS = [
    "objective.targets item 1.units: needs the Target's units in words, such as \"dollars\" "
    "or \"minutes\", not 7; leave units out where it has none."]


def test_the_page_writes_a_target_s_units_as_the_toolbox_does() -> None:
    with_units = edited_run_file()
    with_units["objective"]["targets"] = [{"units": "dollars", "notes": "", "target": "revenue",
                                           "predictors": ["site", "staff"]}]
    assert run_file.hash_of(with_units) == NODE_UNITS_HASH


def test_the_page_refuses_units_as_the_toolbox_does() -> None:
    broken = edited_run_file()
    broken["objective"]["targets"][0]["units"] = 7
    assert run_file.problems_in_run_file(broken) == NODE_UNITS_PROBLEMS


def test_a_target_s_units_are_left_out_when_the_box_is_empty() -> None:
    targets = fields_by_key(fields_by_key(panels_by_section()["objective"])["targets"])
    assert targets["units"]["kind"] == "text_or_left_out"
    assert "optionalTextField" in page_script()
    assert "delete holder[field.key]" in page_script()


def test_the_decision_the_page_writes_is_a_valid_decision() -> None:
    assert run_file.problems_in_run_file(edited_run_file()) == []
    assert list(NODE_DECISION) == list(run_file.DECISION_KEYS)


def broken_run_file() -> dict[str, object]:
    """A Run file broken in a dozen ways the page's check must name as the Toolbox does."""
    broken = opened_run_file()
    broken["objective"]["targets"] = [{"target": "revenue", "predictors": ["revenue"],
                                       "notes": ""},
                                      {"target": "revenue", "predictors": [], "notes": ""}]
    broken["objective"]["hypotheses"] = [{"target": "margin", "predictors": ["staff"],
                                          "claim": "", "notes": ""}]
    broken["inputs"]["clean_datasets"] = ["latest"]
    broken["columns"]["kinds"] = [{"column": "site", "kind": "text"}]
    broken["split"]["method"] = "blocked_season"
    broken["split"]["shares"] = [0.5, 0.5, 0.5]
    broken["split"]["hold_out_units"] = True
    broken["split"]["floors"] = {"rows": 0, "units": 5}
    broken["combinations"] = [{"name": "ratio_of_three", "operation": "ratio",
                               "columns": ["a", "b", "c"], "notes": ""}]
    broken["periods"]["grain"] = "month"
    broken["cleaning_scripts"] = ["orders.py"]
    broken["decisions"] = {"type:order_date": {"answer": "change", "reason": "",
                                               "date": "2026-02-30", "new_value": None,
                                               "made_in_bulk": False, "stale": False},
                           "type:site": {"answer": "maybe", "reason": "", "date": "2026-12-03",
                                 "new_value": None, "made_in_bulk": False, "stale": False}}
    return broken


# What the page's check printed in Node 22 for `broken_run_file`, in order.
NODE_PROBLEMS = [
    "objective.targets item 1.predictors: \"revenue\" is offered as a Predictor of "
     "itself; take it out of its own list.",
    "objective.targets item 2.predictors: offers no Predictor for \"revenue\"; name at "
     "least one column to explain it.",
    "objective.targets: \"revenue\" is listed more than once; list each Target once, "
     "with every Predictor offered for it.",
    "objective.hypotheses item 1: claim needs the hypothesis in one sentence, written"
     " before the run sees its results.",
    "objective.hypotheses item 1: target \"margin\" isn't one of the Objective's "
     "Targets; a declared hypothesis is about one of them.",
    "inputs.clean_datasets: \"latest\" doesn't name an exact version; name it as the "
     "Study does, such as \"clean-orders-3\", never \"latest\".",
    "columns.kinds item 1.kind: \"text\" isn't one of \"category\", \"number\" or \"date\".",
    "split.shares: needs three shares above 0 that add to 1, for the Training, "
     "Validation and Confirmation parts, such as [0.6, 0.2, 0.2], not [0.5, 0.5, 0.5].",
    "split.floors.rows: needs a whole number, 1 or more, not 0.",
    "combinations item 1.columns: a ratio takes exactly two columns, in order, not 3.",
    "periods.grain: \"month\" isn't one of \"week\" or \"day\".",
    "cleaning_scripts: \"orders.py\" isn't a Cleaning script's name; name the file in "
     "cleaning/, and here, for its Raw data source and the script's number, such as "
     "\"orders-1.py\".",
    "decisions.\"type:order_date\".date: needs the day it was made, such as "
     "\"2026-12-03\", not \"2026-02-30\".",
    "decisions.\"type:order_date\".new_value: an answer of \"change\" needs the value to "
     "use instead.",
    "decisions.\"type:site\".answer: \"maybe\" isn't one of \"accept\", \"change\" or "
     "\"reject\".",
]


def test_the_page_names_every_problem_as_the_toolbox_does() -> None:
    assert NODE_PROBLEMS == run_file.problems_in_run_file(broken_run_file())


# --- The keys a Run file gained in 0.2 (0.2 build ticket 11) ----------------------------------

def earlier_run_file() -> dict[str, object]:
    """`edited_run_file` as a Run file written before the 0.2 keys: none of them in it."""
    earlier = edited_run_file()
    for section in run_file.LATER_KEYS["sections"]:
        del earlier[section]
    for section, keys in run_file.LATER_KEYS["section_keys"].items():
        for key in keys:
            del earlier[section][key]
    return earlier


def with_new_keys_broken() -> dict[str, object]:
    """`edited_run_file` with each 0.2 key broken in a way the page's check must name as the
    Toolbox does."""
    broken = edited_run_file()
    broken["objective"]["hypotheses"] = [{"target": "revenue", "predictors": ["staff"],
                                          "claim": "More staff, more revenue.",
                                          "direction": "up", "notes": ""}]
    broken["columns"]["fills"] = {"price": "middle", " ": "mean"}
    broken["suite"]["only"] = ["ols", "deep_thought"]
    broken["suite"]["settings"] = {"ols": 3, "gradient_boosting": {"iterations": [300]}}
    broken["suite"]["leaderboard"] = 0
    broken["quality_rules"] = [{"rule": "0 <= discount", "if_failing": "drop", "notes": ""}]
    broken["graphs"] = [{"kind": "", "y": 7, "x": None, "group": None,
                         "parts": ["training", "confirmation"], "table": "model-scores"},
                        {"kind": "box", "y": "revenue", "x": "site", "group": None,
                         "parts": [], "table": None}]
    broken["compare_with"] = 7
    return broken


def with_warnings() -> dict[str, object]:
    """`edited_run_file`, valid, with each warning the page must give as the Toolbox does."""
    warned = edited_run_file()
    warned["objective"]["confidence"] = 0.5
    warned["suite"]["add"] = ["ols"]
    warned["suite"]["only"] = ["ols", "gradient_boosting"]
    warned["suite"]["leaderboard"] = 60
    box = {"kind": "box", "y": "revenue", "x": "site", "group": None,
           "parts": ["training", "validation"], "table": None}
    warned["graphs"] = [box, {**box, "parts": ["validation", "training"]}]
    return warned


def with_new_keys_set() -> dict[str, object]:
    """`edited_run_file` with every 0.2 key set, its keys given out of order."""
    chosen = edited_run_file()
    chosen["objective"]["confidence"] = 0.9
    chosen["objective"]["hypotheses"] = [{"notes": "", "direction": "greater",
                                          "claim": "More staff, more revenue.",
                                          "predictors": ["staff"], "target": "revenue"}]
    chosen["columns"]["fills"] = {"staff": "median", "site": "missing_level"}
    chosen["suite"] = {"leaderboard": 20,
                       "settings": {"gradient_boosting": {"iterations": 300}},
                       "only": "best", "add": [], "notes": ""}
    chosen["graphs"] = [{"table": None, "parts": ["validation"], "group": "site",
                         "x": None, "y": "revenue", "kind": "box"}]
    chosen["compare_with"] = "run-explore-orders-1"
    return chosen


# What the page's script printed in Node 22: the hash of `earlier_run_file` and of
# `with_new_keys_set`, every problem it named in `with_new_keys_broken`, every problem it named
# in a prepare Run file holding a fill and a Graph request (and an earlier run to compare with,
# which any Workflow may name), and every warning it gave on `with_warnings`.
NODE_EARLIER_HASH = "5d601b92382e4e890ab64baa98e7e84d45844eafd4972af41f2e79c95c55cb5d"
NODE_NEW_KEYS_HASH = "f073c04603696a3fccb969dc4adee0c5000c5b1dbf681dc8f2103921c5434e5b"
NODE_NEW_KEYS_PROBLEMS = [
    'objective.hypotheses item 1.direction: "up" isn\'t one of "two-sided", "greater" or '
    '"less".',
    'columns.fills."price": "middle" isn\'t one of "mean", "median", "mode" or '
    '"missing_level".',
    'columns.fills: " " isn\'t a column name; each key is the name of a column to fill.',
    'suite.only: "deep_thought" isn\'t a model. The models are "baseline", "ols", "logit", '
    '"multinomial_logit", "ordered_logit", "poisson", "gradient_boosting", "shallow_tree", '
    '"quantile_median", "quantile_p90", "gamma_regression", "log_ols", '
    '"negative_binomial_regression", "robust_regression", "elastic_net", "random_forest", '
    '"naive_bayes", "lda", "qda", '
    '"knn", "linear_svm", "linear_svr", "approximate_kernel_svm", "kernel_svm", '
    '"uncapped_random_forest", "hierarchical_clustering" and "deep_learning".',
    'suite.settings.ols: needs an object of that model\'s settings, such as '
    '{"iterations": 300}, not 3.',
    'suite.settings.gradient_boosting.iterations: needs a number, text in quotes, or true or '
    'false, not [300].',
    'suite.leaderboard: needs a whole number, 1 or more, not 0.',
    'quality_rules item 1.if_failing: "drop" isn\'t one of "leave_out" or "refuse".',
    'quality_rules: only "prepare" runs read it, so leave it [] in this explore run\'s Run '
    'file.',
    'graphs item 1.kind: needs the name of a kind of graph from the Graph menu, such as '
    '"box", not "".',
    'graphs item 1.y: needs a column name in quotes, or null, not 7.',
    'graphs item 1.table: needs the id of a table in the run\'s Data packet, such as '
    '"table:model-scores", or null to draw from the Clean dataset\'s columns, not '
    '"model-scores".',
    'graphs item 1.parts: the Confirmation part is opened only to confirm, so no graph draws '
    'it; draw "training", "validation" or both.',
    'graphs item 2.parts: names no part; draw "training", "validation" or both.',
    'compare_with: needs the folder name of an earlier run in this Study, such as '
    '"run-explore-orders-1", or null to compare with none, not 7.',
]
NODE_ONLY_IN_PROBLEMS = [
    'objective.confidence: needs the confidence level as a number between 0 and 1, such as '
    '0.95, not 1.5.',
    'columns.fills: only "explore", "effects", "periods" and "describe" runs read it, so leave '
    'it {} in this prepare run\'s Run file.',
    'graphs: only "explore", "effects", "periods" and "describe" runs read it, so leave it [] '
    'in this prepare run\'s Run file.',
]
NODE_WARNINGS = [
    "objective.confidence: 0.5 is outside 0.8 to 0.999, the levels the intervals here are "
    "made for (0.9, 0.95 and 0.99 are the usual ones). The run uses it as written, so check "
    "it is the level you meant.",
    "suite.leaderboard: 60 is outside 5 to 50, where a leaderboard reads well: fewer rows can "
    "hide a family of models behind the winner, and more make a long table. The run uses it "
    "as written.",
    'suite.only and suite.add both name "ols", and it is fitted once; name it in one of them.',
    "graphs: items 1 and 2 ask for the same graph, and the run draws it once; remove one.",
]


def prepare_with_analysis_keys() -> dict[str, object]:
    """A prepare Run file naming keys only the Workflows after it read, and an earlier run
    to compare with, which it may name, at a confidence level no interval has."""
    prepare = run_file.starting_run_file("prepare")
    prepare["columns"]["fills"] = {"price": "median"}
    prepare["graphs"] = [{"kind": "box", "y": "price", "x": None, "group": None,
                          "parts": ["training"], "table": None}]
    prepare["compare_with"] = "run-prepare-orders-1"
    prepare["objective"]["confidence"] = 1.5
    return prepare


def test_a_run_file_written_before_the_new_keys_hashes_as_one_with_them_at_their_defaults(
        ) -> None:
    assert run_file.hash_of(earlier_run_file()) == NODE_EARLIER_HASH
    assert NODE_EARLIER_HASH == NODE_PROPOSED_HASH


def test_the_page_writes_the_new_keys_as_the_toolbox_does() -> None:
    assert run_file.problems_in_run_file(with_new_keys_set()) == []
    assert run_file.hash_of(with_new_keys_set()) == NODE_NEW_KEYS_HASH


def test_the_page_names_every_problem_of_the_new_keys_as_the_toolbox_does() -> None:
    assert run_file.problems_in_run_file(with_new_keys_broken()) == NODE_NEW_KEYS_PROBLEMS
    assert run_file.problems_in_run_file(prepare_with_analysis_keys()) == NODE_ONLY_IN_PROBLEMS


def test_the_page_gives_every_warning_as_the_toolbox_does() -> None:
    assert run_file.problems_in_run_file(with_warnings()) == []
    assert run_file.warnings_in_run_file(with_warnings()) == NODE_WARNINGS
    assert len(NODE_WARNINGS) == 4


def test_a_warning_never_stops_the_edit_being_saved() -> None:
    script = page_script()
    assert "warningsInRunFile(current.edited)" in script
    saving = re.search(r"save-edit'\)\.disabled = (.*?);", script).group(1)
    assert saving == "problems.length > 0"


def test_the_fills_show_only_in_a_run_of_a_workflow_that_reads_them() -> None:
    fills = fields_by_key(panels_by_section()["columns"])["fills"]
    assert fills["workflows"] == run_file.READ_IN["columns.fills"]
    assert "prepare" not in fills["workflows"]


# --- The take-away Dashboard ------------------------------------------------------------------
# A run's own Dashboard, `dashboard-<run>.html` in its folder, with its inputs inside as JSON,
# carried to a computer whose browser runs scripts; written by `new_run`, `apply_edit` and `go`
# (tested in test_study.py and test_run.py). Here, what it carries and never carries, read
# from runs of the example Study.

RUN_INPUTS = re.compile(r'<script type="application/json" id="run-inputs">(.*?)</script>',
                        re.DOTALL)
# A word of a page or a Run file, as the Raw value check reads it: anything between spaces,
# quotes, the marks of markup and of JSON. A Raw value written into the page is one such word.
WORD = re.compile(r"[^\s\"'<>{}\[\]();=`]+")
# A Raw value that is only a number, which a count or a share of the page may be by chance.
NUMBER = re.compile(r"[+-]?[0-9][0-9.,]*")
# How a JSON string in a script writes a character it escapes.
ESCAPED = re.compile(r"\\u([0-9a-fA-F]{4})")


def take_away_of(run_folder: Path) -> tuple[str, dict[str, object]]:
    """The run's take-away Dashboard, the one `dashboard-*.html` in its folder: its text and
    the run's inputs it embeds."""
    pages = sorted(run_folder.glob("dashboard-*.html"))
    assert len(pages) == 1, f"{run_folder.name} holds {[path.name for path in pages]}"
    # Named for the run, such as dashboard-run-explore-look-1.html.
    assert run_folder.name.partition("-")[2] in pages[0].name, pages[0].name
    text = pages[0].read_text(encoding="utf-8")
    found = RUN_INPUTS.search(text)
    assert found is not None, f"{pages[0].name} embeds no run inputs"
    return text, json.loads(found.group(1))


def words_of(text: str) -> set[str]:
    """Each word of `text`, its JSON escapes read back first."""
    text = ESCAPED.sub(lambda code: chr(int(code.group(1), 16)), text).replace("\\/", "/")
    return set(WORD.findall(text))


def raw_values_of(raw_folder: Path) -> set[str]:
    """Every distinct value of the Raw data in `raw_folder` (CSV files and zips of them) that
    is more than a bare number, as the Raw data writes it."""
    texts = []
    for path in sorted(raw_folder.iterdir()):
        if path.suffix == ".zip":
            with zipfile.ZipFile(path) as archive:
                texts += [archive.read(member).decode("utf-8")
                          for member in archive.namelist()]
        elif path.suffix == ".csv":
            texts.append(path.read_text(encoding="utf-8"))
    values = set()
    for text in texts:
        for row in csv_rows_of(text)[1:]:
            values |= set(row)
    return {value for value in values
            if value.strip() and WORD.fullmatch(value) and not NUMBER.fullmatch(value)}


def csv_rows_of(text: str) -> list[list[str]]:
    """The rows of the CSV `text`, its header first, each cell as the file writes it."""
    return list(csv.reader(io.StringIO(text)))


def raw_values_in(take_away: str, run_file_text: str, raw_values: set[str]) -> list[str]:
    """The Raw values the take-away Dashboard holds that neither its Run file nor the
    Toolbox's own Dashboard holds: a value the page carries that it may not."""
    words = words_of(take_away) - words_of(BUILT) - words_of(run_file_text)
    return sorted(raw_values & words)


@dataclasses.dataclass
class TakeAways:
    """The example Study's runs, and each take-away Dashboard as it was written."""

    study_folder: Path
    raw_values: set[str]
    # The prepare run's, by when it was written: "new_run", "stopped" and "finished".
    prepare: dict[str, tuple[str, str]]
    prepare_folder: Path
    # The explore run's, stopped at its Run plan, with a Causal graph in the Study.
    explore: tuple[str, str]
    explore_folder: Path


def page_and_run_file(run_folder: Path) -> tuple[str, str]:
    """The run's take-away Dashboard's text and its Run file's text, as they are now."""
    return (take_away_of(run_folder)[0],
            (run_folder / "run.json").read_text(encoding="utf-8"))


def items_graph(clean: str) -> graph.CausalGraph:
    """A Causal graph of the example's Clean dataset `clean`: the items in an order, then its
    value."""
    items = graph.Node(name="Items in the order", datasets=[graph.AttachedDataset(
        dataset=clean, columns=["items"], unit_key="order_id")])
    orders = graph.Node(name="Order value", datasets=[graph.AttachedDataset(
        dataset=clean, columns=["order_value"], unit_key="order_id")])
    return graph.CausalGraph(version="causal-graph-1", nodes=[items, orders],
                             edges=[("Items in the order", "Order value")],
                             notes="Drawn for the take-away test.")


@pytest.fixture(scope="module")
def take_aways(tmp_path_factory: pytest.TempPathFactory) -> TakeAways:
    folder = tmp_path_factory.mktemp("take-away") / "study"
    study = eh.example_study(folder)
    started = []
    printed_by(lambda: started.append(study.new_run("prepare", "first-look")))
    run = started[0]
    prepare_folder = run._folder
    prepare = {"new_run": page_and_run_file(prepare_folder)}

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["raw_data_sources"] = ["orders.zip"]
        content["split"]["date_column"] = "order_date"

    edit_run_file(prepare_folder, name_the_data)
    printed_by(run.go)
    prepare["stopped"] = page_and_run_file(prepare_folder)
    for _ in range(8):
        printed_by(run.accept_all)
        printed_by(functools.partial(decide_billing_date, run))
        if "The run is done" in printed_by(run.go):
            break
    else:
        raise AssertionError("The prepare run never finished.")
    prepare["finished"] = page_and_run_file(prepare_folder)

    (clean_folder,) = folder.glob("clean-*")
    graph.write_causal_graph(items_graph(clean_folder.name), folder)
    printed_by(lambda: started.append(study.new_run("explore", "first-look")))
    explore_folder = started[-1]._folder

    def write_objective(content: dict[str, object]) -> None:
        content["objective"]["question"] = "What goes with an order's value?"
        content["objective"]["targets"] = [{"target": "order_value", "notes": "",
                                            "predictors": ["items", "distance_km"]}]
        content["columns"]["grouping_columns"] = ["site"]
        content["inputs"]["clean_datasets"] = [clean_folder.name]

    edit_run_file(explore_folder, write_objective)
    printed_by(started[-1].go)
    return TakeAways(study_folder=folder, raw_values=raw_values_of(folder / "raw"),
                     prepare=prepare, prepare_folder=prepare_folder,
                     explore=page_and_run_file(explore_folder), explore_folder=explore_folder)


def test_the_raw_value_check_finds_a_raw_value_put_in_a_take_away(
        take_aways: TakeAways) -> None:
    take_away, run_file_text = take_aways.prepare["finished"]
    allowed = words_of(BUILT) | words_of(run_file_text)
    planted = sorted(value for value in take_aways.raw_values if value not in allowed)[0]
    held = take_away.replace("</body>", f"<p>{planted}</p></body>")
    assert raw_values_in(held, run_file_text, take_aways.raw_values) == [planted]


@pytest.mark.parametrize("when", ["new_run", "stopped", "finished"])
def test_a_take_away_of_the_example_study_holds_no_raw_value_its_run_file_doesn_t(
        take_aways: TakeAways, when: str) -> None:
    take_away, run_file_text = take_aways.prepare[when]
    assert raw_values_in(take_away, run_file_text, take_aways.raw_values) == []


def test_an_explore_take_away_with_its_run_plan_holds_no_raw_value_its_run_file_doesn_t(
        take_aways: TakeAways) -> None:
    take_away, run_file_text = take_aways.explore
    assert raw_values_in(take_away, run_file_text, take_aways.raw_values) == []


@pytest.mark.parametrize("when", ["new_run", "stopped", "finished"])
def test_a_take_away_embeds_its_run_file_as_it_is_when_written(take_aways: TakeAways,
                                                               when: str) -> None:
    take_away, run_file_text = take_aways.prepare[when]
    inputs = json.loads(RUN_INPUTS.search(take_away).group(1))
    assert inputs["run_file"] == json.loads(run_file_text)


def test_a_take_away_is_the_dashboard_keeping_the_page_rules_and_loading_nothing_from_outside(
        take_aways: TakeAways) -> None:
    for take_away, _ in [*take_aways.prepare.values(), take_aways.explore]:
        assert page.problems_in_page(take_away) == []
        assert offline_policy.external_references(take_away) == []
        assert CODE_SCRIPT.search(take_away).group(1) == page_script()
        assert 'id="run-file-picker"' in take_away
        assert "<noscript>" in take_away


def test_the_toolbox_s_own_dashboard_embeds_no_run() -> None:
    assert RUN_INPUTS.search(BUILT) is None


def test_a_take_away_carries_each_clean_dataset_s_columns_and_their_confirmed_types(
        take_aways: TakeAways) -> None:
    take_away, _ = take_aways.explore
    inputs_text = RUN_INPUTS.search(take_away).group(1)
    (clean_folder,) = take_aways.study_folder.glob("clean-*")
    index = json.loads((clean_folder / "columns.json").read_text(encoding="utf-8"))
    assert json.dumps(clean_folder.name) in inputs_text
    for entry in index["columns"]:
        assert json.dumps(entry["name"]) in inputs_text, entry["name"]
        assert json.dumps(entry["type"]) in inputs_text, entry["type"]


def test_a_take_away_carries_the_study_s_causal_graphs(take_aways: TakeAways) -> None:
    take_away, _ = take_aways.explore
    inputs_text = RUN_INPUTS.search(take_away).group(1)
    for text in ("causal-graph-1", "Items in the order", "Order value",
                 "Drawn for the take-away test."):
        assert json.dumps(text) in inputs_text, text


# A piece of a cell or a string, as the Run plan's check reads one: letters, digits and the
# marks inside a name or a number.
PIECE = re.compile(r"[A-Za-z0-9_.:-]+")


def pieces_of(value: object) -> set[str]:
    """Each piece of every key, string and number in the JSON value `value`, a whole number
    written as one however it is held (50000, 50000.0 or "50000")."""
    if isinstance(value, dict):
        return set().union(*[pieces_of(key) | pieces_of(item) for key, item in value.items()])
    if isinstance(value, list):
        return set().union(set(), *[pieces_of(item) for item in value])
    if isinstance(value, bool) or value is None:
        return set()
    return {piece_as_number(piece) for piece in PIECE.findall(str(value))}


def piece_as_number(piece: str) -> str:
    """`piece`, or the whole number it writes, written without a decimal point."""
    try:
        number = float(piece)
    except ValueError:
        return piece
    return str(int(number)) if number.is_integer() else piece


def test_a_take_away_carries_the_run_plan_s_counts(take_aways: TakeAways) -> None:
    take_away, _ = take_aways.explore
    inputs = json.loads(RUN_INPUTS.search(take_away).group(1))
    (plan_file,) = (take_aways.explore_folder / "packet").rglob("run-plan.csv")
    header, *rows = csv_rows_of(plan_file.read_text(encoding="utf-8"))
    carried = pieces_of(inputs)
    for row in rows:
        for column, cell in zip(header, row, strict=True):
            assert pieces_of(cell) <= carried, (column, cell)


# A Run file whose columns.fills names a column by digits alone, which JavaScript's objects
# move first; the hash the page's script must print for it in Node 22, as the Toolbox does (the
# script of 2026-12-05, before the take-away, printed
# 5a26f2325b5b5f3d910e0b3242e3a5b7d211b80fd015dbc44176193b7cbe856d, the keys reordered).
NODE_DIGITS_KEY_HASH = "12fab648e7eb3cd0369718efd3333e17ed6f33a4871361186d508ff9522a362c"


def with_a_digits_key() -> dict[str, object]:
    """A new explore run's Run file, filling a column named "2024" after one named "staff"."""
    filled = run_file.starting_run_file("explore")
    filled["columns"]["fills"] = {"staff": "median", "2024": "mean"}
    return filled


def test_the_page_hashes_a_run_file_with_a_digits_key_as_the_toolbox_does() -> None:
    assert run_file.hash_of(with_a_digits_key()) == NODE_DIGITS_KEY_HASH
