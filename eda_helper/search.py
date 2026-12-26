"""Choose model variants in stages on the Validation part."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass, replace
from functools import partial
from heapq import nsmallest
from itertools import chain
from math import isfinite
from pathlib import Path
from time import perf_counter
from warnings import warn

import numpy as np

from . import checkpoints, paths
from .cache import stated_sample
from .checkpoints import ModelsCheckpoints
from .records import SearchCandidate, SearchStageResult, StageComparison, StageTrial
from .run_file import ALLOWED_VALUES
from .suite_models import (
    CHANCE_TYPES, EXPLANATORY_ROWS, ScoreRefusal, SkippedFitWarning, scoring_note,
)
from .text import MINUS, TINY_NUMBER, duration_text, number_text

# The most Training rows used to fit a stage's stand-in models.
STAGE_TRAINING_ROWS = 50_000
# The number of trees fitted by the tree stand-in.
STAND_IN_TREES = 100
# The tree stand-in's maximum depth.
STAND_IN_DEPTH = 6
# The number of best models that check their runner-up interactions.
RUNNER_UP_CHECK_MODELS = 3
# The fits the default budget reads as, in every run and on every computer; a larger budget
# reads as more in proportion.
DEFAULT_BUDGET_FITS = 60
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
              "class_balance": "weights", "preparation": "preparation"}
# Only a Target of classes has a class balance to choose.
CLASS_BALANCE_STAGE = "class_balance"
PREDICTORS_STAGE = "predictors"
RUNNER_UP_STAGE = "interactions"
# k-nearest neighbours, the model that compares its Predictor lists with its own scores, and the
# stage it does so in, after every stand-in's: its choice is one of the predictors stage.
NEIGHBOUR_MODEL = "knn"
NEIGHBOUR_STAGE = "knn_predictors"
# The stage that gives each Family one Predictor list, after every other: its trials name the
# models fitted, its choices and comparisons the Family. It makes no fit.
FAMILY_STAGE = "family_predictors"
# Its list of every Predictor read through the principal components of their design.
REDUCED_LIST = "reduced"
# The Predictor list only a pin has a model read, which no stage tries: the Markov blanket the
# Run plan found for the Target.
PINNED_LIST = "blanket"
# The Predictor list the plain fit reads, which the search keeps unless another is shown better.
EVERY_PREDICTOR = "full"
# What each Predictor list the stages try holds, in words.
LIST_WORDS = {
    EVERY_PREDICTOR: "every Predictor",
    "pruned": "those your pruning Decisions keep",
    "elastic_net": "those an elastic net keeps",
    "grid": "those the one-Predictor tests keep",
    "mutual_information": "those that tell something of the Target when read alone, by a curve "
                          "as well as a straight line",
    "relief": "those that differ more between two similar rows when their Target values differ "
              "than when they are the same (ReliefF)",
    "stability": "those a lasso keeps choosing on random halves of the rows (stability "
                 "selection)"}
# The stage in which each model that scaling can change compares, by its own scores, its number
# columns scaled as they are ("standard") with the skewed ones straightened first
# ("normalized"). It comes after every list is chosen, and the settings follow it.
PREPARATION_STAGE = "preparation"
STANDARD = "standard"
NORMALIZED = "normalized"
# The option each paired stage keeps unless another is shown better.
KEPT_OPTIONS = {PREDICTORS_STAGE: EVERY_PREDICTOR, PREPARATION_STAGE: STANDARD}
# The rule for a preparation, as the Report and the Model cards say it.
PREPARATION_RULE = (
    "Choosing a preparation, the search keeps standard unless normalized is shown better: the "
    "paired Validation interval for how much lower its loss is must lie wholly above 0.")
# The rule for every choice of a Predictor list, as the Report and the Model cards say it.
PREDICTOR_LIST_RULE = (
    "Choosing between Predictor lists, the search keeps every Predictor unless another list is "
    "shown better: the paired Validation interval for how much lower its loss is, with both "
    "lists scored on the same rows, must lie wholly above 0. Where no such interval can be "
    "made, the search takes the list with the smallest loss.")
# What the rule changed, as the Model cards say it.
PREDICTOR_LIST_CHANGE = (
    "This rule is new in version 0.5: version 0.4 took the list with the smallest loss, even "
    "when the interval for the difference held 0, so the full list could score as well. Also "
    "new in version 0.5, the models of a Family share one list, chosen by the same rule: every "
    "Predictor, unless the Family's best fit on another list is shown better than its best fit "
    "on every Predictor. Version 0.4 gave every tree model one list and every other model "
    "another. So a model's list, its scores and which model is chosen can differ from version "
    "0.4's.")
# Why a Family leans toward the full list on many rows, as its Model cards and Report say it.
FAMILY_SAMPLE_NOTE = (
    f"Past {STAGE_TRAINING_ROWS:,} Training rows, the search's fits on each list read a "
    f"sample of {STAGE_TRAINING_ROWS:,} rows, and the plain fits read them all. A Family's "
    "comparison can set a fit on that sample against one on every row, which favours the full "
    "list.")

# How much a second fit lowers the first one's Validation loss, with the paired interval; the
# refusal, or None, where the two can't be compared.
PairedGain = tuple[float, tuple[float, float]] | ScoreRefusal | None
# `run_search`'s `family_fits` and `compare_family`.
FamilyFits = Callable[[str, dict[str, dict[str, str]]], list[StageTrial]]
FamilyComparison = Callable[[str, StageTrial, StageTrial], PairedGain]


@dataclass(frozen=True, kw_only=True)
class PreparationFits:
    """What the preparation stage asks for: `models` names those of the models given, each with
    its choices so far, that have a column to straighten; `fit` and `compare` are `run_search`'s
    `fit_stage` and `compare_lists` for that stage. Its fits read `training`, every Training
    row, as each model's plain fit does, so that fit can be one of the two compared."""

    training: np.ndarray
    models: Callable[[dict[str, dict[str, str]]], list[str]]
    fit: Callable[[str, str, dict[str, str], dict[str, int], np.ndarray, np.ndarray],
                  tuple[float, tuple[float, float]] | ScoreRefusal | None]
    compare: Callable[[str, dict[str, str], dict[str, str], dict[str, int], np.ndarray,
                       np.ndarray], PairedGain]


