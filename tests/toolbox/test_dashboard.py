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

import pandas as pd
import pytest

import eda_helper as eh
import offline_policy
from test_report_prepare import decide_billing_date, edit_run_file, printed_by
from test_run_file import what_the_run_reads
from eda_helper import artifacts, augmentation, cache, costs, dashboard, forecasting, graph
from eda_helper import graph_menu, page
from eda_helper import rules, run_file, run_plan, wording, workflows
from eda_helper.paths import PACKET_FOLDER
from eda_helper.records import ArtifactData
from eda_helper.run import write_take_away
from eda_helper.text import duration_text, number_text, percent_text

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


def test_number_formats_match_the_dashboard_script_at_rounding_boundaries() -> None:
    # Read these results from the Dashboard's functions in Node.js 22.
    seconds = (2.55, 1.05, 1.25, 1.75, 12.5, 423)
    rendered = ["2.5 seconds", "1.1 seconds", "1.2 seconds", "1.8 seconds",
                "12 seconds", "7 minutes"]
    units = [duration_text(value) if value < 60 else duration_text(value / 60, "minute")
             for value in seconds]
    assert units == rendered
    assert [percent_text(share) for share in (0.0625, 0.0675, 0.0255)] == [
        "6.2%", "6.8%", "2.5%"]
    assert [number_text(value) for value in (999.96, -999.96, 1e-8, -1e-8)] == [
        "1,000", "−1,000", "below 0.001", "above −0.001"]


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
                       ("link", run_file.LINK_KEYS),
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
        "explore": ["full", "eda"], "describe": ["training", "whole_population"],
        "workflows": run_file.WORKFLOWS, "split_methods": run_file.SPLIT_METHODS,
        "time_split_methods": run_file.TIME_SPLIT_METHODS, "cycles": run_file.CYCLES,
        "blocks": run_file.BLOCKS, "kinds": run_file.KINDS, "operations": run_file.OPERATIONS,
        "training_operations": run_file.TRAINING_OPERATIONS,
        "two_column_operations": run_file.TWO_COLUMN_OPERATIONS, "grains": run_file.GRAINS,
        "answers": run_file.ANSWERS, "directions": run_file.DIRECTIONS,
        "fills": run_file.FILLS, "graph_parts": run_file.GRAPH_PARTS,
        "if_failing": run_file.IF_FAILING, "models": run_file.MODELS,
        "model_graph_kind": run_file.MODEL_GRAPH_KIND,
        "model_predictor_sets": run_file.MODEL_PREDICTOR_SETS,
        "named_techniques": run_file.NAMED_TECHNIQUES,
        "run_rules": run_file.RUN_RULE_NAMES,
        "suite_add_arguments": run_file.SUITE_ADD_ARGUMENTS,
        "search": run_file.ALLOWED_VALUES["search"],
        "rounds": run_file.ALLOWED_VALUES["rounds"], "pin": run_file.ALLOWED_VALUES["pin"],
        "pin_by_model": run_file.ALLOWED_VALUES["pin_by_model"],
        "fit_weights": run_file.ALLOWED_VALUES["fit_weights"], "better": run_file.BETTER,
        "forecast_how": run_file.FORECAST_HOW}))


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
                                                         "if_failing", "search", "rounds",
                                                         "fit_weights", "explore", "describe"}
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
    ("links", "datasets", "rows", run_file.LINK_KEYS),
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
                          ("quality_rules", run_file.QUALITY_RULE_KEYS)]:
        assert panels[section]["kind"] == "rows"
        fields = fields_by_key(panels[section])
        assert list(fields) == list(keys)
        assert list(panels[section]["new"]) == [key for key in keys
                                               if not fields[key].get("optional")]
    # Graph requests are picked from the Graph menu, each a whole request in the key order.
    assert panels["graphs"]["kind"] == "graph_requests"
    assert list(panels["graphs"]["new"]) == list(run_file.GRAPH_REQUEST_KEYS)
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
        words += [text for said in panel.get("in_workflow", {}).values()
                  for text in said.values()]
        stack.append(panel["field"])
    while stack:
        field = stack.pop()
        stack += field.get("fields", [])
        words += [field["label"], field["help"]]
    words += re.findall(r"'([^'\n]{25,})'", page_script())
    for text in words:
        found = wording.banned_phrases_in(text, is_effects=True, inside_conditional=False)
        assert found == [], text


def test_each_workflow_shows_report_controls_and_the_sections_it_reads() -> None:
    shown = page_data()["sections_of_workflows"]
    for workflow in workflows.WORKFLOWS.values():
        reads = {read.partition(".")[0] for read in workflow.report_reads}
        panels = shown[workflow.name]
        assert "report" in panels
        for step in workflow.steps:
            reads |= {read.partition(".")[0] for read in step.reads}
        assert [panel for panel in panels if panel != "report"] == [
            section for section in run_file.SECTIONS
            if section in reads and section not in (*NOT_EDITED, "report")]
    assert list(shown) == list(run_file.WORKFLOWS)


# --- What the script wrote, run in Node 22 ----------------------------------------------------

def proposal() -> dict[str, object]:
    """A Proposal as the Toolbox writes one, with a Run plan's warning."""
    return {"id": "type:order_date", "step": "type_proposals", "columns": ["order_date"],
            "change": {"type": "date", "format": "%Y-%m-%d"},
            "evidence": "Every value of order_date reads as a date.",
            "artifact_ids": ["table:order-date-values"], "refuse": [], "warn": [],
            "no_longer_made": False}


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
NODE_BASE_HASH = "cb6719499c602bab464fe0b90e5f823e364fa51e290eaa172a0539cdeb99fa6b"
NODE_PROPOSED_HASH = "c6183edaef9b48ce2985a9852bba8089c78a63a153bcd94b2a7f021de5c18b8d"
NODE_DECISION = {"answer": "change", "reason": "The site writes days first.",
                 "date": "2026-12-03", "new_value": {"type": "date", "format": "%d/%m/%Y"},
                 "made_in_bulk": False, "stale": False}


def test_the_page_hashes_a_run_file_as_the_toolbox_does() -> None:
    assert run_file.hash_of(opened_run_file()) == NODE_BASE_HASH


def test_the_page_saves_the_same_run_file_text_the_toolbox_writes() -> None:
    assert run_file.hash_of(edited_run_file()) == NODE_PROPOSED_HASH


def test_describe_explains_exposure_before_the_researcher_chooses_more_rows() -> None:
    describe = fields_by_key(panels_by_section()["analysis"])["describe"]
    help_text = describe["help"].lower()
    assert "training" in help_text
    assert "whole_population" in help_text and "held-out" in help_text
    assert "independent" in help_text
    assert "warn" in help_text and "later" in help_text


def test_describe_reopens_the_dashboard_edit_even_with_no_topics(tmp_path: Path) -> None:
    # Node 22 saved a new Describe Run file, then a whole-population edit.
    base_hash = "527ae5c15a54e3d6ed067a2b53c09701288222b306435ce39908073adb033c76"
    run_path = tmp_path / "run.json"
    run_file.write_run_file(run_file.starting_run_file("describe"), run_path)
    chosen = run_file.read_run_file(run_path)
    assert run_file.hash_of(chosen) == base_hash
    chosen["analysis"].update(describe="whole_population", compare_preparation=True)
    inputs = what_the_run_reads(chosen)
    chosen["report"] = {"topics": [], "export_topics": ["eda"], "preferred_page_mib": 2,
                        "warning_page_mib": 7, "memory_share": 0.5, "reader_notes": False}
    edit_path = tmp_path / "run.edit.json"
    edit_path.write_text(json.dumps({"base_hash": base_hash, "run_file": chosen}),
                         encoding="utf-8")
    run_file.write_run_file(run_file.read_edit(edit_path, run_path), run_path)
    reopened = run_file.read_run_file(run_path)
    assert reopened == chosen
    assert what_the_run_reads(reopened) == inputs
    assert run_file.hash_of(reopened) == (
        "815bccdc2e81119b096adc727b5a190774dcde05e6b7f0dd648272d99eabb5a5")


def test_the_page_hashes_explicit_analysis_and_report_choices_as_the_toolbox_does() -> None:
    chosen = edited_run_file()
    chosen["analysis"] = {"explore": "eda", "compare_preparation": True}
    chosen["report"] = {"topics": ["eda"], "export_topics": [], "warning_page_mib": 5,
                        "memory_share": 1}
    assert run_file.problems_in_run_file(chosen) == []
    assert run_file.hash_of(chosen) == (
        "dd321829c03b7c41365ae6acbc66612975cf9e47b40c538f6988798519ff993d")


def test_the_page_and_toolbox_accept_whole_mib_written_as_decimals() -> None:
    chosen = edited_run_file()
    chosen["report"] = {"preferred_page_mib": 5.0, "warning_page_mib": 10.0}
    assert run_file.problems_in_run_file(chosen) == []
    assert run_file.hash_of(chosen) == NODE_PROPOSED_HASH


