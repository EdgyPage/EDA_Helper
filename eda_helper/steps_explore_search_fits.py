"""The fits a Target's search makes and their Validation losses: what they read
(`_SearchRows`), each measured once and kept by what it was fitted on, and the fits its
stages compare.
"""

from __future__ import annotations

import datetime
import json
import time
from collections import Counter
from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass, field, replace
from functools import partial

import numpy as np

from . import fit_numbers, intervals, moves, search
from .augmentation import balanced_row_count_of
from .cache import stated_sample
from .checkpoints import inner_part, rows_fingerprint, write_inner_line
from .clean_dataset import TRAINING, VALIDATION
from .fit_numbers import DesignFingerprints
from .model_cards import fitted_on_list
from .run_file import SETTINGS
from .steps_explore import SEED
from .steps_explore_model_rows import _part_positions_of, _units_at, _weights_at
from .steps_explore_model_statistics import fit_statistics_of
from .suite_models import (
    BAYESIAN_NETWORK_ROW, CHANCE_TYPES, KERNEL_SVM, FittedModel, ModelRows, ModelScores,
    ScoreRefusal, chance_refusal_of, effective_settings_of, kernel_column_cap,
    prediction_ranking_of, predictions_of, ranking_keys_of, settings_of,
)


@dataclass(frozen=True, kw_only=True)
class _UnheldFit:
    """A fit a stopped search held, known now by its model's `row` and its `number` alone. It is
    held where the fit would be, so what a search that goes on makes again is only what one
    never stopped would have (`_refitted_if_unheld`)."""

    row: str
    number: int | None
    neighbour_space: None = None


class _SearchLines:
    """The search's lines inside the models step for `target` (D03): one for each stage the
    search fitted, written as the next stage or the halving begins or the search ends, then
    one for the halving; `parts`, the stages it may run, in order, then the halving, which
    the lines count. A stage the search read back from its Checkpoints fits nothing and has
    no line. `open_stage` is the stage being fitted and its start, None between stages, its
    fits taking `seconds` so far."""

    def __init__(self, *, target: str, parts: list[str]) -> None:
        self.target, self.parts = target, parts
        self.open_stage: tuple[str, datetime.datetime] | None = None
        self.seconds = 0.0

    def add_stage(self, stage: str) -> None:
        """Count `stage` too, the last before the halving."""
        self.parts.insert(self.parts.index(moves.HALVING_STEP), stage)

    def fitted(self, stage: str, fit: Callable[[], object]) -> object:
        """`fit`'s result, one fit of `stage`, its seconds counted to the stage's line."""
        if self.open_stage is None or self.open_stage[0] != stage:
            self.end_stage()
            self.open_stage = stage, datetime.datetime.now(datetime.UTC)
        started = time.perf_counter()
        try:
            return fit()
        finally:
            self.seconds += time.perf_counter() - started

    def end_stage(self) -> None:
        """Write the line of the stage being fitted, if any."""
        if self.open_stage is not None:
            stage, start = self.open_stage
            write_inner_line(self.target, f"search {stage}", self.parts.index(stage) + 1,
                             len(self.parts), start=start, seconds=self.seconds)
        self.open_stage, self.seconds = None, 0.0

    def halving(self) -> AbstractContextManager[None]:
        """The halving's part, its line written as it ends, the last stage's first."""
        self.end_stage()
        return inner_part(self.target, f"search {moves.HALVING_STEP}", len(self.parts),
                          len(self.parts))


