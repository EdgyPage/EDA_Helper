"""Time to event's methods, `eda_helper/survival.py`: the data rules that turn a Target of kind
time to event into each Unit's follow-up, Kaplan-Meier by group with log-log bands, the median
and the share without the event at the horizons, the log-rank test, a one-term Cox, the
restricted mean time to the event, Harrell's C with its Unit-resampled interval, calibration at
each horizon, the proportional-hazards warning, and the censoring and share-at-horizon
sentences.

The data rules read small hand-made tables whose answers can be counted by eye. The methods
read synthetic exponential lifetimes with known hazards and independent censoring, so each
estimate is held to theory within its own interval; the log-rank test and the log-log bands
are also held to statsmodels' reference computations, and Harrell's C to a pair-by-pair count.
"""

from __future__ import annotations

import math
from collections.abc import Callable

import numpy as np
import pandas as pd
import pytest
from scipy import stats
from statsmodels.duration.survfunc import SurvfuncRight, survdiff

import scaling
from eda_helper import survival

LEVEL = 0.95
SEED = 7
# Each group's hazard per day: north's median is 200 log 2 days, south's half that.
HAZARDS = {"north": 1 / 200, "south": 1 / 100}
# The censoring hazard per day, and the last day of follow-up for every Unit.
CENSORING_HAZARD = 1 / 800
LAST_DAY = 700


def lifetimes(hazards: np.ndarray, rng: np.random.Generator, *,
              last_day: float = LAST_DAY) -> tuple[np.ndarray, np.ndarray]:
    """Exponential lifetimes at each row's hazard, censored by an independent exponential
    time and at `last_day`: each row's days followed and whether its event was seen."""
    event_days = rng.exponential(1 / hazards)
    censor_days = np.minimum(rng.exponential(1 / CENSORING_HAZARD, len(hazards)), last_day)
    return np.minimum(event_days, censor_days), event_days <= censor_days


def grouped_table(per_group: int = 3000, hazards: dict[str, float] = HAZARDS,
                  seed: int = SEED) -> pd.DataFrame:
    """`per_group` rows of each group in `hazards`, in the duration form: `days`, `ended`
    (1 when the event was seen) and `region`."""
    rng = np.random.default_rng(seed)
    region = np.repeat(list(hazards), per_group)
    days, ended = lifetimes(np.array([hazards[name] for name in region]), rng)
    return pd.DataFrame({"days": days, "ended": ended.astype(int), "region": region})


DURATION_TARGET = {"duration": "days", "event": "ended"}


def durations_of_table(table: pd.DataFrame) -> survival.Durations:
    return survival.durations_of(table, DURATION_TARGET)


def theory_share(hazard: float, day: float) -> float:
    return float(np.exp(-hazard * day))


def theory_restricted_mean(hazard: float, horizon: float) -> float:
    return (1 - np.exp(-hazard * horizon)) / hazard


def curve_named(curves: list[survival.Curve], group: str) -> survival.Curve:
    return next(curve for curve in curves if curve.group == group)


def inside(value: float, interval: tuple[float, float]) -> bool:
    return interval[0] <= value <= interval[1]


# --- The data rules ------------------------------------------------------------------------


def test_a_yes_no_event_as_a_clean_dataset_opens_it_counts_each_row_and_censors_a_gap(
) -> None:
    # A Clean dataset opens a boolean column as a category of True and False, missing values
    # included; a missing event is censored, as in a column of ones and zeros.
    ended = pd.Series([True, False, None, True], dtype=pd.CategoricalDtype([False, True]))
    table = pd.DataFrame({"days": [5.0, 8.0, 3.0, 2.0], "ended": ended})
    durations = durations_of_table(table)
    assert durations.event.tolist() == [True, False, False, True]
    assert durations.censored == 2


def dates(*texts: str | None) -> pd.Series:
    return pd.to_datetime(pd.Series(texts, dtype="object"))


