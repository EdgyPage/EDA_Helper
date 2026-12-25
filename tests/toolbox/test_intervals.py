"""The intervals and adjustments every claim shares, `eda_helper/intervals.py`: Holm and
Benjamini-Hochberg, each held to the worked example of its source, and the bootstrap, the block
bootstrap and the Unit-resampled interval, each held by its coverage on synthetic data."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pytest
import scaling
from scipy import stats

from eda_helper import intervals
from eda_helper.refusals import Refused
from eda_helper.run_file import starting_run_file

# Benjamini and Hochberg (1995), section 4: fifteen p-values from one study. At 0.05, Holm's
# step-down keeps the first three and their procedure the first four.
BH_1995_P_VALUES = [0.0001, 0.0004, 0.0019, 0.0095, 0.0201, 0.0278, 0.0298, 0.0344, 0.0459,
                    0.3240, 0.4262, 0.5719, 0.6528, 0.7590, 1.000]


def test_holm_keeps_the_first_three_of_benjamini_and_hochberg_s_example() -> None:
    adjusted = intervals.holm_adjusted(BH_1995_P_VALUES)
    assert [p <= 0.05 for p in adjusted] == [True] * 3 + [False] * 12


def test_holm_multiplies_each_p_value_by_the_hypotheses_left_and_keeps_the_order() -> None:
    # By hand from Holm (1979): sorted 0.01, 0.02, 0.04 times 3, 2, 1, each at least the one
    # before; given out of order, they come back in the order given.
    assert intervals.holm_adjusted([0.04, 0.01, 0.02]) == pytest.approx([0.04, 0.03, 0.04])


def test_benjamini_hochberg_keeps_the_first_four_of_its_own_example() -> None:
    adjusted = intervals.benjamini_hochberg_adjusted(BH_1995_P_VALUES)
    assert [p <= 0.05 for p in adjusted] == [True] * 4 + [False] * 11


def test_benjamini_hochberg_scales_each_p_value_by_its_rank_and_keeps_the_order() -> None:
    # By hand: sorted 0.01, 0.02, 0.04 times 3/1, 3/2, 3/3, then each at most the one after.
    assert intervals.benjamini_hochberg_adjusted([0.04, 0.01, 0.02]) == pytest.approx(
        [0.04, 0.03, 0.03])


def test_an_empty_family_adjusts_to_an_empty_list() -> None:
    assert intervals.holm_adjusted([]) == []
    assert intervals.benjamini_hochberg_adjusted([]) == []


@pytest.mark.parametrize("p_values", [[0.2, 1.5], [0.2, float("nan")], [-0.1]])
def test_a_p_value_outside_zero_to_one_is_refused(p_values: list[float]) -> None:
    with pytest.raises(Refused, match="between 0 and 1"):
        intervals.holm_adjusted(p_values)
    with pytest.raises(Refused, match="between 0 and 1"):
        intervals.benjamini_hochberg_adjusted(p_values)


def test_a_refused_p_value_is_written_as_a_report_writes_numbers() -> None:
    with pytest.raises(Refused, match="and \u22120.1235 isn't"):  # a true minus
        intervals.holm_adjusted([-0.123456])

def _coverage(true_value: float, intervals_found: list[tuple[float, float]]) -> float:
    """The share of `intervals_found` that hold `true_value`."""
    held = [low <= true_value <= high for low, high in intervals_found]
    return sum(held) / len(held)


def test_the_bootstrap_interval_covers_a_skewed_mean_about_95_times_in_100() -> None:
    # Exponential waits with a true mean of 1, 40 to a sample: the percentile bootstrap
    # under-covers a little at this size (Efron and Tibshirani 1993, ch. 13).
    rng = np.random.default_rng(11)
    found = [intervals.bootstrap_interval([rng.exponential(1.0, 40)], _mean_of_first, seed,
                                          0.95)
             for seed in range(150)]
    assert 0.85 <= _coverage(1.0, found) <= 0.99


def test_the_bootstrap_resamples_each_group_within_itself_at_its_own_size() -> None:
    sizes_seen = set()

    def sizes_and_mean(groups: list[np.ndarray]) -> float:
        sizes_seen.add(tuple(len(group) for group in groups))
        assert set(groups[0]) <= {1.0, 2.0} and set(groups[1]) <= {10.0, 20.0}
        return float(groups[1].mean() - groups[0].mean())

    low, high = intervals.bootstrap_interval(
        [np.array([1.0, 2.0, 1.0]), np.array([10.0, 20.0, 10.0, 20.0, 10.0])],
        sizes_and_mean, seed=3, level=0.95)
    assert sizes_seen == {(3, 5)}
    assert 8.0 <= low <= high <= 19.0


def test_a_centred_interval_moves_the_percentiles_by_the_resamples_bias() -> None:
    # Resamples 1 to 100: at 95% the percentiles are 1 + 0.025 x 99 = 3.475 and
    # 1 + 0.975 x 99 = 97.525. Their mean, 50.5, sits 10 above the estimate, 40.5, so both
    # ends move down 10.
    replicates = np.arange(1.0, 101.0)
    assert intervals.centred_interval_of(replicates, 40.5, 0.95) == pytest.approx(
        (-6.525, 87.525))
    replicates[3] = np.nan
    assert all(np.isnan(intervals.centred_interval_of(replicates, 40.5, 0.95)))


def test_the_same_seed_gives_the_same_bootstrap_interval() -> None:
    values = [np.random.default_rng(5).exponential(2.0, 30)]
    first = intervals.bootstrap_interval(values, _mean_of_first, seed=7, level=0.95)
    assert intervals.bootstrap_interval(values, _mean_of_first, seed=7, level=0.95) == first
    assert intervals.bootstrap_interval(values, _mean_of_first, seed=8, level=0.95) != first


def test_a_statistic_that_fails_on_a_resample_gives_no_interval() -> None:
    # A group of two equal values and one other: some resamples hold no spread at all.
    def spread_ratio(groups: list[np.ndarray]) -> float:
        with np.errstate(divide="ignore", invalid="ignore"):
            return float(groups[0].mean() / groups[0].std())

    low, high = intervals.bootstrap_interval([np.array([1.0, 1.0, 2.0])], spread_ratio, 1, 0.95)
    assert np.isnan(low) and np.isnan(high)


def _mean_of_first(groups: list[np.ndarray]) -> float:
    """The mean of the first group."""
    return float(groups[0].mean())


def _autoregressive_series(phi: float, length: int, rng: np.random.Generator) -> np.ndarray:
    """A stationary AR(1) series with mean 0: each value `phi` times the last plus noise."""
    noise = rng.normal(0.0, 1.0, length)
    series = np.empty(length)
    series[0] = noise[0] / np.sqrt(1 - phi**2)
    for t in range(1, length):
        series[t] = phi * series[t - 1] + noise[t]
    return series


def test_the_block_length_on_a_long_ar1_series_is_near_politis_and_white_s_optimum() -> None:
    # For AR(1), Politis and White's (2004) optimum for the moving-block bootstrap of the mean,
    # with Patton, Politis and White's (2009) constant, is (1.5 (G/g)^2)^(1/3) n^(1/3), where
    # G/g = 2 phi / (1 - phi^2): at phi = 0.5 and n = 20,000, about 37.6.
    series = _autoregressive_series(0.5, 20_000, np.random.default_rng(2))
    optimum = (1.5 * (2 * 0.5 / (1 - 0.25)) ** 2) ** (1 / 3) * 20_000 ** (1 / 3)
    assert optimum == pytest.approx(37.6, abs=0.1)
    assert 0.7 * optimum <= intervals.block_length_of(series) <= 1.3 * optimum


def test_a_series_with_no_autocorrelation_gets_short_blocks() -> None:
    noise = np.random.default_rng(4).normal(0.0, 1.0, 2_000)
    assert intervals.block_length_of(noise) <= 3


def test_a_constant_series_gets_blocks_of_one() -> None:
    assert intervals.block_length_of(np.full(50, 3.0)) == 1


def test_a_series_too_short_for_a_block_length_is_refused() -> None:
    with pytest.raises(Refused, match="at least 10"):
        intervals.block_length_of(np.arange(9.0))


def test_the_block_bootstrap_covers_an_autocorrelated_mean_where_the_plain_one_fails() -> None:
    # AR(1) at phi = 0.5, true mean 0: rows resampled one by one forget the autocorrelation,
    # so the plain bootstrap's interval is too narrow by about the square root of 3.
    rng = np.random.default_rng(21)
    series = [_autoregressive_series(0.5, 300, rng) for _ in range(120)]
    blocked = [intervals.block_bootstrap_interval([one], _mean_of_first, seed, 0.95)
               for seed, one in enumerate(series)]
    plain = [intervals.bootstrap_interval([one], _mean_of_first, seed, 0.95)
             for seed, one in enumerate(series)]
    assert _coverage(0.0, [(low, high) for low, high, _ in blocked]) >= 0.85
    assert _coverage(0.0, plain) <= 0.82
    # Politis and White's optimum at n = 300 is about 9 (the formula above).
    assert 5 <= np.median([length for _, _, length in blocked]) <= 13


def test_the_block_bootstrap_states_one_block_length_for_all_its_series() -> None:
    rng = np.random.default_rng(8)
    strong = _autoregressive_series(0.8, 400, rng)
    weak = rng.normal(0.0, 1.0, 400)
    _, _, length = intervals.block_bootstrap_interval(
        [weak, strong], _difference_of_means, seed=1, level=0.95)
    assert length == max(intervals.block_length_of(weak), intervals.block_length_of(strong))


def _difference_of_means(groups: list[np.ndarray]) -> float:
    """The second group's mean less the first's."""
    return float(groups[1].mean() - groups[0].mean())


def _clustered_rows(units: int, rows_each: int,
                    rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Rows with a true mean of 0, `rows_each` to a Unit, each Unit with a shift of its own as
    large as the rows' own noise, and each row's Unit."""
    shifts = rng.normal(0.0, 1.0, units)
    unit_of_row = np.repeat(np.arange(units), rows_each)
    return shifts[unit_of_row] + rng.normal(0.0, 1.0, units * rows_each), unit_of_row


