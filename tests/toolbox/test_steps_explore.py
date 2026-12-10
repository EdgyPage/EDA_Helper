"""explore's steps, `eda_helper/steps_explore.py` (build ticket 41), run through the runner
(ticket 37) as a person runs them: `go`, then `accept_all` or `decide`, then `go` again, until
the Report is written.

Most tests read one explore run of the example Study (`eh.example_study`), prepared to its Clean
dataset and then explored with three Targets (a number, a yes/no and an ordered category), made
once for the file. Most read it at a tenth of the example's orders fitting SMALL_SUITE
(`explored`); the tests that need what the full example plants found read it at its full size
and suite (`explored_full`). explore's Report is ticket 45's, so each run here writes a stub
Report in its place, which keeps every step's result for the tests to read. The suite's
bootstraps draw `RESAMPLES` resamples here rather than 2,000, so the file runs in minutes; the
steps are the real ones. One test explores three years of small synthetic orders, where a Lead's
persistence can be tested on the Confirmation part. The fills' tests run the models step again
with more of the example's values made missing as the Clean dataset is opened.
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
import tracemalloc
import warnings
from collections import Counter
from collections.abc import Callable, Iterator
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import report_checks
from statsmodels.regression.quantile_regression import QuantReg

import eda_helper as eh
from eda_helper import cache as column_cache
from eda_helper import example as example_data
from eda_helper import (clean_dataset, intervals, leads, model_cards, report, report_explore,
                        report_explore_models, run_file, steps_explore_interactions)
from eda_helper import conformal, run_plan, search, segments
from eda_helper import (steps_explore, steps_explore_confirmation, steps_explore_dataset,
                        steps_explore_distributions, steps_explore_drift,
                        steps_explore_features, steps_explore_grid, steps_explore_model_rows,
                        steps_explore_models, steps_explore_run_plan, steps_explore_segments,
                        suite_models, understanding)
from eda_helper import wording, workflows
from eda_helper.artifacts import artifact_id_of, artifact_of, id_name_of
from eda_helper.clean_dataset import open_clean_dataset, write_derived_set
from eda_helper.lineage import lineage_json_of
from eda_helper.missing_data import MEAN_DIFFERENCE, MissingDifference
from eda_helper.paths import SPLIT_UNITS_FILE
from eda_helper.records import (
    ArtifactData,
    Claim,
    LedgerEntry,
    LineageEntry,
    ModelToWrite,
    Proposal,
    StepInputs,
    StepResult,
)
from eda_helper.refusals import Refused
from eda_helper.run import Run, step_fingerprints_of

import scaling
import walked_runs
from test_run_plan import explore_run_file, prepare_run_file, write_clean_dataset
from test_run_summary import recorded_lines, stated_work_not_counted
from test_suite_models import SETS as MODEL_SETS
from test_suite_models import many_predictor_rows, million_row_columns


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
    numbers = pd.to_numeric(column.replace("", np.nan), errors="coerce")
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
# The models the small explore run fits: a regression for each Target's type and one tree.
SMALL_SUITE = ["baseline", "ols", "logit", "ordered_logit", "shallow_tree"]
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
                report_explore_models._winner_warnings_of(profile, links,
                                                          inputs.run_file["suite"])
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


def prepared_example(factory: pytest.TempPathFactory, folder: Path) -> Path:
    """`prepared_study(folder)` for the example Study, its prepare run walked once per test
    session (`walked_runs`) and copied into `folder`."""
    return walked_runs.copied_build(factory, "prepared-example", prepared_study, folder)


def prepared_small_example(factory: pytest.TempPathFactory, folder: Path) -> Path:
    """`prepared_example`, of an example Study whose sites take a tenth of the orders (about
    5,000): the same columns, problems and Split, prepared once per test session."""

    def prepared_small(tree: Path) -> Path:
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(example_data, "QUIET_DAY_ORDERS",
                          {site: orders / 10 for site, orders in
                           example_data.QUIET_DAY_ORDERS.items()})
            return prepared_study(tree)

    return walked_runs.copied_build(factory, "prepared-small-example", prepared_small, folder)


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
    and their Predictors, and the `units` named for some of them. Its `suite.search` is "off":
    a test of the search turns it on in a run of its own, so no walk repeats the search."""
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
        content["suite"]["search"] = "off"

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
def explored_full(tmp_path_factory: pytest.TempPathFactory) -> Explored:
    """The example Study's explore run, at its full size and suite: for the tests that need
    what it plants found."""
    folder = prepared_example(tmp_path_factory, tmp_path_factory.mktemp("example") / "study")
    return explored_to_the_end(folder)


@pytest.fixture(scope="module")
def explored(tmp_path_factory: pytest.TempPathFactory) -> Explored:
    """The same explore run of a smaller example (`prepared_small_example`) fitting only
    SMALL_SUITE: for the tests that read the run's shape (its stops, files, ids and wording),
    not what it finds."""
    folder = prepared_small_example(tmp_path_factory,
                                    tmp_path_factory.mktemp("example-small") / "study")
    return explored_to_the_end(folder, only=SMALL_SUITE, decide=keep_hypotheses_predictors)


def keep_hypotheses_predictors(run: Run) -> None:
    """`decide_warned`, but rejecting each Proposal to leave a Predictor out: on the smaller
    example the Run plan offers to leave out items, which a declared hypothesis names."""
    content = read_content(run._folder)
    for proposal in content["proposals"]:
        if proposal["id"].startswith("leave_out:") and proposal["id"] not in (
                content["decisions"]):
            run.decide(proposal["id"], "reject", reason="A declared hypothesis names it.")
    decide_warned(run)


def example_explore_run(folder: Path, *, only: list[str] | None = None) -> Run:
    """A new explore run of the prepared Study in `folder` with TARGETS, HYPOTHESES and
    SUITE_ADD, fitting `only` those models where named: the one place the shared walks'
    suite settings are written."""
    run = new_explore_run(folder, TARGETS, slug="first-look-explore", hypotheses=HYPOTHESES,
                          grouping=["site"], suite_add=SUITE_ADD, units=UNITS)
    if only is not None:
        edit_run_file(run._folder, lambda content: content["suite"].update(only=only))
    return run


def explored_to_the_end(folder: Path, *, only: list[str] | None = None,
                        decide: Callable[[Run], None] = decide_warned) -> Explored:
    """The explore run of the prepared Study in `folder` with TARGETS, HYPOTHESES and
    SUITE_ADD, fitting `only` those models where named, run to its end with a stub Report,
    `decide` deciding what `accept_all` leaves at each stop."""
    run = example_explore_run(folder, only=only)
    results: list[dict[str, StepResult]] = []
    printed = []
    packet_at_stops = []
    confirmed: dict[str, list[list[str]]] = {}
    scored_there = steps_explore_confirmation.confirmation_scores_of

    def counted(fits: list[suite_models.FittedModel], chosen: list[str],
                rows: suite_models.ModelRows, seed: int, *, keep_ranking_draws: bool = False
                ) -> suite_models.ModelScores:
        confirmed.setdefault(rows.target, []).append(list(chosen))
        return scored_there(fits, chosen, rows, seed, keep_ranking_draws=keep_ranking_draws)

    with (stub_report_in_place(results, winner_charts=True), fewer_resamples(),
          pytest.MonkeyPatch.context() as patch):
        patch.setattr(steps_explore_confirmation, "confirmation_scores_of", counted)
        for _ in range(8):
            printed.append(printed_by(run.go))
            packet_at_stops.append(packet_files(run._folder))
            if "The run is done" in printed[-1]:
                break
            printed_by(run.accept_all)
            printed_by(lambda: decide(run))
    return Explored(study_folder=folder, run_folder=run._folder, printed=printed,
                    packet_at_stops=packet_at_stops, results=results[-1],
                    confirmed=confirmed)


# --- The Run plan gates the suite, and the pruning waits on its Decision ----------------------


def test_explore_compares_the_split_and_years_using_only_offered_predictors(
        tmp_path: Path) -> None:
    inputs = _shifted_explore_study(tmp_path)
    with fewer_resamples():
        result = steps_explore_drift.unusual_rows_and_drift(inputs)
    evidence = {item.id: item for item in result.artifacts}
    parts = evidence["table:psi-between-parts-clean-orders-1"].data
    assert set(parts["comparison"].str.lower()) == {"validation", "confirmation"}
    assert set(parts["predictor"]) == {"amount", "reading_0"}
    shifted = parts.loc[parts["predictor"].eq("reading_0")]
    assert (shifted["psi"] > 0.25).all()
    years = evidence["table:psi-between-years-clean-orders-1"].data
    assert len(years["comparison"].unique()) >= 2
    compared = evidence["table:adversarial-validation-clean-orders-1"].data
    assert (compared["auc"] > 0.7).all()
    assert all("reading_0" in names for names in compared["predictors"])
    unusual = evidence["table:unusual-rows-clean-orders-1"].data
    assert len(unusual.loc[unusual["part"].eq("training")]) == 5
    assert unusual["row number"].between(1, 1440).all()
    assert "table:unusual-row-differences-clean-orders-1" in evidence
    assert result.proposals == []


def test_explore_scores_unusual_rows_without_opening_confirmation_for_drift(
        tmp_path: Path) -> None:
    folder = tmp_path / "study"
    eh.new_study(folder)
    _shifted_explore_study(folder)
    run = new_explore_run(folder, {"value": ["amount", "reading_0"]})

    def configure(content):
        content["suite"]["only"] = ["ols"]
        content["suite"]["interactions"] = 0

    edit_run_file(run._folder, configure)
    with fewer_resamples():
        go_to_the_end(run, decide_warned)
    packet = run._folder / "packet" / "table"
    segments_file = packet / "segments-value-ols-full.csv"
    scored = packet_table(segments_file).set_index("segment")
    assert scored.at["unusual rows", "rows"] > 0
    openings = packet_table(packet / "confirmation-openings.csv")
    assert openings[["step", "piece"]].to_dict("records") == [
        {"step": "confirmation", "piece": "value"}]
    summary = packet_table(packet / "run-summary.csv")
    predictor_reads = summary["confirmation_predictors_read_by_adversarial_validation"]
    assert summary.loc[predictor_reads, "step"].tolist() == ["unusual_rows_and_drift"]
    text = (run._folder / "report.html").read_text(encoding="utf-8")
    assert "read Confirmation Predictor values" in text
    assert "does not count as an opening" in text
    assert "shifts inside a year" in text
    assert "unusual rows" in text
    assert report_checks.problems_in_report(run._folder / "report.html", is_effects=False) == []


