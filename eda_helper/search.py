"""Choose model variants in stages on the Validation part."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass, replace
from functools import partial
from hashlib import sha256
from heapq import nsmallest
from math import isfinite
from pathlib import Path
from time import perf_counter
from warnings import warn

import numpy as np

from . import checkpoints, paths
from .cache import stated_sample
from .records import SearchCandidate, SearchStageResult, StageTrial
from .suite_models import EXPLANATORY_ROWS

# The most Training rows used to fit a stage's stand-in models.
STAGE_TRAINING_ROWS = 50_000
# The number of trees fitted by the tree stand-in.
STAND_IN_TREES = 100
# The tree stand-in's maximum depth.
STAND_IN_DEPTH = 6
# The number of best models that check the runner-up choices.
RUNNER_UP_CHECK_MODELS = 3
# The fallback allowance in fits for a first run without a seconds-per-operation estimate.
FIRST_RUN_FITS = 60

STAGES = ("missing_values", "rote_features", "interactions", "predictors", "class_balance")
TREE_FAMILIES = frozenset({"single tree", "forests", "boosted trees"})
TREE_STAND_IN = "gradient_boosting"
RUNNER_UP_STAGES = ("interactions", "predictors")


@dataclass(frozen=True, kw_only=True)
class _SearchCheckpoints:
    """The Models step's Checkpoints for one Target's search."""

    run_folder: Path | None
    target_scope: str

    def read(self, name: tuple[str, ...], fingerprint: str) -> dict[str, object] | None:
        if self.run_folder is None:
            return None
        return checkpoints.nested_result(
            self.run_folder, "models", ("search", self.target_scope), name, fingerprint,
        )

    def write(self, name: tuple[str, ...], fingerprint: str, result: dict[str, object]) -> None:
        if self.run_folder is not None:
            checkpoints.write_nested_checkpoint(
                self.run_folder, "models", ("search", self.target_scope), name, fingerprint,
                result,
            )

    def fit_result(self, name: tuple[str, ...], fingerprint: str,
                   fit_fields: Callable[[], dict[str, object]]) -> dict[str, object]:
        """Recover a completed fit or save the next fit's fields and elapsed seconds."""
        result = self.read(name, fingerprint)
        if result is None:
            started = perf_counter()
            result = {**fit_fields(), "seconds": perf_counter() - started}
            self.write(name, fingerprint, result)
        return result


@dataclass(frozen=True, kw_only=True)
class _StageFits:
    """Score stage options against the same Training sample and full Validation part."""

    training: np.ndarray
    validation: np.ndarray
    fit: Callable[[str, str, dict[str, str], dict[str, int], np.ndarray, np.ndarray],
                  tuple[float, tuple[float, float]] | None]

    def trial_fields(self, stage: str, stand_in: str, option: str,
                     choices: dict[str, str], settings: dict[str, int]) -> dict[str, object]:
        score = self.fit(stage, stand_in, {**choices, stage: option}, settings.copy(),
                         self.training, self.validation)
        return {"trial": _trial_fields(option, stand_in, score)}


def run_search(
    target_type: str, options: Mapping[str, Sequence[str]], training: np.ndarray,
    validation: np.ndarray, *,
    models: Mapping[str, str],
    fit_stage: Callable[[str, str, dict[str, str], dict[str, int], np.ndarray, np.ndarray],
                        tuple[float, tuple[float, float]] | None],
    halve: Callable[[dict[str, dict[str, str]]], list[SearchCandidate]],
    check_runner_up: Callable[[SearchCandidate, dict[str, str]],
                              tuple[SearchCandidate, tuple[float, float]] | None] | None = None,
    pinned: Mapping[str, dict[str, str]] | None = None,
    fit_pinned: Callable[[str, str, dict[str, str]], SearchCandidate | None] | None = None,
    seed: int = 0, run_folder: Path | None = None, input_fingerprint: str = "",
    stage_inputs: Mapping[str, object] | None = None, checkpoint_scope: str = "",
) -> tuple[list[SearchStageResult], list[SearchCandidate]]:
    """Choose options for each stand-in, hand those choices to halving, and recheck runners-up.

    Smaller Validation loss wins a stage, even when the intervals overlap. Each stage fit
    gets the same Training sample and all Validation rows. A fit can return None when it
    cannot be scored. When none of a stand-in's options has a score and interval, that stage
    adds no choice for it. Ties keep the earlier option in the supplied list. Halving gets
    one set of frozen choices per unpinned model. A runner-up fit returns the candidate
    and an interval for the loss reduction on the same Validation rows.

    For Checkpoints, supply a distinct `checkpoint_scope` per Target and an `input_fingerprint`
    covering the data and common fit inputs. Put JSON values read by just one stage under its
    name in `stage_inputs`, and final model settings under "models". Reusing a fingerprint
    reuses completed fits, including fits within an interrupted stage. Changed stage inputs
    invalidate that stage and the stages after it. The halving callback manages its own
    Checkpoints.
    """
    if pinned is None:
        pinned = {}
    if stage_inputs is None:
        stage_inputs = {}
    saved = _SearchCheckpoints(run_folder=run_folder, target_scope=checkpoint_scope)
    unpinned = {model: family for model, family in models.items() if model not in pinned}
    stages: list[SearchStageResult] = []
    candidates: list[SearchCandidate] = []
    fingerprint = input_fingerprint
    if run_folder is not None:
        fingerprint = checkpoints.fingerprint_of(
            "search", [input_fingerprint], {
                "target_type": target_type, "seed": seed,
                "training": _rows_fingerprint(training),
                "validation": _rows_fingerprint(validation),
            }, paths.toolbox_version(), earlier_fingerprint="",
        )

    if unpinned:
        explanatory = EXPLANATORY_ROWS[target_type]
        stages, choices, earlier = _choose_stages(
            explanatory, options, training, validation, fit_stage, saved, fingerprint,
            stage_inputs, seed,
        )
        model_stand_ins = {
            model: TREE_STAND_IN if family in TREE_FAMILIES else explanatory
            for model, family in unpinned.items()
        }
        candidates = halve({model: choices[stand_in].copy()
                            for model, stand_in in model_stand_ins.items()})
        if check_runner_up is not None:
            candidates = _with_runner_up_checks(
                candidates, stages, model_stand_ins, check_runner_up, saved,
                _fingerprint_after(earlier, "models", inputs=stage_inputs.get("models")),
            )

    for model, family in models.items():
        if model not in pinned:
            continue
        if fit_pinned is None:
            warn(f"No fit was supplied for pinned model {model}.", stacklevel=2)
            continue
        choices_at_pin = pinned[model]
        pin_fingerprint = _fingerprint_after(fingerprint, "pinned", family=family,
                                             choices=choices_at_pin, inputs=dict(stage_inputs))
        candidate = _pinned_result(model, family, choices_at_pin, fit_pinned, saved,
                                   pin_fingerprint)
        if candidate is not None:
            candidates.append(candidate)
    return stages, candidates


