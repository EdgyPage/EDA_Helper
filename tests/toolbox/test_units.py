"""Units across Nodes, `eda_helper/units.py`: one row per Unit for an effects run, from each
Node's dataset, on synthetic three-Node data with a keyless staffing Node.

The small data, by hand: four orders, u1 to u4, placed at the order Node, picked at the pick
Node (with a start and an end), and shipped at the ship Node, whose `on_time` is the Target.
u2 has a pick event days after it shipped, which must not count; u3 was picked two hours
before it was placed, against the edge order -> pick; u4 was never picked or shipped. The
staffing Node has no Unit key: one row per day.
"""

from __future__ import annotations

import dataclasses
import re
import tracemalloc
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import scaling
from eda_helper import cache, links, units
from eda_helper.refusals import Refused

EDGES = [("order", "pick"), ("pick", "ship"), ("staffing", "pick")]


def _times(*texts: str | None) -> pd.Series:
    """Timestamps as a Clean dataset holds them, at one-second resolution."""
    return pd.Series(pd.to_datetime(list(texts))).astype("datetime64[s]")


def _nodes() -> list[units.NodeEvents]:
    """The four Nodes' datasets of the small data the module docstring describes."""
    order = pd.DataFrame({
        "order_id": ["u1", "u2", "u3", "u4"],
        "placed_at": _times("2025-01-01 08:00", "2025-01-01 09:00", "2025-01-02 08:00",
                            "2025-01-02 10:00"),
        "amount": [10.0, 20.0, 30.0, 40.0]})
    pick = pd.DataFrame({
        "order_id": ["u1", "u2", "u1", "u3", "u2"],
        "picked_at": _times("2025-01-01 10:00", "2025-01-01 11:00", "2025-01-01 12:00",
                            "2025-01-02 06:00", "2025-01-05 09:00"),
        "pick_end": _times("2025-01-01 11:00", "2025-01-01 13:00", "2025-01-01 12:30",
                           "2025-01-02 07:30", "2025-01-05 10:00"),
        "weight": [1.0, 2.0, 1.5, 3.0, 9.0]})
    ship = pd.DataFrame({
        "order_id": ["u1", "u2", "u3"],
        "shipped_at": _times("2025-01-02 09:00", "2025-01-02 12:00", "2025-01-03 08:00"),
        "on_time": [1.0, 0.0, 1.0]})
    staffing = pd.DataFrame({
        "day": _times("2024-12-31", "2025-01-01", "2025-01-02", "2025-01-03"),
        "staff": [5.0, 7.0, 9.0, 11.0]})
    return [
        units.NodeEvents(node="order", events=order, unit_key="order_id",
                         time_column="placed_at", columns=["amount"]),
        units.NodeEvents(node="pick", events=pick, unit_key="order_id", time_column="picked_at",
                         columns=["weight"], start_column="picked_at", end_column="pick_end"),
        units.NodeEvents(node="ship", events=ship, unit_key="order_id",
                         time_column="shipped_at", columns=["on_time"]),
        units.NodeEvents(node="staffing", events=staffing, unit_key=None, time_column="day",
                         columns=["staff"]),
    ]


def _pick_naming(*made: str, nodes: list[units.NodeEvents] | None = None
                 ) -> list[units.NodeEvents]:
    """The small data's Nodes, or `nodes`, with the pick Node naming the columns `made` from
    its events after its measured one."""
    named = _nodes() if nodes is None else nodes
    named[1] = dataclasses.replace(named[1], columns=["weight", *made])
    return named


def _unit_table(nodes: list[units.NodeEvents] | None = None, **changes: object
                ) -> units.UnitTable:
    """The Unit table of the small data, or of `nodes`, with the ship Node's `on_time` as the
    Target and `shipped_at` as its outcome time, each argument in `changes` put in place of
    the one given here."""
    arguments: dict[str, object] = {"target_node": "ship", "targets": ["on_time"],
                                    "outcome_time_column": "shipped_at"}
    arguments.update(changes)
    if nodes is None:
        nodes = _nodes()
    return units.unit_table_of(nodes, EDGES, **arguments)


def _column(result: units.UnitTable, name: str) -> list[object]:
    """One column in the Unit table's row order, missing values as None."""
    return [None if pd.isna(value) else value for value in result.table[name]]


def _node_events_left_out(result: units.UnitTable) -> dict[str, int | None]:
    """The Nodes' Artifact's count of events left out for ending after their Unit's outcome,
    by Node; None where nothing was checked."""
    nodes = _artifact_table(result, units.NODES_ARTIFACT_ID)
    left_out = nodes[units.EVENTS_TOO_LATE]
    return {node: None if pd.isna(count) else count
            for node, count in zip(nodes["Node"], left_out, strict=True)}


def _edge_row(result: units.UnitTable, from_node: str) -> pd.Series:
    """The edges' Artifact's row for the one edge out of `from_node`."""
    edges = _artifact_table(result, units.EDGES_ARTIFACT_ID).set_index("from")
    return edges.loc[from_node]


def _artifact_table(result: units.UnitTable, artifact_id: str) -> pd.DataFrame:
    """The table of the Artifact `artifact_id`."""
    return next(artifact.data for artifact in result.artifacts if artifact.id == artifact_id)


# --- Each Node's events collapsed to one row per Unit -----------------------------------------


def test_units_keep_first_seen_order_across_nodes_with_different_key_levels() -> None:
    nodes = _nodes()
    # order names u3, u1 and u4. We first see u2 at pick, and u5 at ship.
    # The same code names different Units at the three Nodes.
    nodes[0].events["order_id"] = pd.Categorical(
        ["u3", "u1", None, "u4"], categories=["u2", "u1", "u4", "u3"])
    nodes[1].events["order_id"] = pd.Categorical(
        ["u1", "u2", "u1", "u3", "u2"], categories=["u3", "u2", "u1"])
    nodes[2].events["order_id"] = pd.Categorical(
        ["u1", "u2", "u5"], categories=["u2", "u5", "u1"])
    result = _unit_table(nodes)
    assert _column(result, "amount") == [10.0, 20.0, 40.0, None, None]
    assert _column(result, "weight") == [3.0, 1.5, None, 2.0, None]
    assert _column(result, "on_time") == [None, 1.0, None, 0.0, 1.0]
    assert result.table.index.tolist() == [0, 1, 2, 3, 4]


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize(("order_keys", "ship_keys", "expected"), [
    (pd.Series(pd.to_datetime(["2026-12-01", None])),
     pd.Series(pd.Categorical(["2026-12-01", None])), [None, 10.0]),
    (pd.Series([0.0, 1.0, np.nan]), pd.Series(pd.Categorical([True, False, None])),
     [20.0, 10.0]),
])
def test_unit_keys_match_by_value_across_types_in_either_order(
        order_keys: pd.Series, ship_keys: pd.Series, expected: list[float | None],
        reverse: bool) -> None:
    # A date differs from its spelling. True and False equal 1 and 0. Missing keys
    # name no Unit, even where the other Node has a missing key too.
    if reverse:
        order_keys, ship_keys = ship_keys, order_keys
    order = pd.DataFrame({"id": order_keys})
    ship = pd.DataFrame({"id": ship_keys, "days": [10.0, 20.0, 30.0][:len(ship_keys)]})
    nodes = [
        units.NodeEvents(node="order", events=order, unit_key="id", time_column=None,
                         columns=[]),
        units.NodeEvents(node="ship", events=ship, unit_key="id", time_column=None,
                         columns=["days"]),
    ]
    result = units.unit_table_of(nodes, [("order", "ship")], target_node="ship",
                                 targets=["days"], outcome_time_column=None)
    assert _column(result, "days") == expected


def test_a_count_named_is_each_unit_s_events_before_its_outcome_and_0_for_none() -> None:
    result = _unit_table(_pick_naming("pick: count"))
    # u2's second pick came after it shipped; u4 was never picked.
    assert _column(result, "pick: count") == [2, 1, 1, 0]
    assert "pick: happened" not in result.table.columns


def test_happened_named_is_yes_or_no_for_every_unit() -> None:
    nodes = _nodes()
    # u3's one pick now ends after u3 shipped, so before its outcome none happened.
    nodes[1].events.loc[3, "pick_end"] = pd.Timestamp("2025-01-04 07:30")
    result = _unit_table(_pick_naming("pick: happened", nodes=nodes))
    assert _column(result, "pick: happened") == [True, True, False, False]
    assert "pick: count" not in result.table.columns


def test_no_column_is_made_from_a_node_s_events_unless_it_is_named() -> None:
    result = _unit_table()
    assert [column for column in result.table.columns
            if column.startswith(("order: ", "pick: "))] == []


def test_each_measured_column_is_its_last_value_under_its_name_on_the_graph() -> None:
    result = _unit_table()
    assert _column(result, "amount") == [10.0, 20.0, 30.0, 40.0]
    # u1's later pick weighed 1.5; u2's pick after it shipped (9.0) doesn't count.
    assert _column(result, "weight") == [1.5, 2.0, 3.0, None]


