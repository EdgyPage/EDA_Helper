"""The shuffle (Monte Carlo permutation) test, `eda_helper/shuffle_test.py`, the one place
one is made: p's formula and its ties, its exactness on seeded pure-noise Targets, Units and a
Predictor's block moving together, rows shuffled inside each Unit (`within_units=True`), a
seeded run repeating exactly, the lookup-table null shared by every Predictor of one binned
shape, and the family's Benjamini-Hochberg decision.

A statistic is a gain, larger is better: it is called with a stack of Targets (or blocks), one
per row of its first axis, and returns one score each, so a caller re-reads its fixed work
across the copies and never refits."""

from __future__ import annotations

import numpy as np
import pytest
from scipy import stats
from statsmodels.stats.proportion import proportion_confint

from eda_helper import intervals, shuffle_test, steps_explore

SEED = steps_explore.SEED


def _least_squares_gain(design: np.ndarray):
    """The in-sample sum of squares a least-squares fit on `design` explains, for each Target
    of a stack: the pseudo-inverse is computed once and re-read by every copy."""
    with_intercept = np.column_stack([np.ones(len(design)), design])
    hat = with_intercept @ np.linalg.pinv(with_intercept)

    def gain(targets: np.ndarray) -> np.ndarray:
        centred = targets - targets.mean(axis=1, keepdims=True)
        fitted = centred @ hat.T
        return (fitted * fitted).sum(axis=1)
    return gain


def _recording(statistic):
    """`statistic`, keeping every stack it is called with."""
    seen: list[np.ndarray] = []

    def recorded(stack: np.ndarray) -> np.ndarray:
        seen.append(np.array(stack))
        return statistic(stack)
    return recorded, seen


def _mutual_information(bins: np.ndarray, classes: int):
    """The mutual information of fixed bin labels with each class Target of a stack."""
    bin_count = int(bins.max()) + 1

    def information(targets: np.ndarray) -> np.ndarray:
        targets = targets.astype(np.intp)
        cells = bins[None, :] * classes + targets
        rows = targets.shape[1]
        scores = np.empty(targets.shape[0])
        for copy, cell in enumerate(cells):
            joint = np.bincount(cell, minlength=bin_count * classes).reshape(bin_count, classes)
            joint = joint / rows
            outer = joint.sum(axis=1, keepdims=True) * joint.sum(axis=0, keepdims=True)
            held = joint > 0
            scores[copy] = float((joint[held] * np.log(joint[held] / outer[held])).sum())
        return scores
    return information


# p's formula and ties


def test_p_counts_the_copies_at_least_as_good_plus_one_over_copies_plus_one() -> None:
    assert shuffle_test.p_value(5.0, np.array([1.0, 2.0, 3.0, 4.0])) == 1 / 5
    assert shuffle_test.p_value(2.5, np.array([1.0, 2.0, 3.0, 4.0])) == 3 / 5
    assert shuffle_test.p_value(0.0, np.array([1.0, 2.0, 3.0, 4.0])) == 1.0


def test_a_tie_counts_as_at_least_as_good() -> None:
    assert shuffle_test.p_value(2.0, np.array([1.0, 2.0, 2.0, 3.0])) == (1 + 3) / 5


def test_ninety_nine_copies_by_default_so_p_can_reach_one_in_a_hundred() -> None:
    gain = _least_squares_gain(np.arange(40.0)[:, None])
    target = np.arange(40.0)
    result = shuffle_test.run(gain, target, seed=SEED, name="Yield")
    assert shuffle_test.DEFAULT_COPIES == 99
    assert result.copies == 99
    assert result.p == 0.01
    assert result.kept