@dataclass(frozen=True, kw_only=True)
class _SearchRows(moves.Start):
    """What one Target's search reads: all its moves made from their start (`moves.Start`),
    `rows` holding every column an option reads; the `tried_moves` themselves, and the `offers`
    they made, by name; `plain`, the plain fit's choice at each stage; `options`, each stage's
    options the stand-ins try (two or more); `pin`, each pinned model's choices by stage;
    `training` and
    `validation`, their rows' positions; and `losses`, each Validation loss measured, by
    what it was fitted on (`_score_on_validation`), so a fit the search asks for again, as
    halving's rounds do when every Training row fits under their row limits, is fitted once;
    `neighbour_refusals`, why the search refused kNN (`_neighbour_check_of`), or none;
    `current`, the one candidate whose runner-up choices are being
    checked, fitted once for all its checks; and `best_fits`, each model's best fit on every
    Training row so far, with what tells it apart and its loss, so the search's winner of each
    model isn't fitted again: one fit for each model, however many candidates the budget buys;
    `record`, what this cycle of the search offered, fitted and chose, in order, and `entered`,
    how many candidates tried each round of the halving by model;
    `skipped`, the fits without scores and why; `lines`, the search's lines inside the models
    step; `balanced`, each sample's row count after class balance; `memory_notes`, the sentence
    on the settings the memory limit left out of the kernel SVM's draw, or none; `plain_fits`,
    the plain fits the search can read, by what they were fitted on; `fits_to_compare`, at
    most two of each stand-in's stage fits with their losses, those its comparison of Predictor
    lists may read (`_keep_to_compare`), until the halving begins; and `component_counts`, how
    many principal components each of kNN's stage fits read, None for one on its columns;
    `loss_draws`, each stage fit's Validation loss on every Unit resample, by what it was
    fitted on, for the paired interval of its model's smallest list (`_loss_draws_of`): a few
    thousand numbers a fit, however many rows, None where a stopped search held them; and
    `numbers`, each fit's number in the run, by
    what it was fitted on, None where none began."""

    tried_moves: tuple[moves.Move, ...]
    offers: dict[str, moves.Offer]
    plain: dict[str, str]
    options: dict[str, list[str]]
    pin: dict[str, dict[str, str]]
    training: np.ndarray
    validation: np.ndarray
    lines: _SearchLines
    losses: dict[tuple[object, ...],
                 tuple[float, tuple[float, float]] | ScoreRefusal | None] = field(
        default_factory=dict)
    neighbour_refusals: list[str] = field(default_factory=list)
    current: dict[tuple[object, ...], FittedModel | _UnheldFit | None] = field(
        default_factory=dict)
    best_fits: dict[str, tuple[tuple[object, ...], float, FittedModel | _UnheldFit]] = field(
        default_factory=dict)
    record: moves.Record = field(default_factory=moves.Record)
    entered: dict[str, Counter[int]] = field(default_factory=dict)
    skipped: list[str] = field(default_factory=list)
    balanced: dict[tuple[int, str], int] = field(default_factory=dict)
    memory_notes: list[str] = field(default_factory=list)
    plain_fits: dict[tuple[object, ...], FittedModel] = field(default_factory=dict)
    fits_to_compare: dict[str, dict[tuple[object, ...],
                                    tuple[float, FittedModel | _UnheldFit]]] = field(
        default_factory=dict)
    component_counts: dict[tuple[object, ...], int | None] = field(default_factory=dict)
    loss_draws: dict[tuple[object, ...], np.ndarray | None] = field(default_factory=dict)
    numbers: dict[tuple[object, ...], int | None] = field(default_factory=dict)

    def balanced_rows(self, training: np.ndarray, balance: str) -> int:
        """A fit's Training rows, including any added by class balance. Halving samples
        are nested, so equal counts mean identical rows. Count each sample once."""
        key = len(training), balance
        if key not in self.balanced:
            self.balanced[key] = balanced_row_count_of(self.rows.values[training], balance)
        return self.balanced[key]

    def design(self) -> str:
        """The fingerprint of what the search's fits read (`DesignFingerprints.of`): every
        Predictor `rows` holds, its lists, the models' settings, and the stages' `plain`
        choices, `options`, `features`, `interactions`, `lists`, `powers` and `pin`, the fields
        above that the search reads (`training` and `validation` are `rows`' parts; the rest
        are what it has fitted). Its budget is not one: a changed budget reads back every
        stage fit."""
        return DesignFingerprints().of(self.rows, sorted(self.rows.predictors), {
            "predictor_sets": self.rows.predictor_sets, "settings": self.rows.settings,
            "plain": self._plain_in_design(), "options": self.options,
            "features": sorted(self.features),
            "interactions": self.interactions, "lists": self.lists,
            "powers": self.powers, "pin": self.pin})

    def _plain_in_design(self) -> dict[str, str]:
        """The `plain` choices, less that of a move with nothing to offer that is silent then
        (`moves.Move.is_silent_when_idle`)."""
        silent = {move.name for move in self.tried_moves
                  if move.is_silent_when_idle and move.name not in self.offers}
        return {name: option for name, option in self.plain.items() if name not in silent}

    def model_inputs(self, model: str, choices: dict[str, str]
                     ) -> dict[str, int | float | str] | None:
        """A class kernel pin's settings if they differ from its old defaults, or the
        column limit for a narrowed search. The runner-up check keeps the same balance."""
        if model != KERNEL_SVM or self.rows.target_type not in CHANCE_TYPES:
            return None
        balance = choices.get(moves.CLASS_BALANCE_STAGE, "none")
        count = self.balanced_rows(self.training, balance)
        if model not in self.pin:
            cap = kernel_column_cap(count)
            if cap < SETTINGS[KERNEL_SVM]["components"].high:
                return {"components": cap}
            return None
        requested = settings_of(self.rows, model)
        effective = effective_settings_of(self.rows, model, count)
        if (requested != settings_of(self.rows, model, requested={})
                or effective["components"] != requested["components"]):
            return effective
        return None

    def reads_of(self, choices: dict[str, str]) -> moves.Reads:
        """What a candidate with stage `choices` reads: each move's option left in turn, the
        plain fit's at any stage the choices leave out."""
        choices = self.plain | choices
        reads = moves.Reads(predictors=self.lists[search.EVERY_PREDICTOR], start=self)
        for move in sorted(self.tried_moves, key=lambda move: not move.replaces_list):
            reads = move.leave(reads, choices.get(move.name, move.plain))
        return reads

    def listed(self, choices: dict[str, str]) -> list[str]:
        """The Predictors a candidate with stage `choices` reads (`reads_of`)."""
        return list(self.reads_of(choices).predictors)

    def straightening_powers(self, choices: dict[str, str]) -> dict[str, dict[str, object]]:
        """The power of each column a candidate with stage `choices` straightens first."""
        return self.reads_of(choices).straightened

    def leaves_out_rote(self, choices: dict[str, str]) -> bool:
        """Whether stage `choices` turn off rote features this search has."""
        return bool(self.features) and choices.get("rote_features") == "off"

    def distinct_options(self, move: moves.Move, choices: dict[str, str]) -> list[str]:
        """The options of `move` a stand-in with stage `choices` tries, no two of which leave
        it the same Predictors."""
        return list(_with_duplicates_grouped({
            option: self.listed(choices | {move.name: option})
            for option in self.options.get(move.name, [])}))

    def emptied_lists(self, choices: dict[str, str]) -> list[str]:
        """The lists that stage `choices` leave with nothing: they hold only rote features,
        which the choices turn off."""
        if choices.get("rote_features") != "off":
            return []
        return [name for name, listed in self.lists.items() if self.features.issuperset(listed)]

    def names_by_list(self, choices: dict[str, str]) -> dict[str, list[str]]:
        """The different Predictor lists a model with stage `choices` can read, each by its
        first name, with its other names: two lists are one where those choices make them the
        same Predictors. The list only a pin names isn't among them."""
        return _with_duplicates_grouped({
            name: self.listed(choices | {search.PREDICTORS_STAGE: name})
            for name in self.lists if name != search.PINNED_LIST})