@dataclass(frozen=True, kw_only=True)
class Allowance:
    """A budget of `minutes` and the `fits` the search reads it as."""

    minutes: float
    fits: int


def stage_options_of(target_type: str) -> dict[str, list[str]]:
    """Each stage's options for a Target of `target_type`, in the stages' order: the choices
    `suite.pin` allows any model for it, the class balance's only for a Target of classes, and
    the preparation's with what it allows some models alone (`can_straighten`)."""
    options = {}
    for stage, key in STAGE_PINS.items():
        if stage != CLASS_BALANCE_STAGE or target_type in CHANCE_TYPES:
            options[stage] = [str(option) for option in ALLOWED_VALUES["pin"][key]]
    options[PREPARATION_STAGE].append(NORMALIZED)
    return options


def can_straighten(model: str) -> bool:
    """Whether `model` has a preparation to choose: one whose predictions straightening a
    column can change, and that was measured to gain from it."""
    own = ALLOWED_VALUES["pin_by_model"].get(model, {})
    return NORMALIZED in own.get(STAGE_PINS[PREPARATION_STAGE], [])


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


def allowance_of(budget: str | None) -> Allowance:
    """The allowance of the budget `budget` (`budget_minutes_of`): `DEFAULT_BUDGET_FITS` fits at
    the default budget, and more or fewer in proportion to its minutes. No measured speed is
    read, so the same rows and settings try the same candidates on any
    computer."""
    minutes = budget_minutes_of(budget)
    return Allowance(minutes=minutes,
                     fits=round(DEFAULT_BUDGET_FITS * minutes / DEFAULT_BUDGET_MINUTES))


def candidates_bought(budget: str | None, stage_options: int, fits_per_candidate: float,
                      model_count: int) -> float:
    """How many candidates, each at its model's defaults, `budget` buys one Target's halving,
    at `fits_per_candidate` fits each: what is left after both stand-ins' fits of the stages'
    `stage_options` options, and at least one for each of the `model_count` models. kNN's own
    few list fits are not taken off, so they leave every other model's candidates as they
    were."""
    left = allowance_of(budget).fits - 2 * stage_options
    return max(left / fits_per_candidate, model_count)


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
    # The loss's name (`loss_name_of`), for a comparison's reason.
    measure: str
    fit: Callable[[str, str, dict[str, str], dict[str, int], np.ndarray, np.ndarray],
                  tuple[float, tuple[float, float]] | ScoreRefusal | None]
    compare: Callable[[str, dict[str, str], dict[str, str], dict[str, int], np.ndarray,
                       np.ndarray], PairedGain] | None

    def trial_fields(self, stage: str, stand_in: str, option: str,
                     choices: dict[str, str], settings: dict[str, int]) -> dict[str, object]:
        """The trial's fields, None where it has no usable score, with the refusal that
        stopped its scoring, such as a fit predicting missing values, where one did."""
        score = self.fit(stage, stand_in, {**choices, _choice_stage_of(stage): option},
                         settings.copy(), self.training, self.validation)
        if isinstance(score, ScoreRefusal):
            return {"trial": None, "refusal": score.reason}
        return {"trial": _trial_fields(option, stand_in, score)}

    def is_paired_stage(self, stage: str, options: list[str]) -> bool:
        """Whether `stage` compares the option it would keep with the best other before it
        chooses."""
        return self.compare is not None and KEPT_OPTIONS.get(_choice_stage_of(stage)) in options

    def comparison_fields(self, stage: str, stand_in: str, alternative: str,
                          choices: dict[str, str], settings: dict[str, int], *,
                          losses: dict[str, float]) -> dict[str, object]:
        """The fields of the StageComparison of the option `stage` keeps with `alternative`,
        under "comparison", its gain and interval None without a usable paired interval.
        `losses` is each scored option's Validation loss."""
        gain = None
        choice_stage = _choice_stage_of(stage)
        kept = KEPT_OPTIONS[choice_stage]
        if kept in losses:
            gain = self.compare(stand_in, {**choices, choice_stage: kept},
                                {**choices, choice_stage: alternative}, settings.copy(),
                                self.training, self.validation)
        if stage == PREPARATION_STAGE:
            comparison = _preparation_comparison_of(stand_in, alternative, gain, losses,
                                                    self.measure)
        else:
            comparison = _comparison_of(stand_in, alternative, gain, losses, self.measure)
        return {"comparison": asdict(comparison)}


