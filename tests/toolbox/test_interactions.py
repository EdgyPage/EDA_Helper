"""The Training screen's scores, candidates, and growth in rows and pairs."""

from __future__ import annotations

import math
from collections.abc import Callable
from itertools import product
from timeit import repeat

import numpy as np
import pandas as pd
import pytest

from eda_helper import interactions, suite_models
from scaling import ROWS, _peak_bytes_of, allowed_growth, check_time_scales

PREDICTORS = ["staff", "site", "noise_a", "noise_b"]
MAIN_EFFECT_INTERVALS = {"staff": [(4.0, 6.0)], "site": [(-1.0, 1.0)],
                         "noise_a": [(0.0, 1.0)], "noise_b": [(-1.0, 0.0)]}


def _planted_columns() -> dict[str, pd.Series]:
    """Equal cell counts make the two interactions and the marginal effects independent."""
    staff, site, noise_a, noise_b = np.tile(list(product([-1, 1], repeat=4)), (64, 1)).T
    target = 5.0 * staff + 4.0 * staff * site + 2.0 * noise_a * noise_b
    return {"staff": pd.Series(staff, dtype=float), "site": pd.Series(site, dtype=float),
            "noise_a": pd.Series(noise_a, dtype=float),
            "noise_b": pd.Series(noise_b, dtype=float),
            "target": pd.Series(target)}


def test_fast_ranks_the_planted_pair_and_weak_heredity_leaves_a_pair_in_the_table() -> None:
    result = interactions.screen_of(_planted_columns(), "target", PREDICTORS,
                                    main_effect_intervals=MAIN_EFFECT_INTERVALS, seed=7, keep=1)

    assert len(result.table) == 6
    pairs = {frozenset((row.first, row.second)): row for row in result.table.itertuples()}
    supported = pairs[frozenset(("staff", "site"))]
    unsupported = pairs[frozenset(("noise_a", "noise_b"))]
    assert supported.fast_score == result.table["fast_score"].max()
    assert supported.fast_score > unsupported.fast_score > 0
    assert not unsupported.sources
    (candidate,) = result.kept
    assert set(candidate.predictors) == {"staff", "site"}
    assert tuple(candidate.sources) == ("FAST",)


def test_the_yes_no_screen_uses_missing_values_as_a_bin_and_caps_the_training_sample() -> None:
    rows = np.arange(200_011)
    staff = np.where(rows % 2 == 0, 1.0, np.nan)
    site = pd.Categorical(np.where(rows % 4 < 2, "north", "south"))
    # Yes rates on the four cells are 90%, 10%, 50%, 50%.
    yes = rows // 4 % 10 < np.array([9, 1, 5, 5])[rows % 4]
    columns = {"staff": pd.Series(staff), "site": pd.Series(site),
               "target": pd.Series(pd.Categorical(yes, categories=[False, True]))}

    result = interactions.screen_of(columns, "target", ["staff", "site"],
                                    main_effect_intervals={"site": [(0.2, 0.6)]},
                                    seed=7, keep=1)

    assert result.sample.population == 200_011
    assert result.sample.size == 200_000
    assert len(np.unique(result.sample.rows)) == 200_000
    assert result.table["fast_score"].item() > 0


def test_one_pair_names_both_existing_tree_fits_and_the_screen_also_keeps_rules() -> None:
    columns = _planted_columns()
    columns["part"] = pd.Series(pd.Categorical(["training"] * len(columns["target"]),
                                               categories=["training", "validation",
                                                           "confirmation"]))
    predictors = ["staff", "site"]
    rows = suite_models.model_rows_of(columns, "target", "numeric", {"full": predictors},
                                     seed=7, level=0.95)
    shallow = suite_models.fit_shallow_tree(rows, "full")
    boosted = suite_models.fit_gradient_boosting(rows, "full")

    result = interactions.screen_of(columns, "target", predictors,
                                    main_effect_intervals=MAIN_EFFECT_INTERVALS,
                                    fits=[shallow, boosted], seed=7, keep=25)

    (pair,) = [candidate for candidate in result.kept if not candidate.conditions]
    assert set(pair.predictors) == {"staff", "site"}
    assert set(pair.sources) == {"FAST", "shallow tree", "gradient boosting"}
    rules = [candidate for candidate in result.kept if candidate.conditions]
    assert 1 <= len(rules) <= 10
    assert all("RuleFit" in rule.sources and 1 <= len(rule.conditions) <= 2 for rule in rules)


