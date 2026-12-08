"""Make group aggregates, lags, and rolling-window Predictors from earlier or Training rows."""

from __future__ import annotations

from collections.abc import Mapping

import numpy as np
import pandas as pd

from .intervals import unit_codes_of

# The lengths in days of the two rolling windows.
ROLLING_WINDOW_DAYS = (7, 28)
# Sums of values within this bound leave float64 headroom even in the largest NumPy array.
_SAFE_SUM_VALUE = (np.finfo(float).max / 2) / np.iinfo(np.intp).max


def group_aggregates(frame: pd.DataFrame, *, group: str | None = None, values: list[str],
                     training_rows: np.ndarray, include_proposed: bool = False,
                     application_fills: Mapping[str, float] | None = None) -> pd.DataFrame:
    """Return row-aligned features for a Grouping column, fitted on Training rows only.

    The default is the Training row count. With the proposed features, add the Training mean,
    the value minus that mean, and a percentile rank from 0 to 1 against observed Training
    values. The rank counts half of the equal values along with all lower values.
    An optional fitted fill evaluates missing rows against the same observed Training values.
    """
    if group is None:
        return pd.DataFrame(index=frame.index)
    codes, groups = pd.factorize(frame[group])
    training = np.asarray(training_rows, dtype=bool) & (codes >= 0)
    counts = np.bincount(codes[training], minlength=len(groups)).astype(float)
    # The last entry serves rows whose group is missing, which have code -1.
    output = {f"{group}_count": np.append(counts, np.nan)[codes]}
    if include_proposed:
        for value in values:
            numbers = _observed_numbers(frame[value])
            observed_rows = np.isfinite(numbers)
            reference = training & observed_rows
            if application_fills is not None and value in application_fills:
                numbers[~observed_rows] = application_fills[value]
                observed_rows = np.isfinite(numbers)
            mean, deviation = training_group_means_and_deviations(numbers, codes, reference)
            stem = f"{value}_by_{group}"
            output[f"{stem}_mean"] = mean
            output[f"{stem}_deviation"] = deviation
            output[f"{stem}_rank"] = _percentile_ranks(
                numbers, codes, observed_rows, reference, len(groups))
    return pd.DataFrame(output, index=frame.index, copy=False)


