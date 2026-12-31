"""The guided search of one branch: choose among the options of the moves it is given
(`moves.OfferedMove`), then settings, on the Validation part. It knows no move by name but the
Predictor lists (PREDICTORS_STAGE), which kNN's own step and the Families' choose among.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass, field, replace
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
from .fit_numbers import count_begun, fits_asked_for
from .moves import (
    CHOICE, FIT, OFFER, PINNED_STEP, PREDICTORS_STAGE, READ, RUNNER_UP_STEP, OfferedMove,
    Record,
)
from .records import (
    SearchCandidate, SearchStageResult, StageComparison, StageTrial, UnscoredTrial,
)
from .search_comparisons import (
    EVERY_PREDICTOR, NEIGHBOUR_MODEL, REDUCED_LIST, PairedGain, kept_full_reason,
    list_comparison_of,
)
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

TREE_FAMILIES = frozenset({"single tree", "forests", "boosted trees"})
TREE_STAND_IN = "gradient_boosting"
# The tree stand-in's settings as its stated cost reads them: its trees and the leaves of a
# balanced tree of its depth.
TREE_STAND_IN_SETTINGS = {"iterations": STAND_IN_TREES, "leaves": 2 ** STAND_IN_DEPTH}
# The stage in which kNN compares its Predictor lists with its own scores, after every
# stand-in's: its choice is one of the predictors stage.
NEIGHBOUR_STAGE = "knn_predictors"
# The stage that gives each Family one Predictor list, after every other: its trials name the
# models fitted, its choices and comparisons the Family. It makes no fit.
FAMILY_STAGE = "family_predictors"
# The stages where a model compares its Predictor lists.
LIST_STAGES = (PREDICTORS_STAGE, NEIGHBOUR_STAGE)
# The Predictor list only a pin has a model read, which no stage tries: the Markov blanket the
# Run plan found for the Target.
PINNED_LIST = "blanket"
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
# The Validation loss of a Target that isn't one of classes, in the Target's own units.
NUMBER_LOSS = "median miss"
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


@dataclass(frozen=True, kw_only=True)
class Allowance:
    """A budget of `minutes` and the `fits` the search reads it as."""

    minutes: float
    fits: int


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
            "tries and never stops it, so nothing was cut short. A larger suite.budget can "
            "only make a search try more settings and take longer (the Statistics guide's "
            "\"The search budget\" entry).")


class _FitSeconds:
    """The seconds the search's fits have taken, a fit saved in an earlier sitting counted at
    the seconds it took then."""

    def __init__(self) -> None:
        self.seconds = 0.0


def _saved_fit(sitting: _Sitting, name: tuple[str, ...], fingerprint: str,
               fit_fields: Callable[[], dict[str, object]],
               recall: Callable[[dict[str, object]], None] | None = None) -> dict[str, object]:
    """Recover a completed fit or save the next fit's fields, elapsed seconds and "number", with
    the fits "begun" for it, counting its seconds as spent either way. `recall` is told of the
    fields recovered."""
    result = sitting.checkpoints.read(name, fingerprint)
    if result is None:
        started = perf_counter()
        with fits_asked_for() as asked:
            fields = fit_fields()
        # The fit it is about comes last, after any it is compared with.
        result = {**fields, "seconds": perf_counter() - started,
                  "number": asked.last, "begun": asked.begun}
        sitting.checkpoints.write(name, fingerprint, result)
    else:
        count_begun(result.get("begun", []))
        if recall is not None:
            recall(result)
    sitting.spent.seconds += result["seconds"]
    return result


@dataclass(frozen=True, kw_only=True)
class SearchRows:
    """The branch as the search reads it: its Target's type, the positions of its `training` and
    `validation` rows, and the `models` to search, each with its Family. Each model of `pinned`
    is fitted once at its choices there and tries no move. `seed` draws the stages' sample."""

    target_type: str
    training: np.ndarray
    validation: np.ndarray
    models: Mapping[str, str]
    pinned: Mapping[str, dict[str, str]] = field(default_factory=dict)
    seed: int = 0


