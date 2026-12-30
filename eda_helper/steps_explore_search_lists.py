"""What a Target's search chooses from: its Predictor lists, with why it has none of the
others, each stage's options, the choices the Run file pins, and the shorter lists of its
next cycle.
"""

from __future__ import annotations

from collections.abc import Container
from dataclasses import asdict, replace
from itertools import chain

import numpy as np
import pandas as pd

from . import screens, search
from .artifacts import artifact_id_of, artifact_of
from .augmentation import OVERSAMPLING
from .branch import Branch
from .clean_dataset import TRAINING, VALIDATION
from .interactions import saved_interaction_of
from .links import NUMBER_SUMMARIES, SUMMARY_LISTS
from .run_log.lineage import decision_in, stands
from .model_cards import with_interaction_columns
from .records import ArtifactData, Proposal, StepInputs
from .run_plan import SCREEN_METHODS, has_rare_class, interaction_options_of
from .steps_explore import _opened_columns, _profile_of
from .steps_explore_interactions import _without
from .steps_explore_model_rows import _part_positions_of, _saved_feature_names
from .steps_explore_search_fits import (
    CLASS_BALANCE, HALVING_PART, _SearchLines, _SearchRows, _with_duplicates_grouped,
)
from .steps_explore_search_neighbours import _reduced_refusal_of
from .suite_models import (
    NUMBER_TYPES, ModelRows, fit_with_warnings, model_row, with_numbers_beside,
)
from .suite_transforms import straightening_power_of
from .text import number_text


# Each stage `suite.pin` names by its key (`search.STAGE_PINS` turned round).
PINNED_STAGES = {key: stage for stage, key in search.STAGE_PINS.items()}
GRID_STEP = "predictors_against_targets"
# What the screens' lists changed, as the stage's table and the Model cards say it.
SCREENS_CHANGE = (
    "New in version 0.5, the search also tries the Predictors kept by four screens, each list "
    "after VIF pruning: grid (the one-Predictor tests), mutual_information (each Predictor's "
    "mutual information with the Target), relief (ReliefF) and stability (stability "
    "selection).")
# The four screens' lists, by the name each is given at the predictors stage.
SCREEN_LISTS = tuple(SCREEN_METHODS)
# What the lists of `links.SUMMARY_LISTS` changed, said as the screens' lists are.
SUMMARIES_CHANGE = (
    "New in version 0.6, where a linked dataset has several rows to read for one row of the "
    "Target's, the search also tries lists that hold every Predictor and a summary of those "
    "rows, each kind of summary a list of its own.")


def _search_rows_of(inputs: StepInputs, branch: Branch, rows: ModelRows,
                    setup: dict[str, object],
                    proposals: list[Proposal], columns: dict[str, pd.Series],
                    plain: dict[str, str], *, listed_by_pins: list[str | None] | None,
                    blanket_source: ArtifactData | None) -> tuple[_SearchRows, list[str]]:
    """What the search of `branch` reads for the Target of `rows`: the interactions the screen
    kept that no Decision rejected, each added to the rows as a Predictor unless accepted and
    there already, and each stage's options; with a warning for each pinned choice it can't
    fit. `setup` keeps why any interaction can't be added, for the Report. Every Predictor
    screen runs, or, where every model is pinned and so no stage tries their lists, only those
    among `listed_by_pins`, the lists the pins name. `blanket_source` is the Run plan's Markov
    blanket of the Target (`_blanket_list_of`)."""
    items = _interactions_to_search(inputs.run_file, setup, proposals)
    added = with_interaction_columns(rows, columns, items)
    rows, interactions = added.rows, added.made
    sources = {}
    for names, item in zip(interactions, added.items, strict=True):
        sources.update(dict.fromkeys(names, list(item["columns"])))
    setup["search"]["interactions"] = added.items
    if added.refusals:
        setup["search"]["interactions_left_out"] = added.refusals
    if sources:
        setup["search"]["interaction_sources"] = sources
    features = frozenset(_saved_feature_names(setup["features"]))
    lists = _predictor_lists_of(rows)
    screens_to_run = set(SCREEN_LISTS)
    if listed_by_pins is not None:
        screens_to_run.intersection_update(listed_by_pins)
    screened, screen_notes = {}, []
    if screens_to_run:
        screened, screen_notes = _screen_lists_of(inputs, rows, screens_to_run)
        lists |= {name: list(screen.pruned) for name, screen in screened.items()
                  if screen.pruned}
    rows, summary_lists = _add_summary_lists(inputs, branch, rows, setup)
    lists |= summary_lists
    options = _list_options_of(lists, features, interactions)
    if CLASS_BALANCE in plain and _has_rare_class(rows):
        options[CLASS_BALANCE] = ["none", *(method for method in OVERSAMPLING
                                            if method in inputs.run_file["suite"]["add"])]
    missing_lists = _missing_lists_of(inputs, rows, lists, screens_to_run)
    if any(choices.get("predictors") == search.PINNED_LIST
           for choices in inputs.run_file["suite"]["pin"].values()):
        listed, why = _blanket_list_of(blanket_source, rows)
        if listed:
            lists[search.PINNED_LIST] = listed
        else:
            missing_lists[search.PINNED_LIST] = why
    powers = _powers_of(rows, features | set(setup.get("interaction_names", [])))
    pinnable = _pinnable_of(options, lists, powers)
    options = {stage: listed for stage, listed in options.items() if len(listed) > 1}
    found = _SearchRows(
        rows=rows, plain=plain, options=options, lines=_search_lines_of(rows.target, options),
        screened=screened, interaction_sources=sources,
        features=features, interactions=interactions, lists=lists,
        missing_lists=missing_lists, powers=powers,
        screen_notes=screen_notes, pin={},
        training=_part_positions_of(rows, TRAINING),
        validation=_part_positions_of(rows, VALIDATION))
    pin, warnings = _pinned_choices_of(found, inputs.run_file["suite"]["pin"], pinnable)
    return replace(found, pin=pin), warnings


