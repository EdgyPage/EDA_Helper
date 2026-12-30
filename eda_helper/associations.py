"""One association matrix across column types, each cell labelled with its measure and its
interval, computed a pair of columns at a time from the columns `open_clean_dataset` gives.

How strongly two columns go together is measured by what their types allow, so the measures
are not on one scale and each cell names its own:

- two numbers: Pearson's r (a straight-line association) and Spearman's rho (one that only
  rises or falls), each with Fisher's z interval;
- a number and a category: the correlation ratio eta, bias-corrected, the square root of
  omega squared, the share of the number's spread that goes with the category less what
  chance alone puts between its levels, with omega squared's interval;
- a number and a yes/no column: the point-biserial r, Pearson's r of the number against 0 for
  no and 1 for yes;
- two categories, or a category and a yes/no or ordered column: Cramér's V with Bergsma's
  correction, which takes out the association chance alone puts in, with a bootstrap
  interval centred on the estimate;
- an ordered column against a number, a yes/no column or another ordered column: Spearman's
  rho, which reads the ordered column's levels in their order.

Each interval is made at the confidence `level` the function is given (0.95 for a 95% interval).
A `level` of None requests only the estimate.
Each pair reads only the rows where both columns have a value, two whole columns in memory at a
time (8 bytes a row each, and a few such copies while Spearman's rho ranks them). Each measure's
Statistics guide entry names its source and how its interval is made. Cramér's V as the effect
size of Mood's median test is `effect_sizes.py`'s, on that test's own table; here it is the
association between two columns.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats

from .effect_sizes import bias_corrected_v_of, centred_root_interval_of, omega_squared
from .intervals import normal_reach_of, resamples_of
from .refusals import refuse
from .suite_transforms import is_number_dtype, numbers_of
from .text import number_text

# The fewest rows both columns must have: Fisher's z interval divides by n - 3.
FEWEST_PAIRED_ROWS = 4
# Fisher's z of Spearman's rho has a variance of about 1.06 / (n - 3) (Fieller, Hartley and
# Pearson 1957).
SPEARMAN_VARIANCE = 1.06
# The columns of the matrix's table, one row per pair of columns and measure.
MATRIX_COLUMNS = ["first", "second", "measure", "estimate", "low", "high", "interval method",
                  "n", "note"]
NO_INTERVAL = (math.nan, math.nan)
# How far rounding alone can move a measure; a row that breaks a perfect pattern moves it more.
ROUNDING = 1e-12
# How far from 0 a measure is large, and how near it is small (Cohen 1988's sizes of r).
STRONG_FROM = 0.5
WEAK_UNDER = 0.3
STRENGTH_RULE = (f"A pair is called strong only where all of its interval is {STRONG_FROM} or "
                 f"more from 0, and weak where all of it is within {WEAK_UNDER} of 0.")
# The correlation ratio's name in the matrix, corrected for chance as Cramér's V is.
CORRELATION_RATIO = "correlation ratio eta, bias-corrected"


@dataclass(frozen=True, kw_only=True)
class Association:
    """How strongly two columns go together, by one measure, with an optional interval.
    `measure` names it, such as "Pearson r". `interval_method` says how the interval was made,
    as the Report states it. `n` counts rows with values in both columns, less any the note
    says were left out. With `level=None`, both interval bounds are NaN and `interval_method`
    is empty. When the measure can't be taken, its estimate is also NaN and `note` says why."""

    first: str
    second: str
    measure: str
    estimate: float
    interval: tuple[float, float]
    interval_method: str
    n: int
    note: str = ""


def pearson(first: pd.Series, second: pd.Series, level: float | None) -> Association:
    """Pearson's r between two number columns, with Fisher's z interval (SciPy's) at
    confidence `level`. Use `level=None` for the estimate alone."""
    return _pearson_as("Pearson r", first, second, level)


