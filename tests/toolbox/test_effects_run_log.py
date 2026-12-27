"""What effects writes in its run log (0.6's ticket 34, part 1): a row for each choice inside
its steps, with what a script needs to make the same choice again.

The rows are read from the packet's log after a run through the runner, and from
`StepResult.log_rows` where a step is called alone. They are held to the tables the same steps
publish, so a row can't say something else than the Report. The actions, each with the
parameters these tests read:

- `dataset_used`, `dataset_left_out`, `link_used` and `warning_given`, as explore writes them;
- `graph_read` (the person's): `graph`, `nodes` (each with its `name`, `datasets` and
  `exposures`), `edges` as pairs, and `nodes_left_out`, those no model reads;
- `units_built`: `outcome_time`, `cutoff_column`, `follow_up_days`, `keyless_lag_days`, `units`;
- `graph_checked`, one for each pair of Nodes: `graph`, `first_node`, `second_node`, `given`,
  `contradicted`; and `graph_not_checked`, for a pair the data can't test, its reason why;
- `graph_searched`: `ran`, `stopped_early`, `tests`, `time_limit_minutes`, `found`;
- `adjustment_set_chosen`, its `column` the exposure: `graph`, `node`, `held_fixed`, `reasons`
  (why, by each column held), `minimal_held_fixed`, `left_out` (columns of its own Node);
- `effect_estimated`, its `column` the exposure: `graph`, `node`, `segment`, `parts`, `model`,
  `standard_errors`, `clusters`, `contrast` (its two ends, None for a category), `held_fixed`,
  `rows_read`, `confidence`, `estimate`, `low`, `high`, and on Confirmation its `verdict`;
- `effect_not_estimated`: `graph`, `node`, `segment`, `parts`, its reason the table's note;
- `dependence_tested`: `graph`, `node`, `modifier_node`, `modifier`, `parts`, `cuts`, `groups`
  (the two compared), `contrast`, `held_fixed`, `rows_read`, `found`, `difference`, `low`,
  `high`; and `dependence_not_tested`, its reason the table's note;
- `graph_question_asked`: `graph`, `node`, `columns`, `question`, `depends_on_answer`,
  `held_fixed_with_column`, `estimate_with_column`, `low_with_column`, `high_with_column`.

A published number is in its row at every digit, as a model's score is, and is None where the
table has none.
"""

from __future__ import annotations

import dataclasses
import re
from collections import Counter
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
import scaling
import test_steps_effects as effects_study
import test_steps_effects_dependence as dependence_study
import test_steps_effects_links as links_study
import test_steps_effects_questions as questions_study
from eda_helper import effects_models, report, run_file, run_log, steps_effects
from eda_helper.effects_models import EVERY_UNIT, NodeEffect
from eda_helper.graph import AttachedDataset, CausalGraph, Node, adjustment_set
from eda_helper.records import ArtifactData, StepInputs, StepResult
from eda_helper.report_decided import how_this_run_decided
from eda_helper.run_log.log import LOG_FILE, standing_rows, with_step_rows
from eda_helper.steps_effects_run_log import log_adjustment_set, log_effects
from report_checks import elements_of, text_of, tree_of
from test_replay_script import lists_in
from test_steps_effects_links import study as shipped_study  # noqa: F401 (a fixture)
from test_steps_effects_segments import results_through_node_effects

EARLIER_PARTS, CONFIRMATION_PART = ["training", "validation"], ["confirmation"]
# Each step that estimates, with the start of its tables' ids and the parts it reads.
ESTIMATING = {"node_effects": (steps_effects.NODE_EFFECTS_ID, EARLIER_PARTS),
              "confirmation": (steps_effects.CONFIRMATION_ID, CONFIRMATION_PART)}
# How far an estimate made again is from the earlier one: each parameter, and the column of
# confirmation's table that holds it.
CHANGE_COLUMNS = {"change_from_earlier": "difference", "change_low": "difference_low",
                  "change_high": "difference_high"}


