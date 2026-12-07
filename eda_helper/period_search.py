"""Finding Periods from the Predictors alone, Target-blind: each Predictor's distribution week
by week, the week-by-week distance matrix, the exact dynamic-programming search, how many
Periods, the cross-check, recurring Periods and day-of-week groups, and the Period column.

Periods are optional: a person may name their own, as a column in their data given to a run as
a Predictor, or leave them out, and no run needs them. A Period found here is found in the data,
and only ever from the Predictors a run names: no function here is given a Target, so a Target's
values never shape the Periods it is later compared across. The steps:

- `time_table` reads the date column and the Predictors, and keeps each Predictor's
  distribution for each week (weeks start on Monday), or each day at day grain. A week cut by
  the data's first or last date is dropped, and named.
- `distances_of` measures how differently the Predictors are distributed in every two weeks:
  the Wasserstein distance of each Predictor, summed across all of them at once. The trend is
  kept in the weeks, and shown in each week's median, never removed first.
- `timeline_periods` runs the exact search for each number of Periods from 1 to 8, each at
  least 3 weeks long, proposes how many from the bend in the cost curve, keeps the runner-up,
  marks the count a modified BIC would pick, and cross-checks the boundaries by clustering
  neighbouring weeks.
- `recurring_periods` searches each full year apart, and proposes Periods that recur only
  when at least two full years find them with boundaries within 2 weeks of each other.
- `day_of_week_groups` groups the days of the week (such as the weekend against the weekdays)
  by the same distance, at day grain.
- `best_periods_by_count` and `elbow_and_runner_up` are the search itself, on a distance matrix
  alone, so a test that shuffles the weeks can re-run it.
- `timeline_period_column`, `recurring_period_column` and `day_group_column` label each row's
  date, for a Derived set.
- `PeriodSearch`, `searches_of` and `id_name_of_parts` are the periods Workflow's own record
  of each search, as its steps list it and its steps and Report read it back; `days_of`,
  `weekday_of`, `mondays_of`, `iso_years_and_weeks`, `shortest_steps` and `cost_of_groups`
  the small pieces every step and test of Periods shares.

The search finds the best boundaries even in data with no Periods, so whether the Periods found
are real is for periods' tests on held-out time: by default a dataset is one Period. Each
method's Statistics guide entry names its sources.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.cluster import AgglomerativeClustering

from .artifacts import artifact_of, id_name_of
from .cache import exact_quantiles
from .records import StepResult
from .refusals import refuse
from .text import number_text

# The grains a search can run at: a week starting Monday (the default), or a day.
GRAINS = ["week", "day"]
# The days in a week.
DAYS_IN_WEEK = 7
# The shortest Period, in weeks, and the most Periods a search proposes.
SHORTEST_WEEKS = 3
MOST_PERIODS = 8
# How far apart, in weeks, the years' boundaries of a recurring Period may be.
RECURRING_WEEKS_APART = 2
# The probabilities of the quantiles kept for each week: the middles of 100 equal slices.
QUANTILE_PROBABILITIES = (np.arange(100) + 0.5) / 100
# How far below the straight line a count must lie to be a bend, not rounding error.
BEND_TOLERANCE = 1e-9
# The days of the week, Monday first, as the day-of-week groups name them, and the number that
# stands for a missing date's day.
DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
NO_DAY = 7
# The day number numpy gives a missing date.
MISSING_DAY = np.iinfo(np.int64).min
# The label of a row the Period column leaves unlabelled.
OUTSIDE = "outside"
# A recurring Period found in each of two years has no other year to be tested on.
SEEN_IN_BOTH_YEARS = "seen in both years, not tested on a held-out year"
# The periods Workflow's list of its searches, the Artifact its second step makes, by that
# step's name.
SEARCHES_ID = "plan:period-searches"
SEARCHES_STEP = "dated_clean_dataset"


@dataclass(frozen=True, kw_only=True)
class PeriodSearch:
    """One search for Periods, as the periods Workflow's second step lists it and its later
    steps and Report read it: `key` names its Artifacts; it searches `clean_dataset` (with
    `derived_sets`, those made from it the Run file names) along `date_column`, from
    `target`'s `predictors` (each with its type in `types`), on every row (`segment` None) or
    on the rows of one named Segment, `segment`, a group of `grouping_column`; `rows` is how
    many; its Period columns are named `<kind>_<column_stem>`."""

    key: str
    clean_dataset: str
    derived_sets: list[str]
    date_column: str
    target: str
    predictors: list[str]
    types: dict[str, str]
    grouping_column: str | None
    segment: str | None
    rows: int
    column_stem: str


def searches_of(earlier: dict[str, StepResult]) -> list[PeriodSearch]:
    """Every search, as the periods Workflow's second step listed them, from the steps'
    results `earlier`. The one reader of that list."""
    listed = artifact_of(earlier[SEARCHES_STEP], SEARCHES_ID).data["searches"]
    return [PeriodSearch(**search) for search in listed]


def id_name_of_parts(*parts: str) -> str:
    """The name in a periods Artifact's id, from its parts, each as `artifacts.id_name_of`
    writes it, joined by "-", such as `clean-orders-3-order_date-site`."""
    return "-".join(id_name_of(part) for part in parts)


def percentile_column_of(probability: float) -> str:
    """The stable heading of a percentile field in the Data packet."""
    return f"{number_text(probability * 100)}%"


@dataclass(frozen=True, kw_only=True)
class TimeTable:
    """Each Predictor's distribution in each week (or day, at day grain), in time order: what
    the Period search reads. Weeks with no rows are left out. A measure is kept as its 100
    quantiles, divided by its standard deviation over every row so each Predictor weighs
    alike; a category (yes/no included) as each level's share of the week's rows, with its
    levels' names. The scales turn the quantiles back into the Predictor's own units, for the
    Report's bands. A week with no value of a Predictor holds NaN for it. A Period's length
    counts the weeks in this table, so a Period may span a week with no rows."""

    grain: str
    predictors: list[str]
    starts: np.ndarray
    rows: np.ndarray
    dropped: list[np.datetime64]
    quantiles: dict[str, np.ndarray]
    scales: dict[str, float]
    medians: dict[str, np.ndarray]
    shares: dict[str, np.ndarray]
    levels: dict[str, list[str]]


@dataclass(frozen=True, kw_only=True)
class TimelinePeriods:
    """The exact search's best Periods for each number of them, and how many it proposes.
    `starts[k]` holds the first week (its position in the time table) of each of the k
    Periods; `costs[k]` how far apart the weeks within those Periods still are. `count` is
    the number at the cost curve's bend, `runner_up` the next best, and `marked_count` the
    number a modified BIC would pick, shown as a marker only. `cross_check` holds the
    Periods' first weeks by clustering neighbouring weeks into `count` groups, and `fragile`
    each first week of the search's that the cross-check puts more than a week away."""

    distances: np.ndarray
    costs: dict[int, float]
    starts: dict[int, list[int]]
    count: int
    runner_up: int
    marked_count: int
    cross_check: list[int]
    fragile: list[int]