def test_a_duration_named_is_first_start_to_last_end_and_missing_for_no_event() -> None:
    result = _unit_table(_pick_naming("pick: duration in hours"))
    # u1: first start 10:00, last end 12:30; u2: 11:00 to 13:00; u3: 06:00 to 07:30.
    assert _column(result, "pick: duration in hours") == [2.5, 2.0, 1.5, None]


def test_a_duration_named_where_the_dataset_has_no_start_and_end_is_refused() -> None:
    nodes = _nodes()
    nodes[0] = dataclasses.replace(nodes[0], columns=["amount", "order: duration in hours"])
    with pytest.raises(Refused, match="start"):
        _unit_table(nodes)


@pytest.mark.parametrize(("made", "said"), [
    ("pick: count", ["pick"]),
    ("pick: happened", ["pick"]),
    ("pick: duration in hours", ["first start", "last end"]),
])
def test_a_column_made_from_events_has_a_lineage_entry_as_a_measured_one_does(
        made: str, said: list[str]) -> None:
    result = _unit_table(_pick_naming(made))
    assert result.graph_names == ["amount", "weight", made, "staff"]
    assert [entry.column for entry in result.lineage_entries] == result.graph_names
    entry = result.lineage_entries[2]
    assert set(entry.raw_columns) == {"order_id", "picked_at", "pick_end"}
    assert entry.artifact_id == units.NODES_ARTIFACT_ID
    assert ("1 pick event that ended at its Unit's outcome or after it is left out"
            in entry.reason)
    for words in said:
        assert words in entry.reason


def test_each_measured_column_has_a_lineage_entry_that_cites_an_artifact() -> None:
    result = _unit_table()
    assert result.graph_names == ["amount", "weight", "staff"]
    assert [entry.column for entry in result.lineage_entries] == result.graph_names
    assert [entry.raw_columns for entry in result.lineage_entries] == [
        ["order_id", "placed_at", "amount"], ["order_id", "picked_at", "pick_end", "weight"],
        ["day", "staff"]]
    for entry in result.lineage_entries:
        assert entry.step == units.STEP == "graphs_and_units"
        assert entry.artifact_id in {artifact.id for artifact in result.artifacts}
        assert entry.reason


def test_the_targets_node_gives_targets_not_predictors() -> None:
    result = _unit_table()
    assert list(result.table.columns) == [
        "amount", "weight", "on_time", "reached the end", "staff",
        "staffing: day read for pick"]
    assert "on_time" not in result.graph_names
    assert _column(result, "on_time") == [1.0, 0.0, 1.0, None]


@pytest.mark.parametrize("reverse", [False, True])
def test_a_unit_s_part_comes_from_the_event_that_gives_its_target(reverse: bool) -> None:
    # The event with a time is the Unit's last, in Confirmation (2). The one with no time, in
    # Training (0), gives neither the Target's value nor the part.
    events = pd.DataFrame({"id": ["u1", "u1"], "shipped_at": _times("2026-01-02", None),
                           "days": [5.0, 9.0]})
    part_codes = np.array([2, 0], dtype=np.int8)
    if reverse:
        events = events.iloc[::-1].reset_index(drop=True)
        part_codes = part_codes[::-1]
    ship = units.NodeEvents(node="ship", events=events, unit_key="id",
                            time_column="shipped_at", part_codes=part_codes)
    result = units.unit_table_of([ship], [], target_node="ship", targets=["days"],
                                 outcome_time_column="shipped_at")
    assert _column(result, "days") == [5.0]
    assert result.part_codes.tolist() == [2]


# --- Time order: only what precedes the outcome counts ----------------------------------------


def test_an_event_after_the_outcome_is_dropped_and_counted() -> None:
    result = _unit_table()
    assert _node_events_left_out(result) == {"order": 0, "pick": 1, "ship": 0}
    entry = next(entry for entry in result.lineage_entries if entry.column == "weight")
    assert ("1 pick event that ended at its Unit's outcome or after it is left out"
            in entry.reason)


def test_an_event_with_one_time_came_after_the_outcome_rather_than_ended() -> None:
    nodes = _nodes()
    nodes[1] = dataclasses.replace(nodes[1], start_column=None, end_column=None)
    reasons = {entry.column: entry.reason for entry in _unit_table(nodes).lineage_entries}
    assert ("1 pick event that came at its Unit's outcome or after it is left out"
            in reasons["weight"])
    assert "No order event came at its Unit's outcome or after it" in reasons["amount"]


def test_two_events_with_one_time_came_after_their_unit_s_outcome() -> None:
    nodes = _nodes()
    nodes[1].events.loc[3, "picked_at"] = pd.Timestamp("2025-01-04 07:00")
    nodes[1] = dataclasses.replace(nodes[1], start_column=None, end_column=None)
    reasons = {entry.column: entry.reason for entry in _unit_table(nodes).lineage_entries}
    assert ("2 pick events that came at their Unit's outcome or after it are left out"
            in reasons["weight"])


def test_an_event_ending_after_the_outcome_is_dropped_though_it_started_before() -> None:
    nodes = _nodes()
    pick = nodes[1].events
    # u3's pick now ends a day after u3 shipped: it didn't wholly precede the outcome.
    pick.loc[3, "pick_end"] = pd.Timestamp("2025-01-04 07:30")
    result = _unit_table(_pick_naming("pick: count", nodes=nodes))
    assert _node_events_left_out(result)["pick"] == 2
    assert _column(result, "pick: count")[2] == 0


def test_with_no_outcome_time_the_order_could_not_be_checked() -> None:
    result = _unit_table(_pick_naming("pick: count"), outcome_time_column=None)
    assert _node_events_left_out(result) == {"order": None, "pick": None, "ship": None}
    assert _column(result, "pick: count") == [2, 2, 1, 0]
    assert any("couldn't be checked against each Unit's outcome" in warning
               for warning in result.warnings)


def test_a_node_with_no_time_column_is_said_to_be_unchecked() -> None:
    nodes = _nodes()
    nodes[0] = dataclasses.replace(nodes[0], time_column=None)
    result = _unit_table(nodes)
    assert any(warning.startswith("order has no time column") for warning in result.warnings)


def test_a_follow_up_window_counts_only_outcomes_inside_it() -> None:
    nodes = _nodes()
    ship = nodes[2].events
    # u3 now ships 8 days after it starts, outside a 2-day window.
    ship.loc[2, "shipped_at"] = pd.Timestamp("2025-01-10 08:00")
    order = nodes[0].events
    late = pd.DataFrame({
        "order_id": ["u5"], "placed_at": _times("2025-01-09 12:00"), "amount": [50.0]})
    events = pd.concat([order.iloc[:2], late, order.iloc[2:]], ignore_index=True)
    nodes[0] = dataclasses.replace(nodes[0], events=events)
    result = _unit_table(nodes, follow_up_days=2)
    # u5 started a day before the data's last time: too late to follow for 2 days.
    assert _column(result, "amount") == [10.0, 20.0, 30.0, 40.0]
    assert result.table.index.tolist() == [0, 1, 2, 3]
    assert result.units_left_out == 1
    assert _column(result, "reached the end") == [True, True, False, False]
    assert _column(result, "on_time") == [1.0, 0.0, None, None]
    assert result.dropped_out_share == pytest.approx(0.5)
    assert any("1 Unit started less than 2 days" in warning for warning in result.warnings)


def test_an_earlier_cutoff_still_counts_where_the_outcome_is_past_the_follow_up_days() -> None:
    nodes = _nodes()
    # u3 ships in time, then again outside its 2-day window, so it has no outcome.
    again = pd.DataFrame({
        "order_id": ["u3"], "shipped_at": _times("2025-01-10 08:00"), "on_time": [1.0]})
    nodes[2] = dataclasses.replace(
        nodes[2], events=pd.concat([nodes[2].events, again], ignore_index=True))
    # Its pick ended at 07:30: before the window's end, after its cutoff.
    cutoffs = _times("2025-01-02 09:00", "2025-01-02 12:00", "2025-01-03 08:00",
                     "2025-01-02 07:00").to_numpy()
    result = _unit_table(nodes, follow_up_days=2, cutoffs=(cutoffs, cutoffs),
                         cutoff_column="promised_at")
    assert _column(result, "reached the end") == [True, True, False, False]
    assert _column(result, "weight") == [1.5, 2.0, None, None]
    # The cutoff takes no event from the Target's own Node: only the window does.
    assert _node_events_left_out(result)["ship"] == 1


def test_units_that_return_to_an_earlier_node_are_warned_about() -> None:
    result = _unit_table()
    # u2 was back at pick three days after it shipped.
    assert _edge_row(result, "pick")["Units back at 'from' after 'to'"] == 1
    assert any("came back to pick" in warning for warning in result.warnings)
    # u3's one order event came after its pick: against the edge, not a loop back to order.
    assert _edge_row(result, "order")["Units back at 'from' after 'to'"] == 0


# --- Per edge, the share of Units whose times run against it ----------------------------------


def test_the_share_of_units_against_an_edge_is_measured_and_warned_never_refused() -> None:
    result = _unit_table()
    order_to_pick = _edge_row(result, "order")
    assert order_to_pick["to"] == "pick"
    assert order_to_pick["Units with a time at both"] == 3
    assert order_to_pick["Units at 'to' first, beyond the leeway"] == 1
    assert order_to_pick["share at 'to' first, beyond the leeway"] == 0.333
    assert any("order -> pick" in warning for warning in result.warnings)


