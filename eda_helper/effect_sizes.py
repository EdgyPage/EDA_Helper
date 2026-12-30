"""The effect sizes the libraries lack, each with its interval at the run's confidence level,
in business units first and standardized second, never labelled small, medium or large.

Each function measures one effect between groups of a Target's values (one group per level of
a Predictor) and returns an `Effect`: the measure's name, its estimate, its interval at the
confidence `level` it is given (0.95 for a 95% interval), how that interval was made, whether
it is standardized, and the rows it was measured on. An interval is analytic by default.
Where the analytic interval leans on the mean being close to normal, it becomes a percentile
bootstrap when a group is under 30 rows or too skewed for its size by Cochran's rule (more
than 25 times its squared skew in rows, Cochran 1977, section 2.15). Where no analytic
interval exists, it is always the bootstrap. Each measure's Statistics guide entry names its
source and how its interval is made.

A declared hypothesis's one-sided test gives each effect a one-sided bound in place of the
interval: `two_sided_level_of` is the level its interval is made at, and `one_sided_of` keeps
the end on the side declared and opens the other. `direction_of` reads the direction back from
the open end, and `bound_text` writes the bound, as every claim and table of one does.

Cramer's V as an association between two columns is `associations.py`'s; here it is the
effect size of Mood's median test, on that test's own table. Both take Bergsma's correction
(`bias_corrected_v_of`) and the root of V squared's centred interval
(`centred_root_interval_of`).
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, replace

import numpy as np
from scipy import optimize, stats
from scipy.stats import contingency
from statsmodels.stats.nonparametric import rank_compare_2indep
from statsmodels.stats.proportion import confint_proportions_2indep

from .intervals import (LEVEL_PLACES, bootstrap_interval, bootstrap_replicates,
                        centred_interval_of, interval_ends_of, level_text, normal_reach_of,
                        resamples_of, significance_level_of)
from .refusals import refuse
from .text import number_text

# Cochran's rule (Cochran 1977, section 2.15), with a floor: a group's mean is taken as close
# to normal only with at least SMALLEST_GROUP rows and more than ROWS_PER_SQUARED_SKEW times
# its squared skew in rows.
SMALLEST_GROUP = 30
ROWS_PER_SQUARED_SKEW = 25
# Why an interval is a bootstrap one, as the Report states it after the bootstrap's seed.
SMALL_OR_SKEWED = "since a group is under 30 rows or too skewed for its size (Cochran's rule)"
NO_ANALYTIC = "since no analytic interval exists"
# An odds ratio's interval is Woolf's only where each group has at least this many yes and
# this many no, else exact; each interval's name, as the Report states it, says why it was
# used.
FEWEST_ROWS_FOR_WOOLF = 10
ODDS_RATIO = "odds ratio"
# The rank measures' names, as the Report and the Statistics guide's index give them.
EPSILON_SQUARED = "epsilon squared (Kruskal-Wallis), bias-corrected"
MOODS_MEDIAN_V = "Cramer's V (Mood's median), bias-corrected"
EXACT_ODDS_INTERVAL = ("exact conditional interval, since a group has under "
                       f"{number_text(FEWEST_ROWS_FOR_WOOLF)} yes or under "
                       f"{number_text(FEWEST_ROWS_FOR_WOOLF)} no")
WOOLF_ODDS_INTERVAL = ("Woolf's log interval, since each group has "
                       f"{number_text(FEWEST_ROWS_FOR_WOOLF)} or more yes and "
                       f"{number_text(FEWEST_ROWS_FOR_WOOLF)} or more no")
# The noncentral F's own distribution is worked out by SciPy up to this noncentrality, and
# above it by its normal limit at FAR_OUT_POINTS of the spread within, where the two agree to
# 8 digits.
MOST_EXACT_NONCENTRALITY = 1_000_000
FAR_OUT_POINTS = 400
# Which way a declared hypothesis says its Predictor moves its Target, the Run file's
# `direction`, named as SciPy's `alternative=` names it: either way, up, or down.
TWO_SIDED = "two-sided"
GREATER = "greater"
LESS = "less"


@dataclass(frozen=True, kw_only=True)
class Effect:
    """One effect size with its interval at the run's confidence level. `measure` names it,
    such as "difference in means" or "Hedges' g". `standardized` is False for an effect in
    the Target's own units (dollars, days, a share of yes), which a claim gives first, and
    True for one on a scale free of units, which it gives second. `interval_method` says how
    the interval was made, as the Report states it, and `n` is the rows the effect was
    measured on."""

    measure: str
    estimate: float
    interval: tuple[float, float]
    interval_method: str
    standardized: bool
    n: int


def mean_difference(first: np.ndarray, second: np.ndarray, seed: int, level: float) -> Effect:
    """The first group's mean less the second's, in the Target's units, with Welch's t
    interval at confidence `level`, or the bootstrap's when a group is small or skewed for
    its size."""
    groups = [first, second]
    _check_groups(groups)
    if is_small_or_skewed(groups):
        return _effect_with_bootstrap_interval("difference in means", groups,
                                               _difference_in_means, seed, level,
                                               standardized=False, reason=SMALL_OR_SKEWED)
    welch = stats.ttest_ind(first, second, equal_var=False).confidence_interval(level)
    return Effect(measure="difference in means", estimate=_difference_in_means(groups),
                  interval=(float(welch.low), float(welch.high)),
                  interval_method="Welch's t interval", standardized=False, n=_rows_in(groups))


def cohens_d(first: np.ndarray, second: np.ndarray, seed: int, level: float) -> Effect:
    """Cohen's d: the difference in means over the two groups' pooled standard deviation,
    with Hedges and Olkin's normal-approximation interval at confidence `level` (Borenstein
    et al. 2009, ch. 4), or the bootstrap's when a group is small or skewed for its size."""
    groups = [first, second]
    _check_groups(groups)
    _check_spread_within(groups)
    if is_small_or_skewed(groups):
        return _effect_with_bootstrap_interval("Cohen's d", groups, _cohens_d_of, seed, level,
                                               standardized=True, reason=SMALL_OR_SKEWED)
    estimate = _cohens_d_of(groups)
    margin = normal_reach_of(level) * _standard_error_of_d(estimate, len(first), len(second))
    return Effect(measure="Cohen's d", estimate=estimate,
                  interval=(estimate - margin, estimate + margin),
                  interval_method="normal approximation (Hedges and Olkin 1985)",
                  standardized=True, n=_rows_in(groups))