def test_the_page_refuses_invalid_analysis_and_report_choices_as_the_toolbox_does() -> None:
    broken = edited_run_file()
    broken["analysis"] = {"explore": "other", "compare_preparation": 1}
    broken["report"] = {"topics": ["bad"], "export_topics": ["eda", "eda"],
                        "warning_page_mib": 4, "memory_share": 0}
    topics = page_data()["report_topics"]
    assert topics == list(run_file.TOPICS)
    allowed = ", ".join(json.dumps(key) for key in topics[:-1]) + f' or "{topics[-1]}"'
    assert run_file.problems_in_run_file(broken) == [
        "analysis.explore: \"other\" isn't one of \"full\" or \"eda\".",
        "analysis.compare_preparation: needs true or false, not 1.",
        f"report.topics: \"bad\" isn't one of {allowed}.",
        'report.export_topics: "eda" is listed more than once.',
        "Set report.warning_page_mib to at least report.preferred_page_mib.",
        "Set report.memory_share to a number above 0 and at most 1, such as 0.5 for half "
        "the available working memory."]


def test_the_dashboard_edits_and_checks_whether_a_report_carries_reader_notes() -> None:
    choice = fields_by_key(panels_by_section()["report"])["reader_notes"]
    assert choice["kind"] == "flag"
    assert "browser" in choice["help"]
    assert "report.reader_notes" in page_script()
    broken = edited_run_file()
    broken["report"] = {"reader_notes": 1}
    assert run_file.problems_in_run_file(broken) == [
        "report.reader_notes: needs true or false, not 1."]


