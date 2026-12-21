"""The guided search with deterministic fits and no feature modules."""

from __future__ import annotations

import ast
import warnings
from collections import Counter
from dataclasses import replace
from functools import partial
from pathlib import Path

import numpy as np
import pytest

from eda_helper import checkpoints, search
from eda_helper.records import SearchCandidate, SearchStageResult, StageTrial, StepResult
from tests.toolbox import scaling

STAGES = ["missing_values", "rote_features", "interactions", "predictors", "class_balance"]
OPTIONS = {
    "class_balance": ["none", "weights"],
    "predictors": ["full", "pruned", "elastic_net"],
    "interactions": ["none", "top_10", "top_25"],
    "rote_features": ["off", "on"],
    "missing_values": ["median", "mean"],
}
STRAIGHT_CHOICES = {
    "missing_values": "mean",
    "rote_features": "off",
    "interactions": "top_10",
    "predictors": "pruned",
    "class_balance": "none",
}
TREE_CHOICES = {
    "missing_values": "median",
    "rote_features": "on",
    "interactions": "none",
    "predictors": "full",
    "class_balance": "weights",
}
MODELS = {"logit": "generalized linear", "random_forest": "forests"}
FIT_TRAINING = np.arange(100)
FIT_VALIDATION = np.arange(80) + 100
SCORES = {
    "logit": {"none": 2.0, "weights": 5.0, "full": 4.0, "pruned": 1.0, "elastic_net": 9.0,
              "top_10": 1.0, "top_25": 8.0, "off": 0.0, "on": 3.0, "median": 7.0, "mean": 3.0},
    "gradient_boosting": {"none": 1.0, "weights": 0.0, "full": 0.0, "pruned": 4.0,
                          "elastic_net": 9.0, "top_10": 6.0, "top_25": 5.0, "off": 7.0,
                          "on": 4.0, "median": 1.0, "mean": 3.0},
}


def candidate(model: str, family: str, choices: dict[str, str],
              score: float) -> SearchCandidate:
    return SearchCandidate(model=model, family=family, stage_choices=choices, settings={},
                           rung=3, validation_score=score,
                           validation_interval=(score - 0.2, score + 0.2))


def planted_score(stage: str, stand_in: str, choices: dict[str, str],
                  settings: dict[str, int], training: np.ndarray, validation: np.ndarray
                  ) -> tuple[float, tuple[float, float]]:
    expected = STRAIGHT_CHOICES if stand_in == "logit" else TREE_CHOICES
    before = STAGES[:STAGES.index(stage)]
    assert {name: choices[name] for name in before} == {name: expected[name] for name in before}
    assert set(choices) == {*before, stage}
    assert settings == ({"trees": 100, "depth": 6} if stand_in == "gradient_boosting" else {})
    np.testing.assert_array_equal(training, FIT_TRAINING)
    np.testing.assert_array_equal(validation, FIT_VALIDATION)
    score = SCORES[stand_in][choices[stage]]
    return score, (score - 0.25, score + 0.25)


def test_stand_ins_freeze_their_own_choices_in_order_before_halving() -> None:
    attempts: list[tuple[str, str, str]] = []

    def fit(stage: str, stand_in: str, choices: dict[str, str], settings: dict[str, int],
            training: np.ndarray, validation: np.ndarray) -> tuple[float, tuple[float, float]]:
        attempts.append((stage, stand_in, choices[stage]))
        return planted_score(stage, stand_in, choices, settings, training, validation)

    def halve(choices: dict[str, dict[str, str]]) -> list[SearchCandidate]:
        expected_order = (["missing_values"] * 4 + ["rote_features"] * 4 + ["interactions"] * 6
                          + ["predictors"] * 6 + ["class_balance"] * 4)
        assert [stage for stage, _, _ in attempts] == expected_order
        assert choices == {"logit": STRAIGHT_CHOICES, "random_forest": TREE_CHOICES}
        return [candidate("logit", "generalized linear", choices["logit"], 0.4)]

    stages, candidates = search.run_search(
        "boolean", OPTIONS, FIT_TRAINING, FIT_VALIDATION, models=MODELS, fit_stage=fit,
        halve=halve)

    assert len(attempts) == 24
    assert len(set(attempts)) == 24
    assert [stage.stage for stage in stages] == STAGES
    for result in stages:
        assert result.options == OPTIONS[result.stage]
        assert result.choices == {"logit": STRAIGHT_CHOICES[result.stage],
                                  "gradient_boosting": TREE_CHOICES[result.stage]}
    assert StageTrial(option="median", stand_in="logit", validation_score=7.0,
                      validation_interval=(6.75, 7.25)) in stages[0].trials
    assert candidates == [candidate("logit", "generalized linear", STRAIGHT_CHOICES, 0.4)]


