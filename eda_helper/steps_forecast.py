"""forecast's steps, in the order its Workflow (`workflows`) lists them: each a plain function
from `StepInputs` to `StepResult` that writes nothing; the runner writes what it returns.

A forecast reads one dated Clean dataset, every row of it: the forecast cuts its own Split
from the weeks (`split.week_split`) and ignores the Clean dataset's parts. What it forecasts is
the Run file's forecast section: the date column, each measure with how a week totals it
(sum, mean or count), an optional Grouping column to forecast each level of, and the weeks
ahead.

1. `dated_clean_dataset` opens the Clean dataset, checks the section's columns are in it, and
   says what it read: its rows, those with a date, the first and last date, and each measure.
2. `weekly_series` builds each measure's weekly series (`forecasting.weekly_series`), one per
   level of the Grouping column (where it has more than 8 levels, the 7 with the most rows
   each get their own series and the rest share one "Other" series), and cuts each
   series' weeks into Training, Validation and Confirmation: the last `horizon` weeks are
   the Confirmation part, the `horizon` before them the Validation part.
3. `forecasts` forecasts each series (`forecasting.forecasts_of`): the methods compared on
   the Validation weeks by MAE and MASE, the kept one scored once on the Confirmation weeks,
   then carried `horizon` weeks forward with its 80% and 95% intervals and the model's own.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from . import forecasting
from .artifacts import artifact_id_of, artifact_of, json_number_of
from .clean_dataset import open_clean_dataset
from .records import ArtifactData, StepInputs, StepResult
from .refusals import refuse
from .split import CONFIRMATION, TRAINING, VALIDATION, week_split
from .wording import joined_as_list

READ_ID = "table:forecast-read"
# The prefixes of each measure's weekly series, and of each series' forecast, its methods
# compared and its scores, each followed by the measure's name and then the series'.
WEEKS_PREFIX = "table:weekly-series"
FORWARD_PREFIX = "table:forecast-ahead"
METHODS_PREFIX = "table:forecast-methods"
SCORES_PREFIX = "test:forecast-scores"
# Each part of the forecast's own Split, as its tables name it.
PART_NAMES = {TRAINING: "Training", VALIDATION: "Validation", CONFIRMATION: "Confirmation"}


# --- The steps --------------------------------------------------------------------------------


def dated_clean_dataset(inputs: StepInputs) -> StepResult:
    """Open the Clean dataset the Run file names, check that its forecast section's date,
    measures and Grouping column are columns of it, and say what it read. Refused without
    one Clean dataset, a date column or a measure."""
    section = inputs.run_file["forecast"]
    if section["date"] is None:
        refuse("This forecast run names no date column. Name one in the Run file's "
               'forecast.date, such as "order_date", and call run.go() again.')
    if not section["measures"]:
        refuse("This forecast run names no measure to forecast. Name one in the Run file's "
               'forecast.measures, such as [{"measure": "revenue", "how": "sum"}], and call '
               "run.go() again.")
    name, columns = _clean_dataset_of(inputs)
    missing = [column for column in forecast_columns(section) if column not in columns]
    if missing:
        refuse(f"The Clean dataset {name} has no {'columns' if len(missing) > 1 else 'column'} "
               f"named {joined_as_list(missing)}. "
               "Name its columns in the Run file's forecast section and call run.go() "
               "again.")
    dates = pd.to_datetime(columns[section["date"]], errors="coerce")
    dated = dates.dropna()
    first_date = last_date = ""
    if len(dated):
        first_date, last_date = f"{dated.min():%Y-%m-%d}", f"{dated.max():%Y-%m-%d}"
    # A table cell holds no None: a run without a Grouping column leaves it empty.
    grouping_column = ""
    if section["group"] is not None:
        grouping_column = section["group"]
    rows = [{"clean_dataset": name, "date_column": section["date"],
             "measure": measure["measure"], "how": measure["how"],
             "grouping_column": grouping_column, "rows": len(dates),
             "rows_with_a_date": len(dated), "first_date": first_date,
             "last_date": last_date}
            for measure in section["measures"]]
    read = ArtifactData(
        id=READ_ID, kind="table", title="The dated data read",
        caption="The Clean dataset the forecast reads, every row of it, by each measure it "
                "forecasts: how a week totals the measure, the Grouping column whose levels "
                "each get their own series, the rows, those with a date, and the first and "
                "last date.",
        n=len(dates), data=pd.DataFrame(rows))
    return StepResult(artifacts=[read], sizes={"n": len(dates), "c": len(columns)})


def weekly_series(inputs: StepInputs) -> StepResult:
    """Build each measure's weekly series, one per level of the Grouping column where the Run
    file names one, and cut its weeks into the forecast's own Split: Training, then
    `horizon` Validation weeks, then `horizon` Confirmation weeks. Refused where a series
    has no more than twice `horizon` weeks; `forecasts` then refuses a series without a
    year of Training weeks before its two held-out parts."""
    section = inputs.run_file["forecast"]
    _, columns = _clean_dataset_of(inputs)
    group = None if section["group"] is None else columns[section["group"]]
    artifacts = []
    weeks = 0
    for measure in section["measures"]:
        series = forecasting.weekly_series(columns[section["date"]],
                                           columns[measure["measure"]], measure["how"], group)
        # Every series of a measure spans the same weeks, so the first one's say how many.
        series_weeks = len(next(iter(series.values())))
        table = _weeks_table(series, week_split(series_weeks, section["horizon"]))
        weeks = max(weeks, series_weeks)
        artifacts.append(ArtifactData(
            id=artifact_id_of(WEEKS_PREFIX, measure["measure"]), kind="table",
            title=f"The weekly series of {measure['measure']}",
            caption=f"Each week's {measure['measure']} ({_how_text(measure['how'])} of the "
                    "week's rows), by each week's Monday, for each series, with the part of "
                    "the forecast's own Split each week falls in: the last "
                    f"{section['horizon']} weeks Confirmation, the {section['horizon']} before "
                    "them Validation, the rest Training.",
            n=len(columns[section["date"]]), data=table))
    series_count = sum(table.data["series"].nunique() for table in artifacts)
    return StepResult(artifacts=artifacts,
                      sizes={"n": len(columns[section["date"]]),
                             "forecast_measures": len(section["measures"]),
                             "forecasts": series_count, "W": weeks})


def forecasts(inputs: StepInputs) -> StepResult:
    """Forecast each weekly series: compare every method on the Validation weeks by MAE and
    MASE, score the kept one once on the Confirmation weeks, and carry it `horizon` weeks
    forward with its 80% and 95% intervals and the model's own beside them."""
    section = inputs.run_file["forecast"]
    built = inputs.earlier["weekly_series"]
    artifacts = []
    weeks = 0
    series_count = 0
    for measure in section["measures"]:
        name = measure["measure"]
        series = _series_of(artifact_of(built, artifact_id_of(WEEKS_PREFIX, name)).data)
        weeks = max([weeks, *(len(one) for one in series.values())])
        by_level = forecasting.forecasts_of(series, measure=name, horizon=section["horizon"])
        series_count += len(by_level)
        for level, forecast in by_level.items():
            artifacts += _forecast_artifacts(name, level, forecast, len(series[level]))
    return StepResult(artifacts=artifacts,
                      sizes={"forecasts": series_count, "W": weeks,
                             "horizon": section["horizon"]})


