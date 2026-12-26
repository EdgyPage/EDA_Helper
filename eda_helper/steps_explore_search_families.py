"""The Predictor list each Family takes from its own fits (`_family_fits` and `_family_gain`
are what the rule reads; `search` applies it), and what the leaderboard and the Model cards
say of how each list was chosen.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from . import search
from .records import SearchStageResult, StageTrial
from .reduction import NEIGHBOUR_LISTS_CHANGE
from .steps_explore import SEED
from .steps_explore_search_fits import (
    _SearchRows, _held_stage_fit, _loss_of, _stand_in_settings,
)
from .steps_explore_search_lists import list_changes_text
from .suite_models import FittedModel, ScoreRefusal, model_row
from .text import number_text


# How a searched model's card opens on the rote features its choices turned off.
ROTE_FEATURES_OFF = ("The search turned the rote features (Predictors made from a column, such "
                     "as a category's frequency) off for this model,")


def _plain_trials_of(found: _SearchRows, models: Iterable[str]
                     ) -> list[tuple[StageTrial, FittedModel]]:
    """Each scored plain fit of `models` on a list the search still has, as a trial of that
    list, beside the fit: a later cycle's shorter lists leave out the fits on the longer."""
    trials = []
    for key, fit in found.plain_fits.items():
        loss = found.losses.get(key)
        if (fit.row in models and isinstance(loss, tuple) and fit.predictor_set in found.lists
                and found.listed({search.PREDICTORS_STAGE: fit.predictor_set})
                == list(fit.predictors)):
            trials.append((StageTrial(option=fit.predictor_set, stand_in=fit.row,
                                      validation_score=loss[0], validation_interval=loss[1]),
                           fit))
    return trials


def _family_fits(found: _SearchRows, _family: str, choices: dict[str, dict[str, str]]
                 ) -> list[StageTrial]:
    """The scored fits already made of a Family's models, those of `choices`, on each Predictor
    list (`search.run_search`'s `family_fits`): their plain fits, and the predictors stage's of
    one that is a stand-in."""
    trials = [trial for trial, _ in _plain_trials_of(found, choices)]
    for stage in found.stages:
        if stage.stage == search.PREDICTORS_STAGE:
            trials += [trial for trial in stage.trials if trial.stand_in in choices]
    # A stand-in's plain fit can be its stage fit too.
    return list(dict.fromkeys(trials))


def _family_gain(found: _SearchRows, _family: str, full: StageTrial, alternative: StageTrial
                 ) -> tuple[float, tuple[float, float]] | ScoreRefusal | None:
    """How much a Family's best fit on another list, `alternative`, lowers the Validation loss
    from its best on every Predictor, `full`, with the paired interval (`search.run_search`'s
    `compare_family`)."""
    plain_fits = dict(_plain_trials_of(found, [full.stand_in, alternative.stand_in]))
    fits = []
    for trial in (full, alternative):
        if trial in plain_fits:
            fits.append(plain_fits[trial])
            continue
        choices = _choices_before_lists(found.stages, trial.stand_in)
        choices[search.PREDICTORS_STAGE] = trial.option
        fits.append(_held_stage_fit(found, trial.stand_in, choices,
                                    _stand_in_settings(trial.stand_in),
                                    search.stage_rows_of(found.training, SEED),
                                    found.validation))
    return None if None in fits else _loss_of(found.rows, found.validation, fits)


def _choices_before_lists(stages: list[SearchStageResult], stand_in: str) -> dict[str, str]:
    """What `stand_in` had chosen when the predictors stage began."""
    choices = {}
    for stage in stages:
        if stage.stage == search.PREDICTORS_STAGE:
            break
        if stand_in in stage.choices:
            choices[stage.stage] = stage.choices[stand_in]
    return choices


