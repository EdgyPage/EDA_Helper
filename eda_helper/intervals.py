"""The intervals and adjustments every claim shares: the one bootstrap interval, the block
bootstrap, the interval that resamples whole Units, and Holm over declared hypotheses and
Benjamini-Hochberg over the rest, each over one family, the run's Objective.

Every interval here is a 95% percentile interval from `RESAMPLES` resamples, seeded, so the
Report states the seed and the count beside it; the block bootstrap also gives the block
length it chose. Each resample is drawn and measured one at a time, so memory stays at one
resample's rows however many resamples there are. Each method's Statistics guide entry names
its sources.
"""

from __future__ import annotations

import math
from collections.abc import Callable

import numpy as np
from statsmodels.stats.multitest import multipletests

from .refusals import refuse

# How many resamples every bootstrap here draws, which the Report states with the seed.
RESAMPLES = 2000


def bootstrap_interval(groups: list[np.ndarray], statistic: Callable[[list[np.ndarray]], float],
                       seed: int) -> tuple[float, float]:
    """The 95% percentile bootstrap interval of `statistic` over `groups`, seeded: the one
    bootstrap interval. Each resample draws every group's rows with replacement from that
    group alone, at its own size, and `statistic` takes the resampled groups in the order
    given; one group is the list of one. A group's rows may be values or rows of a 2-D array.
    The interval runs from the 2.5th to the 97.5th percentile of `RESAMPLES` resamples
    (Efron and Tibshirani 1993, ch. 13). It is `(nan, nan)` when `statistic` gives no
    finite value on some resample, such as a group too small to vary."""
    rng = np.random.default_rng(seed)
    replicates = np.empty(RESAMPLES)
    for resample in range(RESAMPLES):
        drawn = [group[rng.integers(0, len(group), len(group))] for group in groups]
        replicates[resample] = statistic(drawn)
    return _percentile_interval(replicates)


def _percentile_interval(replicates: np.ndarray) -> tuple[float, float]:
    """The 2.5th and 97.5th percentiles of the bootstrap's `replicates`, or `(nan, nan)` when
    any replicate isn't finite."""
    if not np.isfinite(replicates).all():
        return (float("nan"), float("nan"))
    low, high = np.quantile(replicates, [0.025, 0.975])
    return (float(low), float(high))


def block_bootstrap_interval(series: list[np.ndarray],
                             statistic: Callable[[list[np.ndarray]], float],
                             seed: int) -> tuple[float, float, int]:
    """The 95% moving-block bootstrap interval of `statistic` over `series`, each in time
    order, seeded, and the block length it chose, which the Report states. Each resample
    rebuilds every series from blocks of that many neighbouring values drawn from the series
    itself, so values that move together stay together (Kunsch 1989); one series is the list
    of one. The block length is the longest `block_length_of` gives any series. The interval
    runs from the 2.5th to the 97.5th percentile of `RESAMPLES` resamples, and is
    `(nan, nan)` when `statistic` gives no finite value on some resample."""
    length = max(block_length_of(one_series) for one_series in series)
    rng = np.random.default_rng(seed)
    replicates = np.empty(RESAMPLES)
    for resample in range(RESAMPLES):
        drawn = [one_series[_block_rows(len(one_series), length, rng)]
                 for one_series in series]
        replicates[resample] = statistic(drawn)
    low, high = _percentile_interval(replicates)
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
               f"series has {size}. Use a longer span of time, or a finer grain.")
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
                            seed: int) -> tuple[float, float]:
    """The 95% interval of `statistic` over `values`, resampling whole Units (or locations),
    each row's Unit given in `units`, seeded. Each resample draws as many Units as there are,
    with replacement, and takes every row of each Unit drawn, so rows of one Unit, which move
    together, stay together (Cameron and Miller 2015). `values` may be one value a row or a
    2-D array of rows. The interval runs from the 2.5th to the 97.5th percentile of
    `RESAMPLES` resamples, and is `(nan, nan)` when `statistic` gives no finite value on some
    resample. Refused with fewer than 2 Units."""
    unit_codes = np.unique(units, return_inverse=True)[1]
    rows_by_unit = np.argsort(unit_codes, kind="stable")
    unit_sizes = np.bincount(unit_codes)
    if len(unit_sizes) < 2:
        refuse("An interval that resamples whole Units needs at least 2 Units, and these rows "
               "hold 1. Give each row's Unit key, or use an interval that resamples rows.")
    unit_starts = np.cumsum(unit_sizes) - unit_sizes
    rng = np.random.default_rng(seed)
    replicates = np.empty(RESAMPLES)
    for resample in range(RESAMPLES):
        drawn = rng.integers(0, len(unit_sizes), len(unit_sizes))
        rows = rows_by_unit[_runs_of_rows(unit_starts[drawn], unit_sizes[drawn])]
        replicates[resample] = statistic(values[rows])
    return _percentile_interval(replicates)


def estimate_with_unit_interval_of(values: np.ndarray, units: np.ndarray,
                                   statistic: Callable[[np.ndarray], float],
                                   seed: int) -> tuple[float, float, float]:
    """`statistic` over `values`, as its estimate and its 95% interval resampling whole Units
    (`unit_resampled_interval`, seeded by `seed`); with one Unit, which can't be resampled,
    the estimate alone, `(estimate, nan, nan)`. The one function for a statistic with its
    Unit-resampled interval."""
    estimate = statistic(values)
    if len(np.unique(units)) < 2:
        return estimate, math.nan, math.nan
    low, high = unit_resampled_interval(values, units, statistic, seed)
    return estimate, low, high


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
            refuse(f"A p-value must be between 0 and 1, and {p_value} isn't, so the family "
                   "can't be adjusted. Check the test that gave it.")
    if not p_values:
        return []
    return [float(p_value) for p_value in multipletests(p_values, method=method)[1]]
