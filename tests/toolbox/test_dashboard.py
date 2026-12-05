"""The Dashboard, `eda_helper/dashboard.py`, and the page it builds,
`eda_helper/dashboard.html`: one offline page for every Workflow that opens a Run file, edits
everything in it but code, checks it as `run_file.problems_in_run_file` does, and saves
`run.edit.json`.

The tests read the page `dashboard.py` builds. What its script does was run in Node 22 on the
same page; the values Node printed are held here, as `test_run_file.py` holds what
`JSON.stringify` writes."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

import offline_policy
from eda_helper import artifacts, dashboard, page, rules, run_file, wording, workflows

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
        "answers": run_file.ANSWERS}))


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
        if field["kind"] == "one_of":
            one_of_fields.append(field)
    assert {field["key"] for field in one_of_fields} == {"method", "cycle", "block", "kind",
                                                         "operation", "grain"}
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
    assert panels["combinations"]["kind"] == "rows"
    assert list(fields_by_key(panels["combinations"])) == list(run_file.COMBINATION_KEYS)
    assert list(panels["combinations"]["new"]) == list(run_file.COMBINATION_KEYS)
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
        reads = set(workflow.report_reads)
        for step in workflow.steps:
            reads |= set(step.reads)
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
NODE_BASE_HASH = "e02004684940e964e1e7828f9823437ebdaeb0ee4d858ceef08cd964e162f41d"
NODE_PROPOSED_HASH = "c64ee207649a92ab8b9f60b0066a47138c819ff148809ea87446643d7caf0f32"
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
NODE_UNITS_HASH = "6e58b524405f68eee72c80b319d29a41477ed132b9ccde0c0a76aeb0771a53d8"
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
