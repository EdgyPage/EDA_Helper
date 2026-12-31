"""The Run file, `eda_helper/run_file.py`: its sections, the check, its text and hash, the edit
the Dashboard saves, and stale Decisions.

Every Run file here is made by the test, from a new run's starting Run file.
"""

from __future__ import annotations

import ast
import hashlib
import json
import re
from pathlib import Path

import pytest

from eda_helper import run_file, suite_models, workflows
from eda_helper.records import Proposal
from eda_helper.refusals import Refused
from eda_helper.text import number_text
from repo.test_one_way import code_strings_of, toolbox_trees

WORKFLOWS = ["prepare", "explore", "effects", "periods", "describe"]


def a_run_file() -> dict[str, object]:
    """An explore Run file with something in every input, as a person would fill it in."""
    written = run_file.starting_run_file("explore")
    written["objective"] = {
        "question": "What relates to revenue at each site?",
        "targets": [{"target": "revenue", "predictors": ["site", "staff", "orders"],
                     "notes": ""}],
        "hypotheses": [{"target": "revenue", "predictors": ["staff"],
                        "claim": "Sites with more staff have higher revenue.",
                        "direction": "two-sided", "notes": ""}],
        "confidence": 0.95,
        "costs": {},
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
                             "artifact_ids": ["table:types"], "refuse": [], "warn": [],
                             "no_longer_made": False}]
    written["decisions"] = {"type:order_date": {
        "answer": "accept", "reason": "", "date": "2026-12-03", "new_value": None,
        "made_in_bulk": False, "stale": False}}
    return written


# --- The sections -------------------------------------------------------------------------

# Every section the v1 Answers name for a Run file, and every input in it, by Answer: v1-19
# Q57-Q59, v1-14 Q93 and Q96, v1-23 Q45 and Q46, v1-16 Q106, v1-17 Q85 and Q87, v1-20 Q63,
# v1-21 Q70, Q71 and Q108, v1-31 Q126 and Q127, gap G2.
SECTIONS = ["workflow", "objective", "inputs", "links", "columns", "split", "suite",
            "combinations", "effects", "periods", "experiment", "forecast", "cleaning_scripts",
            "quality_rules", "graphs", "compare_with", "analysis", "report", "proposals",
            "decisions"]
# Each section's keys, where it is an object; `notes` wherever a comment would go.
SECTION_KEYS = {
    "objective": ["question", "targets", "hypotheses", "confidence", "notes"],
    "inputs": ["clean_datasets", "raw_data_sources", "batch_folders", "derived_sets",
               "causal_graphs", "notes"],
    "links": ["cutoff_column", "datasets", "notes"],
    "columns": ["grouping_columns", "period_columns", "kinds", "fills", "notes"],
    "split": ["method", "shares", "date_column", "cycle", "min_cycles_forward", "block",
              "buffer_days", "held_out_run", "unit_key", "hold_out_units", "strata",
              "cluster_strata", "min_stratum_blocks", "floors", "seed", "rebalance",
              "partition_column", "partition_map", "notes"],
    "suite": ["add", "only", "settings", "leaderboard", "winner_min_first_share",
              "winner_max_lead_share", "winner_small_bin_share", "winner_min_distinct",
              "notes"],
    "effects": ["outcome_time_column", "follow_up_days", "keyless_lag_days",
                "search_time_limit_minutes", "notes"],
    "periods": ["grain", "notes"],
}
# Every input a Run file takes, each a list even of one (v1-16 Q106).
INPUTS = [("objective", "targets"), ("objective", "hypotheses"),
          ("inputs", "clean_datasets"), ("inputs", "raw_data_sources"),
          ("inputs", "batch_folders"), ("inputs", "derived_sets"), ("inputs", "causal_graphs"),
          ("links", "datasets"),
          ("columns", "grouping_columns"), ("columns", "period_columns"),
          ("columns", "kinds"), ("suite", "add")]
LIST_SECTIONS = ["combinations", "cleaning_scripts", "quality_rules", "graphs", "proposals"]


@pytest.mark.parametrize("workflow", WORKFLOWS)
def test_a_starting_run_file_holds_every_section_in_order_and_is_valid(workflow: str) -> None:
    starting = run_file.starting_run_file(workflow)
    assert list(starting) == SECTIONS
    assert starting["workflow"] == workflow
    assert run_file.problems_in_run_file(starting) == []


def test_every_section_an_answer_names_has_its_keys_in_order() -> None:
    starting = run_file.starting_run_file("explore")
    for section, keys in SECTION_KEYS.items():
        assert [key for key in starting[section] if key in keys] == keys, section
        assert set(starting[section]) == set(keys) | ADDED_DEFAULTS.get(section, {}).keys()
        assert list(starting[section])[-1] == "notes", section


ADDED_DEFAULTS = {
    "objective": {"costs": {}},
    "columns": {"features": {}, "locations": [], "keep_levels": {}, "known_times": []},
    "suite": {"search": "default", "rounds": "one", "pin": {}, "budget": None,
              "fit_weights": None, "interactions": 10, "interaction_models": 3,
              "coverage": 0.9, "routing": "auto"},
    "effects": {"what_if": []},
}


@pytest.mark.parametrize("workflow", WORKFLOWS)
def test_a_run_file_without_the_new_keys_reads_with_their_defaults(
        workflow: str, tmp_path: Path) -> None:
    starting = run_file.starting_run_file(workflow)
    earlier = json.loads(json.dumps(starting))
    for section, defaults in ADDED_DEFAULTS.items():
        for key in defaults:
            earlier[section].pop(key, None)
    assert run_file.problems_in_run_file(earlier) == []
    path = tmp_path / "run.json"
    path.write_text(json.dumps(earlier), encoding="utf-8")
    read = run_file.read_run_file(path)
    for section, defaults in ADDED_DEFAULTS.items():
        assert {key: read[section].get(key) for key in defaults} == defaults
        assert list(read[section]) == list(starting[section])
    assert run_file.hash_of(earlier) == run_file.hash_of(starting)


def test_explore_accepts_named_techniques_feature_requests_and_costs() -> None:
    written = a_run_file()
    written["objective"]["targets"][0]["target"] = "late"
    written["objective"]["hypotheses"] = []
    written["objective"]["costs"] = {
        "late": {"yes": {"yes": -5, "no": "revenue"}, "no": {"yes": 50, "no": 0}},
        "units": "$",
    }
    written["columns"]["features"] = {
        "date_pairs": [["ordered", "shipped"]], "holidays": "holidays.csv", "lags": ["revenue"],
    }
    written["suite"].update({
        "search": "off", "rounds": "off",
        "pin": {"logit": {"weights": "balanced", "predictors": "pruned",
                          "reduction": "none"}},
        "budget": "90 minutes", "fit_weights": "stratum", "interactions": 0, "coverage": 0.99,
        "add": ["random_oversampling", "smote", "smote_nc", "mahalanobis",
                "without_unusual_rows", "without_years:2019,2020", "learning_curve:logit"],
    })
    written["graphs"] = [{"kind": "model_curve", "y": "late", "x": "staff", "group": None,
                          "parts": ["validation"], "table": None, "model": "logit"}]
    assert run_file.problems_in_run_file(written) == []


@pytest.mark.parametrize("routing", ["auto", "off", "site"])
def test_routing_is_automatic_off_or_the_name_of_a_column(routing: str) -> None:
    written = a_run_file()
    before = run_file.problems_in_run_file(written)
    written["suite"]["routing"] = routing
    assert run_file.problems_in_run_file(written) == before


@pytest.mark.parametrize("level", ["off", "gate", "one", "shrink"])
def test_the_search_s_rounds_have_four_levels(level: str) -> None:
    written = a_run_file()
    before = run_file.problems_in_run_file(written)
    written["suite"]["rounds"] = level
    assert run_file.problems_in_run_file(written) == before


@pytest.mark.parametrize("listed", ["grid", "mutual_information", "relief", "stability"])
def test_a_model_can_be_pinned_to_a_predictor_screen_s_list(listed: str) -> None:
    written = a_run_file()
    written["suite"]["pin"] = {"logit": {"predictors": listed}, "knn": {"predictors": listed}}
    assert run_file.problems_in_run_file(written) == run_file.problems_in_run_file(a_run_file())


def test_only_knn_can_be_pinned_to_the_reduced_list() -> None:
    written = a_run_file()
    before = run_file.problems_in_run_file(written)
    written["suite"]["pin"] = {"knn": {"predictors": "reduced"}}
    assert run_file.problems_in_run_file(written) == before
    written["suite"]["pin"]["logit"] = {"predictors": "reduced"}
    (problem,) = [found for found in run_file.problems_in_run_file(written)
                  if found not in before]
    assert "suite.pin.logit.predictors" in problem and '"reduced"' in problem


@pytest.mark.parametrize(("section", "key", "value", "label", "allowed"), [
    ("suite", "search", "overnight", "suite.search", "default"),
    ("suite", "rounds", "twice", "suite.rounds", "gate"),
    ("suite", "rounds", False, "suite.rounds", "off"),
    ("suite", "rounds", "two", "suite.rounds", "one"),
    ("suite", "rounds", 3, "suite.rounds", "shrink"),
    ("suite", "pin", {"invented": {"weights": "balanced"}}, "suite.pin", "logit"),
    ("suite", "pin", {"logit": {"invented": "balanced"}}, "suite.pin", "weights"),
    ("suite", "pin", {"logit": {"weights": "invented"}}, "suite.pin", "balanced"),
    ("suite", "budget", "1.5 hours", "suite.budget", "minutes"),
    ("suite", "budget", "overnight", "suite.budget", "minutes"),
    ("suite", "fit_weights", True, "suite.fit_weights", "stratum"),
    ("suite", "interactions", 1.5, "suite.interactions", "whole number"),
    ("suite", "interaction_models", 1.5, "suite.interaction_models", "whole number"),
    ("suite", "interaction_models", True, "suite.interaction_models", "whole number"),
    ("suite", "interaction_models", "3", "suite.interaction_models", "whole number"),
    ("suite", "coverage", "90%", "suite.coverage", "number"),
    ("suite", "routing", None, "suite.routing", '"off"'),
    ("suite", "routing", "", "suite.routing", "column"),
    ("suite", "routing", False, "suite.routing", '"auto"'),
    ("suite", "routing", ["site"], "suite.routing", "column"),
    ("suite", "add", ["learning_curve:invented"], "suite.add", "model"),
    ("columns", "features", {"date_pairs": [["ordered"]]}, "columns.features", "date"),
    ("columns", "features", {"lags": "revenue"}, "columns.features", "list"),
    ("columns", "features", {"invented": ["revenue"]}, "columns.features", "features"),
    ("objective", "costs", {"late": {"yes": {"no": []}}}, "objective.costs", "number"),
])
def test_the_run_file_names_the_invalid_key_and_what_it_accepts(
        section: str, key: str, value: object, label: str, allowed: str) -> None:
    written = a_run_file()
    written["objective"]["hypotheses"] = []
    written["objective"]["targets"][0]["target"] = "late"
    written[section][key] = value
    problems = run_file.problems_in_run_file(written)
    assert any(label in problem and allowed in problem for problem in problems), problems


def test_a_number_outside_the_interactions_or_coverage_range_warns() -> None:
    written = a_run_file()
    written["suite"].update({"interactions": 51, "coverage": 0.75})
    assert run_file.problems_in_run_file(written) == []
    warnings = run_file.warnings_in_run_file(written)
    assert any("suite.interactions" in warning and "50" in warning for warning in warnings)
    assert any("suite.coverage" in warning and "0.8" in warning and "0.99" in warning
               for warning in warnings)


