"""prepare's steps, `eda_helper/steps_prepare.py` (build ticket 40), run through the runner
(ticket 37) as a person runs them: `go`, then `accept_all` or `decide`, then `go` again, until
the Clean dataset is exported.

Most tests read one prepare run of the example Study (`eh.example_study`), made once for the
file; a test that changes a Decision works on a copy of it. The rest make small synthetic Raw
data of their own. prepare's Report is ticket 44's, so each run here writes a stub Report in
its place.

Each Workflow's finished run is held here to its steps' stated cost, one test over the steps
modules `tools/test_registry.py` lists: here, beside prepare's run, the costliest of them, so
only the others' are run again on this file's worker.
"""

from __future__ import annotations

import contextlib
import csv
import dataclasses
import io
import json
import re
import shutil
import tracemalloc
from collections.abc import Callable, Iterator
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats

import eda_helper as eh
import report_checks
from eda_helper import (
    clean_dataset,
    column_types,
    features,
    read,
    run_file,
    run_plan,
    steps_prepare,
    suite_transforms,
    workflows,
    wording,
)
from eda_helper.artifacts import artifact_id_of
from eda_helper.cache import read_cache_statistics
from eda_helper.clean_dataset import open_clean_dataset
from eda_helper.column_types import column_profiles
from eda_helper.run_log.lineage import lineage_of, raw_columns_of, read_lineage
from eda_helper.records import (
    ChangeRecord,
    DerivedSetToWrite,
    Proposal,
    StepInputs,
    StepResult,
)
from eda_helper.notebooks import notebook_text
from eda_helper.refusals import Refused
from eda_helper.run import Run
from eda_helper.text import number_text
from eda_helper.workflows import Step, Workflow

import scaling
import test_registry
from replayed_visits import decided
from test_run_summary import recorded_lines, stated_work_not_counted
from test_steps_effects import finished as effects_finished  # noqa: F401 (a fixture)
from test_suite_transforms import fails_to_bracket

# The example's Raw data columns, as orders.zip holds them.
ORDERS_COLUMNS = ["order_id", "order_date", "billing_date", "site", "channel", "priority",
                  "supplier", "items", "distance_km", "travel_minutes", "fuel_cost",
                  "order_value", "late", "currency"]
BILLING_DATE_DECISION = {"type": "date", "format": "%d/%m/%Y"}
BILLING_DATE_REASON = "Billing is on the first of each month, so the day comes first."
SPLIT_REASON = "A few small suppliers fall below the floors; close enough for a first look."
FUEL_PER_KM = {"name": "fuel_cost_per_km", "operation": "ratio",
               "columns": ["fuel_cost", "distance_km"], "notes": ""}
# Each Decision step's stop line, in order.
STOPS = ["Step 3 of 8: Propose each column's type: the run waits here",
         "Step 4 of 8: Propose a \"was missing\" column",
         "Step 6 of 8: Show each number column's shape",
         "Step 7 of 8: Propose the Split"]


@contextlib.contextmanager
def stub_report_in_place() -> Iterator[None]:
    """prepare's Workflow with the stub Report, for as long as the block runs."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(workflows.WORKFLOWS, "prepare",
                      dataclasses.replace(workflows.PREPARE,
                                          report=report_checks.stub_report, topics=()))
        yield


def printed_by(call: Callable[[], None]) -> str:
    """What `call` prints."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        call()
    return printed.getvalue()


def edit_run_file(run_folder: Path, change: Callable[[dict[str, object]], None]) -> None:
    """Change the run's Run file by hand, as a text editor would."""
    content = run_file.read_run_file(run_folder / "run.json")
    change(content)
    run_file.write_run_file(content, run_folder / "run.json")


def read_content(run_folder: Path) -> dict[str, object]:
    """The run's Run file."""
    return run_file.read_run_file(run_folder / "run.json")


def proposal_ids(run_folder: Path, step: str | None = None) -> list[str]:
    """The ids of the run's Proposals, in order, of `step` alone where it is named."""
    return [proposal["id"] for proposal in read_content(run_folder)["proposals"]
            if step is None or proposal["step"] == step]


def go_to_the_end(run: Run, decide: Callable[[Run], None] | None = None) -> list[str]:
    """Call `go`, and after each stop `accept_all` (and `decide`, where given), until the run
    is done; return what each `go` printed."""
    printed = []
    for _ in range(8):
        printed.append(printed_by(run.go))
        if "The run is done" in printed[-1]:
            return printed
        printed_by(run.accept_all)
        if decide is not None:
            printed_by(lambda: decide(run))
    raise AssertionError("The run never finished:\n" + "\n".join(printed))


def decide_billing_date(run: Run) -> None:
    """The example's Proposals that warn: billing_date reads both day first and month first,
    so the person chooses; and the Split, whose strata by supplier miss the floors, which
    the person accepts with a reason (0.2 ticket 19 Q3)."""
    decisions = read_content(run._folder)["decisions"]
    if "type:billing_date" not in decisions:
        run.decide("type:billing_date", BILLING_DATE_DECISION, reason=BILLING_DATE_REASON)
    if "split" in proposal_ids(run._folder) and "split" not in decisions:
        run.decide("split", "accept", reason=SPLIT_REASON)


@dataclasses.dataclass
class Finished:
    """The example Study's prepare run, run to its end: its Study's and run's folders, what
    each `go` printed, and the columns each call of the Split was given."""

    study_folder: Path
    run_folder: Path
    printed: list[str]
    split_reads: list[list[str]]


@pytest.fixture(scope="module")
def finished(tmp_path_factory: pytest.TempPathFactory) -> Finished:
    folder = tmp_path_factory.mktemp("example") / "study"
    study = eh.example_study(folder)
    run = study.new_run("prepare", "first-look")
    run_folder = folder / "run-prepare-first-look-1"

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["raw_data_sources"] = ["orders.zip"]
        content["split"]["date_column"] = "order_date"
        content["combinations"] = [FUEL_PER_KM]
        # prepare reads no Objective: a Target named here is never read before the Split.
        content["objective"]["targets"] = [{"target": "order_value", "predictors": ["items"],
                                            "notes": ""}]

    edit_run_file(run_folder, name_the_data)
    split_reads = []
    real_split_of = steps_prepare.split_of

    def recorded_split_of(columns: dict[str, pd.Series], *args: object,
                          **kwargs: object) -> object:
        split_reads.append(sorted(columns))
        return real_split_of(columns, *args, **kwargs)

    with stub_report_in_place(), pytest.MonkeyPatch.context() as patch:
        patch.setattr(steps_prepare, "split_of", recorded_split_of)
        printed = go_to_the_end(run, decide_billing_date)
    return Finished(study_folder=folder, run_folder=run_folder, printed=printed,
                    split_reads=split_reads)


def copied(finished: Finished, tmp_path: Path) -> tuple[Run, Path]:
    """A copy of the finished example Study, and its prepare run, opened again."""
    folder = tmp_path / "study"
    shutil.copytree(finished.study_folder, folder)
    run = None

    def open_it() -> None:
        nonlocal run
        run = eh.open_study(folder).open_run("first-look")

    printed_by(open_it)
    return run, folder / finished.run_folder.name


def clean_folder_of(study_folder: Path) -> Path:
    """The Study's one Clean dataset."""
    (clean_folder,) = sorted(study_folder.glob("clean-*"))
    return clean_folder


# --- go stops at each Decision, in order, then exports ----------------------------------------


def test_go_stops_at_each_decision_in_order_then_exports(finished: Finished) -> None:
    assert len(finished.printed) == 5
    for printed, stop in zip(finished.printed, STOPS, strict=False):
        assert stop in printed
        assert "The run is done" not in printed
    last = finished.printed[-1]
    assert "Wrote the Clean dataset clean-orders-1" in last
    assert "The run is done" in last
    entry = finished.run_folder / "overview.html"
    assert report_checks.STUB_REPORT in entry.read_text(encoding="utf-8")


def test_the_first_stop_asks_about_every_column_s_type_and_its_missing_marker(
        finished: Finished) -> None:
    ids = proposal_ids(finished.run_folder, "type_proposals")
    assert [f"type:{column}" for column in ORDERS_COLUMNS] == [
        proposal_id for proposal_id in ids if proposal_id.startswith("type:")]
    assert "missing:late" in ids
    assert "billing_date" in finished.printed[0]
    decision = read_content(finished.run_folder)["decisions"]["type:billing_date"]
    assert decision["reason"] == BILLING_DATE_REASON


def test_the_column_step_proposes_drops_was_missing_columns_and_roles(
        finished: Finished) -> None:
    ids = set(proposal_ids(finished.run_folder, "column_proposals"))
    assert {"drop:currency", "unit_key:order_id", "grouping:supplier",
            "top_levels:supplier"} <= ids
    # At least 1% of distance_km's and late's rows are missing once read; few of the others.
    assert {proposal_id for proposal_id in ids if proposal_id.startswith("was_missing:")} == {
        "was_missing:distance_km", "was_missing:late"}


