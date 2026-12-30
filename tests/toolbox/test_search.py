"""The guided search with deterministic fits and no feature modules."""

from __future__ import annotations

import ast
import re
import warnings
from collections import Counter
from collections.abc import Callable
from dataclasses import replace
from functools import partial
from pathlib import Path

import numpy as np
import pytest

from eda_helper import checkpoints, search, steps_explore_search
from eda_helper.moves import OfferedMove, Record
from eda_helper.records import SearchCandidate, SearchStageResult, StageTrial, StepResult
from eda_helper.suite_models import ScoreRefusal, SkippedFitWarning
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


def run_search(target_type: str, options: dict[str, list[str]], training: np.ndarray,
               validation: np.ndarray, *, models: dict[str, str],
               fit_stage: Callable[..., object], halve: Callable[..., object],
               compare_lists: Callable[..., object] | None = None,
               pinned: dict[str, dict[str, str]] | None = None, seed: int = 0,
               run_folder: Path | None = None, input_fingerprint: str = "",
               stage_inputs: dict[str, object] | None = None,
               model_inputs: Callable[..., object] | None = None,
               budget_minutes: float = search.DEFAULT_BUDGET_MINUTES, **steps: object
               ) -> tuple[list[SearchStageResult], list[SearchCandidate]]:
    """`search.run_search` with explore's moves that the stand-ins try, each with its `options`
    and `fit_stage` in place of its fits: the stages its record holds, and its candidates.
    `compare_lists` pairs two Predictor lists, and `steps` are `search.OwnSteps`'s others."""
    offered = [OfferedMove(move=move, options=options.get(move.name, []), fit=fit_stage,
                           compare=compare_lists if move.kept_option is not None else None)
               for move in steps_explore_search.MOVES if not move.by_model]
    record = Record()
    candidates = search.run_search(
        search.SearchRows(target_type=target_type, training=training, validation=validation,
                          models=models, pinned=pinned or {}, seed=seed),
        offered, record, search.OwnSteps(halve=halve, **steps),
        saved=search.SavedSearch(run_folder=run_folder, input_fingerprint=input_fingerprint,
                                 stage_inputs=stage_inputs or {}, model_inputs=model_inputs),
        budget_minutes=budget_minutes)
    return record.stages, candidates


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

    stages, candidates = run_search(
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

    run_search(target_type, {"missing_values": ["mean"]}, FIT_TRAINING, FIT_VALIDATION,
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

    stages, candidates = run_search(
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

    _, candidates = run_search(
        "boolean", OPTIONS, FIT_TRAINING, FIT_VALIDATION, models=MODELS,
        fit_stage=planted_score, halve=halve, check_runner_up=check,
        pinned={"logit": pinned_choices}, fit_pinned=fit_pin,
    )

    assert pinned_fits == ["logit"]
    assert runner_up_fits == ["random_forest"]
    assert {item.model: item.stage_choices for item in candidates} == {
        "logit": pinned_choices, "random_forest": TREE_CHOICES,
    }


def test_only_three_winners_try_the_runner_up_once_and_keep_only_a_paired_gain() -> None:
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
        return trial, {"logit": (0.1, 0.9), "random_forest": (0.0, 1.0),
                       "qda": (-0.2, -0.1)}[baseline.model]

    stages, candidates = run_search(
        "boolean", OPTIONS, FIT_TRAINING, FIT_VALIDATION, models=models,
        fit_stage=planted_score, halve=halve, check_runner_up=check)

    expected = [
        ("logit", {**STRAIGHT_CHOICES, "interactions": "none"}),
        ("random_forest", {**TREE_CHOICES, "interactions": "top_25"}),
        ("qda", {**STRAIGHT_CHOICES, "interactions": "none"}),
    ]
    assert tried == expected
    by_model = {item.model: item for item in candidates}
    assert by_model["logit"] == replace(winners[0], stage_choices=expected[0][1],
                                        validation_score=0.5, validation_interval=(0.0, 10.0))
    assert by_model["random_forest"] == winners[1]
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

    return run_search(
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
        "steps_explore_model_cards", "steps_explore_model_costs",
        "steps_explore_model_details", "steps_explore_model_fills",
        "steps_explore_model_intervals", "steps_explore_model_leaderboards",
        "steps_explore_model_replay", "steps_explore_model_rows",
        "steps_explore_model_sizes", "steps_explore_model_time_to_event",
        "steps_explore_models", "steps_explore_node_gains", "steps_explore_pruning",
        "steps_explore_run_plan",
        "steps_explore_search", "steps_explore_search_candidates",
        "steps_explore_search_families", "steps_explore_search_fits",
        "steps_explore_search_gate", "steps_explore_search_halving",
        "steps_explore_search_lists", "steps_explore_search_moves",
        "steps_explore_search_neighbours",
        "steps_explore_search_path", "steps_explore_search_rounds",
        "steps_explore_segments",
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
    return partial(run_search, "numeric", options, training, validation,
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
        run_search, "boolean", {"missing_values": ["mean"], "predictors": ["full"]},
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
        run_search, "boolean", OPTIONS, FIT_TRAINING, FIT_VALIDATION, models=MODELS,
        fit_stage=planted_score, halve=halve, check_runner_up=check, run_folder=tmp_path,
    )
    first = job()
    assert attempts == [STRAIGHT_CHOICES]
    assert first[1][0].stage_choices == STRAIGHT_CHOICES
    assert first[1][0].settings == {"iterations": 500}
    attempts.clear()
    assert job() == first
    assert attempts == []


def test_resuming_keeps_late_fits_and_an_accepted_runner_up(
    tmp_path: Path,
) -> None:
    models = {**MODELS, "qda": "discriminant and Bayes"}
    pins = dict.fromkeys(("random_forest", "qda"), TREE_CHOICES)
    completed: list[str] = []
    stop_before: str | None = "random_forest"

    def halve(choices: dict[str, dict[str, str]]) -> list[SearchCandidate]:
        return [candidate("logit", models["logit"], choices["logit"], 1.0)]

    def check(baseline: SearchCandidate, alternative: dict[str, str]
              ) -> tuple[SearchCandidate, tuple[float, float]]:
        completed.append("interactions")
        return replace(baseline, stage_choices=alternative), (0.25, 0.75)

    def fit_pin(model: str, family: str, choices: dict[str, str]) -> SearchCandidate:
        if model == stop_before:
            raise SearchInterrupted
        completed.append(model)
        return candidate(model, family, choices, 1.0)

    job = partial(
        run_search, "boolean", OPTIONS, FIT_TRAINING, FIT_VALIDATION, models=models,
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
    assert completed == ["interactions", "random_forest", "qda"]
    assert results[0].stage_choices == {**STRAIGHT_CHOICES, "interactions": "none"}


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

    run = partial(run_search, "boolean", OPTIONS, FIT_TRAINING, FIT_VALIDATION,
                  models=models, fit_stage=stage, halve=halve, check_runner_up=compare,
                  run_folder=tmp_path)
    run()
    assert Counter(checks) == Counter(dict.fromkeys(models, 1))
    assert trials
    trials.clear()
    for cap in (200, 133):
        checks.clear()
        run(model_inputs=inputs)
        run(model_inputs=inputs)
        assert checks == [kernel]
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
        run_search, "boolean", {"interactions": ["none", "top_10"]},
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
    # The returned list grows by one reference per candidate. Ranking work uses four models.
    scaling.check_peak_grows_at_most(runner_up_search, counts, 16)


# --- The budget: minutes into an allowance, split by stated cost, never a stop --------------
# D25 Q5 and Q6, as the user's G3 answer and 0.6's D23 changed them: `suite.budget` is minutes
# only, read as a number of fits, the same on every computer and in every run; going past it
# warns, and the search goes on to the end.


def test_a_budget_is_read_in_minutes_and_shown_with_its_hours() -> None:
    assert search.budget_minutes_of("90 minutes") == 90.0
    assert search.budget_minutes_of("2.5 minutes") == 2.5
    assert search.budget_minutes_of(None) == search.DEFAULT_BUDGET_MINUTES
    assert search.DEFAULT_BUDGET_MINUTES > 0
    assert search.budget_text(90) == "90 minutes (1.5 hours)"


def test_the_default_budget_reads_as_60_fits() -> None:
    allowance = search.allowance_of(None)
    assert allowance.minutes == search.DEFAULT_BUDGET_MINUTES
    assert allowance.fits == search.DEFAULT_BUDGET_FITS == 60


@pytest.mark.parametrize(("budget", "fits"), [
    ("40 minutes", 120), ("90 minutes", 270), ("2 minutes", 6)])
def test_a_budget_reads_as_fits_in_proportion_to_its_minutes(budget: str, fits: int) -> None:
    allowance = search.allowance_of(budget)
    assert allowance.minutes == search.budget_minutes_of(budget)
    assert allowance.fits == fits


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

    return run_search(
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


# --- The predictors stage keeps every Predictor unless another list is shown better -----


# Each stand-in's loss with each list: "pruned" is the best for logit, "full" for the trees.
LIST_LOSSES = {"logit": {"full": 4.0, "pruned": 1.0, "elastic_net": 2.0},
               "gradient_boosting": {"full": 0.0, "pruned": 4.0, "elastic_net": 9.0}}
# What `compare_lists` gives: how much the alternative lowers the loss, and its interval.
Comparison = tuple[float, tuple[float, float]] | ScoreRefusal | None


def list_search(comparison: Comparison, *, full_scored: bool = True, folder: Path | None = None,
                fits: list[tuple[str, str]] | None = None,
                compared: list[tuple[str, dict[str, str], dict[str, str]]] | None = None,
                stop_comparing: bool = False,
                halved: list[dict[str, dict[str, str]]] | None = None) -> partial:
    """A search of a fill, the Predictor lists and class balance, whose comparison of logit's
    "full" with its best list gives `comparison`, or is interrupted."""
    options = {stage: OPTIONS[stage] for stage in ("missing_values", "predictors",
                                                   "class_balance")}

    def fit(stage: str, stand_in: str, choices: dict[str, str], settings: dict[str, int],
            training: np.ndarray, validation: np.ndarray
            ) -> tuple[float, tuple[float, float]] | None:
        if fits is not None:
            fits.append((stand_in, choices[stage]))
        losses = LIST_LOSSES if stage == "predictors" else SCORES
        if stage == "predictors" and choices[stage] == "full" and not full_scored:
            return None
        loss = losses[stand_in][choices[stage]]
        return loss, (loss - 0.25, loss + 0.25)

    def compare(stand_in: str, current: dict[str, str], alternative: dict[str, str],
                settings: dict[str, int], training: np.ndarray, validation: np.ndarray
                ) -> Comparison:
        if stop_comparing:
            raise SearchInterrupted
        assert settings == ({} if stand_in == "logit" else {"trees": 100, "depth": 6})
        np.testing.assert_array_equal(training, FIT_TRAINING)
        np.testing.assert_array_equal(validation, FIT_VALIDATION)
        if compared is not None:
            compared.append((stand_in, current, alternative))
        return comparison

    def halve(choices: dict[str, dict[str, str]]) -> list[SearchCandidate]:
        if halved is not None:
            halved.append(choices)
        return [candidate("logit", MODELS["logit"], choices["logit"], 1.0)]

    return partial(run_search, "boolean", options, FIT_TRAINING, FIT_VALIDATION,
                   models=MODELS, fit_stage=fit, compare_lists=compare, halve=halve,
                   run_folder=folder, input_fingerprint="this target and split")


def predictors_stage(stages: list[SearchStageResult]) -> SearchStageResult:
    (found,) = [stage for stage in stages if stage.stage == "predictors"]
    return found


@pytest.mark.parametrize(("interval", "kept", "said"), [
    ((0.5, 5.5), "pruned", "was shown better"),
    ((-0.5, 6.5), "full", "was not shown better"),
    ((0.0, 6.0), "full", "was not shown better"),
    ((-6.0, -0.5), "full", "was not shown better"),
])
def test_every_predictor_is_kept_unless_the_best_list_s_paired_gain_is_wholly_above_0(
    interval: tuple[float, float], kept: str, said: str,
) -> None:
    compared: list[tuple[str, dict[str, str], dict[str, str]]] = []
    halved: list[dict[str, dict[str, str]]] = []

    stages, _ = list_search((3.0, interval), compared=compared, halved=halved)()

    # One comparison: the trees' best list is already "full".
    fill = {"missing_values": "mean"}
    assert compared == [("logit", {**fill, "predictors": "full"},
                         {**fill, "predictors": "pruned"})]
    stage = predictors_stage(stages)
    assert stage.choices == {"logit": kept, "gradient_boosting": "full"}
    scores = {(trial.stand_in, trial.option): trial.validation_score for trial in stage.trials}
    assert scores == {(stand_in, option): loss for stand_in, losses in LIST_LOSSES.items()
                      for option, loss in losses.items()}, "every list's score stays"
    (comparison,) = stage.comparisons
    assert (comparison.stand_in, comparison.current, comparison.alternative) == (
        "logit", "full", "pruned")
    assert (comparison.gain, comparison.interval) == (3.0, interval)
    assert said in comparison.reason
    assert "logit" in comparison.reason and "pruned" in comparison.reason
    assert halved == [{
        "logit": {**fill, "predictors": kept, "class_balance": "none"},
        "random_forest": {"missing_values": "median", "predictors": "full",
                          "class_balance": "weights"}}]
    others = [other for other in stages if other.stage != "predictors"]
    assert [other.choices for other in others] == [
        {"logit": "mean", "gradient_boosting": "median"},
        {"logit": "none", "gradient_boosting": "weights"}], "the smallest loss, as before"
    assert [other.comparisons for other in others] == [[], []]


@pytest.mark.parametrize(("interval", "said"), [
    ((0.0004, 5.5), "from 0.0004 to 5.5, wholly above 0"),
    ((-0.0004, 5.5), "from \u22120.0004 to 5.5, not wholly above 0")])
def test_an_end_of_the_interval_too_small_to_show_keeps_its_side_of_0(
    interval: tuple[float, float], said: str,
) -> None:
    stages, _ = list_search((3.0, interval))()
    (comparison,) = predictors_stage(stages).comparisons
    assert said in comparison.reason


@pytest.mark.parametrize("comparison", [
    None, (3.0, (float("nan"), 6.0)), (float("nan"), (0.5, 6.0)),
    ScoreRefusal(reason="A chance is missing."),
])
def test_without_a_paired_interval_the_smallest_loss_wins_with_a_warning(
    tmp_path: Path, comparison: Comparison,
) -> None:
    job = list_search(comparison, folder=tmp_path)
    with pytest.warns(SkippedFitWarning, match="no paired Validation interval") as caught:
        stages, _ = job()

    stage = predictors_stage(stages)
    assert stage.choices == {"logit": "pruned", "gradient_boosting": "full"}
    (made,) = stage.comparisons
    assert (made.current, made.alternative) == ("full", "pruned")
    assert made.gain is None and made.interval is None
    assert "no paired Validation interval" in made.reason
    assert "shown better" not in made.reason, "missing evidence is not a tie"
    refused = isinstance(comparison, ScoreRefusal)
    assert ("A chance is missing." in made.reason) == refused
    messages = [str(warning.message) for warning in caught]
    assert any("A chance is missing." in message for message in messages) == refused

    with pytest.warns(SkippedFitWarning) as again:
        assert job()[0] == stages
    assert [str(warning.message) for warning in again] == messages, "said again on resume"


def test_where_every_predictor_has_no_score_the_smallest_loss_wins_with_a_warning() -> None:
    compared: list[tuple[str, dict[str, str], dict[str, str]]] = []
    with pytest.warns(SkippedFitWarning, match="no paired Validation interval"
                      "|no Validation score and interval with option full") as caught:
        stages, _ = list_search((3.0, (0.5, 5.5)), full_scored=False, compared=compared)()

    stage = predictors_stage(stages)
    assert compared == [], "nothing to pair with"
    assert stage.choices == {"logit": "pruned", "gradient_boosting": "pruned"}
    assert [(made.stand_in, made.gain, made.interval) for made in stage.comparisons] == [
        ("logit", None, None), ("gradient_boosting", None, None)]
    messages = [str(warning.message) for warning in caught]
    for model in stage.choices:
        assert len([message for message in messages if message.startswith(
            f"{model} has no paired Validation interval")]) == 1, "said once a model"


def test_a_search_stopped_at_the_comparison_resumes_to_the_same_choice_and_reason(
    tmp_path: Path,
) -> None:
    result = (3.0, (-0.5, 6.5))
    whole_fits: list[tuple[str, str]] = []
    whole = list_search(result, folder=tmp_path / "whole", fits=whole_fits)()
    stopped = tmp_path / "stopped"
    before: list[tuple[str, str]] = []
    with pytest.raises(SearchInterrupted):
        list_search(result, folder=stopped, fits=before, stop_comparing=True)()

    after: list[tuple[str, str]] = []
    compared: list[tuple[str, dict[str, str], dict[str, str]]] = []
    resumed = list_search(result, folder=stopped, fits=after, compared=compared)()

    assert resumed == whole
    assert predictors_stage(resumed[0]).choices["logit"] == "full"
    assert Counter(before + after) == Counter(whole_fits), "no option is scored again"
    assert len(compared) == 1
    replayed = list_search(result, folder=stopped, stop_comparing=True)()
    assert replayed == whole, "the finished comparison is read back"


def test_a_choice_saved_without_the_paired_rule_is_made_again_under_it(
    tmp_path: Path,
) -> None:
    result = (3.0, (-0.5, 6.5))
    by_loss, _ = list_search(result, folder=tmp_path)(compare_lists=None)
    assert predictors_stage(by_loss).choices["logit"] == "pruned"

    fits: list[tuple[str, str]] = []
    paired, _ = list_search(result, folder=tmp_path, fits=fits)()

    assert predictors_stage(paired).choices["logit"] == "full"
    assert ("logit", "full") in fits and ("logit", "pruned") in fits
    assert ("logit", "mean") not in fits, "the stage before it is read back"


# --- Each Family's one Predictor list, chosen on its own models' fits ------------------------


FAMILY_STAGE = "family_predictors"
FAMILY_MODELS = {"ols": "linear", "robust_regression": "linear", "random_forest": "forests"}
# Each model's Validation loss on each list it was fitted on. The two linear models disagree:
# OLS does best on "pruned", robust regression on "full".
FAMILY_LOSSES = {"ols": {"full": 5.0, "pruned": 1.0}, "robust_regression": {"full": 2.0,
                                                                           "pruned": 4.0},
                 "random_forest": {"full": 3.0}}


def family_search(comparison: Comparison = None, *,
                  losses: dict[str, dict[str, float]] = FAMILY_LOSSES,
                  compared: list[tuple[str, StageTrial, StageTrial]] | None = None,
                  asked: list[tuple[str, set[str]]] | None = None,
                  halved: list[dict[str, dict[str, str]]] | None = None,
                  folder: Path | None = None, stop_comparing: bool = False,
                  models: dict[str, str] = FAMILY_MODELS) -> partial:
    """A search of the Predictor lists whose stand-ins, OLS and the trees', both choose
    "elastic_net". `family_fits` gives the fits already made of a Family's models, at `losses`,
    and `compare_family` gives `comparison` for the two that decide its list."""
    def fit(_stage: str, _stand_in: str, choices: dict[str, str], *_: object
            ) -> tuple[float, tuple[float, float]]:
        loss = {"full": 9.0, "pruned": 8.0, "elastic_net": 7.0}[choices["predictors"]]
        return loss, (loss - 0.25, loss + 0.25)

    def family_fits(family: str, choices: dict[str, dict[str, str]]) -> list[StageTrial]:
        if asked is not None:
            asked.append((family, set(choices)))
        return [StageTrial(option=option, stand_in=model, validation_score=loss,
                           validation_interval=(loss - 0.25, loss + 0.25))
                for model in choices for option, loss in losses.get(model, {}).items()]

    def compare_family(family: str, full: StageTrial, alternative: StageTrial) -> Comparison:
        if stop_comparing:
            raise SearchInterrupted
        if compared is not None:
            compared.append((family, full, alternative))
        return comparison

    def halve(choices: dict[str, dict[str, str]]) -> list[SearchCandidate]:
        if halved is not None:
            halved.append(choices)
        return [candidate(model, models[model], chosen, 1.0)
                for model, chosen in choices.items()]

    return partial(run_search, "numeric",
                   {"predictors": ["full", "pruned", "elastic_net"]}, FIT_TRAINING,
                   FIT_VALIDATION, models=models, fit_stage=fit, halve=halve,
                   family_fits=family_fits, compare_family=compare_family, run_folder=folder,
                   input_fingerprint="this target and split")


def lists_of(choices: dict[str, dict[str, str]]) -> dict[str, str]:
    """The Predictor list each model's choices name."""
    return {model: chosen["predictors"] for model, chosen in choices.items()}


def family_stage(stages: list[SearchStageResult]) -> SearchStageResult:
    """The one stage that chose each Family's list."""
    (found,) = [stage for stage in stages if stage.stage == FAMILY_STAGE]
    return found


@pytest.mark.parametrize(("interval", "kept", "said"), [
    ((0.5, 1.5), "pruned", "was shown better"),
    ((0.0, 2.0), "full", "was not shown better"),
    ((-0.5, 2.5), "full", "was not shown better"),
])
def test_a_family_s_best_fits_choose_one_list_for_all_its_models(
    interval: tuple[float, float], kept: str, said: str,
) -> None:
    compared: list[tuple[str, StageTrial, StageTrial]] = []
    halved: list[dict[str, dict[str, str]]] = []

    stages, _ = family_search((1.0, interval), compared=compared, halved=halved)()

    # The best fit on each list, though different models made them.
    ((family, full, alternative),) = compared
    assert family == "linear"
    assert (full.stand_in, full.option) == ("robust_regression", "full")
    assert (alternative.stand_in, alternative.option) == ("ols", "pruned")
    # No forest was fitted on another list, so the tree stand-in's choice doesn't move it.
    assert list(map(lists_of, halved)) == [
        {"ols": kept, "robust_regression": kept, "random_forest": "full"}]
    stage = family_stage(stages)
    assert stage.choices == {"linear": kept, "forests": "full"}
    assert {(trial.stand_in, trial.option): trial.validation_score for trial in stage.trials
            } == {(model, option): loss for model, losses in FAMILY_LOSSES.items()
                  for option, loss in losses.items()}, "every fit that was read stays"
    (made,) = stage.comparisons
    assert (made.stand_in, made.current, made.alternative) == ("linear", "full", "pruned")
    assert (made.gain, made.interval) == (1.0, interval)
    assert said in made.reason
    for name in ("linear", "ols", "robust_regression", "pruned"):
        assert name in made.reason


def test_two_families_can_keep_different_lists() -> None:
    losses = {"ols": {"full": 5.0, "pruned": 1.0}, "robust_regression": {"full": 6.0},
              "random_forest": {"full": 1.0, "pruned": 3.0}}
    compared: list[tuple[str, StageTrial, StageTrial]] = []
    halved: list[dict[str, dict[str, str]]] = []

    family_search((4.0, (2.0, 6.0)), losses=losses, compared=compared, halved=halved)()

    assert [family for family, _, _ in compared] == ["linear"], "the forests' best is full"
    assert list(map(lists_of, halved)) == [
        {"ols": "pruned", "robust_regression": "pruned", "random_forest": "full"}]


def test_a_family_whose_best_fits_tie_keeps_the_full_list() -> None:
    losses = {**FAMILY_LOSSES, "ols": {"pruned": 2.0, "full": 5.0}}
    halved: list[dict[str, dict[str, str]]] = []

    stages, _ = family_search((0.0, (0.0, 0.0)), losses=losses, halved=halved)()

    assert set(lists_of(halved[0]).values()) == {"full"}
    assert family_stage(stages).choices["linear"] == "full"


@pytest.mark.parametrize("comparison", [
    None, (1.0, (float("nan"), 2.0)), ScoreRefusal(reason="A chance is missing.")])
def test_a_family_with_no_paired_interval_takes_the_smallest_loss_with_a_warning(
    comparison: Comparison,
) -> None:
    halved: list[dict[str, dict[str, str]]] = []
    with pytest.warns(SkippedFitWarning, match="no paired Validation interval") as caught:
        stages, _ = family_search(comparison, halved=halved)()

    assert lists_of(halved[0])["robust_regression"] == "pruned"
    (made,) = family_stage(stages).comparisons
    assert (made.gain, made.interval) == (None, None)
    assert "linear" in made.reason and "shown better" not in made.reason
    refused = isinstance(comparison, ScoreRefusal)
    assert ("A chance is missing." in made.reason) == refused
    assert made.reason in [str(warning.message) for warning in caught]


def test_a_family_whose_full_fits_failed_takes_its_best_other_list_with_a_warning() -> None:
    losses = {"ols": {"pruned": 1.0}, "random_forest": {"full": 3.0}}
    compared: list[tuple[str, StageTrial, StageTrial]] = []
    halved: list[dict[str, dict[str, str]]] = []
    with pytest.warns(SkippedFitWarning, match="no paired Validation interval"):
        stages, _ = family_search((1.0, (0.5, 1.5)), losses=losses, compared=compared,
                                  halved=halved)()

    assert compared == [], "nothing to pair with"
    assert lists_of(halved[0]) == {"ols": "pruned", "robust_regression": "pruned",
                                   "random_forest": "full"}
    (made,) = family_stage(stages).comparisons
    assert (made.stand_in, made.alternative, made.interval) == ("linear", "pruned", None)


def test_a_pinned_model_keeps_its_own_list_and_its_family_shares_theirs() -> None:
    asked: list[tuple[str, set[str]]] = []
    halved: list[dict[str, dict[str, str]]] = []

    def fit_pinned(model: str, family: str, choices: dict[str, str]) -> SearchCandidate:
        return candidate(model, family, choices, 1.0)

    _, found = family_search((4.0, (2.0, 6.0)), asked=asked, halved=halved)(
        pinned={"robust_regression": {"predictors": "elastic_net"}}, fit_pinned=fit_pinned)

    assert ("linear", {"ols"}) in asked, "only the models that share the choice"
    assert list(map(lists_of, halved)) == [{"ols": "pruned", "random_forest": "full"}]
    assert {each.model: each.stage_choices["predictors"] for each in found} == {
        "ols": "pruned", "random_forest": "full", "robust_regression": "elastic_net"}


def test_no_runner_up_check_moves_one_model_off_its_family_s_list() -> None:
    tried: list[dict[str, str]] = []

    def check(baseline: SearchCandidate, alternative: dict[str, str]
              ) -> tuple[SearchCandidate, tuple[float, float]]:
        tried.append(alternative)
        return replace(baseline, stage_choices=alternative), (0.1, 0.9)

    _, found = family_search((1.0, (0.5, 1.5)))(check_runner_up=check)

    assert tried == []
    assert {each.model: each.stage_choices["predictors"] for each in found} == {
        "ols": "pruned", "robust_regression": "pruned", "random_forest": "full"}


def test_knn_s_own_comparison_is_its_family_s_only_one() -> None:
    models = {**FAMILY_MODELS, "knn": "neighbours"}
    asked: list[tuple[str, set[str]]] = []
    halved: list[dict[str, dict[str, str]]] = []

    stages, _ = family_search((1.0, (0.5, 1.5)), models=models, asked=asked, halved=halved)(
        neighbour_lists=lambda _: ["full", "elastic_net"])

    assert "neighbours" not in [family for family, _ in asked]
    assert lists_of(halved[0])["knn"] == "elastic_net", "by its own scores"
    assert "neighbours" not in family_stage(stages).choices


def test_a_resumed_search_reads_its_families_lists_back_until_a_fit_of_theirs_changes(
    tmp_path: Path,
) -> None:
    result = (1.0, (0.5, 1.5))
    whole = family_search(result, folder=tmp_path)()
    assert family_search(result, folder=tmp_path, stop_comparing=True)() == whole

    compared: list[tuple[str, StageTrial, StageTrial]] = []
    changed = {**FAMILY_LOSSES, "ols": {"full": 5.0, "pruned": 1.5}}
    family_search(result, folder=tmp_path, losses=changed, compared=compared)()
    assert [alternative.validation_score for _, _, alternative in compared] == [1.5]


def many_family_search(count: int, *, compared: list[str] | None = None) -> partial:
    """`count` Families of one model each, on 250,000 rows, with every Family's best list to
    pair on the Validation rows; no ML solver and no disk writes."""
    models = {f"model_{number}": f"family_{number}" for number in range(count)}
    training = np.arange(250_000)
    validation = np.arange(250_000.0)

    def family_fits(_family: str, choices: dict[str, dict[str, str]]) -> list[StageTrial]:
        return [StageTrial(option=option, stand_in=model, validation_score=loss,
                           validation_interval=(loss - 0.25, loss + 0.25))
                for model in choices for option, loss in (("full", 2.0), ("pruned", 1.0))]

    def compare_family(family: str, _full: StageTrial, _alternative: StageTrial) -> Comparison:
        if compared is not None:
            compared.append(family)
        gain = float((validation + 1.0 - validation).mean())
        return gain, (gain - 0.5, gain + 0.5)

    return partial(run_search, "numeric", {"predictors": ["full", "pruned"]}, training,
                   validation, models=models, fit_stage=controlled_fit, halve=no_candidates,
                   family_fits=family_fits, compare_family=compare_family)


def test_each_family_s_list_costs_at_most_one_comparison() -> None:
    for count in (8, 16):
        compared: list[str] = []
        many_family_search(count, compared=compared)()
        assert compared == [f"family_{number}" for number in range(count)]


@pytest.mark.scaling
@pytest.mark.slow
def test_the_families_lists_scale_with_families_and_keep_the_peak_nearly_flat() -> None:
    scaling.check_time_scales(many_family_search, (8, 16))
    scaling.check_peak_flat(many_family_search, (8, 16))


# --- The beginner readers' stops on the reasons (0.5 build ticket 66) ------------------------


def reason_of(interval: tuple[float, float], gain: float = 3.0) -> str:
    """Why the predictors stage took logit's list, at a paired `gain` and `interval`."""
    stages, _ = list_search((gain, interval))()
    (comparison,) = predictors_stage(stages).comparisons
    return comparison.reason


@pytest.mark.parametrize("interval", [(0.5, 5.5), (-0.5, 6.5)])
def test_a_reason_claims_a_lower_loss_on_these_rows_only(interval: tuple[float, float]
                                                         ) -> None:
    # 54's, 60's and 73's readers: "lowers the loss" states as fact what one interval allows.
    reason = reason_of(interval)
    assert "it lowers" not in reason
    assert re.search(r"\bthese (?:Validation )?rows\b", reason), reason


def test_an_end_of_the_interval_near_0_is_given_as_a_number() -> None:
    # 73's reader, stop 4: "from above 0 but below 0.001 to 5.5" read as three numbers.
    assert "0.0004" in reason_of((0.0004, 5.5))


def test_a_family_s_reason_says_its_two_fits_are_of_two_models() -> None:
    # 56's reader, stop 4.
    stages, _ = family_search((1.0, (-0.5, 2.5)))()
    (made,) = family_stage(stages).comparisons
    assert re.search(r"\b(?:two|different) (?:different )?models\b", made.reason), made.reason
    assert "scored lower on these rows" in made.reason, made.reason


def test_the_rule_for_a_predictor_list_gives_its_exception() -> None:
    # 60's reader, stop 2: with no paired interval, the smallest loss wins.
    assert re.search(r"\b(?:no|without a) (?:such |paired )?(?:Validation )?interval\b"
                     r"|can't be (?:compared|paired)", search.PREDICTOR_LIST_RULE)
    assert "smallest loss" in search.PREDICTOR_LIST_RULE


def test_the_list_change_s_note_defines_its_noise() -> None:
    # 60's reader, stop 9.
    assert "within the noise" not in search.PREDICTOR_LIST_CHANGE
