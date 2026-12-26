"""effects reads its Nodes through the links explore reads by (0.6's ticket 32).

The tests give `steps_effects.graphs_and_units` small planted Studies and read the Unit table it
builds, its record and its warnings. Every value recorded too late to be read is `TOO_LATE`, far
from any true one. The last tests run effects whole, through the runner, over a planted effect
of a dataset kept by site and day.

The rules pinned here where effects read otherwise before, each a result change:

- a row known at the very time of the outcome isn't read;
- where an event and the outcome share a day and one has only a date, the event counts, with a
  warning, however the Node is joined; 0.5 left out an event with a time on the day of such an
  outcome;
- a dataset with no times isn't read unless the Run file says that its values are fixed;
- a Node that attaches no time of its dataset is read by the dataset's own;
- with no outcome time named, the date that prepare split the Target's dataset on is it;
- the Run file's `links` name the keys, the known-at column and an earlier cutoff.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
from eda_helper import run_file, steps_effects, units
from eda_helper.effects_models import EVERY_UNIT
from eda_helper.graph import AttachedDataset, CausalGraph, Node, write_causal_graph
from eda_helper.records import StepInputs, StepResult
from eda_helper.refusals import Refused
from eda_helper.run import step_fingerprints_of

from test_steps_effects import (artifact_of, edit_run_file, one_row, piece_inputs, printed_by,
                                results_of, stub_report_in_place)
from test_steps_explore_links import CATEGORY, HOUR, IDENTIFIER, NUMBER, TIMESTAMP, write_clean

DATE = {"type": "date", "format": "%Y-%m-%d"}
GRAPH = "causal-graph-1"
SHIPPING, PICKING, STAFFING = "clean-shipping-1", "clean-picking-1", "clean-staffing-1"
SITES, LABELS = "clean-sites-1", "clean-labels-1"
# The orders again, each shipped on a date with no hour.
DELIVERIES = "clean-deliveries-1"
SITE_NAMES = ["Hull", "York"]
ORDER_COUNT = 60
TOO_LATE = 999.0
CREW_SLOPE, WEIGHT_SLOPE = -0.4, 0.3

NUMBERS = np.arange(ORDER_COUNT)
KEYS = np.array([f"A-{number:06d}" for number in NUMBERS], dtype=object)
# An order a day, each shipped at 15:00.
SHIPPED = np.datetime64("2024-01-02T15:00:00", "s") + NUMBERS * 24 * HOUR
WEIGHTS = 200.0 + NUMBERS


# --- The planted Studies ----------------------------------------------------------------------


def day_text(times: np.ndarray) -> np.ndarray:
    """The day of each of `times`, as a Raw data file writes a date with no hour."""
    return np.datetime_as_string(times, unit="D")


def picks_at(*pieces: tuple[np.ndarray, int, np.ndarray | float]) -> pd.DataFrame:
    """A pick for each order of each piece: the orders, the hours after their outcome, and the
    weights."""
    return pd.concat([pd.DataFrame({
        "order_id": KEYS[orders], "picked_at": SHIPPED[orders] + hours * HOUR,
        "weight": np.broadcast_to(weights, len(orders))})
        for orders, hours, weights in pieces], ignore_index=True)


def shipping_node() -> Node:
    return Node(name="shipping", datasets=[AttachedDataset(
        dataset=SHIPPING, columns=["shipped_at", "number"], unit_key="order_id")])


def node_of(name: str, dataset: str, columns: list[str], unit_key: str | None = "order_id",
            exposures: list[str] | None = None) -> Node:
    return Node(name=name, datasets=[AttachedDataset(
        dataset=dataset, columns=columns, unit_key=unit_key)], exposures=exposures or [])


def picking_node(columns: list[str]) -> Node:
    return node_of("picking", PICKING, columns)


@pytest.fixture
def study(tmp_path: Path) -> Path:
    """A Study of the shipped orders alone: `number` is each one's place, so a row of the Unit
    table says which order it is. An order is promised 12 hours before it is shipped, and `day`
    is the day before."""
    folder = tmp_path / "study"
    eh.new_study(folder)
    shipping = pd.DataFrame({
        "order_id": KEYS, "shipped_at": SHIPPED, "promised_at": SHIPPED - 12 * HOUR,
        "site": np.resize(SITE_NAMES, ORDER_COUNT), "day": day_text(SHIPPED - 24 * HOUR),
        "number": NUMBERS.astype(float)})
    write_clean(folder, SHIPPING, shipping,
                {"order_id": IDENTIFIER, "shipped_at": TIMESTAMP, "promised_at": TIMESTAMP,
                 "site": CATEGORY, "day": DATE, "number": NUMBER},
                unit_key="order_id", date_column="shipped_at")
    return folder


def write_picks(study: Path, picks: pd.DataFrame) -> None:
    types = {"order_id": IDENTIFIER, "picked_at": TIMESTAMP, "weight": NUMBER}
    if "posted_at" in picks:
        types["posted_at"] = TIMESTAMP
    write_clean(study, PICKING, picks, types, unit_key="order_id", date_column="picked_at")


def write_staffing(study: Path, staffing: pd.DataFrame) -> None:
    types = {"day": DATE, "crew": NUMBER}
    if "site" in staffing:
        types["site"] = CATEGORY
    write_clean(study, STAFFING, staffing, types, unit_key=None, date_column="day")


def a_named_link(dataset: str, keys: list[str] | None = None, *, known_at: str | None = None,
                 fixed: bool = False) -> dict[str, object]:
    return {"dataset": dataset, "keys": keys, "known_at": known_at, "fixed": fixed,
            "notes": ""}


@dataclass(frozen=True, kw_only=True)
class Built:
    """What the step made: its result, and the Unit table with each order at its number."""

    result: StepResult
    table: pd.DataFrame

    @property
    def warnings(self) -> list[str]:
        return artifact_of(self.result, steps_effects.GRAPHS_READ_ID)["warnings"]

    def node_row(self, node: str) -> pd.Series:
        return one_row(artifact_of(self.result, units.NODES_ARTIFACT_ID), Node=node)

    def read(self, column: str) -> np.ndarray:
        return self.table[column].to_numpy(dtype=float)


def effects_content(datasets: list[str], targets: list[dict[str, object]]) -> dict[str, object]:
    content = run_file.starting_run_file("effects")
    content["objective"]["question"] = "What changes how an order ships?"
    content["objective"]["targets"] = targets
    content["inputs"]["clean_datasets"] = datasets
    content["inputs"]["causal_graphs"] = [GRAPH]
    content["effects"]["outcome_time_column"] = "shipped_at"
    return content


def built_from(study: Path, nodes: list[Node],
               change: Callable[[dict[str, object]], None] = lambda content: None,
               edges: list[tuple[str, str]] | None = None) -> Built:
    """What the step makes of `nodes`, each with an edge into the last unless `edges` are
    given, its Run file changed by `change`. The graph is drawn once in a Study."""
    if edges is None:
        edges = [(node.name, nodes[-1].name) for node in nodes[:-1]]
    if not (study / f"{GRAPH}.json").exists():
        write_causal_graph(CausalGraph(version=GRAPH, nodes=nodes, edges=edges), study)
    predictors = [column for node in nodes[:-1] for column in node.datasets[0].columns
                  if not column.endswith(("_at", "_on")) and column != "day"]
    content = effects_content([node.datasets[0].dataset for node in nodes],
                              [{"target": "number", "predictors": predictors, "notes": ""}])
    change(content)
    plan = steps_effects.run_plan_proposal(StepInputs(run_file=content, study_folder=study))
    made = []

    def kept(*given: object, **named: object) -> units.UnitTable:
        made.append(units.unit_table_of(*given, **named))
        return made[-1]

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(steps_effects, "unit_table_of", kept)
        result = steps_effects.graphs_and_units(StepInputs(
            run_file=content, study_folder=study, earlier={"run_plan_proposal": plan}))
    table = made[0].table.set_index("number").reindex(NUMBERS)
    return Built(result=result, table=table)


def linking(*named: dict[str, object], cutoff_column: str | None = None
            ) -> Callable[[dict[str, object]], None]:
    """A change to a Run file, so its `links` say this."""
    def change(content: dict[str, object]) -> None:
        content["links"].update(datasets=list(named), cutoff_column=cutoff_column)
    return change


# --- Nothing recorded from the outcome on is read ---------------------------------------------


@pytest.mark.parametrize("made_from_events", ["picking: count", "picking: happened"])
def test_a_row_known_at_the_outcome_or_after_it_is_never_read(study: Path,
                                                              made_from_events: str) -> None:
    at_outcome, after = NUMBERS[::3], NUMBERS[1::3]
    # The first order was picked only at its outcome.
    write_picks(study, picks_at((NUMBERS[1:], -6, WEIGHTS[1:]), (at_outcome, 0, TOO_LATE),
                                (after, 5, TOO_LATE)))
    built = built_from(study, [picking_node(["picked_at", "weight", made_from_events]),
                               shipping_node()])
    np.testing.assert_allclose(built.read("weight"), [np.nan, *WEIGHTS[1:]])
    np.testing.assert_allclose(built.read(made_from_events), [0, *np.ones(ORDER_COUNT - 1)])
    # The Nodes' table still accounts for every event.
    row = built.node_row("picking")
    assert row[units.EVENTS_COUNTED] == ORDER_COUNT - 1
    assert row["events"] - row[units.EVENTS_COUNTED] == len(at_outcome) + len(after)
    assert row[[name for name in row.index if name.startswith("events left out")]].sum() == (
        len(at_outcome) + len(after))


def write_inspections(study: Path, *pieces: tuple[np.ndarray, int, np.ndarray | float]) -> None:
    """Inspections of the orders that each of `pieces` numbers, dated so many days from its
    outcome's, with a score."""
    write_clean(study, "clean-inspections-1", pd.DataFrame({
        "order_id": np.concatenate([KEYS[numbers] for numbers, _, _ in pieces]),
        "inspected_on": np.concatenate([day_text(SHIPPED[numbers] + days * 24 * HOUR)
                                        for numbers, days, _ in pieces]),
        "score": np.concatenate([np.broadcast_to(score, len(numbers)).astype(float)
                                 for numbers, _, score in pieces])}),
        {"order_id": IDENTIFIER, "inspected_on": DATE, "score": NUMBER}, unit_key="order_id",
        date_column="inspected_on")