# --- What the steps read and make -------------------------------------------------------------


def forecast_columns(section: dict[str, object]) -> list[str]:
    """The columns a Run file's forecast section names, each once: the date, each measure
    and the Grouping column where it names one."""
    named = [section["date"], *(measure["measure"] for measure in section["measures"])]
    if section["group"] is not None:
        named.append(section["group"])
    return [str(column) for column in dict.fromkeys(named)]


def _clean_dataset_of(inputs: StepInputs) -> tuple[str, dict[str, pd.Series]]:
    """The one Clean dataset the run reads: its name and its columns."""
    name = _clean_dataset_name(inputs.run_file)
    return name, open_clean_dataset(inputs.study_folder / name)


def _clean_dataset_name(run_file: dict[str, object]) -> str:
    """The one Clean dataset the run reads. Refused without exactly one."""
    named = run_file["inputs"]["clean_datasets"]
    if len(named) != 1:
        refuse(f"A forecast reads one Clean dataset; this run names {len(named)}. Name one in "
               'the Run file\'s inputs.clean_datasets, such as ["clean-orders-3"], and call '
               "run.go() again.")
    return str(named[0])


def _how_text(how: str) -> str:
    """How a week totals a measure, in words."""
    return {"sum": "the sum", "mean": "the mean", "count": "the count"}[how]