@dataclass(frozen=True, kw_only=True)
class _NotFitted(ScoreRefusal):
    """Why an option was refused before its fit began, so it has no number."""


def _with_duplicates_grouped(lists: dict[str, list[str]]) -> dict[str, list[str]]:
    """Each different list of Predictors in `lists` by its first name, with its others."""
    names_of_list = {}
    for name, listed in lists.items():
        names_of_list.setdefault(frozenset(listed), []).append(name)
    return {first: others for first, *others in names_of_list.values()}


def _fitted_choice(found: _SearchRows, model: str, set_name: str, choices: dict[str, str],
                   settings: dict[str, object], training: np.ndarray
                   ) -> tuple[FittedModel | None, list[str]]:
    """`model` fitted with stage `choices` and its `settings` on the Training rows at
    `training`, its list named `set_name`; None, with the reason, where it can't be."""
    reads = found.reads_of(choices)
    rows = replace(found.rows, reduce_neighbours=reads.reduced)
    return fitted_on_list(rows, model, set_name, list(reads.predictors), reads.balance,
                          settings, training, straightened=reads.straightened,
                          purpose=fit_numbers.SEARCH)


def _choice_key(found: _SearchRows, model: str, choices: dict[str, str],
                settings: dict[str, int | float | str], training: np.ndarray | None = None
                ) -> tuple[object, ...]:
    """What tells two of the search's fits apart: the model, its Predictors, its class
    balance, its settings, whether kNN reads its reduced list, and the columns straightened
    first."""
    reads = found.reads_of(choices)
    read = _search_settings(found, model, settings, reads.balance, training)
    return (model, tuple(reads.predictors), reads.balance,
            tuple(sorted((name, str(value)) for name, value in read.items())), reads.reduced,
            tuple(reads.straightened))