def _screen_job(rows: int, width: int) -> Callable[[], interactions.InteractionScreen]:
    """Make deterministic input before timing or tracing the entire screen."""
    rng = np.random.default_rng(7)
    predictors = [f"p{column}" for column in range(width)]
    target = pd.Series(rng.normal(size=rows))
    columns = {predictor: pd.Series(rng.normal(size=rows)) for predictor in predictors}
    columns["target"] = target

    def screen() -> interactions.InteractionScreen:
        return interactions.screen_of(columns, "target", predictors,
                                      main_effect_intervals={}, seed=7, keep=10)

    return screen


@pytest.mark.slow
@pytest.mark.scaling
def test_fast_work_grows_linearly_with_rows_below_the_sample_cap() -> None:
    def job_at(rows: int) -> Callable[[], interactions.InteractionScreen]:
        return _screen_job(rows, 20)

    print("FAST row baseline: 50,000 Training rows, 20 Predictors, 190 pairs")
    check_time_scales(job_at, (50_000, 100_000))


@pytest.mark.slow
@pytest.mark.scaling
def test_fast_work_tracks_the_number_of_pairs_when_predictors_double() -> None:
    smaller = _screen_job(50_000, 20)
    larger = _screen_job(50_000, 40)
    smaller_pairs, larger_pairs = len(smaller().table), len(larger().table)
    assert (smaller_pairs, larger_pairs) == (math.comb(20, 2), math.comb(40, 2))
    expected_growth = larger_pairs / smaller_pairs
    measured_growth = min(repeat(larger, number=1)) / min(repeat(smaller, number=1))
    bound = expected_growth * allowed_growth() / 2
    print(f"FAST width baseline: 50,000 Training rows, 20 Predictors, {smaller_pairs} pairs. "
          f"At 40 Predictors: {larger_pairs} pairs, {expected_growth:.2f}x expected, "
          f"{measured_growth:.2f}x measured, {bound:.2f}x test bound")
    assert measured_growth <= bound


@pytest.mark.slow
@pytest.mark.scaling
def test_fast_peak_does_not_hold_a_grid_for_each_pair_when_predictors_double() -> None:
    rows = 1_000
    smaller = _peak_bytes_of(_screen_job(rows, 20))
    larger = _peak_bytes_of(_screen_job(rows, 40))
    extra_pairs = math.comb(40, 2) - math.comb(20, 2)
    # Allow three 64-bit row vectors per added Predictor and 512 bytes per extra table row.
    # The resulting allowance is smaller than keeping even one float grid per added pair.
    shared_storage_growth = 3 * 8 * rows * 20 + 512 * extra_pairs
    print(f"FAST memory baseline: {rows:,} Training rows, 20 Predictors, 190 pairs, "
          f"{smaller / 1024:.1f} KiB peak. At 40 Predictors and 780 pairs: "
          f"{larger / 1024:.1f} KiB peak")
    assert larger <= smaller + shared_storage_growth


def test_left_out_training_rows_are_excluded_from_both_fast_and_rulefit() -> None:
    columns = _planted_columns()
    predictors = ["staff", "site"]
    training = pd.Categorical(["training"] * len(columns["target"]),
                              categories=["training", "validation", "confirmation"])
    columns["part"] = pd.Series(training)
    model_rows = suite_models.model_rows_of(columns, "target", "numeric", {"full": predictors},
                                           seed=7, level=0.95)
    fit = suite_models.fit_gradient_boosting(model_rows, "full")
    is_present = (columns["staff"] > 0) | (columns["noise_a"] > 0)
    columns["staff"] = columns["staff"].where(is_present)
    baseline = interactions.screen_of(columns, "target", predictors, fits=[fit],
                                      main_effect_intervals=MAIN_EFFECT_INTERVALS,
                                      seed=7, keep=25)
    excluded = {"staff": pd.Series([0.0, 1.0]), "site": pd.Series([1.0, 1.0]),
                "target": pd.Series([10_000.0, -10_000.0]),
                "part": pd.Series(pd.Categorical(["training", "validation"],
                                                 categories=training.categories))}
    all_rows = {name: pd.concat([columns[name], extra], ignore_index=True)
                for name, extra in excluded.items()}
    eligible = np.ones(len(all_rows["target"]), dtype=bool)
    eligible[-2] = False
    result = interactions.screen_of(all_rows, "target", predictors, fits=[fit],
                                    main_effect_intervals=MAIN_EFFECT_INTERVALS,
                                    seed=7, keep=25, training_eligible=eligible)

    assert result.sample.population == len(columns["target"])
    assert result.table.iloc[0].fast_score > 0
    assert any(candidate.conditions for candidate in result.kept)
    pd.testing.assert_frame_equal(result.table, baseline.table)


