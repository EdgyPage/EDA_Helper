"""One row per Unit for an effects run, from each Node's dataset.

An effects run follows each Unit, such as an order, through the Nodes of a Causal graph. A
Node's dataset holds events, any number per Unit, so before any effect is estimated each
Node's events are collapsed to one row per Unit, and the rows joined on the Unit key:

- from a Node whose dataset carries the Unit key: how many events the Unit had there and
  whether it had any, always; its last value of each measured column; and, where the events
  have a start and an end, the hours from its first start to its last end there. Each is a
  Proposal.
- from the Node that holds the Target: each Target's last value, and a second Target,
  "reached the end" (yes or no), with the share of Units that never got there.
- from a Node with no Unit key, such as staffing per day: its value on the day the Unit was
  first at the Node the edge points into, less the Run file's lag. Every Unit there on the
  same day shares the value, so the day goes in the table too, for standard errors
  clustered by day.

Only what precedes the outcome counts: an event that ends after its Unit's outcome is left
out of that Unit's Predictors, and counted in their change records, which become their
Lineage. Given the Run file's follow-up days, an outcome counts only within that many days of
the Unit's first event, and a Unit that started too late to be followed for all of them is
left out. Each edge is checked against the times: the share of Units whose times
run against it, and the Units that came back to an earlier Node, are warned about, never
refused.

Unit keys become integer codes, and the table is built one column at a time by placing each
Unit's value at its code, so no join ever holds two Nodes' events side by side.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from .cache import code_dtype_of
from .clean_dataset import read_unit_key_levels, unit_numbers_in_code_order_of
from .records import ArtifactData, ChangeRecord, Proposal, StepResult
from .wording import count_of
from .refusals import refuse
from .text import duration_text, number_text, percent_text

# The effects step whose work this is (as `workflows` names the steps).
STEP = "graphs_and_units"
# The second Target every effects run is offered.
REACHED_THE_END = "reached the end"
# How far a Unit's times may run against an edge before they count as against it: clocks that
# disagree a little and events logged late.
EDGE_TOLERANCE = pd.Timedelta(hours=1)
# The share of Units against an edge above which the run warns.
SHARE_AGAINST_WARNED = 0.01
# The Artifacts this module makes, which its Proposals and change records cite.
NODES_ARTIFACT_ID = "table:units-by-node"
EDGES_ARTIFACT_ID = "table:units-edge-order"
# How each Unit-table column was made from a Node's events, as its Proposal's
# change["made_as"] says, and as effects' steps read it.
MADE_AS_COUNT = "count"
MADE_AS_HAPPENED = "happened"
MADE_AS_LAST_VALUE = "last value"
MADE_AS_DURATION = "duration"
MADE_AS_VALUE_ON_THE_DAY = "value on the day"
# Every time here is held at one-second resolution, as a Clean dataset holds it.
SECONDS = "datetime64[s]"
NO_TIME = np.datetime64("NaT", "s")


@dataclass(frozen=True, kw_only=True)
class NodeEvents:
    """One Node's dataset, as events.

    `events` is the dataset's table, one row per event. `unit_key` is the column that names
    each event's Unit, None for a Node that doesn't track Units, such as staffing per day.
    With `key_folders`, that column is read straight from each dataset in event order.
    `part_codes` holds one Split code per event, in the same order as the rows of `events`.
    The codes are 0 for Training, 1 for Validation, 2 for Confirmation and
    -1 for a row left out.
    `time_column` holds when each event happened (for a Node with no Unit key, its day), None
    where the dataset has no time. `columns` are the measured columns, each offered as its last
    value per Unit. `start_column` and `end_column`, where both are named, give each Unit's
    hours at the Node.
    """

    node: str
    events: pd.DataFrame
    unit_key: str | None
    time_column: str | None
    columns: list[str] = field(default_factory=list)
    start_column: str | None = None
    end_column: str | None = None
    key_folders: list[Path] = field(default_factory=list)
    part_codes: np.ndarray | None = None


@dataclass(frozen=True, kw_only=True)
class EdgeOrder:
    """One edge, `from_node` -> `into_node`, against the times.

    - `units_with_both_times`: the Units with a time at both Nodes;
    - `units_against`, `share_against`: how many of them, and what share, were first at
      `into_node` earlier than first at `from_node`, by more than the tolerance;
    - `units_returned`: how many, of those not counted against the edge, came back to
      `from_node` after reaching `into_node`;
    - `note`: why the edge couldn't be checked Unit by Unit, where it couldn't, and
      `share_against` is then None.
    """

    from_node: str
    into_node: str
    units_with_both_times: int
    units_against: int
    share_against: float | None
    units_returned: int
    note: str = ""


@dataclass(frozen=True, kw_only=True)
class UnitTable:
    """One row per Unit for an effects run, and what made it.

    - `table`: followed Units in first-seen order, numbered from zero;
    - `part_codes`: each Unit's Split part, -1 for none;
    - `graph_names` maps a Proposal column name to its name on the graph, for example
      `{"pick: last weight": "weight"}`;
    - `predictors`: the columns offered as Predictors, each with its Proposal and change
      record in `step_result`;
    - `targets`: the Targets, "reached the end" last;
    - `day_columns`: for each edge from a Node with no Unit key, the day each Unit took its
      value, named "<Node>: day at <Node it points into>", to cluster standard errors on;
    - `events_left_out`: per Node, the events left out for ending after their Unit's outcome
      (or its follow-up days); empty where no outcome time was named;
    - `dropped_out_share`: the share of Units that never reached the end;
    - `units_left_out`: the Units that started too late to be followed for all the follow-up
      days, and aren't in the table;
    - `edge_orders`: each edge against the times;
    - `warnings`: plain sentences for the Report.
    """

    table: pd.DataFrame
    part_codes: np.ndarray
    graph_names: dict[str, str]
    predictors: list[str]
    targets: list[str]
    day_columns: list[str]
    events_left_out: dict[str, int]
    edge_orders: list[EdgeOrder]
    dropped_out_share: float
    units_left_out: int
    warnings: list[str]
    step_result: StepResult


@dataclass(frozen=True, kw_only=True)
class _KeyedNode:
    """A Node whose dataset carries the Unit key, read once.

    - `codes`: each event's Unit code, -1 where the event names no Unit;
    - `times`, `end_times`: when each event happened, and when it ended (its time where the
      dataset names no end), both None where the dataset has no time column;
    - `first_times`, `last_times`: each Unit's first and last time there, by Unit code, NaT
      for a Unit never there.
    """

    node_events: NodeEvents
    codes: np.ndarray
    times: np.ndarray | None
    end_times: np.ndarray | None
    first_times: np.ndarray
    last_times: np.ndarray


@dataclass(frozen=True, kw_only=True)
class _Outcomes:
    """Each Unit's outcome.

    - `followed`, by Unit code: whether the Unit started early enough to be followed for all
      the follow-up days (every Unit, with none);
    - `reached`, by Unit code: whether it reached the end (within the follow-up days);
    - `last_counted_times`, by Unit code: the latest time one of its events may end and still
      count, NaT for no limit;
    - `target_rows`, `target_codes`: the row of each Unit's last event at the Node that holds
      the Target, and that Unit's code;
    - `outcome_time_column`: the outcome time's column, None where none was named;
    - `follow_up_days`: the follow-up days used, None for none.
    """

    followed: np.ndarray
    reached: np.ndarray
    last_counted_times: np.ndarray
    target_rows: np.ndarray
    target_codes: np.ndarray
    outcome_time_column: str | None
    follow_up_days: int | None


@dataclass(frozen=True, kw_only=True)
class _UnitTableParts:
    """What `unit_table_of` builds as it goes.

    - `columns`: the table's columns by name, each a value per Unit code;
    - `step`: the step's Proposals, change records and Artifacts;
    - `predictors`, `day_columns`: those columns' names, in order;
    - `node_rows`: one row per Node, for the Nodes' Artifact;
    - `warnings`: plain sentences for the Report.
    """

    use_graph_names: bool
    columns: dict[str, np.ndarray | pd.Series] = field(default_factory=dict)
    graph_names: dict[str, str] = field(default_factory=dict)
    step: StepResult = field(default_factory=StepResult)
    predictors: list[str] = field(default_factory=list)
    day_columns: list[str] = field(default_factory=list)
    node_rows: list[dict[str, object]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def unit_table_of(nodes: list[NodeEvents], edges: list[tuple[str, str]], *, target_node: str,
                  targets: list[str], outcome_time_column: str | None,
                  follow_up_days: int | None = None, keyless_lag_days: int = 0,
                  tolerance: pd.Timedelta = EDGE_TOLERANCE,
                  use_graph_names: bool = False) -> UnitTable:
    """One row per Unit, from each Node's events, with the Proposals, Lineage and warnings
    that made it.

    `edges` are the Causal graph's, as (from, to) Node names. `target_node` names the Node
    that holds the `targets`, columns of its dataset; `outcome_time_column`, `follow_up_days`
    and `keyless_lag_days` come from the Run file's `effects` section. A Unit's events count
    only up to its outcome; `tolerance` is how far a Unit's times may run against an edge
    before they count as against it.

    Each Predictor is named for its Node and how it was made: "pick: count", "pick:
    happened", "pick: last weight", "pick: duration in hours", and, from staffing, a Node with
    no Unit key whose edge points into pick, "staffing: staff on the day at pick" ("1 day
    before the day" with a lag of 1). "staffing: day read for pick", the day each Unit took
    staffing's values from, isn't a Predictor: it is there to cluster standard errors on.
    With `use_graph_names`, each measured value keeps its column name on the graph.
    """
    _check_nodes(nodes, edges, target_node, targets, outcome_time_column)
    keyed_events = [node for node in nodes if node.unit_key is not None]
    codes, units_count = _event_codes_and_unit_count_of(keyed_events)
    keyed = {node.node: _keyed_node_of(node, codes[node.node], units_count)
             for node in keyed_events}
    part_codes = _unit_parts_of(keyed, target_node, units_count)
    outcomes = _outcomes_of(keyed[target_node], list(keyed.values()), outcome_time_column,
                            follow_up_days)
    parts = _UnitTableParts(use_graph_names=use_graph_names)
    first_counted_times: dict[str, np.ndarray] = {}
    events_left_out: dict[str, int] = {}
    for name, keyed_node in keyed.items():
        counted, left_out = _counted_events(keyed_node, outcomes)
        first_counted_times[name] = _per_unit_times(keyed_node.times, keyed_node.codes, counted,
                                                    units_count, earliest=True)
        if outcome_time_column is None:
            _add_node_summary(parts, keyed_node, counted, None)
        else:
            _add_node_summary(parts, keyed_node, counted, left_out)
        if name == target_node:
            continue
        if outcome_time_column is not None:
            events_left_out[name] = left_out
        _add_node_predictors(parts, keyed_node, counted, left_out, outcomes)
    dropped_out_share = _add_targets(parts, keyed[target_node], targets, outcomes)
    by_name = {node.node: node for node in nodes}
    for source, into in edges:
        if by_name[source].unit_key is None and into in keyed:
            _add_keyless_predictors(parts, by_name[source], into, first_counted_times[into],
                                    keyless_lag_days)
    edge_orders = [_edge_order_of(keyed.get(source), keyed.get(into), source, into, tolerance)
                   for source, into in edges]
    _add_time_warnings(parts, nodes, edge_orders, outcomes, follow_up_days, tolerance)
    _add_artifacts(parts, edge_orders, int(outcomes.followed.sum()), tolerance)
    if not outcomes.followed.all():
        part_codes = part_codes[outcomes.followed]
        for column, values in parts.columns.items():
            if isinstance(values, pd.Series):
                parts.columns[column] = pd.Series(values.array[outcomes.followed], copy=False)
            else:
                parts.columns[column] = values[outcomes.followed]
    return UnitTable(table=pd.DataFrame(parts.columns, copy=False), part_codes=part_codes,
                     graph_names=parts.graph_names, predictors=parts.predictors,
                     targets=[*targets, REACHED_THE_END], day_columns=parts.day_columns,
                     events_left_out=events_left_out, edge_orders=edge_orders,
                     dropped_out_share=dropped_out_share,
                     units_left_out=int((~outcomes.followed).sum()), warnings=parts.warnings,
                     step_result=parts.step)


# --- Checking what was given ----------------------------------------------------------------


def _check_nodes(nodes: list[NodeEvents], edges: list[tuple[str, str]], target_node: str,
                 targets: list[str], outcome_time_column: str | None) -> None:
    """Refuse Nodes given twice, an edge naming no Node given, a Node holding the Target that
    doesn't track Units, a Node with no Unit key and no time, and any column named that its
    dataset lacks or that should hold times and doesn't."""
    _check_node_names(nodes, edges, target_node)
    by_name = {node.node: node for node in nodes}
    if by_name[target_node].unit_key is None:
        refuse(f"The Node holding the Target, {target_node}, has no Unit key, so its outcomes "
               f"can't be matched to Units: name the column of its dataset that names each "
               f"Unit.")
    for node in nodes:
        if node.unit_key is None and node.time_column is None:
            refuse(f"{node.node} has no Unit key and no time column, so it can't be joined to "
                   f"Units: name the column that holds its day.")
        if node.node == target_node:
            _check_columns(node, targets, outcome_time_column)
        else:
            _check_columns(node, [], None)


def _check_node_names(nodes: list[NodeEvents], edges: list[tuple[str, str]],
                      target_node: str) -> None:
    """Refuse a Node given twice, and an edge or a Node holding the Target that names a Node
    not given."""
    names = [node.node for node in nodes]
    for name in names:
        if names.count(name) > 1:
            refuse(f"The Node {name} is given two datasets. Give each Node its events as one "
                   f"dataset: join them into one first.")
    for source, into in edges:
        for name in (source, into):
            if name not in names:
                refuse(f"The edge {source} -> {into} names {name}, which isn't one of the "
                       f"Nodes given: {', '.join(names)}.")
    if target_node not in names:
        refuse(f"The Node holding the Target, {target_node}, isn't one of the Nodes given: "
               f"{', '.join(names)}.")


def _check_columns(node: NodeEvents, targets: list[str], outcome_time_column: str | None
                   ) -> None:
    """Refuse a column `node` names that its dataset lacks, the Node holding the Target's
    `targets` and `outcome_time_column` among them; and a time column that holds no times."""
    times = [node.time_column, node.start_column, node.end_column, outcome_time_column]
    named = [*times, *node.columns, *targets]
    if not node.key_folders:
        named.append(node.unit_key)
    for column in named:
        if column is not None and column not in node.events.columns:
            refuse(f"{node.node}'s dataset has no column {column}: its columns are "
                   f"{', '.join(map(str, node.events.columns))}.")
    for column in times:
        if column is not None and not pd.api.types.is_datetime64_any_dtype(node.events[column]):
            refuse(f"{node.node}'s {column} holds {node.events[column].dtype}, not times: "
                   f"name a date or timestamp column.")


# --- Reading each Node once -------------------------------------------------------------------


def _event_codes_and_unit_count_of(keyed_events: list[NodeEvents]
                                   ) -> tuple[dict[str, np.ndarray], int]:
    """Each Node's event codes in one shared numbering and how many Units they name.
    Each dataset contributes its keys once, in the order events first name them. Only
    numbers survive the join."""
    by_dataset: dict[tuple[Path, str], int] = {}
    sources: dict[str, list[int]] = {}
    datasets = []
    for node in keyed_events:
        if not node.key_folders:
            sources[node.node] = [len(datasets)]
            datasets.append(_used_levels_of(*_column_key_of(node.events[node.unit_key])))
            continue
        sources[node.node] = []
        for folder in node.key_folders:
            dataset = (folder, node.unit_key)
            if dataset not in by_dataset:
                by_dataset[dataset] = len(datasets)
                datasets.append(_used_levels_of(*read_unit_key_levels(*dataset)))
            sources[node.node].append(by_dataset[dataset])
    sizes = [len(levels) for _, levels in datasets]
    event_codes = [codes for codes, _ in datasets]
    # Match by object value, as when the Unit key was opened as objects at every event.
    values = np.concatenate([levels for _, levels in datasets], dtype=object)
    del datasets
    # The largest dataset gives a lower bound on how many distinct Units to allow for.
    numbers, keys = pd.factorize(values, size_hint=max(sizes))
    count = len(keys)
    del values, keys
    start = 0
    for index, size in enumerate(sizes):
        lookup = np.full(size + 1, -1, dtype=code_dtype_of(count))
        lookup[:size] = numbers[start:start + size]
        event_codes[index] = lookup[event_codes[index]]
        start += size
    by_node = {}
    for name, indices in sources.items():
        pieces = [event_codes[index] for index in indices]
        by_node[name] = pieces[0] if len(pieces) == 1 else np.concatenate(pieces)
    return by_node, count


def _column_key_of(column: pd.Series) -> tuple[np.ndarray, np.ndarray]:
    """An in-memory Unit key's codes and levels, as read_unit_key_levels gives them."""
    if isinstance(column.dtype, pd.CategoricalDtype):
        return unit_numbers_in_code_order_of(column), column.array.categories.to_numpy()
    return pd.factorize(column.to_numpy())


def _used_levels_of(codes: np.ndarray, levels: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Each event's code into just the levels it takes to name the Units, in order
    of first appearance. The extra place at -1 maps a missing key straight to -1."""
    used = pd.unique(codes)
    used = used[used >= 0]
    lookup = np.full(len(levels) + 1, -1, dtype=code_dtype_of(len(used)))
    lookup[used] = np.arange(len(used))
    values = levels[used]
    if values.dtype.kind == "M":
        # NumPy would turn nanosecond timestamps into integers when cast to object.
        values = pd.DatetimeIndex(values).to_numpy(dtype=object)
    return lookup[codes], values


def _keyed_node_of(node: NodeEvents, codes: np.ndarray, units_count: int) -> _KeyedNode:
    """`node`'s events read once: their Unit codes and times, and each Unit's first and last
    time there."""
    times = _seconds_of(node.events, node.time_column)
    end_times = times
    if node.end_column is not None:
        end_times = _seconds_of(node.events, node.end_column)
    named = codes >= 0
    return _KeyedNode(node_events=node, codes=codes, times=times, end_times=end_times,
                      first_times=_per_unit_times(times, codes, named, units_count,
                                                  earliest=True),
                      last_times=_per_unit_times(times, codes, named, units_count,
                                                 earliest=False))


def _seconds_of(events: pd.DataFrame, column: str | None) -> np.ndarray | None:
    """A time column as datetime64 at one-second resolution; None for no column."""
    if column is None:
        return None
    return events[column].to_numpy(dtype=SECONDS)


def _per_unit_times(times: np.ndarray | None, codes: np.ndarray, mask: np.ndarray,
                    units_count: int, *, earliest: bool) -> np.ndarray:
    """Each Unit's earliest (or latest) time among the events `mask` picks, by Unit code; NaT
    for a Unit with none, and everywhere where there are no times."""
    per_unit = np.full(units_count, NO_TIME)
    if times is not None:
        reduce_times = np.fmin if earliest else np.fmax
        reduce_times.at(per_unit, codes[mask], times[mask])
    return per_unit


def _unit_parts_of(keyed: dict[str, _KeyedNode], target_node: str,
                   units_count: int) -> np.ndarray:
    """Each Node's last event overrides earlier Nodes, the Target's Node taking priority.
    A row left out of the Split also overrides earlier parts. As in a stable time sort,
    events with no time come last for the Split."""
    parts = np.full(units_count, -1, dtype=np.int8)
    others = [node for name, node in keyed.items() if name != target_node]
    for node in [*others, keyed[target_node]]:
        event_parts = node.node_events.part_codes
        if event_parts is not None:
            rows, codes = _last_event_rows(node.codes, node.times, node.codes >= 0,
                                          missing_time_last=True)
            parts[codes] = event_parts[rows]
    return parts


def _outcomes_of(target: _KeyedNode, keyed: list[_KeyedNode], outcome_time_column: str | None,
                 follow_up_days: int | None) -> _Outcomes:
    """Each Unit's outcome at the Node that holds the Target: its last event there (by time,
    or in the dataset's order where it has no time column), and the outcome time that event
    records, past which no event of the Unit counts. Given follow-up days, an outcome counts
    only within that many days of the Unit's first event at any Node, a Unit with no outcome
    by then counts nothing after it, and a Unit whose first event is fewer days than that
    before the data's last time isn't followed."""
    units_count = len(target.first_times)
    target_rows, target_codes = _last_event_rows(target.codes, target.times, target.codes >= 0)
    reached = np.zeros(units_count, dtype=bool)
    reached[target_codes] = True
    followed = np.ones(units_count, dtype=bool)
    last_counted_times = np.full(units_count, NO_TIME)
    if outcome_time_column is None:
        follow_up_days = None
    else:
        outcome_times = _seconds_of(target.node_events.events, outcome_time_column)
        last_counted_times[target_codes] = outcome_times[target_rows]
    if follow_up_days is not None:
        # Each Unit's first event at any Node, plus the follow-up days. A comparison with NaT
        # is false, so a Unit with no time anywhere stays followed, and an outcome with no
        # time still counts as reached.
        follow_up_ends = np.fmin.reduce([node.first_times for node in keyed]) + np.timedelta64(
            follow_up_days, "D")
        followed = np.logical_not(follow_up_ends > _data_end_of(keyed))
        reached &= np.logical_not(last_counted_times > follow_up_ends)
        last_counted_times = np.where(reached, last_counted_times, follow_up_ends)
    return _Outcomes(followed=followed, reached=reached, last_counted_times=last_counted_times,
                     target_rows=target_rows, target_codes=target_codes,
                     outcome_time_column=outcome_time_column,
                     follow_up_days=follow_up_days)


def _data_end_of(keyed: list[_KeyedNode]) -> np.datetime64:
    """The latest time any event at any Node happened; NaT where no event has a time."""
    last_times = np.fmax.reduce([node.last_times for node in keyed])
    timed = last_times[~np.isnat(last_times)]
    if timed.size == 0:
        return NO_TIME
    return timed.max()


def _counted_events(node: _KeyedNode, outcomes: _Outcomes) -> tuple[np.ndarray, int]:
    """Which of `node`'s events count: those that name a followed Unit and end no later than
    that Unit's last counted time (all of them where it has none, or the Node has no time);
    and how many were left out for ending later."""
    named = node.codes >= 0
    codes = np.where(named, node.codes, 0)
    counted = named & outcomes.followed[codes]
    if node.end_times is None:
        return counted, 0
    too_late = counted & (node.end_times > outcomes.last_counted_times[codes])
    return counted & ~too_late, int(too_late.sum())


def _last_event_rows(codes: np.ndarray, times: np.ndarray | None, mask: np.ndarray, *,
                     missing_time_last: bool = False
                     ) -> tuple[np.ndarray, np.ndarray]:
    """The row of each code's last event among those `mask` keeps, by time (an event with no
    time before any with one; rows in the dataset's order where there are no times), and the
    code of each, in code order. For the Split alone, missing times sort last."""
    rows = np.flatnonzero(mask)
    if rows.size == 0:
        return rows, rows
    row_codes = codes[rows]
    if (row_codes[1:] > row_codes[:-1]).all():
        return rows, row_codes
    if times is None:
        order = np.argsort(row_codes, kind="stable")
    else:
        row_times = times[rows]
        if not missing_time_last:
            row_times = row_times.view("int64")
        order = np.lexsort((row_times, row_codes))
    rows = rows[order]
    row_codes = row_codes[order]
    is_last = np.append(row_codes[1:] != row_codes[:-1], True)
    return rows[is_last], row_codes[is_last]


def _values_by_unit(values: pd.Series, rows: np.ndarray, codes: np.ndarray,
                    units_count: int) -> pd.Series:
    """The values at `rows`, each placed at its Unit's code; missing for every other Unit."""
    return values.iloc[rows].set_axis(codes).reindex(pd.RangeIndex(units_count))


# --- The columns ------------------------------------------------------------------------------


def _add_node_summary(parts: _UnitTableParts, node: _KeyedNode, counted: np.ndarray,
                      left_out: int | None) -> None:
    """Add `node`'s row of the Nodes' Artifact, and warn of events that name no Unit.
    `left_out` is None where no outcome time was named, so nothing was checked."""
    events = node.node_events
    unnamed = int((node.codes < 0).sum())
    parts.node_rows.append({
        "Node": events.node, "Unit key": events.unit_key, "events": len(node.codes),
        "events naming no Unit": unnamed,
        "events left out for ending after the outcome": left_out,
        "Units with an event counted": int(np.count_nonzero(np.bincount(node.codes[counted])))})
    if unnamed:
        parts.warnings.append(f"{count_of(unnamed, f'{events.node} event')} name no Unit in "
                              f"{events.unit_key}, so they are left out.")


def _add_node_predictors(parts: _UnitTableParts, node: _KeyedNode, counted: np.ndarray,
                         left_out: int, outcomes: _Outcomes) -> None:
    """Add `node`'s Predictors, one value per Unit from the events `counted`: how many events
    and whether any happened, always; the last value of each measured column; and the hours
    from first start to last end, where the dataset names both. `left_out` is how many events
    were left out for ending after their Unit's outcome."""
    events = node.node_events
    name = events.node
    units_count = len(outcomes.followed)
    before = _before_outcome_text(outcomes)
    left_out_text = _left_out_text(name, left_out, node.end_times is not None, outcomes)
    raw = [column for column in (events.unit_key, events.time_column, events.end_column)
           if column is not None]
    counts = np.bincount(node.codes[counted], minlength=units_count)
    _add_predictor(parts, column=f"{name}: count", values=counts, node=name,
                   made_as=MADE_AS_COUNT,
                   evidence=f"How many {name} events each Unit had{before}, 0 for a Unit never "
                            f"at {name}, offered as a Predictor.",
                   reason=f"How many {name} events each Unit had{before}. {left_out_text}",
                   raw_columns=raw)
    _add_predictor(parts, column=f"{name}: happened", values=counts > 0, node=name,
                   made_as=MADE_AS_HAPPENED,
                   evidence=f"Whether each Unit had any {name} event{before} (yes or no), "
                            f"offered as a Predictor.",
                   reason=f"Whether each Unit had any {name} event{before}. {left_out_text}",
                   raw_columns=raw)
    rows, codes = _last_event_rows(node.codes, node.times, counted)
    for column in events.columns:
        _add_predictor(parts, column=f"{name}: last {column}", node=name,
                       made_as=MADE_AS_LAST_VALUE,
                       values=_values_by_unit(events.events[column], rows, codes, units_count),
                       evidence=f"Each Unit's last {column} at {name}{before}, offered as a "
                                f"Predictor.",
                       reason=f"Each Unit's {column} at its last {name} event{before}. "
                              f"{left_out_text}",
                       raw_columns=[*raw, column])
    if events.start_column is not None and events.end_column is not None:
        hours = _hours_at_node(node, counted)
        _add_predictor(parts, column=f"{name}: duration in hours", node=name,
                       made_as=MADE_AS_DURATION, values=hours,
                       evidence=f"The hours from each Unit's first start to its last end at "
                                f"{name}{before}, offered as a Predictor.",
                       reason=f"The hours from each Unit's first {events.start_column} to its "
                              f"last {events.end_column} at {name}{before}. {left_out_text}",
                       raw_columns=[*raw, events.start_column])


def _hours_at_node(node: _KeyedNode, counted: np.ndarray) -> np.ndarray:
    """The hours from each Unit's first start to its last end at `node`, over the events
    `counted`, by Unit code; NaN for a Unit with none."""
    events = node.node_events
    units_count = len(node.first_times)
    starts = _per_unit_times(_seconds_of(events.events, events.start_column), node.codes,
                             counted, units_count, earliest=True)
    ends = _per_unit_times(node.end_times, node.codes, counted, units_count, earliest=False)
    return (ends - starts) / np.timedelta64(1, "h")


def _add_predictor(parts: _UnitTableParts, *, column: str, values: np.ndarray | pd.Series,
                   node: str, made_as: str, evidence: str, reason: str,
                   raw_columns: list[str]) -> None:
    """Add one Predictor to the table, with its Proposal and its change record, both citing
    the Nodes' Artifact. Once a Decision accepts the Proposal, the runner turns the change
    record into the Predictor's Lineage entry (`lineage.lineage_entry_of`), so `reason` is
    what its Lineage says."""
    proposal_id = f"units:{column}"
    name = column
    if parts.use_graph_names and made_as in (MADE_AS_LAST_VALUE, MADE_AS_VALUE_ON_THE_DAY):
        name = raw_columns[-1]
        parts.graph_names[column] = name
    parts.columns[name] = values
    parts.predictors.append(name)
    parts.step.proposals.append(Proposal(
        id=proposal_id, step=STEP, columns=[column],
        change={"column": column, "node": node, "made_as": made_as}, evidence=evidence,
        artifact_ids=[NODES_ARTIFACT_ID]))
    parts.step.change_records.append(ChangeRecord(
        column=column, raw_columns=raw_columns, reason=reason, artifact_id=NODES_ARTIFACT_ID,
        proposal_id=proposal_id))


def _add_targets(parts: _UnitTableParts, target: _KeyedNode, targets: list[str],
                 outcomes: _Outcomes) -> float:
    """Add each Target, its value at the Unit's last event at the Node that holds it (missing
    for a Unit that didn't reach the end), and "reached the end" with its Proposal and change
    record; return the share of followed Units that never reached the end."""
    name = target.node_events.node
    units_count = len(outcomes.followed)
    for column in targets:
        values = _values_by_unit(target.node_events.events[column], outcomes.target_rows,
                                 outcomes.target_codes, units_count)
        parts.columns[column] = values.where(outcomes.reached)
    parts.columns[REACHED_THE_END] = outcomes.reached
    followed = int(outcomes.followed.sum())
    reached = int((outcomes.reached & outcomes.followed).sum())
    dropped_out_share = 0.0
    if followed:
        dropped_out_share = 1 - reached / followed
    by_when = "by the data's last time"
    if outcomes.follow_up_days is not None:
        by_when = f"within {count_of(outcomes.follow_up_days, 'day')} of their first event"
    reason = (f"{number_text(followed - reached)} of the {number_text(followed)} Units "
              f"({percent_text(dropped_out_share)}) hadn't reached {name} "
              f"{by_when}, so estimates for {', '.join(targets)} use only the "
              f"{number_text(reached)} that had.")
    proposal_id = f"units:{REACHED_THE_END}"
    parts.step.proposals.append(Proposal(
        id=proposal_id, step=STEP, columns=[REACHED_THE_END],
        change={"target": REACHED_THE_END}, artifact_ids=[NODES_ARTIFACT_ID],
        evidence=f"{reason} \"{REACHED_THE_END}\" (yes or no) is offered as a second Target, "
                 f"so what goes with Units getting there, or not, is studied too."))
    parts.step.change_records.append(ChangeRecord(
        column=REACHED_THE_END, raw_columns=[target.node_events.unit_key], reason=reason,
        artifact_id=NODES_ARTIFACT_ID, proposal_id=proposal_id))
    return dropped_out_share


def _add_keyless_predictors(parts: _UnitTableParts, keyless: NodeEvents, into: str,
                            first_times: np.ndarray, lag_days: int) -> None:
    """Add, for each measured column of `keyless`, a Node with no Unit key, its value on the
    day each Unit was first at `into`, less `lag_days` (its last value that day where it has
    several, which it warns of); and that day, to cluster on. Warn of Units whose day has no
    value."""
    units_count = len(first_times)
    unit_days = (first_times.astype("datetime64[D]") - np.timedelta64(lag_days, "D")).astype(
        SECONDS)
    times = _seconds_of(keyless.events, keyless.time_column)
    day_codes, days = pd.factorize(times.astype("datetime64[D]").astype(SECONDS))
    rows, codes = _last_event_rows(day_codes, times, day_codes >= 0)
    value_days = pd.DatetimeIndex(days[codes])
    with_a_day = ~np.isnat(unit_days)
    name = keyless.node
    crowded_days = int((np.bincount(day_codes[day_codes >= 0]) > 1).sum())
    if crowded_days:
        parts.warnings.append(
            f"{name} has more than one row on {number_text(crowded_days)} of its "
            f"{number_text(len(days))} days, such as "
            f"one per site. A Node with no Unit key is read as one row a day, so each Unit "
            f"takes its day's last row (by time, then by its place in the file), whatever "
            f"else that row holds: a Unit may take another site's value.")
    on_the_day = _on_the_day_text(lag_days, into)
    for column in keyless.columns:
        values = keyless.events[column].iloc[rows].set_axis(value_days).reindex(
            pd.DatetimeIndex(unit_days)).set_axis(pd.RangeIndex(units_count))
        predictor = f"{name}: {column} {_day_read_text(lag_days)} at {into}"
        _add_predictor(parts, column=predictor, node=name,
                       made_as=MADE_AS_VALUE_ON_THE_DAY, values=values,
                       evidence=f"{name}'s {column} {on_the_day}, offered as a Predictor. "
                                f"{name} has no Unit key, so every Unit first at {into} on "
                                f"the same day shares one value.",
                       reason=f"{name}'s {column} {on_the_day}, joined by day: {name} has no "
                              f"Unit key.",
                       raw_columns=[keyless.time_column, column])
        missing = int((with_a_day & values.isna().to_numpy()).sum())
        if missing:
            parts.warnings.append(
                f"{name} had no {column} {_day_read_text(lag_days)} at {into} for "
                f"{number_text(missing)} of the {number_text(int(with_a_day.sum()))} Units "
                f"that were at {into}, so their {predictor} is missing.")
    day_column = f"{name}: day read for {into}"
    parts.columns[day_column] = unit_days
    parts.day_columns.append(day_column)


# --- Time order -------------------------------------------------------------------------------


def _edge_order_of(from_node: _KeyedNode | None, into_node: _KeyedNode | None,
                   from_name: str, into_name: str, tolerance: pd.Timedelta) -> EdgeOrder:
    """The edge `from_name` -> `into_name` against each Unit's first and last times at its two
    Nodes: one subtraction over every Unit."""
    note = _why_edge_unchecked(from_name, from_node)
    if not note:
        note = _why_edge_unchecked(into_name, into_node)
    if note:
        return EdgeOrder(from_node=from_name, into_node=into_name, units_with_both_times=0,
                         units_against=0, share_against=None, units_returned=0, note=note)
    both = ~np.isnat(from_node.first_times) & ~np.isnat(into_node.first_times)
    with_both = int(both.sum())
    if with_both == 0:
        return EdgeOrder(from_node=from_name, into_node=into_name, units_with_both_times=0,
                         units_against=0, share_against=None, units_returned=0,
                         note=f"No Unit has a time at both {from_name} and {into_name}.")
    into_first = into_node.first_times[both]
    leeway = tolerance.to_timedelta64()
    against = into_first - from_node.first_times[both] < -leeway
    # A Unit came back when it was at `from_node` before `into_node` and again after; one
    # first at `into_node` is already counted against the edge.
    returned = ~against & (from_node.last_times[both] > into_first + leeway)
    return EdgeOrder(from_node=from_name, into_node=into_name, units_with_both_times=with_both,
                     units_against=int(against.sum()),
                     share_against=int(against.sum()) / with_both,
                     units_returned=int(returned.sum()))


def _why_edge_unchecked(name: str, node: _KeyedNode | None) -> str:
    """Why an edge to or from the Node `name` can't be checked Unit by Unit; empty where it
    can."""
    if node is None:
        return (f"{name} has no Unit key: it joins by day, so no Unit's times can run against "
                f"this edge.")
    if node.times is None:
        return f"{name} has no time column, so this edge couldn't be checked."
    return ""


def _add_time_warnings(parts: _UnitTableParts, nodes: list[NodeEvents],
                       edge_orders: list[EdgeOrder], outcomes: _Outcomes,
                       follow_up_days: int | None, tolerance: pd.Timedelta) -> None:
    """Warn where the time order couldn't be checked, where Units' times run against an edge
    or come back to an earlier Node, and of the Units left out for starting too late to be
    followed for all the follow-up days."""
    if outcomes.outcome_time_column is None:
        unused = ""
        if follow_up_days is not None:
            unused = ", and its follow_up_days can't be used"
        parts.warnings.append(
            f"The Run file names no outcome_time_column, so events couldn't be checked "
            f"against each Unit's outcome{unused}: events after a Unit's outcome may count "
            f"among its Predictors.")
    for node in nodes:
        if node.unit_key is not None and node.time_column is None:
            parts.warnings.append(f"{node.node} has no time column, so its events couldn't be "
                                  f"checked against the outcome or the edges.")
    for edge in edge_orders:
        _add_edge_warnings(parts, edge, tolerance)
    units_left_out = int((~outcomes.followed).sum())
    if units_left_out:
        days = count_of(follow_up_days, "day")
        parts.warnings.append(
            f"{count_of(units_left_out, 'Unit')} started less than {days} before the data's "
            f"last time, too late to be followed for all the {days} the Run file's "
            f"follow_up_days asks for, so {_they_are(units_left_out)} left out.")


def _add_edge_warnings(parts: _UnitTableParts, edge: EdgeOrder,
                       tolerance: pd.Timedelta) -> None:
    """Warn where more than SHARE_AGAINST_WARNED of the Units run against `edge`, and where
    any came back to its first Node after reaching its second."""
    from_name, into_name = edge.from_node, edge.into_node
    if edge.share_against is not None and edge.share_against > SHARE_AGAINST_WARNED:
        parts.warnings.append(
            f"{percent_text(edge.share_against)} of Units "
            f"({number_text(edge.units_against)} of {number_text(edge.units_with_both_times)}) "
            f"were first at {into_name} more than "
            f"{_tolerance_text(tolerance)} before they were first at {from_name}, against the "
            f"drawn edge {from_name} -> {into_name}. "
            f"If {into_name} can come first, the edge or the times may be wrong, and the "
            f"estimates for {from_name} and {into_name} may be off.")
    if edge.units_returned:
        parts.warnings.append(
            f"{count_of(edge.units_returned, 'Unit')} came back to {from_name} after reaching "
            f"{into_name}. Each Node's effect is measured as if a Unit passes each Node once, "
            f"which a loop like this doesn't fit: read the estimate for {from_name} with care.")


# --- The Artifacts ----------------------------------------------------------------------------


def _add_artifacts(parts: _UnitTableParts, edge_orders: list[EdgeOrder], units_count: int,
                   tolerance: pd.Timedelta) -> None:
    """Add the Nodes' Artifact, one row per Node, and the edges' Artifact, one row per edge."""
    parts.step.artifacts.append(ArtifactData(
        id=NODES_ARTIFACT_ID, kind="table", title="Each Node's events, by Unit",
        caption="For each Node whose dataset names Units: its events, those naming no Unit, "
                "those left out for ending after their Unit's outcome time (blank where no "
                "outcome time is named), and the Units with an event counted.",
        n=units_count, data=pd.DataFrame(parts.node_rows)))
    edges = pd.DataFrame({
        "from": [edge.from_node for edge in edge_orders],
        "to": [edge.into_node for edge in edge_orders],
        "Units with a time at both": [edge.units_with_both_times for edge in edge_orders],
        "Units at 'to' first, beyond the leeway": [edge.units_against for edge in edge_orders],
        "share at 'to' first, beyond the leeway": [_rounded_share(edge.share_against)
                                                    for edge in edge_orders],
        "Units back at 'from' after 'to'": [edge.units_returned for edge in edge_orders],
        "note": [edge.note for edge in edge_orders]})
    parts.step.artifacts.append(ArtifactData(
        id=EDGES_ARTIFACT_ID, kind="table", title="Each edge against the times",
        caption=f"For each edge of the Causal graph: the Units first at its 'to' Node more "
                f"than {_tolerance_text(tolerance)} before they were first at its 'from' "
                f"Node, and the Units that came back to its 'from' Node after reaching its "
                f"'to' Node.",
        n=units_count, data=edges))


# --- Words ------------------------------------------------------------------------------------


def _rounded_share(share: float | None) -> float | None:
    """A share to three decimal places, as a table shows it; None stays None."""
    if share is None:
        return None
    return round(share, 3)


def _they_are(count: int) -> str:
    """"it is" for one, "they are" for any other count."""
    if count == 1:
        return "it is"
    return "they are"


def _before_outcome_text(outcomes: _Outcomes) -> str:
    """" before its shipped_at", naming the outcome time's column, where one was named;
    nothing otherwise."""
    if outcomes.outcome_time_column is None:
        return ""
    return f" before its {outcomes.outcome_time_column}"


def _left_out_text(name: str, left_out: int, has_times: bool, outcomes: _Outcomes) -> str:
    """The Lineage's sentence on the events of the Node `name` left out by time: `left_out`
    of them, where `has_times` says the Node's events could be checked."""
    not_checked = f"{name}'s events weren't checked against each Unit's outcome"
    if outcomes.outcome_time_column is None:
        return f"{not_checked}: no outcome time is named."
    if not has_times:
        return f"{not_checked}: {name} has no time column."
    limit = "outcome"
    if outcomes.follow_up_days is not None:
        limit = f"outcome or its {count_of(outcomes.follow_up_days, 'follow-up day')}"
    if left_out == 0:
        return f"No {name} event ended after its Unit's {limit}."
    if left_out == 1:
        return f"1 {name} event that ended after its Unit's {limit} is left out."
    return (f"{number_text(left_out)} {name} events that ended after their Unit's {limit} "
            "are left out.")


def _on_the_day_text(lag_days: int, into: str) -> str:
    """Which day a Unit takes a value from a Node with no Unit key: "on the day each Unit was
    first at pick", or that many days before it."""
    if lag_days == 0:
        return f"on the day each Unit was first at {into}"
    return f"{count_of(lag_days, 'day')} before the day each Unit was first at {into}"


def _day_read_text(lag_days: int) -> str:
    """The day a Unit takes a value from a Node with no Unit key, for a column's name: "on the
    day", or "1 day before the day"."""
    if lag_days == 0:
        return "on the day"
    return f"{count_of(lag_days, 'day')} before the day"


def _tolerance_text(tolerance: pd.Timedelta) -> str:
    """The tolerance in hours: "1 hour", "3 hours", "0.5 hours"."""
    hours = tolerance / pd.Timedelta(hours=1)
    return duration_text(hours, "hour")