def _search_settings(found: _SearchRows, model: str, settings: dict[str, int | float | str],
                     balance: str = "none", training: np.ndarray | None = None
                     ) -> dict[str, int | float | str]:
    """Settings used on the Training rows, so a capped default reuses the plain fit."""
    if training is None:
        training = found.training
    return effective_settings_of(found.rows, model, found.balanced_rows(training, balance),
                                 requested=settings)


def _fit_key(found: _SearchRows, model: str, choices: dict[str, str],
             settings: dict[str, int | float | str], training: np.ndarray,
             validation: np.ndarray) -> tuple[object, ...]:
    """What tells a fit and its loss apart in `found.losses`: its `_choice_key` and the
    Training and Validation rows."""
    return (*_choice_key(found, model, choices, settings, training),
            rows_fingerprint(training), rows_fingerprint(validation))


def _score_on_validation(found: _SearchRows, model: str, choices: dict[str, str],
                        settings: dict[str, int | float | str], training: np.ndarray,
                        validation: np.ndarray, *,
                        keep: Callable[[tuple[object, ...], FittedModel | _UnheldFit], None]
                        | None = None,
                        known: tuple[tuple[float, tuple[float, float]] | ScoreRefusal | None,
                                     int | None] | None = None
                        ) -> tuple[float, tuple[float, float]] | ScoreRefusal | None:
    """`model`'s loss on the Validation rows at `validation` (`_loss_of`), fitted at
    `settings` with stage `choices` on the Training rows at `training`: measured once for
    each list of Predictors, class balance, settings and rows, and read from `found.losses`
    after. `keep` is given what tells the fit apart and the fit, one just made or a plain
    fit; with `keep` given, a fit whose loss is measured here has its loss on each resample held
    in `found.loss_draws` too, and a plain fit, whose loss was measured before, has not. `known`
    is the loss and the number of a fit an earlier sitting made: nothing is fitted, and the rest
    is as if it had been."""
    key = _fit_key(found, model, choices, settings, training, validation)
    fit = found.plain_fits.get(key)
    if key not in found.losses and known is not None:
        score, number = known
        if number is None and isinstance(score, ScoreRefusal):
            score = _NotFitted(reason=score.reason)
        found.losses[key], found.numbers[key] = score, number
        if isinstance(score, tuple):
            fit = _UnheldFit(row=model, number=number)
            _keep_if_best(found, key, fit)
            if keep is not None:
                found.loss_draws[key] = None
    elif key not in found.losses:
        with fit_numbers.fits_asked_for() as asked:
            fit, messages = _fitted_choice(found, model, "search", choices, settings, training)
        found.numbers[key] = asked.last
        draws = []
        if fit is not None:
            found.losses[key] = _loss_of(found.rows, validation, [fit], draws=draws,
                                         training=training)
            _keep_if_best(found, key, fit)
        elif asked.last is None:
            found.losses[key] = _NotFitted(reason=" ".join(messages))
        else:
            found.losses[key] = None
        if keep is not None and draws:
            found.loss_draws[key] = np.concatenate(draws)
    else:
        fit_numbers.ask_again(found.numbers.get(key))
    if keep is not None and fit is not None:
        keep(key, fit)
    return found.losses[key]


def _refitted_if_unheld(found: _SearchRows, fit: FittedModel | _UnheldFit, set_name: str,
                        choices: dict[str, str], settings: dict[str, object],
                        training: np.ndarray) -> FittedModel | None:
    """The `fit` held, made again under its number, its list named `set_name`, where the search
    was stopped since; None where it can't be."""
    if not isinstance(fit, _UnheldFit):
        return fit
    with fit_numbers.reuse_number(fit.number):
        return _fitted_choice(found, fit.row, set_name, choices, settings, training)[0]


def _keep_if_best(found: _SearchRows, key: tuple[object, ...], fit: FittedModel | _UnheldFit
                  ) -> None:
    """Keep `fit` as its model's best in `found.best_fits` where it read every Training row
    and was scored on every Validation row with a smaller loss than the best kept."""
    loss = found.losses.get(key)
    training, validation = key[-2:]
    if (not isinstance(loss, tuple) or training != rows_fingerprint(found.training)
            or validation != rows_fingerprint(found.validation)):
        return
    kept = found.best_fits.get(fit.row)
    if kept is None or loss[0] < kept[1]:
        found.best_fits[fit.row] = (key[:-2], loss[0], fit)


