"""The Target gate's test, `eda_helper/target_gate.py`: whether either of two simple models, a
linear fit and the mean of the nearest neighbours, beats the baseline on Validation by more
than it does on shuffled Training Targets.

`target_gate_of` is the one way in. It takes a Target's Training and Validation design and
values and gives a frozen `TargetGate`. The expected numbers come from `_direct_gain`, which
fits scikit-learn's own models afresh for every copy."""

from __future__ import annotations

import dataclasses
from collections import Counter
from collections.abc import Callable
from functools import partial
from types import ModuleType, SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import scaling
import scipy.linalg
from sklearn.linear_model import LinearRegression
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor, NearestNeighbors
from sklearn.preprocessing import StandardScaler

from eda_helper import shuffle_test, steps_explore_models, suite_models
from eda_helper.guide import entries_of
from eda_helper.clean_dataset import PART_COLUMN, PARTS
from eda_helper.target_gate import target_gate_of
from eda_helper.text import number_text, p_value_text

SEED = 41
NEIGHBOURS = 25
TRAINING, VALIDATION = 240, 120
NUMBER_TYPES = ("numeric", "integer")
# Each Target type with the classes its values are cut into, 0 for a number.
TARGET_TYPES = {"numeric": 0, "integer": 0, "boolean": 2, "ordinal": 4, "categorical": 6}


def _parts(signal: Callable[[np.ndarray], np.ndarray], *, noise: float = 1.0, columns: int = 3,
           training: int = TRAINING, validation: int = VALIDATION, sample: int = 0
           ) -> dict[str, np.ndarray]:
    """`target_gate_of`'s four arrays for a number Target: `signal` of a normal design, plus
    noise."""
    rng = np.random.default_rng(sample)
    design = rng.normal(size=(training + validation, columns))
    values = signal(design) + noise * rng.normal(size=len(design))
    return {"training_design": design[:training], "training_values": values[:training],
            "validation_design": design[training:], "validation_values": values[training:]}


def _as_type(parts: dict[str, np.ndarray], target_type: str) -> dict[str, np.ndarray]:
    """`parts` with its number Target turned into `target_type`: rounded, or cut at equal
    shares of the Training rows into class positions."""
    if target_type == "numeric":
        return parts
    if target_type == "integer":
        def turned(values: np.ndarray) -> np.ndarray:
            return np.round(3 * values)
    else:
        classes = TARGET_TYPES[target_type]
        cuts = np.quantile(parts["training_values"], np.arange(1, classes) / classes)

        def turned(values: np.ndarray) -> np.ndarray:
            return np.searchsorted(cuts, values).astype(float)
    return parts | {part: turned(parts[part]) for part in ("training_values",
                                                           "validation_values")}


def _nothing(design: np.ndarray) -> np.ndarray:
    return np.zeros(len(design))


def _planted(design: np.ndarray) -> np.ndarray:
    return 1.5 * design[:, 0] - design[:, 1]


def _weak(design: np.ndarray) -> np.ndarray:
    return 0.12 * design[:, 0]


def _interaction(design: np.ndarray) -> np.ndarray:
    return 3 * design[:, 0] * design[:, 1]


def _direct_losses(parts: dict[str, np.ndarray], target_type: str, target: np.ndarray
                   ) -> tuple[float, float, float]:
    """The baseline's, the linear fit's and the neighbour fit's Validation losses with
    `target` as the Training Target, every model fitted afresh."""
    scaler = StandardScaler().fit(parts["training_design"])
    training = scaler.transform(parts["training_design"])
    validation = scaler.transform(parts["validation_design"])
    truth = parts["validation_values"]
    if target_type in NUMBER_TYPES:
        linear = LinearRegression().fit(training, target).predict(validation)
        near = KNeighborsRegressor(NEIGHBOURS).fit(training, target).predict(validation)
        return tuple(float(np.median(np.abs(truth - predicted)))
                     for predicted in (np.median(target), linear, near))
    classes = np.arange(TARGET_TYPES[target_type])
    is_class = (target[:, None] == classes).astype(float)
    linear = LinearRegression().fit(training, is_class).predict(validation).clip(0, 1)
    model = KNeighborsClassifier(NEIGHBOURS).fit(training, target)
    assert model.classes_.tolist() == classes.tolist()
    came = (truth[:, None] == classes).astype(float)
    return tuple(float(((came - chances) ** 2).sum(axis=1).mean())
                 for chances in (is_class.mean(axis=0), linear,
                                 model.predict_proba(validation)))


