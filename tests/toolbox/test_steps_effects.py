"""effects' steps, `eda_helper/steps_effects.py` (build ticket 43), run through the runner
(ticket 37) as a person runs them: `go`, a Decision on the Run plan, then `go` again.

Every test reads one effects run over a small synthetic Study the file makes once, with three
Nodes drawn from a known graph: `staffing`, staff per day with no Unit key; `orders`, one row
per order (its Unit); and `deliveries`, the last Node, holding the Targets `delivery_days` and
`late`. Each delivery takes `ITEMS_SLOPE` days more per item and `STAFF_SLOPE` days per person
on shift that day; one order in twenty is never dispatched. The run reads two graphs: the
true one, `causal-graph-1`, and `causal-graph-2`, which leaves out staffing's edge into
deliveries. effects' Report is ticket 47's, so the run writes a stub Report in its place.
`test_steps_prepare.py` holds the run's steps, with each Workflow's, to their stated cost.
"""

from __future__ import annotations

import contextlib
import dataclasses
import io
import json
import math
import re
import shutil
import tracemalloc
from collections import Counter
from collections.abc import Callable, Iterator
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
import scaling
import report_checks
from eda_helper import (
    cache,
    clean_dataset,
    dashboard,
    effects_models,
    graph_data,
    graphical_models,
    run_file,
    steps_effects,
    streamed_fits,
    units,
    wording,
    workflows,
)
from eda_helper.checkpoints import saved_result
from eda_helper.effects_models import EVERY_UNIT
from eda_helper.graph import AttachedDataset, CausalGraph, Node, write_causal_graph
from eda_helper.records import ArtifactData, Proposal, StepInputs, StepResult
from eda_helper.refusals import Refused
from eda_helper.run import step_fingerprints_of


SEED = 43
FIRST_DAY = "2024-01-01"
DAYS = 200
ORDERS_A_DAY = 30
SITES = ("north", "south", "east")
# The planted values: delivery days per item, and per person on shift on the order's day.
ITEMS_SLOPE = 0.5
STAFF_SLOPE = -0.3
# The share of orders never dispatched, so they never reach the last Node.
NEVER_DISPATCHED = 0.05
TRUE_GRAPH = "causal-graph-1"
WRONG_GRAPH = "causal-graph-2"
TARGETS = ["delivery_days", "late"]
TIMESTAMP = {"type": "timestamp", "format": "%Y-%m-%d %H:%M:%S"}
ORDERS_TYPES = {"order_id": {"type": "identifier"}, "ordered_at": TIMESTAMP,
                "items": {"type": "integer"}, "site": {"type": "categorical"}}
STAFFING_TYPES = {"day": {"type": "date", "format": "%Y-%m-%d"}, "staff": {"type": "integer"}}
DELIVERIES_TYPES = {"order_id": {"type": "identifier"}, "dispatched_at": TIMESTAMP,
                    "delivery_days": {"type": "numeric"}, "late": {"type": "boolean"}}
PLAN_REASON = "Each Node's dataset is small on purpose: a synthetic test."
# The budget a step's memory peak is held to, in MiB, on these 6,000 Units: far below the work
# computer's 1 GB, which the full-size run (ticket 54) measures.
MEMORY_BUDGET_MIB = 200


# --- The synthetic Study ---------------------------------------------------------------------


@contextlib.contextmanager
def stub_report_in_place() -> Iterator[None]:
    """effects' Workflow with the stub Report, for as long as the block runs."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(workflows.WORKFLOWS, "effects",
                      dataclasses.replace(workflows.EFFECTS,
                                          report=report_checks.stub_report, topics=()))
        yield


def printed_by(call: Callable[[], None]) -> str:
    """What `call` prints."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        call()
    return printed.getvalue()


def raw_tables(seed: int = SEED, site_shift: dict[str, float] | None = None,
               orders_a_day: int = ORDERS_A_DAY) -> dict[str, pd.DataFrame]:
    """The three Nodes' Raw data, every value a string, with each row's part of the Split: by
    order for orders and deliveries, by day for staffing, `orders_a_day` orders each day.
    `site_shift`, where given, adds each site's planted shift to its orders' delivery days."""
    rng = np.random.default_rng(seed)
    days = pd.date_range(FIRST_DAY, periods=DAYS, freq="D")
    staff = rng.integers(5, 16, size=DAYS)
    count = DAYS * orders_a_day
    day_of_order = np.repeat(np.arange(DAYS), orders_a_day)
    ordered_at = (days[day_of_order] + pd.to_timedelta(rng.integers(8 * 3600, 16 * 3600,
                                                                     size=count), "s"))
    items = 1 + rng.poisson(2, size=count)
    delivery_days = (1.0 + ITEMS_SLOPE * items + STAFF_SLOPE * staff[day_of_order]
                     + rng.normal(0, 1, size=count) + 3.0)
    order_parts = rng.choice(["training", "validation", "confirmation"], size=count,
                             p=[0.6, 0.2, 0.2])
    dispatched = rng.random(count) >= NEVER_DISPATCHED
    order_ids = np.array([f"O{number:05d}" for number in range(count)])
    orders = pd.DataFrame({
        "order_id": order_ids, "ordered_at": ordered_at.strftime("%Y-%m-%d %H:%M:%S"),
        "items": items.astype(str), "site": rng.choice(SITES, size=count),
        "part": order_parts})
    staffing = pd.DataFrame({
        "day": days.strftime("%Y-%m-%d"), "staff": staff.astype(str),
        "part": rng.choice(["training", "validation", "confirmation"], size=DAYS)})
    if site_shift is not None:
        delivery_days = delivery_days + orders["site"].map(site_shift).to_numpy()
    dispatched_at = ordered_at[dispatched] + pd.Timedelta(hours=1)
    deliveries = pd.DataFrame({
        "order_id": order_ids[dispatched],
        "dispatched_at": dispatched_at.strftime("%Y-%m-%d %H:%M:%S"),
        "delivery_days": [f"{value:.3f}" for value in delivery_days[dispatched]],
        "late": np.where(delivery_days[dispatched] > 4.5, "true", "false"),
        "part": order_parts[dispatched]})
    return {"orders": orders, "staffing": staffing, "deliveries": deliveries}


def write_clean_dataset(study_folder: Path, name: str, raw: pd.DataFrame,
                        types: dict[str, dict[str, object]], unit_key: str | None) -> None:
    """`raw` as the Clean dataset `name` in the Study, as prepare exports one, with the Run file
    that made it (its Unit key accepted) and each row's part."""
    cache_folder = study_folder / f"typed-columns-{name}"
    columns = list(types)
    new_columns = {}
    if clean_dataset.LEFT_OUT_COLUMN in raw:
        new_columns[clean_dataset.LEFT_OUT_COLUMN] = raw[clean_dataset.LEFT_OUT_COLUMN]
    cache.write_column_cache([raw[columns]], types, cache_folder)
    prepared = run_file.starting_run_file("prepare")
    if unit_key is not None:
        proposal = Proposal(id=f"unit_key:{unit_key}", step="column_proposals",
                            columns=[unit_key], change={"unit_key": unit_key},
                            evidence="Nearly every value differs.")
        prepared["proposals"] = [dataclasses.asdict(proposal)]
        prepared["decisions"] = {proposal.id: {
            "answer": "accept", "reason": "", "date": "2026-12-04", "new_value": None,
            "made_in_bulk": False, "stale": False}}
    prepare_path = study_folder / f"prepare-{name}.json"
    run_file.write_run_file(prepared, prepare_path)
    clean_dataset.write_clean_dataset(
        study_folder / name, cache_folder=cache_folder, cached_columns=columns,
        new_columns=new_columns, part=raw["part"].reset_index(drop=True),
        lineage={"entries": [], "cleaning_scripts": []}, profile={}, run_file=prepare_path)
    prepare_path.unlink()
    shutil.rmtree(cache_folder)


def nodes_of(staff_exposures: list[str] | None = None,
             order_exposures: list[str] | None = None) -> list[Node]:
    """The three Nodes, in time order, each with its Clean dataset attached."""
    if staff_exposures is None:
        staff_exposures = ["staff"]
    if order_exposures is None:
        order_exposures = ["items"]
    return [
        Node(name="staffing", datasets=[AttachedDataset(
            dataset="clean-staffing-1", columns=["day", "staff"])], exposures=staff_exposures),
        Node(name="orders", datasets=[AttachedDataset(
            dataset="clean-orders-1", columns=["ordered_at", "items", "site"],
            unit_key="order_id")], exposures=order_exposures),
        Node(name="deliveries", datasets=[AttachedDataset(
            dataset="clean-deliveries-1", columns=["dispatched_at", *TARGETS],
            unit_key="order_id")]),
    ]


def make_study(folder: Path, site_shift: dict[str, float] | None = None,
               order_exposures: list[str] | None = None,
               orders_a_day: int = ORDERS_A_DAY) -> Path:
    """The synthetic Study: its three Clean datasets and the two Causal graphs, with each
    site's planted shift in delivery days, the orders Node's exposures and the orders each day
    where given."""
    tables = raw_tables(site_shift=site_shift, orders_a_day=orders_a_day)
    write_study(folder, tables, order_exposures)
    return folder


def write_study(folder: Path, tables: dict[str, pd.DataFrame],
                order_exposures: list[str] | None = None) -> None:
    """Write the three Nodes and both graphs for the given Raw data and Split."""
    eh.new_study(folder)
    write_clean_dataset(folder, "clean-orders-1", tables["orders"], ORDERS_TYPES, "order_id")
    write_clean_dataset(folder, "clean-staffing-1", tables["staffing"], STAFFING_TYPES, None)
    write_clean_dataset(folder, "clean-deliveries-1", tables["deliveries"], DELIVERIES_TYPES,
                        "order_id")
    edges = [("staffing", "deliveries"), ("orders", "deliveries")]
    nodes = nodes_of(order_exposures=order_exposures)
    write_causal_graph(CausalGraph(version=TRUE_GRAPH, nodes=nodes, edges=edges), folder)
    write_causal_graph(CausalGraph(version=WRONG_GRAPH, nodes=nodes,
                                   edges=[("orders", "deliveries")]), folder)