def inspection_node(made_from_events: str | None = None) -> Node:
    columns = ["inspected_on", "score"]
    if made_from_events is not None:
        columns.append(made_from_events)
    return node_of("inspection", "clean-inspections-1", columns)


def the_warning_of_dates(built: Built) -> str:
    """The one warning of values that rest on a date with no hour."""
    (warning,) = [text for text in built.warnings if "There are only dates in" in text]
    return warning


def test_a_date_with_no_hour_counts_on_the_outcome_s_own_day_with_a_warning(
        study: Path) -> None:
    # A third of the orders are inspected on the day they shipped, as well as the day before.
    same_day = NUMBERS[::3]
    write_inspections(study, (NUMBERS, -1, 1.0), (same_day, 0, WEIGHTS[same_day]),
                      (NUMBERS, 1, TOO_LATE))
    built = built_from(study, [inspection_node("inspection: count"), shipping_node()])
    is_same_day = np.isin(NUMBERS, same_day)
    np.testing.assert_allclose(built.read("score"), np.where(is_same_day, WEIGHTS, 1.0))
    np.testing.assert_allclose(built.read("inspection: count"), np.where(is_same_day, 2, 1))
    warning = the_warning_of_dates(built)
    assert f"{len(same_day)} of the {ORDER_COUNT} Units have a value from inspection" in warning
    assert "may be wrong in size or direction" in warning
    assert "inspection's known_at" in warning
    # A lag, or an earlier day's row, isn't how this Node is joined.
    assert "lag" not in warning and "earlier day" not in warning and "day before" not in warning