def _choose_stages(
    explanatory: str, options: Mapping[str, Sequence[str]], training: np.ndarray,
    validation: np.ndarray,
    fit_stage: Callable[[str, str, dict[str, str], dict[str, int], np.ndarray, np.ndarray],
                        tuple[float, tuple[float, float]] | None],
    saved: _SearchCheckpoints, fingerprint: str, stage_inputs: Mapping[str, object], seed: int,
) -> tuple[list[SearchStageResult], dict[str, dict[str, str]], str]:
    stand_ins = {
        explanatory: {},
        TREE_STAND_IN: {"trees": STAND_IN_TREES, "depth": STAND_IN_DEPTH},
    }
    train_rows = training
    if len(training) > STAGE_TRAINING_ROWS:
        sample = stated_sample(len(training), STAGE_TRAINING_ROWS, seed)
        train_rows = training[sample.rows]
    stage_fits = _StageFits(training=train_rows, validation=validation, fit=fit_stage)
    choices = {stand_in: {} for stand_in in stand_ins}
    stages: list[SearchStageResult] = []
    for stage in STAGES:
        stage_options = list(options.get(stage, ()))
        if saved.run_folder is not None:
            fingerprint = _fingerprint_after(
                fingerprint, stage, options=stage_options, inputs=stage_inputs.get(stage),
                stand_ins=stand_ins,
            )
        if not stage_options:
            continue
        result = _stage_result(stage, stage_options, stand_ins, choices, stage_fits, saved,
                               fingerprint)
        stages.append(result)
        for stand_in, option in result.choices.items():
            choices[stand_in][stage] = option
    return stages, choices, fingerprint


def _rows_fingerprint(rows: np.ndarray) -> str:
    contiguous = np.ascontiguousarray(rows)
    return sha256(contiguous.view(np.uint8)).hexdigest()


def _fingerprint_after(earlier: str, name: str, **inputs: object) -> str:
    return checkpoints.fingerprint_of(name, [], inputs, "", earlier_fingerprint=earlier)


def _stage_result(
    stage: str, options: list[str], stand_ins: dict[str, dict[str, int]],
    choices: dict[str, dict[str, str]], stage_fits: _StageFits, saved: _SearchCheckpoints,
    fingerprint: str,
) -> SearchStageResult:
    name = ("stage", stage)
    finished = saved.read(name, fingerprint)
    if finished is not None:
        return _stage_from(finished["stage_result"])

    trials: list[StageTrial] = []
    seconds = 0.0
    for stand_in, settings in stand_ins.items():
        for option in options:
            fit_name = (*name, stand_in, option)
            fields = partial(stage_fits.trial_fields, stage, stand_in, option,
                             choices[stand_in], settings)
            fit = saved.fit_result(fit_name, fingerprint, fields)
            seconds += fit["seconds"]
            if fit["trial"] is not None:
                trials.append(_trial_from(fit["trial"]))
            else:
                warn(f"{stand_in} has no Validation score and interval for {option} in "
                     f"{stage.replace('_', ' ')}. The search skips this option.", stacklevel=2)

    chosen = {}
    for stand_in in stand_ins:
        best = _best_trial(trials, stand_in)
        if best is not None:
            chosen[stand_in] = best.option
    stage_result = SearchStageResult(stage=stage, options=options, trials=trials,
                                     choices=chosen)
    if saved.run_folder is not None:
        saved.write(name, fingerprint, {"stage_result": asdict(stage_result),
                                        "seconds": seconds})
    return stage_result


