"""Choose model variants in stages on the Validation part."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass, replace
from functools import partial
from heapq import nsmallest
from math import isfinite
from pathlib import Path
from time import perf_counter
from warnings import warn

import numpy as np

from . import checkpoints, paths
from .cache import stated_sample
from .checkpoints import ModelsCheckpoints
from .records import SearchCandidate, SearchStageResult, StageTrial
from .run_file import ALLOWED_VALUES
from .suite_models import (
    CHANCE_TYPES, EXPLANATORY_ROWS, ScoreRefusal, SkippedFitWarning, scoring_note,
)
from .text import duration_text

# The most Training rows used to fit a stage's stand-in models.
STAGE_TRAINING_ROWS = 50_000
# The number of trees fitted by the tree stand-in.
STAND_IN_TREES = 100
# The tree stand-in's maximum depth.
STAND_IN_DEPTH = 6
# The number of best models that check the runner-up choices.
RUNNER_UP_CHECK_MODELS = 3
# The fallback allowance in fits for a first run without a seconds-per-operation estimate, at
# the default budget; a larger budget reads as more fits in proportion.
FIRST_RUN_FITS = 60
# The budget a Run file that gives no `suite.budget` searches within: the minutes meant to keep
# explore within its 30 minutes at 1,000,000 rows by 40 columns, by stated cost.
DEFAULT_BUDGET_MINUTES = 20.0
SECONDS_IN_A_MINUTE = 60
MINUTES_IN_AN_HOUR = 60

STAGES = ("missing_values", "rote_features", "interactions", "predictors", "class_balance")
TREE_FAMILIES = frozenset({"single tree", "forests", "boosted trees"})
TREE_STAND_IN = "gradient_boosting"
# The tree stand-in's settings as its stated cost reads them: its trees and the leaves of a
# balanced tree of its depth.
TREE_STAND_IN_SETTINGS = {"iterations": STAND_IN_TREES, "leaves": 2 ** STAND_IN_DEPTH}
# Each stage's options are the choices `suite.pin` allows for it, by the pin's key.
STAGE_PINS = {"missing_values": "fills", "rote_features": "features",
              "interactions": "interactions", "predictors": "predictors",
              "class_balance": "weights"}
# Only a Target of classes has a class balance to choose.
CLASS_BALANCE_STAGE = "class_balance"
RUNNER_UP_STAGES = ("interactions", "predictors")


@dataclass(frozen=True, kw_only=True)
class Allowance:
    """A budget of `minutes` as the search spends it: `operations` at a finished run's seconds
    per operation, or, with none yet, `fits`. Exactly one of the two is given."""

    minutes: float
    operations: float | None
    fits: int | None


def stage_options_of(target_type: str) -> dict[str, list[str]]:
    """Each stage's options for a Target of `target_type`, in the stages' order: the choices
    `suite.pin` allows for it, the class balance's only for a Target of classes."""
    options = {}
    for stage in STAGES:
        if stage != CLASS_BALANCE_STAGE or target_type in CHANCE_TYPES:
            allowed = ALLOWED_VALUES["pin"][STAGE_PINS[stage]]
            options[stage] = [str(option) for option in allowed]
    return options


def budget_minutes_of(budget: str | None) -> float:
    """The minutes of a `suite.budget` the Run file's check has passed, such as
    "90 minutes", or the default budget's where the Run file gives none."""
    if budget is None:
        return DEFAULT_BUDGET_MINUTES
    return float(budget.split()[0])


def budget_text(minutes: float) -> str:
    """A budget as a person reads it, with its hours beside it from an hour up: "90 minutes
    (1.5 hours)", "20 minutes"."""
    text = duration_text(minutes, "minute")
    if minutes < MINUTES_IN_AN_HOUR:
        return text
    return f"{text} ({duration_text(minutes / MINUTES_IN_AN_HOUR, 'hour')})"


