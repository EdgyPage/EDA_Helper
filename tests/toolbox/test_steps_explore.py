"""explore's steps, `eda_helper/steps_explore.py` (build ticket 41), run through the runner
(ticket 37) as a person runs them: `go`, then `accept_all` or `decide`, then `go` again, until
the Report is written.

Most tests read one explore run of the example Study (`eh.example_study`), prepared to its
Clean dataset and then explored with three Targets (a number, a yes/no and an ordered
category), made once for the file. explore's Report is ticket 45's, so each run here writes a
stub Report in its place, which keeps every step's result for the tests to read. The suite's
bootstraps draw `RESAMPLES` resamples here rather than 2,000, so the file runs in minutes; the
steps are the real ones. One test explores three years of small synthetic orders, where a
Lead's persistence can be tested on the Confirmation part. The fills' tests run the models step
again with more of the example's values made missing as the Clean dataset is opened.
"""

from __future__ import annotations

import contextlib
import dataclasses
import hashlib
import io
import json
import re
import shutil
import warnings
from collections.abc import Callable, Iterator
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from statsmodels.regression.quantile_regression import QuantReg

import eda_helper as eh
from eda_helper import intervals, leads, report, report_explore, run_file, segments
from eda_helper import steps_explore, suite_models
from eda_helper import wording, workflows
from eda_helper.artifacts import artifact_id_of, id_name_of
from eda_helper.clean_dataset import open_clean_dataset, write_derived_set
from eda_helper.missing_data import MEAN_DIFFERENCE, MissingDifference
from eda_helper.records import (ArtifactData, Claim, LedgerEntry, Proposal, StepInputs,
                                StepResult)
from eda_helper.refusals import Refused
from eda_helper.run import Run, step_fingerprints_of

import scaling
from test_run_summary import recorded_lines, stated_work_not_counted
from test_suite_models import SETS as MODEL_SETS
from test_suite_models import million_row_columns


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
        result = steps_explore._named_tests_of(requests, profile, columns, 0.95)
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
        monkeypatch.setattr(steps_explore, "missing_differences",
                            lambda *args, **kwargs: differences)
        result = steps_explore._missingness_of(columns, profile, 0.95)
        found = {}
        for artifact, entry, claim in zip(result.artifacts, result.ledger_entries,
                                           result.claims, strict=True):
            assert claim.ledger_id == entry.artifact_id == artifact.id
            found[entry.columns[0]] = artifact.id.casefold()
        assert len(set(found.values())) == len(names)
        return found

    assert ids(names) == ids(list(reversed(names)))

# The bootstraps' resamples in this file: enough for an interval, few enough to run fast.
RESAMPLES = 20
STUB_REPORT = "<!DOCTYPE html><title>explore's stub Report</title>"
TARGETS = {
    "order_value": ["site", "channel", "priority", "items", "distance_km", "travel_minutes",
                    "fuel_cost", "order_date_day_of_week"],
    "late": ["site", "channel", "priority", "items", "distance_km_log"],
    "priority": ["site", "channel", "items"],
}
# The units the Run file names for a Target (0.2 ticket 19 Q16); late and priority name none.
UNITS = {"order_value": "dollars"}
HYPOTHESIS = {"target": "order_value", "predictors": ["priority"],
              "claim": "Orders of higher priority are worth more.", "notes": ""}
# A declared hypothesis per direction: one the data bear out one-sided, one whose estimate goes
# the other way, and one on a test with no one-sided form, which is tested two-sided.
GREATER = {"target": "order_value", "predictors": ["items"], "direction": "greater",
           "claim": "Orders of more items are worth more.", "notes": ""}
OTHER_WAY = {"target": "late", "predictors": ["distance_km_log"], "direction": "less",
             "claim": "Orders that travel farther are late less often.", "notes": ""}
TWO_SIDED_ONLY = {"target": "late", "predictors": ["priority"], "direction": "less",
                  "claim": "Orders of higher priority are late less often.", "notes": ""}
HYPOTHESES = [HYPOTHESIS, GREATER, OTHER_WAY, TWO_SIDED_ONLY]
SUITE_ADD = ["western_electric_2", "two_way_anova:site:channel", "one_proportion:late:0.1",
             "control_chart:distance_km", "naive_bayes"]
# The Targets and Predictors with 1% of their rows missing or more, whose missingness is
# measured against the Target.
MISSINGNESS_FOUND = {("order_value", "distance_km"), ("late", "distance_km_log")}
# Each stop of the explore run, in order: the Run plan, then the pruning Proposals.
STOPS = ["Step 1 of 9: Propose the Run plan", "Step 6 of 9: Measure how much the Predictors",
         "Step 7 of 9: Fit the models"]


