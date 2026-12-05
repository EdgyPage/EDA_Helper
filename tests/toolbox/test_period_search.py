"""Finding Periods, `eda_helper/period_search.py`: on synthetic daily rows with Periods the
test plants, the exact search finds them, keeps to its shortest Period and its most Periods,
says how many with a runner-up, finds recurring Periods and a weekend group, labels the Period
column, and never reads a Target."""

from __future__ import annotations

import dataclasses
from collections.abc import Iterator, Mapping

import numpy as np
import pandas as pd
import pytest
from scipy import stats

from eda_helper import period_search
from eda_helper.refusals import Refused

# A Monday, and the first day of ISO year 2024.
FIRST_MONDAY = "2024-01-01"

# Two records stay loose for now: steps_periods sets a search's column_stem, and a
# charts test sets fragile Periods, after each is built.
STILL_CHANGED_AFTER_BUILT = {"PeriodSearch", "TimelinePeriods"}


def _daily_rows(period_weeks: list[int], levels: list[float], seed: int, *,
                rows_per_day: int = 30, weekend_shift: float = 0.0,
                start: str = FIRST_MONDAY) -> pd.DataFrame:
    """Rows on every day from `start`, `rows_per_day` a day, over Periods of `period_weeks`
    weeks each: `volume` drawn near `levels[i]` in Period i (plus `weekend_shift` on Saturdays
    and Sundays), `site` a category whose mix changes with the Period, and `staffing`, a
    Target drawn from nothing the Periods hold."""
    rng = np.random.default_rng(seed)
    days_in_period = [7 * weeks for weeks in period_weeks]
    level_of_day = np.repeat(levels, days_in_period)
    dates = pd.date_range(start, periods=len(level_of_day), freq="D")
    weekend = np.asarray(dates.day_of_week >= 5)
    level_of_row = np.repeat(level_of_day + weekend_shift * weekend, rows_per_day)
    period_of_row = np.repeat(np.repeat(np.arange(len(levels)), days_in_period), rows_per_day)
    rows = len(level_of_row)
    north_share = np.where(period_of_row % 2 == 0, 0.2, 0.8)
    site = np.where(rng.random(rows) < north_share, "north", "south")
    return pd.DataFrame({
        "date": np.repeat(dates.to_numpy(), rows_per_day),
        "volume": rng.normal(level_of_row, 1.0),
        "site": pd.Categorical(site, categories=["north", "south"]),
        "staffing": rng.normal(0.0, 1.0, rows),
    })


def _columns(table: pd.DataFrame) -> dict[str, pd.Series]:
    """`table`'s columns by name, as a Clean dataset opens them."""
    return {name: table[name] for name in table.columns}


PLANTED_WEEKS = [5, 3, 5, 3, 5]
PLANTED_LEVELS = [0.0, 3.0, 1.0, 4.0, 0.5]


@pytest.fixture(scope="module")
def planted() -> pd.DataFrame:
    return _daily_rows(PLANTED_WEEKS, PLANTED_LEVELS, seed=1)


@pytest.fixture(scope="module")
def planted_table(planted: pd.DataFrame) -> period_search.TimeTable:
    return period_search.time_table(_columns(planted), "date", ["volume", "site"])


def test_weeks_start_on_monday_and_each_holds_its_rows(
        planted_table: period_search.TimeTable) -> None:
    starts = pd.DatetimeIndex(planted_table.starts)
    assert planted_table.grain == "week"
    assert len(starts) == sum(PLANTED_WEEKS)
    assert (starts.day_of_week == 0).all()
    assert starts[0] == pd.Timestamp(FIRST_MONDAY)
    assert (planted_table.rows == 7 * 30).all()


