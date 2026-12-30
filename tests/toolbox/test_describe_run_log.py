"""What describe writes in its run log (0.6's ticket 35, part 1): a row for each choice inside
its steps, with what a script needs to make the same choice again.

The rows are read from the packet's log after a run through the runner, and from
`StepResult.log_rows` where a step is called alone. They are held to the Artifacts the same
steps publish. The actions, each with the parameters these tests read:

- `dataset_used`, as explore writes it, and `columns_described`, the person's: `parts` (of the
  Split, whose rows are read), `rows` and `types` (each column's, by name);
- `distribution_chosen`, its `column` a measure: `kept` (each distribution ranked first by AIC,
  with its `parameters` and `aic`; empty for none), `compared_with` (the others fitted),
  `not_fitted` (why, by each), `rows_read`, `skew` and `seed`;
- `pairs_ranked`: `columns`, `left_out` (why, by each column), `pairs`, `with_intervals`,
  `interval_rows`, `confidence` and `seed`;
- `headline_chosen`, one for each pair the Report leads with: `place` (from 1), `first`,
  `second`, `measure`, `estimate`, `low`, `high`, `rows_read` and `confidence`; and
  `headline_left_out`, for a stronger pair it doesn't lead with: `first`, `second`, its reason
  why;
- `collinearity_measured`: `columns`, `left_out` (why, by each column), `clusters`, `rows_read`;
- `adjusted_graph_fitted`: `columns`, `rows_read`, `penalty` (None where it wasn't fitted, with
  the reason why) and `links` (how many);
- `row_groups_found`: `columns`, `group_rows` (the rows of each), `sample_rows` and `seed`;
- `unusual_rows_marked`: `method`, `columns`, `rows_scored`, `rows_left_out`, `rows_marked`;
  the person's where the Run file names the method;
- `drift_compared`, on the whole population only: `columns`, `parts`, `date_column`, `seed` and
  `confidence`;
- `column_charted`: `chart` and `date_column`;
- `capability_read`, the person's: `lower`, `upper`, `target`, `date_column`, `confidence`,
  `rows_read` and `readings` (each measure's `estimate`, `low` and `high`, with its `method`);
- `top_terms_found`, its `column` the text: `grouping_column`, `rows_read`, `confidence` and
  `terms` (how many, never which).

A published number is in its row at every digit, and is None where the table has none.
"""

from __future__ import annotations

import dataclasses
import itertools
import re
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
import run_log_checks
import scaling
from eda_helper import (cache, clean_dataset, report_describe, run_file, steps_describe,
                        steps_explore, suite_control_charts, suite_distributions, workflows)
from eda_helper.artifacts import artifact_id_of
from eda_helper.records import ArtifactData, LineageEntry, StepInputs, StepResult
from eda_helper.run_log import LogRow
from eda_helper.steps_describe_run_log import (log_chart, log_columns_described,
                                               log_distribution, log_headlines, log_overlap,
                                               log_pairs)
from explore_walks import edit_run_file, fewer_resamples, printed_by
from run_log_checks import as_logged
from test_replay_script import lists_in
from test_steps_describe import (EMAIL, NOTES_CAPABILITY, RARE_TERM, TEXT_BY_SITE,
                                 notes_run_file, stub_describe_report, write_text_and_measure)
from test_steps_effects import results_of

ROWS, LEVEL = 1_500, 0.9
CLEAN = "clean-orders-1"
CAPABILITY = "capability:minutes:14:26:20"
TYPES = {"order_id": {"type": "identifier"},
         "order_date": {"type": "date", "format": "%Y-%m-%d"},
         "site": {"type": "categorical"}, "area": {"type": "categorical"},
         "customer": {"type": "categorical"}, "late": {"type": "boolean"},
         "weight": {"type": "numeric"}, "cost": {"type": "numeric"},
         "minutes": {"type": "numeric"}, "items": {"type": "integer"}}