def test_explore_drift_leaves_out_targets_offered_to_another_target(tmp_path: Path) -> None:
    inputs = _shifted_explore_study(tmp_path)
    inputs.run_file["objective"]["targets"].append(
        {"target": "amount", "predictors": ["reading_0"], "notes": ""})
    inputs.earlier[steps_explore.STEP_TWO] = (
        steps_explore_dataset.clean_dataset_and_objective(inputs))
    with fewer_resamples():
        result = steps_explore_drift.unusual_rows_and_drift(inputs)
    psi, = [item.data for item in result.artifacts
            if item.id.startswith("table:psi-between-parts")]
    assert psi["predictor"].tolist() == ["reading_0", "reading_0"]
    assert result.sizes["adversarial_validation_calls"] == 2


def test_explore_drift_merges_pooling_and_excludes_outcome_lineage_and_split_columns(
        tmp_path: Path) -> None:
    inputs = _shifted_explore_study(tmp_path)
    clean = tmp_path / "clean-orders-1"
    derived = tmp_path / "periods-orders-1"
    value = open_clean_dataset(clean, ["value"])["value"]
    lineage = lineage_json_of([LineageEntry(
        column="outcome_band", step="periods", reason="Group the outcome.",
        raw_columns=["value"])], [])
    write_derived_set(derived, clean, {"outcome_band": value > 0}, lineage=lineage)
    inputs.run_file["inputs"]["derived_sets"] = [derived.name]
    targets = inputs.run_file["objective"]["targets"]
    targets[0]["predictors"].append("outcome_band")
    targets.append({"target": "amount", "predictors": ["site", "reading_0"], "notes": ""})
    inputs.earlier[steps_explore.STEP_TWO] = (
        steps_explore_dataset.clean_dataset_and_objective(inputs))
    value_profile = steps_explore._profile_of(inputs.earlier, "value")
    reserved = ["part", "split_left_out", "split_stratum_weight"]
    value_profile["predictors"].extend(reserved)
    value_profile["types"].update(dict.fromkeys(reserved, "categorical"))
    amount_profile = steps_explore._profile_of(inputs.earlier, "amount")
    amount_profile["top_levels"]["site"] = {"levels": ["north"], "other": "Other"}
    with fewer_resamples():
        first = steps_explore_drift.unusual_rows_and_drift(inputs)
        targets.reverse()
        second = steps_explore_drift.unusual_rows_and_drift(inputs)
    psi = artifact_id_of(steps_explore.PSI_PARTS_ID, clean.name)
    tables = [{item.id: item.data for item in result.artifacts} for result in (first, second)]
    assert set(tables[0][psi]["predictor"]) == {"reading_0", "site"}
    pd.testing.assert_frame_equal(tables[0][psi], tables[1][psi])
    profile, names = steps_explore_drift._drift_predictors_of(
        tmp_path, [value_profile, amount_profile], {"value", "amount"})
    opened = steps_explore._opened_columns(tmp_path, profile, names)
    assert set(opened["site"].cat.categories) == {"north", "Other"}


def _shifted_explore_study(folder: Path) -> StepInputs:
    """Keep each later part distinct in an offered Predictor, across multiple years."""
    count = 480
    table = _rote_feature_rows(count, 1)
    rng = np.random.default_rng(23)
    shifts = np.repeat([0.0, 20.0, 50.0], count)
    values = shifts + rng.normal(size=len(table))
    common = np.sort(values[:count])[::4]
    for start in (count, 2 * count):
        values[start:start + len(common)] = common
    table["reading_0"] = values
    table["value"] = rng.normal(size=len(table)) * np.where(shifts > 0, 4, 1)
    return _rote_feature_inputs(folder, table, ["amount", "reading_0"])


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
    assert all(path.startswith("table/run-plan") or path in blanket_files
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
        explored_full: Explored, target: str, label: str) -> None:
    board = leaderboard(explored_full, target, label)
    top = board[board["slot"] <= leaderboard_size(explored_full)]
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


@pytest.mark.parametrize("target", TARGETS)
def test_the_models_step_calibrates_each_model_s_interval_on_validation_by_site(
        explored_full: Explored, target: str) -> None:
    # The full example: the smaller one's sites are each under the Validation rows a level
    # needs to be calibrated alone.
    table = artifact(explored_full, artifact_id_of("table:prediction-intervals", target)).data
    assert set(table["model"]) >= confirmation_models(explored_full, target)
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
    assert some_level_alone, "the example's sites each have hundreds of Validation rows"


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
    text = (run_folder / "report.html").read_text(encoding="utf-8")
    assert "Coverage fell below the promised share" in text
    assert report_checks.problems_in_report(run_folder / "report.html", is_effects=False) == []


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
    saved = steps_explore_models._saved_ranking_draws(scores, {"mapped", "single Unit"})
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
    kept = steps_explore_models._checks_without_named(
        checks, ["gamma_regression", "elastic_net"])
    assert kept["proposed"].tolist() == [False, True, False]
    assert kept["reason"].iloc[0].startswith("Named in the Run file's suite.add, so it is "
                                             "fitted already and isn't proposed.")
    assert kept["reason"].iloc[2] == "Few terms."
    proposals = suite_models.model_proposals_of(kept, "table:model-checks-order_value")
    assert [proposal.id for proposal in proposals] == ["model:order_value:huber"]


def test_each_quantile_model_is_fitted_once_by_the_models_step_and_only_predicted_after(
        explored_full: Explored) -> None:
    # The Segments and the Confirmation part's steps rebuild each quantile model from the
    # coefficients the models step fitted: its fits took most of explore's model time at a
    # million rows, three times over.
    inputs = StepInputs(run_file=read_content(explored_full.run_folder),
                        earlier=explored_full.results, study_folder=explored_full.study_folder)
    quantiles = []
    real_fit = QuantReg.fit

    def counted_fit(model: QuantReg, *args: object, **kwargs: object) -> object:
        quantiles.append(kwargs["q"])
        return real_fit(model, *args, **kwargs)

    plain = json.loads(json.dumps(inputs.run_file))
    plain["suite"]["search"] = "off"
    with fewer_resamples(), pytest.MonkeyPatch.context() as patch:
        patch.setattr(QuantReg, "fit", counted_fit)
        steps_explore_models.models(dataclasses.replace(inputs, run_file=plain))
        # order_value is the one number Target, its plain fit's models on the full and pruned
        # Predictors and with the accepted interactions; and the skewed Target's CQR low end
        # (0.05 at 90% coverage), whose fit doesn't converge, so its high end is never tried.
        assert sorted(quantiles) == [0.05, 0.5, 0.5, 0.5, 0.9, 0.9, 0.9]
        quantiles.clear()
        later = {step.__name__: step(inputs)
                 for step in (steps_explore_segments.segments_and_leads,
                              steps_explore_confirmation.confirmation)}
    assert quantiles == []
    for step, result in later.items():
        check_same_artifacts(result.artifacts, explored_full.results[step].artifacts)


PERIOD_LEVELS = ("Period 1 (2025-01-06 to 2025-03-30)",
                 "Period 2 (2025-03-31 to 2025-06-29)", "outside")
PERIOD_SET_NAME = "periods-for-segments-1"


@pytest.fixture(scope="module")
def period_set(explored_full: Explored) -> str:
    """A saved Period set with rows of every level on both parts of the Split."""
    (clean,) = explored_full.study_folder.glob("clean-*")
    dates = open_clean_dataset(clean, ["order_date"])["order_date"]
    # Give the saved levels rows in both parts so this test can exercise re-forming
    # without depending on which dates the example's Split happened to hold out.
    values = np.resize(PERIOD_LEVELS, len(dates))
    write_derived_set(explored_full.study_folder / PERIOD_SET_NAME, clean,
                      {"period": pd.Series(pd.Categorical(values))}, lineage={})
    return PERIOD_SET_NAME


def test_explore_scores_period_levels_as_separate_segments(explored_full: Explored,
                                                          period_set: str) -> None:
    content = read_content(explored_full.run_folder)
    content["inputs"]["derived_sets"] = [period_set]
    content["columns"]["period_columns"] = ["period", "order_date"]
    content["objective"]["targets"] = [
        entry for entry in content["objective"]["targets"] if entry["target"] == "order_value"]
    earlier = dict(explored_full.results)
    inputs = StepInputs(run_file=content, earlier=earlier,
                        study_folder=explored_full.study_folder)
    earlier["clean_dataset_and_objective"] = (
        steps_explore_dataset.clean_dataset_and_objective(inputs))
    with fewer_resamples():
        validation = steps_explore_segments.segments_and_leads(inputs)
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
        confirmation = steps_explore_confirmation.confirmation(inputs)
    (checked,) = [item for item in confirmation.artifacts
                  if item.id == "table:segments-confirmation-order_value"]
    assert "period = outside" in set(checked.data["segment"])


def test_explore_forms_segments_when_the_only_predictor_is_a_period_column(
        explored_full: Explored, period_set: str, tmp_path: Path) -> None:
    study_folder = tmp_path / "study"
    shutil.copytree(explored_full.study_folder, study_folder)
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
        result = steps_explore_models.models(narrowed_inputs(explored, NARROWED))
    for target in TARGETS:
        expected = listed_for(explored, target, NARROWED)
        assert fitted_rows_of(result, target) == expected, target
        assert ranked_rows_of(result, target) == expected, (
            f"{target}: the leaderboard ranks only the models fitted")


def test_a_listed_model_that_fits_no_target_is_skipped_saying_why(explored: Explored) -> None:
    with fewer_resamples():
        result = steps_explore_models.models(narrowed_inputs(explored, NARROWED))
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
        explored_full: Explored) -> None:
    # The example's explore run is the Study's one finished explore run: "best" reads its
    # leaderboards.
    with fewer_resamples():
        result = steps_explore_models.models(narrowed_inputs(explored_full, "best"))
    for target in TARGETS:
        expected = best_of_each_family(explored_full, target)
        assert len(expected) >= 2, target
        assert fitted_rows_of(result, target) == expected, target


