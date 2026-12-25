"""One row per Unit for an effects run, from each Node's dataset.

An effects run follows each Unit, such as an order, through the Nodes of a Causal graph. A
Node's dataset holds events, any number per Unit, so before any effect is estimated each
Node's events are collapsed to one row per Unit, and the rows joined on the Unit key:

- from a Node whose dataset carries the Unit key: its last value of each measured column;
  and, only where the graph names them, how many events the Unit had there, whether it had
  any, and the hours from its first start to its last end there.
- from the Node that holds the Target: each Target's last value, and a second Target,
  "reached the end" (yes or no), with the share of Units that never got there.
- from a Node with no Unit key, such as staffing per day: its value on the day the Unit was
  first at the Node the edge points into, less the Run file's lag. Units there on the same
  day share the value, so the day goes in the table too, for standard errors clustered by
  day.

Only what precedes the outcome counts: an event that ends after its Unit's outcome is left out
of that Unit's Predictors, and counted in their Lineage. So is an event with no time, which
can't be shown to come before the outcome: the Unit may have been there by then, so what that
event leaves unknown (how many it had, whether it had any) is missing, not 0 or no. A Unit whose
outcome has no time is left out altogether. From a Node with no Unit key, a Unit
takes the last row of its day stamped no later than its outcome; where the rows' times or the
outcomes' are only dates, the order within a day isn't known, so it takes its day's last row,
and the run warns. Given the Run file's
follow-up days, an outcome counts only within that many days of the Unit's first event, and a
Unit that started too late to be followed for all of them is left out. Each edge is
checked against the times: the share of Units whose times run against it, and the Units that
came back to an earlier Node, are warned about, never refused.

Unit keys are matched as they are written. Where more would match with their spelling set
aside, such as A-01 and a-1, the run warns and never joins them.

Unit keys become integer codes, and the table is built one column at a time by placing each
Unit's value at its code, so no join ever holds two Nodes' events side by side.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

from .cache import code_dtype_of, holds_only_dates
from .clean_dataset import read_unit_key_levels, unit_numbers_in_code_order_of
from .graph import COUNT, DURATION, HAPPENED, event_columns_among, event_columns_of
from .records import ArtifactData, LineageEntry
from .wording import count_of, joined_as_list, they_are
from .refusals import refuse
from .text import duration_text, number_text, percent_text

# The effects step whose work this is (as `workflows` names the steps), for the Lineage.
STEP = "graphs_and_units"
# The second Target every effects run is offered.
REACHED_THE_END = "reached the end"
# How far a Unit's times may run against an edge before they count as against it: clocks that
# disagree a little and events logged late.
EDGE_TOLERANCE = pd.Timedelta(hours=1)
# The share of Units against an edge above which the run warns.
SHARE_AGAINST_WARNED = 0.01
# The Artifacts this module makes; the Lineage cites the first.
NODES_ARTIFACT_ID = "table:units-by-node"
EDGES_ARTIFACT_ID = "table:units-edge-order"
# The Nodes' Artifact's columns on how each Node's Unit keys match the Target's Node's. The
# second is there only where some two Nodes' keys are written two ways.
UNITS_SHARED = "Units shared with the Target's Node"
UNITS_WRITTEN_ANOTHER_WAY = "Units written another way at the Target's Node"
# The Nodes' Artifact's column there only where some event was left out for having no time.
EVENTS_WITHOUT_TIME = "events left out for having no time"
# The Nodes' Artifact's column there only where some Unit was left out of the table.
EVENTS_OF_UNITS_LEFT_OUT = "events of Units left out"
# The Nodes' Artifact's column there only where some event doesn't count, so that a row adds up.
EVENTS_COUNTED = "events that count"
# What to do about keys written two ways, as the warning and the Report say it.
MAKE_KEYS_ALIKE = ("make the keys alike in a Cleaning script, prepare the dataset it changes "
                   "again, and run effects with the new version")
# What two spellings of one key may differ in, as every sentence about them says it.
SPELLING_SET_ASIDE = ("case, spaces, separators, leading zeros and whether a key is a number "
                      "or text")
# How many Unit keys are respelled at once, so their text is never held for every Unit.
KEYS_RESPELLED_AT_ONCE = 50_000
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
    where the dataset has no time. `columns` are the columns the graph names: a measured one is
    read as its last value per Unit, and one named as `graph.event_columns_of` names it, such
    as "pick: count", is made from the Unit's events. `start_column` and `end_column` are
    needed where the hours at the Node are named.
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
class _EdgeOrder:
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

    - `table`: the Units not left out, in first-seen order, numbered from zero;
    - `part_codes`: each Unit's Split part, -1 for none;
    - `graph_names`: the columns the graph names, measured or made from a Node's events, each
      named as on the graph, in table order;
    - `day_columns`: for each edge from a Node with no Unit key, the day each Unit took its
      value, named "<Node>: day read for <Node it points into>", to cluster standard errors
      on;
    - `dropped_out_share`: the share of Units that never reached the end;
    - `has_unmatched_units`: whether some Units seem to be at the Target's Node under another
      spelling of their key, so having no event there doesn't mean they never reached it;
    - `units_left_out`: the Units that started too late to be followed for all the follow-up
      days, and aren't in the table;
    - `units_without_outcome_time`: the other Units left out of the table, because their outcome
      has no time;
    - `untimed_outcomes_warning`: the one of `warnings` that says so, "" where there are none;
    - `warnings`: plain sentences for the Report;
    - `artifacts`: each Node's events by Unit, and each edge against the times;
    - `lineage_entries`: the Lineage of each column in `graph_names`.
    """

    table: pd.DataFrame
    part_codes: np.ndarray
    graph_names: list[str]
    day_columns: list[str]
    dropped_out_share: float
    has_unmatched_units: bool
    units_left_out: int
    units_without_outcome_time: int
    untimed_outcomes_warning: str
    warnings: list[str]
    artifacts: list[ArtifactData]
    lineage_entries: list[LineageEntry]


@dataclass(frozen=True, kw_only=True)
class _NodeSpelling:
    """How one Node of a pair writes its Unit keys.

    - `node`: its name;
    - `example`: a key the pair writes two ways, as the warning quotes this Node's spelling;
    - `keys_merged`: how many of its own different keys would become one with another of its
      keys, a sign that the spellings are different Units;
    - `merged_example`: two of those keys that would become one, as the warning quotes them,
      "" for none.
    """

    node: str
    example: str
    keys_merged: int
    merged_example: str


@dataclass(frozen=True, kw_only=True)
class KeysWrittenTwoWays:
    """Two Nodes whose Unit keys match more often once their spelling is set aside, and how
    many more Units they would then have in common."""

    first: _NodeSpelling
    second: _NodeSpelling
    more_units: int