def _pinnable_of(options: dict[str, list[str]], lists: Container[str],
                 powers: dict[str, dict[str, object]]) -> dict[str, list[str]]:
    """What a pin may choose at each stage beside the plain fit's choice: a list by any of its
    names, and the skewed columns straightened where `powers` holds any. No stand-in tries a
    preparation, so the stages' own `options` have none."""
    return options | {search.PREDICTORS_STAGE: list(lists),
                      search.PREPARATION_STAGE: [search.STRAIGHTENED] if powers else []}


def _powers_of(rows: ModelRows, made: Container[str]) -> dict[str, dict[str, object]]:
    """The power that straightens each skewed number column among the Predictors offered,
    learned on the Training rows alone. Only a column of the dataset has one, never one of
    `made`, those explore made."""
    training = _part_positions_of(rows, TRAINING)
    powers = {}
    for name in rows.predictor_sets[search.EVERY_PREDICTOR]:
        if name in made or name in rows.levels:
            continue
        power = straightening_power_of(
            np.asarray(rows.predictors[name][training], dtype=np.float64), rows.seed)
        if power is not None:
            powers[name] = power
    return powers


def list_changes_text(lists: Container[str]) -> str:
    """What a version changed in which Predictor lists are tried, of those among `lists`, each
    sentence with a space before it."""
    changes = ""
    for names, change in ((SCREEN_LISTS, SCREENS_CHANGE), (SUMMARY_LISTS, SUMMARIES_CHANGE)):
        if any(name in lists for name in names):
            changes = f"{changes} {change}"
    return changes


def _add_summary_lists(inputs: StepInputs, branch: Branch, rows: ModelRows,
                       setup: dict[str, object]) -> tuple[ModelRows, dict[str, list[str]]]:
    """Add to `rows` each summary of a linked dataset's rows that the read step made for the
    Target and `branch` may read. Return them with the lists of `links.SUMMARY_LISTS` that read
    them, each beside every Predictor. One with fewer than two values on the Training rows the
    models read tells a model nothing, so it isn't added. A Target row that reads no row has
    the Training median in place of a missing summary. `setup` keeps the columns added, for the
    later steps."""
    profile = _profile_of(inputs.earlier, rows.target)
    summary_lists = {listed: branch.readable_of(named)
                     for listed, named in profile.get("summary_lists", {}).items()}
    names = list(chain.from_iterable(summary_lists.values()))
    if not names:
        return rows, {}
    columns = _opened_columns(inputs.study_folder, profile, names)
    training = _part_positions_of(rows, TRAINING)
    varying = [name for name in names if columns[name].iloc[training].nunique() > 1]
    setup["search"]["summaries"] = varying
    rows, added = with_numbers_beside(rows, columns, varying)
    lists = {}
    for listed, named in summary_lists.items():
        beside = []
        for name in named:
            beside += added.get(name, [])
        if beside:
            lists[listed] = [*rows.predictor_sets["full"], *beside]
    return rows, lists


def _interactions_to_search(run_file: dict[str, object], setup: dict[str, object],
                            proposals: list[Proposal]) -> list[dict[str, object]]:
    """The interactions among `proposals` that no Decision rejected, as Run file
    combinations, less those the models with interactions read already (`setup`'s)."""
    read_already = {item["name"] for item in setup.get("interactions", [])}
    items = []
    for proposal in proposals:
        if (not proposal.id.startswith("interaction:")
                or proposal.change["name"] in read_already):
            continue
        decision = decision_in(run_file["decisions"], proposal.id)
        if decision is None or stands(decision):
            items.append(saved_interaction_of(asdict(proposal)))
    return items