def test_more_than_twenty_five_interactions_warns_about_memory() -> None:
    written = a_run_file()
    written["suite"]["interactions"] = 26
    assert run_file.problems_in_run_file(written) == []
    assert any("suite.interactions" in warning and "memory" in warning.lower()
               for warning in run_file.warnings_in_run_file(written))


def test_interaction_models_in_its_range_runs_with_no_warning() -> None:
    low, high = run_file.RANGES["suite.interaction_models"]
    assert 1 <= low <= 3 <= high
    for count in (low, 3, high):
        written = a_run_file()
        written["suite"]["interaction_models"] = count
        assert run_file.problems_in_run_file(written) == []
        assert run_file.warnings_in_run_file(written) == []


def test_interaction_models_outside_its_range_warns_and_is_used_as_written(
        tmp_path: Path) -> None:
    low, high = run_file.RANGES["suite.interaction_models"]
    written = a_run_file()
    written["suite"]["interaction_models"] = high + 1
    assert run_file.problems_in_run_file(written) == []
    [warning] = [warning for warning in run_file.warnings_in_run_file(written)
                 if "suite.interaction_models" in warning]
    assert str(high + 1) in warning and str(low) in warning and str(high) in warning
    path = tmp_path / "run.json"
    path.write_text(json.dumps(written), encoding="utf-8")
    assert run_file.read_run_file(path)["suite"]["interaction_models"] == high + 1


@pytest.mark.parametrize("key", ["only", "add"])
def test_naming_an_out_model_warns_with_its_reason(key: str) -> None:
    written = a_run_file()
    written["suite"][key] = ["deep_learning"]
    assert run_file.problems_in_run_file(written) == []
    warnings = run_file.warnings_in_run_file(written)
    assert any("deep_learning" in warning and "software beyond the five" in warning
               for warning in warnings), warnings


def test_a_missing_cost_cell_warns_that_it_is_zero() -> None:
    written = a_run_file()
    written["objective"]["hypotheses"] = []
    written["objective"]["targets"][0]["target"] = "late"
    written["objective"]["costs"] = {"late": {"yes": {"no": 400}, "no": {}}, "units": "$"}
    assert run_file.problems_in_run_file(written) == []
    assert any("objective.costs" in warning and "0" in warning
               for warning in run_file.warnings_in_run_file(written))


def test_the_suite_add_check_keeps_legacy_selectors_and_refuses_typos() -> None:
    written = a_run_file()
    written["suite"]["add"] = [
        "ols", "western_electric_1", "western_electric_4", "control_chart:staff",
        "one_proportion:late:+.25", "one_variance:revenue:1_000e-2",
        "two_way_anova:staff:site", "two_way_anova:staff:site:interaction",
    ]
    assert run_file.problems_in_run_file(written) == []
    for name in ("smoet", "learning_curv:ols", "one_variance:revenue:inf",
                 "two_way_anova:staff:site:invalid", "control_chart:"):
        written["suite"]["add"] = [name]
        [problem] = run_file.problems_in_run_file(written)
        assert all(word in problem for word in ("suite.add", name, "without_years:<years>",
                                                "two_way_anova:<first>:<second>[:interaction]"))


def test_an_interaction_count_written_with_a_decimal_point_reads_as_an_integer(
        tmp_path: Path) -> None:
    written = a_run_file()
    written["suite"]["interactions"] = 10.0
    path = tmp_path / "run.json"
    path.write_text(json.dumps(written), encoding="utf-8")
    interactions = run_file.read_run_file(path)["suite"]["interactions"]
    assert type(interactions) is int
    assert interactions == 10
    written["suite"]["interactions"] = True
    problems = run_file.problems_in_run_file(written)
    assert any("suite.interactions" in problem for problem in problems)


@pytest.mark.parametrize(("value", "accepted"), [
    (9007199254740991.0, True), (9007199254740992.0, False),
    (-9007199254740992.0, False), (1.01e21, True),
])
def test_numeric_run_file_fields_use_the_dashboard_integer_boundary(
        value: float, accepted: bool, tmp_path: Path) -> None:
    explore = a_run_file()
    explore["suite"]["coverage"] = value
    explore["objective"]["costs"] = {"revenue": {"late": {"late": value}}}
    effects = run_file.starting_run_file("effects")
    effects["effects"]["what_if"] = [{"node": "staffing", "value": value}]
    for written in (explore, effects):
        problems = run_file.problems_in_run_file(written)
        if accepted:
            assert problems == []
            path = tmp_path / f'{written["workflow"]}.json'
            run_file.write_run_file(written, path)
            assert run_file.read_run_file(path) == written
        else:
            spots = (["suite.coverage", "objective.costs"] if written is explore
                     else ["effects.what_if"])
            assert len(problems) == len(spots)
            assert all(any(spot in problem for problem in problems) for spot in spots)


def test_a_diagonal_cost_matrix_gives_one_warning_with_its_missing_cell_count() -> None:
    written = a_run_file()
    names = [f"class-{i}" for i in range(400)]
    written["objective"]["costs"] = {"revenue": {name: {name: 0} for name in names}}
    assert run_file.problems_in_run_file(written) == []
    [warning] = run_file.warnings_in_run_file(written)
    assert warning == ("objective.costs.revenue: The run uses 0 for each of the 159600 "
                       "missing cells, including class-0.class-1, class-0.class-2 and "
                       "class-0.class-3.")


def test_a_model_curve_is_a_duplicate_only_when_it_names_the_same_model() -> None:
    written = a_run_file()
    curve = {"kind": "model_curve", "y": "revenue", "x": "staff", "group": None,
             "parts": ["training", "validation"], "table": None, "model": "ols"}
    written["graphs"] = [curve, {**curve, "model": "robust_regression"},
                         {**curve, "parts": ["validation", "training"]}]
    assert run_file.problems_in_run_file(written) == []
    assert run_file.warnings_in_run_file(written) == [
        "graphs: items 1 and 3 ask for the same graph, and the run draws it once; remove one."]


def test_effects_accepts_named_what_if_questions_and_refuses_a_non_list() -> None:
    written = run_file.starting_run_file("effects")
    question = {"node": "staffing", "value": 12}
    written["effects"]["what_if"] = [question]
    assert run_file.problems_in_run_file(written) == []
    written["effects"]["what_if"] = question
    assert any("effects.what_if" in problem and "list" in problem
               for problem in run_file.problems_in_run_file(written))


@pytest.mark.parametrize(("kind", "model"), [("model_curve", None), ("box", "logit")])
def test_only_a_model_curve_request_names_a_model(kind: str, model: str | None) -> None:
    written = a_run_file()
    written["graphs"] = [{"kind": kind, "y": "revenue", "x": "site", "group": None,
                          "parts": ["validation"], "table": None, "model": model}]
    assert any("graphs item 1" in problem and "model" in problem
               for problem in run_file.problems_in_run_file(written))


def test_a_model_curve_keeps_its_model_in_a_written_run_file(tmp_path: Path) -> None:
    written = a_run_file()
    written["graphs"] = [{"kind": "model_curve", "y": "revenue", "x": "staff", "group": None,
                          "parts": ["validation"], "table": None, "model": "ols"}]
    path = tmp_path / "run.json"
    run_file.write_run_file(written, path)
    assert run_file.read_run_file(path)["graphs"][0]["model"] == "ols"


@pytest.mark.parametrize("operation", ["slope by level", "deviation from group", "combined"])
def test_a_split_dependent_combination_in_prepare_warns_where_it_runs(operation: str) -> None:
    written = run_file.starting_run_file("prepare")
    written["combinations"] = [{"name": "by_site", "operation": operation,
                                "columns": ["site", "revenue"], "notes": ""}]
    assert run_file.problems_in_run_file(written) == []
    assert any(operation in warning and "Analysis run" in warning
               for warning in run_file.warnings_in_run_file(written))


def test_fitted_interaction_operations_keep_their_parameters_in_the_run_file(
        tmp_path: Path) -> None:
    content = a_run_file()
    combinations = [
        {"name": "centered", "operation": "centered product", "columns": ["staff", "orders"],
         "parameters": {"centers": [12.5, 3.0]}, "notes": ""},
        {"name": "both_large", "operation": "fitted tree rule", "columns": ["staff"],
         "parameters": {"conditions": [
             {"column": "staff", "left": False, "missing_left": True,
              "threshold": 14.5, "left_codes": [], "known_codes": []}],
             "use_prepared_inputs": False}, "notes": ""},
    ]
    content["combinations"] = combinations
    assert run_file.problems_in_run_file(content) == []
    path = tmp_path / "run.json"
    run_file.write_run_file(content, path)
    assert run_file.read_run_file(path)["combinations"] == combinations


def test_fitted_interaction_operations_in_prepare_warn_where_they_run() -> None:
    content = run_file.starting_run_file("prepare")
    content["combinations"] = [
        {"name": "centered", "operation": "centered product", "columns": ["staff", "orders"],
         "parameters": {"centers": [12.5, 3.0]}, "notes": ""},
    ]
    assert run_file.problems_in_run_file(content) == []
    assert any("centered product" in warning and "Analysis run" in warning
               for warning in run_file.warnings_in_run_file(content))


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
    broken["links"] = {"cutoff_column": None, "datasets": ["clean-staffing-2"], "notes": ""}
    broken["columns"]["kinds"] = [{"column": "site", "kind": "text"}]
    broken["split"]["method"] = "random"
    broken["suite"]["add"] = ["naive_bayes", "naive_bayes"]
    broken["combinations"][0]["operation"] = "quotient"
    broken["effects"]["keyless_lag_days"] = -1
    broken["periods"]["grain"] = "month"
    broken["experiment"] = {**broken["experiment"], "factors": "staff"}
    broken["forecast"] = {**broken["forecast"], "horizon": 13.5}
    broken["cleaning_scripts"] = ["fix_orders.py"]
    broken["quality_rules"] = [{"rule": "end_date >= start_date", "if_failing": "drop",
                                "notes": ""}]
    broken["graphs"] = [{"kind": "box", "y": "revenue", "x": "site", "group": None,
                         "parts": ["confirmation"], "table": None}]
    broken["compare_with"] = 7
    broken["analysis"] = False
    broken["report"] = False
    broken["proposals"][0]["change"] = "date"
    broken["decisions"]["type:order_date"]["answer"] = "maybe"
    return broken


def test_the_check_names_every_invalid_section() -> None:
    problems = run_file.problems_in_run_file(broken_run_file())
    sections = [re.split("[ .:]", problem)[0] for problem in problems]
    assert sections == SECTIONS


def test_each_reason_is_a_plain_sentence_that_says_what_to_write() -> None:
    problems = run_file.problems_in_run_file(broken_run_file())
    assert problems[0] == ('workflow: "explor" isn\'t one of "prepare", "explore", "effects", '
                           '"periods", "describe", "experiment" or "forecast".')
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
        '"period_columns", "kinds", "fills", "features", "locations", "keep_levels", '
        '"known_times" and "notes".']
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
                                               "artifact_ids", "refuse", "warn",
                                               "no_longer_made"]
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