def _choice_stage_of(stage: str) -> str:
    """The stage whose choice `stage` makes: the predictors stage's for kNN's own comparison."""
    return PREDICTORS_STAGE if stage == NEIGHBOUR_STAGE else stage


def list_stage_of(stand_in: str) -> str:
    """The stage that compares the Predictor lists of `stand_in`, a stand-in model or kNN."""
    return NEIGHBOUR_STAGE if stand_in == NEIGHBOUR_MODEL else PREDICTORS_STAGE


def reads_reduced(choices: Mapping[str, str]) -> bool:
    """Whether stage `choices` have kNN read its Predictors' principal components."""
    return choices.get(PREDICTORS_STAGE) == REDUCED_LIST


def loss_name_of(target_type: str) -> str:
    """What the search's Validation loss is for a Target of `target_type`: the measure its
    leaderboards rank first (log loss across every class), counted so smaller is better."""
    if target_type not in CHANCE_TYPES:
        return "median miss"
    return ("negative of AUC, so a lower loss is a higher AUC" if target_type == "boolean" else
            "log loss")


def _comparison_of(chosen_for: str, alternative: str, gain: PairedGain,
                   losses: dict[str, float], measure: str,
                   fitted: dict[str, str] | None = None) -> StageComparison:
    """The comparison of every Predictor with the list `alternative` for `chosen_for`, a
    stand-in, kNN or a Family, its gain and interval None where `gain`, what pairing the two
    gave, has no usable interval. `losses` is each scored list's Validation loss, in
    `measure`. For a Family, `fitted` names the model whose fit has that loss, by list."""
    why = scoring_note(gain.reason) if isinstance(gain, ScoreRefusal) else ""
    if EVERY_PREDICTOR not in losses:
        why = " The full list has no Validation score."
    difference, interval = _usable_gain_of(gain)
    return StageComparison(
        stand_in=chosen_for, current=EVERY_PREDICTOR, alternative=alternative,
        gain=difference, interval=interval,
        reason=_comparison_reason(chosen_for, alternative, difference, interval, why, losses,
                                  measure, fitted))


def _usable_gain_of(gain: PairedGain
                    ) -> tuple[float | None, tuple[float, float] | None]:
    """The gain and its interval that pairing two fits gave, both None where not finite."""
    if not isinstance(gain, tuple) or not all(map(isfinite, (gain[0], *gain[1]))):
        return None, None
    return float(gain[0]), (float(gain[1][0]), float(gain[1][1]))


def _preparation_comparison_of(model: str, alternative: str, gain: PairedGain,
                               losses: dict[str, float], measure: str) -> StageComparison:
    """The comparison of `model` on its number columns scaled as they are with it on the skewed
    ones straightened, `alternative`; the rest are `_comparison_of`'s."""
    difference, interval = _usable_gain_of(gain)
    if interval is None:
        why = scoring_note(gain.reason) if isinstance(gain, ScoreRefusal) else ""
        if STANDARD not in losses:
            why = f" The {STANDARD} preparation has no Validation score."
        reason = (f"{model} has no paired Validation interval to compare its number columns as "
                  f"they are ({STANDARD}) with its skewed ones straightened first "
                  f"({alternative}).{why} So the search kept {STANDARD}.")
    else:
        measured = _measured_text_of(difference, interval, measure,
                                     f"{number_text(losses[alternative])}",
                                     f"{number_text(losses[STANDARD])}")
        if interval[0] > 0:
            reason = (f"For {model}, {alternative} (each skewed number column straightened "
                      f"first) was shown better than {STANDARD} (every number column as it is) "
                      f"on these Validation rows. {measured}, wholly above 0. So the search "
                      "took it.")
        else:
            reason = (f"For {model}, {alternative} (each skewed number column straightened "
                      "first) has the smaller loss but was not shown better than "
                      f"{STANDARD} (every number column as it is). {measured}, not wholly "
                      f"above 0. So the search kept {STANDARD}.")
    return StageComparison(stand_in=model, current=STANDARD, alternative=alternative,
                           gain=difference, interval=interval, reason=reason)


def _measured_text_of(gain: float, interval: tuple[float, float], measure: str, lower: str,
                      higher: str) -> str:
    """How much lower one fit's loss, `lower`, was than another's, `higher`, with the paired
    interval, as sentences whose last is left open."""
    return (f"Its Validation loss (the {measure}) was {number_text(gain)} lower on these "
            f"rows, {lower} against {higher}. The paired Validation interval for that "
            f"difference is from {_interval_end_text(interval[0])} to "
            f"{_interval_end_text(interval[1])}")