MEASURES = ["weight", "cost", "minutes", "items", "weight_squared"]
# Two columns made from `weight`, by a combination and by a transform (which no pair reads), and
# the one that marks where `minutes` is missing.
MADE, TRANSFORMED, INDICATOR = "weight_squared", "weight_log", "minutes_was_missing"


@dataclasses.dataclass(frozen=True)
class Logged:
    """A describe run: its folder, its steps' results and its log's rows that still hold."""

    run_folder: Path
    results: dict[str, StepResult]
    rows: list[LogRow]

    def of(self, action: str) -> list[LogRow]:
        """The rows of `action`."""
        return [row for row in self.rows if row.action == action]

    def published(self, artifact_id: str) -> ArtifactData:
        """The run's Artifact with this id."""
        [found] = [artifact for result in self.results.values() for artifact in result.artifacts
                   if artifact.id == artifact_id]
        return found


def write_orders(folder: Path) -> None:
    """A Clean dataset of orders in the Study `folder`: `cost` follows `weight`, `area` names
    each `site` again, `customer` has too many levels to model, and
    three columns were made by prepare, as its Lineage says."""
    rng = np.random.default_rng(12)
    site = rng.choice(["pump", "road", "yard"], ROWS)
    weight = np.round(rng.lognormal(3, 0.5, ROWS), 3)
    minutes = np.where(rng.random(ROWS) < 0.05, np.nan, np.round(rng.normal(20, 2, ROWS), 3))
    days = np.datetime64("2024-01-01") + np.arange(ROWS) % 420
    cached = pd.DataFrame({
        "order_id": [f"o{number:04d}" for number in range(ROWS)],
        "order_date": days.astype(str), "site": site,
        "area": pd.Series(site).map({"pump": "east", "road": "west", "yard": "north"}),
        "customer": [f"c{number:02d}" for number in rng.integers(0, 80, ROWS)],
        "late": np.where(rng.random(ROWS) < 0.3, "true", "false"),
        "weight": weight, "cost": np.round(3 * weight + rng.normal(0, 6, ROWS), 3),
        "minutes": minutes, "items": rng.poisson(4, ROWS)})
    cache.write_column_cache([cached.astype("string")], TYPES, folder / "typed-columns")
    entries = [LineageEntry(column=made, step="column_changes", reason="A Proposal made it.",
                            raw_columns=[source], decision_id=decision)
               for made, source, decision in (
                   (TRANSFORMED, "weight", "transform:weight"),
                   (MADE, "weight", "combination:weight"),
                   (INDICATOR, "minutes", "was_missing:minutes"))]
    fifth = np.arange(ROWS) % 5
    prepare_path = folder / "prepare.json"
    run_file.write_run_file(run_file.starting_run_file("prepare"), prepare_path)
    clean_dataset.write_clean_dataset(
        folder / CLEAN, cache_folder=folder / "typed-columns", cached_columns=list(cached),
        new_columns={MADE: pd.Series(weight ** 2), TRANSFORMED: pd.Series(np.log(weight)),
                     INDICATOR: pd.Series(np.isnan(minutes))},
        part=pd.Series(np.select([fifth == 3, fifth == 4], ["validation", "confirmation"],
                                 "training")),
        lineage={"entries": [dataclasses.asdict(entry) for entry in entries],
                 "cleaning_scripts": []}, profile={}, run_file=prepare_path)


@pytest.fixture(scope="module")
def orders(tmp_path_factory: pytest.TempPathFactory) -> Logged:
    """The orders described by the runner, on Training rows, week by week."""
    folder = tmp_path_factory.mktemp("log-describe") / "study"
    eh.new_study(folder)
    write_orders(folder)
    started = []
    printed_by(lambda: started.append(eh.open_study(folder).new_run("describe", "first")))
    run_folder = folder / "run-describe-first-1"

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["clean_datasets"] = [CLEAN]
        content["columns"]["period_columns"] = ["order_date"]
        content["objective"]["confidence"] = LEVEL
        content["suite"]["add"] = [CAPABILITY]

    edit_run_file(run_folder, name_the_data)
    with stub_describe_report([]), fewer_resamples():
        printed = printed_by(started[0].go)
    assert "The run is done" in printed, printed
    return Logged(run_folder=run_folder, results=results_of(run_folder),
                  rows=run_log_checks.standing_rows_of(run_folder))