@dataclasses.dataclass(frozen=True)
class Logged:
    """An effects run: its folder, its steps' results and its log's rows that still hold."""

    run_folder: Path
    results: dict[str, StepResult]
    rows: list[run_log.LogRow]

    def of(self, action: str, step: str = "") -> list[run_log.LogRow]:
        """The rows of `action`, those of one `step` where it is given."""
        return [row for row in self.rows
                if row.action == action and step in ("", row.step)]


@pytest.fixture(scope="module")
def logged(tmp_path_factory: pytest.TempPathFactory) -> Logged:
    """A run to its end under two graphs, one with an arrow missing, with a number and a
    category exposure, two Targets and a Segment for each site."""
    folder = effects_study.make_study(tmp_path_factory.mktemp("effects-log") / "study",
                                      order_exposures=["items", "site"], orders_a_day=10)
    run = eh.open_study(folder).new_run("effects", "delivery")
    run_folder = folder / "run-effects-delivery-1"
    effects_study.edit_run_file(run_folder, effects_study.name_the_run)
    with effects_study.stub_report_in_place():
        effects_study.printed_by(run.go)
        run.decide("run-plan", "accept", reason=effects_study.PLAN_REASON)
        effects_study.printed_by(run.go)
    return Logged(run_folder=run_folder, results=effects_study.results_of(run_folder),
                  rows=standing_rows(run_log.read_log(run_folder / "packet")))


def tables_of(result: StepResult, start: str) -> dict[str, pd.DataFrame]:
    """`result`'s tables of one kind, by id: `start`, then a Target."""
    return {artifact.id: artifact.data for artifact in result.artifacts
            if artifact.id.startswith(f"{start}-") and isinstance(artifact.data, pd.DataFrame)}


def as_logged(value: float) -> float | None:
    """A table's number as a row holds it: None where there is none."""
    return None if pd.isna(value) else float(value)


def by_estimate(rows: list[run_log.LogRow]) -> dict[tuple[str, ...], run_log.LogRow]:
    """`rows` by the table, Target, exposure, graph, Node and Segment each is about."""
    found = {(row.evidence, row.target, row.column,
              *(row.parameters[name] for name in ("graph", "node", "segment"))): row
             for row in rows}
    assert len(found) == len(rows), "two rows are about one estimate"
    return found


def estimates_in(tables: dict[str, pd.DataFrame], *, made: bool
                 ) -> dict[tuple[str, ...], dict[str, object]]:
    """The rows of `tables` with an estimate, or those with none, keyed as `by_estimate`."""
    return {(table_id, *(each[name] for name in ("target", "exposure", "graph", "node",
                                                "segment"))): each
            for table_id, table in tables.items() for each in table.to_dict("records")
            if (each["note"] == "") == made}


# --- What was read ----------------------------------------------------------------------------


def test_each_clean_dataset_the_run_file_names_has_a_row(logged: Logged) -> None:
    rows = logged.of("dataset_used", "graphs_and_units")
    assert sorted(row.dataset for row in rows) == [
        "clean-deliveries-1", "clean-orders-1", "clean-staffing-1"]
    assert {row.by for row in rows} == {"person"}


def test_each_graph_is_logged_with_its_nodes_and_arrows_as_the_person_s(logged: Logged) -> None:
    rows = {row.parameters["graph"]: row for row in logged.of("graph_read")}
    assert set(rows) == {effects_study.TRUE_GRAPH, effects_study.WRONG_GRAPH}
    assert {row.by for row in rows.values()} == {"person"}
    assert {row.evidence for row in rows.values()} == {steps_effects.GRAPHS_READ_ID}
    assert sorted(rows[effects_study.TRUE_GRAPH].parameters["edges"]) == [
        ["orders", "deliveries"], ["staffing", "deliveries"]]
    assert rows[effects_study.WRONG_GRAPH].parameters["edges"] == [["orders", "deliveries"]]
    for row in rows.values():
        assert row.parameters["nodes_left_out"] == []
        nodes = {node["name"]: node for node in row.parameters["nodes"]}
        assert list(nodes) == ["staffing", "orders", "deliveries"]
        assert nodes["orders"]["exposures"] == ["items", "site"]
        [attached] = nodes["orders"]["datasets"]
        assert attached["dataset"] == "clean-orders-1"
        assert attached["unit_key"] == "order_id"
        assert attached["columns"] == ["ordered_at", "items", "site"]