def test_partial_weeks_at_the_edges_are_dropped_and_named() -> None:
    # From a Wednesday to a Tuesday: the first and the last week are cut by the data's edges.
    rows = _daily_rows([4], [0.0], seed=2, start="2024-01-03")
    table = period_search.time_table(_columns(rows), "date", ["volume"])
    assert pd.Timestamp(table.starts[0]) == pd.Timestamp("2024-01-08")
    assert [pd.Timestamp(week) for week in table.dropped] == [
        pd.Timestamp("2024-01-01"), pd.Timestamp("2024-01-29")]
    assert len(table.starts) == 3


def test_the_trend_is_kept_in_each_week_s_median_in_the_predictor_s_own_units() -> None:
    rows = _daily_rows([1] * 10, [10.0 * week for week in range(10)], seed=3)
    table = period_search.time_table(_columns(rows), "date", ["volume"])
    assert table.medians["volume"] == pytest.approx(10.0 * np.arange(10), abs=0.3)


def test_the_distance_between_two_weeks_is_the_wasserstein_distance_scipy_gives() -> None:
    rows = _daily_rows([1, 1], [0.0, 1.5], seed=4, rows_per_day=80)
    table = period_search.time_table(_columns(rows), "date", ["volume"])
    distances = period_search.distances_of(table)
    first, second = (rows["volume"].to_numpy()[week * 560:(week + 1) * 560] for week in (0, 1))
    scale = rows["volume"].std(ddof=0)
    expected = stats.wasserstein_distance(first, second) / scale
    assert distances.shape == (2, 2)
    assert distances[0, 0] == 0.0
    assert distances[0, 1] == pytest.approx(expected, rel=0.03)
    assert distances[1, 0] == distances[0, 1]


def test_a_category_s_distance_is_half_the_summed_differences_in_its_shares() -> None:
    dates = pd.to_datetime(["2024-01-01"] * 4 + ["2024-01-08"] * 4)
    site = pd.Categorical(["north"] * 4 + ["north", "south", "south", "south"])
    table = period_search.time_table({"date": pd.Series(dates), "site": pd.Series(site)},
                                     "date", ["site"], grain="day")
    # Shares (1, 0) against (0.25, 0.75): half of 0.75 + 0.75.
    assert period_search.distances_of(table)[0, 1] == pytest.approx(0.75)


def test_a_yes_no_predictor_is_compared_by_its_share_of_yes() -> None:
    dates = pd.to_datetime(["2024-01-01"] * 4 + ["2024-01-02"] * 4)
    late = pd.Series([False, False, False, True] + [True, True, True, False])
    table = period_search.time_table({"date": pd.Series(dates), "late": late}, "date", ["late"],
                                     grain="day")
    assert period_search.distances_of(table)[0, 1] == pytest.approx(0.5)


def test_the_exact_search_finds_planted_3_and_5_week_periods_exactly(
        planted_table: period_search.TimeTable) -> None:
    found = period_search.timeline_periods(planted_table)
    assert found.count == 5
    assert found.starts[5] == [0, 5, 8, 13, 16]


def test_the_runner_up_is_kept_beside_the_count_and_the_marker(
        planted_table: period_search.TimeTable) -> None:
    found = period_search.timeline_periods(planted_table)
    assert found.runner_up != found.count
    assert found.runner_up in found.starts
    assert found.marked_count in found.starts
    assert found.costs[1] > found.costs[5]


def test_the_cross_check_agrees_on_planted_periods(
        planted_table: period_search.TimeTable) -> None:
    found = period_search.timeline_periods(planted_table)
    assert found.cross_check == [0, 5, 8, 13, 16]
    assert found.fragile == []


def test_no_period_is_shorter_than_3_weeks_and_there_are_at_most_8() -> None:
    # Twelve Periods of 3 weeks, and a 1-week spike inside the first: more than 8 to find.
    levels = [0.0, 6.0, 0.0] + [3.0 * (period % 2) for period in range(11)]
    rows = _daily_rows([1, 1, 1] + [3] * 11, levels, seed=5)
    table = period_search.time_table(_columns(rows), "date", ["volume"])
    found = period_search.timeline_periods(table)
    assert max(found.starts) == 8
    for starts in found.starts.values():
        lengths = np.diff(starts + [len(table.starts)])
        assert (lengths >= 3).all()