@pytest.fixture(scope="module")
def notes(tmp_path_factory: pytest.TempPathFactory) -> Logged:
    """A free-text column by site and by shift, each step called alone on the whole
    population, with the unusual rows' method named."""
    folder = tmp_path_factory.mktemp("log-notes") / "study"
    write_text_and_measure(folder)
    content = notes_run_file(grouping=["site", "shift"], dates=["order_date"],
                             capability=[NOTES_CAPABILITY, "mahalanobis"])
    content["analysis"]["describe"] = "whole_population"
    results: dict[str, StepResult] = {}
    with fewer_resamples():
        for step in workflows.workflow_of(content).steps:
            results[step.function.__name__] = step.function(StepInputs(
                run_file=workflows.run_file_sections(step.reads, content),
                earlier=dict(results), study_folder=folder))
    return Logged(run_folder=folder, results=results,
                  rows=[row for result in results.values() for row in result.log_rows])


@pytest.fixture(params=["orders", "notes"])
def described(request: pytest.FixtureRequest) -> Logged:
    """Each run in turn."""
    return request.getfixturevalue(request.param)


def training_values(run: Logged, column: str) -> pd.Series:
    """The Training rows of a column of the orders."""
    columns = clean_dataset.open_clean_dataset(run.run_folder.parent / CLEAN,
                                               [column, clean_dataset.PART_COLUMN])
    return columns[column][columns[clean_dataset.PART_COLUMN] == "training"]


# --- What was read ----------------------------------------------------------------------------


def test_the_columns_and_the_rows_read_have_rows_that_are_the_person_s(orders: Logged,
                                                                       notes: Logged) -> None:
    for run, parts in ((orders, ["training"]), (notes, clean_dataset.PARTS)):
        [dataset] = run.of("dataset_used")
        [read] = run.of("columns_described")
        profile = run.published(steps_describe.PROFILE)
        assert dataset.dataset == read.dataset == profile.data["clean_dataset"]
        assert (dataset.by, read.by, read.evidence) == ("person", "person", profile.id)
        assert read.parameters["parts"] == list(parts)
        assert read.parameters["rows"] == profile.n
    [read] = orders.of("columns_described")
    made = {MADE: "numeric", TRANSFORMED: "numeric", INDICATOR: "boolean"}
    assert read.parameters["types"] == made | {name: entry["type"]
                                               for name, entry in TYPES.items()}


# --- Distributions ----------------------------------------------------------------------------


def test_each_measure_has_a_row_for_the_distribution_kept_by_aic(orders: Logged) -> None:
    rows = {row.column: row for row in orders.of("distribution_chosen")}
    assert set(rows) == {*MEASURES, TRANSFORMED}
    for name, row in rows.items():
        table = orders.published(artifact_id_of("table:fits", name))
        assert (row.by, row.evidence) == ("toolbox", table.id)
        ranks = table.data.get("aic_rank", pd.Series(np.nan, index=table.data.index))
        first = table.data[ranks == 1]
        held = row.parameters
        assert set(held["kept"]) == set(first["distribution"]), name
        for each in first.to_dict("records"):
            assert held["kept"][each["distribution"]]["aic"] == each["aic"]
        assert set(held["compared_with"]) == set(table.data.loc[ranks > 1, "distribution"])
        assert held["not_fitted"] == {
            each["distribution"]: each["not_fitted"]
            for each in table.data[ranks.isna()].to_dict("records")}