def test_how_the_units_were_built_has_a_row(logged: Logged) -> None:
    [row] = logged.of("units_built")
    record = effects_study.artifact_of(logged.results["graphs_and_units"],
                                       steps_effects.GRAPHS_READ_ID)
    assert row.parameters["outcome_time"] == "dispatched_at"
    assert row.parameters["cutoff_column"] is None
    assert row.parameters["follow_up_days"] is None
    assert row.parameters["keyless_lag_days"] == 0
    assert row.parameters["units"] == record["units"]


def test_a_link_a_dataset_left_out_and_a_warning_of_dates_each_have_a_row(
        shipped_study: Path) -> None:  # noqa: F811 (the fixture)
    """Inspections with only a date are read on the outcome's own day, so they are warned of;
    a crew is linked by the keys the Run file names; labels with no times are left out."""
    every_order = links_study.NUMBERS
    links_study.write_inspections(shipped_study, (every_order, 0, links_study.WEIGHTS))
    links_study.write_labels(shipped_study)
    days = links_study.day_text(links_study.SHIPPED - 24 * links_study.HOUR)
    links_study.write_staffing(shipped_study, pd.DataFrame({
        "site": list(links_study.SITE_NAMES) * len(days), "day": days.repeat(2),
        "crew": 5.0}))
    built = links_study.built_from(
        shipped_study,
        [links_study.node_of("staffing", links_study.STAFFING, ["day", "crew"], None),
         links_study.node_of("labels", links_study.LABELS, ["grade"]),
         links_study.inspection_node(), links_study.shipping_node()],
        links_study.linking(links_study.a_named_link(links_study.STAFFING, ["site", "day"])))
    rows = built.result.log_rows
    links = {row.dataset: row for row in rows if row.action == "link_used"}
    assert set(links) == {links_study.STAFFING, "clean-inspections-1"}
    named = links[links_study.STAFFING]
    assert (named.by, named.parameters["keys"]) == ("person", ["site", "day"])
    assert named.parameters["columns"] == ["crew"]
    assert links["clean-inspections-1"].parameters["keys"] == ["order_id"]
    assert links["clean-inspections-1"].parameters["known_at"] == "inspected_on"
    [left_out] = [row for row in rows if row.action == "dataset_left_out"]
    [why] = [text for text in built.warnings if links_study.LABELS in text]
    assert " ".join(why.split()) in left_out.reason
    warned = [row.reason for row in rows if row.action == "warning_given"]
    others = [" ".join(text.split()) for text in built.warnings if text != why]
    assert others, "the Study warns of its dates"
    for text in others:
        assert any(text in reason for reason in warned), text
    [graph] = [row for row in rows if row.action == "graph_read"]
    assert graph.parameters["nodes_left_out"] == ["labels"]


# --- The graph against the data ---------------------------------------------------------------


def test_each_pair_a_graph_leaves_unjoined_has_a_row_with_its_verdict(logged: Logged) -> None:
    checks = effects_study.artifact_of(logged.results["graph_checks"],
                                       steps_effects.GRAPH_CHECKS_ID)
    assert checks["contradicted"].any(), "one graph lacks an arrow"
    names = ["graph", "first_node", "second_node", "contradicted"]
    rows = logged.of("graph_checked")
    assert (sorted(tuple(row.parameters[name] for name in names) for row in rows)
            == sorted(checks[names].itertuples(index=False, name=None)))
    assert all("given" in row.parameters for row in rows)
    assert {row.evidence for row in rows} == {steps_effects.GRAPH_CHECKS_ID}


