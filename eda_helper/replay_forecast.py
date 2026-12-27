"""The steps of a Replay script of forecast, kept here as ordinary code to be read and tested.
`replay_script.write_script` copies those a script needs into its functions file, with all they
read in turn: the weekly series, the fit and the intervals are made by the Toolbox's own
functions, letter for letter. Nothing in the Toolbox calls these functions to make a result.

A script hands these on from step to step: `columns`, each column by its name; `weekly`, each
measure's weekly series (`MeasureWeeks`); `kept`, each series' method as fitted
(`KeptMethod`); and `numbers` and `tables` (`replay_tables`).

The person can name a CSV file of newer rows after the script's name. `add_newer_rows` puts them
under the run's own, marked in `split`, so that what prepare made is made of them too. Every
step before `forecast_from_newer_weeks` leaves them out. That step makes the run's last week
again where the run ended midweek and the newer rows complete it, and leaves out a week that
isn't whole. What the last line of the run says of the newer weeks is in `NEWER_WEEKS_SAID`.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .forecasting import (FEW_WEEKS, INTERVAL_COLUMNS, LEVELS, SEASONAL_NAIVE, STL, Shape,
                          _centre_and_scale_of, _chunk_weeks, _Fitted, _forward_frame,
                          _held_out_and_forward, _known_inputs, _mase, _model_of, _naive_scale,
                          _pattern_p, _quiet_fit, _rolling_errors, _se_multiples,
                          _standard_weeks_of, _week_values_of,
                          weekly_series_and_merged_levels)
from .period_search import DAYS_IN_WEEK, MISSING_DAY, days_of, mondays_of, weekday_of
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
# A week with no row on some of its days is whole where at least this share of the run's own
# weeks have none on those days either.
OFTEN_WITHOUT = 0.1
# Whether the newer weeks were used, and if not, why: one sentence or more, once it is known.
NEWER_WEEKS_SAID: list[str] = []
# What a week with no row can do to the forecast.
IF_ONLY_MISSING = ("If there were rows and the file lacks them, that moves the forecast. By "
                   "how much isn't known.")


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
        say_newer_weeks_unused(path, str(error))
        return
    for name, (own, added) in newer.items():
        columns[name] = pd.concat([own, added], ignore_index=True)
    split["is_of_the_run"] = np.arange(len(columns[name])) < rows
    split["newer_file"] = path


def say_newer_weeks_unused(path: Path, why: str) -> None:
    """Say that the newer weeks of the file at `path` aren't used, and `why`, a sentence, now
    and in the last line."""
    print(f"{why} So there is no forecast from newer weeks.")
    NEWER_WEEKS_SAID.append(f"The newer weeks in {path.name} weren't used. {why}")


def newer_weeks_said() -> str:
    """What the last line says of the newer weeks, after the verdict; nothing where no file of
    them is named."""
    path = newer_file_named()
    if path is None:
        return ""
    if not NEWER_WEEKS_SAID:
        return (f"The newer weeks in {path.name} weren't used, since this stopped before it "
                "came to them.")
    return NEWER_WEEKS_SAID[-1]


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
    """`method` fitted to `weeks` in the `shape` the run chose, with the known `inputs`. ARIMA
    reads each week less their mean, over their standard deviation."""
    if method in (SEASONAL_NAIVE, STL):
        return _Fitted(method=method, shape=shape, model=None)
    centre, scale = _centre_and_scale_of(method, weeks)
    standard = _standard_weeks_of(weeks, centre, scale)
    model = _quiet_fit(_model_of(method, shape, standard, inputs), disp=False)
    if model is None:
        raise ValueError(f"{method} couldn't be fitted again to the Training weeks.")
    return _Fitted(method=method, shape=shape, model=model, centre=centre, scale=scale)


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


@dataclass(frozen=True, kw_only=True)
class NewerWeeks:
    """What a file of newer rows changes: the `weeks` to add to each series, in place of the
    run's last one where they start with it; those of them with rows (`came_in`), and those that
    aren't whole (`left_out`); and the rows they are made from (`is_counted`)."""

    weeks: pd.DatetimeIndex
    came_in: pd.DatetimeIndex
    left_out: pd.DatetimeIndex
    is_counted: np.ndarray


