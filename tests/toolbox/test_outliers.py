"""Finding and describing unusual Training rows through the outliers module."""

import tracemalloc
from collections.abc import Callable

import numpy as np
import pandas as pd
import pytest
from sklearn.covariance import MinCovDet
from sklearn.ensemble import IsolationForest

from eda_helper import outliers

import scaling

SEED = 19
PLANTED = np.array([22, 98, 302, 418])


@pytest.fixture
def orders() -> tuple[pd.DataFrame, np.ndarray]:
    """Four unusual orders among 400 Training rows interleaved with 100 held-out rows."""
    random = np.random.default_rng(SEED)
    positions = np.arange(500)
    price = random.normal(100, 4, len(positions))
    price[PLANTED] = [900, 901, 902, 903]
    channel = pd.Categorical.from_codes(random.choice([0, 1], len(positions)), ["web", "store"])
    table = pd.DataFrame({"price": price, "channel": channel}, index=2 * positions + 800)
    return table, positions % 5 != 0


def test_the_top_one_percent_keeps_original_row_positions_and_describes_the_price(
        orders: tuple[pd.DataFrame, np.ndarray]) -> None:
    table, training = orders
    before = table.copy(deep=True)
    result = outliers.unusual_rows_of(table, ["price", "channel"], training, SEED)

    np.testing.assert_array_equal(np.sort(result.rows), PLANTED)
    pd.testing.assert_frame_equal(table, before)
    first = result.description.iloc[0]
    assert first["column"] == "price"
    assert first["group median"] == 901.5
    assert 95 < first["rest median"] < 105
    assert "price" in first["description"]
    assert first["description"].count("%") == 2
    assert "against" in first["description"]


def test_the_default_forest_fits_only_training_and_scores_every_training_row_in_chunks(
        orders: tuple[pd.DataFrame, np.ndarray], monkeypatch: pytest.MonkeyPatch) -> None:
    table, training = orders
    table.loc[~training, "price"] = -90_000
    fitted = []
    scored = []
    fit = IsolationForest.fit
    score_samples = IsolationForest.score_samples

    def fit_training(model: IsolationForest, values: np.ndarray) -> IsolationForest:
        result = fit(model, values)
        fitted.append((np.asarray(values), model.max_samples_, len(model.estimators_)))
        return result

    def score_training(model: IsolationForest, values: np.ndarray) -> np.ndarray:
        scored.append(np.asarray(values).copy())
        return score_samples(model, values)

    def fail_if_fitted(model: MinCovDet, values: np.ndarray) -> MinCovDet:
        pytest.fail("The robust covariance is fitted only when mahalanobis is named.")

    monkeypatch.setattr(IsolationForest, "fit", fit_training)
    monkeypatch.setattr(IsolationForest, "score_samples", score_training)
    monkeypatch.setattr(MinCovDet, "fit", fail_if_fitted)
    predictors = ["price", "channel"]
    result = outliers.unusual_rows_of(table, predictors, training, SEED, chunk_rows=37)

    assert sum(trees for _, _, trees in fitted) == 100
    prices = table.loc[training, "price"].to_numpy(dtype=np.float32)
    for fit_values, per_tree, _ in fitted:
        assert per_tree == 256
        assert fit_values.shape[1] == 2
        assert np.issubdtype(fit_values.dtype, np.number)
        assert np.unique(fit_values[:, 1]).size == 2
        assert np.isin(fit_values[:, 0].astype(np.float32), prices).all()
    assert all(0 < len(chunk) <= 37 for chunk in scored)
    scored_values = np.concatenate(scored)
    scored_prices, repeats = np.unique(scored_values[:, 0].astype(np.float32),
                                       return_counts=True)
    np.testing.assert_array_equal(scored_prices, np.sort(prices))
    assert np.unique(repeats).size == 1
    assert np.unique(scored_values[:, 1]).size == 2
    np.testing.assert_array_equal(np.sort(result.rows), PLANTED)


