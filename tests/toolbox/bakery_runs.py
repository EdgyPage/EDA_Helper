"""Two small runs for the persona sweep, of parts of 0.6's Reports that the example Study
doesn't show (0.6's ticket 30).

`tools/review_output.py study --every-workflow` makes the example Study's Reports. Then, from
the repo's folder,

    .venv/Scripts/python tests/toolbox/bakery_runs.py FOLDER/practice

adds a bakery's two runs to that Study:

- `run-explore-refunds-1`, explore over six Clean datasets: 1,200 deliveries, which hold the
  Targets `refund_usd` and `late`, with their bakes, mixes and checks, each with its time, the
  lines, said never to change, and the ovens, which have no times and so are left out. Refunds
  follow the last bake's `oven_temp`, the check's `crust_score` and the delivery's own `loaves`;
  the mix's `moisture` is noise. The checks hold a date with no hour. `credit_note_usd` is
  nearly the refund itself, so the run plan warns of it, and the person leaves it out. `late`
  follows four columns that say nearly the same, which naive Bayes counts four times, so it
  ranks deliveries well and its chances are poor.
- `run-effects-oven-heat-1`, effects over 5,000 batches of one Clean dataset. The oven's
  `temperature` changes `scrap`, more steeply for flour of grade B, and the graph lacks the
  arrow from the dough's `moisture` to scrap, so the data contradict it.

No run reads more rows than the example Study.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(place) for place in (REPO, REPO / "tools", Path(__file__).parent)
                if str(place) not in sys.path]

import eda_helper  # noqa: E402, F401  (first, so numpy starts within its threads)
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from eda_helper.graph import AttachedDataset, CausalGraph, Node, write_causal_graph  # noqa: E402
from eda_helper.run import Run  # noqa: E402
from explore_walks import (decide_warned, edit_run_file, new_run, opened_run,  # noqa: E402
                           printed_by, read_content)
from test_steps_explore_links import (CATEGORY, HOUR, IDENTIFIER, NUMBER,  # noqa: E402
                                      TIMESTAMP, order_ids, shipped_hourly, write_clean)

DELIVERIES, BAKES, MIXES, CHECKS, LINES, OVENS = (
    "clean-deliveries-1", "clean-bakes-1", "clean-mixes-1", "clean-checks-1", "clean-lines-1",
    "clean-ovens-1")
DELIVERIES_BY_PART = [600, 300, 300]
LINE_NAMES = ["Line 1", "Line 2", "Line 3", "Line 4", "Line 5"]
FLAG, DATE = {"type": "boolean"}, {"type": "date", "format": "%Y-%m-%d"}
LEAK = "leave_out:refund_usd:credit_note_usd"
LEAK_REASON = "The credit note is written after the refund is agreed."
NOT_ASKED = "This run fits only the models its Run file names."

BATCHES = "clean-batches-1"
BATCHES_BY_PART = [3_000, 1_000, 1_000]
GRAPH = "causal-graph-3"
# Each Node of the drawn graph: its time, in days after the flour came, and its column.
NODES = {"flour": ("flour_came_at", 0, "grade"), "dough": ("mixed_at", 2, "moisture"),
         "line": ("set_up_at", 4, "speed"), "oven": ("baked_at", 6, "temperature"),
         "wrapping": ("wrapped_at", 8, "wrap"), "inspection": ("inspected_at", 10, "scrap")}
# The arrow from dough to inspection is missing.
EDGES = [("dough", "oven"), ("oven", "wrapping"), ("flour", "inspection"),
         ("line", "inspection"), ("oven", "inspection"), ("wrapping", "inspection")]


def write_deliveries(study: Path) -> None:
    """The six Clean datasets of the explore run."""
    rng = np.random.default_rng(30)
    count = sum(DELIVERIES_BY_PART)
    keys, delivered = order_ids(count), shipped_hourly(count)
    loaves, moisture = rng.normal(50, 10, count), rng.normal(38, 3, count)
    first_bake, last_bake = rng.normal(220, 8, (2, count))
    crust, trip = rng.normal(6, 1.5, count), rng.normal(0, 1, count)
    line = rng.choice(LINE_NAMES, count)
    refund = (20 + 0.4 * loaves + 0.8 * (last_bake - 220) - 2.5 * crust
              + rng.normal(0, 6, count))
    is_late = rng.random(count) < 1 / (1 + np.exp(1.0 - 0.9 * trip))
    deliveries = pd.DataFrame({
        "order_id": keys, "delivered": delivered, "line": line, "loaves": loaves.round(1),
        "distance_km": (30 + 9 * trip + rng.normal(0, 0.9, count)).round(2),
        "route_minutes": (45 + 14 * trip + rng.normal(0, 1.4, count)).round(1),
        "fuel_litres": (4 + 1.1 * trip + rng.normal(0, 0.11, count)).round(3),
        "toll_usd": (12 + 3 * trip + rng.normal(0, 0.3, count)).round(2),
        "credit_note_usd": (refund + rng.normal(0, 0.2, count)).round(2),
        "refund_usd": refund.round(2), "late": is_late})
    write_clean(study, DELIVERIES, deliveries,
                {"order_id": IDENTIFIER, "delivered": TIMESTAMP, "line": CATEGORY, "late": FLAG}
                | dict.fromkeys(deliveries.columns[3:-1], NUMBER),
                unit_key="order_id", date_column="delivered", parts=DELIVERIES_BY_PART)
    bakes = pd.concat([pd.DataFrame({"order_id": keys, "baked_at": delivered - hours * HOUR,
                                     "oven_temp": heat.round(1)})
                       for hours, heat in ((20, first_bake), (12, last_bake))],
                      ignore_index=True)
    mixes = pd.DataFrame({"order_id": keys, "mixed_at": delivered - 30 * HOUR,
                          "moisture": moisture.round(2)})
    for name, table, known_at, column in ((BAKES, bakes, "baked_at", "oven_temp"),
                                          (MIXES, mixes, "mixed_at", "moisture")):
        write_clean(study, name, table,
                    {"order_id": IDENTIFIER, known_at: TIMESTAMP, column: NUMBER},
                    unit_key="order_id", date_column=known_at)
    checks = pd.DataFrame({"order_id": keys,
                           "checked_on": pd.Series(delivered).dt.strftime("%Y-%m-%d"),
                           "crust_score": crust.round(2)})
    write_clean(study, CHECKS, checks,
                {"order_id": IDENTIFIER, "checked_on": DATE, "crust_score": NUMBER},
                unit_key="order_id", date_column="checked_on")
    for name, column, values in ((LINES, "crew", [4.0, 9.0, 6.0, 12.0, 7.0]),
                                 (OVENS, "oven_age", [2.0, 11.0, 5.0, 8.0, 3.0])):
        write_clean(study, name, pd.DataFrame({"line": LINE_NAMES, column: values}),
                    {"line": CATEGORY, column: NUMBER}, unit_key=None, date_column=None)


def explore_the_refunds(content: dict[str, object]) -> None:
    """Explore both Targets over the six datasets, by four named models."""
    trips = ["distance_km", "route_minutes", "fuel_litres", "toll_usd"]
    content["objective"]["question"] = "What goes with refunds and late deliveries?"
    content["objective"]["targets"] = [
        {"target": "refund_usd", "notes": "",
         "predictors": ["loaves", "distance_km", "credit_note_usd", "oven_temp", "moisture",
                        "crust_score", "crew", "oven_age"]},
        {"target": "late", "notes": "", "predictors": [*trips, "loaves"]}]
    content["inputs"]["clean_datasets"] = [DELIVERIES, BAKES, MIXES, CHECKS, LINES, OVENS]
    content["split"]["unit_key"] = "order_id"
    content["effects"]["outcome_time_column"] = "delivered"
    content["links"]["datasets"] = [
        {"dataset": LINES, "keys": ["line"], "known_at": None, "fixed": True, "notes": ""}]
    content["suite"].update(only=["ols", "shallow_tree", "gradient_boosting", "naive_bayes"])


def write_batches(study: Path) -> None:
    """The effects run's one Clean dataset, and its Causal graph."""
    rng = np.random.default_rng(29)
    count = sum(BATCHES_BY_PART)
    is_b = rng.random(count) < 0.5
    moisture, speed, noise = rng.normal(0, 1, (3, count))
    temperature = 0.6 * moisture + rng.normal(0, 0.8, count)
    wrap = 0.5 * temperature + rng.normal(0, 1, count)
    scrap = ((0.5 + 0.8 * is_b) * temperature + 0.6 * moisture + 0.5 * speed + 0.4 * wrap
             + noise)
    table = {"batch_id": order_ids(count), "grade": np.where(is_b, "B", "A")}
    types = {"batch_id": IDENTIFIER, "grade": CATEGORY}
    numbers = {"moisture": 38 + 2 * moisture, "speed": 60 + 5 * speed,
               "temperature": 220 + 10 * temperature, "wrap": 12 + wrap,
               "scrap": 20 + 3 * scrap}
    for name, values in numbers.items():
        table[name], types[name] = values.round(3), NUMBER
    for time_column, days, _ in NODES.values():
        table[time_column] = shipped_hourly(count) + days * 24 * HOUR
        types[time_column] = TIMESTAMP
    write_clean(study, BATCHES, pd.DataFrame(table), types, unit_key="batch_id",
                date_column="inspected_at", parts=BATCHES_BY_PART)
    nodes = [Node(name=name, exposures=["temperature"] if name == "oven" else [],
                  datasets=[AttachedDataset(dataset=BATCHES, columns=[time_column, column],
                                            unit_key="batch_id")])
             for name, (time_column, _, column) in NODES.items()]
    write_causal_graph(CausalGraph(version=GRAPH, nodes=nodes, edges=EDGES), study)