def _stages_with_choices(found: _SearchRows, stages: list[SearchStageResult]
                         ) -> Iterator[tuple[SearchStageResult, dict[str, dict[str, str]]]]:
    """Each of `stages` with the choices each stand-in, and kNN, had made before it."""
    choices_so_far: dict[str, dict[str, str]] = {}
    for stage in stages:
        if stage.stage == search.NEIGHBOUR_STAGE:
            # kNN starts from its stand-in's choices.
            stand_in = search.stand_in_of(model_row(search.NEIGHBOUR_MODEL).family,
                                          found.rows.target_type)
            choices_so_far[search.NEIGHBOUR_MODEL] = choices_so_far.get(stand_in, {})
        yield stage, choices_so_far
        for stand_in, option in stage.choices.items():
            choices_so_far.setdefault(stand_in, {})[stage.stage] = option


def _family_lists_of(stages: list[SearchStageResult], lists: dict[str, list[str]]
                     ) -> dict[str, dict[str, object]]:
    """Each Family's Predictor list ("family_list") and its best fits on the full list and on
    another, the fit whose list was taken named first ("family_list_decided_by"), for the
    leaderboard's columns of those names; and for the run log, why ("reason"; empty for
    kNN's, whose own stage says it) and the Predictors of the full list that its list, one of
    `lists`, leaves out ("columns_left_out"), with the other list its best fits compared, if
    any ("compared_with"). kNN's own comparison is its Family's."""
    found = {}
    reasons = _comparison_reasons_of(stages)
    for stage in stages:
        why = {}
        if stage.stage == search.FAMILY_STAGE:
            choices = stage.choices
            why = {family: reasons.get(family) or _kept_full_reason(family, stages)
                   for family in choices}
        elif stage.stage == search.NEIGHBOUR_STAGE:
            choices = {model_row(model).family: option
                       for model, option in stage.choices.items()}
        else:
            continue
        for family, option in choices.items():
            best = search.best_on_full_and_another([
                trial for trial in stage.trials if model_row(trial.stand_in).family == family])
            decided_by = sorted((trial for trial in best if trial is not None),
                                key=lambda trial: trial.option != option)
            found[family] = {
                "family_list": option,
                "family_list_decided_by": ", against ".join(
                    f"{trial.stand_in} on the {trial.option} list" for trial in decided_by),
                "reason": why.get(family, ""),
                "compared_with": [trial.option for trial in decided_by
                                  if trial.option != option],
                "columns_left_out": _columns_left_out_by(option, lists)}
    return found


def _columns_left_out_by(option: str, lists: dict[str, list[str]]) -> list[str]:
    """The Predictors of the full list, one of `lists`, that the list `option` leaves out: none
    for kNN's principal components, which read every one."""
    full = lists[search.EVERY_PREDICTOR]
    kept = set(lists.get(option, full))
    return [name for name in full if name not in kept]


def _add_choice_reasons(record: dict[str, object], found: _SearchRows,
                        stages: list[SearchStageResult],
                        pinned: dict[str, dict[str, str]]) -> None:
    """Save in the search's `record` how each searched candidate's list was chosen, for its
    Model card, where the search compared any: its Family's choice, or kNN's own; and how its
    preparation was, where it compared two. A pinned model skips the stages."""
    preparation_reasons = _preparation_reasons_of(stages)
    for candidate in record["candidates"]:
        model = candidate["model"]
        if model in preparation_reasons and model not in pinned:
            candidate["preparation_choice"] = (
                f"{preparation_reasons[model]} {search.PREPARATION_RULE}")
    reasons = _comparison_reasons_of(stages)
    if not reasons:
        return
    knn_compared_lists = any(stage.stage == search.NEIGHBOUR_STAGE for stage in stages)
    changes = f"{search.PREDICTOR_LIST_CHANGE}{list_changes_text(found.lists)}"
    list_choices = {}
    for candidate in record["candidates"]:
        model = candidate["model"]
        without_rote = (bool(found.features) and record["choices"][candidate["name"]].get(
            "rote_features") == "off")
        if model == search.NEIGHBOUR_MODEL and knn_compared_lists:
            if model not in pinned and model in reasons:
                reason = reasons[model]
                if without_rote:
                    reason = (f"{reason} {ROTE_FEATURES_OFF} so here every Predictor means "
                              "every one but those.")
                list_choices[candidate["name"]] = (
                    f"{reason} {search.PREDICTOR_LIST_RULE} {NEIGHBOUR_LISTS_CHANGE}")
            continue
        if model not in pinned:
            family = model_row(model).family
            reason = _family_list_reason(reasons.get(family) or
                                         _kept_full_reason(family, stages),
                                         len(found.training), without_rote=without_rote)
            list_choices[candidate["name"]] = (
                f"{reason} {search.PREDICTOR_LIST_RULE} {changes}")
    if list_choices:
        record["list_choices"] = list_choices


