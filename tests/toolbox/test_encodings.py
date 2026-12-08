"""The category features made after the Split, and the rules that select them."""

from collections.abc import Callable

import numpy as np
import pandas as pd
import pytest
import scaling

from eda_helper import encodings, suite_models
from eda_helper.clean_dataset import PART_COLUMN, PARTS


def test_frequency_is_a_training_count_per_level_even_for_missing_and_unseen() -> None:
    category = pd.Series(pd.Categorical([
        "usual", "unseen", None, "rare", "usual", "usual", None, "unseen", "rare",
    ]))
    training = np.array([True, False, True, True, False, True, True, False, False])

    result = encodings.frequency_encoding_of(category, training)

    np.testing.assert_array_equal(result, [2, 0, 2, 1, 2, 2, 2, 0, 1])


@pytest.mark.parametrize("unit_count", [2, 8])
def test_a_units_target_encoding_never_reads_any_target_from_that_unit(unit_count: int) -> None:
    levels = ["usual", "rare", "usual", None] + ["usual", "other", "usual", None] * (
        unit_count - 1)
    category = pd.Series(pd.Categorical(levels))
    units = np.repeat(np.arange(unit_count), 4)
    training = np.ones(len(units), dtype=bool)
    target = np.tile([10.0, 5.0, 10.0, 2.0], unit_count)
    extreme = target.copy()
    extreme[0] = 1_000_000.0

    before = np.asarray(encodings.target_encoding_of(category, target, training, units=units))
    after = np.asarray(encodings.target_encoding_of(category, extreme, training, units=units))

    # The rare level can use a fallback, which must also be fitted outside the scored Unit.
    np.testing.assert_allclose(after[units == 0], before[units == 0])
    assert np.isfinite(before[0])
    other_usual_rows = (units != 0) & category.eq("usual").to_numpy()
    assert np.any(after[other_usual_rows] > before[other_usual_rows])


def test_held_out_levels_are_encoded_without_reading_held_out_targets() -> None:
    held_out = ["usual", "unseen", None]
    category = pd.Series(pd.Categorical(["usual", None] * 8 + held_out + held_out))
    units = np.repeat(np.arange(10), [2] * 8 + [3, 3])
    training = np.arange(len(category)) < 16
    target = np.array([10.0, 2.0] * 8 + [1.0] * 6)
    changed_held_out = np.where(training, target, -1_000_000.0)
    changed_training = np.where(training & category.eq("usual"), 20.0, target)

    before = np.asarray(encodings.target_encoding_of(category, target, training, units=units))
    after_held_out = encodings.target_encoding_of(category, changed_held_out, training,
                                                  units=units)
    after_training = encodings.target_encoding_of(category, changed_training, training,
                                                  units=units)

    np.testing.assert_allclose(after_held_out, before)
    np.testing.assert_allclose(before[16:19], before[19:22])
    assert before[16] > before[18]
    assert after_training[16] > before[16]


def test_a_held_out_row_from_a_training_unit_excludes_that_units_target() -> None:
    category = pd.Series(["site", "site", "site", "site"])
    units = np.array([0, 1, 0, 2])
    training = np.array([True, True, False, False])
    target = np.array([1_000_000.0, 2.0, -1_000_000.0, -2_000_000.0])

    result = encodings.target_encoding_of(category, target, training, units=units)

    np.testing.assert_array_equal(result, [2.0, 1_000_000.0, 2.0, 500_001.0])


def test_a_large_finite_target_cannot_change_its_units_level_or_fallback_mean() -> None:
    category = pd.Series(["site", "other", "site", "third", "site", "unseen"])
    units = np.array([0, 0, 1, 2, 0, 0])
    training = np.array([True, True, True, True, False, False])
    target = np.array([1e30, 1e29, 2.0, 6.0, 99.0, 99.0])

    result = encodings.target_encoding_evidence_of(category, target, training, units=units)

    np.testing.assert_array_equal(result.values[units == 0], [2.0, 4.0, 2.0, 4.0])


def test_finite_outside_targets_keep_finite_level_and_fallback_means() -> None:
    category = pd.Series(["site", "site", "site", "site", "unseen", "unseen"])
    units = np.array([0, 0, 1, 0, 1, 2])
    training = np.array([True, True, True, False, False, False])
    target = np.array([1e308, 1e308, 1e308, np.nan, np.nan, np.nan])

    result = encodings.target_encoding_evidence_of(category, target, training, units=units)

    np.testing.assert_array_equal(result.values, [1e308] * 6)
    np.testing.assert_array_equal(result.support, [1, 1, 1, 1, 0, 0])
    np.testing.assert_array_equal(
        result.used_fallback, [False, False, False, False, True, True],
    )