def test_the_statistic_reads_stacks_the_real_rows_and_each_copy_once() -> None:
    rng = np.random.default_rng(3)
    gain, seen = _recording(_least_squares_gain(rng.normal(size=(30, 2))))
    target = rng.normal(size=30)
    result = shuffle_test.run(gain, target, seed=SEED, name="Yield", copies=49)
    assert all(stack.ndim == 2 and stack.shape[1] == 30 for stack in seen)
    assert sum(len(stack) for stack in seen) == 49 + 1
    copies = np.concatenate(seen)
    assert result.statistic == pytest.approx(gain(target[None, :])[0], rel=1e-12)
    assert sorted(map(tuple, np.sort(copies, axis=1))) == [tuple(np.sort(target))] * 50


def test_the_decision_is_p_at_most_alpha() -> None:
    rng = np.random.default_rng(5)
    gain = _least_squares_gain(rng.normal(size=(30, 2)))
    target = rng.normal(size=30)
    result = shuffle_test.run(gain, target, seed=SEED, name="Yield")
    assert result.alpha == 0.05
    assert result.kept == (result.p <= 0.05)
    loose = shuffle_test.run(gain, target, seed=SEED, name="Yield", alpha=1.0)
    assert loose.p == result.p
    assert loose.kept


# Exactness


def test_on_seeded_noise_targets_the_keep_rate_holds_alpha() -> None:
    rng = np.random.default_rng(27)
    design = rng.normal(size=(60, 3))
    gain = _least_squares_gain(design)
    keeps = sum(
        shuffle_test.run(gain, rng.normal(size=60), seed=SEED, name=f"noise {target}").kept
        for target in range(400))
    low, high = proportion_confint(keeps, 400, alpha=0.05, method="wilson")
    assert low <= 0.05 <= high, keeps


# Units and blocks move together


def test_every_row_of_a_unit_takes_another_units_target_together() -> None:
    sizes = [2, 2, 2, 3, 3, 3, 3, 1, 1]
    units = np.repeat(np.arange(len(sizes)), sizes)
    rows = len(units)
    target = np.arange(float(rows)) * 10
    gain, seen = _recording(lambda stack: stack[:, 0])
    shuffle_test.run(gain, target, seed=SEED, name="Yield", units=units)
    by_unit = {unit: tuple(target[units == unit]) for unit in range(len(sizes))}
    moved = False
    for copy in np.concatenate(seen):
        taken = [tuple(copy[units == unit]) for unit in range(len(sizes))]
        assert sorted(taken) == sorted(by_unit.values())
        moved = moved or taken != [by_unit[unit] for unit in range(len(sizes))]
    assert moved


def test_a_predictors_block_moves_its_rows_together() -> None:
    rows = 24
    category = np.arange(rows) % 3
    one_hot = np.eye(3)[category]
    block = np.column_stack([np.arange(float(rows)), one_hot])
    gain, seen = _recording(lambda stack: stack[:, :, 1:].sum(axis=(1, 2)))
    shuffle_test.run(gain, block, seed=SEED, name="Machine", copies=19)
    copies = np.concatenate(seen)
    assert copies.shape == (20, rows, 4)
    moved = False
    for copy in copies:
        order = copy[:, 0].astype(np.intp)
        assert sorted(order) == list(range(rows))
        np.testing.assert_array_equal(copy, block[order])
        moved = moved or not np.array_equal(order, np.arange(rows))
    assert moved


# Rows shuffled inside each Unit


def test_a_shuffle_within_units_gives_each_unit_its_own_rows_in_another_order() -> None:
    sizes = [2, 3, 3, 5, 1]
    units = np.random.default_rng(4).permutation(np.repeat(np.arange(len(sizes)), sizes))
    rows = len(units)
    # A block whose columns name each row, so a row's columns must move together.
    block = np.column_stack([np.arange(float(rows)), np.arange(float(rows)) * 10])
    gain, seen = _recording(lambda stack: stack[:, 0, 0])
    shuffle_test.run(gain, block, seed=SEED, name="Yield", units=units, within_units=True)
    copies = np.concatenate(seen)[1:]
    assert len(copies) == 99
    of_three = np.flatnonzero(units == 1)
    orders = set()
    for copy in copies:
        order = copy[:, 0].astype(np.intp)
        np.testing.assert_array_equal(copy, block[order])
        np.testing.assert_array_equal(units[order], units)
        assert sorted(order) == list(range(rows))
        orders.add(tuple(order[of_three]))
    assert len(orders) == 6, "every order of a Unit of three rows"


