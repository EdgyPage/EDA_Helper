"""The distributions table: one row per distribution the suite fits to a measure, each with its
function, the column types it fits, the values it fits, its tier and its Statistics guide
entry.

explore calls `fits_of` on each measure, before and after its transform. It draws a stated,
seeded sample of at most 200,000 rows, fits every row whose column types and range of values
the column meets, and says why each other row wasn't fitted. Each fit is judged three ways,
none of them a normality p-value, which at this many rows rejects any departure however
small:

- its Q–Q points: the fitted distribution's quantiles against the sample's, at 100
  probabilities, and the correlation between the two;
- its AIC rank among the fits of its kind: continuous fits are ranked among themselves and
  count fits among themselves, since a density and a probability aren't on one scale;
- its Anderson–Darling statistic, read as a size of the misfit, with that size per row, which
  doesn't grow with the rows the way the statistic does.

Every fit function has one shape: it takes the present values of a column, all inside its
row's range, and returns a `Fit`. The positive distributions are fitted with their lowest value
fixed at zero, and beta between 0 and 1, so each has the two parameters its guide entry names.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import optimize, special, stats

from .cache import CODED_TYPES, DATE_TYPES, MEASURE_TYPES, exact_quantiles, stated_sample
from .records import Sample
from .refusals import refuse
from .suite_transforms import numbers_of
from .text import number_text

# The most rows a column is fitted on; a longer column is sampled.
FITTED_ROWS = 200_000
# The fewest present values a column is fitted on.
FEWEST_VALUES = 20
# The largest count the count fits take: their Anderson–Darling statistic sums over every
# count from 0 to the largest, so a larger one would cost too much memory.
LARGEST_COUNT = 1_000_000
# The probabilities the Q–Q points are taken at: 0.005, 0.015, ... 0.995.
QQ_PROBABILITIES = (np.arange(100) + 0.5) / 100
# The log of the smallest positive float: the log of a probability too small to hold is taken
# as this, so a far-off value gives a large Anderson–Darling statistic rather than an endless
# one.
LOG_OF_SMALLEST = float(np.log(np.finfo(np.float64).tiny))
# The bounds of the negative binomial's size searched, as a log: from 0.001 up to 100,000,000,
# beyond which it is the Poisson.
LOG_SIZE_BOUNDS = (math.log(1e-3), math.log(1e8))


@dataclass(frozen=True, kw_only=True)
class Fit:
    """One distribution fitted to a column's sampled values by maximum likelihood.

    `parameters` are the fitted parameters by the names its guide entry gives them, such as
    {"mean": 10.1, "standard deviation": 2.0}; `n` is the values fitted. `aic` is
    2 × the number of parameters − 2 × `log_likelihood`: lower is better, and only its
    difference from another fit's on the same values means anything. `anderson_darling` is
    the Anderson–Darling statistic, A², a size of the misfit that grows with n for the same
    misfit; `anderson_darling_per_row` is A² / n, which doesn't. `qq_fitted` and
    `qq_observed` are the fitted distribution's and the values' quantiles at each of
    `QQ_PROBABILITIES`, the points of the Q–Q plot, and `qq_correlation` the correlation
    between them (NaN where either is one value throughout). `discrete` is True for a count
    distribution, whose likelihood is a probability rather than a density.
    """

    distribution: str
    parameters: dict[str, float]
    n: int
    log_likelihood: float
    aic: float
    anderson_darling: float
    anderson_darling_per_row: float
    qq_fitted: np.ndarray
    qq_observed: np.ndarray
    qq_correlation: float
    discrete: bool


@dataclass(frozen=True, kw_only=True)
class DistributionRow:
    """One row of the distributions table: the distribution's `name`, its fit `function`, the
    `column_types` it fits, the `values` it fits (any number, above zero, between 0 and 1, or
    counts), its `tier` (every row is "always": run on every measure it fits) and the file
    name of its Statistics guide entry, in docs/guide/, without its extension."""

    name: str
    function: Callable[[np.ndarray], Fit]
    column_types: tuple[str, ...]
    values: str
    tier: str
    guide_entry: str


@dataclass(frozen=True, kw_only=True)
class DistributionFits:
    """Every fit of one column, on one stated sample of its rows.

    `skew` is the sampled values' skew, bias-corrected, as scipy's `skew(values,
    bias=False)` gives it: 0 for a symmetric column, above 0 for a long right tail (NaN where
    no distribution was fitted). `fits` are in the table's order. `aic_ranks` gives each
    fit's rank among the fits of its kind (continuous or counts), 1 for the lowest AIC, and
    `aic_differences` how far its AIC is above the best of its kind. `not_fitted` gives each
    row that wasn't fitted, with why, in a sentence a Report can show after the
    distribution's name.
    """

    column_type: str
    sample: Sample
    skew: float
    fits: list[Fit]
    aic_ranks: dict[str, int]
    aic_differences: dict[str, float]
    not_fitted: dict[str, str]


# The quantiles every measure is shown by: a skewed measure by its median and quantiles.
QUANTILES = [0.0, 0.01, 0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95, 0.99, 1.0]
QUANTILE_NAMES = ["minimum", "1st percentile", "5th percentile", "10th percentile",
                  "lower quartile", "median", "upper quartile", "90th percentile",
                  "95th percentile", "99th percentile", "maximum"]


def quantiles_table_of(columns: Iterable[tuple[str, pd.Series]]) -> pd.DataFrame:
    """Each measure's rows, missing values and exact `QUANTILES` (named `QUANTILE_NAMES`),
    one row a measure, from `columns`' (name, column) pairs, which may come one at a time so
    a step holds one column at once."""
    rows = []
    for name, column in columns:
        values = numbers_of(column)
        quantiles = dict(zip(QUANTILE_NAMES, exact_quantiles(values, QUANTILES), strict=True))
        rows.append({"column": name, "rows": len(values),
                     "missing": int(np.isnan(values).sum())} | quantiles)
    return pd.DataFrame(rows, columns=["column", "rows", "missing", *QUANTILE_NAMES])


def levels_table_of(columns: Iterable[tuple[str, pd.Series]]) -> pd.DataFrame:
    """Each category's levels, with their rows and share of the rows holding a value, from
    `columns`' (name, column) pairs, which may come one at a time."""
    tables = []
    for name, column in columns:
        counts = column.value_counts(sort=False)
        tables.append(pd.DataFrame({
            "column": name, "level": counts.index.astype(str),
            "rows": counts.to_numpy(dtype=np.int64),
            "share": counts.to_numpy(dtype=float) / max(int(counts.sum()), 1)}))
    if not tables:
        return pd.DataFrame(columns=["column", "level", "rows", "share"])
    return pd.concat(tables, ignore_index=True)