def test_the_tolerance_forgives_small_gaps_against_an_edge() -> None:
    # u3 was picked two hours before it was placed: three hours' tolerance forgives it.
    result = _unit_table(tolerance=pd.Timedelta(hours=3))
    assert _edge_row(result, "order")["Units at 'to' first, beyond the leeway"] == 0
    assert not any("order -> pick" in warning for warning in result.warnings)


def test_an_edge_from_a_keyless_node_is_not_checked_per_unit() -> None:
    result = _unit_table()
    staffing_to_pick = _edge_row(result, "staffing")
    assert pd.isna(staffing_to_pick["share at 'to' first, beyond the leeway"])
    assert staffing_to_pick["note"]


# --- Keyless Nodes join by day ----------------------------------------------------------------


def test_a_keyless_node_gives_its_value_on_the_day_the_unit_passed_the_node_it_points_into(
) -> None:
    result = _unit_table()
    # u1 and u2 were first picked on 1 January (7 staff), u3 on 2 January (9); u4 never.
    assert _column(result, "staff") == [7.0, 7.0, 9.0, None]


def test_the_keyless_join_takes_the_run_files_lag() -> None:
    result = _unit_table(keyless_lag_days=1)
    assert _column(result, "staff") == [5.0, 5.0, 7.0, None]
    entry = next(entry for entry in result.lineage_entries if entry.column == "staff")
    assert "staff 1 day before the day each Unit was first at pick" in entry.reason


def test_the_day_each_unit_took_is_kept_for_clustering() -> None:
    result = _unit_table(keyless_lag_days=1)
    assert result.day_columns == {"staffing": "staffing: day read for pick"}
    days = _column(result, "staffing: day read for pick")
    assert days[:3] == [pd.Timestamp("2024-12-31"), pd.Timestamp("2024-12-31"),
                        pd.Timestamp("2025-01-01")]
    assert days[3] is None


def test_units_whose_day_has_no_keyless_value_are_counted() -> None:
    nodes = _nodes()
    # staffing on 31 December and 1 January only
    nodes[3] = dataclasses.replace(nodes[3], events=nodes[3].events.iloc[[0, 1]])
    result = _unit_table(nodes)
    assert _column(result, "staff") == [7.0, 7.0, None, None]
    assert any("staffing had no staff on the day at pick for 1 of the 3 Units" in warning
               for warning in result.warnings)


def test_units_whose_lagged_day_has_no_keyless_value_are_warned_of_with_the_lag() -> None:
    nodes = _nodes()
    # no staffing on 31 December, the day before u1 and u2 were first picked
    nodes[3] = dataclasses.replace(nodes[3], events=nodes[3].events.iloc[1:])
    result = _unit_table(nodes, keyless_lag_days=1)
    assert _column(result, "staff") == [None, None, 7.0, None]
    assert any("staffing had no staff 1 day before the day at pick for 2 of the 3 Units"
               in warning for warning in result.warnings)


def test_a_day_whose_keyless_value_is_missing_is_counted_too() -> None:
    nodes = _nodes()
    nodes[3].events.loc[2, "staff"] = float("nan")  # 2 January's staff wasn't recorded
    result = _unit_table(nodes)
    assert _column(result, "staff") == [7.0, 7.0, None, None]
    assert any("staffing had no staff" in warning for warning in result.warnings)


def test_a_keyless_node_with_several_rows_a_day_is_warned_about_and_its_last_row_taken(
) -> None:
    # Build 54: the example Study's staffing has a row per site per day, and every Unit took
    # the day's last row without a word.
    nodes = _nodes()
    staffing = nodes[3].events
    nodes[3] = dataclasses.replace(nodes[3], events=pd.concat([staffing, pd.DataFrame({
        "day": _times("2025-01-01 18:00", "2025-01-02 18:00"), "staff": [8.0, 10.0]})],
        ignore_index=True))
    result = _unit_table(nodes)
    assert _column(result, "staff") == [8.0, 8.0, 10.0, None]
    [warning] = [warning for warning in result.warnings
                 if "staffing has more than one row on 2 of its 4 days" in warning]
    assert "a Unit may take another site's value" in warning
    # With an outcome time, a Unit's row may be earlier than its day's last.
    assert "the last one known before its outcome" in warning


def test_a_keyless_node_with_one_row_a_day_gives_no_such_warning() -> None:
    assert not any("more than one row" in warning for warning in _unit_table().warnings)


# --- Events and outcomes with no time ---------------------------------------------------------


NO_TIME_COLUMN = "events left out for having no time"
LEFT_OUT_UNITS_COLUMN = "events of Units left out"


def _events_with_no_time(result: units.UnitTable) -> dict[str, int]:
    """The Nodes' Artifact's count of events left out for having no time, by Node; 0 for each
    where the table has no such column, as it has none where no event was left out for that."""
    nodes = _artifact_table(result, units.NODES_ARTIFACT_ID)
    if NO_TIME_COLUMN not in nodes:
        return dict.fromkeys(nodes["Node"], 0)
    return dict(zip(nodes["Node"], nodes[NO_TIME_COLUMN], strict=True))


def _no_outcome_time_warnings(result: units.UnitTable, count: int) -> list[str]:
    """The warnings that count `count` Units and name the outcome time's column."""
    return [warning for warning in result.warnings
            if _says_units(warning, count) and "shipped_at" in warning]


@pytest.mark.parametrize("has_end", [True, False])
def test_an_event_with_no_time_is_left_out_and_counted_apart_from_a_late_one(
        has_end: bool) -> None:
    nodes = _nodes()
    # u1's later pick, of weight 1.5, has no time; u2's later pick came after it shipped.
    nodes[1].events.loc[2, "pick_end" if has_end else "picked_at"] = pd.NaT
    if not has_end:
        nodes[1] = dataclasses.replace(nodes[1], start_column=None, end_column=None)
    result = _unit_table(_pick_naming("pick: count", nodes=nodes))
    assert _column(result, "pick: count") == [None, 1, 1, 0]
    assert _column(result, "weight") == [1.0, 2.0, 3.0, None]
    assert _events_with_no_time(result) == {"order": 0, "pick": 1, "ship": 0}
    assert _node_events_left_out(result) == {"order": 0, "pick": 1, "ship": 0}
    warned = [warning for warning in result.warnings
              if "1 pick event" in warning and "no time" in warning]
    assert len(warned) == 1, result.warnings


def _nodes_with_untimed_picks() -> list[units.NodeEvents]:
    """The small data with five orders and other picks. u1 has a pick with a time and one with
    no end, u2 a pick after it shipped and one with no end, u3 only one with no end, u4 none,
    and u5 two with times."""
    nodes = _nodes()
    more_orders = pd.DataFrame({
        "order_id": ["u5"], "placed_at": _times("2025-01-02 08:00"), "amount": [50.0]})
    picks = pd.DataFrame({
        "order_id": ["u1", "u1", "u2", "u2", "u3", "u5", "u5"],
        "picked_at": _times("2025-01-01 10:00", "2025-01-01 12:00", "2025-01-05 09:00",
                            "2025-01-01 11:00", "2025-01-02 09:00", "2025-01-02 09:00",
                            "2025-01-02 11:00"),
        "pick_end": _times("2025-01-01 11:00", None, "2025-01-05 10:00", None, None,
                           "2025-01-02 10:00", "2025-01-02 12:00"),
        "weight": [1.0, 1.5, 9.0, 2.0, 3.0, 5.0, 5.5]})
    more_ships = pd.DataFrame({
        "order_id": ["u5"], "shipped_at": _times("2025-01-03 09:00"), "on_time": [1.0]})
    for place, events in [(0, pd.concat([nodes[0].events, more_orders], ignore_index=True)),
                          (1, picks),
                          (2, pd.concat([nodes[2].events, more_ships], ignore_index=True))]:
        nodes[place] = dataclasses.replace(nodes[place], events=events)
    return nodes


@pytest.mark.parametrize(("column", "expected"), [
    # Any event left out for having no time leaves the count unknown, but one that counts is
    # enough to say that the Unit was there. u4, with no event at all, was never there.
    ("pick: count", [None, None, None, 0, 2]),
    ("pick: happened", [True, None, None, False, True]),
    ("pick: duration in hours", [1.0, None, None, None, 3.0]),
    ("weight", [1.0, None, None, None, 5.5]),
])
def test_what_an_event_with_no_time_leaves_unknown_is_missing(
        column: str, expected: list[object]) -> None:
    made = [] if column == "weight" else [column]
    result = _unit_table(_pick_naming(*made, nodes=_nodes_with_untimed_picks()))
    assert _column(result, column) == expected


@pytest.mark.parametrize(("column", "units_without_value"), [
    ("pick: count", 3), ("pick: happened", 2)])