@dataclass(frozen=True, kw_only=True)
class SecondSpelling:
    """One Node's keys that differ only in spelling from a key every Node holds: how many
    (`keys`), and one of them (`example`) beside the key they all hold (`matched_example`)."""

    node: str
    keys: int
    example: str
    matched_example: str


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
    - `has_untimed_outcome`, by Unit code: whether a followed Unit's outcome has no time,
      where an outcome time was named, so no event can be shown to come before it;
    - `reached`, by Unit code: whether it reached the end (within the follow-up days);
    - `last_counted_times`, by Unit code: the latest time one of its events may end and still
      count, NaT for no limit;
    - `target_rows`, `target_codes`: the row of each Unit's last event at the Node that holds
      the Target, and that Unit's code;
    - `outcome_time_column`: the outcome time's column, None where none was named;
    - `follow_up_days`: the follow-up days used, None for none.
    """

    followed: np.ndarray
    has_untimed_outcome: np.ndarray
    reached: np.ndarray
    last_counted_times: np.ndarray
    target_rows: np.ndarray
    target_codes: np.ndarray
    outcome_time_column: str | None
    follow_up_days: int | None

    @property
    def in_table(self) -> np.ndarray:
        """By Unit code: whether the Unit is in the table."""
        return self.followed & ~self.has_untimed_outcome


@dataclass(frozen=True, kw_only=True)
class _CountedEvents:
    """Which of a Node's events count, and how many of the kept Units' events don't.

    - `mask`: whether each event counts;
    - `too_late`: how many were left out for ending after their Unit's last counted time;
    - `untimed_codes`: the Unit code of each event left out for having no time to check
      against it.
    """

    mask: np.ndarray
    untimed_codes: np.ndarray
    too_late: int = 0


@dataclass(frozen=True, kw_only=True)
class _KeylessRows:
    """The row each Unit takes from a Node with no Unit key, and what its outcome changed.

    - `places`, by Unit code: the row's place among the Node's sorted times, -1 for none;
    - `has_only_later_rows`, by Unit code: whether the Unit takes none only because every row
      of its day came after its outcome;
    - `units_with_earlier_row`: how many Units take an earlier row than their day's last;
    - `date_columns`: the time columns that are only dates, so give no order within a day,
      each with whose it is, such as "staffing's stamped_at";
    - `units_of_unknown_order`: how many Units take a row from their outcome's day where such
      a column leaves the order unknown.
    """

    places: np.ndarray
    has_only_later_rows: np.ndarray
    units_with_earlier_row: int = 0
    date_columns: list[str] = field(default_factory=list)
    units_of_unknown_order: int = 0


@dataclass(frozen=True, kw_only=True)
class _UnitTableParts:
    """What `unit_table_of` builds as it goes.

    - `columns`: the table's columns by name, each a value per Unit code;
    - `graph_names`, `day_columns`: the graph's columns' names and the days', in order;
    - `lineage_entries`: the Lineage of each of the graph's columns;
    - `node_rows`: one row per Node, for the Nodes' Artifact;
    - `warnings`: plain sentences for the Report.
    """

    columns: dict[str, np.ndarray | pd.Series] = field(default_factory=dict)
    graph_names: list[str] = field(default_factory=list)
    day_columns: list[str] = field(default_factory=list)
    lineage_entries: list[LineageEntry] = field(default_factory=list)
    node_rows: list[dict[str, object]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def unit_table_of(nodes: list[NodeEvents], edges: list[tuple[str, str]], *, target_node: str,
                  targets: list[str], outcome_time_column: str | None,
                  follow_up_days: int | None = None, keyless_lag_days: int = 0,
                  tolerance: pd.Timedelta = EDGE_TOLERANCE) -> UnitTable:
    """One row per Unit, from each Node's events, with its Artifacts, Lineage and warnings.

    `edges` are the Causal graph's, as (from, to) Node names. `target_node` names the Node
    that holds the `targets`, columns of its dataset; `outcome_time_column`, `follow_up_days`
    and `keyless_lag_days` come from the Run file's `effects` section. A Unit's events count
    only up to its outcome; `tolerance` is how far a Unit's times may run against an edge
    before they count as against it.

    Each measured column keeps its name on the graph, such as "weight", so no two Nodes may
    measure columns of the same name. A Node with no Unit key, such as staffing, has one edge
    into a Node with one, such as pick, which says the day each Unit takes its values from.
    That day is kept as "staffing: day read for pick". It isn't a Predictor: it is there to
    cluster standard errors on. A column made from a Node's events ("pick: count", "pick:
    happened" or "pick: duration in hours") is made only where the Node's `columns` name it.
    """
    _check_nodes(nodes, edges, target_node, targets, outcome_time_column)
    keyed_events = [node for node in nodes if node.unit_key is not None]
    codes, keys = event_codes_and_keys_of(keyed_events)
    units_count = len(keys)
    present = {name: codes_present(node_codes, units_count)
               for name, node_codes in codes.items()}
    written_two_ways = keys_written_two_ways_of(present, keys)
    del keys
    keyed = {node.node: _keyed_node_of(node, codes[node.node], units_count)
             for node in keyed_events}
    part_codes = _unit_parts_of(keyed, target_node, units_count)
    outcomes = _outcomes_of(keyed[target_node], list(keyed.values()), outcome_time_column,
                            follow_up_days)
    parts = _UnitTableParts()
    by_name = {node.node: node for node in nodes}
    first_counted_times: dict[str, np.ndarray] = {}
    for name, keyed_node in keyed.items():
        counted = _counted_events(keyed_node, outcomes, is_target_node=name == target_node)
        read_by_day = [by_name[source] for source, into in edges
                       if into == name and by_name[source].unit_key is None]
        first_counted_times[name] = _per_unit_times(keyed_node.times, keyed_node.codes,
                                                    counted.mask, units_count, earliest=True)
        _add_node_summary(parts, keyed_node, counted, outcomes, first_counted_times[name],
                          read_by_day)
        if name != target_node:
            _add_node_columns(parts, keyed_node, counted, outcomes)
    _add_key_matches(parts, present, written_two_ways, target_node)
    dropped_out_share = _add_targets(parts, keyed[target_node], targets, outcomes)
    for source, into in edges:
        if by_name[source].unit_key is None and into in keyed:
            _add_keyless_columns(parts, by_name[source], into, first_counted_times[into],
                                 keyless_lag_days, outcomes)
    edge_orders = [_edge_order_of(keyed.get(source), keyed.get(into), source, into, tolerance)
                   for source, into in edges]
    _add_time_warnings(parts, nodes, edge_orders, outcomes, follow_up_days, tolerance)
    untimed_outcomes_warning = _add_untimed_outcomes_warning(parts, outcomes, target_node)
    artifacts = _artifacts_of(parts.node_rows, edge_orders, int(outcomes.in_table.sum()),
                              units_count, tolerance)
    if not outcomes.in_table.all():
        part_codes = part_codes[outcomes.in_table]
        _keep_units(parts, outcomes.in_table)
    return UnitTable(table=pd.DataFrame(parts.columns, copy=False), part_codes=part_codes,
                     graph_names=parts.graph_names, day_columns=parts.day_columns,
                     dropped_out_share=dropped_out_share,
                     has_unmatched_units=_has_unmatched_units(parts.node_rows),
                     units_left_out=int((~outcomes.followed).sum()),
                     units_without_outcome_time=int(outcomes.has_untimed_outcome.sum()),
                     untimed_outcomes_warning=untimed_outcomes_warning,
                     warnings=parts.warnings, artifacts=artifacts,
                     lineage_entries=parts.lineage_entries)


def _has_unmatched_units(node_rows: list[dict[str, object]]) -> bool:
    """Whether any Node's row counts Units written another way at the Target's Node."""
    return any(row.get(UNITS_WRITTEN_ANOTHER_WAY, 0) > 0 for row in node_rows)


def _keep_units(parts: _UnitTableParts, kept: np.ndarray) -> None:
    """Keep, in each column of `parts`, only the Units that `kept` marks."""
    for column, values in parts.columns.items():
        if isinstance(values, pd.Series):
            parts.columns[column] = pd.Series(values.array[kept], copy=False)
        else:
            parts.columns[column] = values[kept]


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


def start_and_end_of(events: pd.DataFrame, attached_dates: list[str]) -> tuple[str, str]:
    """Which of a Node's two date columns is the start and which the end: the start is the
    one that comes first on more of the events, since a dataset may list its end first."""
    first, second = attached_dates
    backward = int((events[second] < events[first]).sum())
    if backward > int((events[first] < events[second]).sum()):
        return second, first
    return first, second


def _check_columns(node: NodeEvents, targets: list[str], outcome_time_column: str | None
                   ) -> None:
    """Refuse a column `node` names that its dataset lacks, the Node holding the Target's
    `targets` and `outcome_time_column` among them; and a time column that holds no times."""
    times = [node.time_column, node.start_column, node.end_column, outcome_time_column]
    from_events = event_columns_among(node.node, node.columns)
    duration = event_columns_of(node.node)[DURATION]
    if duration in from_events and None in (node.start_column, node.end_column):
        refuse(f'"{node.node}" names "{duration}", which needs a start and an end time: '
               "name the column of its dataset that holds each.")
    named = [*times, *targets]
    named += [column for column in node.columns if column not in from_events]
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


def event_codes_and_keys_of(keyed_events: list[NodeEvents]
                            ) -> tuple[dict[str, np.ndarray], np.ndarray]:
    """Each Node's event codes in one shared numbering, and each code's Unit key. Each
    dataset contributes its keys once, in the order events first name them."""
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
    del values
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
    return by_node, keys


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


def codes_present(codes: np.ndarray, count: int) -> np.ndarray:
    """Whether each code below `count` is among `codes`, where -1 stands for no code."""
    # The extra place at -1 takes the events that name no Unit.
    present = np.zeros(count + 1, dtype=bool)
    present[codes] = True
    return present[:count]


def keys_written_two_ways_of(present: dict[str, np.ndarray], keys: np.ndarray,
                             spellings: list[np.ndarray] | None = None
                             ) -> list[KeysWrittenTwoWays]:
    """Each pair of Nodes with Unit keys that differ only in spelling. `present` holds, for
    each Node, whether each Unit is there. A key both Nodes write alike is already matched,
    so only the others are compared, and none is read unless both Nodes have some.
    `spellings` is what `spelling_codes_of` gives, where the caller has it already."""
    respelled = spellings
    found = []
    for first, second in combinations(present, 2):
        only_first = present[first] & ~present[second]
        only_second = present[second] & ~present[first]
        if not (only_first.any() and only_second.any()):
            continue
        if respelled is None:
            respelled = spelling_codes_of(keys)
        # The Nodes' keys are read in the one way that matches more of them.
        shared_spellings = [_shared_codes_of(codes[only_first], codes[only_second])
                            for codes in respelled]
        way = int(np.argmax([len(shared) for shared in shared_spellings]))
        codes, shared = respelled[way], shared_spellings[way]
        if not len(shared):
            continue
        has_example_spelling = codes == shared[0]
        first_key = keys[(only_first & has_example_spelling).argmax()]
        second_key = keys[(only_second & has_example_spelling).argmax()]
        say_type = isinstance(first_key, str) != isinstance(second_key, str)
        found.append(KeysWrittenTwoWays(
            first=_node_spelling_of(first, _example_text(first_key, say_type),
                                    codes, present[first], keys),
            second=_node_spelling_of(second, _example_text(second_key, say_type),
                                     codes, present[second], keys),
            more_units=len(shared)))
    return found


def second_spellings_of(present: dict[str, np.ndarray], keys: np.ndarray,
                        spellings: list[np.ndarray]) -> list[SecondSpelling]:
    """Each Node with keys of its own that differ only in spelling from a key every Node
    holds, as `keys_written_two_ways_of` takes `present` and `keys`. A way of reading them
    that makes two of the keys every Node holds one tells nothing: 1-23 and 12-3 are two."""
    in_all = np.logical_and.reduce(list(present.values()))
    found = []
    for node, is_there in present.items():
        most = 0
        for codes in spellings:
            matched = np.bincount(codes[in_all], minlength=len(keys))
            is_second = is_there & ~in_all & (matched[codes] > 0)
            count = int(is_second.sum())
            if matched.max(initial=0) > 1 or count <= most:
                continue
            most = count
            place = is_second.argmax()
            own, shared = keys[place], keys[(in_all & (codes == codes[place])).argmax()]
            say_type = isinstance(own, str) != isinstance(shared, str)
            best = SecondSpelling(node=node, keys=count, example=_example_text(own, say_type),
                                  matched_example=_example_text(shared, say_type))
        if most:
            found.append(best)
    return found


def _node_spelling_of(node: str, example: str, codes: np.ndarray, is_there: np.ndarray,
                      keys: np.ndarray) -> _NodeSpelling:
    """How `node` writes its Unit keys, those of `keys` that `is_there` marks, whose spellings
    are `codes`, with how many of them another of its keys spells too, and the first two
    such."""
    codes_there = codes[is_there]
    places = np.bincount(codes_there)
    is_repeated = places > 1
    merged_example = ""
    if is_repeated.any():
        first_repeated = codes_there[is_repeated[codes_there].argmax()]
        one, other = keys[np.flatnonzero(is_there & (codes == first_repeated))[:2]]
        say_type = isinstance(one, str) != isinstance(other, str)
        merged_example = (f"{_example_text(one, say_type)} and "
                          f"{_example_text(other, say_type)}")
    return _NodeSpelling(node=node, example=example,
                         keys_merged=int(places[is_repeated].sum()),
                         merged_example=merged_example)


def _shared_codes_of(first: np.ndarray, second: np.ndarray) -> np.ndarray:
    """The codes in both `first` and `second`, neither of them empty."""
    count = int(max(first.max(), second.max())) + 1
    return np.flatnonzero(codes_present(first, count) & codes_present(second, count))


def spelling_codes_of(keys: np.ndarray) -> list[np.ndarray]:
    """Each Unit key's code for its spelling with case, spaces, separators and leading zeros
    set aside, read in two ways: 2024-001 as 2024-1, and as 2024001. Keys are respelled in
    blocks and kept only as hashes, so their text is never held for every Unit."""
    hashes = np.empty((2, len(keys)), dtype=np.uint64)
    for start in range(0, len(keys), KEYS_RESPELLED_AT_ONCE):
        block = slice(start, start + KEYS_RESPELLED_AT_ONCE)
        texts = pd.Series(keys[block], dtype=object).astype(str).str.lower()
        # A number, or its text, without empty decimals: 71.0 is 71.
        texts = texts.str.replace(r"^(-?\d+)\.0$", r"\1", regex=True)
        for way, spelled in enumerate([
                _without_separators(_without_leading_zeros(texts)),
                _without_leading_zeros(_without_separators(texts))]):
            hashes[way, block] = pd.util.hash_array(spelled.to_numpy(dtype=object),
                                                    categorize=False)
    return [pd.factorize(way_hashes)[0].astype(code_dtype_of(len(keys)))
            for way_hashes in hashes]


def _without_separators(texts: pd.Series) -> pd.Series:
    """`texts` with only their letters and digits."""
    return texts.str.replace(r"[\W_]+", "", regex=True)


def _without_leading_zeros(texts: pd.Series) -> pd.Series:
    """`texts` with no zero leading any run of digits in them."""
    return texts.str.replace(r"(?<!\d)0+(?=\d)", "", regex=True)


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
    A row left out of the Split also overrides earlier parts. The Target's Node gives a
    Unit's part and its outcome from the same event."""
    parts = np.full(units_count, -1, dtype=np.int8)
    others = [node for name, node in keyed.items() if name != target_node]
    for node in [*others, keyed[target_node]]:
        event_parts = node.node_events.part_codes
        if event_parts is not None:
            rows, codes = _last_event_rows(node.codes, node.times, node.codes >= 0)
            parts[codes] = event_parts[rows]
    return parts