def _list_options_of(lists: dict[str, list[str]], features: frozenset[str],
                     interactions: list[list[str]]) -> dict[str, list[str]]:
    """The options of each stage that chooses Predictors, from the `lists` it has, the rote
    `features` among them and the `interactions`."""
    offered = set(lists[search.EVERY_PREDICTOR])
    # Rote features "off" is offered where a Predictor is left without them.
    has_both = bool(offered & features) and bool(offered - features)
    return {"rote_features": ["off", "on"] if has_both else [],
            "interactions": interaction_options_of(len(interactions)),
            search.PREDICTORS_STAGE: list(_with_duplicates_grouped(lists))}


def _search_lines_of(target: str, options: dict[str, list[str]]) -> _SearchLines:
    """The lines of a search of `target` that tries the stages in `options`."""
    parts = [*(stage for stage in search.STAGES if stage in options), HALVING_PART]
    return _SearchLines(target=target, parts=parts)


def _predictor_lists_of(rows: ModelRows) -> dict[str, list[str]]:
    """The Predictor lists the search has without a screen, by name: every Predictor offered,
    those the pruning Decisions keep, where they drop any, and those elastic net keeps, where
    it keeps any."""
    lists = {search.EVERY_PREDICTOR: rows.predictor_sets["full"],
             "pruned": rows.predictor_sets.get("pruned", []),
             "elastic_net": _elastic_net_list_of(rows)}
    return {name: listed for name, listed in lists.items() if listed}


def _missing_lists_of(inputs: StepInputs, rows: ModelRows, lists: dict[str, list[str]],
                      screens_run: set[str]) -> dict[str, str]:
    """Why each Predictor list that isn't among `lists` isn't, by its name, as a sentence: of
    the screens, only those among `screens_run`, and of the summaries, only those pinned."""
    missing = {
        "pruned": "pruned isn't tried: no accepted pruning Decision drops a Predictor.",
        "elastic_net": "elastic_net has no list: the elastic net kept no Predictors or "
                       "couldn't be fitted."}
    if rows.target_type not in NUMBER_TYPES:
        missing["elastic_net"] = ("elastic_net didn't run: an elastic net fits only a number "
                                  "Target here.")
    missing |= {name: f"{name} kept no Predictors." for name in SCREEN_LISTS
                if name in screens_run}
    # Few Targets have a summary to add, so only a pin to one asks why there is none.
    pinned = {choices.get("predictors") for choices in inputs.run_file["suite"]["pin"].values()}
    missing |= {name: _no_summary_text(name) for name in SUMMARY_LISTS if name in pinned}
    if "grid" in missing and _grid_ranking_of(inputs, rows.target) is None:
        missing["grid"] = ("grid didn't run: this run holds no one-Predictor tests of the "
                           "Target from the test grid.")
    return {name: why for name, why in missing.items() if name not in lists}


def _no_summary_text(listed: str) -> str:
    """Why the Target has no list `listed`, one of `links.SUMMARY_LISTS`, as a sentence."""
    column = f"a {listed} column"
    if listed in NUMBER_SUMMARIES:
        column = f"the {listed} of a number column"
    return (f"{listed} has no list: no linked dataset gives this Target {column} whose "
            "values differ between rows. One is made only where a Training row has several "
            "linked rows to read. Take the pin out, or name another list.")


def _blanket_list_of(source: ArtifactData | None, rows: ModelRows) -> tuple[list[str], str]:
    """The Predictors offered that are in the Markov blanket the Run plan found on Training
    for the Target of `rows` (`source`, None where the plan holds none), and, where there are
    none, why, as a sentence."""
    if source is None:
        return [], "This run's Run plan holds no Markov blanket for the Target."
    if source.data["why_not_searched"]:
        return [], source.data["why_not_searched"]
    found = set(source.data["selected_predictors"])
    return ([name for name in rows.predictor_sets["full"] if name in found],
            "The Target's Markov blanket holds none of the Predictors offered.")