def test_changing_held_out_values_and_scoring_chunk_size_keeps_rows_and_evidence(
        orders: tuple[pd.DataFrame, np.ndarray]) -> None:
    table, training = orders
    predictors = ["price", "channel"]
    baseline = outliers.unusual_rows_of(table, predictors, training, SEED, chunk_rows=500)
    table.loc[~training, "price"] = 100_000
    table["channel"] = table["channel"].cat.add_categories(["phone"])
    table.loc[~training, "channel"] = "phone"
    result = outliers.unusual_rows_of(table, predictors, training, SEED, chunk_rows=29)

    np.testing.assert_array_equal(result.rows, baseline.rows)
    pd.testing.assert_frame_equal(result.description, baseline.description)


def test_named_mahalanobis_finds_the_planted_rows_using_a_robust_numeric_fit(
        orders: tuple[pd.DataFrame, np.ndarray]) -> None:
    table, training = orders
    table["shipping_days"] = np.random.default_rng(SEED + 1).normal(4, 0.5, len(table))
    predictors = ["price", "channel", "shipping_days"]
    result = outliers.unusual_rows_of(table, predictors, training, SEED, method="mahalanobis")

    np.testing.assert_array_equal(np.sort(result.rows), PLANTED)
    assert result.description.iloc[0]["column"] == "price"


@pytest.mark.slow
def test_named_mahalanobis_draws_200_000_training_rows_and_fits_only_numeric_predictors(
        monkeypatch: pytest.MonkeyPatch) -> None:
    positions = np.arange(220_000)
    training = positions % 20 != 0
    random = np.random.default_rng(SEED)
    table = pd.DataFrame({
        "order value": positions, "delivery days": random.normal(size=len(positions)),
        "channel": pd.Categorical.from_codes(positions % 2, ["web", "store"]),
    })
    fit_sizes = []
    fit = MinCovDet.fit

    def fit_a_small_covariance(model: MinCovDet, values: np.ndarray) -> MinCovDet:
        values = np.asarray(values)
        fit_sizes.append(values.shape)
        assert (values[:, 0] % 20 != 0).all()
        assert np.unique(values[:, 0]).size == len(values)
        # Check the fit's input at the sklearn boundary without adding a second large fit.
        return fit(model, values[::2000])

    monkeypatch.setattr(MinCovDet, "fit", fit_a_small_covariance)
    result = outliers.unusual_rows_of(table, list(table), training, SEED, method="mahalanobis")

    assert fit_sizes == [(200_000, 2)]
    assert len(np.unique(result.rows)) == 2090
    assert training[result.rows].all()


def wide_orders(rows: int, columns: int) -> pd.DataFrame:
    """Numeric Predictors prepared before the time or memory measurement."""
    values = np.random.default_rng(SEED).normal(size=(rows, columns))
    return pd.DataFrame(values, columns=[f"measure {number}" for number in range(columns)])


def test_later_marks_use_the_same_training_ranking() -> None:
    table = wide_orders(600, 4)
    training = np.arange(len(table)) < 300
    table.loc[~training, "measure 0"] += 10
    baseline = outliers.unusual_rows_of(table, list(table), training, SEED)
    applied = outliers.unusual_rows_of(table, list(table), training, SEED, compare=~training)

    np.testing.assert_array_equal(applied.rows, baseline.rows)
    np.testing.assert_array_equal(applied.fit_samples[0].rows, baseline.fit_samples[0].rows)
    assert applied.fit_samples[0].population == 300
    assert applied.compared_rows == 300
    assert applied.later_rows is not None
    assert (~training[applied.later_rows]).all()


@pytest.mark.scaling
@pytest.mark.slow
def test_isolation_forest_runtime_scales_as_numeric_training_orders_double() -> None:
    def job_at(rows: int) -> Callable[[], object]:
        table = wide_orders(rows, 12)
        predictors = list(table)
        training = np.ones(rows, dtype=bool)
        return lambda: outliers.unusual_rows_of(table, predictors, training, SEED)

    scaling.check_time_scales(job_at, scaling.ROWS)