def hedges_g(first: np.ndarray, second: np.ndarray, seed: int, level: float) -> Effect:
    """Hedges' g: Cohen's d times Hedges' correction for small groups,
    J = 1 - 3 / (4 (n1 + n2) - 9), with d's interval at confidence `level` times J
    (Borenstein et al. 2009, ch. 4), or the bootstrap's when a group is small or skewed for
    its size."""
    groups = [first, second]
    _check_groups(groups)
    _check_spread_within(groups)
    if is_small_or_skewed(groups):
        return _effect_with_bootstrap_interval("Hedges' g", groups, _hedges_g_of, seed, level,
                                               standardized=True, reason=SMALL_OR_SKEWED)
    correction = _hedges_correction(len(first), len(second))
    estimate = _hedges_g_of(groups)
    margin = normal_reach_of(level) * correction * _standard_error_of_d(
        _cohens_d_of(groups), len(first), len(second))
    return Effect(measure="Hedges' g", estimate=estimate,
                  interval=(estimate - margin, estimate + margin),
                  interval_method="normal approximation (Hedges and Olkin 1985)",
                  standardized=True, n=_rows_in(groups))


def omega_squared(groups: list[np.ndarray], seed: int, level: float | None) -> Effect:
    """Omega squared: eta squared with Hays' correction for the share chance alone puts
    between groups, (SS between - (k - 1) MS within) / (SS total + MS within), with
    Steiger's (2004) noncentral F interval at confidence `level` for the population's share,
    or the bootstrap's centred on the estimate when a group is small or skewed for its size.
    As is conventional, an estimate that would fall below 0, because the groups differ less
    than chance would make them, is 0. With `level=None`, both interval bounds are NaN and
    `interval_method` is empty."""
    return _share_between_groups("omega squared", groups, _omega_squared_of, seed, level)


