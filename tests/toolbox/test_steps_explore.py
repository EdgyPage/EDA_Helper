"""explore's steps, `eda_helper/steps_explore.py` (build ticket 41), run through the runner
(ticket 37) as a person runs them: `go`, then `accept_all` or `decide`, then `go` again, until
the Report is written.

Most tests read one explore run of the example Study (`eh.example_study`), prepared to its Clean
dataset and then explored with three Targets (a number, a yes/no and an ordered category), at a
tenth of the example's orders fitting SMALL_SUITE (`explored`): `explore_walks.walked_example`,
walked once and shared with test_report_explore. explore's Report is ticket 45's, so each run
here writes a stub Report in its place, which keeps every step's result for the tests to read.
The suite's bootstraps draw `RESAMPLES` resamples here rather than 2,000; the steps are the real
ones. One test explores three years of small synthetic orders, where a Lead's persistence can be
tested on the Confirmation part.

The tests of other walks are in files of their own, so pytest-xdist (`--dist loadscope`) runs
each walk on its own worker: the full example's (`test_steps_explore_full.py`,
`test_steps_explore_quantiles.py`, `test_steps_explore_best_run.py`), the planted Markov
blankets' (`test_steps_explore_blanket.py`), and the small runs of the drift, rote features and
interactions, and guided search tests (`test_steps_explore_drift.py`,
`test_steps_explore_features.py`, `test_steps_explore_search.py`,
`test_steps_explore_search_lists.py`). The lines a run records and prints inside a long step are
`test_steps_explore_progress.py`'s, which reads this file's walk.
"""

from __future__ import annotations

import contextlib
import csv
import dataclasses
import hashlib
import io
import json
import re
import shutil
import sys
import warnings
from collections.abc import Callable, Iterator
from functools import cache
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
from eda_helper import augmentation
from eda_helper import cache as column_cache
from eda_helper import (clean_dataset, collinearity, graph_data, intervals, leads, model_cards,
                        predictions, run_file, steps_explore_model_details,
                        steps_explore_model_intervals, steps_explore_model_leaderboards)
from eda_helper import (conformal, report, report_explore, report_explore_confirmation,
                        report_explore_grid, segments, steps_explore_interactions,
                        steps_explore_model_sizes, steps_explore_pruning)
from eda_helper import (steps_explore, steps_explore_confirmation, steps_explore_dataset,
                        steps_explore_distributions, steps_explore_grid,
                        steps_explore_model_rows, steps_explore_models, steps_explore_search,
                        steps_explore_segments, suite_models, understanding)
from eda_helper import read, streamed_fits, wording, workflows
from eda_helper.artifacts import artifact_id_of, artifact_of, id_name_of
from eda_helper.clean_dataset import open_clean_dataset
from eda_helper.missing_data import MEAN_DIFFERENCE, MissingDifference
from eda_helper.records import (ArtifactData, Claim, LedgerEntry, ModelToWrite, Proposal,
                                StepInputs, StepResult)
from eda_helper.refusals import Refused
from eda_helper.run import Run, step_fingerprints_of
from eda_helper.text import number_text

import report_checks
import scaling
from test_run_plan import explore_run_file, prepare_run_file, write_clean_dataset
from test_run_summary import recorded_lines, stated_work_not_counted
from test_suite_models import SETS as MODEL_SETS
from test_suite_models import many_predictor_rows, million_row_columns, planted_columns
from explore_walks import (ACCEPTED, decide_warned, edit_run_file, Explored, explored_example,
                           fewer_resamples, go_to_the_end, GREATER, HYPOTHESES, HYPOTHESIS,
                           NARROWED, narrowed_run_file, new_explore_run, opened_run, OTHER_WAY,
                           packet_files, prepared_study, printed_by, read_content,
                           stub_report_in_place, TARGETS, TWO_SIDED_ONLY)


def packet_table(path: Path) -> pd.DataFrame:
    """A Data packet table, its columns as true/false or numbers where every filled cell reads
    so, read with the csv module: the offline policy counts any pandas reader as a fetcher."""
    with path.open(encoding="utf-8-sig", newline="") as file:
        table = pd.DataFrame(list(csv.DictReader(file)))
    return pd.DataFrame({name: _typed_column(table[name]) for name in table.columns})


def _typed_column(column: pd.Series) -> pd.Series:
    """`column`'s text as true/false, or as numbers, where every filled cell reads so."""
    filled = column[column != ""]
    if len(filled) and filled.isin(["True", "False"]).all():
        return column.eq("True")
    numbers = pd.to_numeric(column.where(column != ""), errors="coerce")
    return numbers if numbers.notna().sum() == len(filled) else column


def test_named_anova_has_distinct_stable_ids_for_colliding_terms() -> None:
    names = ["site name", "site-name", "SITE-NAME"]
    first = pd.Categorical(np.tile(["east", "west"], 8))
    second = pd.Categorical(np.tile(["air", "air", "road", "road"], 4))
    third = pd.Categorical(np.repeat(["early", "late"], 8))
    values = {"value": np.arange(16, dtype=float) ** 2}
    values.update(dict(zip(names, [first, second, third], strict=True)))
    columns = {name: pd.Series(data, name=name) for name, data in values.items()}
    measure, category = steps_explore.MEASURE_TYPES[0], steps_explore.CATEGORY_TYPES[0]
    profile = {"target": "value", "predictors": names,
               "types": {"value": measure, **dict.fromkeys(names, category)}}
    requests = ["two_way_anova:site name:site-name", "two_way_anova:SITE-NAME:site name"]

    def by_id(requests: list[str]) -> dict[str, tuple[str, float]]:
        result = steps_explore_grid._named_tests_of(requests, profile, columns, 0.95)
        found = {}
        for artifact, entry, claim in zip(result.artifacts, result.ledger_entries,
                                           result.claims, strict=True):
            assert claim.ledger_id == entry.artifact_id == artifact.id
            assert artifact.data["p-value"] == entry.p_value
            found[artifact.id.casefold()] = (artifact.data["predictor"], entry.p_value)
        assert len(found) == 4
        return found

    assert by_id(requests) == by_id(list(reversed(requests)))


def test_missingness_ids_distinguish_normalized_predictors(
        monkeypatch: pytest.MonkeyPatch) -> None:
    names = ["site name", "site-name", "SITE-NAME", "site-name-1"]
    columns = {"value": pd.Series([1., 2.], name="value")}
    profile = {"target": "value", "target_type": steps_explore.MEASURE_TYPES[0],
               "unit_key": None, "units": "", "predictors": names}

    def ids(order: list[str]) -> dict[str, str]:
        differences = [MissingDifference(predictor=name, target="value",
                                         measure=MEAN_DIFFERENCE, estimate=1.,
                                         interval=(0.1, 1.9), p_value=0.02,
                                         rows_missing=1, rows_present=1) for name in order]
        monkeypatch.setattr(steps_explore_grid, "missing_differences",
                            lambda *args, **kwargs: differences)
        result = steps_explore_grid._missingness_of(columns, profile, 0.95)
        found = {}
        for artifact, entry, claim in zip(result.artifacts, result.ledger_entries,
                                           result.claims, strict=True):
            assert claim.ledger_id == entry.artifact_id == artifact.id
            found[entry.columns[0]] = artifact.id.casefold()
        assert len(set(found.values())) == len(names)
        return found

    assert ids(names) == ids(list(reversed(names)))


# The Targets and Predictors with 1% of their rows missing or more, whose missingness is
# measured against the Target.
MISSINGNESS_FOUND = {("order_value", "distance_km"), ("late", "distance_km_log")}


# Each stop of the explore run, in order: the Run plan, then the pruning Proposals.
STOPS = ["Step 1 of 9: Propose the Run plan", "Step 6 of 9: Measure how much the Predictors",
         "Step 7 of 9: Fit the models"]


@pytest.fixture(scope="module")
def explored(tmp_path_factory: pytest.TempPathFactory) -> Explored:
    """The same explore run of a smaller example (`prepared_small_example`) fitting only
    SMALL_SUITE: for the tests that read the run's shape (its stops, files, ids and wording),
    not what it finds."""
    return explored_example(tmp_path_factory, tmp_path_factory.mktemp("example-small"),
                            small=True)


# --- The Run plan gates the suite, and the pruning waits on its Decision ----------------------


def test_go_stops_at_the_run_plan_then_at_pruning_then_at_the_models_then_runs_to_the_end(
        explored: Explored) -> None:
    assert len(explored.printed) == 4
    for printed, stop in zip(explored.printed, STOPS, strict=False):
        assert stop in printed
        assert "the run waits here for your Decision" in printed
    assert "Step 2 of 9" not in explored.printed[0]
    assert "Step 7 of 9" not in explored.printed[1]
    assert "Step 8 of 9" not in explored.printed[2]
    assert "The run is done" in explored.printed[3]
    entry = report_checks.report_path(explored.run_folder)
    assert entry.name == "overview.html"
    assert report_checks.STUB_REPORT in entry.read_text(encoding="utf-8")


def test_nothing_of_the_suite_runs_before_the_run_plan_s_decision(tmp_path: Path) -> None:
    folder = tmp_path / "study"
    eh.new_study(folder)
    readings = np.arange(100, dtype=float)
    table = pd.DataFrame({"value": readings * 2, "reading": readings}).astype("string")
    write_clean_dataset(folder, table, {"value": {"type": "numeric"},
                                        "reading": {"type": "numeric"}}, unit_key=None)
    run = new_explore_run(folder, {"value": ["reading"]})

    assert "the run waits here for your Decision" in printed_by(run.go)
    first_stop = packet_files(run._folder)
    assert "table/run-plan.csv" in first_stop
    blanket_files = {
        "table/markov-blanket-value.csv", "record/markov-blanket-source-value.json"}
    assert blanket_files <= set(first_stop)
    log_files = {"run-log.csv", "run-log-actions.csv"}
    assert log_files <= set(first_stop)
    assert all(path.startswith("table/run-plan") or path in blanket_files | log_files
               for path in first_stop), first_stop


def test_the_models_wait_for_the_pruning_decision(explored: Explored) -> None:
    second_stop = explored.packet_at_stops[1]
    assert any(path.startswith("table/collinearity-order_value") for path in second_stop)
    assert not any(path.startswith("table/model-scores") for path in second_stop)
    proposals = [p for p in read_content(explored.run_folder)["proposals"]
                 if p["step"] == "collinearity_and_pruning"]
    pruning = [p for p in proposals if p["id"].startswith("prune:order_value:")]
    assert len(pruning) == 1
    assert set(pruning[0]["columns"]) == {"distance_km", "travel_minutes", "fuel_cost"}


def test_segments_and_the_confirmation_part_wait_for_the_model_decisions(
        explored: Explored) -> None:
    # 0.2 ticket 19, Q8: a model Proposal answered after the Confirmation part was opened would
    # open it a second time, so the models step is a Decision.
    third_stop = explored.packet_at_stops[2]
    assert any(path.startswith("table/model-scores") for path in third_stop)
    assert not any(path.startswith(("table/segments", "table/confirmation-scores"))
                   for path in third_stop)
    proposals = [p["id"] for p in read_content(explored.run_folder)["proposals"]
                 if p["step"] == "models"]
    assert "model:order_value:gamma_regression" in proposals
    # accept_all accepted it at that stop, so the models step ran again and fitted it.
    scores = artifact(explored, "table:model-scores-order_value").data
    assert "gamma_regression (full)" in set(scores["model"])


def test_the_pruned_models_leave_out_what_the_accepted_pruning_drops(
        explored: Explored) -> None:
    proposal = [p for p in read_content(explored.run_folder)["proposals"]
                if p["id"].startswith("prune:order_value:")][0]
    setup = artifact(explored, "profile:models-order_value").data
    sets = setup["predictor_sets"]
    original = TARGETS["order_value"]
    dropped_sources = set(proposal["change"]["drop"])
    assert [name for name in sets["full"] if name in original] == original
    assert [name for name in sets["pruned"] if name in original] == [
        name for name in original if name not in dropped_sources]
    for feature in setup["features"]:
        if dropped_sources.intersection(feature["sources"]):
            assert not set(feature["names"]).intersection(sets["pruned"])
    scores = artifact(explored, "table:model-scores-order_value").data
    assert {"ols (full)", "ols (pruned)"} <= set(scores["model"])
    dropped = [entry for entry in explored.results["models"].lineage_entries
               if entry.decision_id == proposal["id"]]
    assert {entry.column for entry in dropped} == set(proposal["columns"])
    assert all(entry.accepted_in_bulk for entry in dropped)


# --- Every Target x Predictor pair, and the declared hypothesis ------------------------------


def test_every_target_and_predictor_pair_is_in_the_test_ledger(explored: Explored) -> None:
    ledger = explored.results["predictors_against_targets"].ledger_entries
    for target, predictors in TARGETS.items():
        for predictor in predictors:
            assert any(entry.target == target and entry.columns == [predictor]
                       for entry in ledger), (target, predictor)


def missingness_entries(explored: Explored) -> dict[tuple[str, str], LedgerEntry]:
    """The Test ledger's entry for each Target's difference where a Predictor is missing, by
    Target and Predictor."""
    ledger = explored.results["predictors_against_targets"].ledger_entries
    found = {}
    for entry in ledger:
        if entry.artifact_id is not None and entry.columns and entry.artifact_id == (
                artifact_id_of("test:missingness", entry.target, entry.columns[0])):
            found[(entry.target, entry.columns[0])] = entry
    return found


def analysis_rows(explored: Explored, names: list[str]) -> pd.DataFrame:
    """The columns `names` on the Clean dataset's eligible Training rows."""
    (clean_folder,) = explored.study_folder.glob("clean-*")
    columns = open_clean_dataset(clean_folder)
    kept = clean_dataset.eligible_part_rows(columns, "training")
    return pd.DataFrame({name: columns[name][kept].reset_index(drop=True) for name in names})


def test_each_predictor_missing_on_1_percent_of_rows_or_more_gets_the_target_s_difference(
        explored: Explored) -> None:
    """The example plants missing values at random: distance_km (and the log made from it)
    misses 2% of its rows, every other Predictor under 1%."""
    assert set(missingness_entries(explored)) == MISSINGNESS_FOUND


def test_a_number_target_s_finding_is_its_mean_difference_with_an_interval(
        explored: Explored) -> None:
    entry = missingness_entries(explored)[("order_value", "distance_km")]
    rows = analysis_rows(explored, ["order_value", "distance_km"])
    rows = rows[rows["order_value"].notna()]
    missing = rows["distance_km"].isna()
    values = rows["order_value"]
    assert entry.estimate == pytest.approx(values[missing].mean() - values[~missing].mean(),
                                           rel=1e-9)
    assert entry.n == len(rows)
    assert entry.interval is not None and entry.interval[0] < entry.interval[1]


def test_a_yes_no_target_s_finding_is_its_difference_in_rate_in_points(
        explored: Explored) -> None:
    entry = missingness_entries(explored)[("late", "distance_km_log")]
    rows = analysis_rows(explored, ["late", "distance_km_log"])
    rows = rows[rows["late"].notna()]
    late = rows["late"].astype(bool)
    missing = rows["distance_km_log"].isna()
    assert entry.estimate == pytest.approx(
        100 * (late[missing].mean() - late[~missing].mean()), rel=1e-9)
    assert entry.n == len(rows)
    assert entry.interval is not None and entry.interval[0] < entry.interval[1]


def test_each_finding_counts_in_its_target_s_exploratory_family(explored: Explored) -> None:
    """Benjamini-Hochberg over the grid's tests of the Target and its missingness findings
    together: each finding raises the count every adjusted p-value is adjusted over."""
    ledger = explored.results["predictors_against_targets"].ledger_entries
    found = missingness_entries(explored)
    assert set(found) == MISSINGNESS_FOUND
    for target, _ in found:
        family = [entry for entry in ledger if entry.target == target
                  and entry.family == "exploratory" and entry.adjusted_p_value is not None]
        assert [key for key, entry in found.items() if key[0] == target and entry in family]
        adjusted = intervals.benjamini_hochberg_adjusted([entry.p_value for entry in family])
        assert [entry.adjusted_p_value for entry in family] == pytest.approx(adjusted), target


def test_each_finding_is_an_exploratory_claim_citing_its_artifact(explored: Explored) -> None:
    result = explored.results["predictors_against_targets"]
    made = {item.id for item in result.artifacts}
    found = missingness_entries(explored)
    assert set(found) == MISSINGNESS_FOUND
    for (target, predictor), entry in found.items():
        assert entry.artifact_id in made
        (claim,) = [claim for claim in result.claims if entry.artifact_id in claim.citations]
        assert not claim.primary
        assert claim.target == target
        assert claim.text.startswith(f"Rows missing {predictor} ")
        assert (claim.estimate, claim.interval) == (entry.estimate, entry.interval)
        assert claim.n == entry.n


def test_a_declared_hypothesis_is_primary_with_holm_and_the_rest_exploratory(
        explored: Explored) -> None:
    result = explored.results["predictors_against_targets"]
    declared = [entry for entry in result.ledger_entries if entry.family == "declared"]
    assert declared
    assert {(entry.target, entry.columns[0]) for entry in declared} == {
        (hypothesis["target"], hypothesis["predictors"][0]) for hypothesis in HYPOTHESES}
    assert [entry for entry in declared if entry.adjusted_p_value is not None]
    primary = [claim for claim in result.claims if claim.primary]
    assert len(primary) == len(HYPOTHESES)
    for hypothesis in HYPOTHESES:
        assert [claim for claim in primary if hypothesis["claim"] in claim.text], hypothesis
    for target in ("order_value", "late"):
        assert f"table:tests-ranked-{target}-declared" in artifact_ids(explored)


def _declared_claim(explored: Explored, hypothesis: dict[str, object]) -> Claim:
    """The primary claim that answers `hypothesis`."""
    (claim,) = [claim for claim in explored.results["predictors_against_targets"].claims
                if f'Declared before the run as: "{hypothesis['claim']}"' in claim.text]
    assert claim.primary
    return claim


def test_a_declared_direction_the_data_bear_out_is_claimed_one_sided(
        explored: Explored) -> None:
    text = _declared_claim(explored, GREATER).text
    assert "at least" in text and "higher" in text, text
    assert "(95% lower bound, one-sided as declared; n = " in text, text


def test_an_estimate_the_other_way_from_the_declared_one_is_said_so(explored: Explored) -> None:
    text = _declared_claim(explored, OTHER_WAY).text
    assert "went the other way from the one declared" in text, text


def test_a_declared_direction_with_no_one_sided_form_warns_it_is_tested_two_sided(
        explored: Explored) -> None:
    assert "tested two-sided" in _declared_claim(explored, TWO_SIDED_ONLY).text


def test_a_two_sided_hypothesis_and_every_exploratory_test_stay_two_sided(
        explored: Explored) -> None:
    result = explored.results["predictors_against_targets"]
    assert "one-sided" not in _declared_claim(explored, HYPOTHESIS).text
    for claim in result.claims:
        if not claim.primary:
            assert "one-sided" not in claim.text, claim.text
    for entry in result.ledger_entries:
        if entry.family == "exploratory":
            assert "one-sided" not in entry.note, entry
            assert entry.interval is None or all(np.isfinite(entry.interval)), entry


def test_a_one_sided_p_value_takes_holm_s_adjustment_with_the_other_declared_tests(
        explored: Explored) -> None:
    result = explored.results["predictors_against_targets"]
    ranking = artifact(explored, "table:tests-ranked-order_value-declared").data
    tested = ranking["p-value"].notna()
    assert ranking.loc[tested, "adjusted p-value"].to_list() == pytest.approx(
        intervals.holm_adjusted(ranking.loc[tested, "p-value"].to_list()))
    (items_p,) = ranking.loc[ranking["predictor"] == "items", "p-value"]
    one_sided = [entry for entry in result.ledger_entries
                 if entry.family == "declared" and entry.columns == ["items"]
                 and "one-sided" in entry.note]
    assert one_sided
    assert items_p in [entry.p_value for entry in one_sided]
    for entry in one_sided:
        assert "greater" in entry.note, entry


def test_the_named_tests_run_where_the_run_file_names_them(explored: Explored) -> None:
    ledger = explored.results["predictors_against_targets"].ledger_entries
    methods = {(entry.method, entry.target) for entry in ledger}
    assert ("one_proportion", "late") in methods
    assert ("two_way_anova", "order_value") in methods
    assert ("two_way_anova", "late") not in methods, "a yes/no Target takes no two-way ANOVA"


def test_the_association_matrix_measures_each_target_with_its_predictors(
        explored: Explored) -> None:
    matrix = artifact(explored, "table:associations-order_value").data
    assert {"order_value", *TARGETS["order_value"]} == set(matrix["first"]) | set(
        matrix["second"])


