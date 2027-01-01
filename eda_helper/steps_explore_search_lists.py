"""What a Target's search chooses from: what its moves offer a branch
(`steps_explore_search_moves`), each stage's options, the choices the Run file pins, and the
shorter lists of its next cycle.
"""

from __future__ import annotations

from dataclasses import replace

from . import search
from .clean_dataset import TRAINING, VALIDATION
from .moves import (
    FLAGS_TOGETHER_STAGE, HALVING_STEP, MEDIAN_FLAGS_STAGE, PREDICTORS_STAGE,
    PREPARATION_STAGE, REFUSAL, STAGE_PINS, ZERO_FLAGS_STAGE, Move, Record, Start,
)
from .steps_explore_interactions import _without
from .steps_explore_model_rows import _part_positions_of
from .steps_explore_search_fits import _SearchLines, _SearchRows
from .steps_explore_search_neighbours import _reduced_refusal_of
from .suite_models import model_row


# Each stage `suite.pin` names by its key (`moves.STAGE_PINS` turned round).
PINNED_STAGES = {key: stage for stage, key in STAGE_PINS.items()}
# Why a stage whose options rest on the dataset's columns has none here.
NOTHING_TO_TRY = {
    ZERO_FLAGS_STAGE: "No number column of the dataset has enough zeros among other values "
                      "for a flag that would tell a model something new.",
    MEDIAN_FLAGS_STAGE: "No number column of the dataset has enough Training rows on both "
                        "sides of its median for a flag that would tell a model something new.",
    FLAGS_TOGETHER_STAGE: "No two or three yes/no columns, or numbers cut in two, were found "
                          "to count only together. They are looked for only where the Target "
                          "is a number or yes/no.",
    PREPARATION_STAGE: "No number column of the dataset is skewed in a way a power would "
                       "straighten."}


def _search_rows_of(tried_moves: tuple[Move, ...], start: Start, plain: dict[str, str]
                    ) -> tuple[_SearchRows, list[str]]:
    """What the search of a branch reads: each of the `tried_moves`' offers from `start`, in
    order, each made from the rows and lists the ones before it left, and the options of each
    stage; with a warning for each pinned choice it can't fit. What a move saves of its offer
    goes in `setup["search"]`, for the later steps and the Report, and what it couldn't make in
    the search's record."""
    offers, record = {}, Record()
    for move in tried_moves:
        offer = move.offer(start)
        if offer is None:
            continue
        for option, why in offer.refused:
            record.add(REFUSAL, move.name, "", option, reason=why)
        if offer.options:
            offers[move.name] = offer
        start.setup["search"].update(offer.saved)
        start = replace(start, rows=start.rows if offer.rows is None else offer.rows,
                        **offer.made)
    pinnable = {name: list(offer.options) for name, offer in offers.items()}
    # A pin may name a list by any of its names, and one no stand-in tries.
    pinnable[PREDICTORS_STAGE] = list(start.lists)
    options = _tried_options_of(tried_moves, pinnable | {
        PREDICTORS_STAGE: list(offers[PREDICTORS_STAGE].options)})
    found = _SearchRows(
        **vars(start), tried_moves=tried_moves, offers=offers, plain=plain, options=options,
        record=record, lines=_search_lines_of(start.rows.target, options), pin={},
        training=_part_positions_of(start.rows, TRAINING),
        validation=_part_positions_of(start.rows, VALIDATION))
    pin, warnings = _pinned_choices_of(found, start.inputs.run_file["suite"]["pin"], pinnable)
    return replace(found, pin=pin), warnings


def _tried_options_of(tried_moves: tuple[Move, ...], options: dict[str, list[str]]
                      ) -> dict[str, list[str]]:
    """Those of the `options` the stand-ins try, by move, in the moves' order: one option alone
    is no choice, and a move tried `by_model` is no stand-in's."""
    return {move.name: options[move.name] for move in tried_moves
            if not move.by_model and len(options.get(move.name, ())) > 1}