def test_where_both_have_an_hour_nothing_is_said_of_dates(study: Path) -> None:
    write_picks(study, picks_at((NUMBERS, -6, WEIGHTS), (NUMBERS, 2, TOO_LATE)))
    built = built_from(study, [picking_node(["picked_at", "weight"]), shipping_node()])
    np.testing.assert_allclose(built.read("weight"), WEIGHTS)
    assert not [text for text in built.warnings if "only dates" in text]


def write_dated_shipping(study: Path) -> None:
    """The orders again as `DELIVERIES`, each shipped on a date with no hour, and promised at
    09:00 that day."""
    write_clean(study, DELIVERIES, pd.DataFrame({
        "order_id": KEYS, "shipped_on": day_text(SHIPPED),
        "promised_at": SHIPPED - 6 * HOUR, "number": NUMBERS.astype(float)}),
        {"order_id": IDENTIFIER, "shipped_on": DATE, "promised_at": TIMESTAMP,
         "number": NUMBER}, unit_key="order_id", date_column="shipped_on")


def test_an_outcome_with_only_a_date_counts_the_events_of_its_day_with_a_warning(
        study: Path) -> None:
    write_dated_shipping(study)
    write_picks(study, picks_at((NUMBERS, -6, WEIGHTS), (NUMBERS, 10, TOO_LATE)))
    built = built_from(study, [picking_node(["picked_at", "weight"]),
                               node_of("shipping", DELIVERIES, ["shipped_on", "number"])],
                       read_before_shipped_on)
    np.testing.assert_allclose(built.read("weight"), WEIGHTS)
    warning = the_warning_of_dates(built)
    assert "only dates in the outcome's shipped_on" in warning
    assert "effects.outcome_time_column" in warning and "known_at" not in warning


def read_before_shipped_on(content: dict[str, object]) -> None:
    content["effects"]["outcome_time_column"] = "shipped_on"


def test_an_outcome_with_only_a_date_still_gives_way_to_a_cutoff_with_an_hour(
        study: Path) -> None:
    write_dated_shipping(study)
    # Each order is promised at 09:00 on the day it shipped.
    write_picks(study, picks_at((NUMBERS, -8, WEIGHTS), (NUMBERS, -5, TOO_LATE)))

    def read_before_both(content: dict[str, object]) -> None:
        read_before_shipped_on(content)
        linking(cutoff_column="promised_at")(content)

    built = built_from(study, [picking_node(["picked_at", "weight"]),
                               node_of("shipping", DELIVERIES, ["shipped_on", "number"])],
                       read_before_both)
    np.testing.assert_allclose(built.read("weight"), WEIGHTS)
    assert f"{ORDER_COUNT} of the {ORDER_COUNT} Units" in the_warning_of_dates(built)


