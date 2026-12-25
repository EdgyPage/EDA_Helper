"""The Run summary, `eda_helper/run_summary.py`: each piece of each step as the runner measured
it (its times in UTC, seconds, memory peak, rows by columns, and its stated cost with the
sizes filled in), the `table:run-summary` Artifact that holds every line, the counts of work
in words, and the software that ran. Nothing in it says which computer ran it.

The sizes are read from a synthetic Clean dataset the tests write
(`test_clean_dataset.write_example`); the stated costs are `rules.json`'s.
"""

from __future__ import annotations

import dataclasses
import datetime
import inspect
import json
import math
import platform
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import threadpoolctl

from eda_helper import (artifacts, checkpoints, intervals, run_file, run_plan, run_summary,
                        search, target_gate,
                        suite_models, wording)
from eda_helper.costs import COSTS
from eda_helper.paths import PACKET_FOLDER, RUN_FILE
from eda_helper.records import ArtifactData, RunSummaryRow

from test_clean_dataset import write_example
from test_run_plan import (TYPES, estimate_plan, orders_table, plant_finished_run, plant_runs,
                           write_clean_dataset)
from test_suite_models import SETS, planted_columns

STARTED = datetime.datetime(2026, 12, 5, 14, 3, 22, 654_000, tzinfo=datetime.UTC)


def row_at(step: str, sizes: dict[str, float], workflow: str = "explore") -> RunSummaryRow:
    """The line of one piece of `step`, run at `sizes`, which took 2.5 seconds."""
    return run_summary.run_summary_row_of(
        workflow=workflow, step=step, piece="revenue", sitting=1, start=STARTED,
        seconds=2.5, memory_peak_mib=12.25, sizes=sizes)


# --- The times ------------------------------------------------------------------------------


def test_a_time_is_written_in_utc_to_the_second() -> None:
    assert run_summary.utc_text(STARTED) == "2026-12-05T14:03:22Z"
    eastern = datetime.timezone(datetime.timedelta(hours=-5))
    assert run_summary.utc_text(STARTED.astimezone(eastern)) == "2026-12-05T14:03:22Z"


def test_a_line_holds_its_start_its_end_its_seconds_and_its_memory_peak() -> None:
    row = row_at("clean_dataset_and_objective", {"n": 1_000, "c": 10})
    assert (row.step, row.piece, row.sitting) == ("clean_dataset_and_objective", "revenue", 1)
    assert row.start == "2026-12-05T14:03:22Z"
    assert row.end == "2026-12-05T14:03:25Z"
    assert (row.seconds, row.memory_peak_mib) == (2.5, 12.25)


# --- Rows by columns, and the stated cost ---------------------------------------------------


def test_a_step_whose_sizes_are_all_known_has_its_big_o_filled_in_and_its_count_of_work(
        ) -> None:
    row = row_at("clean_dataset_and_objective", {"n": 1_000, "c": 10})
    assert (row.rows, row.columns) == (1_000, 10)
    assert row.big_o == "O(n·c), n = 1,000, c = 10"
    assert row.operations == 10_000


def test_a_step_whose_cost_reads_a_size_the_runner_can_t_read_says_so_and_counts_nothing(
        ) -> None:
    row = row_at("collinearity_and_pruning", {"n_selected": 800, "targets": 1, "p": 3})
    assert math.isnan(row.operations)
    # Each method the step calls once a Target is that many times its whole big O.
    assert row.big_o.startswith("targets × (O(2·n_selected·q²) + O(2·q³)) + targets × (")
    assert "n_selected = 800" in row.big_o
    assert row.big_o.endswith("not known: q")


def test_a_model_s_fits_are_never_taken_as_none_when_the_runner_can_t_read_them() -> None:
    # Each model's fits default to 0 in the stated costs, for a model a run doesn't fit, so
    # reading them as 0 would count the models step as almost no work.
    row = row_at("models", {"n": 1_000, "n_tr": 600, "n_v": 200, "targets": 1, "p": 3})
    assert math.isnan(row.operations)
    assert "ols_fits" in row.big_o.split("not known: ")[1]