def _outcomes_of(target: _KeyedNode, keyed: list[_KeyedNode], outcome_time_column: str | None,
                 follow_up_days: int | None) -> _Outcomes:
    """Each Unit's outcome at the Node that holds the Target: its last event there (by time,
    or in the dataset's order where it has no time column), and the outcome time that event
    records, past which no event of the Unit counts. Given follow-up days, an outcome counts
    only within that many days of the Unit's first event at any Node, a Unit with no outcome
    by then counts nothing after it, and a Unit whose first event is fewer days than that
    before the data's last time isn't followed. A Unit whose outcome's event records no
    outcome time is marked, to be left out."""
    units_count = len(target.first_times)
    target_rows, target_codes = _last_event_rows(target.codes, target.times, target.codes >= 0)
    reached = np.zeros(units_count, dtype=bool)
    reached[target_codes] = True
    followed = np.ones(units_count, dtype=bool)
    has_untimed_outcome = np.zeros(units_count, dtype=bool)
    last_counted_times = np.full(units_count, NO_TIME)
    if outcome_time_column is None:
        follow_up_days = None
    else:
        outcome_times = _seconds_of(target.node_events.events, outcome_time_column)
        last_counted_times[target_codes] = outcome_times[target_rows]
        has_untimed_outcome = reached & np.isnat(last_counted_times)
    if follow_up_days is not None:
        # Each Unit's first event at any Node, plus the follow-up days. A comparison with NaT
        # is false, so a Unit with no time anywhere stays followed.
        follow_up_ends = np.fmin.reduce([node.first_times for node in keyed]) + np.timedelta64(
            follow_up_days, "D")
        followed = np.logical_not(follow_up_ends > _data_end_of(keyed))
        has_untimed_outcome &= followed
        reached &= np.logical_not(last_counted_times > follow_up_ends)
        last_counted_times = np.where(reached, last_counted_times, follow_up_ends)
    return _Outcomes(followed=followed, has_untimed_outcome=has_untimed_outcome,
                     reached=reached, last_counted_times=last_counted_times,
                     target_rows=target_rows, target_codes=target_codes,
                     outcome_time_column=outcome_time_column, follow_up_days=follow_up_days)