def _direct_gain(parts: dict[str, np.ndarray], target_type: str) -> shuffle_test.Statistic:
    """The gate's statistic, one copy and one refit at a time."""
    def gain(targets: np.ndarray) -> np.ndarray:
        scores = []
        for target in targets:
            baseline, linear, near = _direct_losses(parts, target_type, target)
            scores.append(baseline - min(linear, near))
        return np.array(scores)
    return gain


# The statistic and the decision


@pytest.mark.parametrize("signal", [_planted, _weak, _nothing])
@pytest.mark.parametrize("target_type", TARGET_TYPES)
def test_every_target_type_agrees_with_models_fitted_afresh_for_each_copy(
        target_type: str, signal: Callable[[np.ndarray], np.ndarray]) -> None:
    parts = _as_type(_parts(signal), target_type)

    result = target_gate_of("Yield", target_type, **parts, seed=SEED)

    baseline, linear, near = _direct_losses(parts, target_type, parts["training_values"])
    assert result.baseline == pytest.approx(baseline)
    assert result.linear == pytest.approx(linear)
    assert result.neighbours == pytest.approx(near)
    direct = shuffle_test.run(_direct_gain(parts, target_type), parts["training_values"],
                              seed=SEED, name="Yield")
    assert result.p == pytest.approx(direct.p)
    assert result.refused == (not direct.kept)


def test_the_result_names_its_target_measure_copies_and_seed_and_is_frozen() -> None:
    number = target_gate_of("Yield", "numeric", **_parts(_planted), seed=SEED)
    yes_no = target_gate_of("Late", "boolean", **_as_type(_parts(_planted), "boolean"),
                            seed=SEED)

    assert (number.target, number.measure) == ("Yield", "median absolute error")
    assert (yes_no.target, yes_no.measure) == ("Late", "Brier score")
    assert (number.copies, number.seed) == (99, SEED)
    assert number.p == pytest.approx((1 + number.at_least_as_good) / 100)
    with pytest.raises(dataclasses.FrozenInstanceError):
        number.p = 0.5


def test_a_design_on_any_scale_gives_the_same_result() -> None:
    parts = _parts(_planted)
    scale, shift = np.array([1000.0, 0.01, 7.0]), np.array([5000.0, -3.0, 0.0])
    rescaled = parts | {part: parts[part] * scale + shift
                        for part in ("training_design", "validation_design")}

    one = target_gate_of("Yield", "numeric", **parts, seed=SEED)
    other = target_gate_of("Yield", "numeric", **rescaled, seed=SEED)

    assert other.linear == pytest.approx(one.linear)
    assert other.neighbours == pytest.approx(one.neighbours)
    assert other.p == one.p


def test_a_design_with_repeated_and_constant_columns_gives_the_same_scores() -> None:
    parts = _parts(_planted)
    padded = parts | {
        part: np.column_stack([parts[part], parts[part], np.ones(len(parts[part]))])
        for part in ("training_design", "validation_design")}

    one = target_gate_of("Yield", "numeric", **parts, seed=SEED)
    other = target_gate_of("Yield", "numeric", **padded, seed=SEED)

    assert other.linear == pytest.approx(one.linear)
    assert other.neighbours == pytest.approx(one.neighbours)
    assert other.p == one.p


def test_a_class_seen_only_in_validation_still_counts_in_the_score() -> None:
    parts = _as_type(_parts(_planted), "categorical")
    last = TARGET_TYPES["categorical"]
    parts["validation_values"] = parts["validation_values"].copy()
    parts["validation_values"][:30] = last

    result = target_gate_of("Grade", "categorical", **parts, seed=SEED)

    shares = np.bincount(parts["training_values"].astype(int), minlength=last + 1) / TRAINING
    came = np.eye(last + 1)[parts["validation_values"].astype(int)]
    assert result.baseline == pytest.approx(((came - shares) ** 2).sum(axis=1).mean())


