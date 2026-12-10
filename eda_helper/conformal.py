"""Calibrate prediction intervals and sets on the Validation part."""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd
from scipy import stats

from .cache import stated_sample
from .intervals import interval_ends_of, unit_codes_of, unit_resampled_intervals_of
from .refusals import refuse
from .segments import Segment
from .suite_models import (NUMBER_TYPES, PREDICT_ROWS, TRAINING, FittedModel, ModelRows,
                           _quantile_model, _terms_of, predict_quantile)
from .suite_transforms import SKEW_LIMIT
from .text import number_text, percent_text

# The share of future outcomes the prediction interval or set aims to cover by default.
DEFAULT_COVERAGE = 0.90
# The recommended range. The Run file warns about values outside it.
COVERAGE_RANGE = (0.80, 0.99)
# The fewest Validation rows for a Grouping column level to get its own quantile.
MIN_LEVEL_VALIDATION_ROWS = 500

# A clustered bootstrap with very few Units can give spuriously tight intervals.
_MIN_COVERAGE_UNITS = 10
_QUANTILE_REPLAY_BYTES = 32 * 2**20
_QUANTILE_FIT_BYTES = 128 * 2**20
_FLOAT_BYTES = np.dtype(np.float64).itemsize
# The quantile solver can hold its design, reweighted designs and work arrays together.
_FIT_ROW_ARRAYS = 5
_FIT_SQUARE_ARRAYS = 8
_FIT_HISTORY_VECTORS = 1_000

_MIN_LEVEL_TEXT = number_text(MIN_LEVEL_VALIDATION_ROWS)
_SMALL_LEVEL = (f"Used pooled Validation rows for a level with fewer than "
                f"{_MIN_LEVEL_TEXT} rows.")
_UNSEEN_LEVEL = "Used pooled Validation rows for a level unseen on Validation."
_BOTH_LEVELS = ("Used pooled Validation rows for unseen levels and levels with fewer than "
                f"{_MIN_LEVEL_TEXT} rows.")


@dataclass(frozen=True, kw_only=True)
class _Calibration:
    """One pooled score and one score per eligible level of each Grouping column.

    A level's score is missing when it was seen but had too few Validation rows.
    """

    pooled: float
    by_group: dict[str, pd.Series]

    def scores_for(self, count: int, grouping: pd.DataFrame | None,
                   ) -> tuple[np.ndarray, np.ndarray]:
        """The largest level score per row, with a reason where a level uses the pool."""
        if not self.by_group:
            return np.full(count, self.pooled), np.full(count, None, dtype=object)
        scores = np.full(count, -np.inf)
        small = np.zeros(count, dtype=bool)
        unseen = np.zeros(count, dtype=bool)
        for name, level_scores in self.by_group.items():
            if grouping is None or name not in grouping:
                unseen[:] = True
                np.maximum(scores, self.pooled, out=scores)
                continue
            positions = _level_positions(level_scores.index, grouping[name])
            found = np.append(level_scores.to_numpy(), np.nan)[positions]
            missing = np.isnan(found)
            unknown = positions == -1
            unseen |= unknown
            small |= missing & ~unknown
            found[missing] = self.pooled
            np.maximum(scores, found, out=scores)
        reasons = np.select([small & unseen, unseen, small],
                            [_BOTH_LEVELS, _UNSEEN_LEVEL, _SMALL_LEVEL], default=None)
        return scores, reasons


@dataclass(frozen=True, kw_only=True)
class ConformalIntervals:
    """Validation calibration for numeric prediction intervals."""

    calibration: _Calibration
    uses_quantile_ends: bool

    def intervals(
        self, predictions: np.ndarray, *, grouping: pd.DataFrame | None = None,
        quantile_ends: tuple[np.ndarray, np.ndarray] | None = None,
    ) -> pd.DataFrame:
        """Return lower and upper ends and the pooled fallback reason in prediction order.

        Supply the two fitted quantile ends again when the calibration used them.
        A lower end above its upper end denotes an empty interval after calibration.
        """
        if self.uses_quantile_ends != (quantile_ends is not None):
            refuse("Use the same kind of prediction on new rows as on Validation. Supply both "
                   "fitted quantile ends if Validation used them.")
        scores, reasons = self.calibration.scores_for(len(predictions), grouping)
        lower, upper = _ordered_ends(predictions, quantile_ends)
        return pd.DataFrame({"lower": lower - scores, "upper": upper + scores,
                             "uncertain_because": pd.Series(reasons, dtype=object)})