def _data_end_of(keyed: list[_KeyedNode]) -> np.datetime64:
    """The latest time any event at any Node happened; NaT where no event has a time."""
    last_times = np.fmax.reduce([node.last_times for node in keyed])
    timed = last_times[~np.isnat(last_times)]
    if timed.size == 0:
        return NO_TIME
    return timed.max()


def _counted_events(node: _KeyedNode, outcomes: _Outcomes, *, is_target_node: bool
                    ) -> _CountedEvents:
    """Which of `node`'s events count: those that name a kept Unit and end no later than that
    Unit's last counted time (all of them where it has none, or the Node has no time column).
    One with no time can't be shown to, so it doesn't count; but at the Target's Node, whose
    events give the outcome and no Predictor, there is nothing to show."""
    named = node.codes >= 0
    codes = np.where(named, node.codes, 0)
    counted = named & outcomes.in_table[codes]
    if node.end_times is None:
        return _CountedEvents(mask=counted, untimed_codes=codes[:0])
    limits = outcomes.last_counted_times[codes]
    too_late = counted & (node.end_times > limits)
    has_no_time = np.zeros(len(codes), dtype=bool)
    if not is_target_node:
        has_no_time = counted & np.isnat(node.end_times) & ~np.isnat(limits)
    return _CountedEvents(mask=counted & ~too_late & ~has_no_time,
                          too_late=int(too_late.sum()), untimed_codes=codes[has_no_time])


def _last_event_rows(codes: np.ndarray, times: np.ndarray | None, mask: np.ndarray
                     ) -> tuple[np.ndarray, np.ndarray]:
    """The row of each code's last event among those `mask` keeps, by time (an event with no
    time before any with one; rows in the dataset's order where there are no times), and the
    code of each, in code order."""
    rows = np.flatnonzero(mask)
    if rows.size == 0:
        return rows, rows
    row_codes = codes[rows]
    if (row_codes[1:] > row_codes[:-1]).all():
        return rows, row_codes
    if times is None:
        order = np.argsort(row_codes, kind="stable")
    else:
        # As a number, a missing time is the smallest, so it sorts first.
        order = np.lexsort((times[rows].view("int64"), row_codes))
    rows = rows[order]
    row_codes = row_codes[order]
    is_last = np.append(row_codes[1:] != row_codes[:-1], True)
    return rows[is_last], row_codes[is_last]


def _values_by_unit(values: pd.Series, rows: np.ndarray, codes: np.ndarray,
                    units_count: int) -> pd.Series:
    """The values at `rows`, each placed at its Unit's code; missing for every other Unit."""
    return values.iloc[rows].set_axis(codes).reindex(pd.RangeIndex(units_count))


# --- The columns ------------------------------------------------------------------------------


def _add_node_summary(parts: _UnitTableParts, node: _KeyedNode, counted: _CountedEvents,
                      outcomes: _Outcomes, first_counted_times: np.ndarray,
                      read_by_day: list[NodeEvents]) -> None:
    """Add `node`'s row of the Nodes' Artifact, and warn of events that name no Unit, and of
    those left out for having no time with the Units they leave without a value. The Nodes
    `read_by_day`, with no Unit key, give each Unit their values on the day of its first event
    that counts here, in `first_counted_times`. The events that ended late are None, a blank,
    where no outcome time was named, so nothing was checked."""
    events = node.node_events
    too_late = None if outcomes.outcome_time_column is None else counted.too_late
    unnamed = int((node.codes < 0).sum())
    parts.node_rows.append({
        "Node": events.node, "Unit key": events.unit_key, "events": len(node.codes),
        "events naming no Unit": unnamed,
        "events left out for ending after the outcome": too_late,
        EVENTS_WITHOUT_TIME: len(counted.untimed_codes),
        EVENTS_OF_UNITS_LEFT_OUT: int(
            np.count_nonzero(~outcomes.in_table[node.codes[node.codes >= 0]])),
        EVENTS_COUNTED: int(np.count_nonzero(counted.mask)),
        "Units with an event counted": int(
            np.count_nonzero(np.bincount(node.codes[counted.mask])))})
    if unnamed:
        parts.warnings.append(f"{count_of(unnamed, f'{events.node} event')} name no Unit in "
                              f"{events.unit_key}, so they are left out.")
    if len(counted.untimed_codes):
        checked_column, shown = events.end_column, "end shows it ended"
        if checked_column is None:
            checked_column, shown = events.time_column, "time shows it came"
        left_out = _events_without_time_text(events.node, len(counted.untimed_codes),
                                             f"no time in {checked_column}")
        without_value = _units_without_value_text(node, counted, first_counted_times,
                                                  read_by_day)
        parts.warnings.append(f"{left_out}: an event counts only where its {shown} no later "
                              f"than its Unit's {_limit_text(outcomes)}.{without_value}")


