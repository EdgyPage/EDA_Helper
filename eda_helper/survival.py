"""Time to event: Kaplan-Meier curves of how long until an event happens, with the rows not
yet at their event counted as still waiting.

A Target of kind time to event is read into each Unit's follow-up (`durations_of`): the days
from its start to its event, or to the day it was last seen without one (censored), and the
days it entered late, when it started before the data's first date. Every method here reads
those `Durations`, and every per-row input it takes (groups, a Predictor, a risk, Units, a
prediction) is as long as the table, read at the rows `Durations.rows` kept."""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.duration.hazard_regression import PHReg, PHRegResults

from . import intervals
from .refusals import refuse
from .text import number_text, p_value_text
from .wording import count_of, joined_as_list

# The most levels of a category drawn as their own Kaplan-Meier curve.
KAPLAN_MEIER_LEVELS = 8
# The days at which each curve's share without the event is read.
HORIZON_DAYS = (30, 90, 365)
DAY = pd.Timedelta(days=1)
# The largest log a float's e to the power of can hold, about 709.8: past it, a hazard ratio
# is endless.
LARGEST_LOG_RATIO = math.log(sys.float_info.max)
# How every Cox fit, and the shares read from it, takes several events on one day: Efron's way,
# as if they came one after another. Follow-up is in whole days, so days share events.
COX_TIES = "efron"


@dataclass(frozen=True, kw_only=True)
class _FollowUp:
    """Some rows' follow-up: `time`, the days from each start to its event or censoring;
    `event`, whether the event was seen; `entry`, the days of late entry (0 for none)."""
    time: np.ndarray
    event: np.ndarray
    entry: np.ndarray

    def at(self, rows: np.ndarray) -> _FollowUp:
        """The follow-up of `rows`, positions or a mask."""
        return _FollowUp(time=self.time[rows], event=self.event[rows], entry=self.entry[rows])


@dataclass(frozen=True, kw_only=True)
class Durations:
    """Each kept Unit's follow-up: `rows`, its row's position in the table; `time`, the days
    from its start to its event or to its censoring; `event`, whether the event was seen;
    `entry`, the days from its start to the data's first date when it started before it (0
    otherwise). `censored`, `delayed` and `left_out` count the kept rows censored, the kept
    rows that entered late, and the rows left out for a zero, negative or missing time or
    for ending by the data's first date;
    `warnings` say each of these, and the repeats of a Unit left out, in words."""
    rows: np.ndarray
    time: np.ndarray
    event: np.ndarray
    entry: np.ndarray
    censored: int
    delayed: int
    left_out: int
    warnings: list[str]

    @property
    def _follow_up(self) -> _FollowUp:
        return _FollowUp(time=self.time, event=self.event, entry=self.entry)

    def at(self, kept: np.ndarray) -> Durations:
        """The follow-up of the kept Units `kept` (positions or a mask over them) alone, with
        their counts censored and entered late; the rows left out and the warnings stay the
        whole table's."""
        event, entry = self.event[kept], self.entry[kept]
        return Durations(rows=self.rows[kept], time=self.time[kept], event=event, entry=entry,
                         censored=int((~event).sum()), delayed=int((entry > 0).sum()),
                         left_out=self.left_out, warnings=self.warnings)


@dataclass(frozen=True, kw_only=True)
class Curve:
    """One group's Kaplan-Meier curve (`group` None for every row together).

    `time` and `share` are paired steps: from each day in `time` on, `share` of the Units
    are without the event. The first step is day 0 at a share of 1, and the curve steps at
    each day an event was seen. `lower` and `upper` are its log-log band at each step.
    `median` is the days to the event, with `median_interval` (nan where the curve or its
    band never falls to a half). `last_day` is the last day any of the Units was followed (nan
    for a curve read back from its table, which holds no such day)."""
    group: str | None
    time: np.ndarray
    share: np.ndarray
    lower: np.ndarray
    upper: np.ndarray
    median: float
    median_interval: tuple[float, float]
    last_day: float = math.nan

    @property
    def at_horizons(self) -> dict[int, tuple[float, float, float]]:
        """At each of `HORIZON_DAYS`, the share without the event as (share, lower, upper), nan
        past the last day followed (`_share_at`)."""
        return {day: _share_at(self, day) for day in HORIZON_DAYS}