def test_the_ten_most_common_patterns_of_columns_missing_together_are_counted(
        finished: Finished) -> None:
    """Beside the column table's missing counts: the patterns of columns missing together,
    each with its rows, most common first, as the typed columns hold them."""
    text = (finished.run_folder / "packet" / "table" / "missing-patterns.csv").read_text(
        encoding="utf-8")
    table = pd.DataFrame(list(csv.DictReader(io.StringIO(text))))
    assert list(table.columns) == ["columns missing", "rows"]
    listed = dict(zip(table["columns missing"], table["rows"].astype(int), strict=True))
    columns = open_clean_dataset(clean_folder_of(finished.study_folder))
    names = [name for name in ORDERS_COLUMNS if name in columns]
    missing = pd.DataFrame({name: columns[name].isna().to_numpy() for name in names})
    patterns = missing[missing.any(axis=1)].apply(
        lambda row: ", ".join(name for name in names if row[name]), axis=1).value_counts()
    # The example plants missing values in five columns at random, so it has more than ten
    # patterns; ties at the tenth may fall either way.
    assert len(patterns) > 10
    assert len(listed) == 10
    assert list(listed.values()) == sorted(listed.values(), reverse=True)
    for pattern, rows in listed.items():
        assert patterns[pattern] == rows, pattern
    assert patterns.drop(list(listed)).max() <= min(listed.values())
    assert {"distance_km", "late"} <= set(listed)


def test_the_transform_step_proposes_date_predictors_and_combinations_and_no_transform(
        finished: Finished) -> None:
    """0.7 build ticket 06: explore chooses a transform, by how a model then predicts."""
    ids = set(proposal_ids(finished.run_folder, "transform_proposals"))
    assert {"day_of_week:order_date", "days_since_first_date:order_date",
            "day_of_week:billing_date", "combination:fuel_cost_per_km"} <= ids
    assert [proposal_id for proposal_id in ids if proposal_id.startswith("transform:")] == []
    assert not any(proposal_id.endswith(":order_id") for proposal_id in ids)
    lineage, _ = read_lineage(clean_folder_of(finished.study_folder))
    assert [entry.column for entry in lineage
            if str(entry.decision_id).startswith("transform:")] == []


def test_prepare_still_shows_the_shape_of_each_number_column(finished: Finished) -> None:
    text = (finished.run_folder / "packet" / "table" / "power-transforms.csv").read_text(
        encoding="utf-8")
    shapes = {row["predictor"]: row for row in csv.DictReader(io.StringIO(text))}
    assert {"distance_km", "travel_minutes", "fuel_cost", "order_value"} <= set(shapes)
    assert float(shapes["order_value"]["skew"]) > 1
    assert 0 < float(shapes["order_value"]["qq_correlation"]) < 1


@pytest.mark.parametrize("page", ["notebook", "guide"])
def test_prepare_s_pages_say_that_linear_models_ask_for_normal_errors(page: str) -> None:
    """Why prepare proposes no transform: the errors are asked to be normal, not a column."""
    if page == "notebook":
        cells = json.loads(notebook_text("prepare", "run-prepare-first-look-1", "study"))
        text = " ".join("".join(cell["source"]) for cell in cells["cells"])
    else:
        text = (Path(__file__).parents[2] / "docs" / "guide" /
                "skew-and-qq-correlation.md").read_text(encoding="utf-8")
    sentences = re.split(r"(?<=[.:;])\s", " ".join(text.lower().split()))
    assert [sentence for sentence in sentences
            if "linear model" in sentence and "normal" in sentence and "error" in sentence
            and "predictor" in sentence]


def test_the_transform_step_bins_every_number_and_date_column_for_its_histogram(
        finished: Finished) -> None:
    """Ticket 40, build 44: prepare's Report draws each number's and date's whole
    distribution from these bins."""
    text = (finished.run_folder / "packet" / "table" / "histograms.csv").read_text(
        encoding="utf-8")
    bins = pd.DataFrame(list(csv.DictReader(io.StringIO(text))))
    assert list(bins.columns) == ["column", "measured as", "bin start", "bin end", "rows",
                                  "bins"]
    bins = bins.astype({"bin start": float, "bin end": float, "rows": int})
    assert set(bins["column"]) == {"order_date", "billing_date", "items", "distance_km",
                                   "travel_minutes", "fuel_cost", "order_value"}
    columns = open_clean_dataset(clean_folder_of(finished.study_folder))
    for name, rows in bins.groupby("column", sort=False):
        assert rows["rows"].sum() == columns[name].notna().sum(), name
        assert (rows["bin end"] > rows["bin start"]).all(), name
        assert rows["bin start"].iloc[1:].tolist() == rows["bin end"].iloc[:-1].tolist()
    order_dates = bins[bins["column"] == "order_date"]
    first = columns["order_date"].min()
    assert set(order_dates["measured as"]) == {f"days since {first:%Y-%m-%d}"}
    assert order_dates["bin start"].iloc[0] == 0.0
    values = bins[bins["column"] == "order_value"]
    assert set(values["measured as"]) == {"order_value"}
    assert values["bin start"].iloc[0] == columns["order_value"].min()


# --- The Clean dataset -----------------------------------------------------------------------


def test_the_clean_dataset_holds_the_kept_columns_the_new_ones_and_the_split(
        finished: Finished) -> None:
    clean_folder = clean_folder_of(finished.study_folder)
    assert clean_folder.name == "clean-orders-1"
    columns = open_clean_dataset(clean_folder)
    assert "currency" not in columns, "a constant column, dropped"
    assert "order_value_log" not in columns, "explore chooses a transform, not prepare"
    assert {"order_date_day_of_week", "order_date_days_since_first",
            "fuel_cost_per_km", "distance_km_was_missing", "late_was_missing",
            "split_left_out", "split_stratum_weight", "part"} <= set(columns)
    assert len(columns["part"]) == 50_183
    assert set(columns["part"].astype(str)) == {"training", "validation", "confirmation"}
    assert str(columns["order_value"].dtype) == "float64"
    assert columns["order_value"].max() > 1000, "$1,234.56 read as 1234.56"
    assert str(columns["billing_date"].dtype).startswith("datetime64")
    assert set(columns["billing_date"].dt.day.dropna()) == {1}, "read day first"
    for name in ("run.json", "lineage.json", "profile.json"):
        assert (clean_folder / name).is_file()


def test_the_split_s_left_out_rows_and_weights_are_kept_beside_its_part(
        finished: Finished) -> None:
    columns = open_clean_dataset(clean_folder_of(finished.study_folder))
    left_out = columns["split_left_out"].astype(bool).to_numpy()
    weights = columns["split_stratum_weight"].to_numpy()
    assert 0 < left_out.sum() < len(left_out)
    # Buffer rows lie in the Training part and weigh nothing; every row kept weighs something.
    assert set(columns["part"][left_out].astype(str)) == {"training"}
    assert np.all(weights[left_out] == 0)
    assert np.all(weights[~left_out] > 0)


def test_every_column_s_lineage_runs_back_to_raw_data_columns(finished: Finished) -> None:
    clean_folder = clean_folder_of(finished.study_folder)
    lineage, cleaning_scripts = read_lineage(clean_folder)
    assert cleaning_scripts == []
    for column in open_clean_dataset(clean_folder):
        assert lineage_of(lineage, column), column
        assert set(raw_columns_of(lineage, column)) <= set(ORDERS_COLUMNS), column
    assert raw_columns_of(lineage, "fuel_cost_per_km") == ["distance_km", "fuel_cost"]
    casts = [entry for entry in lineage_of(lineage, "billing_date")
             if entry.decision_id == "type:billing_date"]
    assert len(casts) == 1
    assert not casts[0].accepted_in_bulk
    assert "%d/%m/%Y" in casts[0].reason


def test_an_accepted_missing_marker_is_read_as_missing_not_as_a_failure(
        finished: Finished) -> None:
    (typed_folder,) = finished.study_folder.glob("typed-columns-orders-*")
    statistics = read_cache_statistics(typed_folder)
    assert statistics.failed["late"] == 0
    assert statistics.missing["late"] > 800, "N/A, NULL and empty"
    assert statistics.failed["distance_km"] > 0, "values that don't read are counted"


def test_the_run_plan_of_a_later_run_reads_what_prepare_exported(finished: Finished) -> None:
    content = run_file.starting_run_file("explore")
    content["objective"]["targets"] = [
        {"target": "order_value", "predictors": ["items"], "notes": ""}]
    content["inputs"]["clean_datasets"] = ["clean-orders-1"]
    content["columns"]["grouping_columns"] = ["order_id"]
    inputs = StepInputs(run_file={section: content[section]
                                  for section in ("objective", "inputs", "columns", "effects")},
                        study_folder=finished.study_folder)
    (proposal,) = run_plan.run_plan_result(inputs, "explore").proposals
    assert any("Unit key" in sentence for sentence in proposal.refuse)