def test_units_an_event_with_no_time_leaves_without_a_value_are_said(
        column: str, units_without_value: int) -> None:
    result = _unit_table(_pick_naming(column, nodes=_nodes_with_untimed_picks()))
    said = [warning for warning in result.warnings
            if "no time" in warning and _says_units(warning, units_without_value)]
    assert len(said) == 1, result.warnings
    assert "pick" in said[0]
    # The Lineage says that the value is missing, beside what a Unit never there has.
    [reason] = [entry.reason for entry in result.lineage_entries if entry.column == column]
    assert "missing" in reason
    assert "with none" not in reason


def test_the_warning_names_a_shared_node_s_value_lost_with_the_day() -> None:
    result = _unit_table(_pick_naming("pick: count", nodes=_nodes_with_untimed_picks()))
    # u2 and u3 have no pick that counts, so no day to read staffing on; u4 was never there.
    assert _column(result, "staff")[1:4] == [None, None, None]
    [warning] = [warning for warning in result.warnings if "no time in pick_end" in warning]
    assert "2 Units with no value for weight and staffing's staff" in warning
    assert "3 Units with no value for pick: count" in warning
    assert "all the run's Units" in warning


def test_the_lineage_says_that_a_unit_there_only_after_its_outcome_counts_0() -> None:
    nodes = _nodes()
    nodes[1].events["pick_end"] += pd.Timedelta(days=60)
    result = _unit_table(_pick_naming("pick: count", nodes=nodes))
    assert _column(result, "pick: count") == [0, 0, 0, 0]
    [reason] = [entry.reason for entry in result.lineage_entries
                if entry.column == "pick: count"]
    assert "0 for a Unit never there, or there only from its outcome on" in reason


def test_a_duration_leaves_out_the_start_of_an_event_with_no_end() -> None:
    nodes = _nodes()
    # u1's first pick (from 10:00) and u3's only one have no end.
    nodes[1].events.loc[[0, 3], "pick_end"] = pd.NaT
    result = _unit_table(_pick_naming("pick: duration in hours", nodes=nodes))
    # u1's second pick alone is 12:00 to 12:30.
    assert _column(result, "pick: duration in hours") == [0.5, 2.0, None, None]
    assert _events_with_no_time(result)["pick"] == 2


def test_a_unit_whose_outcome_has_no_time_is_left_out_counted_and_warned_of() -> None:
    nodes = _nodes()
    nodes[2].events.loc[0, "shipped_at"] = pd.NaT
    result = _unit_table(_pick_naming("pick: count", nodes=nodes))
    assert _column(result, "amount") == [20.0, 30.0, 40.0]
    assert _column(result, "pick: count") == [1, 1, 0]
    assert _column(result, "reached the end") == [True, True, False]
    assert result.table.index.tolist() == [0, 1, 2]
    assert len(result.part_codes) == 3
    assert result.dropped_out_share == pytest.approx(1 / 3)
    # Its own count, apart from the Units that started too late to be followed.
    assert result.units_without_outcome_time == 1
    assert result.units_left_out == 0
    assert len(_no_outcome_time_warnings(result, 1)) == 1, result.warnings
    # Its events have times, so they aren't counted among those with none.
    assert _events_with_no_time(result)["pick"] == 0


def test_the_nodes_table_accounts_for_the_events_of_the_units_left_out() -> None:
    nodes = _nodes()
    # u1's outcome has no time, and neither has one of its two picks. u2 has a late pick.
    nodes[1].events.loc[2, "pick_end"] = pd.NaT
    nodes[2].events.loc[0, "shipped_at"] = pd.NaT
    result = _unit_table(nodes)
    table = _artifact_table(result, units.NODES_ARTIFACT_ID).set_index("Node")
    assert table[LEFT_OUT_UNITS_COLUMN].to_dict() == {"order": 1, "pick": 2, "ship": 1}
    # Each Unit has one event counted here, so each Node's row adds up to its events.
    parts = table[["events naming no Unit", units.EVENTS_TOO_LATE,
                   LEFT_OUT_UNITS_COLUMN, "Units with an event counted"]].sum(axis=1)
    assert parts.to_dict() == table["events"].to_dict() == {"order": 4, "pick": 5, "ship": 3}


def test_the_nodes_table_gives_the_events_that_count_where_any_do_not() -> None:
    nodes = _nodes_with_untimed_picks()
    nodes[2].events.loc[0, "shipped_at"] = pd.NaT
    table = _artifact_table(_unit_table(nodes), units.NODES_ARTIFACT_ID)
    parts = table[["events naming no Unit", units.EVENTS_TOO_LATE,
                   NO_TIME_COLUMN, LEFT_OUT_UNITS_COLUMN, "events that count"]].sum(axis=1)
    assert parts.tolist() == table["events"].tolist()
    every_event = _artifact_table(_unit_table(_nodes_that_all_count()), units.NODES_ARTIFACT_ID)
    assert "events that count" not in every_event


def _nodes_that_all_count() -> list[units.NodeEvents]:
    """The small data without its events that name no Unit or came too late."""
    nodes = _nodes()
    for place, node in enumerate(nodes):
        events = node.events
        if node.unit_key is not None:
            events = events[events[node.unit_key].notna()]
        if node.end_column is not None:
            events = events[events[node.end_column] < pd.Timestamp("2025-01-04")]
        nodes[place] = dataclasses.replace(node, events=events.reset_index(drop=True))
    return nodes


def test_the_nodes_table_accounts_for_units_that_started_too_late() -> None:
    nodes = _nodes()
    late = pd.DataFrame({
        "order_id": ["u5"], "placed_at": _times("2025-01-09 12:00"), "amount": [50.0]})
    nodes[0] = dataclasses.replace(
        nodes[0], events=pd.concat([nodes[0].events, late], ignore_index=True))
    result = _unit_table(nodes, follow_up_days=2)
    table = _artifact_table(result, units.NODES_ARTIFACT_ID).set_index("Node")
    assert result.units_left_out == 1
    assert table[LEFT_OUT_UNITS_COLUMN].to_dict() == {"order": 1, "pick": 0, "ship": 0}


def test_a_unit_with_a_second_target_row_that_has_a_time_is_kept() -> None:
    nodes = _nodes()
    untimed = pd.DataFrame({"order_id": ["u1"], "shipped_at": _times(None), "on_time": [0.0]})
    nodes[2] = dataclasses.replace(
        nodes[2], events=pd.concat([nodes[2].events, untimed], ignore_index=True))
    result = _unit_table(nodes)
    assert _column(result, "on_time") == [1.0, 0.0, 1.0, None]
    assert result.units_without_outcome_time == 0
    assert _no_outcome_time_warnings(result, 1) == []


def test_a_unit_that_never_reached_the_end_keeps_its_events_with_no_time() -> None:
    nodes = _nodes()
    picks = pd.DataFrame({
        "order_id": ["u4", "u4"], "picked_at": _times("2025-01-02 11:00", None),
        "pick_end": _times("2025-01-02 12:00", None), "weight": [4.0, 5.0]})
    nodes[1] = dataclasses.replace(
        nodes[1], events=pd.concat([nodes[1].events, picks], ignore_index=True))
    result = _unit_table(_pick_naming("pick: count", nodes=nodes))
    # u4 has no outcome for an event to come after.
    assert _column(result, "pick: count") == [2, 1, 1, 2]
    assert _events_with_no_time(result)["pick"] == 0
    assert result.units_without_outcome_time == 0


def test_follow_up_days_still_work_beside_a_missing_time() -> None:
    nodes = _nodes()
    late = pd.DataFrame({
        "order_id": ["u5"], "placed_at": _times("2025-01-09 12:00"), "amount": [50.0]})
    nodes[0] = dataclasses.replace(
        nodes[0], events=pd.concat([nodes[0].events, late], ignore_index=True))
    nodes[1].events.loc[2, "pick_end"] = pd.NaT
    nodes[2].events.loc[2, "shipped_at"] = pd.NaT
    result = _unit_table(_pick_naming("pick: count", nodes=nodes), follow_up_days=2)
    # u3's outcome has no time, and u5 started too late to follow for 2 days.
    assert _column(result, "amount") == [10.0, 20.0, 40.0]
    assert _column(result, "pick: count") == [None, 1, 0]
    assert _column(result, "reached the end") == [True, True, False]
    assert result.dropped_out_share == pytest.approx(1 / 3)
    assert (result.units_left_out, result.units_without_outcome_time) == (1, 1)
    assert any("1 Unit started less than 2 days" in warning for warning in result.warnings)
    assert len(_no_outcome_time_warnings(result, 1)) == 1, result.warnings


def test_follow_up_days_leave_out_an_untimed_event_of_a_unit_with_no_outcome() -> None:
    nodes = _nodes()
    picks = pd.DataFrame({
        "order_id": ["u4", "u4"], "picked_at": _times("2025-01-02 11:00", None),
        "pick_end": _times("2025-01-02 12:00", None), "weight": [4.0, 5.0]})
    nodes[1] = dataclasses.replace(
        nodes[1], events=pd.concat([nodes[1].events, picks], ignore_index=True))
    result = _unit_table(_pick_naming("pick: count", nodes=nodes), follow_up_days=2)
    # u4 has no outcome, but its events count only up to the end of its follow-up days, and
    # nothing shows when the second one came.
    assert _column(result, "pick: count")[-1] is None
    assert _events_with_no_time(result)["pick"] == 1
    assert result.units_without_outcome_time == 0


