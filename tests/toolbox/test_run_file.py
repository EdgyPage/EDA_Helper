"""The Run file, `eda_helper/run_file.py`: its sections, the check, its text and hash, the edit
the Dashboard saves, and stale Decisions.

Every Run file here is made by the test, from a new run's starting Run file.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

from eda_helper import run_file
from eda_helper.records import Proposal
from eda_helper.refusals import Refused

WORKFLOWS = ["prepare", "explore", "effects", "periods"]


def a_run_file() -> dict[str, object]:
    """An explore Run file with something in every input, as a person would fill it in."""
    written = run_file.starting_run_file("explore")
    written["objective"] = {
        "question": "What relates to revenue at each site?",
        "targets": [{"target": "revenue", "predictors": ["site", "staff", "orders"],
                     "notes": ""}],
        "hypotheses": [{"target": "revenue", "predictors": ["staff"],
                        "claim": "Sites with more staff have higher revenue.", "notes": ""}],
        "notes": "Asked by the operations team.",
    }
    written["inputs"]["clean_datasets"] = ["clean-orders-3"]
    written["columns"]["grouping_columns"] = ["site"]
    written["columns"]["kinds"] = [{"column": "site", "kind": "category"}]
    written["split"]["date_column"] = "order_date"
    written["combinations"] = [{"name": "revenue_per_order", "operation": "ratio",
                                "columns": ["revenue", "orders"], "notes": ""}]
    written["proposals"] = [{"id": "type:order_date", "step": "type_proposals",
                             "columns": ["order_date"],
                             "change": {"type": "date", "format": "%Y-%m-%d"},
                             "evidence": "Every value parses as a date.",
                             "artifact_ids": ["table:types"], "refuse": [], "warn": []}]
    written["decisions"] = {"type:order_date": {
        "answer": "accept", "reason": "", "date": "2026-12-03", "new_value": None,
        "made_in_bulk": False, "stale": False}}
    return written


# --- The sections -------------------------------------------------------------------------

# Every section the v1 Answers name for a Run file, and every input in it, by Answer: v1-19
# Q57-Q59, v1-14 Q93 and Q96, v1-23 Q45 and Q46, v1-16 Q106, v1-17 Q85 and Q87, v1-20 Q63,
# v1-21 Q70, Q71 and Q108, v1-31 Q126 and Q127, gap G2.
SECTIONS = ["workflow", "objective", "inputs", "columns", "split", "suite", "combinations",
            "effects", "periods", "cleaning_scripts", "proposals", "decisions"]
# Each section's keys, where it is an object; `notes` wherever a comment would go.
SECTION_KEYS = {
    "objective": ["question", "targets", "hypotheses", "notes"],
    "inputs": ["clean_datasets", "raw_data_sources", "batch_folders", "derived_sets",
               "causal_graphs", "notes"],
    "columns": ["grouping_columns", "period_columns", "kinds", "notes"],
    "split": ["method", "shares", "date_column", "cycle", "min_cycles_forward", "block",
              "buffer_days", "held_out_run", "unit_key", "hold_out_units", "strata",
              "cluster_strata", "min_stratum_blocks", "floors", "seed", "rebalance",
              "partition_column", "partition_map", "notes"],
    "suite": ["add", "notes"],
    "effects": ["outcome_time_column", "follow_up_days", "keyless_lag_days",
                "search_time_limit_minutes", "notes"],
    "periods": ["grain", "notes"],
}
# Every input a Run file takes, each a list even of one (v1-16 Q106).
INPUTS = [("objective", "targets"), ("objective", "hypotheses"),
          ("inputs", "clean_datasets"), ("inputs", "raw_data_sources"),
          ("inputs", "batch_folders"), ("inputs", "derived_sets"), ("inputs", "causal_graphs"),
          ("columns", "grouping_columns"), ("columns", "period_columns"),
          ("columns", "kinds"), ("suite", "add")]
LIST_SECTIONS = ["combinations", "cleaning_scripts", "proposals"]


@pytest.mark.parametrize("workflow", WORKFLOWS)
def test_a_starting_run_file_holds_every_section_in_order_and_is_valid(workflow: str) -> None:
    starting = run_file.starting_run_file(workflow)
    assert list(starting) == SECTIONS
    assert starting["workflow"] == workflow
    assert run_file.problems_in_run_file(starting) == []


def test_every_section_an_answer_names_has_its_keys_in_order() -> None:
    starting = run_file.starting_run_file("explore")
    for section, keys in SECTION_KEYS.items():
        assert list(starting[section]) == keys, section


def test_every_input_is_a_list_even_of_one() -> None:
    starting = run_file.starting_run_file("explore")
    for section, key in INPUTS:
        assert starting[section][key] == [], (section, key)
    for section in LIST_SECTIONS:
        assert starting[section] == [], section
    assert starting["decisions"] == {}


@pytest.mark.parametrize(("section", "key"), INPUTS)
def test_a_single_name_where_a_list_goes_is_refused(section: str, key: str) -> None:
    written = run_file.starting_run_file("explore")
    written[section][key] = "revenue"
    problems = run_file.problems_in_run_file(written)
    assert len(problems) == 1
    assert problems[0].startswith(f"{section}.{key}: ")
    assert "a list, even of one" in problems[0]


def test_the_split_section_takes_research_26_s_options_and_its_defaults() -> None:
    split = run_file.starting_run_file("explore")["split"]
    assert split["method"] == "auto"
    assert split["shares"] == [0.6, 0.2, 0.2]
    assert split["cycle"] == "year"
    assert split["block"] == "week"
    assert split["hold_out_units"] is False
    assert split["cluster_strata"] is None
    assert split["floors"] == {"rows": 100, "units": 5}
    assert split["rebalance"] == {"max_draws": 20, "floors_met": True, "max_abs_smd": 0.1,
                                  "max_share_gap": 0.01}
    assert "selection" not in split  # twinning waits until after v1


def test_effects_and_periods_start_at_their_decided_defaults() -> None:
    starting = run_file.starting_run_file("effects")
    assert starting["effects"]["keyless_lag_days"] == 0
    assert starting["effects"]["search_time_limit_minutes"] == 10
    assert starting["periods"]["grain"] == "week"


def test_a_starting_run_file_for_no_workflow_is_refused() -> None:
    with pytest.raises(Refused, match="isn't a Workflow"):
        run_file.starting_run_file("explor")


def test_a_filled_in_run_file_is_valid() -> None:
    assert run_file.problems_in_run_file(a_run_file()) == []


# --- A Target's units (0.2 ticket 19 Q16) ---------------------------------------------------

def test_a_target_may_name_its_units_or_leave_them_out() -> None:
    written = a_run_file()
    written["objective"]["targets"].append({"target": "margin", "predictors": ["site"],
                                            "units": "dollars", "notes": ""})
    assert run_file.problems_in_run_file(written) == []


def test_a_target_s_units_are_written_after_its_predictors(tmp_path: Path) -> None:
    written = a_run_file()
    written["objective"]["targets"] = [{"notes": "", "units": "dollars", "target": "revenue",
                                        "predictors": ["site", "staff", "orders"]}]
    path = tmp_path / "run.json"
    run_file.write_run_file(written, path)
    targets = run_file.read_run_file(path)["objective"]["targets"]
    assert [list(target) for target in targets] == [["target", "predictors", "units", "notes"]]
    assert '"predictors": [\n' in path.read_text(encoding="utf-8")


def test_a_target_left_without_units_is_written_without_the_key(tmp_path: Path) -> None:
    path = tmp_path / "run.json"
    run_file.write_run_file(a_run_file(), path)
    assert "units" not in path.read_text(encoding="utf-8").split('"hypotheses"')[0]


@pytest.mark.parametrize("units", ["", "  ", 7, None, ["dollars"]])
def test_units_that_aren_t_words_are_refused(units: object) -> None:
    written = a_run_file()
    written["objective"]["targets"][0]["units"] = units
    assert run_file.problems_in_run_file(written) == [
        "objective.targets item 1.units: needs the Target's units in words, such as "
        f'"dollars" or "minutes", not {json.dumps(units)}; leave units out where it has none.']


# --- The check ----------------------------------------------------------------------------

def broken_run_file() -> dict[str, object]:
    """A Run file with one thing wrong in every section."""
    broken = a_run_file()
    broken["workflow"] = "explor"
    broken["objective"]["targets"][0]["predictors"].insert(0, "revenue")
    broken["inputs"]["clean_datasets"] = ["clean-orders-latest"]
    broken["columns"]["kinds"] = [{"column": "site", "kind": "text"}]
    broken["split"]["method"] = "random"
    broken["suite"]["add"] = ["naive_bayes", "naive_bayes"]
    broken["combinations"][0]["operation"] = "quotient"
    broken["effects"]["keyless_lag_days"] = -1
    broken["periods"]["grain"] = "month"
    broken["cleaning_scripts"] = ["fix_orders.py"]
    broken["proposals"][0]["change"] = "date"
    broken["decisions"]["type:order_date"]["answer"] = "maybe"
    return broken


def test_the_check_names_every_invalid_section() -> None:
    problems = run_file.problems_in_run_file(broken_run_file())
    sections = [re.split("[ .:]", problem)[0] for problem in problems]
    assert sections == SECTIONS


def test_each_reason_is_a_plain_sentence_that_says_what_to_write() -> None:
    problems = run_file.problems_in_run_file(broken_run_file())
    assert problems[0] == ('workflow: "explor" isn\'t one of "prepare", "explore", "effects" '
                           'or "periods".')
    assert ('objective.targets item 1.predictors: "revenue" is offered as a Predictor of '
            "itself; take it out of its own list.") in problems
    assert ('inputs.clean_datasets: "clean-orders-latest" doesn\'t name an exact version; '
            'name it as the Study does, such as "clean-orders-3", never "latest".') in problems
    assert all(problem.endswith(".") for problem in problems)


def test_a_run_file_that_isn_t_an_object_is_refused_in_one_sentence() -> None:
    assert run_file.problems_in_run_file(["revenue"]) == [
        'The Run file needs to be a JSON object of sections, {...}, not ["revenue"].']


def test_a_missing_section_and_one_it_doesn_t_hold_are_each_named() -> None:
    written = a_run_file()
    del written["split"]
    written["splits"] = {}
    problems = run_file.problems_in_run_file(written)
    assert [problem.split(":")[0] for problem in problems] == ["split", "splits"]


def test_a_run_file_holds_column_names_and_roles_never_rows_of_data() -> None:
    # v1-31 Q127: the Dashboard's snippet rows stay in the page.
    written = a_run_file()
    written["columns"]["kinds"][0]["examples"] = ["North", "South"]
    written["columns"]["rows"] = [["North", "12.5"]]
    problems = run_file.problems_in_run_file(written)
    assert problems == [
        'columns: "rows" isn\'t part of it; it holds only "grouping_columns", '
        '"period_columns", "kinds" and "notes".']
    del written["columns"]["rows"]
    assert run_file.problems_in_run_file(written) == [
        'columns.kinds item 1: "examples" isn\'t part of it; it holds only "column" and '
        '"kind".']


@pytest.mark.parametrize(("key", "name"), [("clean_datasets", "clean-orders"),
                                           ("derived_sets", "periods-weekly"),
                                           ("causal_graphs", "causal-graph-latest"),
                                           ("causal_graphs", "causal-graph-0")])
def test_every_study_item_an_input_names_carries_its_exact_version(key: str,
                                                                   name: str) -> None:
    written = a_run_file()
    written["inputs"][key] = [name]
    [problem] = run_file.problems_in_run_file(written)
    assert problem.startswith(f'inputs.{key}: "{name}" doesn\'t name an exact version')


def test_a_declared_hypothesis_is_about_a_target_and_its_offered_predictors() -> None:
    written = a_run_file()
    written["objective"]["hypotheses"][0]["predictors"] = ["weather"]
    assert run_file.problems_in_run_file(written) == [
        'objective.hypotheses item 1.predictors: "weather" isn\'t offered as a Predictor for '
        '"revenue"; offer it in objective.targets, or take it out of the hypothesis.']
    written["objective"]["hypotheses"][0]["target"] = "margin"
    assert run_file.problems_in_run_file(written) == [
        'objective.hypotheses item 1: target "margin" isn\'t one of the Objective\'s Targets; '
        "a declared hypothesis is about one of them."]


def test_a_target_is_listed_once_and_offered_at_least_one_predictor() -> None:
    written = a_run_file()
    written["objective"]["targets"].append({"target": "revenue", "predictors": [],
                                            "notes": ""})
    assert run_file.problems_in_run_file(written) == [
        'objective.targets item 2.predictors: offers no Predictor for "revenue"; name at '
        "least one column to explain it.",
        'objective.targets: "revenue" is listed more than once; list each Target once, with '
        "every Predictor offered for it."]


@pytest.mark.parametrize(("changes", "start"), [
    ({"method": "blocked_season", "date_column": None}, "split.date_column: "),
    ({"method": "stratified_random"}, 'split.method: "stratified_random" draws single rows'),
    ({"method": "column"}, 'split.method: "column" needs partition_column'),
    ({"partition_column": "year"}, 'split.partition_column: is only used by method'),
    ({"hold_out_units": True}, "split.hold_out_units: needs the unit_key"),
    ({"shares": [0.5, 0.2, 0.2]}, "split.shares: needs three shares above 0 that add to 1"),
    ({"selection": "twinning"}, 'split: "selection" isn\'t part of it'),
    ({"cluster_strata": {"k": 1, "predictors": ["staff"]}}, "split.cluster_strata.k: "),
    ({"floors": {"rows": 0, "units": 5}}, "split.floors.rows: needs a whole number, 1 or more"),
    ({"seed": 2**60}, "split.seed: needs a whole number, 0 or more, or null"),
])
def test_the_split_s_options_fit_its_method(changes: dict[str, object], start: str) -> None:
    written = a_run_file()
    written["split"].update(changes)
    [problem] = run_file.problems_in_run_file(written)
    assert problem.startswith(start)


def test_a_split_by_the_user_s_own_column_sends_each_value_to_one_part() -> None:
    written = a_run_file()
    written["split"].update({"method": "column", "partition_column": "year",
                             "partition_map": {"training": ["2024"], "validation": ["2025"],
                                               "confirmation": ["2025"]}})
    assert run_file.problems_in_run_file(written) == [
        'split.partition_map: "2025" is sent to more than one part; send each value to one.']
    written["split"]["partition_map"]["confirmation"] = ["2026"]
    assert run_file.problems_in_run_file(written) == []


@pytest.mark.parametrize(("operation", "columns", "valid"), [
    ("ratio", ["revenue", "orders"], True), ("ratio", ["revenue", "orders", "staff"], False),
    ("difference", ["revenue"], False), ("sum", ["revenue", "orders", "staff"], True),
    ("product", ["revenue"], False)])
def test_a_combination_takes_the_columns_its_operation_needs(operation: str, columns: list[str],
                                                             valid: bool) -> None:
    written = a_run_file()
    written["combinations"][0].update({"operation": operation, "columns": columns})
    assert (run_file.problems_in_run_file(written) == []) == valid


def test_a_run_uses_one_cleaning_script_per_raw_data_source() -> None:
    written = a_run_file()
    written["cleaning_scripts"] = ["orders-1.py", "orders-2.py", "staff-1.py"]
    assert run_file.problems_in_run_file(written) == [
        'cleaning_scripts: more than one script for the Raw data source "orders"; a run uses '
        "one script per source."]


@pytest.mark.parametrize(("changes", "start"), [
    ({"answer": "change"}, 'decisions."type:order_date".new_value: an answer of "change"'),
    ({"new_value": "text"}, 'decisions."type:order_date".new_value: is only for'),
    ({"date": "3 Dec 2026"}, 'decisions."type:order_date".date: needs the day'),
    ({"stale": "no"}, 'decisions."type:order_date".stale: needs true or false'),
])
def test_a_decision_holds_what_records_decision_does(changes: dict[str, object],
                                                     start: str) -> None:
    written = a_run_file()
    written["decisions"]["type:order_date"].update(changes)
    [problem] = run_file.problems_in_run_file(written)
    assert problem.startswith(start)


def test_a_decision_with_its_new_value_is_valid() -> None:
    written = a_run_file()
    written["decisions"]["type:order_date"].update(
        {"answer": "change", "new_value": ["Low", "Medium", "High"], "reason": "Its order."})
    assert run_file.problems_in_run_file(written) == []


@pytest.mark.parametrize("value", [float("nan"), float("inf"), 2**53, (1, 2)])
def test_a_proposal_s_change_holds_only_what_javascript_reads_back_unchanged(
        value: object) -> None:
    written = a_run_file()
    written["proposals"][0]["change"]["format"] = value
    [problem] = run_file.problems_in_run_file(written)
    assert problem.startswith("proposals item 1.change.format: ")


def test_a_proposal_id_is_never_digits_alone() -> None:
    written = a_run_file()
    written["decisions"]["12"] = written["decisions"].pop("type:order_date")
    assert run_file.problems_in_run_file(written) == [
        'decisions: "12" isn\'t a Proposal id, such as "type:order_date".']


# --- Reading, writing and the hash --------------------------------------------------------

def test_a_round_trip_keeps_the_run_file_byte_for_byte(tmp_path: Path) -> None:
    path = tmp_path / "run.json"
    run_file.write_run_file(a_run_file(), path)
    written = path.read_bytes()
    run_file.write_run_file(run_file.read_run_file(path), path)
    assert path.read_bytes() == written
    assert not (tmp_path / "history").exists()  # nothing changed, so nothing was kept


def test_sections_and_keys_are_written_in_their_fixed_order_whatever_order_they_came_in(
        tmp_path: Path) -> None:
    shuffled = dict(reversed(a_run_file().items()))
    shuffled["split"] = dict(reversed(shuffled["split"].items()))
    shuffled["proposals"][0] = dict(reversed(shuffled["proposals"][0].items()))
    path = tmp_path / "run.json"
    run_file.write_run_file(shuffled, path)
    read_back = json.loads(path.read_text(encoding="utf-8"))
    assert list(read_back) == SECTIONS
    assert list(read_back["split"]) == SECTION_KEYS["split"]
    assert list(read_back["proposals"][0]) == ["id", "step", "columns", "change", "evidence",
                                               "artifact_ids", "refuse", "warn"]
    # A Proposal's change is the Toolbox's own JSON, kept in the order it was given.
    assert list(read_back["proposals"][0]["change"]) == ["type", "format"]
    assert run_file.read_run_file(path) == a_run_file()


def test_the_text_is_indented_json_ending_in_a_newline(tmp_path: Path) -> None:
    path = tmp_path / "run.json"
    run_file.write_run_file(run_file.starting_run_file("periods"), path)
    text = path.read_bytes().decode("utf-8")
    assert text.startswith('{\n  "workflow": "periods",\n  "objective": {\n    "question": ""')
    assert '\n  "decisions": {}\n}\n' in text
    assert "\r" not in text


# What JavaScript's JSON.stringify(value, null, 2) writes for each value, as Node 22 printed
# it: the Dashboard's text, and so its hash, is the same as Python's.
JAVASCRIPT_TEXT = [
    (1e-7, "1e-7"), (0.000001, "0.000001"), (0.00001, "0.00001"), (1e21, "1e+21"),
    (1.5e-7, "1.5e-7"), (1.2345678901234568e20, "123456789012345680000"), (0.1, "0.1"),
    (2.0, "2"), (-0.5, "-0.5"), (1e16, "10000000000000000"), (-0.0, "0"),
    (123.456, "123.456"), (1e-4, "0.0001"), (5e-324, "5e-324"),
    (1.7976931348623157e308, "1.7976931348623157e+308"),
    (0.30000000000000004, "0.30000000000000004"), (-1.5e-10, "-1.5e-10"),
    ("é" + chr(0x2028) + "\n" + chr(0x1F) + '"/' + chr(0x7F),
     '"é' + chr(0x2028) + r'\n\u001f\"/' + chr(0x7F) + '"'),
]


@pytest.mark.parametrize(("value", "javascript"), JAVASCRIPT_TEXT)
def test_numbers_and_text_are_written_as_javascript_writes_them(tmp_path: Path, value: object,
                                                                javascript: str) -> None:
    written = a_run_file()
    written["proposals"][0]["change"] = {"value": value}
    path = tmp_path / "run.json"
    run_file.write_run_file(written, path)
    assert f'"change": {{\n        "value": {javascript}\n      }},' in path.read_text(
        encoding="utf-8")


def test_the_hash_is_the_sha_256_of_the_text_as_written(tmp_path: Path) -> None:
    path = tmp_path / "run.json"
    run_file.write_run_file(a_run_file(), path)
    assert run_file.hash_of(a_run_file()) == hashlib.sha256(path.read_bytes()).hexdigest()


def test_the_hash_changes_with_the_content_not_the_order_it_came_in() -> None:
    written = a_run_file()
    shuffled = dict(reversed(written.items()))
    assert run_file.hash_of(shuffled) == run_file.hash_of(written)
    written["objective"]["notes"] = "Asked by finance."
    assert run_file.hash_of(written) != run_file.hash_of(a_run_file())


def test_an_invalid_run_file_is_refused_with_every_reason_before_anything_is_written(
        tmp_path: Path) -> None:
    path = tmp_path / "run.json"
    with pytest.raises(Refused) as refused:
        run_file.write_run_file(broken_run_file(), path)
    message = str(refused.value)
    assert message.startswith("The Run file to write isn't a valid Run file.")
    assert all(problem in message for problem in run_file.problems_in_run_file(
        broken_run_file()))
    assert not path.exists()


def test_reading_a_run_file_that_isn_t_json_is_refused_with_where_it_breaks(
        tmp_path: Path) -> None:
    path = tmp_path / "run.json"
    # A bare word where a value goes, which each Python's json reports at the same place.
    path.write_text('{\n  "workflow": explore\n}\n', encoding="utf-8")
    with pytest.raises(Refused, match="run.json isn't JSON: .* at line 2, column 15"):
        run_file.read_run_file(path)


def test_a_trailing_comma_is_refused_with_a_line_and_column(tmp_path: Path) -> None:
    # The likeliest slip: Python 3.12 reports it at the next line, 3.13 at the comma.
    path = tmp_path / "run.json"
    path.write_text('{\n  "workflow": "explore",\n}\n', encoding="utf-8")
    with pytest.raises(Refused, match=r"run.json isn't JSON: .* at line \d+, column \d+\. "):
        run_file.read_run_file(path)


def test_reading_an_invalid_run_file_is_refused_with_every_reason(tmp_path: Path) -> None:
    path = tmp_path / "run.json"
    path.write_text(json.dumps(broken_run_file()), encoding="utf-8")
    with pytest.raises(Refused, match="run.json isn't a valid Run file.") as refused:
        run_file.read_run_file(path)
    assert str(refused.value).count("\n- ") == len(SECTIONS)


def test_a_run_file_is_never_overwritten_the_old_one_is_kept_in_the_run_s_history(
        tmp_path: Path) -> None:
    path = tmp_path / "run.json"
    run_file.write_run_file(run_file.starting_run_file("explore"), path)
    first = path.read_bytes()
    run_file.write_run_file(a_run_file(), path)
    second = path.read_bytes()
    edited = a_run_file()
    edited["objective"]["notes"] = "Asked by finance."
    run_file.write_run_file(edited, path)
    assert (tmp_path / "history" / "run-1.json").read_bytes() == first
    assert (tmp_path / "history" / "run-2.json").read_bytes() == second
    assert run_file.read_run_file(path) == edited


# --- The edit -----------------------------------------------------------------------------

def an_edit(tmp_path: Path, proposed: dict[str, object], base: dict[str, object]) -> Path:
    """`run.edit.json` as the Dashboard saves it: the proposed Run file, and the hash of the
    Run file it was opened on."""
    path = tmp_path / "run.edit.json"
    path.write_text(json.dumps({"base_hash": run_file.hash_of(base), "run_file": proposed},
                               indent=2), encoding="utf-8")
    return path


def test_reading_an_edit_returns_the_proposed_run_file(tmp_path: Path) -> None:
    run_path = tmp_path / "run.json"
    run_file.write_run_file(a_run_file(), run_path)
    proposed = a_run_file()
    proposed["split"]["seed"] = 7
    assert run_file.read_edit(an_edit(tmp_path, proposed, a_run_file()), run_path) == proposed


def test_an_edit_on_a_run_file_that_changed_since_is_refused(tmp_path: Path) -> None:
    run_path = tmp_path / "run.json"
    run_file.write_run_file(a_run_file(), run_path)
    edit_path = an_edit(tmp_path, a_run_file(), a_run_file())
    changed = a_run_file()
    changed["decisions"]["type:order_date"]["answer"] = "reject"
    run_file.write_run_file(changed, run_path)
    with pytest.raises(Refused, match="run.json has changed since the Dashboard opened it"):
        run_file.read_edit(edit_path, run_path)


def test_an_edit_whose_run_file_isn_t_valid_is_refused_with_every_reason(
        tmp_path: Path) -> None:
    run_path = tmp_path / "run.json"
    run_file.write_run_file(a_run_file(), run_path)
    edit_path = an_edit(tmp_path, broken_run_file(), a_run_file())
    with pytest.raises(Refused, match="The Run file in run.edit.json isn't a valid Run file"
                       ) as refused:
        run_file.read_edit(edit_path, run_path)
    assert str(refused.value).count("\n- ") == len(SECTIONS)


def test_an_edit_that_isn_t_an_edit_is_refused(tmp_path: Path) -> None:
    run_path = tmp_path / "run.json"
    run_file.write_run_file(a_run_file(), run_path)
    edit_path = tmp_path / "run.edit.json"
    edit_path.write_text(json.dumps(a_run_file()), encoding="utf-8")
    with pytest.raises(Refused, match='run.edit.json isn\'t an edit the Dashboard saved: '
                                      'an edit holds exactly "base_hash" and "run_file"'):
        run_file.read_edit(edit_path, run_path)


@pytest.mark.parametrize("section", ["workflow", "proposals"])
def test_an_edit_never_changes_the_workflow_or_the_toolbox_s_proposals(tmp_path: Path,
                                                                        section: str) -> None:
    run_path = tmp_path / "run.json"
    run_file.write_run_file(a_run_file(), run_path)
    proposed = a_run_file()
    proposed["workflow"] = "periods"
    if section == "proposals":
        proposed = a_run_file()
        proposed["proposals"][0]["evidence"] = "Most values parse as a date."
    with pytest.raises(Refused, match=f"run.edit.json changes {section}"):
        run_file.read_edit(an_edit(tmp_path, proposed, a_run_file()), run_path)


def test_the_change_listing_names_each_changed_section_and_what_changed() -> None:
    old = a_run_file()
    new = a_run_file()
    new["objective"]["question"] = "What relates to revenue?"
    new["split"]["seed"] = 7
    new["combinations"] = []
    new["decisions"]["type:order_date"]["answer"] = "reject"
    new["decisions"]["type:order_date"]["reason"] = "Some dates are typed by hand."
    new["decisions"]["drop:notes"] = {"answer": "accept", "reason": "", "date": "2026-12-04",
                                      "new_value": None, "made_in_bulk": False,
                                      "stale": False}
    changes = run_file.changes_between(old, new)
    assert list(changes) == ["objective", "split", "combinations", "decisions"]
    assert changes["objective"] == [
        'question: was "What relates to revenue at each site?", now "What relates to '
        'revenue?"']
    assert changes["split"] == ["seed: was null, now 7"]
    assert changes["combinations"] == [
        'was [{"name": "revenue_per_order", "operation": "ratio", "columns": ["revenue", '
        '"orders"], "notes": ""}], now []']
    assert changes["decisions"][1] == (
        'drop:notes: was nothing, now {"answer": "accept", "reason": "", "date": "2026-12-04", '
        '"new_value": null, "made_in_bulk": false, "stale": false}')
    assert changes["decisions"][0].startswith('type:order_date: was {"answer": "accept"')


def test_no_change_lists_nothing() -> None:
    assert run_file.changes_between(a_run_file(), a_run_file()) == {}


# --- Stale Decisions ----------------------------------------------------------------------

def a_proposal(change: dict[str, object], evidence: str) -> Proposal:
    """The Proposal for `order_date`'s type, made again with `change` and `evidence`."""
    return Proposal(id="type:order_date", step="type_proposals", columns=["order_date"],
                    change=change, evidence=evidence, artifact_ids=["table:types"])


