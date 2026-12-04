"""The intervals and adjustments every claim shares, `eda_helper/intervals.py`: Holm and
Benjamini-Hochberg, each held to the worked example of its source, and the bootstrap, the block
bootstrap and the Unit-resampled interval, each held by its coverage on synthetic data."""

from __future__ import annotations

import numpy as np
import pytest

from eda_helper import intervals
from eda_helper.refusals import Refused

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


def _coverage(true_value: float, intervals_found: list[tuple[float, float]]) -> float:
    """The share of `intervals_found` that hold `true_value`."""
    held = [low <= true_value <= high for low, high in intervals_found]
    return sum(held) / len(held)


def test_the_bootstrap_interval_covers_a_skewed_mean_about_95_times_in_100() -> None:
    # Exponential waits with a true mean of 1, 40 to a sample: the percentile bootstrap
    # under-covers a little at this size (Efron and Tibshirani 1993, ch. 13).
    rng = np.random.default_rng(11)
    found = [intervals.bootstrap_interval([rng.exponential(1.0, 40)], _mean_of_first, seed)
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
        sizes_and_mean, seed=3)
    assert sizes_seen == {(3, 5)}
    assert 8.0 <= low <= high <= 19.0


def test_the_same_seed_gives_the_same_bootstrap_interval() -> None:
    values = [np.random.default_rng(5).exponential(2.0, 30)]
    first = intervals.bootstrap_interval(values, _mean_of_first, seed=7)
    assert intervals.bootstrap_interval(values, _mean_of_first, seed=7) == first
    assert intervals.bootstrap_interval(values, _mean_of_first, seed=8) != first


def test_a_statistic_that_fails_on_a_resample_gives_no_interval() -> None:
    # A group of two equal values and one other: some resamples hold no spread at all.
    def spread_ratio(groups: list[np.ndarray]) -> float:
        with np.errstate(divide="ignore", invalid="ignore"):
            return float(groups[0].mean() / groups[0].std())

    low, high = intervals.bootstrap_interval([np.array([1.0, 1.0, 2.0])], spread_ratio, 1)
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
    blocked = [intervals.block_bootstrap_interval([one], _mean_of_first, seed)
               for seed, one in enumerate(series)]
    plain = [intervals.bootstrap_interval([one], _mean_of_first, seed)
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
        [weak, strong], _difference_of_means, seed=1)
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
    by_unit = [intervals.unit_resampled_interval(values, units, _mean_of, seed)
               for seed, (values, units) in enumerate(samples)]
    by_row = [intervals.bootstrap_interval([values], _mean_of_first, seed)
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

    low, high = intervals.unit_resampled_interval(rows, units, whole_units_only, seed=2)
    assert 0.0 <= low <= high <= 5.0


def test_one_unit_can_t_be_resampled() -> None:
    with pytest.raises(Refused, match="at least 2 Units"):
        intervals.unit_resampled_interval(np.arange(4.0), np.zeros(4), _mean_of, seed=1)


def _mean_of(values: np.ndarray) -> float:
    """The mean of `values`."""
    return float(values.mean())