def test_a_keyed_node_with_no_time_column_keeps_its_events_with_one_warning() -> None:
    nodes = _nodes()
    nodes[1] = dataclasses.replace(nodes[1], time_column=None, start_column=None,
                                   end_column=None)
    result = _unit_table(_pick_naming("pick: count", nodes=nodes))
    assert _column(result, "pick: count") == [2, 2, 1, 0]
    assert _events_with_no_time(result)["pick"] == 0
    assert len([warning for warning in result.warnings
                if "pick has no time column" in warning]) == 1


def test_data_with_no_missing_time_gets_no_new_column_or_warning() -> None:
    result = _unit_table(_pick_naming("pick: count", "pick: happened"))
    assert result.table["pick: count"].dtype == np.dtype("int64")
    assert result.table["pick: happened"].dtype == np.dtype("bool")
    nodes = _artifact_table(result, units.NODES_ARTIFACT_ID)
    assert NO_TIME_COLUMN not in nodes
    assert LEFT_OUT_UNITS_COLUMN not in nodes
    assert result.units_without_outcome_time == 0
    assert [warning for warning in result.warnings if "no time" in warning] == []


def test_with_no_outcome_time_missing_times_change_nothing() -> None:
    nodes = _nodes()
    nodes[1].events.loc[2, "pick_end"] = pd.NaT
    nodes[2].events.loc[0, "shipped_at"] = pd.NaT
    result = _unit_table(_pick_naming("pick: count", "pick: happened", nodes=nodes),
                         outcome_time_column=None)
    pd.testing.assert_frame_equal(result.table, pd.DataFrame({
        "amount": [10.0, 20.0, 30.0, 40.0], "weight": [1.5, 9.0, 3.0, np.nan],
        "pick: count": [2, 2, 1, 0], "pick: happened": [True, True, True, False],
        "on_time": [1.0, 0.0, 1.0, np.nan],
        "reached the end": [True, True, True, False], "staff": [7.0, 7.0, 9.0, np.nan],
        "staffing: day read for pick": _times("2025-01-01", "2025-01-01", "2025-01-02",
                                              None)}))
    assert result.units_without_outcome_time == 0
    assert [warning for warning in result.warnings if "no time" in warning] == []


# --- A keyless Node is read no later than the outcome -----------------------------------------


def _crew_table(crew: dict[str, float], passed: list[tuple[str, str | None]], *,
                outcome_time_column: str | None = "shipped_at", keyless_lag_days: int = 0,
                follow_up_days: int | None = None) -> units.UnitTable:
    """The Unit table of one Unit for each (picked, shipped) time in `passed`, None for one
    that never shipped, with a keyless staffing Node whose rows `crew` gives in the file's
    order, as the staff by the time each row is stamped."""
    picked, shipped = zip(*passed, strict=True)
    keys = pd.Series([f"u{number}" for number in range(1, len(passed) + 1)])
    shipments = pd.DataFrame({"order_id": keys, "shipped_at": _times(*shipped),
                              "on_time": 1.0}).dropna(ignore_index=True)
    nodes = [
        units.NodeEvents(node="pick", unit_key="order_id", time_column="picked_at", columns=[],
                         events=pd.DataFrame({"order_id": keys, "picked_at": _times(*picked)})),
        units.NodeEvents(node="ship", unit_key="order_id", time_column="shipped_at",
                         columns=["on_time"], events=shipments),
        units.NodeEvents(node="staffing", unit_key=None, time_column="stamped_at",
                         columns=["staff"], events=pd.DataFrame({
                             "stamped_at": _times(*crew), "staff": list(crew.values())}))]
    return units.unit_table_of(nodes, [("pick", "ship"), ("staffing", "pick")],
                               target_node="ship", targets=["on_time"],
                               outcome_time_column=outcome_time_column,
                               keyless_lag_days=keyless_lag_days,
                               follow_up_days=follow_up_days)


def _staff_reason(result: units.UnitTable) -> str:
    """The Lineage's reason for the staffing Node's `staff`."""
    return next(entry.reason for entry in result.lineage_entries if entry.column == "staff")


def _staffing_outcome_warnings(result: units.UnitTable) -> str:
    """The warnings of staffing rows an outcome came before, or may have, as one text. The
    one on several rows a day, which names the outcome only to say which row is read, isn't
    among them."""
    return " ".join(warning for warning in result.warnings
                    if "staffing" in warning and "outcome" in warning
                    and "more than one row on" not in warning)


def _says_units(text: str, count: int) -> bool:
    """Whether `text` counts `count` Units: "3 Units" or "3 of the 7 Units"."""
    return re.search(rf"(?<![\d,.]){count} (of the \d+ )?Units?\b", text) is not None


def test_a_keyless_row_after_the_outcome_is_not_read_and_the_one_before_it_is() -> None:
    # The day's rows are out of time order in the file.
    result = _crew_table({"2025-03-01 23:00": 9.0, "2025-03-01 06:00": 5.0,
                          "2025-03-01 11:00": 7.0},
                         [("2025-03-01 05:00", "2025-03-01 12:00"),
                          ("2025-03-01 05:00", "2025-03-01 08:00"),
                          ("2025-03-01 05:00", "2025-03-02 12:00"),
                          ("2025-03-01 05:00", None)])
    # Each Unit of one day reads up to its own outcome: u3's is a day later, u4 has none.
    assert _column(result, "staff") == [7.0, 5.0, 9.0, 9.0]
    # The day's several rows are still warned of.
    assert any("staffing has more than one row on 1 of its 1 days" in warning
               and "another site's value" in warning for warning in result.warnings)


def test_a_keyless_row_stamped_at_the_outcome_is_not_read() -> None:
    result = _crew_table({"2025-03-01 11:00": 7.0, "2025-03-01 12:00": 8.0,
                          "2025-03-01 12:01": 9.0},
                         [("2025-03-01 05:00", "2025-03-01 12:00")])
    assert _column(result, "staff") == [7.0]


def test_a_unit_whose_keyless_day_is_wholly_after_its_outcome_gets_no_value() -> None:
    # The day before has a row, which isn't this day's.
    result = _crew_table({"2025-02-28 09:00": 4.0, "2025-03-01 13:00": 7.0,
                          "2025-03-01 23:00": 9.0},
                         [("2025-03-01 05:00", "2025-03-01 12:00"),
                          ("2025-03-01 05:00", "2025-03-01 14:00")])
    assert _column(result, "staff") == [None, 7.0]
    # The day is still kept, to cluster on.
    assert _column(result, "staffing: day read for pick") == [pd.Timestamp("2025-03-01")] * 2


def test_the_lineage_and_a_warning_count_the_units_kept_from_a_later_keyless_row() -> None:
    result = _crew_table({"2025-03-01 09:00": 5.0, "2025-03-01 23:00": 9.0},
                         [("2025-03-01 05:00", "2025-03-01 12:00")] * 3
                         + [("2025-03-01 05:00", "2025-03-01 08:00")] * 2
                         + [("2025-03-01 05:00", "2025-03-02 08:00")])
    assert _column(result, "staff") == [5.0, 5.0, 5.0, None, None, 9.0]
    # Three Units take an earlier row than their day's last, and two have none to take.
    for text in [_staff_reason(result), _staffing_outcome_warnings(result)]:
        assert _says_units(text, 3), text
        assert _says_units(text, 2), text


def test_a_keyless_node_with_no_row_after_an_outcome_gives_no_warning_of_one() -> None:
    result = _crew_table({"2025-03-01 09:00": 5.0, "2025-03-01 11:00": 7.0},
                         [("2025-03-01 05:00", "2025-03-01 12:00")])
    assert _column(result, "staff") == [7.0]
    assert _staffing_outcome_warnings(result) == ""


def test_the_lag_in_days_applies_before_the_outcome_is_checked() -> None:
    # The lagged day's 23:00 is before an outcome at 12:00 the day after it.
    crew = {"2025-02-28 09:00": 3.0, "2025-02-28 23:00": 4.0, "2025-03-01 09:00": 5.0,
            "2025-03-01 23:00": 9.0}
    passed: list[tuple[str, str | None]] = [("2025-03-01 05:00", "2025-03-01 12:00")]
    assert _column(_crew_table(crew, passed), "staff") == [5.0]
    lagged = _crew_table(crew, passed, keyless_lag_days=1)
    assert _column(lagged, "staff") == [4.0]
    assert _staffing_outcome_warnings(lagged) == ""


def test_a_keyless_node_dated_by_day_alone_is_read_as_before_with_a_warning() -> None:
    result = _crew_table({"2025-03-01": 5.0, "2025-03-02": 7.0},
                         [("2025-03-01 05:00", "2025-03-01 12:00"),
                          ("2025-03-02 05:00", "2025-03-02 12:00")])
    assert _column(result, "staff") == [5.0, 7.0]
    warning = _staffing_outcome_warnings(result)
    assert "only dates" in warning
    assert "within the day" in warning
    # It says what could be wrong, and what to do: attach times, or read the day before.
    assert "the date alone doesn't show that the row was known before it" in warning
    assert "may be wrong in size or direction" in warning
    assert "staffing's known_at" in warning
    assert "attach" in warning.lower()
    assert "keyless_lag_days" in warning


