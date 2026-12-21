"""Successive halving spends the search's allowance on matched Validation comparisons."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import replace
from functools import partial
from pathlib import Path

import numpy as np
import pytest

import scaling
from eda_helper import checkpoints, costs, halving
from eda_helper.records import SearchCandidate, StepResult
from eda_helper.run_file import SETTINGS
from eda_helper.suite_models import ScoreRefusal


FIT_COUNTS = (25_000, 75_000, 200_000)
PLANTED_LOSSES = (5, 4, 8, 0, 6, 3, 7, 2, 1)


def planted_candidates(count: int) -> list[halving.HalvingCandidate]:
    return [halving.HalvingCandidate(model=f"model_{number}", family="linear",
                                     stage_choices={"predictors": "pruned"}, settings={})
            for number in range(count)]


def row_cost(model: str, settings: dict, training_n: int, validation_n: int) -> int:
    return training_n + validation_n


def study_rows(training_n: int, validation_n: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Make disjoint parts, each with two nonadjacent rows per Unit."""
    training = np.arange(training_n)
    validation = np.arange(training_n, training_n + validation_n)
    units = np.concatenate((np.tile(np.arange(training_n // 2), 2),
                            np.tile(np.arange(validation_n // 2) + training_n, 2)))
    return training, validation, units


def test_survivors_refit_on_nested_training_units_and_matched_validation() -> None:
    training, validation, units = study_rows(240_000, 60_000)
    compared: dict[int, tuple[np.ndarray, np.ndarray]] = {}
    fits: dict[int, list[str]] = {count: [] for count in FIT_COUNTS}

    def fit(model: str, choices: dict, settings: dict, train: np.ndarray,
            valid: np.ndarray) -> tuple[float, tuple[float, float]]:
        count = len(train)
        fits[count].append(model)
        if count in compared:
            paired_train, paired_valid = compared[count]
            np.testing.assert_array_equal(train, paired_train)
            np.testing.assert_array_equal(valid, paired_valid)
        else:
            compared[count] = train.copy(), valid.copy()
        rung_penalty = {25_000: 0, 75_000: 20, 200_000: 40}[count]
        loss = float(PLANTED_LOSSES[int(model.removeprefix("model_"))] + rung_penalty)
        return loss, (loss - 10, loss + 10)

    result = halving.run_halving(planted_candidates(9), training, validation, units=units,
                                 fit=fit, fit_cost=row_cost, allowance=10_000_000, seed=19)

    assert len(fits[25_000]) == 9
    assert set(fits[25_000]) == {f"model_{number}" for number in range(9)}
    assert sorted(fits[75_000]) == ["model_3", "model_7", "model_8"]
    assert fits[200_000] == ["model_3"]
    first_train, first_valid = compared[25_000]
    middle_train, middle_valid = compared[75_000]
    last_train, last_valid = compared[200_000]
    assert len(first_valid) == 50_000
    np.testing.assert_array_equal(first_valid, middle_valid)
    np.testing.assert_array_equal(last_valid, validation)
    assert np.isin(first_train, middle_train).all()
    assert np.isin(middle_train, last_train).all()
    for sample, part in [(first_train, training), (middle_train, training),
                         (last_train, training), (first_valid, validation)]:
        whole_units = part[np.isin(units[part], units[sample])]
        np.testing.assert_array_equal(np.sort(sample), whole_units)

    by_model = {candidate.model: candidate for candidate in result}
    assert len(result) == len(by_model) == 9
    assert by_model["model_3"] == SearchCandidate(
        model="model_3", family="linear", stage_choices={"predictors": "pruned"},
        settings={}, rung=3, validation_score=40.0, validation_interval=(30.0, 50.0),
    )
    assert by_model["model_8"].rung == 2
    assert by_model["model_8"].validation_interval == (11.0, 31.0)
    assert by_model["model_1"].rung == 1
    assert by_model["model_1"].validation_interval == (-6.0, 14.0)


def test_first_rung_plan_spends_only_what_it_can_after_including_defaults() -> None:
    models = {"linear_svm": "linear", "ols": "linear"}
    choices = {"linear_svm": {"predictors": "pruned"}, "ols": {"predictors": "full"}}

    def price(model: str, settings: dict) -> int:
        return 7 if model == "linear_svm" else 3

    plan = partial(halving.candidates_of, models, choices, fit_cost=price, seed=29)
    mandatory = plan(allowance=0)
    assert {candidate.model: candidate.settings for candidate in mandatory} == {
        "linear_svm": {"C": 1.0}, "ols": {},
    }
    assert len(mandatory) == 2

    admitted = plan(allowance=61)
    assert admitted == plan(allowance=61)
    assert len(plan(allowance=66)) == 10
    assert sum(price(candidate.model, candidate.settings) for candidate in admitted) == 59
    svm_settings = [candidate.settings["C"] for candidate in admitted
                    if candidate.model == "linear_svm"]
    assert len(set(svm_settings)) == len(svm_settings) == 8
    assert 1.0 in svm_settings
    assert all(0.01 <= setting <= 100 for setting in svm_settings)
    assert all(candidate.stage_choices == choices[candidate.model] for candidate in admitted)
    other_seed_settings = {candidate.settings["C"] for candidate in plan(allowance=61, seed=30)
                           if candidate.model == "linear_svm"}
    assert set(svm_settings) != other_seed_settings


@pytest.mark.parametrize(("low", "high", "lower_share", "upper_share"), [
    pytest.param(1.0, 9.999, 0.25, 0.42, id="below-tenfold"),
    pytest.param(1.0, 10.0, 0.52, 0.68, id="exactly-tenfold"),
    pytest.param(0.0, 10.0, 0.32, 0.48, id="zero-lower-bound"),
])
def test_setting_draws_use_log_scale_only_for_positive_ranges_at_least_tenfold(
    monkeypatch: pytest.MonkeyPatch, low: float, high: float,
    lower_share: float, upper_share: float,
) -> None:
    setting = replace(SETTINGS["linear_svm"]["C"], low=low, high=high)
    monkeypatch.setitem(SETTINGS, "linear_svm", {"C": setting})

    planned = halving.candidates_of({"linear_svm": "linear"}, {}, allowance=512,
                                    fit_cost=lambda model, settings: 1, seed=29)

    values = {candidate.settings["C"] for candidate in planned}
    assert len(values) == 512
    assert setting.default in values
    assert all(low <= value <= high for value in values)
    # For [1, 10], ordinary draws put a third at or below 4, while log draws put about
    # six tenths there. The ordinary [0, 10] range puts two fifths there.
    values.remove(setting.default)
    low_share = sum(value <= 4 for value in values) / len(values)
    assert lower_share < low_share < upper_share


def test_integral_vetted_settings_stay_in_range_when_budget_allows_more_variants() -> None:
    depth = SETTINGS["shallow_tree"]["depth"]
    candidates = halving.candidates_of(
        {"shallow_tree": "single tree"}, {}, allowance=100,
        fit_cost=lambda model, settings: 1, seed=9,
    )

    values = [candidate.settings["depth"] for candidate in candidates]
    assert depth.default in values
    assert len(values) > 1
    assert len(values) == len(set(values))
    assert all(isinstance(value, int) and depth.low <= value <= depth.high for value in values)


@pytest.mark.parametrize(("cap", "allowance", "default"), [
    (100, 900, 100), (103, 406, 103), (103, 900, 103), (301, 45_000, 300),
])
def test_the_kernel_draw_charges_the_capped_default_and_each_distinct_fit_once(
        cap: int, allowance: int, default: int) -> None:
    # With 600, 618 or 1,806 Training rows, every vetted rows setting reads every row.
    # At one operation per column, 406 buys the four distinct fits at 618 rows exactly.
    model = "approximate_kernel_svm"
    plan = partial(halving.candidates_of, {model: "support vector machines"}, {},
                   fit_cost=lambda model, settings: settings["components"], seed=29,
                   setting_ranges={model: {"components": (100, cap)}})
    candidates = plan(allowance=allowance)
    assert candidates == plan(allowance=allowance)
    assert candidates[0].settings["components"] == default
    columns = [candidate.settings["components"] for candidate in candidates]
    assert sorted(columns) == list(range(100, cap + 1))
    assert all(candidate.settings["gamma"] == "scale" for candidate in candidates)
    assert all(10_000 <= candidate.settings["rows"] <= 200_000 for candidate in candidates)


def test_a_capped_kernel_draw_preserves_the_other_models_settings_and_order() -> None:
    # A yes/no Target with 1,204 Training rows, no stages and a budget of 60 default fits.
    kernel = "approximate_kernel_svm"
    models = {"random_forest": "forests", kernel: "support vector machines",
              "knn": "nearest neighbours"}
    sizes = {"n_tr": 1_204, "n_v": 1_204, "n_c": 1_204, "n": 3_612, "n_tv": 2_408,
             "p": 2, "c": 2, "q": 3, "K": 2}
    allowance = 60 / (1 + 1 / 3 + 1 / 9)

    def price(model: str, settings: dict[str, int | float | str]) -> float:
        default = costs.model_cost_of(model, sizes, {}).operations
        return costs.model_cost_of(model, sizes, {model: settings}).operations / default

    plan = partial(halving.candidates_of, models, {}, fit_cost=price, allowance=allowance,
                   seed=41)
    original = plan()
    assert plan(setting_ranges={kernel: {"components": (100, 1_000)}}) == original
    capped = plan(setting_ranges={kernel: {"components": (100, 200)}})
    assert [fit.model for fit in capped] == [fit.model for fit in original]
    assert [fit for fit in capped if fit.model != kernel] == [
        fit for fit in original if fit.model != kernel]
    counts = [fit.settings["components"] for fit in capped if fit.model == kernel]
    assert counts[0] == 200
    assert len(counts) == len(set(counts))
    assert all(100 <= count <= 200 for count in counts)
    assert sum(price(fit.model, fit.settings) for fit in capped) <= allowance


def one_operation(model: str, settings: dict[str, int | float | str]) -> float:
    return 1


def test_a_mixed_search_draws_replacement_kernel_columns_on_a_separate_stream() -> None:
    kernel = "approximate_kernel_svm"
    models = {kernel: "support vector machines", "linear_svm": "linear"}

    plan = partial(halving.candidates_of, stage_choices={}, fit_cost=one_operation, seed=41,
                   setting_ranges={kernel: {"components": (100, 200)}})
    mixed = plan(models, allowance=12)
    alone = plan({kernel: models[kernel]}, allowance=6)
    assert mixed == plan(models, allowance=12)
    assert [fit for fit in mixed if fit.model != kernel] == [
        fit for fit in plan(models, allowance=12, setting_ranges={}) if fit.model != kernel]
    replacements = [fit.settings for fit in mixed if fit.model == kernel]
    assert len(replacements) == len(alone) == 6
    assert replacements != [fit.settings for fit in alone]


@pytest.mark.scaling
@pytest.mark.slow
def test_mixed_kernel_planning_scales_with_the_number_of_candidates() -> None:
    # At one operation per fit, only the candidate count changes. A 4,500-row
    # class Target leaves 651 column counts to choose from.
    kernel = "approximate_kernel_svm"
    models = {kernel: "support vector machines", "linear_svm": "linear"}
    plan = partial(halving.candidates_of, models, {}, fit_cost=one_operation, seed=41,
                   setting_ranges={kernel: {"components": (100, 750)}})

    def job_at(count: int) -> Callable[[], list[halving.HalvingCandidate]]:
        return partial(plan, allowance=count)

    counts = (64, 128)
    for count in counts:
        planned = job_at(count)()
        assert len(planned) == count
        assert sum(fit.model == kernel for fit in planned) == count // 2
    scaling.check_time_scales(job_at, counts)
    # The returned list keeps one settings record per candidate. Bound the
    # extra storage for each record and the draw's bookkeeping together.
    small, large = (scaling._peak_bytes_of(job_at(count)) for count in counts)
    print(f"Planning peak at {counts}: {small} to {large} bytes")
    assert large - small <= 2_048 * (counts[1] - counts[0])


class FitInterrupted(KeyboardInterrupt):
    """Stop before the in-progress fit returns any evidence."""


def test_resuming_keeps_finished_fits_and_their_charges(tmp_path: Path) -> None:
    training, validation, units = study_rows(80_000, 60_000)
    attempts: list[tuple[str, int]] = []

    def run(folder: Path, *, stop: bool = False, input_fingerprint: str = "original",
            allowance: int = 1_300_000) -> list[SearchCandidate]:
        def fit(model: str, choices: dict, settings: dict, train: np.ndarray,
                valid: np.ndarray) -> tuple[float, tuple[float, float]]:
            if stop and len(attempts) == 10:
                raise FitInterrupted
            attempts.append((model, len(train)))
            loss = float(PLANTED_LOSSES[int(model.removeprefix("model_"))])
            return loss, (loss - 1, loss + 1)

        return halving.run_halving(planted_candidates(9), training, validation, units=units,
                                   fit=fit, fit_cost=row_cost, allowance=allowance,
                                   run_folder=folder, input_fingerprint=input_fingerprint,
                                   checkpoint_scope="planted Target", seed=20)

    # The first two rungs cost 1,050,000 operations. The winner's final fit costs 140,000.
    expected = run(tmp_path / "fresh")
    uninterrupted = attempts.copy()
    attempts.clear()
    stopped = tmp_path / "stopped"
    checkpoints.write_checkpoint(stopped, "models", "outer", StepResult())
    with pytest.raises(FitInterrupted):
        run(stopped, stop=True, allowance=1_100_000)
    before = attempts.copy()
    attempts.clear()

    with pytest.warns(UserWarning, match=r"model_3"):
        resumed = run(stopped, allowance=1_100_000)

    assert resumed == expected
    assert Counter(before + attempts) == Counter(uninterrupted)
    assert Counter(count for _, count in attempts) == {75_000: 2, 80_000: 1}
    assert checkpoints.saved_result(stopped, "models", "outer") == StepResult()

    attempts.clear()
    with pytest.warns(UserWarning, match=r"model_3"):
        edited = run(stopped, input_fingerprint="changed model inputs", allowance=1_100_000)
    assert edited == expected
    assert Counter(attempts) == Counter(uninterrupted)


def test_a_real_fit_on_small_parts_can_be_replayed(tmp_path: Path) -> None:
    training, validation, units = study_rows(48, 18)
    values = np.linspace(-2, 2, len(units))
    target = 2 * values + np.sin(values)
    design = np.column_stack((np.ones_like(values), values))
    fitted = []

    def fit(model: str, choices: dict, settings: dict, train: np.ndarray,
            valid: np.ndarray) -> tuple[float, tuple[float, float]]:
        np.testing.assert_array_equal(train, training)
        np.testing.assert_array_equal(valid, validation)
        coefficients, *_ = np.linalg.lstsq(design[train], target[train], rcond=None)
        losses = np.square(target[valid] - design[valid] @ coefficients)
        score = float(losses.mean())
        fitted.append(score)
        return score, (float(losses.min()), float(losses.max()))

    run = partial(halving.run_halving, planted_candidates(1), training, validation, units=units,
                  fit=fit, fit_cost=row_cost, allowance=1_000, run_folder=tmp_path,
                  input_fingerprint="planted linear design with a nonlinear residual")
    original, = run()
    assert original.rung == 3
    assert original.validation_score == pytest.approx(fitted[-1])
    low, high = original.validation_interval
    assert 0 < low < original.validation_score < high
    fitted.clear()
    assert run() == [original]
    assert not fitted


def test_two_settings_of_one_model_keep_separate_fits_and_checkpoints(tmp_path: Path) -> None:
    training, validation, units = study_rows(48, 18)
    candidate = halving.HalvingCandidate(model="shallow_tree", family="single tree",
                                        stage_choices={}, settings={"depth": 3})
    deeper = replace(candidate, settings={"depth": 4})
    fitted = []

    def fit(model: str, choices: dict, settings: dict, train: np.ndarray,
            valid: np.ndarray) -> tuple[float, tuple[float, float]]:
        depth = settings["depth"]
        fitted.append(depth)
        return float(5 - depth), (0.0, 3.0)

    run = partial(halving.run_halving, [candidate, deeper], training, validation, units=units,
                  fit=fit, fit_cost=row_cost, allowance=1_000, run_folder=tmp_path,
                  input_fingerprint="one tree model at two depths")
    results = run()

    assert Counter(fitted) == {3: 1, 4: 3}
    assert {record.settings["depth"]: record.rung for record in results} == {3: 1, 4: 3}
    fitted.clear()
    assert run() == results
    assert not fitted


@pytest.mark.parametrize("refused", [True, False])
def test_only_a_refusal_disqualifies_an_earlier_score_on_fit_and_replay(
        tmp_path: Path, refused: bool) -> None:
    training, validation, units = study_rows(48, 18)
    tree = halving.HalvingCandidate(model="shallow_tree", family="single tree",
                                    stage_choices={}, settings={"depth": 3})
    other = replace(tree, settings={"depth": 4})
    attempts = []

    def fit(model: str, choices: dict, settings: dict, train: np.ndarray,
            valid: np.ndarray) -> tuple[float, tuple[float, float]] | ScoreRefusal | None:
        depth = settings["depth"]
        attempts.append(depth)
        if len(attempts) == 3:
            return ScoreRefusal(reason="Missing chances") if refused else None
        return float(depth), (2.0, 5.0)

    run = partial(halving.run_halving, [tree, other], training, validation, units=units,
                  fit=fit, fit_cost=row_cost, allowance=1_000, run_folder=tmp_path)
    warning = "round 2.*Missing chances" if refused else "round 2"
    expected = [other.settings] if refused else [tree.settings, other.settings]
    for _ in range(2):
        with pytest.warns(UserWarning, match=warning) as messages:
            eligible = run()
        if refused:
            assert "earlier score" in str(messages[0].message)
        assert attempts == [3, 4, 3]
        assert [item.settings for item in eligible] == expected


@pytest.mark.parametrize("changed", ["settings", "training", "validation", "seed", "scope"])
def test_only_matching_fit_inputs_reuse_checkpoint_results(
    tmp_path: Path, changed: str,
) -> None:
    training, validation, units = study_rows(48, 18)
    candidate = halving.HalvingCandidate(model="shallow_tree", family="single tree",
                                        stage_choices={}, settings={"depth": 3})
    scores: list[float] = []

    def fit(model: str, choices: dict, settings: dict, train: np.ndarray,
            valid: np.ndarray) -> tuple[float, tuple[float, float]]:
        score = float(settings["depth"] + train.sum() + valid.sum())
        scores.append(score)
        return score, (score - 1, score + 1)

    def run(models: list[halving.HalvingCandidate], train: np.ndarray, valid: np.ndarray, *,
            seed: int = 19, scope: str = "red") -> list[SearchCandidate]:
        return halving.run_halving(models, train, valid, units=units, seed=seed, fit=fit,
                                   fit_cost=row_cost, allowance=1_000, run_folder=tmp_path,
                                   input_fingerprint="fixed data version",
                                   checkpoint_scope=scope)

    original, = run([candidate], training, validation)
    scores.clear()
    assert run([candidate], training, validation) == [original]
    assert not scores

    options = {}
    if changed == "settings":
        candidate = replace(candidate, settings={"depth": 4})
    elif changed == "training":
        training = training[1:]
    elif changed == "validation":
        validation = validation[1:]
    elif changed == "seed":
        options["seed"] = 20
    else:
        options["scope"] = "blue"

    updated, = run([candidate], training, validation, **options)
    assert len(scores) == 3
    assert updated.validation_score == scores[-1]
    assert updated.settings == candidate.settings


def controlled_halving(training_n: int, count: int) -> partial:
    """Baseline with two rows per Unit, fresh halving, no ML solver or Checkpoint I/O."""
    training, validation, units = study_rows(training_n, training_n // 2)

    def fit(model: str, choices: dict, settings: dict, train: np.ndarray,
            valid: np.ndarray) -> tuple[float, tuple[float, float]]:
        loss = float(model.removeprefix("model_"))
        width = float(np.sqrt(train).mean() + np.sqrt(valid).mean())
        return loss, (loss - width, loss + width)

    return partial(halving.run_halving, planted_candidates(count), training, validation,
                   units=units, fit=fit, fit_cost=row_cost, allowance=100_000_000, seed=17)


@pytest.mark.parametrize(("rows", "count", "expected"), [
    (125_000, 9, {(25_000, 50_000): 9, (75_000, 50_000): 3, (125_000, 62_500): 1}),
    (250_000, 9, {(25_000, 50_000): 9, (75_000, 50_000): 3, (200_000, 125_000): 1}),
    (250_000, 18, {(25_000, 50_000): 18, (75_000, 50_000): 6, (200_000, 125_000): 2}),
])
def test_candidate_and_row_growth_only_change_the_named_fit_work(
    rows: int, count: int, expected: dict[tuple[int, int], int],
) -> None:
    work: Counter[tuple[int, int]] = Counter()

    def fit(model: str, choices: dict, settings: dict, train: np.ndarray,
            valid: np.ndarray) -> tuple[float, tuple[float, float]]:
        work[len(train), len(valid)] += 1
        loss = float(model.removeprefix("model_"))
        return loss, (loss - 1, loss + 1)

    controlled_halving(rows, count)(fit=fit)

    assert work == expected


@pytest.mark.scaling
@pytest.mark.slow
def test_halving_runtime_grows_with_rows_below_and_past_the_final_cap() -> None:
    scaling.check_time_scales(partial(controlled_halving, count=9), (125_000, 250_000))


@pytest.mark.scaling
@pytest.mark.slow
def test_halving_runtime_grows_with_candidates_and_row_memory_stays_flat() -> None:
    job_at = partial(controlled_halving, 250_000)
    scaling.check_time_scales(job_at, (9, 18))
    scaling.check_peak_flat(job_at, (9, 18))


def test_expensive_default_leaves_room_for_cheaper_vetted_settings() -> None:
    def cost(model: str, settings: dict[str, int | float | str]) -> float:
        return float(settings["depth"])

    planned = halving.candidates_of({"shallow_tree": "single tree"}, {}, fit_cost=cost,
                                    allowance=5, seed=29)

    assert [candidate.settings["depth"] for candidate in planned] == [3, 2]


def test_resume_charges_finished_fits_without_repricing(tmp_path: Path) -> None:
    training, validation, _ = study_rows(80_000, 60_000)
    priced: list[int] = []
    fitted: list[int] = []

    def fit(model: str, choices: dict, settings: dict, train: np.ndarray,
            valid: np.ndarray) -> tuple[float, tuple[float, float]]:
        fitted.append(len(train))
        if len(train) == 75_000 and fitted.count(75_000) == 1:
            raise FitInterrupted
        return 1.0, (0.0, 2.0)

    def cost(model: str, settings: dict, training_n: int, validation_n: int) -> int:
        priced.append(training_n)
        return training_n + validation_n

    run = partial(halving.run_halving, planted_candidates(1), training, validation, fit=fit,
                  fit_cost=cost, allowance=300_000, run_folder=tmp_path)
    with pytest.raises(FitInterrupted):
        run()

    priced.clear()
    with pytest.warns(UserWarning, match=r"model_0 on 80,000 Training rows.*100,000 left"):
        run()

    assert priced == [75_000, 80_000]
    assert fitted == [25_000, 75_000, 75_000, 80_000]


def test_oversized_unit_leaves_a_whole_unit_in_the_first_round() -> None:
    training = np.arange(30_000)
    validation = np.arange(30_000, 30_010)
    units = np.zeros(30_010, dtype=np.int64)
    units[29_999:] = 1
    fitted: list[np.ndarray] = []

    def fit(model: str, choices: dict, settings: dict, train: np.ndarray,
            valid: np.ndarray) -> tuple[float, tuple[float, float]]:
        fitted.append(train.copy())
        return 1.0, (0.0, 2.0)

    halving.run_halving(planted_candidates(1), training, validation, units=units, fit=fit,
                        fit_cost=row_cost, allowance=100_000)

    np.testing.assert_array_equal(fitted[0], [29_999])
    np.testing.assert_array_equal(fitted[1], training)
    np.testing.assert_array_equal(fitted[2], training)


def test_units_skipped_at_one_limit_can_join_later_and_rows_are_shared() -> None:
    training = np.arange(330_002)
    validation = np.arange(330_002, 330_010)
    units = np.repeat([0, 1, 2, 3], [2, 300_000, 30_000, 8])
    fitted: list[tuple[np.ndarray, np.ndarray]] = []

    def fit(model: str, choices: dict, settings: dict, train: np.ndarray,
            valid: np.ndarray) -> tuple[float, tuple[float, float]]:
        assert not train.flags.writeable
        assert not valid.flags.writeable
        fitted.append((train, valid))
        return float(model.removeprefix("model_")), (0.0, 2.0)

    halving.run_halving(planted_candidates(2), training, validation, units=units,
                        fit=fit, fit_cost=row_cost, allowance=200_000, seed=9)

    first, repeat, second, third = fitted
    assert all(left is right for left, right in zip(first, repeat, strict=True))
    assert first[1] is second[1] is third[1]
    assert training.flags.writeable and validation.flags.writeable
    np.testing.assert_array_equal(first[0], [0, 1])
    grown = np.r_[training[:2], training[300_002:]]
    np.testing.assert_array_equal(second[0], grown)
    np.testing.assert_array_equal(third[0], grown)


def test_seeded_variants_fill_a_narrow_affordable_interval() -> None:
    def cost(model: str, settings: dict[str, int | float | str]) -> int:
        return 1 if settings["C"] <= 0.01001 else 999

    plan = partial(halving.candidates_of, {"linear_svm": "linear"}, {},
                   fit_cost=cost, allowance=1_002)
    planned = [candidate.settings["C"] for candidate in plan(seed=17)]
    assert planned[0] == 1.0
    assert len(set(planned)) == 4
    assert all(0.01 <= value <= 0.01001 for value in planned[1:])
    assert planned != [candidate.settings["C"] for candidate in plan(seed=18)]


def test_invalid_default_cost_keeps_defaults_without_admitting_extras() -> None:
    with pytest.warns(UserWarning, match=r"default for linear_svm.*no valid"):
        plan = halving.candidates_of({"linear_svm": "linear", "ols": "linear"}, {},
                                     fit_cost=lambda model, settings: np.nan, allowance=50)
    assert [candidate.settings for candidate in plan] == [{"C": 1.0}, {}]


def test_invalid_charge_never_adds_to_the_allowance_on_fit_or_replay(tmp_path: Path) -> None:
    training, validation, _ = study_rows(80_000, 60_000)
    attempts: list[int] = []

    def fit(model: str, choices: dict, settings: dict, train: np.ndarray,
            valid: np.ndarray) -> tuple[float, tuple[float, float]]:
        attempts.append(len(train))
        return 1.0, (0.0, 2.0)

    def cost(model: str, settings: dict, training_n: int, validation_n: int) -> int:
        return -1 if training_n == 25_000 else 1

    run = partial(halving.run_halving, planted_candidates(1), training, validation, fit=fit,
                  fit_cost=cost, allowance=10, run_folder=tmp_path)
    for _ in range(2):
        with pytest.warns(UserWarning) as warnings:
            winner, = run()
        messages = [str(item.message) for item in warnings]
        assert "no valid stated operation cost" in messages[0]
        assert all("0 left" in message for message in messages[1:])
        assert len(messages) == 3 and winner.rung == 3
    assert attempts == [25_000, 75_000, 80_000]


def test_unscored_fit_preserves_its_configuration_and_charge(tmp_path: Path) -> None:
    training, validation, units = study_rows(48, 18)
    candidate = halving.HalvingCandidate(model="shallow_tree", family="single tree",
                                        stage_choices={}, settings={"depth": 3})
    other = replace(candidate, settings={"depth": 4})
    attempts: list[int] = []

    def fit(model: str, choices: dict, settings: dict, train: np.ndarray,
            valid: np.ndarray) -> tuple[float, tuple[float, float]]:
        depth = settings["depth"]
        attempts.append(depth)
        if depth == 3:
            return 0.0, (2.0, 1.0)
        return 1.0, (0.0, 2.0)

    run = partial(halving.run_halving, [candidate, other], training, validation, units=units,
                  fit=fit, fit_cost=row_cost, allowance=1_000, run_folder=tmp_path)
    warning = r"shallow_tree \(depth=3\).*round 1.*66 stated operations"
    with pytest.warns(UserWarning, match=warning):
        winner, = run()
    assert winner.settings == {"depth": 4} and winner.rung == 3
    assert attempts == [3, 4, 4, 4]
    with pytest.warns(UserWarning, match=warning):
        assert run() == [winner]
    assert attempts == [3, 4, 4, 4]


@pytest.mark.parametrize("changed", ["unit map", "stage choice", "outer fingerprint"])
def test_checkpoint_reuses_only_the_current_candidate_inputs(tmp_path: Path, changed: str
                                                            ) -> None:
    training, validation, units = study_rows(48, 18)
    attempts: list[float] = []
    candidate, = planted_candidates(1)

    def fit(model: str, choices: dict, settings: dict, train: np.ndarray,
            valid: np.ndarray) -> tuple[float, tuple[float, float]]:
        score = len(attempts) + 0.5
        attempts.append(score)
        return score, (score - 0.1, score + 0.1)

    run = partial(halving.run_halving, training=training, validation=validation, fit=fit,
                  fit_cost=row_cost, allowance=1_000, run_folder=tmp_path)
    original = run([candidate], units=units, input_fingerprint="earlier")
    assert run([candidate], units=units, input_fingerprint="earlier") == original
    assert len(attempts) == 3
    fingerprint = "earlier"
    if changed == "unit map":
        units[0] = units[1]
    elif changed == "stage choice":
        candidate = replace(candidate, stage_choices={"predictors": "full"})
    else:
        fingerprint = "changed outer"
    updated = run([candidate], units=units, input_fingerprint=fingerprint)
    assert updated != original and len(attempts) == 6


@pytest.mark.scaling
@pytest.mark.slow
@pytest.mark.parametrize("rows_per_unit", [1, 10])
def test_sampling_growth_with_fixed_validation_and_unit_sizes(rows_per_unit: int) -> None:
    def at(training_n: int) -> partial:
        training = np.arange(training_n)
        validation = np.arange(training_n, training_n + 60_000)
        units = np.arange(training_n + 60_000) // rows_per_unit

        def fit(model: str, choices: dict, settings: dict, train: np.ndarray,
                valid: np.ndarray) -> tuple[float, tuple[float, float]]:
            assert len(train) in FIT_COUNTS
            assert len(valid) == (60_000 if len(train) == 200_000 else 50_000)
            loss = float(model.removeprefix("model_"))
            return loss, (loss - 1, loss + 1)

        return partial(halving.run_halving, planted_candidates(9), training, validation,
                       units=units, fit=fit, fit_cost=row_cost, allowance=10_000_000, seed=17)

    scaling.check_time_scales(at, (250_000, 500_000))
