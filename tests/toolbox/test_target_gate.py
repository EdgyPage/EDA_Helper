"""The Target gate's test, `eda_helper/target_gate.py`: whether either of two simple models, a
linear fit and the mean of the nearest neighbours, beats the baseline on Validation by more
than it does on shuffled Training Targets.

`target_gate_of` is the one way in. It takes a Target's Training and Validation design and
values and gives a frozen `TargetGate`. The expected numbers come from `_direct_gain`, which
fits scikit-learn's own models afresh for every copy.

With a Unit key, `p`, `at_least_as_good` and `why_not` are for whole Units swapped, and
`p_within`, `at_least_as_good_within` and `why_not_within` for the rows shuffled inside each
Unit, which is drawn only where the first fails or can't run. The models step's own check,
`_target_gate_of`, reads at most the search's first round of rows."""

from __future__ import annotations

import dataclasses
import re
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
from statsmodels.stats.proportion import proportion_confint

from eda_helper import (halving, shuffle_test, steps_explore, steps_explore_search_gate,
                        suite_models)
from eda_helper.guide import entries_of
from eda_helper.clean_dataset import PART_COLUMN, PARTS
from eda_helper.records import ArtifactData
from eda_helper.target_gate import (TARGET_GATE, TargetGate, stopped_searches_text,
                                    target_gate_of)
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


# Units: swapped whole, then shuffled inside


