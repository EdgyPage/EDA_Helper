"""Testing Periods, `eda_helper/period_tests.py`: on synthetic daily rows with Periods the test
plants, and with none, the block permutation test that re-runs the search keeps planted Periods
and falls back to one Period on data with none at about its stated rate; recurring Periods are
tested on a held-out year, and with two years labelled as seen in both, never primary;
day-of-week groups are tested on held-out weeks; effects between Periods carry block-bootstrap
intervals and their in-sample label; each Target is shown per Period afterwards."""

from __future__ import annotations

import dataclasses

import numpy as np
import pandas as pd
import pytest

from eda_helper import intervals, period_search, period_tests, wording
from eda_helper.cache import exact_quantiles
from eda_helper.refusals import Refused
from eda_helper.text import number_text

# A Monday, and the first day of ISO year 2024.
FIRST_MONDAY = "2024-01-01"
# Few rows a day keep the tables quick to build; the weeks still hold 35 rows each.
ROWS_PER_DAY = 5


def _daily_rows(level_of_day: np.ndarray, seed: int, *, weekend_shift: float = 0.0,
                share_of_south: np.ndarray | None = None) -> pd.DataFrame:
    """Rows on every day from `FIRST_MONDAY`, `ROWS_PER_DAY` a day: `volume` drawn near each
    day's level (plus `weekend_shift` on Saturdays and Sundays), `site` a category whose share
    of "south" is each day's `share_of_south` (a fifth when not given), and `staffing`, a
    Target drawn from nothing the Periods hold."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range(FIRST_MONDAY, periods=len(level_of_day), freq="D")
    weekend = np.asarray(dates.day_of_week >= 5)
    level_of_row = np.repeat(level_of_day + weekend_shift * weekend, ROWS_PER_DAY)
    if share_of_south is None:
        share_of_south = np.full(len(level_of_day), 0.2)
    rows = len(level_of_row)
    south = rng.random(rows) < np.repeat(share_of_south, ROWS_PER_DAY)
    return pd.DataFrame({
        "date": np.repeat(dates.to_numpy(), ROWS_PER_DAY),
        "volume": rng.normal(level_of_row, 1.0),
        "site": pd.Categorical(np.where(south, "south", "north"),
                               categories=["north", "south"]),
        "staffing": rng.normal(0.0, 1.0, rows),
    })


def _days_of_periods(period_weeks: list[int], levels: list[float]) -> np.ndarray:
    """Each day's level, Period by Period: `levels[i]` for the `period_weeks[i]` weeks of
    Period i."""
    return np.repeat(np.array(levels, dtype=float), [7 * weeks for weeks in period_weeks])


def _table(rows: pd.DataFrame, predictors: list[str], grain: str = "week"
           ) -> period_search.TimeTable:
    """The time table of `rows`, reading only the date and `predictors`."""
    columns = {name: rows[name] for name in rows.columns}
    return period_search.time_table(columns, "date", predictors, grain=grain)


def _yearly_levels(weeks: int, pattern_years: int) -> np.ndarray:
    """Each day's level over `weeks` weeks from `FIRST_MONDAY`, by its ISO week: 0 in weeks 1
    to 12, 3 in weeks 13 to 30 and 1 from week 31, in the first `pattern_years` ISO years, and
    1 all year after them."""
    dates = pd.date_range(FIRST_MONDAY, periods=7 * weeks, freq="D")
    calendar = dates.isocalendar()
    week = calendar["week"].to_numpy()
    level = np.select([week < 13, week < 31], [0.0, 3.0], 1.0)
    first_year = int(calendar["year"].iloc[0])
    return np.where(calendar["year"].to_numpy() < first_year + pattern_years, level, 1.0)


# --- The block permutation test that re-runs the search ---------------------------------------

PLANTED_WEEKS = [5, 3, 5, 3, 5]
PLANTED_LEVELS = [0.0, 3.0, 1.0, 4.0, 0.5]


@pytest.fixture(scope="module")
def planted_table() -> period_search.TimeTable:
    rows = _daily_rows(_days_of_periods(PLANTED_WEEKS, PLANTED_LEVELS), seed=1)
    return _table(rows, ["volume", "site"])


def test_planted_periods_pass_the_permutation_test_and_are_kept(
        planted_table: period_search.TimeTable) -> None:
    found = period_search.timeline_periods(planted_table)
    tested = period_tests.timeline_test(planted_table, found, seed=7, level=0.95)
    assert found.count == 5
    assert tested.found_count == 5
    assert tested.kept
    assert tested.count == 5
    assert tested.p_value <= 0.05
    assert tested.permutations == period_tests.PERMUTATIONS == 199
    assert len(tested.shuffled_shares) == 199
    assert 0 < tested.share_removed <= 1


def test_on_data_with_no_periods_the_test_falls_back_to_one_period_at_its_stated_rate() -> None:
    # Weeks with no Periods, each drawn alike: the search still finds 3 to 6 Periods, and the
    # test keeps them about 1 time in 20 (21 of 460 such series while it was built, 4.6%).
    # 80 seeds: 4 expected at 1 in 20, 10 or more under 1% likely.
    kept = 0
    found_more_than_one = 0
    for seed in range(80):
        rows = _daily_rows(np.zeros(7 * 40), seed=1000 + seed)
        table = _table(rows, ["volume"])
        found = period_search.timeline_periods(table)
        tested = period_tests.timeline_test(table, found, seed=seed, permutations=99,
                                            level=0.95)
        found_more_than_one += found.count > 1
        kept += tested.kept
        if not tested.kept:
            assert tested.count == 1
    assert found_more_than_one >= 70
    assert kept <= 9


def test_the_whole_search_is_rerun_on_each_shuffle(planted_table: period_search.TimeTable,
                                                   monkeypatch: pytest.MonkeyPatch) -> None:
    found = period_search.timeline_periods(planted_table)
    calls = []
    search = period_search.best_periods_by_count

    def counted_search(distances: np.ndarray, shortest: int, most: int
                       ) -> dict[int, tuple[float, list[int]]]:
        calls.append(len(distances))
        return search(distances, shortest, most)

    monkeypatch.setattr(period_search, "best_periods_by_count", counted_search)
    period_tests.timeline_test(planted_table, found, seed=7, permutations=20, level=0.95)
    assert calls == [len(planted_table.starts)] * 20


def test_the_block_length_comes_from_the_predictors_autocorrelation() -> None:
    rows = _daily_rows(_days_of_periods([6, 6, 6], [0.0, 2.0, 0.0]), seed=3)
    table = _table(rows, ["volume"])
    tested = period_tests.timeline_test(table, period_search.timeline_periods(table), seed=1,
                                        level=0.95)
    assert tested.block_length == intervals.block_length_of(table.medians["volume"])


def test_the_same_seed_gives_the_same_test(planted_table: period_search.TimeTable) -> None:
    found = period_search.timeline_periods(planted_table)
    first = period_tests.timeline_test(planted_table, found, seed=11, permutations=30,
                                       level=0.95)
    second = period_tests.timeline_test(planted_table, found, seed=11, permutations=30,
                                        level=0.95)
    assert first.p_value == second.p_value
    assert np.array_equal(first.shuffled_shares, second.shuffled_shares)


def test_one_period_found_needs_no_test(planted_table: period_search.TimeTable) -> None:
    found = dataclasses.replace(period_search.timeline_periods(planted_table), count=1)
    tested = period_tests.timeline_test(planted_table, found, seed=7, level=0.95)
    assert not tested.kept
    assert tested.count == 1
    assert tested.p_value is None
    assert tested.sentence == ("The search found one Period, so there is nothing to test: the "
                               "data are one Period.")


def test_the_sentence_says_what_was_shuffled_and_what_was_kept(
        planted_table: period_search.TimeTable) -> None:
    found = period_search.timeline_periods(planted_table)
    tested = period_tests.timeline_test(planted_table, found, seed=7, level=0.95)
    as_clear = int(np.sum(tested.shuffled_shares >= tested.share_removed))
    blocks = wording.count_of(tested.block_length, "week")
    median = np.median(tested.shuffled_shares)
    assert tested.sentence == (
        f"With the 5 Periods found, the weeks' mean distance to the weeks of their own Period "
        f"is {number_text(round(100 * tested.share_removed))}% less than to all the weeks "
        f"(distance: how differently their Predictors are distributed). Shuffled in "
        f"blocks of {blocks} (how long neighbouring weeks stay alike in these rows, so the "
        f"length can differ from one search or Segment to another) and searched again, "
        f"{as_clear} of 199 shuffles did as well (the shuffles' median: "
        f"{number_text(round(100 * median))}% less; "
        f"p = {number_text(tested.p_value)}, seed 7), so the 5 Periods are kept.")


def test_periods_not_kept_say_the_data_are_one_period() -> None:
    rows = _daily_rows(np.zeros(7 * 40), seed=1000)
    table = _table(rows, ["volume"])
    tested = period_tests.timeline_test(table, period_search.timeline_periods(table), seed=1,
                                        level=0.95)
    assert not tested.kept
    assert tested.sentence.endswith(
        f"more often than 1 in 20, so the data are taken as one Period, and the "
        f"{wording.count_of(tested.found_count, 'Period')} found are not kept.")


def test_a_level_the_shuffles_cannot_reach_says_so_and_never_claims_the_shuffles_did_as_well(
        planted_table: period_search.TimeTable) -> None:
    # 20 shuffles can't give a p-value below 1 in 21, so at 99% no Period can be kept, however
    # clear: the sentence says why, not that shuffles did as well "more often than 1 in 100".
    found = period_search.timeline_periods(planted_table)
    tested = period_tests.timeline_test(planted_table, found, seed=7, permutations=20,
                                        level=0.99)
    assert not tested.kept
    assert "more often than" not in tested.sentence
    assert tested.sentence.endswith(
        "but 20 shuffles can't show anything rarer than 1 in 21, so at the run's 99% "
        "confidence level no Period can be kept, however clear: set the Objective's confidence "
        "to 95.24% or less to test them. The data are taken as one Period, and the 5 Periods "
        "found are not kept.")


def test_a_week_with_no_value_of_a_predictor_is_left_out_of_the_block_length() -> None:
    rows = _daily_rows(_days_of_periods([6, 6, 6], [0.0, 2.0, 0.0]), seed=12)
    rows["spare"] = rows["volume"].where(rows["date"] >= pd.Timestamp("2024-01-08"))
    table = _table(rows, ["volume", "spare"])
    assert np.isnan(table.medians["spare"][0])
    tested = period_tests.timeline_test(table, period_search.timeline_periods(table), seed=1,
                                        level=0.95)
    assert tested.block_length >= 1


def test_too_few_weeks_to_choose_a_block_length_are_taken_as_one_period() -> None:
    rows = _daily_rows(_days_of_periods([3, 3, 3], [0.0, 4.0, 4.5]), seed=13)
    table = _table(rows, ["volume"])
    found = period_search.timeline_periods(table)
    tested = period_tests.timeline_test(table, found, seed=1, level=0.95)
    assert found.count > 1
    assert not tested.kept
    assert tested.count == 1
    assert tested.block_length is None
    assert tested.sentence == (
        f"The {wording.count_of(found.count, 'Period')} found can't be tested: shuffling in "
        f"blocks needs at least 10 weeks of a Predictor to choose the blocks' length from, and "
        f"this data has 9. So the data are taken as one Period.")


# --- Recurring Periods: a held-out year, and two years seen in both ---------------------------


def test_two_years_of_a_recurring_period_are_seen_in_both_never_tested_never_primary() -> None:
    rows = _daily_rows(_yearly_levels(104, pattern_years=2), seed=4)
    tested = period_tests.recurring_test(_table(rows, ["volume"]), seed=2, level=0.95)
    assert tested.years == [2024, 2025]
    assert tested.proposed
    assert not tested.tested
    assert tested.exploratory_only
    assert tested.held_out_year is None
    assert tested.recurring.first_weeks == [1, 13, 31]
    assert tested.recurring.note == period_search.SEEN_IN_BOTH_YEARS
    assert tested.sentences == [wording.recurring_period_sentence("weeks 1 to 12"),
                                wording.recurring_period_sentence("weeks 13 to 30"),
                                wording.recurring_period_sentence("weeks 31 to the year's end")]


def test_three_years_find_on_two_and_test_the_frozen_boundaries_on_the_third() -> None:
    # ISO years 2024, 2025 and 2026 (53 weeks): 157 weeks from 2024-01-01.
    rows = _daily_rows(_yearly_levels(157, pattern_years=3), seed=5)
    tested = period_tests.recurring_test(_table(rows, ["volume", "site"]), seed=2, level=0.95)
    assert tested.years == [2024, 2025, 2026]
    assert tested.found_on == [2024, 2025]
    assert tested.held_out_year == 2026
    assert tested.tested
    assert tested.proposed
    assert not tested.exploratory_only
    assert tested.recurring.first_weeks == [1, 13, 31]
    assert tested.p_value <= 0.05
    assert tested.sentences[0].startswith(
        "Found on 2024 and 2025, the 3 recurring Periods held on 2026, a year they were not "
        "found on: there, the weeks' mean distance to the weeks of their own Period is "
        f"{number_text(round(100 * tested.share_removed))}% less than to all of 2026's weeks "
        "(distance: how differently their Predictors are distributed), and ")
    # Plain Python values, as an Artifact's JSON holds them.
    flags = [tested.tested, tested.proposed, tested.exploratory_only]
    assert [type(flag) for flag in flags] == [bool, bool, bool]
    numbers = [tested.share_removed, tested.p_value]
    assert [type(number) for number in numbers] == [float, float]
    assert type(tested.block_length) is int
    assert [type(week) for week in tested.held_out_first_weeks] == [int] * 3


def test_held_out_effects_carry_p_values_adjusted_across_predictors() -> None:
    rows = _daily_rows(_yearly_levels(157, pattern_years=3), seed=5)
    tested = period_tests.recurring_test(_table(rows, ["volume", "site"]), seed=2, level=0.95)
    effects = tested.effects
    assert [(effect.predictor, effect.earlier, effect.later) for effect in effects] == [
        ("volume", 1, 2), ("volume", 2, 3), ("site", 1, 2), ("site", 2, 3)]
    raw = [effect.p_value for effect in effects]
    assert [effect.adjusted_p_value for effect in effects] == (
        intervals.benjamini_hochberg_adjusted(raw))
    assert all(effect.label == period_tests.HELD_OUT for effect in effects)
    volume_up = effects[0].effect
    assert volume_up.estimate == pytest.approx(3.0, abs=0.4)
    assert effects[0].p_value <= 0.05


def test_a_pattern_the_held_out_year_lacks_is_not_proposed() -> None:
    rows = _daily_rows(_yearly_levels(157, pattern_years=2), seed=6)
    tested = period_tests.recurring_test(_table(rows, ["volume"]), seed=2, level=0.95)
    assert tested.tested
    assert not tested.proposed
    assert tested.p_value > 0.05
    assert "did not hold on 2026" in tested.sentences[0]
    assert tested.sentences[0].endswith("so no recurring Period is proposed.")


def test_a_held_out_year_whose_own_boundaries_lie_elsewhere_is_not_proposed() -> None:
    # 2026 holds a steady climb, no step: frozen boundaries beat shuffled weeks there, but
    # 2026's own search puts its boundaries more than 2 weeks from them.
    levels = _yearly_levels(157, pattern_years=2)
    dates = pd.date_range(FIRST_MONDAY, periods=len(levels), freq="D")
    in_2026 = np.asarray(dates.isocalendar()["year"] == 2026)
    levels[in_2026] = np.linspace(0.0, 3.0, in_2026.sum())
    tested = period_tests.recurring_test(_table(_daily_rows(levels, seed=14), ["volume"]),
                                         seed=2, level=0.95)
    assert tested.tested
    assert not tested.proposed
    assert tested.held_out_first_weeks != tested.recurring.first_weeks
    assert "2026's own search put its boundaries at weeks" in tested.sentences[0]


def test_fewer_than_two_full_years_propose_no_recurring_period(
        planted_table: period_search.TimeTable) -> None:
    tested = period_tests.recurring_test(planted_table, seed=2, level=0.95)
    assert not tested.proposed
    assert not tested.tested
    assert tested.sentences == ["No recurring Period is proposed. Recurring Periods need at "
                                "least two full years of weeks, and this data has fewer."]


def test_recurring_periods_are_tested_week_by_week() -> None:
    rows = _daily_rows(np.zeros(7 * 30), seed=7)
    with pytest.raises(Refused, match="week by week"):
        period_tests.recurring_test(_table(rows, ["volume"], grain="day"), seed=1, level=0.95)


# --- Day-of-week groups on held-out weeks -----------------------------------------------------


def test_a_weekend_group_found_on_earlier_weeks_holds_on_the_later_weeks() -> None:
    rows = _daily_rows(np.zeros(7 * 20), seed=8, weekend_shift=3.0)
    tested = period_tests.day_groups_test(_table(rows, ["volume"], grain="day"), seed=3,
                                          level=0.95)
    assert tested.found.groups == [["Mon", "Tue", "Wed", "Thu", "Fri"], ["Sat", "Sun"]]
    assert (tested.earlier_weeks, tested.later_weeks) == (10, 10)
    assert tested.tested
    assert tested.holds
    assert tested.p_value <= 0.05
    assert tested.sentence.startswith(
        "Found on the earlier 10 weeks, the day-of-week groups Mon, Tue, Wed, Thu, Fri against "
        "Sat, Sun held on the later 10 weeks: there, the days' mean distance to the days of "
        f"their own group is {number_text(round(100 * tested.share_removed))}% less than to "
        "all the days (distance: how differently their Predictors are distributed), and ")


def test_days_alike_fall_back_to_one_group_at_about_the_stated_rate() -> None:
    # 30 seeds of days with no weekend: 1.5 expected to hold, 5 or more under 2% likely.
    holds = 0
    for seed in range(30):
        rows = _daily_rows(np.zeros(7 * 16), seed=200 + seed)
        tested = period_tests.day_groups_test(_table(rows, ["volume"], grain="day"), seed=seed,
                                              permutations=99, level=0.95)
        holds += tested.holds
    assert holds <= 4


def test_day_of_week_groups_are_tested_day_by_day(
        planted_table: period_search.TimeTable) -> None:
    with pytest.raises(Refused, match="day by day"):
        period_tests.day_groups_test(planted_table, seed=1, level=0.95)


def test_day_of_week_groups_need_four_weeks() -> None:
    rows = _daily_rows(np.zeros(7 * 3), seed=9)
    with pytest.raises(Refused, match="at least 4 weeks"):
        period_tests.day_groups_test(_table(rows, ["volume"], grain="day"), seed=1, level=0.95)


# --- Effects between Periods, in-sample and labelled optimistic -------------------------------


@pytest.fixture(scope="module")
def long_periods() -> period_search.TimeTable:
    period_weeks = [12, 14, 12]
    share = np.repeat([0.2, 0.8, 0.2], [7 * weeks for weeks in period_weeks])
    rows = _daily_rows(_days_of_periods(period_weeks, [0.0, 2.0, 0.5]), seed=10,
                       share_of_south=share)
    return _table(rows, ["volume", "site"])


def test_in_sample_effects_carry_block_bootstrap_intervals_and_are_labelled_optimistic(
        long_periods: period_search.TimeTable) -> None:
    effects = period_tests.in_sample_effects(long_periods, [0, 12, 26], seed=4, level=0.95)
    assert [(effect.predictor, effect.earlier, effect.later) for effect in effects] == [
        ("volume", 1, 2), ("volume", 2, 3), ("site", 1, 2), ("site", 2, 3)]
    assert all(effect.label == period_tests.IN_SAMPLE for effect in effects)
    assert "optimistic" in period_tests.IN_SAMPLE
    volume_up = effects[0].effect
    assert volume_up.measure == "difference in the median of the weekly medians"
    assert volume_up.estimate == pytest.approx(2.0, abs=0.3)
    low, high = volume_up.interval
    assert low < volume_up.estimate < high
    assert not volume_up.standardized
    assert volume_up.n == 26 * 7 * ROWS_PER_DAY
    assert volume_up.interval_method.startswith(
        "block bootstrap of 12 and 14 weeks (each Period resampled within itself), blocks of ")
    assert volume_up.interval_method.endswith("2,000 resamples, seed 4")
    south_up = effects[2].effect
    assert south_up.measure == "difference in the median of the weekly shares of south"
    assert south_up.estimate == pytest.approx(0.6, abs=0.1)
    assert effects[2].p_value is None


def test_in_sample_effects_at_99_percent_draw_5000_resamples_and_widen(
        long_periods: period_search.TimeTable) -> None:
    at_95 = period_tests.in_sample_effects(long_periods, [0, 12, 26], seed=4, level=0.95)
    at_99 = period_tests.in_sample_effects(long_periods, [0, 12, 26], seed=4, level=0.99)
    narrow, wide = at_95[0].effect, at_99[0].effect
    assert wide.interval_method.endswith("5,000 resamples, seed 4")
    assert wide.estimate == narrow.estimate
    assert wide.interval[0] < narrow.interval[0] and narrow.interval[1] < wide.interval[1]


def test_a_period_too_short_for_a_block_length_gets_no_interval(
        planted_table: period_search.TimeTable) -> None:
    effects = period_tests.in_sample_effects(planted_table, [0, 5, 8, 13, 16], seed=4,
                                             level=0.95)
    first = effects[0].effect
    assert np.isnan(first.interval[0]) and np.isnan(first.interval[1])
    assert first.interval_method == ("no interval: a Period under 10 weeks is too short to "
                                     "choose a block length from")
    assert first.estimate == pytest.approx(3.0, abs=0.4)


# --- Each Target per Period, afterwards -------------------------------------------------------


def test_each_target_is_shown_per_period_after_the_periods_were_found(
        long_periods: period_search.TimeTable) -> None:
    rows = _daily_rows(_days_of_periods([12, 14, 12], [0.0, 2.0, 0.5]), seed=10)
    periods = period_search.timeline_period_column(rows["date"], long_periods, [0, 12, 26])
    late = pd.Series(rows["staffing"] > 1.0)
    targets = {"staffing": rows["staffing"], "late": late}
    shown = period_tests.targets_by_period(targets, periods)
    staffing = shown["staffing"]
    assert [part.period for part in staffing] == list(periods.cat.categories)
    first = staffing[0]
    in_first = rows["staffing"].to_numpy()[np.asarray(periods.cat.codes == 0)]
    assert first.rows == len(in_first) == 12 * 7 * ROWS_PER_DAY
    assert first.quantiles == dict(zip(period_tests.TARGET_QUANTILES,
                                       exact_quantiles(in_first,
                                                       list(period_tests.TARGET_QUANTILES)),
                                       strict=True))
    assert first.shares is None
    assert staffing[-1].period == period_search.OUTSIDE and staffing[-1].rows == 0
    assert set(shown["late"][0].shares) == {"False", "True"}
    assert shown["late"][0].shares["True"] == pytest.approx(np.mean(in_first > 1.0))


def test_targets_are_shown_per_period_only_from_a_period_column() -> None:
    with pytest.raises(Refused, match="Period column"):
        period_tests.targets_by_period({"staffing": pd.Series([1.0, 2.0])},
                                       pd.Series(["a", "b"]))


# --- Every sentence passes the banned wording -------------------------------------------------


def test_every_sentence_and_label_passes_the_banned_check(
        planted_table: period_search.TimeTable) -> None:
    found = period_search.timeline_periods(planted_table)
    kept = period_tests.timeline_test(planted_table, found, seed=7, level=0.95)
    null_rows = _daily_rows(np.zeros(7 * 40), seed=1000)
    null_table = _table(null_rows, ["volume"])
    null_found = period_search.timeline_periods(null_table)
    not_kept = period_tests.timeline_test(null_table, null_found, seed=1, level=0.95)
    held = period_tests.recurring_test(
        _table(_daily_rows(_yearly_levels(157, pattern_years=3), seed=5), ["volume"]), seed=2,
        level=0.95)
    days = period_tests.day_groups_test(
        _table(_daily_rows(np.zeros(7 * 20), seed=8, weekend_shift=3.0), ["volume"],
               grain="day"), seed=3, level=0.95)
    texts = [kept.sentence, not_kept.sentence, *held.sentences, days.sentence,
             period_tests.IN_SAMPLE, period_tests.HELD_OUT]
    for text in texts:
        assert wording.banned_phrases_in(text, is_effects=False, inside_conditional=False) == []


def test_every_record_here_is_frozen_and_built_by_name() -> None:
    records = [value for value in vars(period_tests).values()
               if isinstance(value, type) and dataclasses.is_dataclass(value)
               and value.__module__ == period_tests.__name__]
    loose = [record.__name__ for record in records
             if not record.__dataclass_params__.frozen
             or not all(field.kw_only for field in dataclasses.fields(record))]
    assert records
    assert loose == []
