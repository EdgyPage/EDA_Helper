"""explore's models read beside their size: how many Predictors each reads, the best model
of each size group, and each searched model's smallest list that scores about as well as its
best.
"""

from __future__ import annotations

import json
import math
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from functools import partial
from itertools import chain

import numpy as np
import pandas as pd

from . import intervals, search
from .artifacts import artifact_id_of
from .fit_numbers import reuse_number
from .missing_data import Fill
from .records import ArtifactData, SearchStageResult
from .run_plan import BASELINE_ROW
from .moves import STAGE_PINS
from .search import loss_name_of
from .segments import ranked_rows_of, ranking_measures_of, resampled_auc_of
from .steps_explore import SEED, _whose_of
from .steps_explore_model_rows import _columns_read_by, _units_at, _weights_at
from .steps_explore_search_families import _plain_trials_of, _stages_with_choices
from .steps_explore_search_fits import (
    _SearchRows, _fit_key, _held_stage_fit, _loss_of, _stand_in_settings,
)
from .suite_models import CLASS_TYPES, NUMBER_TYPES, FittedModel, ModelRows, ModelScores
from .text import number_text


# Each size group of models and the most Predictors one in it reads; more is MOST_PREDICTORS.
SIZE_GROUP_ENDS = {"1-2": 2, "3-4": 4, "5-8": 8, "9-16": 16}
MOST_PREDICTORS = "17+"
SIZE_GROUPS_TEXT = f"{', '.join(SIZE_GROUP_ENDS)} or {MOST_PREDICTORS}"
# Each leaderboard's best model of each size group, and each searched model's smallest list
# that scores about as well as its best.
SIZE_GROUPS = "table:size-groups"
SMALLEST_LISTS = "table:smallest-lists"


def _leading_measure_of(rows: ModelRows) -> str:
    """The measure the leaderboards of the Target of `rows` rank by first."""
    return ranking_measures_of(rows.target_type not in NUMBER_TYPES)[0]


def _size_group_of(count: int) -> str:
    """The size group of a model that reads `count` Predictors, each group twice as wide as
    the last; empty for one that reads none."""
    if count == 0:
        return ""
    for group, most in SIZE_GROUP_ENDS.items():
        if count <= most:
            return group
    return MOST_PREDICTORS


def _predictor_count_of(names: Iterable[str], sources: dict[str, list[str]],
                        fills: Iterable[Fill]) -> int:
    """How many Predictors a fit on `names` reads: each interaction counted by the ones it is
    made from (`sources`), and a missing indicator of `fills` as the Predictor it marks."""
    column_of = {fill.indicator: fill.column for fill in fills}
    return len({column_of.get(name, name) for name in _columns_read_by(names, sources)})


def _predictor_counts_of(fits: list[FittedModel], fills: Iterable[Fill],
                         setup: dict[str, object]) -> dict[str, int]:
    """How many Predictors each of `fits` reads, by its name: none for the baseline, whatever
    its list."""
    # A plain fit reads every accepted interaction or none, so each can stand for them all.
    accepted = list(chain.from_iterable(item["columns"]
                                        for item in setup.get("interactions", [])))
    sources = dict.fromkeys(setup.get("interaction_names", []), accepted)
    sources |= setup["search"].get("interaction_sources", {})
    return {fit.name: 0 if fit.row == BASELINE_ROW else
            _predictor_count_of(fit.predictors, sources, fills) for fit in fits}


def _with_sizes(board: ArtifactData, counts: dict[str, int], measure: str) -> ArtifactData:
    """A leaderboard with each model's count of Predictors (`counts`), its size group, and the
    best ranked model that reads fewer with its score, the leading `measure`."""
    data = board.data.copy()
    data["predictor_count"] = data["model"].map(counts).astype(int)
    data["size_group"] = [_size_group_of(count) for count in data["predictor_count"]]
    data["best_with_fewer"] = ""
    data["score_with_fewer"] = math.nan
    ranked = _ranked_with_predictors(data)
    # One row a compared model, of which a run has a few dozen.
    for place, count in ranked["predictor_count"].items():
        fewer = ranked[ranked["predictor_count"] < count]
        if len(fewer):
            best = fewer.iloc[0]
            data.loc[place, "best_with_fewer"] = best["model"]
            data.loc[place, "score_with_fewer"] = best[measure]
    return replace(board, data=data, caption=(
        f"{board.caption} predictor_count is how many Predictors the fit reads, an interaction "
        "counted by those it is made from and a missing indicator as the Predictor it marks; "
        "one the fit gave no weight still counts, and the baseline reads none. size_group is "
        f"the count's group: {SIZE_GROUPS_TEXT}. best_with_fewer is the best ranked model that "
        f"reads strictly fewer Predictors, and score_with_fewer its {measure}, both empty "
        "where none does; the baseline isn't one."))