# --- Distributions and control charts ---------------------------------------------------------


def test_each_measure_is_fitted_before_and_after_its_transform_on_one_sample(
        explored: Explored) -> None:
    ids = artifact_ids(explored)
    assert "table:fits-late-distance_km_log" in ids
    assert "table:fits-late-distance_km" in ids, "the column its transform was made from"
    samples = explored.results["distributions"].samples
    assert samples
    assert all(sample.seed == steps_explore.SEED for sample in samples)


def test_box_plots_per_level_and_quantiles_are_shown(explored: Explored) -> None:
    boxes = artifact(explored, "table:box-order_value-site").data
    assert set(boxes["level"]) == {"north", "south", "east", "west", "central", "harbour"}
    assert {"n", "minimum", "lower quartile", "median", "upper quartile", "maximum"} <= set(
        boxes.columns)
    quantiles = artifact(explored, "table:quantiles-order_value").data
    assert "order_value" in set(quantiles["column"])


def test_each_target_with_a_date_gets_a_weekly_control_chart(explored: Explored) -> None:
    charted = artifact(explored, "table:control-chart-order_value")
    chart = charted.data
    # Two years of weeks, less the Confirmation part's.
    assert 60 <= len(chart) <= 106
    # Each week's mean keeps the real rows behind it, and the rows with no value are said.
    assert int(chart["rows"].sum()) == charted.n
    assert {"rows_missing", "notes"} <= set(chart.columns)
    assert "left out" in charted.caption
    # Each week is named by the Monday it starts on.
    assert (pd.to_datetime(chart["week"]).dt.day_of_week == 0).all()
    assert "the week's mean (for yes/no, its share of yes) as one point" in charted.caption
    assert "western_electric_2" in chart.columns
    assert "table:control-chart-order_value-distance_km" in artifact_ids(explored), (
        "named in suite.add")


# --- Models, Segments, Leads and the Confirmation part ----------------------------------------


def test_the_models_are_scored_on_the_validation_part_with_their_checks(
        explored: Explored) -> None:
    scores = artifact(explored, "table:model-scores-late").data
    assert "naive_bayes (full)" in set(scores["model"]), "named in suite.add"
    assert "table:model-checks-order_value" in artifact_ids(explored)
    best = artifact(explored, "table:best-models-order_value").data
    assert not best["best_model"].str.startswith("quantile_p90").any(), (
        "the 90th-percentile model misses the middle on purpose, so it isn't compared")
    assert not [name for name in artifact_ids(explored)
                if name.startswith("table:segments-order_value-quantile_p90")]
    samples = explored.results["models"].samples
    assert samples


def test_a_target_of_several_classes_gets_a_best_model_for_each_class(
        explored: Explored) -> None:
    ids = artifact_ids(explored)
    for level in ("Low", "Medium", "High"):
        assert f"table:best-models-priority-{level}" in ids


def test_the_planted_lead_at_harbour_appears(explored: Explored) -> None:
    found = artifact(explored, "table:leads-order_value").data
    assert any("harbour" in segment for segment in found["segment"])
    harbour = found[found["segment"].str.contains("harbour")].iloc[0]
    assert "for qualitative research, not a finding" in harbour["sentence"]
    assert "persistence_not_testable" in harbour["not_passed"]
    assert leads.GAP_CLOSED_WORDS in artifact(explored, "table:leads-order_value").caption


def test_a_target_s_named_units_are_written_where_its_misses_and_effects_are(
        explored: Explored) -> None:
    found = artifact(explored, "table:leads-order_value").data
    assert all(" dollars" in sentence for sentence in found["sentence"])
    assert not any("order_value's units" in sentence for sentence in found["sentence"])
    claims = [claim for claim in explored.results["predictors_against_targets"].claims
              if claim.target == "order_value" and claim.effect_in_units is not None]
    assert claims and all(claim.units == "dollars" for claim in claims)
    # A two-sided claim gives its interval; a one-sided one, its bound.
    assert all(re.search(r" dollars (higher |lower )?\(95% (interval|lower bound|upper bound)",
                         claim.text) for claim in claims)
    late = [claim for claim in explored.results["predictors_against_targets"].claims
            if claim.target == "late"]
    assert not any("dollars" in claim.text for claim in late)


# --- The detectable difference in the grid's not-detected claims ------------------------------


# The clause every not-detected claim carries, after its detectable difference in the Target's
# units: "With these rows, a difference of 0.6 days or more would have been found 80% of the
# time; a smaller one could be missed."
DETECTABLE_CLAUSE = re.compile(
    r"With these rows, a difference of (\S+)(?: ([a-z ]+?))? or more would have been found "
    r"80% of the time; a smaller one could be missed\.")


def _is_not_detected(claim: Claim) -> bool:
    """Whether a grid claim in the Target's units has an interval holding 0."""
    if claim.effect_in_units is None or claim.interval is None:
        return False
    low, high = claim.interval
    return low <= 0 <= high


def _detectable_in(claim: Claim) -> tuple[float, str]:
    """The detectable difference a claim's clause writes, and the units after it."""
    found = DETECTABLE_CLAUSE.search(claim.text)
    assert found is not None, claim.text
    return float(found.group(1).replace(",", "").replace("\N{MINUS SIGN}", "-")), (
        found.group(2) or "")


def detectable_grid_inputs(folder: Path, *, smallest: float | None = None,
                           hypotheses: list[dict[str, object]] | None = None) -> StepInputs:
    """The grid's inputs over synthetic rows: a Target in days with no link to site or amount
    and a strong one to signal, `smallest` the smallest difference the Objective says
    matters, where given, and the declared `hypotheses`."""
    table = _rote_feature_rows(240, 0)
    rng = np.random.default_rng(13)
    table["value"] = rng.normal(10.0, 1.0, len(table))
    table["signal"] = table["value"] + rng.normal(0.0, 0.5, len(table))
    inputs = _rote_feature_inputs(folder, table, ["site", "amount", "signal"])
    content = json.loads(json.dumps(inputs.run_file))
    (entry,) = content["objective"]["targets"]
    entry["units"] = "days"
    if smallest is not None:
        entry["smallest_difference"] = smallest
    content["objective"]["hypotheses"] = hypotheses or []
    inputs = dataclasses.replace(inputs, run_file=content)
    earlier = dict(inputs.earlier)
    earlier[steps_explore.STEP_TWO] = steps_explore_dataset.clean_dataset_and_objective(inputs)
    return dataclasses.replace(inputs, earlier=earlier)


def detectable_grid_of(folder: Path, **settings: object) -> StepResult:
    """The grid step's result over `detectable_grid_inputs`."""
    with fewer_resamples():
        return steps_explore_grid.predictors_against_targets(
            detectable_grid_inputs(folder, **settings))


def _grid_claims(result: StepResult) -> list[Claim]:
    """The grid's claims of value against its Predictors."""
    return [claim for claim in result.claims if claim.text.startswith("value by ")]


def test_a_not_detected_claim_says_what_difference_its_rows_would_have_found(
        tmp_path: Path) -> None:
    claims = _grid_claims(detectable_grid_of(tmp_path))
    missed = [claim for claim in claims if _is_not_detected(claim)]
    assert missed, [claim.text for claim in claims]
    for claim in missed:
        low, high = claim.interval
        detectable, units = _detectable_in(claim)
        assert detectable == pytest.approx(
            intervals.detectable_difference_of((high - low) / 2, level=0.95), rel=2e-3)
        assert units == "days"
        assert "detectable-difference" in claim.guide_entries
        assert "the smallest you said matters" not in claim.text


def test_a_detected_claim_carries_no_detectable_clause(tmp_path: Path) -> None:
    claims = _grid_claims(detectable_grid_of(tmp_path))
    (signal,) = [claim for claim in claims if claim.text.startswith("value by signal")]
    assert not _is_not_detected(signal)
    assert DETECTABLE_CLAUSE.search(signal.text) is None


def test_a_declared_hypothesis_s_detectable_difference_is_at_holm_s_level(
        tmp_path: Path) -> None:
    hypotheses = [{"target": "value", "predictors": [name], "direction": "two-sided",
                   "claim": f"Value differs by {name}.", "notes": ""}
                  for name in ("site", "amount")]
    result = detectable_grid_of(tmp_path, hypotheses=hypotheses)
    p_values = {entry.columns[0]: entry.p_value for entry in result.ledger_entries
                if entry.family == "declared" and entry.adjusted_p_value is not None}
    ordered = sorted(p_values, key=p_values.get)
    for rank, name in enumerate(ordered):
        (claim,) = [claim for claim in result.claims
                    if claim.primary and claim.text.startswith(f"value by {name}")]
        if not _is_not_detected(claim):
            continue
        low, high = claim.interval
        holm = 0.05 / (len(ordered) - rank)
        assert _detectable_in(claim)[0] == pytest.approx(
            intervals.detectable_difference_of((high - low) / 2, level=0.95, judged_at=holm),
            rel=2e-3), name


def test_a_stated_smallest_difference_adds_the_power_to_find_it_and_says_alike_within_it(
        tmp_path: Path) -> None:
    claims = _grid_claims(detectable_grid_of(tmp_path, smallest=5.0))
    missed = [claim for claim in claims if _is_not_detected(claim)]
    assert missed
    for claim in missed:
        assert DETECTABLE_CLAUSE.search(claim.text) is not None
        assert ("A difference of 5 days, the smallest you said matters, would have been "
                "found 100.0% of the time.") in claim.text
        assert "Any difference is smaller than 5 days, the smallest you said matters " in (
            claim.text)


def test_groups_are_never_called_alike_where_the_interval_reaches_past_the_stated_difference(
        tmp_path: Path) -> None:
    claims = _grid_claims(detectable_grid_of(tmp_path, smallest=0.001))
    missed = [claim for claim in claims if _is_not_detected(claim)]
    assert missed
    for claim in missed:
        assert re.search(r"A difference of 0\.001 days, the smallest you said matters, would "
                         r"have been found \d+\.\d% of the time\.", claim.text), claim.text
        assert "Any difference is smaller than" not in claim.text


def test_every_not_detected_claim_of_the_example_carries_the_detectable_clause(
        explored: Explored) -> None:
    claims = explored.results["predictors_against_targets"].claims
    missed = [claim for claim in claims if _is_not_detected(claim)]
    assert missed
    for claim in claims:
        if claim.effect_in_units is None:
            continue
        has_clause = DETECTABLE_CLAUSE.search(claim.text) is not None
        assert has_clause == _is_not_detected(claim), claim.text


def test_the_confirmation_part_is_opened_once_per_target(explored: Explored) -> None:
    record = json.loads((explored.run_folder / "run-record.json").read_text(encoding="utf-8"))
    pieces = [opening["piece"] for opening in record["confirmation_openings"]]
    assert sorted(pieces) == sorted(TARGETS)
    scores = artifact(explored, "table:confirmation-scores-order_value")
    # A step can't count the runner's openings, so it claims none: the Report says them.
    assert "opened once for" not in scores.caption
    assert steps_explore_confirmation.OPENINGS_SENTENCE in scores.caption
    assert set(scores.data["model"]) >= {"baseline (full)"}
    claims = [claim for claim in explored.results["confirmation"].claims
              if "skill-against-baseline" in claim.guide_entries]
    assert claims
    for claim in claims:
        assert claim.text.startswith("On the Confirmation part, ")
        assert "opened once" not in claim.text
        assert claim.guide_entries == ["skill-against-baseline", "unit-resampled-interval"]


def test_a_chosen_model_s_confirmation_score_is_checked_there_never_primary(
        explored: Explored) -> None:
    # The run chose these models itself, on the Validation part; only a hypothesis the
    # Objective declared before the run can be primary.
    claims = [claim for claim in explored.results["confirmation"].claims
              if "skill-against-baseline" in claim.guide_entries]
    assert claims
    assert not any(claim.primary for claim in claims)
    assert all(claim.checked_on_confirmation for claim in claims)


# --- A time-to-event Target's grid: the levels compared (the user's answers of 2026-12-09) ----
#
# Q12: the restricted mean difference and the hazard ratio compare the best and the worst
# levels by the Target's `better`, and warn where the horizon passes a group's last day,
# since no Unit of that group is followed past it. Q20: the restricted mean is "on average".

# Each region's mean days from order to shipping: fast is the quickest, slow the slowest.
SHIP_DAYS = {"fast": 10.0, "middle": 20.0, "slow": 40.0}
# The longest wait drawn, short of the restricted mean's horizon of 365 days.
LONGEST_WAIT = 300


def time_to_event_grid_of(folder: Path, *, better: str | None,
                          followed_past_the_horizon: bool = False) -> StepResult:
    """The grid step's result over synthetic orders whose Target is the time from order to
    shipping, by region (SHIP_DAYS, exponential waits), its `better` as given. Each region's
    last day falls short of the restricted mean's horizon, unless
    `followed_past_the_horizon`, where every wait is 20 times as long, so every region is
    followed past it."""
    table = _rote_feature_rows(240, 0)
    rng = np.random.default_rng(29)
    table["region"] = rng.choice(list(SHIP_DAYS), len(table))
    means = table["region"].map(SHIP_DAYS).to_numpy(float)
    if followed_past_the_horizon:
        days = np.ceil(rng.exponential(20 * means))
    else:
        days = np.minimum(np.ceil(rng.exponential(means)), LONGEST_WAIT)
    ordered = pd.to_datetime(table["order_date"])
    table["ship_date"] = (ordered + pd.to_timedelta(days, unit="D")).dt.strftime("%Y-%m-%d")
    inputs = _rote_feature_inputs(folder, table, ["region"], kinds={"region": "categorical"})
    content = json.loads(json.dumps(inputs.run_file))
    (entry,) = content["objective"]["targets"]
    entry["target"] = {"start": "order_date", "end": "ship_date"}
    entry["predictors"] = ["region"]
    if better is not None:
        entry["better"] = better
    inputs = dataclasses.replace(inputs, run_file=content)
    earlier = dict(inputs.earlier)
    earlier[steps_explore.STEP_TWO] = steps_explore_dataset.clean_dataset_and_objective(inputs)
    with fewer_resamples():
        return steps_explore_grid.predictors_against_targets(
            dataclasses.replace(inputs, earlier=earlier))


def _region_claim(result: StepResult) -> str:
    (claim,) = [claim for claim in result.claims if claim.text.startswith("region against ")]
    return claim.text


@pytest.mark.parametrize(("better", "best", "worst"),
                         [("lower", "fast", "slow"), ("higher", "slow", "fast")])
def test_a_time_to_event_grid_compares_the_best_and_worst_levels_by_better(
        tmp_path: Path, better: str, best: str, worst: str) -> None:
    text = _region_claim(time_to_event_grid_of(tmp_path, better=better))
    assert f"hazard ratio ({best} over {worst})" in text, text
    assert f"({best} less {worst})" in text, text


def test_a_horizon_past_a_group_s_last_day_is_warned_of(tmp_path: Path) -> None:
    short = _region_claim(time_to_event_grid_of(tmp_path / "short", better="lower"))
    followed = _region_claim(time_to_event_grid_of(tmp_path / "long", better="lower",
                                                   followed_past_the_horizon=True))
    assert "last day" in short, short
    assert "last day" not in followed, followed


def test_a_time_to_event_grid_says_the_restricted_mean_is_on_average(tmp_path: Path) -> None:
    text = _region_claim(time_to_event_grid_of(tmp_path, better="lower"))
    assert "on average" in text, text


# --- The leaderboard: every model ranked per Target, and what Confirmation checks -------------


# Each view a leaderboard is ranked for: a number or yes/no Target once, and a Target of several
# classes once for each class against the rest.
LEADERBOARD_VIEWS = [("order_value", ""), ("late", ""), ("priority", "Low"),
                     ("priority", "Medium"), ("priority", "High")]


def compared_scores(explored: Explored, target: str, label: str) -> pd.DataFrame:
    """The models step's Validation scores of one view, every model compared there: all but
    the 90th-percentile quantile regression."""
    scores = artifact(explored, artifact_id_of("table:model-scores", target)).data
    return scores[(scores["class"].fillna("").astype(str) == label)
                  & ~scores["row"].isin(["quantile_p90"])]


def leaderboard(explored: Explored, target: str, label: str) -> pd.DataFrame:
    """The leaderboard of one view, every compared model best first."""
    return artifact(explored, artifact_id_of("table:leaderboard", target, label)).data


def leaderboard_size(explored: Explored) -> int:
    """How many slots the run's leaderboard shows, as its Run file says."""
    return int(read_content(explored.run_folder)["suite"]["leaderboard"])


@pytest.mark.parametrize(("target", "label"), LEADERBOARD_VIEWS)
def test_each_view_s_leaderboard_ranks_every_compared_model_with_its_family(
        explored: Explored, target: str, label: str) -> None:
    board = leaderboard(explored, target, label)
    scores = compared_scores(explored, target, label)
    assert sorted(board["model"]) == sorted(scores["model"]), "every candidate, in the packet"
    assert board["slot"].tolist() == list(range(1, len(board) + 1))
    row_of = dict(zip(scores["model"], scores["row"], strict=True))
    assert board["family"].tolist() == [suite_models.model_row(row_of[model]).family
                                        for model in board["model"]]
    measure = "median_error"
    if target != "order_value":
        measure = "auc"
    assert {measure, f"{measure}_low", f"{measure}_high", "tied_with_winner", "family_best",
            "checked_on_confirmation"} <= set(board.columns)
    tables = {str(model): scores[scores["model"] == model].assign(segment="overall",
                                                                  ranked=True, note="")
              for model in scores["model"]}
    winner = segments.best_models_of(tables, yes_no=measure == "auc")["best_model"].iloc[0]
    assert board["model"].iloc[0] == winner, "chosen on the Validation part, by one rule"


@pytest.mark.parametrize("target", TARGETS)
def test_confirmation_scores_its_candidates_together_in_one_call_per_target(
        explored: Explored, target: str) -> None:
    calls = explored.confirmed[target]
    assert len(calls) == 1, "one set of resamples for every candidate of the Target"
    checked, segment_best = set(), set()
    for label in [label for name, label in LEADERBOARD_VIEWS if name == target]:
        board = leaderboard(explored, target, label)
        checked |= set(board.loc[board["checked_on_confirmation"].astype(bool), "model"])
        best = artifact(explored, artifact_id_of("table:best-models", target, label)).data
        segment_best |= set(best["best_model"])
    assert set(calls[0]) == checked | segment_best
    scored = artifact(explored, artifact_id_of("table:confirmation-scores", target)).data
    assert set(scored["model"]) >= checked
    claims = [claim for claim in explored.results["confirmation"].claims
              if claim.target == target]
    for model in checked:
        here = [claim for claim in claims
                if claim.text.startswith(f"On the Confirmation part, {model} predicts")]
        assert here, model
        assert all(claim.checked_on_confirmation and not claim.primary for claim in here)


@pytest.mark.parametrize("target", ["order_value", "late"])
def test_the_confirmation_table_marks_the_models_first_is_ranked_among(
        explored: Explored, target: str) -> None:
    """12's sweep: the overview's "comes first on the Confirmation part" ranks each
    leaderboard's picks and the baseline, while the Confirmation table beside it also lists
    models scored there only as a Segment's best, some with smaller errors; every director
    reader stopped on it. The table marks the rows compared for first place, and its caption
    says so."""
    scored = artifact(explored, artifact_id_of("table:confirmation-scores", target))
    ranked = set(scored.data.loc[scored.data["compared_for_first"].astype(bool), "model"])
    expected = set(scored.data.loc[scored.data["row"] == "baseline", "model"])
    for label in [label for name, label in LEADERBOARD_VIEWS if name == target]:
        board = leaderboard(explored, target, label)
        expected |= set(board.loc[board["checked_on_confirmation"].astype(bool), "model"])
    assert ranked == expected
    assert steps_explore_confirmation.RANKED_SENTENCE in scored.caption


def assert_confirmation_checks_the_winner_and_each_family_s_best(
        explored: Explored, target: str, label: str) -> None:
    """Confirmation checks one view's winner and each other family's best among the top
    slots, each kept model with interactions beside its plain full fit, and the best plain
    fit: no more, in the leaderboard's order."""
    board = leaderboard(explored, target, label)
    top = board[board["slot"] <= leaderboard_size(explored)]
    winner = top.iloc[0]
    others = top[top["family"] != winner["family"]].drop_duplicates("family")
    # Each kept model with interactions is also checked, beside its plain full fit, and the
    # best plain fit, so the search's gain over it is measured.
    augmented = f"({steps_explore.WITH_INTERACTIONS})"
    kept = [model for model in board["model"] if model.endswith(augmented)]
    plain = board.loc[board["plain_fit"].astype(bool), "model"].iloc[0]
    chosen = {winner["model"], *others["model"], *kept,
              *(model.replace(augmented, "(full)") for model in kept), plain}
    checked = board.loc[board["checked_on_confirmation"].astype(bool), "model"].tolist()
    assert checked == [model for model in board["model"] if model in chosen]


