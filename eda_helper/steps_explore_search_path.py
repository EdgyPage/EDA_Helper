"""The search's path for the Report: each option its stages tried, the halving's rounds, the
best Validation score by scores asked for, and what to know of how the search ran.
"""

from __future__ import annotations

from collections import Counter
from itertools import chain

import pandas as pd

from . import search
from .artifacts import artifact_id_of
from .moves import FIT, FLAGS_MEANING, PREPARATION_RULE, PREPARATION_STAGE
from .records import ArtifactData, SearchStageResult
from .search_comparisons import AS_IS, STRAIGHTENED
from .run_summary import NEIGHBOUR_LISTS, SEARCH_PROFILE
from .steps_explore import SEARCH_PATH, SEARCH_RUNGS, SEARCH_STAGES, _table_artifact
from .steps_explore_search_families import (
    _comparison_reasons_of, _stages_with_choices,
)
from .steps_explore_search_fits import _SearchRows
from .steps_explore_search_moves import list_changes_text
from .steps_explore_search_neighbours import _component_count_of
from .steps_explore_search_rounds import _SearchCycle
from .wording import joined_as_list


# kNN's own comparison's reason, in the search's profile, beside every comparison's.
NEIGHBOUR_REASON = "neighbour_reason"
# Why each model took the preparation it did, a sentence or more for each, in the profile.
PREPARATION_REASONS = "preparation_reasons"
# The Predictor lists the search had none of, each with why, in the search's profile.
MISSING_LISTS = "missing_lists"
# The lists a model's choices left with nothing, a sentence for each model, in the profile.
EMPTIED_LISTS = "emptied_lists"


def _search_path_artifacts(cycles: list[_SearchCycle], *, tried_lists: bool
                           ) -> list[ArtifactData]:
    """The search's path for its Report: its stages (`_search_stages_table`), the halving's
    rounds (`_search_rungs_table`), the best Validation score so far by scores asked for
    (`_search_path_table`), and how many candidates the halving tried, with the past-budget
    warning or None, any fits the search skipped, `memory_limit`'s sentence where the limit left
    settings out, what to know of how the screens ran, the reason for each comparison of
    Predictor lists the search made and for each model's preparation, the lists kNN compared by
    its own scores and the reason for its choice, and, where a stand-in `tried_lists`, why the
    search lacked the others (SEARCH_PROFILE). The stages and the halving's rounds are the last
    of the search's `cycles`; the best score by scores asked for, the candidates and the skipped
    fits are all of them, their count under "cycles" where there are several."""
    found, stages = cycles[-1].found, cycles[-1].found.record.stages
    target = found.rows.target
    # Only the first round a model enters can introduce candidates.
    entered = chain.from_iterable(cycle.found.entered.values() for cycle in cycles)
    tried = sum(max(rounds.values()) for rounds in entered)
    past_budget = [cycle.past_budget if len(cycles) == 1 else
                   f"Cycle {number}: {cycle.past_budget}"
                   for number, cycle in enumerate(cycles, start=1)
                   if cycle.past_budget is not None]
    profile = {"candidates": tried, "past_budget": " ".join(past_budget) or None,
               "training_rows": len(found.training),
               EMPTIED_LISTS: _emptied_lists_notes(found, stages)}
    skipped = found.skipped
    if len(cycles) > 1:
        profile["cycles"] = len(cycles)
        skipped = list(dict.fromkeys(chain.from_iterable(cycle.found.skipped
                                                         for cycle in cycles)))
    if skipped:
        profile["skipped"] = skipped
    if found.memory_notes:
        profile["memory_limit"] = found.memory_notes[0]
    if found.screen_notes:
        profile["screens"] = found.screen_notes
    profile |= _reasons_in_profile(found, stages)
    if tried_lists and found.missing_lists:
        profile[MISSING_LISTS] = found.missing_lists
    return [
        _search_stages_table(found, stages),
        _search_rungs_table(target, found.entered),
        _search_path_table(target, list(chain.from_iterable(cycle.found.record.losses
                                                            for cycle in cycles))),
        ArtifactData(id=artifact_id_of(SEARCH_PROFILE, target), kind="test result",
                     title=f"The search of {target}",
                     caption="How many candidates the halving tried, and the warning where the "
                             "search went past its budget.",
                     n=len(found.validation), data=profile)]


