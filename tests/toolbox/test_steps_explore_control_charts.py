"""The weekly control charts of explore's `distributions` step, and the process capability
beside them (`eda_helper/steps_explore_control_charts.py`), on a Clean dataset the tests write:
a measured Target with a date whose weekly mean shifts for a few weeks, a steady measured
Predictor and a category Predictor. Each `capability:<column>:<LSL>:<USL>` name in
`suite.add` gives the capability of the Target or a measured Predictor, read on the rows its
control chart reads, with every index and its interval; with no date, only Pp and Ppk.
"""

from __future__ import annotations

import dataclasses
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
from eda_helper import (cache, clean_dataset, run_file, steps_explore_distributions,
                        suite_distributions, workflows)
from eda_helper.artifacts import artifact_id_of
from eda_helper.records import ArtifactData, LineageEntry, StepInputs, StepResult
from eda_helper.refusals import Refused

from explore_walks import fewer_resamples

# The Clean dataset the tests write, its Target and Predictors, and its date.
DATASET = "clean-fills-1"
TARGET = "fill_time"
MEASURE = "pressure"
CATEGORY = "site"
DATE = "order_date"
DAY_COUNT = "order_date_days_since_first"
ROWS = 4_000
DAYS = 280
# The weeks (by day of the data) the Target's mean shifts up for, and by how much: about ten
# times the standard error of a week's mean, so the weekly I-MR chart flags them.
SHIFTED_DAYS = (140, 161)
SHIFT = 1.0
# The capability names the run states: two-sided with a target value for the Target,
# one-sided for the measured Predictor.
TARGET_CAPABILITY = f"capability:{TARGET}:6:14:10"
MEASURE_CAPABILITY = f"capability:{MEASURE}::65"
# The run's confidence level: not the default, so an interval at 0.95 would show.
LEVEL = 0.9
# The indices a two-sided spec with dates gives, after the share outside spec.
EVERY_INDEX = {"Pp", "Ppk", "Cp", "Cpk"}
SHARE_OUTSIDE = "share outside spec (%)"
SHIFT_WARNING = ("the process shifted during these weeks, so these indices describe the past "
                 "mix, not a stable process")
# The explore steps up to and including the distributions step, which reads capability.
DISTRIBUTIONS = "distributions"
Explored = tuple[Path, dict[str, object], dict[str, StepResult]]


def write_fills(folder: Path, *, dated: bool = True, weeks_held_out: bool = False,
                seed: int = 19) -> None:
    """Write the Clean dataset DATASET in the Study folder `folder`: the Target `fill_time`,
    normal around 10, its mean SHIFT higher in the SHIFTED_DAYS; `pressure`, normal around 50
    and steady; `site`, a category; and, where `dated`, the date `order_date` over DAYS days
    (40 weeks), which the prepare run it copies split by. Of every 20 rows, 18 are Training,
    one Validation and one Confirmation; or, where `weeks_held_out`, of every eight weeks the
    fourth is Validation and the fifth Confirmation, and DAY_COUNT, a column prepare made,
    counts each row's days since the first date."""
    eh.new_study(folder)
    generator = np.random.default_rng(seed)
    day = np.arange(ROWS) % DAYS
    shifted = (day >= SHIFTED_DAYS[0]) & (day < SHIFTED_DAYS[1])
    fill_time = generator.normal(10, 1, size=ROWS) + SHIFT * shifted
    dates = pd.Timestamp("2024-01-01") + pd.to_timedelta(day, unit="D")
    cached = pd.DataFrame({
        "row_id": np.arange(ROWS).astype(str),
        CATEGORY: generator.choice(["north", "south"], size=ROWS)})
    types = {"row_id": {"type": "identifier"}, CATEGORY: {"type": "categorical"}}
    if dated:
        cached[DATE] = dates.strftime("%Y-%m-%d")
        types[DATE] = {"type": "date", "format": "%Y-%m-%d"}
    cache_folder = folder / "typed-columns-fills"
    cache.write_column_cache([cached], types, cache_folder)
    twentieth = np.arange(ROWS) % 20
    part = np.select([twentieth == 18, twentieth == 19], ["validation", "confirmation"],
                     "training")
    made = {TARGET: pd.Series(fill_time),
            MEASURE: pd.Series(generator.normal(50, 5, size=ROWS))}
    entries = []
    if weeks_held_out:
        week = day // 7 % 8
        part = np.select([week == 3, week == 4], ["validation", "confirmation"], "training")
        made[DAY_COUNT] = pd.Series(day)
        entries.append(dataclasses.asdict(LineageEntry(
            column=DAY_COUNT, step="column_changes", reason="A Proposal made it.",
            raw_columns=[DATE], decision_id=f"days_since_first_date:{DATE}")))
    prepare = run_file.starting_run_file("prepare")
    if dated:
        prepare["split"]["date_column"] = DATE
    prepare_path = folder / "prepare.json"
    run_file.write_run_file(prepare, prepare_path)
    clean_dataset.write_clean_dataset(
        folder / DATASET, cache_folder=cache_folder, cached_columns=list(cached),
        new_columns=made, part=pd.Series(part),
        lineage={"entries": entries, "cleaning_scripts": []}, profile={},
        run_file=prepare_path)


def fills_run_file(capability: list[str]) -> dict[str, object]:
    """An explore Run file of DATASET: the Target `fill_time` with its two Predictors, and
    the `capability:` names `capability`, at the confidence level LEVEL."""
    content = run_file.starting_run_file("explore")
    content["objective"]["targets"] = [
        {"target": TARGET, "predictors": [MEASURE, CATEGORY], "notes": ""}]
    content["objective"]["confidence"] = LEVEL
    content["inputs"]["clean_datasets"] = [DATASET]
    content["suite"]["add"] = capability
    content["suite"]["search"] = "off"
    content["suite"]["interaction_models"] = 1
    return content


