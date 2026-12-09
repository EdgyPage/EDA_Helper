"""Process capability: how a measure sits within its specification limits.

`capability_of` reads one measure against its stated limits (either may be left out for a
one-sided spec), in the order a person reads them:

1. the observed share outside spec, in percent and parts per million, which needs no shape,
   with an interval resampling whole Units (each row its own Unit when none are given);
2. Pp and Ppk from the overall standard deviation, what the customer got;
3. Cp and Cpk from the spread within weeks (a week is the control charts' subgroup): the
   pooled within-week standard deviation over the constant c4. With no date there are no
   weeks, so only Pp and Ppk.

Each index's interval resamples whole weeks (with no date, whole Units, or rows), and each
resample is read from every week's count, sum and sum of squares alone, so its cost grows
with the weeks, not the rows: rows in one week move together, and an interval that took them
as independent would be falsely narrow. Z.bench is the share the fitted normal puts outside
spec, both tails together, written as the number of standard deviations beyond which one tail
of the standard normal holds that same share; there is no sigma level with a 1.5 shift.

The indices from the normal stand only when the normal's Q-Q correlation is at least
`QQ_CORRELATION_FLOOR`, never by a normality p-value. Otherwise the percentile method reads
the spread as the distance between the 0.135th and 99.865th percentiles: the data's own at
`PERCENTILE_METHOD_VALUES` values or more, else those of the family the distributions suite
ranks best by AIC. Where the weekly I-MR chart flags weeks, the wording warns that the
process shifted.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd
from scipy import stats

from .intervals import (
    estimates_with_unit_intervals_of,
    level_text,
    percentile_interval_of,
    resampled_quantiles_of,
    resamples_of,
    unit_codes_of,
)
from .period_search import mondays_of
from .refusals import refuse
from .suite_control_charts import c4, i_mr_chart
from .suite_distributions import Fit, fit_normal, fits_of
from .text import number_text, percent_text

# The percentile method needs at least this many values to read its tail percentiles.
PERCENTILE_METHOD_VALUES = 10_000
# A normal Q-Q plot's correlation (how straight its points lie) at or above this takes the
# measure as near enough normal for Cpk and Ppk.
QQ_CORRELATION_FLOOR = 0.99
# A value of a capability index many customers ask for, read against each index's interval.
CAPABILITY_BENCHMARK = 1.33

# The share of a normal beyond 3 standard deviations on each side, whose percentiles the
# percentile method reads in place of the mean plus and minus 3 standard deviations.
TAIL_SHARE = 0.00135
# The percentiles the percentile method reads: the low tail, the median and the high tail.
PERCENTILE_PROBABILITIES = [TAIL_SHARE, 0.5, 1 - TAIL_SHARE]
PARTS_PER_MILLION = 1_000_000
# What an index's interval resamples, by the kind of group, as the wording says it.
RESAMPLED = {"week": "whole weeks", "Unit": "whole Units", "row": "rows"}

@dataclass(frozen=True, kw_only=True)
class Estimate:
    """One measure with its interval: `low` and `high` are NaN where none could be drawn."""

    estimate: float
    low: float
    high: float


@dataclass(frozen=True, kw_only=True)
class PercentileMethod:
    """The percentile method's reading: `source` is "data" where the percentiles are the
    data's own, else the family whose percentiles they are; `low_percentile` and
    `high_percentile` the 0.135th and 99.865th; `indices` Pp and Ppk (one-sided, Ppk alone)
    as (USL - LSL) over the distance between them, and each limit's distance from the median
    over the distance from the median to the percentile on its side."""

    source: str
    low_percentile: float
    high_percentile: float
    indices: dict[str, Estimate]


@dataclass(frozen=True, kw_only=True)
class Capability:
    """A measure's capability against its limits: `n` values read; `lower`, `upper` and
    `target` as stated (None where not); `qq_correlation` the normal's Q-Q correlation;
    `indices` the normal indices by name (Pp, Ppk, Cp, Cpk, those the limits and the dates
    allow), empty where the normal doesn't fit; `outside_percent` and `outside_ppm` the
    observed share outside spec; `z_bench` from the overall standard deviation, None where
    the normal doesn't fit; `percentile` the percentile method's reading, None where the
    normal fits; `shifted_weeks` the Mondays (as days since 1970-01-01) of the weeks the
    weekly I-MR chart flags; `lines` the wording, the share outside spec first."""

    n: int
    lower: float | None
    upper: float | None
    target: float | None
    qq_correlation: float
    indices: dict[str, Estimate]
    outside_percent: Estimate
    outside_ppm: Estimate
    z_bench: Estimate | None
    percentile: PercentileMethod | None
    shifted_weeks: list[int]
    lines: list[str]


@dataclass(frozen=True, kw_only=True)
class _Groups:
    """The groups an index's interval resamples whole: weeks, else Units, else rows. `codes`
    is each value's group, from 0; `counts`, `sums` and `squares` each group's count, sum and
    sum of squares of the values less `shift` (the mean), so the sums lose no precision;
    `labels` each group's label (a week's Monday as a day number)."""

    kind: str
    codes: np.ndarray
    labels: np.ndarray
    counts: np.ndarray
    sums: np.ndarray
    squares: np.ndarray
    shift: float


def capability_of(values: np.ndarray, *, lower: float | None = None,
                  upper: float | None = None, target: float | None = None,
                  dates: pd.Series | None = None, units: np.ndarray | None = None,
                  seed: int, level: float) -> Capability:
    """The capability of the measure `values` against its spec limits `lower` and `upper`
    (one may be None for a one-sided spec), with an optional `target` value, which is kept and
    stated but changes no index. `dates` (each row's date) groups the rows into weeks: Cp and
    Cpk read their spread within the weeks, and each index's interval resamples whole weeks.
    `units` (each row's Unit) gives the Units the share outside spec resamples whole. Missing
    values, and with `dates` rows with no date, are left out. Every interval is at confidence
    `level` (a share, as 0.95), from resamples seeded by `seed`. Refused where the limits
    can't be read: none given, or the lower not below the upper."""
    _check_limits(lower, upper)
    measure = np.asarray(values, dtype=np.float64)
    kept = ~np.isnan(measure)
    days = None
    if dates is not None:
        days = pd.Series(dates).to_numpy().astype("datetime64[D]")
        kept &= ~np.isnat(days)
        days = days[kept].astype(np.int64)
    present = measure[kept]
    if len(present) < 2:
        refuse(f"Process capability needs at least 2 values, and these rows hold "
               f"{number_text(len(present))}.")
    unit_keys = None if units is None else np.asarray(units)[kept]
    outside = _outside_share_of(present, lower, upper, unit_keys, seed, level)
    groups = _groups_of(present, days, unit_keys)
    qq_correlation = fit_normal(present).qq_correlation
    indices: dict[str, Estimate] = {}
    z_bench = None
    percentile = None
    if qq_correlation >= QQ_CORRELATION_FLOOR:
        indices, z_bench = _normal_indices_of(groups, lower, upper, seed, level)
    else:
        percentile = _percentile_method_of(present, groups, lower, upper, seed, level)
    shifted = _shifted_weeks_of(groups)
    reading = Capability(
        n=len(present), lower=lower, upper=upper, target=target,
        qq_correlation=qq_correlation, indices=indices, outside_percent=_scaled(outside, 100),
        outside_ppm=_scaled(outside, PARTS_PER_MILLION), z_bench=z_bench,
        percentile=percentile, shifted_weeks=shifted, lines=[])
    return replace(reading, lines=_lines_of(reading, groups, unit_keys is not None, level))


def _check_limits(lower: float | None, upper: float | None) -> None:
    """Refuse limits that can't be read: neither given, or the lower not below the upper."""
    if lower is None and upper is None:
        refuse("Process capability needs at least one spec limit, the lower or the upper; "
               "give the limits as capability:<column>:<lower>:<upper>, leaving one empty for "
               "a one-sided spec.")
    if lower is not None and upper is not None and not lower < upper:
        refuse(f"The lower spec limit, {number_text(lower)}, must be below the upper limit, "
               f"{number_text(upper)}.")


def _outside_share_of(present: np.ndarray, lower: float | None, upper: float | None,
                      units: np.ndarray | None, seed: int, level: float) -> Estimate:
    """The share of values outside spec, with its interval resampling whole Units, each read
    from its count of rows and of rows outside. With no Units each row is its own, and the
    count outside in a resample of rows is binomial, so it is drawn as one."""
    is_outside = np.zeros(len(present), dtype=bool)
    if lower is not None:
        is_outside |= present < lower
    if upper is not None:
        is_outside |= present > upper
    share = float(is_outside.mean())
    if units is None:
        rng = np.random.default_rng(seed)
        drawn = rng.binomial(len(present), share, resamples_of(level)) / len(present)
        low, high = percentile_interval_of(drawn, level)
        return Estimate(estimate=share, low=low, high=high)
    codes = unit_codes_of(units)
    rows = np.bincount(codes).astype(np.float64)
    outside_rows = np.bincount(codes, weights=is_outside.astype(np.float64))

    def statistics(unit_counts: np.ndarray) -> dict[str, np.ndarray]:
        return {"share": (unit_counts @ outside_rows) / (unit_counts @ rows)}

    estimate, low, high = estimates_with_unit_intervals_of(
        statistics, np.arange(len(rows)), seed, level)["share"]
    return Estimate(estimate=estimate, low=low, high=high)


def _groups_of(present: np.ndarray, days: np.ndarray | None,
               units: np.ndarray | None) -> _Groups:
    """The groups the indices' intervals resample whole: the weeks (starting Monday) where
    there are dates, else the Units, else each row its own."""
    if days is not None:
        labels, codes = np.unique(mondays_of(days), return_inverse=True)
        kind = "week"
    elif units is not None:
        codes = unit_codes_of(units)
        labels = np.arange(int(codes.max()) + 1)
        kind = "Unit"
    else:
        codes = np.arange(len(present))
        labels = codes
        kind = "row"
    shift = float(present.mean())
    centred = present - shift
    return _Groups(kind=kind, codes=codes, labels=labels,
                   counts=np.bincount(codes).astype(np.float64),
                   sums=np.bincount(codes, weights=centred),
                   squares=np.bincount(codes, weights=centred**2), shift=shift)


def _normal_indices_of(groups: _Groups, lower: float | None, upper: float | None, seed: int,
                       level: float) -> tuple[dict[str, Estimate], Estimate]:
    """Pp and Ppk, and with weeks Cp and Cpk, each with its interval resampling whole
    groups, and Z.bench: every resample read from the groups' counts, sums and sums of
    squares alone."""
    within_squares = groups.squares - groups.sums**2 / groups.counts
    within_freedom = groups.counts - 1
    with_within = groups.kind == "week" and within_freedom.sum() >= 1

    def statistics(group_counts: np.ndarray) -> dict[str, np.ndarray]:
        count = group_counts @ groups.counts
        total = group_counts @ groups.sums
        with np.errstate(divide="ignore", invalid="ignore"):
            mean = total / count + groups.shift
            overall = np.sqrt((group_counts @ groups.squares - total**2 / count) / (count - 1))
            measured = _indices_from(mean, 3 * overall, 3 * overall, lower, upper, "P")
            measured["Z.bench"] = _z_bench_of(mean, overall, lower, upper)
            if with_within:
                freedom = group_counts @ within_freedom
                within = np.sqrt((group_counts @ within_squares) / freedom) / _c4_of(freedom)
                measured |= _indices_from(mean, 3 * within, 3 * within, lower, upper, "C")
        return measured

    intervals = estimates_with_unit_intervals_of(statistics, np.arange(len(groups.counts)),
                                                 seed, level)
    estimates = {name: Estimate(estimate=estimate, low=low, high=high)
                 for name, (estimate, low, high) in intervals.items()}
    z_bench = estimates.pop("Z.bench")
    return estimates, z_bench


def _c4_of(freedom: np.ndarray) -> np.ndarray:
    """c4 of each resample's pooled degrees of freedom plus 1, NaN where there are none:
    worked once for each distinct count, as resamples share their counts."""
    distinct, position = np.unique(freedom, return_inverse=True)
    bias = np.array([c4(int(each) + 1) if each >= 1 else math.nan for each in distinct])
    return bias[position]


def _indices_from(centre: np.ndarray, half_below: np.ndarray, half_above: np.ndarray,
                  lower: float | None, upper: float | None, letter: str
                  ) -> dict[str, np.ndarray]:
    """The indices named with `letter` ("P" or "C"): the distance between the limits over the
    whole spread, and the nearer limit's distance from `centre` over the half spread on its
    side, `half_below` or `half_above`: 3 standard deviations each for the normal indices, the
    distance from the median to each tail percentile for the percentile method. One-sided,
    only the k index, from the limit given."""
    sides = []
    if upper is not None:
        sides.append((upper - centre) / half_above)
    if lower is not None:
        sides.append((centre - lower) / half_below)
    indices = {f"{letter}pk": np.minimum.reduce(sides)}
    if lower is not None and upper is not None:
        indices = {f"{letter}p": (upper - lower) / (half_below + half_above), **indices}
    return indices


def _z_bench_of(mean: np.ndarray, overall: np.ndarray, lower: float | None,
                upper: float | None) -> np.ndarray:
    """Z.bench: the standard normal's point beyond which lies the share the fitted normal
    puts outside spec, both tails together."""
    beyond = np.zeros_like(mean)
    if lower is not None:
        beyond = beyond + stats.norm.cdf((lower - mean) / overall)
    if upper is not None:
        beyond = beyond + stats.norm.sf((upper - mean) / overall)
    return stats.norm.isf(beyond)


def _percentile_method_of(present: np.ndarray, groups: _Groups, lower: float | None,
                          upper: float | None, seed: int, level: float) -> PercentileMethod:
    """The percentile method's indices. At `PERCENTILE_METHOD_VALUES` values or more the
    percentiles are the data's, and each index's interval resamples whole groups, each value
    weighted by the times its group was drawn: found by `_few_group_quantiles_of` where the
    groups are few beside the rows, else by `resampled_quantiles_of`, whose cost grows with
    the rows. Below that they are the best continuous fit's by AIC, with no interval:
    refitting the family on every resample would cost a fit each."""
    if len(present) >= PERCENTILE_METHOD_VALUES:
        few_groups = len(groups.counts) * math.log2(len(present)) ** 2 <= len(present)
        quantiles_of = (_few_group_quantiles_of(present, groups.codes) if few_groups
                        else None)

        def statistics(group_counts: np.ndarray) -> dict[str, np.ndarray]:
            if quantiles_of is None:
                low_tail, median, high_tail = resampled_quantiles_of(
                    present, groups.codes, group_counts, PERCENTILE_PROBABILITIES)
            else:
                low_tail, median, high_tail = quantiles_of(group_counts)
            return _indices_from(median, median - low_tail, high_tail - median, lower, upper,
                                 "P")

        intervals = estimates_with_unit_intervals_of(statistics, groups.codes, seed, level)
        low_tail, _, high_tail = np.quantile(present, PERCENTILE_PROBABILITIES)
        return PercentileMethod(
            source="data", low_percentile=float(low_tail), high_percentile=float(high_tail),
            indices={name: Estimate(estimate=estimate, low=low, high=high)
                     for name, (estimate, low, high) in intervals.items()})
    best = _best_fit_of(present, seed)
    low_tail, median, high_tail = _percentiles_of(best, PERCENTILE_PROBABILITIES)
    indices = _indices_from(np.array([median]), np.array([median - low_tail]),
                            np.array([high_tail - median]), lower, upper, "P")
    return PercentileMethod(
        source=best.distribution, low_percentile=float(low_tail),
        high_percentile=float(high_tail),
        indices={name: Estimate(estimate=float(value[0]), low=math.nan, high=math.nan)
                 for name, value in indices.items()})


def _few_group_quantiles_of(values: np.ndarray, codes: np.ndarray
                            ) -> Callable[[np.ndarray], list[np.ndarray]]:
    """What `resampled_quantiles_of` gives at `PERCENTILE_PROBABILITIES`, each value taken as
    many times as its group (`codes`, from 0) was drawn, at a cost per resample that grows
    with the groups, not the rows. Each value's rank among all of them is keyed by its group,
    so one sorted search counts a group's values up to a rank; the value at a resample's
    position is the first rank whose drawn count reaches it, found by halving the ranks."""
    size = len(values)
    order = np.argsort(values, kind="stable")
    sorted_values = values[order]
    rank = np.empty(size, dtype=np.int64)
    rank[order] = np.arange(size)
    keys = np.sort(codes.astype(np.int64) * size + rank)
    group_sizes = np.bincount(codes)
    group_offsets = np.arange(len(group_sizes), dtype=np.int64) * size
    group_starts = np.cumsum(group_sizes) - group_sizes
    steps = max(1, math.ceil(math.log2(size)))

    def value_at(group_counts: np.ndarray, position: np.ndarray) -> np.ndarray:
        """Each resample's value at its own `position` (from 0) among its drawn values."""
        low = np.zeros(len(position), dtype=np.int64)
        high = np.full(len(position), size - 1, dtype=np.int64)
        for _ in range(steps):
            middle = (low + high) // 2
            up_to = np.searchsorted(keys, group_offsets + middle[:, np.newaxis], side="right")
            drawn = np.einsum("rg,rg->r", up_to - group_starts, group_counts)
            reached = drawn > position
            high = np.where(reached, middle, high)
            low = np.where(reached, low, middle + 1)
        return sorted_values[low]

    def quantiles_of(group_counts: np.ndarray) -> list[np.ndarray]:
        counts = np.asarray(group_counts, dtype=np.int64)
        totals = counts @ group_sizes
        quantiles = []
        for probability in PERCENTILE_PROBABILITIES:
            position = (totals - 1) * probability
            below = np.floor(position).astype(np.int64)
            above = np.minimum(below + 1, totals - 1)
            at_below = value_at(counts, below)
            at_above = value_at(counts, above)
            quantiles.append(at_below + (at_above - at_below) * (position - below))
        return quantiles

    return quantiles_of


def _best_fit_of(present: np.ndarray, seed: int) -> Fit:
    """The continuous family the distributions suite's fits rank first by AIC on these
    values."""
    fits = fits_of(present, "numeric", seed)
    return next(fit for fit in fits.fits
                if not fit.discrete and fits.aic_ranks[fit.distribution] == 1)


def _percentiles_of(fit: Fit, probabilities: list[float]) -> np.ndarray:
    """The continuous family of `fit`'s percentiles at each of `probabilities`, from its
    fitted parameters by the names the distributions suite gives them."""
    parameters = fit.parameters
    if fit.distribution == "normal":
        shape = stats.norm(parameters["mean"], parameters["standard deviation"])
    elif fit.distribution == "lognormal":
        shape = stats.lognorm(parameters["standard deviation of the log"],
                              scale=math.exp(parameters["mean of the log"]))
    elif fit.distribution == "gamma":
        shape = stats.gamma(parameters["shape"], scale=parameters["scale"])
    elif fit.distribution == "weibull":
        shape = stats.weibull_min(parameters["shape"], scale=parameters["scale"])
    elif fit.distribution == "exponential":
        shape = stats.expon(scale=parameters["scale"])
    else:
        shape = stats.beta(parameters["a"], parameters["b"])
    return np.asarray(shape.ppf(probabilities), dtype=np.float64)


def _shifted_weeks_of(groups: _Groups) -> list[int]:
    """The weeks the I-MR chart of the weekly means flags, as their Mondays' day numbers:
    none without weeks, with fewer than 2, or where every week's mean is the same."""
    if groups.kind != "week" or len(groups.labels) < 2:
        return []
    means = groups.sums / groups.counts + groups.shift
    if np.ptp(means) == 0:
        return []
    location = i_mr_chart(means, groups.labels, []).panels[0]
    flagged = np.unique(np.concatenate([np.asarray(positions, dtype=np.int64)
                                        for positions in location.signals.values()]))
    return [int(label) for label in groups.labels[flagged]]


def _scaled(estimate: Estimate, factor: float) -> Estimate:
    """`estimate` and its interval times `factor`, as a share is read in percent or ppm."""
    return Estimate(estimate=estimate.estimate * factor, low=estimate.low * factor,
                    high=estimate.high * factor)


def _interval_text(estimate: Estimate, level: float, *, percent: bool = False) -> str:
    """An estimate with its interval, as the wording gives each."""
    ends = [estimate.estimate, estimate.low, estimate.high]
    if percent:
        shown, low, high = [percent_text(end / 100) for end in ends]
    else:
        shown, low, high = [number_text(end) for end in ends]
    if math.isnan(estimate.low):
        return f"{shown} (no interval could be drawn)"
    return f"{shown} ({level_text(level)} interval {low} to {high})"


def _weeks_text(reading: Capability) -> str:
    """The flagged weeks by their Mondays' dates, the first five and a count of the rest."""
    shown = [f"the week of {np.datetime64(day, 'D')}" for day in reading.shifted_weeks[:5]]
    rest = len(reading.shifted_weeks) - len(shown)
    return ", ".join(shown) + (f" and {number_text(rest)} more" if rest else "")


def _normal_lines_of(reading: Capability, groups: _Groups, level: float) -> list[str]:
    """The normal indices' wording: each index with its interval, why Cp and Cpk don't show
    where they don't, and Z.bench."""
    lines = [f"{name} {_interval_text(estimate, level)}, its interval resampling "
             f"{RESAMPLED[groups.kind]}." for name, estimate in reading.indices.items()]
    if groups.kind != "week":
        lines.append("Cp and Cpk read the spread within weeks, and these values have no date, "
                     "so Cp and Cpk don't show.")
    elif not any(name.startswith("C") for name in reading.indices):
        lines.append("Cp and Cpk read the spread within weeks, and every week here holds one "
                     "value, so Cp and Cpk don't show.")
    lines.append(f"Z.bench {_interval_text(reading.z_bench, level)}: the share the fitted "
                 "normal puts outside spec, both tails together, written as the number of "
                 "standard deviations beyond which one tail of the standard normal holds that "
                 "same share.")
    return lines


def _lines_of(reading: Capability, groups: _Groups, by_units: bool, level: float
              ) -> list[str]:
    """The wording: the share outside spec first, then each index with its interval, the
    benchmark, Z.bench, and any warning. Never "capable": the indices are read against the
    benchmark and their intervals, not passed or failed."""
    lines = [f"{_interval_text(reading.outside_percent, level, percent=True)} of the "
             f"{number_text(reading.n)} values fall outside the spec limits: "
             f"{_interval_text(reading.outside_ppm, level)} parts per million, its interval "
             f"resampling {'whole Units' if by_units else 'rows'}."]
    if reading.indices:
        lines += _normal_lines_of(reading, groups, level)
    if reading.percentile is not None:
        method = reading.percentile
        source = ("the data's own" if method.source == "data"
                  else f"those of the best-fitting {method.source} shape")
        lines.append(f"The normal shape doesn't fit these values (Q-Q correlation "
                     f"{number_text(reading.qq_correlation)}, below "
                     f"{number_text(QQ_CORRELATION_FLOOR)}), so the indices read the spread "
                     f"between the 0.135th and 99.865th percentiles, {source}: "
                     f"{number_text(method.low_percentile)} and "
                     f"{number_text(method.high_percentile)}.")
        for name, estimate in method.indices.items():
            if method.source == "data":
                lines.append(f"{name} by the percentile method "
                             f"{_interval_text(estimate, level)}, its interval resampling "
                             f"{RESAMPLED[groups.kind]}.")
            else:
                lines.append(f"{name} by the percentile method "
                             f"{number_text(estimate.estimate)}, with no interval drawn: its "
                             "percentiles come from the fitted shape, and the Toolbox doesn't "
                             "refit the shape on every resample.")
        lines.append("Cp and Cpk need the normal shape, which these values don't follow, so "
                     "only the percentile method's indices show.")
    lines.append(f"{number_text(CAPABILITY_BENCHMARK)} is a benchmark many customers ask for; "
                 "read each index with its interval against it.")
    if reading.target is not None:
        lines.append(f"The target value is {number_text(reading.target)}; the indices measure "
                     "the spread against the limits, not the distance from the target.")
    if reading.shifted_weeks:
        lines.append(f"The weekly I-MR chart flags "
                     f"{number_text(len(reading.shifted_weeks))} of "
                     f"{number_text(len(groups.labels))} weeks ({_weeks_text(reading)}): "
                     "the process shifted during these weeks, so these indices describe "
                     "the past mix, not a stable process.")
    return lines