def test_the_parameters_kept_are_those_fitted_to_the_training_rows(orders: Logged) -> None:
    [row] = [row for row in orders.of("distribution_chosen") if row.column == "weight"]
    values = training_values(orders, "weight").to_numpy(dtype=float)
    fits = suite_distributions.fits_of(values, "numeric", row.parameters["seed"])
    assert "lognormal" in " ".join(row.parameters["kept"]).lower()
    for fit in fits.fits:
        if fit.distribution in row.parameters["kept"]:
            kept = row.parameters["kept"][fit.distribution]
            assert kept["parameters"] == {name: float(value)
                                          for name, value in fit.parameters.items()}
            assert row.parameters["rows_read"] == fit.n
    assert row.parameters["skew"] == fits.skew
    assert "AIC" in row.reason


def test_a_measure_with_no_distribution_fitted_says_why(tmp_path: Path) -> None:
    """Ten rows are too few to fit one. The step is called alone."""
    write_text_and_measure(tmp_path, rows=10)
    content = notes_run_file(grouping=[], dates=[], capability=[])
    result = steps_describe.distributions(StepInputs(run_file=content, study_folder=tmp_path))
    [row] = [row for row in result.log_rows if row.action == "distribution_chosen"]
    assert (row.column, row.parameters["kept"]) == ("fill_time", {})
    assert "a fit needs at least" in row.reason


# --- Pairs and Headlines ----------------------------------------------------------------------


def test_the_pairs_ranked_have_a_row_with_the_columns_left_out_and_why(described: Logged
                                                                       ) -> None:
    [row] = described.of("pairs_ranked")
    table = described.published(steps_describe.ASSOCIATIONS_ID).data
    held = row.parameters
    assert row.evidence == steps_describe.ASSOCIATIONS_ID
    assert held["pairs"] == len(table.drop_duplicates(["first", "second"]))
    assert set(held["columns"]) == set(table["first"]) | set(table["second"])
    assert held["with_intervals"] == len(described.results["associations"].claims)
    [sample] = described.results["associations"].samples
    assert held["interval_rows"] == sample.size
    assert (held["confidence"], held["seed"]) == (LEVEL, steps_describe.SEED)
    [read] = described.of("columns_described")
    assert set(held["left_out"]) == set(read.parameters["types"]) - set(held["columns"])
    assert all(held["left_out"].values())
    assert "p-value" in row.reason, "the pairs are ranked by size, never by a p-value"


def test_a_column_made_by_a_transform_is_left_out_of_the_pairs_for_that(orders: Logged) -> None:
    [row] = orders.of("pairs_ranked")
    assert "weight" in row.parameters["left_out"][TRANSFORMED]
    assert {"order_id", "order_date"} <= set(row.parameters["left_out"])


def findings_of(run: Logged) -> list[object]:
    """The Report's Principal findings of the orders' run."""
    inputs = StepInputs(run_file=run_file.read_run_file(run.run_folder / "run.json"),
                        earlier=run.results, study_folder=run.run_folder.parent)
    return list(report_describe.describe_report(inputs).findings)


def test_each_headline_has_a_row_in_the_report_s_order(orders: Logged) -> None:
    rows = sorted(orders.of("headline_chosen"), key=lambda row: row.parameters["place"])
    findings = findings_of(orders)
    assert [row.parameters["place"] for row in rows] == list(range(1, len(findings) + 1))
    assert rows
    for row, finding in zip(rows, findings, strict=True):
        held = row.parameters
        assert f"{held['measure']} of {held['first']} and {held['second']}" == finding.what
        assert (held["estimate"], (held["low"], held["high"])) == (finding.number,
                                                                    finding.interval)
        assert held["confidence"] == LEVEL
        assert (row.by, row.evidence) == ("toolbox", steps_describe.ASSOCIATIONS_ID)


def test_a_pair_that_goes_together_perfectly_leads_and_says_what_that_often_means(
        orders: Logged) -> None:
    """`site` and `area` name the same places, which rounding once kept from leading."""
    first = min(orders.of("headline_chosen"), key=lambda row: row.parameters["place"])
    assert {first.parameters["first"], first.parameters["second"]} == {"site", "area"}
    assert (first.parameters["low"], first.parameters["high"]) == (1, 1)
    claim = orders.results["associations"].claims[0]
    for said in (first.reason, claim.text, " ".join(findings_of(orders)[0].warnings)):
        assert "one column is made from the other or says the same thing" in said


