"""The search's successive halving over each model's settings: how many candidates the
budget buys, what each costs, and the kernel SVM's memory limit.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from functools import partial
from itertools import chain

import numpy as np

from . import search
from .clean_dataset import CONFIRMATION, PARTS
from .costs import StatedCost, model_cost_of
from .halving import (
    FIT_MEMORY_LIMIT, RUNG_TRAINING_ROWS, HalvingCandidate, candidates_of, round_charges,
    round_samples, run_halving,
)
from .records import SearchCandidate, StepInputs
from .run_file import SETTINGS
from .steps_explore import SEED
from .steps_explore_search_fits import CLASS_BALANCE, _SearchRows, _score_on_validation
from .steps_explore_search_neighbours import _without_refused_neighbours
from .suite_models import CHANCE_TYPES, KERNEL_SVM, ScoreRefusal, kernel_column_cap, model_row
from .text import number_text
from .wording import count_of, joined_as_list


def _halve(inputs: StepInputs, found: _SearchRows,
           choices: dict[str, dict[str, str]]) -> list[SearchCandidate]:
    """Successive halving over the settings of each model the stages gave `choices`, as many
    as the `suite.budget` buys (`_candidates_bought`). The kernel SVM's settings stay
    within the memory limit, and `found.memory_notes` says what that left out. kNN is checked
    first (`_neighbour_check_of`), and one refused is never tried. Counts every
    attempt for the path and returns eligible scores."""
    found.fits_to_compare.clear()
    models = {model: model_row(model).family for model in choices}
    candidates = _candidates_bought(found, inputs.run_file["suite"]["budget"], len(models))
    first = min(len(found.training), RUNG_TRAINING_ROWS[0])
    ranges = {}
    defaults = {}
    samples = None
    fit_memory = None
    if KERNEL_SVM in models:
        balance = (found.plain | choices[KERNEL_SVM]).get(CLASS_BALANCE, "none")
        kernel_rows = found.balanced_rows(found.training, balance)
        fit_memory = partial(_kernel_memory, found, kernel_rows)
    if KERNEL_SVM in models and found.rows.target_type in CHANCE_TYPES:
        columns, rows = (SETTINGS[KERNEL_SVM][name] for name in ("components", "rows"))
        sample_rows, samples = _kernel_rounds(found, balance)
        cap = kernel_column_cap(sample_rows)
        if cap < columns.high:
            # The cap binds only below 6,000 Training rows. Even the smallest rows setting
            # reads them all, so only the columns are drawn.
            ranges[KERNEL_SVM] = {"components": (columns.low, cap),
                                  "rows": (rows.default, rows.default)}
            # A mixed search reserves the other models' turns at the original prices.
            if len(models) == 1:
                first = sample_rows
                defaults[KERNEL_SVM] = {"components": min(columns.default, cap)}
    default_costs = {model: _fit_cost(found, model, defaults.get(model, {}), first).operations
                     for model in models}

    def default_fits(model: str, settings: dict[str, int | float | str]) -> float:
        """A candidate's stated cost counted in fits of its model at its defaults, so a
        setting that costs more buys fewer candidates."""
        return _fit_cost(found, model, settings, first).operations / default_costs[model]
    memory_limited = set()
    planned = candidates_of(models, choices, fit_cost=default_fits, allowance=candidates,
                            seed=SEED, setting_ranges=ranges, fit_memory=fit_memory,
                            memory_limited=memory_limited)
    if KERNEL_SVM in memory_limited:
        found.memory_notes.append(_memory_limit_sentence(fit_memory, planned, kernel_rows))
    if search.NEIGHBOUR_MODEL in choices:
        # Dropped after the draw, so every other model's candidates are as they were.
        planned = _without_refused_neighbours(inputs, found, choices, planned)
    # Every planned candidate may reach every round: the allowance the rounds spend within.
    most = sum(_fit_cost(found, candidate.model, candidate.settings,
                         len(found.training)).operations for candidate in planned)
    with found.lines.halving():
        return run_halving(
            planned, found.training, found.validation,
            fit=partial(_settings_loss, found), fit_cost=partial(_rung_operations, found),
            allowance=most * len(RUNG_TRAINING_ROWS), units=found.rows.units, seed=SEED,
            entered=found.entered, samples=samples)


def _candidates_bought(found: _SearchRows, budget: str | None, model_count: int) -> float:
    """How many candidates `budget` buys the halving after the stages' fits, read as fits of
    each model at its defaults (`search.allowance_of`'s fits: no seconds per operation is
    read here yet), at least one for each of the `model_count` models. kNN's own few list fits
    are not taken off, so they leave every other model's candidates as they were."""
    allowance = search.allowance_of(budget, None)
    stage_fits = 2 * sum(len(options) for options in found.options.values())
    fits_per_candidate = sum(round_charges(len(found.training), len(found.validation)))
    return max((allowance.fits - stage_fits) / fits_per_candidate, model_count)