def test_copies_that_tie_with_the_real_rows_count_as_at_least_as_good() -> None:
    # Two ones in 240 zeros: the baseline and the neighbour fit both miss by exactly 0 at the
    # median Validation row in the real order and in every shuffle.
    parts = _parts(_nothing)
    parts["training_values"] = np.zeros(TRAINING)
    parts["training_values"][:2] = 1
    parts["validation_values"] = np.zeros(VALIDATION)

    result = target_gate_of("Defects", "integer", **parts, seed=SEED)

    assert (result.baseline, result.neighbours) == (0, 0)
    assert result.at_least_as_good == 99
    assert result.p == 1
    assert result.refused


@pytest.mark.parametrize("target_type", TARGET_TYPES)
def test_a_noise_target_is_refused_and_a_planted_one_kept(target_type: str) -> None:
    noise = target_gate_of("Yield", target_type, **_as_type(_parts(_nothing), target_type),
                           seed=SEED)
    planted = target_gate_of("Yield", target_type, **_as_type(_parts(_planted), target_type),
                             seed=SEED)

    assert noise.ran and noise.refused
    assert planted.ran and not planted.refused
    assert planted.p == 0.01


def test_an_interaction_only_target_is_kept_by_the_neighbour_fit() -> None:
    parts = _parts(_interaction, noise=0.5, columns=2, training=600, validation=300)

    result = target_gate_of("Yield", "numeric", **parts, seed=SEED)

    assert not result.refused
    assert result.neighbours < 0.8 * result.baseline
    assert result.linear > 0.95 * result.baseline


def test_whole_units_move_together() -> None:
    # 48 Units of five rows share their Predictors and most of their Target, so shuffling
    # single rows and shuffling Units give different nulls.
    rng = np.random.default_rng(3)
    units = rng.permutation(np.repeat(np.arange(48), 5))
    of_unit, level = rng.normal(size=(48, 3)), rng.normal(size=48)
    parts = _parts(_nothing)
    parts["training_design"] = of_unit[units] + 0.01 * rng.normal(size=(TRAINING, 3))
    parts["training_values"] = level[units] + 0.1 * rng.normal(size=TRAINING)

    result = target_gate_of("Yield", "numeric", **parts, seed=SEED, units=units)

    gain, values = _direct_gain(parts, "numeric"), parts["training_values"]
    by_unit = shuffle_test.run(gain, values, seed=SEED, name="Yield", units=units)
    by_row = shuffle_test.run(gain, values, seed=SEED, name="Yield")
    assert by_unit.p != by_row.p
    assert result.p == pytest.approx(by_unit.p)


def test_a_seeded_run_repeats_exactly_and_another_seed_draws_other_copies() -> None:
    parts = _parts(_nothing)

    first = target_gate_of("Yield", "numeric", **parts, seed=SEED)

    assert target_gate_of("Yield", "numeric", **parts, seed=SEED) == first
    others = [target_gate_of("Yield", "numeric", **parts, seed=seed) for seed in range(3)]
    assert {other.linear for other in others} == {first.linear}
    assert {other.p for other in others} != {first.p}


def test_the_two_models_are_fitted_once_and_never_for_a_copy(
        monkeypatch: pytest.MonkeyPatch) -> None:
    fits: Counter[str] = Counter()

    def count_calls(owner: ModuleType | type, method: str, model: str) -> None:
        original = getattr(owner, method)

        def counted(*args: object, **kwargs: object) -> object:
            fits[model] += 1
            return original(*args, **kwargs)
        monkeypatch.setattr(owner, method, counted)

    # Any one of these solves a least-squares fit.
    for module in (np.linalg, scipy.linalg):
        for solver in ("pinv", "lstsq", "svd", "eigh", "qr", "solve", "inv", "cholesky"):
            count_calls(module, solver, "linear")
    count_calls(scipy.linalg, "pinvh", "linear")
    count_calls(LinearRegression, "fit", "linear")
    for neighbour_model in (NearestNeighbors, KNeighborsRegressor, KNeighborsClassifier):
        count_calls(neighbour_model, "fit", "neighbours")

    result = target_gate_of("Yield", "numeric", **_parts(_planted), seed=SEED)

    assert result.copies == 99
    assert fits == {"linear": 1, "neighbours": 1}