# The full walk's Targets are the README tutorial's, order_value and late, so its test of
# what Confirmation checks holds those; a Target of several classes is held here.
@pytest.mark.parametrize(("target", "label"), [view for view in LEADERBOARD_VIEWS
                                              if view[0] == "priority"])
def test_confirmation_checks_each_class_s_winner_and_each_other_family_s_best(
        explored: Explored, target: str, label: str) -> None:
    assert_confirmation_checks_the_winner_and_each_family_s_best(explored, target, label)


# --- Conformal prediction intervals: calibrated on Validation, checked on Confirmation ------


def confirmation_models(explored: Explored, target: str) -> set[str]:
    """The models the Confirmation step scored for `target`."""
    scored = artifact(explored, artifact_id_of("table:confirmation-scores", target)).data
    return set(scored["model"])


def confirmation_sites(explored: Explored) -> set[str]:
    """Each value of the Grouping column on the Confirmation part, as a Segment names it."""
    (clean,) = explored.study_folder.glob("clean-*")
    columns = open_clean_dataset(clean, ["site", clean_dataset.PART_COLUMN])
    part = pd.Series(columns[clean_dataset.PART_COLUMN]).astype(str)
    sites = pd.Series(columns["site"]).astype("string").fillna("missing")
    return {f"site = {site}" for site in set(sites[part == "confirmation"])}


def calibrated_by_site(explored: Explored, target: str) -> bool:
    """Assert each model's interval for `target` is calibrated on Validation at the Run
    file's coverage: one pooled row, and one row per site whose value is its own or, for a
    level under the Validation rows it needs, the pooled one. True when some level was
    calibrated alone."""
    table = artifact(explored, artifact_id_of("table:prediction-intervals", target)).data
    assert set(table["model"]) >= confirmation_models(explored, target)
    assert set(table["target_coverage"]) == {conformal.DEFAULT_COVERAGE}
    # A number Target's interval is a half width, or a calibrated widening of its fitted
    # quantile ends; a class Target's set keeps each class whose chance reaches a threshold.
    value = "half_width" if target == "order_value" else "threshold"
    some_level_alone = False
    for model, rows in table.groupby("model"):
        pooled = rows[rows["grouping_column"] == ""]
        assert len(pooled) == 1, model
        pooled_value = float(pooled[value].item())
        assert np.isfinite(pooled_value), model
        if value == "threshold":
            assert 0 <= pooled_value <= 1, model
        levels = rows[rows["grouping_column"] == "site"]
        assert not levels.empty, "Mondrian: one row per level of each Grouping column"
        small = levels["validation_rows"] < conformal.MIN_LEVEL_VALIDATION_ROWS
        assert (levels["uses_pooled"].astype(bool) == small).all(), model
        assert (levels.loc[small, value] == pooled_value).all(), model
        some_level_alone |= bool((~small).any())
    return some_level_alone


# The full walk's Targets are the README tutorial's, so its calibration test holds
# order_value and late; a Target of several classes is held here. The small example's sites
# are each under the Validation rows a level needs to be calibrated alone, so every level
# here takes the pooled threshold: that a level is calibrated alone is held by the full walk.
def test_a_class_target_s_prediction_set_is_calibrated_on_validation_by_site(
        explored: Explored) -> None:
    calibrated_by_site(explored, "priority")


@pytest.mark.parametrize("target", TARGETS)
def test_confirmation_states_each_model_s_coverage_per_segment_on_its_one_opening(
        explored: Explored, target: str) -> None:
    assert len(explored.confirmed[target]) == 1, "scored and checked on one opening"
    record = json.loads((explored.run_folder / "run-record.json").read_text(encoding="utf-8"))
    assert [opening["piece"] for opening in record["confirmation_openings"]
            ].count(target) == 1
    item = artifact(explored, artifact_id_of("table:confirmation-coverage", target))
    assert item in explored.results["confirmation"].artifacts
    coverage = item.data
    assert {"model", "segment", "rows", "measured_coverage", "lower", "upper", "promised",
            "sentence", "warning"} <= set(coverage.columns)
    assert set(coverage["model"]) == confirmation_models(explored, target)
    assert set(coverage["promised"]) == {conformal.DEFAULT_COVERAGE}
    for model, rows in coverage.groupby("model"):
        assert rows["segment"].iloc[0] == "All rows", model
        assert set(rows["segment"]) >= {"All rows"} | confirmation_sites(explored), model
        pooled = rows.iloc[0]
        assert pooled["rows"] > 0 and 0 <= pooled["measured_coverage"] <= 1, model
        assert "90.0%" in pooled["sentence"], model


def planted_coverage_study(folder: Path,
                           value: Callable[[np.ndarray, np.random.Generator], np.ndarray],
                           *, split_date: str | None, coverage: float) -> Path:
    """A one-Target explore run, run to its end, on rows whose Target `value` makes from each
    row's `amount`, with north's Confirmation rows given much larger misses, `site` the
    Grouping column and `coverage` the Run file's coverage share. Return the run's folder."""
    eh.new_study(folder)
    count = 480
    table = _rote_feature_rows(count, 0)
    part = np.repeat([0, 1, 2], count)
    rng = np.random.default_rng(35)
    table["value"] = value(table["amount"].to_numpy(), rng)
    north = (table["site"] == "north").to_numpy()
    table["value"] = np.where((part == 2) & north,
                              table["value"] + rng.normal(0, 25, len(table)), table["value"])
    _rote_feature_inputs(folder, table, ["amount"], grouping=True, split_date=split_date)
    run = new_explore_run(folder, {"value": ["amount"]}, grouping=["site"])

    def configure(content: dict[str, object]) -> None:
        content["suite"]["only"] = ["ols"]
        content["suite"]["interactions"] = 0
        content["suite"]["coverage"] = coverage

    edit_run_file(run._folder, configure)

    def keep_amount(run: Run) -> None:
        # The Target is made from amount, so its leakage check proposes leaving amount out.
        content = read_content(run._folder)
        for proposal in content["proposals"]:
            if proposal["warn"] and proposal["id"] not in content["decisions"]:
                kept = proposal["id"].startswith("leave_out:")
                run.decide(proposal["id"], "reject" if kept else "accept",
                           reason="Checked; the numbers are as expected.")

    with fewer_resamples():
        go_to_the_end(run, keep_amount)
    return run._folder


def test_a_planted_segment_under_its_coverage_gets_the_warning_and_drift_sentence(
        tmp_path: Path) -> None:
    # Validation's misses are small everywhere; on Confirmation, north's grow tenfold.
    run_folder = planted_coverage_study(
        tmp_path / "study", lambda amount, rng: 2 * amount + rng.normal(0, 1, len(amount)),
        split_date="order_date", coverage=0.8)
    packet = run_folder / "packet" / "table"
    calibration = packet_table(packet / "prediction-intervals-value.csv")
    assert set(calibration["target_coverage"]) == {0.8}
    assert not calibration["quantile_ends"].astype(bool).any(), "the Target isn't skewed"
    coverage = packet_table(packet / "confirmation-coverage-value.csv")
    ols = coverage[coverage["model"].str.startswith("ols")].set_index("segment")
    assert set(ols["promised"]) == {0.8}
    warning = str(ols.at["site = north", "warning"])
    assert "Coverage fell below the promised share" in warning
    assert "may have drifted" in warning, "the Split is blocked by time"
    assert ols.at["site = north", "upper"] < 0.8
    south = ols.at["site = south", "warning"]
    assert pd.isna(south) or south == ""
    text = report_checks.published_text(run_folder)
    assert "Coverage fell below the promised share" in text
    entry = report_checks.report_path(run_folder)
    assert report_checks.problems_in_report(entry, is_effects=False) == []


def test_a_skewed_target_s_intervals_use_its_fitted_quantile_ends(tmp_path: Path) -> None:
    # Without a Split date the Split isn't blocked by time, so no warning says drift.
    run_folder = planted_coverage_study(
        tmp_path / "study",
        lambda amount, rng: (1 + amount / 480) * rng.lognormal(0, 1, len(amount)),
        split_date=None, coverage=conformal.DEFAULT_COVERAGE)
    packet = run_folder / "packet" / "table"
    calibration = packet_table(packet / "prediction-intervals-value.csv")
    ols = calibration[calibration["model"].str.startswith("ols")]
    assert not ols.empty and ols["quantile_ends"].astype(bool).all()
    coverage = packet_table(packet / "confirmation-coverage-value.csv")
    assert not coverage["warning"].fillna("").str.contains("drifted").any()


@pytest.mark.parametrize("target", TARGETS)
def test_confirmation_writes_three_winner_graphs_per_target(explored: Explored,
                                                            target: str) -> None:
    files = set(packet_files(explored.run_folder))
    for name in ("winner-lead", "winner-stability", "winner-predictions"):
        assert f"graph/{name}-{target}.svg" in files
        assert f"graph/{name}-{target}.csv" in files


def test_changing_winner_thresholds_preserves_every_step(tmp_path: Path) -> None:
    original = run_file.starting_run_file("explore")
    changed = original | {"suite": original["suite"] | {
        "winner_min_first_share": 0.6, "winner_max_lead_share": 0.7,
        "winner_small_bin_share": 0.3, "winner_min_distinct": 6}}
    fingerprints = step_fingerprints_of(tmp_path, original)
    later = step_fingerprints_of(tmp_path, changed)
    assert later == fingerprints
    reads = workflows.WORKFLOWS["explore"].report_reads
    assert workflows.run_file_sections(reads, changed)["suite"] == changed["suite"]


def test_checkpoint_keeps_mapped_ranking_draws_and_reads_older_profiles() -> None:
    votes = np.array([[0.6, 0.3], [np.nan, 0.1]])
    scores = suite_models.ModelScores(
        part="validation", table=pd.DataFrame(), positions=np.empty(0, dtype=np.intp),
        predictions={}, calibration={}, confusion={}, error_percentiles=pd.DataFrame(),
        error_bins=pd.DataFrame(), ranking_draws={
            "mapped": votes, "single Unit": np.empty((0, 2)), "extra": votes})
    saved = steps_explore_model_leaderboards._saved_ranking_draws(
        scores, {"mapped", "single Unit"})
    assert saved == {"mapped": [[0.6, 0.3], [None, 0.1]], "single Unit": []}
    restored = steps_explore_confirmation._ranking_draws_of({"ranking_draws": saved})
    np.testing.assert_array_equal(restored["mapped"], votes)
    assert restored["single Unit"].shape == (0, 2)
    assert steps_explore_confirmation._ranking_draws_of(
        {"predictor_sets": {"full": ["x1"]}}) is None


def test_multiclass_uses_the_whole_target_winner_to_read_the_top_predictors() -> None:
    rows = suite_models.model_rows_of(million_row_columns(40), "target", "numeric", MODEL_SETS,
                                      seed=3, level=0.95)
    rows = dataclasses.replace(rows, target_type="categorical")
    validation = pd.DataFrame({"model": ["baseline", "chosen", "baseline", "chosen"],
                               "log_loss": [0.7, 0.2, 0.7, 0.2]})
    later = validation.assign(log_loss=[0.1, 0.8, 0.1, 0.8])
    scores = suite_models.ModelScores(
        part="confirmation", table=later, positions=np.empty(0, dtype=np.intp),
        predictions={}, calibration={}, confusion={}, error_percentiles=pd.DataFrame(),
        error_bins=pd.DataFrame())
    winner, runner_up, confirmation_winner = steps_explore_confirmation._ranked_pair_of(
        rows, validation, scores, [], {"chosen", "baseline"})
    assert (winner, runner_up, confirmation_winner) == ("chosen", "baseline", "baseline")
    names = [f"predictor {index}" for index in range(6)]
    importances = [{"predictor": name, "importance": value}
                   for name, value in zip(names, [0.2, 0.4, None, 0.3, 0.4, 0.9])]
    card = ArtifactData(id=model_cards.card_id_of(rows.target, winner), kind="test result",
                        title="Model card", caption="", n=0,
                        data={"predictors": [{"name": name} for name in names],
                              "importances": {"table": importances}})
    inputs = StepInputs(earlier={"models": StepResult(artifacts=[card])})
    assert steps_explore_confirmation._lead_predictors_of(inputs, rows, winner) == [
        names[index] for index in [5, 1, 4, 3, 0]]
    assert steps_explore_confirmation._lead_predictors_of(
        inputs, rows, "missing card") == MODEL_SETS["full"]


def test_winner_segment_rules_reform_overlapping_memberships_on_demand(
        monkeypatch: pytest.MonkeyPatch) -> None:
    positions = np.arange(6)
    later = steps_explore_segments._PartRows(
        table=pd.DataFrame({"x": positions}), positions=positions,
        units=positions, periods=None, time_column=None, period_columns={})
    rules = {name: segments.Segment(name=name, kind=kind, columns=["x"],
                                   rows=np.empty(0, dtype=np.intp),
                                   conditions=[segments.SegmentCondition(column="x", low=low)])
             for name, kind, low in (("tree", "tree", 1), ("scan", "scan", 2),
                                     ("cluster", "cluster", 0))}
    tested = []
    actual_rows_meeting = segments.rows_meeting

    def counted(table: pd.DataFrame, conditions: list[segments.SegmentCondition]) -> np.ndarray:
        tested.append(conditions[0].low)
        return actual_rows_meeting(table, conditions)

    monkeypatch.setattr(steps_explore_confirmation, "rows_meeting", counted)
    reformed = steps_explore_confirmation._winner_reformed_segments_of(later, rules, [])
    assert tested == []
    assert next(reformed).positions.tolist() == [2, 3, 4, 5]
    assert tested == [1]
    assert next(reformed).positions.tolist() == [3, 4, 5]
    assert tested == [1, 2]
    assert list(reformed) == []


def test_each_model_of_classes_gets_a_confusion_matrix_on_both_parts(
        explored: Explored) -> None:
    for target in ("late", "priority"):
        for prefix, scores_id in (("table:confusion", "table:model-scores"),
                                  ("table:confirmation-confusion",
                                   "table:confirmation-scores")):
            models = artifact(explored, f"{scores_id}-{target}").data["model"].unique()
            for model in models:
                matrix = artifact(explored, artifact_id_of(prefix, target, model))
                assert "most likely class" in matrix.caption
                assert "costs" in matrix.caption
                assert matrix.n == int(matrix.data["rows"].sum())
    for prefix in ("table:error-percentiles", "table:error-bins"):
        assert not any(item.startswith(f"{prefix}-late") for item in artifact_ids(explored))


# --- Decisions from the stated costs: chosen on Validation, checked once on Confirmation ------


def cost_row_of(explored: Explored, prefix: str, target: str) -> dict[str, object]:
    """The one row of `target`'s table of decisions from the stated costs, `prefix` naming the
    part's table: the Validation choice or its Confirmation check."""
    (row,) = artifact(explored, artifact_id_of(prefix, target)).data.to_dict("records")
    return row


def step_ids_of(explored: Explored, step: str) -> set[str]:
    """The ids of the Artifacts one step of the run made."""
    return {item.id for item in explored.results[step].artifacts}


def assert_inside_its_interval(row: dict[str, object], value: str, low: str,
                               high: str) -> None:
    """The row's `value` is a number inside its interval from `low` to `high`."""
    assert np.isfinite(row[value]), (value, row)
    assert row[low] <= row[value] <= row[high], (value, row)


def test_a_yes_no_target_with_costs_gets_its_threshold_from_validation_with_intervals(
        explored: Explored) -> None:
    decision_id = artifact_id_of("table:cost-decision", "late")
    assert decision_id in step_ids_of(explored, "models")
    row = cost_row_of(explored, "table:cost-decision", "late")
    assert row["rule"] == "threshold"
    assert row["warning"] == ""
    assert row["model"] in scored_models_of(explored, "late")
    # A miss costs 400 and a false alarm 50: the cheapest cutoff is near 0.11, not 0.5.
    assert 0.02 < row["threshold"] < 0.3
    assert_inside_its_interval(row, "threshold", "threshold_low", "threshold_high")
    assert_inside_its_interval(row, "cost", "cost_low", "cost_high")
    assert_inside_its_interval(row, "most_likely_cost", "most_likely_low", "most_likely_high")
    assert row["cost"] < row["most_likely_cost"]
    assert "dollars" in artifact(explored, decision_id).caption


def test_a_yes_no_target_s_cost_curve_travels_with_the_models_step(
        explored: Explored) -> None:
    curve_id = artifact_id_of("table:cost-curve", "late")
    assert curve_id in step_ids_of(explored, "models")
    curve = artifact(explored, curve_id).data
    assert list(curve.columns) == ["threshold", "expected_cost", "low", "high"]
    assert 2 <= len(curve) <= 101
    assert curve["threshold"].is_monotonic_increasing
    assert (curve["low"] <= curve["expected_cost"]).all()
    assert (curve["expected_cost"] <= curve["high"]).all()
    assert not any(item.startswith("table:cost-curve-priority")
                   for item in artifact_ids(explored))


def test_a_three_class_target_gets_the_cost_weighted_rule_against_the_most_likely_class(
        explored: Explored) -> None:
    assert artifact_id_of("table:cost-decision", "priority") in step_ids_of(explored, "models")
    row = cost_row_of(explored, "table:cost-decision", "priority")
    assert row["rule"] == "cost-weighted"
    assert pd.isna(row["threshold"])
    assert row["model"] in scored_models_of(explored, "priority")
    assert_inside_its_interval(row, "cost", "cost_low", "cost_high")
    assert_inside_its_interval(row, "most_likely_cost", "most_likely_low", "most_likely_high")
    assert row["cost"] <= row["most_likely_cost"]


def test_a_target_without_costs_gets_no_decision(explored: Explored) -> None:
    assert not any(item.startswith(("table:cost-decision-order_value",
                                    "table:confirmation-cost-decision-order_value"))
                   for item in artifact_ids(explored))


def test_the_validation_decision_is_an_exploratory_claim_in_the_targets_units(
        explored: Explored) -> None:
    entries = {"late": ["threshold-from-costs", "cost-curve", "calibration-curve",
                        "unit-resampled-interval"],
               "priority": ["cost-weighted-rule", "unit-resampled-interval"]}
    for target, start in (("late", "At a threshold of "), ("priority", "On Validation, ")):
        decision_id = artifact_id_of("table:cost-decision", target)
        (claim,) = [claim for claim in explored.results["models"].claims
                    if decision_id in claim.citations]
        row = cost_row_of(explored, "table:cost-decision", target)
        assert claim.target == target
        assert not claim.primary and not claim.checked_on_confirmation
        assert claim.greyed_reason is None
        assert claim.text.startswith(start)
        assert "dollars" in claim.text
        assert claim.units == "dollars"
        assert claim.estimate == pytest.approx(row["cost"])
        assert claim.interval == pytest.approx((row["cost_low"], row["cost_high"]))
        assert claim.guide_entries == entries[target]


def test_the_decision_is_checked_once_on_confirmation_with_its_confusion_matrix_redrawn(
        explored: Explored) -> None:
    confirmation_ids = step_ids_of(explored, "confirmation")
    for target in ("late", "priority"):
        checked_id = artifact_id_of("table:confirmation-cost-decision", target)
        assert checked_id in confirmation_ids
        chosen = cost_row_of(explored, "table:cost-decision", target)
        row = cost_row_of(explored, "table:confirmation-cost-decision", target)
        assert row["model"] == chosen["model"]
        assert row["rule"] == chosen["rule"]
        if target == "late":
            assert row["threshold"] == chosen["threshold"]
        assert_inside_its_interval(row, "cost", "cost_low", "cost_high")
        assert_inside_its_interval(row, "most_likely_cost", "most_likely_low",
                                   "most_likely_high")
        assert "Checked on Confirmation" in artifact(explored, checked_id).caption
        (claim,) = [claim for claim in explored.results["confirmation"].claims
                    if checked_id in claim.citations]
        assert claim.checked_on_confirmation and not claim.primary
        assert claim.estimate == pytest.approx(row["cost"])
        redrawn_id = artifact_id_of("table:confirmation-cost-confusion", target)
        assert redrawn_id in confirmation_ids
        redrawn = artifact(explored, redrawn_id)
        most_likely = artifact(explored, artifact_id_of("table:confirmation-confusion", target,
                                                        row["model"]))
        assert list(redrawn.data.columns) == list(most_likely.data.columns)
        assert redrawn.data["rows"].tolist() == most_likely.data["rows"].tolist()
        assert redrawn.n == most_likely.n
        assert "Checked on Confirmation" in redrawn.caption
    # Below 0.5, the threshold decides "yes" for more rows than the most likely class does.
    model = cost_row_of(explored, "table:cost-decision", "late")["model"]
    redrawn = artifact(explored, artifact_id_of("table:confirmation-cost-confusion", "late"))
    most_likely = artifact(explored, artifact_id_of("table:confirmation-confusion", "late",
                                                    model))
    assert redrawn.data["predicted yes"].sum() > most_likely.data["predicted yes"].sum()