def test_the_search_runs_on_a_distance_matrix_alone_for_a_re_run_search() -> None:
    # Three blocks of alike steps: the search on the matrix alone finds them.
    blocks = np.repeat([0.0, 5.0, 1.0], [4, 3, 5])
    distances = np.abs(blocks[:, np.newaxis] - blocks[np.newaxis, :])
    by_count = period_search.best_periods_by_count(distances, shortest=3, most=8)
    assert by_count[3][1] == [0, 4, 7]
    assert by_count[3][0] == pytest.approx(0.0)
    assert max(by_count) == 4


def test_a_period_search_on_too_few_weeks_is_refused() -> None:
    rows = _daily_rows([8], [0.0], seed=6)
    table = period_search.time_table(_columns(rows), "date", ["volume"])
    with pytest.raises(Refused, match="at least 9 weeks"):
        period_search.timeline_periods(table)


def test_a_day_grain_search_on_too_few_days_is_refused_in_days() -> None:
    rows = _daily_rows([8], [0.0], seed=6)
    table = period_search.time_table(_columns(rows), "date", ["volume"], grain="day")
    with pytest.raises(Refused, match="at least 63 days"):
        period_search.timeline_periods(table)


def test_the_elbow_of_fewer_than_three_counts_is_refused() -> None:
    with pytest.raises(Refused, match="at least 3"):
        period_search.elbow_and_runner_up({1: 9.0, 2: 1.0})


class _RecordingColumns(Mapping[str, pd.Series]):
    """A Clean dataset's columns that note every column read."""

    def __init__(self, columns: dict[str, pd.Series]) -> None:
        self.columns = columns
        self.read: list[str] = []

    def __getitem__(self, name: str) -> pd.Series:
        self.read.append(name)
        return self.columns[name]

    def __iter__(self) -> Iterator[str]:
        return iter(self.columns)

    def __len__(self) -> int:
        return len(self.columns)


def test_a_target_column_is_never_read(planted: pd.DataFrame) -> None:
    columns = _RecordingColumns(_columns(planted))
    table = period_search.time_table(columns, "date", ["volume", "site"])
    period_search.timeline_periods(table)
    assert "staffing" not in columns.read
    assert set(columns.read) == {"date", "volume", "site"}


def test_a_predictor_that_is_not_a_measure_or_a_category_is_refused(
        planted: pd.DataFrame) -> None:
    columns = _columns(planted) | {"when": planted["date"]}
    with pytest.raises(Refused, match="when"):
        period_search.time_table(columns, "date", ["volume", "when"])


def test_a_grain_other_than_week_or_day_is_refused(planted: pd.DataFrame) -> None:
    with pytest.raises(Refused, match="week"):
        period_search.time_table(_columns(planted), "date", ["volume"], grain="month")


def test_the_timeline_period_column_labels_only_the_dates_searched(
        planted_table: period_search.TimeTable) -> None:
    found = period_search.timeline_periods(planted_table)
    dates = pd.Series(pd.to_datetime(["2023-12-31", "2024-01-01", "2024-02-05 14:30",
                                      "2024-05-26", "2024-05-27", None], format="ISO8601"))
    column = period_search.timeline_period_column(dates, planted_table, found.starts[5])
    assert list(column) == ["outside", "Period 1 (2024-01-01 to 2024-02-04)",
                            "Period 2 (2024-02-05 to 2024-02-25)",
                            "Period 5 (2024-04-22 to 2024-05-26)", "outside", "outside"]
    assert isinstance(column.dtype, pd.CategoricalDtype)