def _add_key_matches(parts: _UnitTableParts, present: dict[str, np.ndarray],
                     written_two_ways: list[KeysWrittenTwoWays], target_node: str) -> None:
    """Add to each Node's row the Units it shares with the Target's Node and, where any two
    Nodes' keys are written two ways, those written another way there; and warn of each such
    pair of Nodes."""
    units_another_way = {}
    for pair in written_two_ways:
        parts.warnings.append(_written_two_ways_text(pair))
        if pair.first.node == target_node:
            units_another_way[pair.second.node] = pair.more_units
        elif pair.second.node == target_node:
            units_another_way[pair.first.node] = pair.more_units
    for row in parts.node_rows:
        name = row["Node"]
        row[UNITS_SHARED] = int((present[name] & present[target_node]).sum())
        if written_two_ways:
            row[UNITS_WRITTEN_ANOTHER_WAY] = units_another_way.get(name, 0)


def _add_node_columns(parts: _UnitTableParts, node: _KeyedNode, counted: _CountedEvents,
                      outcomes: _Outcomes) -> None:
    """Add `node`'s columns, one value per Unit from the events `counted`: the last value of
    each measured column, and each column it names from its events."""
    events = node.node_events
    name = events.node
    units_count = len(outcomes.followed)
    from_events = event_columns_among(name, events.columns)
    before = _before_outcome_text(outcomes)
    left_out_text = _left_out_text(name, counted, node.end_times is not None, outcomes,
                                   "came" if events.end_column is None else "ended")
    raw = [column for column in (events.unit_key, events.time_column, events.end_column)
           if column is not None]
    rows, codes = _last_event_rows(node.codes, node.times, counted.mask)
    for column in events.columns:
        if column in from_events:
            holds = from_events[column]
            values, how = _made_from_events(node, counted, holds, outcomes)
            starts = [events.start_column] if holds == DURATION else []
            _add_graph_column(parts, column, values, reason=f"{how} {left_out_text}",
                              raw_columns=list(dict.fromkeys([*raw, *starts])))
            continue
        _add_graph_column(
            parts, column, _values_by_unit(events.events[column], rows, codes, units_count),
            reason=f"Each Unit's {column} at its last {name} event{before}. {left_out_text}",
            raw_columns=[*raw, column])


def _made_from_events(node: _KeyedNode, counted: _CountedEvents, holds: str,
                      outcomes: _Outcomes) -> tuple[np.ndarray, str]:
    """The column made from `node`'s events `counted` that `holds` names, one value per Unit
    code, and its Lineage's sentence on how, which says what a Unit whose events all came
    after its outcome has."""
    events = node.node_events
    before = _before_outcome_text(outcomes)
    never_there = "a Unit never there"
    if outcomes.outcome_time_column is not None and node.end_times is not None:
        never_there += f", or there only after its {_limit_text(outcomes)}"
    if holds == DURATION:
        return _hours_at_node(node, counted.mask), (
            f"The hours from each Unit's first start ({events.start_column}) to its last end "
            f"({events.end_column}) over all its {events.node} events{before}, the time "
            "between events included. A Unit with no event there that counts has no duration: "
            "it is missing, not 0.")
    counts = _event_counts_of(node, counted)
    is_unknown = _units_without_value(counts, counted, holds)
    if holds == HAPPENED:
        values = counts > 0
        how = (f"Whether each Unit had any {events.node} event{before}: no for "
               f"{never_there}")
        why_missing = ("for a Unit that had an event there with no time and none that counts, "
                       "since it may have been there")
    else:
        values = counts
        how = (f"How many {events.node} events each Unit had{before}: 0 for "
               f"{never_there}")
        why_missing = ("for a Unit that had an event there with no time, since its number "
                       "isn't known")
    if not is_unknown.any():
        return values, f"{how}."
    return np.where(is_unknown, np.nan, values), f"{how}, and missing {why_missing}."


def _event_counts_of(node: _KeyedNode, counted: _CountedEvents) -> np.ndarray:
    """How many of `node`'s events count for each Unit, by Unit code."""
    return np.bincount(node.codes[counted.mask], minlength=len(node.first_times))


def _units_without_value(counts: np.ndarray, counted: _CountedEvents,
                         holds: str | None) -> np.ndarray:
    """By Unit code, whether events left out for having no time leave a Unit without the value
    `holds` names (None for a measured column), given its `counts` of events that count. Any
    such event leaves its count unknown. Every other value is there where some event
    counts."""
    is_unknown = np.zeros(len(counts), dtype=bool)
    is_unknown[counted.untimed_codes] = True
    if holds == COUNT:
        return is_unknown
    return is_unknown & (counts == 0)


def _hours_at_node(node: _KeyedNode, counted: np.ndarray) -> np.ndarray:
    """The hours from each Unit's first start to its last end at `node`, over the events
    `counted`, by Unit code; NaN for a Unit with none."""
    events = node.node_events
    units_count = len(node.first_times)
    starts = _per_unit_times(_seconds_of(events.events, events.start_column), node.codes,
                             counted, units_count, earliest=True)
    ends = _per_unit_times(node.end_times, node.codes, counted, units_count, earliest=False)
    return (ends - starts) / np.timedelta64(1, "h")


def _add_graph_column(parts: _UnitTableParts, column: str, values: np.ndarray | pd.Series, *,
                      reason: str, raw_columns: list[str]) -> None:
    """Add one of the graph's columns to the table under its name there, with its Lineage,
    which cites the Nodes' Artifact. The drawn graph, which names each Node's columns, is the
    Decision that accepts it, so no Proposal is asked."""
    parts.columns[column] = values
    parts.graph_names.append(column)
    parts.lineage_entries.append(LineageEntry(
        column=column, step=STEP, reason=reason, raw_columns=raw_columns,
        artifact_id=NODES_ARTIFACT_ID))