@pytest.mark.parametrize(("change", "stale"), [
    ({"type": "date", "format": "%Y-%m-%d"}, False),
    ({"format": "%Y-%m-%d", "type": "date"}, False),
    ({"type": "date", "format": "%d/%m/%Y"}, True),
    ({"type": "text"}, True)])
def test_a_decision_goes_stale_exactly_when_its_proposal_s_change_differs(
        change: dict[str, object], stale: bool) -> None:
    written = a_run_file()
    run_file.mark_stale_decisions(written, [a_proposal(change, "New evidence, 99.2% parse.")])
    assert written["decisions"]["type:order_date"]["stale"] is stale


def test_a_change_compares_as_json_so_a_tuple_matches_its_list() -> None:
    written = a_run_file()
    written["proposals"][0]["change"] = {"order": ["Low", "High"]}
    run_file.mark_stale_decisions(written, [a_proposal({"order": ("Low", "High")}, "")])
    assert written["decisions"]["type:order_date"]["stale"] is False


def test_a_proposal_with_no_decision_or_never_made_before_marks_nothing() -> None:
    written = a_run_file()
    new = Proposal(id="drop:notes", step="column_proposals", columns=["notes"],
                   change={"drop": True}, evidence="Every value is empty.")
    run_file.mark_stale_decisions(written, [new])
    assert written == a_run_file()
    written["proposals"] = []
    run_file.mark_stale_decisions(written, [a_proposal({"type": "text"}, "")])
    assert written["decisions"]["type:order_date"]["stale"] is False