def _ranked_with_predictors(board: pd.DataFrame) -> pd.DataFrame:
    """A leaderboard's ranked models that read a Predictor, best first: all but the baseline."""
    ranked = ranked_rows_of(board)
    return ranked[ranked["predictor_count"] > 0]


def _size_group_tables_of(rows: ModelRows, scores: ModelScores,
                          boards: list[ArtifactData]) -> list[ArtifactData]:
    """The best model of each size group on each of the leaderboards `boards`, with its loss
    less the best model's, paired on the Validation resamples (SIZE_GROUPS): none for a board
    that ranks only the baseline."""
    yes_no = rows.target_type not in NUMBER_TYPES
    labels = rows.classes if rows.target_type in CLASS_TYPES else [""]
    measure = _leading_measure_of(rows)
    # Each class of several is ranked against the rest, as a yes/no Target is.
    loss = loss_name_of("boolean" if yes_no else rows.target_type)
    tables = []
    for label, board in zip(labels, boards, strict=True):
        ranked = _ranked_with_predictors(board.data)
        if ranked.empty:
            continue
        best = ranked.drop_duplicates("size_group")
        losses = -best[measure] if yes_no else best[measure]
        ends = _loss_less_best_intervals(rows, scores, label, best["model"].tolist())
        table = best[["size_group", "model", "predictor_count"]].reset_index(drop=True)
        table["loss_less_best"] = (losses - losses.iloc[0]).to_numpy()
        table[["loss_less_best_low", "loss_less_best_high"]] = ends
        table["within_best"] = table["loss_less_best_low"] <= 0
        tables.append(ArtifactData(
            id=artifact_id_of(SIZE_GROUPS, rows.target, label), kind="table",
            title=f"The best model of each size group for {_whose_of(rows.target, label)}",
            n=len(scores.positions), data=table, caption=(
                "Each row is the best ranked model of one size group, those that read "
                f"{SIZE_GROUPS_TEXT} Predictors, the best model overall first. The baseline, "
                "which reads none, and a group with no ranked model are left out. The loss "
                f"minus the best model's is the model's Validation loss (the {loss}) minus "
                f"the best model's, with its {intervals.level_text(rows.level)} interval, "
                "paired on the same resamples; above 0 is worse. Where the interval reaches 0 "
                "or below (within_best in the Data packet), these rows don't show the model "
                "to be worse than the best.")))
    return tables


def _loss_less_best_intervals(rows: ModelRows, scores: ModelScores, label: str,
                              models: list[str]) -> list[tuple[float, float]]:
    """The interval of each of `models`' leading loss less the first one's, both measured on
    the same Unit resamples of the Validation part: the class `label`'s AUC for a Target of
    several classes, whose saved ranking draws are of every class together. No interval where
    the part holds one Unit."""
    best, *others = models
    positions = scores.positions
    units = _units_at(rows, positions)
    if len(np.unique(units)) < 2:
        return [(0.0, 0.0), *[(math.nan, math.nan)] * len(others)]
    if rows.target_type not in CLASS_TYPES:
        draws = {name: scores.ranking_draws[name][:, 0] for name in models}
        return [(0.0, 0.0), *(intervals.percentile_interval_of(draws[name] - draws[best],
                                                               rows.level) for name in others)]
    if not others:
        return [(0.0, 0.0)]
    code = rows.classes.index(label)
    is_class = (rows.values[positions] == code).astype(np.float64)
    weights = _weights_at(rows, positions)
    aucs = {name: resampled_auc_of(is_class, scores.predictions[name][:, code], units, weights)
            for name in models}

    def losses(counts: np.ndarray) -> dict[str, np.ndarray]:
        best_auc = aucs[best](counts)
        return {name: best_auc - aucs[name](counts) for name in others}
    ends = intervals.unit_resampled_intervals_of(losses, units, SEED, rows.level)
    return [(0.0, 0.0), *(ends[name] for name in others)]