@pytest.mark.parametrize(("target_type", "explanatory_model"),
                         [("numeric", "ols"), ("integer", "poisson"), ("boolean", "logit"),
                          ("categorical", "multinomial_logit"), ("ordinal", "ordered_logit")])
def test_the_straight_line_stand_in_matches_the_target_type(
    target_type: str, explanatory_model: str,
) -> None:
    fitted: list[str] = []

    def fit(stage: str, stand_in: str, choices: dict[str, str], settings: dict[str, int],
            training: np.ndarray, validation: np.ndarray) -> tuple[float, tuple[float, float]]:
        fitted.append(stand_in)
        return 1.0, (0.5, 1.5)

    search.run_search(target_type, {"missing_values": ["mean"]}, FIT_TRAINING, FIT_VALIDATION,
                      models={"knn": "neighbours"}, fit_stage=fit, halve=no_candidates)

    assert [model for model in fitted if model != "gradient_boosting"] == [explanatory_model]


def no_candidates(choices: dict[str, dict[str, str]]) -> list[SearchCandidate]:
    return []


def test_a_pinned_model_is_fitted_once_at_its_choices_and_skips_every_stage() -> None:
    pinned_choices = {"missing_values": "median", "rote_features": "off",
                      "interactions": "top_25", "predictors": "pruned",
                      "class_balance": "weights"}
    fitted: list[SearchCandidate] = []

    def should_skip(*args: object) -> None:
        pytest.fail(f"A pinned model reached a search stage with {args!r}.")

    def fit_pin(model: str, family: str, choices: dict[str, str]) -> SearchCandidate:
        assert (model, family, choices) == ("logit", "generalized linear", pinned_choices)
        fitted.append(candidate(model, family, choices, 0.5))
        return fitted[-1]

    stages, candidates = search.run_search(
        "boolean", OPTIONS, FIT_TRAINING, FIT_VALIDATION,
        models={"logit": "generalized linear"}, fit_stage=should_skip, halve=should_skip,
        check_runner_up=should_skip, pinned={"logit": pinned_choices}, fit_pinned=fit_pin)

    assert stages == []
    assert len(fitted) == 1
    assert candidates == fitted


def test_a_pinned_model_stays_out_of_halving_and_runner_up_checks_during_a_search() -> None:
    pinned_choices = {**STRAIGHT_CHOICES, "interactions": "top_25"}
    pinned_fits: list[str] = []
    runner_up_fits: list[str] = []

    def halve(choices: dict[str, dict[str, str]]) -> list[SearchCandidate]:
        assert choices == {"random_forest": TREE_CHOICES}
        return [candidate("random_forest", "forests", choices["random_forest"], 0.5)]

    def fit_pin(model: str, family: str, choices: dict[str, str]) -> SearchCandidate:
        assert choices == pinned_choices
        pinned_fits.append(model)
        return candidate(model, family, choices, 0.2)

    def check(baseline: SearchCandidate, alternative: dict[str, str]
              ) -> tuple[SearchCandidate, tuple[float, float]]:
        runner_up_fits.append(baseline.model)
        return replace(baseline, stage_choices=alternative), (-0.5, 0.5)

    _, candidates = search.run_search(
        "boolean", OPTIONS, FIT_TRAINING, FIT_VALIDATION, models=MODELS,
        fit_stage=planted_score, halve=halve, check_runner_up=check,
        pinned={"logit": pinned_choices}, fit_pinned=fit_pin,
    )

    assert pinned_fits == ["logit"]
    assert runner_up_fits == ["random_forest", "random_forest"]
    assert {item.model: item.stage_choices for item in candidates} == {
        "logit": pinned_choices, "random_forest": TREE_CHOICES,
    }