@dataclass(frozen=True, kw_only=True)
class RecurringPeriods:
    """Periods that recur each year, by ISO week number (weeks start Monday; week 53 joins the
    year's last Period). `first_weeks_by_year` holds the first week of each Period each full
    year found on its own; `first_weeks` the proposed Periods' first weeks, the middle of the
    years' boundaries, rounded down, and empty when none is proposed. `note` says what was
    seen, or why nothing was proposed."""

    years: list[int]
    first_weeks_by_year: dict[int, list[int]]
    proposed: bool
    first_weeks: list[int]
    note: str


@dataclass(frozen=True, kw_only=True)
class DayGroups:
    """Days of the week whose Predictors are distributed alike, found at day grain.
    `distances` holds how differently each two days of `days` are distributed, measured
    within the same weeks; `groups_by_count[k]` the k groups of days clustering finds, and
    `costs[k]` how far apart the days within them still are. `count` is the number at the
    cost curve's bend, `runner_up` the next best, and `groups` the `count` groups."""

    days: list[str]
    distances: np.ndarray
    costs: dict[int, float]
    groups_by_count: dict[int, list[list[str]]]
    count: int
    runner_up: int
    groups: list[list[str]]


def time_table(columns: Mapping[str, pd.Series], date_column: str, predictors: list[str],
               grain: str = "week") -> TimeTable:
    """Each of the `predictors` distributed week by week, from `columns`, a Clean dataset's
    columns by name, reading only `date_column` and the `predictors`: never a Target. Weeks
    start on Monday; at `grain` "day" each day stands alone. A row with no date is left out,
    and so is a week cut by the first or last date. A Predictor must be a measure (numbers) or
    a category (yes/no included)."""
    if grain not in GRAINS:
        refuse(f"Periods are found week by week or day by day, so the grain is 'week' or "
               f"'day', not {grain!r}.")
    if not predictors or date_column in predictors:
        refuse("Periods are found from at least one Predictor, and the date column isn't "
               "one of them.")
    days = days_of(columns[date_column], date_column)
    steps = days.copy()
    if grain == "week":
        steps = mondays_of(days)
    kept, dropped = _rows_kept(days, steps, grain)
    order = np.argsort(steps[kept], kind="stable")
    starts, first_rows, rows = np.unique(steps[kept][order], return_index=True,
                                         return_counts=True)
    table = TimeTable(grain=grain, predictors=list(predictors),
                      starts=starts.astype("datetime64[D]"), rows=rows, dropped=dropped,
                      quantiles={}, scales={}, medians={}, shares={}, levels={})
    for name in predictors:
        _add_predictor(table, name, columns[name], kept, order, first_rows)
    return table