def _kernel_rounds(found: _SearchRows, balance: str
                   ) -> tuple[int, Iterator[tuple[np.ndarray, np.ndarray]]]:
    """Count the first usable round's Training rows after class balance. Hand the same
    samples on to halving, preserving skipped rounds and drawing later ones on demand."""
    samples = round_samples(found.training, found.validation, found.rows.units, SEED)
    prefix = []
    count = 0
    for training, validation in samples:
        prefix.append((training, validation))
        if len(training) and len(validation):
            count = found.balanced_rows(training, balance)
            break
    return count, chain(iter(prefix), samples)


def _kernel_memory(found: _SearchRows, training_rows: int, model: str,
                   settings: dict[str, int | float | str]) -> float:
    """The stated bytes of one kernel SVM fit at `settings` where `training_rows` are offered
    (`halving.candidates_of`'s `fit_memory`), and 0 for any other model, as only the kernel
    SVM's draw is limited."""
    if model != KERNEL_SVM:
        return 0
    return _fit_cost(found, model, settings, training_rows).memory_bytes


def _memory_limit_sentence(fit_memory: Callable[[str, dict[str, int | float | str]], float],
                           planned: list[HalvingCandidate], training_rows: int) -> str:
    """What the memory limit left out of the kernel SVM's draw, where it left any out and the
    last round offers `training_rows`, counting those class balancing adds."""
    limit = f"{number_text(FIT_MEMORY_LIMIT / 2**30)} GB of memory"
    if not any(candidate.model == KERNEL_SVM for candidate in planned):
        return (f"The search tried no settings of {KERNEL_SVM}, because even its smallest fit "
                f"is estimated to need more than {limit}. Its plain fit has no such limit, "
                "so it is still made.")
    # The stated memory grows with the rows read times the components alone.
    most_cells = int(FIT_MEMORY_LIMIT // fit_memory(KERNEL_SVM, {"rows": 1, "components": 1}))
    columns = SETTINGS[KERNEL_SVM]["components"]
    # The rows setting's default and its highest, or every row where there are fewer.
    row_setting = SETTINGS[KERNEL_SVM]["rows"]
    row_counts = dict.fromkeys(min(training_rows, most)
                               for most in (row_setting.default, row_setting.high))
    allowed = joined_as_list([
        f"a fit that reads {number_text(rows)} rows can have up to "
        f"{count_of(min(most_cells // rows, columns.high), 'kernel column')}"
        for rows in row_counts])
    return (f"The search tried only settings of {KERNEL_SVM} whose fit is estimated to need at "
            f"most {limit}. For this Target {allowed} (the components setting). A fit reads "
            "the count the rows setting gives or all its Training rows, whichever is fewer, "
            "counting any that class balancing adds. The number of kernel columns "
            "allowed falls as the Target has more classes. The plain fit has no such limit.")


def _fit_cost(found: _SearchRows, model: str, settings: dict[str, int | float | str],
              training_rows: int) -> StatedCost:
    """The stated cost of one fit of `model` at `settings` on `training_rows`."""
    listed = found.rows.predictor_sets["full"]
    terms = 1 + sum(max(1, len(found.rows.levels.get(name, ())) - 1) for name in listed)
    validation = len(found.validation)
    confirmation = int(found.rows.counts.at[PARTS.index(CONFIRMATION), "complete"])
    sizes = {"n": training_rows + validation + confirmation, "n_tv": training_rows + validation,
             "n_tr": training_rows, "n_v": validation, "n_c": confirmation, "c": len(listed),
             "p": len(listed), "q": terms, "K": max(1, len(found.rows.classes))}
    return model_cost_of(model, sizes, {model: dict(settings)})


def _rung_operations(found: _SearchRows, model: str, settings: dict[str, int | float | str],
                     training_rows: int, _validation_rows: int) -> float:
    """A halving round's stated operations for one fit (`halving.run_halving`'s
    `fit_cost`), which its Training rows set."""
    return _fit_cost(found, model, settings, training_rows).operations


def _settings_loss(found: _SearchRows, model: str, choices: dict[str, str],
                   settings: dict[str, int | float | str], training: np.ndarray,
                   validation: np.ndarray
                   ) -> tuple[float, tuple[float, float]] | ScoreRefusal | None:
    """A halving candidate's Validation loss: `model` at `settings` with stage `choices`,
    put on `found.path_losses`, the search's path counting each loss asked for, measured or
    read, as a fit spent, as the halving charges it."""
    loss = _score_on_validation(found, model, choices, settings, training, validation)
    found.path_losses.append(loss[0] if isinstance(loss, tuple) else None)
    return loss