def name_the_run(content: dict[str, object]) -> None:
    """The effects run's Objective, inputs, Grouping column and effects options."""
    content["objective"]["question"] = "How much do items and staff change delivery days?"
    content["objective"]["targets"] = [
        {"target": target, "predictors": ["items", "staff"], "notes": ""}
        for target in TARGETS]
    content["inputs"]["clean_datasets"] = ["clean-staffing-1", "clean-orders-1",
                                           "clean-deliveries-1"]
    content["inputs"]["causal_graphs"] = [TRUE_GRAPH, WRONG_GRAPH]
    content["columns"]["grouping_columns"] = ["site"]
    content["effects"]["outcome_time_column"] = "dispatched_at"
    content["effects"]["what_if"] = [{"node": "staffing", "value": 12},
                                    {"node": "staffing", "value": 60}]


def edit_run_file(run_folder: Path, change: Callable[[dict[str, object]], None]) -> None:
    """Change the run's Run file by hand, as a text editor would."""
    content = run_file.read_run_file(run_folder / "run.json")
    change(content)
    run_file.write_run_file(content, run_folder / "run.json")


@dataclasses.dataclass
class Finished:
    """The effects run, run to its end: its Study's and run's folders, what each `go`
    printed, and each step's result, read back from its Checkpoint."""

    study_folder: Path
    run_folder: Path
    printed: list[str]
    results: dict[str, StepResult]


def results_of(run_folder: Path) -> dict[str, StepResult]:
    """Each step's whole result, read back from its Checkpoint."""
    content = run_file.read_run_file(run_folder / "run.json")
    fingerprints = step_fingerprints_of(run_folder.parent, content)
    results = {}
    for name, fingerprint in fingerprints.items():
        result = saved_result(run_folder, name, fingerprint)
        assert result is not None, f"{name} has no Checkpoint"
        results[name] = result
    return results


@pytest.fixture(scope="module")
def finished(tmp_path_factory: pytest.TempPathFactory) -> Finished:
    folder = make_study(tmp_path_factory.mktemp("effects") / "study")
    run = eh.open_study(folder).new_run("effects", "delivery")
    run_folder = folder / "run-effects-delivery-1"
    edit_run_file(run_folder, name_the_run)
    with stub_report_in_place():
        printed = [printed_by(run.go)]
        run.decide("run-plan", "accept", reason=PLAN_REASON)
        printed.append(printed_by(run.go))
    return Finished(study_folder=folder, run_folder=run_folder, printed=printed,
                    results=results_of(run_folder))


def artifact_of(result: StepResult, artifact_id: str) -> pd.DataFrame | dict[str, object]:
    """The data of the Artifact `artifact_id` among `result`'s."""
    found = [artifact for artifact in result.artifacts if artifact.id == artifact_id]
    assert len(found) == 1, [artifact.id for artifact in result.artifacts]
    return found[0].data


def effects_table(finished: Finished, target: str) -> pd.DataFrame:
    """node_effects' table for `target`."""
    return artifact_of(finished.results["node_effects"],
                       f"{steps_effects.NODE_EFFECTS_ID}-{target}")


def one_row(table: pd.DataFrame, **fields: str) -> pd.Series:
    """The one row of `table` whose columns hold `fields`."""
    chosen = table
    for column, value in fields.items():
        chosen = chosen[chosen[column] == value]
    assert len(chosen) == 1, chosen
    return chosen.iloc[0]


# --- The run as a person runs it -------------------------------------------------------------


def test_the_run_waits_only_at_the_run_plan_counted_from_each_node_s_dataset(
        finished: Finished) -> None:
    assert "Step 1 of 8" in finished.printed[0]
    assert "the run waits here for your Decision" in finished.printed[0]
    assert "the run waits here" not in finished.printed[1]
    assert "The run is done" in finished.printed[1]
    plan = finished.results["run_plan_proposal"]
    assert plan.proposals[0].refuse == []
    table = artifact_of(plan, "table:run-plan")
    assert table["rows"].notna().all(), table


def test_the_run_keeps_a_copy_of_each_graph_it_read(finished: Finished) -> None:
    record = artifact_of(finished.results["graphs_and_units"], steps_effects.GRAPHS_READ_ID)
    assert record["causal_graphs"] == [TRUE_GRAPH, WRONG_GRAPH]
    for version in (TRUE_GRAPH, WRONG_GRAPH):
        on_disk = json.loads((finished.study_folder / f"{version}.json").read_text("utf-8"))
        assert record["copies"][version] == on_disk
    packet_copy = finished.run_folder / "packet" / "record" / "graphs-read.json"
    assert json.loads(packet_copy.read_text("utf-8"))["copies"][TRUE_GRAPH]["edges"]


def test_the_unit_table_is_read_once_for_every_target_with_each_predictor_s_lineage(
        finished: Finished) -> None:
    result = finished.results["graphs_and_units"]
    nodes = artifact_of(result, units.NODES_ARTIFACT_ID)
    assert set(nodes["Node"]) == {"orders", "deliveries"}
    record = artifact_of(result, steps_effects.GRAPHS_READ_ID)
    assert record["targets"] == TARGETS
    assert record["units"] == DAYS * ORDERS_A_DAY
    assert 0.03 < record["dropped_out_share"] < 0.07
    assert len([artifact for artifact in result.artifacts
                if artifact.id == units.NODES_ARTIFACT_ID]) == 1
    lineage = json.loads((finished.run_folder / "lineage.json").read_text("utf-8"))
    by_column = {entry["column"]: entry for entry in lineage["entries"]}
    assert set(by_column) == {"items", "site", "staff"}
    assert "dispatched_at" in by_column["items"]["reason"]
    assert by_column["staff"]["raw_columns"] == ["day", "staff"]
    assert {entry["step"] for entry in lineage["entries"]} == {"graphs_and_units"}