def days_of(dates: pd.Series, date_column: str) -> np.ndarray:
    """Each row's date in `dates`, the column `date_column`, as a day number (days since
    1970-01-01), `MISSING_DAY` where it is missing. The one reader of dates as day numbers.
    Refused for a column that isn't dates."""
    if not pd.api.types.is_datetime64_any_dtype(dates):
        refuse(f"{date_column} isn't a date column, so weeks can't be read from it. Name the "
               f"Clean dataset's date column.")
    return dates.to_numpy().astype("datetime64[D]").astype(np.int64)


def weekday_of(days: np.ndarray) -> np.ndarray:
    """Each day number's day of the week, 0 for Monday to 6 for Sunday (1970-01-01 was a
    Thursday)."""
    return (days + 3) % DAYS_IN_WEEK


def mondays_of(days: np.ndarray) -> np.ndarray:
    """The Monday that starts each day number's week, as a day number: the week every weekly
    table and chart of the Toolbox counts in. `days` holds no `MISSING_DAY`."""
    return days - weekday_of(days)


def shortest_steps(grain: str) -> int:
    """The shortest Period, in steps of `grain`: `SHORTEST_WEEKS` weeks, or 7 times as many
    days at day grain."""
    if grain == "day":
        return DAYS_IN_WEEK * SHORTEST_WEEKS
    return SHORTEST_WEEKS


def _rows_kept(days: np.ndarray, steps: np.ndarray, grain: str
               ) -> tuple[np.ndarray, list[np.datetime64]]:
    """Which rows have a date and lie in a whole week, and the first day of each week cut by
    the first or last date (none at day grain)."""
    has_date = days != MISSING_DAY
    if not has_date.any():
        refuse("The date column holds no dates, so no week can be read from it.")
    kept = has_date.copy()
    dropped = []
    if grain == "week":
        first, last = days[has_date].min(), days[has_date].max()
        first_week, last_week = mondays_of(first), mondays_of(last)
        cut_weeks = [(first_week, first > first_week), (last_week, last < last_week + 6)]
        for week, is_cut in cut_weeks:
            if is_cut:
                kept &= steps != week
                dropped.append(np.datetime64(int(week), "D"))
    if not kept.any():
        refuse("Every date lies in a week the data cuts short, so no whole week is left.")
    return kept, dropped


def _add_predictor(table: TimeTable, name: str, series: pd.Series, kept: np.ndarray,
                   order: np.ndarray, first_rows: np.ndarray) -> None:
    """Add Predictor `name`'s distribution in each of `table`'s weeks: a category's level
    shares, or a measure's quantiles divided by its standard deviation, and its medians."""
    if pd.api.types.is_bool_dtype(series):
        series = series.astype(pd.CategoricalDtype([False, True]))
    if isinstance(series.dtype, pd.CategoricalDtype):
        codes = series.cat.codes.to_numpy()[kept][order]
        table.shares[name] = _shares_by_step(codes, first_rows, len(series.cat.categories))
        table.levels[name] = [str(level) for level in series.cat.categories]
        return
    if not pd.api.types.is_numeric_dtype(series):
        refuse(f"{name} is neither a measure nor a category, so its distribution can't be "
               f"compared week by week. Periods are found from measures and categories.")
    values = series.to_numpy(dtype=float, na_value=np.nan)[kept][order]
    if not np.isfinite(values).any():
        refuse(f"{name} has no values, so it can't help find Periods.")
    scale = float(np.nanstd(values))
    if scale == 0:
        scale = 1.0
    table.scales[name] = scale
    by_step = np.split(values, first_rows[1:])
    probabilities = list(QUANTILE_PROBABILITIES)
    quantiles = np.array([exact_quantiles(week, probabilities) for week in by_step])
    table.quantiles[name] = quantiles / scale
    table.medians[name] = np.median(quantiles, axis=1)


