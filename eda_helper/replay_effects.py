"""The steps of a Replay script of effects, kept here as ordinary code so they can be read and
tested. `replay_script.write_script` copies those a script needs into its functions file, as it
copies those of `replay_functions`, with all they read in turn: the Unit table, each model and
each test are made by the Toolbox's own functions, letter for letter. Nothing in the Toolbox
calls these functions to make a result.

A script is given what the graphs say, and never the graphs: which Nodes there are, in what
order, and what each estimate holds fixed. It hands these on from step to step:

- `nodes`, the Nodes and the rows read of each so far (`NodesRead`);
- `units`, one row for each Unit (`UnitTables`);
- `made`, the estimates worked out so far (`EstimatesMade`).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd
from scipy import stats

from .clean_dataset import PART_COLUMN
from .effects_models import (EVERY_UNIT, EffectDependence, NodeEffect, _check_can_depend,
                             _Clusters, _contrasts_of, _dependence_fit_of, _furthest_apart,
                             _group_effects_of, _groups_of, _joint_test_of, _model_of,
                             _node_effect_of, _pair_key, _target_values_of,
                             _with_adjusted_p_values, _with_finds_marked, _Wording,
                             change_from_earlier_of, difference_from_earlier_of)
from .graph import AdjustmentSet, CausalGraph, event_columns_among
from .intervals import interval_ends_of
from .links import cutoff_bounds_of
from .refusals import Refused
from .steps_effects import _events_of_columns, _node_events_from, _segments_of
from .suite_transforms import is_yes_no
from .units import NodeEvents, unit_table_of

# The two groups of parts a script makes estimates on: Training with Validation, and
# Confirmation, by the codes a row's part has.
EARLIER, CONFIRMED = "earlier", "confirmation"
PARTS_OF = {EARLIER: (0, 1), CONFIRMED: (2,)}


@dataclass(frozen=True, kw_only=True)
class NodesRead:
    """The Nodes in time order (`order`), the arrows that say when a Node read by day is read
    (`edges`), the rows read of each Node, a table for each dataset (`frames`), and how they are
    read, as `NodeEvents` names it (`read_as`)."""

    order: list[str]
    edges: list[tuple[str, str]]
    frames: dict[str, list[pd.DataFrame]]
    read_as: dict[str, dict[str, object]] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class UnitTables:
    """One row for each Unit in each group of parts of the Split (`tables`), which rows there
    each named Segment has (`segments`), and the column of what Units share at each Node read
    by day or row (`shared`)."""

    tables: dict[str, pd.DataFrame]
    segments: dict[str, dict[str, np.ndarray]]
    shared: dict[str, str]


@dataclass(frozen=True, kw_only=True)
class EstimatesMade:
    """What is worked out so far: by group of parts, the `effects` and the `dependences`; and,
    by its name, the second estimate of each question a graph raises (`second`)."""

    effects: dict[str, list[NodeEffect]]
    dependences: dict[str, list[EffectDependence]]
    second: dict[str, NodeEffect] = field(default_factory=dict)


# --- One row for each Unit --------------------------------------------------------------------


def list_nodes(*, nodes: list[str], arrows: list[list[str]]) -> NodesRead:
    """The Nodes in time order, the Target's last, and the arrows between them, with no row of
    any read yet."""
    return NodesRead(order=nodes, edges=[(cause, effect) for cause, effect in arrows],
                     frames={name: [] for name in nodes})


def add_node(nodes: NodesRead, columns: dict[str, pd.Series], split: dict[str, object], *,
             node: str, dataset: str, measures: list[str], unit_key: str | None,
             keys: list[str], time: str | None, start_and_end: list[str], known_at: str | None,
             known_no_earlier_than: str | None, never_changes: bool) -> None:
    """Add the rows of `columns` to those of `node`, which the columns `measures` measure: whose
    each is by `unit_key`, or by `keys` for a link of its own, or by its day with neither; when
    it happened by `time`; and when it was known by `known_at`."""
    from_events = event_columns_among(node, measures)
    needed = [*(name for name in measures if name not in from_events), *keys, *start_and_end]
    needed += [name for name in (unit_key, time) if name is not None and name in columns]
    rows = _events_of_columns(columns, list(dict.fromkeys(needed)), time_column=time,
                              known_at=known_at, no_earlier_than=known_no_earlier_than)
    add_rows_of(nodes, node, rows, split)
    # A Node's datasets are joined row by row, and the first says how they are read.
    nodes.read_as.setdefault(node, {
        "dataset": dataset, "columns": measures, "unit_key": unit_key, "link_keys": keys,
        "time_column": time, "start_and_end": start_and_end, "known_at": known_at,
        "known_no_earlier_than": known_no_earlier_than, "is_fixed": never_changes})


def add_target_node(nodes: NodesRead, columns: dict[str, pd.Series],
                    split: dict[str, object], *, node: str, target: str | None, unit_key: str,
                    keys: list[str], time: str | None, cutoff: str | None) -> None:
    """Add the rows of `columns` to those of `node`, the last one: the `target` (None where it
    is whether a Unit reached this Node at all), the Unit each is of, the columns `keys` that
    match it to the rows of other datasets, the `time` of its outcome, and an earlier
    `cutoff`."""
    needed = [name for name in (target, time, cutoff, unit_key) if name is not None]
    rows = _events_of_columns(columns, list(dict.fromkeys([*needed, *keys])), time_column=time,
                              known_at=None, no_earlier_than=None)
    add_rows_of(nodes, node, rows, split)
    nodes.read_as.setdefault(node, {"unit_key": unit_key, "time_column": time})


def add_rows_of(nodes: NodesRead, node: str, rows: dict[str, pd.Series | np.ndarray],
                split: dict[str, object]) -> None:
    """Add `rows` to those of `node`, each with its part of the Split, -1 where the Split left
    it out."""
    rows[PART_COLUMN] = np.where(split["left_out"], -1, split["part"])
    nodes.frames[node].append(pd.DataFrame(rows, copy=False))


def build_units(nodes: NodesRead, *, target: str | None, outcome_time: str | None,
                cutoff: str | None, follow_up_days: int | None, days_earlier: int,
                units_in_the_run: int, segment_columns: list[str]
                ) -> tuple[UnitTables, EstimatesMade]:
    """One row for each Unit, with what every Node held of it before its cutoff, by the
    Toolbox's own `unit_table_of`: the table for each group of parts, with the rows of each
    level of `segment_columns`; and an empty place for what is made from them."""
    events = []
    for name in nodes.order:
        frames = nodes.frames.pop(name)
        rows = frames[0] if len(frames) == 1 else pd.concat(frames, ignore_index=True)
        read_as = nodes.read_as[name]
        if name == nodes.order[-1]:
            last = NodeEvents(node=name, events=rows,
                              part_codes=rows.pop(PART_COLUMN).to_numpy(), **read_as)
            events.append(last)
        else:
            events.append(_node_events_from(rows, node=name, key_folders=[], **read_as))
    cutoffs = None
    if cutoff is not None:
        cutoffs = cutoff_bounds_of(last.events, outcome_time, cutoff)
    built = unit_table_of(events, nodes.edges, target_node=last.node,
                          targets=[] if target is None else [target],
                          outcome_time_column=outcome_time, follow_up_days=follow_up_days,
                          keyless_lag_days=days_earlier, cutoffs=cutoffs, cutoff_column=cutoff)
    count = len(built.table)
    compared = "as many as in the run"
    if count != units_in_the_run:
        compared = f"where the run had {units_in_the_run:,}"
    print(f"There are {count:,} Units, {compared}.")
    units = UnitTables(tables={}, segments={}, shared=built.day_columns)
    for parts, codes in PARTS_OF.items():
        table = built.table[np.isin(built.part_codes, codes)].reset_index(drop=True)
        units.tables[parts] = table
        units.segments[parts] = _segments_of(table, segment_columns)[0]
    return units, EstimatesMade(effects={parts: [] for parts in PARTS_OF},
                                dependences={parts: [] for parts in PARTS_OF})


# --- The estimates ----------------------------------------------------------------------------


def shared_by_units(units: UnitTables, node: str | None) -> _Clusters | None:
    """The column of what Units share at `node`, a day or a row, by which the standard errors
    are clustered; None for no Node."""
    if node is None:
        return None
    return _Clusters(column=units.shared[node], datasets="")


def effect_of(units: UnitTables, *, parts: str, segment: str, graph: str, exposure: str,
              target: str, held_fixed: list[str], fewest_held_fixed: list[str],
              compared: list[float] | list[str] | None, better: str | None,
              shares_values_at: str | None, confidence: float, is_made_again: bool
              ) -> NodeEffect | None:
    """The effect of `exposure` on `target` among the Units of `segment`, by the Toolbox's own
    `_node_effect_of`: what a number moves between, or the two levels of a category, is
    `compared`. None, with the reason printed, where these rows give no estimate."""
    table = units.tables[parts]
    is_yes_no_target = is_yes_no(_target_values_of(table, target))
    is_category = compared is None or isinstance(compared[0], str)
    # A category's two levels are found here again, but on Confirmation the earlier two hold.
    given = None if compared is None or (is_category and not is_made_again) else tuple(compared)
    # What the graph says is given, so none is drawn here, and nothing here reads one.
    adjustment = AdjustmentSet(
        exposure_node="", exposure_column=exposure, target_node="", nodes=[], minimal_nodes=[],
        columns=held_fixed, minimal_columns=fewest_held_fixed, same_node_columns_left_out=[],
        reaches_target=True, why_not_estimable=None)
    wording = _Wording(drawn=CausalGraph(version=graph, nodes=[], edges=[]), event_column=None,
                       is_keyless_exposure=False, is_earlier_contrast=False,
                       reaches_target=True, has_unmatched_units=False)
    try:
        if segment != EVERY_UNIT:
            if segment not in units.segments[parts]:
                raise ValueError("no Unit is in this Segment.")
            table = table[units.segments[parts][segment]]
        effect = _node_effect_of(
            table, adjustment, graph=graph, target=target, is_yes_no_target=is_yes_no_target,
            units="", better=better, clusters=shared_by_units(units, shares_values_at),
            dropped_out_share=0.0, segment=segment, contrast=given, claim_wording=wording,
            level=confidence)
    except (Refused, ValueError) as error:
        print(f"No estimate for {effect_name_of(exposure, graph, segment)}: {error}")
        return None
    if compared is not None and is_category and effect.levels_compared != tuple(compared):
        print(f"{effect_name_of(exposure, graph, segment)} compares "
              f"{' with '.join(effect.levels_compared)} here, where the run compared "
              f"{' with '.join(compared)}.")
    return effect


def estimate_effects(units: UnitTables, made: EstimatesMade, *,
                     parts: str, graph: str, exposure: str, target: str, held_fixed: list[str],
                     fewest_held_fixed: list[str],
                     compared: dict[str, list[float] | list[str]], confidence: float,
                     better: str | None = None, shares_values_at: str | None = None) -> None:
    """Add to `made` the effect of `exposure` on `target` among every Unit, or a Segment's, for
    each of `compared`: the two values it moves between there, or its two levels. Confirmation
    compares the two levels that the estimate made here on the earlier parts did, as the run
    does, so changed data can give other ones."""
    levels_before = {(each.graph, each.exposure): each.levels_compared
                     for each in made.effects[EARLIER] if each.segment == EVERY_UNIT}
    for segment, ends in compared.items():
        if parts == CONFIRMED and levels_before.get((graph, exposure)) is not None:
            ends = list(levels_before[graph, exposure])
        effect = effect_of(
            units, parts=parts, segment=segment, graph=graph, exposure=exposure, target=target,
            held_fixed=held_fixed, fewest_held_fixed=fewest_held_fixed, compared=ends,
            better=better, shares_values_at=shares_values_at, confidence=confidence,
            is_made_again=parts == CONFIRMED)
        if effect is not None:
            made.effects[parts].append(effect)


def adjust_effects(made: EstimatesMade, *, parts: str) -> None:
    """Adjust the p-values of the effects on `parts` for how many there are, by
    Benjamini-Hochberg."""
    made.effects[parts] = _with_adjusted_p_values(made.effects[parts])


def estimate_with_columns(units: UnitTables, made: EstimatesMade, *,
                          graph: str, exposure: str, target: str, columns: list[str],
                          held_fixed: list[str], compared: list[float] | None,
                          confidence: float, better: str | None = None,
                          shares_values_at: str | None = None) -> None:
    """Add to `made` the second estimate of `exposure`, with the `columns` a question about
    `graph` is on held fixed too."""
    effect = effect_of(
        units, parts=EARLIER, segment=EVERY_UNIT, graph=graph, exposure=exposure, target=target,
        held_fixed=held_fixed, fewest_held_fixed=held_fixed, compared=compared, better=better,
        shares_values_at=shares_values_at, confidence=confidence, is_made_again=False)
    if effect is not None:
        made.second[question_name_of(exposure, graph, columns)] = effect


def try_dependence(units: UnitTables, made: EstimatesMade, *, parts: str,
                   graph: str, exposure: str, modifier: str, target: str,
                   held_fixed: list[str], moves_between: list[float], confidence: float,
                   groups: list[str] | None = None, cuts: list[float] | None = None,
                   shares_values_at: str | None = None) -> None:
    """Add to `made` whether the effect of `exposure` on `target` depends on `modifier`: the
    effect in each group of it, by one model, the difference between the two furthest apart, and
    one test of whether any differ. With `groups`, the two found on the earlier parts and cut at
    `cuts`, it is those two again, and the test is of their difference alone."""
    untested = EffectDependence(graph=graph, node="", exposure=exposure, modifier_node="",
                                modifier=modifier, target=target)
    earlier = None
    if groups is not None:
        earlier = replace(untested, compared=tuple(groups),
                          cuts=() if cuts is None else tuple(cuts))
    try:
        model = _model_of(units.tables[parts], target, exposure, held_fixed,
                          shared_by_units(units, shares_values_at), tuple(moves_between),
                          confidence, CausalGraph(version=graph, nodes=[], edges=[]))
        _check_can_depend(model, untested)
        grouped = _groups_of(model, modifier, earlier)
        fit = _dependence_fit_of(model, modifier, grouped)
        by_group = _group_effects_of(fit, model, modifier, grouped)
        names = [grouped.names[place] for place in grouped.comparable]
        if earlier is None:
            first, second = _furthest_apart(by_group, len(names))
        else:
            first, second = (names.index(name) for name in groups)
        contrast = np.zeros(len(by_group.effects))
        contrast[first], contrast[second] = 1.0, -1.0
        tests = _contrasts_of(len(names), len(by_group.effects))
        if earlier is not None:
            tests = contrast[np.newaxis]
        p_value, directions = _joint_test_of(
            tests @ by_group.effects, tests @ by_group.covariance @ tests.T, fit.t_df)
    except (Refused, ValueError) as error:
        print(f"No test for {dependence_name_of(exposure, modifier, graph)}: {error}")
        return
    difference = float(contrast @ by_group.effects)
    distribution = stats.norm if fit.t_df is None else stats.t(fit.t_df)
    reach = float(distribution.ppf(interval_ends_of(confidence)[1])) * math.sqrt(
        contrast @ by_group.covariance @ contrast)
    # A number's steady change comes after its groups' effects, and has no name.
    group_effects = dict(zip(names, by_group.effects[:len(names)].tolist(), strict=True))
    made.dependences[parts].append(replace(
        untested, group_effects=group_effects,
        compared=(names[first], names[second]), difference=difference,
        interval=(difference - reach, difference + reach), p_value=p_value,
        directions=directions, days=fit.clusters))


def adjust_dependences(made: EstimatesMade, *, parts: str, confidence: float) -> None:
    """Adjust the p-values of the pairs tried on `parts` for how many there are, by
    Benjamini-Hochberg, and work out the difference each test would find 80% of the time."""
    made.dependences[parts] = _with_finds_marked(made.dependences[parts], confidence)


# --- Beside what the run published ------------------------------------------------------------


def effect_name_of(exposure: str, graph: str, segment: str) -> str:
    """What the result calls the effect of `exposure` under `graph` in `segment`."""
    return f"{exposure}, {graph}, {segment}"


def dependence_name_of(exposure: str, modifier: str, graph: str) -> str:
    """What the result calls the test of whether the effect of `exposure` depends on
    `modifier`."""
    return f"{exposure} by {modifier}, {graph}"


def question_name_of(exposure: str, graph: str, columns: list[str]) -> str:
    """What the result calls the second estimate of `exposure`, with `columns` held fixed
    too."""
    return f"{exposure}, {graph}, with {', '.join(columns)} held fixed too"


def numbers_of_effects(made: EstimatesMade, *, confidence: float
                       ) -> dict[str, dict[str, dict[str, float]]]:
    """Each number worked out, by its parts, what it is about and its name in the run log. On
    Confirmation, each estimate's change from the earlier one is among them."""
    numbers = {parts: {} for parts in PARTS_OF}
    earlier = {(each.graph, each.exposure): each for each in made.effects[EARLIER]
               if each.segment == EVERY_UNIT}
    finds = {_pair_key(each): each for each in made.dependences[EARLIER]}
    for parts in PARTS_OF:
        for each in made.effects[parts]:
            change = None
            before = earlier.get((each.graph, each.exposure))
            if parts == CONFIRMED and before is not None:
                change = difference_from_earlier_of(
                    each.estimate, each.interval, each.days, earlier_estimate=before.estimate,
                    earlier_interval=before.interval, earlier_days=before.days,
                    level=confidence)
            name = effect_name_of(each.exposure, each.graph, each.segment)
            numbers[parts][name] = effect_numbers_of(each) | change_numbers_of(change)
        for each in made.dependences[parts]:
            change = None
            before = finds.get(_pair_key(each))
            if parts == CONFIRMED and before is not None:
                change = change_from_earlier_of(each, before, confidence)
            name = dependence_name_of(each.exposure, each.modifier, each.graph)
            numbers[parts][name] = {
                "difference": each.difference, "low": each.interval[0],
                "high": each.interval[1], "p_value": each.p_value,
                "adjusted_p_value": each.adjusted_p_value, "detectable": each.detectable,
            } | change_numbers_of(change)
            for group, effect in each.group_effects.items():
                numbers[parts][f"{name}: {group}"] = {"group_effects": effect}
    for name, each in made.second.items():
        numbers[EARLIER][name] = {"estimate_with_column": each.estimate,
                                  "low_with_column": each.interval[0],
                                  "high_with_column": each.interval[1]}
    return numbers


def effect_numbers_of(effect: NodeEffect) -> dict[str, float]:
    """The numbers of one estimate, by their names in the run log. `sensitivity` says how strong
    something not measured would have to be to explain the estimate away: the E-value for a
    yes/no Target, else the robustness value."""
    return {"estimate": effect.estimate, "low": effect.interval[0], "high": effect.interval[1],
            "p_value": effect.p_value, "adjusted_p_value": effect.adjusted_p_value,
            "risk_ratio": effect.risk_ratio, "risk_ratio_low": effect.risk_ratio_interval[0],
            "risk_ratio_high": effect.risk_ratio_interval[1],
            "minimal_estimate": effect.minimal_estimate,
            "minimal_low": effect.minimal_interval[0],
            "minimal_high": effect.minimal_interval[1], "sensitivity": effect.sensitivity,
            "interval_sensitivity": effect.interval_sensitivity}


def change_numbers_of(change: tuple[float, tuple[float, float]] | None) -> dict[str, float]:
    """A change from the earlier estimate with its interval's two ends, by their names in the
    run log; none where there is no earlier one."""
    if change is None:
        return {}
    amount, (low, high) = change
    return {"change_from_earlier": amount, "change_low": low, "change_high": high}