@dataclass(frozen=True, kw_only=True)
class LogRank:
    """The log-rank test across groups: its chi-square `statistic`, on `degrees_of_freedom`
    (one fewer than the groups), and its p-value."""
    statistic: float
    degrees_of_freedom: int
    p_value: float


@dataclass(frozen=True, kw_only=True)
class Estimate:
    """An estimate with its interval, and its two-sided p-value against no difference where
    the method gives one."""
    estimate: float
    interval: tuple[float, float]
    p_value: float | None = None


# --- The data rules ---------------------------------------------------------------------------


def durations_of(table: pd.DataFrame, target: dict[str, str], *,
                 censor_date: str | pd.Timestamp | None = None,
                 first_date: str | pd.Timestamp | None = None,
                 cut: str | pd.Timestamp | None = None,
                 unit: str | None = None) -> Durations:
    """The follow-up of each Unit in `table`, its Target given in one of two forms: `target`
    {"start": column, "end": column} of dates, or {"duration": column, "event": column} of
    days and whether the event was seen.

    With dates, a missing end is censored at `censor_date`, by default the data's latest
    date; a start before `first_date` enters late, at that date, the count warned of (with no
    `first_date`, the earliest start is the first date, so none does); and under a forward
    Split, `cut` censors Training's follow-up at the cut, an end after it and a missing end
    alike. A zero, negative or missing time is
    counted, warned of and left out, as is a row that ended by the first date. With `unit`,
    one row per Unit is kept, its first in the table's order, and the repeats are counted
    in a warning."""
    warnings = []
    repeated = np.zeros(len(table), dtype=bool)
    if unit is not None:
        repeated = table[unit].duplicated().to_numpy()
        if repeated.any():
            warnings.append(f"{count_of(int(repeated.sum()), 'row')} left out as repeats of a "
                            f"{unit} already counted: one row per {unit} is kept, its first "
                            "in the table's order.")
    if "duration" in target:
        if cut is not None:
            refuse("A forward Split's cut censors follow-up given as start and end dates; "
                   "give the Target's start and end columns.")
        time = pd.to_numeric(table[target["duration"]]).to_numpy(dtype=float)
        # A missing event is censored. A Clean dataset opens a yes/no column as a category
        # of True and False, which can't be filled with a value outside it.
        reported = table[target["event"]]
        present = reported.notna().to_numpy()
        event = np.zeros(len(table), dtype=bool)
        event[present] = reported[present].astype(bool).to_numpy()
        entry = np.zeros(len(table))
    else:
        time, event, entry = _follow_up_of_dates(
            table[target["start"]], table[target["end"]], censor_date, first_date, cut)
    has_time = time > entry
    kept = has_time & ~repeated
    left_out = int((~has_time & ~repeated).sum())
    delayed = int((entry[kept] > 0).sum())
    if left_out:
        warnings.append(f"{count_of(left_out, 'row')} left out: each had a zero, negative or "
                        "missing time to the event, or ended by the data's first date.")
    if delayed:
        warnings.append(f"{count_of(delayed, 'row')} started before the data's first date, so "
                        "each is counted from that date on (delayed entry).")
    return Durations(rows=np.flatnonzero(kept), time=time[kept], event=event[kept],
                     entry=entry[kept], censored=int((~event[kept]).sum()), delayed=delayed,
                     left_out=left_out, warnings=warnings)