@dataclass(frozen=True, kw_only=True)
class ConformalSets:
    """Validation calibration for class prediction sets."""

    calibration: _Calibration

    def prediction_sets(self, chances: pd.DataFrame, *,
                        grouping: pd.DataFrame | None = None) -> pd.DataFrame:
        """Return a list of qualifying class labels and the pooled fallback reason per row."""
        scores, reasons = self.calibration.scores_for(len(chances), grouping)
        included = chances.to_numpy() >= -scores[:, None]
        sets = _included_classes(included, chances.columns.to_numpy())
        return pd.DataFrame({"prediction_set": sets, "uncertain_because": pd.Series(
            reasons, index=chances.index, dtype=object)}, index=chances.index)


def calibrate_intervals(
    actual: np.ndarray, predictions: np.ndarray, *, coverage: float = DEFAULT_COVERAGE,
    grouping: pd.DataFrame | None = None,
    quantile_ends: tuple[np.ndarray, np.ndarray] | None = None,
) -> ConformalIntervals:
    """Calibrate on Validation rows in the same order across inputs.

    With fitted quantile ends, use each outcome's larger signed miss from either end.
    Otherwise the score is the absolute miss from the point prediction.
    """
    lower, upper = _ordered_ends(predictions, quantile_ends)
    scores = np.subtract(lower, actual, dtype=float)
    np.maximum(scores, np.subtract(actual, upper, dtype=float), out=scores)
    return ConformalIntervals(calibration=_calibration_of(scores, coverage, grouping),
                              uses_quantile_ends=quantile_ends is not None)


def calibrate_sets(
    actual: np.ndarray, chances: pd.DataFrame, *, coverage: float = DEFAULT_COVERAGE,
    grouping: pd.DataFrame | None = None,
) -> ConformalSets:
    """Calibrate the cutoff using the Validation chance of each row's actual class.

    Chance columns are named by class. A class absent from the columns has chance zero.
    """
    class_positions = chances.columns.get_indexer(actual)
    known = class_positions >= 0
    scores = np.zeros(len(actual))
    scores[known] = -chances.to_numpy()[known, class_positions[known]]
    return ConformalSets(calibration=_calibration_of(scores, coverage, grouping))


def _ordered_ends(
    predictions: np.ndarray, quantile_ends: tuple[np.ndarray, np.ndarray] | None,
) -> tuple[np.ndarray, np.ndarray]:
    """Use the same ordering of crossed quantile fits in calibration and prediction."""
    if quantile_ends is None:
        return predictions, predictions
    first, second = quantile_ends
    return np.minimum(first, second), np.maximum(first, second)


def _included_classes(included: np.ndarray, classes: np.ndarray) -> np.ndarray:
    """Collect class labels in column order, grouping rows by the size of their set."""
    sizes = np.count_nonzero(included, axis=1)
    result = np.empty(len(sizes), dtype=object)
    for size in np.unique(sizes):
        same_size = sizes == size
        row_count = np.count_nonzero(same_size)
        _, class_positions = np.nonzero(included[same_size])
        labels = classes[class_positions].reshape(row_count, size)
        result[same_size] = pd.Series(labels.tolist(), dtype=object).to_numpy()
    return result


def _calibration_of(scores: np.ndarray, coverage: float,
                    grouping: pd.DataFrame | None) -> _Calibration:
    """Calibrate once pooled, and once per observed level of each Grouping column."""
    _check_coverage(coverage)
    finite = np.isfinite(scores)
    if not finite.all():
        scores = scores[finite]
        if grouping is not None:
            grouping = grouping.iloc[finite]
    rank = int(_ranks_of(len(scores), coverage))
    pooled = np.inf
    if rank <= len(scores):
        pooled = float(np.partition(scores, rank - 1)[rank - 1])
    by_group = {}
    if grouping is not None:
        for name in grouping:
            by_group[name] = _level_scores_of(scores, grouping[name], coverage)
    return _Calibration(pooled=pooled, by_group=by_group)