def test_an_edit_may_hold_the_causal_graphs_drawn_beside_its_run_file(tmp_path: Path) -> None:
    run_path = tmp_path / "run.json"
    run_file.write_run_file(a_run_file(), run_path)
    edit_path = an_edit(tmp_path, a_run_file(), a_run_file())
    edit = json.loads(edit_path.read_text(encoding="utf-8"))
    edit["causal_graphs"] = []
    edit_path.write_text(json.dumps(edit, indent=2), encoding="utf-8")
    assert run_file.read_edit(edit_path, run_path) == a_run_file()


@pytest.mark.parametrize("graphs", [{}, ["causal-graph-1"], None])
def test_an_edit_whose_causal_graphs_aren_t_a_list_of_graphs_is_refused(
        tmp_path: Path, graphs: object) -> None:
    run_path = tmp_path / "run.json"
    run_file.write_run_file(a_run_file(), run_path)
    edit_path = an_edit(tmp_path, a_run_file(), a_run_file())
    edit = json.loads(edit_path.read_text(encoding="utf-8"))
    edit["causal_graphs"] = graphs
    edit_path.write_text(json.dumps(edit, indent=2), encoding="utf-8")
    with pytest.raises(Refused, match="causal_graphs"):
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

def made_again(written: dict[str, object], proposal: Proposal) -> None:
    """`proposal`, the only Proposal of its step's new pass, put in the Run file `written`."""
    run_file.replace_step_proposals(written, proposal.step, [proposal])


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
    made_again(written, a_proposal(change, "New evidence, 99.2% parse."))
    assert written["decisions"]["type:order_date"]["stale"] is stale


def test_a_change_compares_as_json_so_a_tuple_matches_its_list() -> None:
    written = a_run_file()
    written["proposals"][0]["change"] = {"order": ["Low", "High"]}
    made_again(written, a_proposal({"order": ("Low", "High")}, ""))
    assert written["decisions"]["type:order_date"]["stale"] is False


def test_a_proposal_with_no_decision_or_never_made_before_marks_nothing() -> None:
    written = a_run_file()
    new = Proposal(id="drop:notes", step="column_proposals", columns=["notes"],
                   change={"drop": True}, evidence="Every value is empty.")
    run_file.replace_step_proposals(written, "column_proposals", [new])
    assert written["decisions"] == a_run_file()["decisions"]
    written["proposals"] = []
    made_again(written, a_proposal({"type": "text"}, ""))
    assert written["decisions"]["type:order_date"]["stale"] is False


def test_a_stale_decision_stays_stale_until_it_is_made_again() -> None:
    written = a_run_file()
    written["decisions"]["type:order_date"]["stale"] = True
    made_again(written, a_proposal({"type": "date", "format": "%Y-%m-%d"}, ""))
    assert written["decisions"]["type:order_date"]["stale"] is True


# --- A decided Proposal a rerun no longer makes ----------------------------------------------

def test_a_decided_proposal_a_rerun_no_longer_makes_is_kept_with_its_evidence_marked() -> None:
    written = a_run_file()
    other = Proposal(id="type:notes", step="type_proposals", columns=["notes"],
                     change={"type": "text"}, evidence="Its values are text.")
    standing = run_file.replace_step_proposals(written, "type_proposals", [other])
    (kept,) = [entry for entry in written["proposals"] if entry["id"] == "type:order_date"]
    assert kept["no_longer_made"] is True
    assert kept["evidence"] == "Every value parses as a date."
    assert kept["change"] == a_run_file()["proposals"][0]["change"]
    assert written["decisions"]["type:order_date"] == a_run_file()["decisions"][
        "type:order_date"]
    assert [(proposal.id, proposal.no_longer_made) for proposal in standing] == [
        ("type:notes", False), ("type:order_date", True)]
    assert run_file.problems_in_run_file(written) == []


def test_a_kept_proposal_made_again_loses_its_mark_and_an_undecided_one_is_dropped() -> None:
    written = a_run_file()
    run_file.replace_step_proposals(written, "type_proposals", [])
    again = a_proposal({"type": "date", "format": "%Y-%m-%d"}, "Every value parses again.")
    standing = run_file.replace_step_proposals(written, "type_proposals", [again])
    assert [proposal.no_longer_made for proposal in standing] == [False]
    assert written["proposals"][0]["evidence"] == "Every value parses again."
    del written["decisions"]["type:order_date"]
    assert run_file.replace_step_proposals(written, "type_proposals", []) == []
    assert written["proposals"] == []


def test_a_stale_decided_proposal_a_rerun_no_longer_makes_is_dropped() -> None:
    # A stale Decision waits to be made again, so a Proposal no step makes would hold the run.
    written = a_run_file()
    written["decisions"]["type:order_date"]["stale"] = True
    assert run_file.replace_step_proposals(written, "type_proposals", []) == []
    assert written["proposals"] == []


def test_a_run_file_written_before_the_mark_reads_its_proposals_as_made(
        tmp_path: Path) -> None:
    written = a_run_file()
    del written["proposals"][0]["no_longer_made"]
    assert run_file.problems_in_run_file(written) == []
    path = tmp_path / "run.json"
    path.write_text(json.dumps(written), encoding="utf-8")
    assert run_file.read_run_file(path)["proposals"][0]["no_longer_made"] is False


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
    written["suite"] = {"add": [], "notes": "", "skip": ["ols"], "drop": []}
    assert run_file.problems_in_run_file(written)[0] == (
        'suite: "skip" and "drop" aren\'t part of it; it holds only "add", "only", '
        '"settings", "leaderboard", "winner_min_first_share", "winner_max_lead_share", '
        '"winner_small_bin_share", "winner_min_distinct", "search", "rounds", "pin", '
        '"budget", "fit_weights", "interactions", "interaction_models", "coverage", '
        '"routing" and "notes".')


# --- The keys a Run file gained later, each read at its default --------------------------

# Each key a Run file gained after the first release, by where it sits, with its default.
LATER_SECTIONS = {
    "links": {"cutoff_column": None, "datasets": [], "notes": ""},
    "quality_rules": [], "graphs": [], "compare_with": None,
    "analysis": {"explore": "full", "describe": "training", "compare_preparation": False},
    "report": {"topics": None, "export_topics": None, "preferred_page_mib": 5,
               "warning_page_mib": 10, "memory_share": 0.25, "reader_notes": True},
}
LATER_SECTION_KEYS = {("objective", "confidence"): 0.95, ("columns", "fills"): {},
                      ("suite", "only"): None, ("suite", "settings"): {},
                      ("suite", "leaderboard"): 10}


def an_earlier_run_file() -> dict[str, object]:
    """`a_run_file` as a Run file written before the later keys: none of them in it."""
    earlier = a_run_file()
    for section in LATER_SECTIONS:
        del earlier[section]
    for section, key in LATER_SECTION_KEYS:
        del earlier[section][key]
    del earlier["objective"]["hypotheses"][0]["direction"]
    return earlier


@pytest.mark.parametrize("workflow", WORKFLOWS)
def test_a_new_run_file_starts_each_later_key_at_its_default(workflow: str) -> None:
    starting = run_file.starting_run_file(workflow)
    for section, default in LATER_SECTIONS.items():
        assert starting[section] == default, section
    for (section, key), default in LATER_SECTION_KEYS.items():
        assert starting[section][key] == default, (section, key)
    assert run_file.warnings_in_run_file(starting) == []


def test_a_run_file_written_before_the_later_keys_reads_with_each_at_its_default(
        tmp_path: Path) -> None:
    earlier = an_earlier_run_file()
    assert run_file.problems_in_run_file(earlier) == []
    path = tmp_path / "run.json"
    path.write_text(json.dumps(earlier, indent=2), encoding="utf-8")
    assert run_file.read_run_file(path) == a_run_file()
    assert run_file.hash_of(earlier) == run_file.hash_of(a_run_file())
    assert run_file.warnings_in_run_file(earlier) == []


def what_the_run_reads(content: dict[str, object]) -> list[dict[str, object]]:
    """What each step of the run `content`, and then its Report, sees of it: the inputs each
    Checkpoint keeps (`workflows.run_file_sections`)."""
    workflow = workflows.workflow_of(content)
    return [workflows.run_file_sections(reads, content)
            for reads in (*(step.reads for step in workflow.steps), workflow.report_reads)]


def test_run_file_keeps_no_copy_of_the_analytical_inputs_reader() -> None:
    """The steps' and the Report's reads are the one record of what a Checkpoint keeps."""
    assert not hasattr(run_file, "analytical_inputs")


@pytest.mark.parametrize(("workflow", "choice", "value"), [
    ("explore", "explore", "eda"), ("describe", "describe", "whole_population"),
    ("explore", "compare_preparation", True),
])
def test_analysis_choices_change_what_the_run_reads(
        workflow: str, choice: str, value: object) -> None:
    starting = run_file.starting_run_file(workflow)
    changed = run_file.starting_run_file(workflow)
    changed["analysis"][choice] = value
    assert run_file.problems_in_run_file(changed) == []
    assert what_the_run_reads(changed) != what_the_run_reads(starting)


def test_report_selection_and_export_leave_what_the_run_reads_unchanged(
        tmp_path: Path) -> None:
    changed = a_run_file()
    changed["report"] = {"topics": ["eda", "model_selection"], "export_topics": ["eda"],
                         "preferred_page_mib": 1, "warning_page_mib": 1, "memory_share": 1,
                         "reader_notes": False}
    path = tmp_path / "run.json"
    run_file.write_run_file(changed, path)
    saved = run_file.read_run_file(path)
    assert saved == changed
    assert run_file.hash_of(saved) != run_file.hash_of(a_run_file())
    assert what_the_run_reads(saved) == what_the_run_reads(a_run_file())


@pytest.mark.parametrize(("workflow", "section", "key", "value"), [
    ("explore", "analysis", "describe", "whole_population"),
    ("describe", "analysis", "explore", "eda"),
    ("explore", "analysis", "explore", "partial"),
    ("describe", "analysis", "describe", "validation"),
    ("explore", "analysis", "compare_preparation", "yes"),
    ("explore", "report", "topics", ["eda", "unknown"]),
    ("explore", "report", "export_topics", ["unknown"]),
    ("explore", "report", "preferred_page_mib", 0),
    ("explore", "report", "warning_page_mib", 4),
    ("explore", "report", "memory_share", 0),
    ("explore", "report", "memory_share", 1.01),
    ("explore", "report", "memory_share", True),
    ("explore", "report", "reader_notes", None),
    ("explore", "report", "reader_notes", "yes"),
])
def test_invalid_analysis_or_report_choice_names_the_setting(
        workflow: str, section: str, key: str, value: object) -> None:
    changed = run_file.starting_run_file(workflow)
    changed[section][key] = value
    problems = run_file.problems_in_run_file(changed)
    assert any(f"{section}.{key}" in problem for problem in problems)


def test_a_describe_run_file_needs_no_target() -> None:
    starting = run_file.starting_run_file("describe")
    starting["inputs"]["clean_datasets"] = ["clean-orders-3"]
    assert starting["objective"]["targets"] == []
    assert run_file.problems_in_run_file(starting) == []


def test_the_models_a_run_file_names_are_the_models_table_s() -> None:
    assert run_file.MODELS == tuple(row.name for row in suite_models.MODELS)


@pytest.mark.parametrize("direction", ["two-sided", "greater", "less"])
def test_a_hypothesis_may_declare_its_direction(direction: str) -> None:
    written = a_run_file()
    written["objective"]["hypotheses"][0]["direction"] = direction
    assert run_file.problems_in_run_file(written) == []