def forecast_from_newer_weeks(packet: Path, columns: dict[str, pd.Series],
                              split: dict[str, object], weekly: dict[str, MeasureWeeks],
                              kept: dict[tuple[str, str], KeptMethod]) -> None:
    """Where newer rows were added, add the weeks they make to each series, fit the method kept
    to them all, in the shape it had, and write the weeks ahead to `NEWER_FILE` beside this
    script. The run's last week is made again where the newer rows complete it, and a week that
    isn't whole is left out. No newer row of an earlier week is read, since the run counted
    those weeks already."""
    if newer_file_named() is None:
        return
    left = packet / SCRIPT_FOLDER / NEWER_FILE
    left.unlink(missing_ok=True)
    path = split["newer_file"]
    if path is None:
        return
    first = next(iter(weekly.values()))
    run_weeks = next(iter(first.series.values())).index
    last_week = run_weeks[-1]
    added = newer_weeks_of(columns, split, first.date, run_weeks)
    if added is None:
        say_newer_weeks_unused(path, f"{path.name} has no whole week after the run's last "
                                     f"one, which starts on {last_week:%Y-%m-%d}, and no "
                                     "rows that complete that one.")
        return
    say_which_weeks_came_in(added, last_week)
    newer = {measure: newer_values_of(columns, read, measure, added)
             for measure, read in weekly.items()}
    ahead = []
    for (measure, series), method in kept.items():
        found = weeks_ahead_of(weekly[measure].series[series], newer[measure][series], method,
                               measure, series)
        if found is None:
            say_newer_weeks_unused(path, f"{method.fitted.method} couldn't forecast {measure}, "
                                         f"{series} from them.")
            return
        ahead.append(found)
    pd.concat(ahead, ignore_index=True).to_csv(left, index=False, encoding="utf-8",
                                               lineterminator="\n")
    # Each series holds out as many Validation weeks as it forecasts.
    behind = next(iter(kept.values())).horizon
    caution = ", so they can be far off" if behind < FEW_WEEKS else ""
    print(f"The forecast from these weeks is in {NEWER_FILE}, beside this script. Its "
          "intervals reach as many standard errors as in the run. Those widths rest on "
          f"{count_of(behind, 'Validation week')}{caution}. The newer weeks weren't used to "
          "choose the method again or to check it.")
    said = (f"The newer weeks in {path.name} were used, up to the week of "
            f"{added.weeks[-1]:%Y-%m-%d}. The forecast from them is in {NEWER_FILE}.")
    if len(added.left_out):
        said += (f" Left out, since not whole: {weeks_named(added.left_out)}, each named by "
                 "its Monday.")
    NEWER_WEEKS_SAID.append(said)


def newer_weeks_of(columns: dict[str, pd.Series], split: dict[str, object], date: str,
                   run_weeks: pd.DatetimeIndex) -> NewerWeeks | None:
    """The weeks the newer rows add after the run's own, `run_weeks`, by the column `date`, and
    the last of those where they complete it; None where they do neither. Say first which weeks
    aren't whole, and which newer rows aren't read."""
    is_own = split["is_of_the_run"]
    days = days_of(columns[date], date)
    is_dated = days != MISSING_DAY
    mondays = np.full(len(days), MISSING_DAY)
    mondays[is_dated] = mondays_of(days[is_dated])
    last = int(run_weeks[-1].to_datetime64().astype("datetime64[D]").astype(np.int64))
    is_last = mondays == last
    is_repeat = np.zeros(len(days), dtype=bool)
    is_repeat[is_last] = are_repeats(
        {name: values[is_last] for name, values in columns.items()}, is_own[is_last])
    is_newer = ~is_own & (mondays >= last) & ~is_repeat
    is_own_last = is_own & is_last
    say_which_rows_are_not_read(
        split["newer_file"].name, without_a_date=int(np.sum(~is_own & ~is_dated)),
        in_earlier_weeks=int(np.sum(~is_own & is_dated & (mondays < last))),
        in_both=int(np.sum(is_repeat)))
    present = weekdays_with_rows_of(days[is_own & is_dated & (mondays < last)])
    is_counted = is_own_last | is_newer
    lacking = {int(week): days_unknown_in(week, days[is_own_last], days[is_newer])
               for week in np.unique(mondays[is_counted])}
    whole = [week for week, unknown in lacking.items()
             if is_often_without(present, np.isin(np.arange(DAYS_IN_WEEK),
                                                  weekday_of(unknown)))]
    left_out = [week for week in lacking if week not in whole]
    completes = bool(np.any(is_newer & is_last))
    end = max((week for week in whole if week > last or completes), default=None)
    for week in left_out:
        rows = np.sum(is_own_last & (mondays == week)), np.sum(is_newer & (mondays == week))
        say_week_is_left_out(week, lacking[week], *map(int, rows), end)
    if end is None:
        return None
    for week in whole:
        if len(lacking[week]) and week <= end:
            print(f"The week of {date_text_of(week)} is read as whole, though no row is known "
                  f"for {dates_named(lacking[week])}: at least 1 in {1 / OFTEN_WITHOUT:.0f} of "
                  "the run's own weeks have none on those days of the week either.")
    start = last
    if completes and last in whole:
        print(f"The run's last week, that of {date_text_of(last)}, is made again from both: "
              f"{count_of(int(np.sum(is_own_last)), 'row')} of the Study and "
              f"{int(np.sum(is_newer & is_last)):,} more. The run counted it without those.")
    elif last in whole:
        start = last + DAYS_IN_WEEK
    read = [week for week in whole if start <= week <= end]
    weeks, came_in, not_whole = (
        pd.DatetimeIndex(np.array(each, dtype=np.int64).astype("datetime64[D]")
                         ).astype(run_weeks.dtype)
        for each in (range(start, end + 1, DAYS_IN_WEEK), read, left_out))
    return NewerWeeks(weeks=weeks, came_in=came_in, left_out=not_whole, is_counted=is_counted)