def test_the_unit_resampled_interval_covers_where_resampling_rows_fails() -> None:
    # Rows of one Unit move together, so resampling rows one by one makes the interval about
    # three times too narrow here (Cameron and Miller 2015); resampling whole Units doesn't.
    rng = np.random.default_rng(13)
    samples = [_clustered_rows(30, 20, rng) for _ in range(100)]
    by_unit = [intervals.unit_resampled_interval(values, units, _mean_of, seed, 0.95)
               for seed, (values, units) in enumerate(samples)]
    by_row = [intervals.bootstrap_interval([values], _mean_of_first, seed, 0.95)
              for seed, (values, _) in enumerate(samples)]
    assert _coverage(0.0, by_unit) >= 0.85
    assert _coverage(0.0, by_row) <= 0.6


def test_each_unit_resample_holds_whole_units_of_rows_and_columns() -> None:
    units = np.array(["a", "a", "b", "c", "c", "c"])
    rows = np.column_stack([np.arange(6.0), np.array([1.0, 1.0, 2.0, 3.0, 3.0, 3.0])])

    def whole_units_only(drawn: np.ndarray) -> float:
        # Column 1 names each row's Unit: 1 comes in pairs, 3 in threes.
        counts = {code: int(np.sum(drawn[:, 1] == code)) for code in (1.0, 2.0, 3.0)}
        assert counts[1.0] % 2 == 0 and counts[3.0] % 3 == 0
        return float(drawn[:, 0].mean())

    low, high = intervals.unit_resampled_interval(rows, units, whole_units_only, 2, 0.95)
    assert 0.0 <= low <= high <= 5.0