@pytest.mark.scaling
@pytest.mark.slow
def test_training_scorer_scales_when_explore_applies_it_to_later_rows() -> None:
    def job_at(rows: int, width: int = 12) -> Callable[[], object]:
        table = wide_orders(rows, width)
        predictors = list(table)
        training = np.arange(rows) < rows // 2
        compare = ~training

        def score():
            result = outliers.unusual_rows_of(table, predictors, training, SEED,
                                             compare=compare)
            assert result.scored_rows == rows // 2
            assert result.compared_rows == rows // 2
            assert result.later_rows is not None and len(result.later_rows)
            assert compare[result.later_rows].all()
            return result

        return score

    scaling.check_time_scales(job_at, scaling.ROWS)
    scaling.check_time_scales(lambda width: job_at(scaling.ROWS[0], width), (12, 24))
    scaling.check_peak_flat(lambda width: job_at(scaling.ROWS[0], width), (12, 24))


@pytest.mark.scaling
@pytest.mark.slow
def test_isolation_forest_uses_bounded_scoring_memory_as_wide_training_orders_double() -> None:
    smaller, larger = scaling.ROWS
    small_peak = outlier_working_peak(smaller)
    large_peak = outlier_working_peak(larger)
    # Allow row-sized vectors for membership and per-column evidence. A single eager
    # float32 scoring matrix would require another 160 bytes per added row at this width.
    allowance = 48 * (larger - smaller)
    print(f"Working peak on 40 Predictors: {small_peak / 2**20:.1f} MiB to "
          f"{large_peak / 2**20:.1f} MiB (allowed growth {allowance / 2**20:.1f} MiB)")
    assert large_peak <= small_peak + allowance


