"""The intervals and adjustments every claim shares: the one bootstrap interval, the block
bootstrap, the interval that resamples whole Units, and Holm over declared hypotheses and
Benjamini-Hochberg over the rest, each over one family, the run's Objective.

Every interval is made at the run's confidence level, `objective.confidence` in its Run file
(0.95 unless the Objective sets another), which `confidence_of` reads, the one place it is
read; each interval function here takes it as `level`. A claim is judged against 1 minus the
level (`significance_level_of`), so for a test and its own interval, "its interval leaves out
0" and "its p-value is below 1 minus the level" say the same; a claim that sets one test's
p-value beside another measure's interval, or an adjusted p-value beside any interval, may
not. Percentile intervals use `resamples_of(level)` seeded resamples by default. Permutation
importance uses at most `understanding.IMPORTANCE_RESAMPLES` per Predictor or group.
For interactions, `interactions.validation_interaction_draws_of` may raise the count based
on how many comparisons are possible. The Report states the seed and the count beside it.
The block bootstrap also gives the block length it chose.
`centred_interval_of` centres an interval on its estimate for a measure whose resamples
sit well to one side of it. Each resample is drawn and
measured one at a time, so memory stays at one resample's rows however many resamples there
are; `unit_resampled_intervals_of` measures the same Unit resamples a batch at a time, as
weights, its memory held to `WEIGHT_CELLS`, and `estimates_with_unit_intervals_of` gives
several statistics their estimates and intervals from one set of those resamples.
`weighted_quantiles_of` gives a quantile with each row weighted, such as by the Split's stratum
weights, and `resampled_quantiles_of` the same in each Unit resample.

A claim not detected says how large a difference its rows would have found: its detectable
difference (`detectable_difference_of`), read from its own interval at the level the claim is
judged at. With a smallest difference the person stated before the run, `power_to_find` gives
each test's chance of finding it, and TOST (`means_are_alike` for two means, `is_alike` for
any other 90% interval) is the only way a Report says groups are alike. No observed power is
given: power worked out at the estimate only restates the p-value (Hoenig and Heisey 2001).
Each method's Statistics guide entry names its sources.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterator
from functools import cache, partial

import numpy as np
from scipy import optimize, stats
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.weightstats import ttost_ind

from .refusals import refuse
from .text import number_text
from .wording import ALIKE_JUDGED_AT, DETECTABLE_POWER, level_words

# The default count follows the confidence level so that each end of the interval rests
# on at least 25 resamples up to 99.8% confidence.
# RESAMPLES up to MOST_LEVEL_AT_RESAMPLES (25 in each 1.25% end), MORE_RESAMPLES up to
# MOST_LEVEL_AT_MORE_RESAMPLES (25 in each 0.5% end), and MOST_RESAMPLES above: 25 in each
# end up to 99.8%, and 12 or 13 at 99.9%, the highest level the Run file expects.
RESAMPLES = 2000
MOST_LEVEL_AT_RESAMPLES = 0.975
MORE_RESAMPLES = 5000
MOST_LEVEL_AT_MORE_RESAMPLES = 0.99
MOST_RESAMPLES = 25_000
# The decimal places a level's ends are rounded to, so 0.95's are exactly 0.025 and 0.975,
# not 0.025 plus a binary rounding error.
LEVEL_PLACES = 12
# The most cells, resamples times rows, one batch of `unit_resampled_intervals_of`'s weights
# holds: 4 MB as whole numbers, and a few copies while a statistic measures them.
WEIGHT_CELLS = 2**20
# The most Units a batch of `unit_count_batches`'s draws is counted for in one `np.bincount`
# over the whole batch; above it, counting one resample at a time is quicker.
ONE_COUNT_UNITS = 1_000
# How near, as a share of a set's rows, a weighted quantile's summed weights must come to a
# whole place to count as at it: far wider than the rounding of a million weights' sum, and
# far narrower than the places a row of any likely weight fills.
PLACE_TOLERANCE = 1e-9


def confidence_of(run_file: dict[str, object]) -> float:
    """The confidence level every interval and test of a run is made and judged at: its Run
    file's `objective.confidence` (0.95 unless the Objective sets another), read from the
    whole Run file or from the sections of it a step reads, so long as they hold the
    `objective` (or `objective.confidence`). The one place the level is read; each Workflow's
    steps read it once and pass it down."""
    return float(run_file["objective"]["confidence"])


def interval_ends_of(level: float) -> tuple[float, float]:
    """The two percentiles, as shares, an interval at confidence `level` runs between, the
    rest split evenly between its ends: 0.025 and 0.975 at 0.95, 0.005 and 0.995 at 0.99."""
    return (round((1 - level) / 2, LEVEL_PLACES), round((1 + level) / 2, LEVEL_PLACES))


@cache
def normal_reach_of(level: float) -> float:
    """How many standard errors each end of a normal interval at confidence `level` lies from
    its estimate (the z critical value): 1.96 at 0.95, 2.576 at 0.99. Kept once worked out
    for each level, as a graph search asks it thousands of times and SciPy takes about 30
    microseconds each."""
    return float(stats.norm.ppf(interval_ends_of(level)[1]))


def significance_level_of(level: float) -> float:
    """The p-value a claim is judged against at confidence `level`, 1 minus it: 0.05 at
    0.95, 0.01 at 0.99. A test's two-sided p-value below it is the same finding as that
    test's own interval at `level` leaving out 0; Holm's family-wise error and
    Benjamini-Hochberg's false discovery rate are held to it too, so one level sets every
    bar a claim is judged against."""
    return round(1 - level, LEVEL_PLACES)


def level_text(level: float) -> str:
    """Confidence `level` as a sentence writes it, such as "95%" before "interval", or "99.9%":
    a whole percent with no stray ".0"."""
    return level_words(level, "percent")


def resamples_of(level: float) -> int:
    """The default number of resamples at confidence `level` is 2,000 up to 97.5% and
    5,000 up to 99%, so each end of the interval rests on at least 25 of them, and 25,000
    above 99%, which gives 25 at each end up to 99.8% and 12 or 13 at 99.9%, the highest
    level a Run file takes."""
    if level <= MOST_LEVEL_AT_RESAMPLES:
        return RESAMPLES
    if level <= MOST_LEVEL_AT_MORE_RESAMPLES:
        return MORE_RESAMPLES
    return MOST_RESAMPLES


def bootstrap_interval(groups: list[np.ndarray], statistic: Callable[[list[np.ndarray]], float],
                       seed: int, level: float) -> tuple[float, float]:
    """The percentile bootstrap interval at confidence `level` of `statistic` over `groups`,
    seeded: the one bootstrap interval. Each resample draws every group's rows with
    replacement from that group alone, at its own size, and `statistic` takes the resampled
    groups in the order given; one group is the list of one. A group's rows may be values or
    rows of a 2-D array. At 0.95 the interval runs from the 2.5th to the 97.5th percentile of
    `resamples_of(level)` resamples (Efron and Tibshirani 1993, ch. 13). It is `(nan, nan)`
    when `statistic` gives no finite value on some resample, such as a group too small to
    vary."""
    return percentile_interval_of(bootstrap_replicates(groups, statistic, seed, level), level)


def bootstrap_replicates(groups: list[np.ndarray],
                         statistic: Callable[[list[np.ndarray]], float], seed: int,
                         level: float) -> np.ndarray:
    """`statistic` over each of the `resamples_of(level)` resamples `bootstrap_interval`
    draws from `groups`, seeded, in the order drawn: the one place those resamples are
    drawn."""
    rng = np.random.default_rng(seed)
    replicates = np.empty(resamples_of(level))
    for resample in range(len(replicates)):
        drawn = [group[rng.integers(0, len(group), len(group))] for group in groups]
        replicates[resample] = statistic(drawn)
    return replicates


def centred_interval_of(replicates: np.ndarray, estimate: float,
                        level: float) -> tuple[float, float]:
    """The percentile interval of a bootstrap's `replicates` at confidence `level`, moved by
    the bootstrap's own bias, their mean less `estimate`, so that it is centred on the
    estimate: for a measure whose resamples carry a bias the sample doesn't, as a share
    between many small groups' means gains chance's spread a second time when they are
    resampled, and a percentile interval carries any bias of its resamples. `(nan, nan)`
    where `percentile_interval_of` gives it."""
    low, high = percentile_interval_of(replicates, level)
    if math.isnan(low):
        return (low, high)
    bias = float(replicates.mean()) - estimate
    return (low - bias, high - bias)


def percentile_interval_of(replicates: np.ndarray, level: float) -> tuple[float, float]:
    """The percentiles of a bootstrap's `replicates` an interval at confidence `level` runs
    between (the 2.5th and 97.5th at 0.95), or `(nan, nan)` when any replicate isn't finite:
    the one percentile interval, which every bootstrap here ends with, this module's and
    those that draw their resamples elsewhere."""
    if not np.isfinite(replicates).all():
        return (float("nan"), float("nan"))
    low, high = np.quantile(replicates, list(interval_ends_of(level)))
    return (float(low), float(high))


def block_bootstrap_interval(series: list[np.ndarray],
                             statistic: Callable[[list[np.ndarray]], float],
                             seed: int, level: float) -> tuple[float, float, int]:
    """The moving-block bootstrap interval at confidence `level` of `statistic` over
    `series`, each in time order, seeded, and the block length it chose, which the Report
    states. Each resample rebuilds every series from blocks of that many neighbouring values
    drawn from the series itself, so values that move together stay together (Kunsch 1989);
    one series is the list of one. The block length is the longest `block_length_of` gives
    any series. The interval is the percentile one of `resamples_of(level)` resamples, and is
    `(nan, nan)` when `statistic` gives no finite value on some resample."""
    length = max(block_length_of(one_series) for one_series in series)
    rng = np.random.default_rng(seed)
    replicates = np.empty(resamples_of(level))
    for resample in range(len(replicates)):
        drawn = [one_series[_block_rows(len(one_series), length, rng)]
                 for one_series in series]
        replicates[resample] = statistic(drawn)
    low, high = percentile_interval_of(replicates, level)
    return (low, high, length)


def _block_rows(size: int, length: int, rng: np.random.Generator) -> np.ndarray:
    """`size` row numbers made of blocks of `length` neighbouring rows, each block starting
    at a row drawn at random from those that leave it whole."""
    blocks = -(-size // length)
    starts = rng.integers(0, size - length + 1, blocks)
    return (starts[:, np.newaxis] + np.arange(length)).ravel()[:size]


def block_length_of(values: np.ndarray) -> int:
    """The block length for a moving-block bootstrap or permutation of `values` in time order,
    chosen from their autocorrelation by Politis and White's (2004) rule, with Patton, Politis
    and White's (2009) correction: longer the longer neighbouring values stay alike, at least
    1, and at most a third of the series or 3 times its square root, whichever is shorter.
    Refused for fewer than 10 values. Also the block length for a block permutation test."""
    size = len(values)
    if size < 10:
        refuse(f"A block length is chosen from at least 10 values in time order, and this "
               f"series has {number_text(size)}. Use a longer span of time, or a finer "
               "grain.")
    centred = values - values.mean()
    if not centred.any():
        return 1
    checked = max(5, math.ceil(math.sqrt(math.log10(size))))
    max_lag = min(math.ceil(math.sqrt(size)) + checked, size - 1)
    autocovariances = np.array([centred[: size - lag] @ centred[lag:] / size
                                for lag in range(max_lag + 1)])
    lags = _lags_to_weigh(autocovariances / autocovariances[0], size, checked)
    weights = _flat_top_weights(lags)
    spectrum_at_zero = autocovariances[0] + 2 * np.sum(weights * autocovariances[1:lags + 1])
    weighted_lags = 2 * np.sum(weights * np.arange(1, lags + 1) * autocovariances[1:lags + 1])
    if spectrum_at_zero <= 0:
        return 1
    optimum = (1.5 * (weighted_lags / spectrum_at_zero) ** 2) ** (1 / 3) * size ** (1 / 3)
    longest = min(3 * math.sqrt(size), size / 3)
    return max(1, round(min(optimum, longest)))


def _lags_to_weigh(correlations: np.ndarray, size: int, checked: int) -> int:
    """Twice the first lag after which `checked` autocorrelations in a row are negligible,
    under 2 * sqrt(log10(size) / size) (Politis and White 2004, section 3.2), and at least 2;
    every lag measured when none is."""
    negligible = np.abs(correlations) < 2 * math.sqrt(math.log10(size) / size)
    max_lag = len(correlations) - 1
    for lag in range(max_lag - checked + 1):
        if negligible[lag + 1: lag + 1 + checked].all():
            return min(2 * max(lag, 1), max_lag)
    return max_lag


def _flat_top_weights(lags: int) -> np.ndarray:
    """Politis and Romano's flat-top weights for lags 1 to `lags`: 1 up to half of them,
    then falling in a straight line to 0."""
    share = np.arange(1, lags + 1) / lags
    return np.where(share <= 0.5, 1.0, 2 * (1 - share))


def unit_resampled_interval(values: np.ndarray, units: np.ndarray,
                            statistic: Callable[[np.ndarray], float],
                            seed: int, level: float) -> tuple[float, float]:
    """The interval at confidence `level` of `statistic` over `values`, resampling whole
    Units (or locations), each row's Unit given in `units`, seeded. Each resample draws as
    many Units as there are, with replacement, and takes every row of each Unit drawn, so
    rows of one Unit, which move together, stay together (Cameron and Miller 2015). `values`
    may be one value a row or a 2-D array of rows. The interval is the percentile one of
    `resamples_of(level)` resamples, and is `(nan, nan)` when `statistic` gives no finite
    value on some resample. Refused with fewer than 2 Units."""
    unit_codes = unit_codes_of(units)
    _check_two_units(unit_codes)
    rows_by_unit = np.argsort(unit_codes, kind="stable")
    unit_sizes = np.bincount(unit_codes)
    unit_starts = np.cumsum(unit_sizes) - unit_sizes
    rng = np.random.default_rng(seed)
    replicates = np.empty(resamples_of(level))
    for resample in range(len(replicates)):
        drawn = _units_drawn(rng, len(unit_sizes), 1)[0]
        rows = rows_by_unit[_runs_of_rows(unit_starts[drawn], unit_sizes[drawn])]
        replicates[resample] = statistic(values[rows])
    return percentile_interval_of(replicates, level)


def unit_resampled_intervals_of(statistics: Callable[[np.ndarray], dict[str, np.ndarray]],
                                units: np.ndarray, seed: int,
                                level: float, *,
                                observe: Callable[[dict[str, np.ndarray]], None] | None = None,
                                resamples: int | None = None,
                                ) -> dict[str, tuple[float, float]]:
    """The interval at confidence `level` of each statistic `statistics` gives, by name,
    resampling whole Units, each row's Unit given in `units`, seeded: the same resamples
    `unit_resampled_interval` draws with the same seed and level, each taken as how many
    times it drew each Unit, so a batch of resamples is measured at once rather than one
    resample's rows at a time, which is far quicker.

    `statistics` takes a batch of resamples' Unit counts, one row per resample and one column
    per Unit (numbered as `unit_codes_of` numbers them), each the times that Unit was drawn,
    and gives each statistic's value on every resample of the batch, by name. A row's weight
    in a resample is its Unit's count; `resampled_quantiles_of` gives quantiles from them. A
    batch holds at most `WEIGHT_CELLS` resamples times rows (always at least one resample).
    Only one value per statistic per resample stays for the percentile. Each interval is the
    percentile one of `resamples` resamples, `resamples_of(level)` of them unless given, and
    is `(nan, nan)` when its statistic gives no finite value on some resample. Refused with
    fewer than 2 Units. If given, `observe` receives each batch of measured statistics before
    the intervals are formed."""
    unit_codes = unit_codes_of(units)
    _check_two_units(unit_codes)
    unit_count = int(unit_codes.max()) + 1
    if resamples is None:
        resamples = resamples_of(level)
    replicates = {}
    for unit_counts in unit_count_batches(unit_count, len(units), resamples, seed):
        measured = statistics(unit_counts)
        if observe is not None:
            observe(measured)
        for name, values in measured.items():
            replicates.setdefault(name, []).append(values)
    return {name: percentile_interval_of(np.concatenate(batches), level)
            for name, batches in replicates.items()}


def unit_count_batches(unit_count: int, row_count: int, draws: int, seed: int
                       ) -> Iterator[np.ndarray]:
    """Yield the seeded whole-Unit draws as bounded batches of Unit multiplicities.

    Each batch's Units are drawn in one `_units_drawn` call. Up to `ONE_COUNT_UNITS` Units a
    batch is counted in one `np.bincount`, each resample's draws lifted above the last's;
    above it, where that one large count is slower, one resample at a time."""
    batch_size = max(1, WEIGHT_CELLS // row_count)
    rng = np.random.default_rng(seed)
    for first in range(0, draws, batch_size):
        resamples = min(batch_size, draws - first)
        drawn = _units_drawn(rng, unit_count, resamples)
        if unit_count <= ONE_COUNT_UNITS:
            drawn += np.arange(resamples)[:, np.newaxis] * unit_count
            counts = np.bincount(drawn.ravel(), minlength=resamples * unit_count)
            yield counts.reshape(resamples, unit_count).astype(np.int32)
        else:
            yield np.array([np.bincount(row, minlength=unit_count) for row in drawn],
                           dtype=np.int32)


def resampled_quantiles_of(values: np.ndarray, unit_codes: np.ndarray,
                           probabilities: list[float], *,
                           row_weights: np.ndarray | None = None
                           ) -> Callable[[np.ndarray], list[np.ndarray]]:
    """The quantiles of `values` at each of `probabilities` as one function of a batch of Unit
    resamples' counts (`unit_resampled_intervals_of`), giving one array of the resamples'
    quantiles per probability: as `cache.exact_quantiles` gives it on the resample's rows. The
    values are sorted here, once, however many batches the function then measures.
    `unit_codes` is each value's Unit as `unit_codes_of` numbers it, so each value is taken as
    many times as its Unit was drawn. `values` has no missing value. Between two values, the
    straight line between them, worked as numpy's quantile works it.

    `row_weights`, each value's own weight (such as the Split's stratum weight, every one
    above 0), gives instead each resample's `weighted_quantiles_of` its rows, each row's
    weight its own times the times its Unit was drawn."""
    order = np.argsort(values, kind="stable")
    sorted_values = values[order]
    sorted_codes = unit_codes[order]
    sorted_weights = None if row_weights is None else row_weights[order]
    unit_rows = np.bincount(unit_codes)

    def quantiles_of(unit_counts: np.ndarray) -> list[np.ndarray]:
        totals = unit_counts @ unit_rows
        # np.take keeps each resample's weights side by side in memory, unlike
        # unit_counts[:, codes], which makes every sum along a resample several times slower.
        times_drawn = np.take(unit_counts, sorted_codes, axis=1)
        if sorted_weights is None:
            return _drawn_quantiles_by_row(sorted_values, times_drawn, totals, probabilities)
        return _weighted_quantiles_by_row(sorted_values, times_drawn * sorted_weights, totals,
                                          probabilities)

    return quantiles_of


def _drawn_quantiles_by_row(sorted_values: np.ndarray, times_drawn: np.ndarray,
                            totals: np.ndarray, probabilities: list[float]) -> list[np.ndarray]:
    """The quantiles of `sorted_values` (sorted, no missing value) for each row of
    `times_drawn` (how many times a resample took each value), each row summing to its count
    in `totals`: one array of each resample's quantile per probability."""
    # Each resample's positions are lifted above every earlier resample's, so one sorted
    # search over them all finds, for every resample at once, how many of its values come at
    # or before a position: the sorted value at that position.
    lifts = np.arange(len(times_drawn)) * (int(totals.max()) + 1)
    whole_numbers = np.int64
    if lifts[-1] + totals.max() < 2**31:
        # Narrower whole numbers where they hold every position: twice as quick to sum.
        whole_numbers = np.int32
    # The last of each value's positions among its resample's rows, counted from 1, lifted.
    lifted = np.cumsum(times_drawn, axis=1, dtype=whole_numbers)
    lifted += lifts[:, np.newaxis].astype(whole_numbers)
    lifted = lifted.ravel()
    earlier_values = np.arange(len(times_drawn)) * len(sorted_values)
    quantiles = []
    for probability in probabilities:
        position = (totals - 1) * probability
        below = np.floor(position)
        above = np.minimum(below + 1, totals - 1)
        # Searched for in the same whole numbers, so numpy doesn't copy `lifted` to match.
        lower = np.searchsorted(lifted, (below + lifts).astype(whole_numbers), side="right")
        upper = np.searchsorted(lifted, (above + lifts).astype(whole_numbers), side="right")
        quantiles.append(_between(sorted_values[lower - earlier_values],
                                  sorted_values[upper - earlier_values], position - below))
    return quantiles