@contextlib.contextmanager
def fewer_resamples() -> Iterator[None]:
    """The suite's bootstraps at RESAMPLES resamples, for as long as the block runs."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(intervals, "RESAMPLES", RESAMPLES)
        yield


@contextlib.contextmanager
def stub_report_in_place(results: list[dict[str, StepResult]], *,
                         winner_charts: bool = False) -> Iterator[None]:
    """The prepare and explore Workflows with a stub Report, which keeps the results it is
    given in `results`. When requested, it registers just the winner graphs in the packet."""

    def stub_report(inputs: StepInputs) -> report.ReportPage:
        results.append(inputs.earlier)
        charts = []
        if winner_charts and "confirmation" in inputs.earlier:
            links = report.links_of(inputs, [])
            for profile in report_explore._profiles_of(inputs):
                report_explore._winner_warnings_of(profile, links, inputs.run_file["suite"])
            charts = list(links.drawn.values())
        return report.ReportPage(text=STUB_REPORT, charts=charts)

    with pytest.MonkeyPatch.context() as patch:
        for name, workflow in (("prepare", workflows.PREPARE), ("explore", workflows.EXPLORE)):
            patch.setitem(workflows.WORKFLOWS, name,
                          dataclasses.replace(workflow, report=stub_report))
        yield


def printed_by(call: Callable[[], None]) -> str:
    """What `call` prints."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        call()
    return printed.getvalue()


def edit_run_file(run_folder: Path, change: Callable[[dict[str, object]], None]) -> None:
    """Change the run's Run file by hand, as a text editor would."""
    content = run_file.read_run_file(run_folder / "run.json")
    change(content)
    run_file.write_run_file(content, run_folder / "run.json")


def read_content(run_folder: Path) -> dict[str, object]:
    """The run's Run file."""
    return run_file.read_run_file(run_folder / "run.json")


def go_to_the_end(run: Run, decide: Callable[[Run], None] | None = None) -> list[str]:
    """Call `go`, and after each stop `accept_all` (and `decide`, where given), until the run
    is done; return what each `go` printed."""
    printed = []
    for _ in range(8):
        printed.append(printed_by(run.go))
        if "The run is done" in printed[-1]:
            return printed
        printed_by(run.accept_all)
        if decide is not None:
            printed_by(lambda: decide(run))
    raise AssertionError("The run never finished:\n" + "\n".join(printed))


def decide_warned(run: Run) -> None:
    """Accept, with a reason, each open Proposal that warns (accept_all leaves those)."""
    content = read_content(run._folder)
    for proposal in content["proposals"]:
        if proposal["warn"] and proposal["id"] not in content["decisions"]:
            run.decide(proposal["id"], "accept", reason="Checked; the numbers are as expected.")


def prepared_study(folder: Path, raw: dict[str, pd.DataFrame] | None = None,
                   date_column: str = "order_date") -> Path:
    """A Study in `folder` whose prepare run has written its Clean dataset: the example
    Study's, or one from the Raw data `raw` names, by file name. Return its folder."""
    if raw is None:
        study = eh.example_study(folder)
        sources = ["orders.zip"]
    else:
        study = eh.new_study(folder)
        for name, table in raw.items():
            table.to_csv(folder / "raw" / name, index=False)
        sources = list(raw)
    printed_by(lambda: study.new_run("prepare", "first-look"))

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["raw_data_sources"] = sources
        content["split"]["date_column"] = date_column

    run_folder = folder / "run-prepare-first-look-1"
    edit_run_file(run_folder, name_the_data)
    run = _opened_run(folder, "first-look")

    def decide_dates(run: Run) -> None:
        content = read_content(run._folder)
        if "type:billing_date" in [p["id"] for p in content["proposals"]] and (
                "type:billing_date" not in content["decisions"]):
            run.decide("type:billing_date", {"type": "date", "format": "%d/%m/%Y"},
                       reason="Billing is on the first of each month.")
        decide_warned(run)

    with stub_report_in_place([]):
        go_to_the_end(run, decide_dates)
    return folder


def _opened_run(folder: Path, slug: str) -> Run:
    """The run `slug` of the Study in `folder`, opened quietly."""
    opened = []
    printed_by(lambda: opened.append(eh.open_study(folder).open_run(slug)))
    return opened[0]


def new_explore_run(folder: Path, targets: dict[str, list[str]], *, slug: str = "explore",
                    hypotheses: list[dict[str, object]] | None = None,
                    grouping: list[str] | None = None,
                    suite_add: list[str] | None = None,
                    units: dict[str, str] | None = None) -> Run:
    """A new explore run of the Study in `folder`, reading its Clean dataset, with `targets`
    and their Predictors, and the `units` named for some of them."""
    if units is None:
        units = {}
    printed_by(lambda: _study(folder).new_run("explore", slug))
    (run_folder,) = folder.glob(f"run-explore-{slug}-*")
    (clean_folder,) = folder.glob("clean-*")

    def write_objective(content: dict[str, object]) -> None:
        content["objective"]["question"] = ("What goes with each Target, and where do models "
                                            "miss?")
        content["objective"]["targets"] = [
            {"target": target, "predictors": predictors, "notes": ""}
            for target, predictors in targets.items()]
        for entry in content["objective"]["targets"]:
            if entry["target"] in units:
                entry["units"] = units[entry["target"]]
        content["objective"]["hypotheses"] = hypotheses or []
        content["inputs"]["clean_datasets"] = [clean_folder.name]
        content["columns"]["grouping_columns"] = grouping or []
        content["suite"]["add"] = suite_add or []

    edit_run_file(run_folder, write_objective)
    return _opened_run(folder, slug)