def are_repeats(columns: dict[str, pd.Series], is_own: np.ndarray) -> np.ndarray:
    """Which rows are a newer one's copy of a row of the run, the same in each of `columns`,
    given which rows are the run's (`is_own`), which come first. Of three newer rows alike, with
    two such in the run, two are copies."""
    rows = pd.DataFrame({place: values.reset_index(drop=True)
                         for place, values in enumerate(columns.values())})
    rows["copy"] = rows.groupby([*rows.columns, is_own], dropna=False, observed=True).cumcount()
    return rows.duplicated().to_numpy()


def weekdays_with_rows_of(days: np.ndarray) -> np.ndarray:
    """For each week with any of `days`, whether each of its days, Monday to Sunday, has one."""
    weeks, places = np.unique(mondays_of(days), return_inverse=True)
    present = np.zeros((len(weeks), DAYS_IN_WEEK), dtype=bool)
    present[places, weekday_of(days)] = True
    return present


def is_often_without(present: np.ndarray, is_lacking: np.ndarray) -> bool:
    """Whether at least `OFTEN_WITHOUT` of the weeks of `present` have no row on any of the days
    of the week that `is_lacking` marks."""
    return bool(np.mean(~present[:, is_lacking].any(axis=1)) >= OFTEN_WITHOUT)


def days_unknown_in(week: int, own: np.ndarray, newer: np.ndarray) -> np.ndarray:
    """The days of the `week` that start on that Monday which neither the run's rows, up to the
    last of the days `own`, nor the newer ones, from the first of the days `newer` after that to
    their last, can say anything of."""
    days = np.arange(week, week + DAYS_IN_WEEK)
    unknown = days > own.max()
    after = newer[newer > own.max()]
    if len(after):
        unknown &= (days < after.min()) | (days > after.max())
    return days[unknown]


def date_text_of(day: int) -> str:
    """The date of a day number."""
    return str(np.datetime64(int(day), "D"))


def dates_named(days: np.ndarray) -> str:
    """The dates of the day numbers `days`."""
    return ", ".join(date_text_of(day) for day in days)


def say_which_rows_are_not_read(name: str, *, without_a_date: int, in_earlier_weeks: int,
                                in_both: int) -> None:
    """Say how many rows of the file `name` aren't read, and why."""
    if without_a_date:
        print(f"{count_of(without_a_date, 'row')} of {name} with no date this can read are in "
              "no week.")
    if in_earlier_weeks:
        print(f"{count_of(in_earlier_weeks, 'row')} of {name} in weeks before the run's last "
              "one aren't read, since the run counted those weeks.")
    if in_both:
        print(f"Of the run's last week, {count_of(in_both, 'row')} are in both the Study and "
              f"{name}, the same in every column read, and count once.")