def _share_between_groups(measure: str, groups: list[np.ndarray],
                          statistic: Callable[[list[np.ndarray]], float], seed: int,
                          level: float | None) -> Effect:
    """A share of the Target's spread between the groups, `statistic` over `groups`, with
    Steiger's (2004) noncentral F interval at confidence `level`, or, when a group is small
    or skewed for its size, the bootstrap's centred on the estimate
    (`_share_with_bootstrap_interval`). With `level=None`, both interval bounds are NaN and
    `interval_method` is empty."""
    _check_groups(groups)
    _check_spread_within(groups)
    if level is not None and is_small_or_skewed(groups):
        return _share_with_bootstrap_interval(measure, groups, statistic(groups),
                                              bootstrap_replicates(groups, statistic, seed,
                                                                   level),
                                              seed, level, SMALL_OR_SKEWED)
    interval, method = (math.nan, math.nan), ""
    if level is not None:
        interval = _noncentral_f_interval(groups, level)
        method = "noncentral F (Steiger 2004)"
    return Effect(measure=measure, estimate=statistic(groups), interval=interval,
                  interval_method=method, standardized=True, n=_rows_in(groups))


def _share_with_bootstrap_interval(measure: str, groups: list[np.ndarray], estimate: float,
                                   replicates: np.ndarray, seed: int, level: float,
                                   reason: str) -> Effect:
    """A share, from 0 to 1, with the bootstrap's interval from its `replicates` centred on
    its `estimate` (`_centred_share_interval_of`)."""
    return Effect(measure=measure, estimate=estimate,
                  interval=_centred_share_interval_of(replicates, estimate, level),
                  interval_method=_bootstrap_method_of(seed, level, reason, centred=True),
                  standardized=True, n=_rows_in(groups))


def _centred_share_interval_of(replicates: np.ndarray, estimate: float,
                               level: float) -> tuple[float, float]:
    """A share's bootstrap interval at confidence `level`: its `replicates`' percentile
    interval centred on its `estimate` (`intervals.centred_interval_of`) and kept within 0 to
    1. Resampling groups puts chance's spread between them a second time, so with many small
    groups the plain percentile interval can sit wholly above the estimate."""
    low, high = centred_interval_of(replicates, estimate, level)
    return _share_interval_holding(estimate, low, high)


def _share_interval_holding(estimate: float, low: float, high: float) -> tuple[float, float]:
    """The interval `low` to `high` of a share kept within 0 to 1, and widened where rounding
    alone puts its `estimate` a hair outside it, as at a perfect 1."""
    if math.isnan(low):
        return (low, high)
    return (max(min(low, estimate), 0.0), min(max(high, estimate), 1.0))


def centred_root_interval_of(replicates: np.ndarray, estimate: float,
                             level: float) -> tuple[float, float]:
    """The bootstrap interval at confidence `level` of a measure that is the square root of
    a share, as Cramer's V is (`bias_corrected_v_of`): its `replicates`' and its `estimate`'s
    squares, centred and kept within 0 to 1 (`_centred_share_interval_of`), then rooted.
    Bergsma's correction takes chance's share out of V squared, and each resample puts it
    in a second time there, so the centring is made in the square, as the correlation ratio
    eta's interval is the root of omega squared's."""
    low, high = _centred_share_interval_of(replicates ** 2, estimate ** 2, level)
    return _share_interval_holding(estimate, math.sqrt(low), math.sqrt(high))


def bias_corrected_v_of(table: np.ndarray) -> float:
    """Cramer's V of a table of counts with Bergsma's (2013) correction, which takes out the
    association chance alone puts in, its empty rows and columns left out. With r rows, c
    columns and n counts, it is the square root of phi squared less (r - 1)(c - 1) / (n - 1),
    set to 0 below 0, divided by one less than the smaller of r - (r - 1)^2 / (n - 1) and
    c - (c - 1)^2 / (n - 1), and never over 1, where rounding alone puts a perfect table's.
    NaN when fewer than two rows or columns hold a count."""
    occupied = table[table.sum(axis=1) > 0][:, table.sum(axis=0) > 0]
    rows, columns = occupied.shape
    n = occupied.sum()
    if rows < 2 or columns < 2:
        return math.nan
    expected = np.outer(occupied.sum(axis=1), occupied.sum(axis=0)) / n
    phi_squared = ((occupied - expected) ** 2 / expected).sum() / n
    corrected = max(0.0, phi_squared - (rows - 1) * (columns - 1) / (n - 1))
    corrected_rows = rows - (rows - 1) ** 2 / (n - 1)
    corrected_columns = columns - (columns - 1) ** 2 / (n - 1)
    # The share comes first, so a table that gives no number stays NaN.
    return min(math.sqrt(corrected / min(corrected_rows - 1, corrected_columns - 1)), 1.0)