def spearman(first: pd.Series, second: pd.Series, level: float | None) -> Association:
    """Spearman's rho between two number or ordered columns (an ordered column by its
    levels' order), with Fisher's z interval at confidence `level`, at Fieller, Hartley and
    Pearson's (1957) variance, 1.06 / (n - 3). Use `level=None` for the estimate alone."""
    x, y = _values_both_have(first, second)
    reason = _why_unmeasurable(first.name, x, second.name, y)
    if reason is not None:
        return _unmeasurable_association(first, second, "Spearman rho", len(x), reason)
    rho = float(stats.spearmanr(x, y).statistic)
    interval, method = NO_INTERVAL, ""
    if level is not None:
        margin = normal_reach_of(level) * math.sqrt(SPEARMAN_VARIANCE / (len(x) - 3))
        interval = _fisher_z_interval(rho, margin)
        method = "Fisher's z, variance 1.06 / (n - 3)"
    return Association(first=first.name, second=second.name, measure="Spearman rho",
                       estimate=rho, interval=interval, interval_method=method, n=len(x))


def point_biserial(yes_no: pd.Series, number: pd.Series, level: float | None) -> Association:
    """The point-biserial r between a yes/no column and a number column: Pearson's r with no
    as 0 and yes as 1, with Fisher's z interval (SciPy's) at confidence `level`.
    Use `level=None` for the estimate alone."""
    if kind_of(yes_no) != "yes/no":
        refuse(f"The point-biserial r reads a yes/no column first, and {yes_no.name} isn't "
               "one.")
    return _pearson_as("point-biserial r", yes_no, number, level)


def correlation_ratio(category: pd.Series, number: pd.Series, seed: int,
                      level: float | None) -> Association:
    """The correlation ratio eta, bias-corrected, between a category column and a number
    column: the square root of omega squared, the share of the number's sum of squares that
    lies between the category's levels less what chance alone puts there, as Bergsma's
    correction corrects Cramér's V. Uncorrected, a category of many small levels reads as
    linked to any number. Its interval is the square root of omega squared's at confidence
    `level` (`effect_sizes.omega_squared`), seeded for when that is a bootstrap one. Use
    `level=None` for the estimate alone. A category level with one row is left out, and the
    note says so."""
    codes, values = _values_both_have(category, number)
    reason = _why_unmeasurable(category.name, codes, number.name, values)
    if reason is not None:
        return _unmeasurable_association(category, number, CORRELATION_RATIO,
                                         len(codes), reason)
    groups = _values_by_code_of(codes, values)
    kept = [group for group in groups if len(group) >= 2]
    note = ""
    if len(kept) < len(groups):
        note = f"{number_text(len(groups) - len(kept))} level(s) with one row left out."
    if len(kept) < 2 or all(np.ptp(group) == 0 for group in kept):
        reason = (f"{number.name} doesn't vary within the levels of {category.name} that "
                  "have two or more rows, so eta would be 1 but no interval can be made.")
        return _unmeasurable_association(category, number, CORRELATION_RATIO,
                                         len(codes), reason)
    share = omega_squared(kept, seed, level)
    low, high = share.interval
    return Association(first=category.name, second=number.name,
                       measure=CORRELATION_RATIO, estimate=math.sqrt(share.estimate),
                       interval=(math.sqrt(low), math.sqrt(high)),
                       interval_method=share.interval_method, n=share.n, note=note)


def cramers_v(first: pd.Series, second: pd.Series, seed: int,
              level: float | None) -> Association:
    """Cramér's V between two category columns, with Bergsma's (2013) correction for the
    association chance alone puts in (`effect_sizes.bias_corrected_v_of`), and a percentile
    bootstrap interval at confidence `level`, seeded, centred on the estimate in V squared
    (`effect_sizes.centred_root_interval_of`). Use `level=None` for the estimate alone.

    Each resample draws as many rows as the table holds, each falling in a cell with the
    cell's share: the same as resampling the rows, at the cost of the table's cells rather
    than of every row, which is why it doesn't call `intervals.bootstrap_interval`."""
    x, y = _values_both_have(first, second)
    reason = _why_unmeasurable(first.name, x, second.name, y)
    if reason is not None:
        return _unmeasurable_association(first, second, "Cramér's V, bias-corrected", len(x),
                                         reason)
    table = _table_of(x.astype(np.int64), y.astype(np.int64))
    interval, method = NO_INTERVAL, ""
    if level is not None:
        interval = _table_bootstrap_interval(table, seed, level)
        method = ("percentile bootstrap of the table, centred on the estimate, "
                  f"{number_text(resamples_of(level))} resamples, "
                  f"seed {seed}, since no analytic interval exists")
    return Association(first=first.name, second=second.name,
                       measure="Cramér's V, bias-corrected",
                       estimate=bias_corrected_v_of(table), interval=interval,
                       interval_method=method, n=len(x))


