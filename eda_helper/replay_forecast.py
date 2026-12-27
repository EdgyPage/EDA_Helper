"""The steps of a Replay script of forecast, kept here as ordinary code to be read and tested.
`replay_script.write_script` copies those a script needs into its functions file, with all they
read in turn: the weekly series, the fit and the intervals are made by the Toolbox's own
functions, letter for letter. Nothing in the Toolbox calls these functions to make a result.

A script hands these on from step to step: `columns`, each column by its name; `weekly`, each
measure's weekly series (`MeasureWeeks`); `kept`, each series' method as fitted
(`KeptMethod`); and `numbers` and `tables` (`replay_tables`).

The person can name a CSV file of newer rows after the script's name. `add_newer_rows` puts them
under the run's own, marked in `split`, so that what prepare made is made of them too. Every
step before `forecast_from_newer_weeks` leaves them out.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .forecasting import (INTERVAL_COLUMNS, LEVELS, SEASONAL_NAIVE, STL, Shape, _chunk_weeks,
                          _Fitted, _forward_frame, _held_out_and_forward, _known_inputs, _mase,
                          _model_of, _naive_scale, _pattern_p, _quiet_fit, _rolling_errors,
                          _se_multiples, _week_values_of,
                          weekly_series_and_merged_levels)
from .period_search import days_of, mondays_of
from .replay_functions import (finished_column_of, raw_blocks_of, starting_codes_of,
                               typed_values_of)
from .replay_tables import SCRIPT_FOLDER, add_numbers
from .split import TRAINING, VALIDATION, week_split
from .steps_forecast import _weeks_table
from .wording import count_of

# What the result calls the weeks before Confirmation, those of Confirmation, and all of them.
BEFORE, HELD_OUT_WEEKS, EVERY_WEEK = "earlier", "confirmation", "every week"
# The file of the forecast on from newer weeks, which the script writes beside itself.
NEWER_FILE = "forecast-from-newer-weeks.csv"
# The most weeks with no row that are named one by one.
MOST_WEEKS_NAMED = 20


@dataclass(frozen=True, kw_only=True)
class MeasureWeeks:
    """One measure's weekly `series`, by name, with what made them: the `date`, `how` a week is
    totalled, the `grouping` column whose levels they are, and the levels read together as one
    (`merged`)."""

    series: dict[str, pd.Series]
    date: str
    how: str
    grouping: str | None
    merged: list[str]


@dataclass(frozen=True, kw_only=True)
class KeptMethod:
    """The method kept for one series, as `fitted` on Training: how many weeks it forecasts
    (`horizon`), whether it reads the shape of the year (`is_seasonal`), how many Training weeks
    there were, and how many standard errors each interval reaches (`multiples`, by level)."""

    fitted: _Fitted
    horizon: int
    is_seasonal: bool
    training_weeks: int
    multiples: dict[int, float]


def start_forecasts() -> tuple[dict[str, MeasureWeeks], dict[tuple[str, str], KeptMethod],
                               dict[str, dict[str, dict[str, float]]], dict[str, pd.DataFrame]]:
    """An empty place for the weekly series, the methods fitted, the numbers and the tables."""
    return {}, {}, {}, {}


# --- The file of newer rows -------------------------------------------------------------------


def newer_file_named() -> Path | None:
    """The CSV file named after the script's name, or None."""
    named = [each for each in sys.argv[1:] if each.lower().endswith(".csv")]
    return Path(named[0]) if named else None


def add_newer_rows(columns: dict[str, pd.Series], split: dict[str, object], *,
                   types: dict[str, dict[str, object]]) -> None:
    """Where a file of newer rows is named, add its rows to the end of `columns`, cleaned as
    their `types` say, after the run's own Cleaning script where it had one. `split` keeps which
    rows are the run's (`is_of_the_run`) and the file whose rows were added (`newer_file`), None
    where none could be, with the reason printed."""
    rows = len(split["row"])
    split |= {"is_of_the_run": np.ones(rows, dtype=bool), "newer_file": None}
    path = newer_file_named()
    if path is None:
        return
    print(f"\nReading newer rows from {path.name}.")
    try:
        newer = newer_columns_of(path, columns, types, cleaning_of_newer_rows(split))
    except ValueError as error:
        print(f"{error} So there is no forecast from newer weeks.")
        return
    for name, (own, added) in newer.items():
        columns[name] = pd.concat([own, added], ignore_index=True)
    split["is_of_the_run"] = np.arange(len(columns[name])) < rows
    split["newer_file"] = path


