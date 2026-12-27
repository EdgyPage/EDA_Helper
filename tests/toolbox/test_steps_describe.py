"""The steps of the describe Workflow, `eda_helper/steps_describe.py`, as a run of the example
Study (`eh.example_study`) runs them once its prepare run has written its Clean dataset, with no
Target: what each finds on eligible Training rows, drift on the explicit whole population,
each step's stated work counted with the sizes it met, and the
capability of the measure its Run file states a spec for. And on Clean datasets the tests
write: the pairs step's intervals on a stated sample, and how its time and memory grow with
the rows and the pairs; each step's memory as the rows grow, by a few copies of its columns;
capability with and without a date; and the top terms of a free-text column by each Grouping
column's levels, under the privacy floor.
"""

from __future__ import annotations

import contextlib
import dataclasses
import inspect
import json
import math
import re
from collections.abc import Callable, Iterator
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats

import eda_helper as eh
import report_checks
from eda_helper import (
    associations, cache, clean_dataset, intervals, report, run_file, run_summary,
    steps_describe, steps_forecast, workflows,
)
from eda_helper.artifacts import artifact_id_of
from eda_helper.checkpoints import CHECKPOINTS_FOLDER
from eda_helper.clean_dataset import (LEFT_OUT_COLUMN, PART_COLUMN, WEIGHT_COLUMN,
                                      open_clean_dataset)
from eda_helper.collinearity import vif_table
from eda_helper.missing_data import MOST_PATTERNS, missing_patterns
from eda_helper.records import ArtifactData, StepInputs, StepResult
from eda_helper.suite_models import MOST_LEVELS
from eda_helper.text import number_text
from eda_helper.wording import count_of

import scaling
from test_run_summary import recorded_lines, stated_work_not_counted
from explore_walks import (edit_run_file, fewer_resamples, prepared_example, printed_by)

# The columns described, or the measures among them, filled in as 0 in a line's big O.
COLUMNS_DESCRIBED_AS_0 = re.compile(r"(?<![A-Za-z_])p(_m)? = 0(?![\d.,])")
# The run's confidence level: not the default, so an interval at 0.95 shows.
LEVEL = 0.9
# The example's columns describe must describe, by what they hold.
MEASURES = ["items", "distance_km", "travel_minutes", "fuel_cost", "order_value"]
CATEGORIES = ["site", "channel", "priority", "supplier", "late"]
# Columns no association is measured on: the identifier, the dates and the Split's own.
NOT_PAIRED = {"order_id", "order_date", "billing_date", PART_COLUMN, LEFT_OUT_COLUMN,
              WEIGHT_COLUMN}
# The pairs ranked first, measured with intervals.
TOP_PAIRS = 30
# The most rows the intervals of the strongest pairs are made on.
INTERVAL_ROWS = 200_000
# Most groups of rows alike the clustering finds.
MOST_GROUPS = 5
# A sentence saying one column makes another happen, where a describe finding is only an
# association.
CAUSAL_WORDS = re.compile(r"\b(causes?|caused|because|drives?|driven|leads? to|due to)\b",
                          re.IGNORECASE)
ASSOCIATION_WORDS = re.compile(r"associat|go together|goes with|move together", re.IGNORECASE)
# The columns of the associations table, and of the row groups table, the tests read.
ASSOCIATION_COLUMNS = {"first", "second", "measure", "estimate", "low", "high", "n"}
ROW_GROUP_COLUMNS = {"group", "rows", "column", "group median", "rest median", "description"}
# The measure the example's describe run states a spec for, and its upper limit, one-sided.
CAPABILITY_COLUMN = "travel_minutes"
CAPABILITY_UPPER = 60.0
CAPABILITY_NAME = f"capability:{CAPABILITY_COLUMN}::{CAPABILITY_UPPER:g}"
# The Clean dataset with a free-text column the tests write, and its measure's spec.
NOTES_DATASET = "clean-notes-1"
NOTES_CAPABILITY = "capability:fill_time:7:13"
# The words each site's notes hold, which set its rows apart.
TEXT_BY_SITE = {"pump": "broken valve leaking", "road": "delivery truck late"}
# What no top term, Artifact or Report may carry: an email address every row holds, and a
# word fewer rows hold than the privacy floor (20 rows).
EMAIL = "clerk@example.com"
RARE_TERM = "zanzibar"
RARE_ROWS = 10
# The Study folder of the Clean dataset with a free-text column, and its describe steps'
# results, by step name.
NotesRun = tuple[Path, dict[str, StepResult]]


@dataclasses.dataclass
class Described:
    """The example Study's describe run, run through its steps to a stub Report: the Study's,
    the run's and the Clean dataset's folders, and every step's result, by step name."""

    study_folder: Path
    run_folder: Path
    clean_folder: Path
    results: dict[str, StepResult]