def weighted_quantiles_of(values: np.ndarray, weights: np.ndarray,
                          probabilities: list[float]) -> list[float]:
    """The quantile of `values` at each of `probabilities`, each row counting as much as its
    weight in `weights`, such as the Split's stratum weights, so a quantile of rows drawn in
    other shares than the real mix estimates the real mix's: the one function for a weighted
    quantile. `values` has no missing value; each weight is finite and at least 0, and some
    are above 0.

    The weights are first scaled to sum to the rows' count, so only their shares matter. A row
    then fills as many places in the sorted rows as its weight, and the quantile is read at
    the place numpy reads it, the straight line between the two values around it. Equal
    weights give numpy's own quantile, and whole-number weights summing to the rows' count
    give numpy's quantile of each row taken that many times."""
    check_weights(weights, len(values))
    order = np.argsort(values, kind="stable")
    found = _weighted_quantiles_by_row(values[order], weights[order][np.newaxis, :],
                                       np.array([len(values)]), probabilities)
    return [float(quantiles[0]) for quantiles in found]


def check_weights(weights: np.ndarray, rows: int) -> None:
    """Refuse weights that can't weigh `rows` rows: another count of them, a missing or
    negative weight, or none above 0."""
    if len(weights) != rows:
        refuse(f"Weighted measures need one weight for each row, and these rows hold "
               f"{number_text(rows)} values and {number_text(len(weights))} weights.")
    if not np.isfinite(weights).all() or (weights < 0).any() or not (weights > 0).any():
        refuse("Each row's weight must be a number of at least 0, with some above 0, and some "
               "here aren't. Check the column of weights, such as the Split's "
               "split_stratum_weight.")