def _seed_plain_losses(found: _SearchRows, plain: list[FittedModel]) -> None:
    """Score each plain fit of a model on every Predictor offered or the pruned list as the
    search's candidate at the plain fit's choices, with the Run file's settings, so the
    search reads its loss rather than fitting it again. Each goes in the search's record."""
    for fit in plain:
        if fit.predictor_set not in ("full", "pruned"):
            continue
        settings = found.rows.settings.get(fit.row, {})
        choices = {"predictors": fit.predictor_set}
        key = _fit_key(found, fit.row, choices, settings, found.training, found.validation)
        if key[1] != tuple(fit.predictors):
            continue
        found.losses[key] = _loss_of(found.rows, found.validation, [fit])
        found.plain_fits[key] = fit
        found.numbers[key] = fit.number
        score, interval = None, None
        if isinstance(found.losses[key], tuple):
            score, interval = found.losses[key]
        found.record.add(moves.FIT, moves.PLAIN_STEP, fit.row, fit.predictor_set, score=score,
                         interval=interval, number=fit.number)
        _keep_if_best(found, key, fit)


def _loss_of(rows: ModelRows, positions: np.ndarray, fits: list[FittedModel], *,
             draws: list[np.ndarray] | None = None, training: np.ndarray | None = None
             ) -> tuple[float, tuple[float, float]] | ScoreRefusal | None:
    """The leading ranking key of `fits[0]` on the rows at `positions`, or, given two fits,
    the first's less the second's (above 0 where the second is better), each with its
    interval resampling whole Units. Missing chances give a ScoreRefusal, a nonfinite
    score or interval gives None. `draws`, where given, gains the loss on each batch of
    resamples, the same resamples for every fit scored on the same rows. One fit's loss is kept
    by its number, with the raw statistics behind it, and the same on the rows it was fitted on,
    those at `training`, or else every Training row (`_training_loss_of`)."""
    predicted = _predictions_at(rows, positions, fits)
    if isinstance(predicted, ScoreRefusal):
        return predicted
    keys = _ranking_keys_at(rows, positions, predicted)

    def loss(counts: np.ndarray) -> dict[str, np.ndarray]:
        measured = keys(counts)
        if len(fits) == 1:
            return {"loss": measured["0"]}
        return {"loss": measured["0"] - measured["1"]}

    def keep_draws(measured: dict[str, np.ndarray]) -> None:
        draws.append(measured["loss"])

    units = _units_at(rows, positions)
    point = _loss_on_every_unit(rows, positions, loss, "loss")
    observe = None if draws is None else keep_draws
    low, high = intervals.unit_resampled_intervals_of(loss, units, SEED, rows.level,
                                                      observe=observe)["loss"]
    if not all(np.isfinite([point, low, high])):
        return None
    if len(fits) == 1:
        fit_numbers.record_loss(
            fits[0].number, point, (low, high),
            partial(fit_statistics_of, rows, VALIDATION, positions, predicted[0]),
            partial(_training_loss_of, rows, fits[0], training, most=len(positions)))
    return point, (low, high)


def keep_final_losses(rows: ModelRows, fits: list[FittedModel], scores: ModelScores) -> None:
    """Keep the loss of each of `fits` that `scores` has and the search never scored, such as
    the baseline's, as `_loss_of` keeps the others'. Its interval is of the resamples it was
    scored on, so nothing is drawn again."""
    for fit in fits:
        if fit.name not in scores.predictions or not fit_numbers.lacks_loss(fit.number):
            continue
        predicted, draws = scores.predictions[fit.name], scores.ranking_draws[fit.name][:, 0]
        point = _loss_on_every_unit(rows, scores.positions,
                                    _ranking_keys_at(rows, scores.positions, [predicted]))
        # One Unit can't be resampled, so its rows give no draws.
        if not len(draws) or not np.isfinite([point, *draws]).all():
            continue
        fitted_on = rows
        if fit.row == BAYESIAN_NETWORK_ROW and rows.graph_rows is not None:
            fitted_on = rows.graph_rows
        fit_numbers.record_loss(
            fit.number, point, intervals.percentile_interval_of(draws, scores.level),
            partial(fit_statistics_of, rows, VALIDATION, scores.positions, predicted),
            partial(_training_loss_of, fitted_on, fit, None, most=len(scores.positions)))