def epsilon_squared(groups: list[np.ndarray], seed: int, level: float) -> Effect:
    """Epsilon squared, bias-corrected, the effect size of the Kruskal-Wallis test: the share
    of the ranks' spread that lies between the groups less what chance alone puts there,
    (H - k + 1) / (n - k) with k groups and n rows (Tomczak and Tomczak 2014's eta squared
    H), with the bootstrap's interval at confidence
    `level` centred on the estimate, since no analytic one exists. Uncorrected, H / (n - 1)
    reads about (k - 1) / (n - 1) where the groups differ by chance alone. As omega squared
    is, an estimate that would fall below 0 is 0."""
    _check_groups(groups)
    if any(group.dtype.kind == "O" for group in groups):
        # Dense ranks preserve ties and order without rounding the original values to floats.
        values = np.concatenate(groups)
        observed = values == values  # A NaN compares unequal to itself.
        _, codes = np.unique(values[observed], return_inverse=True)
        ranks = np.full(len(values), np.nan)
        ranks[observed] = codes
        group_ends = np.cumsum([len(group) for group in groups])[:-1]
        groups = np.split(ranks, group_ends)
    _check_spread_across(groups)
    return _share_with_bootstrap_interval(
        EPSILON_SQUARED, groups, _epsilon_squared_of(groups),
        _epsilon_squared_replicates(groups, seed, level), seed, level, NO_ANALYTIC)


def rank_biserial(first: np.ndarray, second: np.ndarray, level: float) -> Effect:
    """The rank-biserial correlation, the effect size of the Mann-Whitney test: the share of
    pairs, one value from each group, where the first group's is larger, less the share where
    it is smaller (Kerby 2014), from -1 to 1. Its interval is Brunner and Munzel's for the
    probability that the first group's value is larger, at confidence `level`, moved onto the
    same scale and kept within -1 to 1. When the groups don't overlap at all, that interval
    has no spread to be made from, and it is `(nan, nan)`."""
    _check_groups([first, second])
    pairs = len(first) * len(second)
    larger = stats.mannwhitneyu(first, second).statistic / pairs
    # With groups that don't overlap, statsmodels divides by a spread of 0 and gives nan.
    with np.errstate(divide="ignore", invalid="ignore"):
        compared = rank_compare_2indep(first, second)
        low, high = compared.conf_int(alpha=significance_level_of(level))
    return Effect(measure="rank-biserial correlation", estimate=float(2 * larger - 1),
                  interval=(float(max(2 * low - 1, -1.0)), float(min(2 * high - 1, 1.0))),
                  interval_method="Brunner-Munzel interval", standardized=True,
                  n=_rows_in([first, second]))


def moods_median_cramers_v(groups: list[np.ndarray], seed: int, level: float) -> Effect:
    """Cramer's V of Mood's median test's table, bias-corrected, its effect size: how far the
    groups' shares above the grand median differ, from 0 to 1, read from the 2-by-k table of
    values above and not above it (Cramer 1946) with Bergsma's (2013) correction for what
    chance alone puts in (`bias_corrected_v_of`). Its interval at confidence `level` is the
    bootstrap's, since no analytic one exists, centred in V squared
    (`centred_root_interval_of`)."""
    _check_groups(groups)
    _check_spread_across(groups)
    estimate = _moods_median_cramers_v_of(groups)
    if math.isnan(estimate):
        refuse("No value lies above the grand median, since more than half the values are "
               "the largest, so Mood's median test has nothing to compare. Show each "
               "group's share at the largest value instead.")
    replicates = bootstrap_replicates(groups, _moods_median_cramers_v_of, seed, level)
    return Effect(measure=MOODS_MEDIAN_V, estimate=estimate,
                  interval=centred_root_interval_of(replicates, estimate, level),
                  interval_method=_bootstrap_method_of(seed, level, NO_ANALYTIC, centred=True),
                  standardized=True, n=_rows_in(groups))


def median_difference(first: np.ndarray, second: np.ndarray, seed: int, level: float) -> Effect:
    """The first group's median less the second's, in the Target's units, with the
    bootstrap's interval at confidence `level`, since no analytic one exists."""
    _check_groups([first, second])
    return _effect_with_bootstrap_interval(
        "difference in medians", [first, second], _difference_in_medians, seed, level,
        standardized=False)


