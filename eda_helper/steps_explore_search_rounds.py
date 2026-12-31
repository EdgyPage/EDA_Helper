"""The search's rounds: each cycle on its lists, the models judged against the baseline,
the Predictors no surviving model was shown to need, and the record of what was left out.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import asdict, dataclass, field, replace
from itertools import chain

import numpy as np
import pandas as pd

from . import intervals, screens, search, understanding
from .artifacts import artifact_id_of
from .clean_dataset import TRAINING, VALIDATION
from .moves import PREPARATION_STAGE
from .predictor_record import ListComparison, ModelReliance, PredictorRow, predictor_record_of
from .records import ArtifactData, SearchStageResult, StepInputs
from .run_plan import BASELINE_ROW
from .steps_explore import (
    NOT_COMPARED_ROWS, PREDICTOR_RECORD, RULED_OUT, SEED, _profile_of, _whose_of,
)
from .steps_explore_model_cards import _measure_importance
from .steps_explore_model_rows import (
    FitCheckpoints, _columns_read_by, _part_positions_of, _units_at, _weights_at,
)
from .steps_explore_model_sizes import _smallest_lists_of
from .steps_explore_search_candidates import (
    _record_best_of_each_model, _searched_fits_of, _searched_with_budget,
)
from .steps_explore_search_families import (
    _add_choice_reasons, _family_lists_of, _stages_with_choices,
)
from .steps_explore_search_fits import (
    _SearchRows, _loss_of, _loss_on_every_unit, _predictions_at, _ranking_keys_at,
    _seed_plain_losses, _with_duplicates_grouped,
)
from .steps_explore_search_lists import _shortened
from .steps_explore_search_moves import _screen_lists_of
from .suite_models import (
    CLASS_TYPES, NUMBER_TYPES, FittedModel, ModelFits, ModelRows, ModelScores, ScoreRefusal,
    predictions_of, row_losses_of,
)
from .text import number_text, signed_number_text
from .wording import level_words


# The share of the baseline's largest loss on a row within which a fit's loss is the same one.
_SAME_LOSS = 1e-9


@dataclass(frozen=True, kw_only=True)
class _JudgedModel:
    """One `model`'s best fit on Validation, `best`, and round 3's answer: the paired `gain` of
    the baseline's loss less its own, with its `interval` at the confidence `level`, all None
    where the two weren't or couldn't be compared, and the `reason` it was dropped, empty
    where it wasn't. For a Target of several classes, `not_shown` says why each other fit of a
    kept model has no rank, by the fit's name, where it wasn't shown to beat the baseline: each
    class's leaderboard ranks by AUC, so it could lead one."""

    model: str
    best: FittedModel
    gain: float | None = None
    interval: tuple[float, float] | None = None
    level: float | None = None
    reason: str = ""
    not_shown: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class _SearchCycle:
    """One time the search fitted its lists: what it `found`, its record among it, the `models`
    it searched, their `fits` with what is saved of them in `saved` (`setup["search"]`'s
    fields), each model's row of SMALLEST_LISTS in `smallest_lists`, each compared model
    `judged`, the `warnings` it gave, its past-budget warning or None, and the Predictors round
    4 `removed` after it. Once a later cycle runs, only the fits and judged models that cycle
    doesn't replace are left (`_without_replaced_fits`)."""

    found: _SearchRows
    models: dict[str, str]
    fits: list[FittedModel]
    saved: dict[str, object]
    smallest_lists: list[dict[str, object]]
    judged: list[_JudgedModel]
    warnings: list[str]
    past_budget: str | None
    removed: list[str] = field(default_factory=list)