def is_perfect(estimate: float) -> bool:
    """Whether an association's `estimate` is 1 or -1, to within rounding."""
    return abs(estimate) >= 1 - ROUNDING


def interval_holds(estimate: float, low: float, high: float) -> bool:
    """Whether the interval `low` to `high` holds `estimate`, to within rounding; no interval
    holds none."""
    return low - ROUNDING <= estimate <= high + ROUNDING


def strength_sentence_of(estimate: float, low: float, high: float) -> str:
    """How strong one of the strongest pairs is, as its interval shows (`STRENGTH_RULE`), and,
    where it is perfect, what that often means."""
    if math.isnan(low):
        sentence = "It has no interval, so how strong it is isn't known."
    elif max(low, -high) >= STRONG_FROM:
        sentence = f"It is strong: all of its interval is {STRONG_FROM} or more from 0."
    elif max(-low, high) < WEAK_UNDER:
        sentence = ("It is among the strongest found, though weak: all of its interval is "
                    f"within {WEAK_UNDER} of 0.")
    else:
        sentence = ("It is among the strongest found, and isn't shown to be strong: its "
                    f"interval comes within {STRONG_FROM} of 0.")
    if low <= 0 <= high:
        sentence += " Its interval reaches 0, so the two may not go together at all."
    if is_perfect(estimate):
        sentence += (" The two go together perfectly, which often means that one column is "
                     "made from the other or says the same thing.")
    return sentence


def association_matrix(columns: dict[str, pd.Series], seed: int,
                       level: float | None) -> pd.DataFrame:
    """Every pair of `columns`, each measured as its two types call for (see the module's
    docstring), as one table: a row per pair and measure, the pair in the order given, with
    its measure, estimate, interval at confidence `level`, how the interval was made, its
    rows and any note. A `level` of None gives the same estimates without intervals.
    Two number columns get two rows, Pearson's r then Spearman's rho. The bootstrap
    intervals are seeded with `seed`. A date or any column that isn't a number, a category,
    an ordered category or a yes/no column is refused."""
    # Every column's kind first, so a date is refused before any pair is measured.
    for series in columns.values():
        kind_of(series)
    names = list(columns)
    rows = []
    for position, first in enumerate(names):
        for second in names[position + 1:]:
            for association in _associations_of_pair(columns[first], columns[second], seed,
                                                     level):
                rows.append([first, second, association.measure, association.estimate,
                             association.interval[0], association.interval[1],
                             association.interval_method, association.n, association.note])
    return pd.DataFrame(rows, columns=MATRIX_COLUMNS)


def kind_of(series: pd.Series) -> str:
    """What a column is, as the matrix reads it: "number" (a float or integer column),
    "yes/no" (a category of False and True), "ordinal" (an ordered category) or "category".
    Refused for anything else, such as a date."""
    dtype = series.dtype
    if isinstance(dtype, pd.CategoricalDtype):
        if list(dtype.categories) == [False, True]:
            return "yes/no"
        if dtype.ordered:
            return "ordinal"
        return "category"
    if is_number_dtype(dtype):
        return "number"
    if pd.api.types.is_datetime64_any_dtype(dtype):
        refuse(f"{series.name} is a date, and an association is measured between numbers "
               "and categories. Use the columns prepare makes from a date instead, such as "
               "its day of the week or its days since the first date.")
    refuse(f"{series.name} is neither a number nor a category (it is {dtype}), so it has no "
           "association measure.")


def _associations_of_pair(first: pd.Series, second: pd.Series, seed: int,
                          level: float | None) -> list[Association]:
    """The association measures of one pair of columns, as their two types call for, each
    with its interval at confidence `level`."""
    kinds = (kind_of(first), kind_of(second))
    if kinds == ("number", "number"):
        return [pearson(first, second, level), spearman(first, second, level)]
    if "number" in kinds:
        number, other = first, second
        if kinds[1] == "number":
            number, other = second, first
        return [_association_with_number(other, number, seed, level)]
    if "category" in kinds or kinds == ("yes/no", "yes/no"):
        return [cramers_v(first, second, seed, level)]
    return [spearman(first, second, level)]


