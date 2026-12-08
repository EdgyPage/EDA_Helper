"""Encode category, ordered category, and identifier Predictors."""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .intervals import unit_codes_of

# Target encoding joins the default choices above this many levels.
TARGET_ENCODING_LEVELS = 50
# The guided search also tries target encoding from this many levels.
SEARCH_TARGET_ENCODING_LEVELS = 10
_SEARCH_TARGET_ENCODING_MODELS = {"knn", "naive_bayes", "linear_svm"}


@dataclass(frozen=True, kw_only=True)
class _TargetEncodingEvidence:
    values: np.ndarray
    support: np.ndarray
    used_fallback: np.ndarray


def frequency_encoding_of(category: pd.Series, training: np.ndarray) -> np.ndarray:
    """Give each row its level's Training count, with missing as a level."""
    codes, levels = pd.factorize(category, use_na_sentinel=False)
    counts = np.bincount(codes[training], minlength=len(levels))
    return counts[codes]


def uses_target_encoding(level_count: int, *, model: str, search: bool) -> bool:
    """Return true when the Training level count is above 50.

    In guided search, k-nearest neighbours, naive Bayes and the linear SVM can
    also try target encoding at 10 Training levels or more.
    """
    if search and model in _SEARCH_TARGET_ENCODING_MODELS:
        return level_count >= SEARCH_TARGET_ENCODING_LEVELS
    return level_count > TARGET_ENCODING_LEVELS


def target_encoding_of(category: pd.Series, target: np.ndarray, training: np.ndarray, *,
                       units: np.ndarray) -> np.ndarray:
    """Give each row the Training Target mean at its category level, excluding its Unit.

    See `target_encoding_evidence_of` for fallback and missing values.
    """
    return target_encoding_evidence_of(category, target, training, units=units).values


def target_encoding_evidence_of(category: pd.Series, target: np.ndarray, training: np.ndarray,
                                *, units: np.ndarray) -> _TargetEncodingEvidence:
    """Return each row's encoding (`values`), distinct Unit `support` and `used_fallback`.

    Pass the Split's Unit codes, using the same code for kept copies. Score every row
    using finite Training Targets at its category level from other Units. Missing category
    values form a level. Support counts those distinct Units at the level.
    If the level has no support, use the mean of finite Training Targets from other
    Units across all levels and set `used_fallback` to true. If no such Targets exist,
    the value is missing and `used_fallback` is false.
    """
    levels_by_row, levels = pd.factorize(category, use_na_sentinel=False)
    units_by_row = unit_codes_of(units)
    # Give each observed Unit and level pair a compact code for counting.
    pairs_by_row, pairs = pd.factorize(units_by_row * len(levels) + levels_by_row)
    levels_by_pair = pairs % len(levels)
    units_by_pair = pairs // len(levels)

    training_target = target[training]
    eligible = np.isfinite(training_target)
    training_target = training_target[eligible].astype(float, copy=False)
    training_pairs = pairs_by_row[training][eligible]
    pair_counts = np.bincount(training_pairs, minlength=len(pairs))

    active_pairs = pair_counts > 0
    support_by_level = np.bincount(levels_by_pair[active_pairs], minlength=len(levels))
    support = support_by_level[levels_by_pair] - active_pairs
    level_counts = np.bincount(levels_by_pair, weights=pair_counts)
    outside_counts = level_counts[levels_by_pair] - pair_counts
    needs_fallback = support == 0
    if needs_fallback.any():
        fallback_units = units_by_pair[needs_fallback]
        unit_counts = np.bincount(units_by_pair, weights=pair_counts)
        outside_counts[needs_fallback] = len(training_pairs) - unit_counts[fallback_units]

    values = _outside_target_means(
        training_target, training_pairs, levels_by_pair, units_by_pair,
        outside_counts, needs_fallback, training.size,
    )
    used_fallback = needs_fallback & (outside_counts > 0)
    return _TargetEncodingEvidence(
        values=values[pairs_by_row],
        support=support[pairs_by_row],
        used_fallback=used_fallback[pairs_by_row],
    )


def _outside_target_means(training_target: np.ndarray, training_pairs: np.ndarray,
                          levels_by_pair: np.ndarray, units_by_pair: np.ndarray,
                          outside_counts: np.ndarray, needs_fallback: np.ndarray,
                          row_count: int) -> np.ndarray:
    def outside_sums_of(weights: np.ndarray) -> np.ndarray:
        pair_sums = np.bincount(training_pairs, weights=weights, minlength=len(levels_by_pair))
        # Add contributions on either side so even the rounding excludes the scored Unit.
        outside_sums = _sums_before_by_level(pair_sums, levels_by_pair)
        outside_sums += _sums_before_by_level(pair_sums[::-1], levels_by_pair[::-1])[::-1]
        if needs_fallback.any():
            unit_sums = np.bincount(units_by_pair, weights=pair_sums)
            outside_sums[needs_fallback] = _sums_outside_unit(unit_sums)[
                units_by_pair[needs_fallback]
            ]
        return outside_sums

    with np.errstate(over="ignore", invalid="ignore"):
        outside_sums = outside_sums_of(training_target)
        needs_precise_sum = ~np.isfinite(outside_sums)
        minimum = training_target.min(initial=0)
        maximum = training_target.max(initial=0)
        if minimum < 0 < maximum:
            # An upper bound skips the extra magnitude pass for well-conditioned sums.
            tolerance = np.sqrt(np.finfo(float).eps)
            magnitude_bound = max(-minimum, maximum) * (2 * tolerance * outside_counts)
            if ((outside_counts > 0) & (np.abs(outside_sums) < magnitude_bound)).any():
                magnitudes = outside_sums_of(np.abs(training_target))
                # Retry when cancellation can cost roughly half the significant digits.
                needs_precise_sum |= np.abs(outside_sums) < tolerance * magnitudes
    available = outside_counts > 0
    values = np.full(len(levels_by_pair), np.nan)
    np.divide(outside_sums, outside_counts, out=values, where=available)
    needs_precise_sum &= available
    if needs_precise_sum.any():
        values[needs_precise_sum] = _precise_outside_means(
            training_target, outside_sums_of, outside_counts, needs_precise_sum, row_count,
        )
    return values


