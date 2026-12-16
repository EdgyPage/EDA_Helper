"""The steps of the forecast Workflow, `eda_helper/steps_forecast.py`, as a run of the example
Study (`eh.example_study`) runs them once its prepare run has written its Clean dataset: they
read the dated Clean dataset, build each measure's weekly series, cut the weeks into the
forecast's own Split, compare the methods, score the kept one and forecast forward.

The run's Report is a stub here, which keeps the step results it is given, so these tests
read what the steps found; `test_report_forecast.py` reads the Report written from them.
What the steps find is held to `forecasting` run on the same Clean dataset's every row: the
forecast's own Split is cut from the weeks, never from the Clean dataset's parts.
"""

from __future__ import annotations

import contextlib
import dataclasses
import re
from collections.abc import Callable, Iterator
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
from eda_helper import forecasting, report, report_forecast, steps_forecast, workflows
from eda_helper.clean_dataset import open_clean_dataset
from eda_helper.records import ArtifactData, StepInputs, StepResult
from explore_walks import edit_run_file, go_to_the_end, prepared_example, printed_by

STUB_REPORT = "<!DOCTYPE html><title>forecast's stub Report</title>"
# The example's measures forecast, each with how a week totals it.
EXAMPLE_MEASURES = [{"measure": "order_value", "how": "sum"},
                    {"measure": "items", "how": "mean"}]
# What the forecast's steps do, in order, each said by a step's title: one step may do more
# than one.
STEP_WORK = [
    ("read the Clean dataset", re.compile(r"Clean dataset", re.IGNORECASE)),
    ("build the weekly series", re.compile(r"weekly series|series", re.IGNORECASE)),
    ("cut the weeks", re.compile(r"Training|Validation|held[- ]out|Split", re.IGNORECASE)),
    ("compare the methods", re.compile(r"compare|methods", re.IGNORECASE)),
    ("score the kept one", re.compile(r"Confirmation|score", re.IGNORECASE)),
    ("forecast forward", re.compile(r"forward|ahead", re.IGNORECASE)),
]


@dataclasses.dataclass
class Forecasted:
    """A forecast run of a Study, run through its steps to its Report: the Study's, the run's
    and the Clean dataset's folders, the Run file's forecast section, and the inputs the
    Report was given (every step's result, by step name)."""

    study_folder: Path
    run_folder: Path
    clean_folder: Path
    section: dict[str, object]
    inputs: StepInputs


ReportCallback = Callable[[StepInputs], report.ReportPage | report.ReportPlan]


@contextlib.contextmanager
def forecast_report_kept(kept: list[StepInputs],
                         report_of: ReportCallback | None = None
                         ) -> Iterator[None]:
    """The forecast Workflow with its Report `report_of` (a stub Report when None), each
    StepInputs it is given kept in `kept`, for as long as the block runs."""

    def kept_and_written(inputs: StepInputs) -> report.ReportPage | report.ReportPlan:
        kept.append(inputs)
        if report_of is None:
            return report.ReportPage(text=STUB_REPORT, charts=[])
        return report_of(inputs)

    with pytest.MonkeyPatch.context() as patch:
        overview = report_of is not None and workflows.FORECAST.publishes_overview
        patch.setitem(workflows.WORKFLOWS, "forecast",
                      dataclasses.replace(workflows.FORECAST, report=kept_and_written,
                                          publishes_overview=overview))
        yield


def forecast_run(folder: Path, slug: str, section: dict[str, object],
                 report_of: ReportCallback | None = None
                 ) -> Forecasted:
    """A forecast run `slug` of the prepared Study in `folder`, its Run file's forecast
    section `section` (the keys it leaves out at their defaults), run to the end."""
    started = []
    printed_by(lambda: started.append(eh.open_study(folder).new_run("forecast", slug)))
    run_folder = folder / f"run-forecast-{slug}-1"
    (clean_folder,) = folder.glob("clean-*")

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["clean_datasets"] = [clean_folder.name]
        content["forecast"].update(section)

    edit_run_file(run_folder, name_the_data)
    kept: list[StepInputs] = []
    with forecast_report_kept(kept, report_of):
        printed = go_to_the_end(started[0])
    assert "The run is done" in printed[-1], printed
    return Forecasted(study_folder=folder, run_folder=run_folder, clean_folder=clean_folder,
                      section={**default_section(), **section}, inputs=kept[-1])


def default_section() -> dict[str, object]:
    """The Run file's forecast section as a new run writes it."""
    return {"date": None, "measures": [], "group": None,
            "horizon": forecasting.HORIZON_WEEKS, "notes": ""}


def expected_forecasts(forecasted: Forecasted) -> list[forecasting.Forecast]:
    """Each series' forecast as `forecasting` makes it from every row of the run's Clean
    dataset: each measure's weekly series, one per level of the group where there is one."""
    section = forecasted.section
    columns = open_clean_dataset(forecasted.clean_folder)
    group = None if section["group"] is None else columns[section["group"]]
    found = []
    for measure in section["measures"]:
        series = forecasting.weekly_series(columns[section["date"]],
                                           columns[measure["measure"]], measure["how"], group)
        found += forecasting.forecasts_of(series, measure=measure["measure"],
                                          horizon=section["horizon"]).values()
    return found