def test_a_shuffle_within_units_repeats_and_one_null_table_reads_it_too() -> None:
    rng = np.random.default_rng(5)
    units, target = np.repeat(np.arange(10), 4), rng.normal(size=40)
    gain = _least_squares_gain(rng.normal(size=(40, 2)))
    drawn = {"seed": SEED, "name": "Yield", "units": units}
    within = shuffle_test.shuffled_statistics(gain, target, **drawn, within_units=True)
    again = shuffle_test.shuffled_statistics(gain, target, **drawn, within_units=True)
    np.testing.assert_array_equal(within, again)
    assert not np.array_equal(within, shuffle_test.shuffled_statistics(gain, target, **drawn))
    table = shuffle_test.NullTable(target, **drawn, within_units=True)
    np.testing.assert_array_equal(table.null("one shape", gain), within)


def test_within_units_the_keep_rate_holds_alpha_however_much_the_units_differ() -> None:
    rng = np.random.default_rng(72)
    units = np.repeat(np.arange(12), 5)
    gain = _least_squares_gain(rng.normal(size=(60, 3)))
    keeps = sum(
        shuffle_test.run(gain, 3 * rng.normal(size=12)[units] + rng.normal(size=60), seed=SEED,
                         name=f"noise {target}", units=units, within_units=True).kept
        for target in range(400))
    low, high = proportion_confint(keeps, 400, alpha=0.05, method="wilson")
    assert low <= 0.05 <= high, keeps


@pytest.mark.parametrize(("sizes", "swapped", "within"), [
    ([1] * 30, True, False),
    ([10, 10, 10], False, True),
    ([1, 2, 3, 4], False, True),
    ([3], False, False),
    ([3, 3], False, True),
    ([2] * 4, True, False),
    ([2] * 5, True, True),
])
def test_each_kind_of_shuffle_needs_enough_orders_for_p_to_reach_alpha(
        sizes: list[int], swapped: bool, within: bool) -> None:
    # Within Units the orders multiply: 2! for each pair of rows, 3! for each three.
    units = np.repeat(np.arange(len(sizes)), sizes)
    assert shuffle_test.can_reach_alpha(units) == swapped
    assert shuffle_test.can_reach_alpha(units, within_units=True) == within


# A seeded run repeats


def test_a_seeded_run_repeats_exactly_and_a_name_draws_its_own_copies() -> None:
    rng = np.random.default_rng(8)
    design = rng.normal(size=(50, 2))
    target = rng.normal(size=50)
    first, first_seen = _recording(_least_squares_gain(design))
    second, second_seen = _recording(_least_squares_gain(design))
    other, other_seen = _recording(_least_squares_gain(design))
    once = shuffle_test.run(first, target, seed=SEED, name="Yield")
    again = shuffle_test.run(second, target, seed=SEED, name="Yield")
    shuffle_test.run(other, target, seed=SEED, name="Scrap")
    assert once == again
    np.testing.assert_array_equal(np.concatenate(first_seen), np.concatenate(second_seen))
    assert not np.array_equal(np.concatenate(first_seen), np.concatenate(other_seen))
    assert once.seed == SEED
    assert once.name == "Yield"


# The lookup-table null