def _association_with_number(other: pd.Series, number: pd.Series, seed: int,
                             level: float | None) -> Association:
    """The measure of a number column against a column that isn't one, with its interval
    at confidence `level`."""
    kind = kind_of(other)
    if kind == "yes/no":
        return point_biserial(other, number, level)
    if kind == "ordinal":
        return spearman(other, number, level)
    return correlation_ratio(other, number, seed, level)


def _pearson_as(measure: str, first: pd.Series, second: pd.Series,
                level: float | None) -> Association:
    """Pearson's r between two columns, named `measure`, with Fisher's z interval (SciPy's)
    at confidence `level`."""
    x, y = _values_both_have(first, second)
    reason = _why_unmeasurable(first.name, x, second.name, y)
    if reason is not None:
        return _unmeasurable_association(first, second, measure, len(x), reason)
    result = stats.pearsonr(x, y)
    interval, method = NO_INTERVAL, ""
    if level is not None:
        bounds = result.confidence_interval(level)
        interval = (float(bounds.low), float(bounds.high))
        method = "Fisher's z"
    return Association(first=first.name, second=second.name, measure=measure,
                       estimate=float(result.statistic), interval=interval,
                       interval_method=method, n=len(x))


def _values_both_have(first: pd.Series, second: pd.Series) -> tuple[np.ndarray, np.ndarray]:
    """The two columns' values in the rows where both have one."""
    x = numbers_of(first)
    y = numbers_of(second)
    both = ~np.isnan(x) & ~np.isnan(y)
    return x[both], y[both]


def _why_unmeasurable(first_name: str, x: np.ndarray, second_name: str,
                      y: np.ndarray) -> str | None:
    """Why no measure can be taken of these two columns' values, or None when one can."""
    if len(x) < FEWEST_PAIRED_ROWS:
        return (f"Only {number_text(len(x))} rows have both columns, and a measure with its "
                f"interval needs {number_text(FEWEST_PAIRED_ROWS)}.")
    for name, values in ((first_name, x), (second_name, y)):
        if np.ptp(values) == 0:
            return f"{name} holds only one value in the rows both columns have."
    return None


def _unmeasurable_association(first: pd.Series, second: pd.Series, measure: str, n: int,
                  reason: str) -> Association:
    """An association that couldn't be measured, NaN, with the reason in its note."""
    return Association(first=first.name, second=second.name, measure=measure,
                       estimate=math.nan, interval=NO_INTERVAL, interval_method="", n=n,
                       note=reason)


def _fisher_z_interval(estimate: float, margin: float) -> tuple[float, float]:
    """A correlation's interval: `margin` either side of its Fisher's z, turned back; a
    perfect correlation's is the one point, as its z is infinite."""
    if abs(estimate) == 1:
        return (estimate, estimate)
    centre = math.atanh(estimate)
    return (math.tanh(centre - margin), math.tanh(centre + margin))


def _values_by_code_of(codes: np.ndarray, values: np.ndarray) -> list[np.ndarray]:
    """The values of each level present in `codes`, in the levels' order."""
    order = np.argsort(codes, kind="stable")
    sorted_codes = codes[order]
    starts = np.flatnonzero(np.diff(sorted_codes)) + 1
    return np.split(values[order], starts)


def _table_of(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """The cross-table of two columns' codes: rows by `x`'s levels, columns by `y`'s."""
    width = int(y.max()) + 1
    counts = np.bincount(x * width + y, minlength=(int(x.max()) + 1) * width)
    return counts.reshape(-1, width)


def _table_bootstrap_interval(table: np.ndarray, seed: int,
                              level: float) -> tuple[float, float]:
    """The percentile bootstrap interval at confidence `level` of the corrected Cramér's V of
    `table`, from `intervals.resamples_of(level)` tables each drawn with the table's own
    shares and size, centred on the estimate in V squared
    (`effect_sizes.centred_root_interval_of`): each drawn table puts chance's association in
    a second time, so with many sparse levels the plain percentile interval sits wholly above
    the estimate. NaN when some resample's V can't be taken, as
    `intervals.bootstrap_interval` does."""
    rng = np.random.default_rng(seed)
    rows = int(table.sum())
    shares = table.ravel() / rows
    replicates = np.empty(resamples_of(level))
    for resample in range(len(replicates)):
        drawn = rng.multinomial(rows, shares).reshape(table.shape)
        replicates[resample] = bias_corrected_v_of(drawn)
    return centred_root_interval_of(replicates, bias_corrected_v_of(table), level)