@dataclass(frozen=True, kw_only=True)
class _Rounds:
    """What a Target's rounds found at the Run file's `level`: each model `compared` with the
    baseline (none at "gate"), `cycles`, the lists each cycle tried and the Predictors it
    `removed`, `ruled_out`, why each fit has no rank, by its name, and what the record of every
    Predictor reads: `best_fits`, each surviving model's best, with the `importances` measured
    so far by the fit's name, what the screens found (`screened`), the paired `comparisons` of
    lists, and the columns each interaction is made from (`interaction_sources`).
    `measured_then_dropped` names the fits whose importance an earlier cycle measured before
    the search dropped them."""

    level: str
    compared: list[_JudgedModel]
    cycles: list[dict[str, object]]
    ruled_out: dict[str, str]
    best_fits: list[FittedModel]
    importances: dict[str, understanding.Importances] = field(default_factory=dict)
    screened: dict[str, screens.Screen] = field(default_factory=dict)
    comparisons: list[ListComparison] = field(default_factory=list)
    interaction_sources: dict[str, list[str]] = field(default_factory=dict)
    measured_then_dropped: set[str] = field(default_factory=set)


def _search_cycles_of(inputs: StepInputs, found: _SearchRows, plain: list[FittedModel],
                      models: dict[str, str], saved: FitCheckpoints, *,
                      clusters: list[list[str]],
                      importances: dict[str, understanding.Importances],
                      most: int) -> list[_SearchCycle]:
    """The search of `models` on the lists `found` holds, repeated up to `most` times. After
    each cycle but the last, round 4 takes out of every list the Predictors no surviving model
    needs (`_unneeded_predictors_of`), and the surviving models are searched again on what is
    left, a pinned model's list shortened too. It stops where nothing is left out. The
    importance it reads is kept in `importances`."""
    cycles: list[_SearchCycle] = []
    lists: dict[str, list[str]] = {}
    removed: set[str] = set()
    while True:
        # No local name holds a cycle, so `_without_replaced_fits` lets its fits go.
        cycles.append(_search_cycle_of(inputs, found, plain, models, saved, lists, removed))
        if len(cycles) == most:
            return cycles
        models, unneeded = _survivors_of(cycles[-1], clusters, importances)
        if not unneeded:
            return cycles
        cycles[-1] = _without_replaced_fits(cycles[-1], models, unneeded)
        removed.update(unneeded)
        found = _shortened(found, removed)


def _search_cycle_of(inputs: StepInputs, found: _SearchRows, plain: list[FittedModel],
                     models: dict[str, str], saved: FitCheckpoints,
                     lists: dict[str, list[str]], removed: set[str]) -> _SearchCycle:
    """One search of `models` on `found`'s lists, with each compared model judged unless the
    rounds are off: a fit that reads a Predictor `removed` in an earlier cycle isn't. `lists`
    holds every cycle's searched lists by name, so no two cycles give one name to different
    lists."""
    _seed_plain_losses(found, plain)
    pinned = {model: found.pin[model] for model in models if model in found.pin}
    candidates, past_budget = _searched_with_budget(inputs, found, models, pinned, saved)
    found.lines.end_stage()
    stages = found.record.stages
    record = {"lists": lists, "candidates": [], "choices": {}, "taken": {},
              "family_lists": _family_lists_of(stages, found.lists)}
    _record_best_of_each_model(found, candidates)
    fits, fit_warnings = _searched_fits_of(found, plain, record)
    _add_choice_reasons(record, found, stages, pinned)
    smallest_lists = _smallest_lists_of(found, stages, models, fits, record)
    level = inputs.run_file["suite"]["rounds"]
    judged = []
    if level != "off":
        refused = {search.NEIGHBOUR_MODEL} if found.neighbour_refusals else set()
        eligible = [fit for fit in [*plain, *fits] if fit.row not in refused
                    and not removed & _columns_read_by(fit.predictors,
                                                       found.interaction_sources)]
        judged = _judged_models_of(found.rows, eligible, level)
    return _SearchCycle(found=found, models=models, fits=fits, saved=record,
                        smallest_lists=smallest_lists, judged=judged,
                        warnings=fit_warnings, past_budget=past_budget)