@dataclass(frozen=True, kw_only=True)
class OwnSteps:
    """What the search's own steps ask for, those that are no move, each left out where None.

    `halve` tries settings of each model at its frozen choices. `check_runner_up` fits a
    candidate with a move's second-best option, giving the new candidate and the paired interval
    of the loss reduction, and `recall_runner_up` is told of a candidate it was given in an
    earlier sitting, with the numbers of the fits it began. `fit_pinned` fits a pinned model,
    and `recall_pinned` is told of one it fitted in an earlier sitting, with its fit's number.
    `neighbour_lists` gives the lists kNN compares at its choices, "full" first. `family_fits`
    gives the scored fits already made of a Family's models, given each one's choices so far,
    with the model as each trial's `stand_in`, and `compare_family` the loss of the Family's
    best fit on every Predictor less that of its best on another list, as `OfferedMove.compare`
    does."""

    halve: Callable[[dict[str, dict[str, str]]], list[SearchCandidate]]
    check_runner_up: Callable[
        [SearchCandidate, dict[str, str]],
        tuple[SearchCandidate, tuple[float, float]] | ScoreRefusal | None] | None = None
    fit_pinned: Callable[[str, str, dict[str, str]],
                         SearchCandidate | ScoreRefusal | None] | None = None
    recall_runner_up: Callable[[SearchCandidate, list[int]], None] | None = None
    recall_pinned: Callable[[SearchCandidate, int | None], None] | None = None
    neighbour_lists: Callable[[dict[str, str]], list[str]] | None = None
    family_fits: Callable[[str, dict[str, dict[str, str]]], list[StageTrial]] | None = None
    compare_family: Callable[[str, StageTrial, StageTrial], PairedGain] | None = None


@dataclass(frozen=True, kw_only=True)
class SavedSearch:
    """Where the search keeps its Checkpoints, and what they rest on: a distinct `scope` for
    each Target, and an `input_fingerprint` of the data and common fit inputs. JSON values read
    by just one move go under its name in `stage_inputs`, and final model settings under
    "models". For a change affecting just one model, `model_inputs` gives its additional inputs
    at its chosen stages, and None for a model whose previous Checkpoints still apply."""

    run_folder: Path | None = None
    input_fingerprint: str = ""
    scope: str = ""
    stage_inputs: Mapping[str, object] = field(default_factory=dict)
    model_inputs: Callable[[str, dict[str, str]], object] | None = None


@dataclass(frozen=True, kw_only=True)
class _Sitting:
    """What the search keeps as it goes: its `checkpoints`, its `record`, and the seconds its
    fits have `spent`."""

    checkpoints: ModelsCheckpoints
    record: Record
    spent: _FitSeconds


@dataclass(frozen=True, kw_only=True)
class _Stage:
    """One step that tries `options` and chooses one for each model: the step's `name`, the
    move it is `of`, whose choice it makes, and the rows every option is fitted and scored on.
    `measure` is the loss's name (`loss_name_of`), for a comparison's reason."""

    name: str
    of: OfferedMove
    options: list[str]
    training: np.ndarray
    validation: np.ndarray
    measure: str

    def trial_fields(self, stand_in: str, option: str, choices: dict[str, str],
                     settings: dict[str, int]) -> dict[str, object]:
        """The trial's fields, None where it has no usable score, with the refusal that
        stopped its scoring, such as a fit predicting missing values, where one did."""
        score = self.of.fit(self.name, stand_in, {**choices, self.of.move.name: option},
                            settings.copy(), self.training, self.validation)
        if isinstance(score, ScoreRefusal):
            return {"trial": None, "refusal": score.reason}
        return {"trial": _trial_fields(option, stand_in, score)}

    def recall(self, stand_in: str, option: str, choices: dict[str, str],
               settings: dict[str, int], fields: dict[str, object]) -> None:
        """Say that `trial_fields` gave `fields` in an earlier sitting."""
        if self.of.recall is None:
            return
        trial, score = fields["trial"], None
        if trial is not None:
            score = trial["validation_score"], tuple(trial["validation_interval"])
        elif fields.get("refusal"):
            score = ScoreRefusal(reason=fields["refusal"])
        self.of.recall(self.name, stand_in, {**choices, self.of.move.name: option},
                       settings.copy(), self.training, self.validation, score,
                       fields.get("number"))

    @property
    def is_paired(self) -> bool:
        """Whether the option kept is compared with the best other before one is chosen."""
        return self.of.compare is not None and self.of.move.kept_option in self.options

    def comparison_fields(self, stand_in: str, alternative: str, choices: dict[str, str],
                          settings: dict[str, int], *, losses: dict[str, float]
                          ) -> dict[str, object]:
        """The fields of the StageComparison of the option kept with `alternative`, under
        "comparison", its gain and interval None without a usable paired interval. `losses`
        is each scored option's Validation loss."""
        gain = None
        move = self.of.move
        if move.kept_option in losses:
            gain = self.of.compare(stand_in, {**choices, move.name: move.kept_option},
                                   {**choices, move.name: alternative}, settings.copy(),
                                   self.training, self.validation)
        return {"comparison": asdict(move.comparison_of(stand_in, alternative, gain,
                                                        losses, self.measure))}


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
        return NUMBER_LOSS
    return ("negative of AUC, so a lower loss is a higher AUC" if target_type == "boolean" else
            "log loss")


def stand_in_of(family: str, target_type: str) -> str:
    """The stand-in model whose stage choices a model of `family` takes."""
    return TREE_STAND_IN if family in TREE_FAMILIES else EXPLANATORY_ROWS[target_type]