def allowance_of(budget: str | None, seconds_per_operation: float | None) -> Allowance:
    """The allowance of the budget `budget` (`budget_minutes_of`): its seconds over
    `seconds_per_operation`, a finished run's measured seconds against its stated operations;
    or, where there is no such rate, `FIRST_RUN_FITS` fits at the default budget and as many
    more, in proportion, as its minutes are more."""
    minutes = budget_minutes_of(budget)
    if seconds_per_operation is None:
        fits = round(FIRST_RUN_FITS * minutes / DEFAULT_BUDGET_MINUTES)
        return Allowance(minutes=minutes, operations=None, fits=fits)
    return Allowance(minutes=minutes, operations=minutes * SECONDS_IN_A_MINUTE
                     / seconds_per_operation, fits=None)


def split_allowance(allowance: float, costs: Mapping[str, float]) -> dict[str, float]:
    """The allowance `allowance` split over the stages of `costs`, in their order, each by its
    stated cost's share of theirs together; evenly where none states a cost."""
    total = sum(costs.values())
    if total <= 0:
        return {stage: allowance / len(costs) for stage in costs}
    return {stage: allowance * cost / total for stage, cost in costs.items()}


def past_budget_warning(budget_minutes: float, seconds: float) -> str | None:
    """The warning that a search which took `seconds` went past its budget of
    `budget_minutes`, or None within it. The budget guides the search and never stops it."""
    if seconds <= budget_minutes * SECONDS_IN_A_MINUTE:
        return None
    took = f"{seconds / SECONDS_IN_A_MINUTE:.1f} minutes"
    return (f"The search took {took}, past its budget of {budget_text(budget_minutes)}. "
            "It still ran every stage to the end: the budget guides how much the search "
            "tries and never stops it. Give a larger suite.budget for the search to plan "
            "for more time (the Statistics guide's \"The search budget\" entry).")


class _FitSeconds:
    """The seconds the search's fits have taken, a fit saved in an earlier sitting counted at
    the seconds it took then."""

    def __init__(self) -> None:
        self.seconds = 0.0


def _saved_fit(saved: ModelsCheckpoints, name: tuple[str, ...], fingerprint: str,
               fit_fields: Callable[[], dict[str, object]],
               spent: _FitSeconds) -> dict[str, object]:
    """Recover a completed fit or save the next fit's fields and elapsed seconds, counting
    its seconds in `spent` either way."""
    result = saved.read(name, fingerprint)
    if result is None:
        started = perf_counter()
        result = {**fit_fields(), "seconds": perf_counter() - started}
        saved.write(name, fingerprint, result)
    spent.seconds += result["seconds"]
    return result


@dataclass(frozen=True, kw_only=True)
class _StageFits:
    """Score stage options against the same Training sample and full Validation part."""

    training: np.ndarray
    validation: np.ndarray
    fit: Callable[[str, str, dict[str, str], dict[str, int], np.ndarray, np.ndarray],
                  tuple[float, tuple[float, float]] | ScoreRefusal | None]

    def trial_fields(self, stage: str, stand_in: str, option: str,
                     choices: dict[str, str], settings: dict[str, int]) -> dict[str, object]:
        """The trial's fields, None where it has no usable score, with the refusal that
        stopped its scoring, such as a fit predicting missing values, where one did."""
        score = self.fit(stage, stand_in, {**choices, stage: option}, settings.copy(),
                         self.training, self.validation)
        if isinstance(score, ScoreRefusal):
            return {"trial": None, "refusal": score.reason}
        return {"trial": _trial_fields(option, stand_in, score)}