def test_a_weak_pair_that_leads_is_never_called_strong(orders: Logged) -> None:
    weak = [(row, finding) for row, finding in zip(orders.of("headline_chosen"),
                                                   findings_of(orders), strict=True)
            if row.parameters["high"] < 0.3]
    assert weak
    for row, finding in weak:
        for said in (row.reason, " ".join(finding.warnings)):
            assert "though weak" in said and "It is strong" not in said


def test_each_stronger_pair_that_doesn_t_lead_has_a_row_with_the_reason(orders: Logged) -> None:
    pairs = orders.published(steps_describe.ASSOCIATIONS_ID).data
    measured = pairs[pairs["estimate"].notna()].drop_duplicates(["first", "second"])
    ranked = list(zip(measured["first"], measured["second"], strict=True))
    led = [(row.parameters["first"], row.parameters["second"])
           for row in orders.of("headline_chosen")]
    left_out = {(row.parameters["first"], row.parameters["second"]): row
                for row in orders.of("headline_left_out")}
    stronger = ranked[:max(ranked.index(pair) for pair in led) + 1]
    assert set(left_out) == set(stronger) - set(led)
    [made] = [row for pair, row in left_out.items() if set(pair) == {"weight", MADE}]
    assert "made" in made.reason and made.evidence == steps_describe.ASSOCIATIONS_ID


# --- Overlap, the adjusted graph and the groups -----------------------------------------------


def test_the_overlap_s_row_names_its_clusters_and_the_columns_left_out(described: Logged
                                                                       ) -> None:
    [row] = described.of("collinearity_measured")
    vifs = described.published(steps_describe.VIF_ID)
    clusters = described.published("table:collinear-clusters").data
    assert row.evidence == vifs.id
    assert row.parameters["columns"] == list(vifs.data["predictor"])
    assert row.parameters["rows_read"] == vifs.n
    assert row.parameters["clusters"] == [list(rows["column"])
                                          for _, rows in clusters.groupby("cluster")]


def test_the_overlap_leaves_out_an_indicator_and_a_category_of_many_levels(orders: Logged
                                                                           ) -> None:
    [row] = orders.of("collinearity_measured")
    assert row.parameters["clusters"], "site and area name the same places"
    left_out = row.parameters["left_out"]
    assert "minutes" in left_out[INDICATOR]
    assert "levels" in left_out["customer"]


def test_the_adjusted_graph_has_a_row_with_its_penalty_or_why_it_wasn_t_fitted(
        described: Logged) -> None:
    [row] = described.of("adjusted_graph_fitted")
    fit = described.published(steps_describe.GGM_FIT_ID)
    links = described.published(steps_describe.GGM_ID)
    assert row.evidence == links.id
    held = row.parameters
    assert held["penalty"] == as_logged(fit.data["penalty"])
    assert held["columns"] == list(fit.data["columns"])
    assert (held["rows_read"], held["links"]) == (fit.n, len(links.data))
    if fit.data["reason"]:
        assert fit.data["reason"] in row.reason


def test_the_groups_of_rows_alike_have_a_row_with_the_size_of_each(described: Logged) -> None:
    [row] = described.of("row_groups_found")
    table = described.published("table:row-groups")
    sizes = table.data.drop_duplicates("group").sort_values("group")["rows"]
    assert row.evidence == table.id
    assert row.parameters["group_rows"] == list(sizes)
    [sample] = described.results["row_groups"].samples
    assert row.parameters["sample_rows"] == sample.size
    assert row.parameters["seed"] == steps_describe.SEED
    assert set(row.parameters["columns"]) == set(table.data["column"])


# --- Unusual rows, drift, charts, capability and words ----------------------------------------