def run_search(branch: SearchRows, moves: Sequence[OfferedMove], record: Record,
               steps: OwnSteps, *, saved: SavedSearch,
               budget_minutes: float = DEFAULT_BUDGET_MINUTES) -> list[SearchCandidate]:
    """Search `branch` with the `moves`: choose an option of each for each stand-in, hand those
    choices to halving, and recheck runners-up. Return each candidate's fit, and add what was
    offered, fitted and chosen, and why, to `record`.

    The stand-ins try the moves in order, each at its choices so far, on the same Training
    sample and all Validation rows, but for a move that reads every Training row. The smallest
    Validation loss wins, even when the intervals overlap, but for a move with a `kept_option`
    and a way to `compare`: there a stand-in keeps that option unless the one with the smallest
    loss is shown better, by a paired interval of the gain that lies wholly above 0. It is
    compared once for each stand-in where another option has the smallest loss. Without a score
    for the option kept or a finite paired interval, a Predictor list with the smallest loss
    wins with a warning, and any other move keeps its option. A fit can return a ScoreRefusal or
    None when it cannot be scored. When none of a stand-in's options has a score and interval,
    it makes no choice there. Ties keep the earlier option.

    Every unpinned model then takes its stand-in's choices, and the search's own steps follow
    (`OwnSteps`):

    - kNN chooses its own Predictor list, by its own scores and the same rule (NEIGHBOUR_STAGE).
    - The models of each Family share one Predictor list in place of the stand-ins'
      (FAMILY_STAGE), by the same rule between the Family's best fit on every Predictor and its
      best on another list. They are compared only where the other has the smaller loss, and a
      Family with no fit on another list keeps every Predictor. kNN's own comparison is its
      Family's where it made one.
    - Each model a move tried `by_model` names then tries it by its own scores on every Training
      row, keeping `kept_option` unless another is shown better.
    - Halving gets one set of frozen choices per unpinned model. Then up to three models check
      the second-best option of each move that asks for it.

    Reusing a fingerprint reuses completed fits, including fits within an interrupted stage
    (`SavedSearch`). Changed stage inputs invalidate that stage and the stages after it. The
    halving's fits are not saved, so a resumed search runs `halve` again.

    The search runs to the end whatever it costs. Where its fits took longer than
    `budget_minutes` (a fit saved in an earlier sitting counted at the seconds it took then),
    it warns once, at the end (`past_budget_warning`).
    """
    sitting = _Sitting(checkpoints=ModelsCheckpoints(run_folder=saved.run_folder,
                                                     scope=("search", saved.scope)),
                       record=record, spent=_FitSeconds())
    unpinned = {model: family for model, family in branch.models.items()
                if model not in branch.pinned}
    candidates: list[SearchCandidate] = []
    fingerprint = saved.input_fingerprint
    if saved.run_folder is None:
        saved = replace(saved, model_inputs=None)
    else:
        fingerprint = _search_fingerprint(branch, fingerprint)
    if unpinned:
        choices, earlier = _choose_stages(branch, moves, sitting, fingerprint,
                                          saved.stage_inputs)
        stand_ins = {model: stand_in_of(family, branch.target_type)
                     for model, family in unpinned.items()}
        frozen = {model: choices[stand_in].copy() for model, stand_in in stand_ins.items()}
        _take_own_choices(branch, moves, steps, frozen, unpinned, sitting, earlier)
        started = perf_counter()
        candidates = steps.halve(frozen)
        sitting.spent.seconds += perf_counter() - started
        if steps.check_runner_up is not None:
            candidates = _with_runner_up_checks(
                candidates, moves, stand_ins, steps, sitting,
                _fingerprint_after(earlier, "models", inputs=saved.stage_inputs.get("models")),
                saved.model_inputs)

    candidates += _pinned_candidates(branch, steps, sitting, fingerprint, saved)
    warning = past_budget_warning(budget_minutes, sitting.spent.seconds)
    if warning is not None:
        warn(warning, stacklevel=2)
    return candidates


def _search_fingerprint(branch: SearchRows, input_fingerprint: str) -> str:
    """The fingerprint every Checkpoint of one search starts from."""
    return checkpoints.fingerprint_of(
        "search", [input_fingerprint], {
            "target_type": branch.target_type, "seed": branch.seed,
            "training": checkpoints.rows_fingerprint(branch.training),
            "validation": checkpoints.rows_fingerprint(branch.validation),
        }, paths.toolbox_version(), earlier_fingerprint="",
    )


def stage_rows_of(training: np.ndarray, seed: int) -> np.ndarray:
    """The Training rows the stages fit on: a stated sample past STAGE_TRAINING_ROWS."""
    if len(training) <= STAGE_TRAINING_ROWS:
        return training
    return training[stated_sample(len(training), STAGE_TRAINING_ROWS, seed).rows]