def _training_loss_of(rows: ModelRows, fit: FittedModel, training: np.ndarray | None, *,
                      most: int) -> tuple[float, dict[str, object]] | None:
    """The leading ranking key of `fit` on the rows at `training`, None for every Training row,
    with its raw statistics there: on a stated sample past `most` of them, so it costs no more
    than the Validation loss it stands beside. None where it has none."""
    if training is None:
        training = _part_positions_of(rows, TRAINING)
    if len(training) > most:
        training = training[stated_sample(len(training), most, SEED).rows]
    predicted = _predictions_at(rows, training, [fit])
    if isinstance(predicted, ScoreRefusal):
        return None
    loss = _loss_on_every_unit(rows, training, _ranking_keys_at(rows, training, predicted))
    if not np.isfinite(loss):
        return None
    return loss, fit_statistics_of(rows, TRAINING, training, predicted[0])


def _predictions_at(rows: ModelRows, positions: np.ndarray, fits: list[FittedModel]
                    ) -> list[np.ndarray] | ScoreRefusal:
    """What each of `fits` predicts on the rows at `positions`, or why one can't be scored."""
    predictions = []
    for fit in fits:
        predicted = predictions_of(fit, rows, positions)
        refusal = chance_refusal_of(rows.target_type, predicted)
        if refusal is not None:
            return refusal
        predictions.append(predicted)
    return predictions


def _ranking_keys_at(rows: ModelRows, positions: np.ndarray, predictions: list[np.ndarray]
                     ) -> Callable[[np.ndarray], dict[str, np.ndarray]]:
    """The leading ranking key (smaller better, as the leaderboards rank) of each fit's
    `predictions` of the rows at `positions`, by its place, as one function of a batch of Unit
    resamples."""
    actual = rows.values[positions]
    units = _units_at(rows, positions)
    weights = _weights_at(rows, positions)
    statistics = [prediction_ranking_of(actual, predicted, units, rows.target_type, weights)
                  for predicted in predictions]

    def keys(counts: np.ndarray) -> dict[str, np.ndarray]:
        return {str(place): ranking_keys_of(each(counts), rows.target_type)[:, 0]
                for place, each in enumerate(statistics)}
    return keys


def loss_of_predictions(rows: ModelRows, positions: np.ndarray, predicted: np.ndarray
                        ) -> float | None:
    """The leading ranking key (smaller better) of a model that predicts `predicted` for the
    rows at `positions`, on those rows; None where it has none."""
    if not len(positions) or chance_refusal_of(rows.target_type, predicted) is not None:
        return None
    measured = prediction_ranking_of(rows.values[positions], predicted,
                                     _units_at(rows, positions), rows.target_type,
                                     _weights_at(rows, positions))

    def keys(counts: np.ndarray) -> dict[str, np.ndarray]:
        return {"0": ranking_keys_of(measured(counts), rows.target_type)[:, 0]}

    loss = _loss_on_every_unit(rows, positions, keys)
    return loss if np.isfinite(loss) else None


def _loss_on_every_unit(rows: ModelRows, positions: np.ndarray,
                        keys: Callable[[np.ndarray], dict[str, np.ndarray]], name: str = "0"
                        ) -> float:
    """The key `name` of `keys` on the rows at `positions`, every Unit counted once."""
    units = _units_at(rows, positions)
    every_unit = np.ones((1, len(np.unique(units))), dtype=np.int32)
    return float(keys(every_unit)[name][0])


def _stage_loss(found: _SearchRows, stage: str, stand_in: str, choices: dict[str, str],
                _settings: dict[str, int], training: np.ndarray, validation: np.ndarray
                ) -> tuple[float, tuple[float, float]] | ScoreRefusal | None:
    """A stand-in's Validation loss at one option of a stage, or kNN's with one of its own
    lists (`moves.OfferedMove.fit`), its settings the search's stand-in's where they
    are this model's."""
    return found.lines.fitted(stage, partial(
        _score_on_validation, found, stand_in, choices, _stand_in_settings(stand_in), training,
        validation, keep=_stage_keep(found, stage, stand_in, choices, training, validation)))


def _stage_keep(found: _SearchRows, stage: str, stand_in: str, choices: dict[str, str],
                training: np.ndarray, validation: np.ndarray
                ) -> Callable[[tuple[object, ...], FittedModel | _UnheldFit], None] | None:
    """What keeps a stand-in's fit at a `stage` for its comparison of Predictor lists
    (`_keep_to_compare`), or None at a stage after it."""
    # The class balance stage comes after the stand-ins' comparison of Predictor lists.
    if stage == moves.CLASS_BALANCE_STAGE:
        return None
    every_predictor = choices | {search.PREDICTORS_STAGE: search.EVERY_PREDICTOR}
    return partial(_keep_to_compare, found, stand_in,
                   _fit_key(found, stand_in, every_predictor, _stand_in_settings(stand_in),
                            training, validation))