@pytest.mark.parametrize("model", ["quantile_median", "quantile_p90"])
def test_the_models_summary_uses_the_sample_the_quantile_fit_read(model: str) -> None:
    rows = suite_models.model_rows_of(
        planted_columns("numeric"), "target", "numeric", SETS, unit_key="unit", seed=7,
        level=0.95, settings={"sample_rows": 100})
    fit = suite_models.model_row(model).fit(rows, "full")
    sizes = run_summary.model_sizes_of(rows, [fit])
    summary = row_at("models", {"n": 2_000, "n_tr": 1_200, "n_v": 400, "targets": 1,
                                "p": 3, **sizes})
    assert "m_q = 100" in summary.big_o


def test_a_piece_that_read_no_clean_dataset_has_no_rows_or_columns_known() -> None:
    row = row_at("raw_data_profile", {}, workflow="prepare")
    assert (row.rows, row.columns) == (0, 0)
    assert math.isnan(row.operations)
    assert row.big_o == "O(n·c), not known: n, c"


def test_a_step_with_no_stated_cost_says_so() -> None:
    row = row_at("a_step_of_no_workflow", {"n": 1_000, "c": 10})
    assert row.big_o == "no stated cost"
    assert math.isnan(row.operations)


def test_each_size_a_line_names_is_given_with_its_meaning_once() -> None:
    first = row_at("clean_dataset_and_objective", {"n": 1_000, "c": 10})
    second = row_at("raw_data_profile", {}, workflow="prepare")
    named = run_summary.sizes_named([first.big_o, second.big_o, "no stated cost"])
    assert [name for name, _ in named] == ["n", "c"]
    assert dict(named)["n"].startswith("rows of the dataset read")


def test_a_count_of_work_is_written_in_millions_or_billions() -> None:
    assert run_summary.operations_text(2.4e9) == "2.4 billion"
    assert run_summary.operations_text(3_500_000) == "3.5 million"
    assert run_summary.operations_text(1_200) == "0.0012 million"
    assert run_summary.operations_text(float("nan")) == "not counted"


# --- The sizes the runner reads ---------------------------------------------------------------


def run_file_reading(dataset: str, targets: list[dict[str, object]]) -> dict[str, object]:
    """A Run file's sections, as a piece reads them, naming the Clean dataset `dataset` and
    `targets`."""
    return {"inputs": {"clean_datasets": [dataset], "raw_data_sources": [],
                       "batch_folders": [], "derived_sets": [], "causal_graphs": ["g-1"]},
            "objective": {"question": "", "targets": targets, "hypotheses": [], "notes": ""},
            "columns": {"grouping_columns": ["site"], "period_columns": [], "kinds": [],
                        "notes": ""}}


def test_the_sizes_are_read_from_the_clean_dataset_s_split_and_the_run_file(
        tmp_path: Path) -> None:
    write_example(tmp_path)
    targets = [{"target": "late", "predictors": ["price", "units", "site"], "notes": ""}]
    run_file = run_file_reading("clean-orders-1", targets)
    datasets = run_summary.dataset_sizes_of(run_file, tmp_path)
    sizes = run_summary.sizes_of(run_file, datasets)
    # Four rows, two of them Training, one Validation and one Confirmation; seven columns
    # beside the Split's; price and units are the measures among the three Predictors, which
    # make 3 pairs for the interaction screen.
    assert sizes == {"n": 4, "n_tr": 2, "n_v": 1, "n_c": 1, "n_tv": 3, "c": 7, "targets": 1,
                     "p": 3, "p_m": 2, "g": 1, "graphs": 1, "interaction_pairs": 3}


def test_a_pending_plan_reads_only_the_clean_dataset_s_dimensions(tmp_path: Path) -> None:
    """Rows and columns beside the Split's, summed over the datasets, read from their column
    index alone: no Split part, no column type. `dataset_sizes_of` reads the rest."""
    write_example(tmp_path)
    targets = [{"target": "late", "predictors": ["price"], "notes": ""}]
    run_file = run_file_reading("clean-orders-1", targets)
    assert run_summary.dataset_dimensions_of(run_file, tmp_path) == {"n": 4, "c": 7}
    assert run_summary.dataset_dimensions_of(run_file_reading("clean-none-1", targets),
                                             tmp_path) == {}
    assert "dimensions_only" not in inspect.signature(run_summary.dataset_sizes_of).parameters