def test_a_date_alone_never_lets_a_row_of_a_later_day_be_read() -> None:
    # The first two rows were posted on their own day, the last a day after it.
    crew = pd.DataFrame({"day": _times("2025-03-01", "2025-03-02", "2025-03-03"),
                         "posted_on": _times("2025-03-01", "2025-03-02", "2025-03-04"),
                         "staff": [5.0, 7.0, 9.0]})
    picked = _times("2025-03-01 05:00", "2025-03-02 05:00", "2025-03-03 05:00")
    keys = ["u1", "u2", "u3"]
    result = units.unit_table_of(
        [units.NodeEvents(node="pick", unit_key="order_id", time_column="picked_at", columns=[],
                          events=pd.DataFrame({"order_id": keys, "picked_at": picked})),
         units.NodeEvents(node="ship", unit_key="order_id", time_column="shipped_at",
                          columns=["on_time"], events=pd.DataFrame({
                              "order_id": keys, "shipped_at": picked + pd.Timedelta(hours=7),
                              "on_time": 1.0})),
         units.NodeEvents(node="staffing", unit_key=None, time_column="day", columns=["staff"],
                          events=crew, known_at="posted_on")],
        [("pick", "ship"), ("staffing", "pick")], target_node="ship", targets=["on_time"],
        outcome_time_column="shipped_at")
    assert _column(result, "staff") == [5.0, 7.0, None]
    warning = _staffing_outcome_warnings(result)
    assert "only dates in staffing's posted_on" in warning
    # Two were read on a date alone, and one was kept out.
    assert _says_units(warning, 2) and _says_units(warning, 1)


def test_an_outcome_with_only_a_date_reads_its_own_day_s_last_row_with_a_warning() -> None:
    crew = pd.DataFrame({
        "stamped_at": _times("2025-03-01 06:00", "2025-03-01 18:00", "2025-03-02 06:00"),
        "staff": [5.0, 6.0, 7.0]})
    result = units.unit_table_of(
        [units.NodeEvents(node="ship", unit_key="order_id", time_column="shipped_on",
                          columns=["on_time"], events=pd.DataFrame({
                              "order_id": ["u1"], "shipped_on": _times("2025-03-01"),
                              "on_time": 1.0})),
         units.NodeEvents(node="staffing", unit_key=None, time_column="stamped_at",
                          columns=["staff"], events=crew)],
        [("staffing", "ship")], target_node="ship", targets=["on_time"],
        outcome_time_column="shipped_on")
    assert _column(result, "staff") == [6.0]
    warning = _staffing_outcome_warnings(result)
    assert "only dates in the outcome's shipped_on" in warning
    # It is the outcome's times that would show the order.
    assert "effects.outcome_time_column" in warning
    assert "staffing's known_at" not in warning


def test_a_later_keyless_row_s_warning_with_follow_up_days_says_which_limit_applies() -> None:
    # Followed for 1 day, u1 has no outcome by 05:00 on the 2nd, when its limit falls.
    result = _crew_table({"2025-03-02 04:00": 5.0, "2025-03-02 09:00": 9.0},
                         [("2025-03-02 03:00", "2025-03-02 06:00"),
                          ("2025-03-04 05:00", "2025-03-04 12:00"),
                          ("2025-03-01 05:00", "2025-03-05 12:00")], follow_up_days=1)
    assert _column(result, "staff")[0] == 5.0
    warning = _staffing_outcome_warnings(result)
    assert "whichever comes first" in warning
    # The end of the follow-up days settles no outcome.
    assert "settled" not in warning


def test_with_no_outcome_time_a_keyless_node_is_read_exactly_as_before() -> None:
    result = _crew_table({"2025-03-01 09:00": 5.0, "2025-03-01 23:00": 9.0},
                         [("2025-03-01 05:00", "2025-03-01 08:00"),
                          ("2025-03-01 05:00", "2025-03-01 12:00")], outcome_time_column=None)
    pd.testing.assert_frame_equal(result.table, pd.DataFrame({
        "on_time": [1.0, 1.0], "reached the end": [True, True], "staff": [9.0, 9.0],
        "staffing: day read for pick": _times("2025-03-01", "2025-03-01")}))
    assert _staff_reason(result) == ("staffing's staff on the day each Unit was first at pick, "
                                     "joined by day: staffing has no Unit key.")
    assert [warning for warning in result.warnings if "staffing" in warning] == [
        "staffing has more than one row on 1 of its 1 days, such as one per site. A Node with "
        "no Unit key is read as one row a day, so each Unit takes its day's last row (by time, "
        "then by its place in the file), whatever else that row holds: a Unit may take another "
        "site's value. If a column both datasets have, such as the site, says which row is the "
        "Unit's, name the keys in the Run file's links.datasets."]


@pytest.mark.parametrize("scale", [1, 2**40], ids=["with its position", "too large for it"])
def test_the_sorted_order_of_places_is_numpy_s_stable_one(scale: int) -> None:
    """Ties stay in the order given, whether or not a place and its position share a number."""
    places = np.random.default_rng(3).integers(0, 4_000, 20_000) * scale
    order, in_order = units._stable_order_of(places)
    np.testing.assert_array_equal(order, np.argsort(places, kind="stable"))
    np.testing.assert_array_equal(in_order, np.sort(places))
    none = units._stable_order_of(places[:0])
    assert [len(each) for each in none] == [0, 0]


def test_each_cutoff_ends_its_key_s_rows_where_a_search_of_them_alone_does() -> None:
    rng = np.random.default_rng(4)
    codes, known = rng.integers(-1, 50, 2_000), rng.integers(0, 300, 2_000)
    keyed = units.keyed_rows_of(codes, 50, known.astype("datetime64[s]"))
    keys, cutoffs = rng.integers(0, 50, 700), rng.integers(-20, 330, 700)
    ends = units.ends_of(keyed, keys, units.offsets_of(keyed, cutoffs.astype("datetime64[s]")))
    before = [np.count_nonzero((codes == key) & (known < cutoff))
              for key, cutoff in zip(keys, cutoffs, strict=True)]
    np.testing.assert_array_equal(ends - keyed.firsts[keys], before)


@pytest.mark.scaling
def test_reading_a_keyless_node_up_to_each_outcome_scales_with_the_rows() -> None:
    # As many crew rows as Units, over 400 days, each Unit picked and shipped within one day,
    # both files in day order, so the time read is the work's and not scattered memory's.
    def job_at(count: int) -> Callable[[], units.UnitTable]:
        rng = np.random.default_rng(84)
        days = np.datetime64("2025-01-01", "s") + np.sort(
            rng.integers(0, 400, (2, count))).astype("timedelta64[D]")
        picked = days[0] + rng.integers(0, 43_200, count).astype("timedelta64[s]")
        shipped = picked + rng.integers(0, 43_200, count).astype("timedelta64[s]")
        stamped = days[1] + rng.integers(0, 86_400, count).astype("timedelta64[s]")
        keys = np.arange(count)
        crew = pd.DataFrame({"stamped_at": stamped, "staff": rng.normal(size=count)})
        nodes = [
            units.NodeEvents(node="pick", unit_key="id", time_column="picked_at", columns=[],
                             events=pd.DataFrame({"id": keys, "picked_at": picked})),
            units.NodeEvents(node="ship", unit_key="id", time_column="shipped_at",
                             columns=["on_time"], events=pd.DataFrame({
                                 "id": keys, "shipped_at": shipped, "on_time": 1.0})),
            units.NodeEvents(node="staffing", unit_key=None, time_column="stamped_at",
                             columns=["staff"], events=crew)]

        def build() -> units.UnitTable:
            return units.unit_table_of(nodes, [("staffing", "pick")], target_node="ship",
                                       targets=["on_time"], outcome_time_column="shipped_at")

        ordered = crew.sort_values("stamped_at", kind="stable")
        rows = np.searchsorted(ordered["stamped_at"].to_numpy(), shipped, side="left") - 1
        same_day = (rows >= 0) & (ordered["stamped_at"].to_numpy()[rows] >= days[0])
        # A pick at its Unit's very outcome doesn't count, so it gives no day to read.
        same_day &= picked < shipped
        expected = np.where(same_day, ordered["staff"].to_numpy()[rows], np.nan)
        np.testing.assert_array_equal(build().table["staff"], expected)
        return build

    scaling.check_time_scales(job_at, scaling.ROWS)
    # One Unit and one crew row more: the few columns of each, and their order in time.
    scaling.check_peak_grows_at_most(job_at, scaling.ROWS, 2 * scaling.COLUMN_COPIES_BYTES)