def _weighted_quantiles_by_row(sorted_values: np.ndarray, weights: np.ndarray,
                               totals: np.ndarray,
                               probabilities: list[float]) -> list[np.ndarray]:
    """The weighted quantiles of `sorted_values` (sorted, no missing value) for each row of
    `weights` (one row of each value's weight per set of rows, such as a resample), each row
    scaled to sum to its count of rows in `totals`: one array of each set's quantile per
    probability. A value fills the places from where the weights before it end to where its
    own ends; the place a quantile is read at is found by counting the ends at or before it,
    for every set at once, so memory holds one boolean per weight. An end within
    `PLACE_TOLERANCE` of the set's rows of a whole place counts as at it, so the rounding of
    summed weights never moves a quantile to the next value: equal weights give numpy's."""
    places = np.cumsum(weights, axis=1)
    places *= (totals / places[:, -1])[:, np.newaxis]
    places -= (totals * PLACE_TOLERANCE)[:, np.newaxis]
    last = len(sorted_values) - 1
    quantiles = []
    for probability in probabilities:
        position = (totals - 1) * probability
        below = np.floor(position)
        above = np.minimum(below + 1, totals - 1)
        lower = np.minimum((places <= below[:, np.newaxis]).sum(axis=1), last)
        upper = np.minimum((places <= above[:, np.newaxis]).sum(axis=1), last)
        quantiles.append(_between(sorted_values[lower], sorted_values[upper], position - below))
    return quantiles