def _add_targets(parts: _UnitTableParts, target: _KeyedNode, targets: list[str],
                 outcomes: _Outcomes) -> float:
    """Add each Target, its value at the Unit's last event at the Node that holds it (missing
    for a Unit that didn't reach the end), and "reached the end"; return the share of
    the Units kept that never reached it."""
    units_count = len(outcomes.followed)
    for column in targets:
        values = _values_by_unit(target.node_events.events[column], outcomes.target_rows,
                                 outcomes.target_codes, units_count)
        parts.columns[column] = values.where(outcomes.reached)
    parts.columns[REACHED_THE_END] = outcomes.reached
    kept = int(outcomes.in_table.sum())
    reached = int((outcomes.reached & outcomes.in_table).sum())
    if kept == 0:
        return 0.0
    return 1 - reached / kept


def _add_keyless_columns(parts: _UnitTableParts, keyless: NodeEvents, into: str,
                         first_times: np.ndarray, lag_days: int, outcomes: _Outcomes) -> None:
    """Add, for each measured column of `keyless`, a Node with no Unit key, its value on the
    day each Unit was first at `into`, less `lag_days`: its last value that day no later than
    the Unit's outcome. Add that day too, to cluster on. Warn of days with several rows, of
    rows kept out for coming after an outcome, and of Units whose day has no value."""
    units_count = len(first_times)
    unit_days = (first_times.astype("datetime64[D]") - np.timedelta64(lag_days, "D")).astype(
        SECONDS)
    times = _seconds_of(keyless.events, keyless.time_column)
    # A missing time sorts last, so cutting the order short leaves it out.
    order = np.argsort(times, kind="stable")[:np.count_nonzero(~np.isnat(times))]
    times = times[order]
    days, rows_a_day = np.unique(times.astype("datetime64[D]"), return_counts=True)
    with_a_day = ~np.isnat(unit_days)
    name = keyless.node
    crowded_days = int((rows_a_day > 1).sum())
    taken = _keyless_rows_of(keyless, times, unit_days, outcomes)
    if crowded_days:
        up_to_outcome = ""
        if outcomes.outcome_time_column is not None and not taken.date_columns:
            up_to_outcome = f", or the last one up to its {_limit_text(outcomes)}"
        parts.warnings.append(
            f"{name} has more than one row on {number_text(crowded_days)} of its "
            f"{number_text(len(days))} days, such as "
            f"one per site. A Node with no Unit key is read as one row a day, so each Unit "
            f"takes its day's last row (by time, then by its place in the file)"
            f"{up_to_outcome}, whatever "
            f"else that row holds: a Unit may take another site's value.")
    outcome_text = _keyless_outcome_text(name, taken, outcomes)
    if outcome_text:
        parts.warnings.append(outcome_text)
    codes = np.flatnonzero(taken.places >= 0)
    rows = order[taken.places[codes]]
    on_the_day = _on_the_day_text(lag_days, into)
    for column in keyless.columns:
        values = _values_by_unit(keyless.events[column], rows, codes, units_count)
        _add_graph_column(
            parts, column, values,
            reason=f"{name}'s {column} {on_the_day}, joined by day: {name} has no Unit "
                   f"key. {outcome_text}".rstrip(),
            raw_columns=[keyless.time_column, column])
        missing = int((with_a_day & ~taken.has_only_later_rows
                       & values.isna().to_numpy()).sum())
        if missing:
            parts.warnings.append(
                f"{name} had no {column} {_day_read_text(lag_days)} at {into} for "
                f"{number_text(missing)} of the {number_text(int(with_a_day.sum()))} Units "
                f"that were at {into}, so their {name}: {column} {_day_read_text(lag_days)} "
                f"at {into} is missing.")
    day_column = f"{name}: day read for {into}"
    parts.columns[day_column] = unit_days
    parts.day_columns.append(day_column)


def _keyless_rows_of(keyless: NodeEvents, times: np.ndarray, unit_days: np.ndarray,
                     outcomes: _Outcomes) -> _KeylessRows:
    """The row of `keyless`, whose sorted times are `times`, that each Unit takes: the last on
    its day in `unit_days` that is no later than its outcome. Where the rows' times or the
    outcomes' are only dates, their order within the day isn't known, so each Unit takes its
    day's last row."""
    last_places = _last_places_on(times, unit_days, NO_TIME)
    no_units = np.zeros(len(unit_days), dtype=bool)
    if outcomes.outcome_time_column is None:
        return _KeylessRows(places=last_places, has_only_later_rows=no_units)
    limits = outcomes.last_counted_times
    date_columns = []
    if holds_only_dates(times):
        date_columns.append(f"{keyless.node}'s {keyless.time_column}")
    if holds_only_dates(limits[outcomes.reached]):
        date_columns.append(f"the outcome's {outcomes.outcome_time_column}")
    if date_columns:
        on_outcome_day = (outcomes.reached & (last_places >= 0)
                          & (limits.astype("datetime64[D]") == unit_days))
        return _KeylessRows(places=last_places, has_only_later_rows=no_units,
                            date_columns=date_columns,
                            units_of_unknown_order=int(on_outcome_day.sum()))
    places = _last_places_on(times, unit_days, limits)
    took_earlier_row = (places >= 0) & (places < last_places)
    return _KeylessRows(places=places,
                        has_only_later_rows=(places < 0) & (last_places >= 0),
                        units_with_earlier_row=int(took_earlier_row.sum()))


def _last_places_on(times: np.ndarray, days: np.ndarray,
                    limits: np.ndarray | np.datetime64) -> np.ndarray:
    """For each of `days`, the place in the sorted `times` of the last one that day and no
    later than its limit (NaT for no limit); -1 for none, or for a missing day."""
    day_ends = days + np.timedelta64(1, "D") - np.timedelta64(1, "s")
    # A comparison with NaT is false, so a missing limit gives the day's end.
    ends = np.where(limits < day_ends, limits, day_ends)
    places = np.searchsorted(times, ends, side="right") - 1
    return np.where(places >= np.searchsorted(times, days, side="left"), places, -1)


# --- Time order -------------------------------------------------------------------------------