def _survivors_of(cycle: _SearchCycle, clusters: list[list[str]],
                  importances: dict[str, understanding.Importances]
                  ) -> tuple[dict[str, str], list[str]]:
    """The models `cycle` searched that weren't dropped, each with its family, and the
    Predictors none of the surviving models needs (`_unneeded_predictors_of`): none where no
    searched model is left. The importance it reads is kept in `importances`."""
    best = {judged.model: judged.best for judged in cycle.judged if not judged.reason}
    models = {model: family for model, family in cycle.models.items() if model in best}
    if not models:
        return models, []
    for fit in best.values():
        _measure_importance(fit, cycle.found.rows, clusters, importances)
    return models, _unneeded_predictors_of(cycle.found, list(best.values()), importances)


def _without_replaced_fits(cycle: _SearchCycle, models: dict[str, str], removed: list[str]
                           ) -> _SearchCycle:
    """`cycle` with the Predictors `removed` after it, and without the fits of the `models` the
    next cycle searches again, so the rounds hold one searched fit of each model however many
    cycles they run."""
    cycle.found.best_fits.clear()
    cycle.found.current.clear()
    kept = [(candidate, fit) for candidate, fit in zip(cycle.saved["candidates"], cycle.fits,
                                                       strict=True) if fit.row not in models]
    return replace(
        cycle, removed=removed, fits=[fit for _, fit in kept],
        saved=cycle.saved | {"candidates": [candidate for candidate, _ in kept]},
        judged=[judged for judged in cycle.judged if judged.reason])


def _keep_last_fits(saved: dict[str, object], cycles: list[_SearchCycle]
                    ) -> list[FittedModel]:
    """Each searched model's fit from the last of `cycles` that searched it, the only one
    `_without_replaced_fits` leaves, its records put in `saved` (`setup["search"]`)."""
    kept = []
    list_choices = {}
    family_lists = {}
    for number, cycle in enumerate(cycles, start=1):
        family_lists |= {family: found | {"cycle": number}
                         for family, found in cycle.saved["family_lists"].items()}
        for candidate, fit in zip(cycle.saved["candidates"], cycle.fits, strict=True):
            kept.append(fit)
            saved["candidates"].append(candidate)
            saved["choices"][fit.name] = cycle.saved["choices"][fit.name]
            saved["taken"][fit.name] = cycle.saved["taken"][fit.name]
            saved["lists"][candidate["set"]] = cycle.saved["lists"][candidate["set"]]
            if fit.name in cycle.saved.get("list_choices", {}):
                list_choices[fit.name] = cycle.saved["list_choices"][fit.name]
    if list_choices:
        saved["list_choices"] = list_choices
    if family_lists:
        saved["family_lists"] = family_lists
    return kept


def _judged_models_of(rows: ModelRows, fits: list[FittedModel], level: str
                      ) -> list[_JudgedModel]:
    """Each compared model's best of `fits` on Validation, by the search's ranking measure. At
    a `level` past "gate" this is round 3 too: a model is dropped unless the interval of its
    best fit's gain over the baseline (`_gain_over_baseline`), paired on the same rows, lies
    wholly above 0. For a yes/no Target those intervals allow for every fit compared. For a
    Target of several classes each other fit of a kept model is judged too. A fit with no
    usable chances isn't compared."""
    positions = _part_positions_of(rows, VALIDATION)
    losses = _losses_by_model(rows, positions, fits)
    best = {model: min(scored, key=lambda one: one[0])[1] for model, scored in losses.items()}
    if level == "gate":
        return [_JudgedModel(model=model, best=fit) for model, fit in best.items()]
    if rows.target_type == "boolean":
        # A noise fit's AUC falls either side of 0.5, so it passes by luck far more often than
        # a noise fit's average miss or log loss does, and each fit compared is one more
        # chance. The intervals share the run's 1 minus level among them (Bonferroni's
        # correction).
        compared = sum(len(scored) for scored in losses.values())
        rows = replace(rows, level=1 - (1 - rows.level) / max(compared, 1))
    baseline = next(fit for fit in fits if fit.row == BASELINE_ROW)
    judged = []
    for model, fit in best.items():
        measured = _gain_over_baseline(rows, positions, baseline, fit)
        gain, interval = (None, None) if measured is None else measured
        reason = _why_not_shown(rows, measured, opening=(
            f"This run dropped {model}: its best fit, {fit.name},"))
        not_shown = {}
        if not reason and rows.target_type in CLASS_TYPES:
            for _, other in losses[model]:
                if other is not fit:
                    not_shown[other.name] = _why_not_shown(
                        rows, _gain_over_baseline(rows, positions, baseline, other),
                        opening=f"This run left {other.name} without a rank: it")
        judged.append(_JudgedModel(
            model=model, best=fit, gain=gain, interval=interval,
            level=None if measured is None else rows.level, reason=reason,
            not_shown={name: why for name, why in not_shown.items() if why}))
    return judged


