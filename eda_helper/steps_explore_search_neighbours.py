"""What the search does for kNN alone: the Predictor lists it compares by its own scores,
its reduced list and why it may have none, and the check that can refuse it.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from . import search
from .fit_numbers import reuse_number
from .halving import HalvingCandidate
from .moves import NEIGHBOUR_CHECK_STEP, REFUSAL
from .records import StepInputs
from .reduction import NEIGHBOUR_COLUMNS_AS_IS, exceeds_neighbour_memory, fit_neighbour_space
from .steps_explore import SEED
from .steps_explore_search_fits import (
    _SearchRows, _fit_key, _fitted_choice, _stand_in_settings,
)
from .steps_explore_search_gate import _shuffle_check_of
from .suite_models import (
    FittedModel, _neighbour_columns_of, _terms_of, straightened_rows_of,
)
from .target_gate import TargetGate
from .text import number_text


def _neighbour_lists_of(found: _SearchRows, choices: dict[str, str]) -> list[str]:
    """The Predictor lists kNN compares by its own scores at its stage `choices`: every
    Predictor, each other list the predictors stage offers that reads different ones, and, where
    the full design is wide, that design's principal components. A design too wide to reduce
    keeps the others, which `found.skipped` and the search's record say."""
    lists = {}
    for option in dict.fromkeys([search.EVERY_PREDICTOR,
                                 *found.options.get(search.PREDICTORS_STAGE, [])]):
        listed = found.listed(choices | {search.PREDICTORS_STAGE: option})
        if listed not in lists.values():
            lists[option] = listed
    refusal = _reduced_refusal_of(found, choices)
    if refusal is None:
        return [*lists, search.REDUCED_LIST]
    if refusal.is_too_wide:
        found.record.add(REFUSAL, NEIGHBOUR_CHECK_STEP, search.NEIGHBOUR_MODEL,
                         search.REDUCED_LIST, reason=refusal.reason)
        found.skipped.append(
            "The search didn't try k-nearest neighbours' reduced list, its principal "
            f"components. {refusal.reason} The model is still fitted on its other Predictor "
            "lists.")
    return list(lists)


@dataclass(frozen=True, kw_only=True)
class _ReducedRefusal:
    """Why kNN has no reduced list: the `reason`, as a sentence, and whether its design
    `is_too_wide` to reduce, not too narrow to need it."""

    reason: str
    is_too_wide: bool


def _reduced_refusal_of(found: _SearchRows, choices: dict[str, str]) -> _ReducedRefusal | None:
    """Why kNN has no reduced list at its other stage `choices`, or None where it has one."""
    listed = found.listed(choices | {search.PREDICTORS_STAGE: search.REDUCED_LIST})
    columns = len(_terms_of(found.rows, listed)) - 1
    if columns <= NEIGHBOUR_COLUMNS_AS_IS:
        return _ReducedRefusal(is_too_wide=False, reason=(
            f"Its Predictors make {number_text(columns)} columns here, and "
            f"{NEIGHBOUR_COLUMNS_AS_IS} or fewer are read as they are, not reduced."))
    if exceeds_neighbour_memory(columns):
        return _ReducedRefusal(is_too_wide=True, reason=(
            f"Working out the principal components of its {number_text(columns)} columns "
            "would pass the fit memory limit."))
    return None


def _neighbour_check_of(inputs: StepInputs, found: _SearchRows, choices: dict[str, str]
                        ) -> TargetGate:
    """kNN's check on the space it would read at its stage `choices`: every column of its
    Predictor list, or their principal components, the skewed ones straightened first where it
    chose that."""
    predictors = found.listed(choices)
    rows = straightened_rows_of(found.rows, found.straightening_powers(choices))

    def designs(training: np.ndarray, validation: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        columns = _neighbour_columns_of(rows, predictors,
                                        np.concatenate([training, validation]))
        # `columns` holds the Training rows first, then the Validation rows.
        in_training = np.arange(len(training))
        in_validation = len(training) + np.arange(len(validation))
        space = fit_neighbour_space(columns, in_training, seed=SEED,
                                    reduce=search.reads_reduced(choices))
        return (space.transform(columns, in_training).to_numpy(),
                space.transform(columns, in_validation).to_numpy())
    check = _shuffle_check_of(inputs, found.rows, designs, neighbours_alone=True,
                              reads_components=search.reads_reduced(choices))
    return replace(check, predictor_list=(found.plain | choices)[search.PREDICTORS_STAGE])


def _without_refused_neighbours(inputs: StepInputs, found: _SearchRows,
                                choices: dict[str, dict[str, str]],
                                planned: list[HalvingCandidate]) -> list[HalvingCandidate]:
    """The `planned` candidates, without kNN's where its check at its stage `choices` refuses
    it, which `found.neighbour_refusals` and the search's record then say. Where `suite.rounds`
    is "off", nothing is checked before the search."""
    if inputs.run_file["suite"]["rounds"] == "off":
        return planned
    check = _neighbour_check_of(inputs, found, choices[search.NEIGHBOUR_MODEL])
    if not check.failed:
        return planned
    found.neighbour_refusals.append(check.neighbour_refusal)
    found.record.add(REFUSAL, NEIGHBOUR_CHECK_STEP, search.NEIGHBOUR_MODEL, "",
                     reason=check.neighbour_refusal)
    return [candidate for candidate in planned if candidate.model != search.NEIGHBOUR_MODEL]


def _add_neighbour_refusals(setup: dict[str, object], found: _SearchRows,
                            plain: list[FittedModel]) -> None:
    """Refuse kNN's `plain` fits too, in `setup`, where the search refused kNN."""
    for refusal in found.neighbour_refusals:
        setup["refusals"] = {fit.name: refusal for fit in plain
                             if fit.row == search.NEIGHBOUR_MODEL}


def _component_count_of(found: _SearchRows, choices: dict[str, str]) -> int | None:
    """How many principal components kNN's reduced list had in its stage fit at `choices`. A
    stage read back from its Checkpoint keeps no fit, so only then is it made again."""
    settings = _stand_in_settings(search.NEIGHBOUR_MODEL)
    training = search.stage_rows_of(found.training, SEED)
    key = _fit_key(found, search.NEIGHBOUR_MODEL, choices, settings, training,
                   found.validation)
    if key in found.component_counts:
        return found.component_counts[key]
    with reuse_number(found.numbers.get(key)):
        fit, _ = _fitted_choice(found, search.NEIGHBOUR_MODEL, "search", choices, settings,
                                training)
    return None if fit is None else fit.neighbour_space.kept_components
