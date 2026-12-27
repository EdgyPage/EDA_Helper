"""The fits a Target's search makes and their Validation losses: what they read
(`_SearchRows`), each measured once and kept by what it was fitted on, and the fits its
stages compare.
"""

from __future__ import annotations

import datetime
import time
from collections import Counter
from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass, field, replace
from functools import partial

import numpy as np

from . import intervals, screens, search
from .augmentation import balanced_row_count_of
from .checkpoints import inner_part, rows_fingerprint, write_inner_line
from .model_cards import fitted_on_list
from .records import SearchStageResult
from .run_file import SETTINGS
from .steps_explore import SEED
from .steps_explore_model_rows import DesignFingerprints, _units_at, _weights_at
from .suite_models import (
    CHANCE_TYPES, KERNEL_SVM, FittedModel, ModelRows, ScoreRefusal, chance_refusal_of,
    effective_settings_of, kernel_column_cap, prediction_ranking_of, predictions_of,
    ranking_keys_of, settings_of,
)


# The search's class balance stage, which only a Target of classes has. Its options are the
# oversampling methods, each only when named in `suite.add`: balanced weights and the
# rare-class sample need a fit that reads row weights.
CLASS_BALANCE = search.CLASS_BALANCE_STAGE
# The search's last part inside the models step, after its stages.
HALVING_PART = "halving"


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
        self.parts.insert(self.parts.index(HALVING_PART), stage)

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
        return inner_part(self.target, f"search {HALVING_PART}", len(self.parts),
                          len(self.parts))