def test_the_unusual_rows_have_a_row_with_the_method_and_who_chose_it(orders: Logged,
                                                                      notes: Logged) -> None:
    for run, method, by in ((orders, "isolation_forest", "toolbox"),
                            (notes, "mahalanobis", "person")):
        [row] = run.of("unusual_rows_marked")
        table = run.published(steps_explore.UNUSUAL_ROWS_ID)
        assert (row.by, row.evidence) == (by, table.id)
        assert row.parameters["method"] == method
        assert row.parameters["rows_scored"] == table.n
        assert row.parameters["rows_marked"] == len(table.data)
        assert row.parameters["columns"]


def test_drift_has_a_row_only_where_every_part_was_read(orders: Logged, notes: Logged) -> None:
    assert orders.of("columns_described") and not orders.of("drift_compared")
    [row] = notes.of("drift_compared")
    assert row.evidence == steps_explore.PSI_PARTS_ID
    assert row.parameters["date_column"] == "order_date"
    assert row.parameters["parts"] == list(clean_dataset.PARTS)
    assert row.parameters["seed"] == steps_explore.SEED
    assert row.parameters["confidence"] == LEVEL
    by_part = notes.published(steps_explore.PSI_PARTS_ID).data
    assert set(row.parameters["columns"]) == set(by_part["predictor"])


def test_each_weekly_chart_has_a_row_with_the_chart_chosen(described: Logged) -> None:
    charts = {artifact.id: artifact for artifact in described.results["weekly_charts"].artifacts
              if artifact.id.startswith("table:control-chart")}
    rows = {row.evidence: row for row in described.of("column_charted")}
    assert set(rows) == set(charts) and charts
    for chart_id, row in rows.items():
        assert chart_id == artifact_id_of("table:control-chart", row.column)
        assert row.parameters["chart"] == "i_mr"
        assert "individuals and moving range chart" in charts[chart_id].caption.lower()
        assert "i_mr" not in charts[chart_id].caption
        assert row.parameters["date_column"] == "order_date"
        # The reason is of this column: how many of its own weeks the other limits would leave.
        weeks = len(charts[chart_id].data)
        assert f"{row.parameters['outside_within_limits']} of its {weeks} weeks" in row.reason


@pytest.mark.parametrize(("name", "column", "limits"), [
    ("orders", "minutes", (14, 26, 20)), ("notes", "fill_time", (7, 13, None))])
def test_a_capability_asked_for_has_a_row_that_is_the_person_s(
        name: str, column: str, limits: tuple[float, float, float | None],
        request: pytest.FixtureRequest) -> None:
    run = request.getfixturevalue(name)
    [row] = run.of("capability_read")
    table = run.published(artifact_id_of(steps_describe.CAPABILITY_ID, column))
    held = row.parameters
    assert (row.by, row.column, row.evidence) == ("person", column, table.id)
    assert (held["lower"], held["upper"], held["target"]) == limits
    assert (held["date_column"], held["confidence"]) == ("order_date", LEVEL)
    assert held["rows_read"] == table.n
    assert held["readings"] == [
        {"measure": each["measure"], "method": each["method"]}
        | {number: as_logged(each[number]) for number in ("estimate", "low", "high")}
        for each in table.data.to_dict("records")]


def test_the_top_terms_have_a_row_that_holds_no_word_of_the_text(notes: Logged) -> None:
    rows = {row.parameters["grouping_column"]: row for row in notes.of("top_terms_found")}
    assert set(rows) == {"site", "shift"}
    for grouping, row in rows.items():
        table = notes.published(artifact_id_of(steps_describe.TOP_TERMS_ID,
                                               f"notes-by-{grouping}"))
        assert (row.column, row.evidence) == ("notes", table.id)
        assert row.parameters["terms"] == len(table.data)
        assert row.parameters["rows_read"] == table.n
        assert row.parameters["confidence"] == LEVEL
    text = " ".join(f"{row.reason} {row.parameters}" for row in notes.rows)
    for word in (EMAIL, RARE_TERM, *" ".join(TEXT_BY_SITE.values()).split()):
        assert re.search(rf"\b{re.escape(word)}\b", text) is None, word


# --- The whole log ----------------------------------------------------------------------------


def test_the_dictionary_explains_every_parameter(described: Logged) -> None:
    assert described.of("columns_described")
    assert run_log_checks.unexplained_parameters(described.rows) == set()