def test_only_three_winners_try_each_runner_up_once_and_keep_only_a_paired_gain() -> None:
    models = {**MODELS, "qda": "discriminant and Bayes",
              "linear_svm": "support vector machines"}
    winners: list[SearchCandidate] = []
    tried: list[tuple[str, dict[str, str]]] = []

    def halve(choices: dict[str, dict[str, str]]) -> list[SearchCandidate]:
        for model, family in models.items():
            winners.append(candidate(model, family, choices[model], float(len(winners) + 1)))
        return winners.copy()

    def check(baseline: SearchCandidate, alternative: dict[str, str]
              ) -> tuple[SearchCandidate, tuple[float, float]]:
        tried.append((baseline.model, alternative.copy()))
        trial = replace(baseline, stage_choices=alternative,
                        validation_score=baseline.validation_score - 0.5,
                        validation_interval=(0.0, 10.0))
        if baseline.stage_choices["interactions"] != alternative["interactions"]:
            return trial, (0.0, 1.0)
        if baseline.model == "qda":
            return trial, (-0.2, -0.1)
        return trial, (0.1, 0.9)

    stages, candidates = search.run_search(
        "boolean", OPTIONS, FIT_TRAINING, FIT_VALIDATION, models=models,
        fit_stage=planted_score, halve=halve, check_runner_up=check)

    expected = [
        ("logit", {**STRAIGHT_CHOICES, "interactions": "none"}),
        ("logit", {**STRAIGHT_CHOICES, "predictors": "full"}),
        ("random_forest", {**TREE_CHOICES, "interactions": "top_25"}),
        ("random_forest", {**TREE_CHOICES, "predictors": "pruned"}),
        ("qda", {**STRAIGHT_CHOICES, "interactions": "none"}),
        ("qda", {**STRAIGHT_CHOICES, "predictors": "full"}),
    ]
    assert len(tried) == 6
    assert all(attempt in tried for attempt in expected)
    by_model = {item.model: item for item in candidates}
    assert by_model["logit"] == replace(winners[0], stage_choices=expected[1][1],
                                        validation_score=0.5, validation_interval=(0.0, 10.0))
    assert by_model["random_forest"] == replace(winners[1], stage_choices=expected[3][1],
                                                validation_score=1.5,
                                                validation_interval=(0.0, 10.0))
    assert by_model["qda"] == winners[2]
    assert by_model["linear_svm"] == winners[3]
    assert stages[3].choices == {"logit": "pruned", "gradient_boosting": "full"}


class SearchInterrupted(KeyboardInterrupt):
    """The next fit was interrupted before it could return a score."""


def work_in_stages(folder: Path, attempts: list[tuple[str, str, str]], *,
                   stop: tuple[str, int] | None = None,
                   stage_inputs: dict[str, object] | None = None
                   ) -> tuple[list[SearchStageResult], list[SearchCandidate]]:
    def fit(stage: str, stand_in: str, choices: dict[str, str], settings: dict[str, int],
            training: np.ndarray, validation: np.ndarray) -> tuple[float, tuple[float, float]]:
        if stop is not None and stage == stop[0]:
            finished = sum(previous == stage for previous, _, _ in attempts)
            if finished == stop[1]:
                raise SearchInterrupted
        attempts.append((stage, stand_in, choices[stage]))
        return planted_score(stage, stand_in, choices, settings, training, validation)

    return search.run_search(
        "boolean", OPTIONS, FIT_TRAINING, FIT_VALIDATION, models=MODELS, fit_stage=fit,
        halve=no_candidates, run_folder=folder, input_fingerprint="this target and split",
        stage_inputs=stage_inputs,
    )