def _comparison_reason(chosen_for: str, alternative: str, gain: float | None,
                       interval: tuple[float, float] | None, why: str,
                       losses: dict[str, float], measure: str,
                       fitted: dict[str, str] | None) -> str:
    """Which Predictor list was taken for `chosen_for` and why; `why` says what stopped the
    comparison, where something did. The rest are `_comparison_of`'s."""
    # kNN's comparison and a Family's come after the predictors stage, so they name the search.
    decider = "predictors stage"
    if fitted is not None or chosen_for == NEIGHBOUR_MODEL:
        decider = "search"
    whose, made_by = chosen_for, {}
    if fitted is not None:
        whose = f"the {chosen_for} Family"
        made_by = {option: f" ({model}'s fit)" for option, model in fitted.items()}
    components = (" (the principal components of every Predictor)"
                  if alternative == REDUCED_LIST else "")
    if interval is None:
        opening = whose if fitted is None else f"The {chosen_for} Family"
        return (f"{opening} has no paired Validation interval to compare the full list "
                f"(every Predictor) with the {alternative} list{components}, which has the "
                f"smallest loss{made_by.get(alternative, '')}.{why} The {decider} took the "
                f"{alternative} list on its loss alone.")
    measured = _measured_text_of(
        gain, interval, measure,
        f"{number_text(losses[alternative])}{made_by.get(alternative, '')}",
        f"{number_text(losses[EVERY_PREDICTOR])}{made_by.get(EVERY_PREDICTOR, '')}")
    if fitted is not None and fitted[EVERY_PREDICTOR] != fitted[alternative]:
        measured = (f"These are fits of two different models, and {fitted[alternative]} on the "
                    f"{alternative} list scored lower on these rows, so the difference isn't "
                    f"the list's alone. {measured}")
    if interval[0] > 0:
        return (f"For {whose}, the {alternative} list{components} was shown better than the "
                f"full list (every Predictor) on these Validation rows. {measured}, wholly "
                f"above 0. So the {decider} took it.")
    return (f"For {whose}, the {alternative} list{components} has the smallest loss but was "
            f"not shown better than the full list (every Predictor). {measured}, not wholly "
            f"above 0. So the {decider} kept the full list.")


def _interval_end_text(end: float) -> str:
    """An end of a comparison's interval, its digits kept where it is close to 0: the choice
    rests on its side of 0."""
    if abs(end) < TINY_NUMBER:
        return number_text(end, pastable=True).replace("-", MINUS)
    return number_text(end)


def stand_in_of(family: str, target_type: str) -> str:
    """The stand-in model whose stage choices a model of `family` takes."""
    return TREE_STAND_IN if family in TREE_FAMILIES else EXPLANATORY_ROWS[target_type]