def test_an_edit_an_older_page_saved_without_no_longer_made_reads_as_before(
        tmp_path: Path) -> None:
    run_path = tmp_path / "run.json"
    run_file.write_run_file(opened_run_file(), run_path)
    older = edited_run_file()
    for entry in older["proposals"]:
        del entry["no_longer_made"]
    edit_path = tmp_path / "run.edit.json"
    edit_path.write_text(json.dumps({"base_hash": NODE_BASE_HASH, "run_file": older}),
                         encoding="utf-8")
    assert run_file.read_edit(edit_path, run_path) == edited_run_file()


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
NODE_UNITS_HASH = "9304cad2ef91adab282a7c84296b55fba17bdf3aecc7abbe9af26c1268bff4a2"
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
    for section, keys in run_file.LATER_KEYS["section_keys"].items():
        for key in keys:
            del earlier[section][key]
    for section in run_file.LATER_KEYS["sections"]:
        del earlier[section]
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
    broken["suite"]["interaction_models"] = 2.5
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
    warned["suite"]["interaction_models"] = 11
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
NODE_EARLIER_HASH = "c6183edaef9b48ce2985a9852bba8089c78a63a153bcd94b2a7f021de5c18b8d"
NODE_NEW_KEYS_HASH = "bc8a86a321229c97d769fb45f8f5279069cedc5b3afd07dd876fbe2eca8f5b2c"
NODE_NEW_KEYS_PROBLEMS = [
    'objective.hypotheses item 1.direction: "up" isn\'t one of "two-sided", "greater" or '
    '"less".',
    'columns.fills."price": "middle" isn\'t one of "mean", "median", "mode" or '
    '"missing_level".',
    'columns.fills: " " isn\'t a column name; each key is the name of a column to fill.',
    'suite.only: "deep_thought" isn\'t a model. The models are "baseline", "ols", "logit", '
    '"multinomial_logit", "ordered_logit", "poisson", "gradient_boosting", "shallow_tree", '
    '"quantile_median", "quantile_p90", "cox", "gamma_regression", "log_ols", '
    '"negative_binomial_regression", "robust_regression", "elastic_net", "random_forest", '
    '"naive_bayes", "lda", "qda", '
    '"knn", "linear_svm", "linear_svr", "approximate_kernel_svm", "kernel_svm", '
    '"uncapped_random_forest", "hierarchical_clustering", "deep_learning", '
    '"bayesian_network", "energy_based_models", "hidden_markov_models" and '
    '"markov_random_fields".',
    'suite.settings.ols: needs an object of that model\'s settings, such as '
    '{"iterations": 300}, not 3.',
    'suite.settings.gradient_boosting.iterations: needs a number, text in quotes, or true or '
    'false, not [300].',
    'suite.leaderboard: needs a whole number, 1 or more, not 0.',
    'suite.interaction_models: needs a whole number. Found 2.5.',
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
    "suite.interaction_models: 11 is outside 1 to 10.",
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
    assert len(NODE_WARNINGS) == 5


def test_a_warning_never_stops_the_edit_being_saved() -> None:
    script = page_script()
    assert "warningsInRunFile(current.edited)" in script
    saving = re.search(r"save-edit'\)\.disabled = (.*?);", script).group(1)
    assert saving == "problems.length > 0"


def test_the_fills_show_only_in_a_run_of_a_workflow_that_reads_them() -> None:
    fills = fields_by_key(panels_by_section()["columns"])["fills"]
    assert fills["workflows"] == run_file.READ_IN["columns.fills"]
    assert "prepare" not in fills["workflows"]


def test_an_explore_run_is_shown_only_the_effects_settings_it_reads() -> None:
    fields = fields_by_key(panels_by_section()["effects"])
    explore, effects = (
        [key for key, field in fields.items() if workflow in field.get("workflows", [workflow])]
        for workflow in ("explore", "effects"))
    assert explore == ["outcome_time_column", "notes"]
    assert effects == list(run_file.EFFECTS_KEYS)
    read = {read for step in workflows.WORKFLOWS["explore"].steps for read in step.reads
            if read.partition(".")[0] == "effects"}
    assert read == {"effects.outcome_time_column"}


def test_the_effects_panel_says_what_it_does_for_an_explore_run() -> None:
    panel = next(each for each in page_data()["panels"] if each["section"] == "effects")
    said = panel["in_workflow"]
    assert list(said) == ["explore"]
    assert "effects" not in said["explore"]["title"]
    assert "graph" not in said["explore"]["intro"] and "cutoff" in said["explore"]["intro"]
    # The page draws the heading and the sentence of the run's own Workflow.
    assert "panel.in_workflow" in page_script()


def test_the_rounds_field_explains_each_level_and_tells_them_from_halving_s() -> None:
    field = fields_by_key(panels_by_section()["suite"])["rounds"]
    assert "rounds" in field["label"].lower() and "search" in field["label"].lower()
    for level in ("off", "gate", "one", "shrink"):
        assert f'"{level}"' in field["help"], level
    assert "halving rounds" in field["help"]
    # The Target gate warns and stops no search.
    assert re.search(r"\banyway\b", field["help"]) and "skips the" not in field["help"]


@pytest.mark.parametrize(("section", "keys"), [
    ("suite", ("search", "rounds", "pin", "budget", "fit_weights", "interactions",
               "interaction_models", "coverage", "routing")),
    ("objective", ("costs",)),
    ("columns", ("features",)),
    ("effects", ("what_if",)),
])
def test_the_dashboard_has_fields_for_the_new_run_file_keys(
        section: str, keys: tuple[str, ...]) -> None:
    fields = fields_by_key(panels_by_section()[section])
    assert set(keys) <= set(fields)


def test_the_routing_field_explains_its_three_kinds_of_answer() -> None:
    field = fields_by_key(panels_by_section()["suite"])["routing"]
    assert '"auto"' in field["help"] and '"off"' in field["help"]
    assert "column" in field["help"]
    # Until the search finds Segments for itself, "auto" gives what "off" gives.
    assert re.search(r"for now|not yet|until", field["help"])


def test_the_dashboard_can_start_a_graph_request_without_a_model() -> None:
    graph = panels_by_section()["graphs"]["new"]
    assert "model" in graph and graph["model"] is None


def test_describe_edits_named_requests_without_explore_model_controls() -> None:
    fields = fields_by_key(panels_by_section()["suite"])
    describe_fields = {key for key, field in fields.items()
                       if "describe" in field.get("workflows", ["describe"])}
    assert "suite" in page_data()["sections_of_workflows"]["describe"]
    assert describe_fields == {"add", "notes"}
    assert "mahalanobis" in fields["add"]["describe_help"]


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
NODE_DIGITS_KEY_HASH = "043ea45c8dd0dbc19173ba1a7b322aa6475e500baf2d576f32c60356a3242005"


def with_a_digits_key() -> dict[str, object]:
    """A new explore run's Run file, filling a column named "2024" after one named "staff"."""
    filled = run_file.starting_run_file("explore")
    filled["columns"]["fills"] = {"staff": "median", "2024": "mean"}
    return filled


def test_the_page_hashes_a_run_file_with_a_digits_key_as_the_toolbox_does() -> None:
    assert run_file.hash_of(with_a_digits_key()) == NODE_DIGITS_KEY_HASH


# --- The Model library panel ----------------------------------------------------------------

# The run's sizes, by their names in the stated costs, that the page works out each model's cost
# and memory at, and the settings it changes them to: every setting a stated cost reads.
LIBRARY_SIZES = {"n": 1_000_000, "n_tr": 600_000, "n_v": 200_000, "p": 12, "q": 40, "K": 3}
CHANGED_SETTINGS = {"sample_rows": 400_000,
                    "gradient_boosting": {"iterations": 300, "leaves": 63},
                    "random_forest": {"trees": 300, "leaves": 2000, "rows_per_tree": 50_000},
                    "knn": {"rows": 40_000}, "elastic_net": {"rows": 100_000},
                    "approximate_kernel_svm": {"rows": 100_000, "components": 600}}

# What the page's `modelCostOf` and `settingsToLower` must print in Node 22 for every row of the
# Model library at `LIBRARY_SIZES` plus the graph's stated Node costs, first at its default
# settings, then at `CHANGED_SETTINGS`:
# its operations, its memory in bytes, and the settings to lower, as `suite.settings` names
# them.
PAGE_MODEL_COSTS = {
    "baseline": [[600000.0, 4800000.0, []], [600000.0, 4800000.0, []]],
    "ols": [[1920064000.0, 16012800.0, []], [1920064000.0, 16012800.0, []]],
    "logit": [[96960064000.0, 16012800.0, []], [96960064000.0, 16012800.0, []]],
    "multinomial_logit": [[1440864000000.0, 132915200.0, ["sample_rows"]],
                          [2880864000000.0, 265715200.0, ["sample_rows"]]],
    "ordered_logit": [[186792000000.0, 65600000.0, ["sample_rows"]],
                      [373584000000.0, 131200000.0, ["sample_rows"]]],
    "poisson": [[96960064000.0, 16012800.0, []], [96960064000.0, 16012800.0, []]],
    "gradient_boosting": [[3619200000.0, 21624576.0, ["sample_rows"]],
                          [25958400000.0, 43224576.0, ["sample_rows"]]],
    "shallow_tree": [[126789411.41594505, 28800000.0, ["sample_rows"]],
                     [267978822.8318901, 57600000.0, ["sample_rows"]]],
    "quantile_median": [[80144000000.0, 48000000.0, ["sample_rows"]],
                        [80144000000.0, 48000000.0, ["sample_rows"]]],
    "quantile_p90": [[80144000000.0, 48000000.0, ["sample_rows"]],
                     [80144000000.0, 48000000.0, ["sample_rows"]]],
    "cox": [[96011516761.7851, 422400000.0, []], [96011516761.7851, 422400000.0, []]],
    "gamma_regression": [[96960064000.0, 16012800.0, []], [96960064000.0, 16012800.0, []]],
    "log_ols": [[1944064000.0, 20812800.0, []], [1944064000.0, 20812800.0, []]],
    "negative_binomial_regression": [[96960064000.0, 16012800.0, []],
                                     [96960064000.0, 16012800.0, []]],
    "robust_regression": [[160000000000.0, 192000000.0, ["sample_rows"]],
                          [320000000000.0, 384000000.0, ["sample_rows"]]],
    "elastic_net": [[1640000000.0, 56000000.0, ["elastic_net.rows"]],
                    [2320000000.0, 112000000.0, ["elastic_net.rows"]]],
    "random_forest": [[3449050971.091868, 14400000.0, ["sample_rows"]],
                      [31027088139.384888, 48000000.0,
                       ["random_forest.trees", "random_forest.leaves"]]],
    "naive_bayes": [[72000000.0, 32000960.0, []], [72000000.0, 32000960.0, []]],
    "lda": [[320000000.0, 128000000.0, ["sample_rows"]],
            [640000000.0, 256000000.0, ["sample_rows"]]],
    "qda": [[320000000.0, 128000000.0, ["sample_rows"]],
            [640000000.0, 256000000.0, ["sample_rows"]]],
    "knn": [[161032800000.0, 73508864.0, ["knn.rows"]],
            [321065600000.0, 79908864.0, ["knn.rows"]]],
    "linear_svm": [[72000000000.0, 128000000.0, ["sample_rows"]],
                   [144000000000.0, 256000000.0, ["sample_rows"]]],
    "linear_svr": [[8000000000.0, 128000000.0, ["sample_rows"]],
                   [16000000000.0, 256000000.0, ["sample_rows"]]],
    "approximate_kernel_svm": [
        [135627000000.0, 720000000.0,
         ["approximate_kernel_svm.components", "approximate_kernel_svm.rows"]],
        [542616000000.0, 2880000000.0,
         ["approximate_kernel_svm.components", "approximate_kernel_svm.rows"]]],
    "kernel_svm": [[0.0, 0.0, []], [0.0, 0.0, []]],
    "uncapped_random_forest": [[0.0, 0.0, []], [0.0, 0.0, []]],
    "hierarchical_clustering": [[0.0, 0.0, []], [0.0, 0.0, []]],
    "deep_learning": [[0.0, 0.0, []], [0.0, 0.0, []]],
    "bayesian_network": [[2_988_600_407.0, 32_000_520.0, []],
                         [2_988_600_407.0, 32_000_520.0, []]],
    "energy_based_models": [[0.0, 0.0, []], [0.0, 0.0, []]],
    "hidden_markov_models": [[0.0, 0.0, []], [0.0, 0.0, []]],
    "markov_random_fields": [[0.0, 0.0, []], [0.0, 0.0, []]],
}


def library_data() -> dict[str, object]:
    """What the page embeds for its Model library panel, beyond the rule data."""
    return page_data()["model_library"]


def test_the_page_works_out_a_model_s_cost_with_one_evaluator_held_to_costs_py() -> None:
    script = page_script()
    assert script.count("function modelCostOf(") == 1
    assert script.count("function settingsToLower(") == 1
    rows = [row["name"] for row in rules.RULES["models"]["rows"]]
    assert list(PAGE_MODEL_COSTS) == rows
    sizes = LIBRARY_SIZES | {"node_operations": 2_988_600_407, "node_memory_bytes": 32_000_520}
    for name in rows:
        python = []
        for settings in ({}, CHANGED_SETTINGS):
            cost = costs.model_cost_of(name, sizes, settings)
            python.append([pytest.approx(cost.operations, rel=1e-12),
                           pytest.approx(cost.memory_bytes, rel=1e-12),
                           costs.settings_to_lower(name, sizes, settings)])
        assert PAGE_MODEL_COSTS[name] == python, name


def test_the_page_fills_a_setting_s_size_as_costs_py_does() -> None:
    held = library_data()
    assert held["setting_sizes"] == costs.SETTING_SIZES
    assert held["depth_sizes"] == costs.DEPTH_SIZES
    assert held["sample_rows"] == run_file.SAMPLE_ROWS_SETTING.name


def test_the_page_holds_each_setting_s_words_and_range_as_the_run_file_check_does() -> None:
    """A ticked model's settings open with each one's default, range and what it trades, the
    words the check's warning names."""
    held = library_data()["settings"]
    every = {model: settings for model, settings in run_file.SETTINGS.items() if settings}
    every[run_file.SAMPLE_ROWS_SETTING.name] = {
        run_file.SAMPLE_ROWS_SETTING.name: run_file.SAMPLE_ROWS_SETTING}
    assert list(held) == list(every)
    for model, settings in every.items():
        assert list(held[model]) == list(settings), model
        for name, setting in settings.items():
            assert held[model][name] == {
                "default": setting.default, "low": setting.low, "high": setting.high,
                "whole_number": setting.takes_whole_number, "shown": setting.shown,
                "trades": setting.trades}, f"{model}.{name}"


# The Run files whose models' memory the page warns of at `LIBRARY_SIZES`: the approximate
# kernel SVM added at its defaults, past 600 MB, and at `CHANGED_SETTINGS`, past 1 GB.
def memory_run_file(settings: dict[str, object]) -> dict[str, object]:
    planned = run_file.starting_run_file("explore")
    planned["suite"]["add"] = ["approximate_kernel_svm"]
    planned["suite"]["settings"] = settings
    return planned


# What the page's panel printed in Node 22 for each of `memory_run_file({})` and
# `memory_run_file(CHANGED_SETTINGS)`: the warning past 600 MB, then past 1 GB, each naming the
# settings to lower. Neither stops the Run file being saved.
PAGE_MEMORY_WARNINGS = [
    ["The approximate kernel SVM would hold about 687 MB at this run's sizes, past 600 MB, "
     "well over half the memory the Toolbox is built to stay within: lower "
     "suite.settings.approximate_kernel_svm.components or "
     "suite.settings.approximate_kernel_svm.rows in the Run file to lower it. The run fits it "
     "as the Run file sets it."],
    ["The approximate kernel SVM would hold about 2,747 MB at this run's sizes, past 1 GB, the "
     "memory the Toolbox is built to stay within: lower "
     "suite.settings.approximate_kernel_svm.components or "
     "suite.settings.approximate_kernel_svm.rows in the Run file to lower it. The run fits it "
     "as the Run file sets it."],
]


def test_the_page_warns_of_memory_over_600_mb_and_over_1_gb_as_the_run_plan_does() -> None:
    assert library_data()["memory_warnings"] == [[limit, words] for limit, words
                                                 in run_plan.MEMORY_WARNINGS]
    assert "function memoryWarnings(" in page_script()
    said = [run_plan.memory_warnings_of(memory_run_file(settings), LIBRARY_SIZES)
            for settings in ({}, CHANGED_SETTINGS)]
    assert said == PAGE_MEMORY_WARNINGS
    for settings in ({}, CHANGED_SETTINGS):
        assert run_file.problems_in_run_file(memory_run_file(settings)) == []


def with_settings_warned() -> dict[str, object]:
    """`edited_run_file` with settings outside their ranges, and settings for a model the run
    doesn't fit: each kept, with a warning."""
    warned = edited_run_file()
    warned["suite"]["add"] = ["approximate_kernel_svm"]
    warned["suite"]["settings"] = {
        "sample_rows": 600_000,
        "gradient_boosting": {"iterations": 5000, "learning_rate": 0.001},
        "approximate_kernel_svm": {"components": 1_200},
        "knn": {"neighbours": 15}}
    return warned


def with_settings_broken() -> dict[str, object]:
    """`edited_run_file` with settings the check can't run: a model with none, a setting a
    model hasn't, a value of the wrong kind, and a name that isn't a model."""
    broken = edited_run_file()
    broken["suite"]["settings"] = {"ols": {"x": 1},
                                   "gradient_boosting": {"depth": 3, "iterations": 2.5},
                                   "sample_rows": "many", "deep_thought": {}}
    return broken


# What the page's check printed in Node 22: every warning it gave on `with_settings_warned`, and
# every problem it named in `with_settings_broken`.
PAGE_SETTINGS_WARNINGS = [
    "suite.settings.sample_rows: 600,000 is outside 50,000 to 500,000, the range it runs best "
    "in: a larger sample can steady a fit and takes more memory and time. Quantile fits use "
    "at most 50,000 Training rows. The run uses it as written.",
    "suite.settings.gradient_boosting.iterations: 5,000 is outside 20 to 1,000, the range it "
    "runs best in: more trees follow the Training rows more closely and take longer, in step "
    "with their number; fewer can stop before the trees find the data's shape. The run uses it "
    "as written.",
    "suite.settings.gradient_boosting.learning_rate: 0.001 is outside 0.01 to 0.3, the range "
    "it runs best in: a larger rate lets each tree count for more, so fewer trees get as far "
    "but the fit can overshoot the best one; a smaller one needs more iterations to get as "
    "far. The run uses it as written.",
    "suite.settings.approximate_kernel_svm.components: 1,200 is outside 100 to 1,000, the "
    "range it runs best in: more columns follow finer bends, at memory and time that grow "
    "with them; fewer give a coarser kernel. The Run file keeps this request as written. "
    "For a Target of classes, the fit may use fewer kernel columns. "
    "Check the Model card for the count it used.",
    'suite.settings.knn: "knn" runs only where suite.add or suite.only names it, so its '
    "settings change nothing; name it there to fit it, or take its settings out.",
]
PAGE_SETTINGS_PROBLEMS = [
    'suite.settings.ols: "ols" has no settings to change. The models with settings are '
    '"gradient_boosting", "shallow_tree", "elastic_net", "random_forest", "knn", "linear_svm", '
    '"linear_svr" and "approximate_kernel_svm"; "sample_rows", written beside them, sets '
    "an upper limit on Training rows for sampled fits.",
    'suite.settings.gradient_boosting.depth: "depth" isn\'t a setting of "gradient_boosting"; '
    'its settings are "iterations", "leaves", "learning_rate" and "min_leaf_rows".',
    "suite.settings.gradient_boosting.iterations: needs a whole number, not 2.5. Its default "
    "is 100; its range is 20 to 1,000.",
    'suite.settings.sample_rows: needs a whole number, not "many". Its default is 200,000; its '
    "range is 50,000 to 500,000.",
    'suite.settings.deep_thought: "deep_thought" isn\'t a model. The models with settings are '
    '"gradient_boosting", "shallow_tree", "elastic_net", "random_forest", "knn", "linear_svm", '
    '"linear_svr" and "approximate_kernel_svm"; "sample_rows", written beside them, sets '
    "an upper limit on Training rows for sampled fits.",
]


def test_the_page_keeps_a_setting_outside_its_range_with_the_check_s_warning() -> None:
    script = page_script()
    assert "settingsWarnings(" in script
    assert run_file.problems_in_run_file(with_settings_warned()) == []
    assert run_file.warnings_in_run_file(with_settings_warned()) == PAGE_SETTINGS_WARNINGS


def test_the_page_names_every_problem_of_the_settings_as_the_check_does() -> None:
    assert "settingKindProblems(" in page_script()
    assert run_file.problems_in_run_file(with_settings_broken()) == PAGE_SETTINGS_PROBLEMS


def library_field() -> dict[str, object]:
    """The suite panel's Model library: the field that edits `suite.only`, and with it
    `suite.add` and `suite.settings`."""
    return fields_by_key(panels_by_section()["suite"])["only"]


def test_the_suite_panel_shows_the_model_library_with_its_three_way_switch() -> None:
    field = library_field()
    assert field["kind"] == "model_library"
    values = [value for value, _ in field["choices"]]
    words = [label for _, label in field["choices"]]
    assert values == ["null", "names", "best"]
    assert words[0].startswith("The defaults")
    assert words[1].startswith("Only the ticked models")
    assert "best of each family" in words[2] and "latest" in words[2]


# Each switch, as the page wrote `suite` in Node 22 from `edited_run_file`: "The defaults" with
# a proposed and a named model ticked and the named one's setting changed; "Only the ticked
# models" opened on a Run file whose suite.add names knn, ticked again here, written once; and
# "The best of each family from the latest run".
PAGE_SWITCHES = {
    "null": {"add": ["random_forest", "knn"], "only": None,
             "settings": {"knn": {"neighbours": 50}}},
    "names": {"add": [], "only": ["baseline", "ols", "knn"], "settings": {}},
    "best": {"add": [], "only": "best", "settings": {}},
}


def test_each_switch_writes_a_run_file_the_check_accepts() -> None:
    assert list(PAGE_SWITCHES) == [value for value, _ in library_field()["choices"]]
    fitted = {}
    for value, written in PAGE_SWITCHES.items():
        switched = edited_run_file()
        switched["suite"] |= written
        assert run_file.problems_in_run_file(switched) == [], value
        assert run_file.warnings_in_run_file(switched) == [], value
        fitted[value] = run_file.models_fitted_by(switched["suite"]["add"],
                                                  switched["suite"]["only"])
    assert {"random_forest", "knn"} <= set(fitted["null"])
    assert fitted["names"] == ["baseline", "ols", "knn"]


# The panel's own warnings and notes, which no Run file check gives, by what each says: a
# ticked model that fits none of the run's Targets is skipped, saying why; a ticked proposed
# model is fitted without waiting for its check; a model ticked under "Only the ticked models"
# that suite.add names too is listed twice and written once.
PANEL_SENTENCES = {"fits_no_target": "skip", "proposed_ticked": "without waiting",
                   "listed_twice": "once"}


def test_the_panel_never_refuses_and_says_each_of_its_own_warnings() -> None:
    sentences = library_data()["sentences"]
    script = page_script()
    for name, says in PANEL_SENTENCES.items():
        assert says in sentences[name], name
        assert f"'{name}'" in script, name
    for sentence in sentences.values():
        assert wording.banned_phrases_in(sentence, is_effects=True,
                                         inside_conditional=False) == [], sentence


def test_out_models_sit_in_a_closed_list_with_their_reasons() -> None:
    script = page_script()
    assert "Not offered" in script + json.dumps(library_data())
    out =[row for row in rules.RULES["models"]["rows"] if row["tier"] == run_file.OUT]
    assert out and all(row["out_reason"] for row in out)
    assert "out_reason" in script


def test_an_explore_take_away_carries_each_model_s_cost_for_each_target_at_its_sizes(
        take_aways: TakeAways) -> None:
    take_away, run_file_text = take_aways.explore
    inputs = json.loads(RUN_INPUTS.search(take_away).group(1))
    library = inputs["model_library"]
    (clean_folder,) = take_aways.study_folder.glob("clean-*")
    index = json.loads((clean_folder / "columns.json").read_text(encoding="utf-8"))
    types = {entry["name"]: entry["type"] for entry in index["columns"]}
    targets = json.loads(run_file_text)["objective"]["targets"]
    assert [entry["target"] for entry in library["targets"]] == [
        target["target"] for target in targets]
    for entry in library["targets"]:
        fitting = [row["name"] for row in rules.RULES["models"]["rows"]
                   if row["tier"] != run_file.OUT
                   and types[entry["target"]] in row["target_types"]]
        assert list(entry["models"]) == fitting
        for name, carried in entry["models"].items():
            cost = costs.model_cost_of(name, entry["sizes"], {})
            assert carried == {"operations": pytest.approx(cost.operations),
                               "memory_bytes": pytest.approx(cost.memory_bytes)}, name
    # The Study holds no finished explore run, so no seconds per operation of the models step.
    assert library["seconds_per_operation"] is None


# --- The "Graphs you asked for" panel ---------------------------------------------------------
# A Graph request picked on screen, in each Workflow whose Report draws them: from the Clean
# dataset's columns or from a run table the Data packet holds, only the Graph menu's kinds that
# fit offered, each with a fixed sketch, and "Add" writing the request into `graphs` with its
# Artifact id, which the page computes from the rule data `graph_menu.py` reads. The page never
# refuses: a duplicate and a request past the most a Report draws are kept with a warning.

def graph_panel_data() -> dict[str, object]:
    """What the page embeds for its "Graphs you asked for" panel, beyond the rule data."""
    return page_data()["graph_requests"]


def graph_request(kind: str, y: str | None = None, x: str | None = None,
                  group: str | None = None, parts: tuple[str, ...] = ("training", "validation"),
                  table: str | None = None) -> dict[str, object]:
    """A Run file's `graphs` item, its keys in the Run file's order."""
    return {"kind": kind, "y": y, "x": x, "group": group, "parts": list(parts), "table": table,
            "model": None}


def example_column_types(take_aways: TakeAways) -> dict[str, str]:
    """Each column of the example Study's Clean dataset by its type in its column index."""
    (clean_folder,) = take_aways.study_folder.glob("clean-*")
    index = json.loads((clean_folder / "columns.json").read_text(encoding="utf-8"))
    return run_plan.column_types_of(index)


def test_the_graphs_panel_picks_from_columns_or_a_run_table_and_never_offers_confirmation(
        ) -> None:
    (panel,) = [panel for panel in page_data()["panels"] if panel["section"] == "graphs"]
    assert panel["title"] == "Graphs you asked for"
    assert panel["field"]["kind"] == "graph_requests"
    held = graph_panel_data()
    assert held["sources"] == [["columns", "From columns"], ["table", "From a run table"]]
    # Training and Validation by default, or one of them; never the Confirmation part.
    assert held["parts"] == [[["training", "validation"], "Training and Validation"],
                             [["training"], "Training"], [["validation"], "Validation"]]
    assert panel["field"]["new"]["parts"] == held["parts"][0][0]
    offered = {part for parts, _ in held["parts"] for part in parts}
    assert offered == set(run_file.GRAPH_PARTS)
    assert not offered & set(run_file.PARTS_NO_GRAPH_DRAWS)
    shown = page_data()["sections_of_workflows"]
    assert [workflow for workflow, sections in shown.items() if "graphs" in sections] == [
        "explore", "effects", "periods", "describe"]


def test_each_kind_offered_shows_a_small_fixed_sketch_not_drawn_from_data() -> None:
    sketches = graph_panel_data()["sketches"]
    assert list(sketches) == [kind.name for kind in graph_menu.MENU]
    assert all(sketches.values())
    assert "sketches" in page_script()


# Every type a column index gives a column, each of which the page reads as a Graph menu type.
INDEX_TYPES = (*cache.MEASURE_TYPES, *cache.DATE_TYPES, *cache.CODED_TYPES)


def menu_type_by_the_check(column_type: str) -> str:
    """The Graph menu type `request_problems` reads a column of the index type `column_type`
    as: a number where a histogram of it fits, a category where a bar chart of it fits, and a
    date where a weekly line of a number by it fits."""
    types = {"column": column_type, "measure": "numeric"}

    def fits(item: dict[str, object]) -> bool:
        return graph_menu.request_problems(item, "graphs item 1", types) == []

    if fits(graph_request("histogram", "column")):
        return "number"
    if fits(graph_request("bar", "column")):
        return "category"
    assert fits(graph_request("weekly_line", "measure", "column")), column_type
    return "date"


def test_the_page_reads_each_column_type_as_the_graph_menu_does() -> None:
    assert graph_panel_data()["menu_types"] == {
        column_type: menu_type_by_the_check(column_type) for column_type in INDEX_TYPES}


# The kinds the page's `kindsThatFit` must print in Node 22 for a `y` column of each Graph menu
# type, alone or by an `x` column of each type: the kinds it offers, in the menu's order, none
# where no kind fits.
PAGE_KINDS_THAT_FIT = {
    "number": ["histogram", "qq"], "category": ["bar", "pareto"], "date": [],
    "number by number": ["binned_scatter", "hexbin"],
    "number by category": ["box", "main_effects", "effects_pareto", "half_normal"],
    "number by date": ["weekly_line"], "category by number": ["pareto"],
    "category by category": ["heatmap"], "category by date": [], "date by number": [],
    "date by category": [], "date by date": []}


def test_only_the_kinds_that_fit_are_offered_for_each_column_pair_on_the_example(
        take_aways: TakeAways) -> None:
    assert page_script().count("function kindsThatFit(") == 1
    types = example_column_types(take_aways)
    menu_types = graph_panel_data()["menu_types"]
    column_kinds = [kind.name for kind in graph_menu.MENU
                    if kind.table is None and kind.name != run_file.MODEL_GRAPH_KIND]
    for y in types:
        for x in [None, *types]:
            if x == y:
                continue
            key = menu_types[types[y]]
            if x is not None:
                key += f" by {menu_types[types[x]]}"
            fitting = [kind for kind in column_kinds if graph_menu.request_problems(
                graph_request(kind, y, x), "graphs item 1", types) == []]
            assert PAGE_KINDS_THAT_FIT[key] == fitting, (y, x)


# Requests the page wrote in Node 22, each with the Artifact id its `graphRequestIdOf` printed
# from the rule data: one part drawn adds the part, either order of both parts gives one id, a
# run table's id goes in without its prefix, and a name's other characters become "-".
PAGE_REQUEST_IDS = [
    [graph_request("model_curve", "order_value", "distance_km") | {"model": "ols"},
     "graph:model_curve-order_value-by-distance_km-for-ols-full-validation"],
    [graph_request("model_curve", "order_value", "distance_km") | {"model": "ols (pruned)"},
     "graph:model_curve-order_value-by-distance_km-for-ols-pruned-validation"],
    [graph_request("box", "order_value", "site"), "graph:box-order_value-by-site"],
    [graph_request("box", "order_value", "site", parts=("validation", "training")),
     "graph:box-order_value-by-site"],
    [graph_request("histogram", "distance_km", parts=("training",)),
     "graph:histogram-distance_km-training"],
    [graph_request("weekly_line", "order_value", "order_date", "channel",
                   parts=("validation",)),
     "graph:weekly_line-order_value-by-order_date-by-channel-validation"],
    [graph_request("heatmap", "priority", "site"), "graph:heatmap-priority-by-site"],
    [graph_request("binned_scatter", "order_value", "distance_km"),
     "graph:binned_scatter-order_value-by-distance_km"],
    [graph_request("bar", "supplier"), "graph:bar-supplier"],
    [graph_request("calibration", table="table:calibration-late-logit"),
     "graph:calibration-calibration-late-logit"],
    [graph_request("effects", parts=("training",), table="table:node-effects-delivery_days"),
     "graph:effects-node-effects-delivery_days-training"],
    [graph_request("box", "order value (£)", "site name", parts=("validation",)),
     "graph:box-order-value-by-site-name-validation"],
    # Node 22 gave the page's id of it.
    [graph_request("bar", "名前 é"), "graph:bar-1d4e28fc"],
]


def test_the_page_computes_each_request_s_id_from_the_rule_data_as_python_does() -> None:
    script = page_script()
    assert script.count("function graphRequestIdOf(") == 1
    # The id's prefix, the order of its pieces and the words between them are the rule data's.
    assert "request_id" in script
    assert "const model = fittedGraphModelName(request.model);" in script
    assert all(f"{quote}graph:" not in script for quote in "'\"`")
    for item, artifact_id in PAGE_REQUEST_IDS:
        assert list(item) == list(run_file.GRAPH_REQUEST_KEYS)
        assert graph_menu.request_of(item).artifact_id == artifact_id, item


# The `graphs` the page's panel wrote in Node 22, picking on the example's columns, and a run
# table, each with "Add": one request of each kind the example's columns fit, and a calibration
# curve from a run table.
PAGE_WRITTEN_GRAPHS = [
    graph_request("box", "order_value", "site"),
    graph_request("histogram", "distance_km", parts=("training",)),
    graph_request("weekly_line", "order_value", "order_date", "channel", parts=("validation",)),
    graph_request("heatmap", "priority", "site"),
    graph_request("binned_scatter", "order_value", "distance_km"),
    graph_request("bar", "supplier"),
    graph_request("calibration", table="table:calibration-late-logit"),
]


def test_every_request_the_page_writes_passes_the_python_check(take_aways: TakeAways) -> None:
    assert graph_panel_data()["sentences"]
    types = example_column_types(take_aways)
    written = edited_run_file()
    written["graphs"] = PAGE_WRITTEN_GRAPHS
    assert run_file.problems_in_run_file(written) == []
    assert run_file.warnings_in_run_file(written) == []
    for number, item in enumerate(PAGE_WRITTEN_GRAPHS, start=1):
        assert list(item) == list(run_file.GRAPH_REQUEST_KEYS)
        assert graph_menu.request_problems(item, f"graphs item {number}", types) == [], item
    ids = [graph_menu.request_of(item).artifact_id for item in PAGE_WRITTEN_GRAPHS]
    assert len(set(ids)) == len(ids)


# The panel's own sentences, which no Run file check gives, by what each says: a duplicate is
# kept once; past the most a Report draws, "Add" still adds, and the run draws the first and
# lists the rest; a removed request's Analyst note stays in notes.md but no longer shows; and a
# group of many levels draws its top levels and the rest as "Other".
GRAPH_PANEL_SENTENCES = {"kept_once": "once", "past_most": "first",
                         "note_stays": "notes.md", "top_and_other": "Other"}


def test_the_graphs_panel_never_refuses_and_says_each_of_its_own_warnings() -> None:
    held = graph_panel_data()
    sentences = held["sentences"]
    script = page_script()
    for name, says in GRAPH_PANEL_SENTENCES.items():
        assert says in sentences[name], name
        assert f"'{name}'" in script, name
    assert "no longer" in sentences["note_stays"]
    # The levels a group draws are the rule data's, not the script's.
    assert "most_group_levels" in script
    words = [*sentences.values(), *(label for _, label in held["sources"]),
             *(label for _, label in held["parts"])]
    for text in words:
        assert wording.banned_phrases_in(text, is_effects=True,
                                         inside_conditional=False) == [], text


def test_a_duplicate_or_a_request_past_the_most_is_kept_with_a_warning() -> None:
    assert "kept_once" in graph_panel_data()["sentences"]
    twice = edited_run_file()
    twice["graphs"] = [graph_request("box", "order_value", "site"),
                       graph_request("box", "order_value", "site",
                                     parts=("validation", "training"))]
    assert run_file.problems_in_run_file(twice) == []
    assert run_file.warnings_in_run_file(twice) == [
        rules.sentence_of("run_file", "graph_twice", first=1, second=2)]
    many = edited_run_file()
    count = run_file.MOST_GRAPHS + 1
    many["graphs"] = [graph_request("histogram", f"measure_{number}")
                      for number in range(1, count + 1)]
    assert run_file.problems_in_run_file(many) == []
    assert run_file.warnings_in_run_file(many) == [
        rules.sentence_of("run_file", "past_most_graphs", count=count,
                          most=run_file.MOST_GRAPHS)]


def packet_table(packet_folder: Path, artifact_id: str, data: pd.DataFrame) -> None:
    """Write the table `data` into the Data packet at `packet_folder` as `artifact_id`."""
    artifacts.write_artifact(ArtifactData(id=artifact_id, kind="table", title="A run table",
                                          caption="Made for the test.", n=len(data), data=data),
                             packet_folder)


def test_a_take_away_offers_only_the_run_tables_the_graph_menu_draws_from_that_it_holds(
        tmp_path: Path) -> None:
    """A take-away written before `go()` offers columns only; once the Data packet holds
    tables, it offers by title those a Graph menu kind draws from, and carries none of their
    rows. Not the Confirmation part's calibration table, nor a table no kind draws."""
    assert "run_tables" in page_script()
    folder = tmp_path / "study" / "run-explore-look-1"
    folder.mkdir(parents=True)
    run_file.write_run_file(run_file.starting_run_file("explore"), folder / "run.json")
    write_take_away(folder)
    assert take_away_of(folder)[1]["run_tables"] == []
    packet = folder / PACKET_FOLDER
    calibration = pd.DataFrame({"predicted": [0.1, 0.9], "observed": [0.123457, 0.876543],
                                "n": [40, 60]})
    for artifact_id in ("table:calibration-late-logit",
                        "table:confirmation-calibration-late-logit",
                        "table:node-effects-delivery_days", "table:model-scores"):
        packet_table(packet, artifact_id, calibration)
    write_take_away(folder)
    text, inputs = take_away_of(folder)
    offered = inputs["run_tables"]
    assert sorted(table["id"] for table in offered) == ["table:calibration-late-logit",
                                                       "table:node-effects-delivery_days"]
    for table in offered:
        assert graph_menu.kinds_drawn_from(table["id"])
        assert isinstance(table["title"], str) and table["title"]
        assert table["title"] != table["id"]
    assert "0.123457" not in text


# --- The 0.4 keys (0.4 build ticket 03) ------------------------------------------------------
# Every 0.4 shape is checked twice, by `run_file` and by the page's script, and the two must
# name the same problems and warnings and hash the Run file alike. What the script printed in
# Node 22 for each Run file below is held here, as the earlier keys' results are above:
# `checked_in_python`'s shape, one entry per Run file.
NODE_0_4_SHAPES: list[dict[str, object]] = [
    {
        "problems": [],
        "warnings": [
            "suite.add: \"capability:width:10.5:9.5\" has its lower limit above its upper "
            "limit. The run uses them as written.",
            "objective.targets item 3.smallest_difference: 0 is 0 or less, so any difference "
            "at all counts as one that matters. The run uses it as written.",
            "columns.locations: \"store\" names more than one location; the run reads the "
            "first.",
            "columns.keep_levels.site: names 9 levels, more than the 7 a comparison keeps; "
            "the run keeps the first 7 and folds the rest into \"Other\".",
            "columns.features.terms: 400 is outside 10 to 200, the range it is made for. The "
            "run uses it as written.",
            "columns.features.location_clusters.store: 30 is outside 2 to 20, the range it "
            "is made for. The run uses it as written.",
            "columns.features.location_clusters: \"depot\" isn't a location named in "
            "columns.locations, so the run makes no clusters for it.",
        ],
        "hash": "e5811b00b71d82196d834b25cee4a6784f62b5e48069bc5e37b48dc580bb815e",
    },
    {
        "problems": [],
        "warnings": [
            "experiment.planned_shares: the planned shares don't add to 1. The run checks "
            "each group's share against them as written.",
        ],
        "hash": "2b36199991c4af423c046ee9a860fa2d63319621a7a0355ff975b509ed4d5f86",
    },
    {
        "problems": [],
        "warnings": [
            "forecast.horizon: 60 is outside 4 to 52, the range it is made for. The run uses "
            "it as written.",
        ],
        "hash": "ef7fb2a3c4bf39e991544d53fe143d180785ca3b1483f332c87d3e4c9920fb02",
    },
    {
        "problems": [],
        "warnings": [],
        "hash": "c6183edaef9b48ce2985a9852bba8089c78a63a153bcd94b2a7f021de5c18b8d",
    },
    {
        "problems": [],
        "warnings": [],
        "hash": "f87d1f96bae8587b0f85e80eca925fce79f2771ea0e8b65993c2ea3943101cad",
    },
    {
        "problems": [],
        "warnings": [],
        "hash": "052640cded9048fa0d3a8bc9e29752778b7baa1154ad9f24cb9a837d4df8cc71",
    },
]
NODE_0_4_PROBLEMS: list[dict[str, object]] = [
    {
        "problems": [
            "objective.targets item 1.target: a time-to-event Target is an object of two "
            "columns, each a column name in quotes: either {\"start\": ..., \"end\": ...}, "
            "the dates it starts and ends, with an optional \"censor_date\" when follow-up "
            "stops, or {\"duration\": ..., \"event\": ...}, how long until the event and "
            "whether it happened. Found {\"start\": \"signup_date\"}.",
            "objective.targets item 2.target.censor_date: needs the day follow-up stops, "
            "such as \"2026-06-30\", not \"June\".",
            "objective.targets item 3.better: \"up\" isn't one of \"higher\" or \"lower\".",
            "objective.targets item 3.smallest_difference: needs a number, such as 0.9. "
            "Found \"0.5 days\".",
            "objective.targets item 3.spread_by: needs a column name in quotes, not 7.",
            "columns.features.tfidf: needs a list, even of one, such as [\"comment\"], not "
            "\"comment\".",
            "columns.features.terms: needs a whole number, 1 or more, not 50.5.",
            "columns.features.radius_km: needs a number, such as 0.9. Found \"5 km\".",
            "columns.features.location_clusters: needs an object of locations from "
            "columns.locations, each with its number of clusters, such as {\"store\": 8}, "
            "not 8.",
            "columns.locations item 1: missing \"lon\".",
            "columns.keep_levels.site: needs an object of columns, each with the list of its "
            "levels to keep, such as {\"site\": [\"north\", \"south\"]}, not \"north\".",
            "suite.add: \"capability:width::\" needs to be a model (\"baseline\", \"ols\", "
            "\"logit\", \"multinomial_logit\", \"ordered_logit\", \"poisson\", "
            "\"gradient_boosting\", \"shallow_tree\", \"quantile_median\", \"quantile_p90\", "
            "\"cox\", \"gamma_regression\", \"log_ols\", \"negative_binomial_regression\", "
            "\"robust_regression\", \"elastic_net\", \"random_forest\", \"naive_bayes\", "
            "\"lda\", \"qda\", \"knn\", \"linear_svm\", \"linear_svr\", "
            "\"approximate_kernel_svm\", \"kernel_svm\", \"uncapped_random_forest\", "
            "\"hierarchical_clustering\", \"deep_learning\", \"bayesian_network\", "
            "\"energy_based_models\", \"hidden_markov_models\" or \"markov_random_fields\"), "
            "a run rule (\"western_electric_1\", \"western_electric_2\", "
            "\"western_electric_3\" or \"western_electric_4\"), a technique (\"smote\", "
            "\"smote_nc\", \"random_oversampling\", \"mahalanobis\" or "
            "\"without_unusual_rows\"), or a request of the form \"without_years:<years>\", "
            "\"learning_curve:<model>\", \"control_chart:<column>\", "
            "\"one_proportion:<Target>:<share>\", \"one_variance:<Target>:<standard "
            "deviation>\", \"two_way_anova:<first>:<second>[:interaction]\" or "
            "\"capability:<column>:<LSL>:<USL>[:<target>]\".",
            "suite.add: \"capability:width:low:10.5\" needs to be a model (\"baseline\", "
            "\"ols\", \"logit\", \"multinomial_logit\", \"ordered_logit\", \"poisson\", "
            "\"gradient_boosting\", \"shallow_tree\", \"quantile_median\", \"quantile_p90\", "
            "\"cox\", \"gamma_regression\", \"log_ols\", \"negative_binomial_regression\", "
            "\"robust_regression\", \"elastic_net\", \"random_forest\", \"naive_bayes\", "
            "\"lda\", \"qda\", \"knn\", \"linear_svm\", \"linear_svr\", "
            "\"approximate_kernel_svm\", \"kernel_svm\", \"uncapped_random_forest\", "
            "\"hierarchical_clustering\", \"deep_learning\", \"bayesian_network\", "
            "\"energy_based_models\", \"hidden_markov_models\" or \"markov_random_fields\"), "
            "a run rule (\"western_electric_1\", \"western_electric_2\", "
            "\"western_electric_3\" or \"western_electric_4\"), a technique (\"smote\", "
            "\"smote_nc\", \"random_oversampling\", \"mahalanobis\" or "
            "\"without_unusual_rows\"), or a request of the form \"without_years:<years>\", "
            "\"learning_curve:<model>\", \"control_chart:<column>\", "
            "\"one_proportion:<Target>:<share>\", \"one_variance:<Target>:<standard "
            "deviation>\", \"two_way_anova:<first>:<second>[:interaction]\" or "
            "\"capability:<column>:<LSL>:<USL>[:<target>]\".",
            "experiment: only \"experiment\" runs read it, so leave it {\"factors\": [], "
            "\"planned_shares\": null, \"balance_columns\": [], \"randomized_by\": null, "
            "\"compliance\": null, \"three_way\": [], \"notes\": \"\"} in this explore run's "
            "Run file.",
        ],
        "warnings": [],
        "hash": None,
    },
    {
        "problems": [
            "experiment.factors: needs a list, even of one, such as [\"staff\", \"site\"], "
            "not \"staff\".",
            "experiment.balance_columns: 7 isn't a name; each item is a name in quotes.",
            "experiment.planned_shares: needs null, or an object of each group with the "
            "share of Units planned for it, each a number, such as {\"north\": 0.5, "
            "\"south\": 0.5}, not {\"north\": \"half\"}.",
            "experiment.randomized_by: needs a column name in quotes, or null, not 7.",
            "experiment.compliance: needs a column name in quotes, or null, not "
            "[\"treated\"].",
            "experiment.three_way: needs a list of three-way interactions, each a list of "
            "three column names, such as [[\"staff\", \"site\", \"orders\"]], not "
            "[\"staff\", \"site\"].",
        ],
        "warnings": [],
        "hash": None,
    },
    {
        "problems": [
            "forecast.date: needs a column name in quotes, or null, not 7.",
            "forecast.group: needs a column name in quotes, or null, not [\"site\"].",
            "forecast.measures item 1.how: \"total\" isn't one of \"sum\", \"mean\" or "
            "\"count\".",
            "forecast.measures item 2: missing \"measure\".",
            "forecast.horizon: needs a whole number, 1 or more, not 13.5.",
        ],
        "warnings": [],
        "hash": None,
    },
]


def checked_in_python(run_files: list[dict[str, object]]) -> list[dict[str, object]]:
    """Each of `run_files` as `run_file` checks it: its problems, its warnings where it has no
    problem, and its hash where it has none."""
    checked = []
    for written in run_files:
        problems = run_file.problems_in_run_file(written)
        checked.append({
            "problems": problems,
            "warnings": [] if problems else run_file.warnings_in_run_file(written),
            "hash": None if problems else run_file.hash_of(written)})
    return checked


def run_of(workflow: str) -> dict[str, object]:
    """`edited_run_file` as a run of `workflow`."""
    written = edited_run_file()
    written["workflow"] = workflow
    return written


def every_0_4_shape() -> list[dict[str, object]]:
    """A valid Run file of every 0.4 shape, some giving warnings, keys given out of order."""
    explore = run_of("explore")
    explore["objective"]["targets"] = [
        {"notes": "", "spread_by": "site", "smallest_difference": 250, "better": "higher",
         "units": "dollars", "predictors": ["site", "staff"], "target": "revenue"},
        {"target": {"censor_date": "2026-06-30", "end": "churn_date", "start": "signup_date"},
         "predictors": ["site"], "better": "lower", "notes": ""},
        {"target": {"event": "churned", "duration": "days_open"}, "predictors": ["site"],
         "smallest_difference": 0, "notes": ""}]
    explore["columns"]["locations"] = [
        {"lon": "store_lon", "lat": "store_lat", "name": "store"},
        {"name": "store", "lat": "home_lat", "lon": "home_lon"}]
    explore["columns"]["keep_levels"] = {"site": [f"site {number}" for number in range(9)]}
    explore["columns"]["features"] = {"terms": 400, "word_pairs": ["comment"],
                                      "tfidf": ["comment"], "radius_km": 5,
                                      "location_clusters": {"store": 30, "depot": 4}}
    explore["suite"]["add"] = ["capability:width:9.5:10.5:10", "capability:delivery_days::5",
                               "capability:yield:0.9:", "capability:width:10.5:9.5"]
    experiment = run_of("experiment")
    experiment["experiment"] = {
        "notes": "", "three_way": [["staff", "site", "orders"]], "compliance": "treated",
        "randomized_by": "site", "balance_columns": ["orders"],
        "planned_shares": {"north": 0.5, "south": 0.4}, "factors": ["staff", "site"]}
    forecast = run_of("forecast")
    forecast["forecast"] = {"horizon": 60, "group": "site",
                            "measures": [{"how": "sum", "measure": "revenue"},
                                         {"measure": "orders", "how": "count"}],
                            "date": "order_date", "notes": ""}
    earlier = run_of("explore")
    del earlier["experiment"], earlier["forecast"]
    del earlier["columns"]["locations"], earlier["columns"]["keep_levels"]
    return [explore, experiment, forecast, earlier, run_file.starting_run_file("experiment"),
            run_file.starting_run_file("forecast")]


def every_0_4_shape_broken() -> list[dict[str, object]]:
    """Run files breaking each 0.4 key in a way both checks must name alike."""
    explore = run_of("explore")
    explore["objective"]["targets"] = [
        {"target": {"start": "signup_date"}, "predictors": ["site"], "notes": ""},
        {"target": {"start": "signup_date", "end": "churn_date", "censor_date": "June"},
         "predictors": ["site"], "notes": ""},
        {"target": "revenue", "predictors": ["site"], "better": "up",
         "smallest_difference": "0.5 days", "spread_by": 7, "notes": ""}]
    explore["columns"]["locations"] = [{"name": "store", "lat": "store_lat"}]
    explore["columns"]["keep_levels"] = {"site": "north"}
    explore["columns"]["features"] = {"terms": 50.5, "tfidf": "comment", "radius_km": "5 km",
                                      "location_clusters": 8}
    explore["suite"]["add"] = ["capability:width::", "capability:width:low:10.5"]
    explore["experiment"] = {**explore["experiment"], "factors": ["staff"]}
    experiment = run_of("experiment")
    experiment["experiment"] = {
        "factors": "staff", "planned_shares": {"north": "half"}, "balance_columns": [7],
        "randomized_by": 7, "compliance": ["treated"], "three_way": ["staff", "site"],
        "notes": ""}
    forecast = run_of("forecast")
    forecast["forecast"] = {"date": 7, "measures": [{"measure": "revenue", "how": "total"},
                                                    {"how": "sum"}],
                            "group": ["site"], "horizon": 13.5, "notes": ""}
    return [explore, experiment, forecast]


def test_the_page_checks_and_hashes_every_0_4_shape_as_the_toolbox_does() -> None:
    shapes = every_0_4_shape()
    python = checked_in_python(shapes)
    assert all(checked["problems"] == [] for checked in python), python
    assert all(checked["warnings"] for checked in python[:3]), python
    assert python[3]["hash"] == run_file.hash_of(run_of("explore"))
    assert python == NODE_0_4_SHAPES


def test_the_page_names_every_problem_of_the_0_4_keys_as_the_toolbox_does() -> None:
    broken = every_0_4_shape_broken()
    python = checked_in_python(broken)
    named = [" ".join(checked["problems"]) for checked in python]
    for word in ('"start"', "censor_date", "better", "smallest_difference", "spread_by",
                 "columns.locations", "columns.keep_levels", "terms", "tfidf", "radius_km",
                 "location_clusters", "capability:width::", "capability:width:low:10.5",
                 "experiment:"):
        assert word in named[0], word
    for word in ("factors", "planned_shares", "balance_columns", "randomized_by", "compliance",
                 "three_way"):
        assert f"experiment.{word}" in named[1], word
    for word in ("date", "measures item 1.how", "measures item 2", "group", "horizon"):
        assert f"forecast.{word}" in named[2], word
    assert python == NODE_0_4_PROBLEMS


def test_a_target_row_has_a_field_for_each_new_key() -> None:
    targets = fields_by_key(panels_by_section()["objective"])["targets"]
    keys = [field["key"] for field in targets["fields"]]
    assert keys == ["target", "predictors", "units", "better", "smallest_difference",
                    "spread_by", "notes"]
    assert run_file.ALLOWED_VALUES["better"] == ["higher", "lower"]
    assert targets["new"] == {"target": "", "predictors": [], "notes": ""}


def test_the_columns_panel_has_fields_for_locations_and_the_levels_to_keep() -> None:
    columns = fields_by_key(panels_by_section()["columns"])
    assert {"locations", "keep_levels"} <= set(columns)
    assert list(columns)[-1] == "notes"


@pytest.mark.parametrize(("section", "keys"), [
    ("experiment", ["factors", "planned_shares", "balance_columns", "randomized_by",
                    "compliance", "three_way", "notes"]),
    ("forecast", ["date", "measures", "group", "horizon", "notes"]),
])
def test_each_new_workflow_s_section_has_its_panel_shown_only_in_its_runs(
        section: str, keys: list[str]) -> None:
    assert list(fields_by_key(panels_by_section()[section])) == keys
    shown = page_data()["sections_of_workflows"]
    assert [workflow for workflow, sections in shown.items() if section in sections] == [
        section]


def panel_of(section: str) -> dict[str, object]:
    """The panel that edits `section`, with its heading and the sentence under it."""
    (panel,) = [panel for panel in page_data()["panels"] if panel["section"] == section]
    return panel


def test_the_experiment_panel_says_factor_as_the_glossary_does() -> None:
    # A Factor is the glossary's word for a column the experiment set at random.
    panel = panel_of("experiment")
    assert "Factors" in panel["intro"]
    factors = fields_by_key(panel["field"])["factors"]
    assert "at random" in factors["help"]
    three_way = fields_by_key(panel["field"])["three_way"]
    assert "Factors" in three_way["help"]


def test_the_forecast_panel_says_what_a_grouping_column_makes() -> None:
    # One series for each of the Grouping column's top levels, and the rest as "Other".
    group = fields_by_key(panel_of("forecast")["field"])["group"]
    assert "Grouping column" in group["help"]
    assert str(forecasting.TOP_LEVELS) in group["help"]
    assert '"Other"' in group["help"]


@pytest.mark.parametrize("workflow", ["experiment", "forecast"])
def test_each_new_workflow_s_run_shows_the_panels_its_steps_read(workflow: str) -> None:
    shown = page_data()["sections_of_workflows"][workflow]
    assert shown == ["objective", "inputs", workflow, "compare_with", "report", "decisions"]


@pytest.mark.parametrize("key", ["only", "search", "rounds", "budget"])
def test_the_dashboard_says_where_explore_goes_on_from_after_a_run_plan_key(key: str) -> None:
    # 0.5 build ticket 78: the sentence is the one `workflows.py` gives the overview.
    text = workflows.rerun_text("explore", f"suite.{key}")
    embedded = json.dumps(text, ensure_ascii=False)[1:-1]
    assert embedded in BUILT


@pytest.mark.parametrize("key", ["pin", "settings", "leaderboard"])
def test_a_key_only_the_models_step_reads_says_where_explore_goes_on_from(key: str) -> None:
    # 78's beginner reader (0.5 build ticket 66).
    (option,) = [option for option in dashboard.SUITE_FIELD["fields"] if option["key"] == key]
    assert workflows.rerun_text("explore", f"suite.{key}") in option["help"]


def test_the_pin_s_example_names_a_class_balance_a_run_can_fit() -> None:
    """No run fits "balanced" yet, so the example must not send a person to it."""
    (option,) = [option for option in dashboard.SUITE_FIELD["fields"] if option["key"] == "pin"]
    (example,) = re.findall(r"Example: (\{.*?\}\})", option["help"])
    balances = {choices["weights"] for choices in json.loads(example).values()
                if "weights" in choices}
    assert balances and balances <= {"none", *augmentation.OVERSAMPLING}


def test_the_rounds_help_claims_no_predictor_is_needed_by_no_model() -> None:
    # 53's beginner reader: "needs" claims more than an interval that isn't above 0.
    (option,) = [option for option in dashboard.SUITE_FIELD["fields"]
                 if option["key"] == "rounds"]
    assert "no model needs" not in option["help"]
    assert "shown to need" in option["help"]


# --- A model's preparation, pinned (0.6 build ticket 42) --------------------------------------

# What the page's `pinChoiceProblems` printed in Node 22 for a pin of each of these to a
# preparation it can't take: a forest, which has none to choose, and OLS, which has.
NODE_PREPARATION_PINS = {
    ("random_forest", "straightened"):
        'suite.pin.random_forest.preparation: random_forest has no preparation to choose, so '
        'leave it out, or give "as_is". Found "straightened". The models that have one are '
        '"ols", "logit", "quantile_median", "elastic_net", "linear_svm", "linear_svr" and '
        '"knn". A tree has none: a single or boosted tree splits a column at the same rows '
        'whether or not it is straightened, and a forest at almost the same. The other models '
        'haven\'t been measured with it.',
    ("ols", "normalized"):
        'suite.pin.ols.preparation: choose one of "as_is" or "straightened". Found '
        '"normalized".',
}


def test_the_page_refuses_a_preparation_as_the_toolbox_does() -> None:
    for (model, option), problem in NODE_PREPARATION_PINS.items():
        pinned = edited_run_file()
        pinned["suite"]["pin"] = {model: {"preparation": option}}
        assert run_file.problems_in_run_file(pinned) == [problem]


# --- Links between datasets (0.6 build ticket 16) ---------------------------------------------

def with_links() -> dict[str, object]:
    """`edited_run_file` naming a cutoff and two linked datasets, their keys out of order."""
    linked = edited_run_file()
    linked["links"] = {"notes": "", "cutoff_column": "promised", "datasets": [
        {"notes": "", "fixed": False, "known_at": "posted", "keys": ["site", "day"],
         "dataset": "clean-staffing-2"},
        {"fixed": True, "known_at": None, "keys": None, "dataset": "clean-products-1",
         "notes": ""}]}
    return linked


def with_links_broken() -> list[dict[str, object]]:
    """Run files breaking `links` in each way both checks must name alike."""
    whole = edited_run_file()
    whole["links"] = []
    listed = edited_run_file()
    listed["links"] = {"cutoff_column": 7, "datasets": "clean-staffing-2", "notes": ""}
    items = edited_run_file()
    link = {"dataset": "clean-staffing-2", "keys": ["site"], "known_at": None, "fixed": False,
            "notes": ""}
    items["links"] = {"cutoff_column": None, "notes": "", "datasets": [
        link, {**link, "keys": [], "known_at": 7, "fixed": "yes"},
        {**link, "dataset": "clean-staffing-latest", "keys": "site"},
        {**link, "dataset": 7, "keys": ["day", "day", " "]}, {**link, "how": "nearest"},
        "clean-staffing-2"]}
    prepare = run_file.starting_run_file("prepare")
    prepare["links"]["datasets"] = [link]
    return [whole, listed, items, prepare]


# What the page's script printed in Node 22 for `with_links`, then each of `with_links_broken`.
NODE_LINKS: list[dict[str, object]] = [
    {
        "problems": [],
        "warnings": [],
        "hash": "2a868b7da49f328af5586a5468f13c01106e7c538de9145089ff5a6597d37c51",
    },
    {
        "problems": [
            'links: needs an object holding "cutoff_column", "datasets" and "notes", not '
            '[].',
        ],
        "warnings": [],
        "hash": None,
    },
    {
        "problems": [
            'links.cutoff_column: needs a column name in quotes, or null, not 7.',
            'links.datasets: needs a list, even of one, such as [{"dataset": '
            '"clean-staffing-2", "keys": ["site"], "known_at": null, "fixed": false, '
            '"notes": ""}], not "clean-staffing-2".',
        ],
        "warnings": [],
        "hash": None,
    },
    {
        "problems": [
            'links.datasets item 2.keys: names no key column; name at least one, or use '
            'null for the Unit key.',
            'links.datasets item 2.known_at: needs a column name in quotes, or null, not '
            '7.',
            'links.datasets item 2.fixed: needs true or false, not "yes".',
            'links.datasets item 3.dataset: needs a Clean dataset by its exact version, '
            'such as "clean-orders-3", never "latest". Found "clean-staffing-latest".',
            'links.datasets item 3.keys: needs a list, even of one, such as ["site", '
            '"day"], not "site".',
            'links.datasets item 4.dataset: needs a Clean dataset by its exact version, '
            'such as "clean-orders-3", never "latest". Found 7.',
            'links.datasets item 4.keys: " " isn\'t a name; each item is a name in quotes.',
            'links.datasets item 4.keys: "day" is listed more than once.',
            'links.datasets item 5: "how" isn\'t part of it; it holds only "dataset", '
            '"keys", "known_at", "fixed" and "notes".',
            'links.datasets item 6: needs an object holding "dataset", "keys", '
            '"known_at", "fixed" and "notes", not "clean-staffing-2".',
            'links.datasets: "clean-staffing-2" is listed more than once.',
        ],
        "warnings": [],
        "hash": None,
    },
    {
        "problems": [
            'links: only "explore" and "effects" runs read it, so leave it '
            '{"cutoff_column": null, "datasets": [], "notes": ""} in this prepare run\'s '
            'Run file.',
        ],
        "warnings": [],
        "hash": None,
    },
]


def test_the_page_checks_and_hashes_links_as_the_toolbox_does() -> None:
    assert checked_in_python([with_links(), *with_links_broken()]) == NODE_LINKS