def test_a_node_joined_by_day_is_read_on_the_outcome_s_own_day_with_a_warning(
        study: Path) -> None:
    # Every second order is picked the day before it is shipped, the others on the day.
    day_before, same_day = NUMBERS[::2], NUMBERS[1::2]
    write_picks(study, picks_at((day_before, -30, 1.0), (same_day, -6, 1.0)))
    days = np.arange(np.datetime64("2023-12-30"), np.datetime64("2024-03-10"))
    crew = pd.Series(np.arange(len(days), dtype=float), index=day_text(days))
    write_staffing(study, pd.DataFrame({"day": crew.index, "crew": crew.to_numpy()}))
    built = built_from(study, [
        node_of("staffing", STAFFING, ["day", "crew"], unit_key=None),
        picking_node(["picked_at", "weight"]), shipping_node()],
        edges=[("staffing", "picking"), ("picking", "shipping")])
    picked = SHIPPED - 6 * HOUR
    picked[day_before] = SHIPPED[day_before] - 30 * HOUR
    np.testing.assert_allclose(built.read("crew"), crew[day_text(picked)])
    # Only the orders picked on the day of their outcome are warned of.
    (warning,) = [text for text in built.warnings if "only dates" in text]
    assert f"{len(same_day)} of the {ORDER_COUNT} Units have a value from staffing" in warning


def test_a_row_read_by_day_that_was_posted_after_the_outcome_is_never_read(study: Path) -> None:
    # Prepare split the staffing on when it was posted, and the graph names its day alone.
    write_picks(study, picks_at((NUMBERS, -6, 1.0)))
    staffing = pd.DataFrame({
        "day": day_text(SHIPPED), "crew": WEIGHTS,
        "posted_at": SHIPPED + np.where(NUMBERS % 2, 2, -8) * HOUR})
    write_clean(study, STAFFING, staffing,
                {"day": DATE, "crew": NUMBER, "posted_at": TIMESTAMP}, unit_key=None,
                date_column="posted_at")
    built = built_from(study, [
        node_of("staffing", STAFFING, ["day", "crew"], unit_key=None),
        picking_node(["picked_at", "weight"]), shipping_node()],
        edges=[("staffing", "picking"), ("picking", "shipping")])
    np.testing.assert_allclose(built.read("crew"), np.where(NUMBERS % 2, np.nan, WEIGHTS))


def test_staffing_by_day_and_an_outcome_with_only_a_date_give_an_estimate(study: Path) -> None:
    rng = np.random.default_rng(32)
    crew = rng.integers(3, 16, ORDER_COUNT).astype(float)
    write_clean(study, DELIVERIES, pd.DataFrame({
        "order_id": KEYS, "shipped_on": day_text(SHIPPED),
        "number": 5 + CREW_SLOPE * crew + rng.normal(0, 0.5, ORDER_COUNT)}),
        {"order_id": IDENTIFIER, "shipped_on": DATE, "number": NUMBER}, unit_key="order_id",
        date_column="shipped_on")
    write_staffing(study, pd.DataFrame({"day": day_text(SHIPPED), "crew": crew}))
    write_causal_graph(CausalGraph(version=GRAPH, nodes=[
        node_of("staffing", STAFFING, ["day", "crew"], None, ["crew"]),
        node_of("shipping", DELIVERIES, ["shipped_on", "number"])],
        edges=[("staffing", "shipping")]), study)
    content = effects_content([STAFFING, DELIVERIES], [
        {"target": "number", "predictors": ["crew"], "notes": ""}])
    content["effects"]["outcome_time_column"] = "shipped_on"
    earlier = {"run_plan_proposal": steps_effects.run_plan_proposal(
        StepInputs(run_file=content, study_folder=study))}
    earlier["graphs_and_units"] = steps_effects.graphs_and_units(piece_inputs(
        content, ("objective", "inputs", "links", "effects"), earlier, study))
    effects = steps_effects.node_effects(piece_inputs(
        content, ("objective", "effects"), earlier, study))
    row = one_row(artifact_of(effects, f"{steps_effects.NODE_EFFECTS_ID}-number"),
                  node="staffing", exposure="crew", segment=EVERY_UNIT)
    planted = CREW_SLOPE * (row["contrast_high"] - row["contrast_low"])
    assert row["low"] < planted < row["high"] < 0
    # The Report says that the dates alone don't show the order.
    [warning] = [text for text in artifact_of(
        earlier["graphs_and_units"], steps_effects.GRAPHS_READ_ID)["warnings"]
        if "only dates in staffing's day and the outcome's shipped_on" in text]
    assert f"{ORDER_COUNT} of the {ORDER_COUNT} Units have a value from staffing" in warning


def test_a_node_that_attaches_no_time_is_read_by_its_dataset_s_own(study: Path) -> None:
    write_picks(study, picks_at((NUMBERS, -6, WEIGHTS), (NUMBERS, 5, TOO_LATE)))
    built = built_from(study, [picking_node(["weight"]), shipping_node()])
    np.testing.assert_allclose(built.read("weight"), WEIGHTS)