def _study(folder: Path) -> eh.study.Study:
    """The Study in `folder`, opened quietly."""
    opened = []
    printed_by(lambda: opened.append(eh.open_study(folder)))
    return opened[0]


@dataclasses.dataclass
class Explored:
    """The example Study's explore run, run to its end: the Study's and run's folders, what
    each `go` printed, what the packet held at each stop, every step's result, and the models
    each call scoring the Confirmation part was given, by Target."""

    study_folder: Path
    run_folder: Path
    printed: list[str]
    packet_at_stops: list[list[str]]
    results: dict[str, StepResult]
    confirmed: dict[str, list[list[str]]]


def packet_files(run_folder: Path) -> list[str]:
    """Every file of the run's Data packet, by its path in the packet."""
    packet = run_folder / "packet"
    if not packet.is_dir():
        return []
    return sorted(path.relative_to(packet).as_posix() for path in packet.rglob("*.*"))


@pytest.fixture(scope="module")
def explored(tmp_path_factory: pytest.TempPathFactory) -> Explored:
    folder = prepared_study(tmp_path_factory.mktemp("example") / "study")
    run = new_explore_run(folder, TARGETS, slug="first-look-explore", hypotheses=HYPOTHESES,
                          grouping=["site"], suite_add=SUITE_ADD, units=UNITS)
    results: list[dict[str, StepResult]] = []
    printed = []
    packet_at_stops = []
    confirmed: dict[str, list[list[str]]] = {}
    scored_there = steps_explore.confirmation_scores_of

    def counted(fits: list[suite_models.FittedModel], chosen: list[str],
                rows: suite_models.ModelRows, seed: int, *, keep_ranking_draws: bool = False
                ) -> suite_models.ModelScores:
        confirmed.setdefault(rows.target, []).append(list(chosen))
        return scored_there(fits, chosen, rows, seed, keep_ranking_draws=keep_ranking_draws)

    with (stub_report_in_place(results, winner_charts=True), fewer_resamples(),
          pytest.MonkeyPatch.context() as patch):
        patch.setattr(steps_explore, "confirmation_scores_of", counted)
        for _ in range(8):
            printed.append(printed_by(run.go))
            packet_at_stops.append(packet_files(run._folder))
            if "The run is done" in printed[-1]:
                break
            printed_by(run.accept_all)
            printed_by(lambda: decide_warned(run))
    return Explored(study_folder=folder, run_folder=run._folder, printed=printed,
                    packet_at_stops=packet_at_stops, results=results[-1],
                    confirmed=confirmed)


# --- The Run plan gates the suite, and the pruning waits on its Decision ----------------------


def test_the_unusual_rows_and_drift_stub_returns_a_result_without_opening_data() -> None:
    (step,) = [step for step in workflows.WORKFLOWS["explore"].steps
               if step.title == "Find unusual rows and measure drift"]
    result = step.function(StepInputs())
    assert isinstance(result, StepResult)
    assert result.proposals == []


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
    assert (explored.run_folder / "report.html").read_text(encoding="utf-8") == STUB_REPORT


def test_nothing_of_the_suite_runs_before_the_run_plan_s_decision(explored: Explored) -> None:
    first_stop = explored.packet_at_stops[0]
    assert "table/run-plan.csv" in first_stop
    assert all(path.startswith("table/run-plan") for path in first_stop), first_stop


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
    sets = artifact(explored, "profile:models-order_value").data["predictor_sets"]
    assert sets["full"] == TARGETS["order_value"]
    assert sets["pruned"] == [name for name in TARGETS["order_value"]
                              if name not in proposal["change"]["drop"]]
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
    """The columns `names` of the Clean dataset on the Training and Validation parts' rows."""
    (clean_folder,) = explored.study_folder.glob("clean-*")
    columns = open_clean_dataset(clean_folder)
    kept = np.isin(columns["part"].astype(str).to_numpy(), ["training", "validation"])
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
    assert "(95.0% lower bound, one-sided as declared; n = " in text, text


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
    assert all(re.search(r" dollars (higher |lower )?\(95\.0% (CI|lower bound|upper bound)",
                         claim.text) for claim in claims)
    late = [claim for claim in explored.results["predictors_against_targets"].claims
            if claim.target == "late"]
    assert not any("dollars" in claim.text for claim in late)


def test_the_confirmation_part_is_opened_once_per_target(explored: Explored) -> None:
    record = json.loads((explored.run_folder / "run-record.json").read_text(encoding="utf-8"))
    pieces = [opening["piece"] for opening in record["confirmation_openings"]]
    assert sorted(pieces) == sorted(TARGETS)
    scores = artifact(explored, "table:confirmation-scores-order_value")
    # A step can't count the runner's openings, so it claims none: the Report says them.
    assert "opened once for" not in scores.caption
    assert steps_explore.OPENINGS_SENTENCE in scores.caption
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