def test_a_step_that_runs_again_replaces_each_choice_s_own_row(orders: Logged) -> None:
    steps = {row.step for row in orders.rows}
    assert {"distributions", "associations", "weekly_charts"} <= steps
    for step in steps:
        rows = [row for row in orders.rows if row.step == step]
        assert run_log_checks.rows_that_replace_another(rows) == [], step


def test_the_page_tells_each_row_from_every_other(orders: Logged) -> None:
    assert orders.of("headline_chosen")
    alike = run_log_checks.rows_alike_on_the_page(orders.rows, "describe",
                                                  orders.run_folder.parent)
    assert alike.empty, alike


def test_the_log_holds_no_row_of_the_data(orders: Logged) -> None:
    assert orders.of("columns_described")
    text = (orders.run_folder / "packet" / "run-log.csv").read_text(encoding="utf-8")
    assert re.search(r"\b[oc]\d{2,4}\b", text) is None, "an order's or a customer's id"
    assert re.search(r"\b\d{4}-\d{2}-\d{2}\b", text) is None, "a date"
    # A column of the data would be as long as the Training rows, of hundreds.
    assert max(len(held) for row in orders.rows for held in lists_in(row.parameters)) < 100


def test_a_row_for_each_measure_and_not_for_each_pair(orders: Logged) -> None:
    """The pairs grow with the square of the columns, so one row holds how they were ranked."""
    assert len(orders.of("distribution_chosen")) == len(MEASURES) + 1
    pairs = orders.of("pairs_ranked")
    assert len(pairs) == 1 and pairs[0].parameters["pairs"] > len(orders.rows)
    assert len(orders.of("headline_chosen")) <= 5


# --- The cost of the rows ---------------------------------------------------------------------


def _logged_at(columns: int) -> Callable[[], list[LogRow]]:
    """The job that logs describe's rows for `columns` measures, from results made beforehand:
    each one's distribution and chart, every pair of them, and what overlaps."""
    rng = np.random.default_rng(7)
    names = [f"x{number}" for number in range(columns)]
    values = pd.Series(rng.lognormal(3, 0.5, 400))
    fits = suite_distributions.fits_of(values.to_numpy(), "numeric", steps_describe.SEED)
    dates = pd.Series(np.datetime64("2024-01-01") + np.arange(400))
    chart = suite_control_charts.weekly_chart_of(values, dates, [])
    pairs = pd.DataFrame(itertools.combinations(names, 2), columns=["first", "second"])
    estimates = np.sort(rng.random(len(pairs)))[::-1]
    pairs = pairs.assign(measure="Pearson r", estimate=estimates, low=estimates - 0.1,
                         high=estimates + 0.1, n=400, note="")

    def job() -> list[LogRow]:
        log: list[LogRow] = []
        log_columns_described(log, CLEAN, ["training"], 400, dict.fromkeys(names, "numeric"),
                              "table:a")
        for name in names:
            log_distribution(log, name, fits, steps_describe.SEED, "table:fits")
            log_chart(log, CLEAN, name, chart, "order_date", "table:chart")
        log_pairs(log, pairs, {}, with_intervals=30, interval_rows=400, level=LEVEL,
                  seed=steps_describe.SEED, evidence=steps_describe.ASSOCIATIONS_ID)
        log_headlines(log, steps_describe._headline_pairs(pairs, []), LEVEL,
                      steps_describe.ASSOCIATIONS_ID)
        log_overlap(log, names, {}, [names], 400, steps_describe.VIF_ID)
        return log
    return job


def test_the_rows_for_twice_the_columns_are_two_more_a_column() -> None:
    """One for a column's distribution and one for its chart; the pairs share theirs."""
    assert len(_logged_at(80)()) - len(_logged_at(40)()) == 2 * 40


@pytest.mark.scaling
def test_logging_describe_takes_as_long_again_for_twice_the_columns() -> None:
    scaling.check_time_scales(_logged_at, (40, 80), turns=20)