def fits_table_of(fits: DistributionFits) -> pd.DataFrame:
    """One measure's distribution fits as a table: each fit's parameters, AIC and its rank
    and difference, Anderson-Darling misfit and Q-Q correlation, then each distribution not
    fitted with why."""
    rows = []
    for fit in fits.fits:
        rows.append({"distribution": fit.distribution,
                     "parameters": "; ".join(f"{key} {number_text(value)}"
                                             for key, value in fit.parameters.items()),
                     "n": fit.n, "aic": fit.aic, "aic_rank": fits.aic_ranks[fit.distribution],
                     "aic_difference": fits.aic_differences[fit.distribution],
                     "anderson_darling": fit.anderson_darling,
                     "anderson_darling_per_row": fit.anderson_darling_per_row,
                     "qq_correlation": fit.qq_correlation, "not_fitted": ""})
    for distribution, reason in fits.not_fitted.items():
        rows.append({"distribution": distribution, "not_fitted": reason})
    return pd.DataFrame(rows)


def fits_of(values: np.ndarray, column_type: str, seed: int) -> DistributionFits:
    """Every distribution of the table fitted to the column `values` of type `column_type`,
    on a seeded sample of at most 200,000 of its rows, missing values left out, with the
    sample's skew and why each distribution that wasn't fitted wasn't.

    The sample's rows depend only on the column's length and `seed`, so a column and its
    transform, given the same seed, are fitted on the same rows. `values` may be a cached
    column's memmap: only the sampled rows are read.
    """
    if column_type not in MEASURE_TYPES + DATE_TYPES + CODED_TYPES:
        refuse(f"{column_type!r} isn't one of the nine column types, so no distribution can "
               f"be fitted to it. Give one of: {', '.join(MEASURE_TYPES + DATE_TYPES)}, "
               f"{', '.join(CODED_TYPES)}.")
    sample = stated_sample(len(values), FITTED_ROWS, seed)
    present = np.array([], dtype=np.float64)
    if column_type in MEASURE_TYPES:
        sampled = np.asarray(values[sample.rows], dtype=np.float64)
        present = sampled[~np.isnan(sampled)]
    column_reason = _reason_column_not_fitted(present)
    fits = []
    not_fitted = {}
    for row in DISTRIBUTIONS:
        reason = _reason_row_not_fitted(row, column_type, present)
        if reason is None:
            reason = column_reason
        if reason is None:
            fits.append(row.function(present))
        else:
            not_fitted[row.name] = reason
    ranks, differences = _aic_ranks_of(fits)
    skew = math.nan
    if fits:
        skew = float(stats.skew(present, bias=False))
    return DistributionFits(column_type=column_type, sample=sample, skew=skew, fits=fits,
                            aic_ranks=ranks, aic_differences=differences,
                            not_fitted=not_fitted)