def test_run_summary_names_its_intervals_as_written_with_no_alias() -> None:
    """Standards' "Type hints" bans type aliases: an interval is `tuple[float, float]`."""
    assert not hasattr(run_summary, "Interval")


def test_each_piece_reads_its_own_targets_beside_the_datasets_read_once(tmp_path: Path
                                                                       ) -> None:
    write_example(tmp_path)
    targets = [{"target": "late", "predictors": ["price"], "notes": ""},
               {"target": "units", "predictors": ["price", "site"], "notes": ""}]
    datasets = run_summary.dataset_sizes_of(run_file_reading("clean-orders-1", targets),
                                            tmp_path)
    piece = run_summary.sizes_of(run_file_reading("clean-orders-1", targets[1:]), datasets)
    assert (piece["n"], piece["targets"], piece["p"], piece["p_m"]) == (4, 1, 2, 1)


def test_a_clean_dataset_not_written_yet_gives_no_rows(tmp_path: Path) -> None:
    run_file = run_file_reading("clean-orders-1", [])
    sizes = run_summary.sizes_of(run_file, run_summary.dataset_sizes_of(run_file, tmp_path))
    assert "n" not in sizes and "c" not in sizes and "p_m" not in sizes
    assert sizes["targets"] == 0


# --- The sizes a step met ---------------------------------------------------------------------


def recorded_lines(run_folder: Path) -> list[dict[str, object]]:
    """Each Run summary line of the run in `run_folder`, as the runner recorded it."""
    record = json.loads((run_folder / "run-record.json").read_text(encoding="utf-8"))
    return record["step_times"]


def stated_work_not_counted(run_folder: Path) -> list[str]:
    """Each piece's line of the run in `run_folder` whose stated cost reads a size "not known"
    or whose operations aren't counted, as "step / piece: big O". A line inside a piece counts
    none of its own: its piece's line counts them."""
    return [f"{line['step']} / {line['piece']}: {line['big_o']}"
            for line in recorded_lines(run_folder) if not checkpoints.is_inner(line["piece"])
            and ("not known" in line["big_o"] or math.isnan(line["operations"]))]


def test_the_sizes_a_step_met_are_read_beside_the_runner_s_own(tmp_path: Path) -> None:
    write_example(tmp_path)
    targets = [{"target": "late", "predictors": ["price", "units", "site"], "notes": ""}]
    run_file = run_file_reading("clean-orders-1", targets)
    datasets = run_summary.dataset_sizes_of(run_file, tmp_path)
    sizes = run_summary.sizes_of(run_file, datasets, step_sizes={"q": 5, "lda_fits": 3})
    assert (sizes["q"], sizes["lda_fits"]) == (5, 3)
    assert (sizes["n"], sizes["p"], sizes["g"]) == (4, 3, 1)


def test_a_step_s_own_count_is_read_over_the_runner_s(tmp_path: Path) -> None:
    # describe's Predictors are the columns it describes, which no Target names: the step's
    # count stands, never the 0 the runner reads from an Objective with no Targets.
    write_example(tmp_path)
    run_file = run_file_reading("clean-orders-1", [])
    datasets = run_summary.dataset_sizes_of(run_file, tmp_path)
    sizes = run_summary.sizes_of(run_file, datasets, step_sizes={"p": 7, "p_m": 4})
    assert (sizes["p"], sizes["p_m"]) == (7, 4)


def test_a_step_that_gives_the_size_the_runner_can_t_read_has_its_work_counted(
        tmp_path: Path) -> None:
    write_example(tmp_path)
    targets = [{"target": "late", "predictors": ["price", "units", "site"], "notes": ""}]
    run_file = run_file_reading("clean-orders-1", targets)
    datasets = run_summary.dataset_sizes_of(run_file, tmp_path)
    row = row_at("collinearity_and_pruning",
                 run_summary.sizes_of(run_file, datasets, step_sizes={"q": 5}))
    assert "not known" not in row.big_o
    assert "q = 5" in row.big_o
    assert row.operations > 0