@dataclass(frozen=True, kw_only=True)
class _SearchRows:
    """What one Target's search reads: `rows`, the plain fit's rows with each interaction the
    search may add held as a Predictor; `plain`, the plain fit's choice at each stage;
    `options`, each stage's options the search tries (two or more); `features`, the rote
    features the plain fit made; `interactions`, each interaction's columns, best first by
    the screen; `lists`, each Predictor list by name (`_predictor_lists_of`), and
    `missing_lists`, why each other one isn't there, by name; `screen_notes`, what to
    know of how the screens ran; `pin`, each pinned model's choices by stage; `training` and
    `validation`, their rows' positions; and `losses`, each Validation loss measured, by
    what it was fitted on (`_score_on_validation`), so a fit the search asks for again, as
    halving's rounds do when every Training row fits under their row limits, is fitted once;
    `neighbour_refusals`, why the search refused kNN (`_neighbour_check_of`), or none;
    `current`, the one candidate whose runner-up choices are being
    checked, fitted once for all its checks; and `best_fits`, each model's best fit on every
    Training row so far, with what tells it apart and its loss, so the search's winner of each
    model isn't fitted again: one fit for each model, however many candidates the budget buys;
    `path_losses`, each Validation loss the stages and the halving asked for, in order (None
    where it had none), and `entered`, how many candidates tried each round by model;
    `skipped`, the fits without scores and why; `lines`, the search's lines inside the models
    step; `balanced`, each sample's row count after class balance; `memory_notes`, the sentence
    on the settings the memory limit left out of the kernel SVM's draw, or none; `plain_fits`,
    the plain fits the search can read, by what they were fitted on; `fits_to_compare`, at
    most two of each stand-in's stage fits with their losses, those its comparison of Predictor
    lists may read (`_keep_to_compare`), until the halving begins; and `component_counts`, how
    many principal components each of kNN's stage fits read, None for one on its columns;
    `loss_draws`, each stage fit's Validation loss on every Unit resample, by what it was
    fitted on, for the paired interval of its model's smallest list (`_loss_draws_of`): a few
    thousand numbers a fit, however many rows;
    `stages`, the stand-ins' stages once chosen, for each Family's choice of a list
    (`_family_fits`);
    `powers`, the power that straightens each skewed number column of the dataset, by name,
    learned once on every Training row;
    `screened`, what each Predictor screen that ran found; `interaction_sources`, the columns
    each interaction's column is made from, by its name; and `cycle`, which of the search's
    cycles this is, from 1."""

    rows: ModelRows
    plain: dict[str, str]
    options: dict[str, list[str]]
    features: frozenset[str]
    interactions: list[list[str]]
    lists: dict[str, list[str]]
    missing_lists: dict[str, str]
    screen_notes: list[str]
    pin: dict[str, dict[str, str]]
    training: np.ndarray
    validation: np.ndarray
    lines: _SearchLines
    losses: dict[tuple[object, ...],
                 tuple[float, tuple[float, float]] | ScoreRefusal | None] = field(
        default_factory=dict)
    neighbour_refusals: list[str] = field(default_factory=list)
    current: dict[tuple[object, ...], FittedModel | None] = field(default_factory=dict)
    best_fits: dict[str, tuple[tuple[object, ...], float, FittedModel]] = field(
        default_factory=dict)
    path_losses: list[float | None] = field(default_factory=list)
    entered: dict[str, Counter[int]] = field(default_factory=dict)
    skipped: list[str] = field(default_factory=list)
    balanced: dict[tuple[int, str], int] = field(default_factory=dict)
    memory_notes: list[str] = field(default_factory=list)
    plain_fits: dict[tuple[object, ...], FittedModel] = field(default_factory=dict)
    fits_to_compare: dict[str, dict[tuple[object, ...], tuple[float, FittedModel]]] = field(
        default_factory=dict)
    component_counts: dict[tuple[object, ...], int | None] = field(default_factory=dict)
    loss_draws: dict[tuple[object, ...], np.ndarray] = field(default_factory=dict)
    stages: list[SearchStageResult] = field(default_factory=list)
    powers: dict[str, dict[str, object]] = field(default_factory=dict)
    screened: dict[str, screens.Screen] = field(default_factory=dict)
    interaction_sources: dict[str, list[str]] = field(default_factory=dict)
    cycle: int = 1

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
            "plain": self.plain, "options": self.options, "features": sorted(self.features),
            "interactions": self.interactions, "lists": self.lists,
            "powers": self.powers, "pin": self.pin})

    def model_inputs(self, model: str, choices: dict[str, str]
                     ) -> dict[str, int | float | str] | None:
        """A class kernel pin's settings if they differ from its old defaults, or the
        column limit for a narrowed search. The runner-up check keeps the same balance."""
        if model != KERNEL_SVM or self.rows.target_type not in CHANCE_TYPES:
            return None
        balance = choices.get(CLASS_BALANCE, "none")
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

    def listed(self, choices: dict[str, str]) -> list[str]:
        """The Predictors a candidate with stage `choices` reads, the plain fit's at any stage
        the choices leave out. Rote features "off" leaves them out of the list; a list that
        held only rote features, as elastic net's may, is then every Predictor offered but
        them, as no model is fitted on none."""
        choices = self.plain | choices
        named = choices[search.PREDICTORS_STAGE]
        # The reduced list is every Predictor, read through its principal components.
        base = self.lists[search.EVERY_PREDICTOR if named == search.REDUCED_LIST else named]
        if choices.get("rote_features") == "off":
            base = ([name for name in base if name not in self.features]
                    or [name for name in self.lists[search.EVERY_PREDICTOR]
                        if name not in self.features])
        added = []
        for columns in self.interactions[:int(choices["interactions"])]:
            added += [name for name in columns if name not in base]
        return list(dict.fromkeys([*base, *added]))

    def straightening_powers(self, choices: dict[str, str]) -> dict[str, dict[str, object]]:
        """The power of each column a candidate with stage `choices` straightens first: the
        skewed ones on its list where its preparation is "straightened"."""
        if (self.plain | choices).get(search.PREPARATION_STAGE) != search.STRAIGHTENED:
            return {}
        return {name: self.powers[name] for name in self.listed(choices) if name in self.powers}

    def leaves_out_rote(self, choices: dict[str, str]) -> bool:
        """Whether stage `choices` turn off rote features this search has."""
        return bool(self.features) and choices.get("rote_features") == "off"

    def distinct_lists(self, choices: dict[str, str]) -> list[str]:
        """The lists a stand-in with stage `choices` tries, no two the same Predictors
        (`names_by_list`), for `search.run_search`."""
        return list(self.names_by_list(choices))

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
    rows = replace(found.rows, reduce_neighbours=search.reads_reduced(choices))
    return fitted_on_list(rows, model, set_name, found.listed(choices),
                          (found.plain | choices).get(CLASS_BALANCE, "none"), settings,
                          training, straightened=found.straightening_powers(choices))