def _recall_stage_loss(found: _SearchRows, stage: str, stand_in: str, choices: dict[str, str],
                       _settings: dict[str, int], training: np.ndarray, validation: np.ndarray,
                       score: tuple[float, tuple[float, float]] | ScoreRefusal | None,
                       number: int | None) -> None:
    """Take up what `_stage_loss` gave in an earlier sitting (`moves.OfferedMove.recall`)."""
    _score_on_validation(
        found, stand_in, choices, _stand_in_settings(stand_in), training, validation,
        keep=_stage_keep(found, stage, stand_in, choices, training, validation),
        known=(score, number))


def _settings_text(settings: dict[str, int | float | str]) -> str:
    """A model's `settings` as the search's record names them."""
    return json.dumps(settings, sort_keys=True, default=str)


def _stand_in_settings(stand_in: str) -> dict[str, int]:
    """A stand-in's settings by this step's names, the tree stand-in's its own."""
    if stand_in == search.TREE_STAND_IN:
        return dict(search.TREE_STAND_IN_SETTINGS)
    return {}


def _keep_to_compare(found: _SearchRows, stand_in: str, full_key: tuple[object, ...],
                     key: tuple[object, ...], fit: FittedModel | _UnheldFit) -> None:
    """Keep the stage fit `fit`, told apart by `key`, where the stand-in's comparison of
    Predictor lists may read it: the one on every Predictor at its choices so far
    (`full_key`) and the best of the others. The best of a stage is the next stage's fit at
    the choices so far, so the comparison needs no fit of its own. A kNN fit's count of
    components is kept too, for the stages table (`_component_count_of`)."""
    if fit.neighbour_space is not None:
        found.component_counts[key] = fit.neighbour_space.kept_components
    loss = found.losses[key]
    if not isinstance(loss, tuple):
        return
    scored_fits = {**found.fits_to_compare.get(stand_in, {}), key: (loss[0], fit)}
    other_keys = [fit_key for fit_key in scored_fits if fit_key != full_key]
    best_key = min(other_keys, key=lambda fit_key: scored_fits[fit_key][0], default=None)
    found.fits_to_compare[stand_in] = {
        fit_key: scored_fit for fit_key, scored_fit in scored_fits.items()
        if fit_key in (full_key, best_key)}


def _held_stage_fit(found: _SearchRows, stand_in: str, choices: dict[str, str],
                    settings: dict[str, int | float | str], training: np.ndarray,
                    validation: np.ndarray) -> FittedModel | None:
    """A model's stage fit at `choices` and `settings`, fitted again where the search no longer
    holds it; None where it can't be."""
    key = _fit_key(found, stand_in, choices, settings, training, validation)
    scored_fits = found.fits_to_compare.get(stand_in, {})
    if key in scored_fits:
        return _refitted_if_unheld(found, scored_fits[key][1], "search", choices, settings,
                                   training)
    if key in found.plain_fits:
        return found.plain_fits[key]
    fit, _ = _fitted_choice(found, stand_in, "search", choices, settings, training)
    return fit


def _stand_in_gain(found: _SearchRows, move: moves.Move, stand_in: str,
                   current: dict[str, str],
                   alternative: dict[str, str], _settings: dict[str, int],
                   training: np.ndarray, validation: np.ndarray
                   ) -> tuple[float, tuple[float, float]] | ScoreRefusal | None:
    """How much a stand-in's `alternative` choices at `move` lower its Validation loss from its
    `current` ones, with the paired interval (`moves.OfferedMove.compare`)."""
    stage = search.list_stage_of(stand_in) if move.replaces_list else move.name
    return _stage_gain(found, stage, stand_in, (current, alternative),
                       _stand_in_settings(stand_in), training, validation)


def _stage_gain(found: _SearchRows, stage: str, model: str,
                current_and_alternative: tuple[dict[str, str], dict[str, str]],
                settings: dict[str, int | float | str], training: np.ndarray,
                validation: np.ndarray
                ) -> tuple[float, tuple[float, float]] | ScoreRefusal | None:
    """How much the second of two sets of choices lowers `model`'s Validation loss from the
    first's, with the paired interval, read from the fits of `stage` (`_held_stage_fit`)."""
    def fits_on_both() -> tuple[float, tuple[float, float]] | ScoreRefusal | None:
        fits = [_held_stage_fit(found, model, choices, settings, training, validation)
                for choices in current_and_alternative]
        return None if None in fits else _loss_of(found.rows, validation, fits)
    return found.lines.fitted(stage, fits_on_both)