def test_a_models_step_that_names_each_model_s_fits_has_its_work_counted(
        tmp_path: Path) -> None:
    # The step names every model's fits, 0 for each model it didn't fit, so no count of fits
    # is left to a default.
    write_example(tmp_path)
    targets = [{"target": "late", "predictors": ["price", "units", "site"], "notes": ""}]
    run_file = run_file_reading("clean-orders-1", targets)
    datasets = run_summary.dataset_sizes_of(run_file, tmp_path)
    fits = dict.fromkeys(COSTS["sizes"]["models_fit"]["sum_of"], 0)
    met = fits | {"baseline_fits": 1, "logit_fits": 2, "q": 5, "K": 2}
    row = row_at("models", run_summary.sizes_of(run_file, datasets, step_sizes=met))
    assert "not known" not in row.big_o
    assert row.operations > 0


# --- The table, the Artifact and the software -------------------------------------------------


def test_the_run_summary_artifact_holds_every_line_with_its_step_s_title() -> None:
    first = row_at("clean_dataset_and_objective", {"n": 1_000, "c": 10})
    second = row_at("collinearity_and_pruning", {"n_selected": 800})
    artifact = run_summary.run_summary_artifact(
        [first, second], {"clean_dataset_and_objective": "Read the Clean dataset",
                          "collinearity_and_pruning": "Check collinearity"})
    assert artifact.id == "table:run-summary"
    assert artifact.n == 2
    assert list(artifact.data.columns) == [
        "step", "title", "piece", "sitting", "start", "end", "seconds", "memory_peak_mib",
        "rows", "columns", "big_o", "operations"]
    assert artifact.data["title"].tolist() == ["Read the Clean dataset", "Check collinearity"]
    lines = pd.DataFrame([dataclasses.asdict(first), dataclasses.asdict(second)])
    pd.testing.assert_frame_equal(artifact.data.drop(columns="title"), lines)


def matrix_libraries_loaded(folder: str) -> list[dict[str, object]]:
    """What `threadpoolctl.threadpool_info` gives where numpy and scipy each load a matrix
    library of their own from `folder`."""
    return [{"user_api": "blas", "internal_api": "openblas", "prefix": "libscipy_openblas",
             "filepath": f"{folder}/{library}.libs/libopenblas.so", "version": version,
             "num_threads": 3, "threading_layer": "pthreads", "architecture": "SkylakeX"}
            for library, version in (("numpy", "0.3.27"), ("scipy", "0.3.28"))]