def training_group_means_and_deviations(
        numbers: np.ndarray, group_codes: np.ndarray, training_rows: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Return each row's Training group mean and its difference from that mean.

    Use consecutive group codes starting at 0, with -1 for a missing group. The means only
    use finite Training values. Missing or nonfinite values have missing deviations.
    """
    observed = np.isfinite(numbers)
    fit = np.asarray(training_rows, dtype=bool) & (group_codes >= 0) & observed
    fit_numbers = numbers[fit]
    fit_codes = group_codes[fit]
    # Pandas can overflow before dividing a group's sum. Retry those groups below.
    with np.errstate(over="ignore", invalid="ignore"):
        means = pd.Series(fit_numbers).groupby(fit_codes, sort=False).mean()
    groups = means.index.to_numpy(dtype=np.intp)
    estimates = means.to_numpy(copy=True)
    overflowed = ~np.isfinite(estimates)
    code_count = int(group_codes.max(initial=-1)) + 1
    if overflowed.any():
        estimates[overflowed] = _bounded_group_means(
            fit_numbers, fit_codes, groups[overflowed], code_count)
    by_code = np.full(code_count + 1, np.nan)
    by_code[groups] = estimates
    mean = by_code[group_codes]
    deviation = np.full(len(numbers), np.nan)
    # The difference of two finite numbers can be outside the float64 range.
    with np.errstate(over="ignore"):
        np.subtract(numbers, mean, out=deviation, where=observed)
    return mean, deviation


def _bounded_group_means(numbers: np.ndarray, codes: np.ndarray, groups: np.ndarray,
                         code_count: int) -> np.ndarray:
    """Retry groups whose ordinary sum overflowed using an exact power-of-two scale."""
    retry = np.zeros(code_count, dtype=bool)
    retry[groups] = True
    rows = retry[codes]
    retry_codes = codes[rows]
    retry_numbers = numbers[rows]
    counts = np.bincount(retry_codes, minlength=code_count)
    shifts = np.frexp(counts)[1]
    scaled = np.ldexp(retry_numbers, -shifts[retry_codes])
    means = pd.Series(scaled).groupby(retry_codes, sort=False).mean().reindex(groups)
    grouped = pd.Series(retry_numbers).groupby(retry_codes, sort=False)
    with np.errstate(over="ignore"):
        restored = np.ldexp(means.to_numpy(), shifts[groups])
    lows = grouped.min().reindex(groups).to_numpy()
    highs = grouped.max().reindex(groups).to_numpy()
    return np.clip(restored, lows, highs)


def _observed_numbers(column: pd.Series) -> np.ndarray:
    numbers = column.to_numpy(dtype=np.float64, na_value=np.nan, copy=True)
    numbers[~np.isfinite(numbers)] = np.nan
    return numbers


def _percentile_ranks(numbers: np.ndarray, codes: np.ndarray, observed: np.ndarray,
                      training: np.ndarray, code_count: int) -> np.ndarray:
    ranks = np.full(len(numbers), np.nan)
    rows = np.flatnonzero((codes >= 0) & observed)
    if rows.size == 0 or not training.any():
        return ranks
    rows = rows[np.lexsort((numbers[rows], codes[rows]))]
    sorted_codes = codes[rows]
    sorted_numbers = numbers[rows]
    group_changes = sorted_codes[1:] != sorted_codes[:-1]
    group_starts = _positions_at_changes(group_changes)
    tie_edges = _positions_at_changes(
        group_changes | (sorted_numbers[1:] != sorted_numbers[:-1]))
    # Running Training counts sampled at the edges of each equal-value block.
    training_counts = _cumulative_counts(training[rows])
    groups = sorted_codes[group_starts[:-1]]
    counts_at_group_edges = training_counts[group_starts]
    before_group = np.zeros(code_count, dtype=np.intp)
    before_group[groups] = counts_at_group_edges[:-1]
    training_per_group = np.zeros(code_count, dtype=np.intp)
    training_per_group[groups] = np.diff(counts_at_group_edges)
    mid_counts = (training_counts[tie_edges[:-1]] + training_counts[tie_edges[1:]]) / 2
    numerator = np.repeat(mid_counts, np.diff(tie_edges)) - before_group[sorted_codes]
    group_training_counts = training_per_group[sorted_codes]
    has_training = group_training_counts > 0
    ranks[rows[has_training]] = numerator[has_training] / group_training_counts[has_training]
    return ranks


def _positions_at_changes(changes: np.ndarray) -> np.ndarray:
    """Edges of consecutive blocks, including the first and exclusive last positions."""
    return np.concatenate(([0], np.flatnonzero(changes) + 1, [len(changes) + 1]))


def _cumulative_counts(mask: np.ndarray) -> np.ndarray:
    return np.concatenate(([0], np.cumsum(mask)))


def lagged_features(frame: pd.DataFrame, *, unit: str | None = None, date: str | None = None,
                    values: list[str], eligible_rows: np.ndarray,
                    cuts: list[pd.Timestamp] | None = None) -> pd.DataFrame:
    """Return requested lags, rolling means and observed counts in the input row order.

    Only eligible earlier rows in the same Unit and forward Split part can supply history.
    Each window includes its lower timestamp and excludes the row's timestamp. The lag uses
    the latest eligible timestamp. It is missing if that timestamp has no observed value or
    its observed values disagree.
    """
    if unit is None or date is None or not values:
        return pd.DataFrame(index=frame.index)
    dates = pd.to_datetime(frame[date], errors="coerce", format="mixed", utc=True)
    precision = dates.dt.unit
    ticks = dates.array.asi8
    unit_keys = frame[unit]
    rows = np.flatnonzero(unit_keys.notna().to_numpy() & dates.notna().to_numpy())
    if isinstance(unit_keys.dtype, pd.CategoricalDtype):
        unit_keys = unit_keys.cat.codes
    unit_codes = unit_codes_of(unit_keys.iloc[rows].to_numpy())
    rows, unit_parts, times = _ordered_history(rows, unit_codes, ticks, precision, cuts)
    eligible = np.asarray(eligible_rows, dtype=bool)[rows]
    history_rows = rows[eligible]
    history_parts = unit_parts[eligible]
    ends = _window_ends(unit_parts, times, eligible)
    lag_rows = np.flatnonzero(ends > 0)
    earlier = ends[lag_rows] - 1
    same_part = history_parts[earlier] == unit_parts[lag_rows]
    lag_rows, earlier = lag_rows[same_part], earlier[same_part]
    history_time_edges = _time_edges(history_parts, times[eligible])
    starts = _window_starts(unit_parts, times, eligible, precision)
    output = {}
    for value in values:
        history_numbers = _observed_numbers(frame[value].iloc[history_rows])
        lag = np.full(len(rows), np.nan)
        lag[lag_rows] = _values_at_times(history_time_edges, history_numbers)[earlier]
        output[f"{value}_lag"] = _in_input_order(len(frame), rows, lag)
        history_observed = np.isfinite(history_numbers)
        counts = _cumulative_counts(history_observed)
        summands = np.where(history_observed, history_numbers, 0)
        large_values = (summands > _SAFE_SUM_VALUE) | (summands < -_SAFE_SUM_VALUE)
        large_counts = None
        safe_summands = summands
        if large_values.any():
            large_counts = _cumulative_counts(large_values)
            safe_summands = np.where(large_values, 0, summands)
        for days, start in zip(ROLLING_WINDOW_DAYS, starts, strict=True):
            mean, count = _window_values(
                summands, safe_summands, counts, start, ends, large_counts)
            stem = f"{value}_rolling_{days}d"
            output[stem] = _in_input_order(len(frame), rows, mean)
            output[f"{stem}_count"] = _in_input_order(len(frame), rows, count)
    return pd.DataFrame(output, index=frame.index, copy=False)


def _ordered_history(
        rows: np.ndarray, unit_codes: np.ndarray, ticks: np.ndarray, precision: str,
        cuts: list[pd.Timestamp] | None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Sort the valid rows by Unit and Split part, then by timestamp."""
    timestamps = ticks[rows]
    unit_parts = unit_codes
    if cuts:
        cut_ticks = _cut_ticks(cuts, precision)
        unit_count = int(unit_codes.max(initial=-1)) + 1
        split_parts = np.searchsorted(cut_ticks, timestamps, side="right")
        unit_parts = unit_codes + split_parts * unit_count
    order = np.lexsort((timestamps, unit_parts))
    return rows[order], unit_parts[order], timestamps[order]


def _cut_ticks(cuts: list[pd.Timestamp], precision: str) -> np.ndarray:
    # Round each cut up to the date column's precision. This keeps dates before a fractional
    # cut on its earlier side and avoids promoting older dates to nanosecond precision.
    nanoseconds_per_tick = int(np.timedelta64(1, precision) / np.timedelta64(1, "ns"))
    tick_limit = np.iinfo(np.int64)
    ticks = []
    for cut in cuts:
        instant = pd.Timestamp(cut).asm8
        instant_unit = np.datetime_data(instant.dtype)[0]
        instant_tick = int(instant.astype(np.int64))
        nanoseconds_per_instant_tick = int(
            np.timedelta64(1, instant_unit) / np.timedelta64(1, "ns"))
        nanoseconds = instant_tick * nanoseconds_per_instant_tick
        tick = -(-nanoseconds // nanoseconds_per_tick)
        if tick <= tick_limit.max:
            ticks.append(max(tick, tick_limit.min))
    return np.array(sorted(ticks), dtype=np.int64)


def _time_edges(unit_parts: np.ndarray, times: np.ndarray) -> np.ndarray:
    if len(times) == 0:
        return np.array([0])
    part_changes = unit_parts[1:] != unit_parts[:-1]
    time_changes = times[1:] != times[:-1]
    return _positions_at_changes(part_changes | time_changes)


def _window_ends(unit_parts: np.ndarray, times: np.ndarray, eligible: np.ndarray) -> np.ndarray:
    """The exclusive history end for each row, shared by rows at the same timestamp."""
    edges = _time_edges(unit_parts, times)
    return np.repeat(_cumulative_counts(eligible)[edges[:-1]], np.diff(edges))


def _values_at_times(edges: np.ndarray, numbers: np.ndarray) -> np.ndarray:
    if len(numbers) == 0:
        return numbers
    lows = np.fmin.reduceat(numbers, edges[:-1])
    highs = np.fmax.reduceat(numbers, edges[:-1])
    lows[lows != highs] = np.nan
    return np.repeat(lows, np.diff(edges))


def _window_starts(unit_parts: np.ndarray, times: np.ndarray, eligible: np.ndarray,
                   precision: str) -> list[np.ndarray]:
    """The inclusive history start for each row and window, measured in eligible rows."""
    # Encode timestamps by their position in the timeline. Together with the Unit and Split
    # part, that gives an ordered integer key and leaves enough space for every timestamp.
    timeline = np.sort(pd.unique(times))
    time_codes = np.searchsorted(timeline, times)
    part_offsets = unit_parts * len(timeline)
    history_keys = part_offsets[eligible] + time_codes[eligible]
    starts = []
    tick_minimum = np.iinfo(np.int64).min
    for days in ROLLING_WINDOW_DAYS:
        width = np.timedelta64(days, "D").astype(f"timedelta64[{precision}]").astype(np.int64)
        earliest = np.maximum(timeline, tick_minimum + width) - width
        first_time_codes = np.searchsorted(timeline, earliest)
        window_keys = part_offsets + first_time_codes[time_codes]
        starts.append(_ordered_insertions(history_keys, window_keys))
    return starts


def _ordered_insertions(keys: np.ndarray, queries: np.ndarray) -> np.ndarray:
    """Left insertion positions for sorted queries, searching repeated values once."""
    if queries.size == 0:
        return np.empty(0, dtype=np.intp)
    query_edges = _positions_at_changes(queries[1:] != queries[:-1])
    insertions = np.searchsorted(keys, queries[query_edges[:-1]])
    return np.repeat(insertions, np.diff(query_edges))


def _window_values(numbers: np.ndarray, safe_summands: np.ndarray, counts: np.ndarray,
                   starts: np.ndarray, ends: np.ndarray,
                   large_counts: np.ndarray | None) -> tuple[np.ndarray, np.ndarray]:
    count = counts[ends] - counts[starts]
    mean = np.full(len(starts), np.nan)
    ordinary = count > 0
    if large_counts is not None:
        has_large_values = large_counts[ends] != large_counts[starts]
        if has_large_values.any():
            mean[has_large_values] = _window_reduction(
                numbers, starts[has_large_values], ends[has_large_values], np.diff(counts))
        ordinary &= ~has_large_values
    if ordinary.any():
        totals = _window_reduction(safe_summands, starts[ordinary], ends[ordinary])
        mean[ordinary] = totals / count[ordinary]
    return mean, count


def _window_reduction(
        blocks: np.ndarray, starts: np.ndarray, ends: np.ndarray,
        block_counts: np.ndarray | None = None,
) -> np.ndarray:
    """Sum each range, or merge block means if their observed counts are supplied."""
    results = np.zeros(len(starts))
    result_counts = None
    if block_counts is not None:
        result_counts = np.zeros(len(starts), dtype=np.intp)
    positions = np.arange(len(starts))
    # Take unpaired blocks at each end, then halve the bounds and combine adjacent pairs.
    # Only blocks inside a range enter its result.
    while positions.size:
        take_left = starts % 2 == 1
        take_right = ends % 2 == 1
        for picked, edges in ((take_left, starts), (take_right, ends - 1)):
            result_rows = positions[picked]
            block_rows = edges[picked]
            if block_counts is None:
                results[result_rows] += blocks[block_rows]
            else:
                results[result_rows], result_counts[result_rows] = _combined_means(
                    results[result_rows], result_counts[result_rows],
                    blocks[block_rows], block_counts[block_rows])
        starts = (starts + 1) // 2
        ends = ends // 2
        remaining = starts < ends
        if not remaining.any():
            break
        starts, ends, positions = starts[remaining], ends[remaining], positions[remaining]
        pair_stop = len(blocks) // 2 * 2
        left, right = slice(0, pair_stop, 2), slice(1, pair_stop, 2)
        if block_counts is None:
            blocks = blocks[left] + blocks[right]
        else:
            blocks, block_counts = _combined_means(
                blocks[left], block_counts[left], blocks[right], block_counts[right])
    return results


def _combined_means(left: np.ndarray, left_count: np.ndarray, right: np.ndarray,
                    right_count: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Combine observed means without summing unscaled large values."""
    count = left_count + right_count
    denominator = np.maximum(count, 1)
    left_weight = left_count / denominator
    right_weight = right_count / denominator
    # At the limits of float64, rounding can push the convex combination outside its bounds.
    with np.errstate(over="ignore"):
        means = left * left_weight + right * right_weight
    return np.clip(means, np.minimum(left, right), np.maximum(left, right)), count


def _in_input_order(size: int, rows: np.ndarray, values: np.ndarray) -> np.ndarray:
    result = np.full(size, np.nan)
    result[rows] = values
    return result