def _choose_stages(branch: SearchRows, moves: Sequence[OfferedMove], sitting: _Sitting,
                   fingerprint: str, stage_inputs: Mapping[str, object]
                   ) -> tuple[dict[str, dict[str, str]], str]:
    """Each stand-in's choice at each of the `moves` they try, in order, and the fingerprint
    the steps after them start from."""
    stand_ins = {EXPLANATORY_ROWS[branch.target_type]: {},
                 TREE_STAND_IN: {"trees": STAND_IN_TREES, "depth": STAND_IN_DEPTH}}
    training = stage_rows_of(branch.training, branch.seed)
    choices = {stand_in: {} for stand_in in stand_ins}
    for offered in moves:
        if offered.move.by_model:
            continue
        name, options = offered.move.name, list(offered.options)
        if not options and offered.move.is_silent_when_idle:
            continue
        every_row = offered.move.reads_every_row
        own_options = {stand_in: options if offered.options_at is None
                       else offered.options_at(choices[stand_in].copy())
                       for stand_in in stand_ins}
        if sitting.checkpoints.run_folder is not None:
            # A choice saved before the paired rule must not be read back as one made by it.
            rule = {}
            if offered.move.kept_option is not None and offered.compare is not None:
                rule["choice"] = f"paired with {offered.move.kept_option}"
            if offered.options_at is not None:
                rule["lists"] = own_options
            if every_row:
                rule["rows"] = "every Training row"
            fingerprint = _fingerprint_after(
                fingerprint, name, options=options, inputs=stage_inputs.get(name),
                stand_ins=stand_ins, **rule)
        if not options:
            continue
        stage = _Stage(name=name, of=offered, options=options,
                       training=branch.training if every_row else training,
                       validation=branch.validation, measure=loss_name_of(branch.target_type))
        chosen = _stage_choices(stage, stand_ins, choices, sitting, fingerprint, own_options)
        for stand_in, option in chosen.items():
            choices[stand_in][name] = option
    return choices, fingerprint


def _take_own_choices(branch: SearchRows, moves: Sequence[OfferedMove], steps: OwnSteps,
                      frozen: dict[str, dict[str, str]], families: dict[str, str],
                      sitting: _Sitting, earlier: str) -> None:
    """The choices made after the stand-ins', which the models' `frozen` ones then hold: kNN's
    own list, each Family's, then each model's own of every move tried `by_model`."""
    measure = loss_name_of(branch.target_type)
    if steps.neighbour_lists is not None and NEIGHBOUR_MODEL in frozen:
        _choose_neighbour_list(branch, moves, steps.neighbour_lists, frozen[NEIGHBOUR_MODEL],
                               sitting, earlier)
    if steps.family_fits is not None:
        _choose_family_lists(frozen, families, steps, measure, sitting, earlier)
    for offered in moves:
        if not offered.move.by_model or not offered.options:
            continue
        models = offered.models_of({model: choices.copy() for model, choices in frozen.items()})
        if not models:
            continue
        name, options = offered.move.name, list(offered.options)
        choices = {model: frozen[model] for model in models}
        fingerprint = _fingerprint_after(earlier, name, options=options, choices=choices)
        stage = _Stage(name=name, of=offered, options=options, training=branch.training,
                       validation=branch.validation, measure=measure)
        chosen = _stage_choices(stage, {model: {} for model in models}, choices, sitting,
                                fingerprint, dict.fromkeys(models, options))
        for model in models:
            frozen[model][name] = chosen[model]


def _choose_neighbour_list(branch: SearchRows, moves: Sequence[OfferedMove],
                           lists_at: Callable[[dict[str, str]], list[str]],
                           choices: dict[str, str], sitting: _Sitting, earlier: str) -> None:
    """kNN's own comparison of the Predictor lists of `lists_at` its frozen `choices`, which
    then hold the list it chose; none where it has one list alone."""
    options = lists_at(choices.copy())
    if len(options) < 2:
        return
    (lists,) = [offered for offered in moves if offered.move.name == PREDICTORS_STAGE]
    fingerprint = _fingerprint_after(earlier, NEIGHBOUR_STAGE, options=options, choices=choices)
    lists = replace(lists, scores={}, reason=(
        "k-nearest neighbours compares the lists by its own scores, since a Predictor that "
        "tells it nothing moves its nearest rows too"))
    stage = _Stage(name=NEIGHBOUR_STAGE, of=lists, options=options,
                   training=stage_rows_of(branch.training, branch.seed),
                   validation=branch.validation, measure=loss_name_of(branch.target_type))
    chosen = _stage_choices(stage, {NEIGHBOUR_MODEL: {}}, {NEIGHBOUR_MODEL: choices}, sitting,
                            fingerprint, {NEIGHBOUR_MODEL: options})
    if NEIGHBOUR_MODEL in chosen:
        choices[PREDICTORS_STAGE] = chosen[NEIGHBOUR_MODEL]