def _same_settings_in_every_unit(*, units: int = 12, noise: float = 0.5
                                 ) -> dict[str, np.ndarray]:
    """Training Units each measured under the same 20 settings, whose Target is an interaction
    of the two Predictors, so a swap of whole Units lines each value up with an equal row."""
    parts = _parts(_interaction, columns=2)
    settings = parts["training_design"][:TRAINING // units]
    parts["training_design"] = np.tile(settings, (units, 1))
    rng = np.random.default_rng(72)
    for part in ("training", "validation"):
        signal = _interaction(parts[f"{part}_design"])
        parts[f"{part}_values"] = signal + noise * rng.normal(size=len(signal))
    return parts | {"units": np.repeat(np.arange(units), len(settings))}


def _noise_in_units(sample: int, *, size: int = 5) -> dict[str, np.ndarray]:
    """A Target of noise in Training Units of `size` rows, each Unit at a level of its own."""
    rng = np.random.default_rng([72, sample])
    parts = _parts(_nothing, sample=sample)
    units = np.arange(TRAINING) // size
    parts["training_values"] = parts["training_values"] + rng.normal(size=TRAINING)[units]
    return parts | {"units": units}


def _relation_between_units_only() -> dict[str, np.ndarray]:
    """48 Units of five rows, each Unit's rows with one setting and one Target value."""
    units = np.repeat(np.arange(48), 5)
    parts = _parts(_planted)
    for part in ("training_design", "training_values"):
        parts[part] = parts[part][:48][units]
    return parts | {"units": units}


def _constant_in_each_of(units: int) -> dict[str, np.ndarray]:
    """Training rows in `units` Units, each with one Target value on all of its rows."""
    of_row = np.repeat(np.arange(units), TRAINING // units)
    return _parts(_planted) | {"units": of_row, "training_values": of_row.astype(float)}


def test_a_strong_relation_every_unit_repeats_passes_on_the_shuffle_inside_units() -> None:
    parts = _same_settings_in_every_unit()

    result = target_gate_of("Yield", "numeric", **parts, seed=SEED)

    assert result.neighbours < 0.8 * result.baseline
    assert result.p > shuffle_test.ALPHA, "swapping equal Units changes almost nothing"
    assert result.p_within == 0.01
    assert result.at_least_as_good_within == 0
    assert result.ran and not result.refused


@pytest.mark.parametrize("target_type", ["numeric", "boolean"])
def test_both_shuffles_read_the_same_statistic_and_name(target_type: str) -> None:
    parts = _as_type(_noise_in_units(0), target_type)
    units = parts.pop("units")

    result = target_gate_of("Yield", target_type, **parts, seed=SEED, units=units)

    gain, values = _direct_gain(parts, target_type), parts["training_values"]
    swapped = shuffle_test.run(gain, values, seed=SEED, name="Yield", units=units)
    within = shuffle_test.run(gain, values, seed=SEED, name="Yield", units=units,
                              within_units=True)
    assert (result.p, result.at_least_as_good) == (swapped.p, swapped.at_least_as_good)
    assert (result.p_within, result.at_least_as_good_within) == (
        within.p, within.at_least_as_good)
    assert result.refused == (not swapped.kept and not within.kept)


def test_the_second_shuffle_is_not_drawn_where_the_first_passes() -> None:
    result = target_gate_of("Yield", "numeric", **_relation_between_units_only(), seed=SEED)

    assert result.p <= shuffle_test.ALPHA and not result.refused
    assert (result.p_within, result.at_least_as_good_within) == (None, None)


@pytest.mark.parametrize("signal", [_nothing, _planted])
def test_one_row_a_unit_gives_the_result_without_a_unit_key(
        signal: Callable[[np.ndarray], np.ndarray]) -> None:
    parts = _parts(signal)

    no_key = target_gate_of("Yield", "numeric", **parts, seed=SEED)
    one_each = target_gate_of("Yield", "numeric", **parts, seed=SEED, units=np.arange(TRAINING))

    assert no_key.p_within is None
    assert one_each == no_key
    assert one_each.sentences == no_key.sentences


@pytest.mark.parametrize("signal", [_nothing, _planted])
@pytest.mark.parametrize("sizes", [np.arange(1, 16), [80, 80, 80]],
                         ids=["all of different sizes", "three Units"])
def test_where_units_cannot_be_swapped_the_shuffle_inside_them_decides_alone(
        sizes: list[int], signal: Callable[[np.ndarray], np.ndarray]) -> None:
    units = np.repeat(np.arange(len(sizes)), sizes)
    parts = _parts(signal, training=len(units))

    result = target_gate_of("Yield", "numeric", **parts, seed=SEED, units=units)

    assert (result.p, result.at_least_as_good) == (None, None)
    assert "Unit" in result.why_not
    assert result.ran
    assert result.refused == (signal is _nothing) == (result.p_within > shuffle_test.ALPHA)
    assert result.why_not in result.sentences, "the evidence says only one shuffle could run"
    assert p_value_text(result.p_within) in result.sentences
    assert ("The search stopped for Yield" in result.sentences) == result.refused


def test_where_every_unit_has_one_target_value_the_swap_of_units_decides_alone() -> None:
    parts = _constant_in_each_of(48)
    parts["training_values"] = np.random.default_rng(7).normal(size=48)[parts["units"]]

    result = target_gate_of("Yield", "numeric", **parts, seed=SEED)

    assert result.p > shuffle_test.ALPHA
    assert (result.p_within, result.at_least_as_good_within) == (None, None)
    assert "Unit" in result.why_not_within
    assert result.refused
    assert result.why_not_within in result.sentences


def test_a_pass_says_where_only_the_swap_of_units_could_run() -> None:
    result = target_gate_of("Yield", "numeric", **_relation_between_units_only(), seed=SEED)

    assert result.p <= shuffle_test.ALPHA and not result.refused
    assert "same Target value" in result.why_not_within
    assert result.why_not_within in result.sentences
    assert "decides alone" in result.sentences


def test_where_neither_shuffle_can_run_the_search_goes_ahead() -> None:
    result = target_gate_of("Yield", "numeric", **_constant_in_each_of(3), seed=SEED)

    assert not result.ran and not result.refused
    assert (result.p, result.p_within) == (None, None)
    assert (result.baseline, result.linear, result.neighbours) == (None, None, None)
    assert "Unit" in result.why_not and "Unit" in result.why_not_within
    assert result.why_not in result.sentences and result.why_not_within in result.sentences


def test_noise_targets_with_a_unit_key_pass_at_most_about_one_time_in_ten() -> None:
    gates = [target_gate_of(f"noise {sample}", "numeric", **_noise_in_units(sample), seed=SEED)
             for sample in range(300)]

    assert all(gate.p_within is not None for gate in gates if gate.refused)
    passed = sum(not gate.refused for gate in gates)
    low, _ = proportion_confint(passed, len(gates), alpha=0.05, method="wilson")
    assert low <= 0.10, passed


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


@pytest.mark.parametrize(("case", "reason"), [
    (_too_few_training_rows, "25"),
    (_no_validation_rows, "Validation"),
    (_no_predictors, "Predictor"),
    (_one_training_value, "Training"),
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


def test_a_pass_says_how_large_the_gain_was() -> None:
    result = target_gate_of("Yield", "numeric", **_parts(_planted), seed=SEED)

    gain = result.baseline - min(result.linear, result.neighbours)
    assert number_text(gain) in result.sentences


def test_with_a_unit_key_the_rate_at_which_no_relation_passes_counts_the_shuffles_that_can_run(
        ) -> None:
    for parts, rate in ((_same_settings_in_every_unit(), "1 Target in 10"),
                        (_relation_between_units_only(), "1 Target in 20")):
        kept = target_gate_of("Yield", "numeric", **parts, seed=SEED).sentences

        assert "The search goes ahead for Yield" in kept
        assert rate in kept
        assert kept.count("1 Target in") == 1
        assert "more often" in kept and "time" in kept


def test_a_stop_with_a_unit_key_gives_the_evidence_of_both_shuffles() -> None:
    result = target_gate_of("Yield", "numeric", **_noise_in_units(0), seed=SEED)

    said = result.sentences
    assert result.refused
    assert "whole Units" in said and "inside each Unit" in said
    for p, count in ((result.p, result.at_least_as_good),
                     (result.p_within, result.at_least_as_good_within)):
        assert p_value_text(p) in said
        assert f"{count} did at least as well" in said


def test_the_statistics_guide_explains_the_target_gate() -> None:
    [entry] = entries_of(["target-gate"])

    for told in ("99", "25", "Brier score", "median absolute error", "can miss"):
        assert told in entry


def test_the_guide_entry_explains_both_shuffles_their_rates_and_the_sample() -> None:
    [entry] = entries_of(["target-gate"])

    for told in ("inside each Unit", "1 Target in 20", "1 Target in 10", "25,000", "50,000",
                 "sample"):
        assert told in entry, told
    assert "is ordinary for shuffled rows" not in entry
    example = entry[entry.index("For example"):].partition("What it can't tell you")[0]
    assert "Unit" in example, "the worked example has its Units case"


def test_the_guide_entry_opens_with_the_workflow_that_runs_the_check() -> None:
    [entry] = entries_of(["target-gate"])

    when = entry.partition("When the Toolbox runs or proposes it")[2].strip()
    assert "explore" in when.partition(".")[0].lower()


# A plain fit that overrules the gate


def _overruled(gate: TargetGate) -> TargetGate:
    """`gate`, which failed, as the models step records it where boosting beat the baseline."""
    assert gate.refused
    return dataclasses.replace(gate, overruled_by="gradient_boosting (full)",
                               overruled_gain=0.183, overruled_low=0.041,
                               overruled_high=0.262)


def test_a_gate_records_no_overruling_fit_of_its_own() -> None:
    for signal in (_nothing, _planted):
        assert target_gate_of("Yield", "numeric", **_parts(signal), seed=SEED
                              ).overruled_by == ""


def test_a_plain_fit_overrules_a_failed_gate_and_leaves_its_tests_as_they_were() -> None:
    failed = target_gate_of("Yield", "numeric", **_noise_in_units(0), seed=SEED)
    result = _overruled(failed)

    assert not result.refused
    assert _evidence_of(result) == _evidence_of(failed)


def test_an_overruled_gate_says_which_fit_kept_the_search_going_and_by_how_much() -> None:
    failed = target_gate_of("Yield", "numeric", **_noise_in_units(0), seed=SEED)
    said = _overruled(failed).sentences

    assert "The search goes ahead for Yield" in said
    assert "stopped" not in said
    for told in ("gradient_boosting (full)", "0.183", "0.041", "0.262", "interval",
                 p_value_text(failed.p), p_value_text(failed.p_within)):
        assert told in said, told
    assert "showed predictive evidence" not in said, "the two simple models showed none"


def test_an_overruled_sampled_gate_says_the_plain_fit_did_not_read_its_sample() -> None:
    failed = dataclasses.replace(
        target_gate_of("Yield", "numeric", **_parts(_nothing), seed=SEED),
        training_offered=30_000)

    # Beside the sentence on the rows the check read, one on the rows the plain fit read.
    assert _overruled(failed).sentences.count("sample") > failed.sentences.count("sample")


def test_a_refused_sampled_gate_says_the_plain_fits_did_not_read_its_sample() -> None:
    every_row = dataclasses.replace(
        target_gate_of("Yield", "numeric", **_parts(_nothing), seed=SEED), plain_fits=3)
    sampled = dataclasses.replace(every_row, training_offered=30_000)

    told = "Plain fits do not read the Target gate's sample"
    assert sampled.refused and told in sampled.sentences
    assert told not in every_row.sentences


def test_the_run_summary_s_stopped_searches_leave_out_an_overruled_gate() -> None:
    failed = target_gate_of("Yield", "numeric", **_parts(_nothing), seed=SEED)

    def stopped(gate: TargetGate) -> str:
        return stopped_searches_text([ArtifactData(
            id=f"{TARGET_GATE}-Yield", kind="test result", title="", caption="",
            n=gate.validation_rows, data=dataclasses.asdict(gate))])

    assert "The search stopped for Yield" in stopped(failed)
    assert stopped(_overruled(failed)) == ""


def test_the_guide_entry_says_a_plain_fit_can_overrule_the_check() -> None:
    [entry] = entries_of(["target-gate"])

    assert "overrule" in entry
    [paragraph, *_] = [" ".join(text.split()) for text in entry.split("</p>")
                       if "overrule" in text]
    for told in ("plain fit", "baseline", "interval"):
        assert told in paragraph, told


# The rows the models step's check reads


def _step_check(training: int, validation: int, *, unit_rows: int = 0
                ) -> tuple[TargetGate, suite_models.ModelRows]:
    """The models step's check of a weak relation on two measures, with Units of `unit_rows`
    rows where given, beside the rows it was offered."""
    rng = np.random.default_rng(SEED)
    part = np.repeat(PARTS[:2], [training, validation])
    measures = {name: pd.Series(rng.normal(size=len(part))) for name in ("m0", "m1")}
    columns = measures | {
        PART_COLUMN: pd.Series(pd.Categorical(part, categories=PARTS, ordered=True)),
        "Yield": 0.02 * measures["m0"] + rng.normal(size=len(part))}
    if unit_rows:
        # A Unit's rows are all in one part, and lie apart from each other.
        unit = np.concatenate([np.arange(training) % -(-training // unit_rows),
                               training + np.arange(validation) // unit_rows])
        columns["batch"] = pd.Series(unit.astype(str))
    offered = suite_models.model_rows_of(columns, "Yield", "numeric", {"full": [*measures]},
                                         unit_key="batch" if unit_rows else None, seed=SEED,
                                         level=0.95)
    inputs = SimpleNamespace(run_file={"objective": {"targets": [{"target": "Yield"}]}})
    return steps_explore_search_gate._target_gate_of(inputs, offered), offered


def _gate_on(offered: suite_models.ModelRows, training: np.ndarray, validation: np.ndarray
             ) -> TargetGate:
    """`target_gate_of` on just these rows of `offered`."""
    design = np.column_stack([offered.predictors[name] for name in ("m0", "m1")])
    return target_gate_of(
        "Yield", "numeric", training_design=design[training],
        training_values=offered.values[training], validation_design=design[validation],
        validation_values=offered.values[validation], seed=steps_explore.SEED,
        units=None if offered.units is None else offered.units[training])


def _evidence_of(gate: TargetGate) -> tuple[object, ...]:
    return (gate.baseline, gate.linear, gate.neighbours, gate.p, gate.at_least_as_good,
            gate.p_within, gate.at_least_as_good_within)


@pytest.mark.parametrize(("training", "validation", "unit_rows", "told"), [
    (30_000, 900, 0, ("25,000", "30,000")),
    (30_000, 900, 7, ("30,000",)),
    (2_000, 51_000, 0, ("50,000", "51,000")),
])
def test_past_the_first_round_s_rows_the_step_s_check_reads_that_sample_and_says_so(
        training: int, validation: int, unit_rows: int, told: tuple[str, ...]) -> None:
    result, offered = _step_check(training, validation, unit_rows=unit_rows)

    sample = next(halving.round_samples(
        np.arange(training), np.arange(training, training + validation), offered.units,
        steps_explore.SEED))
    assert len(sample[0]) + len(sample[1]) < training + validation
    assert _evidence_of(result) == pytest.approx(_evidence_of(_gate_on(offered, *sample)))
    assert "sample" in result.sentences
    for rows in (*told, number_text(len(sample[0])), number_text(len(sample[1]))):
        assert rows in result.sentences, rows


@pytest.mark.parametrize("unit_rows", [0, 5])
def test_up_to_the_first_round_s_rows_the_step_s_check_reads_every_row(unit_rows: int) -> None:
    result, offered = _step_check(halving.RUNG_TRAINING_ROWS[0], 900, unit_rows=unit_rows)

    every_row = np.arange(len(offered.values))
    training = halving.RUNG_TRAINING_ROWS[0]
    assert _evidence_of(result) == _evidence_of(
        _gate_on(offered, every_row[:training], every_row[training:]))
    assert "sample" not in result.sentences


def test_a_unit_too_large_for_the_sample_leaves_the_search_to_go_ahead() -> None:
    # Two Units of 26,000 rows each: neither fits whole in a sample of 25,000.
    result, _ = _step_check(52_000, 900, unit_rows=26_000)

    assert not result.ran and not result.refused
    assert "52,000" in result.sentences and "Unit" in result.sentences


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


def _step_gate_at(rows: int, *, levels: int = 40, validation: int | None = None
                  ) -> Callable[[], object]:
    """The models step's check at `rows` Training rows and `validation` Validation rows, a
    third as many where not given, on the design it builds of 5 measures and a category of
    `levels` levels, a column for each level but the first."""
    rng = np.random.default_rng(SEED)
    part = np.repeat(PARTS[:2], [rows, rows // 3 if validation is None else validation])
    measures = {f"m{number}": pd.Series(rng.normal(size=len(part))) for number in range(5)}
    columns = measures | {
        PART_COLUMN: pd.Series(pd.Categorical(part, categories=PARTS, ordered=True)),
        "site": pd.Series(pd.Categorical.from_codes(
            np.arange(len(part)) % levels, [f"site {level}" for level in range(levels)])),
        "Yield": measures["m0"] + rng.normal(size=len(part))}
    read = suite_models.model_rows_of(columns, "Yield", "numeric",
                                      {"full": [*measures, "site"]}, seed=SEED, level=0.95)
    inputs = SimpleNamespace(run_file={"objective": {"targets": [{"target": "Yield"}]}})
    return partial(steps_explore_search_gate._target_gate_of, inputs, read)


@pytest.mark.slow
@pytest.mark.scaling
def test_the_step_s_check_holds_copies_of_its_design_never_every_pair_of_rows() -> None:
    # 44 design columns: a Training row and its third of a Validation row hold 469 bytes, and
    # work buffers of a fixed size are still filling at these rows, the block of the 99 copies'
    # Targets (792 bytes a Training row) among them. Holding every pair's distance would take
    # over 30,000. Both sizes are within the first round's rows, so every row is read.
    assert halving.RUNG_TRAINING_ROWS[0] >= 24_000
    scaling.check_peak_grows_at_most(_step_gate_at, (12_000, 24_000),
                                     bytes_each=7 * 469 + 792)


@pytest.mark.slow
@pytest.mark.scaling
def test_the_step_s_check_holds_no_more_past_the_search_s_first_round_of_rows() -> None:
    # Both sizes are past the first round's Training rows, and the Validation rows stay fixed.
    assert halving.RUNG_TRAINING_ROWS[0] <= 30_000
    scaling.check_peak_flat(lambda rows: _step_gate_at(rows, validation=10_000),
                            (30_000, 60_000))


@pytest.mark.slow
@pytest.mark.scaling
def test_the_step_s_check_scales_with_a_category_s_levels() -> None:
    # Both sizes are past the 15 columns from which scikit-learn compares every pair of rows.
    scaling.check_time_scales(lambda levels: _step_gate_at(20_000, levels=levels), (24, 48))


# The beginner readers' stops (0.5 build ticket 66)


def _neighbour_refusal(target_type: str = "numeric") -> str:
    """Why kNN's own check refuses it for a Target with no relation, on 3 columns."""
    parts = _as_type(_parts(_nothing), target_type)
    gate = target_gate_of("Yield", target_type, **parts, seed=SEED, neighbours_alone=True)
    assert gate.refused
    return gate.neighbour_refusal


def test_a_refusal_of_knn_opens_with_how_it_did_and_is_short() -> None:
    # 54's reader, stop 1: about 12 sentences, the plainest fact never in words.
    said = _neighbour_refusal()
    opening = " ".join(said.split(". ")[:2])
    assert re.search(r"\b(?:worse|no better)\b", opening), opening
    assert len(said.split()) <= 130, len(said.split())


def test_a_refusal_of_knn_says_what_it_read_and_what_a_pin_gives_up() -> None:
    # Stops 2 and 5.
    said = _neighbour_refusal()
    assert re.search(r"\b3 columns\b", said), said
    pin = said[said.index("pin"):]
    assert "search" in pin, pin


def test_a_refusal_of_knn_for_a_yes_no_target_says_why_not_the_leaderboard_s_auc() -> None:
    # Stop 8.
    assert "AUC" in _neighbour_refusal("boolean")


def test_a_refusal_of_knn_reads_the_chance_of_a_pass_for_a_refusal() -> None:
    # Stop 4: the rate is of models kept by luck, not the chance that this refusal is wrong.
    said = _neighbour_refusal()
    rate = next(sentence for sentence in said.split(". ") if "1 Target in" in sentence)
    assert re.search(r"\bnot\b|n't\b", rate), rate


def test_a_pass_without_a_unit_key_warns_of_rows_in_time_order() -> None:
    # 72's reader, stop 6.
    gate = target_gate_of("Yield", "numeric", **_parts(_planted), seed=SEED)
    assert "in time" in gate.sentences or "time order" in gate.sentences


def test_a_sample_says_how_many_units_it_left_out() -> None:
    # 72's reader, stop 5: a fact of these rows, not the rule alone. One Unit of 26,000 rows
    # doesn't fit in the sample of 25,000, beside many that do.
    training, validation = 56_000, 900
    rng = np.random.default_rng(SEED)
    part = np.repeat(PARTS[:2], [training, validation])
    measures = {name: pd.Series(rng.normal(size=len(part))) for name in ("m0", "m1")}
    unit = np.concatenate([np.zeros(26_000, dtype=int), 1 + np.arange(30_000) // 10,
                           10_000 + np.arange(validation) // 10])
    columns = measures | {
        PART_COLUMN: pd.Series(pd.Categorical(part, categories=PARTS, ordered=True)),
        "Yield": pd.Series(rng.normal(size=len(part))), "batch": pd.Series(unit.astype(str))}
    offered = suite_models.model_rows_of(columns, "Yield", "numeric", {"full": [*measures]},
                                         unit_key="batch", seed=SEED, level=0.95)
    inputs = SimpleNamespace(run_file={"objective": {"targets": [{"target": "Yield"}]}})
    gate = steps_explore_search_gate._target_gate_of(inputs, offered)
    assert gate.ran
    assert re.search(r"\b1 (?:Training )?Unit\b", gate.sentences), gate.sentences


def test_an_overruled_gate_has_its_chance_caveat_beside_its_size() -> None:
    # 82's reader: the caveat came last, after all the shuffles' detail.
    failed = target_gate_of("Yield", "numeric", **_noise_in_units(0), seed=SEED)
    said = _overruled(failed).sentences
    shown_better = said[said.index("was shown to beat the baseline"):]
    assert "chance" in " ".join(shown_better.split(". ")[:3]), "the caveat, beside the size"
