"""The candidates one search gives: the search run within its budget, each model's best
candidate, and that candidate as a fit on every Training row.
"""

from __future__ import annotations

import warnings
from dataclasses import replace
from functools import partial

from . import search
from .moves import CHOICE, CLASS_BALANCE_STAGE, HALVING_STEP, PINNED_STEP, PLAIN_STEP, READ
from .records import SearchCandidate, StepInputs
from .steps_explore import SEED
from .steps_explore_model_rows import FitCheckpoints
from .steps_explore_search_families import _family_fits, _family_gain
from .steps_explore_search_fits import (
    _UnheldFit, _SearchRows, _choice_key, _fitted_choice, _refitted_if_unheld, _loss_of,
    _offered_moves_of, _search_settings, _settings_text,
)
from .steps_explore_search_halving import _halve
from .steps_explore_search_neighbours import _neighbour_lists_of
from .suite_models import (
    QUANTILE_ROWS, FittedModel, ScoreRefusal, SkippedFitWarning, model_name_of, settings_of,
)


# How a searched candidate's list of Predictors is named, numbered from 1: "ols (searched 1)".
SEARCHED_SET = "searched"
# The past-budget warning's sentences after its first, which tell it apart: taken from
# `search.past_budget_warning` itself, so its wording is written in one place.
_PAST_BUDGET = search.past_budget_warning(0.0, 1.0).partition(". ")[2]


def _searched_with_budget(inputs: StepInputs, found: _SearchRows, models: dict[str, str],
                          pinned: dict[str, dict[str, str]], saved: FitCheckpoints
                          ) -> tuple[list[SearchCandidate], str | None]:
    """`search.run_search`'s candidates for `models`, with the warning it gave where it went
    past its budget (`search.past_budget_warning`), or None. What it tried goes in
    `found.record`, its skipped fits in `found.skipped`, and other warnings are given again. Its
    Checkpoints are under the Target's name and the search's design (`_SearchRows.design`)."""
    if search.NEIGHBOUR_MODEL in models and search.NEIGHBOUR_MODEL not in pinned:
        found.lines.add_stage(search.NEIGHBOUR_STAGE)
    unpinned = [model for model in models if model not in pinned]
    for move in found.tried_moves:
        if move.by_model and move.name in found.offers and any(map(move.for_model, unpinned)):
            found.lines.add_stage(move.name)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        candidates = search.run_search(
            search.SearchRows(target_type=found.rows.target_type, training=found.training,
                              validation=found.validation, models=models, pinned=pinned,
                              seed=SEED),
            _offered_moves_of(found), found.record,
            search.OwnSteps(halve=partial(_halve, inputs, found),
                            check_runner_up=partial(_runner_up, found),
                            recall_runner_up=partial(_recall_runner_up, found),
                            fit_pinned=partial(_pinned_candidate, found),
                            recall_pinned=partial(_recall_pinned, found),
                            neighbour_lists=partial(_neighbour_lists_of, found),
                            family_fits=partial(_family_fits, found),
                            compare_family=partial(_family_gain, found)),
            saved=search.SavedSearch(run_folder=saved.run_folder,
                                     input_fingerprint=found.design(),
                                     scope=_checkpoint_scope_of(found, saved.branch),
                                     model_inputs=found.model_inputs),
            budget_minutes=search.budget_minutes_of(inputs.run_file["suite"]["budget"]))
    past_budget = None
    for given in caught:
        if isinstance(given.message, SkippedFitWarning):
            found.skipped.append(str(given.message))
            continue
        warnings.warn_explicit(given.message, given.category, given.filename, given.lineno)
        if _PAST_BUDGET in str(given.message):
            past_budget = str(given.message)
    return candidates, past_budget


def _checkpoint_scope_of(found: _SearchRows, branch: str) -> str:
    """The name of the search's Checkpoints: the Target's, each `branch` but its first with its
    own, and each cycle after the first, so none replaces another's."""
    scope = f"{found.rows.target} {branch}" if branch else found.rows.target
    if found.record.cycle == 1:
        return scope
    return f"{scope} cycle {found.record.cycle}"