def test_a_direction_that_isn_t_one_of_the_three_is_refused() -> None:
    written = a_run_file()
    written["objective"]["hypotheses"][0]["direction"] = "up"
    assert run_file.problems_in_run_file(written) == [
        'objective.hypotheses item 1.direction: "up" isn\'t one of "two-sided", "greater" '
        'or "less".']


def test_a_hypothesis_s_direction_is_written_after_its_claim(tmp_path: Path) -> None:
    written = an_earlier_run_file()
    written["objective"]["hypotheses"][0] = {
        "notes": "", "direction": "greater", "claim": "Up.", "predictors": ["staff"],
        "target": "revenue"}
    path = tmp_path / "run.json"
    run_file.write_run_file(written, path)
    hypotheses = run_file.read_run_file(path)["objective"]["hypotheses"]
    assert [list(hypothesis) for hypothesis in hypotheses] == [
        ["target", "predictors", "claim", "direction", "notes"]]


@pytest.mark.parametrize("level", [0.8, 0.9, 0.95, 0.99, 0.999])
def test_a_confidence_level_from_0_8_to_0_999_runs_with_no_warning(level: float) -> None:
    written = a_run_file()
    written["objective"]["confidence"] = level
    assert run_file.problems_in_run_file(written) == []
    assert run_file.warnings_in_run_file(written) == []


@pytest.mark.parametrize("level", [0.5, 0.9999])
def test_a_confidence_level_outside_0_8_to_0_999_warns_and_runs(level: float) -> None:
    written = a_run_file()
    written["objective"]["confidence"] = level
    assert run_file.problems_in_run_file(written) == []
    assert run_file.warnings_in_run_file(written) == [
        f"objective.confidence: {level} is outside 0.8 to 0.999, the levels the intervals "
        "here are made for (0.9, 0.95 and 0.99 are the usual ones). The run uses it as "
        "written, so check it is the level you meant."]


@pytest.mark.parametrize("level", [0, 1, 1.5, -0.95, "95%", None, True, [0.95]])
def test_a_confidence_level_that_isn_t_a_number_between_0_and_1_is_refused(
        level: object) -> None:
    written = a_run_file()
    written["objective"]["confidence"] = level
    assert run_file.problems_in_run_file(written) == [
        "objective.confidence: needs the confidence level as a number between 0 and 1, such "
        f"as 0.95, not {json.dumps(level)}."]


@pytest.mark.parametrize("only", [None, "best", ["ols"], ["gradient_boosting", "knn"]])
def test_suite_only_is_null_best_or_a_list_of_models(only: object) -> None:
    written = a_run_file()
    written["suite"]["only"] = only
    assert run_file.problems_in_run_file(written) == []


def test_suite_only_that_is_neither_is_refused_naming_what_it_takes() -> None:
    written = a_run_file()
    written["suite"]["only"] = "all"
    assert run_file.problems_in_run_file(written) == [
        'suite.only: needs null to fit every model the run fits by default, "best" for the '
        "best of each family of models in the latest finished run of this Workflow, or a "
        'list of model names, such as ["ols", "gradient_boosting"], not "all".']


def test_an_unknown_model_stops_the_check_naming_the_models() -> None:
    written = a_run_file()
    written["suite"]["only"] = ["ols", "lasso"]
    [problem] = run_file.problems_in_run_file(written)
    models = ", ".join(f'"{name}"' for name in run_file.MODELS[:-1])
    assert problem == (f'suite.only: "lasso" isn\'t a model. The models are {models} and '
                       f'"{run_file.MODELS[-1]}".')


@pytest.mark.parametrize(("only", "start"), [
    ([], "suite.only: names no model; name at least one, or set it to null"),
    (["ols", "ols"], 'suite.only: "ols" is listed more than once.'),
    ([7], "suite.only: 7 isn't a name"),
])
def test_a_list_of_models_names_each_model_once(only: list[object], start: str) -> None:
    written = a_run_file()
    written["suite"]["only"] = only
    [problem] = run_file.problems_in_run_file(written)
    assert problem.startswith(start)


def test_a_model_both_suite_only_and_suite_add_name_is_a_warning() -> None:
    written = a_run_file()
    written["suite"]["add"] = ["knn", "naive_bayes"]
    written["suite"]["only"] = ["ols", "knn"]
    assert run_file.problems_in_run_file(written) == []
    assert run_file.warnings_in_run_file(written) == [
        'suite.only and suite.add both name "knn", and it is fitted once; name it in one of '
        "them."]


@pytest.mark.parametrize("settings", [{}, {"gradient_boosting": {"iterations": 300}},
                                      {"knn": {"neighbours": 50, "rows": 20000},
                                       "approximate_kernel_svm": {"gamma": "scale"}}])
def test_suite_settings_is_an_object_of_models_each_an_object_of_settings(
        settings: dict[str, object]) -> None:
    written = a_run_file()
    written["suite"]["settings"] = settings
    assert run_file.problems_in_run_file(written) == []


@pytest.mark.parametrize(("settings", "problem"), [
    ([], 'suite.settings: needs an object of models, each an object of its settings, such as '
         '{"gradient_boosting": {"iterations": 300}}, not [].'),
    ({"gradient_boosting": 300},
     "suite.settings.gradient_boosting: needs an object of that model's settings, such as "
     '{"iterations": 300}, not 300.'),
    ({"gradient_boosting": {"iterations": [300]}},
     "suite.settings.gradient_boosting.iterations: needs a number, text in quotes, or true "
     "or false, not [300]."),
])
def test_suite_settings_of_the_wrong_shape_are_refused(settings: object, problem: str) -> None:
    written = a_run_file()
    written["suite"]["settings"] = settings
    assert run_file.problems_in_run_file(written) == [problem]


@pytest.mark.parametrize("rows", [5, 10, 50])
def test_a_leaderboard_of_5_to_50_runs_with_no_warning(rows: int) -> None:
    written = a_run_file()
    written["suite"]["leaderboard"] = rows
    assert run_file.problems_in_run_file(written) == []
    assert run_file.warnings_in_run_file(written) == []


@pytest.mark.parametrize("rows", [1, 4, 51])
def test_a_leaderboard_outside_5_to_50_warns_and_runs(rows: int) -> None:
    written = a_run_file()
    written["suite"]["leaderboard"] = rows
    assert run_file.problems_in_run_file(written) == []
    assert run_file.warnings_in_run_file(written) == [
        f"suite.leaderboard: {rows} is outside 5 to 50, where a leaderboard reads well: "
        "fewer rows can hide a family of models behind the winner, and more make a long "
        "table. The run uses it as written."]


@pytest.mark.parametrize("rows", [0, 2.5, "10", None])
def test_a_leaderboard_that_isn_t_a_whole_number_is_refused(rows: object) -> None:
    written = a_run_file()
    written["suite"]["leaderboard"] = rows
    assert run_file.problems_in_run_file(written) == [
        f"suite.leaderboard: needs a whole number, 1 or more, not {json.dumps(rows)}."]


@pytest.mark.parametrize("workflow", ["explore", "effects", "periods", "describe"])
def test_an_analysis_run_file_names_a_fill_for_each_column_it_fills(workflow: str) -> None:
    written = a_run_file()
    written["workflow"] = workflow
    written["columns"]["fills"] = {"price": "median", "units": "mean", "items": "mode",
                                   "region": "missing_level"}
    assert run_file.problems_in_run_file(written) == []


@pytest.mark.parametrize(("fills", "problem"), [
    ({"price": "average_of_rows"},
     'columns.fills."price": "average_of_rows" isn\'t one of "mean", "median", "mode" or '
     '"missing_level".'),
    ({" ": "median"},
     'columns.fills: " " isn\'t a column name; each key is the name of a column to fill.'),
    (["price"], 'columns.fills: needs an object of columns, each with its fill, such as '
                '{"price": "median"}, not ["price"].'),
])
def test_a_fill_that_isn_t_one_of_the_four_is_refused(fills: object, problem: str) -> None:
    written = a_run_file()
    written["columns"]["fills"] = fills
    assert run_file.problems_in_run_file(written) == [problem]


def a_graph_request(**changes: object) -> dict[str, object]:
    """A Graph request for a box plot of revenue by site, with `changes`."""
    return {"kind": "box", "y": "revenue", "x": "site", "group": None,
            "parts": ["training", "validation"], "table": None, **changes}


@pytest.mark.parametrize("request_", [
    a_graph_request(), a_graph_request(parts=["training"]),
    a_graph_request(parts=["validation"], group="channel"),
    a_graph_request(kind="line", y="mae", x="model", table="table:model-scores"),
    a_graph_request(kind="histogram", x=None)])
def test_a_graph_request_names_its_kind_columns_parts_and_table(
        request_: dict[str, object]) -> None:
    written = a_run_file()
    written["graphs"] = [request_]
    assert run_file.problems_in_run_file(written) == []
    assert run_file.warnings_in_run_file(written) == []


@pytest.mark.parametrize(("request_", "problem"), [
    (a_graph_request(parts=["training", "confirmation"]),
     'graphs item 1.parts: the Confirmation part is opened only to confirm, so no graph '
     'draws it; draw "training", "validation" or both.'),
    (a_graph_request(parts=[]),
     'graphs item 1.parts: names no part; draw "training", "validation" or both.'),
    (a_graph_request(parts=["test"]),
     'graphs item 1.parts: "test" isn\'t one of "training" or "validation".'),
    (a_graph_request(kind=""),
     'graphs item 1.kind: needs the name of a kind of graph from the Graph menu, such as '
     '"box", not "".'),
    (a_graph_request(table="model-scores"),
     "graphs item 1.table: needs the id of a table in the run's Data packet, such as "
     '"table:model-scores", or null to draw from the Clean dataset\'s columns, not '
     '"model-scores".'),
    (a_graph_request(y=7), "graphs item 1.y: needs a column name in quotes, or null, not 7."),
    ({"kind": "box", "y": "revenue"},
     'graphs item 1: missing "x", "group", "parts" and "table".'),
])
def test_a_graph_request_of_the_wrong_shape_is_refused(request_: dict[str, object],
                                                       problem: str) -> None:
    written = a_run_file()
    written["graphs"] = [request_]
    assert run_file.problems_in_run_file(written) == [problem]


def test_the_same_graph_asked_for_twice_is_a_warning() -> None:
    written = a_run_file()
    written["graphs"] = [a_graph_request(), a_graph_request(kind="violin"),
                         a_graph_request(parts=["validation", "training"])]
    assert run_file.problems_in_run_file(written) == []
    assert run_file.warnings_in_run_file(written) == [
        "graphs: items 1 and 3 ask for the same graph, and the run draws it once; remove "
        "one."]


def test_more_than_50_graph_requests_is_a_warning() -> None:
    written = a_run_file()
    written["graphs"] = [a_graph_request(y=f"measure_{number}") for number in range(52)]
    assert run_file.problems_in_run_file(written) == []
    assert run_file.warnings_in_run_file(written) == [
        "graphs: 52 Graph requests, past the 50 a Report draws; the run draws the first 50 "
        "and lists the rest by name."]


@pytest.mark.parametrize("compare_with", [None, "run-explore-orders-1"])
def test_compare_with_names_an_earlier_run_or_none(compare_with: str | None) -> None:
    written = a_run_file()
    written["compare_with"] = compare_with
    assert run_file.problems_in_run_file(written) == []


@pytest.mark.parametrize("compare_with", ["", 7, ["run-explore-orders-1"]])
def test_compare_with_that_isn_t_a_run_s_name_is_refused(compare_with: object) -> None:
    written = a_run_file()
    written["compare_with"] = compare_with
    assert run_file.problems_in_run_file(written) == [
        "compare_with: needs the folder name of an earlier run in this Study, such as "
        f'"run-explore-orders-1", or null to compare with none, not '
        f"{json.dumps(compare_with)}."]