def risk_difference(first: np.ndarray, second: np.ndarray, level: float) -> Effect:
    """The first group's share of yes less the second's, in the Target's units (a share of
    yes, which the Report writes in percentage points), with Newcombe's (1998) hybrid score
    interval at confidence `level`, made for small groups and shares near 0 or 1. Each group
    holds a yes/no Target's values: True or False, or 1 or 0."""
    yes_first, yes_second = _yes_count_of(first), _yes_count_of(second)
    low, high = confint_proportions_2indep(yes_first, len(first), yes_second, len(second),
                                           method="newcomb",
                                           alpha=significance_level_of(level))
    return Effect(measure="difference in shares of yes",
                  estimate=yes_first / len(first) - yes_second / len(second),
                  interval=(float(low), float(high)),
                  interval_method="Newcombe's hybrid score interval", standardized=False,
                  n=_rows_in([first, second]))


def odds_ratio(first: np.ndarray, second: np.ndarray, level: float) -> Effect:
    """The odds of yes in the first group over the odds in the second, with its interval at
    confidence `level`. Where a group has under `FEWEST_ROWS_FOR_WOOLF` (10) yes or under 10
    no, it is the conditional maximum likelihood estimate with its exact interval (Fisher's),
    made for small groups and empty cells. Where each group has 10 or more of both, it is the
    sample odds ratio with Woolf's log interval: close to the exact one there, and quick at
    any size, while the exact interval's search grows slow as the counts grow. Each group
    holds a yes/no Target's values: True or False, or 1 or 0."""
    yes_first, yes_second = _yes_count_of(first), _yes_count_of(second)
    no_first, no_second = len(first) - yes_first, len(second) - yes_second
    if min(yes_first, no_first, yes_second, no_second) >= FEWEST_ROWS_FOR_WOOLF:
        kind, method = "sample", WOOLF_ODDS_INTERVAL
    else:
        kind, method = "conditional", EXACT_ODDS_INTERVAL
    result = contingency.odds_ratio([[yes_first, no_first], [yes_second, no_second]], kind=kind)
    interval = result.confidence_interval(level)
    return Effect(measure=ODDS_RATIO, estimate=float(result.statistic),
                  interval=(float(interval.low), float(interval.high)),
                  interval_method=method, standardized=True, n=_rows_in([first, second]))


def percentile_contrast(percentiles: tuple[float, float], slope: float,
                        slope_interval: tuple[float, float], n: int) -> Effect:
    """A numeric Predictor's effect, in the Target's units: how far a model's `slope` moves
    the Target as the Predictor goes from its 25th to its 75th percentile, `percentiles` (as
    `cache.exact_quantiles` gives them), so effects of Predictors in different units can be
    read side by side (Greenland, Schlesselman and Criqui 1986). The interval is the slope's,
    `slope_interval`, times the same spread; `n` is the rows the model was fitted on."""
    low_percentile, high_percentile = percentiles
    if high_percentile < low_percentile:
        refuse(f"The Predictor's 75th percentile ({number_text(high_percentile)}) is below "
               f"its 25th ({number_text(low_percentile)}). Give them in order: 25th, then "
               "75th.")
    spread = high_percentile - low_percentile
    return Effect(measure="change from the Predictor's 25th to its 75th percentile",
                  estimate=slope * spread,
                  interval=(slope_interval[0] * spread, slope_interval[1] * spread),
                  interval_method=("the slope's interval times the spread from the 25th to "
                                   "the 75th percentile"),
                  standardized=False, n=n)


def two_sided_level_of(level: float, direction: str) -> float:
    """The level to make an interval at, so that its one end is a one-sided bound at
    confidence `level` in `direction`: 2 times `level` less 1 (0.90 for a 95% bound), since
    one tail then holds all of 1 minus `level`; `level` itself for `TWO_SIDED`."""
    if direction == TWO_SIDED:
        return level
    return round(2 * level - 1, LEVEL_PLACES)


def one_sided_of(effect: Effect | None, direction: str) -> Effect | None:
    """`effect` turned into a one-sided bound in `direction`. Make its interval at
    `two_sided_level_of`'s level first: `GREATER` keeps its lower end and opens the upper to
    infinity, `LESS` keeps its upper end and opens the lower. Unchanged for `TWO_SIDED` or no
    effect."""
    if effect is None or direction == TWO_SIDED:
        return effect
    low, high = effect.interval
    if direction == GREATER:
        interval = (low, math.inf)
    else:
        interval = (-math.inf, high)
    side, _ = bound_of(interval)
    return replace(effect, interval=interval, interval_method=(
        f"{effect.interval_method}, its {side} end alone as the one-sided bound"))