def _runner_up(found: _SearchRows, candidate: SearchCandidate, alternative: dict[str, str]
               ) -> tuple[SearchCandidate, tuple[float, float]] | ScoreRefusal | None:
    """`candidate` refitted with a stage's runner-up `alternative`, scored on Validation,
    with the paired interval of how much it lowers the loss (`search.OwnSteps`'s
    `check_runner_up`)."""
    key = _choice_key(found, candidate.model, candidate.stage_choices, candidate.settings)
    kept = found.best_fits.get(candidate.model)
    if key not in found.current:
        found.current.clear()
        found.current[key] = kept[2] if kept is not None and kept[0] == key else (
            _fitted_choice(found, candidate.model, "current", candidate.stage_choices,
                           candidate.settings, found.training)[0])
    if found.current[key] is not None:
        found.current[key] = _refitted_if_unheld(
            found, found.current[key], "current", candidate.stage_choices, candidate.settings,
            found.training)
    changed, messages = _fitted_choice(found, candidate.model, "runner-up", alternative,
                                       candidate.settings, found.training)
    fits = [found.current[key], changed]
    if changed is None:
        return ScoreRefusal(reason=" ".join(messages))
    if None in fits:
        return None
    alone = _loss_of(found.rows, found.validation, [fits[1]])
    if not isinstance(alone, tuple):
        return alone
    gain = _loss_of(found.rows, found.validation, fits)
    if not isinstance(gain, tuple):
        return gain
    score, interval = alone
    return replace(candidate, stage_choices=alternative, validation_score=score,
                   validation_interval=interval, number=changed.number), gain[1]


def _recall_runner_up(found: _SearchRows, candidate: SearchCandidate, begun: list[int]
                      ) -> None:
    """Take up the `candidate` that `_runner_up` fitted or held in an earlier sitting, where it
    began the fits `begun` (`search.OwnSteps`'s `recall_runner_up`)."""
    key = _choice_key(found, candidate.model, candidate.stage_choices, candidate.settings)
    kept = found.best_fits.get(candidate.model)
    if key in found.current:
        return
    found.current.clear()
    if kept is not None and kept[0] == key:
        found.current[key] = kept[2]
    elif begun:
        # It was the first of the two begun.
        found.current[key] = _UnheldFit(row=candidate.model, number=begun[0])


def _pinned_candidate(found: _SearchRows, model: str, family: str, choices: dict[str, str]
                      ) -> SearchCandidate | ScoreRefusal | None:
    """A pinned model fitted at its pinned `choices`, the plain fit's at any stage the pin
    leaves out, with the Run file's settings, as the plain fit reads them, scored on
    Validation."""
    settings = settings_of(found.rows, model)
    fit, messages = _fitted_choice(found, model, "pinned", choices, settings, found.training)
    if fit is None:
        return ScoreRefusal(reason=" ".join(messages))
    scored = _loss_of(found.rows, found.validation, [fit])
    if not isinstance(scored, tuple):
        return scored
    candidate = SearchCandidate(model=model, family=family, stage_choices=found.plain | choices,
                                settings=settings, rung=0, validation_score=scored[0],
                                validation_interval=scored[1], number=fit.number)
    _hold_pinned(found, candidate, fit)
    return candidate


def _hold_pinned(found: _SearchRows, candidate: SearchCandidate, fit: FittedModel | _UnheldFit
                 ) -> None:
    """Hold the `fit` of a pinned model's `candidate` as the one the search takes for it, in
    place of a plain fit that reads the same, which has a number and a card of its own."""
    key = _choice_key(found, candidate.model, candidate.stage_choices, candidate.settings)
    found.best_fits[candidate.model] = key, candidate.validation_score, fit


def _recall_pinned(found: _SearchRows, candidate: SearchCandidate, number: int | None) -> None:
    """Take up a pinned model's `candidate` that an earlier sitting fitted as `number`
    (`search.OwnSteps`'s `recall_pinned`)."""
    _hold_pinned(found, candidate, _UnheldFit(row=candidate.model, number=number))