def _follow_up_of_dates(start_column: pd.Series, end_column: pd.Series,
                        censor_date: str | pd.Timestamp | None,
                        first_date: str | pd.Timestamp | None, cut: str | pd.Timestamp | None
                        ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Each row's days followed, whether its event was seen, and its days of late entry,
    from its start and end dates, by `durations_of`'s rules."""
    start = pd.to_datetime(start_column)
    end = pd.to_datetime(end_column)
    last = (pd.Timestamp(censor_date) if censor_date is not None
            else max(start.max(), end.max()))
    if cut is not None:
        last = min(last, pd.Timestamp(cut))
        end = end.mask(end > last)
    event = end.notna().to_numpy()
    time = ((end.fillna(last) - start) / DAY).to_numpy(dtype=float)
    first = start.min() if first_date is None else pd.Timestamp(first_date)
    entry = np.clip(((first - start) / DAY).to_numpy(dtype=float), 0, None)
    return time, event, np.nan_to_num(entry)


def _kept_values_of(durations: Durations, values: pd.Series | np.ndarray) -> np.ndarray:
    """`values`, one a table row, at the rows `durations` kept."""
    return np.asarray(values)[durations.rows]


def _groups_of(durations: Durations, groups: pd.Series | np.ndarray
               ) -> list[tuple[str, _FollowUp]]:
    """Each of the `KAPLAN_MEIER_LEVELS` largest levels of `groups`, largest first, with its
    rows' follow-up; the smaller levels and missing groups are left out."""
    kept = pd.Series(_kept_values_of(durations, groups))
    levels = kept.value_counts().index[:KAPLAN_MEIER_LEVELS]
    codes = levels.get_indexer(kept)
    order = np.argsort(codes, kind="stable")
    ends = np.cumsum(np.bincount(codes[codes >= 0], minlength=len(levels)))
    start = int((codes < 0).sum())
    parts = []
    for level, end in zip(levels, ends + start, strict=True):
        parts.append((str(level), durations._follow_up.at(order[start:end])))
        start = end
    return parts


def _pair_of(durations: Durations, groups: pd.Series | np.ndarray, of: object,
             against: object) -> tuple[_FollowUp, np.ndarray]:
    """The follow-up of the kept rows in group `of` or `against`, and which of them are in
    `of`."""
    kept = _kept_values_of(durations, groups)
    in_pair = (kept == of) | (kept == against)
    return durations._follow_up.at(in_pair), kept[in_pair] == of


def _wald_interval(estimate: float, error: float, level: float) -> tuple[float, float]:
    """`estimate` less and plus the normal reach at confidence `level` of its standard
    `error`."""
    reach = intervals.normal_reach_of(level) * error
    return estimate - reach, estimate + reach


# --- Kaplan-Meier -----------------------------------------------------------------------------


def _at_risk(follow_up: _FollowUp, days: np.ndarray) -> np.ndarray:
    """How many of these rows were at risk just before each of `days`: entered before it and
    not yet ended."""
    return (np.searchsorted(np.sort(follow_up.entry), days, side="left")
            - np.searchsorted(np.sort(follow_up.time), days, side="left"))


def _risk_table(follow_up: _FollowUp) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Each distinct day an event was seen, how many were at risk just before it, and how
    many events it saw."""
    days, events = np.unique(follow_up.time[follow_up.event], return_counts=True)
    return days, _at_risk(follow_up, days), events


def _curve(group: str | None, follow_up: _FollowUp, level: float) -> Curve:
    """The Kaplan-Meier curve of these rows, with Greenwood's variance on the log-log scale
    for its band (Kalbfleisch and Prentice 2002, sec. 1.4)."""
    days, at_risk, events = _risk_table(follow_up)
    with np.errstate(divide="ignore", invalid="ignore"):
        share = np.cumprod(1 - events / at_risk)
        greenwood = np.cumsum(events / (at_risk * (at_risk - events)))
        spread = intervals.normal_reach_of(level) * np.sqrt(greenwood) / np.abs(np.log(share))
        lower = np.where(share > 0, share ** np.exp(spread), 0.0)
        upper = np.where(share > 0, share ** np.exp(-spread), 0.0)
    days, share, lower, upper = (np.r_[start, values] for start, values in
                                 ((0.0, days), (1.0, share), (1.0, lower), (1.0, upper)))
    return Curve(group=group, time=days, share=share, lower=lower, upper=upper,
                 median=_first_day_at_half(days, share),
                 median_interval=(_first_day_at_half(days, lower),
                                  _first_day_at_half(days, upper)),
                 last_day=float(follow_up.time.max(initial=0.0)))


def _first_day_at_half(days: np.ndarray, share: np.ndarray) -> float:
    """The first day `share` is at a half or below, or nan if it never is."""
    at_half = share <= 0.5
    return float(days[np.argmax(at_half)]) if at_half.any() else math.nan


def _share_at(curve: Curve, day: float) -> tuple[float, float, float]:
    """The curve's share without the event on `day`, and its band: nan past the last day
    followed, where the curve says nothing, unless it had fallen to 0, where it stays."""
    # Not followed, too, where the last day isn't known (nan).
    followed = day <= curve.last_day
    fell_to_zero = curve.share[-1] == 0
    if not followed and not fell_to_zero:
        return (math.nan, math.nan, math.nan)
    step = np.searchsorted(curve.time, day, side="right") - 1
    return (float(curve.share[step]), float(curve.lower[step]), float(curve.upper[step]))


def kaplan_meier_of(durations: Durations, groups: pd.Series | np.ndarray | None = None, *,
                    level: float = 0.95) -> list[Curve]:
    """The Kaplan-Meier curve of each of the `KAPLAN_MEIER_LEVELS` largest levels of
    `groups`, largest first, or one curve of every row when `groups` is None, each with its
    band at confidence `level`. Late entries join the risk set on their entry day."""
    if groups is None:
        return [_curve(None, durations._follow_up, level)]
    return [_curve(group, follow_up, level)
            for group, follow_up in _groups_of(durations, groups)]


# --- Group tests and effect sizes -------------------------------------------------------------


def log_rank_of(durations: Durations, groups: pd.Series | np.ndarray) -> LogRank:
    """The log-rank test that every group drawn by `kaplan_meier_of` has the same hazard
    (Klein and Moeschberger 2003, sec. 7.3)."""
    parts = _groups_of(durations, groups)
    days = np.unique(np.concatenate([part.time[part.event] for _, part in parts]))
    at_risk_by_group = np.empty((len(parts), len(days)))
    observed = np.empty(len(parts))
    events_each_day = np.zeros(len(days))
    for index, (_, part) in enumerate(parts):
        at_risk_by_group[index] = _at_risk(part, days)
        observed[index] = part.event.sum()
        group_days, counts = np.unique(part.time[part.event], return_counts=True)
        events_each_day[np.searchsorted(days, group_days)] += counts
    at_risk = at_risk_by_group.sum(axis=0)
    share_of_risk = at_risk_by_group / at_risk
    weight = events_each_day * (at_risk - events_each_day) / np.maximum(at_risk - 1, 1)
    covariance = np.diag(share_of_risk @ weight) - (share_of_risk * weight) @ share_of_risk.T
    difference = (observed - share_of_risk @ events_each_day)[:-1]
    statistic = float(difference @ np.linalg.solve(covariance[:-1, :-1], difference))
    degrees_of_freedom = len(parts) - 1
    return LogRank(statistic=statistic, degrees_of_freedom=degrees_of_freedom,
                   p_value=float(stats.chi2.sf(statistic, degrees_of_freedom)))


def _cox_fit(follow_up: _FollowUp, values: np.ndarray) -> PHRegResults:
    """The Cox model (statsmodels `PHReg`) of the one term `values` on these rows."""
    return PHReg(follow_up.time, values.astype(float)[:, None],
                 status=follow_up.event.astype(float), ties=COX_TIES,
                 entry=follow_up.entry if follow_up.entry.any() else None).fit()


def _one_term_cox(follow_up: _FollowUp, values: np.ndarray, level: float) -> Estimate:
    """The hazard ratio per one more of `values`, from a Cox model of that one term, with its
    Wald interval at confidence `level` and its p-value."""
    fit = _cox_fit(follow_up, values)
    low, high = _wald_interval(float(fit.params[0]), float(fit.bse[0]), level)
    return Estimate(estimate=ratio_of(float(fit.params[0])),
                    interval=(ratio_of(low), ratio_of(high)), p_value=float(fit.pvalues[0]))


def ratio_of(log_ratio: float) -> float:
    """e to the power of `log_ratio`, endless past the largest number a float holds, where
    `math.exp` would refuse with an overflow."""
    if log_ratio > LARGEST_LOG_RATIO:
        return math.inf
    return math.exp(log_ratio)


def hazard_ratio_of(durations: Durations, groups: pd.Series | np.ndarray, of: object,
                    against: object, *, level: float = 0.95) -> Estimate:
    """How many times as high group `of`'s hazard is as group `against`'s (of's over
    against's), from a one-term Cox model of the two groups' rows, with its interval at
    confidence `level`."""
    follow_up, is_of = _pair_of(durations, groups, of, against)
    return _one_term_cox(follow_up, is_of, level)


def cox_of(durations: Durations, values: pd.Series | np.ndarray, *,
           level: float = 0.95) -> Estimate:
    """The hazard ratio per one more of the number Predictor `values`, from a one-term Cox
    model (statsmodels `PHReg`, Efron's ties) of the rows that have a value, with its
    interval at confidence `level`."""
    kept = _kept_values_of(durations, values).astype(float)
    has_value = ~np.isnan(kept)
    return _one_term_cox(durations._follow_up.at(has_value), kept[has_value], level)


def reference_shares_of(durations: Durations, risk: np.ndarray) -> dict[int, float]:
    """The share without the event at each of `HORIZON_DAYS` of a Unit whose risk is 0, where
    `risk` is each kept Unit's log hazard ratio against it: e to minus the cumulative hazard,
    summed over the event days up to that day, itself among them. nan past the last day any of
    the Units was followed, where the sum can't grow.

    A day's d events leave the Units at risk one after another (Efron 1977): the day adds, for k
    from 0 to d - 1, 1 over the hazard ratios of all followed that day less k/d of those of the
    Units with an event. With one event a day this is Breslow's sum."""
    follow_up = durations._follow_up
    days, _, events = _risk_table(follow_up)
    ratios = np.exp(risk)
    followed = (_total_from(follow_up.time, ratios, days)
                - _total_from(follow_up.entry, ratios, days))
    leaving = np.bincount(np.searchsorted(days, follow_up.time[follow_up.event]),
                          weights=ratios[follow_up.event], minlength=len(days))
    # One place for each event, a day's side by side: the share of that day's gone before it.
    first = np.cumsum(events) - events
    gone = (np.arange(events.sum()) - np.repeat(first, events)) / np.repeat(events, events)
    steps = 1 / (np.repeat(followed, events) - gone * np.repeat(leaving, events))
    hazard = np.r_[0.0, np.cumsum(steps)]
    through = np.r_[0, np.cumsum(events)]
    last_day = follow_up.time.max(initial=0.0)
    return {day: math.exp(-hazard[through[np.searchsorted(days, day, side="right")]])
            if day <= last_day else math.nan for day in HORIZON_DAYS}


def _total_from(values: np.ndarray, weights: np.ndarray, days: np.ndarray) -> np.ndarray:
    """The total weight of the rows whose value is each of `days` or later."""
    order = np.argsort(values, kind="stable")
    totals = np.r_[np.cumsum(weights[order][::-1])[::-1], 0.0]
    return totals[np.searchsorted(values[order], days, side="left")]


def _restricted_mean(follow_up: _FollowUp, horizon: float) -> tuple[float, float]:
    """The area under these rows' Kaplan-Meier curve up to `horizon`, and its variance
    (Klein and Moeschberger 2003, sec. 4.5)."""
    days, at_risk, events = _risk_table(follow_up)
    within = days <= horizon
    days, at_risk, events = days[within], at_risk[within], events[within]
    with np.errstate(divide="ignore", invalid="ignore"):
        share = np.cumprod(1 - events / at_risk)
    areas = np.diff(np.r_[0.0, days, horizon]) * np.r_[1.0, share]
    after = np.cumsum(areas[::-1])[::-1][1:]
    with np.errstate(divide="ignore", invalid="ignore"):
        terms = np.where(after > 0, after ** 2 * events / (at_risk * (at_risk - events)), 0.0)
    return float(areas.sum()), float(terms.sum())


def restricted_mean_of(durations: Durations, *, horizon: float = HORIZON_DAYS[-1],
                       level: float = 0.95) -> Estimate:
    """The restricted mean time to the event up to `horizon` days, by default the last
    horizon: the mean days without the event within that window, with its interval at
    confidence `level`."""
    estimate, variance = _restricted_mean(durations._follow_up, horizon)
    return Estimate(estimate=estimate,
                    interval=_wald_interval(estimate, math.sqrt(variance), level))


def restricted_mean_difference_of(durations: Durations, groups: pd.Series | np.ndarray,
                                  of: object, against: object, *,
                                  horizon: float = HORIZON_DAYS[-1],
                                  level: float = 0.95) -> Estimate:
    """Group `of`'s restricted mean time to the event up to `horizon` days less group
    `against`'s, with its interval at confidence `level` and its p-value."""
    follow_up, is_of = _pair_of(durations, groups, of, against)
    of_mean, of_variance = _restricted_mean(follow_up.at(is_of), horizon)
    against_mean, against_variance = _restricted_mean(follow_up.at(~is_of), horizon)
    estimate = of_mean - against_mean
    error = math.sqrt(of_variance + against_variance)
    return Estimate(estimate=estimate, interval=_wald_interval(estimate, error, level),
                    p_value=float(2 * stats.norm.sf(abs(estimate) / error)))


# --- Concordance, calibration and the proportional-hazards check ------------------------------


def _later_and_lower(values: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """For each position, the total weight of the later positions holding a lower value, for
    each row of `weights` (one whole-number weight a position), in O(n log n), by merging
    halves as a merge sort does:

    1. Line the positions up by value, ties in order of position.
    2. Split the positions in halves by position, from the largest split down to pairs. At
       each split, a position in a left half adds up the weight of its right half's
       positions lined up before it, which are the later positions with a lower value.
    3. Move each half's positions together, keeping their order, ready for the next split:
       a block starts where its first position would, every block before it being full."""
    count = len(values)
    order = np.argsort(values, kind="stable")
    lower_later = np.zeros_like(weights)
    weight_before = np.zeros((len(weights), count + 1), dtype=weights.dtype)
    index = np.arange(count)
    for step in reversed(range(max(count - 1, 0).bit_length())):
        half = 1 << step
        block_start = (order >> (step + 1)) << (step + 1)
        in_right = (order & half) != 0
        in_left = ~in_right
        np.cumsum(weights[:, order] * in_right, axis=1, out=weight_before[:, 1:])
        lower_later[:, order[in_left]] += (weight_before[:, index[in_left]]
                                           - weight_before[:, block_start[in_left]])
        rights_before = np.cumsum(in_right) - in_right - (block_start >> 1)
        destination = np.where(
            in_right, block_start + np.minimum(half, count - block_start) + rights_before,
            index - rights_before)
        order[destination] = order.copy()
    return lower_later


def _block_ends(opens: np.ndarray) -> np.ndarray:
    """For each position, where its block ends (the next block's start), the blocks opening
    where `opens` is true."""
    starts = np.flatnonzero(opens)
    return np.r_[starts[1:], len(opens)][np.cumsum(opens) - 1]


def _changes(values: np.ndarray) -> np.ndarray:
    """Where sorted `values` open a new block of equal values."""
    return np.r_[True, values[1:] != values[:-1]]


def _harrell_c(time: np.ndarray, event: np.ndarray, risk: np.ndarray, weights: np.ndarray,
               entry: np.ndarray | None = None) -> np.ndarray:
    """Harrell's C of `risk` against these rows' follow-up (see `harrell_c`), by ranks, for
    each row of `weights`: a resample's count of each row, or ones for the rows as they are.
    `entry` is the days of each row's late entry, where any entered late."""
    concordant, comparable = _pair_counts_of(time, event, risk, weights * event, weights)
    late = np.zeros(len(time), dtype=bool) if entry is None else entry > 0
    if late.any():
        # A row that entered on an event's day or after wasn't followed that day, so its pair
        # with the event is taken out again: it is found as a row last seen on its entry day.
        unseen = np.zeros_like(weights[:, late])
        not_followed = _pair_counts_of(
            np.r_[time, entry[late]], np.r_[event, np.zeros(late.sum(), dtype=bool)],
            np.r_[risk, risk[late]], np.hstack([weights * event, unseen]),
            np.hstack([np.zeros_like(weights), weights[:, late]]))
        concordant, comparable = concordant - not_followed[0], comparable - not_followed[1]
    with np.errstate(divide="ignore", invalid="ignore"):
        return concordant / comparable


def _pair_counts_of(time: np.ndarray, event: np.ndarray, risk: np.ndarray,
                   event_weights: np.ndarray, later_weights: np.ndarray
                   ) -> tuple[np.ndarray, np.ndarray]:
    """The pairs of an event, counted by `event_weights`, and a row known to have lasted
    longer, counted by `later_weights`: how many the risk puts in order, a tie in risk
    counting half, and how many there are, for each row of the weights.
    In order of time, an event before a row last seen that day, then risk, a later position
    outside the event's own block lasted longer, and one with a lower risk is in order, since
    a later position in the block holds a risk no lower."""
    order = np.lexsort((risk, ~event, time))
    time, event, risk = time[order], event[order], risk[order]
    event_weights, later_weights = event_weights[:, order], later_weights[:, order]
    opens = _changes(time) | _changes(event)
    block = np.cumsum(opens)
    through = np.cumsum(later_weights, axis=1)
    later = through[:, -1:] - through[:, _block_ends(opens) - 1]
    by_risk = np.argsort(risk, kind="stable")
    risk_changes = _changes(risk[by_risk])
    through_by_risk = np.cumsum(later_weights[:, by_risk], axis=1)
    same_risk_later = np.empty_like(later_weights)
    same_risk_later[:, by_risk] = (
        through_by_risk[:, _block_ends(risk_changes) - 1]
        - through_by_risk[:, _block_ends(risk_changes | _changes(block[by_risk])) - 1])
    in_order = (event_weights * (_later_and_lower(risk, later_weights)
                                 + 0.5 * same_risk_later)).sum(axis=1)
    return in_order, (event_weights * later).sum(axis=1)


def harrell_c(durations: Durations, risk: pd.Series | np.ndarray) -> float:
    """Harrell's C of `risk`: each Unit that had the event is paired with every Unit
    followed that day and known to have lasted longer, one last seen that same day among them. C
    is the share of the pairs in which the Unit that had the event had the higher risk, a tie in
    risk counting half (Harrell, Lee and Mark 1996). 1 orders every pair, 0.5 is a coin's
    toss. Counted by ranks, in O(n log n), never pair by pair; nan
    with no pair to compare."""
    every_row_once = np.ones((1, len(durations.time)), dtype=np.int32)
    return float(_harrell_c(durations.time, durations.event,
                            _kept_values_of(durations, risk).astype(float), every_row_once,
                            durations.entry)[0])


def concordance_of(durations: Durations, risk: pd.Series | np.ndarray, *,
                   units: pd.Series | np.ndarray, level: float = 0.95,
                   seed: int = 0) -> Estimate:
    """Harrell's C of `risk`, with its interval at confidence `level` resampling whole
    `units` (`intervals.RESAMPLES` times, seeded)."""
    risk = _kept_values_of(durations, risk).astype(float)
    unit_codes = intervals.unit_codes_of(_kept_values_of(durations, units))

    def statistics(unit_counts: np.ndarray) -> dict[str, np.ndarray]:
        weights = unit_counts[:, unit_codes]
        return {"c": _harrell_c(durations.time, durations.event, risk, weights,
                                durations.entry)}
    estimate, low, high = intervals.estimates_with_unit_intervals_of(
        statistics, unit_codes, seed, level)["c"]
    return Estimate(estimate=estimate, interval=(low, high))


def calibration_of(durations: Durations, predicted: dict[int, pd.Series | np.ndarray], *,
                   level: float = 0.95) -> pd.DataFrame:
    """At each horizon of `predicted` (days, each with every row's predicted share without
    the event by then), the mean prediction against the Kaplan-Meier share observed and its
    band at confidence `level`: a table of `horizon`, `predicted`, `observed`, `lower` and
    `upper`. Past the last day any Unit was followed, nothing was observed (nan)."""
    (curve,) = kaplan_meier_of(durations, level=level)
    rows = [(horizon, float(_kept_values_of(durations, values).mean()),
             *_share_at(curve, horizon))
            for horizon, values in predicted.items()]
    return pd.DataFrame(rows, columns=["horizon", "predicted", "observed", "lower", "upper"])


def proportional_hazards_warning(durations: Durations, values: pd.Series | np.ndarray, *,
                                 level: float = 0.95) -> str | None:
    """A warning when the one-term Cox model of `values` breaks proportional hazards: its
    Schoenfeld residuals trend with the rank of the event's day, by Grambsch and Therneau's
    (1994) test at confidence `level`. None when they don't."""
    fit = _cox_fit(durations._follow_up, _kept_values_of(durations, values))
    residuals = fit.schoenfeld_residuals[:, 0]
    has_residual = ~np.isnan(residuals)
    ranks = stats.rankdata(durations.time[has_residual])
    centred = ranks - ranks.mean()
    statistic = (has_residual.sum() * fit.cov_params()[0, 0]
                 * (centred @ residuals[has_residual]) ** 2 / (centred @ centred))
    p_value = float(stats.chi2.sf(statistic, 1))
    if p_value >= intervals.significance_level_of(level):
        return None
    return ("The hazards may not be proportional: the Schoenfeld residuals trend with time "
            f"({p_value_text(p_value)}), so one hazard ratio may not hold over the whole "
            "follow-up. Read the Kaplan-Meier curves and the restricted mean time to the "
            "event rather than the hazard ratio.")


# --- The sentences ----------------------------------------------------------------------------


def censoring_sentence(censored: int, total: int, *, noun: str, event: str) -> str:
    """How many of `total` `noun` hadn't had the `event` (a past participle, such as
    "churned") by the data's end, in counts."""
    return (f"{number_text(censored)} of {number_text(total)} {noun} hadn't {event} by the "
            "data's end and are counted until then.")


def _whole_percent_text(share: float) -> str:
    """`share` as a whole percentage, without its sign."""
    return number_text(100 * share, decimals=0)


def share_at_horizon_sentence(day: int, groups: list[tuple[str | None, float,
                                                          tuple[float, float]]], *,
                              noun: str, event: str) -> str:
    """The share of `noun` without the `event` at `day`, for each of `groups` (its name, or
    None for every row, its share and its interval), the first stated in full and the rest
    against it, in whole percentages. A group with no share (nan) was followed for fewer days,
    and is said to be."""
    def interval_text(interval: tuple[float, float]) -> str:
        return f"({_whole_percent_text(interval[0])} to {_whole_percent_text(interval[1])})"
    days = f"{number_text(day)} days"
    known = [group for group in groups if not math.isnan(group[1])]
    unknown = [name for name, share, _ in groups if math.isnan(share)]
    sentences = []
    if known:
        (first, share, interval), *others = known
        whose = f"{first}'s {noun}" if first is not None else noun
        sentence = (f"At {days}, {_whole_percent_text(share)}% of {whose} "
                    f"{interval_text(interval)} hadn't {event}")
        if others:
            sentence += ", against " + joined_as_list(
                [f"{_whole_percent_text(share)}% {interval_text(interval)} at {name}"
                 for name, share, interval in others])
        sentences.append(sentence + ".")
    if unknown:
        where = "" if unknown == [None] else f" at {joined_as_list(unknown)}"
        sentences.append(f"The share of {noun}{where} that hadn't {event} by {days} isn't "
                         "known: that is past the last day any of them was followed.")
    return " ".join(sentences)