@pytest.mark.parametrize(("target", "label"), LEADERBOARD_VIEWS)
def test_confirmation_checks_the_winner_and_each_other_family_s_best_in_the_top_slots(
        explored: Explored, target: str, label: str) -> None:
    board = leaderboard(explored, target, label)
    top = board[board["slot"] <= leaderboard_size(explored)]
    winner = top.iloc[0]
    others = top[top["family"] != winner["family"]].drop_duplicates("family")
    checked = board.loc[board["checked_on_confirmation"].astype(bool), "model"].tolist()
    assert checked == [winner["model"], *others["model"]]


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
    saved = steps_explore._saved_ranking_draws(scores, {"mapped", "single Unit"})
    assert saved == {"mapped": [[0.6, 0.3], [None, 0.1]], "single Unit": []}
    restored = steps_explore._ranking_draws_of({"ranking_draws": saved})
    np.testing.assert_array_equal(restored["mapped"], votes)
    assert restored["single Unit"].shape == (0, 2)
    assert steps_explore._ranking_draws_of({"predictor_sets": {"full": ["x1"]}}) is None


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
    winner, runner_up, confirmation_winner = steps_explore._ranked_pair_of(
        rows, validation, scores, [], {"chosen", "baseline"})
    assert (winner, runner_up, confirmation_winner) == ("chosen", "baseline", "baseline")
    names = [f"predictor {index}" for index in range(6)]
    importances = [{"predictor": name, "importance": value}
                   for name, value in zip(names, [0.2, 0.4, None, 0.3, 0.4, 0.9])]
    card = ArtifactData(id=steps_explore.card_id_of(rows.target, winner), kind="test result",
                        title="Model card", caption="", n=0,
                        data={"predictors": [{"name": name} for name in names],
                              "importances": {"table": importances}})
    inputs = StepInputs(earlier={"models": StepResult(artifacts=[card])})
    assert steps_explore._lead_predictors_of(inputs, rows, winner) == [
        names[index] for index in [5, 1, 4, 3, 0]]
    assert steps_explore._lead_predictors_of(inputs, rows, "missing card") == MODEL_SETS["full"]