def test_a_best_run_against_an_earlier_run_of_other_targets_is_refused_naming_them(
        explored: Explored) -> None:
    def without_priority(content: dict[str, object]) -> None:
        content["objective"]["targets"] = [entry for entry in content["objective"]["targets"]
                                           if entry["target"] != "priority"]

    inputs = narrowed_inputs(explored, "best", without_priority)
    with fewer_resamples(), pytest.raises(Refused, match=r"\bpriority\b") as refused:
        steps_explore_models.models(inputs)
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
    opened = clean_dataset.open_clean_dataset

    def with_missing(folder: Path, names: list[str] | None = None) -> dict[str, pd.Series]:
        columns = opened(folder, names)
        for seed, (name, share) in enumerate(PLANTED_MISSING.items()):
            if name in columns:
                values = columns[name].to_numpy(dtype=np.float64, copy=True)
                values[np.random.default_rng(seed).random(len(values)) < share] = np.nan
                columns[name] = pd.Series(values, name=name)
        return columns

    with pytest.MonkeyPatch.context() as patch:
        for module in (steps_explore, steps_explore_dataset, steps_explore_model_rows,
                       steps_explore_segments):
            patch.setattr(module, "open_clean_dataset", with_missing)
        yield


def models_with_planted_missing(inputs: StepInputs) -> StepResult:
    """The models step run on `inputs` with PLANTED_MISSING planted."""
    with planted_missing(), fewer_resamples():
        return steps_explore_models.models(inputs)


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
def planted_models(explored_full: Explored) -> StepResult:
    return order_value_models_planted(explored_full)


@pytest.fixture(scope="module")
def filled_models(explored_full: Explored) -> StepResult:

    def accept_the_fill(content: dict[str, object]) -> None:
        content["decisions"]["fill:order_value"] = dict(ACCEPTED)

    return order_value_models_planted(explored_full, accept_the_fill)


def fill_proposals(result: StepResult) -> list[Proposal]:
    """The fill Proposals of a models step's result."""
    return [proposal for proposal in result.proposals if proposal.id.startswith("fill:")]


def test_a_fill_is_proposed_past_10_percent_ranked_by_the_rows_each_column_costs(
        explored_full: Explored, planted_models: StepResult) -> None:
    assert fill_proposals(explored_full.results["models"]) == [], "the example drops under 10%"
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


# --- Markov blankets found from the Split ----------------------------------------------------


def _blanket_part(rows: int, seed: int, *, other_parent_weight: float,
                  held_out_weight: float) -> pd.DataFrame:
    """A child of delay and order_size, and a separate Target with its own Predictor."""
    rng = np.random.default_rng(seed)
    (staff, delay_noise, order_size, refund_noise, validation_noise, traffic,
     duration_noise) = rng.normal(size=(7, rows))
    delay = 0.8 * staff + delay_noise
    return pd.DataFrame({
        "staff": staff, "delay": delay, "order_size": order_size,
        "refund": 1.2 * delay + other_parent_weight * order_size + refund_noise,
        "validation_only": held_out_weight * delay + validation_noise,
        "traffic": traffic, "duration": traffic + duration_noise,
        "site": rng.choice(["north", "south", "east"], size=rows),
    })