def cleaning_of_newer_rows(split: dict[str, object]
                           ) -> tuple[str, Callable[[pd.DataFrame], pd.DataFrame]] | None:
    """The file and the function of the Cleaning script newer rows go through, None where the
    run had none."""
    scripts = split.get("clean_functions", {})
    has_one_source = len(np.unique(split.get("source", [0]))) == 1
    if split.get("cleaning_stopped") or (scripts and not has_one_source):
        raise ValueError("The run cleaned its Raw data by a Cleaning script, and this can't "
                         "tell how to clean newer rows the same way.")
    return next(iter(scripts.values())) if scripts else None


def newer_columns_of(path: Path, columns: dict[str, pd.Series],
                     types: dict[str, dict[str, object]],
                     script: tuple[str, Callable[[pd.DataFrame], pd.DataFrame]] | None
                     ) -> dict[str, tuple[pd.Series, pd.Series]]:
    """Each of `columns` that `types` names, with the levels a newer row can bring, and the same
    column of the CSV file at `path`, cleaned by `script` and as its type says."""
    if not path.is_file():
        raise ValueError(f"The file {path.name} was not found. Give its path from the folder "
                         "the terminal is open in, or its full path.")
    codes = {}
    for name, column in types.items():
        codes[name] = starting_codes_of(column)
        # A level keeps the place the run gave it, and a new one comes after.
        if (isinstance(columns[name].dtype, pd.CategoricalDtype)
                and column["type"] not in ("boolean", "ordinal")):
            codes[name] = {level: place
                           for place, level in enumerate(columns[name].cat.categories)}
    found = {name: [] for name in types}
    for block in raw_blocks_of(path, list(types), 0, script):
        for name, column in types.items():
            found[name].append(typed_values_of(block[name].to_numpy(dtype=object), column,
                                               codes[name]))
    if not next(iter(found.values())):
        raise ValueError(f"{path.name} holds no row.")
    newer = {}
    for name, column in types.items():
        added = finished_column_of(np.concatenate(found[name]), column, list(codes[name]))
        own = columns[name]
        if isinstance(own.dtype, pd.CategoricalDtype):
            own = own.cat.set_categories(added.cat.categories)
        newer[name] = own, added
    return newer


# --- The run's own weeks ----------------------------------------------------------------------


def build_weekly_series(columns: dict[str, pd.Series], split: dict[str, object],
                        weekly: dict[str, MeasureWeeks], tables: dict[str, pd.DataFrame], *,
                        measure: str, how: str, date: str, grouping: str | None, horizon: int,
                        table: str) -> None:
    """Add to `weekly` the weekly series of `measure`, one for each level of `grouping`, and to
    `tables` the packet's `table` of them, each week with its part of the forecast's Split."""
    own = split["is_of_the_run"]
    group = None if grouping is None else columns[grouping][own]
    series, merged = weekly_series_and_merged_levels(columns[date][own], columns[measure][own],
                                                     how, group)
    weekly[measure] = MeasureWeeks(series=series, date=date, how=how, grouping=grouping,
                                   merged=merged)
    weeks = len(next(iter(series.values())))
    tables[table] = _weeks_table(series, week_split(weeks, horizon))


def fitted_in_shape(method: str, shape: Shape, weeks: np.ndarray, inputs: np.ndarray
                    ) -> _Fitted:
    """`method` fitted to `weeks` in the `shape` the run chose, with the known `inputs`."""
    if method in (SEASONAL_NAIVE, STL):
        return _Fitted(method=method, shape=shape, model=None)
    model = _quiet_fit(_model_of(method, shape, weeks, inputs), disp=False)
    if model is None:
        raise ValueError(f"{method} couldn't be fitted again to the Training weeks.")
    return _Fitted(method=method, shape=shape, model=model)