def without_threadpoolctl(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make `import threadpoolctl` fail as it does where the library isn't installed. It is
    looked up when the versions are read: scikit-learn has imported it long before."""
    monkeypatch.setitem(sys.modules, "threadpoolctl", None)


def test_the_software_is_python_s_each_library_s_and_what_they_compute_with() -> None:
    versions = dict(run_summary.software_versions())
    assert list(versions) == ["The Toolbox", "Python", "numpy", "pandas", "scipy",
                              "statsmodels", "scikit-learn", "Matrix library",
                              "Processor code", "Threads", "System"]
    assert versions["Python"] == platform.python_version()
    assert platform.system() in versions["System"]


def test_the_matrix_libraries_their_processor_code_and_threads_are_named(
        monkeypatch: pytest.MonkeyPatch) -> None:
    # numpy and scipy each bring their own, and the two can differ.
    monkeypatch.setattr(threadpoolctl, "threadpool_info",
                        lambda: matrix_libraries_loaded("/opt/site-packages"))
    versions = dict(run_summary.software_versions())
    for part in ("openblas", "0.3.27", "0.3.28"):
        assert part in versions["Matrix library"]
    assert versions["Processor code"] == "SkylakeX"
    assert versions["Threads"] == "3"


def test_without_threadpoolctl_the_matrix_library_is_not_known_and_the_rest_is(
        monkeypatch: pytest.MonkeyPatch) -> None:
    known = dict(run_summary.software_versions())
    without_threadpoolctl(monkeypatch)
    versions = dict(run_summary.software_versions())
    assert versions["Matrix library"] == versions["Processor code"] == "not known"
    for name in ("Python", *run_summary.LIBRARIES, "System"):
        assert versions[name] == known[name]


def test_the_requirements_say_what_they_pin_and_what_another_version_changes() -> None:
    text = run_summary.requirements_text(dict(run_summary.software_versions()))
    header = " ".join(line.removeprefix("#").strip() for line in text.splitlines()
                      if line.startswith("#"))
    for said in ("five libraries", "last sitting that ran a step",
                 "can change the last digits of a result"):
        assert said in header


def test_the_software_names_no_user_path_or_computer(monkeypatch: pytest.MonkeyPatch) -> None:
    # threadpoolctl gives each library's file, whose folder can hold the user's name.
    user = "ada.lovelace"
    folder = f"/home/{user}/envs/orders"
    monkeypatch.setattr(threadpoolctl, "threadpool_info",
                        lambda: matrix_libraries_loaded(folder))
    monkeypatch.setattr(platform, "node", lambda: "press-room-7")
    text = json.dumps(run_summary.software_versions())
    assert "SkylakeX" in text
    for name in (folder, user, "libopenblas.so", "press-room-7"):
        assert name not in text


@pytest.mark.parametrize("field", ["start", "end"])
def test_a_line_s_times_name_no_time_zone_but_utc(field: str) -> None:
    row = row_at("clean_dataset_and_objective", {"n": 1, "c": 1})
    assert getattr(row, field).endswith("Z")
    assert "+" not in getattr(row, field)


# --- The estimate beside the measured time --------------------------------------------------


def lines_taking(seconds: list[float]) -> list[RunSummaryRow]:
    """One line for each of `seconds`, each a piece of the models step that took that long,
    each starting as the one before it ends."""
    lines = []
    start = STARTED
    for number, each in enumerate(seconds):
        lines.append(run_summary.run_summary_row_of(
            workflow="explore", step="models", piece=f"target_{number}", sitting=1,
            start=start, seconds=each, memory_peak_mib=12.25, sizes={}))
        start += datetime.timedelta(seconds=each)
    return lines


def plan_estimate(seconds: float, low: float, high: float) -> pd.DataFrame:
    """A Run plan's estimate table of two steps, whose seconds add up to `seconds`, `low`
    and `high`: the first step a quarter of the work, the second the rest."""
    return pd.DataFrame({
        "step": ["distributions", "models"], "operations": [1e9, 3e9], "share": [0.25, 0.75],
        "seconds": [seconds / 4, seconds * 3 / 4], "low_seconds": [low / 4, low * 3 / 4],
        "high_seconds": [high / 4, high * 3 / 4]})


def test_the_run_summary_shows_the_plan_s_estimate_beside_the_measured_time() -> None:
    # The pieces took 21 minutes; the plan said about 25 (15 to 40).
    artifact = run_summary.run_summary_artifact(
        lines_taking([600, 660]), {}, estimate=plan_estimate(1500, 900, 2400))
    assert "about 25 minutes (15 to 40)" in artifact.caption
    assert "21 minutes" in artifact.caption


def test_an_estimate_of_hours_reads_in_hours() -> None:
    # A first explore run is hours long: the plan says "about 3 hours (2 to 5)" (08).
    estimate = plan_estimate(3 * 3600, 2 * 3600, 5 * 3600)
    assert run_summary.estimate_text(estimate) == "about 3 hours (2 to 5)"


def test_a_plan_that_couldn_t_estimate_yet_is_shown_so_beside_the_measured_time() -> None:
    artifact = run_summary.run_summary_artifact(
        lines_taking([600, 660]), {}, estimate=plan_estimate(1500, 600, 2400))
    assert "can't estimate yet" in artifact.caption
    assert "about" not in artifact.caption
    assert "21 minutes" in artifact.caption


def test_a_plan_with_no_earlier_run_gives_no_minutes_to_set_beside_the_time() -> None:
    artifact = run_summary.run_summary_artifact(
        lines_taking([600, 660]), {},
        estimate=plan_estimate(math.nan, math.nan, math.nan))
    assert "about" not in artifact.caption
    assert "21 minutes" in artifact.caption


def test_zero_counted_work_with_projected_work_and_an_earlier_rate(tmp_path: Path) -> None:
    step = "unusual_rows_and_drift"
    plant_finished_run(tmp_path, 1, 0.01, {step: 100})
    estimate = run_plan._estimate_artifact(
        {"n_tr": 600_000, "p": 39}, tmp_path, "explore", {})[0].data
    unusual = estimate.set_index("step").loc[step]
    assert unusual["operations"] == 0
    assert "480 million operations per fit" in unusual["projected_work"]
    assert estimate[["share", *run_summary.ESTIMATE_SECONDS]].isna().all().all()
    assert "zero operations in total" in run_plan._estimate_sentence(estimate)
    assert run_summary.estimate_text(estimate) is None

    observed = row_at(step, {})
    artifact = run_summary.run_summary_artifact([observed], {}, estimate=estimate)
    assert "The steps took 2.5 seconds in all." in artifact.caption
    assert "no positive total of counted operations" in artifact.caption
    assert "estimated about" not in artifact.caption


def test_projected_work_keeps_the_partial_estimate_apart_from_elapsed_time() -> None:
    estimate = plan_estimate(1500, 900, 2400)
    estimate["projected_work"] = ["", "Extra fits"]
    artifact = run_summary.run_summary_artifact(lines_taking([600, 660]), {}, estimate=estimate)
    assert "The steps took 21 minutes in all." in artifact.caption
    assert "estimated about 25 minutes (15 to 40) for counted work only" in artifact.caption
    assert "The measured time includes all work that ran." in artifact.caption


def test_the_third_run_s_summary_shows_its_plan_s_estimate(tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    plant_runs(tmp_path, [900, 2100])
    plan = estimate_plan(tmp_path)
    estimate = next(artifact for artifact in plan.artifacts
                    if artifact.id == run_plan.ESTIMATE_ARTIFACT_ID)
    artifact = run_summary.run_summary_artifact(lines_taking([600, 660]), {},
                                                estimate=estimate.data)
    assert "about 25 minutes (15 to 35)" in artifact.caption
    assert "21 minutes" in artifact.caption
    assert wording.banned_phrases_in(artifact.caption, is_effects=False,
                                     inside_conditional=False) == []



def test_stated_resamples_follow_the_runs_confidence(monkeypatch: pytest.MonkeyPatch) -> None:
    datasets = run_summary.DatasetSizes(sizes={}, column_types={})
    run_file = {"objective": {"targets": [], "confidence": 0.99}}
    assert run_summary.sizes_of(run_file, datasets)["B"] == 5_000

    monkeypatch.setattr(intervals, "RESAMPLES", 20)
    run_file["objective"]["confidence"] = 0.95
    assert run_summary.sizes_of(run_file, datasets)["B"] == 20
    assert run_summary.sizes_of(run_file, datasets, step_sizes={"B": 40})["B"] == 40


# --- The search's pieces, and what it cost beside what it bought (D01 Q29, D25 Q5) ----------


def test_this_run_s_seconds_per_operation_come_from_its_counted_lines() -> None:
    lines = [row_at("clean_dataset_and_objective", {"n": 1_000, "c": 10}),
             row_at("collinearity_and_pruning", {})]
    counted = lines[0]
    assert math.isfinite(counted.operations) and not math.isfinite(lines[1].operations)
    assert run_summary.seconds_per_operation_of(lines) == pytest.approx(
        counted.seconds / counted.operations)


def test_a_run_with_no_counted_line_has_no_seconds_per_operation() -> None:
    assert run_summary.seconds_per_operation_of([]) is None
    uncounted = [row_at("collinearity_and_pruning", {})]
    assert run_summary.seconds_per_operation_of(uncounted) is None


def test_the_plan_s_sizes_count_the_interaction_screen_s_pairs(tmp_path: Path) -> None:
    write_example(tmp_path)
    targets = [{"target": "late", "predictors": ["price", "units", "site"], "notes": ""},
               {"target": "units", "predictors": ["price", "site"], "notes": ""}]
    run_file = run_file_reading("clean-orders-1", targets)
    sizes = run_summary.sizes_of(run_file, run_summary.dataset_sizes_of(run_file, tmp_path))
    # The most Predictors of one Target is 3, so 3 pairs.
    assert sizes["interaction_pairs"] == 3


# --- Every sitting, the lines inside a long step, and Progress lines (0.5 ticket 03) --------


def inner_line(piece: str, *, sitting: int = 1, end: str = "2026-12-05T02:14:07Z",
               seconds: float = 41.0) -> RunSummaryRow:
    """A line inside explore's models step: its piece names the Target, what ended and its
    count, "order_value · knn fit 9/14" (D03); it counts no operations of its own."""
    start = (datetime.datetime.fromisoformat(end) - datetime.timedelta(seconds=seconds))
    return RunSummaryRow(step="models", piece=piece, sitting=sitting,
                         start=run_summary.utc_text(start), end=end, seconds=seconds,
                         memory_peak_mib=80.0, rows=1_000, columns=5,
                         big_o=run_summary.INNER_LINE_WORK, operations=math.nan)


def test_a_progress_line_is_its_line_s_time_step_target_count_and_seconds() -> None:
    # D03: "[02:14:07] models · order_value · knn fit 9/14 (41 s)", the time its line ended.
    line = inner_line("order_value · knn fit 9/14")
    printed = run_summary.progress_line(line)
    found = re.fullmatch(r"\[(\d\d:\d\d:\d\d)\] models · order_value · knn fit 9/14 \(41 s\)",
                         printed)
    assert found is not None, printed
    end = datetime.datetime.fromisoformat(line.end)
    assert found.group(1) in {end.strftime("%H:%M:%S"),
                              end.astimezone().strftime("%H:%M:%S")}


def test_the_run_plan_s_rates_read_each_piece_s_latest_line_never_an_earlier_or_inner_one(
        tmp_path: Path) -> None:
    # Every sitting's lines and the lines inside a step are kept (D02), but the time a run
    # took is its latest pass of each piece: an earlier sitting's pass and the lines inside
    # a piece, which its own line already times, are never counted again.
    folder = tmp_path / "run-explore-orders-1"
    latest = dataclasses.replace(
        row_at("models", {}), piece="all", sitting=2, start="2026-12-05T15:00:00Z",
        end="2026-12-05T15:00:10Z", seconds=10.0, big_o="O(n)", operations=1e6)
    earlier = dataclasses.replace(latest, sitting=1, start="2026-12-05T14:00:00Z",
                                  end="2026-12-05T14:00:30Z", seconds=30.0)
    inside = [inner_line("revenue · ols fit 1/2", sitting=2, end="2026-12-05T15:00:04Z",
                         seconds=4.0),
              inner_line("revenue · logit fit 2/2", sitting=2, end="2026-12-05T15:00:09Z",
                         seconds=5.0)]
    artifacts.write_artifact(
        run_summary.run_summary_artifact([earlier, *inside, latest], {}),
        folder / PACKET_FOLDER)
    run_file.write_run_file(run_file.starting_run_file("explore"), folder / RUN_FILE)
    (folder / "report.html").write_text("<html></html>", encoding="utf-8")
    (run,) = run_summary.earlier_rates(tmp_path, "explore", 3)
    assert run.seconds == pytest.approx(10.0)
    assert run.rates == {"models": pytest.approx(10.0 / 1e6)}


# --- The beginner readers' stops (0.5 build ticket 66) ---------------------------------------


def test_the_caption_sends_a_reader_to_model_selection_for_the_list_rule() -> None:
    # 60's reader, stop 10: the rule is Model selection's to give.
    compared = ArtifactData(id=f"{run_summary.SEARCH_PROFILE}-revenue", kind="test result",
                            title="", caption="", n=10, data={"comparisons": ["Kept full."]})
    caption = run_summary.run_summary_artifact(lines_taking([60]), {},
                                               model_artifacts=[compared]).caption
    assert search.PREDICTOR_LIST_RULE not in caption
    assert "Model selection" in caption


def test_the_caption_names_the_targets_of_weak_evidence_and_points_to_it() -> None:
    # 51's reader, stop 10: a whole paragraph of evidence for each Target hid in the caption.
    rng = np.random.default_rng(3)
    design = rng.normal(size=(360, 3))
    weak = []
    for target in ("revenue", "scrap"):
        values = rng.normal(size=360)
        gate = dataclasses.replace(target_gate.target_gate_of(
            target, "numeric", training_design=design[:240], training_values=values[:240],
            validation_design=design[240:], validation_values=values[240:], seed=41),
            p=0.8, at_least_as_good=79)
        assert gate.failed
        weak.append(ArtifactData(id=f"{target_gate.TARGET_GATE}-{target}",
                                 kind="test result", title="", caption="", n=120,
                                 data=dataclasses.asdict(gate)))
    caption = run_summary.run_summary_artifact(lines_taking([60]), {},
                                               model_artifacts=weak).caption
    assert "revenue" in caption and "scrap" in caption
    assert "weak" in caption and "stopped" not in caption
    assert "Model selection" in caption
    assert "0.8" not in caption and "shuffle" not in caption