def _edge_order_of(from_node: _KeyedNode | None, into_node: _KeyedNode | None,
                   from_name: str, into_name: str, tolerance: pd.Timedelta) -> _EdgeOrder:
    """The edge `from_name` -> `into_name` against each Unit's first and last times at its two
    Nodes: one subtraction over every Unit."""
    note = _why_edge_unchecked(from_name, from_node)
    if not note:
        note = _why_edge_unchecked(into_name, into_node)
    if note:
        return _EdgeOrder(from_node=from_name, into_node=into_name, units_with_both_times=0,
                          units_against=0, share_against=None, units_returned=0, note=note)
    both = ~np.isnat(from_node.first_times) & ~np.isnat(into_node.first_times)
    with_both = int(both.sum())
    if with_both == 0:
        return _EdgeOrder(from_node=from_name, into_node=into_name, units_with_both_times=0,
                          units_against=0, share_against=None, units_returned=0,
                          note=f"No Unit has a time at both {from_name} and {into_name}.")
    into_first = into_node.first_times[both]
    leeway = tolerance.to_timedelta64()
    against = into_first - from_node.first_times[both] < -leeway
    # A Unit came back when it was at `from_node` before `into_node` and again after; one
    # first at `into_node` is already counted against the edge.
    returned = ~against & (from_node.last_times[both] > into_first + leeway)
    return _EdgeOrder(from_node=from_name, into_node=into_name,
                      units_with_both_times=with_both, units_against=int(against.sum()),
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
                       edge_orders: list[_EdgeOrder], outcomes: _Outcomes,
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
    all_count = "they all count"
    if outcomes.outcome_time_column is not None:
        all_count += ", and some may have come after their Unit's outcome"
    for node in nodes:
        if node.unit_key is not None and node.time_column is None:
            parts.warnings.append(f"{node.node} has no time column, so its events couldn't be "
                                  f"checked against the outcome or the edges: {all_count}.")
    for edge in edge_orders:
        _add_edge_warnings(parts, edge, tolerance)
    units_left_out = int((~outcomes.followed).sum())
    if units_left_out:
        days = count_of(follow_up_days, "day")
        parts.warnings.append(
            f"{count_of(units_left_out, 'Unit')} started less than {days} before the data's "
            f"last time, too late to be followed for all the {days} the Run file's "
            f"follow_up_days asks for, so {they_are(units_left_out)} left out.")


def _add_untimed_outcomes_warning(parts: _UnitTableParts, outcomes: _Outcomes,
                                  target_node: str) -> str:
    """Warn of the Units left out because their outcome has no time, and return the warning;
    "" where there are none."""
    count = int(outcomes.has_untimed_outcome.sum())
    if count == 0:
        return ""
    warning = _untimed_outcomes_text(count, target_node, outcomes.outcome_time_column)
    parts.warnings.append(warning)
    return warning


def _add_edge_warnings(parts: _UnitTableParts, edge: _EdgeOrder,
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


def _artifacts_of(node_rows: list[dict[str, object]], edge_orders: list[_EdgeOrder],
                  units_count: int, units_seen: int,
                  tolerance: pd.Timedelta) -> list[ArtifactData]:
    """The Nodes' Artifact, one row per Node, and the edges' Artifact, one row per edge.
    `units_count` of the data's `units_seen` Units are in the table."""
    node_table = pd.DataFrame(node_rows)
    if not node_table[EVENTS_WITHOUT_TIME].any():
        node_table = node_table.drop(columns=EVENTS_WITHOUT_TIME)
    if (node_table[EVENTS_COUNTED] == node_table["events"]).all():
        node_table = node_table.drop(columns=EVENTS_COUNTED)
    if units_count == units_seen:
        node_table = node_table.drop(columns=EVENTS_OF_UNITS_LEFT_OUT)
    caption = ("For each Node whose dataset names Units: its events, those naming no Unit, "
               "those left out for coming or ending after their Unit's outcome time (blank "
               "where no outcome time is named), and the Units with an event counted. Then "
               "the Units whose key, as written, is also at the Target's Node, including any "
               "with no event counted; the Target's Node's own row has all its Units.")
    if EVENTS_WITHOUT_TIME in node_table.columns:
        caption += (" An event left out for having no time can't be shown to come before its "
                    "Unit's outcome. For a Node whose hours the graph names, that is an event "
                    "with no end time.")
    if EVENTS_OF_UNITS_LEFT_OUT in node_table.columns:
        caption += (" The events of Units left out are those of the Units in no estimate, "
                    "whose outcome has no time or who couldn't be followed for all the "
                    "follow-up days. Besides events, which counts every event, no other "
                    "column counts them, except that the Units shared with the Target's Node "
                    "include theirs.")
    if EVENTS_COUNTED in node_table.columns:
        caption += (" The events that count are the rest: a Node's events = those naming no "
                    "Unit + those in each left-out column + those that count.")
    if UNITS_WRITTEN_ANOTHER_WAY in node_table.columns:
        caption += (" The last column counts the Units that seem to be at the Target's Node "
                    "under another spelling, which weren't matched; it is 0 for the Target's "
                    "Node itself.")
    nodes = ArtifactData(
        id=NODES_ARTIFACT_ID, kind="table", title="Each Node's events, by Unit",
        caption=caption, n=units_count, data=node_table)
    edge_table = pd.DataFrame({
        "from": [edge.from_node for edge in edge_orders],
        "to": [edge.into_node for edge in edge_orders],
        "Units with a time at both": [edge.units_with_both_times for edge in edge_orders],
        "Units at 'to' first, beyond the leeway": [edge.units_against for edge in edge_orders],
        "share at 'to' first, beyond the leeway": [_rounded_share(edge.share_against)
                                                    for edge in edge_orders],
        "Units back at 'from' after 'to'": [edge.units_returned for edge in edge_orders],
        "note": [edge.note for edge in edge_orders]})
    edges = ArtifactData(
        id=EDGES_ARTIFACT_ID, kind="table", title="Each edge against the times",
        caption=f"For each edge of the Causal graph: the Units first at its 'to' Node more "
                f"than {_tolerance_text(tolerance)} before they were first at its 'from' "
                f"Node, and the Units that came back to its 'from' Node after reaching its "
                f"'to' Node.",
        n=units_count, data=edge_table)
    return [nodes, edges]


# --- Words ------------------------------------------------------------------------------------


def _rounded_share(share: float | None) -> float | None:
    """A share to three decimal places, as a table shows it; None stays None."""
    if share is None:
        return None
    return round(share, 3)


def _example_text(key: object, say_type: bool) -> str:
    """One Unit key as a warning quotes it: "A-01", or, where `say_type` says a number stands
    against text, the number 71 or the text "71"."""
    if not say_type:
        return f'"{key}"'
    if isinstance(key, str):
        return f'the text "{key}"'
    return f"the number {str(key).removesuffix('.0')}"


def merged_keys_texts(pair: KeysWrittenTwoWays) -> list[str]:
    """For each side of `pair` with different keys of its own that would become one, how many
    and two such; none where neither has any."""
    return [f"{count_of(side.keys_merged, 'different key')} at {side.node}, such as "
            f"{side.merged_example},"
            for side in (pair.first, pair.second) if side.keys_merged]


def _written_two_ways_text(pair: KeysWrittenTwoWays) -> str:
    """The warning that two Nodes seem to write the same Units' keys two ways, with whether
    either has different keys of its own that would become one."""
    first, second = pair.first, pair.second
    merged = merged_keys_texts(pair)
    if merged:
        advice = (f"But {' and '.join(merged)} would then no longer be told apart, "
                  f"a sign that these spellings can be different Units. Check them. "
                  f"Only where they name the same Unit, {MAKE_KEYS_ALIKE}.")
    else:
        advice = (f"Neither dataset has two keys of its own that differ only in these ways. "
                  f"If they are the same Units, {MAKE_KEYS_ALIKE}.")
    return (f"Unit keys may be written two ways at {first.node} and {second.node}. Ignoring "
            f"{SPELLING_SET_ASIDE}, they would have "
            f"{count_of(pair.more_units, 'more Unit')} in common than as written, such as "
            f"{first.example} at {first.node} and {second.example} at {second.node}. Keys "
            f"written differently are never joined, so if they are the same Unit, it would "
            f"count as two. {advice}")


def without_end_text(has_unmatched_units: bool) -> str:
    """What is said of the Units with no event at the end: "hadn't reached the end", or, where
    `has_unmatched_units` (as `UnitTable` names it), that some may not have been matched."""
    if has_unmatched_units:
        return ("weren't matched at the end, because their keys seem to be written another "
                "way there, or hadn't reached it")
    return "hadn't reached the end"


def _untimed_outcomes_text(count: int, last_node: str, column: str) -> str:
    """The one description of the `count` Units left out because their row at `last_node`, the
    Node that holds the Target, has no time in `column`, with what to do about a blank."""
    return (f"{count_of(count, 'Unit')} {_has_or_have(count)} a row at {last_node}, the last "
            f"Node, with no time in {column}, so nothing shows which events came before the "
            f"outcome: {they_are(count)} left out of every estimate. If a blank {column} means "
            f"that the Unit hadn't got there yet, take its row out of that dataset: the run "
            f"then follows the Unit as one that hadn't reached the end.")


def _has_or_have(count: int) -> str:
    """"has" for one, "have" for any other count."""
    if count == 1:
        return "has"
    return "have"


def _before_outcome_text(outcomes: _Outcomes) -> str:
    """" before its shipped_at", naming the outcome time's column, where one was named;
    nothing otherwise."""
    if outcomes.outcome_time_column is None:
        return ""
    return f" before its {outcomes.outcome_time_column}"


def _left_out_text(name: str, counted: _CountedEvents, has_times: bool, outcomes: _Outcomes,
                   came_or_ended: str) -> str:
    """The Lineage's sentences on the events of the Node `name` left out by time, as `counted`
    counts them, where `has_times` says the Node's events could be checked. `came_or_ended` is
    "came" for events with one time, "ended" for those with a start and an end."""
    not_checked = f"{name}'s events weren't checked against each Unit's outcome"
    if outcomes.outcome_time_column is None:
        return f"{not_checked}: no outcome time is named."
    if not has_times:
        return f"{not_checked}: {name} has no time column."
    limit = _limit_text(outcomes)
    without_time_text = ""
    if len(counted.untimed_codes):
        no_time = "no end time" if came_or_ended == "ended" else "no time"
        left_out = _events_without_time_text(name, len(counted.untimed_codes), no_time)
        without_time_text = f" {left_out}."
    if counted.too_late == 0:
        return f"No {name} event {came_or_ended} after its Unit's {limit}.{without_time_text}"
    if counted.too_late == 1:
        return (f"1 {name} event that {came_or_ended} after its Unit's {limit} is left out."
                f"{without_time_text}")
    return (f"{number_text(counted.too_late)} {name} events that {came_or_ended} after their "
            f"Unit's {limit} are left out.{without_time_text}")


def _events_without_time_text(name: str, count: int, no_time: str) -> str:
    """That `count` events of the Node `name` are left out for having no time, with no full
    stop. `no_time` is "no time", "no end time", or "no time" and the column it is missing
    from."""
    return (f"{count_of(count, f'{name} event')} {_has_or_have(count)} {no_time}, so "
            f"{they_are(count)} left out")


def _units_without_value_text(node: _KeyedNode, counted: _CountedEvents,
                              first_counted_times: np.ndarray,
                              read_by_day: list[NodeEvents]) -> str:
    """The sentences, after a space, on how many of the run's Units `node`'s events left out
    for having no time leave without a value in its columns, and in those of the Nodes
    `read_by_day`, which have no day to be read on; "" for none."""
    events = node.node_events
    from_events = event_columns_among(events.node, events.columns)
    counts = _event_counts_of(node, counted)
    columns_by_units: dict[int, list[str]] = {}
    for column in events.columns:
        without_value = _units_without_value(counts, counted, from_events.get(column))
        columns_by_units.setdefault(int(without_value.sum()), []).append(column)
    untimed_units = np.unique(counted.untimed_codes)
    without_day = int(np.isnat(first_counted_times[untimed_units]).sum())
    for keyless in read_by_day:
        columns_by_units.setdefault(without_day, []).extend(
            f"{keyless.node}'s {column}" for column in keyless.columns)
    without = [f"{count_of(units, 'Unit')} with no value for {joined_as_list(columns)}"
               for units, columns in columns_by_units.items() if units]
    if not without:
        return ""
    by_day = ""
    if without_day and read_by_day:
        names = joined_as_list([keyless.node for keyless in read_by_day])
        by_day = (f" A Unit's values from {names} are those of the day of its first "
                  f"{events.node} event that counts.")
    return (f" Among all the run's Units, that leaves {'; '.join(without)}.{by_day} An "
            "estimate that uses such a column leaves those Units out of its model.")


def _limit_text(outcomes: _Outcomes) -> str:
    """What a Unit's events may not come after: "outcome", or "outcome or the end of its
    30 follow-up days"."""
    if outcomes.follow_up_days is None:
        return "outcome"
    return f"outcome or the end of its {count_of(outcomes.follow_up_days, 'follow-up day')}"


def _keyless_outcome_text(name: str, taken: _KeylessRows, outcomes: _Outcomes) -> str:
    """The sentences on the Units whose row of `name`, a Node with no Unit key, their outcome
    changed or may have come before; "" for none."""
    if taken.units_of_unknown_order:
        return (f"There are only dates in {joined_as_list(taken.date_columns)}, with no time "
                f"of day, so the order within the day isn't known: "
                f"{count_of(taken.units_of_unknown_order, 'Unit')} took a {name} row from the "
                f"day of the outcome, and that row may have come after it. Attach times of "
                f"day. Or set the Run file's effects.keyless_lag_days to 1: each estimate "
                f"then asks about {name} the day before, not the same day.")
    of_the_units = f"of the {number_text(int(outcomes.in_table.sum()))} Units"
    counts = []
    if taken.units_with_earlier_row:
        counts.append(f"{number_text(taken.units_with_earlier_row)} {of_the_units} took an "
                      f"earlier row of the same day")
    units_without_row = int(taken.has_only_later_rows.sum())
    if units_without_row:
        counts.append(f"{number_text(units_without_row)} {of_the_units} had no earlier row "
                      f"that day, so no value from {name}: an estimate that uses it leaves "
                      f"them out of its model")
    if not counts:
        return ""
    if outcomes.follow_up_days is not None:
        days = count_of(outcomes.follow_up_days, "follow-up day")
        return (f"A {name} row stamped after a Unit's outcome, or after the end of its {days}, "
                f"whichever comes first, isn't read for that Unit: {joined_as_list(counts)}.")
    return (f"A {name} row stamped after a Unit's outcome isn't read for that Unit, since the "
            f"outcome was already settled by then: {joined_as_list(counts)}.")


def _on_the_day_text(lag_days: int, into: str) -> str:
    """Which day a Unit takes a value from a Node with no Unit key: "on the day each Unit was
    first at pick", or that many days before it."""
    if lag_days == 0:
        return f"on the day each Unit was first at {into}"
    return f"{count_of(lag_days, 'day')} before the day each Unit was first at {into}"


def _day_read_text(lag_days: int) -> str:
    """The day a Unit takes a value from a Node with no Unit key, as the warning of its missing
    values says it: "on the day", or "1 day before the day"."""
    if lag_days == 0:
        return "on the day"
    return f"{count_of(lag_days, 'day')} before the day"


def _tolerance_text(tolerance: pd.Timedelta) -> str:
    """The tolerance in hours: "1 hour", "3 hours", "0.5 hours"."""
    hours = tolerance / pd.Timedelta(hours=1)
    return duration_text(hours, "hour")