# --- The moves each model tries for itself ----------------------------------------------------


def _offered_moves_of(found: _SearchRows) -> list[moves.OfferedMove]:
    """Each of the search's moves with its options and what fits and compares them: the two
    stand-ins, or each model for itself where the move is tried `by_model`."""
    offered = []
    for move in found.tried_moves:
        offer = found.offers.get(move.name)
        offer_fields = {} if offer is None else {"reason": offer.reason, "scores": offer.scores}
        if move.by_model:
            offered.append(moves.OfferedMove(
                move=move, options=() if offer is None else offer.options,
                fit=partial(_own_loss, found, move), compare=partial(_own_gain, found, move),
                models_of=partial(_models_trying, found, move),
                recall=partial(_recall_own_loss, found, move), **offer_fields))
            continue
        offered.append(moves.OfferedMove(
            move=move, options=found.options.get(move.name, ()),
            fit=partial(_stage_loss, found), compare=partial(_stand_in_gain, found, move),
            options_at=(partial(found.distinct_options, move) if move.merges_same_reads
                        else None),
            recall=partial(_recall_stage_loss, found), **offer_fields))
    return offered


def _models_trying(found: _SearchRows, move: moves.Move, choices: dict[str, dict[str, str]]
                   ) -> list[str]:
    """Those of the models of `choices` that try `move` for themselves: each that can gain from
    it and reads something else with another of its options."""
    # Every comparison of Predictor lists is over, so none needs the fits held for one.
    found.fits_to_compare.clear()

    def has_other_reads(chosen: dict[str, str]) -> bool:
        kept_reads = found.reads_of(chosen | {move.name: move.kept_option})
        return any(found.reads_of(chosen | {move.name: option}) != kept_reads
                   for option in found.offers[move.name].options)
    return [model for model, chosen in choices.items()
            if move.for_model(model) and has_other_reads(chosen)]


def _own_loss(found: _SearchRows, move: moves.Move, stage: str, model: str,
              choices: dict[str, str], _settings: dict[str, int], training: np.ndarray,
              validation: np.ndarray
              ) -> tuple[float, tuple[float, float]] | ScoreRefusal | None:
    """`model`'s Validation loss at one option of a `move` it tries for itself, at the Run
    file's settings as its plain fit has them, both fits held until they are compared."""
    return found.lines.fitted(stage, partial(
        _score_on_validation, found, model, choices, found.rows.settings.get(model, {}),
        training, validation,
        keep=_own_keep(found, move, model, choices, training, validation)))


def _own_keep(found: _SearchRows, move: moves.Move, model: str, choices: dict[str, str],
              training: np.ndarray, validation: np.ndarray
              ) -> Callable[[tuple[object, ...], FittedModel | _UnheldFit], None]:
    """What keeps `model`'s fits at the options of a `move` it tries for itself until they are
    compared (`_keep_to_compare`)."""
    return partial(_keep_to_compare, found, model,
                   _fit_key(found, model, choices | {move.name: move.kept_option},
                            found.rows.settings.get(model, {}), training, validation))


def _recall_own_loss(found: _SearchRows, move: moves.Move, _stage: str, model: str,
                     choices: dict[str, str], _settings: dict[str, int], training: np.ndarray,
                     validation: np.ndarray,
                     score: tuple[float, tuple[float, float]] | ScoreRefusal | None,
                     number: int | None) -> None:
    """Take up what `_own_loss` gave in an earlier sitting (`moves.OfferedMove.recall`)."""
    _score_on_validation(found, model, choices, found.rows.settings.get(model, {}), training,
                         validation, keep=_own_keep(found, move, model, choices, training,
                                                    validation), known=(score, number))


def _own_gain(found: _SearchRows, move: moves.Move, model: str, current: dict[str, str],
              alternative: dict[str, str], _settings: dict[str, int], training: np.ndarray,
              validation: np.ndarray
              ) -> tuple[float, tuple[float, float]] | ScoreRefusal | None:
    """How much `model`'s `alternative` option of `move` lowers its Validation loss from its
    `current` one, with the paired interval. Its two fits are then let go."""
    gain = _stage_gain(found, move.name, model, (current, alternative),
                       found.rows.settings.get(model, {}), training, validation)
    found.fits_to_compare.pop(model, None)
    return gain