def test_a_pair_the_data_can_t_test_has_a_row_with_why(
        shipped_study: Path) -> None:  # noqa: F811 (the fixture)
    """Labels with no times are left out, so no pair with them can be tested."""
    links_study.write_inspections(shipped_study,
                                  (links_study.NUMBERS, 0, links_study.WEIGHTS))
    links_study.write_labels(shipped_study)
    built = links_study.built_from(
        shipped_study, [links_study.node_of("labels", links_study.LABELS, ["grade"]),
                        links_study.inspection_node(), links_study.shipping_node()])
    checks = steps_effects.graph_checks(StepInputs(
        run_file=run_file.starting_run_file("effects"), study_folder=shipped_study,
        earlier={"graphs_and_units": built.result}))
    [summary] = [artifact.data for artifact in checks.artifacts
                 if isinstance(artifact.data, dict) and "untested" in artifact.data]
    assert summary["untested"]
    rows = [row for row in checks.log_rows if row.action == "graph_not_checked"]
    assert [row.reason for row in rows] == [" ".join(why.split())
                                            for why in summary["untested"]]
    assert {(row.parameters["first_node"], row.parameters["second_node"])
            for row in rows} == {("labels", "inspection")}


def test_the_graph_search_has_a_row_that_says_how_far_it_went_and_not_how_long(
        logged: Logged) -> None:
    [row] = logged.of("graph_searched")
    record = effects_study.artifact_of(logged.results["graph_search"],
                                       steps_effects.GRAPH_SEARCH_ID)
    for name in ("ran", "stopped_early", "tests"):
        assert row.parameters[name] == record[name], name
    assert row.parameters["time_limit_minutes"] == 10
    assert len(row.parameters["found"]) == len(record["found_edges"])
    assert "seconds" not in row.parameters


# --- Each estimate ----------------------------------------------------------------------------


@pytest.mark.parametrize("step", ESTIMATING)
def test_each_estimate_published_has_one_row_with_how_it_was_made(logged: Logged, step: str
                                                                 ) -> None:
    start, parts = ESTIMATING[step]
    published = estimates_in(tables_of(logged.results[step], start), made=True)
    assert {each["model"] for each in published.values()} >= {"OLS", "Logit", "MCB"}
    rows = by_estimate(logged.of("effect_estimated", step))
    assert set(rows) == set(published)
    for key, each in published.items():
        held = rows[key].parameters
        assert held["parts"] == parts, key
        assert held["model"] == each["model"], key
        assert held["standard_errors"] == each["standard_error_kind"], key
        assert held["clusters"] == as_logged(each["days"]), key
        assert ", ".join(held["held_fixed"]) == each["held_fixed"], key
        assert held["rows_read"] == each["n"], key
        assert held["confidence"] == 0.95, key
        ends = [as_logged(each["contrast_low"]), as_logged(each["contrast_high"])]
        assert held["contrast"] == (None if ends == [None, None] else ends), key
        for name in ("estimate", "low", "high"):
            assert held[name] == as_logged(each[name]), (key, name)
        levels = [each["contrast_level"], each["contrast_reference"]]
        assert held["levels_compared"] == (None if levels == ["", ""] else levels), key
        if step == "confirmation":
            assert held["verdict"] == each["verdict"], key
            for name, column in CHANGE_COLUMNS.items():
                assert held[name] == as_logged(each[column]), (key, name)


def test_confirmation_s_rows_compare_the_levels_the_earlier_rows_did(logged: Logged) -> None:
    before, again = ({(row.target, row.parameters["graph"]): row.parameters["levels_compared"]
                      for row in logged.of("effect_estimated", step) if row.column == "site"
                      and row.parameters["segment"] == EVERY_UNIT} for step in ESTIMATING)
    assert before and again == before