# When the check can't run


def _too_few_training_rows() -> dict[str, np.ndarray]:
    return _parts(_planted, training=NEIGHBOURS - 1)


def _no_validation_rows() -> dict[str, np.ndarray]:
    return _parts(_planted, validation=0)


def _no_predictors() -> dict[str, np.ndarray]:
    return _parts(_nothing, columns=0)


def _one_training_value() -> dict[str, np.ndarray]:
    return _parts(_planted) | {"training_values": np.full(TRAINING, 5.0)}


def _units_all_of_different_sizes() -> dict[str, np.ndarray]:
    units = np.repeat(np.arange(15), np.arange(1, 16))
    return _parts(_planted, training=len(units)) | {"units": units}


def _units_with_too_few_orders() -> dict[str, np.ndarray]:
    # Three Units have six orders, so about one copy in six is the real order: p can't be
    # expected at 0.05 however strong the relation is.
    return _parts(_planted) | {"units": np.repeat(np.arange(3), TRAINING // 3)}


@pytest.mark.parametrize(("case", "reason"), [
    (_too_few_training_rows, "25"),
    (_no_validation_rows, "Validation"),
    (_no_predictors, "Predictor"),
    (_one_training_value, "Training"),
    (_units_all_of_different_sizes, "Unit"),
    (_units_with_too_few_orders, "Unit"),
])
def test_a_check_that_cannot_run_says_why_and_refuses_nothing(
        case: Callable[[], dict[str, np.ndarray]], reason: str) -> None:
    result = target_gate_of("Yield", "numeric", **case(), seed=SEED)

    assert not result.ran
    assert not result.refused
    assert reason in result.why_not
    assert (result.p, result.at_least_as_good) == (None, None)
    assert (result.baseline, result.linear, result.neighbours) == (None, None, None)
    assert "Yield" in result.sentences
    assert result.why_not in result.sentences


def test_a_check_that_ran_has_no_reason_it_could_not() -> None:
    result = target_gate_of("Yield", "numeric", **_parts(_nothing), seed=SEED)

    assert result.ran
    assert result.why_not == ""


# The sentences


@pytest.mark.parametrize("target_type", ["numeric", "boolean"])
@pytest.mark.parametrize("signal", [_nothing, _planted])
def test_the_sentences_give_the_evidence(target_type: str,
                                         signal: Callable[[np.ndarray], np.ndarray]) -> None:
    result = target_gate_of("Yield", target_type, **_as_type(_parts(signal), target_type),
                            seed=SEED)

    said = result.sentences
    for evidence in ("Yield", "Validation", result.measure, number_text(result.baseline),
                     number_text(result.linear), number_text(result.neighbours),
                     "99 shuffles", f"seed {SEED}", p_value_text(result.p)):
        assert evidence in said
    assert f"{result.at_least_as_good} did at least as well" in said


def test_a_refusal_says_what_it_can_miss_and_how_to_search_anyway() -> None:
    refused = target_gate_of("Yield", "numeric", **_parts(_nothing), seed=SEED).sentences
    kept = target_gate_of("Yield", "numeric", **_parts(_planted), seed=SEED).sentences

    assert "The search stopped for Yield" in refused
    assert "can miss" in refused
    assert "`rounds`" in refused and "`off`" in refused
    assert "no relation" not in refused
    assert "stopped" not in kept and "`rounds`" not in kept


def test_a_pass_says_how_often_a_target_with_no_relation_passes() -> None:
    kept = target_gate_of("Yield", "numeric", **_parts(_planted), seed=SEED).sentences

    assert "1 Target in 20" in kept


def test_the_statistics_guide_explains_the_target_gate() -> None:
    [entry] = entries_of(["target-gate"])

    for told in ("99", "25", "Brier score", "median absolute error", "can miss"):
        assert told in entry


def test_the_guide_entry_opens_with_the_workflow_that_runs_the_check() -> None:
    [entry] = entries_of(["target-gate"])

    when = entry.partition("When the Toolbox runs or proposes it")[2].strip()
    assert "explore" in when.partition(".")[0].lower()


# Cost and memory


def _gate_at(rows: int, *, target_type: str = "numeric", classes: int = 0, columns: int = 3
             ) -> Callable[[], object]:
    """The check at `rows` Training rows, with a third as many Validation rows."""
    parts = _parts(_planted, training=rows, validation=rows // 3, columns=columns)
    if classes:
        cuts = np.quantile(parts["training_values"], np.arange(1, classes) / classes)
        parts |= {part: np.searchsorted(cuts, parts[part]).astype(float)
                  for part in ("training_values", "validation_values")}
    return partial(target_gate_of, "Yield", target_type, **parts, seed=SEED)


@pytest.mark.slow
@pytest.mark.scaling
def test_the_check_scales_with_the_rows() -> None:
    scaling.check_time_scales(_gate_at, (50_000, 100_000))


@pytest.mark.slow
@pytest.mark.scaling
def test_the_check_scales_with_the_classes() -> None:
    scaling.check_time_scales(
        lambda classes: _gate_at(30_000, target_type="categorical", classes=classes), (12, 24))


@pytest.mark.slow
@pytest.mark.scaling
def test_the_check_scales_with_the_design_s_columns() -> None:
    # Both sizes are past the 15 columns from which scikit-learn compares every pair of rows.
    scaling.check_time_scales(lambda columns: _gate_at(30_000, columns=columns), (40, 80))


@pytest.mark.slow
@pytest.mark.scaling
def test_the_check_holds_a_few_columns_for_each_row_never_every_copy() -> None:
    # Each Training row brings a third of a Validation row. Holding the 99 copies whole would
    # take 792 bytes a Training row, and their neighbours' Targets 6,600.
    scaling.check_peak_grows_at_most(_gate_at, scaling.ROWS, bytes_each=600)


@pytest.mark.slow
@pytest.mark.scaling
def test_the_checks_memory_stays_flat_as_the_classes_double() -> None:
    scaling.check_peak_flat(
        lambda classes: _gate_at(30_000, target_type="categorical", classes=classes), (12, 24))


def _step_gate_at(rows: int, *, levels: int = 40) -> Callable[[], object]:
    """The models step's check at `rows` Training rows and a third as many Validation rows, on
    the design it builds of 5 measures and a category of `levels` levels, a column for each
    level but the first."""
    rng = np.random.default_rng(SEED)
    part = np.repeat(PARTS[:2], [rows, rows // 3])
    measures = {f"m{number}": pd.Series(rng.normal(size=len(part))) for number in range(5)}
    columns = measures | {
        PART_COLUMN: pd.Series(pd.Categorical(part, categories=PARTS, ordered=True)),
        "site": pd.Series(pd.Categorical.from_codes(
            np.arange(len(part)) % levels, [f"site {level}" for level in range(levels)])),
        "Yield": measures["m0"] + rng.normal(size=len(part))}
    read = suite_models.model_rows_of(columns, "Yield", "numeric",
                                      {"full": [*measures, "site"]}, seed=SEED, level=0.95)
    inputs = SimpleNamespace(run_file={"objective": {"targets": [{"target": "Yield"}]}})
    return partial(steps_explore_models._target_gate_of, inputs, read)


@pytest.mark.slow
@pytest.mark.scaling
def test_the_step_s_check_holds_copies_of_its_design_never_every_pair_of_rows() -> None:
    # 44 design columns: a Training row and its third of a Validation row hold 469 bytes, and
    # work buffers of a fixed size are still filling at these rows. Holding every pair's
    # distance would take over 50,000 bytes a Training row.
    scaling.check_peak_grows_at_most(_step_gate_at, (20_000, 40_000), bytes_each=7 * 469)


@pytest.mark.slow
@pytest.mark.scaling
def test_the_step_s_check_scales_with_a_category_s_levels() -> None:
    # Both sizes are past the 15 columns from which scikit-learn compares every pair of rows.
    scaling.check_time_scales(lambda levels: _step_gate_at(20_000, levels=levels), (24, 48))