def fit_normal(values: np.ndarray) -> Fit:
    """The normal distribution: its mean and standard deviation, the values' own (the
    standard deviation divided by n, as maximum likelihood gives it)."""
    mean = float(np.mean(values))
    deviation = float(np.std(values))
    return _fit_of("normal", stats.norm, {"loc": mean, "scale": deviation},
                   {"mean": mean, "standard deviation": deviation}, values)


def fit_lognormal(values: np.ndarray) -> Fit:
    """The lognormal distribution: the mean and standard deviation of the values' natural
    log, so that the log of the values is normal."""
    logs = np.log(values)
    log_mean = float(np.mean(logs))
    log_deviation = float(np.std(logs))
    return _fit_of("lognormal", stats.lognorm,
                   {"s": log_deviation, "scale": math.exp(log_mean)},
                   {"mean of the log": log_mean,
                    "standard deviation of the log": log_deviation}, values)


def fit_gamma(values: np.ndarray) -> Fit:
    """The gamma distribution: its shape and scale, starting at zero."""
    shape, _, scale = stats.gamma.fit(values, floc=0)
    return _fit_of("gamma", stats.gamma, {"a": shape, "scale": scale},
                   {"shape": float(shape), "scale": float(scale)}, values)


def fit_weibull(values: np.ndarray) -> Fit:
    """The Weibull distribution: its shape and scale, starting at zero."""
    shape, _, scale = stats.weibull_min.fit(values, floc=0)
    return _fit_of("weibull", stats.weibull_min, {"c": shape, "scale": scale},
                   {"shape": float(shape), "scale": float(scale)}, values)


def fit_exponential(values: np.ndarray) -> Fit:
    """The exponential distribution: its scale, starting at zero, which is the values'
    mean."""
    scale = float(np.mean(values))
    return _fit_of("exponential", stats.expon, {"scale": scale}, {"scale": scale}, values)


def fit_beta(values: np.ndarray) -> Fit:
    """The beta distribution between 0 and 1: its two shape parameters, a and b."""
    a, b, _, _ = stats.beta.fit(values, floc=0, fscale=1)
    return _fit_of("beta", stats.beta, {"a": a, "b": b}, {"a": float(a), "b": float(b)},
                   values)


def fit_poisson(values: np.ndarray) -> Fit:
    """The Poisson distribution of counts: its mean, the values' mean."""
    mean = float(np.mean(values))
    return _fit_of("poisson", stats.poisson, {"mu": mean}, {"mean": mean}, values)


def fit_negative_binomial(values: np.ndarray) -> Fit:
    """The negative binomial distribution of counts, as scipy's `nbinom(size, probability)`
    gives it: the count of failures before `size` successes, each success with chance
    `probability`. Its mean is size × (1 − probability) / probability and its variance
    mean + mean² / size, so a small size means counts more spread out than the Poisson's.

    For each size, the most likely probability is size / (size + mean); the size is the one
    that makes the values most likely, searched between 0.001 and 100,000,000."""
    mean = float(np.mean(values))
    tally = np.bincount(values.astype(np.int64))
    counts = np.flatnonzero(tally)
    best = optimize.minimize_scalar(_negative_binomial_minus_log_likelihood,
                                    bounds=LOG_SIZE_BOUNDS, method="bounded",
                                    args=(counts, tally[counts], mean))
    size = math.exp(best.x)
    probability = size / (size + mean)
    return _fit_of("negative_binomial", stats.nbinom, {"n": size, "p": probability},
                   {"size": size, "probability": probability}, values)


def _negative_binomial_minus_log_likelihood(log_size: float, counts: np.ndarray,
                                            occurrences: np.ndarray, mean: float) -> float:
    """Minus the log likelihood of a negative binomial whose size is e to `log_size` and
    whose mean is `mean`, for values that hold each of `counts` as many times as
    `occurrences` says."""
    size = math.exp(log_size)
    probability = size / (size + mean)
    each = (special.gammaln(counts + size) - special.gammaln(size)
            - special.gammaln(counts + 1) + size * math.log(probability)
            + counts * math.log1p(-probability))
    return -float(np.sum(occurrences * each))