def a_prepare_run_file() -> dict[str, object]:
    """A prepare Run file naming one Raw data source."""
    written = run_file.starting_run_file("prepare")
    written["inputs"]["raw_data_sources"] = ["orders.zip"]
    return written


def test_a_prepare_run_file_states_its_data_quality_rules() -> None:
    written = a_prepare_run_file()
    written["quality_rules"] = [
        {"rule": "end_date >= start_date", "if_failing": "leave_out", "notes": ""},
        {"rule": "0 <= discount <= 1", "if_failing": "refuse", "notes": "Set by finance."}]
    assert run_file.problems_in_run_file(written) == []


@pytest.mark.parametrize(("rule", "problem"), [
    ({"rule": " ", "if_failing": "leave_out", "notes": ""},
     'quality_rules item 1.rule: needs the rule in quotes, comparing columns or numbers, such '
     'as "end_date >= start_date" or "0 <= discount <= 1".'),
    ({"rule": "a < b", "if_failing": "drop", "notes": ""},
     'quality_rules item 1.if_failing: "drop" isn\'t one of "leave_out" or "refuse".'),
    ({"rule": "a < b"}, 'quality_rules item 1: missing "if_failing" and "notes".'),
])
def test_a_data_quality_rule_of_the_wrong_shape_is_refused(rule: dict[str, object],
                                                           problem: str) -> None:
    written = a_prepare_run_file()
    written["quality_rules"] = [rule]
    assert run_file.problems_in_run_file(written) == [problem]


# --- Links between datasets ---------------------------------------------------------------


def a_named_link(**changes: object) -> dict[str, object]:
    return {"dataset": "clean-staffing-2", "keys": ["site", "day"], "known_at": "posted",
            "fixed": False, "notes": "", **changes}


def a_run_file_with_links(*named: object) -> dict[str, object]:
    written = a_run_file()
    written["links"] = {"cutoff_column": "promised", "datasets": list(named), "notes": ""}
    return written


def test_a_run_file_names_its_links_and_they_are_written_in_order(tmp_path: Path) -> None:
    # Named or left null: the Unit key, and the dataset's end time, else its time.
    named = [a_named_link(),
             a_named_link(dataset="clean-products-1", keys=None, known_at=None, fixed=True)]
    written = a_run_file_with_links(*(dict(reversed(link.items())) for link in named))
    assert run_file.problems_in_run_file(written) == []
    path = tmp_path / "run.json"
    run_file.write_run_file(written, path)
    read = run_file.read_run_file(path)["links"]
    assert read == {"cutoff_column": "promised", "datasets": named, "notes": ""}
    assert [list(link) for link in read["datasets"]] == [list(a_named_link())] * 2


@pytest.mark.parametrize(("change", "label"), [
    ({"dataset": "staffing"}, "links.datasets item 1.dataset"),
    ({"dataset": "clean-staffing-latest"}, "links.datasets item 1.dataset"),
    ({"keys": "site"}, "links.datasets item 1.keys"),
    ({"keys": []}, "links.datasets item 1.keys"),
    ({"known_at": 7}, "links.datasets item 1.known_at"),
    ({"fixed": "yes"}, "links.datasets item 1.fixed"),
    ({"how": "nearest"}, "links.datasets item 1"),
])
def test_a_link_of_the_wrong_shape_is_refused(change: dict[str, object], label: str) -> None:
    [problem] = run_file.problems_in_run_file(a_run_file_with_links(a_named_link(**change)))
    assert problem.startswith(f"{label}: ")


def test_a_cutoff_that_isn_t_a_column_name_is_refused() -> None:
    written = a_run_file_with_links()
    written["links"]["cutoff_column"] = 7
    [problem] = run_file.problems_in_run_file(written)
    assert problem.startswith("links.cutoff_column: ")


def test_a_prepare_run_reads_no_links() -> None:
    written = a_prepare_run_file()
    written["links"]["datasets"] = [a_named_link()]
    [problem] = run_file.problems_in_run_file(written)
    assert problem.startswith("links: only ")


# --- When a column's values were known ----------------------------------------------------


def a_known_time(**changes: object) -> dict[str, object]:
    return {"column": "discount", "known_at": "quoted_on", "before_outcome": False,
            "notes": "", **changes}


def a_run_file_with_known_times(*named: object) -> dict[str, object]:
    written = a_run_file()
    written["columns"]["known_times"] = list(named)
    return written


def test_a_run_file_names_when_columns_were_known_and_writes_them_in_order(
        tmp_path: Path) -> None:
    # Either the date column that says when, or that it was known before the outcome.
    named = [a_known_time(),
             a_known_time(column="staff", known_at=None, before_outcome=True)]
    written = a_run_file_with_known_times(*(dict(reversed(item.items())) for item in named))
    assert run_file.problems_in_run_file(written) == []
    path = tmp_path / "run.json"
    run_file.write_run_file(written, path)
    read = run_file.read_run_file(path)["columns"]["known_times"]
    assert read == named
    assert [list(item) for item in read] == [list(a_known_time())] * 2


@pytest.mark.parametrize(("change", "label"), [
    ({"column": 7}, "columns.known_times item 1"),
    ({"known_at": 7}, "columns.known_times item 1.known_at"),
    ({"before_outcome": "yes"}, "columns.known_times item 1.before_outcome"),
    ({"when": "early"}, "columns.known_times item 1"),
    # It says neither when, nor that it was before; then both, which can disagree.
    ({"known_at": None}, "columns.known_times item 1"),
    ({"before_outcome": True}, "columns.known_times item 1"),
])
def test_a_known_time_of_the_wrong_shape_is_refused(change: dict[str, object],
                                                    label: str) -> None:
    written = a_run_file_with_known_times(a_known_time(**change))
    [problem] = run_file.problems_in_run_file(written)
    assert problem.startswith(label)


def test_a_column_whose_known_time_is_named_twice_is_refused() -> None:
    written = a_run_file_with_known_times(a_known_time(), a_known_time(known_at="sold_on"))
    [problem] = run_file.problems_in_run_file(written)
    assert "columns.known_times" in problem and "discount" in problem


@pytest.mark.parametrize(("workflow", "section", "key", "value", "problem"), [
    ("prepare", "columns", "fills", {"price": "median"},
     'columns.fills: only "explore", "effects", "periods" and "describe" runs read it, so '
     "leave it {} in this prepare run's Run file."),
    ("prepare", None, "graphs", [a_graph_request()],
     'graphs: only "explore", "effects", "periods" and "describe" runs read it, so leave it '
     "[] in this prepare run's Run file."),
    ("explore", None, "quality_rules",
     [{"rule": "a < b", "if_failing": "leave_out", "notes": ""}],
     "quality_rules: only \"prepare\" runs read it, so leave it [] in this explore run's Run "
     "file."),
])
def test_a_key_only_other_workflows_read_is_refused(workflow: str, section: str | None,
                                                    key: str, value: object,
                                                    problem: str) -> None:
    written = run_file.starting_run_file(workflow)
    if section is None:
        written[key] = value
    else:
        written[section][key] = value
    assert run_file.problems_in_run_file(written) == [problem]


@pytest.mark.parametrize("workflow", WORKFLOWS)
def test_a_run_of_any_workflow_may_name_an_earlier_run_to_compare_with(workflow: str) -> None:
    # Whether it is a finished run of the same Workflow is read when the run writes its Report.
    written = run_file.starting_run_file(workflow)
    written["compare_with"] = f"run-{workflow}-orders-1"
    assert run_file.problems_in_run_file(written) == []


def test_warnings_are_said_for_a_valid_run_file_only() -> None:
    written = a_run_file()
    written["objective"]["confidence"] = 0.5
    written["suite"]["leaderboard"] = "ten"
    assert run_file.warnings_in_run_file(written) == []


@pytest.mark.parametrize(("name", "default", "changed"), [
    ("winner_min_first_share", 0.5, 0.7),
    ("winner_max_lead_share", 0.5, 0.8),
    ("winner_small_bin_share", 0.2, 0.25),
    ("winner_min_distinct", 5, 6),
])
def test_winner_check_thresholds_have_defaults_and_take_changes(
        name: str, default: float, changed: float) -> None:
    written = a_run_file()
    assert written["suite"][name] == default
    written["suite"][name] = changed
    assert run_file.problems_in_run_file(written) == []
    assert all(f"suite.{name}" not in warning
               for warning in run_file.warnings_in_run_file(written))


@pytest.mark.parametrize("name", ["winner_min_first_share", "winner_max_lead_share",
                                  "winner_small_bin_share"])
def test_a_winner_share_threshold_outside_zero_to_one_warns_without_stopping(name: str) -> None:
    written = a_run_file()
    written["suite"][name] = 1.1
    assert run_file.problems_in_run_file(written) == []
    assert any(f"suite.{name}" in warning for warning in run_file.warnings_in_run_file(written))


# --- Each model's settings, checked against the models table ---------------------------------
# An unknown model, an unknown setting or a value of the wrong type can't run, so it stops the
# check, naming what is allowed. A value outside its range runs as written, with a warning
# naming the range and what the value trades; so does a setting for a model this run doesn't
# fit. `sample_rows` is one setting, shared by every sampled model, beside the models.

ALWAYS_RUN = {row.name for row in suite_models.MODELS if row.tier == suite_models.ALWAYS_RUN}
# Each setting whose range is fixed, as (model, setting).
RANGED_SETTINGS = [(model, name) for model, settings in suite_models.SETTINGS.items()
                   for name, setting in settings.items() if setting.range_from_data is None]
# Each setting whose default is a whole number, and each whose default is any number.
WHOLE_SETTINGS = [(model, name) for model, name in RANGED_SETTINGS
                  if isinstance(suite_models.SETTINGS[model][name].default, int)]
NUMBER_SETTINGS = [(model, name) for model, settings in suite_models.SETTINGS.items()
                   for name, setting in settings.items()
                   if isinstance(setting.default, int | float)
                   and not isinstance(setting.default, bool)]


def a_run_file_fitting(model: str, settings: dict[str, object]) -> dict[str, object]:
    """The filled-in Run file, `model` fitted (named in suite.add unless it always runs) and
    `settings` as its suite.settings."""
    written = a_run_file()
    if model not in ALWAYS_RUN:
        written["suite"]["add"] = [model]
    written["suite"]["settings"] = settings
    return written


def doubled_top(model: str, name: str) -> int | float:
    """Twice the top of a setting's range, a whole number where its default is one."""
    return suite_models.SETTINGS[model][name].high * 2


def test_every_vetted_setting_at_its_default_runs_with_no_warning() -> None:
    for model, settings in suite_models.SETTINGS.items():
        if not settings:
            continue
        written = a_run_file_fitting(model, {model: {name: setting.default
                                                     for name, setting in settings.items()}})
        assert run_file.problems_in_run_file(written) == [], model
        assert run_file.warnings_in_run_file(written) == [], model


def test_settings_inside_their_ranges_run_with_no_warning() -> None:
    written = a_run_file_fitting("random_forest", {
        "random_forest": {"trees": 300, "leaves": 2000, "rows_per_tree": 50_000},
        "gradient_boosting": {"iterations": 300, "learning_rate": 0.05},
        "sample_rows": 300_000})
    assert run_file.problems_in_run_file(written) == []
    assert run_file.warnings_in_run_file(written) == []