def test_rulefit_routes_adjacent_float32_values_like_the_fitted_boosting_tree() -> None:
    lower = np.nextafter(np.float32(1), np.float32(2))
    upper = np.nextafter(lower, np.float32(2))
    values = np.tile([lower, upper], 256)
    training = pd.Categorical(["training"] * len(values),
                              categories=["training", "validation", "confirmation"])
    columns = {"staff": pd.Series(values), "target": pd.Series(np.tile([0.0, 10.0], 256)),
               "part": pd.Series(training)}
    rows = suite_models.model_rows_of(columns, "target", "numeric", {"full": ["staff"]},
                                     seed=7, level=0.95)
    fit = suite_models.fit_gradient_boosting(rows, "full")
    result = interactions.screen_of(columns, "target", ["staff"], main_effect_intervals={},
                                    fits=[fit], model_rows=rows, seed=7, keep=25)

    predicted = suite_models.predictions_of(fit, rows, np.arange(len(values)))
    below = predicted < predicted.mean()
    assert below.sum() == len(values) // 2
    assert result.kept
    for rule in result.kept:
        (condition,) = rule.conditions
        assert float(lower) < condition.threshold < float(upper)
        expected = below if condition.left else ~below
        indicator = interactions.rule_indicator_of(rule.conditions, rows.predictors)
        np.testing.assert_array_equal(indicator, expected)


@pytest.mark.slow
@pytest.mark.scaling
def test_fast_above_the_sample_cap_keeps_the_same_number_of_rows_and_pairs() -> None:
    def job_at(rows: int) -> Callable[[], interactions.InteractionScreen]:
        return _screen_job(rows, 20)

    for rows in ROWS:
        result = job_at(rows)()
        assert result.sample.population == rows
        assert result.sample.size == interactions.SCREEN_ROWS
        assert len(result.table) == 190
    print("FAST above cap: 20 Predictors, 190 pairs, 200,000 sampled rows at both sizes")
    check_time_scales(job_at, ROWS)


def _rule_paths(count: int) -> list[tuple[interactions.RuleCondition, ...]]:
    paths = []
    for code in range(count):
        left = interactions.RuleCondition(column="site", left=False, missing_left=False,
                                          threshold=code - 0.5)
        right = interactions.RuleCondition(column="site", left=True, missing_left=False,
                                           threshold=code + 0.5)
        paths.append((left, right))
    return paths


def test_rulefit_with_a_full_indicator_cache_and_without_a_cache_agrees() -> None:
    paths = _rule_paths(40)
    predictors = {"site": np.arange(4_000) % 41}
    target = np.sin(predictors["site"])
    centered = target - target.mean()
    cached = interactions._rule_fit_inputs_of(paths, predictors, centered, 24_000)
    uncached = interactions._rule_fit_inputs_of(paths, predictors, centered, 0)
    assert all(rule.bits is not None for rule in cached)
    assert all(rule.bits is None for rule in uncached)

    first, first_finished = interactions._rule_coefficients_of(cached, predictors, centered)
    second, second_finished = interactions._rule_coefficients_of(uncached, predictors, centered)

    assert first_finished and second_finished
    assert np.count_nonzero(first) > interactions.STRONGEST_RULES
    np.testing.assert_array_equal(first, second)


@pytest.mark.slow
@pytest.mark.scaling
def test_rulefit_time_and_indicator_memory_when_rules_double() -> None:
    predictors = {"site": np.arange(4_000, dtype=float) % 161}
    centered = (predictors["site"] == 0).astype(float)
    centered -= centered.mean()
    cache_bytes = 4_000

    def job_at(count: int) -> Callable[[], object]:
        paths = _rule_paths(count)

        def fit() -> object:
            rules = interactions._rule_fit_inputs_of(paths, predictors, centered, cache_bytes)
            cached = sum(rule.bits.nbytes for rule in rules if rule.bits is not None)
            assert cached == cache_bytes
            coefficients, finished = interactions._rule_coefficients_of(
                rules, predictors, centered)
            assert finished and coefficients[0] > 0
            return coefficients

        return fit

    print("RuleFit baseline: 4,000 Training rows, 80 rules, 4,000-byte indicator cache")
    check_time_scales(job_at, (80, 160))
    smaller = _peak_bytes_of(job_at(80))
    larger = _peak_bytes_of(job_at(160))
    print(f"RuleFit traced peak at 80 and 160 rules: {smaller / 1024:.1f} KiB and "
          f"{larger / 1024:.1f} KiB")
    assert larger <= smaller + 256 * (160 - 80)