def _choice_key(found: _SearchRows, model: str, choices: dict[str, str],
                settings: dict[str, int | float | str], training: np.ndarray | None = None
                ) -> tuple[object, ...]:
    """What tells two of the search's fits apart: the model, its Predictors, its class
    balance, its settings, whether kNN reads its reduced list, and the columns straightened
    first."""
    balance = (found.plain | choices).get(CLASS_BALANCE, "none")
    read = _search_settings(found, model, settings, balance, training)
    return (model, tuple(found.listed(choices)), balance,
            tuple(sorted((name, str(value)) for name, value in read.items())),
            search.reads_reduced(choices), tuple(found.straightening_powers(choices)))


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
                        keep: Callable[[tuple[object, ...], FittedModel], None] | None = None
                        ) -> tuple[float, tuple[float, float]] | ScoreRefusal | None:
    """`model`'s loss on the Validation rows at `validation` (`_loss_of`), fitted at
    `settings` with stage `choices` on the Training rows at `training`: measured once for
    each list of Predictors, class balance, settings and rows, and read from `found.losses`
    after. `keep` is given what tells the fit apart and the fit, one just made or a plain
    fit; with `keep` given, a fit whose loss is measured here has its loss on each resample held
    in `found.loss_draws` too, and a plain fit, whose loss was measured before, has not."""
    key = _fit_key(found, model, choices, settings, training, validation)
    fit = found.plain_fits.get(key)
    if key not in found.losses:
        fit, _ = _fitted_choice(found, model, "search", choices, settings, training)
        draws = []
        found.losses[key] = None if fit is None else _loss_of(found.rows, validation, [fit],
                                                              draws=draws)
        if fit is not None:
            _keep_if_best(found, key, fit)
        if keep is not None and draws:
            found.loss_draws[key] = np.concatenate(draws)
    if keep is not None and fit is not None:
        keep(key, fit)
    return found.losses[key]


def _keep_if_best(found: _SearchRows, key: tuple[object, ...], fit: FittedModel) -> None:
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
    search reads its loss rather than fitting it again."""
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
        _keep_if_best(found, key, fit)


def _loss_of(rows: ModelRows, positions: np.ndarray, fits: list[FittedModel], *,
             draws: list[np.ndarray] | None = None
             ) -> tuple[float, tuple[float, float]] | ScoreRefusal | None:
    """The leading ranking key of `fits[0]` on the rows at `positions`, or, given two fits,
    the first's less the second's (above 0 where the second is better), each with its
    interval resampling whole Units. Missing chances give a ScoreRefusal, a nonfinite
    score or interval gives None. `draws`, where given, gains the loss on each batch of
    resamples, the same resamples for every fit scored on the same rows."""
    keys = _validation_keys(rows, positions, fits)
    if isinstance(keys, ScoreRefusal):
        return keys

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
    return point, (low, high)


def _validation_keys(rows: ModelRows, positions: np.ndarray, fits: list[FittedModel]
                     ) -> Callable[[np.ndarray], dict[str, np.ndarray]] | ScoreRefusal:
    """Each of `fits`' leading ranking key (smaller better, as the leaderboards rank) on the
    rows at `positions`, by its place, as one function of a batch of Unit resamples."""
    actual = rows.values[positions]
    units = _units_at(rows, positions)
    weights = _weights_at(rows, positions)
    statistics = []
    for fit in fits:
        predicted = predictions_of(fit, rows, positions)
        refusal = chance_refusal_of(rows.target_type, predicted)
        if refusal is not None:
            return refusal
        statistics.append(prediction_ranking_of(actual, predicted, units,
                                                rows.target_type, weights))

    def keys(counts: np.ndarray) -> dict[str, np.ndarray]:
        return {str(place): ranking_keys_of(each(counts), rows.target_type)[:, 0]
                for place, each in enumerate(statistics)}
    return keys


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
    lists (`search.run_search`'s `fit_stage`), its settings the search's stand-in's where they
    are this model's."""
    keep = None
    # The class balance stage comes after the stand-ins' comparison of Predictor lists.
    if stage != CLASS_BALANCE:
        every_predictor = choices | {search.PREDICTORS_STAGE: search.EVERY_PREDICTOR}
        keep = partial(_keep_to_compare, found, stand_in,
                       _fit_key(found, stand_in, every_predictor,
                                _stand_in_settings(stand_in), training, validation))
    return found.lines.fitted(stage, partial(
        _score_on_validation, found, stand_in, choices, _stand_in_settings(stand_in), training,
        validation, keep=keep))