def test_an_estimate_made_again_says_what_its_verdict_rests_on(logged: Logged) -> None:
    for row in logged.of("effect_estimated", "confirmation"):
        low, high = row.parameters["change_low"], row.parameters["change_high"]
        holds = "leaves out 0"
        if low <= 0 <= high:
            holds = "holds 0"
            assert "doesn't show that the two are the same" in row.reason
        assert ("since the interval of its change from the earlier estimate "
                f"{holds}") in row.reason


def test_a_category_s_estimate_says_which_level_it_is_against_and_why(logged: Logged) -> None:
    """No Target of the run has a direction that is better, so no level is the best."""
    rows = [row for row in logged.of("effect_estimated") if row.parameters["model"] == "MCB"]
    assert rows
    for row in rows:
        level, reference = row.parameters["levels_compared"]
        assert "the best one" not in row.reason
        assert f"site {level}" in row.reason and f"site {reference}" in row.reason
        if row.step == "confirmation":
            assert "so those two are compared again" in row.reason
        else:
            assert f"the one with the most Units, site {reference}" in row.reason
            assert f"The estimate is of site {level}, the level furthest from it." in row.reason
        # Only the true graph holds the staff of the day fixed.
        shares = "share a day share values the model reads, and this comparison can't" in (
            row.reason)
        assert "takes every Unit as independent" in row.reason
        assert shares == ("staff" in row.parameters["held_fixed"])


def test_a_category_s_estimate_names_the_best_level_and_those_not_shown_to_be_worse() -> None:
    rng = np.random.default_rng(4)
    site = np.repeat(["north", "south", "east"], 400)
    shift = {"north": 0.0, "south": 2.0, "east": 0.0}
    table = pd.DataFrame({"site": site, "days": rng.normal(5.0, 1.0, len(site))
                          + np.array([shift[name] for name in site])})
    graph = CausalGraph(version="causal-graph-1", nodes=[
        Node(name="orders", datasets=[AttachedDataset(
            dataset="clean-orders-1", columns=["site"], unit_key="id")], exposures=["site"]),
        Node(name="deliveries", datasets=[AttachedDataset(
            dataset="clean-deliveries-1", columns=["days"], unit_key="id")])],
        edges=[("orders", "deliveries")])
    [effect] = effects_models.node_effects_of(
        table, [graph], targets=["days"], day_columns={}, dropped_out_share=0.0, segments={},
        level=0.95, better_of={"days": "lower"})
    log: list[run_log.LogRow] = []
    log_effects(log, ArtifactData(id="table:node-effects-days", kind="table", title="",
                                  caption="", n=len(table), data=pd.DataFrame()), [effect],
                parts=EARLIER_PARTS, level=0.95, better={"days": "lower"})
    best = effect.comparison.best
    [other] = {"north", "east"} - {best}
    assert (f"best one here, site {best}. {other} isn't shown to be worse than {best}"
            ) in log[0].reason
    assert "share values" not in log[0].reason


def test_the_page_tells_every_estimate_s_row_from_every_other(logged: Logged) -> None:
    inputs = StepInputs(run_file=run_file.starting_run_file("effects"), earlier={},
                        study_folder=logged.run_folder.parent)
    links = dataclasses.replace(report.links_of(inputs, []), workflow="effects",
                                log=logged.rows)
    page = " ".join(section.finding for section in how_this_run_decided(inputs, links)
                    if section.key == "log")
    [table] = [element for element in elements_of(tree_of(page)) if element.tag == "table"]
    header, *shown = ([text_of(cell) for cell in elements_of(row) if cell.tag in ("th", "td")]
                      for row in elements_of(table) if row.tag == "tr")
    table = pd.DataFrame(shown, columns=header)
    about = table[table["action"].isin(["effect estimated", "effect not estimated",
                                        "graph checked", "adjustment set chosen"])]
    assert len(about) > 50
    names = ["step", "Target", "column", "details", "action"]
    assert not about.duplicated(names).any(), about[about.duplicated(names, keep=False)][names]
    assert about["details"].str.contains("site north rather than site south, at the Node "
                                         "orders, for every Unit").any()