def _losses_by_model(rows: ModelRows, positions: np.ndarray, fits: list[FittedModel]
                     ) -> dict[str, list[tuple[float, FittedModel]]]:
    """Each compared model's `fits` with usable chances, by its name, each beside its loss by
    the search's ranking measure on the rows at `positions`."""
    losses = {}
    for fit in fits:
        if fit.row in (BASELINE_ROW, *NOT_COMPARED_ROWS):
            continue
        predicted = _predictions_at(rows, positions, [fit])
        if isinstance(predicted, ScoreRefusal):
            continue
        keys = _ranking_keys_at(rows, positions, predicted)
        # A score that isn't finite is the worst, and round 3 can't compare it.
        loss = float(np.nan_to_num(_loss_on_every_unit(rows, positions, keys), nan=np.inf))
        losses.setdefault(fit.row, []).append((loss, fit))
    return losses


def _why_not_shown(rows: ModelRows, measured: tuple[float, tuple[float, float]] | None, *,
                   opening: str) -> str:
    """Why a fit wasn't shown to beat the baseline, as a sentence with this `opening`, from its
    `measured` gain (`_gain_over_baseline`); empty where its whole interval is above 0."""
    if measured is None:
        return f"{opening} couldn't be compared with the baseline on Validation."
    gain, (low, high) = measured
    if gain == low == high == 0:
        return (f"{opening} predicts the same as the baseline on Validation, so its gain is 0. "
                "The baseline reads no Predictor.")
    if low > 0:
        return ""
    also_called = " (the mean absolute error)" if rows.target_type in NUMBER_TYPES else ""
    return (f"{opening} wasn't shown to beat the baseline, which reads no Predictor. Its gain "
            f"in {_judged_by(rows.target_type)}{also_called} on Validation was "
            f"{signed_number_text(gain)} ({level_words(rows.level, 'interval')} "
            f"{signed_number_text(low)} to {signed_number_text(high)}), and a model stays only "
            "where the whole interval is above 0.")


def _judged_by(target_type: str) -> str:
    """The measure round 3 judges a fit of a Target of `target_type` by, in words."""
    if target_type == "boolean":
        return "AUC"
    return "mean absolute miss" if target_type in NUMBER_TYPES else "log loss"