def _ranks_of(counts: int | np.ndarray, coverage: float) -> np.ndarray:
    """The one-based split conformal ranks, with n + 1 denoting an unbounded result."""
    # Step down one float before rounding up to absorb rounding at whole-number ranks.
    rank = np.ceil(np.nextafter((counts + 1) * coverage, 0)).astype(np.intp)
    return np.maximum(rank, 1)


def _check_coverage(coverage: float) -> None:
    """Use a finite target share strictly between zero and one."""
    if not 0 < coverage < 1:
        refuse("Coverage needs a share above 0 and below 1. Set suite.coverage, "
               "for example to 0.9.")


def _level_scores_of(scores: np.ndarray, groups: pd.Series, coverage: float) -> pd.Series:
    """Gather each level's scores together, then select its order statistic in place."""
    codes, levels = pd.factorize(groups, use_na_sentinel=False)
    counts = np.bincount(codes)
    ranks = _ranks_of(counts, coverage)
    starts = np.cumsum(counts) - counts
    eligible = counts >= MIN_LEVEL_VALIDATION_ROWS
    bounded = eligible & (ranks <= counts)
    by_level = np.full(len(levels), np.nan)
    by_level[eligible] = np.inf
    ordered = scores[np.argsort(codes, kind="stable")]
    # This loop visits only levels with at least 500 rows, passing one slice at a time.
    for level in np.flatnonzero(bounded):
        start = starts[level]
        group_scores = ordered[start:start + counts[level]]
        rank = ranks[level] - 1
        group_scores.partition(rank)
        by_level[level] = group_scores[rank]
    return pd.Series(by_level, index=levels)


def _level_positions(levels: pd.Index, groups: pd.Series) -> np.ndarray:
    """Find each row's level, using the same missing level across dtypes."""
    positions = levels.get_indexer(groups)
    missing_levels = np.flatnonzero(levels.isna())
    missing_position = missing_levels[0] if len(missing_levels) else -1
    positions[groups.isna()] = missing_position
    return positions