def _planted_blanket_run(folder: Path) -> Run:
    """Make an Explore run with a known Split and no drawn Causal graph."""
    eh.new_study(folder)
    rows_by_part = [4000, 2200, 1300]
    training = _blanket_part(rows_by_part[0], 31, other_parent_weight=1, held_out_weight=0)
    validation = _blanket_part(
        rows_by_part[1], 52, other_parent_weight=0.15, held_out_weight=1.5)
    confirmation = _blanket_part(
        rows_by_part[2], 73, other_parent_weight=1.5, held_out_weight=0)
    table = pd.concat([training, validation, confirmation], ignore_index=True)
    table["unit_id"] = (np.arange(len(table)) // 5).astype(str)
    types = {name: {"type": "numeric"} for name in table}
    types["site"] = {"type": "categorical"}
    types["unit_id"] = {"type": "identifier"}
    cache_folder = folder / "cache-orders"
    column_cache.write_column_cache([table.astype("string")], types, cache_folder)
    prepare_path = folder / "prepare.json"
    run_file.write_run_file(prepare_run_file("unit_id"), prepare_path)
    clean_dataset.write_clean_dataset(
        folder / "clean-orders-1", cache_folder=cache_folder, cached_columns=list(table),
        new_columns={}, part=pd.Series(np.repeat(clean_dataset.PARTS, rows_by_part)),
        lineage={"entries": [], "cleaning_scripts": []}, profile={}, run_file=prepare_path)
    run = new_explore_run(folder, {
        "delay": ["staff", "order_size", "refund", "validation_only", "site"],
        "duration": ["traffic", "site"],
    })
    edit_run_file(run._folder, lambda content: content["suite"].update(only=["ols"]))
    return run


@pytest.fixture(scope="module")
def planted_blanket(tmp_path_factory: pytest.TempPathFactory) -> Run:
    run = _planted_blanket_run(tmp_path_factory.mktemp("blanket") / "study")

    def keep_columns(run: Run) -> None:
        content = read_content(run._folder)
        for proposal in content["proposals"]:
            if proposal["warn"] and proposal["id"] not in content["decisions"]:
                run.decide(proposal["id"], "reject", reason="Checked the recording time.")

    with fewer_resamples():
        go_to_the_end(run, keep_columns)
    return run


def test_explore_warns_and_offers_to_leave_out_a_found_child_without_refusing(
        planted_blanket: Run) -> None:
    content = read_content(planted_blanket._folder)
    offered = [proposal for proposal in content["proposals"]
               if proposal["change"] == {"target": "delay", "leave_out": "refund"}]
    assert len(offered) == 1, "Explore should flag the collider and offer to leave it out."
    (proposal,) = offered
    assert proposal["warn"]
    assert not proposal["refuse"]
    evidence = " ".join([proposal["evidence"], *proposal["warn"]]).lower()
    assert "refund" in evidence and "delay" in evidence
    assert "child" in evidence and "possible" in evidence
    assert (planted_blanket._folder / "report.html").exists()


def _blanket_table_in(text: str, target: str) -> report_checks.Element:
    anchor = report.target_anchor_of(target)
    section = re.search(rf'<section id="{re.escape(anchor)}">(.*?)</section>', text, re.DOTALL)
    assert section is not None
    root = report_checks.tree_of(section.group(1))
    words = report_checks.text_of(root).lower()
    assert "markov blanket" in words, target
    assert "validation" in words
    tables = [item for item in report_checks.elements_of(root) if item.tag == "table"]
    (table,) = [item for item in tables if any(
        header.tag == "th" and "strength" in report_checks.text_of(header).lower()
        for header in report_checks.elements_of(item))]
    return table


def _blanket_cells_of(table: report_checks.Element) -> dict[str, list[str]]:
    """Read the rendered values by the column name at the start of each member row."""
    cells = {}
    for row in report_checks.elements_of(table):
        if row.tag == "tr":
            values = [report_checks.text_of(item).strip()
                      for item in report_checks.elements_of(row) if item.tag == "td"]
            if values:
                cells[values[0]] = values[1:]
    return cells


def test_explore_shows_each_targets_training_blanket_measured_on_validation(
        planted_blanket: Run) -> None:
    text = (planted_blanket._folder / "report.html").read_text(encoding="utf-8")
    delay = _blanket_table_in(text, "delay")
    duration = _blanket_table_in(text, "duration")
    delay_cells = _blanket_cells_of(delay)
    assert set(delay_cells) == {"staff", "order_size", "refund"}
    assert set(_blanket_cells_of(duration)) == {"traffic"}
    # The other parent's adjusted link is much weaker in the 2,200 Validation rows
    # than in either other part. The additional Validation-only link stays out.
    values = " ".join(delay_cells["order_size"])
    strength, low, high = map(float, re.findall(r"0\.\d+", values)[:3])
    assert 0 <= low < strength < high < 0.30
    assert "2,200" in values or "2200" in values


def test_explore_graphs_a_planted_numeric_relationship_once_for_shared_targets(
        planted_blanket: Run) -> None:
    text = (planted_blanket._folder / "report.html").read_text(encoding="utf-8")
    marks = report_checks.elements_of(report_checks.tree_of(text))
    graphs = [mark for mark in marks
              if mark.tag == "svg" and "undirected-graph" in mark.classes()]
    assert len(graphs) == 1, "The two Targets share one Gaussian graphical model."
    edges = [report_checks.text_of(mark) for mark in report_checks.elements_of(graphs[0])
             if "edge" in mark.classes()]
    assert any("duration" in edge and "traffic" in edge for edge in edges)
    text = report_checks.text_of(graphs[0])
    assert "site" not in text
    assert "unit_id" not in text


def test_explore_fits_the_shared_number_graph_once_and_reuses_it(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run = _planted_blanket_run(tmp_path / "study")
    fits = []
    fit = steps_explore_dataset.gaussian_graphical_model_of

    def counted(columns: dict[str, np.ndarray], **options: object) -> object:
        fits.append(list(columns))
        return fit(columns, **options)

    monkeypatch.setattr(steps_explore_dataset, "gaussian_graphical_model_of", counted)
    printed_by(run.go)
    printed_by(run.accept_all)
    printed_by(lambda: run.decide("leave_out:delay:refund", "accept",
                                 reason="Refund is recorded after delay."))
    with fewer_resamples():
        go_to_the_end(run, decide_warned)
        printed_by(run.go)
    assert fits == [["delay", "staff", "order_size", "validation_only", "duration", "traffic"]]


def _split_graph_sources(folder: Path) -> tuple[np.ndarray, np.ndarray]:
    """A dataset for the blanket and a second source chosen after leaving out refund."""
    original = open_clean_dataset(folder / "clean-orders-1")
    parts = original[clean_dataset.PART_COLUMN]
    marked = pd.Series(False, index=parts.index)
    marked.iloc[[0, 1, 4000, 4001]] = True
    units = np.arange(len(parts)) // 4
    full = [name for name in original if name != clean_dataset.PART_COLUMN]
    for dataset, names in [
        ("clean-orders-2", full),
        ("clean-review-1", ["delay", "staff", "order_size", "site", "unit_id"]),
    ]:
        clean_dataset.write_clean_dataset(
            folder / dataset, cache_folder=folder / "cache-orders", cached_columns=names,
            new_columns={clean_dataset.LEFT_OUT_COLUMN: marked}, part=parts,
            lineage={"entries": [], "cleaning_scripts": []}, profile={},
            run_file=folder / "prepare.json", split_units=units)
    validation_only = original["validation_only"].copy()
    validation_only.iloc[2:42] = np.nan
    entry = LineageEntry(column="validation_only", step="features",
                         reason="Copied the column and removed values from 40 rows",
                         raw_columns=["validation_only"])
    write_derived_set(folder / "features-review-1", folder / "clean-review-1",
                      {"validation_only": validation_only},
                      {"entries": [dataclasses.asdict(entry)], "cleaning_scripts": []})
    return np.flatnonzero((parts == "training").to_numpy() & ~marked.to_numpy()), units


def test_explore_keeps_blanket_evidence_after_a_decision_moves_the_target(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    folder = tmp_path / "study"
    run = _planted_blanket_run(folder)
    expected_rows, expected_units = _split_graph_sources(folder)

    def new_sources(content: dict[str, object]) -> None:
        content["inputs"]["clean_datasets"] = ["clean-review-1", "clean-orders-2"]
        content["inputs"]["derived_sets"] = ["features-review-1"]

    edit_run_file(run._folder, new_sources)
    fits = []
    fit = steps_explore_dataset.gaussian_graphical_model_of

    def counted(columns: dict[str, np.ndarray], *, training: np.ndarray,
                unit_codes: np.ndarray, seed: int) -> object:
        np.testing.assert_array_equal(training, expected_rows)
        np.testing.assert_array_equal(unit_codes, expected_units)
        fits.append(set(columns))
        return fit(columns, training=training, unit_codes=unit_codes, seed=seed)

    monkeypatch.setattr(steps_explore_dataset, "gaussian_graphical_model_of", counted)
    printed_by(run.go)
    proposal_id = "leave_out:delay:refund"
    (proposal,) = [item for item in read_content(run._folder)["proposals"]
                   if item["id"] == proposal_id]
    assert any("Training search in clean-orders-2" in sentence for sentence in proposal["warn"])
    printed_by(run.accept_all)
    printed_by(lambda: run.decide(proposal_id, "accept", reason="Refund follows delay."))
    with fewer_resamples():
        go_to_the_end(run, decide_warned)
        printed_by(run.go)
    assert fits == [
        {"delay", "staff", "order_size", "validation_only"}, {"duration", "traffic"},
    ]
    text = (run._folder / "report.html").read_text(encoding="utf-8")
    words = " ".join(report_checks.text_of(report_checks.tree_of(text)).split())
    assert "Source data for the blanket is clean-orders-2." in words
    assert "validation_only from features-review-1" in words
    assert "The fit considered all 3,998 eligible Training rows." in words
    assert "40 eligible Training rows had a missing" in words
    assert "kept number Predictors across all Targets that use this Clean dataset" in words
    table = _blanket_table_in(text, "delay")
    delay = _blanket_cells_of(table)
    assert "2,198" in delay["refund"] or "2198" in delay["refund"]
    assert "550" in delay["refund"]
    refund = f"#{report.lineage_anchor_of('refund')}"
    assert any(item.attributes.get("href") == refund
               for item in report_checks.elements_of(table))
    source_file = "packet/record/markov-blanket-source-delay.json"
    assert f'href="{source_file}"' in text
    source = json.loads((run._folder / source_file).read_text(encoding="utf-8"))
    assert source["clean_dataset"] == source["column_sources"]["refund"] == "clean-orders-2"
    assert "The blanket read this column from clean-orders-2" in words
    fitted = f"#{report.lineage_anchor_of('validation_only')}"
    assert f'href="{fitted}">validation_only</a> from features-review-1' in text
    assert "The number graph read this column from features-review-1" in words


@pytest.mark.parametrize("damaged_saved_units", [False, True])
def test_the_number_graph_explains_when_legacy_units_cannot_be_recovered(
        tmp_path: Path, damaged_saved_units: bool) -> None:
    folder = tmp_path / "study"
    run = _planted_blanket_run(folder)
    clean = folder / "clean-orders-1"
    edit_run_file(clean, lambda content: content["split"].update(unit_key="missing_unit"))
    if damaged_saved_units:
        np.save(clean / SPLIT_UNITS_FILE, np.array([-1]))
    result = steps_explore_dataset.clean_dataset_and_objective(
        StepInputs(run_file=read_content(run._folder), study_folder=folder))
    fit, = [item for item in result.artifacts if item.id.startswith("record:number-graph-")]
    assert fit.data["sample"] is None
    assert fit.data["penalty"] is None
    assert "needs the saved Unit groups" in fit.data["why_not_fitted"]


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
    if named:
        content["columns"]["features"] = {"date_pairs": [["order_date", "ship_date"]],
                                          "holidays": "dates.csv", "lags": ["amount"]}
        holidays = folder / "holidays"
        holidays.mkdir()
        (holidays / "dates.csv").write_text("date\n2022-01-02\n", encoding="utf-8")
    inputs = StepInputs(run_file=content, study_folder=folder)
    return dataclasses.replace(inputs, earlier={
        steps_explore.STEP_TWO: steps_explore_dataset.clean_dataset_and_objective(inputs),
        steps_explore_models.PRUNING_STEP: StepResult(),
    })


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


def test_explore_screens_tests_and_links_the_planted_interaction(tmp_path: Path) -> None:
    inputs = interaction_study(tmp_path)
    with fewer_resamples():
        result = steps_explore_models.models(inputs)
    proposal, = [item for item in result.proposals if item.id.startswith("interaction:")
                 and item.change["operation"] == "slope by level"]
    assert set(proposal.columns) == {"staff", "site"}
    evidence = {item.id: item for item in result.artifacts}
    assert set(proposal.artifact_ids) <= evidence.keys()
    claims = [claim for claim in result.claims if claim.ledger_id
              and any(name in claim.citations for name in proposal.artifact_ids)]
    assert any(claim.n == 320 for claim in claims)
    assert any(entry.method == "Interaction features" and entry.p_value is not None
               for entry in result.ledger_entries)


def test_zero_interactions_skips_the_screen(tmp_path: Path) -> None:
    inputs = interaction_study(tmp_path)
    inputs.run_file["suite"]["interactions"] = 0
    with fewer_resamples():
        result = steps_explore_models.models(inputs)
    assert not any(item.id.startswith("table:interaction-") for item in result.artifacts)
    assert not any(item.id.startswith("interaction:") for item in result.proposals)


def test_saved_interactions_fit_the_plain_and_augmented_suite_together(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    inputs = interaction_study(tmp_path)
    inputs.run_file["combinations"] = [{
        "name": "staff by site", "operation": "slope by level", "columns": ["staff", "site"],
        "notes": "",
    }]
    calls = []
    original = steps_explore_model_rows.fitted_models_of

    def track(rows, *args, **kwargs):
        calls.append(tuple(rows.predictor_sets))
        return original(rows, *args, **kwargs)

    monkeypatch.setattr(steps_explore_model_rows, "fitted_models_of", track)
    with fewer_resamples():
        steps_explore_models.models(inputs)
    assert calls == [("full", "with interactions")]


def test_accept_all_saves_and_replays_a_fitted_interaction(tmp_path: Path) -> None:
    from eda_helper.lineage import read_lineage

    run = _fitted_interaction_run(tmp_path / "study")
    content = read_content(run._folder)
    saved, = [item for item in content["combinations"] if item["operation"] == "slope by level"]
    lineage, _ = read_lineage(run._folder)
    entries = [item for item in lineage if item.column.startswith(saved["name"] + "=")]
    assert len(entries) == 2
    for entry in entries:
        assert entry.step == "models"
        assert set(entry.raw_columns) == {"staff", "site"}
        assert entry.reason.startswith("Candidate 1 in the Training screen used slope by level")
        assert "Validation rows" in entry.reason and "95.0% paired interval" in entry.reason
        assert entry.artifact_id == "table:interaction-candidates-value"
        assert entry.decision_id == saved["parameters"]["decision_id"]
        assert entry.accepted_in_bulk
    before = (run._folder / "report.html").read_text(encoding="utf-8")
    assert saved["name"] in before
    assert "OLS" in before and "Validation" in before
    board = packet_table(run._folder / "packet" / "table" / "leaderboard-value.csv")
    checked = set(board.loc[board.checked_on_confirmation, "model"])
    assert {"ols (full)", "ols (with interactions)"} <= checked
    printed = printed_by(run.go)
    assert "Report rebuilt; no step ran." in printed
    assert read_content(run._folder)["combinations"] == content["combinations"]

    edit_run_file(run._folder, lambda content: content["suite"].update(interactions=0))
    with fewer_resamples(), pytest.warns(UserWarning, match="Confirmation part has now"):
        run.go()
    kept, _ = read_lineage(run._folder)
    historical = [item for item in kept if item.column.startswith(saved["name"] + "=")]
    assert len(historical) == len(entries)
    for original, item in zip(entries, historical, strict=True):
        assert item.reason == original.reason and item.decision_id == original.decision_id
        assert item.artifact_id == "table:accepted-interactions-value"
    original_table = run._folder / "packet" / "table" / "accepted-interactions-value.csv"
    assert saved["name"] in original_table.read_text(encoding="utf-8")
    # The screen no longer makes the accepted Proposal, yet its Decision still answers one.
    after = read_content(run._folder)
    assert set(after["decisions"]) == {entry["id"] for entry in after["proposals"]}


def test_accepting_features_and_interactions_together_screens_no_new_pair(
        tmp_path: Path) -> None:
    # The screen reads the offered Predictors, so the features and interactions accepted at
    # the models stop can't make new interaction Proposals and a second models stop.
    folder = tmp_path / "study"
    eh.new_study(folder)
    interaction_study(folder)
    run = new_explore_run(folder, {"value": ["staff", "site"]}, grouping=["site"],
                          units={"value": "dollars"})

    def configure(content: dict[str, object]) -> None:
        content["suite"]["only"] = ["ols"]
        content["suite"]["interactions"] = 5

    edit_run_file(run._folder, configure)
    with fewer_resamples():
        printed = go_to_the_end(run, decide_warned)
    content = read_content(run._folder)
    decided = [name for name, decision in content["decisions"].items()
               if decision["answer"] == "accept"]
    assert any(name.startswith("feature:value:") for name in decided)
    accepted = {name for name in decided if name.startswith("interaction:")}
    assert accepted
    models_stops = [line for text in printed for line in text.splitlines()
                    if line.startswith("Step 7 of 9") and "waits here" in line]
    assert len(models_stops) == 1
    proposed = {item["id"] for item in content["proposals"]
                if item["id"].startswith("interaction:")}
    assert proposed == accepted


def test_two_targets_accept_the_same_interaction_with_a_median_fill(tmp_path: Path) -> None:
    run = _fitted_interaction_run(tmp_path / "study", two_targets=True, with_fill=True)
    content = read_content(run._folder)
    recipes = [item for item in content["combinations"]
               if item["operation"] == "slope by level"]
    assert {item["parameters"]["target"] for item in recipes} == {"value", "second_value"}
    assert len({item["name"] for item in recipes}) == 2
    for target in ("value", "second_value"):
        board = packet_table(run._folder / "packet" / "table" / f"leaderboard-{target}.csv")
        assert "ols (with interactions)" in set(board["model"])


def test_explore_points_a_segment_lead_to_the_kept_interaction(tmp_path: Path) -> None:
    run = _fitted_interaction_run(tmp_path / "study", localized=True)
    report_file = run._folder / "report.html"
    text = report_file.read_text(encoding="utf-8")
    assert "Lead for site = north." in text
    assert "This Segment's larger misses mostly go away" in text
    assert "when the model includes the interaction features for staff and site." in text
    assert "Each extra unit of staff was associated with" in text
    assert "Validation slope contrast" in text
    assert "Unit-clustered interval" in text
    assert "on Validation with the interaction between staff and site." in text
    table = packet_table(run._folder / "packet" / "table" / "interaction-segments-value.csv")
    north, = table.loc[table["segment"] == "site = north"].to_dict("records")
    assert north["median_error_without_interactions"] > north["median_error_with_interactions"]
    assert north["interaction_gain_low"] > 0
    problems = report_checks.problems_in_report(report_file, is_effects=False)
    assert problems == [], problems


def test_confirmation_reforms_segments_from_the_saved_discovery_model(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    plain = "ols (full)"
    augmented = "ols (with interactions)"
    original_best = steps_explore_segments._best_overall_of
    original_found = steps_explore_segments._found_segments_of
    discoveries = []

    def best(scores, view):
        if {plain, augmented} <= view.predicted.keys():
            return plain
        if augmented in view.predicted:
            return augmented
        return original_best(scores, view)

    def find(validation, view, model, profile, grouping):
        if {plain, augmented} <= view.predicted.keys():
            discoveries.append(model)
        return original_found(validation, view, model, profile, grouping)

    for module in (steps_explore_segments, steps_explore_confirmation):
        monkeypatch.setattr(module, "_best_overall_of", best)
        monkeypatch.setattr(module, "_found_segments_of", find)
    _fitted_interaction_run(tmp_path / "study", localized=True)

    assert discoveries == [augmented, augmented]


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


def _fitted_interaction_run(
    folder: Path, *, localized: bool = False, two_targets: bool = False,
    with_fill: bool = False,
) -> Run:
    """Use the real Explore runner and its accept_all handoff."""
    eh.new_study(folder)
    interaction_study(folder, localized=localized, with_fill=with_fill, two_targets=two_targets)
    targets = {"value": ["staff", "site"]}
    if two_targets:
        targets["second_value"] = ["staff", "site"]
    run = new_explore_run(folder, targets, grouping=["site"], units={"value": "dollars"})

    def configure(content: dict[str, object]) -> None:
        content["suite"]["only"] = ["ols"]
        content["suite"]["interactions"] = 1
        if with_fill:
            content["columns"]["fills"]["staff"] = "median"

    edit_run_file(run._folder, configure)
    with fewer_resamples():
        go_to_the_end(run, decide_warned)
    return run


def test_model_cards_and_curves_share_the_permutation_work(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    inputs = understanding_inputs(tmp_path, 3)
    source = open_clean_dataset(tmp_path / "clean-orders-1", ["part", "reading_0"])
    original = source["reading_0"][source["part"] == "validation"].to_numpy()
    sorted_original = np.sort(original)
    shuffles = []
    real_predictions = suite_models.predictions_of

    def spy(fit: suite_models.FittedModel, rows: suite_models.ModelRows,
            positions: np.ndarray) -> np.ndarray:
        if fit.row == "ols":
            current = rows.predictors[fit.predictors[0]][positions]
            if (len(current) == len(original)
                    and not np.array_equal(current, original)
                    and np.array_equal(np.sort(current), sorted_original)):
                shuffles.append(fit.name)
        return real_predictions(fit, rows, positions)

    monkeypatch.setattr(suite_models, "predictions_of", spy)
    with fewer_resamples():
        steps_explore_models.models(inputs)

    # Each ols fit, the plain fit's and the search's, shuffles its Validation rows once for
    # its card and its curves together.
    assert shuffles
    assert set(Counter(shuffles).values()) == {understanding.IMPORTANCE_REPEATS}


@pytest.mark.scaling
@pytest.mark.slow
def test_the_models_step_evidence_scales_as_the_model_list_doubles(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Scale the loop that keeps all cards and builds the winner's curves in Explore."""
    monkeypatch.setattr(intervals, "RESAMPLES", 12)
    inputs = understanding_inputs(tmp_path, 3, calendar=False)
    profile = inputs.earlier[steps_explore.STEP_TWO].artifacts[0].data
    rows = many_predictor_rows(scaling.ROWS[0], 1)
    fitted = suite_models.model_row("ols").fit(rows, "full")
    leaderboard = ArtifactData(id="table:leaderboard-target", kind="table", title="",
                                caption="", n=0, data=pd.DataFrame({"model": [fitted.name]}))

    def work_at(count: int) -> Callable[[], list[ArtifactData]]:
        models = [fitted]
        models.extend(dataclasses.replace(fitted, name=f"ols (fit {index})")
                      for index in range(1, count))
        fits = suite_models.ModelFits(fits=models, warnings=[])

        def evidence() -> list[ArtifactData]:
            found = steps_explore_models._model_evidence_of(
                inputs, profile, rows, fits, chosen=None, entries=[], leaderboard=leaderboard,
                clusters=[])
            cards = [item for item in found if item.id.startswith("model-card:")]
            assert len(found) == count + 1 and len(cards) == count
            assert all(card.data["importances"]["sample"]["size"] == 20_000 for card in cards)
            return found

        return evidence

    scaling.check_time_scales(work_at, (4, 8))
    memory = [_evidence_memory(work_at(count)) for count in (4, 8)]
    print(f"Live bytes at return and peak minus live bytes, 4 to 8 fits: {memory}")
    assert memory[1][0] > memory[0][0]
    assert memory[1][1] <= scaling.FLAT_PEAK_GROWTH * memory[0][1]


def _evidence_memory(job: Callable[[], list[ArtifactData]]) -> tuple[int, int]:
    """Use the traced bytes still live when the call returns as its retained footprint."""
    tracemalloc.start()
    try:
        evidence = job()
        current, peak = tracemalloc.get_traced_memory()
        assert evidence
        return current, peak - current
    finally:
        tracemalloc.stop()


def _rote_ols_card(result: StepResult) -> ArtifactData:
    return model_cards_in(result, "value")[card_id_of("value", "ols (full)")]


def _rote_coefficients(result: StepResult) -> list[dict[str, object]]:
    return _rote_ols_card(result).data["coefficients"]


def _rote_words(value: object) -> str:
    return str(value).lower().replace("_", " ").replace("-", " ")


def _rote_proposals(result: StepResult, column: str, technique: str) -> list[Proposal]:
    on_column = [item for item in result.proposals if column in item.columns]
    return [item for item in on_column
            if technique in _rote_words((item.change, item.evidence))]


def _rote_proposal(result: StepResult, column: str, technique: str) -> Proposal:
    proposals = _rote_proposals(result, column, technique)
    assert len(proposals) == 1, (column, technique, [item.id for item in result.proposals])
    (proposal,) = proposals
    assert proposal.step == "models"
    assert proposal.evidence
    assert proposal.artifact_ids
    assert set(proposal.artifact_ids) <= {a.id for a in result.artifacts}
    return proposal


def test_rote_defaults_enter_the_design_and_lineage_from_training(tmp_path: Path) -> None:
    rows = 416
    table = _rote_feature_rows(rows, 1)
    table["vendor"] = np.resize(["mail", "air", None, "rail", "air"], len(table))
    table.loc[1, "vendor"] = "rare"
    predictors = ["amount", "vendor", "reading_0"]
    first = _rote_model_result(_rote_feature_inputs(tmp_path / "first", table, predictors,
                                                   grouping=True))
    table.loc[rows:2 * rows - 1, "vendor"] = "validation-only"
    second = _rote_model_result(_rote_feature_inputs(tmp_path / "second", table, predictors,
                                                    grouping=True))
    card = _rote_ols_card(first)
    terms = {entry["term"] for entry in card.data["coefficients"]}
    for name in ("site_count", "reading_0_was_missing"):
        assert name in terms
    for feature in ("month", "quarter", "week", "weekend", "frequency"):
        assert any(feature in _rote_words(term) for term in terms), (feature, terms)
    vendor_levels = {term.removeprefix("vendor=").lower() for term in terms
                     if term.startswith("vendor=")}
    assert any(level.strip("<>") == "na" or "missing" in level for level in vendor_levels)
    assert _rote_coefficients(first) == _rote_coefficients(second)
    made = {entry.column: entry for entry in first.lineage_entries if entry.step == "models"}
    for feature in ("site_count", "reading_0_was_missing"):
        assert feature in made
        assert "Training" in made[feature].reason
        assert made[feature].artifact_id
    fitted = {name: made[name].reason for name in terms & made.keys()}
    assert fitted == {entry.column: entry.reason for entry in second.lineage_entries
                      if entry.column in fitted and entry.step == "models"}


def test_rote_named_features_enter_the_design_only_when_requested(tmp_path: Path) -> None:
    table = _rote_feature_rows(416, 0)
    plain = _rote_model_result(_rote_feature_inputs(tmp_path / "plain", table, ["amount"]))
    named = _rote_model_result(_rote_feature_inputs(tmp_path / "named", table, ["amount"],
                                                   named=True))
    plain_names = {entry["name"] for entry in _rote_ols_card(plain).data["predictors"]}
    names = {entry["name"] for entry in _rote_ols_card(named).data["predictors"]}
    history = {"amount_lag", "amount_rolling_7d", "amount_rolling_7d_count",
               "amount_rolling_28d", "amount_rolling_28d_count"}
    assert history <= names - plain_names
    assert any("holiday" in name for name in names - plain_names)
    assert any("days" in name and "ship_date" in name for name in names - plain_names)
    for entry in named.lineage_entries:
        if entry.column in history:
            assert entry.step == "models"
            assert "earlier" in entry.reason.lower()


def test_rote_proposed_clipping_and_group_aggregates_cite_their_checks(tmp_path: Path) -> None:
    inputs = _rote_feature_inputs(tmp_path, _rote_feature_rows(416, 1), ["amount", "reading_0"],
                                 grouping=True)
    result = _rote_model_result(inputs)
    clipped = _rote_proposal(result, "reading_0", "clipping")
    _rote_proposal(result, "amount", "group aggregate")
    accepted = _rote_model_result(inputs, (clipped, "accept"))
    rejected = _rote_model_result(inputs, (clipped, "reject"))
    entries = [entry for entry in accepted.lineage_entries if entry.decision_id == clipped.id]
    assert entries
    accepted_terms = {entry["term"] for entry in _rote_coefficients(accepted)}
    assert any(entry.column in accepted_terms and "Training" in entry.reason
               for entry in entries)
    assert _rote_coefficients(result) == _rote_coefficients(rejected)


def test_rote_quantile_bin_choice_uses_the_same_validation_and_ignores_confirmation(
        tmp_path: Path) -> None:
    rows = 416
    table = _rote_feature_rows(rows, 0)
    inputs = _rote_feature_inputs(tmp_path / "original", table, ["amount"])
    result = _rote_model_result(inputs)
    proposed = _rote_proposal(result, "amount", "quantile bin")
    assert "unbinned" in proposed.evidence.lower()
    evidence = [item for item in result.artifacts if item.id in proposed.artifact_ids]
    assert any("Validation" in (item.title + item.caption) and item.n == rows
               for item in evidence)
    choice = proposed.evidence + json.dumps(proposed.change)
    assert re.search(r'\b2 bins\b|"(?:bin_count|count|bins)":\s*2\b', choice), choice
    table.loc[2 * rows:, "value"] *= -100
    changed = _rote_model_result(_rote_feature_inputs(tmp_path / "changed", table, ["amount"]))
    assert _rote_proposal(changed, "amount", "quantile bin") == proposed
    accepted = _rote_model_result(inputs, (proposed, "accept"))
    assert any(entry.decision_id == proposed.id and "Training" in entry.reason
               for entry in accepted.lineage_entries)
    linear = _rote_feature_rows(rows, 0)
    linear["value"] = 3 * linear["amount"] + 2
    linear_inputs = _rote_feature_inputs(tmp_path / "linear", linear, ["amount"])
    linear_fit = _rote_model_result(linear_inputs)
    assert not _rote_proposals(linear_fit, "amount", "quantile bin")


def test_rote_target_encoding_uses_training_levels_and_split_units(tmp_path: Path) -> None:
    rows = 416
    table = _rote_feature_rows(rows, 0)
    inputs = _rote_feature_inputs(tmp_path / "grouped", table, ["amount", "vendor"])
    proposed = _rote_model_result(inputs)
    encoding = _rote_proposal(proposed, "vendor", "target encoding")
    encoded = _rote_model_result(inputs, (encoding, "accept"))
    evidence = [item for item in proposed.artifacts if item.id in encoding.artifact_ids]
    words = _rote_words([(item.title, item.caption, item.data) for item in evidence])
    assert "unit" in words and "support" in words and "fallback" in words
    assert _rote_coefficients(proposed) != _rote_coefficients(encoded)
    table["unit_id"] = np.arange(len(table)).astype(str)
    singletons = _rote_feature_inputs(tmp_path / "singletons", table, ["amount", "vendor"])
    singleton_proposed = _rote_model_result(singletons)
    singleton_encoding = _rote_proposal(singleton_proposed, "vendor", "target encoding")
    singleton_result = _rote_model_result(singletons, (singleton_encoding, "accept"))
    assert _rote_coefficients(encoded) != _rote_coefficients(singleton_result)
    table.loc[:rows - 1, "vendor"] = (np.arange(rows) % 50).astype(str)
    at_floor = _rote_model_result(_rote_feature_inputs(tmp_path / "floor", table, ["vendor"]))
    assert not _rote_proposals(at_floor, "vendor", "target encoding")


@pytest.mark.scaling
@pytest.mark.slow
def test_rote_models_scale_with_numeric_predictor_width(tmp_path: Path) -> None:
    """The `rote-models-5d8a6f9` baseline fixes 416 rows per part and OLS in suite.only."""
    def model_job(width: int) -> Callable[[], StepResult]:
        rows = _rote_feature_rows(416, width)
        inputs = _rote_feature_inputs(tmp_path / str(width), rows,
                                     [f"reading_{index}" for index in range(width)],
                                     grouping=True)
        return lambda: _rote_model_result(inputs)

    jobs = {width: model_job(width) for width in (2, 4)}
    scaling.check_time_scales(jobs.__getitem__, (2, 4))
    scaling.check_peak_flat(jobs.__getitem__, (2, 4))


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
        for module in (steps_explore_grid, steps_explore_interactions):
            patch.setattr(module, "grid_of", stop_here)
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
    hits = steps_explore_models._coverage_hits_of(calibration, actual, chances, classes,
                                                  grouping, None)
    sets = calibration.prediction_sets(pd.DataFrame(chances, columns=classes),
                                       grouping=grouping)["prediction_set"]
    assert hits.tolist() == [classes[code] in kept for code, kept in zip(actual, sets)]


def class_coverage_hits_at(count: int) -> Callable[[], np.ndarray]:
    """Whether each of `count` rows' actual class is in its calibrated prediction set."""
    calibration, actual, chances, classes, grouping = class_coverage_case(count)
    return lambda: steps_explore_models._coverage_hits_of(calibration, actual, chances,
                                                          classes, grouping, None)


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
    return lambda: steps_explore_models._prediction_intervals_artifact(
        rows, {"ols": calibration}, grouping, 0.9, validation_rows=count, uses_ends=False,
        unfit="")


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
    assert steps_explore_models.SCORE_DETAIL_IDS["validation"].error_bins == "table:error-bins"
    assert steps_explore_models.SCORE_DETAIL_IDS["confirmation"].confusion == (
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


def test_a_default_run_s_cards_say_suite_only_chose_none(explored_full: Explored) -> None:
    for target in TARGETS:
        cards = model_cards_in(explored_full.results["models"], target)
        assert cards, target
        for card in cards.values():
            assert card.data["chosen_by_only"] is False, card.id


def test_a_narrowed_run_s_cards_say_suite_only_chose_each_listed_model(
        explored: Explored) -> None:
    with fewer_resamples():
        result = steps_explore_models.models(narrowed_inputs(explored, NARROWED))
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
        result = steps_explore_models.models(narrowed_inputs(explored, NARROWED))
    assert {path: path.stat().st_mtime_ns for path in models.rglob("*")} == before
    handed = [item for item in result.study_items
              if isinstance(item, ModelToWrite)]
    assert sorted((item.target, item.fit.row, item.fit.predictor_set) for item in handed) == (
        sorted((card["target"], card["model"], card["predictor_set"])
               for card in every_card_of(result)))


def _kept_copy_inputs(folder: Path, table: pd.DataFrame, unit: str | None,
                      original_units: np.ndarray | None = None
                      ) -> tuple[StepInputs, np.ndarray]:
    """Draw the Split on the original rows, then keep its codes with the Clean dataset."""
    from eda_helper import data_quality, split

    types = {"value": {"type": "numeric"}, "vendor": {"type": "categorical"},
             "unit_id": {"type": "identifier"}, "assigned_part": {"type": "categorical"}}
    cache_folder = folder / "typed-columns-orders"
    column_cache.write_column_cache([table.astype("string")], types, cache_folder)
    prepare = prepare_run_file(unit)
    prepare["split"].update(method="column", unit_key=unit, floors=None, rebalance=None,
                           partition_column="assigned_part", seed=41,
                           partition_map={part: [part] for part in clean_dataset.PARTS})
    prepare_path = folder / "prepare.json"
    run_file.write_run_file(prepare, prepare_path)
    opened = clean_dataset.open_clean_dataset(cache_folder)
    groups = data_quality.duplicate_groups(opened)
    drawn = split.split_of(opened, prepare["split"], grouping_columns=[], check_columns=[],
                           name="split-orders-1", duplicate_groups=groups)
    units = drawn.units if original_units is None else original_units
    clean_folder = folder / "clean-orders-1"
    clean_dataset.write_clean_dataset(
        clean_folder, cache_folder=cache_folder, cached_columns=list(types), new_columns={},
        part=drawn.part, lineage={"entries": [], "cleaning_scripts": []}, profile={},
        run_file=prepare_path, split_units=units)
    content = explore_run_file(targets={"value": ["vendor"]}, grouping=[], periods=[],
                               clean_datasets=[clean_folder.name])
    content["suite"]["only"] = ["ols"]
    content["suite"]["search"] = "off"
    inputs = StepInputs(run_file=content, study_folder=folder)
    return dataclasses.replace(inputs, earlier={
        steps_explore.STEP_TWO: steps_explore_dataset.clean_dataset_and_objective(inputs),
        steps_explore_models.PRUNING_STEP: StepResult(),
    }), units


@pytest.mark.parametrize("key", ["shared", "missing", "unnamed"])
def test_rote_target_encoding_excludes_kept_copies_by_the_saved_split_unit(
        tmp_path: Path, key: str) -> None:
    rows = 416
    table = _rote_feature_rows(rows, 0)[["value", "vendor", "unit_id"]].copy()
    table["assigned_part"] = np.repeat(clean_dataset.PARTS, rows)
    table.iloc[1] = table.iloc[0]
    if key == "missing":
        table.loc[:1, "unit_id"] = None
    unit = None if key == "unnamed" else "unit_id"
    before, units = _kept_copy_inputs(tmp_path / "before", table, unit)
    assert units[0] == units[1]
    proposal = _rote_proposal(_rote_model_result(before), "vendor", "target encoding")
    accepted = _rote_model_result(before, (proposal, "accept"))
    table.loc[0, "value"] += 1e6
    after, _ = _kept_copy_inputs(tmp_path / "after", table, unit, units)
    setup_id = artifact_id_of(steps_explore.MODELS_PROFILE, "value")
    saved = next(item.data for item in accepted.artifacts if item.id == setup_id)
    saved = json.loads(json.dumps(saved))
    scores = []
    for inputs in (before, after):
        profile = steps_explore._profile_of(inputs.earlier, "value")
        columns = steps_explore_models._replay_model_columns(
            inputs.study_folder, profile, saved, level=intervals.confidence_of(inputs.run_file))
        scores.append(columns["vendor_target_mean"].to_numpy())
    assert np.isfinite(scores[0][units == units[0]]).all()
    np.testing.assert_array_equal(scores[0][units == units[0]], scores[1][units == units[0]])
    assert np.any(scores[0][units != units[0]] != scores[1][units != units[0]])


def test_rote_target_encoding_replays_the_saved_known_missing_and_unseen_levels(
        tmp_path: Path) -> None:
    rows = 416
    table = _rote_feature_rows(rows, 0)
    table.loc[rows:rows + 2, "vendor"] = ["1", None, "unseen"]
    inputs = _rote_feature_inputs(tmp_path, table, ["vendor"])
    proposal = _rote_proposal(_rote_model_result(inputs), "vendor", "target encoding")
    accepted = _rote_model_result(inputs, (proposal, "accept"))
    setup_id = artifact_id_of(steps_explore.MODELS_PROFILE, "value")
    saved = next(item.data for item in accepted.artifacts if item.id == setup_id)
    saved = json.loads(json.dumps(saved))
    encoding = next(item for item in saved["features"] if item["kind"] == "target encoding")
    (mapping,) = encoding["parameters"]["mapping"]
    payload = mapping["level_values"]
    known = dict(zip(payload["levels"], payload["values"], strict=True))
    profile = steps_explore._profile_of(inputs.earlier, "value")
    replayed = steps_explore_models._replay_model_columns(
        inputs.study_folder, profile, saved, level=intervals.confidence_of(inputs.run_file))
    expected = [known["1"], payload["missing"], mapping["unseen level fallback"]]
    assert replayed["vendor_target_mean"].iloc[rows:rows + 3].tolist() == expected


def test_rote_legacy_kept_copies_use_only_the_matching_prepare_cache(tmp_path: Path) -> None:
    from eda_helper.artifacts import write_artifact

    rows = 416
    table = _rote_feature_rows(rows, 0)[["value", "vendor", "unit_id"]].copy()
    table["assigned_part"] = np.repeat(clean_dataset.PARTS, rows)
    table.iloc[1] = table.iloc[0]
    _, units = _kept_copy_inputs(tmp_path, table, None)
    clean = tmp_path / "clean-orders-1"
    assert steps_explore._legacy_typed_cache(clean, len(table)) is None
    from eda_helper.paths import SPLIT_UNITS_FILE
    (clean / SPLIT_UNITS_FILE).unlink()
    profile = {"kept_copies": True}
    recovered, _ = steps_explore._rote_unit_codes(clean, profile, {}, None, len(table))
    assert recovered is None
    old_run = tmp_path / "run-prepare-orders-1"
    old_run.mkdir()
    (old_run / "run.json").write_bytes((clean / "run.json").read_bytes())
    write_artifact(ArtifactData(
        id="profile:data-quality", kind="test result", title="The typed columns",
        caption="The original typed columns for the Split", n=len(table),
        data={"typed_columns": "typed-columns-orders"}), old_run / "packet")
    restored, _ = steps_explore._rote_unit_codes(clean, profile, {}, None, len(table))
    np.testing.assert_array_equal(restored, units)


@pytest.mark.parametrize(("section", "key", "value"), [
    ("columns", "grouping_columns", ["site"]),
    ("columns", "period_columns", ["ordered_at"]),
    ("effects", "outcome_time_column", "arrived_at"),
])
def test_rote_feature_roles_reach_the_runner_and_invalidate_the_model_checkpoint(
        tmp_path: Path, section: str, key: str, value: str | list[str]) -> None:
    original = run_file.starting_run_file("explore")
    changed = original | {section: original[section] | {key: value}}
    model_step = next(step for step in workflows.EXPLORE.steps
                      if step.function is steps_explore_models.models)
    scoped = workflows.run_file_sections(model_step.reads, changed)
    assert scoped[section][key] == value
    before = step_fingerprints_of(tmp_path, original)
    after = step_fingerprints_of(tmp_path, changed)
    for step in ("models", "segments_and_leads", "confirmation"):
        assert after[step] != before[step]


def test_rote_left_out_sources_stay_out_of_named_and_default_features(tmp_path: Path) -> None:
    table = _rote_feature_rows(416, 0)
    original = _rote_feature_inputs(tmp_path, table, ["amount", "site", "vendor"],
                                    named=True, grouping=True)
    blocked = {"amount", "site", "ship_date"}
    content = original.run_file | {"decisions": {
        f"leave_out:value:{name}": ACCEPTED for name in blocked}}
    inputs = dataclasses.replace(original, run_file=content)
    earlier = original.earlier | {
        steps_explore.STEP_TWO: steps_explore_dataset.clean_dataset_and_objective(inputs)}
    with fewer_resamples():
        result = steps_explore_models.models(dataclasses.replace(inputs, earlier=earlier))
    setup_id = artifact_id_of(steps_explore.MODELS_PROFILE, "value")
    settings = next(item.data for item in result.artifacts if item.id == setup_id)
    fitted = set()
    for item in settings["features"]:
        fitted.update(item["sources"])
    assert fitted
    assert blocked.isdisjoint(fitted)
    assert all(blocked.isdisjoint(item.columns) for item in result.proposals)
    assert all(blocked.isdisjoint(item.raw_columns) for item in result.lineage_entries)


def test_rote_numeric_group_counts_replay_on_numeric_labels(tmp_path: Path) -> None:
    table = _rote_feature_rows(416, 0)
    table["group_number"] = np.where(table.index % 3 == 0, 1.25, 3.5)
    inputs = _rote_feature_inputs(tmp_path, table, ["amount"])
    inputs.run_file["columns"]["grouping_columns"] = ["group_number"]
    plan = steps_explore_run_plan.run_plan_proposal(inputs)
    assert any("group_number" in warning for item in plan.proposals for warning in item.warn)
    result = _rote_model_result(inputs)
    setup_id = artifact_id_of(steps_explore.MODELS_PROFILE, "value")
    setup = next(item.data for item in result.artifacts if item.id == setup_id)
    saved = json.loads(json.dumps(setup))
    profile = steps_explore._profile_of(inputs.earlier, "value")
    replayed = steps_explore_models._replay_model_columns(
        inputs.study_folder, profile, saved, level=intervals.confidence_of(inputs.run_file))
    counts = table.loc[:415, "group_number"].value_counts()
    expected = table["group_number"].map(counts).to_numpy()
    np.testing.assert_array_equal(replayed["group_number_count"], expected)


def test_rote_missing_split_keys_do_not_support_bins_or_change_encoding_units(
        tmp_path: Path) -> None:
    table = _rote_feature_rows(416, 0)
    table.loc[208:415, "unit_id"] = None
    inputs = _rote_feature_inputs(tmp_path, table, ["amount", "vendor"])
    profile = steps_explore._profile_of(inputs.earlier, "value")
    columns = steps_explore_model_rows._model_columns_of(
        tmp_path, profile, {"full": ["amount", "vendor"]})
    context = steps_explore_features._rote_inputs(
        tmp_path, profile, columns, ["amount", "vendor"])
    assert context.units is not None
    assert np.unique(context.units[208:416]).size == 208
    assert pd.isna(context.bin_units[208:416]).all()
    assert steps_explore_features._fitted_number_rote(context, "amount", "quantile bins",
                                             bin_count=2) is None
    available = dataclasses.replace(context, bin_units=context.units)
    assert steps_explore_features._fitted_number_rote(available, "amount", "quantile bins",
                                             bin_count=2) is not None
    _rote_proposal(_rote_model_result(inputs), "vendor", "target encoding")


@pytest.mark.parametrize("stale", [False, True])
def test_rote_legacy_unit_lookup_follows_prepare_decisions(stale: bool) -> None:
    prepare = prepare_run_file("unit_id")
    prepare["decisions"]["unit_key:unit_id"] = ACCEPTED | {"answer": "change", "stale": stale}
    assert run_plan.prepared_split_unit(prepare) == ("unit_id", True)
    prepare["proposals"].clear()
    assert run_plan.prepared_split_unit(prepare) == (None, False)


def test_rote_level_payload_reads_older_record_shapes_with_the_same_values() -> None:
    columns = pd.Series([1.25, None, 7.0, 3.5])
    old = [{"level": 1.25, "rows": 3}, {"level": 3.5, "rows": 8},
           {"level": None, "rows": 2}]
    new = {"levels": [1.25, 3.5], "values": [3, 8], "missing": 2}
    for saved in (old, new):
        np.testing.assert_array_equal(
            steps_explore_features._replay_level_counts(columns, saved, missing=True),
            [3, 2, 0, 8])


def test_rote_named_history_keeps_raw_lineage_for_non_offered_transforms(
        tmp_path: Path) -> None:
    from eda_helper.lineage import write_lineage
    from eda_helper.records import LineageEntry

    table = _rote_feature_rows(416, 0)
    table["converted"] = 2 * table["amount"]
    inputs = _rote_feature_inputs(tmp_path, table, ["amount"])
    inputs.run_file["columns"]["features"] = {"lags": ["converted"]}
    write_lineage(tmp_path / "clean-orders-1", [LineageEntry(
        column="converted", step="clean_dataset_export", reason="Convert the amount.",
        raw_columns=["amount"])], [])
    result = _rote_model_result(inputs)
    traces = [item.raw_columns for item in result.lineage_entries
              if item.column == "converted_lag"]
    assert traces == [["amount", "unit_id", "order_date"]]


def test_rote_explicit_missing_mapped_values_do_not_use_the_unseen_fallback() -> None:
    columns = pd.Series([1.25, None, 7.0, 3.5])
    old = [{"level": 1.25, "value": None}, {"level": 3.5, "value": 8},
           {"level": None, "value": None}]
    new = {"levels": [1.25, 3.5], "values": [None, 8], "missing": None, "has_missing": True}
    for saved in (old, new):
        values, missing = steps_explore_features._decode_level_payload(saved, "value")
        actual = steps_explore_features._level_values_from(columns, values, fallback=7,
                                                           missing=missing)
        np.testing.assert_array_equal(actual, [np.nan, np.nan, 7, 8])


def test_rote_pointwise_replay_transforms_the_saved_fill_without_erasing_missingness() -> None:
    columns = {"amount": pd.Series([np.nan, 3., 20.])}
    feature = steps_explore_features._RoteFeature(
        kind="clipping", sources=("amount",), names=("amount_clipping",),
        parameters={"bounds": [0., 10.], "source_fill": 15.})
    (saved,) = steps_explore_features._saved_feature_recipes({"features": [feature.saved()]})
    values = steps_explore_features._pointwise_feature_columns(columns, saved)
    assert values["amount_clipping"].tolist() == [10., 3., 10.]
    assert columns["amount"].isna().tolist() == [True, False, False]


@pytest.mark.parametrize("lineage_available", [False, True])
def test_rote_derived_predictor_retains_the_supplied_column_and_checks_its_lineage(
        tmp_path: Path, lineage_available: bool) -> None:
    from eda_helper.lineage import lineage_json_of
    from eda_helper.records import LineageEntry

    table = _rote_feature_rows(416, 0)
    inputs = _rote_feature_inputs(tmp_path, table, ["amount"])
    clean = tmp_path / "clean-orders-1"
    derived = tmp_path / "periods-orders-1"
    levels = pd.Series(pd.Categorical(np.resize(["early", "late"], len(table))))
    lineage = {}
    if lineage_available:
        lineage = lineage_json_of([LineageEntry(
            column="period", step="periods", reason="Make Periods from order dates.",
            raw_columns=["order_date"])], [])
    write_derived_set(derived, clean, {"period": levels}, lineage=lineage)
    inputs.run_file["inputs"]["derived_sets"] = [derived.name]
    inputs.run_file["objective"]["targets"][0]["predictors"].append("period")
    inputs.earlier[steps_explore.STEP_TWO] = (
        steps_explore_dataset.clean_dataset_and_objective(inputs))
    result = _rote_model_result(inputs)
    card = _rote_ols_card(result)
    names = {item["name"] for item in card.data["predictors"]}
    assert "period" in names
    assert ("period_frequency" in names) == lineage_available
    traces = [item.raw_columns for item in result.lineage_entries
              if item.column == "period_frequency"]
    warnings = [item.data["warning"] for item in result.artifacts
                if item.id.startswith("test:feature-warning-value")]
    if lineage_available:
        assert traces == [["order_date"]]
        assert not any("need Raw data Lineage" in item for item in warnings)
    else:
        assert not traces
        assert any("features that read period need Raw data Lineage" in item
                   for item in warnings)
    item_id = artifact_id_of("table:model-rows", "value")
    (rows,) = [item.data for item in result.artifacts if item.id == item_id]
    assert rows.set_index("part").at["training", "complete"] == 416


# --- The guided search: the plain fit beside the search's candidates --------------------------

# The Artifact comparing the winner with the plain fit on the Confirmation part: one row per
# view, its `winner`, its `plain_fit`, and the winner's `gain` on the leaderboard's leading
# measure (larger is better) with its interval `gain_low` to `gain_high`, paired on the shared
# Unit resamples.
SEARCH_GAIN = "table:search-gain"
# How many fits the search's allowance buys in the scaling tests, and twice that.
SEARCH_FITS = (8, 16)
# The small budget the search's tests spend where they don't read the budget: 6 fits a model.
SMALL_BUDGET = "2 minutes"


def searched(inputs: StepInputs, setting: str = "default") -> StepResult:
    """The models step of `inputs` at the Run file's `suite.search` `setting`, within
    SMALL_BUDGET."""
    inputs.run_file["suite"].update(search=setting, budget=SMALL_BUDGET)
    with fewer_resamples():
        return steps_explore_models.models(inputs)


def board_in(result: StepResult, target: str = "value") -> pd.DataFrame:
    """The models step's leaderboard of `target`: every candidate ranked."""
    return artifact_of(result, artifact_id_of("table:leaderboard", target)).data


def plain_rows(board: pd.DataFrame) -> pd.Series:
    """Which of a leaderboard's rows are the plain fit's."""
    return board["plain_fit"].astype(bool)


def through_confirmation(inputs: StepInputs) -> dict[str, StepResult]:
    """The models, Segments and Confirmation steps of `inputs`, run one after another, with the
    default search within SMALL_BUDGET."""
    inputs.run_file["suite"].update(search="default", budget=SMALL_BUDGET)
    with fewer_resamples():
        inputs.earlier["models"] = steps_explore_models.models(inputs)
        inputs.earlier["segments_and_leads"] = steps_explore_segments.segments_and_leads(inputs)
        inputs.earlier["confirmation"] = steps_explore_confirmation.confirmation(inputs)
    return inputs.earlier


def test_the_search_off_ranks_only_the_plain_fit(tmp_path: Path) -> None:
    board = board_in(searched(interaction_study(tmp_path), "off"))
    assert plain_rows(board).all()


def test_the_default_search_ranks_its_candidates_beside_the_plain_fit_with_their_choices(
        tmp_path: Path) -> None:
    (tmp_path / "off").mkdir()
    (tmp_path / "default").mkdir()
    off = board_in(searched(interaction_study(tmp_path / "off"), "off"))
    board = board_in(searched(interaction_study(tmp_path / "default")))
    plain = board[plain_rows(board)]
    assert sorted(plain["model"]) == sorted(off["model"]), "the plain fit, always beside"
    found = board[~plain_rows(board)]
    assert len(found), "the search's candidates, every one in the Data packet table"
    assert board["model"].is_unique
    assert board["slot"].tolist() == list(range(1, len(board) + 1))
    for stage, options in search.stage_options_of("numeric").items():
        assert set(found[stage].astype(str)) <= set(options), stage


def test_a_planted_variant_that_helps_wins_the_search_and_is_confirmed(tmp_path: Path) -> None:
    # The site slopes differ, so the screened interaction helps the straight-line stand-in;
    # the plain fit, with no interaction accepted, misses it.
    earlier = through_confirmation(interaction_study(tmp_path))
    board = board_in(earlier["models"])
    winner = board.iloc[0]
    assert not winner["plain_fit"], "a searched variant wins on the Validation part"
    assert str(winner["interactions"]) != "0", "the planted slope by site, found"
    gain = artifact_of(earlier["confirmation"],
                       artifact_id_of(SEARCH_GAIN, "value")).data.iloc[0]
    assert gain["winner"] == winner["model"], "the winner stays the one chosen on Validation"
    assert gain["plain_fit"] == board.loc[plain_rows(board), "model"].iloc[0]
    assert gain["gain_low"] > 0, "confirmed: the gain's interval leaves out 0"


def test_confirmation_scores_the_winner_each_family_s_best_and_the_plain_fit_once(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []
    original = steps_explore_confirmation.confirmation_scores_of

    def counted(fits: list[suite_models.FittedModel], chosen: list[str],
                rows: suite_models.ModelRows, seed: int, **options: object
                ) -> suite_models.ModelScores:
        calls.append(list(chosen))
        return original(fits, chosen, rows, seed, **options)

    monkeypatch.setattr(steps_explore_confirmation, "confirmation_scores_of", counted)
    inputs = interaction_study(tmp_path)
    inputs.run_file["suite"]["only"] = ["ols", "gradient_boosting"]
    earlier = through_confirmation(inputs)
    board = board_in(earlier["models"])
    top = board[board["slot"] <= inputs.run_file["suite"]["leaderboard"]]
    winner = top.iloc[0]
    others = top[top["family"] != winner["family"]].drop_duplicates("family")
    plain = board.loc[plain_rows(board), "model"].iloc[0]
    expected = list(dict.fromkeys([winner["model"], *others["model"], plain]))
    checked = board.loc[board["checked_on_confirmation"].astype(bool), "model"].tolist()
    assert sorted(checked) == sorted(expected)
    assert len(calls) == 1, "one opening, one set of Unit resamples for every candidate"
    assert set(expected) <= set(calls[0])


def test_a_pinned_model_skips_every_stage(tmp_path: Path) -> None:
    inputs = interaction_study(tmp_path)
    inputs.run_file["suite"]["pin"] = {"ols": {"interactions": 0}}
    board = board_in(searched(inputs))
    pinned = board[~plain_rows(board)]
    assert len(pinned), "the pinned model, fitted at its pinned choices"
    assert set(pinned["interactions"].astype(str)) == {"0"}


def rare_class_inputs(folder: Path) -> StepInputs:
    """A yes/no Target whose yes is under 10% of each part, rising with `staff`."""
    table = _rote_feature_rows(320, 0)
    rng = np.random.default_rng(91)
    staff = rng.normal(size=len(table))
    table["staff"] = staff
    table["value"] = np.where(staff + rng.normal(scale=0.5, size=len(table)) > 1.6, "true",
                              "false")
    return _rote_feature_inputs(folder, table, ["staff", "site"], split_date=None,
                                kinds={"value": "boolean"})


def test_a_smote_run_counts_real_rows_only_in_every_n(tmp_path: Path) -> None:
    inputs = rare_class_inputs(tmp_path)
    inputs.run_file["suite"]["add"] = ["smote"]
    inputs.run_file["suite"]["pin"] = {"logit": {"weights": "smote"}}
    result = searched(inputs)
    board = board_in(result)
    assert "smote" in set(board["class_balance"].astype(str)), "a fit on synthetic rows"
    item_id = artifact_id_of("table:model-rows", "value")
    (rows,) = [item.data for item in result.artifacts if item.id == item_id]
    assert rows.set_index("part").at["training", "complete"] == 320, "real Training rows"
    real_part = 320
    assert all(item.n <= real_part for item in result.artifacts if item.n is not None)
    assert all(claim.n <= real_part for claim in result.claims if claim.n is not None)
    assert all(entry.n <= real_part for entry in result.ledger_entries if entry.n is not None)


def search_with_fits_at(inputs: StepInputs, fits: int) -> Callable[[], object]:
    """The models step of `inputs` with an allowance of `fits` fits: a first run's budget,
    read as fits in proportion to the default's."""
    content = json.loads(json.dumps(inputs.run_file))
    minutes = search.DEFAULT_BUDGET_MINUTES * fits / search.FIRST_RUN_FITS
    content["suite"]["budget"] = f"{minutes:g} minutes"
    content["suite"]["search"] = "default"
    changed = dataclasses.replace(inputs, run_file=content)
    return lambda: steps_explore_models.models(changed)


def search_scale_inputs(folder: Path) -> StepInputs:
    """A number Target of `scaling.ROWS[0]` rows, read by explore, with two models to search."""
    inputs = _rote_feature_inputs(folder, _rote_feature_rows(scaling.ROWS[0] // 3, 0),
                                  ["amount", "site"], split_date=None)
    inputs.run_file["suite"]["only"] = ["ols", "gradient_boosting"]
    return inputs


@pytest.mark.scaling
@pytest.mark.slow
def test_the_search_at_most_2_5_times_as_long_doubling_its_candidates(tmp_path: Path) -> None:
    inputs = search_scale_inputs(tmp_path)
    with fewer_resamples():
        scaling.check_time_scales(lambda fits: search_with_fits_at(inputs, fits), SEARCH_FITS)


@pytest.mark.scaling
@pytest.mark.slow
def test_the_search_holds_memory_flat_as_its_candidates_double(tmp_path: Path) -> None:
    inputs = search_scale_inputs(tmp_path)
    with fewer_resamples():
        scaling.check_peak_flat(lambda fits: search_with_fits_at(inputs, fits), SEARCH_FITS)