def run_search(
    target_type: str, options: Mapping[str, Sequence[str]], training: np.ndarray,
    validation: np.ndarray, *,
    models: Mapping[str, str],
    fit_stage: Callable[[str, str, dict[str, str], dict[str, int], np.ndarray, np.ndarray],
                        tuple[float, tuple[float, float]] | ScoreRefusal | None],
    halve: Callable[[dict[str, dict[str, str]]], list[SearchCandidate]],
    compare_lists: Callable[
        [str, dict[str, str], dict[str, str], dict[str, int], np.ndarray, np.ndarray],
        PairedGain] | None = None,
    check_runner_up: Callable[
        [SearchCandidate, dict[str, str]],
        tuple[SearchCandidate, tuple[float, float]] | ScoreRefusal | None] | None = None,
    pinned: Mapping[str, dict[str, str]] | None = None,
    fit_pinned: Callable[[str, str, dict[str, str]],
                         SearchCandidate | ScoreRefusal | None] | None = None,
    seed: int = 0, run_folder: Path | None = None, input_fingerprint: str = "",
    stage_inputs: Mapping[str, object] | None = None, checkpoint_scope: str = "",
    model_inputs: Callable[[str, dict[str, str]], object] | None = None,
    neighbour_lists: Callable[[dict[str, str]], list[str]] | None = None,
    distinct_lists: Callable[[dict[str, str]], list[str]] | None = None,
    keep_stages: Callable[[list[SearchStageResult]], None] | None = None,
    family_fits: FamilyFits | None = None,
    compare_family: FamilyComparison | None = None,
    preparations: PreparationFits | None = None,
    budget_minutes: float = DEFAULT_BUDGET_MINUTES,
) -> tuple[list[SearchStageResult], list[SearchCandidate]]:
    """Choose options for each stand-in, hand those choices to halving, and recheck runners-up.

    Smaller Validation loss wins a stage, even when the intervals overlap, in every stage
    but the predictors stage. There, given `compare_lists`, a stand-in keeps every Predictor
    (the "full" list) unless the list with the smallest loss is shown better. `compare_lists`
    is asked once for each stand-in where another list than "full" has the smallest loss. It
    gets the choices with "full", then those with the other list. It gives the loss of "full"
    less the other list's and the paired interval of that gain, which must lie wholly above
    0. Without a score for "full" or a finite paired interval, the smallest loss wins with a
    warning. `SearchStageResult.comparisons` keeps each comparison with its reason. Each stage
    fit gets the same Training sample and all Validation rows. A fit can return a ScoreRefusal
    or None when it cannot be scored. When none of a stand-in's options has a score and
    interval, that stage adds no choice for it. Ties keep the earlier option. Halving gets one
    set of frozen choices per unpinned model. Then up to three models check the runner-up for
    interactions, never one for Predictors. A runner-up fit returns the candidate and an
    interval for the loss reduction on the same Validation rows.

    Given `neighbour_lists`, an unpinned kNN then chooses its own Predictor list, by its own
    scores and the predictors stage's rule. `neighbour_lists` gives the lists it compares at
    its frozen choices, "full" first. That comparison is the last of the stages returned,
    NEIGHBOUR_STAGE unless a Family's choice follows it.

    Given `family_fits` and `compare_family`, the unpinned models of each Family then share one
    Predictor list, in place of the stand-ins' (FAMILY_STAGE, the last of the stages returned).
    `family_fits` gives the scored fits already made of a Family's models, given each model's
    choices so far, with the model as each trial's `stand_in`. `compare_family` gives the loss
    of the Family's best fit on every Predictor less that of its best on another list, as
    `compare_lists` does, and the predictors stage's rule decides. It is asked only where the
    other list has the smaller loss. A Family with no fit on another list keeps every Predictor.
    kNN's own comparison is its Family's where it made one. `keep_stages` is given the
    stand-ins' stages first, made or read back, for `family_fits` to read.

    Given `preparations`, each unpinned model it names then chooses whether its skewed number
    columns are straightened first, by its own scores on every Training row
    (PREPARATION_STAGE, the last of the stages returned where it runs). It keeps "standard"
    unless "normalized" is shown better by the paired interval, and where no such interval can
    be made too. A model it doesn't name gets no fit and no choice.

    Given `distinct_lists`, a stand-in tries at the predictors stage only the options it names
    at that stand-in's choices so far, "full" among them: a list that comes to the same
    Predictors as another asks for no fit.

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
        fingerprint = _search_fingerprint(input_fingerprint, target_type, training, validation,
                                          seed)
    else:
        model_inputs = None

    if unpinned:
        explanatory = EXPLANATORY_ROWS[target_type]
        stage_fits = _StageFits(training=stage_rows_of(training, seed), validation=validation,
                                measure=loss_name_of(target_type), fit=fit_stage,
                                compare=compare_lists)
        stages, choices, earlier = _choose_stages(
            explanatory, options, stage_fits, saved, fingerprint, stage_inputs, spent,
            distinct_lists)
        if keep_stages is not None:
            keep_stages(stages)
        model_stand_ins = {model: stand_in_of(family, target_type)
                           for model, family in unpinned.items()}
        frozen = {model: choices[stand_in].copy()
                  for model, stand_in in model_stand_ins.items()}
        stages += _own_stages(frozen, unpinned, stages, neighbour_lists, family_fits,
                              compare_family, preparations, stage_fits, saved, earlier, spent)
        started = perf_counter()
        candidates = halve(frozen)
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


def _search_fingerprint(input_fingerprint: str, target_type: str, training: np.ndarray,
                        validation: np.ndarray, seed: int) -> str:
    """The fingerprint every Checkpoint of one search starts from."""
    return checkpoints.fingerprint_of(
        "search", [input_fingerprint], {
            "target_type": target_type, "seed": seed,
            "training": checkpoints.rows_fingerprint(training),
            "validation": checkpoints.rows_fingerprint(validation),
        }, paths.toolbox_version(), earlier_fingerprint="",
    )


def stage_rows_of(training: np.ndarray, seed: int) -> np.ndarray:
    """The Training rows the stages fit on: a stated sample past STAGE_TRAINING_ROWS."""
    if len(training) <= STAGE_TRAINING_ROWS:
        return training
    return training[stated_sample(len(training), STAGE_TRAINING_ROWS, seed).rows]


def _own_stages(
    frozen: dict[str, dict[str, str]], families: dict[str, str],
    stages: list[SearchStageResult],
    neighbour_lists: Callable[[dict[str, str]], list[str]] | None,
    family_fits: FamilyFits | None, compare_family: FamilyComparison | None,
    preparations: PreparationFits | None,
    stage_fits: _StageFits, saved: ModelsCheckpoints, earlier: str, spent: _FitSeconds,
) -> list[SearchStageResult]:
    """The stages after the stand-ins' `stages`, whose choices the models' `frozen` ones then
    hold: kNN's own comparison of lists, each Family's, then each model's own preparation, each
    only where it is asked for."""
    own = []
    if neighbour_lists is not None and NEIGHBOUR_MODEL in frozen:
        own += _neighbour_stages(frozen, neighbour_lists, stage_fits, saved, earlier, spent)
    if family_fits is not None:
        own += _family_stages(frozen, families, [*stages, *own], family_fits, compare_family,
                              stage_fits.measure, saved, earlier, spent)
    if preparations is not None:
        own += _preparation_stages(frozen, preparations, stage_fits, saved, earlier, spent)
    return own


def _neighbour_stages(
    frozen: dict[str, dict[str, str]], neighbour_lists: Callable[[dict[str, str]], list[str]],
    stage_fits: _StageFits, saved: ModelsCheckpoints, earlier: str, spent: _FitSeconds,
) -> list[SearchStageResult]:
    """kNN's own comparison of its Predictor lists at its `frozen` choices, which then hold the
    list it chose; none where it has one list alone."""
    choices = frozen[NEIGHBOUR_MODEL]
    options = neighbour_lists(choices.copy())
    if len(options) < 2:
        return []
    fingerprint = _fingerprint_after(earlier, NEIGHBOUR_STAGE, options=options, choices=choices)
    stage = _stage_result(NEIGHBOUR_STAGE, options, {NEIGHBOUR_MODEL: {}},
                          {NEIGHBOUR_MODEL: choices}, stage_fits, saved, fingerprint, spent,
                          {NEIGHBOUR_MODEL: options})
    if NEIGHBOUR_MODEL in stage.choices:
        choices[PREDICTORS_STAGE] = stage.choices[NEIGHBOUR_MODEL]
    return [stage]


def _preparation_stages(
    frozen: dict[str, dict[str, str]], preparations: PreparationFits, stage_fits: _StageFits,
    saved: ModelsCheckpoints, earlier: str, spent: _FitSeconds,
) -> list[SearchStageResult]:
    """Each model's choice of a preparation, as the one stage PREPARATION_STAGE, which its
    `frozen` choices then hold; none where no model has a column to straighten."""
    models = preparations.models({model: choices.copy() for model, choices in frozen.items()})
    if not models:
        return []
    options = [STANDARD, NORMALIZED]
    choices = {model: frozen[model] for model in models}
    stage_fits = replace(stage_fits, training=preparations.training, fit=preparations.fit,
                         compare=preparations.compare)
    fingerprint = _fingerprint_after(earlier, PREPARATION_STAGE, options=options,
                                     choices=choices)
    stage = _stage_result(PREPARATION_STAGE, options, {model: {} for model in models}, choices,
                          stage_fits, saved, fingerprint, spent,
                          dict.fromkeys(models, options))
    for model in models:
        frozen[model][PREPARATION_STAGE] = stage.choices[model]
    return [stage]


def _family_stages(
    frozen: dict[str, dict[str, str]], families: dict[str, str],
    stages: list[SearchStageResult],
    family_fits: FamilyFits, compare_family: FamilyComparison,
    measure: str, saved: ModelsCheckpoints, earlier: str, spent: _FitSeconds,
) -> list[SearchStageResult]:
    """Each Family's one choice of a Predictor list, as the one stage FAMILY_STAGE, which the
    `frozen` choices of its models then hold; none where the `stages` had no lists to choose
    between, or only kNN, which compared its own. `families` is each model's Family."""
    options_by_stage = {stage.stage: stage.options for stage in stages}
    options = options_by_stage.get(PREDICTORS_STAGE, [])
    if EVERY_PREDICTOR not in options:
        return []
    if NEIGHBOUR_STAGE in options_by_stage:
        families = {model: family for model, family in families.items()
                    if model != NEIGHBOUR_MODEL}
    if not families:
        return []
    choices_by_family: dict[str, dict[str, dict[str, str]]] = {}
    for model, family in families.items():
        choices_by_family.setdefault(family, {})[model] = frozen[model].copy()
    trials = {family: family_fits(family, choices)
              for family, choices in choices_by_family.items()}
    name = ("stage", FAMILY_STAGE)
    fingerprint = _fingerprint_after(
        earlier, FAMILY_STAGE, options=options,
        trials={family: list(map(asdict, made)) for family, made in trials.items()})
    result = _finished_stage(saved, name, fingerprint, spent)
    if result is None:
        started = perf_counter()
        result, skipped = _family_stage_result(options, trials, compare_family, measure)
        seconds = perf_counter() - started
        spent.seconds += seconds
        _save_stage(saved, name, fingerprint, result, seconds, skipped)
    for model, family in families.items():
        frozen[model][PREDICTORS_STAGE] = result.choices[family]
    return [result]


