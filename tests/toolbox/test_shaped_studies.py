"""What tests/toolbox/shaped_studies.py promises of each shape and each planted truth."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from scipy import stats

from shaped_studies import (
    NUMBER_SHAPES, NUMBERS_IN_A_STUDY, PAIRS, SHARE_PAIRS, TINY_SHARE, TRUTHS, shaped_study,
)

ROWS = 20_000
SHARE = 0.2


@pytest.fixture(scope="module")
def shapes() -> dict[str, np.ndarray]:
    """Each number column, from the first Study that holds it."""
    found: dict[str, np.ndarray] = {}
    for seed in range(40):
        table = shaped_study(seed, rows=ROWS).table
        for name in table.columns.intersection(list(NUMBER_SHAPES)):
            found.setdefault(name, table[name].to_numpy())
    return found


def test_every_shape_reaches_a_study(shapes: dict[str, np.ndarray]) -> None:
    assert set(shapes) == set(NUMBER_SHAPES)


def test_the_long_tails_lean_right_and_the_percentage_leans_left(
        shapes: dict[str, np.ndarray]) -> None:
    for name in ("amount", "amount_second", "distance_km", "hours", "hours_waiting"):
        assert stats.skew(shapes[name]) > 1, name
        assert shapes[name].min() > 0, name
    assert stats.skew(shapes["yield_percent"]) < -1
    assert shapes["yield_percent"].max() <= 100


def test_the_counts_hold_zeros_and_the_change_goes_below_0(
        shapes: dict[str, np.ndarray]) -> None:
    assert 0.2 < np.mean(shapes["defects"] == 0) < 0.3
    assert 0.45 < np.mean(shapes["staff_absent"] == 0) < 0.55
    assert shapes["items"].min() == 1
    assert 0.2 < np.mean(shapes["change"] < 0) < 0.45


def test_the_temperature_has_two_humps_with_a_gap_between(
        shapes: dict[str, np.ndarray]) -> None:
    low, gap, high = (np.mean(np.abs(shapes["temperature"] - middle) < 2)
                      for middle in (60, 72, 85))
    assert gap < 0.1 * min(low, high)


def test_the_pressure_has_rare_values_far_above_the_rest(shapes: dict[str, np.ndarray]) -> None:
    far = shapes["pressure"] > 3 * np.median(shapes["pressure"])
    assert 0.005 < far.mean() < 0.015


def test_the_price_takes_few_values_and_the_scales_differ(
        shapes: dict[str, np.ndarray]) -> None:
    assert len(np.unique(shapes["price"])) == 6
    assert np.median(shapes["amount"]) > 50 * np.median(shapes["hours"])


def test_columns_that_go_together_do() -> None:
    for pair in (("amount", "hours"), ("amount", "amount_second")):
        table = shaped_study(1, rows=ROWS, pair=pair).table
        assert stats.spearmanr(table[pair[0]], table[pair[1]]).statistic > 0.4
    table = shaped_study(1, rows=ROWS, pair=("distance_km", "travel_minutes")).table
    assert stats.spearmanr(table["distance_km"], table["travel_minutes"]).statistic > 0.9


def test_a_seed_gives_the_same_study_and_another_seed_another() -> None:
    first, again, other = (shaped_study(seed, rows=500, truth="rate", share=SHARE)
                           for seed in ([3, 4], [3, 4], [3, 5]))
    pd.testing.assert_frame_equal(first.table, again.table)
    assert not np.array_equal(first.table["value"], other.table["value"])


@pytest.mark.parametrize("truth", [name for name in TRUTHS if name != "none"])
def test_a_truth_holds_its_stated_share_of_the_target(truth: str) -> None:
    for pair in SHARE_PAIRS if truth == "share" else PAIRS:
        study = shaped_study(7, rows=ROWS, truth=truth, share=SHARE, pair=pair)
        assert len(study.table.columns) == NUMBERS_IN_A_STUDY + 4
        explained = np.corrcoef(study.signal, study.table["value"])[0, 1] ** 2
        assert explained == pytest.approx(SHARE, abs=0.03), pair


def test_the_ratios_follow_the_pair_in_its_stated_order() -> None:
    pair = ("amount", "items")
    planted = {truth: shaped_study(5, rows=500, truth=truth, share=SHARE, pair=pair)
               for truth in ("rate", "reverse rate", "log rate")}
    for truth, study in planted.items():
        rate = study.table["amount"] / study.table["items"]
        expected = {"rate": rate, "reverse rate": 1 / rate, "log rate": np.log(rate)}[truth]
        # The lowest 1 in 100 values below the line are read as an ordinary low one.
        assert np.mean(np.isclose(study.form, expected)) >= 0.98, truth


def test_nothing_planted_leaves_a_target_no_column_follows() -> None:
    study = shaped_study(2, rows=ROWS)
    assert not study.signal.any()
    first = study.table[study.pair[0]]
    assert abs(stats.spearmanr(first, study.table["value"]).statistic) < 0.03


@pytest.mark.parametrize(("truth", "below"), [("rate", "items"), ("reverse rate", "amount")])
def test_zeros_and_tiny_values_are_put_below_the_line(truth: str, below: str) -> None:
    usual, lowered = (
        shaped_study(4, rows=ROWS, truth=truth, share=SHARE, pair=("amount", "items"), **low)
        for low in ({}, {"zeros": 0.1, "tiny": 0.05}))
    ratio = lowered.table[below] / usual.table[below]
    assert np.mean(ratio == 0) == pytest.approx(0.1, abs=0.01)
    assert np.mean(np.isclose(ratio, TINY_SHARE)) == pytest.approx(0.05, abs=0.01)
    assert np.isfinite(lowered.form).all()


def test_a_zero_means_a_high_rate_or_the_one_that_was_lost() -> None:
    low = {"rows": ROWS, "truth": "rate", "share": SHARE, "pair": ("amount", "items"),
           "zeros": 0.1}
    high, lost = (shaped_study(4, zero_means=means, **low) for means in ("high", "ordinary"))
    is_zero = high.table["items"] == 0
    assert high.form[is_zero].mean() > 1.3 * high.form[~is_zero].mean()
    assert lost.form[is_zero].mean() == pytest.approx(lost.form[~is_zero].mean(), rel=0.1)


def test_the_classes_are_cut_at_their_stated_shares() -> None:
    planted = {"truth": "rate", "share": SHARE, "rows": ROWS}
    even = shaped_study(6, target_type="boolean", noise="even", **planted).table["value"]
    uneven = shaped_study(6, target_type="boolean", noise="uneven", **planted).table["value"]
    three = shaped_study(6, target_type="categorical", **planted).table["value"]
    assert even.mean() == pytest.approx(0.5, abs=0.001)
    assert uneven.mean() == pytest.approx(0.3, abs=0.001)
    assert three.value_counts(normalize=True).round(3).to_dict() == {
        "low": 0.5, "middle": 0.3, "high": 0.2}


def test_a_bell_study_has_plain_bell_curves_around_0() -> None:
    study = shaped_study(8, rows=ROWS, truth="crossing", share=SHARE, bell=True)
    numbers = study.table[study.table.columns.intersection(list(NUMBER_SHAPES))]
    assert numbers.shape[1] == NUMBERS_IN_A_STUDY
    assert np.abs(stats.skew(numbers)).max() < 0.1
    assert numbers.mean().abs().max() < 0.05