# --- The Types form ---------------------------------------------------------------------------


def test_the_types_form_holds_one_row_per_column_and_no_data_rows_beyond_its_examples(
        finished: Finished) -> None:
    form_text = (finished.run_folder / "packet" / "table" / "types-form.csv").read_text(
        encoding="utf-8")
    form = list(csv.DictReader(io.StringIO(form_text)))
    assert list(form[0]) == ["column", "proposed_type", "share_parsed", "rows_checked",
                             "missing_markers", "distinct", "examples", "will get"]
    assert [row["column"] for row in form] == ORDERS_COLUMNS
    profile = json.loads((finished.run_folder / "packet" / "profile" / "columns.json")
                         .read_text(encoding="utf-8"))
    # The example's columns are each checked on every row.
    rows = {str(entry["rows"]) for entry in profile["profiles"]}
    assert len(rows) == 1
    assert {row["rows_checked"] for row in form} == rows
    examples = {entry["column"]: entry["examples"] for entry in profile["profiles"]}
    for row in form:
        shown = row["examples"].split("; ")
        assert len(shown) <= 5
        assert set(shown) <= set(examples[row["column"]])
    late = next(row for row in form if row["column"] == "late")
    assert late["missing_markers"] == "N/A"
    assert late["proposed_type"] == "boolean"


def test_the_types_form_lists_each_columns_catalog_features(finished: Finished) -> None:
    path = finished.run_folder / "packet" / "table" / "types-form.csv"
    form = list(csv.DictReader(io.StringIO(path.read_text(encoding="utf-8"))))
    labels = {"on": "on", "proposed": "proposed by a check", "named": "when named"}
    for row in form:
        listed = row["will get"].lower()
        for feature in features.FEATURE_CATALOG:
            if row["proposed_type"] in feature.column_types:
                assert feature.name in listed, (row["column"], feature.name)
                assert labels[feature.default] in listed, (row["column"], feature.default)



def commented_orders(rows: int = 2_190) -> pd.DataFrame:
    """`small_orders` with `comment`, free text: a few words, most of them spaced, and an
    order number, so nearly every value is its own."""
    raw = small_orders(rows)
    rng = np.random.default_rng(11)
    words = np.array(["parcel arrived damaged", "driver left it at the door",
                      "customer asked to change the delivery window", "box was fine"])
    raw["comment"] = [f"{words[index]} for order {row}"
                      for row, index in enumerate(rng.integers(0, len(words), rows))]
    return raw


def test_the_types_form_lists_a_free_text_columns_text_features(tmp_path: Path) -> None:
    run = new_prepare_run(tmp_path, {"orders.csv": commented_orders()})
    printed_by(run.go)
    path = run._folder / "packet" / "table" / "types-form.csv"
    form = {row["column"]: row for row in csv.DictReader(io.StringIO(
        path.read_text(encoding="utf-8")))}
    comment = form["comment"]
    assert comment["proposed_type"] == "free text"
    listed = comment["will get"].split("; ")
    assert listed == ["characters (on)", "words (on)", "empty or missing (on)",
                      "bag of words (proposed by a check)", "TF-IDF (when named)"]


def test_the_types_form_shows_a_free_text_example_by_its_length_and_first_40_characters(
        tmp_path: Path) -> None:
    raw = commented_orders()
    run = new_prepare_run(tmp_path, {"orders.csv": raw})
    printed_by(run.go)
    path = run._folder / "packet" / "table" / "types-form.csv"
    form = {row["column"]: row for row in csv.DictReader(io.StringIO(
        path.read_text(encoding="utf-8")))}
    shown = form["comment"]["examples"]
    # The profile keeps the first five values seen, each its own here (an order number).
    first = raw["comment"].head(5).to_list()
    assert any(len(value) > 40 for value in first)
    for value in first:
        assert value[:40] in shown, (value, shown)
        assert str(len(value)) in shown, (value, shown)
        assert str(len(value.split())) in shown, (value, shown)
        if len(value) > 40:
            assert value not in shown, (value, shown)
    # Any other column's examples are its raw values, as before.
    assert raw["order_id"].iloc[0] in form["order_id"]["examples"]


def placed_orders(rows: int = 2_190) -> pd.DataFrame:
    """`small_orders` with each order's store, `store_lat` and `store_lon`, one of 12 places,
    written to six decimals."""
    raw = small_orders(rows)
    rng = np.random.default_rng(24)
    lats = np.round(rng.uniform(47.0, 48.0, 12), 6)
    lons = np.round(rng.uniform(-123.0, -121.5, 12), 6)
    store = rng.integers(0, 12, rows)
    raw["store_lat"] = [f"{value:.6f}" for value in lats[store]]
    raw["store_lon"] = [f"{value:.6f}" for value in lons[store]]
    return raw


# Location features: the distance between two named locations is on; a Study's sites give
# the nearest site (proposed) and, with a named radius, the sites within it; the grid cell is
# proposed; clusters run only when named.
LOCATION_FEATURES = ["distance between locations (on)", "nearest site (proposed by a check)",
                     "sites within radius (when named)", "grid cell (proposed by a check)",
                     "location clusters (when named)"]


def test_the_types_form_lists_a_coordinates_location_features(tmp_path: Path) -> None:
    run = new_prepare_run(tmp_path, {"orders.csv": placed_orders()})
    printed_by(run.go)
    path = run._folder / "packet" / "table" / "types-form.csv"
    form = {row["column"]: row for row in csv.DictReader(io.StringIO(
        path.read_text(encoding="utf-8")))}
    for column, kind in (("store_lat", "latitude"), ("store_lon", "longitude")):
        assert form[column]["proposed_type"] == kind
        assert form[column]["will get"].split("; ") == LOCATION_FEATURES, column


def test_an_accepted_coordinate_type_is_kept_as_a_number_in_the_clean_dataset(
        tmp_path: Path) -> None:
    raw = placed_orders()
    run = new_prepare_run(tmp_path, {"orders.csv": raw})
    printed_by(run.go)
    for column in ("store_lat", "store_lon"):
        printed_by(lambda column=column: run.decide(f"type:{column}", "accept",
                                                    reason="The stores' places, in degrees."))
    with stub_report_in_place():
        go_to_the_end(run)
    columns = open_clean_dataset(clean_folder_of(tmp_path / "study"))
    for column in ("store_lat", "store_lon"):
        assert columns[column].dtype == np.float64, column
        assert np.allclose(np.sort(columns[column].to_numpy()),
                           np.sort(raw[column].astype(float).to_numpy()))

# --- Nothing reads a Target before the Split; re-running redoes only what changed -------------


def test_the_split_reads_only_the_columns_it_names_never_a_target(finished: Finished) -> None:
    assert finished.split_reads
    for split_read in finished.split_reads:
        # The date, the Unit key and the strata (the accepted Grouping column) alone.
        assert split_read == ["order_date", "order_id", "supplier"]
    assert all("objective" not in step.reads for step in workflows.PREPARE.steps)


def test_changing_one_decision_redoes_only_the_steps_after_it(finished: Finished,
                                                             tmp_path: Path) -> None:
    run, run_folder = copied(finished, tmp_path)
    printed_by(lambda: run.decide("type:items", "numeric"))
    with stub_report_in_place():
        printed = printed_by(run.go)
    lines = printed.splitlines()
    for number in (1, 2, 3):
        line = next(line for line in lines if line.startswith(f"Step {number} of 8: "))
        assert line.endswith("done before, kept from its Checkpoint."), line
    step_four = next(line for line in lines if line.startswith("Step 4 of 8: "))
    assert not step_four.endswith("kept from its Checkpoint.")
    assert "Read every column as its decided type" in printed
    assert read_content(run_folder)["decisions"]["type:items"]["new_value"] == "numeric"


def test_a_run_with_nothing_changed_redoes_nothing_and_writes_no_new_version(
        finished: Finished, tmp_path: Path) -> None:
    run, _ = copied(finished, tmp_path)
    with stub_report_in_place():
        printed = printed_by(run.go)
    assert printed.count("kept from its Checkpoint.") == 8
    assert [path.name for path in (tmp_path / "study").glob("clean-*")] == ["clean-orders-1"]


# --- Decisions that change a Proposal, and refusals ------------------------------------------