def _family_stage_result(
    options: list[str], trials: dict[str, list[StageTrial]],
    compare_family: FamilyComparison, measure: str,
) -> tuple[SearchStageResult, list[str]]:
    """The result of FAMILY_STAGE from each Family's `trials`, and a message, warned too, for
    each Family whose two best fits have no paired interval."""
    choices = {}
    comparisons = []
    skipped = []
    for family, made in trials.items():
        choices[family] = EVERY_PREDICTOR
        full, other = best_on_full_and_another(made)
        if other is None or (full is not None
                             and full.validation_score <= other.validation_score):
            continue
        best = [trial for trial in (full, other) if trial is not None]
        comparison = _comparison_of(
            family, other.option, None if full is None else compare_family(family, full, other),
            {trial.option: trial.validation_score for trial in best}, measure,
            fitted={trial.option: trial.stand_in for trial in best})
        comparisons.append(comparison)
        if comparison.interval is None:
            skipped.append(comparison.reason)
            warn(comparison.reason, SkippedFitWarning, stacklevel=2)
        if comparison.interval is None or comparison.interval[0] > 0:
            choices[family] = other.option
    return SearchStageResult(stage=FAMILY_STAGE, options=options,
                             trials=list(chain.from_iterable(trials.values())),
                             choices=choices, comparisons=comparisons), skipped


def best_on_full_and_another(trials: list[StageTrial]
                             ) -> tuple[StageTrial | None, StageTrial | None]:
    """The trial with the smallest loss on every Predictor and the one on any other list, None
    where `trials` has none: the two that decide a Family's list."""
    def best(made: list[StageTrial]) -> StageTrial | None:
        return min(made, key=lambda trial: trial.validation_score, default=None)
    return (best([trial for trial in trials if trial.option == EVERY_PREDICTOR]),
            best([trial for trial in trials if trial.option != EVERY_PREDICTOR]))