def run_search(
    target_type: str, options: Mapping[str, Sequence[str]], training: np.ndarray,
    validation: np.ndarray, *,
    models: Mapping[str, str],
    fit_stage: Callable[[str, str, dict[str, str], dict[str, int], np.ndarray, np.ndarray],
                        tuple[float, tuple[float, float]] | ScoreRefusal | None],
    halve: Callable[[dict[str, dict[str, str]]], list[SearchCandidate]],
    check_runner_up: Callable[
        [SearchCandidate, dict[str, str]],
        tuple[SearchCandidate, tuple[float, float]] | ScoreRefusal | None] | None = None,
    pinned: Mapping[str, dict[str, str]] | None = None,
    fit_pinned: Callable[[str, str, dict[str, str]],
                         SearchCandidate | ScoreRefusal | None] | None = None,
    seed: int = 0, run_folder: Path | None = None, input_fingerprint: str = "",
    stage_inputs: Mapping[str, object] | None = None, checkpoint_scope: str = "",
    model_inputs: Callable[[str, dict[str, str]], object] | None = None,
    budget_minutes: float = DEFAULT_BUDGET_MINUTES,
) -> tuple[list[SearchStageResult], list[SearchCandidate]]:
    """Choose options for each stand-in, hand those choices to halving, and recheck runners-up.

    Smaller Validation loss wins a stage, even when the intervals overlap. Each stage fit
    gets the same Training sample and all Validation rows. A fit can return a ScoreRefusal
    or None when it cannot be scored. When none of a stand-in's options has a score and
    interval, that stage adds no choice for it. Ties keep the earlier option. Halving gets
    one set of frozen choices per unpinned model. A runner-up fit returns the candidate
    and an interval for the loss reduction on the same Validation rows.

    For Checkpoints, supply a distinct `checkpoint_scope` per Target and an `input_fingerprint`
    covering the data and common fit inputs. Put JSON values read by just one stage under its
    name in `stage_inputs`, and final model settings under "models". For a change affecting
    just one model, `model_inputs` gives its additional inputs at its chosen stages and
    None for a model whose previous Checkpoints still apply. Reusing a fingerprint
    reuses completed fits, including fits within an interrupted stage. Changed stage inputs
    invalidate that stage and the stages after it. The halving's fits are not saved, so a
    resumed search runs `halve` again.

    The search runs to the end whatever it costs. Where its fits took longer than
    `budget_minutes` (a fit saved in an earlier sitting counted at the seconds it took then),
    it warns once, at the end (`past_budget_warning`).
    """
    if pinned is None:
        pinned = {}
    if stage_inputs is None:
        stage_inputs = {}
    saved = ModelsCheckpoints(run_folder=run_folder, scope=("search", checkpoint_scope))
    unpinned = {model: family for model, family in models.items() if model not in pinned}
    stages: list[SearchStageResult] = []
    candidates: list[SearchCandidate] = []
    fingerprint = input_fingerprint
    spent = _FitSeconds()
    if run_folder is not None:
        fingerprint = checkpoints.fingerprint_of(
            "search", [input_fingerprint], {
                "target_type": target_type, "seed": seed,
                "training": checkpoints.rows_fingerprint(training),
                "validation": checkpoints.rows_fingerprint(validation),
            }, paths.toolbox_version(), earlier_fingerprint="",
        )
    else:
        model_inputs = None

    if unpinned:
        explanatory = EXPLANATORY_ROWS[target_type]
        stages, choices, earlier = _choose_stages(
            explanatory, options, training, validation, fit_stage, saved, fingerprint,
            stage_inputs, seed, spent,
        )
        model_stand_ins = {
            model: TREE_STAND_IN if family in TREE_FAMILIES else explanatory
            for model, family in unpinned.items()
        }
        started = perf_counter()
        candidates = halve({model: choices[stand_in].copy()
                            for model, stand_in in model_stand_ins.items()})
        spent.seconds += perf_counter() - started
        if check_runner_up is not None:
            candidates = _with_runner_up_checks(
                candidates, stages, model_stand_ins, check_runner_up, saved,
                _fingerprint_after(earlier, "models", inputs=stage_inputs.get("models")),
                spent, model_inputs,
            )

    candidates += _pinned_candidates(models, pinned, fit_pinned, saved, fingerprint,
                                     stage_inputs, spent, model_inputs)
    warning = past_budget_warning(budget_minutes, spent.seconds)
    if warning is not None:
        warn(warning, stacklevel=2)
    return stages, candidates


def _choose_stages(
    explanatory: str, options: Mapping[str, Sequence[str]], training: np.ndarray,
    validation: np.ndarray,
    fit_stage: Callable[[str, str, dict[str, str], dict[str, int], np.ndarray, np.ndarray],
                        tuple[float, tuple[float, float]] | ScoreRefusal | None],
    saved: ModelsCheckpoints, fingerprint: str, stage_inputs: Mapping[str, object], seed: int,
    spent: _FitSeconds,
) -> tuple[list[SearchStageResult], dict[str, dict[str, str]], str]:
    stand_ins = _stand_ins_of(explanatory)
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
                               fingerprint, spent)
        stages.append(result)
        for stand_in, option in result.choices.items():
            choices[stand_in][stage] = option
    return stages, choices, fingerprint