def test_the_start_and_end_form_gives_days_events_and_censors_a_missing_end() -> None:
    table = pd.DataFrame({
        "signup": dates("2024-01-10", "2024-02-01", "2024-03-01", "2024-04-01", "2023-12-01"),
        "churn": dates("2024-03-10", None, "2024-03-01", "2024-03-20", "2024-02-01"),
    })
    durations = survival.durations_of(table, {"start": "signup", "end": "churn"},
                                      censor_date="2024-12-31", first_date="2024-01-01")
    assert list(durations.rows) == [0, 1, 4]
    assert list(durations.time) == [60, 334, 62]
    assert list(durations.event) == [True, False, True]
    assert durations.censored == 1


def test_zero_and_negative_durations_are_counted_left_out_and_warned_of() -> None:
    table = pd.DataFrame({
        "signup": dates("2024-01-10", "2024-03-01", "2024-04-01", "2024-04-02", "2024-05-01"),
        "churn": dates("2024-03-10", "2024-03-01", "2024-03-20", "2024-03-02", "2024-06-01"),
    })
    durations = survival.durations_of(table, {"start": "signup", "end": "churn"},
                                      first_date="2024-01-01")
    assert durations.left_out == 3
    assert list(durations.rows) == [0, 4]
    assert any("3" in warning for warning in durations.warnings)


def test_a_start_before_the_data_s_first_date_enters_late_with_the_count_warned() -> None:
    table = pd.DataFrame({
        "signup": dates("2023-12-01", "2023-11-02", "2024-02-01"),
        "churn": dates("2024-02-01", "2024-01-11", "2024-03-01"),
    })
    durations = survival.durations_of(table, {"start": "signup", "end": "churn"},
                                      first_date="2024-01-01")
    assert durations.delayed == 2
    assert list(durations.entry) == [31, 60, 0]
    assert list(durations.time) == [62, 70, 29]
    assert any("2" in warning for warning in durations.warnings)


def test_a_missing_end_is_censored_at_the_data_s_latest_date_by_default() -> None:
    table = pd.DataFrame({
        "signup": dates("2024-01-01", "2024-01-01", "2024-01-01"),
        "churn": dates("2024-02-01", None, "2024-06-30"),
    })
    durations = survival.durations_of(table, {"start": "signup", "end": "churn"})
    assert list(durations.time) == [31, 181, 181]
    assert list(durations.event) == [True, False, True]


def test_under_a_forward_split_training_s_follow_up_is_censored_at_the_cut() -> None:
    table = pd.DataFrame({
        "signup": dates("2024-01-01", "2024-01-01", "2024-01-01"),
        "churn": dates("2024-05-01", "2024-09-01", None),
    })
    durations = survival.durations_of(table, {"start": "signup", "end": "churn"},
                                      censor_date="2024-12-31", first_date="2024-01-01",
                                      cut="2024-07-01")
    assert list(durations.time) == [121, 182, 182]
    assert list(durations.event) == [True, False, False]
    assert durations.censored == 2


def test_the_duration_and_event_form_leaves_out_non_positive_durations() -> None:
    table = pd.DataFrame({"days": [5.0, 0.0, -3.0, 10.0, 7.0], "ended": [1, 1, 0, 0, 1]})
    durations = durations_of_table(table)
    assert list(durations.rows) == [0, 3, 4]
    assert list(durations.time) == [5, 10, 7]
    assert list(durations.event) == [True, False, True]
    assert list(durations.entry) == [0, 0, 0]
    assert (durations.left_out, durations.censored, durations.delayed) == (2, 1, 0)


def test_one_row_per_unit_is_kept_and_the_repeats_counted_in_a_warning() -> None:
    table = pd.DataFrame({"days": [5.0, 6.0, 7.0, 8.0, 9.0], "ended": [1, 1, 0, 0, 1],
                          "customer": ["a", "a", "a", "a", "b"]})
    durations = survival.durations_of(table, DURATION_TARGET, unit="customer")
    assert len(durations.time) == 2
    assert any("3" in warning for warning in durations.warnings)


# --- Kaplan-Meier --------------------------------------------------------------------------


@pytest.fixture(scope="module")
def grouped() -> pd.DataFrame:
    return grouped_table()