def _family_list_reason(reason: str, training_rows: int, *, without_rote: bool) -> str:
    """A Family's `reason` for its list as one of its models' cards says it: that this model
    reads the list, and what sets the fits compared apart from it, a sample of many
    `training_rows` or, `without_rote`, the rote features."""
    if training_rows > search.STAGE_TRAINING_ROWS:
        reason = f"{reason} {search.FAMILY_SAMPLE_NOTE}"
    reason = f"{reason} This model reads its Family's list."
    if without_rote:
        reason = (f"{reason} {ROTE_FEATURES_OFF} so it reads none of them. The comparison can "
                  "have used a plain fit, which has the rote features on, so it is weaker "
                  "evidence for this model.")
    return reason


def _kept_full_reason(family: str, stages: list[SearchStageResult]) -> str:
    """Why a Family kept the full list where the search compared no two of its fits."""
    tried_another = False
    for stage in stages:
        if stage.stage == search.FAMILY_STAGE:
            others = [trial for trial in stage.trials if trial.option != search.EVERY_PREDICTOR]
            tried_another = any(model_row(trial.stand_in).family == family for trial in others)
    why = ("no fit of its models on another list had a smaller Validation loss"
           if tried_another else
           "the search had no scored fit of its models on another list to compare it with")
    return f"The {family} Family kept the full list (every Predictor): {why}."


def _comparison_reasons_of(stages: list[SearchStageResult]) -> dict[str, str]:
    """The reason for the Predictor list of each stand-in, of kNN and of each Family, by its
    name, where two lists were compared."""
    reasons = {}
    for stage in stages:
        if stage.stage == search.PREPARATION_STAGE:
            continue
        reasons |= {comparison.stand_in: comparison.reason for comparison in stage.comparisons}
    return reasons


def _preparation_reasons_of(stages: list[SearchStageResult]) -> dict[str, str]:
    """Why each model that tried its skewed columns straightened took the preparation it did."""
    reasons = {}
    for stage in stages:
        if stage.stage != search.PREPARATION_STAGE:
            continue
        reasons = {model: (f"For {model}, {search.NORMALIZED} (each skewed number column "
                           "straightened first) had no smaller Validation loss than "
                           f"{search.STANDARD} (every number column as it is), so the search "
                           f"kept {search.STANDARD}. {_losses_text_of(stage, model)}".rstrip())
                   for model in stage.choices}
        reasons |= {made.stand_in: made.reason for made in stage.comparisons}
    return reasons


def _losses_text_of(stage: SearchStageResult, model: str) -> str:
    """The Validation loss `model` had with each option of `stage`, as a sentence; "" where it
    lacks one's."""
    losses = {trial.option: number_text(trial.validation_score) for trial in stage.trials
              if trial.stand_in == model}
    if len(losses) < len(stage.options):
        return ""
    return (f"The losses were {losses[search.STANDARD]} for {search.STANDARD} and "
            f"{losses[search.NORMALIZED]} for {search.NORMALIZED}.")