def test_an_unknown_model_in_settings_stops_the_check_naming_the_models_with_settings() -> None:
    written = a_run_file()
    written["suite"]["settings"] = {"lasso": {"alpha": 1.0}}
    [problem] = run_file.problems_in_run_file(written)
    assert problem.startswith("suite.settings.lasso:")
    for model in ("gradient_boosting", "random_forest", "knn", "approximate_kernel_svm"):
        assert f'"{model}"' in problem, model


def test_a_model_with_no_settings_stops_the_check_when_given_one() -> None:
    written = a_run_file()
    written["suite"]["settings"] = {"ols": {"iterations": 50}}
    [problem] = run_file.problems_in_run_file(written)
    assert problem.startswith("suite.settings.ols")


def test_an_unknown_setting_stops_the_check_naming_the_model_s_settings() -> None:
    written = a_run_file()
    written["suite"]["settings"] = {"gradient_boosting": {"trees": 300}}
    [problem] = run_file.problems_in_run_file(written)
    assert problem.startswith("suite.settings.gradient_boosting.trees:")
    for name in ("iterations", "leaves", "learning_rate", "min_leaf_rows"):
        assert f'"{name}"' in problem, name


@pytest.mark.parametrize(("model", "name"), WHOLE_SETTINGS)
def test_a_whole_number_setting_given_a_fraction_stops_the_check_naming_its_range(
        model: str, name: str) -> None:
    written = a_run_file_fitting(model, {model: {name: 2.5}})
    [problem] = run_file.problems_in_run_file(written)
    assert problem.startswith(f"suite.settings.{model}.{name}:")
    assert suite_models.SETTINGS[model][name].range_text in problem


@pytest.mark.parametrize(("model", "name"), NUMBER_SETTINGS)
@pytest.mark.parametrize("value", ["300", True])
def test_a_number_setting_given_text_or_true_or_false_stops_the_check(
        model: str, name: str, value: object) -> None:
    written = a_run_file_fitting(model, {model: {name: value}})
    [problem] = run_file.problems_in_run_file(written)
    assert problem.startswith(f"suite.settings.{model}.{name}:")
    assert suite_models.SETTINGS[model][name].range_text in problem


@pytest.mark.parametrize(("model", "name"), RANGED_SETTINGS)
def test_a_setting_outside_its_range_runs_with_a_warning_naming_the_range(
        model: str, name: str) -> None:
    value = doubled_top(model, name)
    written = a_run_file_fitting(model, {model: {name: value}})
    assert run_file.problems_in_run_file(written) == []
    [warning] = run_file.warnings_in_run_file(written)
    assert warning.startswith(f"suite.settings.{model}.{name}: {number_text(value)} is "
                              "outside")
    assert suite_models.SETTINGS[model][name].range_text in warning
    assert "as written" in warning
    if (model, name) == ("approximate_kernel_svm", "components"):
        assert "Target of classes" in warning and "fewer kernel columns" in warning
        assert "uses it as written" not in warning
    else:
        assert "uses it as written" in warning


def test_a_value_below_its_range_warns_too() -> None:
    written = a_run_file_fitting("knn", {"knn": {"neighbours": 2}})
    assert run_file.problems_in_run_file(written) == []
    [warning] = run_file.warnings_in_run_file(written)
    assert warning.startswith("suite.settings.knn.neighbours: 2 is outside 5 to 200")


def test_each_setting_s_warning_says_what_it_trades_in_its_own_words() -> None:
    warnings = {}
    for model, name in RANGED_SETTINGS:
        written = a_run_file_fitting(model, {model: {name: doubled_top(model, name)}})
        [warning] = run_file.warnings_in_run_file(written)
        warnings[(model, name)] = warning.split(" is outside ", 1)[1]
    trades = {warning.replace(suite_models.SETTINGS[model][name].range_text, "")
              for (model, name), warning in warnings.items()}
    # The linear SVM's C and the linear SVR's may trade alike.
    assert len(trades) >= len(RANGED_SETTINGS) - 1


def test_sample_rows_is_one_setting_shared_by_every_sampled_model() -> None:
    written = a_run_file()
    written["suite"]["settings"] = {"sample_rows": 300_000}
    assert run_file.problems_in_run_file(written) == []
    assert run_file.warnings_in_run_file(written) == []


def test_sample_rows_outside_50_000_to_500_000_runs_with_a_warning() -> None:
    written = a_run_file()
    written["suite"]["settings"] = {"sample_rows": 1_000_000}
    assert run_file.problems_in_run_file(written) == []
    [warning] = run_file.warnings_in_run_file(written)
    assert warning.startswith("suite.settings.sample_rows: 1,000,000 is outside 50,000 to "
                              "500,000")


@pytest.mark.parametrize("value", ["lots", 2.5, True, {"rows": 300_000}])
def test_sample_rows_that_isn_t_a_whole_number_stops_the_check(value: object) -> None:
    written = a_run_file()
    written["suite"]["settings"] = {"sample_rows": value}
    [problem] = run_file.problems_in_run_file(written)
    assert problem.startswith("suite.settings.sample_rows:")
    assert "50,000 to 500,000" in problem


def test_a_setting_for_a_model_named_nowhere_runs_with_a_warning() -> None:
    written = a_run_file()
    written["suite"]["settings"] = {"knn": {"neighbours": 50}}
    assert run_file.problems_in_run_file(written) == []
    [warning] = run_file.warnings_in_run_file(written)
    assert warning.startswith("suite.settings.knn:")


@pytest.mark.parametrize(("add", "only"), [(["knn"], None), ([], ["knn"])])
def test_a_setting_for_a_model_the_suite_names_runs_with_no_warning(
        add: list[str], only: list[str] | None) -> None:
    written = a_run_file()
    written["suite"]["add"] = add
    written["suite"]["only"] = only
    written["suite"]["settings"] = {"knn": {"neighbours": 50}}
    assert run_file.warnings_in_run_file(written) == []


def test_a_setting_for_a_model_suite_only_leaves_out_runs_with_a_warning() -> None:
    written = a_run_file()
    written["suite"]["only"] = ["ols"]
    written["suite"]["settings"] = {"gradient_boosting": {"iterations": 300}}
    assert run_file.problems_in_run_file(written) == []
    [warning] = run_file.warnings_in_run_file(written)
    assert warning.startswith("suite.settings.gradient_boosting:")


def test_a_planted_run_file_shows_every_refusal_at_once() -> None:
    written = a_run_file()
    written["suite"]["settings"] = {"lasso": {"alpha": 1}, "knn": {"k": 5},
                                    "gradient_boosting": {"iterations": "many"}}
    problems = run_file.problems_in_run_file(written)
    assert [problem.split(":", 1)[0] for problem in problems] == [
        "suite.settings.lasso", "suite.settings.knn.k",
        "suite.settings.gradient_boosting.iterations"]


# --- The 0.4 keys ---------------------------------------------------------------------------
# Every 0.4 key's shape, default and check, drafted for the user to check once (0.4's gaps G3
# to G6): a time-to-event Target written `{"start", "end"}` (with an optional `censor_date`)
# or `{"duration", "event"}`, read by its shape; each Target's optional `better`,
# `smallest_difference` and `spread_by`; the `experiment` and `forecast` sections, each read
# only in its own Workflow's runs; `columns.locations` and `columns.keep_levels`; the text and
# location feature settings; and `suite.add`'s `capability:<column>:<LSL>:<USL>[:<target>]`.
# Refused only for an unknown name, a wrong type or a shape that can't be read; anything else
# warns.

NEW_WORKFLOWS = ["experiment", "forecast"]
EXPERIMENT_DEFAULTS = {"factors": [], "planned_shares": None, "balance_columns": [],
                       "randomized_by": None, "compliance": None, "three_way": [],
                       "notes": ""}
FORECAST_DEFAULTS = {"date": None, "measures": [], "group": None, "horizon": 13, "notes": ""}
NEW_COLUMNS_DEFAULTS = {"locations": [], "keep_levels": {}}
NEW_TARGET_KEYS = ["better", "smallest_difference", "spread_by"]


def a_run_of(workflow: str) -> dict[str, object]:
    """`a_run_file` as a run of `workflow`, with no declared hypothesis."""
    written = a_run_file()
    written["workflow"] = workflow
    written["objective"]["hypotheses"] = []
    return written


def problems_naming(written: dict[str, object], *words: str) -> list[str]:
    """The problems of `written` that hold every one of `words`."""
    return [problem for problem in run_file.problems_in_run_file(written)
            if all(word in problem for word in words)]


def warnings_naming(written: dict[str, object], *words: str) -> list[str]:
    """The warnings of `written` that hold every one of `words`."""
    return [warning for warning in run_file.warnings_in_run_file(written)
            if all(word in warning for word in words)]


def test_experiment_and_forecast_are_workflows_with_a_valid_starting_run_file() -> None:
    assert run_file.WORKFLOWS == ("prepare", "explore", "effects", "periods", "describe",
                                  "experiment", "forecast")
    for workflow in NEW_WORKFLOWS:
        starting = run_file.starting_run_file(workflow)
        assert starting["workflow"] == workflow
        assert run_file.problems_in_run_file(starting) == []
        assert run_file.warnings_in_run_file(starting) == []


def test_the_experiment_and_forecast_sections_start_at_their_defaults_after_periods() -> None:
    starting = run_file.starting_run_file("explore")
    sections = list(starting)
    assert sections[sections.index("periods") + 1:sections.index("periods") + 3] == [
        "experiment", "forecast"]
    assert starting["experiment"] == EXPERIMENT_DEFAULTS
    assert list(starting["experiment"]) == list(EXPERIMENT_DEFAULTS)
    assert starting["forecast"] == FORECAST_DEFAULTS
    assert list(starting["forecast"]) == list(FORECAST_DEFAULTS)
    assert {key: starting["columns"][key] for key in NEW_COLUMNS_DEFAULTS} == (
        NEW_COLUMNS_DEFAULTS)
    assert list(starting["columns"])[-1] == "notes"


@pytest.mark.parametrize("workflow", WORKFLOWS + NEW_WORKFLOWS)
def test_a_run_file_written_before_0_4_reads_with_the_0_4_defaults(
        workflow: str, tmp_path: Path) -> None:
    starting = run_file.starting_run_file(workflow)
    earlier = json.loads(json.dumps(starting))
    del earlier["experiment"], earlier["forecast"]
    for key in NEW_COLUMNS_DEFAULTS:
        del earlier["columns"][key]
    assert run_file.problems_in_run_file(earlier) == []
    path = tmp_path / "run.json"
    path.write_text(json.dumps(earlier), encoding="utf-8")
    read = run_file.read_run_file(path)
    assert read["experiment"] == EXPERIMENT_DEFAULTS
    assert read["forecast"] == FORECAST_DEFAULTS
    assert list(read) == list(starting)
    assert run_file.hash_of(earlier) == run_file.hash_of(starting)


@pytest.mark.parametrize(("section", "value", "workflow"), [
    ("experiment", {**EXPERIMENT_DEFAULTS, "factors": ["staff"]}, "experiment"),
    ("forecast", {**FORECAST_DEFAULTS, "date": "order_date",
                  "measures": [{"measure": "revenue", "how": "sum"}]}, "forecast"),
])
def test_each_new_workflow_s_section_is_read_only_in_its_runs(
        section: str, value: dict[str, object], workflow: str) -> None:
    own = a_run_of(workflow)
    own[section] = value
    assert run_file.problems_in_run_file(own) == []
    assert run_file.READ_IN[section] == [workflow]
    for other in ("explore", "effects", "describe"):
        elsewhere = a_run_of(other)
        elsewhere[section] = value
        assert problems_naming(elsewhere, f"{section}:", f'"{workflow}"'), other