def _reasons_in_profile(found: _SearchRows, stages: list[SearchStageResult]
                        ) -> dict[str, object]:
    """What the search's profile says of why each choice of the `stages` was made: of each
    comparison of Predictor lists, of kNN's own with the lists it compared, and of each model's
    preparation; each only where there was one."""
    profile = {}
    reasons = _comparison_reasons_of(stages)
    if reasons:
        profile["comparisons"] = list(reasons.values())
    preparation_reasons = found.record.reasons_at(PREPARATION_STAGE)
    if preparation_reasons:
        profile[PREPARATION_REASONS] = list(preparation_reasons.values())
    for stage in stages:
        if stage.stage == search.NEIGHBOUR_STAGE:
            profile[NEIGHBOUR_LISTS] = stage.options
            if search.NEIGHBOUR_MODEL in reasons:
                profile[NEIGHBOUR_REASON] = reasons[search.NEIGHBOUR_MODEL]
    return profile


def _emptied_lists_notes(found: _SearchRows, stages: list[SearchStageResult]) -> list[str]:
    """A sentence for each model that compared Predictor lists, on those its choices left with
    nothing."""
    notes = {}
    for stage, choices_so_far in _stages_with_choices(found, stages):
        if stage.stage not in (search.PREDICTORS_STAGE, search.NEIGHBOUR_STAGE):
            continue
        for model in dict.fromkeys(trial.stand_in for trial in stage.trials):
            emptied = found.emptied_lists(choices_so_far.get(model, {}))
            if emptied:
                lists = "list" if len(emptied) == 1 else "lists"
                notes[model] = (f"For {model}, the {joined_as_list(emptied)} {lists} held only "
                                "rote features, which its earlier choice turned off, so "
                                "nothing was left there to try.")
    return list(notes.values())


def _search_stages_table(found: _SearchRows, stages: list[SearchStageResult]) -> ArtifactData:
    """Each option of the `stages`, kNN's own and each model's preparation last, with each
    stand-in's Validation score and interval, whether the stand-in chose it, and, for a
    Predictor list, the Predictors it has that stand-in read, their count, whether its choices
    leave the rote features out of them, how many components kNN's reduced list reads them
    through, and its other names, a list the same as an earlier one having no row of its own
    (SEARCH_STAGES). The Families' choices read these fits and the plain ones, so they have no
    rows; the leaderboard names them."""
    target = found.rows.target
    trials = []
    for stage, choices_so_far in _stages_with_choices(found, stages):
        if stage.stage == search.FAMILY_STAGE:
            continue
        for trial in stage.trials:
            other_names, listed, count, components, left_out = [], [], None, None, False
            if stage.stage in (search.PREDICTORS_STAGE, search.NEIGHBOUR_STAGE):
                choices = choices_so_far.get(trial.stand_in, {})
                names_by_list = found.names_by_list(choices)
                if trial.option not in [*names_by_list, search.REDUCED_LIST]:
                    continue
                emptied = found.emptied_lists(choices)
                other_names = [name for name in names_by_list.get(trial.option, [])
                               if name not in emptied]
                choices = choices | {search.PREDICTORS_STAGE: trial.option}
                listed = found.listed(choices)
                count = len(listed)
                left_out = found.leaves_out_rote(choices)
                if trial.option == search.REDUCED_LIST:
                    components = _component_count_of(found, choices)
            low, high = trial.validation_interval
            trials.append({"stage": stage.stage, "option": trial.option,
                           "stand_in": trial.stand_in,
                           "validation_score": trial.validation_score,
                           "validation_low": low, "validation_high": high,
                           "chosen": stage.choices.get(trial.stand_in) == trial.option,
                           "predictor_count": count,
                           "predictors": ", ".join(listed),
                           "rote_features_left_out": left_out, "components": components,
                           "same_list_as": ", ".join(other_names)})
    table = pd.DataFrame(trials, columns=["stage", "option", "stand_in", "validation_score",
                                          "validation_low", "validation_high", "chosen",
                                          "predictor_count", "predictors",
                                          "rote_features_left_out", "components",
                                          "same_list_as"])
    return _table_artifact(
        artifact_id_of(SEARCH_STAGES, target), f"The search's stages for {target}", table,
        _search_stages_caption(found, stages, table))