def forecast_series(weekly: dict[str, MeasureWeeks], kept: dict[tuple[str, str], KeptMethod],
                    numbers: dict[str, dict[str, dict[str, float]]],
                    tables: dict[str, pd.DataFrame], *, measure: str, series: str, method: str,
                    shape: list[object] | None, fourier_pairs: int, horizon: int, table: str
                    ) -> None:
    """Forecast one `series` of `measure` by the `method` the run kept, in its `shape`: fitted
    on Training and scored from every Validation week; fitted again on both and scored once on
    the Confirmation weeks; and fitted again to every week to forecast `horizon` more, the
    packet's `table`."""
    values = weekly[measure].series[series]
    weeks = values.interpolate(limit_direction="both").to_numpy(dtype=float)
    parts = week_split(len(weeks), horizon)
    training = int(np.sum(parts == TRAINING))
    before = training + int(np.sum(parts == VALIDATION))
    ahead_weeks = pd.date_range(values.index[-1] + pd.Timedelta(weeks=1), periods=horizon,
                                freq="7D")
    inputs = _known_inputs(values.index.append(ahead_weeks), seasonal=fourier_pairs > 0,
                           holidays=(), training_weeks=training)
    fitted = fitted_in_shape(method, None if shape is None else tuple(shape), weeks[:training],
                             inputs[:training])
    scored = _rolling_errors(fitted, weeks, inputs, training, horizon)
    refitted = _held_out_and_forward(fitted, weeks, inputs, before, horizon)
    if scored is None or refitted is None:
        raise ValueError(f"{method} couldn't be fitted again to the weeks of {measure}, "
                         f"{series}.")
    held_out, ahead, _ = refitted
    multiples = _se_multiples(scored.ratios)
    kept[measure, series] = KeptMethod(
        fitted=fitted, horizon=horizon, is_seasonal=fourier_pairs > 0, training_weeks=training,
        multiples=multiples)
    scale = _naive_scale(weeks[:before])
    about = series_name_of(measure, series)
    mae = float(np.mean(np.abs(scored.errors)))
    add_numbers(numbers, BEFORE, about, {
        "mae": mae, "mase": _mase(mae, scale),
        "pattern_p_value": _pattern_p(weeks[:before], inputs[:before])})
    for level, multiple in multiples.items():
        add_numbers(numbers, BEFORE, interval_name_of(measure, series, level),
                    {"interval_multiples": multiple})
    misses = np.abs(weeks[before:] - held_out.mean)
    held_out_mae = float(np.mean(misses))
    add_numbers(numbers, HELD_OUT_WEEKS, about, {
        "mae": held_out_mae, "mase": _mase(held_out_mae, scale),
        **{f"inside_{level}": int(np.sum(misses <= multiples[level] * held_out.spread))
           for level in LEVELS}})
    forward = _forward_frame(ahead, multiples, ahead_weeks)
    add_numbers(numbers, EVERY_WEEK, about, forward.iloc[0].to_dict())
    tables[table] = forward.rename_axis("week").reset_index()


def series_name_of(measure: str, series: str) -> str:
    """What the result calls one series of `measure`."""
    return f"{measure}, {series}"


def interval_name_of(measure: str, series: str, level: int | str) -> str:
    """What the result calls the interval of `level` percent of one series."""
    return f"{measure}, {series}: {level}% interval"


# --- On from newer weeks ----------------------------------------------------------------------


def forecast_from_newer_weeks(packet: Path, columns: dict[str, pd.Series],
                              split: dict[str, object], weekly: dict[str, MeasureWeeks],
                              kept: dict[tuple[str, str], KeptMethod]) -> None:
    """Where newer rows were added, add those of the weeks after the run's last one to each
    series, fit the method kept to them all, in the shape it had, and write the weeks ahead to
    `NEWER_FILE` beside this script. A newer row in the run's own weeks isn't read, since the
    run counted those weeks already."""
    if newer_file_named() is None:
        return
    left = packet / SCRIPT_FOLDER / NEWER_FILE
    left.unlink(missing_ok=True)
    if split["newer_file"] is None:
        return
    first = next(iter(weekly.values()))
    last_week = next(iter(first.series.values())).index[-1]
    days = pd.Series(columns[first.date][~split["is_of_the_run"]].to_numpy())
    dated = days.dropna()
    mondays = mondays_of(days_of(dated, first.date)).astype("datetime64[D]")
    came_in = pd.DatetimeIndex(np.unique(mondays)).astype(week_dtype_of(first))
    came_in = came_in[came_in > last_week]
    if not len(came_in):
        print(f"{split['newer_file'].name} has no row after the run's last week, which starts "
              f"on {last_week:%Y-%m-%d}, so there is nothing newer to forecast from.")
        return
    weeks = pd.date_range(last_week + pd.Timedelta(weeks=1), came_in[-1], freq="7D")
    say_which_weeks_came_in(weeks, came_in, last_week)
    newer = {measure: newer_values_of(columns, split, read, measure, came_in, weeks)
             for measure, read in weekly.items()}
    ahead = []
    for (measure, series), method in kept.items():
        found = weeks_ahead_of(weekly[measure].series[series], newer[measure][series], method,
                               measure, series)
        if found is None:
            print(f"{method.fitted.method} couldn't forecast {measure}, {series} from the "
                  "newer weeks, so there is no forecast from them.")
            return
        ahead.append(found)
    pd.concat(ahead, ignore_index=True).to_csv(left, index=False, encoding="utf-8",
                                               lineterminator="\n")
    print(f"The forecast from these weeks is in {NEWER_FILE}, beside this script. Each "
          "interval reaches as many standard errors as in the run. The newer weeks weren't "
          "used to choose the method again or to check it.")


def week_dtype_of(measure: MeasureWeeks) -> np.dtype:
    """How the weeks of `measure` are held."""
    return next(iter(measure.series.values())).index.dtype