def _stand_ins_of(explanatory: str) -> dict[str, dict[str, int]]:
    """The stages' stand-in models, in the order each stage fits them, with their settings."""
    return {explanatory: {},
            TREE_STAND_IN: {"trees": STAND_IN_TREES, "depth": STAND_IN_DEPTH}}


def stage_fit_losses(target_type: str, stages: list[SearchStageResult]) -> list[float | None]:
    """The Validation loss of each stage fit `run_search` made for `stages`, in the order it
    made them, None where a fit had no score: a fit read from its Checkpoint counted as one
    made, so a resumed search gives the same losses as one never stopped."""
    stand_ins = _stand_ins_of(EXPLANATORY_ROWS[target_type])
    losses = []
    for stage in stages:
        scores = {(trial.stand_in, trial.option): trial.validation_score
                  for trial in stage.trials}
        for stand_in in stand_ins:
            losses += [scores.get((stand_in, option)) for option in stage.options]
    return losses


def _fingerprint_after(earlier: str, name: str, **inputs: object) -> str:
    return checkpoints.fingerprint_of(name, [], inputs, "", earlier_fingerprint=earlier)


def _stage_result(
    stage: str, options: list[str], stand_ins: dict[str, dict[str, int]],
    choices: dict[str, dict[str, str]], stage_fits: _StageFits, saved: ModelsCheckpoints,
    fingerprint: str, spent: _FitSeconds,
) -> SearchStageResult:
    name = ("stage", stage)
    finished = saved.read(name, fingerprint)
    if finished is not None:
        spent.seconds += finished["seconds"]
        for message in finished.get("skipped", []):
            warn(message, SkippedFitWarning, stacklevel=2)
        return _stage_from(finished["stage_result"])

    trials: list[StageTrial] = []
    skipped = []
    stage_spent = _FitSeconds()
    for stand_in, settings in stand_ins.items():
        for option in options:
            fit_name = (*name, stand_in, option)
            fields = partial(stage_fits.trial_fields, stage, stand_in, option,
                             choices[stand_in], settings)
            fit = _saved_fit(saved, fit_name, fingerprint, fields, stage_spent)
            if fit["trial"] is not None:
                trials.append(_trial_from(fit["trial"]))
            else:
                refusal = fit.get("refusal", "")
                scope = " only for this stand-in" if refusal else ""
                message = (f"{stand_in} has no Validation score and interval with option "
                           f"{option} at the {stage.replace('_', ' ')} stage. The search "
                           f"skips this option{scope}.{scoring_note(refusal)}")
                skipped.append(message)
                warn(message, SkippedFitWarning, stacklevel=2)

    chosen = {}
    for stand_in in stand_ins:
        best = _best_trial(trials, stand_in)
        if best is not None:
            chosen[stand_in] = best.option
    stage_result = SearchStageResult(stage=stage, options=options, trials=trials,
                                     choices=chosen)
    if saved.run_folder is not None:
        payload = {"stage_result": asdict(stage_result), "seconds": stage_spent.seconds}
        if skipped:
            payload["skipped"] = skipped
        saved.write(name, fingerprint, payload)
    spent.seconds += stage_spent.seconds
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
                  tuple[SearchCandidate, tuple[float, float]] | ScoreRefusal | None],
    saved: ModelsCheckpoints, fingerprint: str, spent: _FitSeconds,
    model_inputs: Callable[[str, dict[str, str]], object] | None,
) -> list[SearchCandidate]:
    results = candidates.copy()
    checks = [stage for stage in stages if stage.stage in RUNNER_UP_STAGES]
    for position in _best_model_positions(candidates):
        candidate = candidates[position]
        stand_in = model_stand_ins[candidate.model]
        current = _model_fingerprint(fingerprint, candidate.model, candidate.stage_choices,
                                     model_inputs)
        for stage in checks:
            runner_up = _best_trial(stage.trials, stand_in,
                                    exclude_option=stage.choices.get(stand_in))
            if runner_up is None:
                continue
            alternative = {**candidate.stage_choices, stage.stage: runner_up.option}
            candidate = _runner_up_result(candidate, stage.stage, alternative, fit, saved,
                                          current, spent)
        results[position] = candidate
    return results