def test_a_later_time_the_node_attaches_still_keeps_a_row_out(study: Path) -> None:
    # Prepare split the picks on `picked_at`; the graph names when each was posted.
    picks = picks_at((NUMBERS, -6, WEIGHTS), (NUMBERS, -2, TOO_LATE))
    picks["posted_at"] = picks["picked_at"].to_numpy() + np.repeat([1, 5], ORDER_COUNT) * HOUR
    write_picks(study, picks)
    built = built_from(study, [picking_node(["posted_at", "weight"]), shipping_node()])
    np.testing.assert_allclose(built.read("weight"), WEIGHTS)


def test_with_no_outcome_time_named_the_date_prepare_split_on_is_it(study: Path) -> None:
    write_picks(study, picks_at((NUMBERS, -6, WEIGHTS), (NUMBERS, 5, TOO_LATE)))
    built = built_from(study, [picking_node(["picked_at", "weight"]), shipping_node()],
                       name_no_outcome_time)
    np.testing.assert_allclose(built.read("weight"), WEIGHTS)


def with_no_outcome_time(study: Path) -> None:
    """Write the shipped orders again, prepared with no date to split on and none named."""
    for path in sorted((study / SHIPPING).rglob("*"), reverse=True):
        path.unlink() if path.is_file() else path.rmdir()
    (study / SHIPPING).rmdir()
    write_clean(study, SHIPPING, pd.DataFrame({"order_id": KEYS,
                                               "number": NUMBERS.astype(float)}),
                {"order_id": IDENTIFIER, "number": NUMBER}, unit_key="order_id",
                date_column=None)


def name_no_outcome_time(content: dict[str, object]) -> None:
    content["effects"]["outcome_time_column"] = None


def test_with_no_outcome_time_known_a_dataset_with_times_is_refused_with_both_ways_on(
        study: Path) -> None:
    with_no_outcome_time(study)
    write_picks(study, picks_at((NUMBERS, -6, WEIGHTS)))
    nodes = [picking_node(["picked_at", "weight"]),
             node_of("shipping", SHIPPING, ["number"])]
    with pytest.raises(Refused) as refused:
        built_from(study, nodes, name_no_outcome_time)
    said = str(refused.value)
    assert PICKING in said and "effects.outcome_time_column" in said
    assert "never change, set fixed to true for it in the Run file's links.datasets" in said

    # The second way on works: every order reads its weight.
    def say_they_never_change(content: dict[str, object]) -> None:
        name_no_outcome_time(content)
        linking(a_named_link(PICKING, fixed=True))(content)

    np.testing.assert_allclose(built_from(study, nodes, say_they_never_change).read("weight"),
                               WEIGHTS)


# --- What a sentence may claim ----------------------------------------------------------------


def reason_of(built: Built, column: str) -> str:
    (entry,) = [entry for entry in built.result.lineage_entries if entry.column == column]
    return entry.reason


def test_an_event_kept_out_by_when_it_was_posted_isn_t_said_to_have_come_late(
        study: Path) -> None:
    picks = picks_at((NUMBERS, -6, WEIGHTS), (NUMBERS, -2, TOO_LATE))
    picks["posted_at"] = picks["picked_at"].to_numpy() + np.repeat([1, 5], ORDER_COUNT) * HOUR
    write_picks(study, picks)
    nodes = [picking_node(["picked_at", "weight"]), shipping_node()]
    built = built_from(study, nodes, linking(a_named_link(PICKING, known_at="posted_at")))
    assert (f"{ORDER_COUNT} picking events that count as known, by their posted_at, only at "
            "their Unit's outcome or after it are left out.") in reason_of(built, "weight")


def test_an_event_with_only_a_date_isn_t_said_to_have_come_before_or_after_the_outcome(
        study: Path) -> None:
    write_inspections(study, (NUMBERS, 0, WEIGHTS))
    reason = reason_of(built_from(study, [inspection_node(), shipping_node()]), "score")
    assert "No inspection event is shown to have been known only at its Unit's" in reason
    assert "the date alone doesn't show that the event was known before it" in reason


# --- What the Run file's links name -----------------------------------------------------------


def test_the_known_at_column_named_says_when_a_row_was_known(study: Path) -> None:
    picks = picks_at((NUMBERS, -6, WEIGHTS), (NUMBERS, -2, TOO_LATE))
    # The later pick of each order was posted only after the order was shipped.
    picks["posted_at"] = picks["picked_at"].to_numpy() + np.repeat([1, 5], ORDER_COUNT) * HOUR
    write_picks(study, picks)
    nodes = [picking_node(["picked_at", "weight"]), shipping_node()]
    built = built_from(study, nodes, linking(a_named_link(PICKING, known_at="posted_at")))
    np.testing.assert_allclose(built.read("weight"), WEIGHTS)
    assert not [text for text in built.warnings if "posted_at" in text]