def _gain_over_baseline(rows: ModelRows, positions: np.ndarray, baseline: FittedModel,
                        fit: FittedModel) -> tuple[float, tuple[float, float]] | None:
    """How much better `fit` predicts the rows at `positions` than the `baseline`, by the
    measure of the Target's type (`_judged_by`), with its paired interval resampling whole
    Units at the level of `rows`; None where either isn't finite. A fit that gives the
    baseline's own answer gains 0, since rounding alone could put its interval above 0."""
    actual = rows.values[positions]
    baseline_losses, fit_losses = (
        row_losses_of(actual, predictions_of(each, rows, positions), rows.target_type)
        for each in (baseline, fit))
    gained = baseline_losses - fit_losses
    # The second term is what rounding alone moves a prediction by, for a Target far from 0.
    same = (_SAME_LOSS * np.max(baseline_losses)
            + 64 * np.finfo(np.float64).eps * np.max(np.abs(actual)))
    if (np.abs(gained) <= same).all():
        return 0.0, (0.0, 0.0)
    if rows.target_type == "boolean":
        measured = _loss_of(rows, positions, [baseline, fit])
        return measured if isinstance(measured, tuple) else None
    if not np.isfinite(gained).all():
        return None
    weights = _weights_at(rows, positions)
    weights = np.ones(len(gained)) if weights is None else weights
    units = _units_at(rows, positions)
    codes = intervals.unit_codes_of(units)
    unit_gains = np.bincount(codes, weights=weights * gained)
    unit_weights = np.bincount(codes, weights=weights)

    def mean_gain(counts: np.ndarray) -> dict[str, np.ndarray]:
        return {"gain": (counts @ unit_gains) / (counts @ unit_weights)}

    gain, low, high = intervals.estimates_with_unit_intervals_of(
        mean_gain, units, SEED, rows.level)["gain"]
    return (gain, (low, high)) if np.isfinite([gain, low, high]).all() else None


def _unneeded_predictors_of(found: _SearchRows, fits: list[FittedModel],
                            importances: dict[str, understanding.Importances]) -> list[str]:
    """Round 4: the Predictors of the full list that no screen kept and none of `fits`, each
    surviving model's best, needs. A fit needs a Predictor, or one its interaction is made
    from, unless the interval of its importance reaches 0 or below. A Predictor and its missing
    indicator are one. None where that would leave no Predictor."""
    column_of = {fill.indicator: fill.column for fill in found.rows.fills}
    needed = set(chain.from_iterable(screen.kept for screen in found.screened.values()))
    for fit in fits:
        table = importances[fit.name].table
        for names, low in zip(table["predictors"], table["interval_low"], strict=True):
            # An interval that couldn't be measured doesn't show a Predictor isn't needed.
            if len(names) == 1 and not low <= 0:
                needed.update(names, found.interaction_sources.get(names[0], ()))
    needed = {column_of.get(name, name) for name in needed}
    offered = found.lists[search.EVERY_PREDICTOR]
    unneeded = [name for name in offered if column_of.get(name, name) not in needed]
    return [] if len(unneeded) == len(offered) else unneeded


def _rounds_of(level: str, fits: list[FittedModel], cycles: list[_SearchCycle],
               importances: dict[str, understanding.Importances]) -> _Rounds:
    """What the rounds found of `fits`, every fit the search didn't refuse, from the models
    judged in each of the `cycles`. A dropped model's every fit is ruled out, as is each fit of
    a kept model that wasn't shown to beat the baseline (`_JudgedModel.not_shown`) and each that
    reads a Predictor round 4 removed: the shorter lists replaced it."""
    last = cycles[-1].judged
    dropped = {}
    for cycle in cycles:
        dropped |= {judged.model: judged for judged in cycle.judged if judged.reason}
    judged_by_model = {judged.model: judged for judged in last} | dropped
    not_beating = {fit.name: dropped[fit.row].reason for fit in fits if fit.row in dropped}
    for judged in last:
        not_beating |= judged.not_shown
    sources = cycles[0].found.interaction_sources
    removed = set(chain.from_iterable(cycle.removed for cycle in cycles))
    ruled_out = {}
    for fit in fits:
        if fit.row in (BASELINE_ROW, *NOT_COMPARED_ROWS):
            continue
        if fit.name in not_beating:
            ruled_out[fit.name] = _why_no_rank(not_beating[fit.name],
                                               was_measured=fit.name in importances)
        elif removed & _columns_read_by(fit.predictors, sources):
            ruled_out[fit.name] = (
                "This fit reads Predictors the search removed from every list, so "
                "fits on the shorter lists are ranked in its place.")
    return _Rounds(
        level=level, compared=[] if level == "gate" else list(judged_by_model.values()),
        cycles=[{"lists": _different_lists_of(cycle.found), "removed": cycle.removed}
                for cycle in cycles],
        ruled_out=ruled_out, best_fits=[judged.best for judged in last if not judged.reason],
        importances={fit.name: importances[fit.name] for fit in fits
                     if fit.name in importances and fit.name not in not_beating},
        screened=cycles[0].found.screened,
        comparisons=list(chain.from_iterable(
            _list_comparisons_of(cycle.found, cycle.found.record.stages, number)
            for number, cycle in enumerate(cycles, start=1))),
        interaction_sources=sources,
        measured_then_dropped={fit.name for fit in fits
                               if fit.name in importances and fit.name in not_beating})