def _shares_by_step(codes: np.ndarray, first_rows: np.ndarray, level_count: int) -> np.ndarray:
    """Each level's share of each week's rows that hold a level, NaN for a week with none."""
    step_of_row = np.repeat(np.arange(len(first_rows)),
                            np.diff(np.append(first_rows, len(codes))))
    present = codes >= 0
    counts = np.bincount(step_of_row[present] * level_count + codes[present],
                         minlength=len(first_rows) * level_count)
    counts = counts.reshape(len(first_rows), level_count).astype(float)
    totals = counts.sum(axis=1, keepdims=True)
    with np.errstate(invalid="ignore", divide="ignore"):
        return counts / totals


def distances_of(table: TimeTable) -> np.ndarray:
    """How differently the Predictors are distributed in every two weeks of `table`: for each
    Predictor its Wasserstein distance (a measure's in standard deviations, a category's half
    its summed differences in level shares), summed over the Predictors. Where a week has no
    value of some Predictor, the two weeks' distance is the mean over the Predictors both
    have, times the number of Predictors. Symmetric, zero on the diagonal."""
    size = len(table.starts)
    distances = np.zeros((size, size))
    others = np.arange(size)
    for step in range(size):
        distances[step] = _paired_distances(table, np.full(size, step), others)
    if np.isnan(distances).any():
        first, second = np.argwhere(np.isnan(distances))[0]
        refuse(f"The {table.grain}s starting {table.starts[first]} and {table.starts[second]} "
               f"share no Predictor with values, so they can't be compared. Name in the Run "
               f"file a Predictor recorded in every {table.grain}.")
    return distances


def _paired_distances(table: TimeTable, first: np.ndarray, second: np.ndarray) -> np.ndarray:
    """The summed Wasserstein distance between each step of `first` and the step of `second`
    beside it, NaN where the two share no Predictor with values."""
    total = np.zeros(len(first))
    compared = np.zeros(len(first))
    each = [np.mean(np.abs(quantiles[first] - quantiles[second]), axis=1)
            for quantiles in table.quantiles.values()]
    each += [0.5 * np.sum(np.abs(shares[first] - shares[second]), axis=1)
             for shares in table.shares.values()]
    for distance in each:
        has_both = np.isfinite(distance)
        total += np.where(has_both, distance, 0.0)
        compared += has_both
    with np.errstate(invalid="ignore", divide="ignore"):
        return total / compared * len(table.predictors)