def _stand_in_settings(stand_in: str) -> dict[str, int]:
    """A stand-in's settings by this step's names, the tree stand-in's its own."""
    if stand_in == search.TREE_STAND_IN:
        return dict(search.TREE_STAND_IN_SETTINGS)
    return {}


def _keep_to_compare(found: _SearchRows, stand_in: str, full_key: tuple[object, ...],
                     key: tuple[object, ...], fit: FittedModel) -> None:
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
    """A model's stage fit at `choices` and `settings`, fitted again only where a stopped search
    no longer holds it; None where it can't be."""
    key = _fit_key(found, stand_in, choices, settings, training, validation)
    scored_fits = found.fits_to_compare.get(stand_in, {})
    if key in scored_fits:
        return scored_fits[key][1]
    if key in found.plain_fits:
        return found.plain_fits[key]
    fit, _ = _fitted_choice(found, stand_in, "search", choices, settings, training)
    return fit


def _list_gain(found: _SearchRows, stand_in: str, current: dict[str, str],
               alternative: dict[str, str], _settings: dict[str, int], training: np.ndarray,
               validation: np.ndarray
               ) -> tuple[float, tuple[float, float]] | ScoreRefusal | None:
    """How much a stand-in's `alternative` choices lower its Validation loss from its
    `current` ones, with the paired interval (`search.run_search`'s `compare_lists`)."""
    return _stage_gain(found, search.list_stage_of(stand_in), stand_in, (current, alternative),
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


# --- Each model's own preparation -------------------------------------------------------------


def _preparation_fits_of(found: _SearchRows) -> search.PreparationFits:
    """What the preparation stage asks for (`search.run_search`'s `preparations`)."""
    return search.PreparationFits(training=found.training,
                                  models=partial(_models_to_straighten, found),
                                  fit=partial(_preparation_loss, found),
                                  compare=partial(_preparation_gain, found))


def _models_to_straighten(found: _SearchRows, choices: dict[str, dict[str, str]]) -> list[str]:
    """Those of the models of `choices` that try their skewed columns straightened: each that
    can gain from it and reads one."""
    # Every comparison of Predictor lists is over, so none needs the fits held for one.
    found.fits_to_compare.clear()
    straightened = {search.PREPARATION_STAGE: search.STRAIGHTENED}
    return [model for model, chosen in choices.items() if search.can_straighten(model)
            and found.straightening_powers(chosen | straightened)]


def _preparation_loss(found: _SearchRows, stage: str, model: str, choices: dict[str, str],
                      _settings: dict[str, int], training: np.ndarray, validation: np.ndarray
                      ) -> tuple[float, tuple[float, float]] | ScoreRefusal | None:
    """`model`'s Validation loss at one preparation, at the Run file's settings as its plain fit
    has them, both fits held until they are compared."""
    settings = found.rows.settings.get(model, {})
    as_is = choices | {search.PREPARATION_STAGE: search.AS_IS}
    keep = partial(_keep_to_compare, found, model,
                   _fit_key(found, model, as_is, settings, training, validation))
    return found.lines.fitted(stage, partial(
        _score_on_validation, found, model, choices, settings, training, validation, keep=keep))


def _preparation_gain(found: _SearchRows, model: str, current: dict[str, str],
                      alternative: dict[str, str], _settings: dict[str, int],
                      training: np.ndarray, validation: np.ndarray
                      ) -> tuple[float, tuple[float, float]] | ScoreRefusal | None:
    """How much `model`'s `alternative` preparation lowers its Validation loss from its
    `current` one, with the paired interval. Its two fits are then let go."""
    gain = _stage_gain(found, search.PREPARATION_STAGE, model, (current, alternative),
                       found.rows.settings.get(model, {}), training, validation)
    found.fits_to_compare.pop(model, None)
    return gain