@pytest.fixture(scope="module")
def curves(grouped: pd.DataFrame) -> list[survival.Curve]:
    return survival.kaplan_meier_of(durations_of_table(grouped), grouped["region"], level=LEVEL)


def test_each_group_s_curve_holds_the_theory_share_at_each_horizon(
        curves: list[survival.Curve]) -> None:
    assert sorted(curve.group for curve in curves) == ["north", "south"]
    for curve in curves:
        assert sorted(curve.at_horizons) == list(survival.HORIZON_DAYS)
        for day, (share, lower, upper) in curve.at_horizons.items():
            assert lower <= share <= upper
            assert inside(theory_share(HAZARDS[curve.group], day), (lower, upper)), (
                curve.group, day)


def test_each_group_s_median_and_its_interval_hold_the_theory_median(
        curves: list[survival.Curve]) -> None:
    for curve in curves:
        median = np.log(2) / HAZARDS[curve.group]
        assert inside(median, curve.median_interval), curve.group
        assert inside(curve.median, curve.median_interval)
        assert abs(curve.median - median) < 0.15 * median


def test_the_bands_are_log_log_greenwood_bands_inside_zero_and_one(
        grouped: pd.DataFrame, curves: list[survival.Curve]) -> None:
    north = grouped[grouped["region"] == "north"]
    reference = SurvfuncRight(north["days"].to_numpy(), north["ended"].to_numpy())
    reach = stats.norm.ppf(0.5 + LEVEL / 2)
    curve = curve_named(curves, "north")
    for day in survival.HORIZON_DAYS:
        at = np.searchsorted(reference.surv_times, day, side="right") - 1
        share, error = reference.surv_prob[at], reference.surv_prob_se[at]
        spread = reach * error / (share * abs(np.log(share)))
        expected = (share ** np.exp(spread), share ** np.exp(-spread))
        observed_share, lower, upper = curve.at_horizons[day]
        assert observed_share == pytest.approx(share, rel=1e-9)
        assert (lower, upper) == pytest.approx(expected, rel=1e-6)
    assert np.all((0 <= curve.lower) & (curve.lower <= curve.share))
    assert np.all((curve.share <= curve.upper) & (curve.upper <= 1))


def test_with_no_groups_one_curve_reads_every_unit(grouped: pd.DataFrame) -> None:
    (curve,) = survival.kaplan_meier_of(durations_of_table(grouped))
    assert curve.share[0] <= 1
    assert np.all(np.diff(curve.share) <= 0)


# The weeks of 21 patients' remissions on 6-MP and whether each ended in a relapse, from
# Freireich and others' trial (1963), and the curve that textbooks print for them (Kalbfleisch
# and Prentice 2002, sec. 1.1; Klein and Moeschberger 2003, table 4.1).
REMISSION_WEEKS = (6, 6, 6, 7, 10, 13, 16, 22, 23, 6, 9, 10, 11, 17, 19, 20, 25, 32, 32, 34, 35)
RELAPSES = 9
PUBLISHED_CURVE = {6: 0.857, 7: 0.807, 10: 0.753, 13: 0.690, 16: 0.627, 22: 0.538, 23: 0.448}
# The 21 patients on a placebo, every one of whom relapsed.
PLACEBO_WEEKS = (1, 1, 2, 2, 3, 4, 4, 5, 5, 8, 8, 8, 8, 11, 11, 12, 12, 15, 17, 22, 23)


def test_the_curve_is_the_published_one_of_the_remissions_on_6_mp() -> None:
    table = pd.DataFrame({"days": np.asarray(REMISSION_WEEKS, dtype=float),
                          "ended": np.arange(len(REMISSION_WEEKS)) < RELAPSES})
    (curve,) = survival.kaplan_meier_of(durations_of_table(table))
    shown = dict(zip(curve.time[1:].astype(int), curve.share[1:], strict=True))
    assert shown == pytest.approx(PUBLISHED_CURVE, abs=0.0006)