def _screen_lists_of(inputs: StepInputs, rows: ModelRows, screens_to_run: set[str]
                     ) -> tuple[dict[str, screens.Screen], list[str]]:
    """What each Predictor screen among `screens_to_run` found, by its name (its `pruned` is
    the search's list), and what to know of how stability selection ran: the sample it read,
    and its fits that didn't converge."""
    found = {}
    ranking = _grid_ranking_of(inputs, rows.target)
    if "grid" in screens_to_run and ranking is not None:
        found["grid"] = screens.grid(rows, ranking)
    if "mutual_information" in screens_to_run:
        found["mutual_information"] = screens.mutual_information(rows)
    if "relief" in screens_to_run:
        found["relief"] = screens.relief(rows)
    notes = []
    if "stability" in screens_to_run:
        found["stability"] = screens.stability(rows)
        notes = _stability_notes_of(rows, found["stability"])
    return found, notes


def _stability_notes_of(rows: ModelRows, stability: screens.Screen) -> list[str]:
    """What to know of how stability selection ran: the sample it read, where it read one,
    and its fits that didn't converge, where any didn't."""
    notes = []
    training_rows = len(_part_positions_of(rows, TRAINING))
    if training_rows > screens.STABILITY_ROWS:
        notes.append(f"Stability selection read a random sample of "
                     f"{number_text(screens.STABILITY_ROWS)} of the "
                     f"{number_text(training_rows)} Training rows (seed {rows.seed}).")
    if stability.unconverged_fits:
        outcomes = len(rows.classes) if len(rows.classes) > 2 else 1
        fits = 2 * screens.HALF_PAIRS * screens.PENALTIES * outcomes
        found = "what it kept" if stability.pruned else "that it kept nothing"
        notes.append(f"Of stability selection's {number_text(fits)} fits, "
                     f"{number_text(stability.unconverged_fits)} reached their limit of "
                     f"{number_text(screens.MOST_ITERATIONS)} iterations before they "
                     "converged. Their choices of Predictors count as they stood, so "
                     f"{found} is less certain.")
    return notes


def _grid_ranking_of(inputs: StepInputs, target: str) -> pd.DataFrame | None:
    """The test grid's adjusted p-value for each Predictor of `target`, those a declared
    hypothesis names from their own table; None where the grid's result isn't there."""
    tested = inputs.earlier.get(GRID_STEP)
    if tested is None:
        return None
    ranked_id = artifact_id_of("table:tests-ranked", target)
    tables = [artifact_of(tested, table_id, missing_ok=True)
              for table_id in (ranked_id, artifact_id_of(ranked_id, "declared"))]
    rankings = [table.data[["predictor", "adjusted p-value"]] for table in tables
                if table is not None]
    if not rankings:
        return None
    return pd.concat(rankings, ignore_index=True)


def _elastic_net_list_of(rows: ModelRows) -> list[str]:
    """The Predictors elastic net keeps from every one offered, those with a term it doesn't
    set to 0; none where it doesn't fit this Target or keeps none."""
    if rows.target_type not in NUMBER_TYPES:
        return []
    fit, _ = fit_with_warnings(model_row("elastic_net"), rows, "full")
    if fit is None:
        return []
    table = fit.coefficients
    kept = set(table.loc[(table["term"] != "constant") & (table["coefficient"] != 0), "term"])
    # A category's terms are named "<column>=<level>".
    kept |= {term.partition("=")[0] for term in kept}
    return [name for name in rows.predictor_sets["full"] if name in kept]


def _has_rare_class(rows: ModelRows) -> bool:
    """Whether the Training part's smallest class is under `augmentation.RARE_CLASS_SHARE` of
    its rows."""
    training = rows.values[_part_positions_of(rows, TRAINING)]
    counts = np.bincount(training.astype(int), minlength=len(rows.classes))
    return has_rare_class(counts)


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
    """Why the search has no Predictor list or preparation `value` for a model pinned to it and
    to its other stage `choices`, as a sentence; "" where it has one or `stage` picks
    neither."""
    if stage == search.PREPARATION_STAGE:
        return "No number column of the dataset is skewed in a way a power would straighten."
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
    stage_lists = {name: listed for name, listed in lists.items() if name != search.PINNED_LIST}
    options = found.options | _list_options_of(stage_lists, found.features, interactions)
    options = {stage: listed for stage, listed in options.items() if len(listed) > 1}
    # A model pinned to a list with nothing left reads the full one.
    pin = {}
    for model, choices in found.pin.items():
        pin[model] = dict(choices)
        if choices.get(search.PREDICTORS_STAGE) in emptied:
            del pin[model][search.PREDICTORS_STAGE]
    return replace(
        found, lists=lists, missing_lists=found.missing_lists | emptied,
        interactions=interactions, options=options, pin=pin, cycle=found.cycle + 1,
        lines=_search_lines_of(found.rows.target, options), current={}, best_fits={},
        path_losses=[], entered={}, skipped=[], memory_notes=[], fits_to_compare={},
        component_counts={}, stages=[])