@dataclass(frozen=True, kw_only=True)
class _ScoredList:
    """One Predictor list a model was scored on: the list's `option` name, how many Predictors
    the fit reads, its Validation `loss` with its `interval`, and the `fit`, or None for a
    stage's fit, which the stage `choices` find (`_loss_draws_of`). A plain fit has no
    `choices`: a pin that names none takes its."""

    option: str
    predictor_count: int
    loss: float
    interval: tuple[float, float]
    fit: FittedModel | None = None
    choices: dict[str, str] = field(default_factory=dict)


def _scored_lists_of(found: _SearchRows, stages: list[SearchStageResult], model: str,
                     fits: list[FittedModel], record: dict[str, object]) -> list[_ScoredList]:
    """Each Predictor list `model` was scored on over every Validation row: by its plain fits,
    by its candidates among the search's `fits` (their choices and settings in `record`), and,
    for a stand-in or kNN, by the fits of the one of `stages` that compares its lists."""
    count = partial(_predictor_count_of, sources=found.interaction_sources,
                    fills=found.rows.fills)
    scored = [_ScoredList(option=trial.option, loss=trial.validation_score,
                          interval=trial.validation_interval, fit=fit,
                          predictor_count=count(fit.predictors))
              for trial, fit in _plain_trials_of(found, [model])]
    for candidate, fit in zip(record["candidates"], fits, strict=True):
        if fit.row != model:
            continue
        choices = record["choices"][fit.name]
        key = _fit_key(found, model, choices, candidate["settings"], found.training,
                       found.validation)
        loss = found.losses.get(key) or _loss_of(found.rows, found.validation, [fit])
        if isinstance(loss, tuple):
            scored.append(_ScoredList(
                option=choices[search.PREDICTORS_STAGE], loss=loss[0], interval=loss[1],
                fit=fit, choices=choices, predictor_count=count(fit.predictors)))
    for stage, choices_so_far in _stages_with_choices(found, stages):
        if stage.stage != search.list_stage_of(model):
            continue
        for trial in stage.trials:
            if trial.stand_in == model:
                choices = choices_so_far.get(model, {}) | {
                    search.PREDICTORS_STAGE: trial.option}
                scored.append(_ScoredList(
                    option=trial.option, loss=trial.validation_score,
                    interval=trial.validation_interval, choices=choices,
                    predictor_count=count(found.listed(choices))))
    return scored


def _loss_draws_of(found: _SearchRows, model: str, scored: _ScoredList) -> np.ndarray | None:
    """The Validation loss of `model`'s fit on the list `scored` on each Unit resample, the
    same resamples for every fit. A stage's fit is made again only where a stopped search no
    longer holds its losses; None where they can't be measured."""
    fit = scored.fit
    if fit is None:
        training = search.stage_rows_of(found.training, SEED)
        key = _fit_key(found, model, scored.choices, _stand_in_settings(model), training,
                       found.validation)
        if found.loss_draws.get(key) is not None:
            return found.loss_draws[key]
        # A search never stopped would hold them, so the fit isn't a new one.
        with reuse_number(found.numbers.get(key) if key in found.loss_draws else None):
            fit = _held_stage_fit(found, model, scored.choices, _stand_in_settings(model),
                                  training, found.validation)
        if fit is None:
            return None
    draws = []
    _loss_of(found.rows, found.validation, [fit], draws=draws)
    return np.concatenate(draws) if draws else None