def test_a_filled_experiment_section_is_valid() -> None:
    written = a_run_of("experiment")
    written["experiment"] = {
        "factors": ["staff", "site"], "planned_shares": {"north": 0.5, "south": 0.5},
        "balance_columns": ["orders"], "randomized_by": "site", "compliance": "treated",
        "three_way": [["staff", "site", "orders"]], "notes": ""}
    assert run_file.problems_in_run_file(written) == []
    assert run_file.warnings_in_run_file(written) == []


def test_a_filled_forecast_section_is_valid() -> None:
    written = a_run_of("forecast")
    written["forecast"] = {"date": "order_date",
                           "measures": [{"measure": "revenue", "how": "sum"},
                                        {"measure": "orders", "how": "mean"},
                                        {"measure": "orders", "how": "count"}],
                           "group": "site", "horizon": 26, "notes": ""}
    assert run_file.problems_in_run_file(written) == []
    assert run_file.warnings_in_run_file(written) == []


@pytest.mark.parametrize(("section", "key", "value", "label", "allowed"), [
    ("experiment", "factors", "staff", "experiment.factors", "list"),
    ("experiment", "planned_shares", ["north", 0.5], "experiment.planned_shares", "number"),
    ("experiment", "planned_shares", {"north": "half"}, "experiment.planned_shares", "number"),
    ("experiment", "balance_columns", [7], "experiment.balance_columns", "column"),
    ("experiment", "randomized_by", 7, "experiment.randomized_by", "column"),
    ("experiment", "compliance", ["treated"], "experiment.compliance", "column"),
    ("experiment", "three_way", ["staff", "site", "orders"], "experiment.three_way", "list"),
    ("forecast", "date", 7, "forecast.date", "column"),
    ("forecast", "measures", "revenue", "forecast.measures", "list"),
    ("forecast", "measures", [{"measure": "revenue", "how": "total"}],
     "forecast.measures item 1.how", '"count"'),
    ("forecast", "measures", [{"how": "sum"}], "forecast.measures item 1", "measure"),
    ("forecast", "group", ["site"], "forecast.group", "column"),
    ("forecast", "horizon", 13.5, "forecast.horizon", "whole number"),
    ("forecast", "horizon", "13 weeks", "forecast.horizon", "whole number"),
])
def test_a_new_workflow_s_key_of_the_wrong_type_is_named_with_what_it_accepts(
        section: str, key: str, value: object, label: str, allowed: str) -> None:
    written = a_run_of(section)
    written[section][key] = value
    assert problems_naming(written, label, allowed), run_file.problems_in_run_file(written)


def test_planned_shares_that_don_t_add_to_one_warn_and_still_run() -> None:
    written = a_run_of("experiment")
    written["experiment"]["factors"] = ["site"]
    written["experiment"]["planned_shares"] = {"north": 0.5, "south": 0.4}
    assert run_file.problems_in_run_file(written) == []
    assert warnings_naming(written, "experiment.planned_shares")


@pytest.mark.parametrize("horizon", [2, 60])
def test_a_forecast_horizon_outside_4_to_52_weeks_warns_and_still_runs(horizon: int) -> None:
    written = a_run_of("forecast")
    written["forecast"]["horizon"] = horizon
    assert run_file.problems_in_run_file(written) == []
    assert warnings_naming(written, "forecast.horizon", "4", "52")


# A time-to-event Target, read by its shape (0.4's gap G3, D39 Q17).

@pytest.mark.parametrize("target", [
    {"start": "signup_date", "end": "churn_date"},
    {"start": "signup_date", "end": "churn_date", "censor_date": "2026-06-30"},
    {"duration": "days_open", "event": "churned"},
])
def test_a_time_to_event_target_is_read_by_its_shape(target: dict[str, str]) -> None:
    written = a_run_of("explore")
    written["objective"]["targets"] = [{"target": target, "predictors": ["site"],
                                        "notes": ""}]
    assert run_file.problems_in_run_file(written) == []


@pytest.mark.parametrize("target", [
    {"start": "signup_date"},
    {"duration": "days_open"},
    {"start": "signup_date", "event": "churned"},
    {"start": "signup_date", "end": "churn_date", "kind": "time_to_event"},
    {"duration": "days_open", "event": "churned", "censor_date": "2026-06-30"},
    {},
    {"start": 7, "end": "churn_date"},
])
def test_a_target_object_of_neither_shape_is_refused_naming_both(
        target: dict[str, object]) -> None:
    written = a_run_of("explore")
    written["objective"]["targets"] = [{"target": target, "predictors": ["site"],
                                        "notes": ""}]
    assert problems_naming(written, "objective.targets item 1", '"start"', '"end"',
                           '"duration"', '"event"'), run_file.problems_in_run_file(written)


@pytest.mark.parametrize("censor_date", ["June 2026", "2026-6-30", 20260630, None])
def test_a_censor_date_that_isn_t_a_date_is_refused(censor_date: object) -> None:
    written = a_run_of("explore")
    target = {"start": "signup_date", "end": "churn_date", "censor_date": "2026-06-30"}
    written["objective"]["targets"] = [{"target": target, "predictors": ["site"], "notes": ""}]
    assert run_file.problems_in_run_file(written) == []
    target["censor_date"] = censor_date
    [problem] = run_file.problems_in_run_file(written)
    assert "objective.targets item 1" in problem and "censor_date" in problem


def test_a_time_to_event_target_is_written_in_its_shape_s_order(tmp_path: Path) -> None:
    written = a_run_of("explore")
    written["objective"]["targets"] = [
        {"target": {"censor_date": "2026-06-30", "end": "churn_date", "start": "signup_date"},
         "predictors": ["site"], "notes": ""},
        {"target": {"event": "churned", "duration": "days_open"}, "predictors": ["site"],
         "notes": ""}]
    path = tmp_path / "run.json"
    run_file.write_run_file(written, path)
    targets = run_file.read_run_file(path)["objective"]["targets"]
    assert [list(target["target"]) for target in targets] == [
        ["start", "end", "censor_date"], ["duration", "event"]]


# Each Target's optional `better`, `smallest_difference` and `spread_by` (D48, D36 Q6, G4).

def test_a_target_may_name_better_smallest_difference_and_spread_by() -> None:
    written = a_run_of("explore")
    written["objective"]["targets"][0].update(
        {"better": "higher", "smallest_difference": 250, "spread_by": "site"})
    written["objective"]["targets"].append({"target": "late_rate", "predictors": ["site"],
                                            "better": "lower", "smallest_difference": 0.02,
                                            "notes": ""})
    assert run_file.problems_in_run_file(written) == []
    assert set(NEW_TARGET_KEYS) <= set(run_file.OPTIONAL_TARGET_KEYS)


def test_a_target_s_new_keys_are_written_in_order_and_left_out_when_unset(
        tmp_path: Path) -> None:
    written = a_run_of("explore")
    written["objective"]["targets"] = [
        {"notes": "", "spread_by": "site", "smallest_difference": 250, "better": "higher",
         "units": "dollars", "predictors": ["site"], "target": "revenue"},
        {"target": "orders", "predictors": ["site"], "notes": ""}]
    path = tmp_path / "run.json"
    run_file.write_run_file(written, path)
    targets = run_file.read_run_file(path)["objective"]["targets"]
    assert [list(target) for target in targets] == [
        ["target", "predictors", "units", "better", "smallest_difference", "spread_by",
         "notes"],
        ["target", "predictors", "notes"]]


@pytest.mark.parametrize(("key", "value", "allowed"), [
    ("better", "up", '"higher"'),
    ("better", "up", '"lower"'),
    ("better", None, '"higher"'),
    ("smallest_difference", "0.5 days", "number"),
    ("smallest_difference", True, "number"),
    ("spread_by", 7, "column"),
    ("spread_by", ["site"], "column"),
])
def test_a_target_s_new_key_of_the_wrong_type_is_refused_with_what_it_accepts(
        key: str, value: object, allowed: str) -> None:
    written = a_run_of("explore")
    written["objective"]["targets"][0][key] = value
    assert problems_naming(written, f"objective.targets item 1.{key}", allowed), (
        run_file.problems_in_run_file(written))


@pytest.mark.parametrize("value", [0, -3])
def test_a_smallest_difference_of_zero_or_less_warns_and_still_runs(value: int) -> None:
    written = a_run_of("explore")
    written["objective"]["targets"][0]["smallest_difference"] = value
    assert run_file.problems_in_run_file(written) == []
    assert warnings_naming(written, "objective.targets item 1.smallest_difference")


# Locations, the levels to keep, and the text and location feature settings (D41 Q23, D48,
# D40 Q21, D41 Q24).

def test_columns_pair_each_location_s_latitude_and_longitude() -> None:
    written = a_run_of("explore")
    written["columns"]["locations"] = [
        {"name": "store", "lat": "store_lat", "lon": "store_lon"},
        {"name": "home", "lat": "home_lat", "lon": "home_lon"}]
    assert run_file.problems_in_run_file(written) == []


@pytest.mark.parametrize(("locations", "label", "allowed"), [
    ({"name": "store", "lat": "store_lat", "lon": "store_lon"}, "columns.locations", "list"),
    ([{"name": "store", "lat": "store_lat"}], "columns.locations item 1", '"lon"'),
    ([{"name": "store", "lat": "store_lat", "lon": 7}], "columns.locations item 1.lon",
     "column"),
    ([{"name": "store", "lat": "store_lat", "lon": "store_lon", "zoom": 3}],
     "columns.locations item 1", "zoom"),
])
def test_a_location_of_the_wrong_shape_is_refused_with_what_it_accepts(
        locations: object, label: str, allowed: str) -> None:
    written = a_run_of("explore")
    written["columns"]["locations"] = locations
    assert problems_naming(written, label, allowed), run_file.problems_in_run_file(written)


def test_two_locations_of_one_name_warn() -> None:
    written = a_run_of("explore")
    store = {"name": "store", "lat": "store_lat", "lon": "store_lon"}
    written["columns"]["locations"] = [store, {**store, "lat": "home_lat", "lon": "home_lon"}]
    assert run_file.problems_in_run_file(written) == []
    assert warnings_naming(written, "columns.locations", '"store"')


def test_the_levels_to_keep_are_listed_by_column() -> None:
    written = a_run_of("explore")
    written["columns"]["keep_levels"] = {"site": ["north", "south"]}
    assert run_file.problems_in_run_file(written) == []
    for wrong in (["north"], {"site": "north"}, {"site": [1, 2]}):
        written["columns"]["keep_levels"] = wrong
        assert problems_naming(written, "columns.keep_levels"), wrong


def test_more_than_seven_levels_to_keep_warns_that_the_rest_fold_into_other() -> None:
    written = a_run_of("explore")
    written["columns"]["keep_levels"] = {"site": [f"site {number}" for number in range(9)]}
    assert run_file.problems_in_run_file(written) == []
    assert warnings_naming(written, "columns.keep_levels", "7")


def test_explore_accepts_the_text_and_location_feature_settings() -> None:
    written = a_run_of("explore")
    written["columns"]["locations"] = [{"name": "store", "lat": "store_lat",
                                        "lon": "store_lon"}]
    written["columns"]["features"] = {"terms": 80, "word_pairs": ["comment"],
                                      "tfidf": ["comment"], "radius_km": 5,
                                      "location_clusters": {"store": 8}}
    assert run_file.problems_in_run_file(written) == []
    assert run_file.warnings_in_run_file(written) == []