def outlier_working_peak(rows: int) -> int:
    table = wide_orders(rows, 40)
    predictors = list(table)
    training = np.ones(rows, dtype=bool)
    tracemalloc.start()
    try:
        result = outliers.unusual_rows_of(table, predictors, training, SEED, chunk_rows=4096)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert result.rows.shape == (rows // 100,)
    assert len(np.unique(result.rows)) == rows // 100
    # Returning the selected row numbers requires space proportional to their count.
    return peak - result.rows.nbytes


def test_categoricals_use_saved_codes_and_ignore_held_out_values(
        monkeypatch: pytest.MonkeyPatch) -> None:
    positions = np.arange(80)
    training = positions % 3 != 1
    codes = np.array([2, 0, 1])[positions % 3]
    table = pd.DataFrame({"channel": pd.Categorical.from_codes(codes, ["a", "b", "c"])})
    seen = []
    score = IsolationForest.score_samples

    def check_codes(model: IsolationForest, values: np.ndarray) -> np.ndarray:
        seen.append(values[:, 0].copy())
        return score(model, values)

    monkeypatch.setattr(IsolationForest, "score_samples", check_codes)
    baseline = outliers.unusual_rows_of(table, ["channel"], training, SEED, chunk_rows=9)
    np.testing.assert_array_equal(np.concatenate(seen), codes[training])
    seen.clear()
    table.loc[~training, "channel"] = "b"
    repeat = outliers.unusual_rows_of(table, ["channel"], training, SEED, chunk_rows=13)
    np.testing.assert_array_equal(np.concatenate(seen), codes[training])
    np.testing.assert_array_equal(repeat.rows, baseline.rows)
    pd.testing.assert_frame_equal(repeat.description, baseline.description)


def test_the_scoring_batch_cap_uses_the_matrix_width(
        monkeypatch: pytest.MonkeyPatch) -> None:
    table = wide_orders(100, 32)
    predictors = list(table)
    training = np.ones(len(table), dtype=bool)
    batch_rows = []
    score = IsolationForest.score_samples

    def record_batch(model: IsolationForest, values: np.ndarray) -> np.ndarray:
        batch_rows.append(len(values))
        return score(model, values)

    monkeypatch.setattr(outliers, "SCORE_CHUNK_BYTES", 32 * 4 * 13)
    monkeypatch.setattr(IsolationForest, "score_samples", record_batch)
    baseline = outliers.unusual_rows_of(table, predictors, training, SEED)
    assert max(batch_rows) == 13
    assert sum(batch_rows) == len(table)
    batch_rows.clear()
    repeat = outliers.unusual_rows_of(table, predictors, training, SEED, chunk_rows=7)
    assert max(batch_rows) == 7
    assert sum(batch_rows) == len(table)
    np.testing.assert_array_equal(repeat.rows, baseline.rows)


@pytest.mark.scaling
@pytest.mark.slow
def test_high_cardinality_categories_keep_working_allocations_bounded_across_width() -> None:
    smaller = category_working_peak(4)
    larger = category_working_peak(32)
    # Per-column contrast counts and the saved codebooks do not grow with scoring width.
    # Fit samples, tree state and scoring batches can use more space on wider inputs.
    allowance = 3 * 2**20
    print(f"18,000 levels per Predictor: peak {smaller / 2**20:.1f} MiB at 4 Predictors to "
          f"{larger / 2**20:.1f} MiB at 32 (allowed growth {allowance / 2**20:.1f} MiB)")
    assert larger <= smaller + allowance


def category_working_peak(width: int) -> int:
    rows = 18_000
    random = np.random.default_rng(SEED)
    table = pd.DataFrame({
        f"category {number}": pd.Categorical.from_codes(random.permutation(rows), range(rows))
        for number in range(width)
    })
    predictors = list(table)
    training = np.ones(rows, dtype=bool)
    tracemalloc.start()
    try:
        result = outliers.unusual_rows_of(table, predictors, training, SEED)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert len(result.rows) == rows // 100
    assert len(result.description) == width
    return peak - result.rows.nbytes


@pytest.mark.parametrize("scales", [(1.0, 1e8), (1e-120, 1e120)])
def test_robust_covariance_keeps_its_ranking_when_predictor_units_change(
        scales: tuple[float, float]) -> None:
    random = np.random.default_rng(SEED)
    values = random.normal(size=(400, 2))
    values[0] = [9.0, 9.0]
    predictors = ["price", "weight"]
    training = np.ones(len(values), dtype=bool)
    baseline = outliers.unusual_rows_of(pd.DataFrame(values, columns=predictors), predictors,
                                       training, SEED, method="mahalanobis")
    converted = pd.DataFrame(values * scales, columns=predictors)
    result = outliers.unusual_rows_of(converted, predictors, training, SEED,
                                      method="mahalanobis", chunk_rows=23)
    assert 0 in baseline.rows
    assert result.scored_rows == len(values)
    np.testing.assert_array_equal(result.rows, baseline.rows)


def test_robust_covariance_explains_a_singular_fit_at_very_different_scales() -> None:
    values = np.linspace(-1.0, 1.0, 80)
    table = pd.DataFrame({"price": values * 1e-120, "weight": values * 1e120})
    result = outliers.unusual_rows_of(table, list(table), np.ones(len(table), dtype=bool),
                                      SEED, method="mahalanobis")
    assert result.scored_rows == len(result.rows) == 0
    assert "could not separate" in result.note


@pytest.mark.parametrize("settings", [
    {"method": "wrong"}, {"chunk_rows": 0}, {"chunk_rows": 3.5}, {"chunk_rows": True},
])
def test_recoverable_option_errors_refuse(settings: dict[str, object]) -> None:
    from eda_helper.refusals import Refused

    table = wide_orders(20, 1)
    with pytest.raises(Refused):
        outliers.unusual_rows_of(table, list(table), np.ones(len(table), dtype=bool),
                                SEED, **settings)