def test_a_stale_decision_stays_stale_until_it_is_made_again() -> None:
    written = a_run_file()
    written["decisions"]["type:order_date"]["stale"] = True
    run_file.mark_stale_decisions(written, [a_proposal({"type": "date",
                                                        "format": "%Y-%m-%d"}, "")])
    assert written["decisions"]["type:order_date"]["stale"] is True


@pytest.mark.parametrize(("section", "key", "value", "start"), [
    ("objective", "targets", ["revenue"], "objective.targets item 1: needs an object"),
    ("objective", "hypotheses", [{"target": ["revenue"], "predictors": [], "claim": "Up.",
                                  "notes": ""}],
     'objective.hypotheses item 1: target ["revenue"] isn\'t one of'),
    ("columns", "kinds", ["site"], "columns.kinds item 1: needs an object"),
    (None, "combinations", ["revenue_per_order"], "combinations item 1: needs an object"),
    (None, "proposals", ["type:order_date"], "proposals item 1: needs an object"),
])
def test_an_item_that_isn_t_an_object_is_one_more_reason_never_a_crash(
        section: str | None, key: str, value: object, start: str) -> None:
    written = a_run_file()
    written["objective"]["hypotheses"] = []  # each is about a Target, so would fail too
    if section is None:
        written[key] = value
    else:
        written[section][key] = value
    [problem] = run_file.problems_in_run_file(written)
    assert problem.startswith(start)


def test_a_list_of_names_is_said_with_and_a_choice_with_or() -> None:
    written = a_run_file()
    written["suite"] = {"notes": ""}
    written["periods"]["grain"] = "month"
    assert run_file.problems_in_run_file(written) == [
        'suite: missing "add".',
        'periods.grain: "month" isn\'t one of "week" or "day".']
    written["suite"] = {"add": [], "notes": "", "skip": ["ols"], "only": []}
    assert run_file.problems_in_run_file(written)[0] == (
        'suite: "skip" and "only" aren\'t part of it; it holds only "add" and "notes".')