def _record_best_of_each_model(found: _SearchRows, candidates: list[SearchCandidate]) -> None:
    """Add each model's best candidate to the record as the one taken: from the last round it
    reached, the smallest loss, or a pinned model's one."""
    best: dict[str, SearchCandidate] = {}
    for candidate in candidates:
        current = best.get(candidate.model)
        if current is None or ((-candidate.rung, candidate.validation_score)
                               < (-current.rung, current.validation_score)):
            best[candidate.model] = candidate
    for model, candidate in best.items():
        step, reason = HALVING_STEP, (
            "It had the smallest Validation loss in the last round of the halving that any "
            "settings of the model reached.")
        if model in found.pin:
            step, reason = PINNED_STEP, "The Run file pins its choices."
        found.record.add(CHOICE, step, model, _settings_text(candidate.settings),
                         score=candidate.validation_score,
                         interval=candidate.validation_interval, reason=reason,
                         candidate=candidate, number=candidate.number)


def _plain_fit_same_as(found: _SearchRows, candidate: SearchCandidate,
                       plain: list[FittedModel]) -> FittedModel | None:
    """The fit of `plain` that an unpinned `candidate` already is: on its list, read column by
    column as it is, at the Run file's settings with no class balance; None where none is."""
    choices = found.plain | candidate.stage_choices
    requested = found.rows.settings.get(candidate.model, {})
    if (candidate.rung == 0 or choices.get(CLASS_BALANCE_STAGE, "none") != "none"
            or search.reads_reduced(choices) or found.straightening_powers(choices)
            or _search_settings(found, candidate.model, candidate.settings)
            != _search_settings(found, candidate.model, requested)):
        return None
    listed = found.listed(choices)
    for fit in plain:
        if fit.row == candidate.model and list(fit.predictors) == list(listed):
            return fit
    return None


def _searched_fits_of(found: _SearchRows, plain: list[FittedModel],
                      record: dict[str, object]) -> tuple[list[FittedModel], list[str]]:
    """Each candidate taken (`Record.candidates_taken`) fitted on every Training row, its list
    of Predictors named "searched 1" and on, saved in the search's `record` for the later
    steps, with the loss it was taken by and the search's cycle; an unpinned candidate the
    plain fit already is (its list, read column by column as it is, default settings and no
    class balance) adds no fit, only the record's entry of the plain fit it read."""
    lists = record["lists"]
    warnings = []
    fitted = []
    for candidate in found.record.candidates_taken:
        choices = found.plain | candidate.stage_choices
        listed = found.listed(choices)
        same = _plain_fit_same_as(found, candidate, plain)
        if same is not None:
            found.record.add(READ, PLAIN_STEP, candidate.model, same.predictor_set,
                             number=same.number)
            continue
        named = [name for name, held in lists.items() if held == listed]
        set_name = named[0] if named else f"{SEARCHED_SET} {len(lists) + 1}"
        kept = found.best_fits.get(candidate.model)
        if kept is not None and kept[0] == _choice_key(found, candidate.model, choices,
                                                       candidate.settings):
            fit, fit_warnings = _refitted_if_unheld(
                found, kept[2], set_name, choices, candidate.settings, found.training), []
            if fit is not None:
                fit = replace(fit, name=model_name_of(candidate.model, set_name),
                              predictor_set=set_name)
        else:
            fit, fit_warnings = _fitted_choice(found, candidate.model, set_name, choices,
                                               candidate.settings, found.training)
        warnings += fit_warnings
        if fit is None:
            continue
        lists[set_name] = listed
        saved = {"name": fit.name, "model": candidate.model, "set": set_name,
                 "class_balance": choices.get(CLASS_BALANCE_STAGE, "none"),
                 "settings": dict(candidate.settings)}
        if search.reads_reduced(choices):
            saved["reduced"] = True
        if fit.straightened:
            saved["straightened"] = fit.straightened
        if candidate.model in QUANTILE_ROWS:
            # A later step can rebuild a missing quantile model from its terms.
            saved["coefficients"] = {
                "term": fit.coefficients["term"].tolist(),
                "coefficient": [float(value) for value in fit.coefficients["coefficient"]]}
        record["candidates"].append(saved)
        record["choices"][fit.name] = {**choices, "plain_fit": False}
        record["taken"][fit.name] = {"loss": float(candidate.validation_score),
                                     "cycle": found.record.cycle}
        fitted.append(fit)
    return fitted, warnings