def _choose_family_lists(frozen: dict[str, dict[str, str]], families: dict[str, str],
                         steps: OwnSteps, measure: str, sitting: _Sitting, earlier: str
                         ) -> None:
    """Each Family's one choice of a Predictor list, as the one stage FAMILY_STAGE, which the
    `frozen` choices of its models then hold; none where the stages had no lists to choose
    between, or only kNN, which compared its own. `families` is each model's Family."""
    options_by_stage = {stage.stage: stage.options for stage in sitting.record.stages}
    options = options_by_stage.get(PREDICTORS_STAGE, [])
    if EVERY_PREDICTOR not in options:
        return
    if NEIGHBOUR_STAGE in options_by_stage:
        families = {model: family for model, family in families.items()
                    if model != NEIGHBOUR_MODEL}
    if not families:
        return
    choices_by_family: dict[str, dict[str, dict[str, str]]] = {}
    for model, family in families.items():
        choices_by_family.setdefault(family, {})[model] = frozen[model].copy()
    trials = {family: steps.family_fits(family, choices)
              for family, choices in choices_by_family.items()}
    name = ("stage", FAMILY_STAGE)
    fingerprint = _fingerprint_after(
        earlier, FAMILY_STAGE, options=options,
        trials={family: list(map(asdict, made)) for family, made in trials.items()})
    result = _finished_stage(sitting, name, fingerprint)
    if result is None:
        started = perf_counter()
        with fits_asked_for() as asked:
            result, skipped = _family_stage_result(options, trials, steps.compare_family,
                                                   measure)
        seconds = perf_counter() - started
        sitting.spent.seconds += seconds
        _save_stage(sitting, name, fingerprint, result, seconds, skipped, begun=asked.begun)
    _record_family_lists(sitting.record, result, trials)
    for model, family in families.items():
        frozen[model][PREDICTORS_STAGE] = result.choices[family]


def _record_family_lists(record: Record, result: SearchStageResult,
                         trials: dict[str, list[StageTrial]]) -> None:
    """Add the Families' choice of a list, `result`, to the `record`: the lists offered, the
    fits read again and each Family's choice."""
    for option in result.options:
        record.add(OFFER, FAMILY_STAGE, "", option,
                   reason="The models of a Family share one list, by their own fits")
    for trial in result.trials:
        record.add(READ, FAMILY_STAGE, trial.stand_in, trial.option,
                   score=trial.validation_score, interval=trial.validation_interval,
                   number=trial.number)
    comparisons = {comparison.stand_in: comparison for comparison in result.comparisons}
    for family, option in result.choices.items():
        comparison = comparisons.get(family)
        reason = kept_full_reason(family, tried_another=any(
            trial.option != EVERY_PREDICTOR for trial in trials[family]))
        decided_by = min((trial for trial in trials[family] if trial.option == option),
                         key=lambda trial: trial.validation_score, default=None)
        record.add(CHOICE, FAMILY_STAGE, family, option, comparison=comparison,
                   reason=reason if comparison is None else comparison.reason,
                   score=None if decided_by is None else decided_by.validation_score,
                   number=None if decided_by is None else decided_by.number)