def _smallest_lists_of(found: _SearchRows, stages: list[SearchStageResult],
                       models: Iterable[str], fits: list[FittedModel],
                       record: dict[str, object]) -> list[dict[str, object]]:
    """For each of the searched `models` with a score, the row of SMALLEST_LISTS: its best list
    (`_scored_lists_of`), and the smallest whose loss is within one standard error of it, with
    the paired interval of the two losses' difference. The standard error is the best loss's
    interval's width over twice a normal interval's reach. No list is picked by it."""
    table = []
    for model in models:
        scored = _scored_lists_of(found, stages, model, fits, record)
        if not scored or (model == search.NEIGHBOUR_MODEL and found.neighbour_refusals):
            continue
        best = min(scored, key=lambda made: (made.loss, made.predictor_count))
        low, high = best.interval
        standard_error = (high - low) / (2 * intervals.normal_reach_of(found.rows.level))
        within = [made for made in scored if made.loss <= best.loss + standard_error]
        smallest = min(within, key=lambda made: (made.predictor_count, made.loss))
        difference, ends = 0.0, (0.0, 0.0)
        if smallest.predictor_count == best.predictor_count:
            smallest = best
        else:
            difference, ends = smallest.loss - best.loss, (math.nan, math.nan)
            draws, best_draws = (_loss_draws_of(found, model, made)
                                 for made in (smallest, best))
            if draws is not None and best_draws is not None:
                ends = intervals.percentile_interval_of(draws - best_draws, found.rows.level)
        table.append({
            "model": model, "best_list": best.option, "best_count": best.predictor_count,
            "best_loss": best.loss, "smallest_list": smallest.option,
            "smallest_count": smallest.predictor_count, "smallest_loss": smallest.loss,
            "cutoff_loss": best.loss + standard_error, "pin": _pin_text(model, smallest),
            "loss_less_best": difference, "loss_less_best_low": ends[0],
            "loss_less_best_high": ends[1]})
    return table


def _pin_text(model: str, scored: _ScoredList) -> str:
    """What to write in the Run file's `suite.pin` to have `model` read the list `scored`: the
    list, then the search's other choices behind that fit."""
    choices = {search.PREDICTORS_STAGE: scored.option} | scored.choices
    pin = {}
    for stage, option in choices.items():
        if stage in STAGE_PINS:
            # The Run file names a count of interactions as a number.
            pin[STAGE_PINS[stage]] = int(option) if str(option).isdigit() else option
    return json.dumps({model: pin})[1:-1]


def _smallest_lists_tables(found: _SearchRows, by_cycle: list[list[dict[str, object]]]
                           ) -> list[ArtifactData]:
    """Each searched model's row of SMALLEST_LISTS from the last cycle that searched it, as one
    table: `by_cycle` holds each cycle's rows (`_smallest_lists_of`), and `found` is what the
    last cycle read. None where no model had a score."""
    by_model = {}
    for smallest_lists in by_cycle:
        by_model |= {row["model"]: row for row in smallest_lists}
    if not by_model:
        return []
    caption = (
        f"The loss is the {loss_name_of(found.rows.target_type)}. Each row gives a searched "
        "model's best Predictor list, the one its fit with the smallest Validation loss reads, "
        "and its smallest list: the one with the fewest Predictors whose loss is within one "
        "standard error of the best list's. Each count is how many Predictors the fit reads, "
        "after the search's other choices. The loss minus the best list's is the smallest "
        "list's loss minus the best list's, above 0 where it is worse, with its "
        f"{intervals.level_text(found.rows.level)} interval, paired on the same "
        "resamples; all are 0 where the best list is the smallest too. The table also gives "
        "the best loss plus one standard error (cutoff_loss in the Data packet) and what to "
        "write in suite.pin to have the smallest list (pin there). The smallest list is shown "
        "beside the best and is never picked. Fits with interactions are not in this table, so "
        "a model's fit with them can score better than its best list here.")
    if len(found.training) > search.STAGE_TRAINING_ROWS:
        caption = (f"{caption} The search's fits on each list read a sample of "
                   f"{number_text(search.STAGE_TRAINING_ROWS)} Training rows and the plain "
                   "fits read them all, which can favour the full list.")
    return [ArtifactData(
        id=artifact_id_of(SMALLEST_LISTS, found.rows.target), kind="table",
        title=f"Each model's smallest list for {found.rows.target}", caption=caption,
        n=len(found.validation), data=pd.DataFrame(list(by_model.values())))]