def _why_no_rank(reason: str, *, was_measured: bool) -> str:
    """The `reason` a fit wasn't shown to beat the baseline, with what it goes without. At
    "shrink" an earlier cycle can have measured its importance (`was_measured`)."""
    why = f"{reason} It has no importance intervals and no Segment tables."
    if was_measured:
        why = (f"{why} An earlier cycle measured its importance to decide which Predictors to "
               "remove (a cycle is one pass of the search). The search dropped it after that, "
               "so this card shows no importance table.")
    return why


def _different_lists_of(found: _SearchRows) -> dict[str, list[str]]:
    """Each different Predictor list a stage can try, by its first name."""
    tried = {name: listed for name, listed in found.lists.items()
             if name != search.PINNED_LIST}
    return {name: tried[name] for name in _with_duplicates_grouped(tried)}


def _list_comparisons_of(found: _SearchRows, stages: list[SearchStageResult], cycle: int
                         ) -> Iterator[ListComparison]:
    """Each paired comparison of two Predictor lists in the `stages` of one `cycle`, with the
    Predictors the model read from each. A Family's isn't one: two models can have made its
    fits. Nor is a preparation's, whose two fits read one list."""
    for stage, choices_so_far in _stages_with_choices(found, stages):
        if stage.stage in (search.FAMILY_STAGE, PREPARATION_STAGE):
            continue
        for made in stage.comparisons:
            if made.gain is None or made.interval is None:
                continue
            choices = choices_so_far.get(made.stand_in, {})
            before, after = (tuple(found.listed(choices | {search.PREDICTORS_STAGE: option}))
                             for option in (made.current, made.alternative))
            yield ListComparison(model=made.stand_in, before=before, after=after,
                                 gain=made.gain, interval=made.interval,
                                 names=(made.current, made.alternative), cycle=cycle,
                                 rote_features_left_out=found.leaves_out_rote(choices))