@pytest.mark.scaling
def test_reading_a_node_linked_by_its_own_keys_scales_with_the_rows() -> None:
    # As many crew rows as Units: each row one site's on one day, and each Unit shipped the day
    # after the one whose crew it reads.
    def job_at(count: int) -> Callable[[], units.UnitTable]:
        rng = np.random.default_rng(32)
        sites = np.arange(count) % 1000
        days = np.datetime64("2025-01-01", "s") + (np.arange(count) // 1000).astype(
            "timedelta64[D]")
        crew = pd.DataFrame({"site": sites, "day": days, "staff": rng.normal(size=count)})
        read = rng.integers(0, count, count)
        shipments = pd.DataFrame({
            "id": np.arange(count), "site": sites[read], "day": days[read], "on_time": 1.0,
            "shipped_at": days[read] + np.timedelta64(30, "h")})
        link = links.Link(dataset="clean-crew-1", keys=["site", "day"], known_at="day",
                          fixed=False)
        nodes = [
            units.NodeEvents(node="ship", unit_key="id", time_column="shipped_at",
                             columns=["on_time"], events=shipments),
            units.NodeEvents(node="staffing", unit_key=None, time_column="day",
                             columns=["staff"], events=crew, link_keys=link.keys,
                             known_at="day", known_times=units.seconds_known_of(crew["day"]),
                             last_rows_before=lambda targets, cutoffs: links.last_rows_of(
                                 link, targets, crew, cutoffs))]

        def build() -> units.UnitTable:
            return units.unit_table_of(nodes, [("staffing", "ship")], target_node="ship",
                                       targets=["on_time"], outcome_time_column="shipped_at")

        np.testing.assert_array_equal(build().table["staff"], crew["staff"].to_numpy()[read])
        return build

    scaling.check_time_scales(job_at, scaling.ROWS)
    # One Unit and one crew row more: the few columns of each, and their keys' codes.
    scaling.check_peak_grows_at_most(job_at, scaling.ROWS, 2 * scaling.COLUMN_COPIES_BYTES)


def test_an_edge_no_unit_has_both_times_for_is_said_to_be_unchecked() -> None:
    nodes = _nodes()
    pick = nodes[1].events
    nodes[1] = dataclasses.replace(nodes[1], events=pick[pick["order_id"] == "u9"])  # none
    result = _unit_table(nodes)
    order_to_pick = _edge_row(result, "order")
    assert pd.isna(order_to_pick["share at 'to' first, beyond the leeway"])
    assert order_to_pick["note"] == "No Unit has a time at both order and pick."


# --- Units that never reach the end -----------------------------------------------------------


def test_reached_the_end_is_a_second_target_with_the_share_that_dropped_out() -> None:
    result = _unit_table()
    assert _column(result, "reached the end") == [True, True, True, False]
    assert result.dropped_out_share == pytest.approx(0.25)


# --- Unit keys written two ways ---------------------------------------------------------------


def _order_and_ship(order_keys: pd.Series, ship_keys: pd.Series) -> units.UnitTable:
    """The Unit table of an order Node and a ship Node with these Unit keys and no times. Each
    order key has three events, so its keys and its events differ in number."""
    order = pd.DataFrame({"id": pd.concat([order_keys] * 3, ignore_index=True)})
    ship = pd.DataFrame({"id": ship_keys, "days": np.arange(len(ship_keys), dtype=float)})
    nodes = [
        units.NodeEvents(node="order", events=order, unit_key="id", time_column=None),
        units.NodeEvents(node="ship", events=ship, unit_key="id", time_column=None,
                         columns=["days"]),
    ]
    return units.unit_table_of(nodes, [("order", "ship")], target_node="ship",
                               targets=["days"], outcome_time_column=None)


def _says(text: str, value: object) -> bool:
    """Whether `text` holds `value` standing alone, not as part of a longer number or key."""
    return re.search(rf"(?<![\w-]){re.escape(str(value))}(?![\w-])", text) is not None


def _warnings_naming(result: units.UnitTable, first: str, second: str) -> list[str]:
    """The warnings that name both Nodes. In data with no time at both, only one on their keys
    does."""
    return [warning for warning in result.warnings
            if _says(warning, first) and _says(warning, second)]


@pytest.mark.parametrize(("order_keys", "ship_keys"), [
    pytest.param(["AB71", "CD85", "same"], ["ab71", "cd85", "same"], id="case"),
    pytest.param(["AB 71", "CD 85", "same"], ["AB71", "CD85", "same"], id="space"),
    pytest.param(["AB-71", "CD-85", "same"], ["AB_71", "CD/85", "same"], id="separator"),
    pytest.param(["0071", "0085", "same"], ["71", "85", "same"], id="leading zero"),
    pytest.param(["A-01", "B-05", "same"], ["a-1", "b-5", "same"], id="case and zero"),
    pytest.param(["2024-001", "2024-002", "same"], ["2024-1", "2024-2", "same"],
                 id="zero after a separator"),
    pytest.param(["2024-001", "2024-002", "same"], ["2024001", "2024002", "same"],
                 id="separator before a zero"),
])
def test_keys_written_two_ways_are_warned_of_and_never_joined(order_keys: list[str],
                                                              ship_keys: list[str]) -> None:
    result = _order_and_ship(pd.Series(order_keys), pd.Series(ship_keys))
    [warning] = _warnings_naming(result, "order", "ship")
    # Two keys match only once their spelling is set aside; "same" matches as written.
    assert _says(warning, 2)
    assert any(_says(warning, first) and _says(warning, second)
               for first, second in zip(order_keys[:2], ship_keys[:2], strict=True))
    # They may be different Units, so nothing says for certain that one is counted twice.
    assert "would count as two" in warning
    # The two spellings stay two Units.
    assert len(result.table) == 5
    assert result.has_unmatched_units


def test_keys_that_match_as_written_leave_no_unit_unmatched() -> None:
    result = _order_and_ship(pd.Series(["A-01", "B-05"]), pd.Series(["A-01"]))
    assert result.dropped_out_share == pytest.approx(0.5)
    assert not result.has_unmatched_units


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("numbers", [
    pytest.param(pd.Series([71, 85]), id="whole numbers"),
    # A missing key turns a column of whole numbers into decimals: 71.0 is still 71.
    pytest.param(pd.Series([71.0, 85.0, np.nan]), id="with a missing key"),
])
def test_a_number_against_the_same_text_is_warned_of_as_number_and_text(
        numbers: pd.Series, reverse: bool) -> None:
    keys = [numbers, pd.Series(pd.Categorical(["71", "85"]))]
    if reverse:
        keys.reverse()
    result = _order_and_ship(*keys)
    [warning] = _warnings_naming(result, "order", "ship")
    assert _says(warning, 2)
    assert _says(warning, 71) or _says(warning, 85)
    # The two spellings look alike on the page, so the warning says how they differ.
    assert "number" in warning
    assert "text" in warning
    assert len(result.table) == 4


def test_a_number_is_matched_with_its_text_with_decimals_and_not_with_ten_times_it() -> None:
    numbers = pd.Series([71, 85])
    [warning] = _warnings_naming(_order_and_ship(numbers, pd.Series(["71.0", "85.0"])),
                                 "order", "ship")
    assert _says(warning, 2)
    assert _warnings_naming(_order_and_ship(numbers * 10, pd.Series(["71.0", "85.0"])),
                            "order", "ship") == []


@pytest.mark.parametrize(("order_keys", "ship_keys"), [
    pytest.param(["A-1", "B-7"], ["A-11", "B-70"], id="keys that differ"),
    pytest.param(["A-01", "B-07"], ["A-01", "B-07"], id="keys that match"),
    pytest.param(["A-01", "B-07", "C-09"], ["A-01"], id="Units that never shipped"),
    # Both datasets hold both spellings, so each key is matched as it is written.
    pytest.param(["A-01", "a-1"], ["A-01", "a-1"], id="two spellings, each matched"),
])
def test_keys_that_differ_or_match_as_written_give_no_warning(order_keys: list[str],
                                                              ship_keys: list[str]) -> None:
    result = _order_and_ship(pd.Series(order_keys), pd.Series(ship_keys))
    assert _warnings_naming(result, "order", "ship") == []


def test_the_warning_counts_the_different_keys_in_one_dataset_that_would_become_one() -> None:
    ship = pd.Series(["a-1", "b7"])
    [apart] = _warnings_naming(_order_and_ship(pd.Series(["A-01", "B-7"]), ship),
                               "order", "ship")
    # The order Node's own A-01, A01 and A_1 would become one: they may be different Units.
    [together] = _warnings_naming(
        _order_and_ship(pd.Series(["A-01", "A01", "A_1", "B-7"]), ship), "order", "ship")
    assert not _says(apart, 3)
    assert _says(together, 3)
    # Two of the three are shown, so a person can check them.
    assert sum(_says(together, key) for key in ["A-01", "A01", "A_1"]) >= 2


def test_each_pair_of_nodes_whose_keys_are_written_two_ways_is_named() -> None:
    nodes = _nodes()
    nodes[1].events["order_id"] = ["U-1", "U-2", "U-1", "U-3", "U-2"]
    result = _unit_table(nodes)
    [order_and_pick] = _warnings_naming(result, "order", "pick")
    [pick_and_ship] = _warnings_naming(result, "pick", "ship")
    assert _says(order_and_pick, 3)
    assert _says(pick_and_ship, 3)
    # order and ship write their keys alike.
    assert _warnings_naming(result, "order", "ship") == []