def best_periods_by_count(distances: np.ndarray, shortest: int, most: int
                          ) -> dict[int, tuple[float, list[int]]]:
    """For each number of Periods k from 1 to `most`, the exact best way to cut the steps of
    the square `distances` into k Periods of at least `shortest` steps each, found by dynamic
    programming over every possible cut: its cost (`cost_of_groups` of its Periods) and each
    Period's first step. Counts the steps can't hold are left out."""
    size = len(distances)
    costs = _period_costs(distances)
    largest = min(most, size // shortest)
    best = np.full((largest + 1, size + 1), np.inf)
    previous = np.zeros((largest + 1, size + 1), dtype=int)
    best[0, 0] = 0.0
    for count in range(1, largest + 1):
        for end in range(count * shortest, size + 1):
            starts = np.arange((count - 1) * shortest, end - shortest + 1)
            totals = best[count - 1, starts] + costs[starts, end]
            pick = int(np.argmin(totals))
            best[count, end] = totals[pick]
            previous[count, end] = starts[pick]
    by_count = {}
    for count in range(1, largest + 1):
        firsts = []
        end = size
        for left in range(count, 0, -1):
            end = int(previous[left, end])
            firsts.append(end)
        by_count[count] = (float(best[count, size]), sorted(firsts))
    return by_count


def cost_of_groups(distances: np.ndarray, groups: list[np.ndarray]) -> float:
    """How far apart the steps (or days) within `groups` still are, the search's cost: for
    each group, its members' distances to one another in the square `distances`, summed and
    over twice its size, then summed over the groups. Divided by the steps, it is the mean,
    over the steps, of a step's mean distance to the steps of its own group; so one group's
    cost less the groups' cost, over one group's, is how much closer each step lies to its
    own group than to all the steps. The one definition of a Period's (or day group's) cost:
    `_period_costs` holds it for every run of neighbouring steps at once, for the search."""
    return float(sum(distances[np.ix_(group, group)].sum() / (2 * len(group))
                     for group in groups))


def _period_costs(distances: np.ndarray) -> np.ndarray:
    """`costs[a, b]`, `cost_of_groups` of the one Period from step a up to (not including)
    step b, for every a and b at once, from one table of running sums. Infinite where b
    isn't after a."""
    size = len(distances)
    running = np.zeros((size + 1, size + 1))
    running[1:, 1:] = distances.cumsum(axis=0).cumsum(axis=1)
    first = np.arange(size + 1)[:, np.newaxis]
    end = np.arange(size + 1)[np.newaxis, :]
    within = (running.diagonal()[end] - running[first, end] - running[end, first]
              + running.diagonal()[first])
    with np.errstate(invalid="ignore", divide="ignore"):
        costs = within / (2 * (end - first))
    costs[end <= first] = np.inf
    return costs


def elbow_and_runner_up(costs: dict[int, float]) -> tuple[int, int]:
    """The count at the bend of the cost curve, `costs` by count from 1, and the runner-up:
    on the curve scaled to run from 1 to 0, the counts furthest below the straight line from
    its first point to its last. One, when no count lies below the line (the curve never
    bends); a tie goes to the smaller count. Refused for fewer than 3 counts, a curve with no
    room to bend."""
    counts = sorted(costs)
    if len(counts) < 3:
        refuse(f"The bend in a cost curve is read from at least 3 numbers of Periods, and "
               f"this curve has {number_text(len(counts))}.")
    first, last = counts[0], counts[-1]
    drop = costs[first] - costs[last]
    bends = {}
    for count in counts:
        along = (count - first) / (last - first)
        height = 0.0
        if drop > 0:
            height = (costs[count] - costs[last]) / drop
        bends[count] = (1 - along) - height
    ranked = sorted(counts, key=lambda count: (-bends[count], count))
    elbow = ranked[0]
    if bends[elbow] <= BEND_TOLERANCE:
        elbow = first
    runner_up = ranked[0]
    if runner_up == elbow:
        runner_up = ranked[1]
    return elbow, runner_up


def modified_bic_count(by_count: dict[int, tuple[float, list[int]]], size: int) -> int:
    """The count a modified BIC picks, a marker beside the elbow and never the choice: the
    smallest `size * log(cost / first cost) + 3 (k - 1) log(size) + sum of log(length /
    size)` over the Periods, the Gaussian form of BIC with the search's cost for the residual
    sum and Zhang and Siegmund's penalty."""
    first_cost = by_count[1][0]
    scores = {}
    for count, (cost, starts) in by_count.items():
        lengths = np.diff(starts + [size])
        fit = 0.0
        if first_cost > 0:
            with np.errstate(divide="ignore"):
                fit = size * np.log(cost / first_cost)
        penalty = 3 * (count - 1) * np.log(size) + np.sum(np.log(lengths / size))
        scores[count] = fit + penalty
    return min(scores, key=lambda count: (scores[count], count))


def timeline_periods(table: TimeTable) -> TimelinePeriods:
    """The Periods along `table`'s timeline: the exact search for 1 to `MOST_PERIODS`
    Periods of at least `SHORTEST_WEEKS` weeks (7 times as many days at day grain), how many
    at the cost curve's bend, the runner-up, the modified BIC's marker, and the cross-check.
    Refused below three of the shortest Period, too few for the cost curve to show a bend."""
    shortest = shortest_steps(table.grain)
    size = len(table.starts)
    if size < 3 * shortest:
        refuse(f"Finding Periods needs at least {3 * shortest} {table.grain}s with rows, "
               f"three of the shortest Period, so the cost curve can show a bend; this data "
               f"has {number_text(size)}.")
    distances = distances_of(table)
    by_count = best_periods_by_count(distances, shortest, MOST_PERIODS)
    costs = _costs_of(by_count)
    starts = {count: firsts for count, (_, firsts) in by_count.items()}
    count, runner_up = elbow_and_runner_up(costs)
    cross_check = _cross_check_starts(table, count)
    fragile = [start for start in starts[count]
               if np.min(np.abs(np.array(cross_check) - start)) > 1]
    return TimelinePeriods(distances=distances, costs=costs, starts=starts, count=count,
                           runner_up=runner_up,
                           marked_count=modified_bic_count(by_count, size),
                           cross_check=cross_check, fragile=fragile)


def _costs_of(by_count: dict[int, tuple[float, list[int]]]) -> dict[int, float]:
    """The cost of each count's best Periods, by count."""
    return {count: cost for count, (cost, _) in by_count.items()}


def _cross_check_starts(table: TimeTable, count: int) -> list[int]:
    """Each Period's first step when Ward's clustering joins neighbouring steps of `table`
    into `count` groups, from each step's quantiles (over the square root of their number,
    so each measure weighs about as one) and level shares; a missing value takes its
    Predictor's mean over the steps."""
    blocks = [quantiles / np.sqrt(quantiles.shape[1]) for quantiles in table.quantiles.values()]
    blocks += list(table.shares.values())
    values = np.hstack(blocks)
    column_means = np.nanmean(values, axis=0)
    values = np.where(np.isnan(values), column_means, values)
    size = len(values)
    chain = sparse.diags([np.ones(size - 1), np.ones(size - 1)], [-1, 1])
    clustering = AgglomerativeClustering(n_clusters=count, connectivity=chain, linkage="ward")
    labels = clustering.fit_predict(values)
    return [0] + [int(step) for step in np.flatnonzero(np.diff(labels)) + 1]


def recurring_periods(table: TimeTable) -> RecurringPeriods:
    """Periods that recur each year: each full ISO year of the weekly `table` searched on its
    own, and Periods proposed only when at least two full years find the same number of them,
    each boundary within 2 weeks across the years. With two years the note says "seen in both
    years, not tested on a held-out year"; with more, the held-out-year test is one of
    periods' tests."""
    if table.grain != "week":
        refuse("Recurring Periods are found week by week; this search ran day by day.")
    day_numbers = table.starts.astype(np.int64)
    years, weeks = iso_years_and_weeks(day_numbers)
    full_years = [int(year) for year in np.unique(years)
                  if np.sum(years == year) == _weeks_in_iso_year(int(year))]
    if len(full_years) < 2:
        return RecurringPeriods(years=full_years, first_weeks_by_year={}, proposed=False,
                                first_weeks=[],
                                note="Recurring Periods need at least two full years of "
                                     "weeks, and this data has fewer.")
    distances = distances_of(table)
    first_weeks_by_year = {}
    for year in full_years:
        in_year = np.flatnonzero(years == year)
        by_count = best_periods_by_count(distances[np.ix_(in_year, in_year)],
                                         SHORTEST_WEEKS, MOST_PERIODS)
        count, _ = elbow_and_runner_up(_costs_of(by_count))
        first_weeks_by_year[year] = [int(weeks[in_year][step]) for step in by_count[count][1]]
    return _recurring_from(full_years, first_weeks_by_year)


def _recurring_from(years: list[int], first_weeks_by_year: dict[int, list[int]]
                    ) -> RecurringPeriods:
    """The recurring Periods the years' own searches support, or why none."""
    not_proposed = RecurringPeriods(years=years, first_weeks_by_year=first_weeks_by_year,
                                    proposed=False, first_weeks=[], note="")
    counts = {len(first_weeks) for first_weeks in first_weeks_by_year.values()}
    if len(counts) > 1:
        return replace(not_proposed, note="The years found different numbers of Periods.")
    if counts == {1}:
        return replace(not_proposed, note="Each year is one Period.")
    boundaries = np.array(list(first_weeks_by_year.values()))
    if np.any(boundaries.max(axis=0) - boundaries.min(axis=0) > RECURRING_WEEKS_APART):
        return replace(not_proposed, note=(
            f"The years' boundaries are more than {number_text(RECURRING_WEEKS_APART)} weeks "
            "apart."))
    note = f"seen in all {number_text(len(years))} years"
    if len(years) == 2:
        note = SEEN_IN_BOTH_YEARS
    first_weeks = [int(week) for week in np.floor(np.median(boundaries, axis=0))]
    return RecurringPeriods(years=years, first_weeks_by_year=first_weeks_by_year, proposed=True,
                            first_weeks=first_weeks, note=note)


def iso_years_and_weeks(day_numbers: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Each day number's ISO year and week: a week starts on Monday and belongs to the year
    that holds its Thursday, and week 1 is the week that holds the year's first Thursday."""
    thursdays = (mondays_of(day_numbers) + 3).astype("datetime64[D]")
    years = thursdays.astype("datetime64[Y]")
    weeks = (thursdays - years.astype("datetime64[D]")).astype(np.int64) // DAYS_IN_WEEK + 1
    return years.astype(np.int64) + 1970, weeks


def _weeks_in_iso_year(year: int) -> int:
    """52 or 53: the ISO week of 28 December, which always lies in the year's last week."""
    december_28 = np.array([np.datetime64(f"{year}-12-28", "D").astype(np.int64)])
    return int(iso_years_and_weeks(december_28)[1][0])


def day_of_week_groups(table: TimeTable) -> DayGroups:
    """Groups of the days of the week whose Predictors are distributed alike, such as the
    weekend against the weekdays, from the day-grain `table`: each two days' distance is the
    mean of their summed Wasserstein distance over the weeks that hold both, so a Period
    doesn't count as a difference between days; average-linkage clustering groups them into
    1 to 7 groups, and the count is the cost curve's bend. Days with no rows are left out."""
    if table.grain != "day":
        refuse("Day-of-week groups are found day by day; run the search at day grain.")
    day_numbers = table.starts.astype(np.int64)
    weekdays = weekday_of(day_numbers)
    mondays = mondays_of(day_numbers)
    days_seen = [int(day) for day in np.unique(weekdays)]
    if len(days_seen) < 3:
        refuse("Day-of-week groups need rows on at least three days of the week.")
    distances = _day_distances(table, weekdays, mondays, days_seen)
    groups_by_count = {}
    costs = {}
    for count in range(1, len(days_seen) + 1):
        clustering = AgglomerativeClustering(n_clusters=count, metric="precomputed",
                                             linkage="average")
        labels = clustering.fit_predict(distances)
        members = [np.flatnonzero(labels == label) for label in np.unique(labels)]
        costs[count] = cost_of_groups(distances, members)
        named = []
        for group in members:
            named.append([DAY_NAMES[days_seen[day]] for day in group])
        groups_by_count[count] = sorted(named, key=lambda group: DAY_NAMES.index(group[0]))
    count, runner_up = elbow_and_runner_up(costs)
    return DayGroups(days=[DAY_NAMES[day] for day in days_seen], distances=distances,
                     costs=costs, groups_by_count=groups_by_count, count=count,
                     runner_up=runner_up, groups=groups_by_count[count])


def _day_distances(table: TimeTable, weekdays: np.ndarray, mondays: np.ndarray,
                   days_seen: list[int]) -> np.ndarray:
    """How differently each two of `days_seen` are distributed: the mean, over the weeks
    holding both, of the two days' summed Wasserstein distance."""
    distances = np.zeros((len(days_seen), len(days_seen)))
    for first, first_day in enumerate(days_seen):
        for second, second_day in enumerate(days_seen[:first]):
            first_rows = np.flatnonzero(weekdays == first_day)
            second_rows = np.flatnonzero(weekdays == second_day)
            _, in_first, in_second = np.intersect1d(mondays[first_rows], mondays[second_rows],
                                                    return_indices=True)
            paired = _paired_distances(table, first_rows[in_first], second_rows[in_second])
            if len(paired) == 0 or np.isnan(paired).any():
                refuse(f"{DAY_NAMES[first_day]} and {DAY_NAMES[second_day]} share no week "
                       f"with values of the same Predictor, so they can't be compared.")
            distances[first, second] = distances[second, first] = float(paired.mean())
    return distances


def timeline_period_column(dates: pd.Series, table: TimeTable, starts: list[int]
                           ) -> pd.Series:
    """The Period column for a Derived set: each row's timeline Period, from its date, for
    the Periods beginning at the steps `starts` of `table`, such as "Period 2 (2024-02-05
    to 2024-02-25)". Only the dates searched are labelled: a date before the first week or
    after the last, in a week cut short, or missing, is "outside"."""
    step_length = DAYS_IN_WEEK
    if table.grain == "day":
        step_length = 1
    first_days = table.starts[starts].astype(np.int64)
    end = int(table.starts[-1].astype(np.int64)) + step_length - 1
    return _timeline_column(dates, first_days, end)


def _timeline_column(dates: pd.Series, first_days: np.ndarray, end: int) -> pd.Series:
    """Apply the timeline's saved inclusive endpoints to dates."""
    last_days = np.append(first_days[1:] - 1, end)
    labels = [f"Period {number} ({np.datetime64(int(first), 'D')} to "
              f"{np.datetime64(int(last), 'D')})"
              for number, (first, last) in enumerate(zip(first_days, last_days), start=1)]
    days = days_of(dates, _name_of(dates))
    codes = np.searchsorted(first_days, days, side="right") - 1
    codes[(days < first_days[0]) | (days > end)] = len(labels)
    return _label_column(codes, labels, "period")


def recurring_period_column(dates: pd.Series, recurring: RecurringPeriods) -> pd.Series:
    """The Period column for a Derived set from recurring Periods: each row's Period, from
    the ISO week of its date, in any year, such as "Period 2 (weeks 13 to 22)". A missing
    date is "outside". Refused when no recurring Period was proposed."""
    if not recurring.proposed:
        refuse("No recurring Period was proposed, so there is no recurring Period column to "
               "write.")
    return _recurring_column(dates, recurring.first_weeks)


def _recurring_column(dates: pd.Series, first_weeks: list[int]) -> pd.Series:
    """Apply the saved first ISO weeks of a recurring Period column."""
    labels = []
    for number, first in enumerate(first_weeks, start=1):
        last = "the year's end"
        if number < len(first_weeks):
            last = str(first_weeks[number] - 1)
        labels.append(f"Period {number} (weeks {first} to {last})")
    days = days_of(dates, _name_of(dates))
    missing = days == MISSING_DAY
    _, weeks = iso_years_and_weeks(np.where(missing, 0, days))
    codes = np.searchsorted(np.array(first_weeks), weeks, side="right") - 1
    codes[missing] = len(labels)
    return _label_column(codes, labels, "period")


def day_group_column(dates: pd.Series, groups: DayGroups) -> pd.Series:
    """The day-of-week group column for a Derived set: each row's group, from its date's day
    of the week, in any week, such as "Sat, Sun". A day no group holds, or a missing date, is
    "outside"."""
    return _day_group_column(dates, groups.groups)


def _day_group_column(dates: pd.Series, groups: list[list[str]]) -> pd.Series:
    """Apply the saved groups of weekdays."""
    labels = [", ".join(group) for group in groups]
    code_of_day = np.full(len(DAY_NAMES) + 1, len(labels))
    for code, group in enumerate(groups):
        for day in group:
            code_of_day[DAY_NAMES.index(day)] = code
    days = days_of(dates, _name_of(dates))
    weekdays = weekday_of(days)
    weekdays[days == MISSING_DAY] = NO_DAY
    return _label_column(code_of_day[weekdays], labels, "day_group")


def period_column_from_labels(dates: pd.Series, kind: str, labels: list[str]) -> pd.Series:
    """Replay accepted Period labels from a Derived set's copied Run file."""
    try:
        made = _period_column_from_labels(dates, kind, labels)
        if made.cat.categories[:-1].tolist() == labels:
            return made
    except (IndexError, TypeError, ValueError):
        pass
    refuse("Cannot recover the Period boundaries or day groups from the saved labels. "
           "Restore the Derived set's original Run file before predicting.")


def _period_column_from_labels(dates: pd.Series, kind: str, labels: list[str]) -> pd.Series:
    """Recover the parameters that produce the saved labels and apply them."""
    if kind == "timeline":
        ranges = [label.partition(" (")[2].removesuffix(")").split(" to ") for label in labels]
        starts = np.array([first for first, _ in ranges], dtype="datetime64[D]")
        last = np.datetime64(ranges[-1][1], "D")
        return _timeline_column(dates, starts.astype(np.int64), int(last.astype(np.int64)))
    if kind == "recurring":
        weeks = [int(label.partition("(weeks ")[2].split(" to ", 1)[0]) for label in labels]
        return _recurring_column(dates, weeks)
    if kind == "day_group":
        return _day_group_column(dates, [label.split(", ") for label in labels])
    raise ValueError(f"Unknown Period kind {kind}.")


def _name_of(dates: pd.Series) -> str:
    """The name of the column `dates`, for a refusal, or "The date column" when it has none."""
    if dates.name is None:
        return "The date column"
    return str(dates.name)


def _label_column(codes: np.ndarray, labels: list[str], name: str) -> pd.Series:
    """A categorical column named `name` of `labels`, then "outside", from each row's code."""
    categorical = pd.Categorical.from_codes(codes, categories=labels + [OUTSIDE])
    return pd.Series(categorical, name=name)