@pytest.mark.parametrize(("features", "allowed"), [
    ({"terms": 50.5}, "whole number"),
    ({"terms": "fifty"}, "whole number"),
    ({"word_pairs": "comment"}, "list"),
    ({"tfidf": "comment"}, "list"),
    ({"radius_km": "5 km"}, "number"),
    ({"location_clusters": 8}, "store"),
    ({"location_clusters": {"store": 8.5}}, "whole number"),
])
def test_a_text_or_location_setting_of_the_wrong_type_is_refused(
        features: dict[str, object], allowed: str) -> None:
    written = a_run_of("explore")
    written["columns"]["features"] = features
    assert problems_naming(written, "columns.features", allowed), (
        run_file.problems_in_run_file(written))


@pytest.mark.parametrize(("features", "words"), [
    ({"terms": 5}, ("terms", "10", "200")),
    ({"terms": 400}, ("terms", "10", "200")),
    ({"location_clusters": {"store": 30}}, ("location_clusters", "20")),
    ({"radius_km": 0}, ("radius_km",)),
])
def test_a_text_or_location_setting_out_of_its_range_warns_and_still_runs(
        features: dict[str, object], words: tuple[str, ...]) -> None:
    written = a_run_of("explore")
    written["columns"]["locations"] = [{"name": "store", "lat": "store_lat",
                                        "lon": "store_lon"}]
    written["columns"]["features"] = features
    assert run_file.problems_in_run_file(written) == []
    assert warnings_naming(written, "columns.features", *words)


def test_clusters_named_for_a_location_the_run_file_doesn_t_pair_warn() -> None:
    written = a_run_of("explore")
    written["columns"]["features"] = {"location_clusters": {"store": 8}}
    assert run_file.problems_in_run_file(written) == []
    assert warnings_naming(written, "location_clusters", '"store"', "columns.locations")


# `suite.add`'s capability name (D35 Q1).

def test_suite_add_names_a_capability_with_either_limit_empty_and_an_optional_target() -> None:
    written = a_run_of("explore")
    written["suite"]["add"] = ["capability:width:9.5:10.5", "capability:width:9.5:10.5:10",
                               "capability:delivery_days::5", "capability:yield:0.9:",
                               "capability:delivery_days::5:2"]
    assert run_file.problems_in_run_file(written) == []
    assert "capability" in run_file.SUITE_ADD_ARGUMENTS


@pytest.mark.parametrize("name", [
    "capability", "capability:", "capability:width", "capability:width:9.5",
    "capability:width::", "capability:width:low:10.5", "capability:width:9.5:high",
    "capability:width:9.5:10.5:middle", "capability:width:9.5:10.5:10:11",
    "capability::9.5:10.5",
])
def test_a_capability_name_that_can_t_be_read_is_refused_with_its_form(name: str) -> None:
    written = a_run_of("explore")
    written["suite"]["add"] = [name]
    [problem] = run_file.problems_in_run_file(written)
    assert all(word in problem for word in ("suite.add", name,
                                            "capability:<column>:<LSL>:<USL>[:<target>]"))


def test_a_lower_limit_above_the_upper_warns_and_still_runs() -> None:
    written = a_run_of("explore")
    written["suite"]["add"] = ["capability:width:10.5:9.5"]
    assert run_file.problems_in_run_file(written) == []
    assert warnings_naming(written, "suite.add", "capability:width:10.5:9.5")


def test_hash_of_file_hashes_a_files_bytes_or_none_when_gone(tmp_path: Path) -> None:
    path = tmp_path / "arrays.npz"
    path.write_bytes(b"x" * 100_000)
    assert run_file.hash_of_file(path) == hashlib.sha256(b"x" * 100_000).hexdigest()
    assert run_file.hash_of_file(tmp_path / "gone.npz") is None


def test_shared_names_have_one_import_route() -> None:
    """`runs_of`, `RunFolder` and the file hash come from run_file, `CITED` from report_pages,
    and no module re-exports them."""
    homes = {"runs_of": "run_file", "RunFolder": "run_file", "hash_of_file": "run_file",
             "CITED": "report_pages"}
    folder = Path(run_file.__file__).parent
    routes = set()
    for path in folder.rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        assert "_sha256_of_file" not in source, path.name
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.ImportFrom):
                routes.update((path.name, node.module, alias.name, alias.asname)
                              for alias in node.names if alias.name in homes)
            if (isinstance(node, ast.Attribute) and node.attr in homes
                    and isinstance(node.value, ast.Name)
                    and node.value.id != homes[node.attr]):
                routes.add((path.name, node.value.id, node.attr, None))
    stray = {route for route in routes if route[1] != homes[route[2]] or route[3] is not None}
    assert not stray
    standards = (folder.parent / "docs" / "agents" / "standards.md").read_text(encoding="utf-8")
    assert "`run.runs_of`" not in standards


def test_whole_population_is_describe_s_choice_of_the_whole_eligible_population() -> None:
    describe = run_file.starting_run_file("describe")
    assert run_file.whole_population(describe) is False
    describe["analysis"]["describe"] = "whole_population"
    assert run_file.whole_population(describe) is True
    explore = run_file.starting_run_file("explore")
    explore["analysis"]["describe"] = "whole_population"
    assert run_file.whole_population(explore) is False


def _reads_a_choice(node: ast.AST) -> bool:
    """Whether `node` reads the `explore` or `describe` choice, by index or with `.get`."""
    if isinstance(node, ast.Subscript):
        key = node.slice
    elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
          and node.func.attr == "get" and node.args):
        key = node.args[0]
    else:
        return False
    return isinstance(key, ast.Constant) and key.value in ("explore", "describe")


def _scope_breaks_of(name: str, tree: ast.Module) -> list[tuple[str, int, str]]:
    """Where a Toolbox file other than run_file.py decides a run's scope by hand: reads the
    Run file's `analysis` with `.get`, compares its `explore` or `describe` choice, names
    `whole_population` or `"feature:"`, or writes a population's wording."""
    found = []
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "get" and node.args
                and isinstance(node.args[0], ast.Constant)
                and node.args[0].value == "analysis"):
            found.append((name, node.lineno, "analysis read with get"))
        if name == "run_file.py":
            continue
        if isinstance(node, ast.Compare) and any(
                _reads_a_choice(part) for part in ast.walk(node)):
            found.append((name, node.lineno, "analysis choice compared"))
        if (isinstance(node, ast.Constant)
                and node.value in ("whole_population", "whole eligible population")):
            found.append((name, node.lineno, node.value))
        if (isinstance(node, ast.Constant) and node.value == "feature:"
                and name != "steps_explore_features.py"):
            found.append((name, node.lineno, node.value))
        if (isinstance(node, ast.Constant) and node.value in PART_NAMES
                and name in ("run_plan.py", "report_exposure.py")):
            found.append((name, node.lineno, "a part named by hand"))
    return found


PART_NAMES = ("training", "validation", "confirmation")


def test_a_run_s_scope_is_decided_in_one_place() -> None:
    """Whole population and EDA only are read from the Run file by run_file.py alone, its
    `analysis` by direct indexing, the population's wording written once, the feature
    Proposal's prefix and the Split's part names each named by their own module."""
    found = [brk for name, tree in toolbox_trees() for brk in _scope_breaks_of(name, tree)]
    wordings = {name for name, tree in toolbox_trees() for node in code_strings_of(tree)
                if node.value == "eligible Training rows"}

    assert found == []
    assert len(wordings) <= 1


def test_eda_only_is_read_in_one_place_beside_the_run_file() -> None:
    callers = {name for name, tree in toolbox_trees() for node in ast.walk(tree)
               if isinstance(node, ast.Name) and node.id == "eda_only"
               and name != "run_file.py"}

    assert len(callers) <= 1, sorted(callers)


def test_the_run_folder_pattern_and_a_file_s_hash_are_each_read_from_run_file_alone() -> None:
    # No module passes RUN_FOLDER_PATTERN on as its own name, and no other module hashes a
    # file's bytes: each reader imports them from run_file.
    from eda_helper import run

    assert not hasattr(workflows, "RUN_FOLDER_PATTERN")
    assert not hasattr(run, "RUN_FOLDER_PATTERN")
    trees = dict(toolbox_trees())
    hashing = [node.lineno for node in ast.walk(trees["predictions.py"])
               if isinstance(node, ast.Attribute) and node.attr == "file_digest"]
    assert hashing == []


def test_the_run_file_s_help_says_what_empty_topic_lists_do() -> None:
    # Ticket 11, stop 3: an empty `topics` publishes no Topic pages; an empty `export_topics`
    # is refused, said as a requirement, not a description.
    help_text = " ".join(run_file.__doc__.split())
    assert "An empty list selects none" not in help_text
    assert "selects no Topic" not in help_text
    assert re.search(r"empty `topics` list publishes no Topic pages", help_text), help_text
    assert re.search(r"empty `export_topics` list is refused", help_text), help_text


def test_a_model_curve_refused_on_training_alone_says_what_full_explore_is() -> None:
    # Ticket 11, stop 7: name the choice that makes a full Explore run, one that is not
    # EDA-only.
    content = {"workflow": "explore", "analysis": {"explore": "eda"}}
    with pytest.raises(Refused) as refused:
        run_file.refuse_beyond_training(content, run_file.MODEL_GRAPH_KIND, ["training"])
    message = str(refused.value)
    assert "full Explore" not in message
    assert "`analysis.explore`" in message or "EDA-only" in message, message


# --- A model's preparation, and a pair of straightened columns (0.6 build ticket 42) ----------


def test_a_model_that_scaling_changes_can_be_pinned_to_a_preparation() -> None:
    written = a_run_file()
    before = run_file.problems_in_run_file(written)
    for option in ("as_is", "straightened"):
        written["suite"]["pin"] = {model: {"preparation": option} for model in (
            "ols", "logit", "quantile_median", "elastic_net", "linear_svm", "linear_svr",
            "knn")}
        assert run_file.problems_in_run_file(written) == before


@pytest.mark.parametrize("model", ["gradient_boosting", "shallow_tree", "random_forest",
                                   "robust_regression", "poisson"])
def test_a_model_that_has_no_other_preparation_is_not_pinned_to_one(model: str) -> None:
    written = a_run_file()
    before = run_file.problems_in_run_file(written)
    written["suite"]["pin"] = {model: {"preparation": "straightened"}}
    (problem,) = [found for found in run_file.problems_in_run_file(written)
                  if found not in before]
    assert f"suite.pin.{model}.preparation" in problem and '"straightened"' in problem
    assert f"{model} has no preparation to choose" in problem
    assert '"ols", "logit", "quantile_median", "elastic_net", "linear_svm", "linear_svr" and ' \
           '"knn"' in problem, "the models that have one"
    assert "A tree has none" in problem and "same rows" in problem, "and why a tree has none"


def test_an_unknown_preparation_of_a_model_that_has_one_is_told_its_two_options() -> None:
    written = a_run_file()
    before = run_file.problems_in_run_file(written)
    written["suite"]["pin"] = {"ols": {"preparation": "normalized"}}
    (problem,) = [found for found in run_file.problems_in_run_file(written)
                  if found not in before]
    assert problem == ('suite.pin.ols.preparation: choose one of "as_is" or "straightened". '
                       'Found "normalized".')