def _family_stage_result(
    options: list[str], trials: dict[str, list[StageTrial]],
    compare_family: Callable[[str, StageTrial, StageTrial], PairedGain], measure: str,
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
        comparison = list_comparison_of(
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


def _fingerprint_after(earlier: str, name: str, **inputs: object) -> str:
    return checkpoints.fingerprint_of(name, [], inputs, "", earlier_fingerprint=earlier)


def _stage_choices(
    stage: _Stage, stand_ins: dict[str, dict[str, int]], choices: dict[str, dict[str, str]],
    sitting: _Sitting, fingerprint: str, own_options: dict[str, list[str]],
) -> dict[str, str]:
    """The option each of the `stand_ins` chose at `stage`, each trying its `own_options`: read
    from the stage's Checkpoint or made, and added to the record either way."""
    name = ("stage", stage.name)
    result = _finished_stage(sitting, name, fingerprint)
    if result is None:
        within = replace(sitting, spent=_FitSeconds())
        with fits_asked_for() as asked:
            result, skipped = _stage_result(stage, stand_ins, choices, within, fingerprint,
                                            own_options)
        _save_stage(sitting, name, fingerprint, result, within.spent.seconds, skipped,
                    begun=asked.begun)
        sitting.spent.seconds += within.spent.seconds
    else:
        _recall_stage(stage, stand_ins, choices, result, own_options)
    _record_stage(sitting.record, stage, result, own_options)
    return result.choices


def _recall_stage(stage: _Stage, stand_ins: dict[str, dict[str, int]],
                  choices: dict[str, dict[str, str]], result: SearchStageResult,
                  own_options: dict[str, list[str]]) -> None:
    """Say what each fit of `stage` gave, in the order they were made, once its whole `result`
    is read back."""
    fields = {(trial.stand_in, trial.option): {"trial": asdict(trial), "number": trial.number}
              for trial in result.trials}
    fields |= {(tried.stand_in, tried.option): {
                   "trial": None, "refusal": tried.refusal, "number": tried.number}
               for tried in result.unscored}
    for stand_in, settings in stand_ins.items():
        for option in own_options[stand_in]:
            if (stand_in, option) in fields:
                stage.recall(stand_in, option, choices[stand_in], settings,
                             fields[stand_in, option])


def _stage_result(
    stage: _Stage, stand_ins: dict[str, dict[str, int]], choices: dict[str, dict[str, str]],
    sitting: _Sitting, fingerprint: str, own_options: dict[str, list[str]],
) -> tuple[SearchStageResult, list[str]]:
    """The result of `stage`, made fit by fit, and a message, warned too, for each fit or
    comparison it skipped."""
    trials, unscored, skipped = _stage_trials(stage, own_options, stand_ins, choices, sitting,
                                              fingerprint)
    chosen = _best_options(trials, stand_ins)
    comparisons = []
    if stage.is_paired:
        comparisons = _paired_comparisons(stage, trials, chosen, stand_ins, choices, sitting,
                                          fingerprint)
    shown_better = {}
    for comparison in comparisons:
        if comparison.interval is None:
            skipped.append(comparison.reason)
            warn(comparison.reason, SkippedFitWarning, stacklevel=2)
        elif comparison.interval[0] > 0:
            shown_better[comparison.stand_in] = comparison.alternative
        else:
            chosen[comparison.stand_in] = comparison.current
    if stage.of.move.kept_option is not None and not stage.of.move.replaces_list:
        # Only an interval changes it, so a model whose fits can't be compared keeps it too.
        chosen = {model: shown_better.get(model, stage.of.move.kept_option)
                  for model in stand_ins}
    return SearchStageResult(stage=stage.name, options=stage.options, trials=trials,
                             choices=chosen, comparisons=comparisons,
                             unscored=unscored), skipped


def _record_stage(record: Record, stage: _Stage, result: SearchStageResult,
                  own_options: dict[str, list[str]]) -> None:
    """Add what `stage` offered, with how many Training rows its fits read, each fit asked for
    and each choice to the `record`."""
    for option in stage.options:
        record.add(OFFER, stage.name, "", option, score=stage.of.scores.get(option),
                   reason=stage.of.reason, rows_read=len(stage.training))
    trials = {(trial.stand_in, trial.option): trial for trial in result.trials}
    unscored = {(tried.stand_in, tried.option): tried for tried in result.unscored}
    for model, asked in own_options.items():
        for option in asked:
            trial = trials.get((model, option))
            if trial is None:
                tried = unscored.get((model, option))
                record.add(FIT, stage.name, model, option,
                           number=None if tried is None else tried.number,
                           reason="" if tried is None else tried.refusal)
            else:
                record.add(FIT, stage.name, model, option, score=trial.validation_score,
                           interval=trial.validation_interval, number=trial.number)
    comparisons = {comparison.stand_in: comparison for comparison in result.comparisons}
    for model, option in result.choices.items():
        comparison = comparisons.get(model)
        if comparison is None:
            losses = {trial.option: trial.validation_score for trial in result.trials
                      if trial.stand_in == model}
            reason = stage.of.move.reason_of(model, option, losses)
        else:
            reason = comparison.reason
        chosen = trials.get((model, option))
        record.add(CHOICE, stage.name, model, option, reason=reason, comparison=comparison,
                   score=None if chosen is None else chosen.validation_score,
                   interval=None if chosen is None else chosen.validation_interval,
                   number=None if chosen is None else chosen.number)


def _finished_stage(sitting: _Sitting, name: tuple[str, ...], fingerprint: str
                    ) -> SearchStageResult | None:
    """A stage's result from its Checkpoint, its seconds counted and its messages warned
    again; None where it has none."""
    finished = sitting.checkpoints.read(name, fingerprint)
    if finished is None:
        return None
    sitting.spent.seconds += finished["seconds"]
    count_begun(finished.get("begun", []))
    for message in finished.get("skipped", []):
        warn(message, SkippedFitWarning, stacklevel=2)
    return _stage_from(finished["stage_result"])


def _save_stage(sitting: _Sitting, name: tuple[str, ...], fingerprint: str,
                result: SearchStageResult, seconds: float, skipped: list[str], *,
                begun: list[int]) -> None:
    """Save a stage's `result` for `_finished_stage`, with the messages it `skipped` fits by and
    the numbers of the fits `begun` for it."""
    if sitting.checkpoints.run_folder is None:
        return
    payload = {"stage_result": asdict(result), "seconds": seconds, "begun": begun}
    if skipped:
        payload["skipped"] = skipped
    sitting.checkpoints.write(name, fingerprint, payload)


def _stage_trials(
    stage: _Stage, own_options: dict[str, list[str]], stand_ins: dict[str, dict[str, int]],
    choices: dict[str, dict[str, str]], sitting: _Sitting, fingerprint: str,
) -> tuple[list[StageTrial], list[UnscoredTrial], list[str]]:
    """The trial of each stand-in with each of its `own_options`, or the option without a score,
    and a message, warned too, for each of those."""
    trials = []
    unscored = []
    skipped = []
    for stand_in, settings in stand_ins.items():
        for option in own_options[stand_in]:
            fields = partial(stage.trial_fields, stand_in, option, choices[stand_in], settings)
            fit = _saved_fit(sitting, ("stage", stage.name, stand_in, option), fingerprint,
                             fields, partial(stage.recall, stand_in, option,
                                             choices[stand_in], settings))
            if fit["trial"] is not None:
                trials.append(_trial_from({**fit["trial"], "number": fit.get("number")}))
            else:
                refusal = fit.get("refusal", "")
                unscored.append(UnscoredTrial(option=option, stand_in=stand_in,
                                              number=fit.get("number"), refusal=refusal))
                place = f"at the {stage.name.replace('_', ' ')} stage"
                scope = " only for this stand-in" if refusal else ""
                if stage.name == NEIGHBOUR_STAGE:
                    place, scope = "where it compares its own Predictor lists", ""
                elif stage.of.move.by_model:
                    scope = ""
                message = (f"{stand_in} has no Validation score and interval with option "
                           f"{option} {place}. The search "
                           f"skips this option{scope}.{scoring_note(refusal)}")
                skipped.append(message)
                warn(message, SkippedFitWarning, stacklevel=2)
    return trials, unscored, skipped


def _paired_comparisons(
    stage: _Stage, trials: list[StageTrial], best: dict[str, str],
    stand_ins: dict[str, dict[str, int]], choices: dict[str, dict[str, str]],
    sitting: _Sitting, fingerprint: str,
) -> list[StageComparison]:
    """The option `stage` keeps compared with each stand-in's `best`, where that is another."""
    comparisons = []
    move = stage.of.move
    for stand_in, option in best.items():
        if option == move.kept_option:
            continue
        losses = {trial.option: trial.validation_score for trial in trials
                  if trial.stand_in == stand_in}
        fields = partial(stage.comparison_fields, stand_in, option, choices[stand_in],
                         stand_ins[stand_in], losses=losses)
        saved_fields = _saved_fit(sitting, ("stage", move.name, stand_in, "comparison"),
                                  fingerprint, fields)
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
                                          in fields.get("comparisons", [])],
                             unscored=[UnscoredTrial(**tried) for tried
                                       in fields.get("unscored", [])])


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
    candidates: list[SearchCandidate], moves: Sequence[OfferedMove],
    model_stand_ins: dict[str, str], steps: OwnSteps, sitting: _Sitting, fingerprint: str,
    model_inputs: Callable[[str, dict[str, str]], object] | None,
) -> list[SearchCandidate]:
    """`candidates` with the runner-up of each move that `checks_runner_up` checked for each of
    the best models. Their Predictor lists aren't: a Family shares its list."""
    checked = {offered.move.name for offered in moves if offered.move.checks_runner_up}
    results = candidates.copy()
    for stage in sitting.record.stages:
        if stage.stage not in checked:
            continue
        for position in _best_model_positions(candidates):
            candidate = results[position]
            stand_in = model_stand_ins[candidate.model]
            runner_up = _best_trial(stage.trials, stand_in,
                                    exclude_option=stage.choices.get(stand_in))
            if runner_up is None:
                continue
            current = _model_fingerprint(fingerprint, candidate.model, candidate.stage_choices,
                                         model_inputs)
            results[position] = _runner_up_result(candidate, stage.stage, runner_up.option,
                                                  steps, sitting, current)
    return results