def shape_of(fit: Fit) -> stats.rv_continuous | stats.rv_discrete:
    """SciPy's frozen distribution of `fit`, from its fitted parameters by the names its guide
    entry gives them: the one way back from a `Fit` to the distribution it describes, for its
    density, percentiles and chances."""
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
    elif fit.distribution == "beta":
        shape = stats.beta(parameters["a"], parameters["b"])
    elif fit.distribution == "poisson":
        shape = stats.poisson(parameters["mean"])
    else:
        shape = stats.nbinom(parameters["size"], parameters["probability"])
    return shape


def _fit_of(name: str, distribution: stats.rv_continuous | stats.rv_discrete,
            scipy_arguments: dict[str, float], parameters: dict[str, float],
            values: np.ndarray) -> Fit:
    """The `Fit` of scipy's `distribution` fitted to `values`: its likelihood, AIC,
    Anderson–Darling statistic and Q–Q points. `scipy_arguments` are its fitted parameters by
    the keywords scipy names them, such as {"a": 2.5, "scale": 3.0} for the gamma;
    `parameters` are the same by the names its guide entry gives them, such as {"shape": 2.5,
    "scale": 3.0}."""
    discrete = isinstance(distribution, stats.rv_discrete)
    if discrete:
        log_likelihood = float(np.sum(distribution.logpmf(values, **scipy_arguments)))
        anderson_darling = _count_anderson_darling(distribution, scipy_arguments, values)
    else:
        log_likelihood = float(np.sum(distribution.logpdf(values, **scipy_arguments)))
        anderson_darling = _continuous_anderson_darling(distribution, scipy_arguments, values)
    qq_fitted = np.asarray(distribution.ppf(QQ_PROBABILITIES, **scipy_arguments),
                           dtype=np.float64)
    qq_observed = np.array(exact_quantiles(values, list(QQ_PROBABILITIES)))
    return Fit(distribution=name, parameters=parameters, n=len(values),
               log_likelihood=log_likelihood, aic=2 * len(parameters) - 2 * log_likelihood,
               anderson_darling=anderson_darling,
               anderson_darling_per_row=anderson_darling / len(values),
               qq_fitted=qq_fitted, qq_observed=qq_observed,
               qq_correlation=_correlation_of(qq_fitted, qq_observed), discrete=discrete)


def _continuous_anderson_darling(distribution: stats.rv_continuous,
                                 scipy_arguments: dict[str, float],
                                 values: np.ndarray) -> float:
    """The Anderson–Darling statistic of continuous `values` against `distribution` with
    `scipy_arguments`, by NIST's formula: A² = −n − Σ (2i − 1) / n × [ln F(y_i) +
    ln(1 − F(y_(n+1−i)))], the values sorted, each log taken from the distribution's own log
    functions so the tails keep their precision."""
    ordered = np.sort(values)
    n = len(ordered)
    log_below = np.maximum(distribution.logcdf(ordered, **scipy_arguments), LOG_OF_SMALLEST)
    log_above = np.maximum(distribution.logsf(ordered, **scipy_arguments), LOG_OF_SMALLEST)
    weights = 2 * np.arange(1, n + 1) - 1
    return float(-n - np.sum(weights * (log_below + log_above[::-1])) / n)


def _count_anderson_darling(distribution: stats.rv_discrete,
                            scipy_arguments: dict[str, float], values: np.ndarray) -> float:
    """The Anderson–Darling statistic of counts against the count `distribution` with
    `scipy_arguments`: its definition, A² = n ∫ (S − F)² / (F (1 − F)) dF, with the integral
    taken over the distribution's counts 0 to the largest value, each weighted by its fitted
    chance: n Σ (S_j − F_j)² p_j / (F_j (1 − F_j)), where S_j is the share of values at or
    below j, F_j the fitted chance of j or less, and p_j the fitted chance of j. A count
    whose F_j (1 − F_j) is too small to hold adds nothing."""
    n = len(values)
    cells = np.arange(int(np.max(values)) + 1)
    share_at_or_below = np.cumsum(np.bincount(values.astype(np.int64))) / n
    at_or_below = distribution.cdf(cells, **scipy_arguments)
    spread = at_or_below * distribution.sf(cells, **scipy_arguments)
    counted = spread > 0
    terms = ((share_at_or_below[counted] - at_or_below[counted]) ** 2
             * distribution.pmf(cells[counted], **scipy_arguments) / spread[counted])
    return float(n * np.sum(terms))