def test_a_later_date_in_the_same_dataset_is_warned_of(study: Path) -> None:
    picks = picks_at((NUMBERS, -6, WEIGHTS))
    picks["posted_at"] = picks["picked_at"].to_numpy() + 10 * HOUR
    write_picks(study, picks)
    built = built_from(study, [picking_node(["picked_at", "weight"]), shipping_node()])
    [warning] = [text for text in built.warnings if "posted_at" in text]
    assert PICKING in warning and "picked_at" in warning and "known_at" in warning


def test_an_earlier_cutoff_named_is_the_one_read_before(study: Path) -> None:
    write_picks(study, picks_at((NUMBERS, -20, WEIGHTS), (NUMBERS, -6, TOO_LATE)))
    built = built_from(study, [picking_node(["picked_at", "weight"]), shipping_node()],
                       linking(cutoff_column="promised_at"))
    np.testing.assert_allclose(built.read("weight"), WEIGHTS)


def test_a_node_linked_by_site_and_day_gives_each_unit_its_own_site_s_row(study: Path) -> None:
    days = day_text(SHIPPED - 24 * HOUR)
    staffing = pd.DataFrame({
        "site": np.repeat(SITE_NAMES, ORDER_COUNT), "day": np.tile(days, 2),
        "crew": np.arange(2 * ORDER_COUNT, dtype=float)})
    # No row for the last order's site and day, and one for the other site's.
    last_site = SITE_NAMES[(ORDER_COUNT - 1) % 2]
    staffing = staffing[~((staffing["day"] == days[-1]) & (staffing["site"] == last_site))]
    write_staffing(study, staffing)
    built = built_from(study, [node_of("staffing", STAFFING, ["day", "crew"], unit_key=None),
                               shipping_node()],
                       linking(a_named_link(STAFFING, ["site", "day"])))
    expected = NUMBERS + np.where(NUMBERS % 2, ORDER_COUNT, 0).astype(float)
    expected[-1] = np.nan
    np.testing.assert_allclose(built.read("crew"), expected)
    [warning] = [text for text in built.warnings if "no value from staffing" in text]
    assert warning.startswith(f"1 of the {ORDER_COUNT} Units at shipping has no value")
    assert ("no staffing row with the same site and day was known (by its day) before "
            "the Unit's shipped_at") in warning
    assert "Of these, 1 has no row with that site and day at all." in warning
    # Times of day wouldn't give it a row.
    assert "only dates" not in warning


def test_units_a_linked_node_gives_no_value_are_counted_by_why(study: Path) -> None:
    # Every row is of the day before its order's outcome, but for the late ones, posted the day
    # after it.
    shipping_days = day_text(SHIPPED - 24 * HOUR)
    staffing = pd.DataFrame({
        "site": np.resize(SITE_NAMES, ORDER_COUNT), "day": shipping_days,
        "posted_on": day_text(SHIPPED - 24 * HOUR), "crew": WEIGHTS})
    late, absent, untimed = NUMBERS[:3], NUMBERS[3:5], NUMBERS[5:6]
    staffing.loc[late, "posted_on"] = day_text(SHIPPED[late] + 24 * HOUR)
    staffing.loc[untimed, "posted_on"] = None
    staffing = staffing.drop(index=absent)
    write_clean(study, STAFFING, staffing, {"site": CATEGORY, "day": DATE, "posted_on": DATE,
                "crew": NUMBER}, unit_key=None, date_column="posted_on")
    built = built_from(study, [node_of("staffing", STAFFING, ["posted_on", "crew"], None),
                               shipping_node()],
                       linking(a_named_link(STAFFING, ["site", "day"])))
    read_none = np.isin(NUMBERS, [*late, *absent, *untimed])
    np.testing.assert_allclose(built.read("crew"), np.where(read_none, np.nan, WEIGHTS))
    [warning] = [text for text in built.warnings if "no value from staffing" in text]
    assert warning.startswith(f"6 of the {ORDER_COUNT} Units at shipping have no value")
    assert ("Of these, 2 have no row with that site and day at all, 3 have only rows known too "
            "late and 1 has only rows with no time.") in warning
    # No row is of the outcome's own day, so no value rests on a date alone.
    assert not [text for text in built.warnings if "only dates in" in text]


def test_a_linked_column_s_lineage_names_the_later_date_its_node_attaches(study: Path) -> None:
    days = day_text(SHIPPED - 24 * HOUR)
    late = NUMBERS % 3 == 0
    staffing = pd.DataFrame({
        "site": np.resize(SITE_NAMES, ORDER_COUNT), "day": days,
        "posted_at": np.where(late, SHIPPED + HOUR, SHIPPED - HOUR), "crew": WEIGHTS})
    write_clean(study, STAFFING, staffing, {"site": CATEGORY, "day": DATE,
                "posted_at": TIMESTAMP, "crew": NUMBER}, unit_key=None, date_column="day")
    built = built_from(study, [node_of("staffing", STAFFING, ["posted_at", "crew"], None),
                               shipping_node()],
                       linking(a_named_link(STAFFING, ["site", "day"])))
    np.testing.assert_allclose(built.read("crew"), np.where(late, np.nan, WEIGHTS))
    (entry,) = [entry for entry in built.result.lineage_entries if entry.column == "crew"]
    assert entry.raw_columns == ["site", "day", "posted_at", "crew"]
    assert "its posted_at where that is later" in entry.reason