def artifacts_of(results: dict[str, StepResult]) -> list[ArtifactData]:
    """Every Artifact the steps made."""
    return [artifact for result in results.values() for artifact in result.artifacts]


def tables_with(results: dict[str, StepResult], columns: tuple[str, ...]) -> list[pd.DataFrame]:
    """Each table the steps made that holds every one of `columns`."""
    return [artifact.data for artifact in artifacts_of(results)
            if isinstance(artifact.data, pd.DataFrame)
            and set(columns) <= set(artifact.data.columns)]


def forward_tables(results: dict[str, StepResult]) -> list[pd.DataFrame]:
    """Each forward forecast the steps made: a table of the weeks ahead with the forecast and
    its 80% and 95% intervals."""
    return tables_with(results, forecasting.INTERVAL_COLUMNS)


def held_to(found: pd.DataFrame, expected: pd.DataFrame, columns: tuple[str, ...]) -> bool:
    """Whether `found` holds `expected`'s `columns`, row for row."""
    return len(found) == len(expected) and np.allclose(
        found[list(columns)].to_numpy(dtype=float),
        expected[list(columns)].to_numpy(dtype=float), equal_nan=True)


@pytest.fixture(scope="module")
def example(tmp_path_factory: pytest.TempPathFactory) -> Forecasted:
    folder = prepared_example(tmp_path_factory, tmp_path_factory.mktemp("example") / "study")
    return forecast_run(folder, "weekly", {"date": "order_date",
                                           "measures": EXAMPLE_MEASURES})


# --- The Workflow's steps ---------------------------------------------------------------------


def test_forecast_is_built_from_its_own_steps_and_report() -> None:
    workflow = workflows.WORKFLOWS["forecast"]
    assert "forecast" in workflows.BUILT_WORKFLOWS
    assert workflow.steps
    assert {step.function.__module__ for step in workflow.steps} == {steps_forecast.__name__}
    assert workflow.report is report_forecast.forecast_report


def test_the_steps_read_build_cut_compare_score_and_forecast_in_order() -> None:
    titles = [step.title for step in workflows.WORKFLOWS["forecast"].steps]
    at = 0
    for work, said in STEP_WORK:
        doing = [number for number, title in enumerate(titles) if said.search(title)]
        later = [number for number in doing if number >= at]
        assert later, f"No step from step {at + 1} on says it does this: {work}. {titles}"
        at = later[0]


def test_the_first_step_reads_the_inputs_and_the_forecast_section() -> None:
    reads = {read.partition(".")[0] for read in workflows.WORKFLOWS["forecast"].steps[0].reads}
    assert {"inputs", "forecast"} <= reads


# --- A run of the example Study ---------------------------------------------------------------


def test_a_forecast_run_of_the_example_reads_end_to_end(example: Forecasted) -> None:
    names = [step.function.__name__ for step in workflows.WORKFLOWS["forecast"].steps]
    assert list(example.inputs.earlier) == [*names, report.RUN_RECORD]
    assert artifacts_of(example.inputs.earlier)


def test_each_measure_is_forecast_from_every_row_of_the_clean_dataset(
        example: Forecasted) -> None:
    found = forward_tables(example.inputs.earlier)
    expected = expected_forecasts(example)
    assert len(found) == len(expected) == len(EXAMPLE_MEASURES)
    for forecast in expected:
        assert any(held_to(table, forecast.forward, forecasting.INTERVAL_COLUMNS)
                   for table in found), forecast.measure


def test_the_forward_weeks_carry_the_models_own_intervals_beside_the_empirical_ones(
        example: Forecasted) -> None:
    for forecast in expected_forecasts(example):
        assert any(held_to(table, forecast.forward, forecasting.MODEL_COLUMNS)
                   for table in tables_with(example.inputs.earlier,
                                            forecasting.MODEL_COLUMNS)), forecast.measure


def test_every_method_is_compared_on_validation_by_mae_and_mase(example: Forecasted) -> None:
    compared = tables_with(example.inputs.earlier, ("mae", "mase"))
    for forecast in expected_forecasts(example):
        expected = np.sort(forecast.methods["mae"].to_numpy(dtype=float))
        assert any(len(table) == len(expected) and np.allclose(
            np.sort(table["mae"].to_numpy(dtype=float)), expected) for table in compared), (
            forecast.measure)


def test_a_horizon_of_eight_holds_out_and_forecasts_eight_weeks(
        tmp_path_factory: pytest.TempPathFactory) -> None:
    folder = prepared_example(tmp_path_factory, tmp_path_factory.mktemp("eight") / "study")
    forecasted = forecast_run(folder, "eight", {
        "date": "order_date", "measures": [{"measure": "order_value", "how": "count"}],
        "horizon": 8})
    (found,) = forward_tables(forecasted.inputs.earlier)
    (expected,) = expected_forecasts(forecasted)
    assert len(found) == 8
    assert held_to(found, expected.forward, forecasting.INTERVAL_COLUMNS)