def say_which_weeks_came_in(weeks: pd.DatetimeIndex, came_in: pd.DatetimeIndex,
                            last_week: pd.Timestamp) -> None:
    """Say how many `weeks` were added after the run's `last_week`, and which have no row."""
    print(f"This adds {count_of(len(weeks), 'week')} after the run's last one, which starts "
          f"on {last_week:%Y-%m-%d}: from {weeks[0]:%Y-%m-%d} to {weeks[-1]:%Y-%m-%d}, each "
          "named by its Monday. The last is read as a whole week, so leave out a week that "
          "isn't over.")
    empty = weeks.difference(came_in)
    if len(empty):
        print(f"Warning: no newer row falls in the weeks of {weeks_named(empty)}. As in "
              "the run, such a week's sum or count is 0, and its mean is filled in from the "
              "weeks on each side. If the rows are only missing, the forecast is wrong.")


def weeks_named(weeks: pd.DatetimeIndex) -> str:
    """The Mondays of `weeks`, the first MOST_WEEKS_NAMED of them one by one."""
    named = ", ".join(f"{week:%Y-%m-%d}" for week in weeks[:MOST_WEEKS_NAMED])
    if len(weeks) > MOST_WEEKS_NAMED:
        named += f" and {len(weeks) - MOST_WEEKS_NAMED:,} more"
    return named


def newer_values_of(columns: dict[str, pd.Series], split: dict[str, object],
                    read: MeasureWeeks, measure: str, came_in: pd.DatetimeIndex,
                    weeks: pd.DatetimeIndex) -> dict[str, pd.Series]:
    """The value of each of the newer `weeks` in each series of `measure`, totalled as the run
    did. A level the run never saw is in no series, and is named. So is each series with no
    value in a week that `came_in`, where the file has rows."""
    is_newer = ~split["is_of_the_run"]
    group = None if read.grouping is None else columns[read.grouping][is_newer]
    totals = _chunk_weeks(columns[read.date][is_newer], columns[measure][is_newer], read.how,
                          group)
    days = pd.Series(weeks).to_numpy().astype("datetime64[D]").astype(np.int64)
    totals = totals[totals.index.get_level_values("monday").isin(days)]
    names = {}
    if read.merged:
        names = dict.fromkeys(read.merged, list(read.series)[-1])
    unknown = [level for level in totals.index.get_level_values("level").unique()
               if names.get(level, level) not in read.series]
    if unknown:
        print(f"Warning: the run saw no {read.grouping} named {', '.join(map(str, unknown))}, "
              f"so those rows are in no series of {measure}.")
    named = totals.rename(index=names, level="level").groupby(level=["level", "monday"]).sum()
    values = {}
    for name in read.series:
        own = pd.DataFrame({"total": 0.0, "rows": 0}, index=days)
        if name in named.index.get_level_values("level"):
            own = named.loc[name].reindex(days, fill_value=0)
        lacking = weeks[own["rows"].to_numpy() == 0].intersection(came_in)
        if len(lacking):
            print(f"Warning: {series_name_of(measure, name)} has no newer value in the weeks "
                  f"of {weeks_named(lacking)}, though the file has rows then. As in the run, "
                  "such a week's sum or count is 0, and its mean is filled in from the weeks "
                  "on each side.")
        values[name] = pd.Series(_week_values_of(own, read.how).to_numpy(dtype=float),
                                 index=weeks)
    return values


def weeks_ahead_of(own: pd.Series, newer: pd.Series, method: KeptMethod, measure: str,
                   series: str) -> pd.DataFrame | None:
    """The weeks ahead of one series once the `newer` weeks are added to the run's `own`, with
    its 80% and 95% intervals; None where the method can't forecast them."""
    history = pd.concat([own, newer]).interpolate(limit_direction="both").to_numpy(dtype=float)
    ahead_weeks = pd.date_range(newer.index[-1] + pd.Timedelta(weeks=1), periods=method.horizon,
                                freq="7D")
    every_week = own.index.append(newer.index).append(ahead_weeks)
    inputs = _known_inputs(every_week, seasonal=method.is_seasonal, holidays=(),
                           training_weeks=method.training_weeks)
    refitted = method.fitted.refit(history, inputs[:len(history)])
    if method.fitted.model is not None and refitted is method.fitted:
        print(f"{method.fitted.method} couldn't be fitted again to {measure}, {series} with "
              "the newer weeks, so it keeps the numbers it had.")
    ahead = refitted.ahead(history, inputs[:len(history)], inputs[len(history):],
                           method.horizon)
    if ahead is None:
        return None
    table = _forward_frame(ahead, method.multiples, ahead_weeks)[list(INTERVAL_COLUMNS)]
    table = table.rename_axis("week").reset_index()
    table.insert(0, "series", series)
    table.insert(0, "measure", measure)
    return table