@pytest.mark.parametrize("outside_units", [[1, 2, 3], [1, 1, 1]])
def test_outside_means_keep_small_residuals_when_large_targets_cancel(
    outside_units: list[int],
) -> None:
    category = pd.Series(["site", "site", "site", "site", "unseen"])
    units = np.array([*outside_units, 0, 0])
    training = np.array([True, True, True, False, False])
    target = np.array([1e16, 1.0, -1e16, np.nan, np.nan])

    for order in ([0, 1, 2, 3, 4], [0, 2, 1, 3, 4]):
        result = encodings.target_encoding_evidence_of(
            category.iloc[order], target[order], training[order], units=units[order],
        )
        np.testing.assert_array_equal(result.values[-2:], [1.0 / 3.0, 1.0 / 3.0])


def test_precise_means_across_levels_ignore_the_scored_units_targets() -> None:
    category = pd.Series(["site", "site", "site", "site", "other", "unseen"])
    units = np.array([1, 2, 3, 0, 0, 0])
    training = np.array([True, True, True, True, True, False])
    target = np.array([1e308, 3e-303, -1e308, 1e308, -1e308, np.nan])
    changed = np.array([1e308, 3e-303, -1e308, np.nan, 50.0, np.nan])

    before = encodings.target_encoding_evidence_of(category, target, training, units=units)
    after = encodings.target_encoding_evidence_of(category, changed, training, units=units)

    np.testing.assert_array_equal(before.values[units == 0], [3e-303 / 3.0] * 3)
    np.testing.assert_array_equal(after.values[units == 0], before.values[units == 0])
    np.testing.assert_array_equal(after.support[units == 0], [3, 0, 0])
    np.testing.assert_array_equal(after.used_fallback[units == 0], [False, True, True])


def test_each_unit_keeps_every_other_unit_available_in_either_row_order() -> None:
    units = np.arange(6)
    category = pd.Series(["site"] * len(units))
    training = np.ones(len(units), dtype=bool)
    target = np.array([0.0, 2.0, 4.0, 6.0, 8.0, 10.0])

    result = encodings.target_encoding_of(category, target, training, units=units)
    reversed_result = encodings.target_encoding_of(category.iloc[::-1], target[::-1],
                                                    training[::-1], units=units[::-1])

    np.testing.assert_allclose(result, [6.0, 5.6, 5.2, 4.8, 4.4, 4.0])
    np.testing.assert_array_equal(result, reversed_result[::-1])


def test_target_encoding_values_and_support_exclude_the_scored_unit() -> None:
    # A and B each have two rows at "site" and another at "other". D has no eligible Target.
    category = pd.Series([
        "site", "site", "other", "site", "site", "other", "site", "only", "site",
        "site", "only", "unseen", "site", "unseen",
    ])
    units = np.array(["A", "A", "A", "B", "B", "B", "C", "C", "D", "A", "A", "A", "E", "E"])
    training = np.arange(len(units)) < 9
    target = np.array([100., 200., 300., 10., 30., 20., 50., 70., np.inf, 1., 2., 3., 4., 5.])
    poisoned = np.where(training, target, -1_000_000.0)

    result = encodings.target_encoding_evidence_of(category, target, training, units=units)
    after = encodings.target_encoding_evidence_of(category, poisoned, training, units=units)

    # A's unseen level uses all five eligible rows from B and C.
    # E is absent from Training. Its site mean uses every eligible site row from A, B and C,
    # and its fallback mean uses all eight eligible Training rows across levels.
    np.testing.assert_allclose(result.values, [
        30.0, 30.0, 20.0, 350.0 / 3.0, 350.0 / 3.0, 300.0, 85.0, 110.0, 78.0,
        30.0, 70.0, 36.0, 78.0, 97.5,
    ])
    np.testing.assert_array_equal(result.support, [2, 2, 1, 2, 2, 1, 2, 0, 3, 2, 1, 0, 3, 0])
    np.testing.assert_array_equal(result.used_fallback, result.support == 0)
    np.testing.assert_array_equal(after.values, result.values)
    np.testing.assert_array_equal(after.support, result.support)
    np.testing.assert_array_equal(after.used_fallback, result.used_fallback)


def test_target_encoding_without_any_eligible_outside_unit_is_missing() -> None:
    category = pd.Series(["site", "other", "site", "site", "unseen"])
    units = np.array([0, 0, 1, 0, 2])
    training = np.array([True, True, True, False, False])
    target = np.array([4.0, 8.0, np.nan, 99.0, 99.0])

    result = encodings.target_encoding_evidence_of(category, target, training, units=units)

    np.testing.assert_allclose(result.values, [np.nan, np.nan, 4.0, np.nan, 6.0])
    np.testing.assert_array_equal(result.support, [0, 0, 1, 0, 0])
    np.testing.assert_array_equal(result.used_fallback, [False, False, False, False, True])