def _search_lines_of(target: str, options: dict[str, list[str]]) -> _SearchLines:
    """The lines of a search of `target` whose stand-ins try the stages in `options`."""
    return _SearchLines(target=target, parts=[*options, HALVING_STEP])


def _pinned_choices_of(found: _SearchRows, pin: dict[str, dict[str, object]],
                       options: dict[str, list[str]]
                       ) -> tuple[dict[str, dict[str, str]], list[str]]:
    """Each pinned model's choices by the stage each `suite.pin` key names, and a warning for
    each pinned choice this search can't fit, which leaves the plain fit's: one outside the
    stage's `options` here, a Predictor list the search has none of or kNN can't reduce, with
    why, or a reduction or encoding, which no stage fits yet."""
    pins = {}
    warnings = []
    plain = found.plain
    for model, choices in pin.items():
        pins[model] = {}
        for key, value in choices.items():
            stage = PINNED_STAGES.get(key)
            if stage in plain and str(value) in {plain[stage], *options.get(stage, [])}:
                pins[model][stage] = str(value)
        # The rest come second: whether kNN has a reduced list depends on its other choices.
        for key, value in choices.items():
            stage = PINNED_STAGES.get(key)
            if stage in pins[model]:
                continue
            why = _missing_reason_of(found, stage, value, pins[model])
            if value == search.REDUCED_LIST and not why:
                pins[model][stage] = value
            elif str(value) != "none":
                warning = (f"{model_row(model).title} is pinned to {value} at "
                           f"{(stage or key).replace('_', ' ')}, which this run's search "
                           "can't fit, so it keeps the plain fit's choice there.")
                warnings.append(f"{warning} {why}".rstrip())
    return pins, warnings


def _missing_reason_of(found: _SearchRows, stage: str | None, value: object,
                       choices: dict[str, str]) -> str:
    """Why the search has no Predictor list, flags or preparation `value` for a model
    pinned to it and to its other stage `choices`, as a sentence; "" where it has one or `stage`
    picks neither."""
    if stage in NOTHING_TO_TRY:
        refused = [entry.reason for entry in found.record.entries
                   if entry.kind == REFUSAL and entry.step == stage]
        return " ".join([NOTHING_TO_TRY[stage], *refused])
    if stage != search.PREDICTORS_STAGE:
        return ""
    if value == search.REDUCED_LIST:
        refusal = _reduced_refusal_of(found, choices)
        return "" if refusal is None else refusal.reason
    return found.missing_lists.get(value, "")


def _shortened(found: _SearchRows, removed: set[str]) -> _SearchRows:
    """What the next cycle reads: `found` with every Predictor `removed` out of its lists, and
    each interaction made from one out too. The losses measured so far are kept."""
    lists = {name: _without(listed, removed) for name, listed in found.lists.items()}
    emptied = {name: f"{name} isn't tried again: the search removed every Predictor in it."
               for name, listed in lists.items() if not listed}
    lists = {name: listed for name, listed in lists.items() if listed}
    # An interaction's columns are all made from the same Predictors.
    interactions = [names for names in found.interactions
                    if not removed.intersection(found.interaction_sources[names[0]])]
    shorter = replace(found, lists=lists, interactions=interactions)
    options = _tried_options_of(found.tried_moves, {
        move.name: move.options_left(shorter, found.options.get(move.name, ()))
        for move in found.tried_moves})
    # A model pinned to a list with nothing left reads the full one.
    pin = {}
    for model, choices in found.pin.items():
        pin[model] = dict(choices)
        if choices.get(search.PREDICTORS_STAGE) in emptied:
            del pin[model][search.PREDICTORS_STAGE]
    return replace(
        shorter, missing_lists=found.missing_lists | emptied, options=options, pin=pin,
        record=Record(cycle=found.record.cycle + 1),
        lines=_search_lines_of(found.rows.target, options), current={}, best_fits={},
        entered={}, skipped=[], memory_notes=[], fits_to_compare={}, component_counts={})