def _choose_stages(
    explanatory: str, options: Mapping[str, Sequence[str]], stage_fits: _StageFits,
    saved: ModelsCheckpoints, fingerprint: str, stage_inputs: Mapping[str, object],
    spent: _FitSeconds, distinct_lists: Callable[[dict[str, str]], list[str]] | None,
) -> tuple[list[SearchStageResult], dict[str, dict[str, str]], str]:
    stand_ins = _stand_ins_of(explanatory)
    choices = {stand_in: {} for stand_in in stand_ins}
    stages: list[SearchStageResult] = []
    for stage in STAGES:
        stage_options = list(options.get(stage, ()))
        own_options = {stand_in: _own_options_of(stage, stage_options, choices[stand_in],
                                                 distinct_lists) for stand_in in stand_ins}
        if saved.run_folder is not None:
            # A choice saved before the paired rule must not be read back as one made by it.
            rule = ({"choice": "paired with full"}
                    if stage == PREDICTORS_STAGE and stage_fits.compare is not None else {})
            if stage == PREDICTORS_STAGE and distinct_lists is not None:
                rule["lists"] = own_options
            fingerprint = _fingerprint_after(
                fingerprint, stage, options=stage_options, inputs=stage_inputs.get(stage),
                stand_ins=stand_ins, **rule,
            )
        if not stage_options:
            continue
        result = _stage_result(stage, stage_options, stand_ins, choices, stage_fits, saved,
                               fingerprint, spent, own_options)
        stages.append(result)
        for stand_in, option in result.choices.items():
            choices[stand_in][stage] = option
    return stages, choices, fingerprint


def _own_options_of(stage: str, options: list[str], choices: dict[str, str],
                    distinct_lists: Callable[[dict[str, str]], list[str]] | None) -> list[str]:
    """Those of a stage's `options` a stand-in at `choices` tries: every one, or at the
    predictors stage those `distinct_lists` names."""
    if stage != PREDICTORS_STAGE or distinct_lists is None:
        return options
    distinct = distinct_lists(choices.copy())
    return [option for option in options if option in distinct]


def _stand_ins_of(explanatory: str) -> dict[str, dict[str, int]]:
    """The stages' stand-in models, in the order each stage fits them, with their settings."""
    return {explanatory: {},
            TREE_STAND_IN: {"trees": STAND_IN_TREES, "depth": STAND_IN_DEPTH}}


def stage_fit_losses(
    target_type: str, stages: list[SearchStageResult],
    distinct_lists: Callable[[dict[str, str]], list[str]] | None = None,
) -> list[float | None]:
    """The Validation loss of each stage fit `run_search` made for `stages`, in the order it
    made them, None where a fit had no score: a fit read from its Checkpoint counted as one
    made, so a resumed search gives the same losses as one never stopped. `distinct_lists` is
    `run_search`'s."""
    stand_ins = _stand_ins_of(EXPLANATORY_ROWS[target_type])
    choices = {stand_in: {} for stand_in in (*stand_ins, NEIGHBOUR_MODEL)}
    losses = []
    for stage in stages:
        if stage.stage == FAMILY_STAGE:
            # It reads fits already made.
            continue
        scores = {(trial.stand_in, trial.option): trial.validation_score
                  for trial in stage.trials}
        fitted_models = list(stand_ins)
        if stage.stage == NEIGHBOUR_STAGE:
            fitted_models = [NEIGHBOUR_MODEL]
        elif stage.stage == PREPARATION_STAGE:
            fitted_models = list(stage.choices)
        for stand_in in fitted_models:
            asked = _own_options_of(stage.stage, stage.options, choices.get(stand_in, {}),
                                    distinct_lists)
            losses += [scores.get((stand_in, option)) for option in asked]
        for stand_in, option in stage.choices.items():
            choices.setdefault(stand_in, {})[stage.stage] = option
    return losses


def _fingerprint_after(earlier: str, name: str, **inputs: object) -> str:
    return checkpoints.fingerprint_of(name, [], inputs, "", earlier_fingerprint=earlier)


def _stage_result(
    stage: str, options: list[str], stand_ins: dict[str, dict[str, int]],
    choices: dict[str, dict[str, str]], stage_fits: _StageFits, saved: ModelsCheckpoints,
    fingerprint: str, spent: _FitSeconds, own_options: dict[str, list[str]],
) -> SearchStageResult:
    """The stage's result, read from its Checkpoint or made, each stand-in trying its
    `own_options` among `options`."""
    name = ("stage", stage)
    finished = _finished_stage(saved, name, fingerprint, spent)
    if finished is not None:
        return finished

    stage_spent = _FitSeconds()
    paired = stage_fits.is_paired_stage(stage, options)
    trials, skipped = _stage_trials(stage, own_options, stand_ins, choices, stage_fits, saved,
                                    fingerprint, stage_spent)
    chosen = _best_options(trials, stand_ins)
    comparisons = []
    if paired:
        comparisons = _paired_comparisons(stage, trials, chosen, stand_ins, choices, stage_fits,
                                          saved, fingerprint, stage_spent)
    for comparison in comparisons:
        if comparison.interval is None:
            skipped.append(comparison.reason)
            warn(comparison.reason, SkippedFitWarning, stacklevel=2)
        elif comparison.interval[0] <= 0:
            chosen[comparison.stand_in] = comparison.current
    if stage == PREPARATION_STAGE:
        # Only an interval changes it, so a model whose fits can't be compared keeps it too.
        shown_better = {comparison.stand_in for comparison in comparisons
                        if comparison.interval is not None and comparison.interval[0] > 0}
        chosen = {model: NORMALIZED if model in shown_better else STANDARD
                  for model in stand_ins}
    stage_result = SearchStageResult(stage=stage, options=options, trials=trials,
                                     choices=chosen, comparisons=comparisons)
    _save_stage(saved, name, fingerprint, stage_result, stage_spent.seconds, skipped)
    spent.seconds += stage_spent.seconds
    return stage_result