def test_a_date_whose_format_is_not_chosen_is_refused_with_the_call_that_chooses_it(
        tmp_path: Path) -> None:
    raw = pd.DataFrame({"billed": [f"{day:02d}/03/2024" for day in range(1, 13)] * 7,
                        "amount": [str(value) for value in range(84)]}, dtype=object)
    run = new_prepare_run(tmp_path, {"bills.csv": raw})
    assert "type:billed" in printed_by(run.go)
    printed_by(lambda: run.decide("type:billed", "accept", reason="Day first, I think."))
    printed_by(run.accept_all)
    with pytest.raises(Refused, match="reads both day first and month first") as refused:
        printed_by(run.go)
    assert 'run.decide("type:billed", {"type": "date", "format": "%d/%m/%Y"}' in str(
        refused.value)


def test_a_rejected_type_leaves_the_column_as_written_text(tmp_path: Path) -> None:
    run = new_prepare_run(tmp_path, {"orders.csv": small_orders()})
    printed_by(run.go)
    printed_by(lambda: run.decide("type:staff", "reject", reason="Kept as written."))
    with stub_report_in_place():
        go_to_the_end(run)
    clean_folder = clean_folder_of(tmp_path / "study")
    columns = open_clean_dataset(clean_folder)
    assert isinstance(columns["staff"].dtype, pd.CategoricalDtype)
    lineage, _ = read_lineage(clean_folder)
    (entry,) = lineage_of(lineage, "staff")
    assert entry.left_as_it_was
    assert entry.reason == "Kept as written."


# --- A transform added by hand ----------------------------------------------------------------


def run_with_transforms(folder: Path, transforms: dict[str, dict[str, object]]) -> Run:
    """A prepare run of `small_orders`, whose Run file already holds a Decision on the
    transform of each column of `transforms`, with the fields given: how a person adds one,
    since prepare proposes none."""
    run = new_prepare_run(folder, {"orders.csv": small_orders()})
    edit_run_file(run._folder, lambda content: content["decisions"].update({
        f"transform:{name}": decided("change") | fields
        for name, fields in transforms.items()}))
    return run


def test_a_transform_a_person_adds_in_the_run_file_is_made(tmp_path: Path) -> None:
    """`staff` isn't skewed, so no version proposed one for it."""
    run = run_with_transforms(tmp_path, {
        "revenue": {"new_value": 0.5},
        "staff": {"new_value": {"transform": "yeo_johnson", "lambda": 0.5}}})
    with stub_report_in_place():
        go_to_the_end(run)
    clean_folder = clean_folder_of(tmp_path / "study")
    columns = open_clean_dataset(clean_folder)
    revenue = columns["revenue"].to_numpy(dtype=float)
    np.testing.assert_allclose(columns["revenue_sqrt"], np.sqrt(revenue))
    staff = columns["staff"].to_numpy(dtype=float, na_value=np.nan)
    # A missing value stays missing, and is no 0.
    assert np.isnan(staff).any()
    np.testing.assert_allclose(columns["staff_yeo_johnson"], 2 * (np.sqrt(staff + 1) - 1))
    lineage, _ = read_lineage(clean_folder)
    for name, column in (("revenue", "revenue_sqrt"), ("staff", "staff_yeo_johnson")):
        (entry,) = [entry for entry in lineage_of(lineage, column) if entry.column == column]
        assert entry.decision_id == f"transform:{name}"
        assert raw_columns_of(lineage, column) == [name]
    # Nothing beside the two the person asked for.
    assert {name.partition(":")[2] for name in proposal_ids(run._folder)
            if name.startswith("transform:")} <= {"revenue", "staff"}


def test_a_run_file_from_before_0_7_that_accepted_a_transform_still_makes_it(tmp_path: Path
                                                                              ) -> None:
    run = run_with_transforms(tmp_path, {"revenue": {"answer": "accept"}})
    with stub_report_in_place():
        go_to_the_end(run)
    columns = open_clean_dataset(clean_folder_of(tmp_path / "study"))
    np.testing.assert_allclose(columns["revenue_log"],
                               np.log(columns["revenue"].to_numpy(dtype=float)))