def _between(lower: np.ndarray, upper: np.ndarray, share: np.ndarray) -> np.ndarray:
    """The point `share` of the way from each of `lower` to `upper`, worked from the nearer
    end as numpy's quantile works it, so the two give the same digits."""
    gap = upper - lower
    return np.where(share >= 0.5, upper - gap * (1 - share), lower + gap * share)


def unit_codes_of(units: np.ndarray) -> np.ndarray:
    """Each row's Unit, given in `units`, as a whole number from 0, the Units in sorted
    order: the column of each Unit's count in `unit_resampled_intervals_of`'s batches."""
    return np.unique(units, return_inverse=True)[1]


def _check_two_units(unit_codes: np.ndarray) -> None:
    """Refuse rows of fewer than 2 Units, which can't be resampled."""
    unit_count = len(np.unique(unit_codes))
    if unit_count < 2:
        refuse(f"An interval that resamples whole Units needs at least 2 Units, and these rows "
               f"hold {number_text(unit_count)}. Give each row's Unit key, or use an interval "
               "that resamples rows.")


def _units_drawn(rng: np.random.Generator, unit_count: int, resamples: int) -> np.ndarray:
    """`resamples` resamples' Units, one row each, as many as there are, drawn with
    replacement in one call: the one draw every Unit-resampled interval makes, so the same
    seed gives them all the same resamples. One call of many rows draws the same numbers as
    as many one-row calls (numpy's generator keeps its spare bits between calls)."""
    return rng.integers(0, unit_count, (resamples, unit_count))