@pytest.mark.parametrize("step", ESTIMATING)
def test_each_estimate_that_could_not_be_made_has_a_row_with_the_table_s_reason(
        logged: Logged, step: str) -> None:
    start, parts = ESTIMATING[step]
    missing = estimates_in(tables_of(logged.results[step], start), made=False)
    if step == "node_effects":
        assert missing, "a site has no effect of its own within one site"
    rows = by_estimate(logged.of("effect_not_estimated", step))
    assert set(rows) == set(missing)
    for key, each in missing.items():
        assert rows[key].parameters["parts"] == parts, key
        assert " ".join(each["note"].split()) in rows[key].reason, key


def test_the_log_holds_no_row_of_the_data(logged: Logged) -> None:
    text = (logged.run_folder / "packet" / LOG_FILE).read_text(encoding="utf-8")
    assert logged.of("effect_estimated")
    assert re.search(r"\bO\d{5}\b", text) is None, "an order's id"
    assert re.search(r"\b\d{4}-\d{2}-\d{2}\b", text) is None, "a date"
    # A column of the data would be as long as a part, and each has hundreds of Units.
    assert max(len(held) for row in logged.rows for held in lists_in(row.parameters)) < 200


def test_an_estimate_that_changes_replaces_its_own_row_and_no_other_graph_s(
        logged: Logged) -> None:
    """A step that ran again estimates one exposure anew under one graph, and no longer under
    the other: the first's row is replaced and the second's withdrawn."""
    made = logged.of("effect_estimated", "node_effects")
    alike = [row for row in made if row.target == "delivery_days" and row.column == "items"
             and row.parameters["segment"] == effects_study.EVERY_UNIT]
    gone, changed = sorted(alike, key=lambda row: row.number)
    anew = dataclasses.replace(changed, parameters=changed.parameters | {"estimate": 9.5})
    again = [anew if row is changed else row for row in made if row is not gone]
    added = with_step_rows(made_in_order(made), "node_effects", again, [], [])[len(made):]
    places = {row.number: place for place, row in enumerate(made, start=1)}
    assert [(row.action, row.replaces) for row in added] == [
        ("effect_estimated", places[changed.number]),
        ("choice_withdrawn", places[gone.number])]


def made_in_order(rows: list[run_log.LogRow]) -> list[run_log.LogRow]:
    """`rows` numbered from 1, as a log that holds no others has them."""
    return [dataclasses.replace(row, number=place, replaces=None)
            for place, row in enumerate(rows, start=1)]


# --- What is held fixed, and what an effect depends on ----------------------------------------


@pytest.fixture(scope="module")
def depending(tmp_path_factory: pytest.TempPathFactory) -> dict[str, StepResult]:
    """The steps' results for the Study whose grade B alone feels the oven's temperature."""
    folder = dependence_study.make_study(tmp_path_factory.mktemp("log-depends") / "study")
    content = run_file.starting_run_file("effects")
    dependence_study.name_the_run(content)
    results = results_through_node_effects(folder, content)
    for step in ("adjustment_sets", "confirmation"):
        results[step] = getattr(steps_effects, step)(
            effects_study.piece_inputs(content, ("objective",), results, folder))
    return results