def test_an_attached_column_also_chosen_as_unit_key_reads_its_levels_once(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    folder = make_study(tmp_path / "study", orders_a_day=2)
    nodes = nodes_of()
    nodes[1].datasets[0].columns.append("order_id")
    version = "causal-graph-3"
    write_causal_graph(CausalGraph(
        version=version, nodes=nodes, edges=[("staffing", "deliveries"),
                                            ("orders", "deliveries")]), folder)
    content = run_file.starting_run_file("effects")
    name_the_run(content)
    content["inputs"]["causal_graphs"] = [version]
    plan = steps_effects.run_plan_proposal(StepInputs(run_file=content, study_folder=folder))
    inputs = piece_inputs(content, ("objective", "inputs", "links", "effects"),
                          {"run_plan_proposal": plan}, folder)
    reads = Counter()

    def read_levels(dataset: Path, column: str) -> list[str]:
        if column == "order_id":
            reads[dataset.name] += 1
        return cache.read_levels(dataset, column)

    monkeypatch.setattr(clean_dataset, "read_levels", read_levels)
    result = steps_effects.graphs_and_units(inputs)
    assert artifact_of(result, steps_effects.GRAPHS_READ_ID)["units"] == DAYS * 2
    assert reads == {"clean-orders-1": 1, "clean-deliveries-1": 1}


def test_the_check_passes_the_true_graph_and_contradicts_the_wrong_one(
        finished: Finished) -> None:
    result = finished.results["graph_checks"]
    true_check = artifact_of(result, f"check:{TRUE_GRAPH}")
    wrong_check = artifact_of(result, f"check:{WRONG_GRAPH}")
    assert true_check["sentence"] == wording.not_contradicted_sentence(TRUE_GRAPH, 1)
    assert true_check["contradicted"] == 0
    assert wrong_check["contradicted"] == 1
    assert wrong_check["sentence"].startswith(f"The data contradict {WRONG_GRAPH}")
    table = artifact_of(result, steps_effects.GRAPH_CHECKS_ID)
    wrong = one_row(table, graph=WRONG_GRAPH, first_node="staffing",
                    second_node="deliveries")
    assert wrong["given"] == "orders"
    assert wrong["contradicted"]
    assert wrong["rows_are"] == "days"
    entries = [entry for entry in result.ledger_entries if entry.note.startswith(WRONG_GRAPH)]
    assert len(entries) == 2


def test_a_keyless_node_is_offered_a_calendar_node_in_each_graph(finished: Finished) -> None:
    proposals = finished.results["graph_checks"].proposals
    ids = [proposal.id for proposal in proposals]
    assert ids == [f"calendar_node:{TRUE_GRAPH}", f"calendar_node:{WRONG_GRAPH}"]
    # Each cites the record of the graphs read, which holds the keyless Node it rests on.
    assert all(proposal.artifact_ids == [steps_effects.GRAPHS_READ_ID]
               for proposal in proposals)


def test_the_search_proposes_the_found_graph_as_the_next_version(finished: Finished) -> None:
    result = finished.results["graph_search"]
    proposals = result.proposals
    assert [proposal.id for proposal in proposals] == ["graph_search:found-graph"]
    change = proposals[0].change
    assert change["version"] == "causal-graph-3"
    edges = {(edge["cause"], edge["effect"]) for edge in change["edges"]}
    assert edges == {("staffing", "deliveries"), ("orders", "deliveries")}
    assert "Accepted, it is saved" not in proposals[0].evidence
    assert proposals[0].artifact_ids == [steps_effects.GRAPH_SEARCH_ID,
                                         steps_effects.SEARCH_LINKS_ID]
    record = artifact_of(result, steps_effects.GRAPH_SEARCH_ID)
    assert record["ran"] and not record["stopped_early"]
    found = record["found_edges"]
    assert len(found) == 2
    assert all(sentence.startswith("Found in the data: ") for sentence in found)
    assert record["not_supported"] == {TRUE_GRAPH: [], WRONG_GRAPH: []}


def test_the_search_stops_at_its_time_limit_and_says_how_deep_it_got(
        finished: Finished, monkeypatch: pytest.MonkeyPatch) -> None:

    def one_round_in_time(table: graph_data.CrossProductTable,
                          work: list[tuple[str, str, list[list[str]]]], size: int) -> float:
        if size == 0:
            return 0.0
        return 3600.0

    monkeypatch.setattr(graph_data, "_seconds_per_test", one_round_in_time)
    record = search_record_at_limit(finished, minutes=1)
    assert record["stopped_early"] and record["largest_set_tested"] == 0
    assert record["sentences"][0].startswith(
        "The search stopped after testing sets of up to 0 columns")


def test_a_search_with_no_time_for_its_first_round_tests_each_drawn_edge_instead(
        finished: Finished) -> None:
    record = search_record_at_limit(finished, minutes=1e-9)
    assert not record["ran"]
    assert record["sentences"][0].startswith("The search was not run")
    assert record["not_supported"][TRUE_GRAPH] == []


def search_record_at_limit(finished: Finished, minutes: float) -> dict[str, object]:
    """The graph search's record, run again with a time limit of `minutes`."""
    effects = run_file.read_run_file(finished.run_folder / "run.json")["effects"]
    effects["search_time_limit_minutes"] = minutes
    inputs = StepInputs(run_file={"objective": {"confidence": 0.95}, "effects": effects},
                        earlier=dict(finished.results), study_folder=finished.study_folder)
    return artifact_of(steps_effects.graph_search(inputs), steps_effects.GRAPH_SEARCH_ID)


def test_the_blankets_keep_each_target_s_validation_measurements(finished: Finished) -> None:
    data_text = []
    for result in finished.results.values():
        for artifact in result.artifacts:
            data_text += texts_in(artifact.data)
    comparisons = [text for text in data_text if "the drawn graph agree on" in text]
    assert comparisons
    links = set()
    for comparison in comparisons:
        assert "link the graph lacks between delivery_days and the Target" not in comparison
        assert "link the graph lacks between late and the Target" not in comparison
        found = re.search(
            r"link the graph lacks between staff and the Target "
            r"\(([\d.]+), ([\d.]+) to ([\d.]+)\)", comparison)
        if found is not None:
            assert "Training" in comparison and "Validation" in comparison
            links.add(tuple(float(number) for number in found.groups()))
    # Staff is a named Predictor for both Targets. The Validation link differs between
    # delivery_days and late. Neither Target is offered as the other's Predictor.
    late, delivery_days = sorted(links)
    assert late == pytest.approx((0.5662, 0.4588, 0.6572), abs=0.005)
    assert delivery_days == pytest.approx((0.8738, 0.8332, 0.905), abs=0.005)


def test_blanket_work_follows_targets_and_shares_measurements_across_versions(
        finished: Finished, monkeypatch: pytest.MonkeyPatch) -> None:
    graphs = steps_effects._graphs_of(finished.study_folder, [TRUE_GRAPH, WRONG_GRAPH])
    graphs_read = steps_effects._read_of(finished.results)
    built = steps_effects._units_of(finished.study_folder, graphs, graphs_read)
    training = steps_effects._cross_product_table_of(built, "training", 0.95)
    validation = steps_effects._cross_product_table_of(built, "validation", 0.95)
    plan = finished.results["run_plan_proposal"]
    offered = [artifact for artifact in plan.artifacts
               if artifact.id == steps_effects._BLANKET_PREDICTORS_ID][0]
    calls, search_peaks = _counted_blanket_search(monkeypatch)
    expected_calls = [("Training", "delivery_days", 5), ("Validation", "delivery_days", 2),
                      ("Training", "late", 4), ("Validation", "late", 1)]
    cases = [(1, 1), (1, 2), (2, 1), (2, 2)]
    peaks = {}
    for target_count, graph_count in cases:
        calls.clear()
        search_peaks.clear()
        candidates = {name: offered.data[name] for name in TARGETS[:target_count]}
        case_plan = dataclasses.replace(
            plan, artifacts=[dataclasses.replace(offered, data=candidates)])
        inputs = StepInputs(earlier={"run_plan_proposal": case_plan})
        record = steps_effects._blankets_of(inputs, graphs[:graph_count], training,
                                           validation, len(built.table))
        assert record is not None
        assert calls == {(part, target): count for part, target, count
                         in expected_calls[:2 * target_count]}
        assert len(search_peaks) == target_count
        peaks[target_count, graph_count] = max(search_peaks)
        targets = record.data["targets"]
        assert list(targets) == TARGETS[:target_count]
        for target, result in targets.items():
            assert len(result["validation"]) == calls["Validation", target]
            assert list(result["comparisons"]) == [graph.version for graph
                                                    in graphs[:graph_count]]
    print(f"Peak Python bytes inside one blanket search by (Targets, graphs): {peaks}")
    assert max(peaks.values()) <= scaling.FLAT_PEAK_GROWTH * peaks[1, 1]


def _counted_blanket_search(monkeypatch: pytest.MonkeyPatch
                            ) -> tuple[Counter[tuple[str, str]], list[int]]:
    """Count actual measurements and trace fitting scratch apart from comparison outputs."""
    calls: Counter[tuple[str, str]] = Counter()
    search_peaks: list[int] = []
    measure = graphical_models.partial_correlation
    search = steps_effects.markov_blanket_of

    def counted(table: graph_data.CrossProductTable, first: list[str], second: list[str],
                given: list[str]) -> graph_data.PartialCorrelation:
        calls[table.part, first[0]] += 1
        return measure(table, first, second, given)

    def measured(training: graph_data.CrossProductTable,
                 validation: graph_data.CrossProductTable,
                 *, target: str, predictors: list[str]) -> graphical_models.MarkovBlanket:
        tracemalloc.start()
        try:
            return search(training, validation, target=target, predictors=predictors)
        finally:
            search_peaks.append(tracemalloc.get_traced_memory()[1])
            tracemalloc.stop()

    monkeypatch.setattr(graphical_models, "partial_correlation", counted)
    monkeypatch.setattr(steps_effects, "markov_blanket_of", measured)
    return calls, search_peaks


def test_each_exposure_s_adjustment_set_is_read_from_each_graph(finished: Finished) -> None:
    table = artifact_of(finished.results["adjustment_sets"], steps_effects.ADJUSTMENT_SETS_ID)
    staff = one_row(table, graph=TRUE_GRAPH, node="staffing", exposure="staff")
    assert staff["held_fixed"] == "items, site"
    items = one_row(table, graph=TRUE_GRAPH, node="orders", exposure="items")
    assert items["held_fixed"] == "staff"
    assert len(table) == 4


def test_effects_match_the_planted_values_within_their_intervals(finished: Finished) -> None:
    table = effects_table(finished, "delivery_days")
    for node, exposure, slope in (("orders", "items", ITEMS_SLOPE),
                                  ("staffing", "staff", STAFF_SLOPE)):
        row = one_row(table, graph=TRUE_GRAPH, node=node, exposure=exposure,
                      segment=EVERY_UNIT, target="delivery_days")
        planted = slope * (row["contrast_high"] - row["contrast_low"])
        assert row["low"] < planted < row["high"], (exposure, planted, row)
        assert row["claim"].startswith("If the drawn graph is right and complete, ")
    staff = one_row(table, graph=TRUE_GRAPH, node="staffing", exposure="staff",
                    segment=EVERY_UNIT, target="delivery_days")
    assert staff["standard_error_kind"] == "clustered"


def test_each_drawn_graph_has_an_observed_validation_score_and_model_card(
        finished: Finished) -> None:
    result = finished.results["node_effects"]
    for graph in (TRUE_GRAPH, WRONG_GRAPH):
        for target in TARGETS:
            (score,) = [entry for entry in result.artifacts
                        if entry.id.startswith("table:bayesian-network")
                        and graph in entry.id and target in entry.id]
            assert isinstance(score.data, pd.DataFrame)
            assert len(score.data) == 1
            assert score.data.select_dtypes(include="number").notna().to_numpy().any()
            assert "validation" in (score.title + score.caption).lower()
            assert 0 < score.n < DAYS * ORDERS_A_DAY / 2
            (card,) = [entry for entry in result.artifacts
                       if entry.id.startswith("model-card:bayesian-network")
                       and graph in entry.id and target in entry.id]
            assert isinstance(card.data, dict)
            assert card.data["target"] == target
            assert card.n > score.n


def test_each_drawn_graph_has_evidence_for_what_if_questions(finished: Finished) -> None:
    result = finished.results["node_effects"]
    tables = [entry for entry in result.artifacts if entry.id.startswith("table:what-if")]
    for graph in (TRUE_GRAPH, WRONG_GRAPH):
        for target in TARGETS:
            held = [entry.data for entry in tables if graph in entry.id and target in entry.id]
            assert held
            table = pd.concat(held, ignore_index=True)
            assert set(table["value"]) == {12, 60}
            supported = one_row(table, value=12)
            withheld = one_row(table, value=60)
            assert np.isfinite(supported["mean"])
            assert pd.isna(withheld["mean"])
            assert "Training" in withheld["warning"]


def test_effects_are_estimated_on_the_training_and_validation_parts(
        finished: Finished) -> None:
    table = effects_table(finished, "delivery_days")
    row = one_row(table, graph=TRUE_GRAPH, node="orders", exposure="items",
                  segment=EVERY_UNIT, target="delivery_days")
    reached = DAYS * ORDERS_A_DAY * (1 - NEVER_DISPATCHED)
    assert 0.75 * reached < row["n"] < 0.85 * reached


def test_the_split_follows_the_last_delivery_or_the_order_if_no_delivery(
        tmp_path: Path) -> None:
    # Of 400 orders, 300 reach the last Node. Its Split takes precedence, even where
    # it leaves a Unit out. The 100 without deliveries stay in the orders' Training part.
    tables = raw_tables(orders_a_day=2)
    tables["orders"]["part"] = "training"
    deliveries = tables["deliveries"].iloc[:300].copy()
    deliveries["part"] = np.repeat(["training", "validation", "confirmation"], [180, 60, 60])
    deliveries[clean_dataset.LEFT_OUT_COLUMN] = deliveries.index.isin([0, 299])
    # Reverse the key levels and put an earlier event of a Confirmation Unit last on disk.
    earlier_event = deliveries.iloc[[240]].assign(part="training")
    earlier_time = pd.to_datetime(earlier_event["dispatched_at"]) - pd.Timedelta(minutes=1)
    earlier_event["dispatched_at"] = earlier_time.dt.strftime("%Y-%m-%d %H:%M:%S")
    tables["deliveries"] = pd.concat([deliveries.iloc[::-1], earlier_event], ignore_index=True)
    folder = tmp_path / "study"
    write_study(folder, tables)
    content = run_file.starting_run_file("effects")
    name_the_run(content)
    plan = steps_effects.run_plan_proposal(StepInputs(run_file=content, study_folder=folder))
    earlier = {"run_plan_proposal": plan}
    earlier["graphs_and_units"] = steps_effects.graphs_and_units(
        piece_inputs(content, ("objective", "inputs", "links", "effects"), earlier, folder))
    effects = steps_effects.node_effects(
        piece_inputs(content, ("objective", "effects"), earlier, folder))
    earlier["node_effects"] = effects
    confirmed = steps_effects.confirmation(
        piece_inputs(content, ("objective",), earlier, folder))
    (score,) = [entry for entry in effects.artifacts
                if entry.id.startswith(steps_effects.NETWORK_SCORE_ID)
                and TRUE_GRAPH in entry.id and "delivery_days" in entry.id]
    assert score.n == 60
    # With no staffing parent the items model can include orders that never dispatched.
    reached = artifact_of(effects, f"{steps_effects.NODE_EFFECTS_ID}-reached-the-end")
    items = one_row(reached, graph=WRONG_GRAPH, exposure="items", segment=EVERY_UNIT)
    assert items["n"] == 179 + 60 + 100
    checked = artifact_of(confirmed, f"{steps_effects.CONFIRMATION_ID}-delivery_days")
    items = one_row(checked, graph=TRUE_GRAPH, exposure="items")
    assert items["earlier_n"] == 179 + 60
    assert items["n"] == 59


def test_two_graphs_give_each_node_s_effect_side_by_side(finished: Finished) -> None:
    table = effects_table(finished, "delivery_days")
    every_unit = table[(table["segment"] == EVERY_UNIT)
                       & (table["target"] == "delivery_days")]
    assert sorted(every_unit["graph"]) == [TRUE_GRAPH, TRUE_GRAPH, WRONG_GRAPH, WRONG_GRAPH]
    caption = finished.results["node_effects"].artifacts[0].caption
    assert f"The data contradict {WRONG_GRAPH} (see its check)" in caption
    assert TRUE_GRAPH not in caption
    wrong_staff = one_row(every_unit, graph=WRONG_GRAPH, exposure="staff")
    assert "draws no path" in wrong_staff["sentences"]
    true_items = one_row(every_unit, graph=TRUE_GRAPH, exposure="items")
    wrong_items = one_row(every_unit, graph=WRONG_GRAPH, exposure="items")
    assert true_items["n"] == wrong_items["n"]
    assert true_items["held_fixed"] == "staff"
    assert wrong_items["held_fixed"] == ""


def test_each_named_segment_gets_its_own_estimate(finished: Finished) -> None:
    table = effects_table(finished, "delivery_days")
    segments = set(table[table["graph"] == TRUE_GRAPH]["segment"])
    assert segments == {EVERY_UNIT, *[f"site = {site}" for site in SITES]}
    delivery_days = table[table["target"] == "delivery_days"]
    assert (delivery_days["note"] == "").all(), delivery_days["note"]
    north = one_row(delivery_days, graph=TRUE_GRAPH, exposure="staff", segment="site = north")
    assert north["held_fixed"] == "items"


def test_the_first_target_s_piece_also_estimates_reached_the_end(finished: Finished) -> None:
    first = effects_table(finished, "delivery_days")
    second = effects_table(finished, "late")
    reached = effects_table(finished, "reached-the-end")
    assert set(first["target"]) == {"delivery_days"}
    assert set(second["target"]) == {"late"}
    assert set(reached["target"]) == {units.REACHED_THE_END}
    late = one_row(second, graph=TRUE_GRAPH, exposure="items", segment=EVERY_UNIT)
    assert late["units"] == "percentage points"
    items = one_row(reached, graph=WRONG_GRAPH, exposure="items", segment=EVERY_UNIT)
    assert items["note"] == ""
    staff = one_row(reached, graph=TRUE_GRAPH, exposure="staff", segment=EVERY_UNIT)
    assert staff["note"].startswith("staff has a value only for Units that reached the end")
    assert "weren't matched" not in staff["note"]


def test_reached_the_end_s_note_says_some_units_may_be_unmatched(finished: Finished) -> None:
    graphs = steps_effects._graphs_of(finished.study_folder, [TRUE_GRAPH])
    built = steps_effects._units_of(finished.study_folder, graphs,
                                    steps_effects._read_of(finished.results))
    built = dataclasses.replace(built, unit_table=dataclasses.replace(
        built.unit_table, has_unmatched_units=True))
    effects = steps_effects._effects_of(
        built, graphs, [units.REACHED_THE_END], np.arange(len(built.table)), [],
        {"targets": []}, 0.95)
    [note] = {effect.why_not_estimated for effect in effects if effect.exposure == "staff"}
    assert "weren't matched at the end" in note


def test_reached_the_end_s_claims_and_ledger_entries_cite_its_own_table(
        finished: Finished) -> None:
    reached_id = f"{steps_effects.NODE_EFFECTS_ID}-reached-the-end"
    for name in ("node_effects", "confirmation"):
        result = finished.results[name]
        reached = [claim for claim in result.claims
                   if claim.target == units.REACHED_THE_END]
        assert len(reached) > 0
        own_id = reached_id
        if name == "confirmation":
            own_id = f"{steps_effects.CONFIRMATION_ID}-reached-the-end"
        assert all(claim.citations == [own_id] for claim in reached)
        entries = [entry for entry in result.ledger_entries
                   if entry.target == units.REACHED_THE_END]
        assert all(entry.artifact_id == own_id for entry in entries)


def test_each_claim_names_its_causal_graph(finished: Finished) -> None:
    for name, prefix in (("node_effects", steps_effects.NODE_EFFECTS_ID),
                         ("confirmation", steps_effects.CONFIRMATION_ID)):
        result = finished.results[name]
        texts = {claim.text for claim in result.claims}
        tables = [artifact for artifact in result.artifacts if artifact.id.startswith(prefix)]
        assert tables
        for artifact in tables:
            for row in artifact.data[artifact.data["note"] == ""].to_dict("records"):
                assert row["claim"].endswith(f" The drawn graph is {row['graph']}.")
                after = ""
                if name == "confirmation":
                    after = f" {row['sentence']}"
                assert f"{row['claim']}{after}" in texts


def test_the_confirmation_says_whether_each_estimate_is_consistent_with_the_earlier_one(
        finished: Finished) -> None:
    table = artifact_of(finished.results["confirmation"],
                        f"{steps_effects.CONFIRMATION_ID}-delivery_days")
    compared = table[(table["note"] == "") & (table["earlier_n"] > 0)]
    assert len(compared) > 0
    for row in compared.to_dict("records"):
        days = None
        if row["standard_error_kind"] == "clustered":
            days = int(row["days"])
        earlier = one_row(effects_table(finished, "delivery_days"), graph=row["graph"],
                          exposure=row["exposure"], target=row["target"],
                          segment=EVERY_UNIT)
        earlier_days = None
        if earlier["standard_error_kind"] == "clustered":
            earlier_days = int(earlier["days"])
        difference, (low, high) = effects_models.difference_from_earlier_of(
            row["estimate"], (row["low"], row["high"]), days,
            earlier_estimate=row["earlier_estimate"],
            earlier_interval=(row["earlier_low"], row["earlier_high"]),
            earlier_days=earlier_days, level=0.95)
        assert (row["difference"], row["difference_low"], row["difference_high"]) == (
            pytest.approx(difference), pytest.approx(low), pytest.approx(high))
        held_up = low <= 0.0 <= high
        verdict = "not consistent with the earlier estimate"
        opening = "It is not consistent with the earlier estimate on the Confirmation part: "
        check_result = "a measurable change"
        if held_up:
            verdict = "consistent with the earlier estimate"
            opening = "It is consistent with the earlier estimate on the Confirmation part: "
            check_result = "no measurable change"
        if not row["reaches_target"]:
            opening = (f"As a check of the graph, its estimate here shows {check_result} from "
                       "its estimate on the Training and Validation parts: ")
        assert row["verdict"] == verdict
        assert opening in row["sentence"], row["sentence"]
        assert not re.search(r"\bconfirm(?:s|ed)?\b", row["sentence"]), row["sentence"]
    row = one_row(table, graph=TRUE_GRAPH, exposure="items", target="delivery_days")
    assert row["verdict"] == "consistent with the earlier estimate"
    caption = finished.results["confirmation"].artifacts[0].caption
    assert "verdict" in caption and "consistent with the earlier estimate" in caption
    assert "held up" not in caption


def _confirmed(estimate: float, interval: tuple[float, float],
               reaches_target: bool = True) -> effects_models.NodeEffect:
    """An estimate on the Confirmation part, for the consistency sentence."""
    return effects_models.NodeEffect(graph=TRUE_GRAPH, node="orders", exposure="items",
                                     target="delivery_days", segment=EVERY_UNIT,
                                     estimate=estimate, interval=interval,
                                     reaches_target=reaches_target)


def test_the_consistency_sentence_says_the_difference_and_whether_chance_gives_it() -> None:
    earlier = (0.9, 1.1)
    held = effects_models.difference_from_earlier_of(1.15, (0.95, 1.35), None,
                                                     earlier_estimate=1.0,
                                                     earlier_interval=earlier,
                                                     earlier_days=None, level=0.95)
    sentence = steps_effects._consistency_sentence(_confirmed(1.15, (0.95, 1.35)), earlier,
                                                   held, level=0.95)
    assert sentence == (
        "It is consistent with the earlier estimate on the Confirmation part: the two differ "
        "by 0.15 (95% interval −0.07 to 0.37), within what chance alone gives with this many "
        "Units in each part.")
    apart = effects_models.difference_from_earlier_of(1.6, (1.4, 1.8), None,
                                                      earlier_estimate=1.0,
                                                      earlier_interval=earlier,
                                                      earlier_days=None, level=0.95)
    assert steps_effects._consistency_sentence(_confirmed(1.6, (1.4, 1.8)), earlier, apart,
                                               level=0.95) == (
        "It is not consistent with the earlier estimate on the Confirmation part: it is larger "
        "there, and the two "
        "differ by 0.60 (95% interval 0.38 to 0.82), more than chance alone gives with this "
        "many Units in each part.")
    check = steps_effects._consistency_sentence(
        _confirmed(1.6, (1.4, 1.8), reaches_target=False), earlier, apart, level=0.95)
    assert check.startswith("As a check of the graph, its estimate here shows a measurable "
                            "change from its estimate on the Training and Validation parts: "
                            "the two differ by 0.60")
    still = steps_effects._consistency_sentence(_confirmed(0.15, (-0.05, 0.35),
                                                       reaches_target=False),
                                            (0.0, 0.2), held, level=0.95)
    assert still.startswith("As a check of the graph, its estimate here shows no measurable "
                            "change from its estimate on the Training and Validation parts")
    assert check.endswith("Its own interval here leaves out 0, where the graph says it should "
                          "hold 0.")


def test_the_consistency_sentence_is_judged_at_the_run_s_level() -> None:
    # The same two estimates, each interval read at 90%: the difference's interval narrows
    # from −0.07 to 0.37 at 95% to one that, at 90%, still holds 0, and the sentence names 90%.
    earlier = (0.9, 1.1)
    held = effects_models.difference_from_earlier_of(1.15, (0.95, 1.35), None,
                                                     earlier_estimate=1.0,
                                                     earlier_interval=earlier,
                                                     earlier_days=None, level=0.90)
    sentence = steps_effects._consistency_sentence(_confirmed(1.15, (0.95, 1.35)), earlier,
                                                   held, level=0.90)
    assert held[1] == pytest.approx((0.15 - math.sqrt(0.1**2 + 0.2**2),
                                     0.15 + math.sqrt(0.1**2 + 0.2**2)))
    assert sentence.startswith("It is consistent with the earlier estimate on the "
                               "Confirmation part: the two differ by 0.15 (90% interval ")


def test_a_consistent_estimate_that_holds_0_on_the_confirmation_part_says_so() -> None:
    earlier = (0.5, 1.5)
    wide = effects_models.difference_from_earlier_of(0.6, (-0.4, 1.6), None,
                                                     earlier_estimate=1.0,
                                                     earlier_interval=earlier,
                                                     earlier_days=None, level=0.95)
    sentence = steps_effects._consistency_sentence(_confirmed(0.6, (-0.4, 1.6)), earlier, wide,
                                                   level=0.95)
    assert sentence.endswith(
        "within what chance alone gives with this many Units in each part. Its own interval "
        "here holds 0, though, so "
        "the Confirmation part alone can't tell it from 0.")


def test_an_estimate_under_a_graph_with_no_path_is_a_check_in_its_claim_and_ledger(
        finished: Finished) -> None:
    table = effects_table(finished, "delivery_days")
    wrong_staff = one_row(table, graph=WRONG_GRAPH, exposure="staff", segment=EVERY_UNIT,
                          target="delivery_days")
    true_staff = one_row(table, graph=TRUE_GRAPH, exposure="staff", segment=EVERY_UNIT,
                         target="delivery_days")
    assert not wrong_staff["reaches_target"]
    assert true_staff["reaches_target"]
    for name in ("node_effects", "confirmation"):
        result = finished.results[name]
        checks = [claim for claim in result.claims
                  if WRONG_GRAPH in claim.text and "draws no path" in claim.text]
        assert len(checks) > 0
        # A check's number isn't an effect: it is in the claim's text, and not given as one.
        assert all(claim.effect_in_units is None and claim.units == "" for claim in checks)
        effects = [claim for claim in result.claims if "draws no path" not in claim.text]
        assert all(claim.effect_in_units is not None for claim in effects)
        notes = [entry.note for entry in result.ledger_entries
                 if entry.note.startswith(f"{WRONG_GRAPH}, staffing")]
        assert notes and all(note.endswith(", a check of the graph") for note in notes)
    for name in ("node_effects", "confirmation"):
        caption = finished.results[name].artifacts[0].caption
        assert "draws no path from a Node to the Target" in caption, caption


def test_a_graph_whose_one_unjoined_pair_couldn_t_be_tested_reads_as_one() -> None:
    assert steps_effects._check_sentence("causal-graph-1", 1, 0, 0) == (
        "causal-graph-1 leaves 1 pair of Nodes unjoined, and the data couldn't test any, so "
        "the data can't say whether the graph fits.")
    assert "leaves 3 pairs of Nodes unjoined" in steps_effects._check_sentence(
        "causal-graph-1", 3, 0, 0)


def test_a_drawn_edge_the_data_don_t_support_says_its_part_and_rows() -> None:
    rng = np.random.default_rng(5)
    rows = 4000
    first = rng.normal(0.0, 1.0, rows)
    columns = {"x": first, "y": 0.6 * first + rng.normal(0.0, 1.0, rows),
               "z": rng.normal(0.0, 1.0, rows)}
    nodes = {"First": ["x"], "Second": ["y"], "Apart": ["z"]}
    validation = graph_data.cross_product_table(columns, nodes, nominal=[],
                                                part="Validation", level=0.95)
    graph = CausalGraph(version="causal-graph-9", nodes=[], edges=[
        ("First", "Second"), ("Apart", "Second")], notes="")
    sentences = steps_effects._not_supported_sentences(graph, [("Apart", "Second")],
                                                       validation, search_ran=False)
    assert len(sentences) == 1
    assert sentences[0].startswith("Not supported by the data: the drawn edge from Apart to "
                                   "Second.")
    assert sentences[0].endswith(" Measured on 4,000 Units of the Validation part.")


def test_each_estimate_has_a_claim_and_a_ledger_entry(finished: Finished) -> None:
    result = finished.results["node_effects"]
    tables = [effects_table(finished, target) for target in [*TARGETS, "reached-the-end"]]
    estimated = sum(int((table["note"] == "").sum()) for table in tables)
    # The pairs tried for a dependence have tables of their own.
    effects_id = steps_effects.NODE_EFFECTS_ID
    assert len([claim for claim in result.claims
                if claim.citations[0].startswith(effects_id)]) == estimated
    assert len([entry for entry in result.ledger_entries
                if entry.artifact_id.startswith(effects_id)]) == estimated
    assert {entry.family for entry in result.ledger_entries} == {"exploratory"}
    assert all(claim.text.startswith("If the drawn graph is right and complete, ")
               for claim in result.claims)
    assert {claim.units for claim in result.claims if claim.effect_in_units is not None} == {
        "units of delivery_days", "percentage points"}


def test_robustness_lists_each_estimate_s_e_value_or_robustness_value(
        finished: Finished) -> None:
    table = artifact_of(finished.results["robustness"], steps_effects.ROBUSTNESS_ID)
    measures = set(zip(table["target"], table["sensitivity_measure"], strict=True))
    assert ("delivery_days", "robustness value") in measures
    assert ("late", "E-value") in measures
    assert table["sensitivity"].notna().all()
    assert table["formulas_checked"].all()
    caption = finished.results["robustness"].artifacts[0].caption
    assert "not yet checked" not in caption


def test_confirmation_estimates_each_effect_again_on_the_confirmation_part(
        finished: Finished) -> None:
    result = finished.results["confirmation"]
    table = artifact_of(result, f"{steps_effects.CONFIRMATION_ID}-delivery_days")
    row = one_row(table, graph=TRUE_GRAPH, exposure="items", target="delivery_days")
    assert row["n"] < 0.3 * row["earlier_n"]
    assert row["low"] < ITEMS_SLOPE * (row["contrast_high"] - row["contrast_low"]) < row["high"]
    assert "on the Confirmation part" in row["sentence"]
    earlier = one_row(effects_table(finished, "delivery_days"), graph=TRUE_GRAPH,
                      exposure="items", target="delivery_days", segment=EVERY_UNIT)
    assert (row["contrast_low"], row["contrast_high"]) == (
        earlier["contrast_low"], earlier["contrast_high"])
    assert ("over the same step of items as before "
            f"({earlier['contrast']}, on the Training and Validation parts)") in row["sentence"]
    assert "(its 25th to 75th percentile in the earlier estimate)" in row["claim"]
    assert set(table["segment"]) == {EVERY_UNIT}
    record = json.loads((finished.run_folder / "run-record.json").read_text("utf-8"))
    openings = [opening["piece"] for opening in record["confirmation_openings"]]
    assert openings == TARGETS


def test_every_sentence_a_person_reads_passes_the_banned_wording_check(
        finished: Finished) -> None:
    for text in texts_a_person_reads(finished):
        assert wording.banned_phrases_in(text, is_effects=True,
                                         inside_conditional=False) == [], text


def texts_a_person_reads(finished: Finished) -> list[str]:
    """Every sentence of effects' steps a person reads: each Artifact's title and caption and
    its text values, each Proposal's evidence, each claim, each ledger note, and the run's
    Lineage reasons."""
    texts = []
    for name, result in finished.results.items():
        if name == "run_plan_proposal":
            continue
        for artifact in result.artifacts:
            texts += [artifact.title, artifact.caption]
            texts += texts_in(artifact.data)
        texts += [proposal.evidence for proposal in result.proposals]
        texts += [claim.text for claim in result.claims]
        texts += [entry.note for entry in result.ledger_entries]
        texts += [entry.reason for entry in result.lineage_entries]
    return [text for text in texts if text]


def texts_in(data: pd.DataFrame | dict[str, object] | list[object] | object) -> list[str]:
    """Every text value in an Artifact's data."""
    if isinstance(data, pd.DataFrame):
        found = []
        for column in data.columns:
            found += [value for value in data[column].tolist() if isinstance(value, str)]
        return found
    if isinstance(data, dict):
        found = []
        for value in data.values():
            found += texts_in(value)
        return found
    if isinstance(data, list):
        found = []
        for value in data:
            found += texts_in(value)
        return found
    if isinstance(data, str):
        return [data]
    return []


def test_each_step_keeps_within_its_memory_budget(finished: Finished) -> None:
    record = json.loads((finished.run_folder / "run-record.json").read_text("utf-8"))
    for entry in record["step_times"]:
        assert entry["memory_peak_mib"] < MEMORY_BUDGET_MIB, entry


@pytest.mark.scaling
def test_memory_stays_flat_as_the_rows_grow(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Even the smaller Study's total-effect models fit in chunks, as on a large run.
    monkeypatch.setattr(streamed_fits, "CHUNK_VALUES", 2_000)
    monkeypatch.setattr(graph_data, "CHUNK_VALUES", 2_000)
    # The Study at 4,000 orders and at 16,000, each run to its end. The larger size runs
    # twice, and each step keeps its smaller peak, as prepare's test of the same name does.
    peaks: dict[int, dict[str, float]] = {}
    for number, orders_a_day in enumerate((20, 80, 80)):
        folder = make_study(tmp_path / str(number) / "study", orders_a_day=orders_a_day)
        run = eh.open_study(folder).new_run("effects", "delivery")
        run_folder = folder / "run-effects-delivery-1"
        edit_run_file(run_folder, name_the_run)
        with stub_report_in_place():
            printed_by(run.go)
            run.decide("run-plan", "accept", reason=PLAN_REASON)
            printed_by(run.go)
        record = json.loads((run_folder / "run-record.json").read_text(encoding="utf-8"))
        # A step's peak is its largest piece's: each Target is a piece.
        measured: dict[str, float] = {}
        for entry in record["step_times"]:
            measured[entry["step"]] = max(entry["memory_peak_mib"],
                                          measured.get(entry["step"], 0.0))
        scaling.keep_smaller_peaks(peaks, orders_a_day, measured)
    assert {step.function.__name__ for step in workflows.EFFECTS.steps} <= set(peaks[20])
    units_more = DAYS * (80 - 20)
    growth = {step: scaling.bytes_a_row_more(small, peaks[80][step], units_more)
              for step, small in peaks[20].items()}
    for step, grew in growth.items():
        print(f"{step}: {peaks[20][step]:.2f} MiB at 4,000 Units, "
              f"{peaks[80][step]:.2f} MiB at 16,000, {grew:.1f} bytes a Unit more")
    over = {step: grew for step, grew in growth.items() if grew >= scaling.COLUMN_COPIES_BYTES}
    assert over == {}
    # The steps that don't need whole columns still have to stay flat.
    for step in ("adjustment_sets", "robustness"):
        small, large = peaks[20][step], peaks[80][step]
        assert large <= 1.5 * small + 1.0, (step, small, large)


# --- A category exposure: each site against the best -----------------------------------------

# Each site's planted shift in delivery days; east, the lowest, is the best.
SITE_SHIFT = {"north": 1.0, "south": 1.5, "east": 0.0}


@contextlib.contextmanager
def better_allowed() -> Iterator[None]:
    """A Target's `better` let through the Run file's check, for as long as the block runs:
    the Run file's own change adds the key, and until it does this run names it anyway."""
    with pytest.MonkeyPatch.context() as patch:
        for name in ("TARGET_KEYS", "OPTIONAL_TARGET_KEYS"):
            keys = getattr(run_file, name)
            if "better" not in keys:
                patch.setattr(run_file, name, (*keys, "better"))
        yield


def name_the_sites_run(content: dict[str, object]) -> None:
    """The effects run with lower delivery days better, and no Grouping column, so the site
    is an exposure only."""
    name_the_run(content)
    content["columns"]["grouping_columns"] = []
    for target in content["objective"]["targets"]:
        if target["target"] == "delivery_days":
            target["better"] = "lower"


def make_sites_study(folder: Path) -> Path:
    """The synthetic Study with each site's planted shift and the site an exposure of the
    orders Node."""
    return make_study(folder, site_shift=SITE_SHIFT, order_exposures=["items", "site"])


@pytest.fixture(scope="module")
def finished_with_sites(tmp_path_factory: pytest.TempPathFactory) -> Finished:
    folder = make_sites_study(tmp_path_factory.mktemp("effects-sites") / "study")
    with better_allowed(), stub_report_in_place():
        run = eh.open_study(folder).new_run("effects", "delivery")
        run_folder = folder / "run-effects-delivery-1"
        edit_run_file(run_folder, name_the_sites_run)
        printed = [printed_by(run.go)]
        run.decide("run-plan", "accept", reason=PLAN_REASON)
        printed.append(printed_by(run.go))
        results = results_of(run_folder)
    return Finished(study_folder=folder, run_folder=run_folder, printed=printed,
                    results=results)


def site_row(finished: Finished, target: str) -> pd.Series:
    """The site's every-Unit row on `target` under the true graph."""
    return one_row(effects_table(finished, target), graph=TRUE_GRAPH, node="orders",
                   exposure="site", segment=EVERY_UNIT, target=target)


def test_a_site_exposure_reads_each_site_against_the_planted_best(
        finished_with_sites: Finished) -> None:
    row = site_row(finished_with_sites, "delivery_days")
    text = f"{row['claim']} {row['sentences']}"

    assert row["note"] == ""
    assert row["claim"].startswith("If the drawn graph is right and complete, ")
    assert "site east, the best site" in text
    for site in ("north", "south"):
        assert f"site {site}" in text


def test_a_target_with_no_better_direction_compares_with_the_most_rows_site(
        finished_with_sites: Finished) -> None:
    row = site_row(finished_with_sites, "late")
    text = f"{row['claim']} {row['sentences']}"

    assert row["note"] == ""
    assert "the site with the most rows" in text
    assert "the best site" not in text


@pytest.fixture(scope="module")
def moved_sites(tmp_path_factory: pytest.TempPathFactory) -> Finished:
    """The sites' run where the Confirmation part's orders from east, the best site before,
    take 3 days longer, so another site is the best there and another two are furthest
    apart."""
    folder = tmp_path_factory.mktemp("effects-moved-sites") / "study"
    tables = raw_tables(site_shift=SITE_SHIFT)
    deliveries = tables["deliveries"]
    site = deliveries["order_id"].map(tables["orders"].set_index("order_id")["site"])
    moved = (deliveries["part"] == "confirmation") & (site == "east")
    days = deliveries["delivery_days"].astype(float) + 3.0 * moved
    deliveries["delivery_days"] = [f"{value:.3f}" for value in days]
    write_study(folder, tables, ["items", "site"])
    with stub_report_in_place():
        run = eh.open_study(folder).new_run("effects", "delivery")
        run_folder = folder / "run-effects-delivery-1"
        edit_run_file(run_folder, name_the_sites_run)
        printed = [printed_by(run.go)]
        run.decide("run-plan", "accept", reason=PLAN_REASON)
        printed.append(printed_by(run.go))
        results = results_of(run_folder)
    return Finished(study_folder=folder, run_folder=run_folder, printed=printed,
                    results=results)


def confirmed_site_row(result: StepResult, target: str = "delivery_days") -> pd.Series:
    """The site's row on `target` under the true graph, made again on the Confirmation part."""
    return one_row(artifact_of(result, f"{steps_effects.CONFIRMATION_ID}-{target}"),
                   graph=TRUE_GRAPH, exposure="site", target=target)


def test_confirmation_compares_the_two_sites_the_earlier_estimate_did(
        moved_sites: Finished) -> None:
    before = site_row(moved_sites, "delivery_days")
    row = confirmed_site_row(moved_sites.results["confirmation"])
    sites = (before["contrast_level"], before["contrast_reference"])
    assert sites == ("south", "east"), "the two furthest apart where the estimate was made"

    assert row["contrast"] == before["contrast"] == "site south rather than site east"
    assert (row["contrast_level"], row["contrast_reference"]) == sites
    # South is 1.5 days slower than east before, and 1.5 days faster once east is moved by 3.
    assert before["low"] < 1.5 < before["high"]
    assert row["low"] < -1.5 < row["high"]
    assert row["difference"] == pytest.approx(row["estimate"] - before["estimate"])
    assert row["verdict"] == effects_models.NOT_CONSISTENT
    assert ("comparing the same two levels of site as before (site south rather than site "
            "east, on the Training and Validation parts)") in row["sentence"]


def test_confirmation_says_when_a_site_the_estimate_compared_is_missing_there(
        moved_sites: Finished) -> None:
    """The earlier table is made to have compared a site that the Confirmation part lacks."""
    earlier = dict(moved_sites.results)
    tables = []
    for artifact in earlier["node_effects"].artifacts:
        if artifact.id == f"{steps_effects.NODE_EFFECTS_ID}-delivery_days":
            table = artifact.data.copy()
            table.loc[table["exposure"] == "site", "contrast_level"] = "west"
            artifact = dataclasses.replace(artifact, data=table)
        tables.append(artifact)
    earlier["node_effects"] = dataclasses.replace(earlier["node_effects"], artifacts=tables)
    content = run_file.read_run_file(moved_sites.run_folder / "run.json")
    result = steps_effects.confirmation(
        piece_inputs(content, ("objective",), earlier, moved_sites.study_folder))
    row = confirmed_site_row(result)
    assert math.isnan(row["estimate"]) and row["verdict"] == ""
    assert "no Unit here that the model can use has site west" in row["note"]
    assert row["sentence"] == row["note"]


# --- A searched graph ------------------------------------------------------------------------


def test_effects_under_a_searched_graph_read_only_the_confirmation_part(
        finished: Finished, tmp_path: Path) -> None:
    folder = tmp_path / "study"
    shutil.copytree(finished.study_folder, folder)
    found = finished.results["graph_search"].proposals[0].change
    write_causal_graph(CausalGraph(
        version="causal-graph-3", nodes=nodes_of(),
        edges=[(edge["cause"], edge["effect"]) for edge in found["edges"]],
        notes=found["notes"]), folder)
    content = run_file.read_run_file(finished.run_folder / "run.json")
    content["inputs"]["causal_graphs"] = ["causal-graph-3"]
    earlier = {"run_plan_proposal": finished.results["run_plan_proposal"]}
    earlier["graphs_and_units"] = steps_effects.graphs_and_units(
        piece_inputs(content, ("objective", "inputs", "links", "effects"), earlier, folder))
    sections = ("objective", "effects")
    earlier["node_effects"] = steps_effects.node_effects(
        piece_inputs(content, sections, earlier, folder))
    table = artifact_of(earlier["node_effects"],
                        f"{steps_effects.NODE_EFFECTS_ID}-delivery_days")
    assert table.empty
    assert earlier["node_effects"].claims == []
    assert earlier["node_effects"].ledger_entries == []
    confirmed = steps_effects.confirmation(piece_inputs(content, ("objective",), earlier,
                                                        folder))
    confirmation = artifact_of(confirmed, f"{steps_effects.CONFIRMATION_ID}-delivery_days")
    row = one_row(confirmation, exposure="items", target="delivery_days")
    assert row["earlier_n"] == 0
    assert "Confirmation part only" in row["sentence"]
    # With no earlier estimate to set beside it, there is no verdict.
    assert row["verdict"] == ""
    assert math.isnan(row["difference"])


# --- A Node's events as exposures ------------------------------------------------------------

EVENT_SEED = 74
EVENT_ORDERS = 3_000
# The planted days a delivery takes for each inspection, for having been reworked, and for each
# hour from the first pick's start to the last pick's end. An audit changes nothing.
PER_INSPECTION = 0.5
REWORKED = 1.2
PER_PICKING_HOUR = 0.3
EVENT_EXPOSURES = {"Inspection": "Inspection: count", "Rework": "Rework: happened",
                   "Picking": "Picking: duration in hours", "Audit": "Audit: happened"}
EVENT_DATASETS = {"Orders": "clean-orders-1", "Inspection": "clean-inspections-1",
                  "Rework": "clean-rework-1", "Picking": "clean-picks-1",
                  "Audit": "clean-audits-1", "Delivery": "clean-deliveries-1"}
IDENTIFIER = {"type": "identifier"}


def events_tables() -> dict[str, tuple[pd.DataFrame, dict[str, dict[str, object]]]]:
    """Each Node's Raw data and its columns' types, by Node. Each order that took longer than
    planned is inspected twice more and reworked after it is dispatched, so an estimate that
    counted those events would miss the planted values. One order in ten has no pick,
    and all but a few were audited."""
    rng = np.random.default_rng(EVENT_SEED)
    ids = np.array([f"O{number:05d}" for number in range(EVENT_ORDERS)])
    ordered = pd.Series(pd.Timestamp(FIRST_DAY) + pd.to_timedelta(
        rng.integers(0, DAYS * 86_400, EVENT_ORDERS), "s"))
    parts = rng.choice(["training", "validation", "confirmation"], EVENT_ORDERS,
                       p=[0.6, 0.2, 0.2])
    noise = rng.normal(0, 1, EVENT_ORDERS)
    slow = np.flatnonzero(noise > 0)
    inspected = rng.choice([0, 1, 2, 3], EVENT_ORDERS, p=[0.2, 0.5, 0.2, 0.1])
    reworked = rng.random(EVENT_ORDERS) < 0.3
    audited = np.arange(EVENT_ORDERS) % 200 != 0
    picks = rng.choice([0, 1, 2], EVENT_ORDERS, p=[0.1, 0.5, 0.4])
    first_pick, second_pick = rng.uniform(1.0, 5.0, (2, EVENT_ORDERS)).round(2)
    # The second pick starts six hours after the first.
    hours = np.select([picks == 1, picks == 2], [first_pick, 6.0 + second_pick], 0.0)
    days = 4.0 + PER_INSPECTION * inspected + REWORKED * reworked + PER_PICKING_HOUR * hours
    days += noise

    def events(rows: np.ndarray, **after: np.ndarray | float) -> pd.DataFrame:
        """One event a row of `rows`, an order's place, each time column so many hours after
        its order."""
        table = {"order_id": ids[rows]}
        for column, hours_after in after.items():
            times = ordered.to_numpy()[rows] + pd.to_timedelta(
                np.broadcast_to(hours_after, len(rows)) * 3600, "s").round("s")
            table[column] = pd.DatetimeIndex(times).strftime("%Y-%m-%d %H:%M:%S")
        return pd.DataFrame({**table, "part": parts[rows]})

    everyone = np.arange(EVENT_ORDERS)
    orders = events(everyone, ordered_at=0.0)
    orders["items"] = (1 + rng.poisson(2, EVENT_ORDERS)).astype(str)
    before = np.repeat(everyone, inspected)
    inspections = np.concatenate([before, slow, slow])
    inspected_after = np.concatenate([rng.uniform(1, 9, len(before)),
                                      np.full(len(slow), 60.0), np.full(len(slow), 61.0)])
    reworks = np.concatenate([np.flatnonzero(reworked), slow])
    reworked_after = np.concatenate([np.full(int(reworked.sum()), 9.5),
                                     np.full(len(slow), 62.0)])
    once, twice = np.flatnonzero(picks > 0), np.flatnonzero(picks == 2)
    pick_starts = np.concatenate([np.full(len(once), 10.0), np.full(len(twice), 16.0)])
    pick_hours = np.concatenate([first_pick[once], second_pick[twice]])
    deliveries = events(everyone, dispatched_at=48.0)
    deliveries["delivery_days"] = [f"{value:.3f}" for value in days]
    return {
        "Orders": (orders, {"order_id": IDENTIFIER, "ordered_at": TIMESTAMP,
                            "items": {"type": "integer"}}),
        "Inspection": (events(inspections, inspected_at=inspected_after),
                       {"order_id": IDENTIFIER, "inspected_at": TIMESTAMP}),
        "Rework": (events(reworks, reworked_at=reworked_after),
                   {"order_id": IDENTIFIER, "reworked_at": TIMESTAMP}),
        "Picking": (events(np.concatenate([once, twice]), pick_start=pick_starts,
                           pick_end=pick_starts + pick_hours),
                    {"order_id": IDENTIFIER, "pick_start": TIMESTAMP, "pick_end": TIMESTAMP}),
        "Audit": (events(np.flatnonzero(audited), audited_at=0.5),
                  {"order_id": IDENTIFIER, "audited_at": TIMESTAMP}),
        "Delivery": (deliveries, {"order_id": IDENTIFIER, "dispatched_at": TIMESTAMP,
                                  "delivery_days": {"type": "numeric"}})}


def events_graph(version: str = TRUE_GRAPH,
                 named: dict[str, list[str]] | None = None) -> CausalGraph:
    """The graph the events were made from: every Node into Delivery, each naming its times and
    the column made from its events, or the columns `named` gives it."""
    columns = {"Orders": ["ordered_at", "items"], "Inspection": ["inspected_at"],
               "Rework": ["reworked_at"], "Picking": ["pick_start", "pick_end"],
               "Audit": ["audited_at"], "Delivery": ["dispatched_at", "delivery_days"]}
    for name, made in EVENT_EXPOSURES.items():
        columns[name].append(made)
    columns.update(named or {})
    nodes = []
    for name, held in columns.items():
        made = EVENT_EXPOSURES.get(name)
        nodes.append(Node(name=name, exposures=[made] if made in held else [],
                          datasets=[AttachedDataset(dataset=EVENT_DATASETS[name],
                                                    columns=held, unit_key="order_id")]))
    return CausalGraph(version=version, nodes=nodes,
                       edges=[(name, "Delivery") for name in columns if name != "Delivery"])


def make_events_study(folder: Path, untimed: dict[str, tuple[str, int]] | None = None
                      ) -> Path:
    """The Study of orders inspected, reworked, picked and audited, with its Causal graph.
    `untimed`, where given, names by Node a time column and how many of its first rows have no
    time in it."""
    eh.new_study(folder)
    for name, (raw, types) in events_tables().items():
        if untimed is not None and name in untimed:
            column, count = untimed[name]
            raw.loc[:count - 1, column] = None
        write_clean_dataset(folder, EVENT_DATASETS[name], raw, types, "order_id")
    write_causal_graph(events_graph(), folder)
    return folder


def name_the_events_run(content: dict[str, object]) -> None:
    """The effects run over the Study `make_events_study` writes."""
    content["objective"]["question"] = "Do more inspections, rework or picking hours add days?"
    content["objective"]["targets"] = [{"target": "delivery_days", "predictors": ["items"],
                                        "notes": ""}]
    content["inputs"]["clean_datasets"] = list(EVENT_DATASETS.values())
    content["inputs"]["causal_graphs"] = [TRUE_GRAPH]
    content["effects"]["outcome_time_column"] = "dispatched_at"


@pytest.fixture(scope="module")
def finished_with_events(tmp_path_factory: pytest.TempPathFactory) -> Finished:
    return finished_events_run(
        make_events_study(tmp_path_factory.mktemp("effects-events") / "study"))


def finished_events_run(folder: Path) -> Finished:
    """The effects run over the Study `make_events_study` wrote in `folder`."""
    run = eh.open_study(folder).new_run("effects", "delivery")
    run_folder = folder / "run-effects-delivery-1"
    edit_run_file(run_folder, name_the_events_run)
    with stub_report_in_place():
        printed = [printed_by(run.go)]
        run.decide("run-plan", "accept", reason=PLAN_REASON)
        printed.append(printed_by(run.go))
        results = results_of(run_folder)
    return Finished(study_folder=folder, run_folder=run_folder, printed=printed,
                    results=results)


@pytest.mark.parametrize(("node", "planted"), [
    ("Inspection", PER_INSPECTION), ("Rework", REWORKED), ("Picking", PER_PICKING_HOUR)])
def test_a_graph_naming_a_node_s_events_recovers_their_planted_effect(
        finished_with_events: Finished, node: str, planted: float) -> None:
    row = one_row(effects_table(finished_with_events, "delivery_days"), node=node,
                  exposure=EVENT_EXPOSURES[node], segment=EVERY_UNIT)
    assert row["low"] < planted < row["high"]
    assert row["low"] > 0


def test_a_run_with_untimed_events_still_recovers_the_planted_effects(tmp_path: Path) -> None:
    # The first reworks are of orders reworked before dispatch, one each.
    finished = finished_events_run(make_events_study(
        tmp_path / "study", {"Inspection": ("inspected_at", 100), "Rework": ("reworked_at", 50),
                             "Delivery": ("dispatched_at", 40)}))
    record = artifact_of(finished.results["graphs_and_units"], steps_effects.GRAPHS_READ_ID)
    assert record["units_without_outcome_time"] == 40
    assert record["units"] == EVENT_ORDERS - 40
    for node, planted in [("Inspection", PER_INSPECTION), ("Rework", REWORKED)]:
        row = one_row(effects_table(finished, "delivery_days"), node=node,
                      exposure=EVENT_EXPOSURES[node], segment=EVERY_UNIT)
        assert 0 < row["low"] < planted < row["high"]


def test_each_column_made_from_events_has_its_lineage_in_the_run(
        finished_with_events: Finished) -> None:
    lineage = json.loads((finished_with_events.run_folder / "lineage.json").read_text("utf-8"))
    by_column = {entry["column"]: entry for entry in lineage["entries"]}
    assert set(by_column) == {"items", *EVENT_EXPOSURES.values()}
    duration = by_column["Picking: duration in hours"]
    assert set(duration["raw_columns"]) == {"order_id", "pick_start", "pick_end"}
    assert "first start" in duration["reason"]
    assert "last end" in duration["reason"]
    assert "left out" in by_column["Inspection: count"]["reason"]


def test_each_claim_names_a_node_s_events_in_plain_words(
        finished_with_events: Finished) -> None:
    for step in ("node_effects", "confirmation"):
        texts = [claim.text for claim in finished_with_events.results[step].claims]
        for words in ("each further visit to Inspection", "having been to Rework",
                      "each further hour from first start to last end at Picking",
                      "having been to Audit"):
            assert any(words in text for text in texts), (step, words)
        assert [text for text in texts for made in EVENT_EXPOSURES.values() if made in text
                ] == []


def test_a_graph_naming_none_of_a_node_s_events_makes_no_column_from_them(
        finished_with_events: Finished, monkeypatch: pytest.MonkeyPatch) -> None:
    write_causal_graph(events_graph("causal-graph-7", {
        "Inspection": ["inspected_at"], "Rework": ["reworked_at"], "Audit": ["audited_at"],
        "Picking": ["pick_start", "pick_end"]}), finished_with_events.study_folder)
    built = []

    def kept(*given: object, **named: object) -> units.UnitTable:
        built.append(units.unit_table_of(*given, **named))
        return built[-1]

    monkeypatch.setattr(steps_effects, "unit_table_of", kept)
    steps_effects.graphs_and_units(first_piece_of(finished_with_events, _reading(
        "causal-graph-7")))
    assert list(built[0].table.columns) == ["items", "delivery_days", "reached the end"]


def test_a_duration_named_with_one_time_attached_is_refused(
        finished_with_events: Finished) -> None:
    write_causal_graph(events_graph("causal-graph-8", {
        "Picking": ["pick_start", "Picking: duration in hours"]}),
        finished_with_events.study_folder)
    with pytest.raises(Refused, match='"Picking".*(start|end)'):
        steps_effects.graphs_and_units(first_piece_of(finished_with_events, _reading(
            "causal-graph-8")))


@pytest.mark.parametrize("dates", [[], ["pick_start"],
                                   ["pick_start", "pick_end", "packed_at"]])
def test_the_dashboard_words_a_duration_s_dates_as_the_run_s_refusal_does(
        finished_with_events: Finished, dates: list[str]) -> None:
    # 74's beginner reader, stop 3: the graph page said "Nothing to fix", then the run refused.
    raw, types = events_tables()["Picking"]
    folder = finished_with_events.study_folder
    dataset = f"clean-picks-{len(dates) + 2}"
    write_clean_dataset(folder, dataset, raw.assign(packed_at=raw["pick_end"]),
                        {**types, "packed_at": TIMESTAMP}, "order_id")
    version = f"causal-graph-{len(dates) + 20}"
    duration = EVENT_EXPOSURES["Picking"]
    drawn = events_graph(version, {"Picking": [*dates, duration]})
    picking = next(node for node in drawn.nodes if node.name == "Picking")
    picking.datasets[0] = dataclasses.replace(picking.datasets[0], dataset=dataset)
    write_causal_graph(drawn, folder)

    def read_it(content: dict[str, object]) -> None:
        _reading(version)(content)
        content["inputs"]["clean_datasets"].append(dataset)

    with pytest.raises(Refused) as refused:
        steps_effects.graphs_and_units(first_piece_of(finished_with_events, read_it))

    said = dashboard.graph_data()["duration_dates"]
    assert str(refused.value) == said.format(name="Picking", duration=duration,
                                             held=", ".join(dates) or "none")


def test_a_dataset_column_named_as_a_node_s_events_is_refused(
        finished_with_events: Finished) -> None:
    # The graph could mean the dataset's own column or the one a run would make.
    raw, types = events_tables()["Audit"]
    write_clean_dataset(finished_with_events.study_folder, "clean-audits-2",
                        raw.assign(**{"Audit: count": "1"}),
                        {**types, "Audit: count": {"type": "integer"}}, "order_id")
    drawn = events_graph("causal-graph-9", {"Audit": ["audited_at", "Audit: count"]})
    audit = next(node for node in drawn.nodes if node.name == "Audit")
    audit.datasets[0] = dataclasses.replace(audit.datasets[0], dataset="clean-audits-2")
    write_causal_graph(drawn, finished_with_events.study_folder)

    def read_it(content: dict[str, object]) -> None:
        _reading("causal-graph-9")(content)
        content["inputs"]["clean_datasets"] = [
            "clean-audits-2" if name == "clean-audits-1" else name
            for name in EVENT_DATASETS.values()]

    with pytest.raises(Refused, match='"Audit: count" is both a column of clean-audits-2'):
        steps_effects.graphs_and_units(first_piece_of(finished_with_events, read_it))


def _reading(version: str) -> Callable[[dict[str, object]], None]:
    """A change to a Run file, so it reads the one Causal graph `version`."""
    def change(content: dict[str, object]) -> None:
        content["inputs"]["causal_graphs"] = [version]
    return change


def piece_inputs(content: dict[str, object], sections: tuple[str, ...],
                 earlier: dict[str, StepResult], folder: Path) -> StepInputs:
    """A step's inputs for the Objective's first Target, as the runner narrows them."""
    narrowed = json.loads(json.dumps(content))
    narrowed["objective"]["targets"] = narrowed["objective"]["targets"][:1]
    return StepInputs(run_file={section: narrowed[section] for section in sections},
                      earlier=dict(earlier), study_folder=folder)


# --- Refusals --------------------------------------------------------------------------------


def test_a_drawn_child_still_prevents_accepting_the_run_plan(tmp_path: Path) -> None:
    folder = make_study(tmp_path / "study")
    staffing, orders, deliveries = nodes_of()
    version = "causal-graph-3"
    write_causal_graph(CausalGraph(
        version=version, nodes=[orders, deliveries, staffing],
        edges=[("orders", "deliveries"), ("deliveries", "staffing")]), folder)
    run = eh.open_study(folder).new_run("effects", "delivery")
    run_folder = folder / "run-effects-delivery-1"

    def name_the_child_graph(content: dict[str, object]) -> None:
        name_the_run(content)
        content["objective"]["targets"] = content["objective"]["targets"][:1]
        content["inputs"]["causal_graphs"] = [version]

    edit_run_file(run_folder, name_the_child_graph)
    printed_by(run.go)
    refusal = (f"staff measures the Node staffing, which {version} draws an edge into "
               "from delivery_days's Node deliveries")
    with pytest.raises(Refused, match=re.escape(refusal)):
        run.decide("run-plan", "accept", reason=PLAN_REASON)


def first_piece_of(finished: Finished, change: Callable[[dict[str, object]], None]
                   ) -> StepInputs:
    """graphs_and_units' inputs for the first Target, with the Run file changed by `change`."""
    content = run_file.read_run_file(finished.run_folder / "run.json")
    change(content)
    earlier = {"run_plan_proposal": finished.results["run_plan_proposal"]}
    return piece_inputs(content, ("objective", "inputs", "links", "effects"), earlier,
                        finished.study_folder)


def test_a_run_naming_no_graph_is_refused(finished: Finished) -> None:

    def name_no_graph(content: dict[str, object]) -> None:
        content["inputs"]["causal_graphs"] = []

    with pytest.raises(Refused, match="names no Causal graph"):
        steps_effects.graphs_and_units(first_piece_of(finished, name_no_graph))


def test_a_target_the_last_node_does_not_hold_is_refused(finished: Finished) -> None:

    def name_items(content: dict[str, object]) -> None:
        content["objective"]["targets"] = [{"target": "items", "predictors": ["staff"],
                                            "notes": ""}]

    with pytest.raises(Refused, match='"items" isn\'t a column of "deliveries"'):
        steps_effects.graphs_and_units(first_piece_of(finished, name_items))


def test_a_graph_s_dataset_the_run_file_does_not_name_is_refused(finished: Finished) -> None:

    def leave_out_staffing(content: dict[str, object]) -> None:
        content["inputs"]["clean_datasets"] = ["clean-orders-1", "clean-deliveries-1"]

    with pytest.raises(Refused, match="clean-staffing-1"):
        steps_effects.graphs_and_units(first_piece_of(finished, leave_out_staffing))


# --- One way per recurring choice -------------------------------------------------------------


def test_the_confirmation_step_reads_each_earlier_estimate_as_a_record_the_last_one_kept(
        ) -> None:
    table = pd.DataFrame({"graph": ["causal-graph-1"] * 3, "node": ["staffing"] * 3,
                          "exposure": ["staff"] * 3, "target": ["late"] * 3,
                          "segment": [EVERY_UNIT, "site = north", EVERY_UNIT],
                          "estimate": [0.1, 0.2, 0.3], "note": ["", "", ""]})
    node_effects = StepResult(artifacts=[ArtifactData(
        id=steps_effects._node_effects_id_of("late"), kind="table", title="", caption="",
        n=3, data=table)])
    earlier = steps_effects._earlier_estimates_of({"node_effects": node_effects}, ["late"])
    assert list(earlier) == [("causal-graph-1", "staffing", "staff", "late")]
    (row,) = earlier.values()
    assert row["estimate"] == 0.3
    assert isinstance(row, dict)


def test_a_graph_s_check_is_named_for_its_version() -> None:
    assert steps_effects._graph_check_id_of("causal-graph-12") == "check:causal-graph-12"
    assert steps_effects._node_effects_id_of("order value (£)") == (
        "table:node-effects-order-value")