# Two ISO years, 2024 and 2025, each 52 weeks: four Periods a year, the second year's
# boundaries one week later than the first's.
FIRST_YEAR_WEEKS = [12, 10, 15, 15]
SECOND_YEAR_WEEKS = [13, 10, 14, 15]
YEAR_LEVELS = [0.0, 3.0, 1.0, 4.0]


@pytest.fixture(scope="module")
def two_years() -> period_search.TimeTable:
    rows = _daily_rows(FIRST_YEAR_WEEKS + SECOND_YEAR_WEEKS, YEAR_LEVELS * 2, seed=7,
                       rows_per_day=10)
    return period_search.time_table(_columns(rows), "date", ["volume"])


def test_a_recurring_period_seen_in_both_of_two_years_is_proposed_and_labelled(
        two_years: period_search.TimeTable) -> None:
    recurring = period_search.recurring_periods(two_years)
    assert recurring.years == [2024, 2025]
    assert recurring.first_weeks_by_year == {2024: [1, 13, 23, 38], 2025: [1, 14, 24, 38]}
    assert recurring.proposed
    assert recurring.first_weeks == [1, 13, 23, 38]
    assert recurring.note == "seen in both years, not tested on a held-out year"


def test_boundaries_more_than_2_weeks_apart_are_not_proposed() -> None:
    rows = _daily_rows(FIRST_YEAR_WEEKS + [17, 10, 10, 15], YEAR_LEVELS * 2, seed=8,
                       rows_per_day=10)
    table = period_search.time_table(_columns(rows), "date", ["volume"])
    recurring = period_search.recurring_periods(table)
    assert not recurring.proposed
    assert recurring.first_weeks == []
    assert "2 weeks" in recurring.note


def test_a_recurring_period_needs_two_full_years(
        planted_table: period_search.TimeTable) -> None:
    recurring = period_search.recurring_periods(planted_table)
    assert not recurring.proposed
    assert recurring.years == []
    assert "two full years" in recurring.note


def test_the_recurring_period_column_labels_any_date(
        two_years: period_search.TimeTable) -> None:
    recurring = period_search.recurring_periods(two_years)
    # 2031-03-27 is in ISO week 13; 2026-12-31 in week 53, which joins the last Period.
    dates = pd.Series(pd.to_datetime(["2019-01-01", "2031-03-27", "2026-12-31", None]))
    column = period_search.recurring_period_column(dates, recurring)
    assert list(column) == ["Period 1 (weeks 1 to 12)", "Period 2 (weeks 13 to 22)",
                            "Period 4 (weeks 38 to the year's end)", "outside"]


def test_a_recurring_column_is_refused_when_none_was_proposed(
        planted_table: period_search.TimeTable) -> None:
    recurring = period_search.recurring_periods(planted_table)
    with pytest.raises(Refused, match="recurring"):
        period_search.recurring_period_column(pd.Series(pd.to_datetime(["2024-01-01"])),
                                              recurring)


@pytest.fixture(scope="module")
def days() -> period_search.TimeTable:
    rows = _daily_rows([4, 4], [0.0, 2.0], seed=9, weekend_shift=3.0)
    return period_search.time_table(_columns(rows), "date", ["volume", "site"], grain="day")


def test_a_weekend_group_is_found_at_day_grain(days: period_search.TimeTable) -> None:
    groups = period_search.day_of_week_groups(days)
    assert days.grain == "day"
    assert groups.count == 2
    assert groups.groups == [["Mon", "Tue", "Wed", "Thu", "Fri"], ["Sat", "Sun"]]
    assert groups.runner_up != 2
    assert groups.runner_up in groups.groups_by_count


def test_the_day_group_column_labels_any_date_by_its_day(
        days: period_search.TimeTable) -> None:
    groups = period_search.day_of_week_groups(days)
    dates = pd.Series(pd.to_datetime(["2030-06-01", "2030-06-03", None]))
    column = period_search.day_group_column(dates, groups)
    assert list(column) == ["Sat, Sun", "Mon, Tue, Wed, Thu, Fri", "outside"]