def estimate_the_heat(content: dict[str, object]) -> None:
    """Estimate temperature's effect on scrap under the graph that lacks an arrow."""
    content["objective"]["question"] = "How much does the oven's temperature change scrap?"
    content["objective"]["targets"] = [
        {"target": "scrap", "notes": "", "predictors": ["temperature", "moisture"]}]
    content["inputs"]["clean_datasets"] = [BATCHES]
    content["inputs"]["causal_graphs"] = [GRAPH]
    content["effects"]["outcome_time_column"] = "inspected_at"


def go_answering(run: Run) -> None:
    """Take `run` to its end: the leak left out with the person's own reason, no model added,
    and the rest accepted."""
    for _ in range(8):
        if "The run is done" in printed_by(run.go):
            return
        content = read_content(run._folder)
        for proposal in content["proposals"]:
            if proposal["id"] in content["decisions"]:
                continue
            if proposal["id"] == LEAK:
                run.decide(LEAK, "accept", reason=LEAK_REASON)
            elif proposal["id"].startswith("model:"):
                run.decide(proposal["id"], "reject", reason=NOT_ASKED)
        run.accept_all()
        decide_warned(run)
    raise AssertionError(f"{run._folder.name} never finished.")


def main(study: Path) -> None:
    """Add both runs to the Study in `study`."""
    for write, workflow, name, change in (
            (write_deliveries, "explore", "refunds", explore_the_refunds),
            (write_batches, "effects", "oven-heat", estimate_the_heat)):
        write(study)
        edit_run_file(new_run(study, workflow, name)._folder, change)
        go_answering(opened_run(study, name))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