def test_a_transform_no_power_was_fitted_for_needs_a_lambda_of_the_person_s(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(suite_transforms.stats, "boxcox", fails_to_bracket)
    run = run_with_transforms(tmp_path, {"revenue": {"answer": "accept"}})
    with stub_report_in_place():
        with pytest.raises(Refused, match="No power was fitted to revenue"):
            go_to_the_end(run)
        run.decide("transform:revenue", 0.5)
        go_to_the_end(run)
    columns = open_clean_dataset(clean_folder_of(tmp_path / "study"))
    np.testing.assert_allclose(columns["revenue_sqrt"],
                               np.sqrt(columns["revenue"].to_numpy(dtype=float)))


def test_a_transform_of_a_column_that_isn_t_there_is_refused(tmp_path: Path) -> None:
    run = run_with_transforms(tmp_path, {"revenu": {"new_value": 0.0}})
    with stub_report_in_place(), pytest.raises(Refused, match="revenu\\b"):
        go_to_the_end(run)


def test_a_rejected_split_is_refused_at_the_export(tmp_path: Path) -> None:
    run = new_prepare_run(tmp_path, {"orders.csv": small_orders()})

    def reject_the_split(run: Run) -> None:
        if "split" in proposal_ids(run._folder):
            run.decide("split", "reject", reason="Not this one.")

    with pytest.raises(Refused, match="The Split was rejected"):
        go_to_the_end(run, reject_the_split)
    assert not list((tmp_path / "study").glob("clean-*"))


def test_a_split_that_misses_its_balance_rule_waits_for_a_decision_with_a_reason(
        tmp_path: Path) -> None:
    # 0.2 ticket 19 Q3: a Split that fails its own check carries a warning, so accept_all
    # leaves it open, and its Decision needs the person's reason.
    run = new_prepare_run(tmp_path, {"orders.csv": small_orders()})
    # Each part of 2,190 rows can't hold 500 rows of a stratum that holds 500 in all.
    edit_run_file(run._folder, lambda content: content["split"].update(
        floors={"rows": 500, "units": 5}, rebalance={**content["split"]["rebalance"],
                                                      "max_draws": 2}))
    printed = ""
    for _ in range(5):
        printed = printed_by(run.go)
        if "Step 7 of 8: Propose the Split" in printed:
            break
        printed_by(run.accept_all)
    (split,) = [proposal for proposal in read_content(run._folder)["proposals"]
                if proposal["id"] == "split"]
    assert any("balance rule" in sentence for sentence in split["warn"])
    took = printed_by(run.accept_all)
    assert "split" not in read_content(run._folder)["decisions"]
    assert "- split: " in took
    assert "carries a warning or a refusal" in took
    with pytest.raises(Refused, match="needs a reason"):
        run.decide("split", "accept")
    printed_by(lambda: run.decide("split", "accept", reason="Close enough for a first look."))
    assert read_content(run._folder)["decisions"]["split"]["answer"] == "accept"


def test_a_split_on_no_column_is_refused_at_the_split_step(tmp_path: Path) -> None:
    run = new_prepare_run(tmp_path, {"orders.csv": small_orders().drop(columns=["order_date"])})

    def reject_the_unit_key(run: Run) -> None:
        decision = read_content(run._folder)["decisions"].get("unit_key:order_id")
        if decision is not None and decision["answer"] != "reject":
            run.decide("unit_key:order_id", "reject", reason="Each row stands alone.")

    # No date, no Unit key and no stratum: so no column for the Split's columns and `part`
    # to trace their Lineage to, and the Split itself refuses (build 12).
    with pytest.raises(Refused, match="The Split names no column at all"):
        go_to_the_end(run, reject_the_unit_key)
    assert not list((tmp_path / "study").glob("clean-*"))


def test_a_run_that_names_no_raw_data_is_refused(tmp_path: Path) -> None:
    study = eh.new_study(tmp_path / "study")
    run = None

    def start() -> None:
        nonlocal run
        run = study.new_run("prepare", "nothing")

    printed_by(start)
    with pytest.raises(Refused, match="names no Raw data source"):
        printed_by(run.go)


def test_sources_with_different_columns_are_refused_before_any_type_is_proposed(
        tmp_path: Path) -> None:
    orders = small_orders()
    run = new_prepare_run(tmp_path, {"orders-a.csv": orders,
                                     "orders-b.csv": orders.drop(columns=["staff"])})
    with pytest.raises(Refused, match="must have the same columns"):
        printed_by(run.go)
    assert proposal_ids(run._folder) == []


# --- Cleaning scripts and Batch folders ------------------------------------------------------


CLEANING_SCRIPT = '''"""Marks the site's region, and reads "N/A" in late as missing."""

import pandas as pd


def clean(chunk: pd.DataFrame) -> pd.DataFrame:
    chunk["region"] = chunk["site"].str.upper()
    chunk["late"] = chunk["late"].replace("N/A", None)
    return chunk
'''


def test_a_cleaning_script_runs_before_the_types_and_is_kept_in_the_lineage(
        tmp_path: Path) -> None:
    run = new_prepare_run(tmp_path, {"orders.csv": small_orders()})
    (tmp_path / "study" / "cleaning" / "orders-1.py").write_text(CLEANING_SCRIPT,
                                                                 encoding="utf-8")
    edit_run_file(run._folder, lambda content: content.update(cleaning_scripts=["orders-1.py"]))
    with stub_report_in_place():
        go_to_the_end(run)
    ids = proposal_ids(run._folder)
    assert "missing:late" not in ids
    assert "type:region" in ids
    clean_folder = clean_folder_of(tmp_path / "study")
    lineage, cleaning_scripts = read_lineage(clean_folder)
    (record,) = cleaning_scripts
    assert record.file_name == "orders-1.py"
    assert record.columns_added == ["region"]
    assert record.columns_changed == ["late"]
    assert raw_columns_of(lineage, "region") == sorted(small_orders().columns)
    assert lineage_of(lineage, "late")[0].step == "cleaning_scripts"


def test_batch_folders_are_read_as_batches_into_one_clean_dataset(tmp_path: Path) -> None:
    orders = small_orders()
    study = eh.new_study(tmp_path / "study")
    for folder, rows in (("2024", orders.iloc[:1000]), ("2025", orders.iloc[1000:])):
        (tmp_path / "study" / "raw" / folder).mkdir()
        write_csv(rows, tmp_path / "study" / "raw" / folder / "orders.csv")
    run = None

    def start() -> None:
        nonlocal run
        run = study.new_run("prepare", "batches")

    printed_by(start)
    edit_run_file(run._folder, lambda content: (
        content["inputs"].update(raw_data_sources=["orders.csv"],
                                 batch_folders=["2024", "2025"]),
        content["split"].update(date_column="order_date")))
    with stub_report_in_place():
        printed = go_to_the_end(run)
    assert "2024" in printed[0]
    assert "2025" in printed[0]
    columns = open_clean_dataset(clean_folder_of(tmp_path / "study"))
    assert len(columns["part"]) == len(orders)


# --- A Derived set, for ticket 42 -------------------------------------------------------------


def test_the_runner_writes_a_derived_set_a_step_hands_it(finished: Finished,
                                                         tmp_path: Path) -> None:
    folder = tmp_path / "study"
    shutil.copytree(finished.study_folder, folder)

    def propose_a_week_column(inputs: StepInputs) -> StepResult:
        return StepResult(proposals=[Proposal(
            id="period_column:order_week", step="propose_a_week_column",
            columns=["order_date"], change={"grain": "week"},
            evidence="Each order's week, for later runs.")])

    def write_the_week_column(inputs: StepInputs) -> StepResult:
        dates = open_clean_dataset(folder / "clean-orders-1", ["order_date"])["order_date"]
        inputs.columns["order_week"] = dates.dt.to_period("W").dt.start_time
        record = ChangeRecord(column="order_week", raw_columns=["order_date"],
                              reason="Each order's week.", artifact_id="table:weeks",
                              proposal_id="period_column:order_week")
        return StepResult(change_records=[record], study_items=[DerivedSetToWrite(
            name="periods-weekly-1", clean_dataset="clean-orders-1", columns=["order_week"])])

    steps = (Step(function=propose_a_week_column, title="Propose a week column", reads=(),
                  decision=True),
             Step(function=write_the_week_column, title="Write it", reads=("decisions",)))
    workflow = Workflow(name="periods", start_materials=("a Clean dataset",),
                        end_goal="a stub Report", steps=steps, report=report_checks.stub_report,
                        report_reads=())
    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(workflows.WORKFLOWS, "periods", workflow)
        run = None

        def start() -> None:
            nonlocal run
            run = eh.open_study(folder).new_run("periods", "weeks")

        printed_by(start)
        printed_by(run.go)
        printed_by(run.accept_all)
        printed = printed_by(run.go)
    assert "Wrote the Derived set periods-weekly-1" in printed
    derived = open_clean_dataset(folder / "periods-weekly-1")
    assert len(derived["order_week"]) == 50_183
    lineage, _ = read_lineage(folder / "periods-weekly-1")
    assert lineage_of(lineage, "order_week")[-1].decision_id == "period_column:order_week"
    # 0.2 ticket 19 Q17: it keeps a copy of the Run file that made it, as a Clean dataset
    # does, so the Study's overview traces it to its run.
    run_texts = [path.read_bytes() for path in [run._folder / "run.json",
                                                *(run._folder / "history").glob("*.json")]]
    assert (folder / "periods-weekly-1" / "run.json").read_bytes() in run_texts


def test_an_export_deletes_the_typed_columns_it_supersedes(tmp_path: Path) -> None:
    # 0.2 ticket 19 Q21: typed columns of the same data read before, under other Decisions,
    # are deleted once the Clean dataset is exported; another dataset's are kept.
    run = new_prepare_run(tmp_path, {"orders.csv": small_orders()})
    study_folder = tmp_path / "study"
    for stale in ("typed-columns-orders-0123456789ab", "typed-columns-staffing-0123456789ab",
                  "typed-columns-orders-eu-0123456789ab"):
        (study_folder / stale).mkdir()
        (study_folder / stale / "columns.json").write_text("{}", encoding="utf-8")
    with stub_report_in_place():
        printed = go_to_the_end(run)
    kept = sorted(path.name for path in study_folder.glob("typed-columns-*"))
    assert "typed-columns-orders-0123456789ab" not in kept
    assert "typed-columns-staffing-0123456789ab" in kept
    assert "typed-columns-orders-eu-0123456789ab" in kept
    assert len([name for name in kept if name.startswith("typed-columns-orders-")]) == 2
    assert "Deleted typed-columns-orders-0123456789ab" in printed[-1]


# --- Each step's stated work ------------------------------------------------------------------


# Each Workflow's finished run, by its steps module in test_registry.WORKFLOW_STEPS, as the
# fixture that runs it. A Workflow's steps join the test below by being registered there and
# their run named here; the other Workflows' steps are held to their stated cost in their own
# files. effects' Units, cross-product table's columns, graphs' Nodes and independences, and
# effects models fit are each the step's own counts.
FINISHED_RUNS = {"steps_prepare": "finished", "steps_effects": "effects_finished"}
# The other Workflows' steps: explore's, periods' and describe's are held to their stated cost
# in their own test_steps_<workflow>.py; experiment's and forecast's are held to it nowhere yet.
STEPS_NOT_HELD_HERE = ("steps_explore", "steps_periods", "steps_describe", "steps_experiment",
                       "steps_forecast")


def runs_in(modules: tuple[str, ...]) -> list[str]:
    """Those of the steps modules `modules` whose finished run is named here."""
    return [module for module in modules if module in FINISHED_RUNS]


def test_each_registered_workflow_s_steps_are_named_here_or_as_not_held_here() -> None:
    held = {*FINISHED_RUNS, *STEPS_NOT_HELD_HERE}
    assert sorted(set(test_registry.WORKFLOW_STEPS) - held) == []


@pytest.mark.parametrize("module", runs_in(test_registry.WORKFLOW_STEPS))
def test_each_workflow_s_step_leaves_no_size_of_its_stated_cost_not_known(
        module: str, request: pytest.FixtureRequest) -> None:
    finished = request.getfixturevalue(FINISHED_RUNS[module])
    assert stated_work_not_counted(finished.run_folder) == []


def test_each_prepare_step_counts_the_rows_and_columns_it_read_never_0(
        finished: Finished) -> None:
    # prepare reads Raw data, which no Clean dataset the Run file names holds yet, so each step
    # gives the rows and columns it read itself.
    lines = recorded_lines(finished.run_folder)
    assert lines
    for line in lines:
        assert line["rows"] > 0 and line["columns"] > 0, line["big_o"]
        assert "p_m = 0" not in line["big_o"], line["big_o"]
    profile = next(line for line in lines if line["step"] == "raw_data_profile")
    assert profile["columns"] == len(ORDERS_COLUMNS)


# --- Wording and memory -----------------------------------------------------------------------


def test_every_proposal_and_print_passes_the_banned_wording_check(finished: Finished) -> None:
    texts = list(finished.printed)
    for proposal in read_content(finished.run_folder)["proposals"]:
        texts += [proposal["evidence"], *proposal["warn"], *proposal["refuse"]]
    for text in texts:
        assert wording.banned_phrases_in(text, is_effects=False,
                                         inside_conditional=False) == [], text


# The steps that read whole typed columns, not chunks: a few of them each.
COLUMN_READERS = ("data_quality", "transform_proposals", "split_proposal",
                  "clean_dataset_export")
# The step whose power transforms fit λ with SciPy (`stats.boxcox` with its interval, and
# `stats.yeojohnson_normmax`), whose own working memory grows with the rows and with SciPy's
# version: about 144 bytes a row at SciPy 1.14, 234 at SciPy 1.18.
FITS_WITH_SCIPY = "transform_proposals"


@pytest.mark.scaling
def test_memory_stays_flat_as_the_rows_grow(tmp_path: Path,
                                            monkeypatch: pytest.MonkeyPatch) -> None:
    # Chunks of 2,000 rows, so both sizes are read in many chunks, as a large file is.
    monkeypatch.setattr(read, "MOST_ROWS", 2_000)
    # The larger size runs twice, and each step keeps its smaller peak. A table Python keeps
    # for the whole process (its interned strings' among them) grows now and then, by
    # megabytes at once, in whichever step is running, so in a long-lived test worker a
    # one-time growth can land in one run's step; memory that grows with the rows is in both.
    peaks: dict[int, dict[str, float]] = {}
    for number, rows in enumerate((8_000, 32_000, 32_000)):
        run = new_prepare_run(tmp_path / str(number), {"orders.csv": small_orders(rows)})
        with stub_report_in_place():
            go_to_the_end(run)
        record = json.loads((run._folder / "run-record.json").read_text(encoding="utf-8"))
        measured = {entry["step"]: entry["memory_peak_mib"] for entry in record["step_times"]}
        scaling.keep_smaller_peaks(peaks, rows, measured)
    rows_more = 32_000 - 8_000
    # Measured as the runner measures a step: the most memory Python allocated (tracemalloc).
    scipy_grows = scipy_fit_peak_mib(32_000) - scipy_fit_peak_mib(8_000)
    for step, small in peaks[8_000].items():
        large = peaks[32_000][step]
        if step == FITS_WITH_SCIPY:
            # Its own copies of the few columns it reads, beyond what SciPy's fits take: under
            # 96 bytes (twelve numbers) for each row more.
            assert (large - small - scipy_grows) * 2**20 / rows_more < 96, (
                step, small, large, scipy_grows)
        elif step in COLUMN_READERS:
            # A step that reads whole typed columns grows with them, by a few copies of
            # the few columns it reads: under 256 bytes for each row more.
            grew = scaling.bytes_a_row_more(small, large, rows_more)
            assert grew < scaling.COLUMN_COPIES_BYTES, (step, small, large)
        else:
            # A step that reads chunk by chunk holds a chunk or two, whatever the rows.
            assert large <= 1.5 * small + 1.0, (step, small, large)


def scipy_fit_peak_mib(rows: int) -> float:
    """The most memory, in MiB, SciPy's power-transform fits take on `rows` positive numbers:
    the larger of the Box–Cox λ with its interval and the Yeo–Johnson λ."""
    values = np.random.default_rng(3).lognormal(0.0, 1.0, rows)
    tracemalloc.start()
    stats.boxcox(values, alpha=0.05)
    _, box_cox_peak = tracemalloc.get_traced_memory()
    tracemalloc.reset_peak()
    stats.yeojohnson_normmax(values)
    _, yeo_johnson_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return max(box_cox_peak, yeo_johnson_peak) / 2**20


# --- Small synthetic Raw data -----------------------------------------------------------------


def small_orders(rows: int = 2_190) -> pd.DataFrame:
    """Synthetic orders as Raw data, every value a string: a date over two years, a site, a
    Unit key, a whole number with gaps, a skewed positive measure and a yes/no column with
    "N/A" in it, `rows` of them, seeded."""
    rng = np.random.default_rng(7)
    days = pd.date_range("2024-01-01", "2025-12-31", freq="D")
    dates = days[np.arange(rows) % len(days)]
    staff = rng.poisson(8, rows).astype(str).astype(object)
    staff[rng.random(rows) < 0.03] = ""
    late = np.where(rng.random(rows) < 0.2, "yes", "no").astype(object)
    late[rng.random(rows) < 0.02] = "N/A"
    return pd.DataFrame({
        "order_date": dates.strftime("%Y-%m-%d"),
        "site": rng.choice(["north", "south", "east"], rows),
        "order_id": [f"R{number:06d}" for number in range(rows)],
        "staff": staff,
        "revenue": [f"{value:.2f}" for value in rng.lognormal(4, 0.8, rows)],
        "late": late,
    }, dtype=object)


def write_csv(raw: pd.DataFrame, path: Path) -> None:
    """Write `raw` as one CSV file at `path`, header first."""
    path.write_text(raw.to_csv(index=False, lineterminator="\n"), encoding="utf-8")


def new_prepare_run(tmp_path: Path, sources: dict[str, pd.DataFrame]) -> Run:
    """A prepare run in a new Study whose Raw data is `sources`, each written as a CSV file in
    raw/ under its name, its Split cut on order_date where the data has one."""
    study = eh.new_study(tmp_path / "study")
    for name, raw in sources.items():
        write_csv(raw, tmp_path / "study" / "raw" / name)
    run = None

    def start() -> None:
        nonlocal run
        run = study.new_run("prepare", "small")

    printed_by(start)
    has_dates = all("order_date" in raw.columns for raw in sources.values())

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["raw_data_sources"] = list(sources)
        if has_dates:
            content["split"]["date_column"] = "order_date"

    edit_run_file(run._folder, name_the_data)
    return run


# --- One way per recurring choice -------------------------------------------------------------


def test_a_batch_s_artifact_id_is_artifact_id_of_s() -> None:
    assert steps_prepare._with_batch("test:raw-profile", None) == "test:raw-profile"
    assert steps_prepare._with_batch("test:raw-profile", "2024 Q1") == (
        artifact_id_of("test:raw-profile", "2024 Q1"))
    assert steps_prepare._with_batch("test:raw-profile", "(2024)") == "test:raw-profile-2024"


def test_a_was_missing_proposal_writes_its_counts_and_share_as_every_number_a_person_reads(
        ) -> None:
    values = [None] * 1234 + [str(number % 7) for number in range(12345 - 1234)]
    (profile,) = column_profiles([pd.DataFrame({"weight": values})])
    (proposal,) = steps_prepare._was_missing_proposals(profile, {"type": "numeric"})
    assert proposal.evidence.startswith("1,234 of weight's 12,345 rows (10.0%, 1% or more)")


def test_a_column_checked_on_a_sample_counts_its_missing_rows_among_the_rows_checked(
        monkeypatch: pytest.MonkeyPatch) -> None:
    # A column of more than 500 different values is checked on its first rows holding 2,000
    # values; here every tenth row is empty, so those are its first 2,223 rows.
    monkeypatch.setattr(column_types, "MOST_LEVELS_HELD", 500)
    monkeypatch.setattr(column_types, "SAMPLE_VALUES", 2_000)
    values = [f"{value:.3f}" for value in np.random.default_rng(3).normal(50, 9, 6_000)]
    values[::10] = [""] * 600
    (profile,) = column_profiles([pd.DataFrame({"weight": values}, dtype=object)])
    assert (profile.rows, profile.rows_checked, profile.missing) == (6_000, 2_223, 223)
    (proposal,) = steps_prepare._was_missing_proposals(profile, {"type": "numeric"})
    assert proposal.evidence.startswith(
        "weight has more than 500 distinct values, too many to check one by one, so only its "
        "first 2,223 of 6,000 rows were checked: the rows up to its 2,000th value present, the "
        "top of the data rather than a random sample. The counts that follow are of those "
        "rows; a value in a later row that doesn't read as the type accepted becomes missing, "
        "and the Lineage records how many. 223 of the 2,223 rows checked (10.0%, 1% or "
        "more)")
    summary = steps_prepare._column_summary([profile], {"weight": {"type": "numeric"}})
    assert summary.to_dict("records") == [
        {"column": "weight", "decided_type": "numeric", "rows": 6_000, "rows_checked": 2_223,
         "missing": 223, "missing_share": 0.1003, "distinct": 1_000, "constant": False,
         "identifier": False}]


# --- Data quality rules and duplicates --------------------------------------------------------


# Rows of small_orders() copied onto its end, each an exact duplicate of its row.
COPIED_ROWS = [10, 11, 12]
STAFF_RULE = {"rule": "staff <= 12", "if_failing": "leave_out", "notes": ""}
NEVER_FAILS = {"rule": "0 <= staff", "if_failing": "refuse", "notes": ""}


def staff_over_12(raw: pd.DataFrame) -> np.ndarray:
    """Whether each row's staff is over 12; a row with no staff is never over."""
    return (pd.to_numeric(raw["staff"], errors="coerce") > 12).to_numpy()


def orders_with_copies() -> tuple[pd.DataFrame, pd.DataFrame]:
    """small_orders(), and the same with COPIED_ROWS copied onto its end: rows whose staff
    is 12 or fewer, so no copy fails STAFF_RULE."""
    raw = small_orders()
    assert not staff_over_12(raw.iloc[COPIED_ROWS]).any()
    return raw, pd.concat([raw, raw.iloc[COPIED_ROWS]], ignore_index=True)


def quality_run(tmp_path: Path, raw: pd.DataFrame, rules: list[dict[str, object]]) -> Run:
    """A prepare run of `raw`, split on order_date, with the data quality rules `rules`."""
    run = new_prepare_run(tmp_path, {"orders.csv": raw})
    edit_run_file(run._folder, lambda content: content.update(quality_rules=rules))
    return run


def comparison_export(folder: Path, *, held_out: str = "70.00", partition: bool = True,
                      compare: bool = True, mixed_sources: bool = False,
                      equal_means: bool = False,
                      cohort: tuple[str, ...] = ("first", "second", "third")) -> Path:
    """Raw Training has 600 northern orders. A script and a rule each lose 200."""
    raw = small_orders(2_000).drop(columns=["order_date"])
    raw["cohort"] = np.repeat(cohort, [1_200, 400, 400])
    raw.loc[:599, "site"] = "north"
    raw.loc[600:1199, "site"] = "south"
    raw.loc[:599, "revenue"] = "90.00"
    raw.loc[600:1199, "revenue"] = "10.00"
    raw.loc[1200:, "revenue"] = held_out
    if equal_means:
        raw.loc[:199, "revenue"] = "0.00"
        raw.loc[200:399, "revenue"] = "100.00"
        raw.loc[400:1199, "revenue"] = "50.00"
    raw["staff"] = [""] * 200 + ["18"] * 200 + [str(i % 12 + 1) for i in range(1600)]
    if mixed_sources:
        first = raw.iloc[:600].assign(region="north")
        run = new_prepare_run(folder, {"orders.csv": first, "second.csv": raw.iloc[600:]})
        edit_run_file(run._folder, lambda content: content.update(quality_rules=[STAFF_RULE]))
    else:
        run = quality_run(folder, raw, [STAFF_RULE])
    study = folder / "study"
    script = CLEANING_SCRIPT.replace("return chunk", 'return chunk[chunk["staff"].notna()'
                                     ' & (chunk["staff"] != "")]')
    (study / "cleaning" / "orders-1.py").write_text(script, encoding="utf-8")
    if mixed_sources:
        (study / "cleaning" / "second-1.py").write_text(script, encoding="utf-8")

    def configure(content: dict[str, object]) -> None:
        content["analysis"]["compare_preparation"] = compare
        content["cleaning_scripts"] = ["orders-1.py"]
        if mixed_sources:
            content["cleaning_scripts"].append("second-1.py")
        column = "cohort" if partition else "region"
        parts = cohort if partition else ["NORTH", "SOUTH", "EAST"]
        if "-" in cohort[0]:
            content["split"]["date_column"] = column
        content["split"].update(method="column", partition_column=column,
                                partition_map={"training": [parts[0]], "validation": [parts[1]],
                                               "confirmation": [parts[2]]})

    edit_run_file(run._folder, configure)
    with stub_report_in_place():
        go_to_the_end(run)
    return clean_folder_of(study)


@pytest.mark.scaling
def test_raw_comparison_pass_growth(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Double rows and width independently. The reader holds a chunk across all columns."""
    chunk_rows = 10_000
    monkeypatch.setattr(read, "MOST_ROWS", chunk_rows)
    mapping = {"training": ["north"], "validation": ["south"]}

    def job(rows: int, width: int) -> Callable[[], None]:
        path = tmp_path / f"orders-{rows}-{width}.csv"
        data = pd.DataFrame({f"x{i}": np.arange(rows) % 100 for i in range(width)})
        decided = {name: {"type": "numeric"} for name in data}
        data["site"] = np.tile(["north", "south"], rows // 2)
        decided["site"] = {"type": "categorical"}
        write_csv(data, path)

        def run() -> None:
            raw, reason = steps_prepare._raw_training_pass([[path]], "site", mapping, decided)
            assert reason is None
            assert raw["rows"] == rows // 2
            assert len(raw["columns"]) == width + 1
            assert raw["columns"][f"x{width - 1}"]["range"] == 98

        return run

    scaling.check_time_scales(lambda rows: job(rows, 4), scaling.ROWS)
    scaling.check_peak_flat(lambda rows: job(rows, 4), (40_000, 80_000))
    scaling.check_time_scales(lambda width: job(40_000, width), (8, 16))
    peaks = []
    for width in (8, 16):
        run = job(40_000, width)
        tracemalloc.start()
        try:
            run()
            peaks.append(tracemalloc.get_traced_memory()[1])
        finally:
            tracemalloc.stop()
    print(f"Raw pass peak bytes at 8 and 16 numeric columns: {peaks}")
    assert peaks[1] - peaks[0] < 8 * chunk_rows * scaling.COLUMN_COPIES_BYTES


@pytest.mark.scaling
def test_raw_comparison_export_memory_growth(tmp_path: Path,
                                             monkeypatch: pytest.MonkeyPatch) -> None:
    """Include the extra Raw pass after exclusions in the export's column budget."""
    monkeypatch.setattr(read, "MOST_ROWS", 2_000)

    def by_site(content: dict[str, object]) -> None:
        content["split"].update(method="column", partition_column="site",
                                partition_map={"training": ["north"], "validation": ["south"],
                                               "confirmation": ["east"]})

    peaks: dict[int, dict[str, float]] = {}
    step = "clean_dataset_export"
    for number, rows in enumerate((8_000, 32_000, 32_000)):
        folder = tmp_path / str(number)
        raw = small_orders(rows).drop(columns=["order_date"])
        run = quality_run(folder, raw, [STAFF_RULE])
        edit_run_file(run._folder, by_site)
        with stub_report_in_place():
            go_to_the_end(run)
        evidence = clean_dataset.read_preparation_evidence(clean_folder_of(folder / "study"))
        training = evidence["training"]
        north = raw["site"] == "north"
        assert training["raw"]["rows"] == north.sum()
        assert training["clean"]["rows"] == (north & ~staff_over_12(raw)).sum()
        record = json.loads((run._folder / "run-record.json").read_text(encoding="utf-8"))
        measured = {entry["step"]: entry["memory_peak_mib"] for entry in record["step_times"]}
        scaling.keep_smaller_peaks(peaks, rows, measured)
    small, large = peaks[8_000][step], peaks[32_000][step]
    grew = scaling.bytes_a_row_more(small, large, 32_000 - 8_000)
    assert grew < scaling.COLUMN_COPIES_BYTES, (small, large)


def test_preparation_evidence_distinguishes_equal_means(tmp_path: Path) -> None:
    folder = comparison_export(tmp_path, equal_means=True)
    training = clean_dataset.read_preparation_evidence(folder)["training"]
    before = training["raw"]["columns"]["revenue"]
    after = training["clean"]["columns"]["revenue"]
    assert before["mean"] == after["mean"] == 50
    assert before["range"] == 100
    assert after["range"] == 0


def test_preparation_evidence_omits_partial_raw_columns(tmp_path: Path) -> None:
    folder = comparison_export(tmp_path, mixed_sources=True)
    training = clean_dataset.read_preparation_evidence(folder)["training"]
    assert training["clean"]["columns"]["region"]["present"] == 800
    assert "region" not in training["raw"]["columns"]
    assert training["raw"]["incomplete"]["region"]["covered_rows"] == 600
    assert training["raw"]["columns"]["site"]["present"] == 1_200


def test_preparation_evidence_keeps_the_raw_profile_and_each_loss(tmp_path: Path) -> None:
    folder = comparison_export(tmp_path, compare=False)
    (tmp_path / "study" / "raw" / "orders.csv").unlink()
    evidence = clean_dataset.read_preparation_evidence(folder)
    source, = evidence["sources"]
    assert source["source"] == "orders.csv"
    assert source["rows"] == 2_000
    profiles = {p["column"]: p for p in evidence["raw_profiles"]}
    assert "region" not in profiles
    assert profiles["staff"]["missing"] == 200
    script, = evidence["scripts"]
    assert script["file_name"] == "orders-1.py"
    assert script["rows_out"] == 1_800
    assert evidence["decisions"]["type:staff"]["answer"] == "accept"
    rule, = evidence["quality_rules"]
    assert rule["rule"] == STAFF_RULE["rule"]
    assert rule["excluded"] == 200
    assert evidence["clean_rows"] == 1_600
    assert evidence["parts"] == {"training": 800, "validation": 400, "confirmation": 400}
    assert evidence["training"]["clean"]["rows"] == 800


def test_preparation_evidence_compares_only_training_across_chunk_sizes(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    first = comparison_export(tmp_path / "first")
    monkeypatch.setattr(read, "MOST_ROWS", 1_000)
    changed = comparison_export(tmp_path / "changed", held_out="900.00")
    training = clean_dataset.read_preparation_evidence(first)["training"]
    assert clean_dataset.read_preparation_evidence(changed)["training"] == training
    before, after = training["raw"], training["clean"]
    assert (before["rows"], after["rows"]) == (1_200, 800)
    assert before["columns"]["site"]["shares"]["north"] == pytest.approx(0.5)
    assert after["columns"]["site"]["shares"]["north"] == pytest.approx(0.25)
    assert before["columns"]["revenue"]["mean"] == pytest.approx(50)
    assert after["columns"]["revenue"]["mean"] == pytest.approx(30)
    assert before["columns"]["staff"]["missing"] == 200
    assert after["columns"]["staff"]["missing"] == 0


@pytest.mark.parametrize("cohort", [
    ("1", "2.5", "3"),
    ("2025-01-01 00:00:00", "2025-02-01 00:00:00", "2025-03-01 00:00:00"),
])
def test_preparation_evidence_uses_typed_split_labels(
        tmp_path: Path, cohort: tuple[str, ...]) -> None:
    folder = comparison_export(tmp_path, cohort=cohort)
    training = clean_dataset.read_preparation_evidence(folder)["training"]
    assert training["raw"]["rows"] == 1_200
    assert training["clean"]["rows"] == 800


def test_preparation_evidence_explains_a_split_created_after_raw_rows_were_lost(
        tmp_path: Path) -> None:
    folder = comparison_export(tmp_path, partition=False)
    evidence = clean_dataset.read_preparation_evidence(folder)
    assert evidence["training"]["raw"] is None
    assert "region" in evidence["training"]["reason"]
    assert evidence["clean_rows"] == 1_600


def proposals_of_step(run_folder: Path, step: str) -> dict[str, dict[str, object]]:
    """The run's Proposals made by `step`, by id."""
    return {proposal["id"]: proposal for proposal in read_content(run_folder)["proposals"]
            if proposal["step"] == step}


def test_the_data_quality_step_follows_the_columns_step_and_comes_before_the_transforms(
        ) -> None:
    steps = workflows.PREPARE.steps
    assert [step.function.__name__ for step in steps] == [
        "raw_data_profile", "cleaning_scripts", "type_proposals", "column_proposals",
        "data_quality", "transform_proposals", "split_proposal", "clean_dataset_export"]
    (step,) = [step for step in steps if step.function is steps_prepare.data_quality]
    assert step.decision
    assert "quality_rules" in step.reads and "decisions" in step.reads
    # The step reads the rules, so a change to them reruns it and every step after it, the
    # Report too; the Report needn't read them itself.
    assert "quality_rules" not in workflows.PREPARE.report_reads


def test_duplicates_are_proposed_for_removal_and_failing_rows_left_out_of_the_clean_dataset(
        tmp_path: Path) -> None:
    raw, with_copies = orders_with_copies()
    run = quality_run(tmp_path, with_copies, [STAFF_RULE, NEVER_FAILS])
    go_to_the_end(run)
    proposals = proposals_of_step(run._folder, "data_quality")
    assert list(proposals) == ["duplicate_rows"]
    evidence = proposals["duplicate_rows"]["evidence"]
    assert number_text(len(COPIED_ROWS)) in evidence and "duplicate" in evidence
    # Each copy repeats its row's order_id too, but only as a duplicate row: no Unit key is
    # repeated once the duplicates are counted.
    columns = open_clean_dataset(clean_folder_of(tmp_path / "study"))
    assert len(columns["part"]) == len(raw) - staff_over_12(raw).sum()
    staff = columns["staff"].dropna()
    assert len(staff) > 0 and (staff <= 12).all()
    assert not columns["order_id"].duplicated().any()


def test_a_rejected_duplicates_proposal_keeps_every_copy(tmp_path: Path) -> None:
    raw, with_copies = orders_with_copies()
    run = quality_run(tmp_path, with_copies, [])

    def keep_the_copies(run: Run) -> None:
        decision = read_content(run._folder)["decisions"].get("duplicate_rows")
        if decision is not None and decision["answer"] != "reject":
            run.decide("duplicate_rows", "reject", reason="Each copy is a real repeat order.")

    go_to_the_end(run, keep_the_copies)
    columns = open_clean_dataset(clean_folder_of(tmp_path / "study"))
    assert len(columns["part"]) == len(with_copies)


def test_the_split_keeps_each_kept_copy_in_one_part_with_its_row(tmp_path: Path) -> None:
    # Twenty rows with no Unit key, each copied: drawn row by row, each copy would land in
    # another part than its row about half the time, but for the duplicates kept together.
    raw = small_orders()
    copied = list(range(10, 30))
    raw.loc[copied, "order_id"] = ""
    with_copies = pd.concat([raw, raw.iloc[copied]], ignore_index=True)
    run = quality_run(tmp_path, with_copies, [])
    edit_run_file(run._folder, lambda content: content["split"].update(date_column=None))

    def keep_the_copies(run: Run) -> None:
        content = read_content(run._folder)
        proposed = {proposal["id"] for proposal in content["proposals"]}
        answers = {"duplicate_rows": "reject", "split": "accept"}
        for proposal_id, answer in answers.items():
            decision = content["decisions"].get(proposal_id)
            if proposal_id in proposed and (decision is None or decision["answer"] != answer):
                printed_by(lambda: run.decide(
                    proposal_id, answer,
                    reason="Each copy is a real repeat order, and time doesn't matter here."))

    go_to_the_end(run, keep_the_copies)
    parts = open_clean_dataset(clean_folder_of(tmp_path / "study"))["part"].astype(str)
    copies = np.arange(len(raw), len(with_copies))
    assert len(parts) == len(with_copies)
    assert (parts.to_numpy()[copies] == parts.to_numpy()[np.asarray(copied)]).all()


def test_a_repeated_unit_key_warns_and_waits_for_a_decision_with_a_reason(
        tmp_path: Path) -> None:
    raw = small_orders()
    raw.loc[5, "order_id"] = raw.loc[4, "order_id"]
    run = quality_run(tmp_path, raw, [])
    with pytest.raises(AssertionError, match="never finished"):
        go_to_the_end(run)
    proposal = proposals_of_step(run._folder, "data_quality")["repeated_unit_key:order_id"]
    assert proposal["warn"]
    assert proposal["columns"] == ["order_id"]
    assert "repeated_unit_key:order_id" not in read_content(run._folder)["decisions"]
    printed_by(lambda: run.decide("repeated_unit_key:order_id", "accept",
                                  reason="Two lines of one order; the key is close enough."))
    assert "The run is done" in go_to_the_end(run)[-1]


def test_a_rule_marked_refuse_stops_the_run_naming_the_rule_and_its_failing_rows(
        tmp_path: Path) -> None:
    raw = small_orders()
    failing = int(staff_over_12(raw).sum())
    assert failing > 0
    run = quality_run(tmp_path, raw, [{**STAFF_RULE, "if_failing": "refuse"}])
    with pytest.raises(Refused, match=re.escape('"staff <= 12"')) as refused:
        go_to_the_end(run)
    assert number_text(failing) in str(refused.value)
    assert not list((tmp_path / "study").glob("clean-*"))


def test_a_rule_outside_the_grammar_stops_the_run_naming_it(tmp_path: Path) -> None:
    run = quality_run(tmp_path, small_orders(),
                      [{"rule": "staff + 1 <= 12", "if_failing": "leave_out", "notes": ""}])
    with pytest.raises(Refused, match=re.escape('"staff + 1 <= 12"')):
        go_to_the_end(run)
    assert not list((tmp_path / "study").glob("clean-*"))


def test_a_rule_naming_a_column_the_data_lacks_stops_the_run_naming_both(
        tmp_path: Path) -> None:
    run = quality_run(tmp_path, small_orders(),
                      [{"rule": "0 <= discount <= 1", "if_failing": "leave_out", "notes": ""}])
    with pytest.raises(Refused) as refused:
        go_to_the_end(run)
    assert '"0 <= discount <= 1"' in str(refused.value)
    assert "discount" in str(refused.value).replace('"0 <= discount <= 1"', "")
    assert not list((tmp_path / "study").glob("clean-*"))


def test_changing_a_rule_redoes_only_the_data_quality_step_and_those_after_it(
        finished: Finished, tmp_path: Path) -> None:
    run, run_folder = copied(finished, tmp_path)
    edit_run_file(run_folder, lambda content: content.update(quality_rules=[
        {"rule": "0 <= items", "if_failing": "leave_out", "notes": ""}]))
    with stub_report_in_place():
        printed = printed_by(run.go)
    lines = printed.splitlines()
    for number in (1, 2, 3, 4):
        line = next(line for line in lines if line.startswith(f"Step {number} of 8: "))
        assert line.endswith("done before, kept from its Checkpoint."), line
    step_five = next(line for line in lines if line.startswith("Step 5 of 8: "))
    assert not step_five.endswith("kept from its Checkpoint.")