def _finished_stage(saved: ModelsCheckpoints, name: tuple[str, ...], fingerprint: str,
                    spent: _FitSeconds) -> SearchStageResult | None:
    """A stage's result from its Checkpoint, its seconds counted in `spent` and its messages
    warned again; None where it has none."""
    finished = saved.read(name, fingerprint)
    if finished is None:
        return None
    spent.seconds += finished["seconds"]
    for message in finished.get("skipped", []):
        warn(message, SkippedFitWarning, stacklevel=2)
    return _stage_from(finished["stage_result"])


def _save_stage(saved: ModelsCheckpoints, name: tuple[str, ...], fingerprint: str,
                result: SearchStageResult, seconds: float, skipped: list[str]) -> None:
    """Save a stage's `result` for `_finished_stage`, with the messages it `skipped` fits by."""
    if saved.run_folder is None:
        return
    payload = {"stage_result": asdict(result), "seconds": seconds}
    if skipped:
        payload["skipped"] = skipped
    saved.write(name, fingerprint, payload)


def _stage_trials(
    stage: str, own_options: dict[str, list[str]], stand_ins: dict[str, dict[str, int]],
    choices: dict[str, dict[str, str]], stage_fits: _StageFits, saved: ModelsCheckpoints,
    fingerprint: str, spent: _FitSeconds,
) -> tuple[list[StageTrial], list[str]]:
    """The trial of each stand-in with each of its `own_options`, and a message, warned
    too, for each without a score."""
    trials = []
    skipped = []
    for stand_in, settings in stand_ins.items():
        for option in own_options[stand_in]:
            fit_name = ("stage", stage, stand_in, option)
            fields = partial(stage_fits.trial_fields, stage, stand_in, option,
                             choices[stand_in], settings)
            fit = _saved_fit(saved, fit_name, fingerprint, fields, spent)
            if fit["trial"] is not None:
                trials.append(_trial_from(fit["trial"]))
            else:
                refusal = fit.get("refusal", "")
                place = f"at the {stage.replace('_', ' ')} stage"
                scope = " only for this stand-in" if refusal else ""
                if stage == NEIGHBOUR_STAGE:
                    place, scope = "where it compares its own Predictor lists", ""
                elif stage == PREPARATION_STAGE:
                    scope = ""
                message = (f"{stand_in} has no Validation score and interval with option "
                           f"{option} {place}. The search "
                           f"skips this option{scope}.{scoring_note(refusal)}")
                skipped.append(message)
                warn(message, SkippedFitWarning, stacklevel=2)
    return trials, skipped


def _paired_comparisons(
    stage: str, trials: list[StageTrial], best: dict[str, str],
    stand_ins: dict[str, dict[str, int]],
    choices: dict[str, dict[str, str]], stage_fits: _StageFits, saved: ModelsCheckpoints,
    fingerprint: str, spent: _FitSeconds,
) -> list[StageComparison]:
    """The option `stage` keeps compared with each stand-in's `best`, where that is another."""
    comparisons = []
    choice_stage = _choice_stage_of(stage)
    for stand_in, option in best.items():
        if option == KEPT_OPTIONS[choice_stage]:
            continue
        losses = {trial.option: trial.validation_score for trial in trials
                  if trial.stand_in == stand_in}
        fields = partial(stage_fits.comparison_fields, stage, stand_in, option,
                         choices[stand_in], stand_ins[stand_in], losses=losses)
        saved_fields = _saved_fit(saved, ("stage", choice_stage, stand_in, "comparison"),
                                  fingerprint, fields, spent)
        comparisons.append(_comparison_from(saved_fields["comparison"]))
    return comparisons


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
                             choices=fields["choices"],
                             # A stage saved before comparisons were kept has none.
                             comparisons=[_comparison_from(comparison) for comparison
                                          in fields.get("comparisons", [])])


def _comparison_from(fields: dict[str, object]) -> StageComparison:
    interval = fields["interval"]
    return StageComparison(**{**fields,
                              "interval": None if interval is None else tuple(interval)})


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


def _best_options(trials: list[StageTrial], stand_ins: Mapping[str, object]
                  ) -> dict[str, str]:
    """Each stand-in's option with the smallest loss, none for one without a trial."""
    best = {stand_in: _best_trial(trials, stand_in) for stand_in in stand_ins}
    return {stand_in: trial.option for stand_in, trial in best.items() if trial is not None}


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
    """`candidates` with the runner-up choice of interactions checked for each of the best
    models. Their Predictor lists aren't: a Family shares its list."""
    checked = [stage for stage in stages if stage.stage == RUNNER_UP_STAGE]
    if not checked:
        return candidates
    (interactions,) = checked
    results = candidates.copy()
    for position in _best_model_positions(candidates):
        candidate = candidates[position]
        stand_in = model_stand_ins[candidate.model]
        runner_up = _best_trial(interactions.trials, stand_in,
                                exclude_option=interactions.choices.get(stand_in))
        if runner_up is None:
            continue
        current = _model_fingerprint(fingerprint, candidate.model, candidate.stage_choices,
                                     model_inputs)
        alternative = {**candidate.stage_choices, RUNNER_UP_STAGE: runner_up.option}
        results[position] = _runner_up_result(candidate, RUNNER_UP_STAGE, alternative, fit,
                                              saved, current, spent)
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