def test_each_adjustment_set_is_logged_with_why_each_column_is_held(
        depending: dict[str, StepResult]) -> None:
    table = effects_study.artifact_of(depending["adjustment_sets"],
                                      steps_effects.ADJUSTMENT_SETS_ID)
    published = {(each["graph"], each["node"], each["exposure"]): each
                 for each in table.to_dict("records") if not each["why_not_estimated"]}
    rows = {(row.parameters["graph"], row.parameters["node"], row.column): row
            for row in depending["adjustment_sets"].log_rows
            if row.action == "adjustment_set_chosen"}
    assert set(rows) == set(published)
    for key, each in published.items():
        held = rows[key].parameters
        assert held["held_fixed"], key
        assert ", ".join(held["held_fixed"]) == each["held_fixed"], key
        assert ", ".join(held["minimal_held_fixed"]) == each["minimal_held_fixed"], key
        assert ", ".join(held["left_out"]) == each["same_node_columns_left_out"], key
        assert set(held["reasons"]) == set(held["held_fixed"]), key
        assert all(why.strip() for why in held["reasons"].values()), key
        assert rows[key].reason.startswith("If the graph is right, "), key
        for column, why in held["reasons"].items():
            if column not in held["minimal_held_fixed"]:
                assert "isn't needed to remove bias if the graph is right" in why, (key, column)


@pytest.mark.parametrize(("step", "start", "parts"), [
    ("node_effects", steps_effects.DEPENDENCE_ID, EARLIER_PARTS),
    ("confirmation", steps_effects.DEPENDENCE_CONFIRMATION_ID, CONFIRMATION_PART)])
def test_each_pair_tried_has_one_row_that_says_what_was_compared_or_why_it_was_not(
        depending: dict[str, StepResult], step: str, start: str, parts: list[str]) -> None:
    pairs = {(table_id, *(each[name] for name in ("target", "exposure", "graph", "node",
                                                 "modifier_node", "modifier"))): each
             for table_id, table in tables_of(depending[step], start).items()
             for each in table.to_dict("records")}
    assert any(not each["note"] for each in pairs.values())
    tried = [row for row in depending[step].log_rows
             if row.action in ("dependence_tested", "dependence_not_tested")]
    rows = {(row.evidence, row.target, row.column,
             *(row.parameters[name] for name in ("graph", "node", "modifier_node",
                                                 "modifier"))): row for row in tried}
    assert len(rows) == len(tried)
    assert set(rows) == set(pairs)
    for key, each in pairs.items():
        row = rows[key]
        assert row.parameters["parts"] == parts, key
        assert (row.action == "dependence_not_tested") == bool(each["note"]), key
        if each["note"]:
            assert " ".join(each["note"].split()) in row.reason, key
            continue
        held = row.parameters
        assert held["groups"] == [each["group"], each["other_group"]], key
        assert held["contrast"] == [as_logged(each["contrast_low"]),
                                    as_logged(each["contrast_high"])], key
        assert held["cuts"] == [cut for cut in (as_logged(each["cut_low"]),
                                                as_logged(each["cut_high"]))
                                if cut is not None], key
        assert ", ".join(held["held_fixed"]) == each["held_fixed"], key
        assert held["rows_read"] == each["n"], key
        for name in ("difference", "low", "high"):
            assert held[name] == as_logged(each[name]), (key, name)
        if step == "node_effects":
            assert held["found"] == each["found"], key
        else:
            for name in CHANGE_COLUMNS:
                assert held[name] == as_logged(each[name]), (key, name)


# --- Where the data and a graph disagree ------------------------------------------------------


@pytest.fixture(scope="module")
def questioned(tmp_path_factory: pytest.TempPathFactory) -> StepResult:
    """node_effects under three graphs: one that fits, one that lacks an arrow, whose column a
    second estimate can hold, and one that leaves a column no estimate may hold."""
    graphs = {name: questions_study.GRAPHS[name] for name in (
        questions_study.FITS, questions_study.NO_ARROW, questions_study.MAY_BE_CHANGED)}
    folder = questions_study.make_study(tmp_path_factory.mktemp("log-asks") / "study", graphs)
    content = run_file.starting_run_file("effects")
    questions_study.name_the_run(content)
    content["inputs"]["causal_graphs"] = list(graphs)
    return questions_study.steps_run_over(folder, content)["node_effects"]