def _runner_up_result(
    baseline: SearchCandidate, stage: str, option: str, steps: OwnSteps, sitting: _Sitting,
    fingerprint: str,
) -> SearchCandidate:
    """`baseline`, or the same candidate with the runner-up `option` of `stage` where a paired
    interval shows it better."""
    alternative = {**baseline.stage_choices, stage: option}
    current = _fingerprint_after(fingerprint, stage, baseline=asdict(baseline),
                                 alternative=alternative)

    def comparison_fields() -> dict[str, object]:
        fit_baseline = replace(baseline, stage_choices=baseline.stage_choices.copy(),
                               settings=baseline.settings.copy())
        comparison = steps.check_runner_up(fit_baseline, alternative.copy())
        if isinstance(comparison, ScoreRefusal):
            return {"candidate": None, "interval": None, "refusal": comparison.reason}
        if comparison is None:
            return {"candidate": None, "interval": None}
        trial, improvement = comparison
        return {"candidate": asdict(trial), "interval": improvement}

    def recall(fields: dict[str, object]) -> None:
        if steps.recall_runner_up is not None:
            steps.recall_runner_up(baseline, fields.get("begun", []))

    result = _saved_fit(sitting, ("runner-up", baseline.model, stage), current,
                        comparison_fields, recall)
    interval = result["interval"]
    words = stage.replace("_", " ")
    taken, reason = baseline, f"The runner-up for {words} wasn't shown better."
    comparison = None
    if interval is None or not all(map(isfinite, interval)):
        reason = (f"{baseline.model} has no paired Validation interval for the runner-up in "
                  f"{words}.{scoring_note(result.get('refusal', ''))} "
                  "The search keeps its current choice.")
        warn(reason, SkippedFitWarning, stacklevel=2)
    else:
        if interval[0] > 0:
            taken = _candidate_from_checkpoint(result["candidate"])
            reason = (f"The runner-up for {words} was shown better by a paired Validation "
                      "interval.")
        comparison = StageComparison(
            stand_in=baseline.model, current=baseline.stage_choices.get(stage, ""),
            alternative=option, gain=None, interval=tuple(interval), reason=reason)
    tried = result["candidate"]
    sitting.record.add(FIT, RUNNER_UP_STEP, baseline.model, option,
                       score=None if tried is None else tried["validation_score"],
                       number=result.get("number"), reason=result.get("refusal", ""))
    sitting.record.add(CHOICE, RUNNER_UP_STEP, baseline.model,
                       taken.stage_choices.get(stage, ""), score=taken.validation_score,
                       reason=reason, comparison=comparison, number=taken.number)
    return taken