def estimate_with_unit_interval_of(values: np.ndarray, units: np.ndarray,
                                   statistic: Callable[[np.ndarray], float],
                                   seed: int, level: float) -> tuple[float, float, float]:
    """`statistic` over `values`, as its estimate and its interval at confidence `level`
    resampling whole Units (`unit_resampled_interval`, seeded by `seed`); with one Unit,
    which can't be resampled, the estimate alone, `(estimate, nan, nan)`. The one function
    for a statistic with its Unit-resampled interval."""
    estimate = statistic(values)
    if len(np.unique(units)) < 2:
        return estimate, math.nan, math.nan
    low, high = unit_resampled_interval(values, units, statistic, seed, level)
    return estimate, low, high


def estimates_with_unit_intervals_of(
        statistics: Callable[[np.ndarray], dict[str, np.ndarray]], units: np.ndarray,
        seed: int, level: float, *,
        resamples: int | None = None,
        observe: Callable[[dict[str, np.ndarray]], None] | None = None
        ) -> dict[str, tuple[float, float, float]]:
    """Each statistic `statistics` gives, by name, as its estimate and its interval at
    confidence `level` resampling whole Units, every statistic measured on the same resamples
    (`unit_resampled_intervals_of`, seeded by `seed`): the one function for several
    statistics with their Unit-resampled intervals. `statistics` takes a batch of resamples'
    Unit counts, as `unit_resampled_intervals_of` gives them. Each estimate is its statistic
    on the rows as they are, each Unit counted once. With one Unit, which can't be
    resampled, or with `resamples=0`, each estimate alone, `(estimate, nan, nan)`. Otherwise,
    `resamples` sets the number of resamples and defaults to `resamples_of(level)`. Each
    resample keeps a Unit's rows together. For example, if a Unit is a customer, selecting
    that customer twice counts all that customer's rows twice. If given, `observe`
    receives measured resamples only."""
    unit_codes = unit_codes_of(units)
    unit_count = int(unit_codes.max()) + 1
    every_unit_once = np.ones((1, unit_count), dtype=np.int32)
    estimates = {name: float(values[0]) for name, values in statistics(every_unit_once).items()}
    if unit_count < 2 or resamples == 0:
        return {name: (estimate, math.nan, math.nan) for name, estimate in estimates.items()}
    found = unit_resampled_intervals_of(statistics, unit_codes, seed, level,
                                        resamples=resamples, observe=observe)
    return {name: (estimate, *found[name]) for name, estimate in estimates.items()}