def direction_of(interval: tuple[float, float]) -> str:
    """The direction a one-sided interval (`one_sided_of`'s) looks, read from its open end:
    `GREATER` where its upper end is infinite, `LESS` where its lower end is, `TWO_SIDED`
    where it has two ends."""
    low, high = interval
    if math.isinf(high) and not math.isinf(low):
        return GREATER
    if math.isinf(low) and not math.isinf(high):
        return LESS
    return TWO_SIDED


def bound_of(interval: tuple[float, float]) -> tuple[str, float]:
    """A one-sided interval's bound, its one end that isn't infinite: which end it is,
    "lower" (for `GREATER`) or "upper" (for `LESS`), and its value."""
    low, high = interval
    if direction_of(interval) == LESS:
        return "upper", high
    return "lower", low


def bound_text(interval: tuple[float, float], level: float) -> str:
    """A one-sided interval at confidence `level` as its bound is written. For example,
    "95% lower bound 4" has an endless upper end. "95% upper bound 20" has an endless
    lower end."""
    side, bound = bound_of(interval)
    return f"{level_text(level)} {side} bound {number_text(bound)}"


def _effect_with_bootstrap_interval(measure: str, groups: list[np.ndarray],
                                    statistic: Callable[[list[np.ndarray]], float],
                                    seed: int, level: float, standardized: bool,
                                    reason: str = NO_ANALYTIC) -> Effect:
    """`statistic` over `groups` as an `Effect`, with the bootstrap's interval at confidence
    `level`, seeded, and the `reason` it is a bootstrap one."""
    return Effect(measure=measure, estimate=statistic(groups),
                  interval=bootstrap_interval(groups, statistic, seed, level),
                  interval_method=_bootstrap_method_of(seed, level, reason),
                  standardized=standardized, n=_rows_in(groups))


def _bootstrap_method_of(seed: int, level: float, reason: str, centred: bool = False) -> str:
    """The percentile bootstrap's resample count, seed and reason in the Report, and, for a
    share's or a Cramer's V's, that it is centred on the estimate."""
    centring = " centred on the estimate" if centred else ""
    return (f"percentile bootstrap{centring}, {number_text(resamples_of(level))} resamples, "
            f"seed {seed}, {reason}")


def _rows_in(groups: list[np.ndarray]) -> int:
    """How many rows the groups hold together."""
    return sum(len(group) for group in groups)


def _check_groups(groups: list[np.ndarray]) -> None:
    """Refuse unless every group holds at least 2 values."""
    for group in groups:
        if len(group) < 2:
            refuse(f"An effect size needs at least 2 values in each group, and one group "
                   f"has {number_text(len(group))}. Leave that group out, or merge it "
                   "with another.")


def _check_spread_within(groups: list[np.ndarray]) -> None:
    """Refuse when no group's values vary, so there is no spread within the groups to
    measure their difference against."""
    if all(np.ptp(group) == 0 for group in groups):
        refuse("Each group holds one value repeated, so there is no spread within the groups "
               "to measure their difference against. Show each group's value instead.")


def _check_spread_across(groups: list[np.ndarray]) -> None:
    """Refuse when every value in every group is the same, so the groups can't differ."""
    if np.ptp(np.concatenate(groups)) == 0:
        refuse("Every value in every group is the same, so the groups can't differ. Show "
               "the one value instead.")


def is_small_or_skewed(groups: list[np.ndarray]) -> bool:
    """Whether a group is under 30 rows, or holds no more than 25 times its squared skew in
    rows, too few for its mean to be close to normal (Cochran 1977, section 2.15)."""
    return any(len(group) < SMALLEST_GROUP
               or len(group) <= ROWS_PER_SQUARED_SKEW * skew_of(group) ** 2
               for group in groups)


def skew_of(values: np.ndarray) -> float:
    """The skew of `values`, 0 when they are all one value."""
    if np.ptp(values) == 0:
        return 0.0
    return float(stats.skew(values))


def _difference_in_means(groups: list[np.ndarray]) -> float:
    """The first group's mean less the second's."""
    return float(groups[0].mean() - groups[1].mean())


def _difference_in_medians(groups: list[np.ndarray]) -> float:
    """The first group's median less the second's."""
    return float(np.median(groups[0]) - np.median(groups[1]))