def _model_fingerprint(earlier: str, model: str, choices: dict[str, str],
                       model_inputs: Callable[[str, dict[str, str]], object] | None) -> str:
    """Extend only the affected model's Checkpoints, keeping earlier stage fits valid."""
    if model_inputs is None:
        return earlier
    inputs = model_inputs(model, choices)
    if inputs is None:
        return earlier
    return _fingerprint_after(earlier, model, inputs=inputs)


def _pinned_candidates(branch: SearchRows, steps: OwnSteps, sitting: _Sitting,
                       fingerprint: str, saved: SavedSearch) -> list[SearchCandidate]:
    """Each pinned model of `branch` fitted at its choices, but those without a score."""
    candidates = []
    for model, family in branch.models.items():
        if model not in branch.pinned:
            continue
        if steps.fit_pinned is None:
            warn(f"No fit was supplied for pinned model {model}.", stacklevel=3)
            continue
        choices = branch.pinned[model]
        current = _fingerprint_after(
            _model_fingerprint(fingerprint, model, choices, saved.model_inputs), "pinned",
            family=family, choices=choices, inputs=dict(saved.stage_inputs))
        candidate = _pinned_result(model, family, choices, steps, sitting, current)
        if candidate is not None:
            candidates.append(candidate)
    return candidates


def _pinned_result(
    model: str, family: str, choices: dict[str, str], steps: OwnSteps, sitting: _Sitting,
    fingerprint: str,
) -> SearchCandidate | None:
    """A pinned model's candidate, None without a score. The record gets its fit, with why it
    has no score where that is known."""
    def candidate_fields() -> dict[str, object]:
        candidate = steps.fit_pinned(model, family, choices.copy())
        if isinstance(candidate, ScoreRefusal):
            return {"candidate": None, "refusal": candidate.reason}
        return {"candidate": asdict(candidate) if candidate is not None else None}

    def recall(fields: dict[str, object]) -> None:
        if steps.recall_pinned is not None and fields["candidate"] is not None:
            steps.recall_pinned(_candidate_from_checkpoint(fields["candidate"]),
                                fields.get("number"))

    result = _saved_fit(sitting, ("pinned", model), fingerprint, candidate_fields, recall)
    candidate, reason = None, "The Run file pins its choices."
    if result["candidate"] is None:
        warn(f"Pinned model {model} has no Validation score. The search continues."
             f"{scoring_note(result.get('refusal', ''))}", SkippedFitWarning, stacklevel=2)
        if result.get("refusal"):
            reason = result["refusal"]
    else:
        candidate = _candidate_from_checkpoint(result["candidate"])
    sitting.record.add(FIT, PINNED_STEP, model, "", reason=reason, number=result.get("number"),
                       score=None if candidate is None else candidate.validation_score)
    return candidate
