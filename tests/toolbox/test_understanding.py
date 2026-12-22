"""What a fitted model uses, how it responds, and what it gains from more rows."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest
import scaling
from sklearn.base import BaseEstimator
from sklearn.pipeline import make_pipeline

from eda_helper import intervals, segments, suite_models, understanding
from eda_helper.clean_dataset import PARTS
from eda_helper.records import LearningCurve, ModelCurve
from eda_helper.split import CONFIRMATION, TRAINING, VALIDATION


def rows_of(predictors: dict[str, np.ndarray | pd.Categorical],
            target: np.ndarray | pd.Categorical, *, training: int, validation: int,
            units: np.ndarray | None = None, target_type: str = "numeric"
            ) -> suite_models.ModelRows:
    """Make the model's rows with known Training, Validation and Confirmation parts."""
    part = np.full(len(target), CONFIRMATION)
    part[:training] = TRAINING
    part[training:training + validation] = VALIDATION
    columns = {name: pd.Series(values, name=name) for name, values in predictors.items()}
    columns["target"] = pd.Series(target)
    columns["part"] = pd.Series(pd.Categorical.from_codes(part, categories=PARTS))
    unit_key = None
    if units is not None:
        unit_key = "unit"
        columns[unit_key] = pd.Series(units)
    return suite_models.model_rows_of(columns, "target", target_type,
                                     {"full": list(predictors)}, unit_key=unit_key,
                                     seed=7, level=0.95)


def importance_for(table: pd.DataFrame, *predictors: str) -> pd.Series:
    matches = table["predictors"].map(tuple) == predictors
    return table.loc[matches].iloc[0]