@pytest.mark.parametrize("finished_in_predictors", [0, 1])
def test_resume_keeps_completed_fits_even_inside_the_unfinished_stage(
    tmp_path: Path, finished_in_predictors: int,
) -> None:
    uninterrupted: list[tuple[str, str, str]] = []
    expected = work_in_stages(tmp_path / "uninterrupted", uninterrupted)
    stopped = tmp_path / "stopped"
    checkpoints.write_checkpoint(stopped, "models", "outer", StepResult())
    before: list[tuple[str, str, str]] = []
    with pytest.raises(SearchInterrupted):
        work_in_stages(stopped, before, stop=("predictors", finished_in_predictors))

    after: list[tuple[str, str, str]] = []
    resumed = work_in_stages(stopped, after)

    assert resumed == expected
    assert [stage for stage, _, _ in before].count("predictors") == finished_in_predictors
    assert {stage for stage, _, _ in after} == {"predictors", "class_balance"}
    assert Counter(before + after) == Counter(uninterrupted)
    assert checkpoints.saved_result(stopped, "models", "outer") == StepResult()


def test_editing_a_run_file_entry_restarts_the_stage_it_feeds_and_later_stages(
    tmp_path: Path,
) -> None:
    before: list[tuple[str, str, str]] = []
    work_in_stages(tmp_path, before, stage_inputs={"interactions": {"max_order": 2}})

    after: list[tuple[str, str, str]] = []
    edit = {"interactions": {"max_order": 3}}
    edited = work_in_stages(tmp_path, after, stage_inputs=edit)
    fresh = work_in_stages(tmp_path / "fresh", [], stage_inputs=edit)

    assert edited == fresh
    assert after == [trial for trial in before if trial[0] in STAGES[2:]]


def test_search_does_not_import_feature_modules_or_its_workflow_wiring() -> None:
    feature_modules = {
        "augmentation", "bayesian_network", "encodings", "features", "group_features",
        "graphical_models", "halving", "interactions", "missing_data", "reduction",
        "steps_explore", "steps_explore_confirmation", "steps_explore_control_charts",
        "steps_explore_dataset", "steps_explore_distributions", "steps_explore_drift",
        "steps_explore_features", "steps_explore_grid", "steps_explore_interactions",
        "steps_explore_model_rows", "steps_explore_models", "steps_explore_pruning",
        "steps_explore_run_plan", "steps_explore_segments",
    }
    path = Path(search.__file__)
    tree = ast.parse(path.read_text(encoding="utf-8"))
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.module:
                imported.add(node.module.split(".")[-1])
            if node.module is None or node.module == "eda_helper":
                imported.update(alias.name for alias in node.names)
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[-1] for alias in node.names)
    assert imported.isdisjoint(feature_modules)


def controlled_fit(stage: str, stand_in: str, choices: dict[str, str], settings: dict[str, int],
                   training: np.ndarray, validation: np.ndarray
                   ) -> tuple[float, tuple[float, float]]:
    # This reads every row it is passed, with no ML solver, interval resampling or disk IO.
    total = float(training.sum()) + float(validation.sum())
    return total, (total - 1.0, total + 1.0)