def _runs_of_rows(starts: np.ndarray, sizes: np.ndarray) -> np.ndarray:
    """The positions `starts[0]` to `starts[0] + sizes[0] - 1`, then the same for each run
    after it, end to end: `starts` [5, 0] and `sizes` [2, 3] give [5, 6, 0, 1, 2]."""
    run_of_position = np.repeat(np.arange(len(sizes)), sizes)
    first_position_of_run = np.cumsum(sizes) - sizes
    step_in_run = np.arange(run_of_position.size) - first_position_of_run[run_of_position]
    return starts[run_of_position] + step_in_run


def holm_adjusted(p_values: list[float]) -> list[float]:
    """Each p-value of one family of declared hypotheses after Holm's adjustment, in the
    order given: the smallest times the family's size, the next times one fewer, and so on,
    each at least the one before (Holm 1979). A family is one Objective's declared
    hypotheses."""
    return _adjusted(p_values, "holm")


def benjamini_hochberg_adjusted(p_values: list[float]) -> list[float]:
    """Each p-value of one family's exploratory findings after the Benjamini-Hochberg
    adjustment, in the order given: each times the family's size over its rank, each at most
    the one ranked after it (Benjamini and Hochberg 1995). A family is one Objective's
    findings that answer no declared hypothesis."""
    return _adjusted(p_values, "fdr_bh")