def _precise_outside_means(training_target: np.ndarray,
                           outside_sums_of: Callable[[np.ndarray], np.ndarray],
                           outside_counts: np.ndarray, needs_precise_sum: np.ndarray,
                           row_count: int) -> np.ndarray:
    # Size bands by row count so the scored Unit's eligibility cannot change the bands.
    # In each band, even the absolute sum of all digit weights fits in 53 bits.
    precision_bits = np.finfo(float).nmant + 1
    band_bits = max(1, precision_bits - row_count.bit_length())
    radix = float(1 << band_bits)
    exponents = np.frexp(training_target)[1]
    upper_bands = (exponents - 1) // band_bits
    lowest_band = (int(exponents.min()) - precision_bits) // band_bits
    highest_band = int(upper_bands.max())
    mantissa = np.zeros(np.count_nonzero(needs_precise_sum))
    exponent = np.zeros(len(mantissa), dtype=int)
    weights = np.zeros_like(training_target, dtype=float)
    for band in range(highest_band, lowest_band - 1, -1):
        band_exponent = band * band_bits
        in_band = (
            (upper_bands >= band) & (exponents - precision_bits < band_exponent + band_bits)
        )
        if not in_band.any():
            continue
        digits = np.fmod(np.trunc(np.ldexp(training_target[in_band], -band_exponent)), radix)
        if not digits.any():
            continue
        weights[in_band] = digits
        digit_sums = outside_sums_of(weights)[needs_precise_sum]
        weights[in_band] = 0
        digit_mantissa, digit_exponent = np.frexp(digit_sums)
        digit_exponent = digit_exponent + band_exponent
        # Align before adding and divide before restoring magnitude. A sum can overflow
        # even when its mean is finite, and cancellation can uncover a much smaller band.
        shared_exponent = np.maximum(exponent, digit_exponent)
        shared_exponent = np.where(mantissa == 0, digit_exponent, shared_exponent)
        shared_exponent = np.where(digit_mantissa == 0, exponent, shared_exponent)
        combined = (np.ldexp(mantissa, exponent - shared_exponent)
                    + np.ldexp(digit_mantissa, digit_exponent - shared_exponent))
        mantissa, offset = np.frexp(combined)
        exponent = shared_exponent + offset

    maximum = np.finfo(float).max
    with np.errstate(over="ignore"):
        means = np.ldexp(mantissa / outside_counts[needs_precise_sum], exponent)
    return np.clip(means, -maximum, maximum)


def _sums_before_by_level(pair_sums: np.ndarray, levels_by_pair: np.ndarray) -> np.ndarray:
    """Sum earlier Units at each level without adding the current Unit's Target."""
    totals = pd.Series(pair_sums).groupby(levels_by_pair, sort=False).cumsum()
    return totals.groupby(levels_by_pair, sort=False).shift(fill_value=0).to_numpy(copy=True)


def _sums_outside_unit(unit_sums: np.ndarray) -> np.ndarray:
    """Each Unit's outside sum, from the Units before and after it."""
    totals = np.zeros_like(unit_sums)
    np.cumsum(unit_sums[:-1], out=totals[1:])
    totals[:-1] += np.cumsum(unit_sums[:0:-1])[::-1]
    return totals


def ordered_codes_of(category: pd.Series) -> np.ndarray:
    """The decided positions of the levels, starting at zero, with -1 for missing."""
    return category.cat.codes.to_numpy()


def threshold_indicator_of(category: pd.Series, threshold: object) -> pd.Series:
    """Whether each observed level is at or above the proposed ordered level."""
    codes = ordered_codes_of(category)
    threshold_code = category.cat.categories.get_loc(threshold)
    indicator = pd.Series(codes >= threshold_code, index=category.index, dtype="boolean")
    return indicator.mask(codes < 0)


def identifier_length_of(values: pd.Series) -> pd.Series:
    """The number of characters in each observed identifier or text value."""
    codes, text = _identifier_levels_of(values)
    lengths = text.str.len().array.take(codes, allow_fill=True)
    return pd.Series(lengths, index=values.index, name=values.name)


def identifier_prefix_of(values: pd.Series, length: int) -> pd.Series:
    """The requested first characters of each observed identifier or text value."""
    codes, text = _identifier_levels_of(values)
    prefixes = text.str.slice(stop=length).array.take(codes, allow_fill=True)
    return pd.Series(prefixes, index=values.index, name=values.name)


def _identifier_levels_of(values: pd.Series) -> tuple[np.ndarray, pd.Series]:
    """Distinct identifier text and each row's code into it, with -1 for missing."""
    if isinstance(values.dtype, pd.CategoricalDtype):
        codes, levels = values.cat.codes.to_numpy(), values.cat.categories
    else:
        codes, levels = pd.factorize(values)
    return codes, pd.Series(levels, dtype="string")