def _ruled_out_artifacts(inputs: StepInputs, rows: ModelRows, rounds: _Rounds,
                         fits: ModelFits, scores: ModelScores, clusters: list[list[str]],
                         *, pick: str) -> list[ArtifactData]:
    """What the Target's `rounds` ruled out (RULED_OUT), and the record of every Predictor
    beside the list the chosen model `pick` reads, one of `fits` (PREDICTOR_RECORD). `pick` is
    chosen for the Target, or for the first of the several classes its `scores` name. Each
    surviving model's importance not measured yet is put in `rounds.importances`."""
    target = rows.target
    classes = [label for label in scores.table["class"].fillna("").astype(str) if label]
    whose = _whose_of(target, classes[0] if classes else "")
    for fit in rounds.best_fits:
        _measure_importance(fit, rows, clusters, rounds.importances)
    models = [_compared_record_of(judged) for judged in rounds.compared]
    chosen = next(fit for fit in fits.fits if fit.name == pick)
    grid, mutual_information = _association_screens_of(inputs, rows, rounds.screened)
    record = predictor_record_of(
        rows, offered=rows.predictor_sets["full"],
        pick=sorted({*chosen.predictors,
                     *_columns_read_by(chosen.predictors, rounds.interaction_sources)}),
        grid=grid, mutual_information=mutual_information,
        made_after_grid=(set(rows.predictor_sets["full"])
                         - set(_profile_of(inputs.earlier, target)["predictors"])),
        comparisons=rounds.comparisons,
        reliance=[ModelReliance(model=fit.name, predictors=tuple(fit.predictors),
                                importances=rounds.importances[fit.name].table)
                  for fit in rounds.best_fits])
    table = pd.DataFrame([asdict(row) for row in record.rows])
    table["reliance"] = [_reliance_text(row) for row in record.rows]
    caption = (f"Every Predictor offered for {target}, whether {pick}, the chosen model for "
               f"{whose}, reads it (in_pick in the Data packet), and for each it leaves out "
               "one class (kind in the Data packet) with its evidence.")
    if whose != target:
        caption = (f"{caption} Another class can have another chosen model. Association, "
                   f"contribution and reliance are measured on the whole of {target}, its "
                   "classes together.")
    if record.copies:
        caption = (f"{caption} {record.shuffle} The largest interaction information possible "
                   f"for the Target {target} is {number_text(record.most_information)}.")
    return [
        ArtifactData(
            id=artifact_id_of(RULED_OUT, target), kind="test result",
            title=f"What the search's rounds left out for {target}",
            caption=("Each model compared with the baseline on Validation, its best fit's gain "
                     "with its interval and that interval's level, and whether the search "
                     "dropped it; then the lists of each cycle, one pass of the search over "
                     "its lists, and the Predictors it removed after that cycle."),
            n=len(_part_positions_of(rows, VALIDATION)),
            data={"rounds": rounds.level, "measure": _judged_by(rows.target_type),
                  "models": models, "cycles": rounds.cycles,
                  "list_comparisons": _saved_comparisons_of(rounds.comparisons)}),
        ArtifactData(
            id=artifact_id_of(PREDICTOR_RECORD, target), kind="table",
            title=f"The record of every Predictor of {target}", caption=caption,
            n=len(_part_positions_of(rows, TRAINING)), data=table)]


def _compared_record_of(judged: _JudgedModel) -> dict[str, object]:
    """One model compared with the baseline, as the Data packet holds it."""
    low, high = (None, None) if judged.interval is None else judged.interval
    return {"model": judged.model, "fit": judged.best.name, "gain": judged.gain,
            "gain_low": low, "gain_high": high, "gain_level": judged.level,
            "dropped": bool(judged.reason)}


def _saved_comparisons_of(comparisons: list[ListComparison]) -> list[dict[str, object]]:
    """Each comparison of two Predictor lists as the Data packet holds it: its cycle and model,
    the current list and the alternative set against it, whether both leave the rote features
    out, the alternative's gain with its interval, and how many Predictors are in one list and
    not the other."""
    return [{"cycle": made.cycle, "model": made.model, "current_list": made.names[0],
             "alternative_list": made.names[1],
             "rote_features_left_out": made.rote_features_left_out, "gain": made.gain,
             "gain_low": made.interval[0], "gain_high": made.interval[1],
             "differing_predictor_count": len(set(made.before) ^ set(made.after))}
            for made in comparisons]


def _reliance_text(row: PredictorRow) -> str:
    """The sentences of a Predictor's record on whether each model relied on it."""
    return " ".join(reading.sentence for reading in row.reliance)


def _association_screens_of(inputs: StepInputs, rows: ModelRows,
                            screened: dict[str, screens.Screen]
                            ) -> tuple[screens.Screen | None, screens.Screen | None]:
    """What the test grid and mutual information found of each Predictor on its own: from
    `screened`, or run here where the search didn't run them. The grid's is None where the
    run holds no test of the Target."""
    missing = {"grid", "mutual_information"} - screened.keys()
    if missing:
        screened = screened | _screen_lists_of(inputs, rows, missing)[0]
    return screened.get("grid"), screened.get("mutual_information")