def _trial_fields(option: str, stand_in: str, score: tuple[float, tuple[float, float]] | None
                  ) -> dict[str, object] | None:
    if score is None:
        return None
    loss, (lower, upper) = score
    if not all(map(isfinite, (loss, lower, upper))):
        return None
    return {"option": option, "stand_in": stand_in, "validation_score": float(loss),
            "validation_interval": (float(lower), float(upper))}


def _stage_from(fields: dict[str, object]) -> SearchStageResult:
    return SearchStageResult(stage=fields["stage"], options=fields["options"],
                             trials=[_trial_from(trial) for trial in fields["trials"]],
                             choices=fields["choices"])


def _trial_from(fields: dict[str, object]) -> StageTrial:
    return StageTrial(**{**fields, "validation_interval": tuple(fields["validation_interval"])})


def _candidate_from_checkpoint(fields: dict[str, object]) -> SearchCandidate:
    return SearchCandidate(
        **{**fields, "validation_interval": tuple(fields["validation_interval"])},
    )


def _best_trial(trials: list[StageTrial], stand_in: str,
                *, exclude_option: str | None = None) -> StageTrial | None:
    eligible = (trial for trial in trials
                if trial.stand_in == stand_in and trial.option != exclude_option)
    return min(eligible, key=lambda trial: trial.validation_score, default=None)


def _best_model_positions(candidates: list[SearchCandidate]) -> list[int]:
    best: dict[str, tuple[int, float, int]] = {}
    for position, candidate in enumerate(candidates):
        # Later rungs use larger Training samples and can use different Validation rows.
        rank = (-candidate.rung, candidate.validation_score, position)
        current = best.get(candidate.model)
        if current is None or rank < current:
            best[candidate.model] = rank
    return [position for _, _, position in nsmallest(RUNNER_UP_CHECK_MODELS, best.values())]


def _with_runner_up_checks(
    candidates: list[SearchCandidate], stages: list[SearchStageResult],
    model_stand_ins: dict[str, str],
    fit: Callable[[SearchCandidate, dict[str, str]],
                  tuple[SearchCandidate, tuple[float, float]] | None],
    saved: _SearchCheckpoints, fingerprint: str,
) -> list[SearchCandidate]:
    results = candidates.copy()
    checks = [stage for stage in stages if stage.stage in RUNNER_UP_STAGES]
    for position in _best_model_positions(candidates):
        candidate = candidates[position]
        stand_in = model_stand_ins[candidate.model]
        for stage in checks:
            runner_up = _best_trial(stage.trials, stand_in,
                                    exclude_option=stage.choices.get(stand_in))
            if runner_up is None:
                continue
            alternative = {**candidate.stage_choices, stage.stage: runner_up.option}
            candidate = _runner_up_result(candidate, stage.stage, alternative, fit, saved,
                                          fingerprint)
        results[position] = candidate
    return results


def _runner_up_result(
    baseline: SearchCandidate, stage: str, alternative: dict[str, str],
    fit: Callable[[SearchCandidate, dict[str, str]],
                  tuple[SearchCandidate, tuple[float, float]] | None],
    saved: _SearchCheckpoints, fingerprint: str,
) -> SearchCandidate:
    name = ("runner-up", baseline.model, stage)
    current = _fingerprint_after(fingerprint, stage, baseline=asdict(baseline),
                                 alternative=alternative)

    def comparison_fields() -> dict[str, object]:
        fit_baseline = replace(baseline, stage_choices=baseline.stage_choices.copy(),
                               settings=baseline.settings.copy())
        comparison = fit(fit_baseline, alternative.copy())
        if comparison is None:
            return {"candidate": None, "interval": None}
        trial, improvement = comparison
        return {"candidate": asdict(trial), "interval": improvement}

    result = saved.fit_result(name, current, comparison_fields)
    interval = result["interval"]
    if interval is None or not all(map(isfinite, interval)):
        warn(f"{baseline.model} has no paired Validation interval for the runner-up in "
             f"{stage.replace('_', ' ')}. The search keeps its current choice.", stacklevel=2)
    elif interval[0] > 0:
        return _candidate_from_checkpoint(result["candidate"])
    return baseline


def _pinned_result(
    model: str, family: str, choices: dict[str, str],
    fit: Callable[[str, str, dict[str, str]], SearchCandidate | None],
    saved: _SearchCheckpoints, fingerprint: str,
) -> SearchCandidate | None:
    def candidate_fields() -> dict[str, object]:
        candidate = fit(model, family, choices.copy())
        return {"candidate": asdict(candidate) if candidate is not None else None}

    result = saved.fit_result(("pinned", model), fingerprint, candidate_fields)
    if result["candidate"] is None:
        warn(f"Pinned model {model} has no Validation score. The search continues.",
             stacklevel=2)
        return None
    return _candidate_from_checkpoint(result["candidate"])