def test_the_lookup_table_null_equals_each_predictors_own_null_in_distribution() -> None:
    rng = np.random.default_rng(52)
    rows, classes = 200, 2
    target = rng.integers(0, classes, size=rows)
    shape = np.repeat(np.arange(10), rows // 10)
    first, second = rng.permutation(shape), rng.permutation(shape)
    table = shuffle_test.NullTable(target, seed=SEED, name="Defect", copies=1999)
    shared = table.null("10 bins of 20", _mutual_information(first, classes))
    own = shuffle_test.shuffled_statistics(_mutual_information(second, classes), target,
                                           seed=SEED, name="Defect by Pressure", copies=1999)
    assert len(shared) == len(own) == 1999
    assert stats.ks_2samp(shared, own).pvalue > 0.001


def test_the_lookup_table_draws_one_null_per_shape() -> None:
    rng = np.random.default_rng(53)
    target = rng.integers(0, 2, size=100)
    shape = np.repeat(np.arange(5), 20)
    table = shuffle_test.NullTable(target, seed=SEED, name="Defect", copies=199)
    first, first_seen = _recording(_mutual_information(rng.permutation(shape), 2))
    second, second_seen = _recording(_mutual_information(rng.permutation(shape), 2))
    once = table.null("5 bins of 20", first)
    again = table.null("5 bins of 20", second)
    np.testing.assert_array_equal(once, again)
    assert sum(len(stack) for stack in first_seen) == 199
    assert second_seen == []
    real = first(target[None, :])[0]
    assert shuffle_test.p_value(real, once) == (1 + int((once >= real).sum())) / 200


# A family's decision


def test_a_screen_of_m_predictors_draws_enough_copies_for_its_floor_to_sit_below_alpha_over_m(
) -> None:
    assert shuffle_test.copies_for_family(50) == 999
    assert shuffle_test.copies_for_family(200) == 3999
    assert shuffle_test.copies_for_family(1) == 99
    for size in (1, 7, 50, 333):
        assert 1 / (shuffle_test.copies_for_family(size) + 1) <= 0.05 / size


def test_a_family_is_kept_by_benjamini_hochberg() -> None:
    p_values = [0.001, 0.008, 0.039, 0.041, 0.6]
    adjusted = intervals.benjamini_hochberg_adjusted(p_values)
    assert shuffle_test.kept_in_family(p_values) == [value <= 0.05 for value in adjusted]
    assert shuffle_test.kept_in_family(p_values) == [True, True, False, False, False]


# The Report's sentence


@pytest.mark.parametrize(("alpha", "bound"), [
    (0.05, "5%"), (0.1, "10%"),
    (0.0001, "the chosen threshold"), (0.01234, "the chosen threshold"),
])
def test_the_sentence_says_what_was_shuffled_the_copies_the_seed_p_and_what_it_means(
        alpha: float, bound: str) -> None:
    gain = _least_squares_gain(np.arange(40.0)[:, None])
    result = shuffle_test.run(gain, np.arange(40.0), seed=SEED, name="Yield", alpha=alpha)
    sentence = result.sentence("the Training rows of Yield")
    assert "the Training rows of Yield" in sentence
    assert "99" in sentence
    assert str(SEED) in sentence
    assert "p = 0.01" in sentence
    assert f"at {alpha}." in sentence
    assert f"at most {bound}" in sentence
    assert ("%" in sentence) == ("%" in bound)
    assert "this test alone" in sentence and "no relation" in sentence
    assert "as likely" in sentence


@pytest.mark.parametrize(("p", "alpha", "verdict"), [
    (0.05, 0.05, "p = 0.050, kept at 0.05"),
    (0.0001, 0.00015, "p < 0.001, kept at 0.00015"),
    (0.0002, 0.00015, "p < 0.001, not kept at 0.00015"),
])
def test_the_sentence_distinguishes_equal_scores_from_p_at_the_threshold(
        p: float, alpha: float, verdict: str) -> None:
    result = shuffle_test.ShuffleTest(name="Yield", seed=SEED, copies=9999, alpha=alpha,
                                      statistic=1.0,
                                      at_least_as_good=round(p * 10_000) - 1)
    sentence = result.sentence("the Training rows of Yield")
    assert verdict in sentence
    assert "shuffled scores equal to the real score" in sentence
    assert "unrounded p is at or below the threshold" in sentence