def test_one_unit_can_t_be_resampled() -> None:
    with pytest.raises(Refused, match="at least 2 Units"):
        intervals.unit_resampled_interval(np.arange(4.0), np.zeros(4), _mean_of, 1, 0.95)


def _mean_of(values: np.ndarray) -> float:
    """The mean of `values`."""
    return float(values.mean())


def _uneven_units(seed: int) -> tuple[np.ndarray, np.ndarray]:
    """120 skewed values with ties, from 9 Units of uneven sizes, and each row's Unit."""
    rng = np.random.default_rng(seed)
    units = rng.integers(0, 9, 120).astype(str)
    return np.round(rng.lognormal(2, 0.8, 120), 1), units


@pytest.mark.parametrize("probability", [0.0, 0.1, 0.5, 0.9, 1.0])
def test_resampled_quantiles_match_each_resample_s_rows_taken_one_by_one(
        probability: float) -> None:
    values, units = _uneven_units(4)
    unit_codes = intervals.unit_codes_of(units)
    rng = np.random.default_rng(5)
    unit_counts = rng.integers(0, 4, (30, 9)).astype(np.int32)
    unit_counts[:, 0] += 1
    quantiles = intervals.resampled_quantiles_of(values, unit_codes, [probability])(
        unit_counts)[0]
    for resample, counts in enumerate(unit_counts):
        rows = np.repeat(values, counts[unit_codes])
        assert quantiles[resample] == np.quantile(rows, probability)


def test_the_weighted_unit_intervals_draw_the_same_resamples_as_one_at_a_time() -> None:
    values, units = _uneven_units(6)
    unit_codes = intervals.unit_codes_of(units)
    unit_sums = np.bincount(unit_codes, weights=values)
    unit_rows = np.bincount(unit_codes)
    quantiles_of = intervals.resampled_quantiles_of(values, unit_codes, [0.5, 0.9])

    def weighted(unit_counts: np.ndarray) -> dict[str, np.ndarray]:
        median, p90 = quantiles_of(unit_counts)
        return {"mean": unit_counts @ unit_sums / (unit_counts @ unit_rows), "median": median,
                "p90": p90}

    def median_of(drawn: np.ndarray) -> float:
        return float(np.quantile(drawn, 0.5))

    def p90_of(drawn: np.ndarray) -> float:
        return float(np.quantile(drawn, 0.9))

    found = intervals.unit_resampled_intervals_of(weighted, units, seed=8, level=0.95)
    expected = {name: intervals.unit_resampled_interval(values, units, statistic, 8, 0.95)
                for name, statistic in [("mean", _mean_of), ("median", median_of),
                                        ("p90", p90_of)]}
    assert set(found) == set(expected)
    for name, interval in expected.items():
        assert found[name] == pytest.approx(interval, rel=1e-12)


def test_weighted_unit_intervals_draw_in_batches_that_hold_memory_to_a_bound() -> None:
    _, units = _uneven_units(7)
    many_units = np.tile(units, 200)
    resamples = []

    def drawn_of(unit_counts: np.ndarray) -> dict[str, np.ndarray]:
        resamples.append(len(unit_counts))
        return {"units drawn": unit_counts.sum(axis=1)}

    found = intervals.unit_resampled_intervals_of(drawn_of, many_units, seed=1, level=0.95)
    assert max(resamples) * len(many_units) <= intervals.WEIGHT_CELLS
    assert sum(resamples) == intervals.RESAMPLES
    # Each resample draws as many Units as there are: 9.
    assert found["units drawn"] == (9, 9)