def say_week_is_left_out(week: int, unknown: np.ndarray, own: int, newer: int,
                         end: int | None) -> None:
    """Say that the `week` that starts on that Monday isn't whole, with no row on its `unknown`
    days, how many rows of the run (`own`) and `newer` ones that leaves out, and what it does to
    the forecast from the weeks up to `end`."""
    print(f"Warning: The week of {date_text_of(week)} isn't whole. No row is known for "
          f"{dates_named(unknown)}, and fewer than 1 in {1 / OFTEN_WITHOUT:.0f} of the run's "
          f"own weeks have none on those days of the week. So it is left out, with its "
          f"{count_of(own + newer, 'row')} ({own:,} of the Study and {newer:,} newer).")
    if own:
        print("The run counted that week by the rows it had, so its own forecast rests on "
              "them.")
    if end is None:
        return
    first = date_text_of(end + DAYS_IN_WEEK)
    if week > end:
        print(f"So the first week forecast is that of {first}.")
    else:
        print("That week's value is filled in from the weeks on each side, so the first "
              f"week forecast, that of {first}, rests partly on that guess.")


def say_which_weeks_came_in(added: NewerWeeks, last_week: pd.Timestamp) -> None:
    """Say how many weeks were `added` after the run's `last_week`, and which have no row."""
    after = added.weeks[added.weeks > last_week]
    if len(after):
        print(f"This adds {count_of(len(after), 'week')} after the run's last one, which "
              f"starts on {last_week:%Y-%m-%d}: from {after[0]:%Y-%m-%d} to "
              f"{after[-1]:%Y-%m-%d}, each named by its Monday.")
        filled_in = len(after.intersection(added.left_out))
        if filled_in:
            print(f"Of those, {count_of(filled_in, 'week')} left out above "
                  f"{'is' if filled_in == 1 else 'are'} filled in.")
    empty = after.difference(added.came_in).difference(added.left_out)
    if len(empty):
        print(f"Warning: no newer row falls in the weeks of {weeks_named(empty)}. As in "
              "the run, such a week's sum or count is 0, and its mean is filled in from the "
              f"weeks on each side. {IF_ONLY_MISSING}")


def weeks_named(weeks: pd.DatetimeIndex) -> str:
    """The Mondays of `weeks`, the first MOST_WEEKS_NAMED of them one by one."""
    named = ", ".join(f"{week:%Y-%m-%d}" for week in weeks[:MOST_WEEKS_NAMED])
    if len(weeks) > MOST_WEEKS_NAMED:
        named += f" and {len(weeks) - MOST_WEEKS_NAMED:,} more"
    return named


def newer_values_of(columns: dict[str, pd.Series], read: MeasureWeeks, measure: str,
                    added: NewerWeeks) -> dict[str, pd.Series]:
    """The value of each week `added` in each series of `measure`, totalled as the run did, and
    missing where the week is left out. A level the run never saw is in no series, and is named.
    So is each series with no value in a week that came in."""
    weeks, counted = added.weeks, added.is_counted
    group = None if read.grouping is None else columns[read.grouping][counted]
    totals = _chunk_weeks(columns[read.date][counted], columns[measure][counted], read.how,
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
        lacking = weeks[own["rows"].to_numpy() == 0].intersection(added.came_in)
        if len(lacking):
            print(f"Warning: {series_name_of(measure, name)} has no newer value in the weeks "
                  f"of {weeks_named(lacking)}, though the file has rows then. As in the run, "
                  "such a week's sum or count is 0, and its mean is filled in from the weeks "
                  f"on each side. {IF_ONLY_MISSING}")
        week_values = _week_values_of(own, read.how).to_numpy(dtype=float)
        week_values = np.where(weeks.isin(added.left_out), np.nan, week_values)
        values[name] = pd.Series(week_values, index=weeks)
    return values


def weeks_ahead_of(own: pd.Series, newer: pd.Series, method: KeptMethod, measure: str,
                   series: str) -> pd.DataFrame | None:
    """The weeks ahead of one series once the `newer` weeks are added to the run's `own`, in
    place of any they share, with its 80% and 95% intervals; None where the method can't
    forecast them."""
    own = own[own.index < newer.index[0]]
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