@pytest.mark.parametrize(("pick_keys", "pick_shares"), [
    (["u1", "u2", "u1", "u3", "u2"], 3),
    (["u1", "u4", "u1", "u4", "u4"], 1),
    (["x1", "x2", "x1", "x3", "x2"], 0),
])
def test_the_nodes_table_says_how_many_units_each_shares_with_the_target_s_node(
        pick_keys: list[str], pick_shares: int) -> None:
    nodes = _nodes()
    nodes[1].events["order_id"] = pick_keys
    table = _artifact_table(_unit_table(nodes), units.NODES_ARTIFACT_ID).set_index("Node")
    shared = table["Units shared with the Target's Node"]
    # Four orders were placed, and three of them shipped.
    assert shared["order"] == 3
    assert shared["pick"] == pick_shares


# --- Refusals ---------------------------------------------------------------------------------


def test_a_targets_node_with_no_unit_key_is_refused() -> None:
    with pytest.raises(Refused, match="staffing, has no Unit key"):
        _unit_table(target_node="staffing", targets=["staff"], outcome_time_column=None)


def test_a_column_the_dataset_lacks_is_refused() -> None:
    nodes = _nodes()
    nodes[1] = dataclasses.replace(nodes[1], columns=["weight", "height"])
    with pytest.raises(Refused, match="height"):
        _unit_table(nodes)


def test_an_edge_naming_no_node_is_refused() -> None:
    with pytest.raises(Refused, match="pack"):
        units.unit_table_of(_nodes(), [*EDGES, ("pick", "pack")], target_node="ship",
                            targets=["on_time"], outcome_time_column="shipped_at")


def test_two_datasets_for_one_node_are_refused() -> None:
    with pytest.raises(Refused, match="pick"):
        _unit_table([*_nodes(), _nodes()[1]])


# --- Joining in 2 GB --------------------------------------------------------------------------


def _many_units(count: int, seed: int) -> list[units.NodeEvents]:
    """Synthetic data of `count` Units: one order event each, three pick events each, a ship
    event for nine in ten, and a staffing value for each of 400 days. The pick Node names
    each column made from its events."""
    rng = np.random.default_rng(seed)
    keys = np.arange(count) + 1_000_000
    placed = np.datetime64("2025-01-01", "s") + rng.integers(0, 365 * 86400, count).astype(
        "timedelta64[s]")
    pick_keys = np.repeat(keys, 3)
    picked = np.repeat(placed, 3) + rng.integers(3600, 86400, 3 * count).astype(
        "timedelta64[s]")
    shipped_units = rng.uniform(size=count) < 0.9
    shipped = placed[shipped_units] + np.timedelta64(2, "D")
    days = np.datetime64("2025-01-01", "s") + (np.arange(400) * 86400).astype("timedelta64[s]")
    return [
        units.NodeEvents(node="order", events=pd.DataFrame({
            "order_id": keys, "placed_at": placed, "amount": rng.normal(size=count)}),
            unit_key="order_id", time_column="placed_at", columns=["amount"]),
        units.NodeEvents(node="pick", events=pd.DataFrame({
            "order_id": pick_keys, "picked_at": picked,
            "pick_end": picked + np.timedelta64(1800, "s"),
            "weight": rng.normal(size=3 * count)}),
            unit_key="order_id", time_column="picked_at", start_column="picked_at",
            end_column="pick_end", columns=["weight", "pick: count", "pick: happened",
                                            "pick: duration in hours"]),
        units.NodeEvents(node="ship", events=pd.DataFrame({
            "order_id": keys[shipped_units], "shipped_at": shipped,
            "on_time": rng.integers(0, 2, int(shipped_units.sum())).astype(float)}),
            unit_key="order_id", time_column="shipped_at", columns=["on_time"]),
        units.NodeEvents(node="staffing", events=pd.DataFrame({
            "day": days, "staff": rng.integers(5, 15, 400).astype(float)}),
            unit_key=None, time_column="day", columns=["staff"]),
    ]


def _peak_bytes_per_unit(count: int) -> float:
    """The most memory Python held at once while building the Unit table of `count` Units,
    their datasets left out, per Unit."""
    nodes = _many_units(count, seed=7)
    tracemalloc.start()
    try:
        result = units.unit_table_of(nodes, EDGES, target_node="ship", targets=["on_time"],
                                     outcome_time_column="shipped_at")
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert len(result.table) == count
    assert {"pick: count", "pick: happened", "pick: duration in hours"} <= set(
        result.graph_names)
    return peak / count


@pytest.mark.scaling
def test_joining_disjoint_datasets_scales_with_their_count(tmp_path: Path) -> None:
    # The same 8,192 Units and 16,384 events, split into more datasets at one Node.
    # Each file names its Units in reverse order, then again in forward order.
    count = 8_192

    def job_at(datasets: int) -> Callable[[], units.UnitTable]:
        folders = []
        for index, ids in enumerate(np.split(np.arange(count), datasets)):
            folder = tmp_path / f"orders-{datasets}-{index}"
            raw = pd.DataFrame({"id": np.concatenate([ids[::-1], ids]).astype(str)})
            cache.write_column_cache([raw], {"id": {"type": "identifier"}}, folder)
            folders.append(folder)
        events = pd.DataFrame({"days": np.arange(2 * count, dtype=float)})
        ship = units.NodeEvents(node="ship", events=events, unit_key="id", time_column=None,
                                columns=["days"], key_folders=folders)

        def build() -> units.UnitTable:
            return units.unit_table_of([ship], [], target_node="ship", targets=["days"],
                                       outcome_time_column=None)

        # The last events, in the order each file first named the Units.
        last = events["days"].to_numpy().reshape(datasets, 2, -1)[:, 1, ::-1]
        np.testing.assert_array_equal(build().table["days"], last.ravel())
        return build

    scaling.check_time_scales(job_at, (8, 16))
    scaling.check_peak_flat(job_at, (8, 16))


@pytest.mark.scaling
def test_finding_keys_written_two_ways_scales_with_the_keys() -> None:
    def job_at(count: int) -> Callable[[], units.UnitTable]:
        # Half the different keys at each Node.
        order_keys = pd.Series([f"A-{number:07d}" for number in range(count // 2)])
        ship_keys = pd.Series([f"a{number}" for number in range(count // 2)])

        def build() -> units.UnitTable:
            return _order_and_ship(order_keys, ship_keys)

        [warning] = _warnings_naming(build(), "order", "ship")
        assert f"{count // 2:,}" in warning
        return build

    scaling.check_time_scales(job_at, scaling.ROWS)
    # Forty numbers a key: about 130 bytes for its Unit's row of the table, and the rest for its
    # spelling's hashes and codes, with the tables that number them.
    scaling.check_peak_grows_at_most(job_at, scaling.ROWS, 40 * 8)


@pytest.mark.scaling
def test_finding_keys_written_two_ways_scales_with_the_nodes() -> None:
    # Every second Node writes the same Units' keys another way.
    count = 50_000
    spellings = [pd.DataFrame({"id": [f"A-{number:07d}" for number in range(count)]}),
                 pd.DataFrame({"id": [f"a{number}" for number in range(count)]})]

    def job_at(node_count: int) -> Callable[[], units.UnitTable]:
        nodes = [units.NodeEvents(node=f"step {index}", events=spellings[index % 2],
                                  unit_key="id", time_column=None)
                 for index in range(node_count)]
        nodes[-1] = dataclasses.replace(
            nodes[-1], events=nodes[-1].events.assign(days=1.0), columns=["days"])

        def build() -> units.UnitTable:
            return units.unit_table_of(nodes, [], target_node=nodes[-1].node,
                                       targets=["days"], outcome_time_column=None)

        pairs_warned_of = [warning for warning in build().warnings
                           if "written two ways" in warning]
        assert len(pairs_warned_of) == (node_count // 2) ** 2
        return build

    scaling.check_time_scales(job_at, (4, 8))
    # Each Node more keeps its own events' codes and columns, and nothing for each pair.
    scaling.check_peak_grows_at_most(job_at, (4, 8), count * scaling.COLUMN_COPIES_BYTES)


@pytest.mark.scaling
def test_memory_per_unit_stays_flat_as_units_grow() -> None:
    fewer = _peak_bytes_per_unit(20_000)
    more = _peak_bytes_per_unit(80_000)
    # Four times the Units costs no more per Unit: the join is on integer codes, one column at
    # a time, never a table of every Node's events side by side.
    assert more < 1.25 * fewer, f"{more:.0f} bytes per Unit against {fewer:.0f}"
    # Five events and eleven columns per Unit: the work holds a few dozen numbers per Unit at
    # once (about 400 bytes), never hundreds.
    assert more < 1_000, f"{more:.0f} bytes per Unit"


def test_every_record_here_is_frozen_and_built_by_name() -> None:
    records = [value for value in vars(units).values()
               if isinstance(value, type) and dataclasses.is_dataclass(value)
               and value.__module__ == units.__name__]
    loose = [record.__name__ for record in records
             if not record.__dataclass_params__.frozen
             or not all(field.kw_only for field in dataclasses.fields(record))]
    assert records
    assert loose == []