def _weeks_table(series: dict[str, pd.Series], parts: np.ndarray) -> pd.DataFrame:
    """Every series' weeks in one long table: its name, each week's Monday, its value and
    its part of the forecast's own Split."""
    names = [PART_NAMES[int(part)] for part in parts]
    return pd.concat([pd.DataFrame({"series": name, "week": weekly.index,
                                    "value": weekly.to_numpy(dtype=float), "part": names})
                      for name, weekly in series.items()], ignore_index=True)


def _series_of(table: pd.DataFrame) -> dict[str, pd.Series]:
    """Each series of a measure's weekly table, by its name in the order built, indexed by
    each week's Monday."""
    return {str(name): pd.Series(rows["value"].to_numpy(dtype=float),
                                 index=pd.DatetimeIndex(rows["week"]), name=str(name))
            for name, rows in table.groupby("series", sort=False)}


def _forecast_artifacts(measure: str, level: str, forecast: forecasting.Forecast,
                        weeks: int) -> list[ArtifactData]:
    """One series' forecast as its three Artifacts: the forward weeks, the methods compared
    and the kept one's scores with the Report's sentences: why it was kept, its score on the
    Confirmation weeks and its first week ahead."""
    choice_line, confirmation_line, ahead_line = forecast.lines
    forward = forecast.forward.rename_axis("week").reset_index()
    methods = forecast.methods.rename_axis("method").reset_index()
    methods["kept"] = np.where(methods["method"] == forecast.kept, "kept", "")
    scores = {"measure": measure, "series": level, "kept": forecast.kept, "weeks": weeks,
              "held_out_weeks": forecast.held_out_weeks,
              "confirmation_mae": json_number_of(forecast.confirmation_mae),
              "confirmation_mase": json_number_of(forecast.confirmation_mase),
              **{f"inside_{interval}": count
                 for interval, count in forecast.coverage.items()},
              "warnings": list(forecast.warnings), "choice_line": choice_line,
              "confirmation_line": confirmation_line, "ahead_line": ahead_line}
    return [
        ArtifactData(
            id=artifact_id_of(FORWARD_PREFIX, measure, level), kind="table",
            title=f"The forecast of {measure}, {level}",
            caption=f"Each week ahead's expected {measure}, by its Monday, with its empirical "
                    "80% and 95% intervals (how far the kept method's forecasts missed on the "
                    "Validation weeks) and then the model's own. n is the weeks in the series.",
            n=weeks, data=forward),
        ArtifactData(
            id=artifact_id_of(METHODS_PREFIX, measure, level), kind="table",
            title=f"The methods compared for {measure}, {level}",
            caption="Each method's forecasts from every Validation week, scored by MAE and "
                    "MASE (its MAE divided by the MAE seasonal naive makes across all the "
                    "weeks before Confirmation, Training and Validation together, so seasonal "
                    "naive's own MASE need not be 1).",
            n=forecast.held_out_weeks, data=methods),
        ArtifactData(
            id=artifact_id_of(SCORES_PREFIX, measure, level), kind="test result",
            title=f"The kept method's scores for {measure}, {level}",
            caption="The kept method scored once on the Confirmation weeks: its MAE and MASE "
                    "and how many held-out weeks fell inside each interval.",
            n=forecast.held_out_weeks, data=scores),
    ]


def scores_of(inputs: StepInputs) -> list[dict[str, object]]:
    """Each series' scores, in the order forecast, as the Report reads them."""
    return [artifact.data for artifact in inputs.earlier["forecasts"].artifacts
            if artifact.id.startswith(SCORES_PREFIX)]


def clean_folder_of(inputs: StepInputs) -> Path:
    """The folder of the Clean dataset the run read."""
    return inputs.study_folder / _clean_dataset_name(inputs.run_file)