@pytest.mark.parametrize("model", ["knn", "naive_bayes", "linear_svm"])
def test_search_includes_target_encoding_from_ten_levels(model: str) -> None:
    assert not encodings.uses_target_encoding(9, model=model, search=True)
    assert encodings.uses_target_encoding(10, model=model, search=True)
    assert not encodings.uses_target_encoding(10, model=model, search=False)


@pytest.mark.parametrize("model", ["knn", "random_forest", "ols"])
def test_plain_models_use_target_encoding_above_fifty_levels(model: str) -> None:
    assert not encodings.uses_target_encoding(50, model=model, search=False)
    assert encodings.uses_target_encoding(51, model=model, search=False)


def test_search_keeps_the_fifty_level_boundary_for_other_models() -> None:
    assert not encodings.uses_target_encoding(50, model="random_forest", search=True)
    assert encodings.uses_target_encoding(51, model="random_forest", search=True)


def test_one_hot_preparation_keeps_missing_and_pools_rare_and_unseen_levels() -> None:
    site = ["usual"] * 100 + [None] * 100 + ["rare"] + ["unseen", "rare", None]
    columns = {
        "target": pd.Series(np.arange(len(site), dtype=float)),
        "site": pd.Series(pd.Categorical(site), name="site"),
        PART_COLUMN: pd.Series(pd.Categorical(["training"] * 201 + ["validation"] * 3,
                                              categories=PARTS)),
    }

    rows = suite_models.model_rows_of(columns, "target", "numeric", {"full": ["site"]},
                                      seed=7, level=0.95)

    levels = np.array(rows.levels["site"])
    assert levels[rows.predictors["site"][[0, 100, 200, 201, 202, 203]]].tolist() == [
        "usual", "(missing)", "Other", "Other", "Other", "(missing)",
    ]


def test_ordered_codes_and_thresholds_follow_the_decided_order() -> None:
    category = pd.Series(pd.Categorical(["urgent", "low", "medium", "low"],
                                        categories=["low", "medium", "urgent"], ordered=True))

    codes = np.asarray(encodings.ordered_codes_of(category))
    assert np.issubdtype(codes.dtype, np.integer)
    np.testing.assert_array_equal(codes, [2, 0, 1, 0])
    np.testing.assert_array_equal(encodings.threshold_indicator_of(category, "medium"),
                                  [True, False, True, False])


@pytest.mark.parametrize("dtype", ["category", "string", "object"])
def test_requested_identifier_features_read_characters_in_row_order(dtype: str) -> None:
    index = [5, 2, 5, 8, 9, 1]
    values = pd.Series(["0017", "W", "BB-305", "0017", None, ""], dtype=dtype,
                       index=index, name="identifier")

    lengths = pd.Series([4, 1, 6, 4, pd.NA, 0], dtype="Int64", index=index, name=values.name)
    prefixes = pd.Series(["00", "W", "BB", "00", pd.NA, ""], dtype="string", index=index,
                         name=values.name)
    pd.testing.assert_series_equal(encodings.identifier_length_of(values), lengths)
    pd.testing.assert_series_equal(encodings.identifier_prefix_of(values, 2), prefixes)


def _target_encoding_job(rows: int, levels: int) -> Callable[[], object]:
    positions = np.arange(rows)
    unit_count = 8_192
    units = positions % unit_count
    # At both level counts each Unit has eight observed levels, out of thousands possible.
    category = pd.Series(pd.Categorical((units + (positions // unit_count) % 8) % levels))
    training = units < 6_144
    target = (positions % 17).astype(float)

    def job() -> object:
        return encodings.target_encoding_evidence_of(category, target, training, units=units)

    return job


@pytest.mark.scaling
@pytest.mark.slow
def test_target_encoding_evidence_time_scales_with_rows() -> None:
    def job_at(rows: int) -> Callable[[], object]:
        return _target_encoding_job(rows, 2_048)

    scaling.check_time_scales(job_at, scaling.ROWS)


@pytest.mark.scaling
@pytest.mark.slow
def test_sparse_unit_level_target_encoding_time_scales_and_peak_stays_flat() -> None:
    def job_at(levels: int) -> Callable[[], object]:
        return _target_encoding_job(scaling.ROWS[0], levels)

    scaling.check_time_scales(job_at, (2_048, 4_096))
    scaling.check_peak_flat(job_at, (2_048, 4_096))


@pytest.mark.scaling
@pytest.mark.slow
def test_target_encoding_time_scales_up_to_one_unit_per_row() -> None:
    rows = scaling.ROWS[1]
    positions = np.arange(rows)
    category = pd.Series(pd.Categorical(positions % 2_048))
    training = positions < (3 * rows // 4)
    target = (positions % 17).astype(float)

    def job_at(unit_count: int) -> Callable[[], object]:
        units = positions // (rows // unit_count)

        def job() -> object:
            return encodings.target_encoding_of(category, target, training, units=units)

        return job

    scaling.check_time_scales(job_at, scaling.ROWS)