def explore_steps_of(folder: Path, content: dict[str, object]) -> dict[str, StepResult]:
    """Each explore step's result up to and including the distributions step, each run in
    order on the Study in `folder` as the runner runs it: given the sections of `content` it
    reads and the results before it."""
    results: dict[str, StepResult] = {}
    with fewer_resamples():
        for step in workflows.WORKFLOWS["explore"].steps:
            name = step.function.__name__
            results[name] = step.function(StepInputs(
                run_file=workflows.run_file_sections(step.reads, content),
                earlier=dict(results), study_folder=folder))
            if name == DISTRIBUTIONS:
                return results
    raise AssertionError("explore has no distributions step")


def made(results: dict[str, StepResult], artifact_id: str) -> ArtifactData:
    """The Artifact `artifact_id` the distributions step made."""
    found = [artifact for artifact in results[DISTRIBUTIONS].artifacts
             if artifact.id == artifact_id]
    assert len(found) == 1, sorted(artifact.id for artifact in results[DISTRIBUTIONS].artifacts)
    return found[0]


def measures_of(table: ArtifactData) -> set[str]:
    return set(table.data["measure"].astype(str))


@pytest.fixture(scope="module")
def explored(tmp_path_factory: pytest.TempPathFactory) -> Explored:
    """The Study folder of `write_fills`' Clean dataset, the explore Run file asking for the
    capability of the Target and of the measured Predictor, and its steps' results to the
    distributions step."""
    folder = tmp_path_factory.mktemp("fills") / "study"
    write_fills(folder)
    content = fills_run_file([TARGET_CAPABILITY, MEASURE_CAPABILITY])
    return folder, content, explore_steps_of(folder, content)


# --- The capability of a Target, and of a measured Predictor ---------------------------------


def test_a_capability_name_for_the_target_gives_every_index_with_its_interval(
        explored: Explored) -> None:
    _, _, results = explored
    table = made(results, artifact_id_of("table:capability", TARGET))
    assert {"measure", "estimate", "low", "high"} <= set(table.data.columns)
    assert EVERY_INDEX | {SHARE_OUTSIDE, "Z.bench"} <= measures_of(table)
    # The observed share outside spec leads: it needs no shape assumption.
    assert table.data["measure"].iloc[0] == SHARE_OUTSIDE
    shown = table.data[table.data["measure"].isin(EVERY_INDEX)]
    assert np.isfinite(shown[["estimate", "low", "high"]].to_numpy(dtype=float)).all()
    assert (shown["low"] <= shown["estimate"]).all()
    assert (shown["estimate"] <= shown["high"]).all()


def test_capability_reads_the_rows_its_control_chart_reads(explored: Explored) -> None:
    _, _, results = explored
    chart = made(results, artifact_id_of("table:control-chart", TARGET))
    table = made(results, artifact_id_of("table:capability", TARGET))
    assert table.n == chart.n


def test_the_capability_wording_names_the_benchmark_never_capable(explored: Explored) -> None:
    _, _, results = explored
    caption = made(results, artifact_id_of("table:capability", TARGET)).caption
    assert "a reference many customers ask for" in caption
    assert "90% interval" in caption
    assert "capable" not in caption.lower().replace("capability", "")


def test_a_capability_name_for_a_measured_predictor_gives_its_own_section(
        explored: Explored) -> None:
    _, _, results = explored
    table = made(results, artifact_id_of("table:capability", TARGET, MEASURE))
    # One-sided: an upper limit alone gives Ppk and Cpk, not Pp or Cp.
    assert {"Ppk", "Cpk"} <= measures_of(table)
    assert not {"Pp", "Cp"} & measures_of(table)


def test_the_shift_warning_shows_where_the_i_mr_chart_flags_weeks(explored: Explored) -> None:
    _, _, results = explored
    caption = made(results, artifact_id_of("table:capability", TARGET)).caption
    assert SHIFT_WARNING in caption
    assert "the week of 2024-05-20" in caption


def test_a_capability_name_for_a_category_column_is_refused(explored: Explored) -> None:
    folder, _, _ = explored
    content = fills_run_file([f"capability:{CATEGORY}:1:2"])
    with pytest.raises(Refused, match=f"capability:{CATEGORY}:1:2"):
        explore_steps_of(folder, content)


# --- With no date -----------------------------------------------------------------------------


def test_with_no_date_capability_gives_pp_and_ppk_alone(
        tmp_path_factory: pytest.TempPathFactory) -> None:
    folder = tmp_path_factory.mktemp("undated") / "study"
    write_fills(folder, dated=False)
    results = explore_steps_of(folder, fills_run_file([TARGET_CAPABILITY]))
    table = made(results, artifact_id_of("table:capability", TARGET))
    assert {"Pp", "Ppk", SHARE_OUTSIDE} <= measures_of(table)
    assert not {"Cp", "Cpk"} & measures_of(table)
    assert "these values have no date" in table.caption


def test_a_fit_s_caption_counts_only_the_rows_with_a_value() -> None:
    values = np.random.default_rng(3).normal(10, 1, size=400)
    whole = suite_distributions.fits_of(values, "numeric", seed=1)
    values[:25] = np.nan
    fits = suite_distributions.fits_of(values, "numeric", seed=1)
    made = steps_explore_distributions._fits_artifact(TARGET, MEASURE, fits, 25,
                                                      is_linked=False)
    assert "n = 375 rows" in made.caption and "every row" not in made.caption
    made = steps_explore_distributions._fits_artifact(TARGET, MEASURE, whole, 0,
                                                      is_linked=False)
    assert "n = 400 rows (every row" in made.caption