def test_a_dataset_said_to_be_fixed_is_read_by_its_key_with_no_times(study: Path) -> None:
    write_clean(study, SITES, pd.DataFrame({"site": SITE_NAMES, "docks": [4.0, 9.0]}),
                {"site": CATEGORY, "docks": NUMBER}, unit_key=None, date_column=None)
    built = built_from(study, [node_of("sites", SITES, ["docks"], unit_key=None),
                               shipping_node()],
                       linking(a_named_link(SITES, ["site"], fixed=True)))
    np.testing.assert_allclose(built.read("docks"), np.resize([4.0, 9.0], ORDER_COUNT))


def write_labels(study: Path) -> None:
    write_clean(study, LABELS, pd.DataFrame({"order_id": KEYS, "grade": WEIGHTS}),
                {"order_id": IDENTIFIER, "grade": NUMBER}, unit_key="order_id",
                date_column=None)


def test_a_dataset_with_no_times_stays_out_with_the_warning_explore_gives(study: Path) -> None:
    write_labels(study)
    write_picks(study, picks_at((NUMBERS, -6, WEIGHTS)))
    built = built_from(study, [node_of("labels", LABELS, ["grade"]),
                               picking_node(["picked_at", "weight"]), shipping_node()])
    assert "grade" not in built.table
    np.testing.assert_allclose(built.read("weight"), WEIGHTS)
    [warning] = [text for text in built.warnings if LABELS in text]
    assert warning.startswith("The run goes on without grade. ")
    assert "links.datasets" in warning


def test_a_unit_key_s_dataset_said_to_be_fixed_is_read_with_no_times(study: Path) -> None:
    write_labels(study)
    built = built_from(study, [node_of("labels", LABELS, ["grade"]), shipping_node()],
                       linking(a_named_link(LABELS, fixed=True)))
    np.testing.assert_allclose(built.read("grade"), WEIGHTS)
    assert not [text for text in built.warnings if LABELS in text]


# --- What stays as it was ---------------------------------------------------------------------


def test_naming_the_unit_key_as_the_link_changes_nothing(study: Path) -> None:
    # No row here is one the two sets of rules read differently.
    write_picks(study, picks_at((NUMBERS, -20, 1.0), (NUMBERS[::2], -6, WEIGHTS[::2]),
                                (NUMBERS[::5], 5, TOO_LATE)))
    nodes = [picking_node(["picked_at", "weight", "picking: count"]), shipping_node()]
    by_default = built_from(study, nodes)
    named = built_from(study, nodes, linking(a_named_link(PICKING, ["order_id"])))
    even = NUMBERS % 2 == 0
    np.testing.assert_allclose(by_default.read("weight"), np.where(even, WEIGHTS, 1.0))
    np.testing.assert_allclose(by_default.read("picking: count"), np.where(even, 2, 1))
    pd.testing.assert_frame_equal(named.table, by_default.table)
    assert named.warnings == by_default.warnings
    assert named.result.lineage_entries == by_default.result.lineage_entries


def test_a_change_to_the_links_reads_the_nodes_again(study: Path) -> None:
    write_picks(study, picks_at((NUMBERS, -6, WEIGHTS)))
    write_causal_graph(CausalGraph(
        version=GRAPH, nodes=[picking_node(["picked_at", "weight"]), shipping_node()],
        edges=[("picking", "shipping")]), study)
    content = effects_content([PICKING, SHIPPING], [
        {"target": "number", "predictors": ["weight"], "notes": ""}])
    before = step_fingerprints_of(study, content)
    linking(cutoff_column="promised_at")(content)
    after = step_fingerprints_of(study, content)
    for step in ("graphs_and_units", "node_effects", "confirmation"):
        assert after[step] != before[step], step


# --- A planted effect of a dataset kept by site and day ---------------------------------------