def followed_to(last_day: float, count: int = 200) -> survival.Durations:
    """`count` Units with a tenth of the events on each of days 10 to 40, the rest censored on
    `last_day`, the last day any was followed."""
    days = np.full(count, last_day)
    days[:count * 4 // 10] = np.repeat([10.0, 20.0, 30.0, 40.0], count // 10)
    return durations_of_table(pd.DataFrame({"days": days, "ended": days <= 40}))


def test_a_horizon_past_the_last_day_followed_has_no_share() -> None:
    """The curve says nothing past the last day any Unit was followed, so nor does a share or a
    band. The last day itself is still read."""
    (short,) = survival.kaplan_meier_of(followed_to(100))
    assert short.at_horizons[30][0] == pytest.approx(0.7)
    assert short.at_horizons[90][0] == pytest.approx(0.6)
    assert np.isnan(short.at_horizons[365]).all(), short.at_horizons[365]
    (just,) = survival.kaplan_meier_of(followed_to(365))
    assert just.at_horizons[365][0] == pytest.approx(0.6)


def test_a_curve_that_fell_to_0_stays_there_past_the_last_day_followed() -> None:
    """Every Unit had the event by day 40, so none is without it on any later day."""
    days = np.repeat([10.0, 20.0, 30.0, 40.0], 5)
    (curve,) = survival.kaplan_meier_of(
        durations_of_table(pd.DataFrame({"days": days, "ended": True})))
    assert curve.at_horizons[30][0] == pytest.approx(0.25)
    assert curve.at_horizons[90] == curve.at_horizons[365] == (0.0, 0.0, 0.0)


def test_at_most_eight_levels_are_drawn_the_largest_kept() -> None:
    sizes = np.arange(12, 0, -1) * 40
    rng = np.random.default_rng(SEED)
    region = np.repeat([f"level {index:02d}" for index in range(12)], sizes)
    days, ended = lifetimes(np.full(len(region), 1 / 150), rng)
    table = pd.DataFrame({"days": days, "ended": ended.astype(int), "region": region})
    curves = survival.kaplan_meier_of(durations_of_table(table), table["region"])
    drawn = {curve.group for curve in curves}
    assert len(curves) <= survival.KAPLAN_MEIER_LEVELS == 8
    assert {f"level {index:02d}" for index in range(7)} <= drawn


def test_late_entry_recovers_the_curve_a_window_on_old_units_would_bias() -> None:
    rng = np.random.default_rng(SEED)
    starts = rng.uniform(-400, 400, 12_000)
    event_days = rng.exponential(200, len(starts))
    seen = starts + event_days >= 0
    starts, event_days = starts[seen], event_days[seen]
    first = pd.Timestamp("2024-01-01")
    table = pd.DataFrame({
        "opened": first + pd.to_timedelta(np.floor(starts), unit="D"),
        "closed": first + pd.to_timedelta(np.floor(starts + event_days) + 1, unit="D"),
    })
    durations = survival.durations_of(table, {"start": "opened", "end": "closed"},
                                      first_date="2024-01-01")
    assert durations.delayed == int((starts < 0).sum())
    (curve,) = survival.kaplan_meier_of(durations)
    assert inside(np.log(2) * 200, curve.median_interval)


# --- Group tests and effect sizes ----------------------------------------------------------


def test_the_log_rank_test_matches_the_reference_and_finds_the_different_hazards(
        grouped: pd.DataFrame) -> None:
    result = survival.log_rank_of(durations_of_table(grouped), grouped["region"])
    statistic, p_value = survdiff(grouped["days"].to_numpy(), grouped["ended"].to_numpy(),
                                  grouped["region"].to_numpy())
    assert result.statistic == pytest.approx(statistic, rel=1e-6)
    # survdiff's p-value is 1 less the chi-square's distribution, which rounds to 0 below
    # about 1e-16; the upper tail itself is held where survdiff's own p-value can't be read.
    assert result.p_value == pytest.approx(p_value, rel=1e-6, abs=1e-12)
    assert result.p_value == pytest.approx(stats.chi2.sf(statistic, 1), rel=1e-9)
    assert result.degrees_of_freedom == 1
    assert result.p_value < 1e-10


def test_the_log_rank_test_finds_nothing_among_equal_hazards() -> None:
    same = grouped_table(1000, {"north": 1 / 150, "south": 1 / 150, "east": 1 / 150})
    result = survival.log_rank_of(durations_of_table(same), same["region"])
    assert result.degrees_of_freedom == 2
    assert result.p_value > 0.01


def test_the_hazard_ratio_between_groups_holds_the_theory_ratio(grouped: pd.DataFrame) -> None:
    ratio = survival.hazard_ratio_of(durations_of_table(grouped), grouped["region"],
                                     "south", "north", level=LEVEL)
    assert inside(2.0, ratio.interval)
    assert inside(ratio.estimate, ratio.interval)
    assert ratio.p_value < 1e-10


def test_a_one_term_cox_on_a_number_holds_the_theory_ratio_per_unit() -> None:
    rng = np.random.default_rng(SEED)
    load = rng.normal(0, 1, 5000)
    days, ended = lifetimes(np.exp(0.5 * load) / 150, rng)
    table = pd.DataFrame({"days": days, "ended": ended.astype(int), "load": load})
    cox = survival.cox_of(durations_of_table(table), table["load"], level=LEVEL)
    assert inside(np.exp(0.5), cox.interval)
    assert inside(cox.estimate, cox.interval)
    assert cox.p_value < 1e-10


def test_the_restricted_mean_up_to_the_last_horizon_holds_theory(grouped: pd.DataFrame) -> None:
    north = grouped[grouped["region"] == "north"].reset_index(drop=True)
    horizon = survival.HORIZON_DAYS[-1]
    restricted = survival.restricted_mean_of(durations_of_table(north), level=LEVEL)
    assert restricted == survival.restricted_mean_of(durations_of_table(north),
                                                     horizon=horizon, level=LEVEL)
    assert inside(theory_restricted_mean(HAZARDS["north"], horizon), restricted.interval)
    assert inside(restricted.estimate, restricted.interval)


def test_the_restricted_mean_difference_holds_theory(grouped: pd.DataFrame) -> None:
    horizon = survival.HORIZON_DAYS[-1]
    difference = survival.restricted_mean_difference_of(
        durations_of_table(grouped), grouped["region"], "south", "north", level=LEVEL)
    expected = (theory_restricted_mean(HAZARDS["south"], horizon)
                - theory_restricted_mean(HAZARDS["north"], horizon))
    assert inside(expected, difference.interval)
    assert difference.estimate < 0


# --- Concordance, calibration and the proportional-hazards check --------------------------


def pairwise_c(time: np.ndarray, event: np.ndarray, risk: np.ndarray,
               entry: np.ndarray | None = None) -> float:
    """Harrell's C counted pair by pair, by the rule of R's survival package: each event is
    compared with each Unit being followed that day (entered before it, at `entry`) that is
    known to have lasted longer, a Unit censored that same day among them. The share in which
    the event's Unit had the higher risk, a tie in risk counting half."""
    entered = np.zeros(len(time)) if entry is None else entry
    concordant = comparable = 0.0
    for first in range(len(time)):
        if not event[first]:
            continue
        later = (time > time[first]) | ((time == time[first]) & ~event)
        later &= entered < time[first]
        comparable += later.sum()
        concordant += ((risk[first] > risk[later]).sum()
                       + 0.5 * (risk[first] == risk[later]).sum())
    return concordant / comparable


def test_harrell_s_c_by_ranks_matches_the_pair_by_pair_count_with_ties_in_risk() -> None:
    rng = np.random.default_rng(SEED)
    risk = np.round(rng.normal(0, 1, 400), 1)
    days, ended = lifetimes(np.exp(risk) / 150, rng)
    table = pd.DataFrame({"days": days, "ended": ended.astype(int)})
    c = survival.harrell_c(durations_of_table(table), risk)
    assert c == pytest.approx(pairwise_c(days, ended, risk), rel=1e-12)


def test_an_event_is_compared_with_a_unit_censored_the_same_day() -> None:
    """The first Unit's event is on day 5, and the second was last seen without it that day, so
    it lasted longer. Two events on one day are still no pair."""
    table = pd.DataFrame({"days": [5.0, 5.0], "ended": [1, 0]})
    assert survival.harrell_c(durations_of_table(table), np.array([1.0, 0.0])) == 1.0
    assert survival.harrell_c(durations_of_table(table), np.array([0.0, 1.0])) == 0.0
    both = durations_of_table(table.assign(ended=1))
    assert math.isnan(survival.harrell_c(both, np.array([1.0, 0.0])))


def test_harrell_s_c_matches_the_pair_by_pair_count_with_many_equal_days() -> None:
    rng = np.random.default_rng(SEED)
    risk = np.round(rng.normal(0, 1, 400), 1)
    days, ended = lifetimes(np.exp(risk) / 150, rng)
    days = np.ceil(days / 50) * 50
    table = pd.DataFrame({"days": days, "ended": ended.astype(int)})
    c = survival.harrell_c(durations_of_table(table), risk)
    assert c == pytest.approx(pairwise_c(days, ended, risk), rel=1e-12)


def test_harrell_s_c_of_the_6_mp_trial_is_the_one_r_prints() -> None:
    """R's `coxph(Surv(time, cens) ~ treat, data = MASS::gehan)` prints a concordance of
    0.69."""
    days = np.asarray([*REMISSION_WEEKS, *PLACEBO_WEEKS], dtype=float)
    ended = np.r_[np.arange(len(REMISSION_WEEKS)) < RELAPSES, np.ones(len(PLACEBO_WEEKS), bool)]
    placebo = np.repeat([0.0, 1.0], [len(REMISSION_WEEKS), len(PLACEBO_WEEKS)])
    c = survival.harrell_c(durations_of_table(pd.DataFrame({"days": days, "ended": ended})),
                           placebo)
    assert c == pytest.approx(pairwise_c(days, ended, placebo), rel=1e-12)
    assert round(c, 2) == 0.69


def late_entries(count: int = 400) -> tuple[survival.Durations, np.ndarray]:
    """The follow-up of about `count` Units, half of which started before the data's first date
    and so entered late, in whole weeks so that days tie, with each table row's risk."""
    rng = np.random.default_rng(SEED)
    risk = np.round(rng.normal(0, 1, count), 1)
    starts = 7 * rng.integers(-60, 60, count)
    lasted = 7 * np.ceil(rng.exponential(200 / np.exp(risk)) / 7)
    first = pd.Timestamp("2024-01-01")
    ends = pd.Series(first + pd.to_timedelta(starts + lasted, unit="D"))
    table = pd.DataFrame({"opened": first + pd.to_timedelta(starts, unit="D"),
                          "closed": ends.where(ends <= first + pd.Timedelta(days=420))})
    return survival.durations_of(table, {"start": "opened", "end": "closed"},
                                 first_date="2024-01-01"), risk


def test_harrell_s_c_compares_an_event_only_with_units_followed_that_day() -> None:
    durations, risk = late_entries()
    assert durations.delayed > 50
    assert durations.censored > 50
    kept = risk[durations.rows]
    expected = pairwise_c(durations.time, durations.event, kept, durations.entry)
    unaware = pairwise_c(durations.time, durations.event, kept)
    assert expected != pytest.approx(unaware, abs=0.002)
    assert survival.harrell_c(durations, risk) == pytest.approx(expected, rel=1e-12)


def test_harrell_s_c_s_interval_reads_the_late_entries_too() -> None:
    """A resample counts each Unit as often as it was drawn, by the estimate's rule."""
    durations, risk = late_entries()
    result = survival.concordance_of(durations, risk, units=np.arange(len(risk)), level=LEVEL,
                                     seed=SEED)
    expected = pairwise_c(durations.time, durations.event, risk[durations.rows],
                          durations.entry)
    assert result.estimate == pytest.approx(expected, rel=1e-12)
    assert inside(expected, result.interval)


def test_a_perfect_risk_scores_one_and_its_reverse_zero() -> None:
    days = np.arange(1.0, 101.0)
    table = pd.DataFrame({"days": days, "ended": np.ones(100, dtype=int)})
    durations = durations_of_table(table)
    assert survival.harrell_c(durations, -days) == 1.0
    assert survival.harrell_c(durations, days) == 0.0


def test_harrell_s_c_and_its_unit_resampled_interval_hold_the_theory_c() -> None:
    per_group = 2000
    rng = np.random.default_rng(SEED)
    higher = np.repeat([1.0, 0.0], per_group)
    days = rng.exponential(1 / np.where(higher == 1, 2 / 150, 1 / 150))
    table = pd.DataFrame({"days": days, "ended": np.ones(len(days), dtype=int)})
    durations = durations_of_table(table)
    across = per_group / (2 * per_group - 1)
    expected = across * 2 / 3 + (1 - across) / 2
    result = survival.concordance_of(durations, higher, units=np.arange(len(days)),
                                     level=LEVEL, seed=SEED)
    assert result.estimate == pytest.approx(survival.harrell_c(durations, higher))
    assert inside(expected, result.interval)
    assert result == survival.concordance_of(durations, higher, units=np.arange(len(days)),
                                             level=LEVEL, seed=SEED)


def test_calibration_at_each_horizon_holds_a_right_prediction_and_misses_a_wrong_one() -> None:
    rng = np.random.default_rng(SEED)
    hazards = rng.uniform(1 / 300, 1 / 80, 6000)
    days, ended = lifetimes(hazards, rng)
    durations = durations_of_table(pd.DataFrame({"days": days, "ended": ended.astype(int)}))
    right = {day: np.exp(-hazards * day) for day in survival.HORIZON_DAYS}
    table = survival.calibration_of(durations, right, level=LEVEL)
    assert list(table["horizon"]) == list(survival.HORIZON_DAYS)
    for row in table.itertuples():
        assert row.predicted == pytest.approx(right[row.horizon].mean())
        assert row.lower <= row.observed <= row.upper
        assert row.lower <= row.predicted <= row.upper, row.horizon
    wrong = {day: np.full(len(days), 0.99) for day in survival.HORIZON_DAYS}
    missed = survival.calibration_of(durations, wrong, level=LEVEL)
    assert not ((missed["lower"] <= 0.99) & (0.99 <= missed["upper"])).any()


def test_calibration_past_the_last_day_followed_keeps_the_prediction_alone() -> None:
    durations = followed_to(100)
    predicted = {day: np.full(len(durations.time), 0.5) for day in survival.HORIZON_DAYS}
    table = survival.calibration_of(durations, predicted).set_index("horizon")
    assert table["predicted"].tolist() == [0.5, 0.5, 0.5]
    seen = table[["observed", "lower", "upper"]]
    assert seen.loc[[30, 90]].notna().all(axis=None)
    assert seen.loc[365].isna().all(), seen


def test_proportional_hazards_raise_no_warning() -> None:
    table = grouped_table(2000, seed=2)
    north = (table["region"] == "north").astype(float)
    assert survival.proportional_hazards_warning(durations_of_table(table), north) is None


def test_crossing_hazards_are_warned_of_from_the_schoenfeld_residuals() -> None:
    rng = np.random.default_rng(SEED)
    early = np.repeat([1.0, 0.0], 2000)
    shapes = np.where(early == 1, 0.5, 3.0)
    event_days = 150 * rng.weibull(shapes)
    censor_days = np.minimum(rng.exponential(1 / CENSORING_HAZARD, len(early)), LAST_DAY)
    table = pd.DataFrame({"days": np.minimum(event_days, censor_days),
                          "ended": (event_days <= censor_days).astype(int)})
    warning = survival.proportional_hazards_warning(durations_of_table(table), early)
    assert warning and "proportional" in warning


# --- The sentences -------------------------------------------------------------------------


def test_censoring_is_stated_in_counts() -> None:
    assert survival.censoring_sentence(1240, 9800, noun="customers", event="churned") == (
        "1,240 of 9,800 customers hadn't churned by the data's end and are counted until then.")


def test_the_share_at_a_horizon_is_stated_for_two_groups_with_intervals() -> None:
    sentence = survival.share_at_horizon_sentence(
        90, [("north", 0.72, (0.70, 0.74)), ("south", 0.65, (0.63, 0.67))],
        noun="customers", event="churned")
    assert sentence == ("At 90 days, 72% of north's customers (70 to 74) hadn't churned, "
                        "against 65% (63 to 67) at south.")


# --- Scaling -------------------------------------------------------------------------------


@pytest.mark.parametrize("groups", [
    [("north", 0.61, (0.58, 0.64)), ("south", math.nan, (math.nan, math.nan))],
    [("south", math.nan, (math.nan, math.nan)), ("north", 0.61, (0.58, 0.64))],
    [("south", math.nan, (math.nan, math.nan))]])
def test_a_group_with_no_share_at_a_horizon_is_said_to_be_followed_for_less(
        groups: list[tuple[str, float, tuple[float, float]]]) -> None:
    sentence = survival.share_at_horizon_sentence(365, groups, noun="customers",
                                                  event="churned")
    assert "nan" not in sentence.lower(), sentence
    assert "south" in sentence and "past the last day" in sentence, sentence
    assert ("61%" in sentence) == (len(groups) == 2), sentence


def rows_table(rows: int, groups: int = 4) -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    region = rng.integers(0, groups, rows)
    days, ended = lifetimes((1 + region) / 400, rng)
    return pd.DataFrame({"days": np.round(days), "ended": ended.astype(int),
                         "region": region.astype(str)})


def curves_job(rows: int, groups: int = 4) -> Callable[[], object]:
    """The data rules, Kaplan-Meier by group and the log-rank test on `rows` rows in
    `groups` groups, the table made before the job is measured."""
    table = rows_table(rows, groups)

    def job() -> object:
        durations = durations_of_table(table)
        return (survival.kaplan_meier_of(durations, table["region"]),
                survival.log_rank_of(durations, table["region"]))
    return job


def concordance_job(rows: int) -> Callable[[], object]:
    """Harrell's C on `rows` rows, the durations and risks made before the job is measured."""
    table = rows_table(rows)
    durations = durations_of_table(table)
    risk = np.random.default_rng(SEED).normal(0, 1, rows)
    return lambda: survival.harrell_c(durations, risk)


def late_concordance_job(rows: int) -> Callable[[], object]:
    """Harrell's C on about `rows` rows, half of them late entries, which it reads twice."""
    durations, risk = late_entries(rows)
    return lambda: survival.harrell_c(durations, risk)


@pytest.mark.slow
@pytest.mark.scaling
def test_harrell_s_c_scales_along_rows() -> None:
    scaling.check_time_scales(concordance_job, scaling.ROWS)


@pytest.mark.slow
@pytest.mark.scaling
def test_harrell_s_c_with_late_entries_scales_along_rows() -> None:
    scaling.check_time_scales(late_concordance_job, scaling.ROWS)


def shares_job(rows: int) -> Callable[[], object]:
    """Cox's reference shares on about `rows` rows, many events a week, half entering late."""
    durations, risk = late_entries(rows)
    return lambda: survival.reference_shares_of(durations, risk[durations.rows])


@pytest.mark.slow
@pytest.mark.scaling
def test_cox_s_shares_scale_along_rows() -> None:
    scaling.check_time_scales(shares_job, scaling.ROWS)


@pytest.mark.slow
@pytest.mark.scaling
def test_the_curves_and_log_rank_scale_along_rows() -> None:
    scaling.check_time_scales(curves_job, scaling.ROWS)


@pytest.mark.slow
@pytest.mark.scaling
def test_the_curves_scale_along_their_count_and_their_peak_stays_flat() -> None:
    def job_at(groups: int) -> Callable[[], object]:
        return curves_job(100_000, groups)
    scaling.check_time_scales(job_at, (4, 8))
    scaling.check_peak_flat(job_at, (4, 8))



def test_a_hazard_ratio_too_large_for_a_float_is_endless() -> None:
    assert survival.ratio_of(800.0) == math.inf
    assert survival.ratio_of(math.log(2.0)) == pytest.approx(2.0)
    assert survival.ratio_of(-800.0) == 0.0