def controlled_search(rows: int, count: int) -> partial:
    """Baseline: one synthetic numeric stage, two stand-ins, three Training rows per
    Validation row, no Checkpoint folder and no model fitting after the stage."""
    options = {"missing_values": [str(number) for number in range(count)]}
    training = np.arange(rows)
    validation = np.arange(rows, rows + rows // 3)
    return partial(search.run_search, "numeric", options, training, validation,
                   models={"ols": "linear", "random_forest": "forests"},
                   fit_stage=controlled_fit, halve=no_candidates, seed=17)


@pytest.mark.parametrize(("rows", "count", "validation_n"), [
    (250_000, 8, 83_333), (500_000, 8, 166_666), (250_000, 16, 83_333),
])
def test_controlled_search_doubles_fit_work_only_when_the_options_double(
    rows: int, count: int, validation_n: int,
) -> None:
    reads: list[tuple[int, int]] = []
    first_sample: np.ndarray | None = None

    def fit(stage: str, stand_in: str, choices: dict[str, str], settings: dict[str, int],
            training: np.ndarray, validation: np.ndarray) -> tuple[float, tuple[float, float]]:
        nonlocal first_sample
        if first_sample is None:
            first_sample = training.copy()
        else:
            np.testing.assert_array_equal(training, first_sample)
        np.testing.assert_array_equal(validation, np.arange(rows, rows + validation_n))
        reads.append((len(training), len(validation)))
        return controlled_fit(stage, stand_in, choices, settings, training, validation)

    controlled_search(rows, count)(fit_stage=fit)

    assert reads == [(50_000, validation_n)] * (2 * count)
    assert first_sample is not None
    assert len(np.unique(first_sample)) == 50_000
    assert first_sample.min() >= 0
    assert first_sample.max() < rows


@pytest.mark.scaling
@pytest.mark.slow
def test_controlled_search_scales_with_training_and_full_validation_rows() -> None:
    scaling.check_time_scales(partial(controlled_search, count=8), scaling.ROWS)


@pytest.mark.scaling
@pytest.mark.slow
def test_controlled_search_scales_with_options_and_keeps_peak_nearly_flat() -> None:
    job_at = partial(controlled_search, 250_000)
    scaling.check_time_scales(job_at, (8, 16))
    scaling.check_peak_flat(job_at, (8, 16))


def test_an_edit_to_a_stage_without_options_still_invalidates_later_work(
    tmp_path: Path,
) -> None:
    attempts: list[str] = []

    def fit(stage: str, stand_in: str, choices: dict[str, str], settings: dict[str, int],
            training: np.ndarray, validation: np.ndarray) -> tuple[float, tuple[float, float]]:
        attempts.append(stage)
        return 1.0, (0.5, 1.5)

    job = partial(
        search.run_search, "boolean", {"missing_values": ["mean"], "predictors": ["full"]},
        FIT_TRAINING, FIT_VALIDATION, models=MODELS, fit_stage=fit, halve=no_candidates,
        run_folder=tmp_path,
    )
    before = job(stage_inputs={"interactions": {"accepted": ["a times b"]}})
    attempts.clear()
    after = job(stage_inputs={"interactions": {"accepted": ["a times c"]}})
    assert attempts == ["predictors", "predictors"]
    assert before == after


def test_a_rejected_runner_up_cannot_mutate_its_baseline_or_the_resumed_choice(
    tmp_path: Path,
) -> None:
    original = replace(candidate("logit", MODELS["logit"], STRAIGHT_CHOICES.copy(), 1.0),
                       settings={"iterations": 500})
    attempts: list[dict[str, str]] = []

    def halve(choices: dict[str, dict[str, str]]) -> list[SearchCandidate]:
        return [original]

    def check(baseline: SearchCandidate, alternative: dict[str, str]
              ) -> tuple[SearchCandidate, tuple[float, float]]:
        attempts.append(baseline.stage_choices.copy())
        baseline.stage_choices.update(alternative)
        baseline.settings["iterations"] = 1
        return replace(baseline, validation_score=0.5), (-0.5, 1.5)

    job = partial(
        search.run_search, "boolean", OPTIONS, FIT_TRAINING, FIT_VALIDATION, models=MODELS,
        fit_stage=planted_score, halve=halve, check_runner_up=check, run_folder=tmp_path,
    )
    first = job()
    assert attempts == [STRAIGHT_CHOICES, STRAIGHT_CHOICES]
    assert first[1][0].stage_choices == STRAIGHT_CHOICES
    assert first[1][0].settings == {"iterations": 500}
    attempts.clear()
    assert job() == first
    assert attempts == []


def test_resuming_keeps_late_fits_and_an_accepted_interaction_flows_to_predictors(
    tmp_path: Path,
) -> None:
    models = {**MODELS, "qda": "discriminant and Bayes"}
    pins = dict.fromkeys(("random_forest", "qda"), TREE_CHOICES)
    completed: list[str] = []
    stop_before: str | None = "predictors"

    def halve(choices: dict[str, dict[str, str]]) -> list[SearchCandidate]:
        return [candidate("logit", models["logit"], choices["logit"], 1.0)]

    def check(baseline: SearchCandidate, alternative: dict[str, str]
              ) -> tuple[SearchCandidate, tuple[float, float]]:
        stage = "interactions"
        if baseline.stage_choices["interactions"] == alternative["interactions"]:
            stage = "predictors"
        if stage == stop_before:
            raise SearchInterrupted
        if stage == "predictors":
            assert baseline.stage_choices["interactions"] == "none"
            assert alternative["interactions"] == "none"
        completed.append(stage)
        return replace(baseline, stage_choices=alternative), (0.25, 0.75)

    def fit_pin(model: str, family: str, choices: dict[str, str]) -> SearchCandidate:
        if model == stop_before:
            raise SearchInterrupted
        completed.append(model)
        return candidate(model, family, choices, 1.0)

    job = partial(
        search.run_search, "boolean", OPTIONS, FIT_TRAINING, FIT_VALIDATION, models=models,
        fit_stage=planted_score, halve=halve, check_runner_up=check, run_folder=tmp_path,
        pinned=pins, fit_pinned=fit_pin,
    )
    with pytest.raises(SearchInterrupted):
        job()
    stop_before = "qda"
    with pytest.raises(SearchInterrupted):
        job()
    stop_before = None
    _, results = job()
    assert completed == ["interactions", "predictors", "random_forest", "qda"]
    assert results[0].stage_choices == {**STRAIGHT_CHOICES, "interactions": "none",
                                       "predictors": "full"}


def test_a_changed_kernel_cap_rechecks_only_its_runner_ups(tmp_path: Path) -> None:
    kernel = "approximate_kernel_svm"
    models = {**MODELS, kernel: "support vector machines"}
    checks = []
    trials = []

    def stage(*args: object) -> tuple[float, tuple[float, float]]:
        trials.append(args[0])
        return planted_score(*args)

    def halve(choices: dict[str, dict[str, str]]) -> list[SearchCandidate]:
        return [candidate(name, family, choices[name], 1.0) for name, family in models.items()]

    def compare(baseline: SearchCandidate, alternative: dict[str, str]
                ) -> tuple[SearchCandidate, tuple[float, float]]:
        checks.append(baseline.model)
        return replace(baseline, stage_choices=alternative), (-0.2, 0.2)

    def inputs(model: str, choices: dict[str, str]) -> dict[str, int] | None:
        if model == kernel:
            assert choices["class_balance"] == "none"
            return {"components": cap}
        return None

    run = partial(search.run_search, "boolean", OPTIONS, FIT_TRAINING, FIT_VALIDATION,
                  models=models, fit_stage=stage, halve=halve, check_runner_up=compare,
                  run_folder=tmp_path)
    run()
    assert Counter(checks) == Counter(dict.fromkeys(models, 2))
    assert trials
    trials.clear()
    for cap in (200, 133):
        checks.clear()
        run(model_inputs=inputs)
        run(model_inputs=inputs)
        assert checks == [kernel, kernel], "interactions and Predictors once each"
        assert not trials


def test_checkpoint_writes_grow_with_new_fits_and_replay_writes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    write = checkpoints.write_nested_checkpoint
    writes: list[tuple[str, ...]] = []

    def measure_write(folder: Path, step: str, scope: tuple[str, ...],
                      name: tuple[str, ...], fingerprint: str,
                      result: dict[str, object]) -> None:
        write(folder, step, scope, name, fingerprint, result)
        writes.append(name)

    monkeypatch.setattr(checkpoints, "write_nested_checkpoint", measure_write)
    footprints: list[int] = []
    for count in (8, 16):
        folder = tmp_path / str(count)
        job = controlled_search(100, count)
        writes.clear()
        stages = job(run_folder=folder)
        assert len(writes) == 2 * count + 1
        assert len(set(writes)) == len(writes)
        saved = [path for path in folder.rglob("*") if path.is_file()]
        assert len(saved) == 2 * len(writes)
        footprints.append(sum(path.stat().st_size for path in saved))
        writes.clear()
        assert job(run_folder=folder) == stages
        assert writes == []
    smaller, larger = footprints
    print(f"Checkpoint bytes: 8 to 16 options: {smaller:,} to {larger:,}")
    assert smaller < larger <= 2.2 * smaller


def runner_up_search(count: int, *, checked: list[str] | None = None) -> partial:
    """Four model IDs, many settings, one stage, and no disk writes or training solver."""
    models = {**MODELS, "qda": "discriminant and Bayes",
              "linear_svm": "support vector machines"}
    names = list(models)
    fits = [
        replace(candidate(names[index % len(names)], models[names[index % len(names)]],
                          {"interactions": "none"}, float(index)), settings={"setting": index})
        for index in range(count)
    ]

    def halve(choices: dict[str, dict[str, str]]) -> list[SearchCandidate]:
        return fits

    def check(baseline: SearchCandidate, alternative: dict[str, str]
              ) -> tuple[SearchCandidate, tuple[float, float]]:
        assert baseline.settings["setting"] < 3
        assert alternative == {"interactions": "top_10"}
        if checked is not None:
            checked.append(baseline.model)
        return baseline, (-1.0, 1.0)

    return partial(
        search.run_search, "boolean", {"interactions": ["none", "top_10"]},
        FIT_TRAINING, FIT_VALIDATION, models=models, fit_stage=controlled_fit, halve=halve,
        check_runner_up=check,
    )


@pytest.mark.scaling
@pytest.mark.slow
def test_runner_up_selection_scales_with_candidates() -> None:
    counts = (1_024, 2_048)
    for count in counts:
        checked: list[str] = []
        _, candidates = runner_up_search(count, checked=checked)()
        assert len(candidates) == count
        assert checked == ["logit", "random_forest", "qda"]
    scaling.check_time_scales(runner_up_search, counts)
    smaller, larger = (scaling._peak_bytes_of(runner_up_search(count)) for count in counts)
    print(f"Runner-up selection peak: {smaller:,} to {larger:,} bytes")
    # The returned list grows by one reference per candidate. Ranking work uses four models.
    assert larger <= smaller + 16 * (counts[1] - counts[0])


# --- The budget: minutes into an allowance, split by stated cost, never a stop --------------
# D25 Q5 and Q6, as the user's G3 answer changed them: `suite.budget` is minutes only, turned
# into an allowance of operations from this run's seconds per operation and split over the
# stages by their stated costs; a run with no rate reads it as fits; going past it warns, and
# the search goes on to the end.


def test_a_budget_is_read_in_minutes_and_shown_with_its_hours() -> None:
    assert search.budget_minutes_of("90 minutes") == 90.0
    assert search.budget_minutes_of("2.5 minutes") == 2.5
    assert search.budget_minutes_of(None) == search.DEFAULT_BUDGET_MINUTES
    assert search.DEFAULT_BUDGET_MINUTES > 0
    assert search.budget_text(90) == "90 minutes (1.5 hours)"


def test_a_budget_becomes_operations_at_this_run_s_seconds_per_operation() -> None:
    allowance = search.allowance_of("90 minutes", 1e-6)
    assert allowance.minutes == 90.0
    assert allowance.operations == pytest.approx(90 * 60 / 1e-6)
    assert allowance.fits is None


def test_with_no_seconds_per_operation_the_default_budget_reads_as_60_fits() -> None:
    allowance = search.allowance_of(None, None)
    assert allowance.operations is None
    assert allowance.fits == search.FIRST_RUN_FITS == 60


def test_with_no_seconds_per_operation_a_larger_budget_reads_as_more_fits() -> None:
    twice = search.allowance_of(f"{2 * search.DEFAULT_BUDGET_MINUTES} minutes", None)
    assert twice.operations is None
    assert twice.fits == 2 * search.FIRST_RUN_FITS


def test_a_planted_budget_splits_over_the_stages_by_their_stated_costs() -> None:
    costs = {"missing_values": 1e6, "interactions": 3e6, "predictors": 0.0, "models": 6e6}
    split = search.split_allowance(5e9, costs)
    assert list(split) == list(costs)
    assert split == pytest.approx({"missing_values": 5e8, "interactions": 1.5e9,
                                   "predictors": 0.0, "models": 3e9})
    assert sum(split.values()) == pytest.approx(5e9)


def test_the_past_budget_warning_names_the_budget_and_says_the_search_went_on() -> None:
    assert search.past_budget_warning(5, 300.0) is None
    warning = search.past_budget_warning(5, 301.0)
    assert warning is not None
    assert search.budget_text(5) in warning
    assert "budget" in warning


class FakeClock:
    """A clock the search reads in place of `perf_counter`: each planted fit moves it on."""

    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def slow_stage_search(clock: FakeClock, seconds: dict[str, float], *, folder: Path | None,
                      budget_minutes: float, attempts: list[str] | None = None,
                      stop_at: str | None = None,
                      halved: list[dict[str, dict[str, str]]] | None = None
                      ) -> tuple[list[SearchStageResult], list[SearchCandidate]]:
    """A search whose fits take `seconds[stage]` each on `clock`, at `budget_minutes`. A fit
    in `stop_at` is interrupted before it returns."""
    def fit(stage: str, stand_in: str, choices: dict[str, str], settings: dict[str, int],
            training: np.ndarray, validation: np.ndarray) -> tuple[float, tuple[float, float]]:
        if stage == stop_at:
            raise SearchInterrupted
        clock.now += seconds.get(stage, 0.0)
        if attempts is not None:
            attempts.append(stage)
        return planted_score(stage, stand_in, choices, settings, training, validation)

    def halve(choices: dict[str, dict[str, str]]) -> list[SearchCandidate]:
        if halved is not None:
            halved.append(choices)
        return []

    return search.run_search(
        "boolean", OPTIONS, FIT_TRAINING, FIT_VALIDATION, models=MODELS, fit_stage=fit,
        halve=halve, run_folder=folder, input_fingerprint="this target and split",
        budget_minutes=budget_minutes,
    )


def budget_warnings(caught: list[warnings.WarningMessage]) -> list[str]:
    return [str(each.message) for each in caught if "budget" in str(each.message)]


def test_a_planted_slow_stage_warns_past_the_budget_and_the_search_finishes(
        monkeypatch: pytest.MonkeyPatch) -> None:
    clock = FakeClock()
    monkeypatch.setattr(search, "perf_counter", clock)
    halved: list[dict[str, dict[str, str]]] = []
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        stages, _ = slow_stage_search(clock, {"interactions": 120.0}, folder=None,
                                      budget_minutes=5, halved=halved)
    # Six interaction fits of two minutes each: 12 minutes against a 5-minute budget.
    assert budget_warnings(caught) == [search.past_budget_warning(5, 720.0)]
    assert [stage.stage for stage in stages] == STAGES
    assert halved == [{"logit": STRAIGHT_CHOICES, "random_forest": TREE_CHOICES}]


def test_a_search_within_its_budget_gives_no_budget_warning(
        monkeypatch: pytest.MonkeyPatch) -> None:
    clock = FakeClock()
    monkeypatch.setattr(search, "perf_counter", clock)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        slow_stage_search(clock, {"interactions": 10.0}, folder=None, budget_minutes=5)
    assert budget_warnings(caught) == []


def test_time_already_spent_counts_against_the_budget_on_resume(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    clock = FakeClock()
    monkeypatch.setattr(search, "perf_counter", clock)
    # The first sitting spends 6 × 40 = 240 seconds on interactions, then stops.
    with warnings.catch_warnings(record=True) as first:
        warnings.simplefilter("always")
        with pytest.raises(SearchInterrupted):
            slow_stage_search(clock, {"interactions": 40.0}, folder=tmp_path,
                              budget_minutes=5, stop_at="predictors")
    assert budget_warnings(first) == []
    # The second sitting spends 6 × 20 = 120 seconds on predictors: under 5 minutes alone,
    # 6 minutes with the first sitting's.
    attempts: list[str] = []
    with warnings.catch_warnings(record=True) as second:
        warnings.simplefilter("always")
        stages, _ = slow_stage_search(clock, {"interactions": 40.0, "predictors": 20.0},
                                      folder=tmp_path, budget_minutes=5, attempts=attempts)
    assert "interactions" not in attempts
    assert [stage.stage for stage in stages] == STAGES
    assert budget_warnings(second) == [search.past_budget_warning(5, 360.0)]