@pytest.mark.parametrize(("level", "usual"), [(0.95, 2000), (0.99, 5000), (0.999, 25_000)])
def test_only_importance_uses_500_unit_resamples(
        level: float, usual: int, monkeypatch: pytest.MonkeyPatch) -> None:
    x = np.tile(np.arange(8.0), 10)
    y = np.repeat(np.arange(10.0), 8)
    rows = rows_of({"x": x, "y": y}, x + 3 * y, training=48, validation=32,
                   units=np.arange(80) // 2)
    fit = suite_models.model_row("ols").fit(rows, "full")
    batches = intervals.unit_count_batches
    measured = []

    def counted(unit_count: int, row_count: int, draws: int, seed: int) -> Iterator[np.ndarray]:
        total = 0
        for batch in batches(unit_count, row_count, draws, seed):
            total += len(batch)
            yield batch
        measured.append((seed, total))

    monkeypatch.setattr(intervals, "unit_count_batches", counted)
    with monkeypatch.context() as short_walk:
        short_walk.setattr(intervals, "RESAMPLES", 20)
        understanding.permutation_importances_of(fit, rows)
    assert [count for _, count in measured] == [20, 20]

    # Both learning points and their gain still use the level's count. A caller that asks
    # for a count of its own, as an interaction does, gets exactly that many.
    measured.clear()
    rows = replace(rows, level=level)
    monkeypatch.setattr(understanding, "LEARNING_CURVE_ROWS", (24, 48))
    understanding.learning_curve_of(fit, rows)
    assert [count for _, count in measured] == [usual] * 3
    measured.clear()
    for requested in (500, usual + 1):
        intervals.unit_resampled_intervals_of(
            lambda counts: {"first": counts[:, 0]}, np.arange(4), 7, level,
            resamples=requested)
    assert [count for _, count in measured] == [500, usual + 1]

    measured.clear()
    found = understanding.permutation_importances_of(fit, rows, clusters=[["x", "y"]])
    # Seed 7, five shuffles apiece. Keep the same median misses and interval seeds.
    assert found.table["importance"].tolist() == pytest.approx([2.3, 3.6, 4.7])
    assert [seed for seed, _ in measured] == [
        8920367989857522168, 1531182626821720442, 5944662714942972658]
    assert [count for _, count in measured] == [500, 500, 500]


def test_closed_form_importance_reads_median_miss_and_ignores_noise() -> None:
    rng = np.random.default_rng(4)
    signal, noise = rng.normal(size=(2, 1200))
    rare = (np.arange(1200) % 10 == 0).astype(float)
    rows = rows_of({"signal": signal, "noise": noise, "rare": rare}, 4 * signal + 100 * rare,
                   training=600, validation=450)
    fit = suite_models.model_row("ols").fit(rows, "full")
    found = understanding.permutation_importances_of(fit, rows)

    assert found.sample.population == found.sample.size == 450
    assert importance_for(found.table, "signal")["interval_low"] > 2
    assert importance_for(found.table, "noise")["importance"] == pytest.approx(0, abs=1e-9)
    # Shuffling the large, rare shift increases mean miss while leaving median miss near zero.
    assert importance_for(found.table, "rare")["importance"] == pytest.approx(0, abs=1e-9)
    assert "the model leans on signal" in " ".join(found.sentences).lower()


class SitePredictions(BaseEstimator):
    """A model that observes the two binary terms passed to its scikit-learn estimator."""

    def __init__(self) -> None:
        self.designs: list[np.ndarray] = []

    def predict(self, design: np.ndarray) -> np.ndarray:
        self.designs.append(design.copy())
        return 3 * design[:, 0] + 7 * design[:, 1]


def test_category_importance_shuffles_the_two_terms_together_five_times() -> None:
    site = np.tile([0, 1, 2], 300)
    levels = pd.Categorical.from_codes(site, categories=["north", "south", "west"])
    rows = rows_of({"site": levels}, np.array([0, 3, 7])[site],
                   training=300, validation=600)
    estimator = SitePredictions()
    fit = suite_models.FittedModel(name="elastic_net (full)", row="elastic_net",
                                  predictor_set="full", predictors=["site"], sample=None,
                                  rows_used=300, estimator=estimator)
    found = understanding.permutation_importances_of(fit, rows)

    original, *shuffled = estimator.designs
    assert len(shuffled) == 5
    for design in shuffled:
        assert np.count_nonzero(np.any(design != original, axis=0)) == 2
        assert np.max(design.sum(axis=1)) == 1
        np.testing.assert_array_equal(design.sum(axis=0), original.sum(axis=0))
    assert importance_for(found.table, "site")["interval_low"] > 0


class RedundantPredictions(BaseEstimator):
    """A model that keeps its prediction if any one of three readouts changes."""

    def predict(self, design: np.ndarray) -> np.ndarray:
        return np.median(design, axis=1)


def test_collinear_predictors_can_matter_together_when_each_alone_is_small() -> None:
    readout = 6 * np.random.default_rng(6).normal(size=1200)
    predictors = {"first": readout, "second": readout.copy(), "check": readout.copy()}
    rows = rows_of(predictors, readout, training=600, validation=600)
    fit = suite_models.FittedModel(name="elastic_net (full)", row="elastic_net",
                                  predictor_set="full", predictors=list(predictors),
                                  sample=None, rows_used=600, estimator=RedundantPredictions())
    found = understanding.permutation_importances_of(fit, rows,
                                                     clusters=[["first", "second"]])

    assert importance_for(found.table, "first")["importance"] == 0
    assert importance_for(found.table, "second")["importance"] == 0
    assert importance_for(found.table, "first", "second")["interval_low"] > 3
    assert "together they matter; alone each looks small" in " ".join(found.sentences).lower()


def test_model_curve_varies_one_predictor_and_keeps_individual_offsets() -> None:
    x = np.tile(np.arange(2500, dtype=float), 3)
    offset = np.tile([0.0, 10.0, 20.0, 30.0, 40.0], 1500)
    rows = rows_of({"x": x, "offset": offset}, 2 * x + offset,
                   training=2500, validation=2500)
    fit = suite_models.model_row("ols").fit(rows, "full")
    curve = understanding.model_curve_of(fit, rows, "x")

    assert isinstance(curve, ModelCurve)
    assert (curve.model, curve.predictor) == (fit.name, "x")
    np.testing.assert_allclose(curve.values, np.linspace(124.95, 2374.05, 20))
    grid = np.asarray(curve.values)
    average_offset = np.asarray(curve.average_predictions) - 2 * grid
    assert average_offset == pytest.approx(np.full(20, 20.0), abs=1.5)
    individual_offsets = np.asarray(curve.individual_predictions) - 2 * grid
    assert individual_offsets.shape == (50, 20)
    assert np.ptp(individual_offsets[:, 0]) == pytest.approx(40.0)
    np.testing.assert_allclose(individual_offsets, np.repeat(individual_offsets[:, :1], 20,
                                                            axis=1), atol=1e-8)


def model_with_adapter(monkeypatch: pytest.MonkeyPatch,
                       fit: Callable[[suite_models.ModelRows, str], suite_models.FittedModel],
                       predict: Callable[[suite_models.FittedModel, suite_models.ModelRows,
                                          np.ndarray], np.ndarray]) -> None:
    """Install a deterministic model at the Model library's fit and prediction boundary."""
    row = replace(suite_models.model_row("ols"), fit=fit, predict=predict)
    models = tuple(row if model.name == row.name else model for model in suite_models.MODELS)
    monkeypatch.setattr(suite_models, "MODELS", models)


def fixture_fit(rows: suite_models.ModelRows, name: str) -> suite_models.FittedModel:
    used = np.count_nonzero(rows.part == TRAINING)
    return suite_models.FittedModel(name="ols (full)", row="ols", predictor_set=name,
                                  predictors=rows.predictor_sets[name], sample=None,
                                  rows_used=used, estimator=np.empty(0))


@pytest.fixture(scope="module", params=["gradient_boosting", "random_forest", "shallow_tree",
                                        "knn", "naive_bayes"])
def independent_fit(request: pytest.FixtureRequest
                    ) -> tuple[suite_models.FittedModel, suite_models.ModelRows]:
    """Distinct Units, repeated donor values and one Predictor constant on Validation."""
    unit = np.arange(480)
    x = np.random.default_rng(17).normal(size=len(unit))
    site = pd.Categorical.from_codes(unit % 3, categories=["north", "south", "west"])
    flag = (unit % 2).astype(float)
    fixed = np.where(unit < 320, x, 0.0)
    predictors = {"site": site, "flag": flag, "fixed": fixed, "x": x}
    target = x + site.codes + flag
    target_type = "numeric"
    if request.param == "naive_bayes":
        target = pd.Categorical.from_codes(np.digitize(target, [1, 2]), ["low", "mid", "high"])
        target_type = "categorical"
    rows = rows_of(predictors, target, training=320, validation=129, units=unit,
                   target_type=target_type)
    return suite_models.model_row(request.param).fit(rows, "full"), rows


def assert_independent_predictions(fit: suite_models.FittedModel, rows: suite_models.ModelRows,
                                   *, stride: int = 1) -> None:
    positions = np.flatnonzero(rows.part == VALIDATION)
    predict = suite_models.predictions_of
    whole = predict(fit, rows, positions)
    assert predict(fit, rows, positions[::-1])[::-1].tobytes() == whole.tobytes()
    parts = [predict(fit, rows, positions[start:start + 37])
             for start in range(0, len(positions), 37)]
    assert np.concatenate(parts).tobytes() == whole.tobytes()
    alone = [predict(fit, rows, np.array([row])) for row in positions[::stride]]
    assert np.concatenate(alone).tobytes() == whole[::stride].tobytes()


def test_prediction_bytes_are_independent_of_batch(
        independent_fit: tuple[suite_models.FittedModel, suite_models.ModelRows]) -> None:
    assert_independent_predictions(*independent_fit, stride=11)


def multiclass_rows(classes: int) -> suite_models.ModelRows:
    rng = np.random.default_rng(1)
    columns = rng.normal(size=(5, 595))
    columns[0] = np.arange(595) % 5
    predictors = {f"x{i}": x for i, x in enumerate(columns)}
    target = pd.Categorical.from_codes(rng.integers(0, classes, size=595),
                                       categories=[f"c{i}" for i in range(classes)])
    return rows_of(predictors, target, training=512, validation=83, target_type="categorical")


@pytest.mark.parametrize("model", ["gradient_boosting", "naive_bayes"])
def test_seven_class_prediction_bytes_are_independent_of_batch(model: str) -> None:
    rows = multiclass_rows(7)
    fit = suite_models.model_row(model).fit(rows, "full")
    assert_independent_predictions(fit, rows)


def assert_same_importance(found: understanding.Importances,
                           expected: understanding.Importances) -> None:
    pd.testing.assert_frame_equal(found.table, expected.table, check_exact=True)
    for name in ("importance", "interval_low", "interval_high"):
        previous = expected.table[name].to_numpy().tobytes()
        assert found.table[name].to_numpy().tobytes() == previous
    assert found.sentences == expected.sentences
    np.testing.assert_array_equal(found.sample.rows, expected.sample.rows)


def full_shuffle_reference(fit: suite_models.FittedModel,
                           monkeypatch: pytest.MonkeyPatch) -> suite_models.FittedModel:
    """Give the same estimator the OLS row's batch-sensitive treatment."""
    model_with_adapter(monkeypatch, fixture_fit, suite_models.model_row(fit.row).predict)
    return replace(fit, row="ols", name="ols (full)")


def assert_original_importance_batches(fit: suite_models.FittedModel,
                                       rows: suite_models.ModelRows,
                                       monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(intervals, "RESAMPLES", 40)
    predict = suite_models.predictions_of
    batches = []

    def observe(model: suite_models.FittedModel, batch: suite_models.ModelRows,
                positions: np.ndarray) -> np.ndarray:
        values = predict(model, batch, positions)
        batches.append((values.shape, values.tobytes()))
        return values

    monkeypatch.setattr(suite_models, "predictions_of", observe)
    reference = full_shuffle_reference(fit, monkeypatch)
    expected = understanding.permutation_importances_of(reference, rows)
    original = batches.copy()
    batches.clear()
    found = understanding.permutation_importances_of(fit, rows)
    assert_same_importance(found, expected)
    assert batches == original


def test_importance_preserves_batches_for_brute_force_knn(
        monkeypatch: pytest.MonkeyPatch) -> None:
    # The wide design selects brute force. Repeated bits give many tied neighbours.
    rng = np.random.default_rng(7)
    bits = [rng.integers(0, 2, size=449).astype(float) for _ in range(2)]
    predictors = {f"x{i}": bits[i % 2] for i in range(16)}
    predictors["x0"] = rng.integers(0, 23, size=449).astype(float)
    rows = rows_of(predictors, rng.normal(size=449), training=320, validation=129)
    fit = suite_models.model_row("knn").fit(rows, "full")
    assert_original_importance_batches(fit, rows, monkeypatch)


def test_importance_preserves_batches_for_unknown_knn_search(
        monkeypatch: pytest.MonkeyPatch) -> None:
    x = np.arange(449, dtype=float) % 11
    rows = rows_of({"x": x}, x, training=320, validation=129)
    fit = suite_models.model_row("knn").fit(rows, "full")
    # A wrapper still predicts with the fitted estimator but hides its choice of search.
    wrapped = replace(fit, estimator=make_pipeline(fit.estimator))
    assert_original_importance_batches(wrapped, rows, monkeypatch)


@pytest.mark.parametrize("model", ["gradient_boosting", "naive_bayes"])
def test_importance_preserves_batches_for_eight_classes(model: str,
                                                       monkeypatch: pytest.MonkeyPatch) -> None:
    rows = multiclass_rows(8)
    fit = suite_models.model_row(model).fit(rows, "full")
    # Each original shuffle ends with one row alone after the first 82.
    monkeypatch.setattr(understanding, "CHUNK_VALUES", 82 * (6 + len(rows.classes)))
    assert_original_importance_batches(fit, rows, monkeypatch)


def test_importance_predicts_each_distinct_change_once(
        independent_fit: tuple[suite_models.FittedModel, suite_models.ModelRows],
        monkeypatch: pytest.MonkeyPatch) -> None:
    fit, rows = independent_fit
    clusters = [["site", "flag"]]
    monkeypatch.setattr(intervals, "RESAMPLES", 40)
    monkeypatch.setattr(understanding, "IMPORTANCE_ROWS", 83)
    # Six design terms including the constant. A full shuffle fits in one batch.
    monkeypatch.setattr(understanding, "CHUNK_VALUES", 83 * (6 + len(rows.classes)))
    predict = suite_models.predictions_of
    batches = []

    def observe(model: suite_models.FittedModel, batch: suite_models.ModelRows,
                positions: np.ndarray) -> np.ndarray:
        columns = [batch.predictors[name][positions] for name in model.predictors]
        batches.append(np.column_stack([batch.units[positions], *columns]))
        return predict(model, batch, positions)

    monkeypatch.setattr(suite_models, "predictions_of", observe)
    reference = full_shuffle_reference(fit, monkeypatch)
    expected = understanding.permutation_importances_of(reference, rows, clusters=clusters)
    assert [len(batch) for batch in batches] == [83] * (1 + 5 * 5)
    baseline, *shuffles = batches
    required = [baseline]
    for first in range(0, len(shuffles), 5):
        group = shuffles[first:first + 5]
        changes = [batch[(batch != baseline).any(axis=1)] for batch in group]
        required.append(np.unique(np.concatenate(changes), axis=0))

    batches.clear()
    found = understanding.permutation_importances_of(fit, rows, clusters=clusters)
    assert_same_importance(found, expected)
    assert max(map(len, batches)) <= 83
    assert sum(map(len, batches)) == sum(map(len, required))
    for group in required:
        if len(group):
            count = (len(group) + 82) // 83
            actual = np.concatenate(batches[:count])
            del batches[:count]
            assert len(actual) == len(group)
            np.testing.assert_array_equal(np.unique(actual, axis=0), group)


def learning_rows(training: int, mixed: bool) -> suite_models.ModelRows:
    """Nine Validation Units with different misses, repeated equally within each Unit."""
    # The confirmation targets would give a quite different curve if read.
    outcome = np.arange(1.0, 10.0)
    if mixed:
        outcome[::2] *= -1
    y = np.concatenate((np.zeros(training), np.repeat(outcome, 10), np.full(10, 50)))
    keys = np.concatenate((np.arange(training), np.repeat(np.arange(9) + training, 10),
                           np.repeat(training + 9, 10)))
    return rows_of({"order": np.arange(len(y), dtype=float)}, y, training=training,
                   validation=90, units=keys)


def predict_after_more_rows(fit: suite_models.FittedModel, rows: suite_models.ModelRows,
                            positions: np.ndarray) -> np.ndarray:
    """The planted model learns a shift of 0.3 only after the final rung."""
    return np.full(len(positions), 0.3 * (fit.rows_used >= 200_000))


@pytest.mark.parametrize("mixed", [False, True], ids=["gain", "no-measurable-gain"])
def test_learning_curve_reads_last_gain_on_matched_validation_units(
        monkeypatch: pytest.MonkeyPatch, mixed: bool) -> None:
    rows = learning_rows(205_000, mixed)
    model_with_adapter(monkeypatch, fixture_fit, predict_after_more_rows)
    found = understanding.learning_curve_of(fixture_fit(rows, "full"), rows, unit="days")

    assert isinstance(found.curve, LearningCurve)
    assert found.curve.training_rows == [12_500, 25_000, 50_000, 100_000, 200_000]
    assert found.curve.validation_scores[:4] == pytest.approx([5.0] * 4)
    low, high = found.curve.validation_intervals[-2]
    assert low < 5 < high
    if mixed:
        low, high = found.last_step_interval
        assert low < 0 < high
        assert "no measurable gain from more rows" in found.sentence.lower()
    else:
        assert found.curve.validation_scores[-1] == pytest.approx(4.7)
        assert found.last_step_interval == pytest.approx((0.3, 0.3))
        assert "100,000 to 200,000 rows" in found.sentence
        assert "0.3 days" in found.sentence
        assert "more data may still help" in found.sentence.lower()


def test_learning_curve_without_two_rungs_cannot_report_a_last_gain(
        monkeypatch: pytest.MonkeyPatch) -> None:
    rows = learning_rows(13_000, mixed=False)
    model_with_adapter(monkeypatch, fixture_fit, predict_after_more_rows)
    found = understanding.learning_curve_of(fixture_fit(rows, "full"), rows)

    assert found.curve.training_rows == [12_500]
    assert found.curve.validation_scores == pytest.approx([5.0])
    assert found.last_step_interval is None


def predict_first(fit: suite_models.FittedModel, rows: suite_models.ModelRows,
                  positions: np.ndarray) -> np.ndarray:
    """A constant-width prediction workload, even if the importance sees more Predictors."""
    return rows.predictors[fit.predictors[0]][positions]


def importance_job(validation: int, width: int, model: str = "ols", *,
                   cluster_width: int = 0) -> Callable[[], object]:
    """Make the synthetic input first so the baseline and doubled jobs time only importance."""
    rng = np.random.default_rng(9)
    predictors = {f"x{i}": rng.normal(size=240 + validation) for i in range(width)}
    units = np.arange(240 + validation) % 40
    rows = rows_of(predictors, predictors["x0"], training=240, validation=validation,
                   units=units)
    fit = suite_models.model_row(model).fit(rows, "full")
    clusters = [list(predictors)[:cluster_width]] if cluster_width else []
    return lambda: understanding.permutation_importances_of(fit, rows, clusters=clusters)


@pytest.mark.scaling
def test_importance_reuse_scales_with_rows_and_width(monkeypatch: pytest.MonkeyPatch) -> None:
    # Isolate the work of finding distinct changes from the model's own cost per Predictor.
    monkeypatch.setattr(suite_models, "predictions_of", predict_first)
    monkeypatch.setattr(intervals, "RESAMPLES", 40)
    scaling.check_time_scales(lambda n: importance_job(n, 4, "shallow_tree"), (2000, 4000))
    scaling.check_time_scales(lambda width: importance_job(2000, width, "shallow_tree"), (4, 8))
    scaling.check_peak_flat(lambda width: importance_job(4000, width, "shallow_tree"), (8, 16))

    # Hold the 16 individual Predictors fixed while one cluster doubles in width.
    def cluster_job(width: int) -> Callable[[], object]:
        return importance_job(4000, 16, "shallow_tree", cluster_width=width)

    scaling.check_time_scales(cluster_job, (8, 16))
    scaling.check_peak_flat(cluster_job, (8, 16))


@pytest.mark.scaling
@pytest.mark.slow
def test_importance_runtime_grows_with_width_and_rows_separately(
        monkeypatch: pytest.MonkeyPatch) -> None:
    model_with_adapter(monkeypatch, fixture_fit, predict_first)
    monkeypatch.setattr(intervals, "RESAMPLES", 40)
    # Compare to the same baseline: 2,000 Validation rows and four Predictors.
    # Both row counts are below the 20,000-row cap, so doubling grows scoring work.
    scaling.check_time_scales(lambda width: importance_job(2000, width), (4, 8))
    scaling.check_time_scales(lambda rows: importance_job(rows, 4), (2000, 4000))


@pytest.mark.scaling
def test_importance_peak_memory_stays_flat_as_width_doubles(
        monkeypatch: pytest.MonkeyPatch) -> None:
    model_with_adapter(monkeypatch, fixture_fit, predict_first)
    monkeypatch.setattr(intervals, "RESAMPLES", 40)
    scaling.check_peak_flat(lambda width: importance_job(8000, width), (24, 48))


def test_learning_curve_skips_a_failed_real_qda_fit(monkeypatch: pytest.MonkeyPatch) -> None:
    training = 25_000
    validation = 200
    rng = np.random.default_rng(7)
    ordered = rng.permutation(training)
    codes = np.zeros(training + validation, dtype=int)
    codes[ordered[0]] = 1
    codes[ordered[12_500:12_600]] = 1
    codes[training::2] = 1
    columns = {
        "x": pd.Series(codes + rng.normal(size=len(codes))),
        "target": pd.Series(pd.Categorical.from_codes(codes, ["common", "rare"])),
        "part": pd.Series(pd.Categorical.from_codes(
            np.repeat([TRAINING, VALIDATION], [training, validation]), PARTS)),
    }
    rows = suite_models.model_rows_of(columns, "target", "categorical", {"full": ["x"]},
                                     seed=7, level=0.95)
    fit = suite_models.model_row("qda").fit(rows, "full")
    monkeypatch.setattr(intervals, "RESAMPLES", 40)

    found = understanding.learning_curve_of(fit, rows)

    assert found.curve.training_rows == [25_000]
    assert np.isfinite(found.curve.validation_scores[0])
    assert found.last_step_interval is None
    assert any("12,500 Training rows" in message and "couldn't be fitted" in message
               for message in found.warnings)


def test_learning_curve_refits_real_knn_at_nested_sizes_once(
        monkeypatch: pytest.MonkeyPatch) -> None:
    training = 51_000
    x = np.random.default_rng(8).normal(size=training + 90)
    rows = rows_of({"x": x}, x, training=training, validation=90)
    knn = suite_models.model_row("knn")
    fit = knn.fit(rows, "full")
    seen = []

    def refit(subset: suite_models.ModelRows, name: str) -> suite_models.FittedModel:
        positions = np.flatnonzero(subset.part == TRAINING)
        model = knn.fit(subset, name)
        assert model.sample is not None
        seen.append(positions[model.sample.rows])
        return model

    adapter = replace(knn, fit=refit)
    monkeypatch.setattr(suite_models, "MODELS", tuple(
        adapter if row.name == adapter.name else row for row in suite_models.MODELS))
    monkeypatch.setattr(intervals, "RESAMPLES", 40)

    found = understanding.learning_curve_of(fit, rows)

    assert found.curve.training_rows == [12_500, suite_models.KNN_ROWS]
    assert len(seen) == 2
    assert len(seen[1]) == suite_models.KNN_ROWS
    assert np.isin(seen[0], seen[1]).all()
    assert any("20,000 Training rows" in warning for warning in found.warnings)


def test_real_encoded_predictions_and_intervals_match_across_batches(
        monkeypatch: pytest.MonkeyPatch) -> None:
    rng = np.random.default_rng(4)
    codes = np.arange(2400) % 12
    site = pd.Categorical.from_codes(codes, categories=[str(code) for code in range(12)])
    x = rng.normal(size=len(codes))
    units = np.arange(len(codes)) // 3
    rows = rows_of({"x": x, "site": site}, x + codes + rng.normal(size=len(codes)),
                   training=1440, validation=450, units=units)
    assert len(rows.levels["site"]) == 12
    rows = replace(rows, weights=1 + np.arange(len(codes)) / len(codes))
    fit = suite_models.model_row("ols").fit(rows, "full")
    monkeypatch.setattr(intervals, "RESAMPLES", 40)
    expected = understanding.permutation_importances_of(fit, rows)
    validation = np.flatnonzero(rows.part == VALIDATION)
    predictions = suite_models.predictions_of(fit, rows, validation)
    original_predict = suite_models.predictions_of
    batch_lengths = []
    target_index = pd.Index(rows.values)

    def check_batch(model: suite_models.FittedModel, batch: suite_models.ModelRows,
                    positions: np.ndarray) -> np.ndarray:
        batch_lengths.append(len(positions))
        if batch is not rows:
            assert len(batch.values) == len(batch.part) == len(batch.filled) == len(positions)
            assert len(batch.units) == len(batch.weights) == len(positions)
            source = target_index.get_indexer(batch.values[positions])
            assert (source >= 0).all()
            assert (batch.part[positions] == VALIDATION).all()
            np.testing.assert_array_equal(batch.units[positions], rows.units[source])
            np.testing.assert_array_equal(batch.weights[positions], rows.weights[source])
            np.testing.assert_array_equal(batch.filled[positions], rows.filled[source])
        return original_predict(model, batch, positions)

    monkeypatch.setattr(understanding, "CHUNK_VALUES", 260)
    monkeypatch.setattr(suite_models, "predictions_of", check_batch)
    batched = understanding._predictions_with(fit, rows, validation)
    np.testing.assert_allclose(batched, predictions, atol=1e-12)
    found = understanding.permutation_importances_of(fit, rows)
    pd.testing.assert_frame_equal(expected.table, found.table, atol=1e-12)
    assert len(batch_lengths) > 20
    assert max(batch_lengths) == 20


@pytest.mark.slow
@pytest.mark.scaling
def test_importance_caps_work_as_validation_population_doubles(
        monkeypatch: pytest.MonkeyPatch) -> None:
    predicted_rows = []

    def count_predictions(fit: suite_models.FittedModel, rows: suite_models.ModelRows,
                          positions: np.ndarray) -> np.ndarray:
        predicted_rows.append(len(positions))
        return predict_first(fit, rows, positions)

    def checked_job(population: int) -> Callable[[], None]:
        job = importance_job(population, 4)

        def run() -> None:
            predicted_rows.clear()
            found = job()
            assert isinstance(found, understanding.Importances)
            assert found.sample.population == population
            assert found.sample.size == 20_000
            assert predicted_rows == [20_000] * (1 + 5 * 4)

        return run

    model_with_adapter(monkeypatch, fixture_fit, count_predictions)
    monkeypatch.setattr(intervals, "RESAMPLES", 40)
    scaling.check_time_scales(checked_job, scaling.ROWS)


@pytest.mark.parametrize("weighted", [False, True])
def test_the_importance_s_auc_reads_the_auc_alone(monkeypatch: pytest.MonkeyPatch,
                                                  weighted: bool) -> None:
    # The importance's intervals read only the AUC: scoring a batch builds no other yes/no
    # measure, and gives the AUC to the byte, with Split weights and without.
    rng = np.random.default_rng(25)
    units = rng.integers(0, 60, 400)
    actual = (rng.random(400) < 0.4).astype(float)
    predicted = np.round(np.clip(0.3 + 0.3 * actual + rng.normal(0, 0.2, 400), 0, 1), 2)
    weights = rng.choice([0.5, 1.0, 3.0], size=400) if weighted else None
    counts = rng.multinomial(60, np.full(60, 1 / 60), size=30)
    expected = segments.resampled_auc_of(actual, predicted, units, weights=weights)(counts)

    def every_yes_no_measure(*args: object, **kwargs: object) -> None:
        raise AssertionError("the importance built every yes/no measure for the AUC alone")

    monkeypatch.setattr(understanding, "error_statistics_of", every_yes_no_measure,
                        raising=False)
    monkeypatch.setattr(segments, "error_statistics_of", every_yes_no_measure)
    validation = understanding._Validation(measure="auc", actual=actual,
                                           units=intervals.unit_codes_of(units),
                                           weights=weights, level=0.95)
    aucs = validation.score_for(predicted, "boolean")(counts)
    assert aucs.tobytes() == expected.tobytes()