def _adjusted(p_values: list[float], method: str) -> list[float]:
    """`p_values` after statsmodels' `multipletests` adjustment `method`, refused unless each
    is between 0 and 1."""
    for p_value in p_values:
        if not 0 <= p_value <= 1:
            refuse(f"A p-value must be between 0 and 1, and {number_text(p_value)} isn't, so "
                   "the family can't be adjusted. Check the test that gave it.")
    if not p_values:
        return []
    return [float(p_value) for p_value in multipletests(p_values, method=method)[1]]


def detectable_difference_of(half_width: float, *, level: float = 0.95,
                             judged_at: float | None = None, days: int | None = None,
                             directions: int = 1) -> float:
    """The difference, in the claim's own units, that a two-sided test of it finds
    `DETECTABLE_POWER` (80%) of the time, read from the `half_width` of its interval at
    confidence `level`: that half-width over the level's z is the claim's standard error,
    times (the two-sided z of `judged_at`, z(1 - judged_at / 2), plus the z of 80%). The
    claim is judged at 1 minus `level` unless `judged_at` says otherwise, such as Holm's
    level for a declared hypothesis, so a 95% interval judged at 5% gives
    half-width x 2.80 / 1.96. Where the claim's standard errors were clustered on `days`
    days, the t distribution on the days less one takes the normal's place throughout. Where
    the claim is one direction of a joint test of `directions`, it is the difference that test
    finds at least that often, whatever the other directions hold."""
    if directions > 1:
        reach = _joint_reach_of(level, judged_at, days, directions)
    else:
        distribution = stats.norm if days is None else stats.t(days - 1)
        reach = (_two_sided_reach_of(level, judged_at, days)
                 + float(distribution.ppf(DETECTABLE_POWER)))
    return standard_error_of(half_width, level, days) * reach