def _cohens_d_of(groups: list[np.ndarray]) -> float:
    """The two groups' difference in means over their pooled standard deviation; not finite
    when neither group varies, as some bootstrap resamples don't."""
    first, second = groups
    pooled_variance = (((len(first) - 1) * first.var(ddof=1)
                        + (len(second) - 1) * second.var(ddof=1))
                       / (len(first) + len(second) - 2))
    if pooled_variance == 0:
        return float("nan")
    return float((first.mean() - second.mean()) / math.sqrt(pooled_variance))


def _hedges_g_of(groups: list[np.ndarray]) -> float:
    """Cohen's d of the two groups times Hedges' correction for their sizes."""
    return _hedges_correction(len(groups[0]), len(groups[1])) * _cohens_d_of(groups)


def _hedges_correction(first_size: int, second_size: int) -> float:
    """Hedges' correction J = 1 - 3 / (4 (n1 + n2) - 9) (Borenstein et al. 2009, eq. 4.22)."""
    return 1 - 3 / (4 * (first_size + second_size) - 9)


def _standard_error_of_d(d: float, first_size: int, second_size: int) -> float:
    """The standard error of Cohen's d, the square root of (n1 + n2) / (n1 n2) +
    d^2 / (2 (n1 + n2)) (Borenstein et al. 2009, eq. 4.20)."""
    total = first_size + second_size
    return math.sqrt(total / (first_size * second_size) + d**2 / (2 * total))


def _sums_of_squares(groups: list[np.ndarray]) -> tuple[float, float]:
    """The sum of squares between the groups' means and the grand mean, and within the
    groups."""
    grand_mean = np.concatenate(groups).mean()
    between = sum(len(group) * (group.mean() - grand_mean) ** 2 for group in groups)
    within = sum(((group - group.mean()) ** 2).sum() for group in groups)
    return float(between), float(within)


def _omega_squared_of(groups: list[np.ndarray]) -> float:
    """(SS between - (k - 1) MS within) / (SS total + MS within) (Hays 1963), set to 0 where
    it would fall below 0; not finite when no value varies."""
    between, within = _sums_of_squares(groups)
    rows = _rows_in(groups)
    mean_square_within = within / (rows - len(groups))
    if between + within == 0:
        return float("nan")
    estimate = ((between - (len(groups) - 1) * mean_square_within)
                / (between + within + mean_square_within))
    if estimate < 0:
        return 0.0
    return estimate


def _noncentral_f_interval(groups: list[np.ndarray], level: float) -> tuple[float, float]:
    """Steiger's (2004) interval at confidence `level` for the population's share of variance
    between groups: the noncentralities under which the observed F sits at the interval's
    upper and lower ends (the 97.5th and the 2.5th percentile at 0.95), each lambda turned
    into a share as lambda / (lambda + n). The groups must vary within
    (`_check_spread_within`)."""
    between, within = _sums_of_squares(groups)
    rows = _rows_in(groups)
    between_df, within_df = len(groups) - 1, rows - len(groups)
    f_value = (between / between_df) / (within / within_df)
    lower_end, upper_end = interval_ends_of(level)
    low = _noncentrality_where(f_value, between_df, within_df, share_below=upper_end)
    high = _noncentrality_where(f_value, between_df, within_df, share_below=lower_end)
    return (low / (low + rows), high / (high + rows))


def _noncentrality_where(f_value: float, between_df: int, within_df: int,
                         share_below: float) -> float:
    """The noncentrality under which `share_below` of the F distribution lies below
    `f_value`, or 0 when even the central F puts less than that below it."""
    share_of = _share_below
    if f_value * between_df > MOST_EXACT_NONCENTRALITY:
        share_of = _share_below_far_out

    def gap(noncentrality: float) -> float:
        return share_of(f_value, between_df, within_df, noncentrality) - share_below

    if stats.f.cdf(f_value, between_df, within_df) <= share_below:
        return 0.0
    upper = 1.0
    while gap(upper) > 0:
        upper *= 2
    return float(optimize.brentq(gap, 0.0, upper))


def _share_below(f_value: float, between_df: int, within_df: int, noncentrality: float
                 ) -> float:
    """The share of the noncentral F distribution below `f_value`."""
    return float(stats.ncf.cdf(f_value, between_df, within_df, noncentrality))