PLANTED_CALIBRATION_WARNING = "The planted chances run too high to be read as they are."


@contextlib.contextmanager
def calibration_failing() -> Iterator[None]:
    """Every Validation calibration check fails with PLANTED_CALIBRATION_WARNING, wherever a
    module of the Toolbox reads it from, for as long as the block runs."""
    checked = augmentation.validation_calibration_of

    def failing(*args: object, **kwargs: object) -> augmentation.ValidationCalibration:
        return dataclasses.replace(checked(*args, **kwargs), passed=False,
                                   warning=PLANTED_CALIBRATION_WARNING)

    with pytest.MonkeyPatch.context() as patch:
        for name, module in list(sys.modules.items()):
            if name.startswith("eda_helper") and getattr(
                    module, "validation_calibration_of", None) is checked:
                patch.setattr(module, "validation_calibration_of", failing)
        yield


def test_a_yes_no_threshold_whose_calibration_fails_is_greyed_with_its_warning(
        explored: Explored) -> None:
    content = read_content(explored.run_folder)
    content["objective"]["targets"] = [entry for entry in content["objective"]["targets"]
                                       if entry["target"] == "late"]
    inputs = StepInputs(run_file=content, earlier=explored.results,
                        study_folder=explored.study_folder)
    with calibration_failing(), fewer_resamples():
        result = steps_explore_models.models(inputs)

    decision_id = artifact_id_of("table:cost-decision", "late")
    (decision,) = [item for item in result.artifacts if item.id == decision_id]
    (row,) = decision.data.to_dict("records")
    assert PLANTED_CALIBRATION_WARNING in row["warning"]
    (claim,) = [claim for claim in result.claims if decision_id in claim.citations]
    assert claim.greyed_reason is not None
    assert PLANTED_CALIBRATION_WARNING in claim.greyed_reason


def test_a_number_target_s_errors_are_shown_whole_on_both_parts(explored: Explored) -> None:
    for part, scores_id in (("", "table:model-scores"),
                            ("confirmation-", "table:confirmation-scores")):
        models = set(artifact(explored, f"{scores_id}-order_value").data["model"])
        percentiles = artifact(explored, f"table:{part}error-percentiles-order_value")
        assert set(percentiles.data["model"]) == models
        assert list(percentiles.data.columns) == ["model", "rows", "p5", "p25", "p50", "p75",
                                                  "p95"]
        bins = artifact(explored, f"table:{part}error-bins-order_value")
        assert set(bins.data["model"]) == models
        assert "actual value less its predicted value" in bins.caption


def test_the_named_tests_claims_link_their_guide_entries(explored: Explored) -> None:
    claims = {claim.citations[0]: claim for claim in
              explored.results["predictors_against_targets"].claims
              if claim.citations[0].startswith("test:named-")}
    entries = {citation.split("-")[2]: claim.guide_entries
               for citation, claim in claims.items()}
    assert entries["one_proportion"] == ["one-proportion"]
    assert entries["two_way_anova"] == ["two-way-anova"]


def test_every_overall_score_is_weighted_by_the_split_s_stratum_weights(
        explored: Explored) -> None:
    for target in TARGETS:
        setup = artifact(explored, f"profile:models-{target}").data
        assert setup["weights"] == "split_stratum_weight"
        for scores_id in (f"table:model-scores-{target}",
                          f"table:confirmation-scores-{target}"):
            assert steps_explore_model_rows.WEIGHTS_SENTENCE in artifact(
                explored, scores_id).caption


def test_a_model_the_suite_names_is_fitted_and_never_proposed() -> None:
    checks = pd.DataFrame([
        {"target": "order_value", "model": "gamma_regression", "proposed": True,
         "reason": "The misses grow with order_value's level."},
        {"target": "order_value", "model": "huber", "proposed": True, "reason": "Pulled."},
        {"target": "order_value", "model": "elastic_net", "proposed": False,
         "reason": "Few terms."}])
    kept = steps_explore_model_details._checks_without_named(
        checks, ["gamma_regression", "elastic_net"])
    assert kept["proposed"].tolist() == [False, True, False]
    assert kept["reason"].iloc[0].startswith("Named in the Run file's suite.add, so it is "
                                             "fitted already and isn't proposed.")
    assert kept["reason"].iloc[2] == "Few terms."
    proposals = suite_models.model_proposals_of(kept, "table:model-checks-order_value")
    assert [proposal.id for proposal in proposals] == ["model:order_value:huber"]


def test_found_segments_are_scored_again_on_the_confirmation_part(explored: Explored) -> None:
    table = artifact(explored, "table:segments-confirmation-order_value").data
    assert "overall" in set(table["segment"])
    assert len(table) >= 2
    found = table[table["kind"].isin(["tree", "scan"]) & table["ranked"]]
    assert (found["note"] == segments.found_note_of("Confirmation")).all()


def test_the_worst_looking_segment_is_scored_again_or_said_why_not(
        explored: Explored) -> None:
    for target, label in (("order_value", ""), ("late", ""), ("priority", "High")):
        best = artifact(explored, artifact_id_of("table:best-models", target,
                                                               label)).data
        overall = best.loc[best["segment"] == "overall", "best_model"].iloc[0]
        chosen = artifact(explored, artifact_id_of(
            "table:segments", target, label, overall)).data
        again = artifact(explored, artifact_id_of(
            "table:segments-confirmation", target, label))
        worst = chosen.loc[chosen["worst_looking"], "segment"]
        assert len(worst) == 1, target
        assert worst.iloc[0] in set(again.data["segment"]) or (
            "hold no row of the Confirmation part" in again.caption
            and worst.iloc[0] in again.caption), target
    late = artifact(explored, "table:segments-confirmation-late").data
    assert len(late) >= 2, "late's found Segments, a measured range's too, are re-formed"


# --- suite.only: a run narrowed to a list, or to the best of an earlier run ------------------


# The model a narrowed run fits for every Target, as its skill is measured against it.
BASELINE_ROW = "baseline"


def narrowed_inputs(explored: Explored, only: list[str] | str,
                    change: Callable[[dict[str, object]], None] | None = None) -> StepInputs:
    """The models step's inputs in the example's explore run, its Run file narrowed to `only`
    and changed by `change`, where given."""
    content = read_content(explored.run_folder)
    narrowed_run_file(content, only)
    if change is not None:
        change(content)
    return StepInputs(run_file=content, earlier=explored.results,
                      study_folder=explored.study_folder)


def target_type_of(explored: Explored, target: str) -> str:
    """The Target's type, as the run's profile of it says."""
    return artifact(explored, artifact_id_of("profile:explore", target)).data["target_type"]


def listed_for(explored: Explored, target: str, listed: list[str]) -> set[str]:
    """The models of `listed` that read the Target's type."""
    target_type = target_type_of(explored, target)
    return {name for name in listed if target_type in suite_models.model_row(name).target_types}


def fitted_rows_of(result: StepResult, target: str) -> set[str]:
    """The models a models step's result scored for `target`, by their Run file names, all but
    the baseline every model is measured against."""
    (scores,) = [item.data for item in result.artifacts
                 if item.id == artifact_id_of("table:model-scores", target)]
    return set(scores["row"]) - {BASELINE_ROW}


def ranked_rows_of(result: StepResult, target: str) -> set[str]:
    """The models every leaderboard of `target` in a models step's result ranks, by their Run
    file names, all but the baseline."""
    (scores,) = [item.data for item in result.artifacts
                 if item.id == artifact_id_of("table:model-scores", target)]
    row_of = dict(zip(scores["model"], scores["row"], strict=False))
    prefix = artifact_id_of("table:leaderboard", target)
    boards = [item.data for item in result.artifacts
              if item.id == prefix or item.id.startswith(f"{prefix}-")]
    assert boards, target
    return {row_of[model] for board in boards for model in board["model"]} - {BASELINE_ROW}


@dataclasses.dataclass
class Narrowed:
    """The models step run on `explored` with its Run file narrowed to NARROWED: its result,
    and each file of the run's `models/` folder with its time written, before and after."""

    result: StepResult
    models_before: dict[Path, int]
    models_after: dict[Path, int]


def models_written(explored: Explored) -> dict[Path, int]:
    """Each file of the explore run's `models/` folder, with its time written."""
    models = explored.run_folder / "models"
    return {path: path.stat().st_mtime_ns for path in models.rglob("*")}


@pytest.fixture(scope="module")
def narrowed(explored: Explored) -> Narrowed:
    """The models step run once on `explored` narrowed to NARROWED, for the tests that read
    what a narrowed run fits, ranks, warns and hands the runner."""
    before = models_written(explored)
    with fewer_resamples():
        result = steps_explore_models.models(narrowed_inputs(explored, NARROWED))
    return Narrowed(result=result, models_before=before, models_after=models_written(explored))


def test_a_narrowed_run_fits_exactly_the_models_its_list_names(explored: Explored,
                                                               narrowed: Narrowed) -> None:
    result = narrowed.result
    for target in TARGETS:
        expected = listed_for(explored, target, NARROWED)
        assert fitted_rows_of(result, target) == expected, target
        assert ranked_rows_of(result, target) == expected, (
            f"{target}: the leaderboard ranks only the models fitted")


def test_a_listed_model_that_fits_no_target_is_skipped_saying_why(narrowed: Narrowed) -> None:
    result = narrowed.result
    for target in TARGETS:
        assert "poisson" not in fitted_rows_of(result, target)
    warnings = [str(warning) for item in result.artifacts
                if item.id.startswith("table:model-warnings")
                for warning in item.data["warning"]]
    said = [warning for warning in warnings if "Poisson regression" in warning]
    assert said, warnings
    assert all("integer" in warning for warning in said), "why: the type of Target it reads"
    for warning in said:
        assert wording.banned_phrases_in(warning, is_effects=False,
                                         inside_conditional=False) == []


def test_a_best_run_against_an_earlier_run_of_other_targets_is_refused_naming_them(
        explored: Explored) -> None:
    def without_priority(content: dict[str, object]) -> None:
        content["objective"]["targets"] = [entry for entry in content["objective"]["targets"]
                                           if entry["target"] != "priority"]

    inputs = narrowed_inputs(explored, "best", without_priority)
    with fewer_resamples(), pytest.raises(Refused, match=r"\bpriority\b") as refused:
        steps_explore_models.models(inputs)
    assert explored.run_folder.name in str(refused.value), "the earlier run, by its folder"


def test_changing_suite_leaderboard_reruns_from_the_models_step_on(
        explored: Explored, tmp_path: Path) -> None:
    folder = tmp_path / "study"
    shutil.copytree(explored.study_folder, folder)
    run = opened_run(folder, "first-look-explore")
    edit_run_file(run._folder, lambda content: content["suite"].update(leaderboard=11))
    # The rerun reaches the Confirmation part again, which warns that it was opened twice.
    with stub_report_in_place([]), fewer_resamples(), warnings.catch_warnings():
        warnings.filterwarnings("ignore", "The Confirmation part has now been opened",
                                UserWarning)
        lines = printed_by(run.go).splitlines()
    for number in range(1, 7):
        line = next(line for line in lines if line.startswith(f"Step {number} of 9: "))
        assert line.endswith("done before, kept from its Checkpoint."), line
    models = next(line for line in lines if line.startswith("Step 7 of 9: "))
    assert not models.endswith("kept from its Checkpoint."), "the models fit again"


# --- Rote features after the Split -----------------------------------------------------------


# How many days `_rote_feature_rows` dates its rows over before its dates start again.
DATE_DAYS = 40_000