@pytest.fixture(scope="module", params=[1, 0], ids=["the day before", "its own day"])
def staffed_run(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory
                ) -> dict[str, StepResult]:
    """Each step's result of an effects run where an order takes `CREW_SLOPE` days more for
    each person its own site had so many days before it was shipped, by a staffing dataset
    with only dates. The other site's crew says nothing of it. A dataset with no times is
    drawn too, and left out."""
    rng = np.random.default_rng(32)
    study = tmp_path_factory.mktemp("staffed") / "study"
    eh.new_study(study)
    days = np.arange(np.datetime64("2024-01-01"), np.datetime64("2024-01-01") + 150)
    crew = rng.integers(3, 16, (len(days), 2)).astype(float)
    # Six orders for each site and day.
    day, site = (np.repeat(index.ravel(), 6) for index in np.indices(crew.shape))
    count = len(day)
    keys = np.array([f"A-{number:06d}" for number in range(count)], dtype=object)
    after = request.param * 24 * 3600 + rng.integers(8 * 3600, 18 * 3600, count)
    shipped = days[day].astype("datetime64[s]") + after.astype("timedelta64[s]")
    weight = rng.normal(10, 2, count)
    delay = 5 + CREW_SLOPE * crew[day, site] + WEIGHT_SLOPE * weight + rng.normal(0, 1, count)
    write_clean(study, SHIPPING, pd.DataFrame({
        "order_id": keys, "shipped_at": shipped, "site": np.array(SITE_NAMES)[site],
        "day": day_text(days[day]), "delay": delay}),
        {"order_id": IDENTIFIER, "shipped_at": TIMESTAMP, "site": CATEGORY, "day": DATE,
         "delay": NUMBER}, unit_key="order_id", date_column="shipped_at")
    write_picks(study, pd.DataFrame({
        "order_id": keys, "picked_at": shipped - 2 * HOUR, "weight": weight}))
    write_staffing(study, pd.DataFrame({
        "site": np.tile(SITE_NAMES, len(days)), "day": np.repeat(day_text(days), 2),
        "crew": crew.ravel()}))
    write_clean(study, LABELS,
                pd.DataFrame({"order_id": keys, "grade": rng.normal(size=count)}),
                {"order_id": IDENTIFIER, "grade": NUMBER}, unit_key="order_id",
                date_column=None)
    nodes = [node_of("staffing", STAFFING, ["day", "crew"], None, ["crew"]),
             node_of("labels", LABELS, ["grade"], exposures=["grade"]),
             node_of("picking", PICKING, ["picked_at", "weight"], exposures=["weight"]),
             Node(name="shipping", datasets=[AttachedDataset(
                 dataset=SHIPPING, columns=["shipped_at", "delay"], unit_key="order_id")])]
    write_causal_graph(CausalGraph(version=GRAPH, nodes=nodes, edges=[
        (node.name, "shipping") for node in nodes[:-1]]), study)
    run = eh.open_study(study).new_run("effects", "staffed")
    folder = study / "run-effects-staffed-1"
    named = effects_content([STAFFING, LABELS, PICKING, SHIPPING], [
        {"target": "delay", "predictors": ["crew", "grade", "weight"], "notes": ""}])

    def configure(content: dict[str, object]) -> None:
        for section in ("objective", "inputs", "effects"):
            content[section] = named[section]
        linking(a_named_link(STAFFING, ["site", "day"]))(content)

    edit_run_file(folder, configure)
    with stub_report_in_place():
        printed_by(run.go)
        run.decide("run-plan", "accept", reason="The data are small on purpose.")
        printed_by(run.go)
    return results_of(folder)


def test_a_planted_effect_of_a_site_and_day_dataset_is_found(
        staffed_run: dict[str, StepResult]) -> None:
    table = artifact_of(staffed_run["node_effects"], f"{steps_effects.NODE_EFFECTS_ID}-delay")
    for node, exposure, slope in (("staffing", "crew", CREW_SLOPE),
                                  ("picking", "weight", WEIGHT_SLOPE)):
        row = one_row(table, graph=GRAPH, node=node, exposure=exposure, segment=EVERY_UNIT,
                      target="delay")
        planted = slope * (row["contrast_high"] - row["contrast_low"])
        assert row["low"] < planted < row["high"], (exposure, planted, row)
    crew = one_row(table, node="staffing", exposure="crew", segment=EVERY_UNIT, target="delay")
    assert crew["high"] < 0, "the effect is told apart from none"
    # Six orders share each row of the staffing, so their errors aren't taken as independent.
    assert crew["standard_error_kind"] == "clustered"


def test_only_an_effect_of_the_outcome_s_own_day_is_warned_of(
        staffed_run: dict[str, StepResult], request: pytest.FixtureRequest) -> None:
    record = artifact_of(staffed_run["graphs_and_units"], steps_effects.GRAPHS_READ_ID)
    warnings = [text for text in record["warnings"] if "only dates in staffing's day" in text]
    is_own_day = "its own day" in request.node.name
    assert len(warnings) == is_own_day
    if is_own_day:
        assert f"{record['units']:,} of the {record['units']:,} Units" in warnings[0]
        # Linked by its own keys, it is read by no lag.
        assert "keyless_lag_days" not in warnings[0]
        assert "link it by that day" in warnings[0]


def test_a_run_goes_on_to_its_end_without_a_node_that_has_no_times(
        staffed_run: dict[str, StepResult]) -> None:
    record = artifact_of(staffed_run["graphs_and_units"], steps_effects.GRAPHS_READ_ID)
    assert [text for text in record["warnings"]
            if text.startswith("The run goes on without grade. ")]
    table = artifact_of(staffed_run["node_effects"], f"{steps_effects.NODE_EFFECTS_ID}-delay")
    assert table.loc[table["exposure"] == "grade", ["low", "high"]].isna().all(axis=None)
    assert "confirmation" in staffed_run