def _flags_meaning_text(table: pd.DataFrame) -> str:
    """What on and off are at each stage of flags in the `table` of the search's stages."""
    text = ""
    for stage, meaning in FLAGS_MEANING.items():
        if table["stage"].eq(stage).any():
            text = f"{text} At the stage {stage}, {meaning}"
    return text


def _search_stages_caption(found: _SearchRows, stages: list[SearchStageResult],
                           table: pd.DataFrame) -> str:
    """The caption of the `table` of the search's `stages`, saying only what it holds."""
    caption = ("Each option of each stage, the Validation score each stand-in model had with "
               "it and its interval (smaller is better), and the option each stand-in chose, "
               "frozen for the stages after it.")
    if any(entry.kind == FIT and entry.score is None for entry in found.record.entries
           if entry.step in found.options):
        caption = ("Each option a stand-in model could score, its Validation score and "
                   "interval (smaller is better), and the option it chose for later stages.")
    if _comparison_reasons_of(stages):
        caption = f"{caption} {search.PREDICTOR_LIST_RULE}"
    caption = f"{caption}{_flags_meaning_text(table)}"
    if table["predictor_count"].notna().any():
        caption = (f"{caption}{list_changes_text(found.lists)} predictor_count is how many "
                   "Predictors the model reads from the list, and predictors names them.")
    if table["rote_features_left_out"].any():
        caption = (f"{caption} rote_features_left_out marks each list that leaves out the rote "
                   "features (Predictors made from a column, such as a category's frequency), "
                   "since the model's choice at that stage turned them off.")
    if table["components"].notna().any():
        caption = (f"{caption} components is how many principal components the reduced list "
                   "reads its Predictors through.")
    if table["same_list_as"].ne("").any():
        caption = (f"{caption} Where several lists give a model the same Predictors, it is "
                   "fitted on them once: same_list_as gives the list's other names.")
    if table["stage"].eq(search.NEIGHBOUR_STAGE).any():
        caption = (f"{caption} The stage {search.NEIGHBOUR_STAGE} is k-nearest neighbours' own "
                   "comparison of Predictor lists, by its own scores.")
    if table["stage"].eq(PREPARATION_STAGE).any():
        caption = (f"{caption} The stage {PREPARATION_STAGE} is each model's own, by "
                   f"its own scores. {AS_IS} reads each number column as it is, "
                   "which a model that scales then scales by its mean and spread. "
                   f"{STRAIGHTENED} first straightens each skewed one by a power, such "
                   "as a log, which draws in its long tail. "
                   f"{PREPARATION_RULE}")
    return caption


def _search_rungs_table(target: str, entered: dict[str, Counter[int]]) -> ArtifactData:
    """How many of each model's halving candidates entered each round and how many went on
    (SEARCH_RUNGS)."""
    rungs = []
    for model, rounds in entered.items():
        rungs += [{"model": model, "rung": rung, "entered": count, "went_on": rounds[rung + 1]}
                  for rung, count in rounds.items()]
    return _table_artifact(
        artifact_id_of(SEARCH_RUNGS, target), f"The halving's rounds for {target}",
        pd.DataFrame(rungs, columns=["model", "rung", "entered", "went_on"]),
        "How many of each model's candidates entered each round of successive halving, and how "
        "many went on to the next.")


def _search_path_table(target: str, losses: list[float | None]) -> ArtifactData:
    """The best of `losses` so far at each count of scores asked for where it improved, and at
    the last (SEARCH_PATH)."""
    path = []
    for spent, loss in enumerate(losses, start=1):
        if loss is not None and (not path or loss < path[-1]["best_validation_score"]):
            path.append({"fits_spent": spent, "best_validation_score": loss})
    if path and path[-1]["fits_spent"] < len(losses):
        path.append({"fits_spent": len(losses),
                     "best_validation_score": path[-1]["best_validation_score"]})
    return _table_artifact(
        artifact_id_of(SEARCH_PATH, target),
        f"The search's best Validation score so far for {target}",
        pd.DataFrame(path, columns=["fits_spent", "best_validation_score"]),
        "The best Validation score the stages and the halving had found after each count of "
        "scores asked for (fits_spent, which counts a score read again too), where it improved "
        "and at the last score.")