def test_winner_segment_rules_reform_overlapping_memberships_on_demand(
        monkeypatch: pytest.MonkeyPatch) -> None:
    positions = np.arange(6)
    later = steps_explore._PartRows(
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

    monkeypatch.setattr(steps_explore, "rows_meeting", counted)
    reformed = steps_explore._winner_reformed_segments_of(later, rules, [])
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
            assert steps_explore.WEIGHTS_SENTENCE in artifact(explored, scores_id).caption


def test_a_model_the_suite_names_is_fitted_and_never_proposed() -> None:
    checks = pd.DataFrame([
        {"target": "order_value", "model": "gamma_regression", "proposed": True,
         "reason": "The misses grow with order_value's level."},
        {"target": "order_value", "model": "huber", "proposed": True, "reason": "Pulled."},
        {"target": "order_value", "model": "elastic_net", "proposed": False,
         "reason": "Few terms."}])
    kept = steps_explore._checks_without_named(checks, ["gamma_regression", "elastic_net"])
    assert kept["proposed"].tolist() == [False, True, False]
    assert kept["reason"].iloc[0].startswith("Named in the Run file's suite.add, so it is "
                                             "fitted already and isn't proposed.")
    assert kept["reason"].iloc[2] == "Few terms."
    proposals = suite_models.model_proposals_of(kept, "table:model-checks-order_value")
    assert [proposal.id for proposal in proposals] == ["model:order_value:huber"]


def test_each_quantile_model_is_fitted_once_by_the_models_step_and_only_predicted_after(
        explored: Explored) -> None:
    # The Segments and the Confirmation part's steps rebuild each quantile model from the
    # coefficients the models step fitted: its fits took most of explore's model time at a
    # million rows, three times over.
    inputs = StepInputs(run_file=read_content(explored.run_folder), earlier=explored.results,
                        study_folder=explored.study_folder)
    quantiles = []
    real_fit = QuantReg.fit

    def counted_fit(model: QuantReg, *args: object, **kwargs: object) -> object:
        quantiles.append(kwargs["q"])
        return real_fit(model, *args, **kwargs)

    with fewer_resamples(), pytest.MonkeyPatch.context() as patch:
        patch.setattr(QuantReg, "fit", counted_fit)
        steps_explore.models(inputs)
        # order_value is the one number Target, its models on the full and pruned Predictors.
        assert sorted(quantiles) == [0.5, 0.5, 0.9, 0.9]
        quantiles.clear()
        later = {step: getattr(steps_explore, step)(inputs)
                 for step in ("segments_and_leads", "confirmation")}
    assert quantiles == []
    for step, result in later.items():
        check_same_artifacts(result.artifacts, explored.results[step].artifacts)


PERIOD_LEVELS = ("Period 1 (2025-01-06 to 2025-03-30)",
                 "Period 2 (2025-03-31 to 2025-06-29)", "outside")
PERIOD_SET_NAME = "periods-for-segments-1"


@pytest.fixture(scope="module")
def period_set(explored: Explored) -> str:
    """A saved Period set with rows of every level on both parts of the Split."""
    (clean,) = explored.study_folder.glob("clean-*")
    dates = open_clean_dataset(clean, ["order_date"])["order_date"]
    # Give the saved levels rows in both parts so this test can exercise re-forming
    # without depending on which dates the example's Split happened to hold out.
    values = np.resize(PERIOD_LEVELS, len(dates))
    write_derived_set(explored.study_folder / PERIOD_SET_NAME, clean,
                      {"period": pd.Series(pd.Categorical(values))}, lineage={})
    return PERIOD_SET_NAME


def test_explore_scores_period_levels_as_separate_segments(explored: Explored,
                                                          period_set: str) -> None:
    content = read_content(explored.run_folder)
    content["inputs"]["derived_sets"] = [period_set]
    content["columns"]["period_columns"] = ["period", "order_date"]
    content["objective"]["targets"] = [
        entry for entry in content["objective"]["targets"] if entry["target"] == "order_value"]
    earlier = dict(explored.results)
    inputs = StepInputs(run_file=content, earlier=earlier, study_folder=explored.study_folder)
    earlier["clean_dataset_and_objective"] = steps_explore.clean_dataset_and_objective(inputs)
    with fewer_resamples():
        validation = steps_explore.segments_and_leads(inputs)
    items = {item.id: item.data for item in validation.artifacts}
    best = items["table:best-models-order_value"]
    overall = best.loc[best["segment"] == "overall", "best_model"].item()
    table = items[artifact_id_of("table:segments", "order_value", str(overall))]
    period_rows = table[table["segment"].str.contains("period = ", regex=False)]
    assert set(period_rows["segment"]) == {f"period = {name}" for name in PERIOD_LEVELS}
    assert set(period_rows["columns"]) == {"period"}
    assert "site = north" in set(table["segment"])
    # Confirmation re-forms the ranked, worst-looking naive Segment. Choose one of the
    # Period levels as that Segment so the test does not depend on the model's ranking.
    chosen = table["segment"] == "period = outside"
    assert table.loc[chosen, "ranked"].item()
    table["worst_looking"] = chosen
    earlier["segments_and_leads"] = validation
    with fewer_resamples():
        confirmation = steps_explore.confirmation(inputs)
    (checked,) = [item for item in confirmation.artifacts
                  if item.id == "table:segments-confirmation-order_value"]
    assert "period = outside" in set(checked.data["segment"])


def test_explore_forms_segments_when_the_only_predictor_is_a_period_column(
        explored: Explored, period_set: str, tmp_path: Path) -> None:
    study_folder = tmp_path / "study"
    shutil.copytree(explored.study_folder, study_folder)
    run = new_explore_run(study_folder, {"order_value": ["period"]}, slug="period-only")

    def use_period(content: dict[str, object]) -> None:
        content["inputs"]["derived_sets"] = [period_set]
        content["columns"]["period_columns"] = ["period"]
        content["suite"]["only"] = ["ols"]

    edit_run_file(run._folder, use_period)
    results = []
    with stub_report_in_place(results), fewer_resamples():
        go_to_the_end(run, decide_warned)
    validation = results[-1]["segments_and_leads"]
    (segments,) = [item.data for item in validation.artifacts
                   if item.id == "table:segments-order_value-ols-full"]
    assert set(segments["segment"]) == {"overall", *[f"period = {name}"
                                                    for name in PERIOD_LEVELS]}
    confirmation = results[-1]["confirmation"]
    (checked,) = [item.data for item in confirmation.artifacts
                  if item.id == "table:segments-confirmation-order_value"]
    assert checked["segment"].str.startswith("period = ").any()


def check_same_artifacts(made: list[ArtifactData], kept: list[ArtifactData]) -> None:
    """Fail unless the Artifacts `made` again are those `kept` from the run, each table and
    value the same."""
    assert [item.id for item in made] == [item.id for item in kept]
    for again, before in zip(made, kept, strict=True):
        if isinstance(before.data, pd.DataFrame):
            pd.testing.assert_frame_equal(again.data, before.data, check_exact=True)
        else:
            assert again.data == before.data, before.id
        assert (again.caption, again.n) == (before.caption, before.n), before.id


def test_found_segments_are_scored_again_on_the_confirmation_part(explored: Explored) -> None:
    table = artifact(explored, "table:segments-confirmation-order_value").data
    assert "overall" in set(table["segment"])
    assert len(table) >= 2
    found = table[table["kind"].isin(["tree", "scan"]) & table["ranked"]]
    assert (found["note"] == segments.found_note_of("Confirmation")).all()


def test_the_worst_looking_segment_is_scored_again_or_said_why_not(
        explored: Explored) -> None:
    for target, label in (("order_value", ""), ("late", ""), ("priority", "High")):
        best = artifact(explored, steps_explore.artifact_id_of("table:best-models", target,
                                                               label)).data
        overall = best.loc[best["segment"] == "overall", "best_model"].iloc[0]
        chosen = artifact(explored, steps_explore.artifact_id_of(
            "table:segments", target, label, overall)).data
        again = artifact(explored, steps_explore.artifact_id_of(
            "table:segments-confirmation", target, label))
        worst = chosen.loc[chosen["worst_looking"], "segment"]
        assert len(worst) == 1, target
        assert worst.iloc[0] in set(again.data["segment"]) or (
            "hold no row of the Confirmation part" in again.caption
            and worst.iloc[0] in again.caption), target
    late = artifact(explored, "table:segments-confirmation-late").data
    assert len(late) >= 2, "late's found Segments, a measured range's too, are re-formed"


# --- suite.only: a run narrowed to a list, or to the best of an earlier run ------------------

# A narrowed run's list: gradient boosting for every Target, OLS for the number Target, the
# Logit for the yes/no one and the ordered Logit for the ordered category; Poisson regression
# reads only a count Target, which this run has none of.
NARROWED = ["gradient_boosting", "ols", "logit", "ordered_logit", "poisson"]
# The model a narrowed run fits for every Target, as its skill is measured against it.
BASELINE_ROW = "baseline"


def narrowed_run_file(content: dict[str, object], only: list[str] | str) -> None:
    """Narrow the Run file `content` to `only` (a list of models, or "best"), with no model
    added beyond it: none named in suite.add, no model Proposal accepted."""
    content["suite"]["only"] = only
    models = {row.name for row in suite_models.MODELS}
    content["suite"]["add"] = [name for name in content["suite"]["add"] if name not in models]
    content["decisions"] = {proposal_id: decision
                            for proposal_id, decision in content["decisions"].items()
                            if not proposal_id.startswith("model:")}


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


def test_a_narrowed_run_fits_exactly_the_models_its_list_names(explored: Explored) -> None:
    with fewer_resamples():
        result = steps_explore.models(narrowed_inputs(explored, NARROWED))
    for target in TARGETS:
        expected = listed_for(explored, target, NARROWED)
        assert fitted_rows_of(result, target) == expected, target
        assert ranked_rows_of(result, target) == expected, (
            f"{target}: the leaderboard ranks only the models fitted")


def test_a_listed_model_that_fits_no_target_is_skipped_saying_why(explored: Explored) -> None:
    with fewer_resamples():
        result = steps_explore.models(narrowed_inputs(explored, NARROWED))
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


def best_of_each_family(explored: Explored, target: str) -> set[str]:
    """The best of each family in the top slots (its Run file's suite.leaderboard) of each
    of the example run's leaderboards of `target`, by their Run file names, all but the
    baseline."""
    scores = artifact(explored, artifact_id_of("table:model-scores", target)).data
    row_of = dict(zip(scores["model"], scores["row"], strict=False))
    size = leaderboard_size(explored)
    best = set()
    for view_target, label in LEADERBOARD_VIEWS:
        if view_target == target:
            board = leaderboard(explored, target, label)
            top = board[board["slot"] <= size]
            best |= {row_of[model] for model in top.drop_duplicates("family")["model"]}
    return best - {BASELINE_ROW}


def test_a_best_run_fits_each_family_s_best_from_the_latest_finished_run_s_top_slots(
        explored: Explored) -> None:
    # The example's explore run is the Study's one finished explore run: "best" reads its
    # leaderboards.
    with fewer_resamples():
        result = steps_explore.models(narrowed_inputs(explored, "best"))
    for target in TARGETS:
        expected = best_of_each_family(explored, target)
        assert len(expected) >= 2, target
        assert fitted_rows_of(result, target) == expected, target


def test_a_best_run_against_an_earlier_run_of_other_targets_is_refused_naming_them(
        explored: Explored) -> None:
    def without_priority(content: dict[str, object]) -> None:
        content["objective"]["targets"] = [entry for entry in content["objective"]["targets"]
                                           if entry["target"] != "priority"]

    inputs = narrowed_inputs(explored, "best", without_priority)
    with fewer_resamples(), pytest.raises(Refused, match=r"\bpriority\b") as refused:
        steps_explore.models(inputs)
    assert explored.run_folder.name in str(refused.value), "the earlier run, by its folder"


def test_changing_suite_only_reruns_from_the_models_step_on(explored: Explored,
                                                           tmp_path: Path) -> None:
    folder = tmp_path / "study"
    shutil.copytree(explored.study_folder, folder)
    run = _opened_run(folder, "first-look-explore")
    edit_run_file(run._folder, lambda content: content["suite"].update(only=NARROWED))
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


# --- Fills: a model's missing values given a value, on the Training part only ----------------


# The share of each column's rows the fills' tests make missing, beyond those the example
# already misses: enough that order_value's and late's complete rows would drop more than 10%
# of the Training part, distance_km costing more rows than travel_minutes; with distance_km
# filled, order_value's drop under 10% again.
PLANTED_MISSING = {"distance_km": 0.15, "distance_km_log": 0.15, "travel_minutes": 0.04}
ACCEPTED = {"answer": "accept", "reason": "Fill them rather than drop the rows.",
            "date": "2026-12-06", "new_value": None, "made_in_bulk": False, "stale": False}


@contextlib.contextmanager
def planted_missing() -> Iterator[None]:
    """The Clean dataset explore's steps open with PLANTED_MISSING's share of each column's
    rows missing, the same rows each time it is opened, for as long as the block runs."""
    opened = steps_explore.open_clean_dataset

    def with_missing(folder: Path, names: list[str] | None = None) -> dict[str, pd.Series]:
        columns = opened(folder, names)
        for seed, (name, share) in enumerate(PLANTED_MISSING.items()):
            if name in columns:
                values = columns[name].to_numpy(dtype=np.float64, copy=True)
                values[np.random.default_rng(seed).random(len(values)) < share] = np.nan
                columns[name] = pd.Series(values, name=name)
        return columns

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(steps_explore, "open_clean_dataset", with_missing)
        yield


def models_with_planted_missing(inputs: StepInputs) -> StepResult:
    """The models step run on `inputs` with PLANTED_MISSING planted."""
    with planted_missing(), fewer_resamples():
        return steps_explore.models(inputs)


def order_value_models_planted(explored: Explored,
                               change: Callable[[dict[str, object]], None] | None = None
                               ) -> StepResult:
    """The models step of the example's explore run run again for order_value alone, with
    PLANTED_MISSING planted and its Run file changed by `change`, where given."""
    content = read_content(explored.run_folder)
    content["objective"]["targets"] = [entry for entry in content["objective"]["targets"]
                                       if entry["target"] == "order_value"]
    if change is not None:
        change(content)
    return models_with_planted_missing(StepInputs(run_file=content, earlier=explored.results,
                                                  study_folder=explored.study_folder))


@pytest.fixture(scope="module")
def planted_models(explored: Explored) -> StepResult:
    return order_value_models_planted(explored)


@pytest.fixture(scope="module")
def filled_models(explored: Explored) -> StepResult:

    def accept_the_fill(content: dict[str, object]) -> None:
        content["decisions"]["fill:order_value"] = dict(ACCEPTED)

    return order_value_models_planted(explored, accept_the_fill)


def fill_proposals(result: StepResult) -> list[Proposal]:
    """The fill Proposals of a models step's result."""
    return [proposal for proposal in result.proposals if proposal.id.startswith("fill:")]


def test_a_fill_is_proposed_past_10_percent_ranked_by_the_rows_each_column_costs(
        explored: Explored, planted_models: StepResult) -> None:
    assert fill_proposals(explored.results["models"]) == [], "the example drops under 10%"
    (proposal,) = fill_proposals(planted_models)
    assert proposal.id == "fill:order_value"
    assert proposal.columns[:2] == ["distance_km", "travel_minutes"]
    categories = {"site", "channel", "priority"}
    assert set(proposal.columns) <= set(TARGETS["order_value"]) - categories
    assert proposal.change == {"fills": dict.fromkeys(proposal.columns, "median")}
    assert proposal.evidence.index("distance_km") < proposal.evidence.index("travel_minutes")
    assert "distance_km_was_missing" in proposal.evidence
    made = {item.id for item in planted_models.artifacts}
    assert proposal.artifact_ids and set(proposal.artifact_ids) <= made


def test_an_accepted_fill_fills_its_columns_beside_their_indicators_with_lineage(
        filled_models: StepResult) -> None:
    (entry,) = [entry for entry in filled_models.lineage_entries
                if entry.column == "distance_km" and "filled" in entry.reason]
    assert re.search(r"filled with the Training median [\d.,]+ where missing \([\d,]+ rows\); "
                     r"distance_km_was_missing marks them", entry.reason), entry.reason
    assert entry.step == "models"
    coefficients = artifact_id_of("table:coefficients", "order_value")
    terms = {str(term) for item in filled_models.artifacts
             if item.id.startswith(coefficients) and "term" in item.data
             for term in item.data["term"]}
    assert {"distance_km_was_missing", "travel_minutes_was_missing"} <= terms


def test_the_models_read_the_rows_a_fill_keeps(planted_models: StepResult,
                                               filled_models: StepResult) -> None:
    def training_rows_read(result: StepResult) -> int:
        (rows,) = [item.data for item in result.artifacts
                   if item.id == artifact_id_of("table:model-rows", "order_value")]
        return int(rows.set_index("part").at["training", "complete"])

    assert training_rows_read(filled_models) > training_rows_read(planted_models)


# --- Each step's stated work ------------------------------------------------------------------


def test_each_explore_step_leaves_no_size_of_its_stated_cost_not_known(
        explored: Explored) -> None:
    assert stated_work_not_counted(explored.run_folder) == []


def test_the_models_step_counts_the_fits_it_ran_of_each_model(explored: Explored) -> None:
    # naive_bayes is added to the suite, so the models step fits it at least once: its count
    # is the step's own, never the default of 0 for a model a run doesn't fit.
    lines = [line for line in recorded_lines(explored.run_folder) if line["step"] == "models"]
    assert lines
    fits = [re.search(r"naive_bayes_fits = ([\d,]+)", line["big_o"]) for line in lines]
    assert all(found is not None for found in fits), [line["big_o"] for line in lines]
    assert sum(int(found.group(1).replace(",", "")) for found in fits) >= 1


# --- Resuming, refusals, wording and memory ---------------------------------------------------


def test_a_stop_inside_a_step_resumes_at_the_target_it_stopped_on(explored: Explored,
                                                                   tmp_path: Path) -> None:
    folder = tmp_path / "study"
    shutil.copytree(explored.study_folder, folder)
    run = _opened_run(folder, "first-look-explore")
    # The Objective's notes change, so every step that reads the Objective runs again.
    edit_run_file(run._folder, lambda content: content["objective"].update(notes="again"))
    real_distributions_of = steps_explore._distributions_of

    def stops_at_late(inputs: StepInputs, target: str) -> StepResult:
        if target == "late":
            raise RuntimeError("stopped while showing late's distributions")
        return real_distributions_of(inputs, target)

    with stub_report_in_place([]), fewer_resamples(), pytest.MonkeyPatch.context() as patch:
        patch.setattr(steps_explore, "_distributions_of", stops_at_late)
        with pytest.raises(RuntimeError, match="stopped while showing"):
            printed_by(run.go)
        patch.setattr(steps_explore, "_distributions_of", real_distributions_of)
        patch.setattr(steps_explore, "grid_of", stop_here)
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


# --- Helpers ----------------------------------------------------------------------------------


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


def winner_reformation_at(count: int) -> Callable[[], int]:
    """Visit overlapping Confirmation Segments while their number varies at fixed rows."""
    positions = np.arange(scaling.ROWS[0])
    later = steps_explore._PartRows(
        table=pd.DataFrame({"x": positions}), positions=positions, units=positions,
        periods=None, time_column=None, period_columns={})
    no_positions = np.empty(0, dtype=np.intp)
    rules = {str(index): segments.Segment(
        name=str(index), kind="scan", columns=["x"], rows=no_positions,
        conditions=[segments.SegmentCondition(column="x", low=index)])
        for index in range(count)}
    return lambda: sum(
        len(segment.positions)
        for segment in steps_explore._winner_reformed_segments_of(later, rules, []))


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
    declared = steps_explore._as_declared(tested, objective, "late")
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
    assert steps_explore._in_units(1234.6, "order_value", "dollars", False) == "1,235 dollars"
    assert steps_explore._in_units(-0.123456, "late", "", True) == (
        "\N{MINUS SIGN}0.1235 in chance of a yes")
    assert steps_explore._in_units(41.25, "order_value", "", False) == (
        "41.25 in order_value's units")


def test_each_part_s_score_details_are_named_from_one_table() -> None:
    assert steps_explore.SCORE_DETAIL_IDS["validation"].error_bins == "table:error-bins"
    assert steps_explore.SCORE_DETAIL_IDS["confirmation"].confusion == (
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
    assert [name for name in entries if not name.endswith("_was_missing")] == TARGETS["late"]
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
    assert card["importances"]["sample"]["size"] <= suite_models.IMPORTANCE_ROWS


def test_a_default_run_s_cards_say_suite_only_chose_none(explored: Explored) -> None:
    for target in TARGETS:
        cards = model_cards_in(explored.results["models"], target)
        assert cards, target
        for card in cards.values():
            assert card.data["chosen_by_only"] is False, card.id


def test_a_narrowed_run_s_cards_say_suite_only_chose_each_listed_model(
        explored: Explored) -> None:
    with fewer_resamples():
        result = steps_explore.models(narrowed_inputs(explored, NARROWED))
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
    `<target>/<model>-<predictors>.pkl`."""
    return f"{card['target']}/{card['model']}-{card['predictor_set']}.pkl"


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
        explored: Explored) -> None:
    models = explored.run_folder / "models"
    before = {path: path.stat().st_mtime_ns for path in models.rglob("*")}
    with fewer_resamples():
        result = steps_explore.models(narrowed_inputs(explored, NARROWED))
    assert {path: path.stat().st_mtime_ns for path in models.rglob("*")} == before
    handed = [item for item in result.study_items
              if isinstance(item, steps_explore.ModelToWrite)]
    assert sorted((item.target, item.fit.row, item.fit.predictor_set) for item in handed) == (
        sorted((card["target"], card["model"], card["predictor_set"])
               for card in every_card_of(result)))