@contextlib.contextmanager
def stub_describe_report(results: list[dict[str, StepResult]]) -> Iterator[None]:
    """The describe Workflow with a stub Report, which keeps the results it is given in
    `results`, for as long as the block runs."""

    def stub_report(inputs: StepInputs) -> report.ReportPlan:
        results.append(inputs.earlier)
        return report_checks.stub_report(inputs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(workflows.WORKFLOWS, "describe",
                      dataclasses.replace(workflows.DESCRIBE, report=stub_report, topics=()))
        yield


@pytest.fixture(scope="module")
def described(tmp_path_factory: pytest.TempPathFactory) -> Described:
    folder = prepared_example(tmp_path_factory, tmp_path_factory.mktemp("example") / "study")
    started = []
    printed_by(lambda: started.append(eh.open_study(folder).new_run("describe", "first-look")))
    run_folder = folder / "run-describe-first-look-1"
    (clean_folder,) = folder.glob("clean-*")

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["clean_datasets"] = [clean_folder.name]
        content["columns"]["grouping_columns"] = ["site"]
        content["columns"]["period_columns"] = ["order_date"]
        content["objective"]["confidence"] = LEVEL
        content["suite"]["add"] = [CAPABILITY_NAME]

    edit_run_file(run_folder, name_the_data)
    results: list[dict[str, StepResult]] = []
    with stub_describe_report(results), fewer_resamples():
        printed = printed_by(started[0].go)
    assert "The run is done" in printed, printed
    return Described(study_folder=folder, run_folder=run_folder, clean_folder=clean_folder,
                     results=results[-1])


def step_names() -> list[str]:
    return [step.function.__name__ for step in workflows.WORKFLOWS["describe"].steps]


def artifact_in(result: StepResult, artifact_id: str) -> ArtifactData:
    """The Artifact of `result` with the id `artifact_id`."""
    found = [artifact for artifact in result.artifacts if artifact.id == artifact_id]
    assert len(found) == 1, (artifact_id, [artifact.id for artifact in result.artifacts])
    return found[0]


def part_columns(described: Described, names: list[str],
                 part: str | None) -> dict[str, pd.Series]:
    """Eligible rows of one part or, with None, the whole population."""
    columns = open_clean_dataset(described.clean_folder, [*names, PART_COLUMN, LEFT_OUT_COLUMN])
    rows = ~columns[LEFT_OUT_COLUMN].isin([True])
    if part is not None:
        rows &= columns[PART_COLUMN] == part
    return {name: columns[name][rows].reset_index(drop=True) for name in names}


def training_rows(described: Described) -> int:
    return len(part_columns(described, [PART_COLUMN], "training")[PART_COLUMN])


def described_names(described: Described) -> list[str]:
    """Every column but those that say how the Split drew the rows, in dataset order."""
    index = cache.read_column_index(described.clean_folder)
    return [entry["name"] for entry in index["columns"]
            if entry["name"] not in (PART_COLUMN, LEFT_OUT_COLUMN, WEIGHT_COLUMN)]


def pair_of(row: pd.Series) -> frozenset[str]:
    return frozenset((row["first"], row["second"]))


def ranked_pairs(table: pd.DataFrame) -> list[frozenset[str]]:
    """Each pair of `table`, once, in the order its first row comes."""
    return list(dict.fromkeys(pair_of(row) for _, row in table.iterrows()))


def associations_table(described: Described) -> pd.DataFrame:
    return artifact_in(described.results["associations"], "table:associations").data


def row_of(table: pd.DataFrame, first: str, second: str, measure: str) -> pd.Series:
    """The row of `table` measuring `first` and `second`, in either order, by `measure`."""
    found = [row for _, row in table.iterrows()
             if pair_of(row) == {first, second} and row["measure"] == measure]
    assert len(found) == 1, (first, second, measure)
    return found[0]


# --- The run, its Checkpoints and its Run summary ------------------------------------------


def test_unusual_rows_are_ranked_among_complete_training_rows(described: Described) -> None:
    result = described.results["unusual_rows_and_drift"]
    unusual = artifact_in(result, "table:unusual-rows")
    differences = artifact_in(result, "table:unusual-row-differences")
    names = MEASURES + CATEGORIES
    columns = open_clean_dataset(described.clean_folder, [*names, PART_COLUMN, LEFT_OUT_COLUMN])
    training = (columns[PART_COLUMN] == "training") & ~columns[LEFT_OUT_COLUMN].isin([True])
    predictors = pd.DataFrame({name: columns[name] for name in names}, copy=False)
    eligible = training & predictors.notna().all(axis=1).to_numpy()
    row_column = next(name for name in unusual.data if name.lower() in {"row", "row number"})
    positions = unusual.data[row_column].to_numpy(dtype=int) - 1
    assert len(positions) == math.ceil(eligible.sum() * 0.01)
    assert len(np.unique(positions)) == len(positions)
    assert (positions >= 0).all()
    assert eligible[positions].all()
    assert differences.data["description"].str.len().gt(0).any()
    assert result.proposals == []


def test_the_unusual_rows_caption_counts_the_rows_it_marked(described: Described) -> None:
    """12's sweep: the caption gave the 1% rule, the rows scored and the rows left out, but no
    count, and five of six readers took 1% of scored and left out together (208, for 197).
    It says the 1% is of the rows scored and how many rows that marks."""
    unusual = artifact_in(described.results["unusual_rows_and_drift"], "table:unusual-rows")
    marked = len(unusual.data)
    caption = unusual.caption
    counted = f"1% of the rows it scored, rounded up: {count_of(marked, 'row')}."
    assert counted in caption, caption
    scored = int(re.search(r"scored ([\d,]+) ", caption)[1].replace(",", ""))
    assert marked == math.ceil(scored * 0.01)


def test_drift_compares_the_parts_and_years_using_only_predictors(
        described: Described) -> None:
    content = run_file.read_run_file(described.run_folder / "run.json")
    content["analysis"]["describe"] = "whole_population"
    with fewer_resamples():
        result = steps_describe.unusual_rows_and_drift(StepInputs(
            run_file=content, study_folder=described.study_folder))
    by_part = artifact_in(result, "table:psi-between-parts").data
    by_year = artifact_in(result, "table:psi-between-years").data
    adversarial = artifact_in(result, "table:adversarial-validation").data
    predictors = set(MEASURES + CATEGORIES)

    for data in (by_part, by_year):
        assert set(data["predictor"]) == predictors
        assert data["psi"].notna().any()
    assert set(by_part["reference"].str.lower()) == {"training"}
    assert set(by_part["comparison"].str.lower()) == {"validation", "confirmation"}
    assert set(by_year["reference"].astype(str)) == {"2024"}
    assert set(by_year["comparison"].astype(str)) == {"2025"}
    assert set(adversarial["comparison"].str.lower()) == {"validation", "confirmation"}
    assert adversarial["auc"].between(0, 1).all()
    assert adversarial["fit_rows"].gt(adversarial["score_rows"]).all()


def test_a_describe_run_with_no_target_runs_every_step_to_its_checkpoint(
        described: Described) -> None:
    content = run_file.read_run_file(described.run_folder / "run.json")
    assert content["objective"]["targets"] == []
    for name in step_names():
        assert name in described.results
        saved = json.loads((described.run_folder / CHECKPOINTS_FOLDER / f"{name}.json")
                           .read_text(encoding="utf-8"))
        assert saved["finished"], name


def test_no_describe_step_proposes_anything(described: Described) -> None:
    # describe decides nothing: each finding is description, never a Proposal.
    for name in step_names():
        assert described.results[name].proposals == [], name


def test_steps_describe_adds_no_public_function_but_its_steps() -> None:
    public = [name for name, value in vars(steps_describe).items()
              if inspect.isfunction(value) and value.__module__ == steps_describe.__name__
              and not name.startswith("_")]
    assert sorted(public) == sorted(step_names())


def test_every_describe_step_has_its_line(described: Described) -> None:
    steps = [line["step"] for line in recorded_lines(described.run_folder)]
    assert steps == step_names()


def test_each_describe_step_leaves_no_size_of_its_stated_cost_not_known(
        described: Described) -> None:
    assert stated_work_not_counted(described.run_folder) == []


def test_the_columns_described_are_counted_never_taken_as_0(described: Described) -> None:
    # describe has no Target, so no Objective counts its Predictors: they are the columns it
    # describes, excluding the Split assignment and exclusion markers.
    lines = {line["step"]: line for line in recorded_lines(described.run_folder)}
    for line in lines.values():
        assert COLUMNS_DESCRIBED_AS_0.search(line["big_o"]) is None, line["big_o"]
    weekly = lines["weekly_charts"]
    assert f"p = {number_text(len(described_names(described)))}" in weekly["big_o"]


# --- Distributions ---------------------------------------------------------------------------


def test_each_measure_s_distribution_is_fitted_and_its_best_family_ranked_first(
        described: Described) -> None:
    result = described.results["distributions"]
    for name in MEASURES:
        fits = artifact_in(result, artifact_id_of("table:fits", name)).data
        assert {"distribution", "aic_rank"} <= set(fits.columns)
        assert (fits["aic_rank"] == 1).any(), name


def test_the_distributions_are_fitted_on_the_training_rows_alone(described: Described) -> None:
    samples = described.results["distributions"].samples
    assert len(samples) >= len(MEASURES)
    assert {sample.population for sample in samples} == {training_rows(described)}


def test_each_category_s_levels_are_counted_on_the_training_rows(described: Described) -> None:
    levels = artifact_in(described.results["distributions"], "table:levels").data
    training = part_columns(described, CATEGORIES, "training")
    for name in CATEGORIES:
        counted = levels[levels["column"] == name]
        expected = training[name].value_counts()
        assert dict(zip(counted["level"], counted["rows"], strict=True)) == {
            str(level): int(count) for level, count in expected.items()}, name


# --- Capability beside the weekly charts, and the top terms of free text ---------------------


def test_each_capability_name_is_read_on_the_training_rows_with_a_value_and_a_date(
        described: Described) -> None:
    (made,) = artifacts_made(described.results, "table:capability")
    assert made.id == artifact_id_of("table:capability", CAPABILITY_COLUMN)
    training = part_columns(described, [CAPABILITY_COLUMN, "order_date"], "training")
    values = training[CAPABILITY_COLUMN].astype(float)
    read = values.notna() & training["order_date"].notna()
    assert made.n == int(read.sum())
    assert {"measure", "estimate", "low", "high"} <= set(made.data.columns)
    # The observed share outside spec leads, in percent: it needs no shape assumption.
    outside = float((values[read] > CAPABILITY_UPPER).mean()) * 100
    assert made.data["estimate"].iloc[0] == pytest.approx(outside, abs=1e-6)


def write_text_and_measure(folder: Path, rows: int = 4_000, seed: int = 37) -> None:
    """Write the Clean dataset NOTES_DATASET in the Study folder `folder`: a measure
    `fill_time` drawn normal around 10, a date `order_date` over 40 weeks, the Grouping
    columns `site` (pump or road) and `shift` (day or night, unrelated to the text), and the
    free-text column `notes`, whose words differ by site (TEXT_BY_SITE), each row also holding
    an order number and EMAIL, and RARE_TERM in fewer rows than the privacy floor. Of every
    20 rows, 18 are Training, one Validation and one Confirmation."""
    folder.mkdir(parents=True, exist_ok=True)
    cache_folder = folder / "typed-columns-notes"
    generator = np.random.default_rng(seed)
    site = generator.choice(list(TEXT_BY_SITE), size=rows)
    notes = np.array([f"{TEXT_BY_SITE[name]} for order {number} ask {EMAIL}"
                      for name, number in zip(site, generator.integers(1_000, 9_999, rows),
                                              strict=True)], dtype=object)
    notes[:RARE_ROWS] = [f"{note} {RARE_TERM}" for note in notes[:RARE_ROWS]]
    days = pd.Timestamp("2024-01-01") + pd.to_timedelta(np.arange(rows) % 280, unit="D")
    cached = pd.DataFrame({
        "row_id": np.arange(rows).astype(str), "site": site,
        "shift": generator.choice(["day", "night"], size=rows), "notes": notes,
        "order_date": days.strftime("%Y-%m-%d")})
    types = {"row_id": {"type": "identifier"}, "site": {"type": "categorical"},
             "shift": {"type": "categorical"}, "notes": {"type": "free text"},
             "order_date": {"type": "date", "format": "%Y-%m-%d"}}
    cache.write_column_cache([cached], types, cache_folder)
    twentieth = np.arange(rows) % 20
    part = np.select([twentieth == 18, twentieth == 19], ["validation", "confirmation"],
                     "training")
    prepare_path = folder / "prepare.json"
    run_file.write_run_file(run_file.starting_run_file("prepare"), prepare_path)
    clean_dataset.write_clean_dataset(
        folder / NOTES_DATASET, cache_folder=cache_folder, cached_columns=list(cached),
        new_columns={"fill_time": pd.Series(generator.normal(10, 1, size=rows))},
        part=pd.Series(part), lineage={"entries": [], "cleaning_scripts": []}, profile={},
        run_file=prepare_path)


def notes_run_file(*, grouping: list[str], dates: list[str],
                   capability: list[str]) -> dict[str, object]:
    """A describe Run file of the Clean dataset `write_text_and_measure` writes, with the
    Grouping columns `grouping`, the period columns `dates` and the `capability:` names
    `capability`, at the confidence level LEVEL."""
    content = run_file.starting_run_file("describe")
    content["inputs"]["clean_datasets"] = [NOTES_DATASET]
    content["columns"]["grouping_columns"] = grouping
    content["columns"]["period_columns"] = dates
    content["suite"]["add"] = capability
    content["objective"]["confidence"] = LEVEL
    return content


def describe_steps_of(folder: Path, content: dict[str, object]) -> dict[str, StepResult]:
    """Every describe step's result, each step run in order on the Study in `folder` as the
    runner runs it: given the sections of `content` it reads and the results before it."""
    results: dict[str, StepResult] = {}
    with fewer_resamples():
        for step in workflows.WORKFLOWS["describe"].steps:
            results[step.function.__name__] = step.function(StepInputs(
                run_file=workflows.run_file_sections(step.reads, content),
                earlier=dict(results), study_folder=folder))
    return results


def artifacts_made(results: dict[str, StepResult], prefix: str) -> list[ArtifactData]:
    """Every Artifact some step of `results` made whose id starts with `prefix`."""
    return [artifact for result in results.values() for artifact in result.artifacts
            if artifact.id.startswith(prefix)]


@pytest.fixture(scope="module")
def notes_described(tmp_path_factory: pytest.TempPathFactory) -> NotesRun:
    """The Study folder of `write_text_and_measure`'s Clean dataset, and its describe steps'
    results with `site` and `shift` as Grouping columns, `order_date` as the period column,
    and `fill_time` given both spec limits."""
    folder = tmp_path_factory.mktemp("notes") / "study"
    write_text_and_measure(folder)
    content = notes_run_file(grouping=["site", "shift"], dates=["order_date"],
                             capability=[NOTES_CAPABILITY])
    return folder, describe_steps_of(folder, content)


def measures_of(made: ArtifactData) -> set[str]:
    return set(made.data["measure"].astype(str))


def test_with_a_date_capability_gives_pp_ppk_cp_and_cpk(
        notes_described: NotesRun) -> None:
    _, results = notes_described
    (made,) = artifacts_made(results, "table:capability")
    assert made.id == artifact_id_of("table:capability", "fill_time")
    assert {"Pp", "Ppk", "Cp", "Cpk"} <= measures_of(made)


def test_with_no_date_capability_gives_pp_and_ppk_alone(
        notes_described: NotesRun) -> None:
    folder, _ = notes_described
    results = describe_steps_of(folder, notes_run_file(grouping=[], dates=[],
                                                       capability=[NOTES_CAPABILITY]))
    (made,) = artifacts_made(results, "table:capability")
    assert {"Pp", "Ppk"} <= measures_of(made)
    assert not {"Cp", "Cpk"} & measures_of(made)
    assert artifacts_made(results, "table:top-terms") == []


def top_terms_by(results: dict[str, StepResult], grouping: str) -> ArtifactData:
    """The top terms of `notes` by the levels of the Grouping column `grouping`."""
    found = [made for made in artifacts_made(results, "table:top-terms")
             if grouping in made.title]
    assert len(found) == 1, [made.title for made in artifacts_made(results, "table:top-terms")]
    return found[0]


def test_the_top_terms_are_found_for_each_grouping_column_s_levels(
        notes_described: NotesRun) -> None:
    _, results = notes_described
    made = artifacts_made(results, "table:top-terms")
    assert len(made) == 2
    assert all("notes" in item.title for item in made)
    by_site = top_terms_by(results, "site")
    assert {"group", "term", "share_ratio", "log_odds"} <= set(by_site.data.columns)
    # The caption says what each of the two ratios is.
    assert "log-odds ratio" in by_site.caption, by_site.caption
    assert re.search(r"\bshare\b", by_site.caption), by_site.caption
    assert set(by_site.data["group"].astype(str)) == set(TEXT_BY_SITE)
    for site, words in TEXT_BY_SITE.items():
        terms = set(by_site.data.loc[by_site.data["group"].astype(str) == site, "term"])
        assert set(words.split()) & terms, (site, terms)
    top_terms_by(results, "shift")


def test_the_top_terms_are_found_on_training_without_confirmation(
        notes_described: NotesRun) -> None:
    folder, results = notes_described
    by_site = top_terms_by(results, "site")
    training = clean_dataset.open_clean_dataset(folder / NOTES_DATASET, [PART_COLUMN])
    assert 0 < by_site.n <= int((training[PART_COLUMN].astype(str) == "training").sum())
    assert "confirmation_log_odds" not in by_site.data
    assert "Confirmation" not in by_site.caption


def test_no_term_under_the_privacy_floor_nor_any_raw_text_is_carried(
        notes_described: NotesRun) -> None:
    _, results = notes_described
    top_terms = artifacts_made(results, "table:top-terms")
    assert top_terms
    for made in top_terms:
        terms = made.data["term"].astype(str)
        assert RARE_TERM not in set(terms)
        assert not terms.str.contains(r"@|\d").any(), list(terms)
    carried = repr([(made.title, made.caption, made.data)
                    for result in results.values() for made in result.artifacts])
    assert RARE_TERM not in carried
    assert EMAIL not in carried
    assert "for order" not in carried


# --- Missingness -----------------------------------------------------------------------------


def test_the_patterns_of_columns_missing_together_are_every_column_s_on_training_rows(
        described: Described) -> None:
    patterns = artifact_in(described.results["missingness"], "table:missing-patterns").data
    expected = missing_patterns(part_columns(described, described_names(described),
                                             "training"))
    pd.testing.assert_frame_equal(patterns.reset_index(drop=True), expected, check_dtype=False)
    assert any("distance_km" in text for text in patterns["columns missing"])


def test_the_patterns_caption_says_how_many_sets_it_lists(described: Described) -> None:
    caption = artifact_in(described.results["missingness"], "table:missing-patterns").caption
    assert caption.startswith(
        f"The most common sets of columns missing together, at most {MOST_PATTERNS}")


def test_each_column_s_missing_values_are_counted_on_training_rows(
        described: Described) -> None:
    counted = artifact_in(described.results["missingness"], "table:missing-by-column").data
    names = described_names(described)
    training = part_columns(described, names, "training")
    assert list(counted["column"]) == names
    assert dict(zip(counted["column"], counted["missing"], strict=True)) == {
        name: int(training[name].isna().sum()) for name in names}


# --- Associations: ranked by effect size, the strongest with intervals -------------------


def test_every_pair_of_the_columns_paired_is_measured(described: Described) -> None:
    table = associations_table(described)
    assert ASSOCIATION_COLUMNS <= set(table.columns)
    paired = set(table["first"]) | set(table["second"])
    assert set(MEASURES) | set(CATEGORIES) <= paired
    assert not paired & NOT_PAIRED
    pairs = set(ranked_pairs(table))
    assert len(pairs) == math.comb(len(paired), 2)


def test_the_pairs_are_ranked_by_effect_size_never_by_p_value(described: Described) -> None:
    table = associations_table(described)
    assert not [name for name in table.columns if re.search(r"p.?value", name, re.IGNORECASE)]
    sizes = table["estimate"].abs().to_numpy(dtype=float)
    measured = ~np.isnan(sizes)
    # Every pair that could be measured comes before every one that couldn't.
    assert not (np.diff(measured.astype(int)) > 0).any()
    assert (np.diff(sizes[measured]) <= 1e-12).all()


def test_only_the_30_strongest_pairs_have_intervals(described: Described) -> None:
    table = associations_table(described)
    top = set(ranked_pairs(table)[:TOP_PAIRS])
    assert len(top) == TOP_PAIRS
    for _, row in table.iterrows():
        if pair_of(row) in top:
            assert np.isfinite([row["low"], row["high"]]).all(), (row["first"], row["second"])
        else:
            assert np.isnan([row["low"], row["high"]]).all(), (row["first"], row["second"])


def test_each_estimate_reads_every_training_row_and_its_interval_is_at_the_run_s_level(
        described: Described) -> None:
    row = row_of(associations_table(described), "distance_km", "travel_minutes", "Pearson r")
    training = part_columns(described, ["distance_km", "travel_minutes"], "training")
    both = training["distance_km"].notna() & training["travel_minutes"].notna()
    expected = stats.pearsonr(training["distance_km"][both], training["travel_minutes"][both])
    interval = expected.confidence_interval(LEVEL)
    assert row["n"] == int(both.sum())
    assert row["estimate"] == pytest.approx(expected.statistic)
    assert (row["low"], row["high"]) == pytest.approx((interval.low, interval.high))


def test_each_strongest_pair_is_an_exploratory_claim_worded_as_an_association(
        described: Described) -> None:
    table = associations_table(described)
    claims = described.results["associations"].claims
    assert len(claims) == TOP_PAIRS
    strongest = {}
    for _, row in table.iterrows():
        strongest.setdefault(pair_of(row), row)
    rows = [strongest[pair] for pair in ranked_pairs(table)[:TOP_PAIRS]]
    for claim, row in zip(claims, rows, strict=True):
        assert not claim.primary and not claim.checked_on_confirmation
        assert claim.citations == ["table:associations"]
        assert claim.estimate == pytest.approx(row["estimate"])
        assert claim.interval == pytest.approx((row["low"], row["high"]))
        assert claim.n == row["n"]
        assert ASSOCIATION_WORDS.search(claim.text), claim.text
        assert CAUSAL_WORDS.search(claim.text) is None, claim.text


# --- Collinearity ----------------------------------------------------------------------------


def test_each_column_s_vif_is_measured_on_the_training_rows(described: Described) -> None:
    vifs = artifact_in(described.results["collinearity"], "table:collinearity").data
    predictors = list(vifs["predictor"])
    assert {"distance_km", "distance_km_log", "travel_minutes", "fuel_cost"} <= set(predictors)
    expected = vif_table(part_columns(described, predictors, "training"), predictors)
    pd.testing.assert_frame_equal(vifs.reset_index(drop=True), expected, check_dtype=False)
    artifact_in(described.results["collinearity"], "table:condition-indices")


def test_the_vif_caption_names_both_flags_its_table_writes(described: Described) -> None:
    # A VIF over 5 is flagged "over 5", and one of 10 or more is flagged "10 or more" (the
    # Statistics guide's VIF entry): the caption beside the flag column says both.
    caption = artifact_in(described.results["collinearity"], "table:collinearity").caption
    assert '"over 5"' in caption and '"10 or more"' in caption
    assert "pruning starts" in caption


def test_the_collinear_clusters_group_the_columns_that_overlap(described: Described) -> None:
    result = described.results["collinearity"]
    clusters = artifact_in(result, "table:collinear-clusters").data
    vifs = artifact_in(result, "table:collinearity").data
    vif_of = dict(zip(vifs["predictor"], vifs["VIF"], strict=True))
    assert not clusters["column"].duplicated().any()
    members = [set(group["column"]) for _, group in clusters.groupby("cluster")]
    assert any({"distance_km", "travel_minutes", "fuel_cost"} <= group for group in members)
    assert any({"order_date_days_since_first", "billing_date_days_since_first"} <= group
               for group in members)
    for name in clusters["column"]:
        assert vif_of[name] > 5, name


# --- Groups of rows alike --------------------------------------------------------------------


def test_the_row_groups_split_the_complete_training_rows_each_told_by_how_it_differs(
        described: Described) -> None:
    result = described.results["row_groups"]
    groups = artifact_in(result, "table:row-groups").data
    assert ROW_GROUP_COLUMNS <= set(groups.columns)
    clustered = list(dict.fromkeys(groups["column"]))
    training = pd.DataFrame(part_columns(described, clustered, "training"))
    complete = int(training.notna().all(axis=1).sum())
    by_group = groups.groupby("group")
    assert 2 <= by_group.ngroups <= MOST_GROUPS
    assert all(group["rows"].nunique() == 1 for _, group in by_group)
    assert sum(int(group["rows"].iloc[0]) for _, group in by_group) == complete
    for name, group in by_group:
        assert (group["group median"] != group["rest median"]).any(), name
        assert group["description"].str.contains("against").any(), name
        assert group["description"].str.contains("%").any(), name
    assert [sample.population for sample in result.samples] == [complete]


# --- Weekly control charts -------------------------------------------------------------------


def test_each_measured_or_yes_no_column_is_charted_week_by_week(described: Described) -> None:
    result = described.results["weekly_charts"]
    for name in [*MEASURES, "late"]:
        chart = artifact_in(result, artifact_id_of("table:control-chart", name))
        assert 0 < chart.n <= training_rows(described), name


def test_with_no_date_nothing_is_charted(described: Described) -> None:
    content = run_file.read_run_file(described.run_folder / "run.json")
    content["columns"]["period_columns"] = []
    (step,) = [step for step in workflows.WORKFLOWS["describe"].steps
               if step.function is steps_describe.weekly_charts]
    result = steps_describe.weekly_charts(StepInputs(
        run_file=workflows.run_file_sections(step.reads, content),
        study_folder=described.study_folder))
    assert [made for made in result.artifacts
            if made.id.startswith("table:control-chart")] == []
    assert result.sizes["W"] == 0


# --- Describe confines each analysis to the selected rows ---------------------------------


def test_default_describe_never_checks_pairs_or_drift_on_held_out_parts(
        described: Described) -> None:
    assert "confirmation" not in described.results
    assert all(line["step"] != "confirmation" for line in recorded_lines(described.run_folder))
    ids = {item.id for result in described.results.values() for item in result.artifacts}
    assert ids.isdisjoint({"table:associations-confirmation", "table:psi-between-parts",
                           "table:psi-between-years", "table:adversarial-validation"})


def test_default_pairs_run_without_access_to_held_out_values(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    inputs = write_numbers(tmp_path / "study", rows=20, measures=2)

    def training_only(folder: Path, names: list[str]) -> dict[str, pd.Series]:
        columns = open_clean_dataset(folder, names)
        for name in {"x0", "x1"}.intersection(columns):
            columns[name] = columns[name].iloc[:18]
        return columns

    monkeypatch.setattr(steps_describe, "open_clean_dataset", training_only)
    result = steps_describe.associations(inputs)
    assert result.claims
    assert all(claim.n == 18 and not claim.checked_on_confirmation for claim in result.claims)


def test_an_unmeasurable_pair_has_a_reason_and_no_claim(tmp_path: Path) -> None:
    inputs = write_numbers(tmp_path / "study", rows=1, measures=2)
    result = steps_describe.associations(inputs)
    table = artifact_in(result, "table:associations").data
    assert not table.empty
    assert table["estimate"].isna().all()
    assert table["note"].str.len().gt(0).all()
    assert result.claims == []


def test_whole_population_pairs_use_all_eligible_rows_at_the_run_s_level(
        described: Described) -> None:
    content = run_file.read_run_file(described.run_folder / "run.json")
    content["analysis"]["describe"] = "whole_population"
    with fewer_resamples():
        result = steps_describe.associations(StepInputs(
            run_file=content, study_folder=described.study_folder))
    table = artifact_in(result, "table:associations").data
    row = row_of(table, "distance_km", "travel_minutes", "Pearson r")
    columns = part_columns(described, ["distance_km", "travel_minutes"], None)
    both = columns["distance_km"].notna() & columns["travel_minutes"].notna()
    expected = stats.pearsonr(columns["distance_km"][both], columns["travel_minutes"][both])
    interval = expected.confidence_interval(LEVEL)
    assert row["n"] == int(both.sum())
    assert row["estimate"] == pytest.approx(expected.statistic)
    assert (row["low"], row["high"]) == pytest.approx((interval.low, interval.high))
    assert len(result.claims) == TOP_PAIRS
    for claim in result.claims:
        assert not claim.checked_on_confirmation and not claim.primary
        assert claim.citations == ["table:associations"]
        assert "whole eligible population" in claim.text


# --- The Split's own columns --------------------------------------------------------------


def write_uneven_strata(folder: Path, *, uneven: bool) -> StepInputs:
    """Write a Clean dataset of 600 rows whose `size` is larger at the north site than at the
    south one. With `uneven`, it holds the columns the Split adds where it drew the two strata
    unevenly: a stratum weight that says the site again, and a mark on no row. Return a describe
    run's inputs, of the whole population."""
    generator = np.random.default_rng(1)
    big = generator.random(600) < 0.5
    cached = pd.DataFrame({
        "ordered": (np.datetime64("2024-01-01") + np.arange(600)).astype(str),
        "size": np.round(np.where(big, 20, 10) + generator.normal(0, 1, 600), 2),
        "cost": np.round(generator.normal(50, 5, 600), 2),
        "site": np.where(big, "north", "south")})
    types = {"ordered": {"type": "date", "format": "%Y-%m-%d"}, "size": {"type": "numeric"},
             "cost": {"type": "numeric"}, "site": {"type": "categorical"}}
    folder.mkdir()
    cache.write_column_cache([cached.astype("string")], types, folder / "typed-columns")
    prepare_path = folder / "prepare.json"
    run_file.write_run_file(run_file.starting_run_file("prepare"), prepare_path)
    of_the_split = {}
    if uneven:
        of_the_split = {LEFT_OUT_COLUMN: pd.Series(np.zeros(600, dtype=bool)),
                        WEIGHT_COLUMN: pd.Series(np.where(big, 0.5, 1.5))}
    clean_dataset.write_clean_dataset(
        folder / "clean-sizes-1", cache_folder=folder / "typed-columns",
        cached_columns=list(cached), new_columns=of_the_split,
        part=pd.Series(np.where(np.arange(600) % 5 == 4, "validation", "training")),
        lineage={"entries": [], "cleaning_scripts": []}, profile={}, run_file=prepare_path)
    content = run_file.starting_run_file("describe")
    content["inputs"]["clean_datasets"] = ["clean-sizes-1"]
    content["columns"]["period_columns"] = ["ordered"]
    content["analysis"]["describe"] = "whole_population"
    return StepInputs(run_file=content, study_folder=folder)


@pytest.mark.parametrize("step", [
    item.function for item in workflows.WORKFLOWS["describe"].steps],
    ids=lambda step: step.__name__)
def test_the_split_s_own_columns_change_nothing_describe_finds(
        step: Callable[[StepInputs], StepResult], tmp_path: Path) -> None:
    """How prepare divided the rows says nothing of the data."""
    with fewer_resamples():
        found = [step(write_uneven_strata(tmp_path / str(uneven), uneven=uneven))
                 for uneven in (False, True)]
    # The row of the Clean dataset itself says whether it holds the Split's weights.
    even, uneven = (dataclasses.replace(result, log_rows=[
        row for row in result.log_rows if row.action != "dataset_used"]) for result in found)
    assert uneven.artifacts
    assert repr(uneven) == repr(even)


def test_no_count_of_a_dataset_s_columns_holds_the_split_s_own(tmp_path: Path) -> None:
    """The run summary's rows by columns, whichever Workflow reads the Clean dataset, and the
    size a forecast gives of it."""
    inputs = write_uneven_strata(tmp_path / "study", uneven=True)
    held = {"n": 600, "c": 4}
    assert run_summary.dataset_dimensions_of(inputs.run_file, inputs.study_folder) == held
    content = run_file.starting_run_file("forecast")
    content["inputs"]["clean_datasets"] = ["clean-sizes-1"]
    content["forecast"] |= {"date": "ordered", "measures": [{"measure": "cost", "how": "mean"}]}
    forecast = steps_forecast.dated_clean_dataset(
        StepInputs(run_file=content, study_folder=inputs.study_folder))
    assert forecast.sizes == held


# --- The pairs step on Clean datasets the tests write -------------------------------------


def write_numbers(folder: Path, rows: int, measures: int, seed: int = 31, *,
                  categories: int = 0, wide_levels: int = 0,
                  step: Callable[[StepInputs], StepResult] = steps_describe.associations
                  ) -> StepInputs:
    """Write associated number columns and optional categorical columns, with a categorical
    `wide` of `wide_levels` levels where given, each level in every part. Of every 20 rows,
    18 are Training, one Validation and one Confirmation. Return `step`'s inputs."""
    folder.mkdir(parents=True)
    cache_folder = folder / "typed-columns-numbers"
    generator = np.random.default_rng(seed)
    cached = {"row_id": np.arange(rows).astype(str)}
    types = {"row_id": {"type": "identifier"}}
    for position in range(categories):
        name = f"category{position}"
        cached[name] = generator.choice(["east", "north", "west"], size=rows)
        types[name] = {"type": "categorical"}
    if wide_levels:
        cached["wide"] = np.char.add("level", (np.arange(rows) // 20 % wide_levels).astype(str))
        types["wide"] = {"type": "categorical"}
    cache.write_column_cache([pd.DataFrame(cached)], types, cache_folder)
    base = generator.normal(size=rows)
    numbers = {"x0": pd.Series(base)}
    for position in range(1, measures):
        noise = generator.normal(size=rows)
        numbers[f"x{position}"] = pd.Series(base + noise if position == 1 else noise)
    twentieth = np.arange(rows) % 20
    part = np.select([twentieth == 18, twentieth == 19], ["validation", "confirmation"],
                     "training")
    prepare_path = folder / "prepare.json"
    run_file.write_run_file(run_file.starting_run_file("prepare"), prepare_path)
    clean_dataset.write_clean_dataset(
        folder / "clean-numbers-1", cache_folder=cache_folder, cached_columns=list(cached),
        new_columns=numbers, part=pd.Series(part),
        lineage={"entries": [], "cleaning_scripts": []}, profile={}, run_file=prepare_path)
    content = run_file.starting_run_file("describe")
    content["inputs"]["clean_datasets"] = ["clean-numbers-1"]
    (reads,) = [item.reads for item in workflows.WORKFLOWS["describe"].steps
                if item.function is step]
    return StepInputs(run_file=workflows.run_file_sections(reads, content),
                      study_folder=folder)


@contextlib.contextmanager
def columns_opened(monkeypatch: pytest.MonkeyPatch) -> Iterator[list[str]]:
    """Each column a describe step opens from its Clean dataset, once for each time."""
    opened: list[str] = []

    def recorded(folder: Path, names: list[str] | None = None) -> dict[str, pd.Series]:
        opened.extend(names or [])
        return open_clean_dataset(folder, names)

    with monkeypatch.context() as patch:
        patch.setattr(steps_describe, "open_clean_dataset", recorded)
        yield opened


def test_collinearity_leaves_out_a_category_of_too_many_levels_without_opening_it(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # A category past MOST_LEVELS is left out of the design: counting its levels must not
    # load the whole column only to throw it away (standards.md, "Memory at size").
    inputs = write_numbers(tmp_path / "study", rows=20 * (MOST_LEVELS + 5), measures=2,
                           categories=1, wide_levels=MOST_LEVELS + 5,
                           step=steps_describe.collinearity)
    with columns_opened(monkeypatch) as opened:
        result = steps_describe.collinearity(inputs)
    assert "wide" not in opened
    vifs = artifact_in(result, "table:collinearity").data
    assert "wide" not in set(vifs["predictor"])
    assert {"x0", "x1", "category0"} <= set(vifs["predictor"])


def test_associations_counts_its_widest_category_without_opening_a_column_to_count_it(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Every column here is in the same pairs, so each is opened as often as the pairs need
    # it: a category opened once more is one loaded whole only to count its levels.
    inputs = write_numbers(tmp_path / "study", rows=20 * (MOST_LEVELS + 5), measures=2,
                           categories=1, wide_levels=MOST_LEVELS + 5)
    with columns_opened(monkeypatch) as opened, fewer_resamples():
        result = steps_describe.associations(inputs)
    counts = {name: opened.count(name) for name in ("x0", "x1", "category0", "wide")}
    assert len(set(counts.values())) == 1, counts
    assert result.sizes["k"] == MOST_LEVELS + 5


def test_a_gaussian_graph_fits_the_training_number_columns(tmp_path: Path) -> None:
    folder = tmp_path / "study"
    write_numbers(folder, rows=1_000, measures=3, categories=1)
    content = run_file.starting_run_file("describe")
    content["inputs"]["clean_datasets"] = ["clean-numbers-1"]
    (step,) = [step for step in workflows.WORKFLOWS["describe"].steps
               if step.function is steps_describe.unusual_rows_and_drift]
    inputs = StepInputs(run_file=workflows.run_file_sections(step.reads, content),
                        study_folder=folder)
    result = step.function(inputs)
    graph = artifact_in(result, "table:gaussian-graphical-model")

    assert graph.n == 900
    edge_values = [set(row) for row in graph.data.itertuples(index=False, name=None)]
    assert any({"x0", "x1"} <= row for row in edge_values)
    assert all(row.isdisjoint({"row_id", "category0", PART_COLUMN}) for row in edge_values)
    assert not [artifact for artifact in result.artifacts
                if artifact.id == "table:psi-between-years" and not artifact.data.empty]


def test_the_strongest_pairs_intervals_are_made_on_a_stated_sample_of_200_000_rows(
        tmp_path: Path) -> None:
    rows = 240_000
    result = steps_describe.associations(write_numbers(tmp_path / "study", rows, 3))
    training = int(np.count_nonzero(np.arange(rows) % 20 < 18))
    assert [(sample.population, sample.size) for sample in result.samples] == [
        (training, INTERVAL_ROWS)]
    table = artifact_in(result, "table:associations").data
    # The estimates still read every Training row.
    assert set(table["n"]) == {training}


def test_categorical_pair_bootstraps_run_only_on_the_reported_sample(
        described: Described, monkeypatch: pytest.MonkeyPatch) -> None:
    sample_size = 300
    seed = 41
    population = training_rows(described)
    expected_sample = cache.stated_sample(population, sample_size, seed)
    content = run_file.read_run_file(described.run_folder / "run.json")
    inputs = StepInputs(run_file=content, study_folder=described.study_folder)
    bootstrapped_rows = []
    table_bootstrap = associations._table_bootstrap_interval

    def record_bootstrap(table: np.ndarray, seed: int, level: float) -> tuple[float, float]:
        bootstrapped_rows.append(int(table.sum()))
        return table_bootstrap(table, seed, level)

    with monkeypatch.context() as patch, fewer_resamples():
        patch.setattr(steps_describe, "INTERVAL_ROWS", sample_size)
        patch.setattr(associations, "_table_bootstrap_interval", record_bootstrap)
        result = steps_describe.associations(inputs)

    (sample,) = result.samples
    assert (sample.population, sample.size, sample.method, sample.seed) == (
        population, sample_size, expected_sample.method, seed)
    np.testing.assert_array_equal(sample.rows, expected_sample.rows)
    table = artifact_in(result, "table:associations").data
    baseline = associations_table(described)
    ranking = ["first", "second", "measure", "estimate", "n", "note"]
    pd.testing.assert_frame_equal(table[ranking], baseline[ranking])

    table_interval = baseline["interval method"].str.startswith(
        "percentile bootstrap of the table")
    shown = table[table_interval]
    assert not shown.empty
    names = sorted(set(shown["first"]) | set(shown["second"]))
    training = part_columns(described, names, "training")
    expected_rows = []
    with fewer_resamples():
        for row in shown.to_dict("records"):
            first, second = (training[row[name]].iloc[expected_sample.rows]
                             for name in ("first", "second"))
            expected = associations.cramers_v(first, second, seed, LEVEL)
            assert (row["low"], row["high"]) == pytest.approx(expected.interval)
            assert row["interval method"] == expected.interval_method
            expected_rows.append(expected.n)

    assert sorted(bootstrapped_rows) == sorted(expected_rows)


def pairs_job_at(folder: Path, rows_of: Callable[[int], int],
                 measures_of: Callable[[int], int]) -> Callable[[int], Callable[[], object]]:
    """The pairs step's job at a size: on a Clean dataset of `rows_of(size)` rows and
    `measures_of(size)` number columns, written before the job is timed."""

    def job_at(size: int) -> Callable[[], object]:
        inputs = write_numbers(scaling.new_folder_in(folder) / f"at-{size}", rows_of(size),
                               measures_of(size))
        return lambda: steps_describe.associations(inputs)

    return job_at


# Three number columns make 3 pairs, and four make 6: twice the pairs.
MEASURES_FOR_PAIRS = {3: 3, 6: 4}


@pytest.mark.scaling
@pytest.mark.slow
def test_the_pairs_step_takes_at_most_two_and_a_half_times_as_long_at_twice_the_rows(
        tmp_path: Path) -> None:
    scaling.check_time_scales(pairs_job_at(tmp_path, lambda rows: rows, lambda rows: 4),
                              scaling.ROWS)


@pytest.mark.scaling
@pytest.mark.slow
def test_the_pairs_step_takes_at_most_two_and_a_half_times_as_long_at_twice_the_pairs(
        tmp_path: Path) -> None:
    scaling.check_time_scales(
        pairs_job_at(tmp_path, lambda pairs: scaling.ROWS[0],
                     lambda pairs: MEASURES_FOR_PAIRS[pairs]), (3, 6))


@pytest.mark.scaling
@pytest.mark.slow
def test_the_pairs_step_holds_its_memory_flat_as_the_pairs_double(tmp_path: Path) -> None:
    scaling.check_peak_flat(
        pairs_job_at(tmp_path, lambda pairs: scaling.ROWS[0],
                     lambda pairs: MEASURES_FOR_PAIRS[pairs]), (3, 6))


@pytest.mark.scaling
@pytest.mark.slow
def test_the_mixed_pairs_step_scales_when_rows_double(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(intervals, "resamples_of", lambda _level: 32)

    def job_at(rows: int) -> Callable[[], StepResult]:
        inputs = write_numbers(tmp_path / f"mixed-{rows}", rows, 2, categories=2)
        return lambda: steps_describe.associations(inputs)

    scaling.check_time_scales(job_at, scaling.ROWS)


@pytest.mark.scaling
@pytest.mark.slow
def test_the_mixed_pairs_step_scales_and_keeps_peak_flat_when_pairs_double(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(intervals, "resamples_of", lambda _level: 32)

    def jobs_in(folder: Path) -> Callable[[int], Callable[[], StepResult]]:
        def job_at(pairs: int) -> Callable[[], StepResult]:
            categories = MEASURES_FOR_PAIRS[pairs] - 1
            inputs = write_numbers(scaling.new_folder_in(folder) / f"mixed-{pairs}",
                                   scaling.ROWS[0], 1, categories=categories)
            return lambda: steps_describe.associations(inputs)
        return job_at

    scaling.check_time_scales(jobs_in(tmp_path), (3, 6))
    scaling.check_peak_flat(jobs_in(tmp_path), (3, 6))


@pytest.mark.scaling
@pytest.mark.slow
def test_weekly_charts_without_dates_skip_categories_as_rows_and_columns_grow(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def split_only(folder: Path, names: list[str]) -> dict[str, pd.Series]:
        assert set(names) <= {PART_COLUMN, LEFT_OUT_COLUMN}
        return open_clean_dataset(folder, names)

    monkeypatch.setattr(steps_describe, "open_clean_dataset", split_only)

    def weekly_job(rows: int, categories: int) -> Callable[[], StepResult]:
        folder = tmp_path / f"weekly-{rows}-{categories}"
        write_numbers(folder, rows, 1, categories=categories)
        content = run_file.starting_run_file("describe")
        content["inputs"]["clean_datasets"] = ["clean-numbers-1"]
        inputs = StepInputs(run_file=content, study_folder=folder)
        return lambda: steps_describe.weekly_charts(inputs)

    scaling.check_time_scales(lambda rows: weekly_job(rows, 4), scaling.ROWS)
    scaling.check_time_scales(lambda count: weekly_job(scaling.ROWS[0], count), (8, 16))


# --- Memory as the rows grow ------------------------------------------------------------------


def write_described_columns(folder: Path, rows: int, seed: int = 43) -> None:
    """Write the Clean dataset `clean-grown-1` of `rows` rows in the Study folder `folder`,
    each kind of column describe reads: three measures, one with values missing, a yes/no
    column, two categories, an identifier and a date over a year. Of every 20 rows, 18 are
    Training, one Validation and one Confirmation."""
    generator = np.random.default_rng(seed)
    cache_folder = folder / "typed-columns-grown"
    days = pd.Timestamp("2024-01-01") + pd.to_timedelta(np.arange(rows) % 364, unit="D")
    cached = pd.DataFrame({
        "row_id": np.arange(rows).astype(str),
        "site": generator.choice(["north", "south", "east"], rows),
        "channel": generator.choice(["web", "phone"], rows),
        "order_date": days.strftime("%Y-%m-%d")})
    types = {"row_id": {"type": "identifier"}, "site": {"type": "categorical"},
             "channel": {"type": "categorical"},
             "order_date": {"type": "date", "format": "%Y-%m-%d"}}
    cache.write_column_cache([cached], types, cache_folder)
    base = generator.normal(size=rows)
    minutes = base + generator.normal(size=rows)
    minutes[generator.random(rows) < 0.05] = np.nan
    measures = {"distance": pd.Series(3 * base + 20), "minutes": pd.Series(minutes),
                "cost": pd.Series(generator.lognormal(2, 0.5, rows)),
                "late": pd.Series(generator.random(rows) < 0.2)}
    twentieth = np.arange(rows) % 20
    part = np.select([twentieth == 18, twentieth == 19], ["validation", "confirmation"],
                     "training")
    prepare_path = folder / "prepare.json"
    run_file.write_run_file(run_file.starting_run_file("prepare"), prepare_path)
    clean_dataset.write_clean_dataset(
        folder / "clean-grown-1", cache_folder=cache_folder, cached_columns=list(cached),
        new_columns=measures, part=pd.Series(part),
        lineage={"entries": [], "cleaning_scripts": []}, profile={}, run_file=prepare_path)


def describe_peaks_of(folder: Path, rows: int) -> dict[str, float]:
    """Each describe step's memory peak, in MiB, as the runner records it, in a run of a new
    Study in `folder` over `write_described_columns`' Clean dataset of `rows` rows."""
    study = eh.new_study(folder)
    write_described_columns(folder, rows)
    started = []
    printed_by(lambda: started.append(study.new_run("describe", "grown")))

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["clean_datasets"] = ["clean-grown-1"]
        content["columns"]["grouping_columns"] = ["site"]
        content["columns"]["period_columns"] = ["order_date"]

    edit_run_file(started[0]._folder, name_the_data)
    with stub_describe_report([]), fewer_resamples():
        printed = printed_by(started[0].go)
    assert "The run is done" in printed, printed
    record = json.loads((started[0]._folder / "run-record.json").read_text(encoding="utf-8"))
    return {entry["step"]: entry["memory_peak_mib"] for entry in record["step_times"]}


# The steps held here. Each reads whole typed columns of the Clean dataset on its part's rows,
# never in chunks, so each grows with the rows by the copies of the columns it holds.
GROWN_STEPS = ("distributions", "missingness", "associations", "collinearity", "row_groups",
               "unusual_rows_and_drift", "weekly_charts")


@pytest.mark.scaling
def test_each_step_s_memory_grows_only_by_a_few_copies_of_its_columns_as_the_rows_grow(
        tmp_path: Path) -> None:
    # The larger size runs twice, and each step keeps its smaller peak, as prepare's
    # test_memory_stays_flat_as_the_rows_grow does: a table Python keeps for the whole process
    # can grow by megabytes at once in whichever step is running, once; what grows with the
    # rows is in both runs.
    peaks: dict[int, dict[str, float]] = {}
    for number, rows in enumerate((10_000, 40_000, 40_000)):
        measured = describe_peaks_of(tmp_path / str(number), rows)
        scaling.keep_smaller_peaks(peaks, rows, measured)
    assert set(GROWN_STEPS) <= set(peaks[10_000])
    rows_more = 40_000 - 10_000
    for step in GROWN_STEPS:
        small, large = peaks[10_000][step], peaks[40_000][step]
        # A step that reads whole typed columns grows with them, by a few copies of the
        # columns it reads, as prepare's column readers do: under 256 bytes for each row more.
        grew = scaling.bytes_a_row_more(small, large, rows_more)
        print(f"{step}: {small:.1f} MiB at 10,000 rows, {large:.1f} MiB at 40,000, "
              f"{grew:.0f} bytes a row more")
        assert grew < scaling.COLUMN_COPIES_BYTES, (step, small, large)