def _correlation_of(first: np.ndarray, second: np.ndarray) -> float:
    """The correlation of two sets of points, NaN where either is one value throughout."""
    if np.ptp(first) == 0 or np.ptp(second) == 0:
        return math.nan
    return float(np.corrcoef(first, second)[0, 1])


def _aic_ranks_of(fits: list[Fit]) -> tuple[dict[str, int], dict[str, float]]:
    """Each fit's rank by AIC among the fits of its kind, continuous or counts, 1 the lowest,
    and how far its AIC is above the lowest of its kind."""
    ranks = {}
    differences = {}
    for discrete in (False, True):
        kind = sorted((fit for fit in fits if fit.discrete == discrete),
                      key=lambda fit: fit.aic)
        for rank, fit in enumerate(kind, start=1):
            ranks[fit.distribution] = rank
            differences[fit.distribution] = fit.aic - kind[0].aic
    return ranks, differences


def _reason_column_not_fitted(present: np.ndarray) -> str | None:
    """Why no distribution can be fitted to a measure's present sampled values, or None
    where one can."""
    if len(present) < FEWEST_VALUES:
        return (f"only {number_text(len(present))} values were present in the sample, and a "
                f"fit needs at least {number_text(FEWEST_VALUES)}")
    if np.min(present) == np.max(present):
        return "every value is the same, so there is no spread to fit"
    return None


def _reason_row_not_fitted(row: DistributionRow, column_type: str,
                           present: np.ndarray) -> str | None:
    """Why `row` can't be fitted to a column of `column_type` with these present values, or
    None where it can (as far as its own column types and values go)."""
    if column_type not in row.column_types:
        return (f"it fits only {' and '.join(row.column_types)} columns, and this column is "
                f"{column_type}")
    if len(present) == 0 or _is_inside(row.values, present):
        return None
    return VALUES_REASONS[row.values]


def _is_inside(values_fitted: str, present: np.ndarray) -> bool:
    """Whether every one of the `present` values lies inside the values a row fits."""
    if values_fitted == "above zero":
        return bool(np.min(present) > 0)
    if values_fitted == "between 0 and 1":
        return bool(np.min(present) > 0 and np.max(present) < 1)
    if values_fitted == "counts":
        return bool(np.min(present) >= 0 and np.max(present) <= LARGEST_COUNT
                    and np.all(present == np.floor(present)))
    return True


# Why a row wasn't fitted to a column whose values go outside those it fits.
VALUES_REASONS = {
    "above zero": "it fits only values above zero, and this column has zero or negative values",
    "between 0 and 1": ("it fits only values between 0 and 1, and this column has values "
                        "outside them"),
    "counts": (f"it fits only counts, whole numbers from 0 to {number_text(LARGEST_COUNT)}, "
               "and this column has other values"),
}

# The table: a distribution is added with one function, one row, one Statistics
# guide entry and one test.
DISTRIBUTIONS = (
    DistributionRow(name="normal", function=fit_normal, column_types=MEASURE_TYPES,
                    values="any number", tier="always", guide_entry="normal-distribution"),
    DistributionRow(name="lognormal", function=fit_lognormal, column_types=MEASURE_TYPES,
                    values="above zero", tier="always", guide_entry="lognormal-distribution"),
    DistributionRow(name="gamma", function=fit_gamma, column_types=MEASURE_TYPES,
                    values="above zero", tier="always", guide_entry="gamma-distribution"),
    DistributionRow(name="weibull", function=fit_weibull, column_types=MEASURE_TYPES,
                    values="above zero", tier="always", guide_entry="weibull-distribution"),
    DistributionRow(name="exponential", function=fit_exponential, column_types=MEASURE_TYPES,
                    values="above zero", tier="always",
                    guide_entry="exponential-distribution"),
    DistributionRow(name="beta", function=fit_beta, column_types=MEASURE_TYPES,
                    values="between 0 and 1", tier="always", guide_entry="beta-distribution"),
    DistributionRow(name="poisson", function=fit_poisson, column_types=("integer",),
                    values="counts", tier="always", guide_entry="poisson-distribution"),
    DistributionRow(name="negative_binomial", function=fit_negative_binomial,
                    column_types=("integer",), values="counts", tier="always",
                    guide_entry="negative-binomial-distribution"),
)