def _share_below_far_out(f_value: float, between_df: int, within_df: int,
                         noncentrality: float) -> float:
    """`_share_below` where the noncentrality is very large, by the normal limit of the
    noncentral chi-squared above the line, averaged over the one below it. SciPy's own sum has
    more terms the larger the noncentrality, so it all but hangs where a number is made from
    the category with a little noise."""
    points, weights = np.polynomial.legendre.leggauss(FAR_OUT_POINTS)
    within = stats.chi2.ppf((points + 1) / 2, within_df)
    reach = np.sqrt(np.maximum(within * f_value * between_df / within_df - (between_df - 1), 0))
    return float(weights / 2 @ stats.norm.cdf(reach - math.sqrt(noncentrality)))


def _epsilon_squared_replicates(groups: list[np.ndarray], seed: int,
                                level: float) -> np.ndarray:
    """Bootstrap the same group draws with ranks calculated from value counts."""
    joined = np.concatenate(groups)
    if joined.dtype.kind not in "biuf" or not np.isfinite(joined).all():
        return bootstrap_replicates(groups, _epsilon_squared_of, seed, level)
    values, codes = np.unique(joined, return_inverse=True)
    n = len(codes)
    size = np.float64(n)
    tie_denominator = size ** 3 - size
    rank_factor = 12.0 / (n * (n + 1))
    groups_by_value = np.split(codes, np.cumsum([len(group) for group in groups])[:-1])
    value_count = len(values)
    del joined, values

    def estimate(drawn: list[np.ndarray]) -> float:
        frequencies = np.bincount(np.concatenate(drawn), minlength=value_count).astype(float)
        # Every drawn value in a tie has the mean of the ranks that tie occupies.
        midranks = frequencies.cumsum() - (frequencies - 1) / 2
        represented = frequencies[frequencies > 0]
        if len(represented) == 1:
            return math.nan
        # Match SciPy's arithmetic order so a limit near zero stays on the same side.
        tie_correction = 1 - np.sum(represented ** 3 - represented) / tie_denominator
        rank_sums = [midranks[group].sum() for group in drawn]
        rank_squares = sum(float(total) * total / len(group)
                           for total, group in zip(rank_sums, drawn, strict=True))
        h = rank_factor * rank_squares - 3 * (n + 1)
        return _epsilon_squared_from_h(float(h / tie_correction), len(drawn), n)

    return bootstrap_replicates(groups_by_value, estimate, seed, level)


def _epsilon_squared_of(groups: list[np.ndarray]) -> float:
    """Epsilon squared, bias-corrected, of `groups` (`_epsilon_squared_from_h`); not finite
    when every value is the same, as in some bootstrap resamples."""
    values = np.concatenate(groups)
    if np.ptp(values) == 0:
        return float("nan")
    return _epsilon_squared_from_h(float(stats.kruskal(*groups).statistic), len(groups),
                                   len(values))


def _epsilon_squared_from_h(h: float, group_count: int, rows: int) -> float:
    """Epsilon squared, bias-corrected, from Kruskal-Wallis' `h`: (H - k + 1) / (n - k), with
    k `group_count` and n `rows`, set to 0 below 0 and to 1 above it, where rounding alone puts
    groups told apart perfectly. H is about k - 1 where the groups differ
    by chance alone, and that k - 1 is taken out."""
    return min(max((h - (group_count - 1)) / (rows - group_count), 0.0), 1.0)


def _moods_median_cramers_v_of(groups: list[np.ndarray]) -> float:
    """Cramer's V, bias-corrected (`bias_corrected_v_of`), of the 2-by-k table of values
    above and not above the grand median, the table `scipy.stats.median_test` makes with its
    default ties; not finite when no value lies above it (or none below), as in some
    bootstrap resamples."""
    values = np.concatenate(groups)
    grand_median = np.median(values)
    above = [int(np.sum(group > grand_median)) for group in groups]
    not_above = [len(group) - count for group, count in zip(groups, above, strict=True)]
    return bias_corrected_v_of(np.array([above, not_above]))


def _yes_count_of(values: np.ndarray) -> int:
    """How many of a yes/no Target's `values` are yes, refused unless each is True or False,
    or 1 or 0, and there are at least 2. True and False are counted where they lie, with no
    copy of the rows."""
    _check_groups([values])
    if values.dtype != bool and not ((values == 0) | (values == 1)).all():
        refuse("A yes/no Target's values must each be yes or no (True or False, or 1 or 0), "
               "and these hold others. Check the Target's type.")
    return int(np.count_nonzero(values))