@dataclass(frozen=True, kw_only=True)
class QuantileEnds:
    """The two quantile fits used to make intervals for a skewed number Target."""

    lower: FittedModel
    upper: FittedModel

    def predict(self, rows: ModelRows, positions: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Predict both quantiles in the supplied row order."""
        lower = np.empty(len(positions))
        upper = np.empty(len(positions))
        design_width = len(self.lower.estimator)
        # The design holds one vector per term and a dense copy of those vectors.
        bytes_per_row = 2 * design_width * _FLOAT_BYTES
        chunk_size = max(1, min(PREDICT_ROWS, _QUANTILE_REPLAY_BYTES // bytes_per_row))
        for start in range(0, len(positions), chunk_size):
            end = start + chunk_size
            chunk = positions[start:end]
            lower[start:end] = predict_quantile(self.lower, rows, chunk)
            upper[start:end] = predict_quantile(self.upper, rows, chunk)
        return lower, upper


def quantile_ends_of(rows: ModelRows, set_name: str, *,
                     coverage: float = DEFAULT_COVERAGE) -> QuantileEnds | None:
    """For a skewed number Target, fit both coverage ends on the capped Training sample."""
    _check_coverage(coverage)
    if rows.target_type not in NUMBER_TYPES:
        return None
    training = rows.values[rows.part == TRAINING]
    if len(training) < 3 or np.ptp(training) == 0:
        return None
    # Center first so a nearly constant Target with a large mean can be checked.
    skew = float(stats.skew(training - training[0], bias=False))
    if not math.isfinite(skew) or abs(skew) <= SKEW_LIMIT:
        return None
    lower, upper = interval_ends_of(coverage)
    if lower == 0:
        lower = (1 - coverage) / 2
        upper = min(1 - lower, math.nextafter(1, 0))
    rows = _quantile_fit_rows(rows, set_name)
    return QuantileEnds(lower=_quantile_model("quantile_lower", lower, rows, set_name),
                        upper=_quantile_model("quantile_upper", upper, rows, set_name))


def _quantile_fit_rows(rows: ModelRows, set_name: str) -> ModelRows:
    """Reduce the stated Training sample if a wide design would use too much fit memory."""
    width = len(_terms_of(rows, rows.predictor_sets[set_name]))
    fixed_cells = _FIT_SQUARE_ARRAYS * width**2 + _FIT_HISTORY_VECTORS * width
    bytes_left = _QUANTILE_FIT_BYTES - _FLOAT_BYTES * fixed_cells
    bytes_per_row = _FLOAT_BYTES * (_FIT_ROW_ARRAYS * width + 8)
    max_rows = bytes_left // bytes_per_row
    if max_rows >= rows.quantile_sample.size:
        return rows
    if max_rows <= width:
        refuse("The prediction interval's quantile fits need more memory for this Predictor "
               "list. Use fewer Predictors or combine sparse category levels.")
    sample = stated_sample(rows.quantile_sample.population, max_rows, rows.quantile_sample.seed)
    return replace(rows, quantile_sample=sample)


def coverage_by_segment(
    covered: np.ndarray, units: np.ndarray | None, segments: list[Segment], *,
    coverage: float = DEFAULT_COVERAGE, level: float = 0.95, seed: int = 0,
    time_blocked: bool = False,
) -> pd.DataFrame:
    """Check row coverage on Confirmation, with intervals that resample whole Units.

    Segment positions are relative to the supplied rows. If there is no Unit key, each row
    is one Unit. The first row of the result describes all supplied rows.
    """
    _check_coverage(coverage)
    pooled = _coverage_row("All rows", covered, units, coverage, level, seed, time_blocked)
    results = [pooled]
    for segment in segments:
        positions = segment.positions
        segment_units = None if units is None else units[positions]
        results.append(_coverage_row(segment.name, covered[positions], segment_units,
                                     coverage, level, seed, time_blocked))
    return pd.DataFrame(results)


def _coverage_row(
    name: str, covered: np.ndarray, units: np.ndarray | None, coverage: float, level: float,
    seed: int, time_blocked: bool,
) -> dict[str, object]:
    """Measure coverage and warn if the upper confidence end falls short of the promise."""
    estimate = lower = upper = math.nan
    sentence = "There are no Confirmation rows to check."
    warning = ""
    if len(covered):
        hits = np.count_nonzero(covered)
        estimate = hits / len(covered)
        lower, upper, note = _coverage_interval(covered, units, hits, level, seed)
        achieved = percent_text(estimate)
        if math.isfinite(lower):
            low = percent_text(lower).removesuffix("%")
            high = percent_text(upper).removesuffix("%")
            achieved += f" ({low} to {high})"
        sentence = f"Covered {achieved} against {percent_text(coverage)} promised.{note}"
        if upper < coverage:
            warning = "Coverage fell below the promised share on Confirmation."
            if time_blocked:
                warning += " The data may have drifted."
    return {"segment": name, "rows": len(covered), "coverage": estimate, "lower": lower,
            "upper": upper, "promised": coverage, "sentence": sentence, "warning": warning}


def _coverage_interval(
    covered: np.ndarray, units: np.ndarray | None, hits: int, level: float, seed: int,
) -> tuple[float, float, str]:
    """Use whole Units, with an exact interval for independent rows."""
    if units is None:
        return _independent_coverage(hits, len(covered), level)
    codes = unit_codes_of(units)
    sizes = np.bincount(codes)
    if len(sizes) == len(covered):
        return _independent_coverage(hits, len(covered), level)
    if len(sizes) < _MIN_COVERAGE_UNITS:
        return (math.nan, math.nan, " Too few distinct Units for a coverage interval.")
    covered_per_unit = np.bincount(codes, weights=covered)
    lower, upper = _resampled_coverage(covered_per_unit, sizes, seed, level)
    if lower == upper:
        note = " The Unit resamples gave no spread for a coverage interval."
        return math.nan, math.nan, note
    return lower, upper, ""


def _independent_coverage(hits: int, count: int, level: float) -> tuple[float, float, str]:
    """The exact binomial interval when each outcome is its own Unit."""
    bounds = stats.binomtest(hits, count).proportion_ci(level)
    return float(bounds.low), float(bounds.high), ""


def _resampled_coverage(covered: np.ndarray, sizes: np.ndarray, seed: int,
                        level: float) -> tuple[float, float]:
    """Measure each resample's share of covered rows from its Unit counts."""
    def coverage_of(counts: np.ndarray) -> dict[str, np.ndarray]:
        return {"coverage": (counts @ covered) / (counts @ sizes)}

    units = np.arange(len(sizes))
    return unit_resampled_intervals_of(coverage_of, units, seed, level)["coverage"]