def _joint_reach_of(level: float, judged_at: float | None, days: int | None,
                    directions: int) -> float:
    """How many standard errors a difference must be for a joint (Wald) test of `directions`,
    judged at `judged_at` (1 minus `level` unless given), to find it `DETECTABLE_POWER` of the
    time where the other directions add nothing to it: the square root of the noncentrality
    that gives the chi-square, or the F on `days` less one, that power."""
    bar = significance_level_of(level) if judged_at is None else judged_at
    if days is None:
        needed = float(stats.chi2.isf(bar, directions))
        found = partial(stats.ncx2.sf, needed, directions)
        largest = math.sqrt(needed)
    else:
        needed = float(stats.f.isf(bar, directions, days - 1))
        found = partial(stats.ncf.sf, needed, directions, days - 1)
        largest = math.sqrt(directions * needed)
    return float(optimize.brentq(_power_over_the_bar, 0.0, 2 * largest + 5, args=(found,)))


def _power_over_the_bar(reach: float, found: Callable[[float], float]) -> float:
    """How far the power of a difference `reach` standard errors wide is above
    `DETECTABLE_POWER`, where `found` gives a noncentrality's power."""
    return found(reach ** 2) - DETECTABLE_POWER


def power_to_find(difference: float, half_width: float, *, level: float = 0.95,
                  judged_at: float | None = None) -> float:
    """The chance a two-sided test of a claim finds a true `difference` of either sign, read
    from the `half_width` of its interval at confidence `level` and judged at `judged_at` (1
    minus `level` unless given). As checks on it: at a true difference of 0 the power is
    `judged_at` itself, and at the detectable difference it is 80%. Given only for a
    difference the person stated, never for the estimate."""
    reach = _two_sided_reach_of(level, judged_at)
    shift = abs(difference) / standard_error_of(half_width, level)
    return float(stats.norm.sf(reach - shift) + stats.norm.cdf(-reach - shift))


def standard_error_of(half_width: float, level: float, days: int | None = None) -> float:
    """The standard error behind an interval's `half_width` at confidence `level`: over the
    normal's critical value, or the t distribution's on `days` less one where its standard
    errors were clustered by day."""
    if days is None:
        return half_width / normal_reach_of(level)
    return half_width / float(stats.t(days - 1).ppf(interval_ends_of(level)[1]))


def _two_sided_reach_of(level: float, judged_at: float | None,
                        days: int | None = None) -> float:
    """The z, or the t on `days` less one, that a two-sided test judged at `judged_at` (1 minus
    `level` unless given) must pass."""
    distribution = stats.norm if days is None else stats.t(days - 1)
    bar = significance_level_of(level) if judged_at is None else judged_at
    return float(distribution.isf(bar / 2))


def holds_zero(interval: tuple[float, float]) -> bool:
    """Whether `interval` holds zero, so it shows no direction."""
    low, high = interval
    return low <= 0 <= high


def is_alike(interval: tuple[float, float], smallest_difference: float) -> bool:
    """Whether a difference's 90% `interval` sits wholly inside plus or minus the stated
    `smallest_difference`, the two one-sided tests (TOST) at 5% read from the interval: the
    only way a Report says groups are alike. The interval must be made at 90% (1 minus twice
    the 5%), not the Report's 95% interval, which would make the test stricter; this function
    can't tell which level it was given."""
    _check_smallest_difference(smallest_difference)
    low, high = interval
    return bool(-smallest_difference < low and high < smallest_difference)


def means_are_alike(first: np.ndarray, second: np.ndarray, smallest_difference: float, *,
                    judged_at: float = ALIKE_JUDGED_AT) -> bool:
    """Whether two groups' means are alike: statsmodels' two one-sided Welch's t tests
    (`ttost_ind`) find their difference inside plus or minus the stated
    `smallest_difference` at `judged_at`, the same as the difference's Welch interval at 1
    minus twice `judged_at` (90% at 5%) sitting inside it."""
    _check_smallest_difference(smallest_difference)
    p_value = ttost_ind(first, second, -smallest_difference, smallest_difference,
                        usevar="unequal")[0]
    return bool(p_value < judged_at)


def _check_smallest_difference(smallest_difference: float) -> None:
    """Refuse a stated smallest difference that isn't a positive number."""
    if not (math.isfinite(smallest_difference) and smallest_difference > 0):
        refuse(f"The smallest difference that matters must be above 0, and "
               f"{number_text(smallest_difference)} isn't, so no groups can be called "
               "alike. State it in the Target's units, such as 0.5 for half a day when the "
               "Target is in days.")