def _rote_feature_rows(rows_per_part: int, width: int) -> pd.DataFrame:
    """Each Split part has the same Predictor range and four rows per Unit. A row's date is a
    day after the one before, starting again past DATE_DAYS rows: pandas dates end in 2262."""
    row = np.arange(3 * rows_per_part)
    position = row % rows_per_part
    dates = pd.Timestamp("2022-01-01") + pd.to_timedelta(row % DATE_DAYS, unit="D")
    rng = np.random.default_rng(85)
    table = pd.DataFrame({
        "value": 20.0 * (position >= rows_per_part // 2) + rng.normal(0, 0.2, len(row)),
        "amount": position.astype(float),
        "site": np.where(position % 3 == 0, "north", "south"),
        "vendor": np.where(position % 21 == 0, None, (position // 4 % 52).astype(str)),
        "unit_id": (position // 4 + (row // rows_per_part) * rows_per_part).astype(str),
        "order_date": dates.strftime("%Y-%m-%d"),
        "ship_date": (dates + pd.to_timedelta(1 + row % 5, unit="D")).strftime("%Y-%m-%d"),
    })
    for index in range(width):
        table[f"reading_{index}"] = rng.normal(size=len(row))
    if width:
        table.loc[position % 13 == 0, "reading_0"] = np.nan
        table.loc[position % 23 == 0, "reading_0"] = 200
    return table


def _rote_feature_inputs(folder: Path, table: pd.DataFrame, predictors: list[str], *,
                         named: bool = False, grouping: bool = False,
                         part: pd.Series | None = None,
                         split_date: str | None = "order_date",
                         kinds: dict[str, str] | None = None) -> StepInputs:
    """Write a synthetic Clean dataset with known parts, then run Explore's read step. Every
    column is a number but those named below and in `kinds`, by their type. The search is
    "off": a test of the search turns it on (`searched`, `through_confirmation`)."""
    types = {name: {"type": "numeric"} for name in table}
    for name in ("site", "vendor"):
        types[name] = {"type": "categorical"}
    for name, kind in (kinds or {}).items():
        types[name] = {"type": kind}
    for name in ("order_date", "ship_date"):
        types[name] = {"type": "date"}
    types["unit_id"] = {"type": "identifier"}
    cache_folder = folder / "cache-orders"
    column_cache.write_column_cache([table.astype("string")], types, cache_folder)
    prepare = prepare_run_file("unit_id")
    prepare["split"]["date_column"] = split_date
    prepare_path = folder / "prepare.json"
    run_file.write_run_file(prepare, prepare_path)
    if part is None:
        part = pd.Series(np.repeat(clean_dataset.PARTS, len(table) // 3))
    clean_folder = folder / "clean-orders-1"
    clean_dataset.write_clean_dataset(
        clean_folder, cache_folder=cache_folder, cached_columns=list(table), new_columns={},
        part=part, lineage={"entries": [], "cleaning_scripts": []}, profile={},
        run_file=prepare_path)
    groups = ["site"] if grouping else []
    content = explore_run_file(targets={"value": predictors}, grouping=groups, periods=[],
                               clean_datasets=[clean_folder.name])
    content["suite"]["only"] = ["ols"]
    content["suite"]["search"] = "off"
    content["suite"]["interaction_models"] = 1
    if named:
        content["columns"]["features"] = {"date_pairs": [["order_date", "ship_date"]],
                                          "holidays": "dates.csv", "lags": ["amount"]}
        holidays = folder / "holidays"
        holidays.mkdir()
        (holidays / "dates.csv").write_text("date\n2022-01-02\n", encoding="utf-8")
    inputs = StepInputs(run_file=content, study_folder=folder)
    return dataclasses.replace(inputs, earlier={
        steps_explore.STEP_TWO: steps_explore_dataset.clean_dataset_and_objective(inputs),
        steps_explore_search.PRUNING_STEP: StepResult(),
    })


def test_the_number_graph_holds_each_column_on_the_training_rows_alone(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # The graph reads only sampled Training rows, so a column it is given as long as the whole
    # Clean dataset holds every other part's slots for nothing (standards.md, "Memory at
    # size").
    lengths: list[int] = []
    fit = steps_explore_dataset.gaussian_graphical_model_of

    def measured(columns: dict[str, np.ndarray], **options: object) -> object:
        lengths.extend(len(values) for values in columns.values())
        return fit(columns, **options)

    monkeypatch.setattr(steps_explore_dataset, "gaussian_graphical_model_of", measured)
    rows_per_part = 240
    inputs = _rote_feature_inputs(tmp_path, _rote_feature_rows(rows_per_part, 2),
                                  ["amount", "reading_0", "reading_1"])
    (graph,) = [item for item in inputs.earlier[steps_explore.STEP_TWO].artifacts
                if item.id.startswith(steps_explore_dataset.NUMBER_GRAPH_FIT)]
    assert graph.data["columns"]
    assert lengths and set(lengths) == {rows_per_part}


def _rote_model_result(inputs: StepInputs, *decisions: tuple[Proposal, str]) -> StepResult:
    content = dict(inputs.run_file)
    content["decisions"] = {proposal.id: dict(ACCEPTED, answer=answer)
                            for proposal, answer in decisions}
    with fewer_resamples():
        return steps_explore_models.models(dataclasses.replace(inputs, run_file=content))


def understanding_inputs(folder: Path, width: int, *, learning: bool = False,
                         calendar: bool = True) -> StepInputs:
    """A linear Target with distinct numeric Predictor importance and one unused column."""
    training = 25_200 if learning else 240
    counts = [training, 240, 240]
    rng = np.random.default_rng(373)
    rows = _rote_feature_rows(sum(counts) // 3, 0)
    names = [f"reading_{index}" for index in range(width)]
    values = rng.normal(size=(len(rows), width))
    rows[names] = values
    rows["value"] = values @ np.array([4.0 ** index for index in range(1, width)] + [0.0])
    part = pd.Series(np.repeat(clean_dataset.PARTS, counts))
    split_date = "order_date" if calendar else None
    inputs = _rote_feature_inputs(folder, rows, names, part=part, split_date=split_date)
    suite = inputs.run_file["suite"]
    if learning:
        suite["only"] = ["ols", "gradient_boosting", "shallow_tree", "quantile_median"]
        suite["add"] = ["learning_curve:shallow_tree"]
        suite["settings"] = {"gradient_boosting": {"iterations": 20}}
    return inputs


def interaction_study(
    folder: Path, *, localized: bool = False, with_fill: bool = False,
    two_targets: bool = False,
) -> StepInputs:
    """Make the same contrasting site slopes in each part, with separate Units."""
    table = _rote_feature_rows(480 if localized else 320, 0)
    positions = np.arange(len(table))
    x = np.tile([-3, -1, 1, 3, -3, -1, 1, 3], len(table) // 8)
    north = (positions % 8) < 4
    table["unit_id"] = (positions // 8).astype(str)
    if localized:
        north = positions // 4 % 4 == 0
    table["site"] = np.where(north, "north", "south")
    table["staff"] = x.astype(float)
    slopes = np.where(north, 14, 2) if localized else np.where(north, 11, -3)
    table["value"] = 20.0 + x * slopes
    table["value"] += np.random.default_rng(44).normal(scale=0.4, size=len(table))
    if with_fill:
        table.loc[positions % 17 == 0, "staff"] = np.nan
    if two_targets:
        table["second_value"] = table["value"] + 4
    inputs = _rote_feature_inputs(folder, table, ["staff", "site"],
                                 grouping=True, split_date=None)
    inputs.run_file["suite"]["interactions"] = 1
    inputs.run_file["objective"]["targets"][0]["units"] = "dollars"
    return inputs


# --- Segment tables for the top five fits of each Validation Leaderboard ---------------------


def through_segments(inputs: StepInputs) -> dict[str, StepResult]:
    """The models and Segments steps of `inputs`, run one after another."""
    with fewer_resamples():
        inputs.earlier["models"] = steps_explore_models.models(inputs)
        inputs.earlier["segments_and_leads"] = steps_explore_segments.segments_and_leads(inputs)
    return inputs.earlier


def segment_study(folder: Path, *, three_years: bool = False, few: bool = False,
                  weighted: bool = False, also: tuple[str, ...] = ()) -> StepInputs:
    """Only the baseline predicts north well. The other fits learn the slope at south,
    where most rows are. Each part has the same gap, on different Units. The suite fits the
    models in `also` too."""
    table = _rote_feature_rows(480, 0)
    rng = np.random.default_rng(82)
    table["amount"] = rng.normal(size=len(table))
    table["site"] = np.where(np.arange(len(table)) % 4 == 0, "north", "south")
    table["value"] = np.where(table["site"] == "north", 0, 20 * table["amount"])
    table["value"] += rng.normal(scale=0.2, size=len(table))
    if weighted:
        # On Validation, a stratum of large orders follows a shallower slope. It has
        # enough weight to choose the Leaderboard winner, but too few rows to choose
        # the winner on the unweighted Segment tables.
        validation = (table.index >= 480) & (table.index < 960)
        large = validation & table["site"].eq("south") & table["amount"].abs().gt(1.4)
        table.loc[large, "value"] -= 5 * table.loc[large, "amount"]
        table["split_stratum_weight"] = np.where(large, 8.0, 1.0)
    if not three_years:
        table["order_date"] = np.repeat(table["order_date"].to_numpy()[:480], 3)
    inputs = _rote_feature_inputs(folder, table, ["amount"], grouping=True)
    models = ["ols", "robust_regression", "linear_svr", "shallow_tree", "elastic_net"]
    inputs.run_file["suite"].update(only=["ols"] if few else [*models, *also], leaderboard=2,
                                    interactions=0)
    through_segments(inputs)
    return inputs


@pytest.fixture(scope="module")
def six_models(tmp_path_factory: pytest.TempPathFactory) -> StepInputs:
    """The short history shared by the Report and Lead checks."""
    return segment_study(tmp_path_factory.mktemp("six-models"))


def check_segment_tables(inputs: StepInputs, label: str, expected: list[str]) -> None:
    result = inputs.earlier["segments_and_leads"]
    profile = artifact_of(result, "profile:segments-value").data
    assert set(profile["compared_models"][label]) == set(expected)
    prefix = artifact_id_of("table:segments", "value", label)
    ids = [item.id for item in result.artifacts if item.id.startswith(prefix + "-")]
    assert sorted(ids) == sorted(artifact_id_of(prefix, name) for name in expected)
    best = artifact_of(result, artifact_id_of("table:best-models", "value", label)).data
    assert set(best["best_model"]) <= set(expected)


@pytest.mark.parametrize("few", [False, True])
def test_the_report_names_the_models_with_segment_tables_even_on_a_short_board(
        tmp_path: Path, six_models: StepInputs, few: bool) -> None:
    inputs = segment_study(tmp_path, few=True) if few else six_models
    board = artifact_of(inputs.earlier["models"], "table:leaderboard-value").data
    assert len(board) == (2 if few else 6)
    expected = board["model"].tolist()[:5]
    check_segment_tables(inputs, "", expected)
    assert inputs.earlier["segments_and_leads"].sizes["compared_fits"] == len(expected)
    sections = report_explore.segments_and_leads(inputs, report.links_of(inputs, ["amount"]))
    root = report_checks.tree_of(sections[0].finding)
    paragraphs = [report_checks.text_of(item) for item in report_checks.elements_of(root)
                  if item.tag == "p"]
    named = [text for text in paragraphs if "table" in text.lower()]
    assert any({name for name in board["model"] if name in text} == set(expected)
               for text in named), named


def test_a_refused_fit_on_a_short_leaderboard_gets_no_segment_table(tmp_path: Path) -> None:
    inputs = segment_study(tmp_path, few=True, three_years=True)
    board = artifact_of(inputs.earlier["models"], "table:leaderboard-value").data
    ranked = board["model"].tolist()
    assert len(ranked) == 2
    refused = "shallow_tree (full)"
    board["refusal"] = ""
    board.loc[len(board)] = {"model": refused, "slot": np.nan, "plain_fit": True,
                             "checked_on_confirmation": False, "family_best": False,
                             "tied_with_winner": False, "refusal": "No score on Validation."}
    with fewer_resamples():
        inputs.earlier["segments_and_leads"] = steps_explore_segments.segments_and_leads(inputs)
        confirmation = steps_explore_confirmation.confirmation(inputs)
    check_segment_tables(inputs, "", ranked)
    scores = artifact_of(confirmation, "table:confirmation-scores-value").data
    assert refused not in scores["model"].tolist()
    comparison = report_explore.model_selection(inputs, report.links_of(inputs, ["amount"]))[0]
    shown = report_checks.text_of(report_checks.tree_of(comparison.finding))
    assert "top 2 of 2 compared models" in shown
    assert f"{refused} has no rank. No score on Validation." in shown


@pytest.mark.parametrize("with_history", [False, True])
def test_a_sixth_model_that_predicts_north_well_cannot_hide_a_lead_or_its_persistence(
        tmp_path: Path, six_models: StepInputs, with_history: bool) -> None:
    inputs = segment_study(tmp_path, three_years=True) if with_history else six_models
    board = artifact_of(inputs.earlier["models"], "table:leaderboard-value").data
    assert board["model"].iloc[5].startswith("baseline")
    result = inputs.earlier["segments_and_leads"]
    for name in board["model"].iloc[:5]:
        table = artifact_of(result, artifact_id_of("table:segments", "value", name)).data
        row = table.set_index("segment").loc["site = north"]
        assert row["gap"] > 0 and row["bh_adjusted_p_value"] < 0.05, name
    if with_history:
        with fewer_resamples():
            result = steps_explore_confirmation.confirmation(inputs)
    found = artifact_of(result, "table:leads-value").data
    north = found[found["segment"] == "site = north"]
    assert len(north) == 1, found
    assert "not_persisted" not in north.iloc[0]["not_passed"]
    assert ("persistence_not_testable" in north.iloc[0]["not_passed"]) == (not with_history)
    sentence = north.iloc[0]["sentence"].lower()
    assert ("leaderboard" in sentence or "segment tables" in sentence
            or all(name in sentence for name in board["model"][:5]))


def test_a_lead_and_its_principal_finding_use_the_weighted_leaderboard_winner(
        tmp_path: Path) -> None:
    inputs = segment_study(tmp_path, three_years=True, weighted=True)
    with fewer_resamples():
        inputs.earlier["confirmation"] = steps_explore_confirmation.confirmation(inputs)
    inputs.earlier[report_explore.TESTED] = StepResult()
    links = report.links_of(inputs, ["amount"])
    winner = links.artifacts["table:leaderboard-value"].data.iloc[0]["model"]
    best = links.artifacts["table:best-models-value"]
    assert winner != best.data.set_index("segment").at["overall", "best_model"]
    table = links.artifacts[artifact_id_of("table:segments", "value", winner)]
    lead = links.artifacts["table:leads-value"].data.iloc[0]
    segment = lead["segment"]
    here = table.data.set_index("segment").loc[segment]
    assert lead["error_here"] == here["p90_error"]
    assert lead["error_overall"] == table.data.set_index("segment").at["overall", "p90_error"]
    principal = report_explore._principal_findings(
        inputs, report_explore._profiles_of(inputs), links, full=True)
    finding, = [item for item in principal.findings if item.evidence == "table:leads-value"]
    assert winner in finding.what
    assert finding.number == lead["error_here"]
    assert finding.interval == (here["p90_error_low"], here["p90_error_high"])
    assert id_name_of(winner) in finding.pointer.file
    checked = links.artifacts["table:segments-confirmation-value"]
    later = checked.data.set_index("segment").loc[segment]
    assert winner in checked.caption
    assert finding.how_sure.number == later["p90_error"]
    assert finding.how_sure.interval == (later["p90_error_low"], later["p90_error_high"])
    sections = report_explore.segments_and_leads(inputs, links)
    assert "unweighted" in report_checks.text_of(report_checks.tree_of(sections[0].finding))
    assert winner in report_checks.text_of(report_checks.tree_of(sections[1].finding))


def test_a_segment_score_tie_goes_to_the_first_fit_even_when_it_ranks_second(
        tmp_path: Path) -> None:
    table = _rote_feature_rows(480, 0)
    table["amount"] = np.tile([0.0, -1.0, 0.0, 1.0], len(table) // 4)
    table["value"] = 10 * table["amount"]
    table["site"] = np.where(table.index % 4 == 0, "north", "south")
    inputs = _rote_feature_inputs(tmp_path, table, ["amount"], grouping=True, split_date=None)
    inputs.run_file["suite"].update(only=["shallow_tree"], interactions=0)
    earlier = through_segments(inputs)
    models, result = earlier["models"], earlier["segments_and_leads"]
    first_fit = artifact_of(models, "table:model-scores-value").data.iloc[0]["model"]
    ranked = artifact_of(models, "table:leaderboard-value").data["model"].tolist()
    assert ranked[1] == first_fit
    assert artifact_of(result, "profile:segments-value").data["compared_models"][""] == ranked
    for model in ranked:
        scores = artifact_of(result, artifact_id_of("table:segments", "value", model)).data
        assert scores.set_index("segment").at["site = north", "p90_error"] == 0
    best = artifact_of(result, "table:best-models-value").data.set_index("segment")
    assert best.at["site = north", "best_model"] == first_fit


def test_the_report_explains_missing_confirmation_predictions_for_a_shared_gap(
        tmp_path: Path) -> None:
    inputs = segment_study(tmp_path, three_years=True, few=True)
    # A selected fit without Confirmation predictions leaves no persistence table.
    inputs.earlier["confirmation"] = StepResult()
    sections = report_explore.segments_and_leads(inputs, report.links_of(inputs, ["amount"]))
    shown = report_checks.text_of(report_checks.tree_of(sections[1].finding))
    assert "Confirmation predictions" in shown and "no Leads table" in shown


def test_an_interaction_lead_can_appear_without_a_shared_gap(tmp_path: Path) -> None:
    inputs = interaction_study(tmp_path, localized=True)
    inputs.run_file["combinations"] = [{"name": "staff by site", "operation": "slope by level",
                                        "columns": ["staff", "site"], "notes": ""}]
    through_segments(inputs)
    with fewer_resamples():
        inputs.earlier["confirmation"] = steps_explore_confirmation.confirmation(inputs)
    links = report.links_of(inputs, ["staff", "site"])
    assert links.artifacts["table:leads-value"].data.empty
    sections = report_explore.segments_and_leads(inputs, links)
    shown = report_checks.text_of(report_checks.tree_of(sections[1].finding))
    assert "Lead for site = north." in shown
    assert "No Lead for value" not in shown
    assert "shared gap" in shown


def class_study(folder: Path, *, three_years: bool = False,
                also: tuple[str, ...] = ()) -> StepInputs:
    """A Target of three classes, whose leaderboards don't share their five leading models.
    The suite fits the models in `also` too."""
    table = _rote_feature_rows(240, 0)
    if three_years:
        days = pd.to_timedelta(2 * np.arange(len(table)), unit="D")
        table["order_date"] = (pd.Timestamp("2022-01-01") + days).strftime("%Y-%m-%d")
    rng = np.random.default_rng(17)
    table["amount"] = rng.normal(size=len(table))
    score = table["amount"] + (table["site"] == "north")
    score += rng.normal(scale=0.7, size=len(table))
    table["value"] = np.array(["low", "middle", "high"])[np.digitize(score, [-0.5, 0.5])]
    inputs = _rote_feature_inputs(folder, table, ["amount", "site"],
                                  split_date="order_date" if three_years else None,
                                  kinds={"value": "categorical"})
    models = ["multinomial_logit", "shallow_tree", "naive_bayes", "lda", "qda", "knn"]
    inputs.run_file["suite"].update(only=[*models, *also], leaderboard=2,
                                    interactions=0)
    through_segments(inputs)
    return inputs


def test_each_class_has_segment_tables_for_its_own_five_leading_models(tmp_path: Path) -> None:
    inputs = class_study(tmp_path)
    selections = {}
    for label in ("low", "middle", "high"):
        board_id = artifact_id_of("table:leaderboard", "value", label)
        board = artifact_of(inputs.earlier["models"], board_id).data
        selections[label] = board["model"].tolist()[:5]
    assert len({frozenset(names) for names in selections.values()}) > 1
    for label, expected in selections.items():
        check_segment_tables(inputs, label, expected)
    assert inputs.earlier["segments_and_leads"].sizes["compared_fits"] == 15


# --- A long history scores only the models it needs on Confirmation ---------------------------


@dataclasses.dataclass(frozen=True)
class ConfirmedStudy:
    """A Study's Confirmation step: what it was given and gave, the models named and the rows
    given at each scoring call, and the same step with every compared model scored."""

    inputs: StepInputs
    result: StepResult
    calls: list[tuple[list[str], suite_models.ModelRows]]
    every_model: StepResult

    @property
    def compared(self) -> set[str]:
        """Every model compared on Validation, on any leaderboard."""
        return {name for item in self.inputs.earlier["models"].artifacts
                if item.id.startswith("table:leaderboard-value") for name in item.data["model"]}

    @property
    def chosen(self) -> set[str]:
        """The models each leaderboard marks for Confirmation and the best of each Segment."""
        marked = {name for item in self.inputs.earlier["models"].artifacts
                  if item.id.startswith("table:leaderboard-value")
                  for name in item.data.loc[item.data["checked_on_confirmation"].astype(bool),
                                            "model"]}
        return marked | {name for item in self.inputs.earlier["segments_and_leads"].artifacts
                         if item.id.startswith("table:best-models-value")
                         for name in item.data["best_model"]}

    @property
    def with_segment_tables(self) -> set[str]:
        """The models the Leads' persistence reads, over every view of the Target."""
        profile = artifact_of(self.inputs.earlier["segments_and_leads"],
                              "profile:segments-value").data
        return {name for names in profile["compared_models"].values() for name in names}


def confirmed_study(inputs: StepInputs) -> ConfirmedStudy:
    """The Confirmation step of `inputs`, and the reference it is held to: the same step with
    every compared model scored at its scoring call, as each long history once did."""
    original = steps_explore_confirmation.confirmation_scores_of
    calls = []

    def counted(fits: list[suite_models.FittedModel], chosen: list[str],
                rows: suite_models.ModelRows, seed: int, **options: object
                ) -> suite_models.ModelScores:
        calls.append((list(chosen), rows))
        return original(fits, chosen, rows, seed, **options)

    def every_model(fits: list[suite_models.FittedModel], chosen: list[str],
                    rows: suite_models.ModelRows, seed: int, **options: object
                    ) -> suite_models.ModelScores:
        compared = [fit.name for fit in fits if fit.row not in steps_explore.NOT_COMPARED_ROWS]
        return original(fits, compared, rows, seed, **options)

    results = []
    for scorer in (counted, every_model):
        with fewer_resamples(), pytest.MonkeyPatch.context() as patch:
            patch.setattr(steps_explore_confirmation, "confirmation_scores_of", scorer)
            results.append(steps_explore_confirmation.confirmation(inputs))
    return ConfirmedStudy(inputs=inputs, result=results[0], calls=calls,
                          every_model=results[1])


@pytest.fixture(scope="module", params=["number", "classes"])
def long_history(request: pytest.FixtureRequest,
                 tmp_path_factory: pytest.TempPathFactory) -> ConfirmedStudy:
    """Over three years, with more compared models than have Segment tables: a number Target's
    one leaderboard, or a class Target's three, each with its own five leading models."""
    folder = tmp_path_factory.mktemp(f"long-history-{request.param}")
    if request.param == "number":
        return confirmed_study(segment_study(folder, three_years=True,
                                             also=("knn", "quantile_median")))
    return confirmed_study(class_study(
        folder, three_years=True, also=("linear_svm", "random_forest", "gradient_boosting")))


def test_a_long_history_scores_only_the_chosen_models_and_those_with_segment_tables(
        long_history: ConfirmedStudy) -> None:
    needed = long_history.chosen | long_history.with_segment_tables
    baseline = suite_models.model_name_of("baseline", "full")
    assert long_history.compared - needed - {baseline}, "the Study compares more than it needs"
    assert long_history.with_segment_tables - long_history.chosen, "some are only for the Leads"
    (named, _), = long_history.calls
    assert len(named) == len(set(named)), "each once"
    assert set(named) | {baseline} == needed | {baseline}
    scores = artifact_of(long_history.result, "table:confirmation-scores-value").data
    assert set(scores["model"]) == needed | {baseline}
    coverage = artifact_of(long_history.result, "table:confirmation-coverage-value").data
    assert set(coverage["model"]) == needed | {baseline}


def test_a_long_history_s_kept_scores_leads_and_claims_match_scoring_every_model(
        long_history: ConfirmedStudy) -> None:
    result, reference = long_history.result, long_history.every_model
    kept = {*long_history.calls[0][0], suite_models.model_name_of("baseline", "full")}
    cards = [item.data for item in long_history.inputs.earlier["models"].artifacts
             if item.id.startswith(f"{model_cards.CARD_PREFIX}:")]
    kept_ids = {model_cards.model_id_of("value", name) for name in kept}
    left_out_fits = {f"fit-{card['number']}" for card in cards
                     if card["model_id"] not in kept_ids}
    every_id = {item.id: item for item in reference.artifacts}
    by_model = {item.id for item in result.artifacts
                if isinstance(item.data, pd.DataFrame) and "model" in item.data}
    left_out = 0
    for item in result.artifacts:
        whole = every_id[item.id].data
        if not isinstance(whole, pd.DataFrame):
            assert item.data == whole, item.id
            continue
        if item.id in by_model:
            left_out += int((~whole["model"].isin(kept)).sum())
            whole = whole[whole["model"].isin(kept)]
        # The order of the rows follows the order of scoring, which is free to change.
        # The kept predictions have a column for each model, or for each of its classes.
        columns = [name for name in whole
                   if name != "why_scored" and name.split(" ")[0] not in left_out_fits]
        assert set(item.data) - {"why_scored"} == set(columns), item.id
        order = [name for name in ("model", "class") if name in whole]
        tables = [table[columns].sort_values(order, kind="stable") if order else table[columns]
                  for table in (item.data, whole)]
        pd.testing.assert_frame_equal(*[table.reset_index(drop=True) for table in tables],
                                      obj=item.id)
    assert left_out, "the reference scores models that the step leaves out"
    assert [item for item in result.artifacts if item.id.startswith("table:leads-value")]
    assert sorted(claim.text for claim in result.claims) == sorted(
        claim.text for claim in reference.claims)
    claimed = {name for name in long_history.compared
               if any(f" {name} predicts " in claim.text for claim in result.claims)}
    assert claimed == long_history.chosen, "a model there for the Leads makes no claim"


def test_a_long_history_s_confirmation_table_says_why_each_model_is_there(
        long_history: ConfirmedStudy) -> None:
    scores = artifact_of(long_history.result, "table:confirmation-scores-value")
    why = scores.data.groupby("model")["why_scored"].unique().map(list).to_dict()
    for name, reasons in why.items():
        expected = ("chosen" if name in long_history.chosen
                    else "for the Leads" if name in long_history.with_segment_tables
                    else "baseline")
        assert reasons == [expected], name
    assert "why_scored" in scores.caption, "the caption explains the column"
    assert "Every model compared on Validation is scored here" not in scores.caption
    assert "compared on Validation only" in scores.caption
    links = report.links_of(dataclasses.replace(long_history.inputs, earlier={
        **long_history.inputs.earlier, "confirmation": long_history.result}), ["amount"])
    shown = report_checks.text_of(report_checks.tree_of(
        report_explore_confirmation.table_or_collapsed_html(
            links.artifacts["table:confirmation-scores-value"])))
    assert "compared on Validation only" in shown and "for the Leads" in shown


def test_the_confirmation_caption_opens_shortly_and_counts_confirmation_rows(
        long_history: ConfirmedStudy) -> None:
    # 75's beginner reader, stops 9 and 10.
    scores = artifact_of(long_history.result, "table:confirmation-scores-value")
    opening = scores.caption.split(". ")[0]
    assert len(opening.split()) <= 35, opening
    for name in long_history.chosen:
        assert name in scores.caption, name
    rows = long_history.calls[0][1]
    counts = rows.counts.set_index("part").loc["confirmation"]
    assert (f"{number_text(counts['complete'])} of {number_text(counts['rows'])} "
            "Confirmation rows") in scores.caption


def test_a_long_history_that_leaves_no_model_out_does_not_say_it_did(tmp_path: Path) -> None:
    inputs = segment_study(tmp_path, three_years=True, few=True)
    with fewer_resamples():
        result = steps_explore_confirmation.confirmation(inputs)
    scores = artifact_of(result, "table:confirmation-scores-value")
    board = artifact_of(inputs.earlier["models"], "table:leaderboard-value").data
    assert set(scores.data["model"]) == set(board["model"])
    assert "why_scored" in scores.data
    assert "compared on Validation only" not in scores.caption


def test_a_network_left_out_of_a_long_history_s_scores_still_limits_their_rows(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Every compared model is scored on the rows the network can predict too, so leaving the
    # network out of the scoring must not give the kept models other rows.
    inputs = segment_study(tmp_path, three_years=True, few=True)
    again = steps_explore_confirmation._rows_and_fits_again_of
    confirmation_part = clean_dataset.PARTS.index("confirmation")
    network = suite_models.model_name_of("bayesian_network", "full")
    shared = []

    def with_network(*args: object) -> tuple[suite_models.ModelRows, suite_models.ModelFits]:
        rows, fits = again(*args)
        part = rows.part.copy()
        part[np.flatnonzero(part == confirmation_part)[:40]] = -1
        shared.append(part == confirmation_part)
        ols, = [fit for fit in fits.fits if fit.name == "ols (full)"]
        fit = suite_models.fit_bayesian_network(
            dataclasses.replace(rows, part=part, graph_regression=ols), "full")
        return (dataclasses.replace(rows, graph_rows=dataclasses.replace(rows, part=part)),
                dataclasses.replace(fits, fits=[*fits.fits, fit]))

    monkeypatch.setattr(steps_explore_confirmation, "_rows_and_fits_again_of", with_network)
    study = confirmed_study(inputs)
    (named, rows), = study.calls
    assert network not in named, "it has no Segment table and wasn't chosen"
    assert np.array_equal(rows.part == confirmation_part, shared[0])
    # 75's beginner reader, stop 8: the table has fewer rows for a model it doesn't list.
    caption = artifact_of(study.result, "table:confirmation-scores-value").caption
    counts = rows.counts.set_index("part").loc["confirmation"]
    assert "Bayesian network" in caption
    assert (f"{number_text(counts['complete'])} of {number_text(counts['rows'])} "
            "Confirmation rows") in caption


def test_a_network_that_shares_no_row_is_not_said_to_miss_a_score_no_one_needs(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # 75's beginner reader, stop 7: the network was neither picked nor given a Segment table,
    # so its score isn't missing, and the Leads are still checked.
    inputs = segment_study(tmp_path, three_years=True, few=True)
    again = steps_explore_confirmation._rows_and_fits_again_of
    confirmation_part = clean_dataset.PARTS.index("confirmation")

    def with_network(*args: object) -> tuple[suite_models.ModelRows, suite_models.ModelFits]:
        rows, fits = again(*args)
        part = np.where(rows.part == confirmation_part, -1, rows.part)
        ols, = [fit for fit in fits.fits if fit.name == "ols (full)"]
        fit = suite_models.fit_bayesian_network(
            dataclasses.replace(rows, part=part, graph_regression=ols), "full")
        return (dataclasses.replace(rows, graph_rows=dataclasses.replace(rows, part=part)),
                dataclasses.replace(fits, fits=[*fits.fits, fit]))

    monkeypatch.setattr(steps_explore_confirmation, "_rows_and_fits_again_of", with_network)
    with fewer_resamples():
        result = steps_explore_confirmation.confirmation(inputs)
    caption = artifact_of(result, "table:confirmation-scores-value").caption
    assert "Bayesian network" in caption
    assert "score is unavailable" not in caption
    assert "gap shows again" in caption


def test_each_class_names_its_models_once_above_its_leads(tmp_path: Path) -> None:
    # Both high and low have a Lead at north, where the relationship reverses on Validation.
    table = _rote_feature_rows(480, 0)
    rng = np.random.default_rng(17)
    table["amount"] = rng.normal(size=len(table))
    table["site"] = np.where(table.index % 4 == 0, "north", "south")
    reversed_rows = table["site"].eq("north") & (table.index >= 480)
    score = np.where(reversed_rows, -1, 1) * table["amount"] + rng.normal(0, 0.08, len(table))
    table["value"] = np.array(["low", "middle", "high"])[np.digitize(score, [-0.5, 0.5])]
    table["order_date"] = np.repeat(table["order_date"].to_numpy()[:480], 3)
    inputs = _rote_feature_inputs(tmp_path, table, ["amount"], grouping=True,
                                  kinds={"value": "categorical"})
    models = ["multinomial_logit", "naive_bayes", "lda", "qda", "knn"]
    inputs.run_file["suite"].update(only=models, interactions=0)
    result = through_segments(inputs)["segments_and_leads"]
    selections = artifact_of(result, "profile:segments-value").data["compared_models"]
    sections = report_explore.segments_and_leads(inputs, report.links_of(inputs, ["amount"]))
    root = report_checks.tree_of(sections[1].finding)
    paragraphs = [report_checks.text_of(item) for item in report_checks.elements_of(root)
                  if item.tag == "p"]
    for label in ("high", "low"):
        names = wording.joined_as_list(selections[label])
        named, = [text for text in paragraphs if f"value = {label}" in text and names in text]
        leads_table = artifact_of(result, artifact_id_of("table:leads", "value", label)).data
        assert "site = north" in set(leads_table["segment"])
        first = wording.shown_lead_sentence(leads_table.iloc[0]["sentence"])
        assert paragraphs.index(named) < paragraphs.index(first)


def test_an_interaction_below_fifth_still_finds_segments_without_getting_a_table(
        tmp_path: Path) -> None:
    inputs = interaction_study(tmp_path)
    inputs.run_file["combinations"] = [{"name": "staff by site", "operation": "slope by level",
                                        "columns": ["staff", "site"], "notes": ""}]
    inputs.run_file["suite"]["only"] = ["ols", "robust_regression", "linear_svr",
                                         "elastic_net", "quantile_median"]
    with fewer_resamples():
        models = steps_explore_models.models(inputs)
        inputs.earlier["models"] = models
        scores = artifact_of(models, "table:model-scores-value").data
        board = artifact_of(models, "table:leaderboard-value").data
        # Give the Segments step a Validation ranking where the kept interaction beats
        # its own plain fit but five other fits beat both of them.
        augmented, = [name for name in board["model"] if "(with interactions)" in name]
        plain = augmented.replace("(with interactions)", "(full)")
        for name, error in [(augmented, 100), (plain, 101)]:
            scores.loc[scores["model"] == name, "median_error"] = error
            board.loc[board["model"] == name, "median_error"] = error
        # The Leaderboard's own rows change, since the Segments step reads the Artifact's.
        board[:] = board.sort_values("median_error", kind="stable", ignore_index=True)
        board["slot"] = np.arange(1, len(board) + 1)
        assert board["model"].iloc[5] == augmented
        result = steps_explore_segments.segments_and_leads(inputs)
    inputs.earlier["segments_and_leads"] = result
    profile = artifact_of(result, "profile:segments-value").data
    assert profile["discovery_models"][""] == augmented
    comparison = artifact_of(result, "table:interaction-segments-value")
    assert augmented in comparison.caption and plain in comparison.caption
    check_segment_tables(inputs, "", board["model"].tolist()[:5])


@pytest.mark.scaling
def test_doubling_candidates_from_four_to_eight_builds_only_one_more_segment_table(
        tmp_path: Path) -> None:
    """Measure the Segments step alone, with the baseline included in each count."""
    built = {}
    models = ["ols", "shallow_tree", "linear_svr", "robust_regression", "elastic_net",
              "quantile_median", "knn"]

    def job_at(candidates: int) -> Callable[[], None]:
        folder = tmp_path / str(candidates)
        folder.mkdir()
        inputs = _rote_feature_inputs(folder, _rote_feature_rows(240, 0), ["amount"],
                                      grouping=True, split_date=None)
        inputs.run_file["suite"].update(only=models[:candidates - 1], interactions=0)
        fitted = steps_explore_models.models(inputs)
        inputs.earlier["models"] = fitted
        board = artifact_of(fitted, "table:leaderboard-value").data
        assert board["slot"].count() == candidates

        def measure() -> None:
            result = steps_explore_segments.segments_and_leads(inputs)
            built[candidates] = sum(item.id.startswith("table:segments-value-")
                                    for item in result.artifacts)

        return measure

    with fewer_resamples():
        scaling.check_time_scales(job_at, (4, 8))
    assert built == {4: 4, 8: 5}


def test_a_yes_no_segment_compares_the_median_miss_in_predicted_chances() -> None:
    positions = np.arange(240)
    group = segments.Segment(name="north", kind="naive", columns=["site"],
                             rows=positions[:120])
    best = "logit (with interactions)"
    plain = np.repeat([0.8, 0.1], 120)
    view = steps_explore_segments._View(label="", actual=np.zeros(240), yes_no=True,
                               predicted={best: np.full(240, 0.1), "logit (full)": plain})
    validation = steps_explore_segments._PartRows(
        table=pd.DataFrame(), positions=positions, units=positions, periods=None,
        time_column=None, period_columns={})
    setup = {"target": "late", "interactions": [{"columns": ["staff", "site"]}]}
    with fewer_resamples():
        compared = steps_explore_segments._interaction_segments_of(
            setup, view, [group], validation, best, 0.95)
    assert compared is not None
    assert "chance of yes" in compared.caption
    north = compared.data.set_index("segment").loc["north"]
    assert north.median_error_without_interactions == pytest.approx(0.8)
    assert north.median_error_with_interactions == pytest.approx(0.1)
    assert north.interaction_lead


@dataclasses.dataclass(frozen=True)
class BuiltTables:
    """One `segments.segment_tables_of` call the Segments step made: its arguments, the
    tables it returned, and the resamples drawn for every model and for its first alone."""
    found: list[segments.Segment]
    actual: np.ndarray
    predictions: dict[str, np.ndarray]
    args: tuple[object, ...]
    kwargs: dict[str, object]
    tables: dict[str, pd.DataFrame]
    drawn_for_every_model: int
    drawn_for_one_model: int


def test_the_segments_step_draws_each_segment_s_resamples_once_for_every_model_compared(
        explored: Explored, monkeypatch: pytest.MonkeyPatch) -> None:
    """The Segments step builds a view's compared models' Segment tables together
    (`segments.segment_tables_of`): each table the same as that model's built alone, and each
    Segment's Unit resamples drawn once for the view, as many as for one model alone."""
    built: list[BuiltTables] = []
    real = segments.segment_tables_of

    def drawn_by(build: Callable[[], dict[str, pd.DataFrame]]
                 ) -> tuple[dict[str, pd.DataFrame], int]:
        drawn = []
        real_draw = intervals._units_drawn

        def counted(rng: np.random.Generator, unit_count: int, resamples: int) -> np.ndarray:
            drawn.append(resamples)
            return real_draw(rng, unit_count, resamples)

        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(intervals, "_units_drawn", counted)
            tables = build()
        return tables, sum(drawn)

    def recorded(found: list[segments.Segment], actual: np.ndarray,
                 predictions: dict[str, np.ndarray], *args: object,
                 **kwargs: object) -> dict[str, pd.DataFrame]:
        tables, every = drawn_by(lambda: real(found, actual, predictions, *args, **kwargs))
        first = next(iter(predictions))
        _, one = drawn_by(lambda: real(found, actual, {first: predictions[first]}, *args,
                                       **kwargs))
        built.append(BuiltTables(found, actual, predictions, args, kwargs, tables, every, one))
        return tables

    monkeypatch.setattr(steps_explore_segments, "segment_tables_of", recorded)
    inputs = StepInputs(run_file=read_content(explored.run_folder),
                        earlier=dict(explored.results), study_folder=explored.study_folder)
    with fewer_resamples():
        steps_explore_segments.segments_and_leads(inputs)
        assert any(len(call.predictions) > 1 for call in built)
        for call in built:
            assert call.drawn_for_every_model == call.drawn_for_one_model > 0
            assert list(call.tables) == list(call.predictions)
            for model, predicted in call.predictions.items():
                alone = segments.segment_table_of(call.found, call.actual, predicted,
                                                  *call.args, **call.kwargs)
                pd.testing.assert_frame_equal(call.tables[model], alone, check_exact=True)


# --- Each step's stated work ------------------------------------------------------------------


def test_each_explore_step_leaves_no_size_of_its_stated_cost_not_known(
        explored: Explored) -> None:
    assert stated_work_not_counted(explored.run_folder) == []


def test_the_models_step_counts_the_fits_it_ran_of_each_model(explored: Explored) -> None:
    # naive_bayes is added to the suite, so the models step fits it at least once: its count
    # is the step's own, never the default of 0 for a model a run doesn't fit.
    lines = [line for line in recorded_lines(explored.run_folder)
             if line["step"] == "models" and " · " not in line["piece"]]
    assert lines
    fits = [re.search(r"naive_bayes_fits = ([\d,]+)", line["big_o"]) for line in lines]
    assert all(found is not None for found in fits), [line["big_o"] for line in lines]
    assert sum(int(found.group(1).replace(",", "")) for found in fits) >= 1


# --- Resuming, refusals, wording and memory ---------------------------------------------------


def test_a_stop_inside_a_step_resumes_at_the_target_it_stopped_on(explored: Explored,
                                                                   tmp_path: Path) -> None:
    folder = tmp_path / "study"
    shutil.copytree(explored.study_folder, folder)
    run = opened_run(folder, "first-look-explore")
    # The Objective's notes change, so every step that reads the Objective runs again.
    edit_run_file(run._folder, lambda content: content["objective"].update(notes="again"))
    real_distributions_of = steps_explore_distributions._distributions_of

    def stops_at_late(inputs: StepInputs, target: str) -> StepResult:
        if target == "late":
            raise RuntimeError("stopped while showing late's distributions")
        return real_distributions_of(inputs, target)

    with stub_report_in_place([]), fewer_resamples(), pytest.MonkeyPatch.context() as patch:
        patch.setattr(steps_explore_distributions, "_distributions_of", stops_at_late)
        with pytest.raises(RuntimeError, match="stopped while showing"):
            printed_by(run.go)
        patch.setattr(steps_explore_distributions, "_distributions_of", real_distributions_of)
        patch.setattr(steps_explore_grid, "grid_of", stop_here)
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed), pytest.raises(RuntimeError, match="stop"):
            run.go()
    text = printed.getvalue()
    step_three = text[text.index("Step 3 of 9"):text.index("Step 4 of 9")]
    assert "order_value: done before, kept from its Checkpoint." in step_three
    assert "late: done in" in step_three


def stop_here(*args: object, **kwargs: object) -> StepResult:
    """A step's call that stops the run where it is."""
    raise RuntimeError("stop")


# --- Each fit kept under its own design (D13) -------------------------------------------------


# The Proposal the design study's models step makes to add echo's group aggregates: echo is in
# the full list and pruned out of the pruned one, so accepting it changes the full list alone.
ECHO_FEATURE = "feature:value:group_aggregates:echo:g"
WAITS = "the run waits here for your Decision"


class StoppedFit(Exception):
    """A person's interrupt, in the middle of the models step's fits."""


def design_study(folder: Path) -> Run:
    """A new explore run of a Study of 600 synthetic rows in `folder`: the Target value, read
    from amount, echo (amount again, nearly), reading and the Grouping column g, none missing.
    The pruning step proposes to leave echo out of a pruned list, and the models step proposes
    group aggregates of each number Predictor by g. Its suite searches nothing."""
    eh.new_study(folder)
    rng = np.random.default_rng(4)
    rows = 600
    group = rng.choice(["a", "b", "c", "d"], rows)
    amount = rng.normal(size=rows)
    table = pd.DataFrame({
        "value": 2 * amount + pd.Series(group).map({"a": 0, "b": 1, "c": 2, "d": 3}).to_numpy()
                 + rng.normal(size=rows),
        "amount": amount, "reading": rng.normal(size=rows), "g": group,
        "echo": amount + 0.01 * rng.normal(size=rows)})
    types = {name: {"type": "numeric"} for name in table} | {"g": {"type": "categorical"}}
    column_cache.write_column_cache([table.astype(str)], types, folder / "cache")
    prepared = folder / "prepare.json"
    run_file.write_run_file(prepare_run_file(None), prepared)
    clean_dataset.write_clean_dataset(
        folder / "clean-orders-1", cache_folder=folder / "cache", cached_columns=list(table),
        new_columns={}, part=pd.Series(np.repeat(clean_dataset.PARTS, [360, 120, 120])),
        lineage={"entries": [], "cleaning_scripts": []}, profile={}, run_file=prepared)
    return new_explore_run(folder, {"value": ["amount", "echo", "reading", "g"]},
                           grouping=["g"])


def design_of(row: suite_models.ModelRow, rows: suite_models.ModelRows,
              set_name: str) -> tuple[object, ...]:
    """What a fit of the model `row` on the list `set_name` of `rows` reads: the Target, the
    model, its settings, the list's Predictors with their values, and each row's part."""
    listed = rows.predictor_sets[set_name]
    values = hashlib.sha256()
    for name in listed:
        values.update(np.ascontiguousarray(rows.predictors[name]).tobytes())
    values.update(np.ascontiguousarray(rows.part).tobytes())
    settings = json.dumps(rows.settings.get(row.name, {}), sort_keys=True)
    return rows.target, row.name, settings, tuple(listed), values.hexdigest()


@contextlib.contextmanager
def models_step_fits(stop_after: int | None = None) -> Iterator[list[tuple[object, ...]]]:
    """The design of each plain fit the models step makes for as long as the block runs, in
    the order it makes them (`design_of`); the later steps' fits again aren't counted. Where
    `stop_after` is given, the step stops (`StoppedFit`) as it starts the fit after that
    many."""
    made: list[tuple[object, ...]] = []
    inside = []
    real_fit = suite_models.fit_or_rebuild
    real_models_of = steps_explore_models._models_of

    def counted(row: suite_models.ModelRow, rows: suite_models.ModelRows, set_name: str,
                *args: object) -> object:
        if inside:
            if len(made) == stop_after:
                raise StoppedFit(f"stopped after {stop_after} fits")
            made.append(design_of(row, rows, set_name))
        return real_fit(row, rows, set_name, *args)

    def models_of(*args: object, **kwargs: object) -> StepResult:
        inside.append(True)
        try:
            return real_models_of(*args, **kwargs)
        finally:
            inside.pop()

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(suite_models, "fit_or_rebuild", counted)
        patch.setattr(steps_explore_models, "_models_of", models_of)
        yield made


def to_the_models_decision(run: Run) -> None:
    """`go`, `accept_all` and `decide_warned` through the Run plan and the pruning, then `go`
    to the models step's stop."""
    for _ in range(2):
        printed_by(run.go)
        printed_by(run.accept_all)
        printed_by(lambda: decide_warned(run))
    printed = printed_by(run.go)
    assert "Step 7 of 9" in printed and WAITS in printed, printed


def model_scores_of(run: Run, predictor_set: str) -> list[dict[str, str]]:
    """The Validation scores of each model on `predictor_set`, as the packet's text holds
    them."""
    path = run._folder / "packet" / "table" / "model-scores-value.csv"
    with path.open(encoding="utf-8-sig", newline="") as file:
        return [row for row in csv.DictReader(file) if row["predictor_set"] == predictor_set]


@pytest.fixture(scope="module")
def decided_study(tmp_path_factory: pytest.TempPathFactory
                  ) -> tuple[Path, list[tuple[object, ...]]]:
    """The folder of a `design_study` whose run waits at the models step's Decision, and the
    design of each fit it made on the way. A test that carries the run on copies the folder."""
    folder = tmp_path_factory.mktemp("decided") / "study"
    run = design_study(folder)
    with fewer_resamples(), stub_report_in_place([]), models_step_fits() as made:
        to_the_models_decision(run)
    return folder, made


def test_the_pass_after_the_models_decision_fits_only_the_lists_it_changed(
        decided_study: tuple[Path, list[tuple[object, ...]]], tmp_path: Path) -> None:
    decided, first = decided_study
    shutil.copytree(decided, tmp_path / "study")
    run = opened_run(tmp_path / "study", "explore")
    with fewer_resamples(), stub_report_in_place([]):
        pruned_before = model_scores_of(run, "pruned")
        for proposal in read_content(run._folder)["proposals"]:
            if proposal["step"] == "models":
                answer = "accept" if proposal["id"] == ECHO_FEATURE else "reject"
                printed_by(lambda p=proposal, a=answer: run.decide(p["id"], a,
                                                                   reason="A test's choice."))
        with models_step_fits() as second:
            printed_by(run.go)
    full = [design for design in first if "echo" in design[3]]
    assert first and len(full) < len(first), "fits on a pruned list leaving echo out too"
    assert len(second) == len(full), "only the full list gained echo's aggregates"
    assert not set(second) & set(first), "no fit of a design fitted before is made again"
    assert all("echo_by_g_mean" in design[3] for design in second)
    assert pruned_before
    assert model_scores_of(run, "pruned") == pruned_before, "a fit read back, as made before"


def test_a_models_step_stopped_mid_step_fits_nothing_it_had_finished(
        decided_study: tuple[Path, list[tuple[object, ...]]], tmp_path: Path) -> None:
    _, whole = decided_study
    assert len(whole) > 3, "a models step of more fits than it stops after"
    run = design_study(tmp_path / "stopped")
    with fewer_resamples(), stub_report_in_place([]):
        with models_step_fits(stop_after=3) as before, pytest.raises(StoppedFit):
            to_the_models_decision(run)
        with models_step_fits() as after:
            printed = printed_by(run.go)
    assert len(before) == 3
    assert not set(after) & set(before), "each fit finished before the stop, read back"
    assert sorted(map(repr, before + after)) == sorted(map(repr, whole))
    assert WAITS in printed, printed


def test_a_name_the_suite_lacks_is_refused_with_the_names_it_takes(tmp_path: Path) -> None:
    content = run_file.starting_run_file("explore")
    content["suite"]["add"] = ["western_electric_9"]
    with pytest.raises(Refused, match="western_electric_9") as refused:
        run_file.write_run_file(content, tmp_path / "run.json")
    assert "western_electric_2" in str(refused.value)


def test_a_date_offered_as_a_predictor_is_refused_with_the_columns_made_from_it(
        explored: Explored, tmp_path: Path) -> None:
    folder = tmp_path / "study"
    shutil.copytree(explored.study_folder, folder)
    run = new_explore_run(folder, {"order_value": ["site", "order_date"]}, slug="dated")
    with stub_report_in_place([]), fewer_resamples():
        printed_by(run.go)
        printed_by(run.accept_all)
        with pytest.raises(Refused, match="order_date_day_of_week"):
            printed_by(run.go)


def test_every_proposal_claim_and_print_passes_the_banned_wording_check(
        explored: Explored) -> None:
    texts = list(explored.printed)
    proposals = read_content(explored.run_folder)["proposals"]
    texts += [proposal["evidence"] for proposal in proposals]
    for result in explored.results.values():
        texts += [claim.text for claim in result.claims]
        texts += [entry.note for entry in result.ledger_entries]
        texts += [item.caption for item in result.artifacts]
    lead_table = artifact(explored, "table:leads-order_value").data
    texts += list(lead_table["sentence"])
    for text in texts:
        found = wording.banned_phrases_in(text, is_effects=False, inside_conditional=False)
        assert found == [], text


def test_each_piece_stays_within_the_memory_budget(explored: Explored) -> None:
    record = json.loads((explored.run_folder / "run-record.json").read_text(encoding="utf-8"))
    peaks = {(time["step"], time["piece"]): time["memory_peak_mib"]
             for time in record["step_times"]}
    assert peaks
    # 50,183 rows: far inside the work computer's 1 GB, with room for ten times the rows.
    assert max(peaks.values()) < 150, peaks


# --- Three years: a Lead's persistence is tested on the Confirmation part ---------------------


def test_with_three_years_a_lead_s_persistence_is_tested_on_the_confirmation_part(
        tmp_path: Path) -> None:
    folder = prepared_study(tmp_path / "study", {"orders.csv": three_years_of_orders()})
    run = new_explore_run(folder, {"order_value": ["site", "items", "distance_km"]},
                          grouping=["site"])
    results: list[dict[str, StepResult]] = []
    with stub_report_in_place(results), fewer_resamples():
        go_to_the_end(run, decide_warned)
    lead_tables = [item for item in results[-1]["confirmation"].artifacts
                   if item.id == "table:leads-order_value"]
    assert len(lead_tables) == 1, "made where the Confirmation part can test persistence"
    harbour = lead_tables[0].data[lead_tables[0].data["segment"].str.contains("harbour")]
    assert len(harbour) >= 1
    assert "persistence_not_testable" not in harbour.iloc[0]["not_passed"]
    assert not [item for item in results[-1]["segments_and_leads"].artifacts
                if item.id.startswith("table:leads-")]


def three_years_of_orders(rows: int = 9_000, seed: int = 3) -> pd.DataFrame:
    """Small synthetic orders over three years at five sites, each order its own Unit, with
    harbour's order values missed far more widely than anywhere else, every year, by
    something no column measures."""
    rng = np.random.default_rng(seed)
    sites = rng.choice(["north", "south", "east", "west", "harbour"], rows)
    # Every day of 2023 to 2025 can be drawn, the first and the last are: three whole years.
    day_numbers = rng.integers(0, 1096, rows)
    day_numbers[:2] = [0, 1095]
    days = pd.Timestamp("2023-01-01") + pd.to_timedelta(day_numbers, "D")
    items = rng.integers(1, 10, rows)
    distance = rng.gamma(4.0, 5.0, rows)
    noise = rng.normal(0, 5, rows)
    noise[sites == "harbour"] *= 8
    value = 20 + 6 * items + 0.8 * distance + noise
    return pd.DataFrame({
        "order_id": [f"o{number}" for number in range(rows)],
        "order_date": days.strftime("%Y-%m-%d"), "site": sites,
        "items": items.astype(str), "distance_km": np.round(distance, 2).astype(str),
        "order_value": np.round(value, 2).astype(str)})


# --- Memory as the rows grow ------------------------------------------------------------------


# The rows of the smaller and the larger Study.
GROWTH_ROWS = (20_000, 40_000)
# The models each Target's suite fits there, the search trying each within 2 minutes and
# gradient boosting at the fewest iterations it takes: the yes/no suite, the number suite, the
# interaction screen and the search all run, in seconds. The elastic net that lists the
# search's Predictors reads its stated sample at the fewest rows it takes, 10,000, so the
# sample is at its cap at both of GROWTH_ROWS, as a large run's 50,000 is.
GROWTH_SUITE = {"only": ["baseline", "ols", "logit", "shallow_tree"], "budget": "2 minutes",
                "settings": {"gradient_boosting": {"iterations": 20},
                             "elastic_net": {"rows": 10_000}}}
# The steps the test below holds. None holds its memory flat as its rows double: each reads
# whole columns of the Clean dataset, so its peak grows with them, as test_steps_prepare.py's
# COLUMN_READERS do, and is held to their bound, a few copies of the few columns it reads.
# models is one piece for every Target, its yes/no suite, interaction screen and search among
# it.
HELD_TO_COLUMN_COPIES = ("run_plan_proposal", "clean_dataset_and_objective", "distributions",
                         "predictors_against_targets", "collinearity_and_pruning",
                         "unusual_rows_and_drift", "models", "segments_and_leads",
                         "confirmation")


def two_target_orders(rows: int) -> pd.DataFrame:
    """Small synthetic orders over two years at four sites, each order its own Unit, with a
    number Target, order_value, and a yes/no Target, late, more likely the longer the
    distance; seeded."""
    rng = np.random.default_rng(5)
    days = pd.Timestamp("2024-01-01") + pd.to_timedelta(np.arange(rows) % 731, "D")
    sites = rng.choice(["north", "south", "east", "west"], rows)
    items = rng.integers(1, 10, rows)
    distance = rng.gamma(4.0, 5.0, rows)
    value = 20 + 6 * items + 0.8 * distance + rng.normal(0, 5, rows)
    late = rng.random(rows) < 1 / (1 + np.exp(-(distance - 20) / 6))
    return pd.DataFrame({
        "order_id": [f"o{number}" for number in range(rows)],
        "order_date": days.strftime("%Y-%m-%d"), "site": sites,
        "items": items.astype(str), "distance_km": np.round(distance, 2).astype(str),
        "order_value": np.round(value, 2).astype(str),
        "late": np.where(late, "yes", "no")})


@contextlib.contextmanager
def small_chunks() -> Iterator[None]:
    """Every chunk the Toolbox reads, caches, fits or measures at a time made small, so both of
    GROWTH_ROWS are read in many, as a large file is: 2,000 rows a chunk or slice, a fit's
    or a design's chunk 20,000 values (at least streamed_fits.FEWEST_CHUNK_ROWS rows), and a
    batch of Unit resamples 100,000 weights, so fewer_resamples' batch is at its cap at both
    sizes, as a large run's 2,000 resamples are."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(read, "MOST_ROWS", 2_000)
        for module in [module for name, module in sys.modules.items()
                       if name.startswith("eda_helper.") and hasattr(module, "SLICE_ROWS")]:
            patch.setattr(module, "SLICE_ROWS", 2_000)
        patch.setattr(streamed_fits, "CHUNK_VALUES", 20_000)
        patch.setattr(graph_data, "CHUNK_VALUES", 20_000)
        patch.setattr(collinearity, "DESIGN_CELLS", 20_000)
        patch.setattr(intervals, "WEIGHT_CELLS", 100_000)
        yield


def explored_peaks(folder: Path) -> dict[tuple[str, str], float]:
    """Each step's and piece's memory peak, in MiB, as the runner measures it (tracemalloc), in
    an explore run of both Targets of `two_target_orders` in the prepared Study in `folder`,
    its suite GROWTH_SUITE."""
    predictors = ["site", "items", "distance_km"]
    run = new_explore_run(folder, {"order_value": predictors, "late": predictors},
                          search="default")
    edit_run_file(run._folder, lambda content: content["suite"].update(GROWTH_SUITE))
    with stub_report_in_place([]), fewer_resamples():
        go_to_the_end(run, decide_warned)
    record = json.loads((run._folder / "run-record.json").read_text(encoding="utf-8"))
    peaks = {}
    for entry in record["step_times"]:
        step, piece = entry["step"], entry["piece"]
        # The same Target can have different numbers of fits read back at the two sizes.
        if (step in ("segments_and_leads", "confirmation")
                and "every model fitted again" in piece):
            piece = re.sub(r"\([\d,]+ read back", "(N read back", piece)
        peaks[step, piece] = entry["memory_peak_mib"]
    return peaks


@pytest.mark.scaling
@pytest.mark.slow
def test_each_step_s_memory_grows_by_a_few_column_copies_as_the_rows_double(
        tmp_path: Path) -> None:
    smaller, larger = GROWTH_ROWS
    peaks: dict[int, dict[tuple[str, str], float]] = {}
    with small_chunks():
        for rows in GROWTH_ROWS:
            prepared_study(tmp_path / str(rows), {"orders.csv": two_target_orders(rows)})
        # The larger size runs twice, each in its own copy of its Study, and each step keeps
        # its smaller peak, as test_steps_prepare.py's test_memory_stays_flat_as_the_rows_grow
        # does: a table Python keeps for the whole process grows now and then, in whichever
        # step is running; memory that grows with the rows is in both runs.
        shutil.copytree(tmp_path / str(larger), tmp_path / "again")
        for rows, folder in ((smaller, str(smaller)), (larger, str(larger)),
                             (larger, "again")):
            measured = explored_peaks(tmp_path / folder)
            scaling.keep_smaller_peaks(peaks, rows, measured)
    rows_more = larger - smaller
    # The search can take other stages at the two sizes, so the pieces of both are compared,
    # and each step's largest piece, whichever it is.
    for sizes in peaks.values():
        for step in {step for step, _ in sizes}:
            sizes[step, "its largest piece"] = max(
                peak for (own, _), peak in sizes.items() if own == step)
    peaks[smaller] = {piece: peak for piece, peak in peaks[smaller].items()
                      if piece in peaks[larger]}
    grown = {piece: scaling.bytes_a_row_more(small, peaks[larger][piece], rows_more)
             for piece, small in peaks[smaller].items()}
    for (step, piece), bytes_a_row in sorted(grown.items()):
        print(f"{step} ({piece}): {peaks[smaller][(step, piece)]:.1f} MiB at {smaller:,} rows, "
              f"{peaks[larger][(step, piece)]:.1f} MiB at {larger:,}, {bytes_a_row:.0f} bytes "
              "a row more")
    assert {step for step, _ in grown} >= set(HELD_TO_COLUMN_COPIES)
    held = [piece for piece in grown if piece[0] in HELD_TO_COLUMN_COPIES]
    # A step that reads whole typed columns grows with them, by a few copies of the few
    # columns it reads: under 256 bytes for each row more.
    over = {piece: grown[piece] for piece in held
            if grown[piece] >= scaling.COLUMN_COPIES_BYTES}
    assert over == {}


# --- Confirmation's scoring as its candidates double ------------------------------------------


# How many candidates Confirmation scores in the scaling tests, and twice that.
CANDIDATES = (4, 8)


@cache
def fitted_at_scale() -> tuple[suite_models.ModelRows, list[suite_models.FittedModel]]:
    """A number Target's rows at the smaller of the scaling rows, and the models always fitted
    on them, made once."""
    columns = million_row_columns(scaling.ROWS[0])
    rows = suite_models.model_rows_of(columns, "target", "numeric", MODEL_SETS, seed=3,
                                      level=0.95)
    return rows, suite_models.fitted_models_of(rows).fits


def confirmation_scoring_at(candidates: int) -> Callable[[], object]:
    """Scoring `candidates` candidates once on the Confirmation part, each a fitted model under
    its own name, with the baseline for their skill."""
    rows, fits = fitted_at_scale()
    baseline = [fit for fit in fits if fit.row == "baseline"]
    others = [fit for fit in fits if fit.row != "baseline"]
    chosen = [dataclasses.replace(others[count % len(others)], name=f"candidate {count}")
              for count in range(candidates)]
    every = [*baseline, *chosen]
    names = [fit.name for fit in chosen]

    return lambda: suite_models.confirmation_scores_of(every, names, rows, seed=5)


@pytest.mark.scaling
@pytest.mark.slow
def test_confirmation_s_scoring_at_most_2_5_times_as_long_doubling_the_candidates() -> None:
    with fewer_resamples():
        scaling.check_time_scales(confirmation_scoring_at, CANDIDATES)


@pytest.mark.scaling
@pytest.mark.slow
def test_confirmation_s_scoring_holds_memory_flat_as_the_candidates_double() -> None:
    with fewer_resamples():
        scaling.check_peak_flat(confirmation_scoring_at, CANDIDATES)


# --- Prediction intervals as their rows and levels double -------------------------------------


# How many levels a Grouping column has in the prediction intervals table's scaling test.
INTERVAL_LEVELS = (100_000, 200_000)


def class_coverage_case(count: int) -> tuple[conformal.ConformalSets, np.ndarray, np.ndarray,
                                             list[str], pd.DataFrame]:
    """A three-class Target's calibration on `count` Validation rows by `site`, and the rows'
    actual classes by position, their chances and their Grouping column."""
    rng = np.random.default_rng(35)
    classes = ["a", "b", "c"]
    chances = rng.dirichlet(np.ones(len(classes)), count)
    actual = rng.integers(0, len(classes), count)
    grouping = pd.DataFrame({"site": rng.choice(np.array(["north", "south", None]), count)})
    calibration = conformal.calibrate_sets(np.asarray(classes, dtype=object)[actual],
                                           pd.DataFrame(chances, columns=classes),
                                           coverage=0.8, grouping=grouping)
    return calibration, actual, chances, classes, grouping


def test_a_class_target_s_coverage_hits_match_its_prediction_sets() -> None:
    calibration, actual, chances, classes, grouping = class_coverage_case(3_000)
    hits = steps_explore_model_intervals._coverage_hits_of(
        calibration, actual, chances, classes, grouping, None)
    sets = calibration.prediction_sets(pd.DataFrame(chances, columns=classes),
                                       grouping=grouping)["prediction_set"]
    assert hits.tolist() == [classes[code] in kept for code, kept in zip(actual, sets)]


def class_coverage_hits_at(count: int) -> Callable[[], np.ndarray]:
    """Whether each of `count` rows' actual class is in its calibrated prediction set."""
    calibration, actual, chances, classes, grouping = class_coverage_case(count)
    return lambda: steps_explore_model_intervals._coverage_hits_of(
        calibration, actual, chances, classes, grouping, None)


@pytest.mark.scaling
@pytest.mark.slow
def test_a_class_target_s_coverage_hits_at_most_2_5_times_as_long_doubling_the_rows() -> None:
    scaling.check_time_scales(class_coverage_hits_at, scaling.ROWS)


def prediction_intervals_table_at(levels: int) -> Callable[[], ArtifactData]:
    """The prediction intervals table of one model calibrated by a Grouping column of
    `levels` levels, each with two Validation rows."""
    count = 2 * levels
    grouping = pd.DataFrame({"order": np.repeat(np.arange(levels), 2).astype(str)})
    misses = np.random.default_rng(35).normal(size=count)
    calibration = conformal.calibrate_intervals(misses, np.zeros(count), coverage=0.9,
                                                grouping=grouping)
    rows = many_predictor_rows(1_000, 1)
    return lambda: steps_explore_model_intervals._prediction_intervals_artifact(
        rows, {"ols": calibration}, grouping, 0.9, validation_rows=count, unfit="")


@pytest.mark.scaling
@pytest.mark.slow
def test_the_prediction_intervals_table_at_most_2_5_times_as_long_doubling_the_levels(
        ) -> None:
    table = prediction_intervals_table_at(INTERVAL_LEVELS[0])().data
    assert len(table) == 1 + INTERVAL_LEVELS[0]
    assert table["uses_pooled"].iloc[1:].all()
    assert (table["validation_rows"].iloc[1:] == 2).all()
    scaling.check_time_scales(prediction_intervals_table_at, INTERVAL_LEVELS)


def winner_reformation_at(count: int) -> Callable[[], int]:
    """Visit overlapping Confirmation Segments while their number varies at fixed rows."""
    positions = np.arange(scaling.ROWS[0])
    later = steps_explore_segments._PartRows(
        table=pd.DataFrame({"x": positions}), positions=positions, units=positions,
        periods=None, time_column=None, period_columns={})
    no_positions = np.empty(0, dtype=np.intp)
    rules = {str(index): segments.Segment(
        name=str(index), kind="scan", columns=["x"], rows=no_positions,
        conditions=[segments.SegmentCondition(column="x", low=index)])
        for index in range(count)}
    return lambda: sum(
        len(segment.positions)
        for segment in steps_explore_confirmation._winner_reformed_segments_of(
            later, rules, []))


@pytest.mark.scaling
@pytest.mark.slow
def test_winner_reformation_at_most_2_5_times_as_long_doubling_segments() -> None:
    scaling.check_time_scales(winner_reformation_at, (4, 8))


@pytest.mark.scaling
@pytest.mark.slow
def test_winner_reformation_holds_memory_flat_as_segments_double() -> None:
    scaling.check_peak_flat(winner_reformation_at, (4, 8))


def artifact_ids(explored: Explored) -> set[str]:
    """Every Artifact id the run's steps made."""
    return {item.id for result in explored.results.values() for item in result.artifacts}


def artifact(explored: Explored, artifact_id: str) -> object:
    """The Artifact `artifact_id` some step of the run made."""
    found = [item for result in explored.results.values() for item in result.artifacts
             if item.id == artifact_id]
    assert len(found) == 1, (artifact_id, len(found))
    return found[0]


# --- One way per recurring choice -------------------------------------------------------------


def test_the_declared_family_is_made_from_the_grid_s_result_which_is_left_as_it_was() -> None:
    ranked_id = artifact_id_of("table:tests-ranked", "late")
    ranking = pd.DataFrame({"predictor": ["distance", "site"], "p-value": [0.01, 0.04],
                            "adjusted p-value": [0.02, 0.04]})
    tested = StepResult(
        artifacts=[ArtifactData(id=ranked_id, kind="table", title="", caption="the grid's",
                                n=10, data=ranking)],
        ledger_entries=[LedgerEntry(method="t-test", family="exploratory", shown=True,
                                    columns=["distance"], p_value=0.01, adjusted_p_value=0.02)],
        claims=[Claim(text="Distance goes with late.", n=10, primary=False, citations=[])])
    objective = {"hypotheses": [{"target": "late", "predictors": ["distance"],
                                 "claim": "Longer trips are later."}]}
    declared = steps_explore_grid._as_declared(tested, objective, "late")
    assert [item.id for item in declared.artifacts] == [f"{ranked_id}-declared"]
    assert declared.artifacts[0].data["adjusted p-value"].to_list() == [0.02, 0.04]
    assert [(entry.family, entry.adjusted_p_value) for entry in declared.ledger_entries] == [
        ("declared", 0.02)]
    assert declared.claims[0].primary
    assert declared.claims[0].text.endswith('Declared before the run as: "Longer trips are '
                                            'later."')
    assert tested.artifacts[0].id == ranked_id
    assert tested.artifacts[0].caption == "the grid's"
    assert ranking["adjusted p-value"].to_list() == [0.02, 0.04]
    assert tested.ledger_entries[0].family == "exploratory"
    assert tested.claims[0].text == "Distance goes with late."
    assert not tested.claims[0].primary


def test_a_miss_is_written_in_the_target_s_units_as_every_number_a_person_reads() -> None:
    assert steps_explore_segments._in_units(
        1234.6, "order_value", "dollars", False) == "1,235 dollars"
    assert steps_explore_segments._in_units(-0.123456, "late", "", True) == (
        "\N{MINUS SIGN}0.1235 in chance of a yes")
    assert steps_explore_segments._in_units(41.25, "order_value", "", False) == (
        "41.25 in order_value's units")


def test_each_part_s_score_details_are_named_from_one_table() -> None:
    assert steps_explore_model_details.SCORE_DETAIL_IDS["validation"].error_bins == (
        "table:error-bins")
    assert steps_explore_model_details.SCORE_DETAIL_IDS["confirmation"].confusion == (
        "table:confirmation-confusion")


# --- Model cards: one per fitted model, travelling in the models step's result ----------------


def card_id_of(target: str, model: str) -> str:
    """The id of `target`'s Model card of `model` (such as "ols (full)"):
    `model-card:<target>-<model>-<predictors>`; the prefix alone where `model` is empty."""
    return "model-card:" + "-".join(id_name_of(part) for part in (target, model) if part)


def model_cards_in(result: StepResult, target: str) -> dict[str, ArtifactData]:
    """The Model cards a step's result holds for `target`, by id."""
    prefix = card_id_of(target, "") + "-"
    return {item.id: item for item in result.artifacts if item.id.startswith(prefix)}


def scored_models_of(explored: Explored, target: str) -> list[str]:
    """Each model the models step scored for `target`, such as "ols (full)"."""
    scores = artifact(explored, artifact_id_of("table:model-scores", target)).data
    return [str(model) for model in scores["model"].unique()]


def test_every_fitted_model_has_one_card_made_by_the_models_step(explored: Explored) -> None:
    for target in TARGETS:
        cards = model_cards_in(explored.results["models"], target)
        expected = {card_id_of(target, model)
                    for model in scored_models_of(explored, target)}
        assert set(cards) == expected, target
        for card_id in expected:
            artifact(explored, card_id)  # made once, by the models step alone
            card = cards[card_id].data
            assert card["target"] == target
            if card["model"] != BASELINE_ROW:
                assert card["predictors"], card_id


def test_each_card_s_json_copy_is_in_the_data_packet(explored: Explored) -> None:
    files = packet_files(explored.run_folder)
    for target in TARGETS:
        cards = model_cards_in(explored.results["models"], target)
        assert cards, target
        for card_id, card in cards.items():
            path = f"model-card/{card_id.split(':', 1)[1]}.json"
            assert path in files, path
            written = json.loads((explored.run_folder / "packet" / path).read_text(
                encoding="utf-8"))
            assert written == json.loads(json.dumps(card.data)), card_id


def test_a_card_lists_a_transformed_predictor_with_its_lambda_and_lineage(
        explored: Explored) -> None:
    card = artifact(explored, card_id_of("late", "logit (full)")).data
    assert card["link"] == "logit"
    assert "late" in card["formula"]
    entries = {entry["name"]: entry for entry in card["predictors"]}
    assert [name for name in entries if name in TARGETS["late"]] == TARGETS["late"]
    transformed = entries["distance_km_log"]
    assert transformed["transform"]["lambda"] == 0
    assert transformed["lineage"], "its Lineage, back to its Raw data columns"
    assert any("λ" in step for step in transformed["lineage"])
    assert entries["site"]["transform"] is None


def test_a_card_of_a_model_with_no_formula_holds_its_importances_and_versions(
        explored: Explored) -> None:
    card = artifact(explored, card_id_of("late", "naive_bayes (full)")).data
    assert "scikit-learn" in card["versions"]
    table = card["importances"]["table"]
    assert [entry["predictor"] for entry in table] == [
        entry["name"] for entry in card["predictors"]]
    assert card["importances"]["sample"]["size"] <= understanding.IMPORTANCE_ROWS


def test_a_narrowed_run_s_cards_say_suite_only_chose_each_listed_model(
        narrowed: Narrowed) -> None:
    result = narrowed.result
    for target in TARGETS:
        cards = model_cards_in(result, target)
        assert cards, target
        for card in cards.values():
            chosen = card.data["model"] in NARROWED
            assert card.data["chosen_by_only"] is chosen, card.id
        assert any(card.data["chosen_by_only"] for card in cards.values()), target


# --- Each fitted model saved: handed to the runner, written outside the Data packet -----------


def saved_path_of(card: dict[str, object]) -> str:
    """Where under the run's `models/` folder the model of `card` is saved:
    `<target>/model-<number>.pkl`."""
    return f"{card['target']}/model-{card['number']}.pkl"


def every_card_of(result: StepResult) -> list[dict[str, object]]:
    """Every Model card a step's result holds, of every Target."""
    return [card.data for target in TARGETS
            for card in model_cards_in(result, target).values()]


def test_every_fitted_model_is_saved_in_the_run_s_models_folder(explored: Explored) -> None:
    models = explored.run_folder / "models"
    saved = sorted(path.relative_to(models).as_posix() for path in models.rglob("*.pkl"))
    expected = sorted(saved_path_of(card)
                      for card in every_card_of(explored.results["models"]))
    assert expected
    assert saved == expected


def test_no_saved_model_travels_in_the_data_packet(explored: Explored) -> None:
    assert not [path for path in packet_files(explored.run_folder) if path.endswith(".pkl")]


def test_each_saved_model_s_hash_is_kept_in_models_json_and_on_its_card(
        explored: Explored) -> None:
    models = explored.run_folder / "models"
    recorded = json.loads((models / "models.json").read_text(encoding="utf-8"))
    cards = every_card_of(explored.results["models"])
    assert sorted(recorded) == sorted(saved_path_of(card) for card in cards)
    for card in cards:
        path = saved_path_of(card)
        sha256 = hashlib.sha256((models / path).read_bytes()).hexdigest()
        assert recorded[path] == sha256, path
        assert card["sha256"] == sha256, path


def test_the_models_step_hands_each_model_to_the_runner_and_writes_none(
        narrowed: Narrowed) -> None:
    assert narrowed.models_after == narrowed.models_before
    result = narrowed.result
    handed = [item for item in result.study_items
              if isinstance(item, ModelToWrite)]
    assert sorted((item.target, item.fit.row, item.fit.predictor_set) for item in handed) == (
        sorted((card["target"], card["model"], card["predictor_set"])
               for card in every_card_of(result)))


# --- The guided search: the plain fit beside the search's candidates --------------------------


# The Artifact comparing the winner with the plain fit on the Confirmation part: one row per
# view, its `winner`, its `plain_fit`, and the winner's `gain` on the leaderboard's leading
# measure (larger is better) with its interval `gain_low` to `gain_high`, paired on the shared
# Unit resamples.
SEARCH_GAIN = "table:search-gain"


# --- Model cards: what each model was fitted with, so it can be fitted again ------------------


# The keys every 0.3 Model card holds beyond 0.2's (`test_model_cards`): `dataset`, the
# Clean dataset's folder name; `weights`, the weights its scores and any weighted fit read;
# `left_out`, the rows left out; `loadings`, its components' loadings, None without
# components; `interactions` and `features`, each interaction and rote feature it reads with
# the values fitted on Training; `choices`, each stage's choice; `decision`, its decision rule
# from the stated costs, None without costs; and `conformal`, its interval's or set's
# calibrated value at each level of each Grouping column.
CARD_KEYS_0_3 = ("dataset", "weights", "left_out", "loadings", "interactions", "features",
                 "choices", "decision", "conformal")


def test_every_card_records_what_its_model_was_fitted_with(explored: Explored) -> None:
    for target in TARGETS:
        for card in model_cards_in(explored.results["models"], target).values():
            missing = [key for key in CARD_KEYS_0_3 if key not in card.data]
            assert missing == [], (card.id, missing)
            assert (explored.study_folder / str(card.data["dataset"])).is_dir(), card.id


def test_a_card_records_its_decision_rule_from_the_stated_costs(explored: Explored) -> None:
    for target, rule in (("late", "threshold"), ("priority", "cost-weighted")):
        row = cost_row_of(explored, "table:cost-decision", target)
        decision = artifact(explored, card_id_of(target, str(row["model"]))).data["decision"]
        assert decision["rule"] == rule, target
        if rule == "threshold":
            assert decision["threshold"] == pytest.approx(row["threshold"])
        else:
            assert decision["threshold"] is None
    for card in model_cards_in(explored.results["models"], "order_value").values():
        assert card.data["decision"] is None, "no stated costs, no decision rule"


def test_a_card_records_its_calibrated_interval_at_each_level(explored: Explored) -> None:
    for target, value in (("order_value", "half_width"), ("late", "threshold")):
        table = artifact(explored, artifact_id_of("table:prediction-intervals", target)).data
        assert not table.empty, target
        for model, rows in table.groupby("model", sort=False):
            card = artifact(explored, card_id_of(target, str(model))).data
            conformal_card = card["conformal"]
            assert conformal_card["coverage"] == pytest.approx(
                float(rows["target_coverage"].iloc[0])), model
            recorded = [(entry["grouping_column"], str(entry["level"]), entry[value])
                        for entry in conformal_card["levels"]]
            expected = [(str(row["grouping_column"]), str(row["level"]), row[value])
                        for row in rows.to_dict("records")]
            assert [entry[:2] for entry in recorded] == [entry[:2] for entry in expected]
            np.testing.assert_allclose([entry[2] for entry in recorded],
                                       [entry[2] for entry in expected], err_msg=str(model))


def test_each_saved_model_refits_from_its_card_to_its_pickle_s_predictions(
        explored: Explored) -> None:
    hashes = predictions.read_model_hashes(explored.run_folder)
    assert hashes
    cards = {saved_path_of(card): card for card in every_card_of(explored.results["models"])}
    for path in hashes:
        saved = predictions.open_saved_model(explored.run_folder, *(
            cards[path][name] for name in ("target", "model", "predictor_set")))
        card = saved.card
        columns = open_clean_dataset(explored.study_folder / str(card["dataset"]))
        design = model_cards.design_of(card, columns)
        positions = np.flatnonzero(design.part >= 0)
        assert len(positions), path
        refit = model_cards.refit_of(card, design)
        np.testing.assert_allclose(
            suite_models.predictions_of(refit, design, positions),
            suite_models.predictions_of(saved._fit, design, positions),
            rtol=1e-9, atol=1e-12, err_msg=path)


def test_elastic_net_s_intervals_refused_on_validation_become_a_warning(
        monkeypatch: pytest.MonkeyPatch) -> None:
    def refused(fit: object, rows: object) -> pd.DataFrame:
        raise Refused("The term 'channel=(missing)' is a combination of the terms before it.")

    monkeypatch.setattr(steps_explore_model_details, "elastic_net_inference_of", refused)
    fit = SimpleNamespace(name="elastic_net-all", row="elastic_net", coefficients=None,
                          tree=None)
    rows = SimpleNamespace(target="order_value", level=0.95)

    tables, fit_warnings = steps_explore_model_details._fit_tables_and_warnings_of(
        rows, SimpleNamespace(fits=[fit]))

    assert tables == []
    assert len(fit_warnings) == 1
    assert "elastic_net-all" in fit_warnings[0] and "Validation part" in fit_warnings[0]
    assert "smaller than the Training part" not in fit_warnings[0]
    assert "nothing needs to change" in fit_warnings[0]


# --- 0.7 ticket 50: the pages say only what is so ---------------------------------------------


@pytest.mark.parametrize("name", ["ols", "quantile_median"])
def test_a_coefficient_that_could_not_be_estimated_is_blank_and_its_table_says_why(
        name: str) -> None:
    columns = planted_columns("numeric")
    columns["copy"] = 2 * columns["x1"]
    rows = suite_models.model_rows_of(
        columns, "target", "numeric", {"full": [*MODEL_SETS["full"], "copy"]},
        unit_key="unit", seed=7, level=0.95, generated=frozenset({"copy"}))
    fit, _ = suite_models.fit_with_warnings(suite_models.model_row(name), rows, "full")
    before = suite_models.predictions_of(fit, rows, np.arange(50))
    fits = suite_models.ModelFits(fits=[fit], warnings=[])

    (table,), _ = steps_explore_model_details._fit_tables_and_warnings_of(rows, fits)

    shown = table.data.set_index("term")
    assert shown.loc["copy", ["coefficient", "standard_error", "p_value", "interval_low",
                              "interval_high"]].isna().all()
    estimated = shown.drop(index="copy")["coefficient"]
    assert estimated.notna().all()
    assert estimated["x1"] == pytest.approx(
        fit.coefficients.set_index("term").at["x1", "coefficient"])
    assert "copy" in table.caption
    assert re.search(r"(could not|couldn't) be estimated", table.caption), table.caption
    # A blank is only how it is shown: the fit predicts as it did.
    np.testing.assert_array_equal(suite_models.predictions_of(fit, rows, np.arange(50)), before)
    if name in suite_models.QUANTILE_ROWS:
        # The later steps rebuild a quantile regression from the table this step saved.
        rebuilt = suite_models.quantile_model_of(name, rows, "full", table.data)
        np.testing.assert_allclose(suite_models.predictions_of(rebuilt, rows, np.arange(50)),
                                   before)


def test_a_table_of_estimated_coefficients_says_nothing_of_blanks() -> None:
    rows = suite_models.model_rows_of(planted_columns("numeric"), "target", "numeric",
                                      MODEL_SETS, unit_key="unit", seed=7, level=0.95)
    fits = suite_models.ModelFits(fits=[suite_models.fit_ols(rows, "full")], warnings=[])
    (table,), _ = steps_explore_model_details._fit_tables_and_warnings_of(rows, fits)
    assert table.data["coefficient"].notna().all()
    assert "estimated" not in table.caption


def test_a_pair_is_already_combined_only_where_its_combination_is_this_target_s() -> None:
    def combined(target: str, *entries: dict[str, object]) -> list[bool]:
        fits = SimpleNamespace(fits=[SimpleNamespace(name="shallow_tree (full)",
                                                     split_pairs=[("week", "weekend")])])
        (table,) = steps_explore_model_details._combination_artifacts(
            {"combinations": list(entries)}, target, fits)
        return table.data["already_combined"].tolist()

    made = {"name": "both", "columns": ["weekend", "week"], "operation": "product"}
    for_value = {**made, "parameters": {"target": "order_value"}}
    assert combined("order_value", for_value) == [True]
    assert combined("late", for_value) == [False]
    # A combination that names no Target is every Target's.
    assert combined("late", made) == [True]
    assert combined("late", for_value, {**made, "parameters": {"target": "late"}}) == [True]


def test_both_pages_name_the_leaderboard_winner_s_worst_segment(tmp_path: Path) -> None:
    # OLS and the baseline, fitted before the winner, miss east most, and the winner, the
    # shallow tree, misses the noisy north most. The Confirmation part scores the winner's
    # worst alone.
    table = _rote_feature_rows(480, 0)
    rng = np.random.default_rng(50)
    place = np.arange(len(table)) % 4
    table["site"] = np.select([place == 0, place == 1], ["north", "east"], "south")
    is_high = (place == 1) | (rng.random(len(table)) < 0.1)
    size = np.where(is_high, rng.uniform(1, 2, len(table)), rng.uniform(0, 0.8, len(table)))
    table["amount"] = size
    noise = rng.normal(size=len(table)) * np.where(place == 0, 1, 0.2)
    table["value"] = 20.0 * is_high + noise
    inputs = _rote_feature_inputs(tmp_path, table, ["amount"], grouping=True, split_date=None)
    inputs.run_file["suite"].update(only=["ols", "shallow_tree"], interactions=0)
    result = through_segments(inputs)["segments_and_leads"]
    with fewer_resamples():
        confirmation = steps_explore_confirmation.confirmation(inputs)
    winner = artifact_of(inputs.earlier["models"], "table:leaderboard-value").data["model"][0]
    worst = {}
    for model in ("ols (full)", winner):
        misses = artifact_of(result, artifact_id_of("table:segments", "value", model)).data
        (worst[model],) = misses.loc[misses["worst_looking"], "segment"]
    assert winner == "shallow_tree (full)"
    assert worst[winner] != worst["ols (full)"], "the two models' worst Segments differ"

    on_segments = artifact_of(result, "table:best-models-value").caption
    on_confirmation = artifact_of(confirmation, "table:segments-confirmation-value")
    assert worst[winner] in set(on_confirmation.data["segment"])
    for caption in (on_segments, on_confirmation.caption):
        named = [sentence for sentence in re.split(r"(?<=\.) (?=[A-Z])|: |; ", caption)
                 if "worst" in sentence]
        assert named, caption
        assert worst[winner] in caption, caption
        assert winner in caption
        assert not any(worst["ols (full)"] in sentence for sentence in named), caption
    # Which model's misses made it the worst is said beside it, not only in the list of models.
    assert any(worst[winner] in sentence and winner in sentence
               for sentence in re.split(r"(?<=\.) (?=[A-Z])", on_segments)), on_segments


def test_the_smallest_lists_caption_says_fits_with_interactions_are_not_in_it() -> None:
    found = SimpleNamespace(rows=SimpleNamespace(target="value", target_type="numeric",
                                                 level=0.95),
                            training=np.arange(10), validation=np.arange(5))
    (table,) = steps_explore_model_sizes._smallest_lists_tables(found, [[{"model": "ols"}]])
    (said,) = [sentence for sentence in re.split(r"(?<=\.) (?=[A-Z])", table.caption)
               if "interactions" in sentence]
    assert re.search(r"\b(not|n't|no|leaves? out|left out)\b|n't", said), said


def test_a_small_loss_is_written_with_its_own_digits_never_as_above_a_bound() -> None:
    def said(gain: float) -> str:
        entry = SimpleNamespace(p_value=0.4, interval=(gain - 0.002, gain + 0.002),
                                columns=["items", "site"], estimate=gain, note="pair",
                                artifact_id="table:interaction-tests-late", n=400)
        tested = SimpleNamespace(table=pd.DataFrame({"operation": ["ratio"]}),
                                 ledger_entries=[entry], slope_comparisons={})
        rows = SimpleNamespace(target="late", target_type="boolean", weights=None, level=0.95,
                               generated=frozenset())
        (claim,) = steps_explore_interactions._interaction_claims(tested, rows, "")
        return claim.text

    worse, better = said(-0.0004), said(0.0004)
    assert "0.0004" in worse and "0.0004" in better
    for text in (worse, better):
        assert "above" not in text and "below" not in text, text


def test_the_condition_caption_gives_both_tests_of_a_near_dependency() -> None:
    caption = steps_explore_pruning.CONDITION_CAPTION
    assert "over 30" in caption
    assert re.search(r"two or more coefficients", caption), caption
    assert "half" in caption and "near-dependency" in caption, caption


def test_the_baseline_is_beside_the_models_picked_never_one_of_them() -> None:
    said = steps_explore_confirmation._scored_models_text_of(
        ["logit (full)", "shallow_tree (full)", "baseline (full)"], 0.95)
    assert "beside the baseline" in said
    assert "logit (full) and shallow_tree (full)" in said
    assert "baseline (full)" not in said, said


def test_a_number_column_beside_its_own_log_is_fitted_once_and_the_page_says_which(
        tmp_path: Path) -> None:
    rows = _rote_feature_rows(480, 0)
    rng = np.random.default_rng(51)
    rows["amount"] = rng.lognormal(size=len(rows))
    rows["amount_log"] = np.log(rows["amount"])
    rows["hours"] = rows["amount_log"] + rng.normal(scale=0.5, size=len(rows))
    rows["value"] = rng.normal(size=len(rows))
    inputs = _rote_feature_inputs(tmp_path, rows, ["amount", "amount_log", "hours"])
    profile = steps_explore._profile_of(inputs.earlier, "value")
    paired = {**profile, "transforms": {"amount": "amount_log", "amount_log": "amount"}}
    alone = {**profile, "predictors": ["amount", "hours"], "transforms": {}}

    fit = steps_explore_dataset._number_graph_fit(tmp_path, [paired], {})

    fitted = {"amount", "amount_log"} & set(fit.data["columns"])
    assert len(fitted) == 1, fit.data["columns"]
    (left_out,) = {"amount", "amount_log"} - fitted
    # The link isn't split in two: it is as strong as with one of the pair offered.
    once = steps_explore_dataset._number_graph_fit(tmp_path, [alone], {})
    (link,) = [edge for edge in fit.data["edges"] if "hours" in (edge["first"], edge["second"])]
    (expected,) = [edge for edge in once.data["edges"]
                   if "hours" in (edge["first"], edge["second"])]
    assert link["partial_correlation"] == pytest.approx(expected["partial_correlation"],
                                                        abs=1e-6)
    inputs.earlier["graph"] = StepResult(artifacts=[fit])
    links = report.links_of(inputs, ["amount", "amount_log", "hours"])
    shown = report_checks.text_of(report_checks.tree_of(
        report_explore_grid._number_graph_html(fit, links)))
    assert re.search(rf"\b{left_out}\b", shown), "the page names the one left out"
    assert re.search(rf"\b{fitted.pop()}\b", shown)