def test_day_of_week_groups_need_a_day_grain_table(
        planted_table: period_search.TimeTable) -> None:
    with pytest.raises(Refused, match="day"):
        period_search.day_of_week_groups(planted_table)


def test_recurring_periods_need_a_week_grain_table(days: period_search.TimeTable) -> None:
    with pytest.raises(Refused, match="week"):
        period_search.recurring_periods(days)


def test_the_elbow_is_one_period_when_the_cost_curve_never_bends() -> None:
    count, runner_up = period_search.elbow_and_runner_up({1: 9.0, 2: 6.0, 3: 3.0, 4: 0.0})
    assert count == 1
    assert runner_up == 2


def test_the_elbow_is_the_count_after_which_the_cost_stops_falling() -> None:
    count, runner_up = period_search.elbow_and_runner_up(
        {1: 100.0, 2: 60.0, 3: 10.0, 4: 8.0, 5: 7.0})
    assert count == 3
    assert runner_up == 4


def test_a_cost_of_groups_is_each_group_s_inner_distances_over_twice_its_size() -> None:
    distances = np.array([[0.0, 1.0, 4.0], [1.0, 0.0, 2.0], [4.0, 2.0, 0.0]])
    assert period_search.cost_of_groups(distances, [np.array([0, 1, 2])]) == pytest.approx(
        2 * (1.0 + 4.0 + 2.0) / (2 * 3))
    assert period_search.cost_of_groups(distances, [np.array([0, 1]), np.array([2])]) == (
        pytest.approx(2 * 1.0 / (2 * 2)))


def test_the_search_costs_its_periods_as_cost_of_groups_does() -> None:
    rng = np.random.default_rng(4)
    points = rng.normal(size=(12, 2))
    distances = np.abs(points[:, np.newaxis, 0] - points[np.newaxis, :, 0])
    for cost, starts in period_search.best_periods_by_count(distances, 3, 4).values():
        ends = [*starts[1:], len(distances)]
        periods = [np.arange(start, end) for start, end in zip(starts, ends, strict=True)]
        assert cost == pytest.approx(period_search.cost_of_groups(distances, periods))


def test_days_weekdays_and_mondays_are_read_from_day_numbers() -> None:
    dates = pd.Series(pd.to_datetime(["2024-01-03", None, "2024-01-07"]), name="when")
    days = period_search.days_of(dates, "when")
    assert days[1] == period_search.MISSING_DAY
    dated = days[[0, 2]]
    assert list(period_search.weekday_of(dated)) == [2, 6]
    mondays = period_search.mondays_of(dated).astype("datetime64[D]").astype(str)
    assert list(mondays) == ["2024-01-01", "2024-01-01"]


def test_a_column_that_is_not_dates_has_no_day_numbers() -> None:
    with pytest.raises(Refused, match="isn't a date column"):
        period_search.days_of(pd.Series([1, 2]), "when")


def test_iso_years_and_weeks_follow_the_thursday_rule() -> None:
    days = np.array(["2024-12-30", "2021-01-03"], dtype="datetime64[D]").astype(np.int64)
    years, weeks = period_search.iso_years_and_weeks(days)
    assert list(years) == [2025, 2020]
    assert list(weeks) == [1, 53]


def test_the_shortest_period_is_3_weeks_or_21_days() -> None:
    assert period_search.shortest_steps("week") == 3
    assert period_search.shortest_steps("day") == 21


def test_every_record_here_is_frozen_and_built_by_name() -> None:
    records = [value for value in vars(period_search).values()
               if isinstance(value, type) and dataclasses.is_dataclass(value)
               and value.__module__ == period_search.__name__]
    loose = [record.__name__ for record in records
             if not record.__dataclass_params__.frozen
             or not all(field.kw_only for field in dataclasses.fields(record))]
    assert records
    assert sorted(loose) == sorted(STILL_CHANGED_AFTER_BUILT)