def _runner_up_result(
    baseline: SearchCandidate, stage: str, alternative: dict[str, str],
    fit: Callable[[SearchCandidate, dict[str, str]],
                  tuple[SearchCandidate, tuple[float, float]] | ScoreRefusal | None],
    saved: ModelsCheckpoints, fingerprint: str, spent: _FitSeconds,
) -> SearchCandidate:
    name = ("runner-up", baseline.model, stage)
    current = _fingerprint_after(fingerprint, stage, baseline=asdict(baseline),
                                 alternative=alternative)

    def comparison_fields() -> dict[str, object]:
        fit_baseline = replace(baseline, stage_choices=baseline.stage_choices.copy(),
                               settings=baseline.settings.copy())
        comparison = fit(fit_baseline, alternative.copy())
        if isinstance(comparison, ScoreRefusal):
            return {"candidate": None, "interval": None, "refusal": comparison.reason}
        if comparison is None:
            return {"candidate": None, "interval": None}
        trial, improvement = comparison
        return {"candidate": asdict(trial), "interval": improvement}

    result = _saved_fit(saved, name, current, comparison_fields, spent)
    interval = result["interval"]
    if interval is None or not all(map(isfinite, interval)):
        warn(f"{baseline.model} has no paired Validation interval for the runner-up in "
             f"{stage.replace('_', ' ')}.{scoring_note(result.get('refusal', ''))} "
             "The search keeps its current choice.", SkippedFitWarning, stacklevel=2)
    elif interval[0] > 0:
        return _candidate_from_checkpoint(result["candidate"])
    return baseline


def _model_fingerprint(earlier: str, model: str, choices: dict[str, str],
                       model_inputs: Callable[[str, dict[str, str]], object] | None) -> str:
    """Extend only the affected model's Checkpoints, keeping earlier stage fits valid."""
    if model_inputs is None:
        return earlier
    inputs = model_inputs(model, choices)
    if inputs is None:
        return earlier
    return _fingerprint_after(earlier, model, inputs=inputs)


def _pinned_candidates(
    models: Mapping[str, str], pinned: Mapping[str, dict[str, str]],
    fit_pinned: Callable[[str, str, dict[str, str]],
                         SearchCandidate | ScoreRefusal | None] | None,
    saved: ModelsCheckpoints, fingerprint: str, stage_inputs: Mapping[str, object],
    spent: _FitSeconds, model_inputs: Callable[[str, dict[str, str]], object] | None,
) -> list[SearchCandidate]:
    candidates = []
    for model, family in models.items():
        if model not in pinned:
            continue
        if fit_pinned is None:
            warn(f"No fit was supplied for pinned model {model}.", stacklevel=3)
            continue
        current = _model_fingerprint(fingerprint, model, pinned[model], model_inputs)
        candidate = _pinned_result(model, family, pinned[model], fit_pinned, saved,
                                   current, stage_inputs, spent)
        if candidate is not None:
            candidates.append(candidate)
    return candidates


def _pinned_result(
    model: str, family: str, choices: dict[str, str],
    fit: Callable[[str, str, dict[str, str]], SearchCandidate | ScoreRefusal | None],
    saved: ModelsCheckpoints, fingerprint: str, stage_inputs: Mapping[str, object],
    spent: _FitSeconds,
) -> SearchCandidate | None:
    pin_fingerprint = _fingerprint_after(fingerprint, "pinned", family=family, choices=choices,
                                         inputs=dict(stage_inputs))

    def candidate_fields() -> dict[str, object]:
        candidate = fit(model, family, choices.copy())
        if isinstance(candidate, ScoreRefusal):
            return {"candidate": None, "refusal": candidate.reason}
        return {"candidate": asdict(candidate) if candidate is not None else None}

    result = _saved_fit(saved, ("pinned", model), pin_fingerprint, candidate_fields, spent)
    if result["candidate"] is None:
        warn(f"Pinned model {model} has no Validation score. The search continues."
             f"{scoring_note(result.get('refusal', ''))}", SkippedFitWarning, stacklevel=2)
        return None
    return _candidate_from_checkpoint(result["candidate"])
