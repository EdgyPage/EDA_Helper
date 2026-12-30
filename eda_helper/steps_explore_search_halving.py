"""The search's successive halving over each model's settings: the rows each round offers, what
each fit costs, and the kernel SVM's memory limit.
"""

from __future__ import annotations

from collections.abc import Iterator
from functools import partial
from itertools import chain

import numpy as np

from . import search
from .clean_dataset import CONFIRMATION, PARTS
from .costs import StatedCost, model_cost_of
from .fit_numbers import fits_asked_for
from .halving import (
    FIT_MEMORY_LIMIT, HALVING_SEED, RUNG_TRAINING_ROWS, HalvingCandidate, round_charges,
    round_samples, run_halving, search_candidates_of,
)
from .moves import CLASS_BALANCE_STAGE, FIT, HALVING_STEP
from .records import SearchCandidate, StepInputs
from .run_file import SETTINGS
from .steps_explore_search_fits import (
    _NotFitted, _SearchRows, _score_on_validation, _settings_text,
)
from .steps_explore_search_neighbours import _without_refused_neighbours
from .suite_models import CHANCE_TYPES, KERNEL_SVM, ScoreRefusal
from .text import number_text
from .wording import count_of, joined_as_list


def _halve(inputs: StepInputs, found: _SearchRows,
           choices: dict[str, dict[str, str]]) -> list[SearchCandidate]:
    """Successive halving over the settings of each model the stages gave `choices`, as many
    as the `suite.budget` buys (`search.candidates_bought`). The kernel SVM's settings stay
    within the memory limit, and `found.memory_notes` says what that left out. kNN is checked
    first (`_neighbour_check_of`), and one refused is never tried. Counts every
    attempt for the path and returns eligible scores."""
    found.fits_to_compare.clear()
    bought = search.candidates_bought(
        inputs.run_file["suite"]["budget"],
        sum(len(options) for options in found.options.values()),
        sum(round_charges(len(found.training), len(found.validation))), len(choices))
    samples = None
    kernel_rows = len(found.training)
    kernel_first_rows = None
    if KERNEL_SVM in choices:
        balance = (found.plain | choices[KERNEL_SVM]).get(CLASS_BALANCE_STAGE, "none")
        kernel_rows = found.balanced_rows(found.training, balance)
        if found.rows.target_type in CHANCE_TYPES:
            kernel_first_rows, samples = _kernel_rounds(found, balance)
    memory_limited = set()
    planned = search_candidates_of(
        list(choices), choices, stated_cost=partial(_fit_cost, found), bought=bought,
        first_rows=min(len(found.training), RUNG_TRAINING_ROWS[0]), kernel_rows=kernel_rows,
        kernel_first_rows=kernel_first_rows, memory_limited=memory_limited)
    if KERNEL_SVM in memory_limited:
        found.memory_notes.append(_memory_limit_sentence(found, planned, kernel_rows))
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
            allowance=most * len(RUNG_TRAINING_ROWS), units=found.rows.units,
            seed=HALVING_SEED, entered=found.entered, samples=samples)


def _kernel_rounds(found: _SearchRows, balance: str
                   ) -> tuple[int, Iterator[tuple[np.ndarray, np.ndarray]]]:
    """Count the first usable round's Training rows after class balance. Hand the same
    samples on to halving, preserving skipped rounds and drawing later ones on demand."""
    samples = round_samples(found.training, found.validation, found.rows.units, HALVING_SEED)
    prefix = []
    count = 0
    for training, validation in samples:
        prefix.append((training, validation))
        if len(training) and len(validation):
            count = found.balanced_rows(training, balance)
            break
    return count, chain(iter(prefix), samples)


def _memory_limit_sentence(found: _SearchRows, planned: list[HalvingCandidate],
                           training_rows: int) -> str:
    """What the memory limit left out of the kernel SVM's draw, where it left any out and the
    last round offers `training_rows`, counting those class balancing adds."""
    limit = f"{number_text(FIT_MEMORY_LIMIT / 2**30)} GB of memory"
    if not any(candidate.model == KERNEL_SVM for candidate in planned):
        return (f"The search tried no settings of {KERNEL_SVM}, because even its smallest fit "
                f"is estimated to need more than {limit}. Its plain fit has no such limit, "
                "so it is still made.")
    # The stated memory grows with the rows read times the components alone.
    one_cell_cost = _fit_cost(found, KERNEL_SVM, {"rows": 1, "components": 1}, training_rows)
    most_cells = int(FIT_MEMORY_LIMIT // one_cell_cost.memory_bytes)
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
    put in the search's record, whose path counts each loss asked for, measured or read, as a
    fit spent, as the halving charges it."""
    with fits_asked_for() as asked:
        loss = _score_on_validation(found, model, choices, settings, training, validation)
    score, interval = loss if isinstance(loss, tuple) else (None, None)
    refusal = loss.reason if isinstance(loss, ScoreRefusal) else ""
    found.record.add(FIT, HALVING_STEP, model, _settings_text(settings), score=score,
                     interval=interval, number=asked.last, reason=refusal)
    # The halving drops a candidate whose scoring was refused, and passes over one not fitted.
    return None if isinstance(loss, _NotFitted) else loss