def _units_drawn_of(unit_counts: np.ndarray) -> dict[str, np.ndarray]:
    """Each resample's Units drawn, as one statistic by name."""
    return {"units drawn": unit_counts.sum(axis=1)}


def _per_resample_counts(unit_count: int, draws: int, seed: int) -> np.ndarray:
    """The Unit multiplicities drawn one resample at a time, as the batches must give."""
    rng = np.random.default_rng(seed)
    return np.array([np.bincount(rng.integers(0, unit_count, unit_count), minlength=unit_count)
                     for _ in range(draws)], dtype=np.int32)


@pytest.mark.parametrize("seed", [0, 3, 2024])
@pytest.mark.parametrize(("unit_count", "draws"), [
    (2, 1), (2, 2000), (9, 37), (250, 2000), (999, 41), (1_000, 41), (1_001, 41),
    (2_000, 23), (6_000, 9), (20_000, 5)])
def test_unit_count_batches_are_the_per_resample_draws_byte_for_byte(
        unit_count: int, draws: int, seed: int) -> None:
    # Rows chosen so the draws split into several batches, the last one short.
    row_count = intervals.WEIGHT_CELLS // max(1, draws // 3)
    batches = list(intervals.unit_count_batches(unit_count, row_count, draws, seed))
    batch_size = max(1, intervals.WEIGHT_CELLS // row_count)
    assert [len(batch) for batch in batches] == [
        min(batch_size, draws - first) for first in range(0, draws, batch_size)]
    assert all(batch.dtype == np.int32 for batch in batches)
    expected = _per_resample_counts(unit_count, draws, seed)
    assert np.concatenate(batches).tobytes() == expected.tobytes()


class _CountedDraws:
    """A seeded Generator that counts its `integers` calls."""

    def __init__(self, seed: int) -> None:
        self._rng = np.random.Generator(np.random.PCG64(seed))
        self.integer_calls = 0

    def integers(self, *args: object, **kwargs: object) -> np.ndarray:
        self.integer_calls += 1
        return self._rng.integers(*args, **kwargs)

    def __getattr__(self, name: str) -> object:
        return getattr(self._rng, name)


def test_few_units_are_drawn_in_one_call_per_batch(monkeypatch: pytest.MonkeyPatch) -> None:
    made = []

    def counted(seed: int) -> _CountedDraws:
        made.append(_CountedDraws(seed))
        return made[-1]

    monkeypatch.setattr(intervals.np.random, "default_rng", counted)
    batches = list(intervals.unit_count_batches(50, intervals.WEIGHT_CELLS // 500,
                                                intervals.RESAMPLES, 7))
    assert len(batches) == 4
    assert [rng.integer_calls for rng in made] == [len(batches)]


def test_several_estimates_come_from_every_unit_once_and_share_one_set_of_resamples() -> None:
    values, units = _uneven_units(6)
    unit_codes = intervals.unit_codes_of(units)
    unit_sums = np.bincount(unit_codes, weights=values)
    unit_rows = np.bincount(unit_codes)
    medians_of = intervals.resampled_quantiles_of(values, unit_codes, [0.5])
    calls = []

    def statistics(unit_counts: np.ndarray) -> dict[str, np.ndarray]:
        calls.append(len(unit_counts))
        median = medians_of(unit_counts)[0]
        return {"mean": unit_counts @ unit_sums / (unit_counts @ unit_rows), "median": median}

    found = intervals.estimates_with_unit_intervals_of(statistics, units, seed=8, level=0.95)
    assert found["mean"][0] == pytest.approx(values.mean(), rel=1e-12)
    assert found["median"][0] == pytest.approx(np.quantile(values, 0.5), rel=1e-12)
    assert found["mean"][1:] == pytest.approx(
        intervals.unit_resampled_interval(values, units, _mean_of, 8, 0.95), rel=1e-12)

    # One batch with every Unit once for the estimates, then the RESAMPLES resamples.
    assert calls == [1, intervals.RESAMPLES]


def test_several_estimates_of_one_unit_come_alone() -> None:
    values = np.array([1.0, 2.0, 4.0])

    def statistics(unit_counts: np.ndarray) -> dict[str, np.ndarray]:
        return {"sum": unit_counts @ np.array([values.sum()])}

    estimate, low, high = intervals.estimates_with_unit_intervals_of(
        statistics, np.zeros(3), seed=1, level=0.95)["sum"]
    assert estimate == 7.0 and np.isnan(low) and np.isnan(high)


def test_weighted_unit_intervals_need_two_units() -> None:
    with pytest.raises(Refused, match="at least 2 Units"):
        intervals.unit_resampled_intervals_of(_units_drawn_of, np.zeros(4), seed=1, level=0.95)


@pytest.mark.parametrize("probability", [0.0, 0.1, 0.5, 0.9, 1.0])
def test_weighted_quantiles_of_equal_weights_are_numpy_s_quantiles(probability: float) -> None:
    values, _ = _uneven_units(9)
    for weight in (1.0, 0.37, 12.0):
        found = intervals.weighted_quantiles_of(values, np.full(len(values), weight),
                                                [probability])
        assert found == pytest.approx([np.quantile(values, probability)], rel=1e-12)


@pytest.mark.parametrize("probability", [0.0, 0.1, 0.5, 0.9, 1.0])
def test_a_weighted_quantile_takes_each_row_as_many_times_as_its_weight(
        probability: float) -> None:
    # Whole-number weights that sum to the rows' count are the rows taken that many times
    # (0 leaves a row out), so the weighted quantile is numpy's on the rows repeated.
    values, _ = _uneven_units(10)
    times = np.random.default_rng(11).permutation(np.repeat([0, 1, 2], 40))
    found = intervals.weighted_quantiles_of(values, times.astype(float), [probability])
    assert found == [np.quantile(np.repeat(values, times), probability)]


def test_a_weighted_quantile_reads_only_the_weights_shares() -> None:
    values, _ = _uneven_units(12)
    weights = np.random.default_rng(13).uniform(0.2, 3.0, len(values))
    probabilities = [0.1, 0.5, 0.9]
    assert intervals.weighted_quantiles_of(values, weights * 40, probabilities) == (
        pytest.approx(intervals.weighted_quantiles_of(values, weights, probabilities),
                      rel=1e-12))


@pytest.mark.parametrize("weights", [np.array([1.0, -1.0, 1.0]), np.array([1.0, np.nan, 1.0]),
                                     np.zeros(3), np.ones(2)])
def test_weights_a_quantile_can_t_read_are_refused(weights: np.ndarray) -> None:
    with pytest.raises(Refused):
        intervals.weighted_quantiles_of(np.array([1.0, 2.0, 3.0]), weights, [0.5])


@pytest.mark.parametrize("probability", [0.0, 0.1, 0.5, 0.9, 1.0])
def test_resampled_quantiles_with_row_weights_are_each_resample_s_weighted_quantile(
        probability: float) -> None:
    values, units = _uneven_units(14)
    unit_codes = intervals.unit_codes_of(units)
    row_weights = np.random.default_rng(15).uniform(0.2, 3.0, len(values))
    rng = np.random.default_rng(16)
    unit_counts = rng.integers(0, 4, (30, 9)).astype(np.int32)
    unit_counts[:, 0] += 1
    quantiles = intervals.resampled_quantiles_of(
        values, unit_codes, [probability], row_weights=row_weights)(unit_counts)[0]
    plain = intervals.resampled_quantiles_of(
        values, unit_codes, [probability], row_weights=np.ones(len(values)))(unit_counts)[0]
    assert plain == pytest.approx(intervals.resampled_quantiles_of(
        values, unit_codes, [probability])(unit_counts)[0], rel=1e-12)
    for resample, counts in enumerate(unit_counts):
        times = counts[unit_codes]
        expected = intervals.weighted_quantiles_of(np.repeat(values, times),
                                                   np.repeat(row_weights, times), [probability])
        assert quantiles[resample] == pytest.approx(expected[0], rel=1e-12)


QUANTILES_READ = [0.0, 0.1, 0.5, 0.9, 1.0]


def _one_resample_s_quantiles(values: np.ndarray, times: np.ndarray,
                              row_weights: np.ndarray | None) -> list[float]:
    """The quantiles at `QUANTILES_READ` of `values`, each taken `times` times, worked for one
    resample alone from a sort of its own, in the order of steps ticket 79's base worked them,
    so every rounding falls the same: numpy's quantile of the rows, or, with `row_weights`,
    the places each sorted value fills summed over every value, scaled to the rows' count."""
    if row_weights is None:
        return [float(np.quantile(np.repeat(values, times), probability))
                for probability in QUANTILES_READ]
    order = np.argsort(values, kind="stable")
    rows = times.sum()
    places = np.cumsum(times[order] * row_weights[order])
    places = places * (rows / places[-1]) - rows * intervals.PLACE_TOLERANCE
    found = []
    for probability in QUANTILES_READ:
        position = (rows - 1) * probability
        below = np.floor(position)
        lower, upper = (values[order][min(np.count_nonzero(places <= place), len(values) - 1)]
                        for place in (below, min(below + 1, rows - 1)))
        share = position - below
        gap = upper - lower
        found.append(float(upper - gap * (1 - share) if share >= 0.5 else lower + gap * share))
    return found


@pytest.mark.parametrize("weighted", [False, True])
@pytest.mark.parametrize("one_row_units", [False, True])
def test_resampled_quantiles_prepared_once_are_the_base_s_bit_for_bit(
        one_row_units: bool, weighted: bool) -> None:
    values, units = _uneven_units(20)
    assert len(np.unique(values)) < len(values), "the values hold ties"
    if one_row_units:
        units = np.random.default_rng(21).permutation(len(values))
    unit_codes = intervals.unit_codes_of(units)
    row_weights = None
    if weighted:
        row_weights = np.random.default_rng(22).uniform(0.2, 3.0, len(values))
    quantiles_of = intervals.resampled_quantiles_of(values, unit_codes, QUANTILES_READ,
                                                    row_weights=row_weights)
    # Batches of several sizes, one resample alone among them, read from one preparation.
    for resamples in (1, 30, 7):
        (unit_counts,) = intervals.unit_count_batches(len(np.unique(units)), len(values),
                                                      resamples, seed=resamples)
        found = np.array(quantiles_of(unit_counts)).T
        expected = [_one_resample_s_quantiles(values, counts[unit_codes], row_weights)
                    for counts in unit_counts]
        np.testing.assert_array_equal(found, expected)


@pytest.mark.parametrize("weighted", [False, True])
def test_a_batch_of_resampled_quantiles_sorts_nothing(
        weighted: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    values, units = _uneven_units(23)
    row_weights = None
    if weighted:
        row_weights = np.random.default_rng(24).uniform(0.2, 3.0, len(values))
    quantiles_of = intervals.resampled_quantiles_of(
        values, intervals.unit_codes_of(units), [0.5, 0.9], row_weights=row_weights)
    batches = list(intervals.unit_count_batches(9, len(values), 3, seed=1))

    def refused(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("a batch sorted again what was prepared before it")

    for name in ("argsort", "sort", "unique"):
        monkeypatch.setattr(np, name, refused)
    for unit_counts in batches:
        assert len(quantiles_of(unit_counts)) == 2


# --- The confidence level --------------------------------------------------------------------

def test_the_confidence_level_is_read_from_the_objective() -> None:
    assert intervals.confidence_of(starting_run_file("explore")) == 0.95
    assert intervals.confidence_of({"objective": {"confidence": 0.99}}) == 0.99


@pytest.mark.parametrize(("level", "ends"), [(0.95, (0.025, 0.975)), (0.90, (0.05, 0.95)),
                                             (0.99, (0.005, 0.995))])
def test_an_interval_runs_between_the_two_ends_its_level_leaves(
        level: float, ends: tuple[float, float]) -> None:
    # Exactly the decimal ends, so an interval at 0.95 reads the same quantiles as before.
    assert intervals.interval_ends_of(level) == ends


@pytest.mark.parametrize("level", [0.80, 0.90, 0.95, 0.99, 0.999])
def test_the_normal_reach_and_the_significance_level_follow_the_level(level: float) -> None:
    assert intervals.normal_reach_of(level) == pytest.approx(stats.norm.ppf((1 + level) / 2),
                                                             rel=1e-12)
    assert intervals.significance_level_of(level) == pytest.approx(1 - level, rel=1e-12)
    assert intervals.normal_reach_of(0.95) == stats.norm.ppf(0.975)
    assert intervals.significance_level_of(0.95) == 0.05


# A whole level is written with no stray ".0" (the user's answer of 2026-12-09, Q13).
@pytest.mark.parametrize(("level", "text"), [(0.95, "95%"), (0.90, "90%"), (0.99, "99%"),
                                             (0.80, "80%"), (0.999, "99.9%"),
                                             (0.975, "97.5%")])
def test_a_level_is_written_as_a_percent(level: float, text: str) -> None:
    assert intervals.level_text(level) == text


@pytest.mark.parametrize(("level", "resamples"),[(0.80, 2000), (0.95, 2000), (0.975, 2000),
                                                  (0.98, 5000), (0.99, 5000), (0.995, 25_000),
                                                  (0.999, 25_000)])
def test_the_resamples_follow_the_level(level: float, resamples: int) -> None:
    assert intervals.resamples_of(level) == resamples


@pytest.mark.parametrize("level", [0.80, 0.90, 0.95, 0.975, 0.98, 0.99, 0.995, 0.998])
def test_each_end_of_an_interval_rests_on_at_least_25_resamples(level: float) -> None:
    assert intervals.resamples_of(level) * (1 - level) / 2 >= 25 - 1e-9


@pytest.mark.parametrize("level", [0.90, 0.99])
def test_the_bootstrap_interval_is_its_resamples_percentiles_at_the_level(level: float) -> None:
    replicates = []

    def recorded_mean(groups: list[np.ndarray]) -> float:
        replicates.append(float(groups[0].mean()))
        return replicates[-1]

    values = [np.random.default_rng(3).exponential(2.0, 40)]
    found = intervals.bootstrap_interval(values, recorded_mean, 4, level)
    assert len(replicates) == intervals.resamples_of(level)
    ends = [(1 - level) / 2, (1 + level) / 2]
    assert found == pytest.approx(tuple(np.quantile(replicates, ends)), rel=1e-12)


def test_a_higher_level_gives_a_wider_interval_from_more_resamples() -> None:
    values, units = _uneven_units(6)
    found = {level: intervals.unit_resampled_interval(values, units, _mean_of, 2, level)
             for level in (0.90, 0.95, 0.99)}
    assert found[0.90][0] > found[0.95][0] > found[0.99][0]
    assert found[0.90][1] < found[0.95][1] < found[0.99][1]
    narrow = intervals.block_bootstrap_interval([values], _mean_of_first, 1, 0.90)
    wide = intervals.block_bootstrap_interval([values], _mean_of_first, 1, 0.99)
    assert wide[0] < narrow[0] < narrow[1] < wide[1]


def test_the_weighted_unit_intervals_draw_the_level_s_resamples() -> None:
    _, units = _uneven_units(7)
    resamples = []

    def drawn_of(unit_counts: np.ndarray) -> dict[str, np.ndarray]:
        resamples.append(len(unit_counts))
        return {"units drawn": unit_counts.sum(axis=1)}

    intervals.unit_resampled_intervals_of(drawn_of, units, 1, 0.99)
    assert sum(resamples) == 5000


def _unit_interval_job_at(units: np.ndarray, values: np.ndarray,
                          monkeypatch: pytest.MonkeyPatch
                          ) -> Callable[[int], Callable[[], object]]:
    """The job of one Unit-resampled interval of a mean, given a resample count."""
    unit_codes = intervals.unit_codes_of(units)
    unit_sums = np.bincount(unit_codes, weights=values)
    unit_rows = np.bincount(unit_codes)

    def mean_of(unit_counts: np.ndarray) -> dict[str, np.ndarray]:
        return {"mean": unit_counts @ unit_sums / (unit_counts @ unit_rows)}

    def job_at(count: int) -> Callable[[], object]:
        def resamples_at(level: float) -> int:
            return count

        def job() -> object:
            monkeypatch.setattr(intervals, "resamples_of", resamples_at)
            return intervals.unit_resampled_intervals_of(mean_of, units, 1, 0.99)

        return job

    return job_at


@pytest.mark.scaling
@pytest.mark.slow
def test_a_unit_resampled_interval_s_time_scales_with_its_resamples(
        monkeypatch: pytest.MonkeyPatch) -> None:
    rng = np.random.default_rng(17)
    units = rng.integers(0, 2_000, 20_000)
    values = rng.lognormal(2, 0.8, 20_000)
    scaling.check_time_scales(_unit_interval_job_at(units, values, monkeypatch),
                              (5_000, 10_000))


@pytest.mark.scaling
def test_a_unit_resampled_interval_s_memory_stays_flat_as_its_resamples_grow(
        monkeypatch: pytest.MonkeyPatch) -> None:
    # Resamples are drawn and measured in batches, so more of them hold no more memory.
    rng = np.random.default_rng(18)
    units = rng.integers(0, 500, 20_000)
    values = rng.lognormal(2, 0.8, 20_000)
    scaling.check_peak_flat(_unit_interval_job_at(units, values, monkeypatch),
                            (5_000, 10_000))


# --- The detectable difference ----------------------------------------------------------------
# A claim's detectable difference is read from its own interval: the half-width over the
# interval's z is its standard error, and the difference found 80% of the time in a two-sided
# test at the level the claim is judged at is that error times (z of that level + z of 80%),
# 2.80 at 5%, so half-width x 2.80 / 1.96 for a 95% interval judged at 5%.

def test_the_detectable_difference_is_the_half_width_times_2_80_over_1_96() -> None:
    assert intervals.detectable_difference_of(1.0) == pytest.approx(2.80 / 1.96, rel=1e-3)
    assert intervals.detectable_difference_of(0.42) == pytest.approx(0.42 * 2.80 / 1.96,
                                                                     rel=1e-3)


def test_the_detectable_difference_is_figured_at_the_level_the_claim_is_judged_at() -> None:
    # A declared hypothesis is judged at Holm's level, here the first of three at 5% / 3:
    # the bar is higher, so a larger difference is needed to be found 80% of the time.
    holm = 0.05 / 3
    expected = (stats.norm.ppf(1 - holm / 2) + stats.norm.ppf(0.80)) / stats.norm.ppf(0.975)
    assert intervals.detectable_difference_of(1.0, judged_at=holm) == pytest.approx(expected)
    assert expected > 2.80 / 1.96


def test_the_detectable_difference_reads_an_interval_made_at_the_run_s_level() -> None:
    # A 99% interval's half-width is 2.576 standard errors, and its claim is judged at 1%.
    expected = (stats.norm.ppf(0.995) + stats.norm.ppf(0.80)) / stats.norm.ppf(0.995)
    assert intervals.detectable_difference_of(1.0, level=0.99) == pytest.approx(expected)


def test_the_detectable_difference_reads_an_interval_clustered_by_day() -> None:
    # Clustered on 30 days, the interval and the test both read the t distribution on 29.
    t = stats.t(29)
    expected = (t.ppf(1 - 0.01 / 2) + t.ppf(0.80)) / t.ppf(0.975)
    assert intervals.detectable_difference_of(1.0, judged_at=0.01, days=30) == pytest.approx(
        expected)


def test_the_detectable_difference_of_a_joint_test_is_the_one_it_finds_80_percent_of_the_time(
        ) -> None:
    # A test of 3 directions at once, judged at 5% / 4: more has to be there than for one.
    bar, reach = 0.05 / 4, stats.norm.ppf(0.975)
    joint = intervals.detectable_difference_of(1.0, judged_at=bar, directions=3)
    found = stats.ncx2.sf(stats.chi2.isf(bar, 3), 3, (joint * reach) ** 2)
    assert found == pytest.approx(0.80, abs=1e-6)
    assert joint > intervals.detectable_difference_of(1.0, judged_at=bar)
    by_day = intervals.detectable_difference_of(1.0, judged_at=bar, directions=3, days=40)
    shift = by_day * stats.t(39).ppf(0.975)
    assert stats.ncf.sf(stats.f.isf(bar, 3, 39), 3, 39, shift ** 2) == pytest.approx(
        0.80, abs=1e-6)


def _two_group_draws(rng: np.random.Generator, difference: float, draws: int,
                     rows: int) -> tuple[np.ndarray, np.ndarray]:
    """`draws` pairs of groups of `rows` each, standard deviation 1, the second's mean
    `difference` above the first's, one draw to a row of each array."""
    return (rng.normal(0.0, 1.0, (draws, rows)), rng.normal(difference, 1.0, (draws, rows)))


def _share_found(first: np.ndarray, second: np.ndarray, judged_at: float) -> float:
    """The share of draws whose Welch's t test finds a difference at `judged_at`."""
    p_values = stats.ttest_ind(second, first, axis=1, equal_var=False).pvalue
    return float(np.mean(p_values < judged_at))


@pytest.mark.parametrize("judged_at", [0.05, 0.05 / 3])
def test_about_80_percent_of_draws_find_a_true_difference_set_to_the_detectable_one(
        judged_at: float) -> None:
    # The detectable difference is read from one draw's own 95% Welch interval, as a Report
    # reads it from its claim's, then 2,000 fresh draws with that true difference are tested.
    rng = np.random.default_rng(36)
    rows = 1_000
    first, second = _two_group_draws(rng, 0.0, 1, rows)
    pilot = stats.ttest_ind(second[0], first[0], equal_var=False).confidence_interval(0.95)
    half_width = (pilot.high - pilot.low) / 2
    detectable = intervals.detectable_difference_of(half_width, judged_at=judged_at)
    first, second = _two_group_draws(rng, detectable, 2_000, rows)
    assert _share_found(first, second, judged_at) == pytest.approx(0.80, abs=0.04)


# --- A stated smallest difference: power and TOST ---------------------------------------------

def test_the_power_to_find_the_detectable_difference_is_80_percent() -> None:
    detectable = intervals.detectable_difference_of(0.3)
    assert intervals.power_to_find(detectable, 0.3) == pytest.approx(0.80, abs=1e-3)
    holm = intervals.detectable_difference_of(0.3, judged_at=0.01)
    assert intervals.power_to_find(holm, 0.3, judged_at=0.01) == pytest.approx(0.80, abs=1e-3)


def test_the_power_to_find_a_difference_grows_with_it_and_is_the_bar_at_none() -> None:
    powers = [intervals.power_to_find(difference, 0.3) for difference in (0.0, 0.1, 0.2, 0.4)]
    assert powers[0] == pytest.approx(0.05, abs=1e-6)
    assert powers == sorted(powers)
    assert intervals.power_to_find(-0.2, 0.3) == pytest.approx(powers[2])


def test_the_power_to_find_a_stated_difference_matches_simulated_draws() -> None:
    rng = np.random.default_rng(37)
    rows, stated = 400, 0.15
    half_width = stats.norm.ppf(0.975) * np.sqrt(2 / rows)
    first, second = _two_group_draws(rng, stated, 2_000, rows)
    assert _share_found(first, second, 0.05) == pytest.approx(
        intervals.power_to_find(stated, half_width), abs=0.04)


@pytest.mark.parametrize(("interval", "alike"), [
    ((-0.3, 0.4), True), ((-0.49, 0.49), True), ((-0.6, 0.2), False), ((0.1, 0.7), False),
    ((-0.5, 0.3), False), ((-0.7, 0.7), False)])
def test_an_interval_is_alike_only_when_it_sits_wholly_inside_the_stated_difference(
        interval: tuple[float, float], alike: bool) -> None:
    assert intervals.is_alike(interval, 0.5) is alike


def test_two_means_are_alike_only_when_their_90_percent_interval_sits_inside() -> None:
    # TOST at 5% (statsmodels' ttost_ind, Welch's t) says alike exactly when the 90% Welch
    # interval of the difference lies inside plus or minus the stated difference.
    rng = np.random.default_rng(38)
    stated = 0.25
    verdicts = []
    for draw in range(300):
        rows = int(rng.integers(30, 400))
        first = rng.normal(0.0, 1.0, rows)
        second = rng.normal(rng.uniform(-0.3, 0.3), rng.uniform(0.5, 1.5), rows + draw % 7)
        welch = stats.ttest_ind(first, second, equal_var=False).confidence_interval(0.90)
        inside = bool(-stated < welch.low and welch.high < stated)
        assert intervals.means_are_alike(first, second, stated) is inside, draw
        verdicts.append(inside)
    assert any(verdicts) and not all(verdicts)


def test_two_means_far_apart_are_never_alike() -> None:
    rng = np.random.default_rng(39)
    first, second = rng.normal(0.0, 1.0, 5_000), rng.normal(1.0, 1.0, 5_000)
    assert intervals.means_are_alike(first, second, 0.25) is False


def test_no_observed_power_is_offered() -> None:
    # Observed power only restates the p-value (Hoenig and Heisey 2001): power is given only
    # for a difference the person stated before the run.
    assert not [name for name in vars(intervals) if "observed" in name.lower()]