def test_each_question_a_graph_raises_has_a_row_with_its_second_estimate(
        questioned: StepResult) -> None:
    [(table_id, table)] = tables_of(questioned, steps_effects.GRAPH_QUESTIONS_ID).items()
    assert table["estimate_with_column"].notna().any()
    assert table["estimate_with_column"].isna().any()
    asked = {(each["graph"], each["exposure"], each["node"], each["column"]): each
             for each in table.to_dict("records")}
    rows = {(row.parameters["graph"], row.column, row.parameters["node"],
             ", ".join(row.parameters["columns"])): row for row in questioned.log_rows
            if row.action == "graph_question_asked"}
    assert set(rows) == set(asked)
    for key, each in asked.items():
        held = rows[key].parameters
        assert (rows[key].target, rows[key].evidence) == (questions_study.TARGET, table_id)
        assert held["question"] == each["question"], key
        assert held["depends_on_answer"] == each["depends_on_answer"], key
        assert ", ".join(held["held_fixed_with_column"]) == each["held_fixed_with_column"], key
        for name in ("estimate_with_column", "low_with_column", "high_with_column"):
            assert held[name] == as_logged(each[name]), (key, name)


# --- At size ----------------------------------------------------------------------------------


def _estimated(nodes: int, segments: int) -> tuple[pd.DataFrame, CausalGraph, list[NodeEffect]]:
    """Each effect of `nodes` Nodes of one exposure each, unjoined to one another, for every
    Unit and for each of `segments` Segments."""
    rng = np.random.default_rng(6)
    names = [f"n{place:02d}" for place in range(nodes)]
    table = pd.DataFrame({name: rng.normal(size=800) for name in names})
    table["days"] = table.sum(axis=1) + rng.normal(size=800)
    measured = [Node(name=f"at {name}", exposures=[name] if name != "days" else [],
                     datasets=[AttachedDataset(dataset=f"clean-{name}-1", columns=[name],
                                               unit_key="id")]) for name in table]
    graph = CausalGraph(version="causal-graph-1", nodes=measured,
                        edges=[(node.name, "at days") for node in measured[:-1]])
    places = np.arange(len(table)) % segments
    effects = effects_models.node_effects_of(
        table, [graph], targets=["days"], day_columns={}, dropped_out_share=0.0,
        segments={f"group = {place}": places == place for place in range(segments)},
        level=0.95)
    return table, graph, effects


def _logged_at(nodes: int, segments: int) -> Callable[[], list[run_log.LogRow]]:
    """The job that logs the adjustment sets and effects of `_estimated`, made beforehand."""
    table, graph, effects = _estimated(nodes, segments)
    published = ArtifactData(id="table:node-effects-days", kind="table", title="", caption="",
                             n=len(table), data=pd.DataFrame(index=range(len(effects))))
    found = [adjustment_set(graph, node.name, exposure)
             for node in graph.nodes for exposure in node.exposures]

    def job() -> list[run_log.LogRow]:
        log: list[run_log.LogRow] = []
        for each in found:
            log_adjustment_set(log, graph, each, "table:adjustment-sets")
        log_effects(log, published, effects, parts=EARLIER_PARTS, level=0.95, better={})
        return log
    return job


def test_the_rows_double_with_the_nodes_and_with_the_segments() -> None:
    """One adjustment set for each exposure, and one estimate for each and each Segment."""
    for nodes, segments in ((4, 3), (8, 3), (4, 6)):
        rows = Counter(row.action for row in _logged_at(nodes, segments)())
        assert rows == {"adjustment_set_chosen": nodes,
                        "effect_estimated": nodes * (1 + segments)}


@pytest.mark.scaling
def test_logging_the_effects_takes_as_long_again_for_twice_the_nodes() -> None:
    scaling.check_time_scales(lambda nodes: _logged_at(nodes, 3), (4, 8), turns=20)


@pytest.mark.scaling
def test_logging_the_effects_takes_as_long_again_for_twice_the_segments() -> None:
    scaling.check_time_scales(lambda segments: _logged_at(6, segments), (4, 8), turns=20)
