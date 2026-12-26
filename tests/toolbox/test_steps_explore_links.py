"""explore where no one Clean dataset holds the Target and every Predictor offered: each linked
dataset's columns are read onto the Target's own rows, as a Derived set (0.6's ticket 17).

The tests run explore through the runner, as a person does, and read what it writes: the Derived
set beside the Clean datasets, the Run file's Proposals, the Data packet and the Report. Most
read one run of a small planted Study (`joined_run`): orders that hold the Target `value`, two
or three bakes of each linked by `order_id`, and a table of sites with no times, said to be
fixed. It runs `analysis.explore` "eda", which writes a Report and fits no model.
"""

from __future__ import annotations

import csv
import dataclasses
import hashlib
import json
import re
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
from eda_helper import (cache, clean_dataset, dashboard, graph, predictions,
                        report_explore_opening, run_file, run_plan, steps_explore_dataset,
                        workflows)
from eda_helper.run_log.lineage import lineage_of, read_lineage
from eda_helper.records import StepInputs, StepResult
from eda_helper.refusals import Refused
from eda_helper.run import Run, step_fingerprints_of

import report_checks
import scaling
from explore_walks import (decide_warned, edit_run_file, fewer_resamples, go_to_the_end,
                           new_run, opened_run, printed_by, read_content, stub_report_in_place)
from test_run_plan import (known_times_of, leakage_check_of, left_out_proposals,
                           prepare_run_file)

ORDERS, BAKES, SITES = "clean-orders-1", "clean-bakes-1", "clean-sites-1"
ROWS_BY_PART = [500, 250, 150]
ORDER_COUNT = sum(ROWS_BY_PART)
SITE_NAMES = ["Bath", "Hull", "Leeds", "Ripon", "Truro", "York"]
# The planted orders that read no bake, by why.
NO_KEY, NO_MATCH, ONLY_LATE = 7, 11, 13
# What every bake not known before its order's outcome says, far from any true reading.
AFTER_THE_OUTCOME = 999.0
HOUR = np.timedelta64(3600, "s")
TIMESTAMP = {"type": "timestamp", "format": "%Y-%m-%d %H:%M:%S"}
NUMBER, CATEGORY, IDENTIFIER = ({"type": name} for name in
                                ("numeric", "categorical", "identifier"))


# --- The planted Study ------------------------------------------------------------------------


def write_clean(study: Path, name: str, table: pd.DataFrame, types: dict[str, dict[str, str]],
                *, unit_key: str | None, date_column: str | None,
                parts: list[int] | None = None) -> None:
    """`table` as the Clean dataset `name`, its rows in `parts` by order (a third each unless
    given), with the prepare Run file it keeps a copy of."""
    if parts is None:
        third = len(table) // 3
        parts = [len(table) - 2 * third, third, third]
    cache.write_column_cache([table.astype("string")], types, study / f"cache-{name}")
    prepare = prepare_run_file(unit_key)
    prepare["split"]["date_column"] = date_column
    prepare_path = study / f"prepare-{name}.json"
    run_file.write_run_file(prepare, prepare_path)
    clean_dataset.write_clean_dataset(
        study / name, cache_folder=study / f"cache-{name}", cached_columns=list(table),
        new_columns={}, part=pd.Series(np.repeat(clean_dataset.PARTS, parts)),
        lineage={"entries": [], "cleaning_scripts": []}, profile={}, run_file=prepare_path)


def shipped_hourly(count: int) -> np.ndarray:
    return np.datetime64("2024-01-01T12:00:00", "s") + np.arange(count) * HOUR


def order_ids(count: int) -> np.ndarray:
    return np.array([f"A-{number:06d}" for number in range(count)], dtype=object)


def planted_tables() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """The orders, their bakes and the sites. An order's bakes are 24 and 6 hours before it was
    shipped, and every third order has one more at the very time it was shipped, or after it."""
    rng = np.random.default_rng(17)
    keys, shipped = order_ids(ORDER_COUNT), shipped_hourly(ORDER_COUNT)
    early, last = rng.normal(200, 10, ORDER_COUNT), rng.normal(200, 10, ORDER_COUNT)
    without = rng.permutation(ORDER_COUNT)
    no_key, no_match, only_late = np.split(
        without[:NO_KEY + NO_MATCH + ONLY_LATE], [NO_KEY, NO_KEY + NO_MATCH])
    unread = np.concatenate([no_key, no_match, only_late])
    baked = np.setdiff1d(np.arange(ORDER_COUNT), unread)
    at_outcome, after = baked[::6], baked[3::6]
    pieces = [(baked, -24, early[baked]), (baked, -6, last[baked]),
              (at_outcome, 0, np.full(len(at_outcome), AFTER_THE_OUTCOME)),
              (after, 5, np.full(len(after), AFTER_THE_OUTCOME)),
              (only_late, 5, np.full(ONLY_LATE, AFTER_THE_OUTCOME))]
    bakes = pd.concat([pd.DataFrame({"order_id": keys[orders],
                                     "baked_at": shipped[orders] + hours * HOUR,
                                     "oven_temp": temps})
                       for orders, hours, temps in pieces], ignore_index=True)
    bakes = bakes.iloc[rng.permutation(len(bakes))].reset_index(drop=True)
    amount = rng.normal(50, 10, ORDER_COUNT)
    orders = pd.DataFrame({
        "order_id": keys, "shipped": shipped, "promised": shipped - 12 * HOUR,
        "site": rng.choice(SITE_NAMES, ORDER_COUNT), "amount": amount,
        "value": amount + 0.5 * last + rng.normal(0, 10, ORDER_COUNT)})
    orders.loc[no_key, "order_id"] = None
    sites = pd.DataFrame({"site": SITE_NAMES, "crew": [4.0, 9.0, 6.0, 12.0, 7.0, 15.0]})
    return orders, bakes, sites


def write_planted_study(folder: Path) -> Path:
    eh.new_study(folder)
    orders, bakes, sites = planted_tables()
    write_clean(folder, ORDERS, orders,
                {"order_id": IDENTIFIER, "shipped": TIMESTAMP, "promised": TIMESTAMP,
                 "site": CATEGORY, "amount": NUMBER, "value": NUMBER},
                unit_key="order_id", date_column="shipped", parts=ROWS_BY_PART)
    write_clean(folder, BAKES, bakes,
                {"order_id": IDENTIFIER, "baked_at": TIMESTAMP, "oven_temp": NUMBER},
                unit_key="order_id", date_column="baked_at")
    write_clean(folder, SITES, sites, {"site": CATEGORY, "crew": NUMBER},
                unit_key=None, date_column=None)
    return folder


def linked_explore_run(study: Path, predictors: list[str], *, datasets: list[str],
                       name: str = "linked", scope: str = "eda") -> Run:
    """An explore run of `value` over the Clean `datasets`, in the order given: the bakes linked
    by the Unit key, and the sites by `site`, their values fixed."""
    run = new_run(study, "explore", name)

    def configure(content: dict[str, object]) -> None:
        content["objective"]["question"] = "What goes with the value of an order?"
        content["objective"]["targets"] = [
            {"target": "value", "predictors": predictors, "notes": ""}]
        content["inputs"]["clean_datasets"] = datasets
        content["split"]["unit_key"] = "order_id"
        content["effects"]["outcome_time_column"] = "shipped"
        if SITES in datasets:
            content["links"]["datasets"] = [{"dataset": SITES, "keys": ["site"],
                                             "known_at": None, "fixed": True, "notes": ""}]
        content["analysis"]["explore"] = scope
        content["suite"].update(only=["ols"], search="off", interaction_models=1)

    edit_run_file(run._folder, configure)
    return opened_run(study, name)


def finish(run: Run) -> None:
    with fewer_resamples():
        go_to_the_end(run, decide_warned)


# --- What a run wrote -------------------------------------------------------------------------


def derived_sets_of(study: Path) -> list[Path]:
    """The Derived sets in `study` made from the orders, oldest version first."""
    folders = [path.parent for path in study.glob("*/columns.json")
               if json.loads(path.read_text(encoding="utf-8")).get("clean_dataset") == ORDERS]
    return sorted(folders, key=lambda folder: int(folder.name.rsplit("-", 1)[1]))


def joined_columns(study: Path) -> dict[str, pd.Series]:
    """Every column the newest run read onto the orders, by the name it was given."""
    folders = derived_sets_of(study)
    assert folders, "the run wrote no Derived set beside the orders"
    return clean_dataset.open_clean_dataset(folders[-1])


def joined(study: Path, raw_column: str) -> pd.Series:
    """The one column read onto the orders that holds `raw_column`'s own (last) value, not a
    summary of it."""
    [name] = [name for name in joined_columns(study)
              if re.search(rf"_{raw_column}(_last)?_by_", name)]
    return joined_columns(study)[name]


def last_known(before: str) -> pd.Series:
    """Each order's `oven_temp` last known strictly before its own `before`, by pandas."""
    orders, bakes, _ = planted_tables()
    keyed = orders[orders["order_id"].notna()].reset_index().sort_values(before)
    read = pd.merge_asof(keyed, bakes.sort_values("baked_at"), left_on=before,
                         right_on="baked_at", by="order_id", allow_exact_matches=False)
    return read.set_index("index")["oven_temp"].reindex(range(ORDER_COUNT))


def digests_in(folder: Path) -> dict[str, str]:
    return {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(folder.iterdir())}


def report_words(run: Run) -> str:
    """The published Report's words, with its markup out and its spaces single."""
    text = report_checks.published_text(run._folder)
    text = re.sub(r"<(script|style)\b.*?</\1>", " ", text, flags=re.DOTALL)
    return " ".join(re.sub(r"<[^>]+>", " ", text).split())


@pytest.fixture(scope="module")
def joined_run(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Run, dict[str, str]]:
    """The planted Study explored to its end, its run, and the digests of the orders' files
    before it. The bakes are named first: the Target's rows are the orders' all the same."""
    study = write_planted_study(tmp_path_factory.mktemp("linked") / "study")
    before = digests_in(study / ORDERS)
    run = linked_explore_run(study, ["amount", "site", "oven_temp", "crew"],
                             datasets=[BAKES, ORDERS, SITES])
    finish(run)
    return study, run, before


JoinedRun = tuple[Path, Run, dict[str, str]]


# --- The columns read onto the Target's rows --------------------------------------------------


def test_each_order_reads_the_last_bake_known_before_its_outcome(joined_run: JoinedRun) -> None:
    study, _, _ = joined_run
    read = joined(study, "oven_temp").astype(float)
    np.testing.assert_allclose(read, last_known("shipped"))
    assert read.max() < AFTER_THE_OUTCOME, "nothing from the outcome on is read"


def test_a_dataset_said_to_be_fixed_is_read_with_no_times(joined_run: JoinedRun) -> None:
    study, _, _ = joined_run
    orders, _, sites = planted_tables()
    expected = orders["site"].map(sites.set_index("site")["crew"])
    np.testing.assert_allclose(joined(study, "crew").astype(float), expected)


def test_an_order_that_reads_nothing_keeps_its_place_and_part(joined_run: JoinedRun) -> None:
    study, _, before = joined_run
    read = joined(study, "oven_temp")
    assert len(read) == ORDER_COUNT
    assert read.isna().sum() == NO_KEY + NO_MATCH + ONLY_LATE
    assert digests_in(study / ORDERS) == before, "the orders and their Split don't change"


def test_only_offered_columns_the_orders_lack_are_read_onto_them(joined_run: JoinedRun) -> None:
    study, _, _ = joined_run
    lineage, _ = read_lineage(derived_sets_of(study)[-1])
    raw_columns = {name for entry in lineage if entry.column in joined_columns(study)
                   for name in entry.raw_columns}
    assert {"oven_temp", "crew"} <= raw_columns
    assert raw_columns.isdisjoint({"site", "amount"}), "they are the orders' own"


@pytest.mark.parametrize(("raw_column", "dataset", "key"), [
    ("oven_temp", BAKES, "order_id"), ("crew", SITES, "site")])
def test_a_joined_column_s_name_and_lineage_say_its_dataset_link_and_rule(
        joined_run: JoinedRun, raw_column: str, dataset: str, key: str) -> None:
    study, _, _ = joined_run
    name = str(joined(study, raw_column).name)
    assert dataset.split("-")[1] in name and key in name
    lineage, _ = read_lineage(derived_sets_of(study)[-1])
    entries = [entry for entry in lineage_of(lineage, name) if entry.column == name]
    assert entries, f"{name} has no Lineage"
    assert raw_column in entries[-1].raw_columns
    assert dataset in entries[-1].reason and key in entries[-1].reason
    if dataset == BAKES:
        assert "last" in name
        assert "last" in entries[-1].reason and "before" in entries[-1].reason


def test_the_steps_after_the_join_read_the_joined_columns(joined_run: JoinedRun) -> None:
    study, run, _ = joined_run
    overlap = run._folder / "packet" / "table" / "collinearity-value.csv"
    with overlap.open(encoding="utf-8-sig", newline="") as file:
        cells = {cell for row in csv.reader(file) for cell in row}
    for raw_column in ("oven_temp", "crew"):
        assert joined(study, raw_column).name in cells


def test_a_changed_cutoff_reads_the_links_again(tmp_path: Path) -> None:
    study = write_planted_study(tmp_path / "study")
    run = linked_explore_run(study, ["amount", "oven_temp"], datasets=[ORDERS, BAKES])
    finish(run)
    np.testing.assert_allclose(joined(study, "oven_temp").astype(float), last_known("shipped"))
    edit_run_file(run._folder, lambda content: content["links"].update(
        cutoff_column="promised"))
    finish(opened_run(study, "linked"))
    np.testing.assert_allclose(joined(study, "oven_temp").astype(float), last_known("promised"))


def test_a_change_to_the_links_runs_the_read_step_again(tmp_path: Path) -> None:
    study = write_planted_study(tmp_path / "study")
    run = linked_explore_run(study, ["amount", "oven_temp"], datasets=[ORDERS, BAKES])
    content = read_content(run._folder)
    before = step_fingerprints_of(study, content)
    content["links"]["cutoff_column"] = "promised"
    after = step_fingerprints_of(study, content)
    assert after["clean_dataset_and_objective"] != before["clean_dataset_and_objective"]


def test_the_run_plan_counts_a_target_whose_predictors_are_in_two_datasets(
        tmp_path: Path) -> None:
    study = write_planted_study(tmp_path / "study")
    run = linked_explore_run(study, ["amount", "oven_temp"], datasets=[ORDERS, BAKES])
    result = run_plan.run_plan_result(
        StepInputs(run_file=read_content(run._folder), study_folder=study), "explore")
    assert result.proposals[0].refuse == []
    plan = next(item for item in result.artifacts if item.id == run_plan.PLAN_ARTIFACT_ID)
    [row] = plan.data[plan.data["section"].str.contains("value")].to_dict("records")
    assert row["clean_dataset"] == ORDERS


# --- What the read step takes and refuses -----------------------------------------------------


def shown_links_of(result: StepResult) -> str:
    """The Report's account of the columns that the read step's `result` read onto the
    orders."""
    links = dataclasses.replace(report_checks.links(),
                                artifacts={item.id: item for item in result.artifacts})
    return report_explore_opening._linked_columns_html(links, ORDERS)


def read_step_result(study: Path, predictors: list[str], *, datasets: list[str],
                     change: Callable[[dict[str, object]], None] = lambda content: None
                     ) -> StepResult:
    """The read step's result over the planted Study, its Run file changed by `change`."""
    run = linked_explore_run(study, predictors, datasets=datasets)
    content = read_content(run._folder)
    change(content)
    return steps_explore_dataset.clean_dataset_and_objective(
        StepInputs(run_file=content, study_folder=study))


def test_a_hypothesis_names_a_linked_predictor_by_the_name_offered(tmp_path: Path) -> None:
    study = write_planted_study(tmp_path / "study")
    run = linked_explore_run(study, ["amount", "oven_temp"], datasets=[ORDERS, BAKES])
    edit_run_file(run._folder, lambda content: content["objective"].update(hypotheses=[
        {"claim": "A hotter oven goes with a higher value", "target": "value",
         "predictors": ["oven_temp"], "direction": "greater", "notes": ""}]))
    run = opened_run(study, "linked")
    finish(run)
    ranked = run._folder / "packet" / "table" / "tests-ranked-value-declared.csv"
    assert joined(study, "oven_temp").name in ranked.read_text(encoding="utf-8-sig")


def test_a_linked_category_flag_and_count_keep_their_types(tmp_path: Path) -> None:
    study = write_planted_study(tmp_path / "study")
    sites = pd.DataFrame({"site": SITE_NAMES, "region": ["south", "north"] * 3,
                          "open_late": [True, False] * 3, "doors": [1, 2, 3, 4, 5, 6]})
    write_clean(study, "clean-places-1", sites,
                {"site": CATEGORY, "region": CATEGORY, "open_late": {"type": "boolean"},
                 "doors": {"type": "integer"}}, unit_key=None, date_column=None)

    def link_by_site(content: dict[str, object]) -> None:
        content["links"]["datasets"] = [{"dataset": "clean-places-1", "keys": ["site"],
                                         "known_at": None, "fixed": True, "notes": ""}]

    result = read_step_result(study, ["region", "open_late", "doors"],
                              datasets=[ORDERS, "clean-places-1"], change=link_by_site)
    [item] = result.study_items
    clean_dataset.write_derived_set(study / item.name, study / ORDERS, item.linked_columns,
                                    {"entries": [], "cleaning_scripts": []})
    index = cache.read_column_index(study / item.name)
    assert [entry["type"] for entry in index["columns"]] == [
        "categorical", "boolean", "integer"]
    orders, _, _ = planted_tables()
    by_site = sites.set_index("site")
    for name in ("region", "open_late", "doors"):
        assert joined(study, name).tolist() == orders["site"].map(by_site[name]).tolist()


@pytest.mark.parametrize(("predictor", "datasets", "said"), [
    ("oven_heat", [ORDERS, BAKES], "No Clean dataset named .* holds the Predictor oven_heat"),
    ("oven_temp", [ORDERS, BAKES, "clean-bakes-2"], "isn't clear")])
def test_a_predictor_no_link_can_give_is_refused_saying_why(
        tmp_path: Path, predictor: str, datasets: list[str], said: str) -> None:
    study = write_planted_study(tmp_path / "study")
    _, bakes, _ = planted_tables()
    write_clean(study, "clean-bakes-2", bakes,
                {"order_id": IDENTIFIER, "baked_at": TIMESTAMP, "oven_temp": NUMBER},
                unit_key="order_id", date_column="baked_at")
    with pytest.raises(Refused, match=said):
        read_step_result(study, ["amount", predictor], datasets=datasets)


@pytest.mark.parametrize("names_outcome", [True, False])
def test_a_cutoff_read_from_the_split_date_asks_the_reader_to_check_it(
        tmp_path: Path, names_outcome: bool) -> None:
    study = write_planted_study(tmp_path / "study")

    def leave_out_the_outcome_time(content: dict[str, object]) -> None:
        if not names_outcome:
            content["effects"]["outcome_time_column"] = None

    result = read_step_result(study, ["amount", "oven_temp"], datasets=[ORDERS, BAKES],
                              change=leave_out_the_outcome_time)
    shown = shown_links_of(result)
    assert ("never later than the outcome" in shown) != names_outcome


def test_with_no_outcome_time_known_a_linked_dataset_with_times_is_refused_with_both_ways_on(
        tmp_path: Path) -> None:
    study = write_planted_study(tmp_path / "study")
    orders, _, _ = planted_tables()
    write_clean(study, "clean-orders-2", orders[["order_id", "amount", "value"]],
                {"order_id": IDENTIFIER, "amount": NUMBER, "value": NUMBER},
                unit_key="order_id", date_column=None, parts=ROWS_BY_PART)

    def leave_out_the_outcome_time(content: dict[str, object]) -> None:
        content["effects"]["outcome_time_column"] = None

    datasets = ["clean-orders-2", BAKES]
    with pytest.raises(Refused) as refused:
        read_step_result(study, ["amount", "oven_temp"], datasets=datasets,
                         change=leave_out_the_outcome_time)
    said = str(refused.value)
    assert BAKES in said and "effects.outcome_time_column" in said
    assert "never change, set fixed to true for it in the Run file's links.datasets" in said

    # The second way on works, a known_at named or not.
    def say_they_never_change(content: dict[str, object]) -> None:
        leave_out_the_outcome_time(content)
        content["links"]["datasets"] = [{"dataset": BAKES, "keys": None,
                                         "known_at": "baked_at", "fixed": True, "notes": ""}]

    result = read_step_result(study, ["amount", "oven_temp"], datasets=datasets,
                              change=say_they_never_change)
    [item] = result.study_items
    assert item.linked_columns


STAFFING = "clean-staffing-1"
DATE = {"type": "date", "format": "%Y-%m-%d"}
STAFF_SLOPE = 3.0


def staffed_study(folder: Path, keys: list[str], *, late: int = 0) -> tuple[Path, np.ndarray]:
    """600 orders, 5 a day at each of two sites, whose `value` follows the staff on the day of
    each by `STAFF_SLOPE`, in a dataset with only dates, linked by `keys`. The last `late`
    orders' rows are dated a day after them. Return the Study and each order's staff."""
    eh.new_study(folder)
    rng = np.random.default_rng(33)
    days = np.datetime64("2024-01-01") + np.arange(60)
    day, site = np.repeat(np.arange(60), 10), np.tile([0, 1], 300)
    # The staff by site and day; one number for the day where the site isn't a key.
    crews = rng.integers(3, 20, (60, 2)).astype(float)
    if keys == ["day"]:
        crews[:, 1] = crews[:, 0]
    staff = crews[day, site]
    if keys == ["order_id"]:
        staff = rng.integers(3, 20, 600).astype(float)
    orders = pd.DataFrame({
        "order_id": order_ids(600), "site": np.array(["Hull", "York"])[site],
        "day": np.datetime_as_string(days[day]),
        "shipped": days[day].astype("datetime64[s]") + 15 * HOUR,
        "amount": rng.normal(50, 5, 600),
        "value": 100 + STAFF_SLOPE * staff + rng.normal(0, 1, 600)})
    write_clean(folder, ORDERS, orders, {
        "order_id": IDENTIFIER, "site": CATEGORY, "day": DATE, "shipped": TIMESTAMP,
        "amount": NUMBER, "value": NUMBER}, unit_key="order_id", date_column="shipped",
        parts=[400, 100, 100])
    staffing = orders.assign(staff=staff).drop_duplicates(keys)
    dated = days[day[staffing.index]] + (staffing.index >= 600 - late)
    staffing = staffing[keys].assign(worked_on=np.datetime_as_string(dated),
                                     staff=staffing["staff"])
    types = {"order_id": IDENTIFIER, "site": CATEGORY, "day": DATE}
    write_clean(folder, STAFFING, staffing, {
        **{key: types[key] for key in keys}, "worked_on": DATE, "staff": NUMBER},
        unit_key="order_id" if keys == ["order_id"] else None, date_column="worked_on")
    return folder, staff


def link_staffing_by(keys: list[str]) -> Callable[[dict[str, object]], None]:
    def change(content: dict[str, object]) -> None:
        content["links"]["datasets"] = [{"dataset": STAFFING, "keys": keys, "known_at": None,
                                         "fixed": False, "notes": ""}]
    return change


@pytest.mark.parametrize("keys", [["order_id"], ["day"], ["site", "day"]], ids=" and ".join)
def test_staffing_dated_only_the_outcome_s_day_is_read_with_a_warning(
        tmp_path: Path, keys: list[str]) -> None:
    study, staff = staffed_study(tmp_path / "study", keys)
    result = read_step_result(study, ["amount", "staff"], datasets=[ORDERS, STAFFING],
                              change=link_staffing_by(keys))
    [item] = result.study_items
    [column] = item.linked_columns.values()
    np.testing.assert_allclose(column.astype(float), staff)
    shown = shown_links_of(result)
    assert shown.count("There are only dates in") == 1
    assert "only dates in clean-staffing-1&#x27;s worked_on, with no time of day" in shown
    assert "400 of the 400 Training rows read a row of clean-staffing-1" in shown
    assert "the scores can look better here than they would on new rows" in shown
    assert "as known_at for clean-staffing-1" in shown
    # An earlier day is a way out only for a link by day.
    assert ("link it by that day" in shown) == ("day" in keys)
    assert "Check this link" not in shown


def test_a_row_dated_later_than_the_outcome_is_never_read_and_isn_t_counted(
        tmp_path: Path) -> None:
    study, staff = staffed_study(tmp_path / "study", ["order_id"], late=250)
    result = read_step_result(study, ["amount", "staff"], datasets=[ORDERS, STAFFING],
                              change=link_staffing_by(["order_id"]))
    [item] = result.study_items
    [column] = item.linked_columns.values()
    expected = np.where(np.arange(600) < 350, staff, np.nan)
    np.testing.assert_allclose(column.astype(float), expected)
    # 350 of the 400 Training rows, which come first, have a row of their own day.
    assert "350 of the 400 Training rows read a row" in shown_links_of(result)


def test_a_signal_dated_the_outcome_s_own_day_is_found(tmp_path: Path) -> None:
    study, _ = staffed_study(tmp_path / "study", ["site", "day"])
    run = linked_explore_run(study, ["amount", "staff"], datasets=[ORDERS, STAFFING])
    edit_run_file(run._folder, link_staffing_by(["site", "day"]))
    run = opened_run(study, "linked")
    finish(run)
    name = joined(study, "staff").name
    ranked = run._folder / "packet" / "table" / "tests-ranked-value.csv"
    with ranked.open(encoding="utf-8-sig", newline="") as file:
        first = next(csv.DictReader(file))
    assert name in first.values()
    assert "There are only dates in clean-staffing-1" in report_words(run)


# --- What the Run plan says of the links ------------------------------------------------------


def run_plan_of(study: Path, predictors: list[str], *, datasets: list[str], scope: str = "eda",
                change: Callable[[dict[str, object]], None] = lambda content: None
                ) -> StepResult:
    """The Run plan over the planted Study, given only what the runner gives it."""
    run = linked_explore_run(study, predictors, datasets=datasets, scope=scope,
                             name=f"plan{len(list(study.glob('run-*')))}")
    content = read_content(run._folder)
    change(content)
    reads = workflows.workflow_of(content).steps[0].reads
    return run_plan.run_plan_result(
        StepInputs(run_file=workflows.run_file_sections(reads, content), study_folder=study),
        "explore")


@pytest.mark.parametrize("scope", ["eda", "full"])
def test_the_run_plan_says_which_predictors_are_read_from_where_and_what_it_checked(
        tmp_path: Path, scope: str) -> None:
    study = write_planted_study(tmp_path / "study")
    [plan, *_] = run_plan_of(study, ["amount", "oven_temp", "crew"],
                             datasets=[ORDERS, BAKES, SITES], scope=scope).proposals
    assert plan.warn == [] and plan.refuse == []
    assert re.search(r"oven_temp is read from clean-bakes-1, linked by order_id[^.]*last value"
                     r"[^.]* before [^.]*shipped", plan.evidence)
    assert re.search(r"crew is read from clean-sites-1, linked by site", plan.evidence)
    # An EDA run scores no column, so only a full run's plan has measured these.
    is_measured = scope == "full"
    assert ("didn't measure" in plan.evidence) != is_measured
    assert ("didn't look for Predictors" in plan.evidence) != is_measured
    assert ("one-column score" in plan.evidence) == is_measured
    assert ("No leakage check ran" in plan.evidence) != is_measured
    assert plan.change["linked_predictors"] == {"oven_temp": BAKES, "crew": SITES}


@pytest.mark.parametrize("scope", ["eda", "full"])
def test_the_run_plan_lists_a_linked_predictor_s_time_by_its_link(
        tmp_path: Path, scope: str) -> None:
    study = write_planted_study(tmp_path / "study")
    listed = known_times_of(run_plan_of(study, ["amount", "oven_temp", "crew"],
                                        datasets=[ORDERS, BAKES, SITES], scope=scope))
    assert list(listed) == ["amount", "oven_temp", "crew"]
    assert listed["amount"]["Known"] == "not known"
    assert "before the cutoff" in listed["oven_temp"]["Known"]
    assert BAKES in listed["oven_temp"]["Why"] and "baked_at" in listed["oven_temp"]["Why"]
    assert "fixed" in listed["crew"]["Known"] and SITES in listed["crew"]["Why"]


def write_checked_orders(study: Path) -> None:
    """Orders that all have a key, and the two checks of each one, an hour before it was
    shipped and five hours after. `early_echo` nearly holds the order's value at the first,
    and `late_echo` only at the second; `heat` moves the value a little."""
    eh.new_study(study)
    rng = np.random.default_rng(36)
    keys, shipped = order_ids(ORDER_COUNT), shipped_hourly(ORDER_COUNT)
    amount, heat = rng.normal(50, 10, ORDER_COUNT), rng.normal(0, 10, ORDER_COUNT)
    value = amount + heat + rng.normal(0, 5, ORDER_COUNT)
    echo, unrelated = value + rng.normal(0, 0.5, ORDER_COUNT), rng.normal(50, 15, ORDER_COUNT)
    write_clean(study, ORDERS, pd.DataFrame(
        {"order_id": keys, "shipped": shipped, "amount": amount, "value": value}),
        {"order_id": IDENTIFIER, "shipped": TIMESTAMP, "amount": NUMBER, "value": NUMBER},
        unit_key="order_id", date_column="shipped", parts=ROWS_BY_PART)
    write_clean(study, "clean-checks-1", pd.DataFrame({
        "order_id": np.tile(keys, 2),
        "checked_at": np.concatenate([shipped - HOUR, shipped + 5 * HOUR]),
        "heat": np.tile(heat, 2), "early_echo": np.tile(echo, 2),
        "late_echo": np.concatenate([unrelated, echo])}),
        {"order_id": IDENTIFIER, "checked_at": TIMESTAMP,
         **dict.fromkeys(["heat", "early_echo", "late_echo"], NUMBER)},
        unit_key="order_id", date_column="checked_at")


def test_the_leakage_check_measures_a_linked_column_as_the_run_reads_it(tmp_path: Path
                                                                         ) -> None:
    study = tmp_path / "study"
    write_checked_orders(study)
    predictors, datasets = ["amount", "early_echo", "late_echo"], [ORDERS, "clean-checks-1"]
    result = run_plan_of(study, predictors, datasets=datasets, scope="full")
    [proposal] = left_out_proposals(result, "early_echo")
    assert proposal.id == "leave_out:value:early_echo" and proposal.warn
    # Its copy of the answer comes after the outcome, so no order reads it.
    assert left_out_proposals(result, "late_echo") == []

    def leave_it_out(content: dict[str, object]) -> None:
        content["decisions"] = {proposal.id: {
            "answer": "accept", "reason": "It holds the value.", "date": "2026-12-25",
            "new_value": None, "made_in_bulk": False, "stale": False}}

    read = read_step_result(study, predictors, datasets=datasets, change=leave_it_out)
    [profile] = [item.data for item in read.artifacts if item.id == "profile:explore-value"]
    assert profile["predictors"] == ["amount", "checks_late_echo_last_by_order_id"]


def test_a_long_dataset_s_linked_columns_are_measured_on_a_sample_of_its_rows(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    study = tmp_path / "study"
    write_checked_orders(study)
    monkeypatch.setattr(run_plan, "LINKED_CHECK_ROWS", 600)
    result = run_plan_of(study, ["amount", "early_echo", "late_echo"],
                         datasets=[ORDERS, "clean-checks-1"], scope="full")
    assert len(left_out_proposals(result, "early_echo")) == 1
    assert left_out_proposals(result, "late_echo") == []
    for words in ("one-column score", "possible child"):
        assert "600 of the 900 rows" in leakage_check_of(result, words)["Why"]


def test_the_plan_looks_for_predictors_the_target_may_change_among_linked_ones(
        tmp_path: Path) -> None:
    study = tmp_path / "study"
    write_checked_orders(study)
    result = run_plan_of(study, ["amount", "heat"], datasets=[ORDERS, "clean-checks-1"],
                         scope="full")
    for words in ("one-column score", "possible child"):
        assert leakage_check_of(result, words)["Ran"] == "yes"
    [blanket] = [item for item in result.artifacts
                 if item.id.startswith(run_plan.BLANKET_TABLE)]
    strengths = blanket.data.set_index("Column")["Strength"]
    assert strengths[strengths.index.str.contains("heat")].gt(0.5).tolist() == [True]


@pytest.mark.parametrize("scope", ["eda", "full"])
def test_a_plan_that_links_nothing_says_nothing_of_links(tmp_path: Path, scope: str) -> None:
    study = write_planted_study(tmp_path / "study")
    [plan, *_] = run_plan_of(study, ["amount", "site"], datasets=[ORDERS, BAKES],
                             scope=scope).proposals
    assert "The checks of each column's role found no problem." in plan.evidence
    assert "linked_predictors" not in plan.change and "is read from" not in plan.evidence


def test_the_planned_features_count_a_target_with_linked_predictors(tmp_path: Path) -> None:
    study = write_planted_study(tmp_path / "study")
    write_clean(study, "clean-places-1", pd.DataFrame(
        {"site": SITE_NAMES, "region": ["south", "north"] * 3}),
        {"site": CATEGORY, "region": CATEGORY}, unit_key=None, date_column=None)

    def link_by_site(content: dict[str, object]) -> None:
        content["links"]["datasets"] = [{"dataset": "clean-places-1", "keys": ["site"],
                                         "known_at": None, "fixed": True, "notes": ""}]

    counts = []
    for predictors in (["amount", "site"], ["amount", "site", "region"]):
        result = run_plan_of(study, predictors, datasets=[ORDERS, "clean-places-1"],
                             scope="full", change=link_by_site)
        [table] = [item.data for item in result.artifacts
                   if item.id == run_plan.FEATURE_COUNTS_ID]
        [row] = table.to_dict("records")
        assert (row["target"], row["dataset"]) == ("value", ORDERS)
        counts.append(row["features"])
    assert counts[1] == counts[0] + 1, "a category adds the share of rows each level has"


# --- A dataset with no times (D17) ------------------------------------------------------------


def take_no_dataset_as_fixed(content: dict[str, object]) -> None:
    content["links"]["datasets"] = []


def test_a_dataset_with_no_times_is_left_out_with_a_warning_and_the_run_goes_on(
        tmp_path: Path) -> None:
    study = write_planted_study(tmp_path / "study")
    predictors, datasets = ["amount", "oven_temp", "crew"], [ORDERS, BAKES, SITES]
    [plan, *_] = run_plan_of(study, predictors, datasets=datasets,
                             change=take_no_dataset_as_fixed).proposals
    assert plan.refuse == []
    [warning] = plan.warn
    result = read_step_result(study, predictors, datasets=datasets,
                              change=take_no_dataset_as_fixed)
    for said in (warning, shown_links_of(result)):
        assert SITES in said and "crew" in said and "no times" in said
        assert "fixed" in said and "links.datasets" in said
    [profile] = [item.data for item in result.artifacts if item.id == "profile:explore-value"]
    assert profile["predictors"] == ["amount", "bakes_oven_temp_last_by_order_id"]
    [item] = result.study_items
    # The last value and its summaries, all of the bakes: nothing of the dataset left out.
    assert list(item.linked_columns) == [
        "bakes_oven_temp_last_by_order_id", "bakes_oven_temp_mean_by_order_id",
        "bakes_oven_temp_lowest_by_order_id", "bakes_oven_temp_highest_by_order_id",
        "bakes_count_by_order_id", "bakes_hours_since_last_by_order_id"]


def test_a_run_whose_only_linked_dataset_is_left_out_writes_no_derived_set(
        tmp_path: Path) -> None:
    study = write_planted_study(tmp_path / "study")
    run = linked_explore_run(study, ["amount", "crew"], datasets=[ORDERS, SITES])
    edit_run_file(run._folder, take_no_dataset_as_fixed)
    run = opened_run(study, "linked")
    finish(run)
    assert derived_sets_of(study) == []
    assert re.search(r"without [^.]*crew", report_words(run))
    assert report_checks.problems_in_report(report_checks.report_path(run._folder),
                                            is_effects=False) == []


def test_a_target_left_with_no_predictor_is_refused(tmp_path: Path) -> None:
    study = write_planted_study(tmp_path / "study")
    [plan, *_] = run_plan_of(study, ["crew"], datasets=[ORDERS, SITES],
                             change=take_no_dataset_as_fixed).proposals
    assert any("has no times" in refusal and "value" in refusal for refusal in plan.refuse)
    with pytest.raises(Refused, match="has no times"):
        read_step_result(study, ["crew"], datasets=[ORDERS, SITES],
                         change=take_no_dataset_as_fixed)


def test_a_hypothesis_on_a_predictor_left_out_is_refused_saying_why(tmp_path: Path) -> None:
    study = write_planted_study(tmp_path / "study")

    def declare(content: dict[str, object]) -> None:
        take_no_dataset_as_fixed(content)
        content["objective"]["hypotheses"] = [
            {"claim": "A bigger crew goes with a higher value", "target": "value",
             "predictors": ["crew"], "direction": "greater", "notes": ""}]

    with pytest.raises(Refused, match="has no times"):
        read_step_result(study, ["amount", "crew"], datasets=[ORDERS, SITES], change=declare)


# --- When a value became known ----------------------------------------------------------------


def write_timed_bakes(study: Path, *, split_date: str | None) -> pd.DataFrame:
    """The Clean dataset clean-timed-1: a bake of each order, with the date it was `booked`,
    then when it `began` and `ended`; every tenth ended after the order was shipped."""
    orders, _, _ = planted_tables()
    keyed = orders[orders["order_id"].notna()].reset_index(drop=True)
    shipped = keyed["shipped"].to_numpy()
    ended = shipped - 2 * HOUR
    ended[::10] = shipped[::10] + 4 * HOUR
    bakes = pd.DataFrame({"order_id": keyed["order_id"], "booked": shipped - 48 * HOUR,
                          "began": shipped - 6 * HOUR, "ended": ended,
                          "heat": np.arange(len(keyed), dtype=float)})
    write_clean(study, "clean-timed-1", bakes,
                {"order_id": IDENTIFIER, "booked": TIMESTAMP, "began": TIMESTAMP,
                 "ended": TIMESTAMP, "heat": NUMBER},
                unit_key="order_id", date_column=split_date)
    return bakes


@pytest.mark.parametrize(("split_date", "has_graph", "known_at", "said"), [
    (None, False, "booked", "its first date column"),
    ("began", False, "began", "the date that prepare split it on"),
    ("began", True, "ended", "the end time that causal-graph-1 names")])
def test_by_default_a_row_is_known_at_its_end_time_else_its_split_date_else_its_first_date(
        tmp_path: Path, split_date: str | None, has_graph: bool, known_at: str, said: str
        ) -> None:
    study = write_planted_study(tmp_path / "study")
    write_timed_bakes(study, split_date=split_date)
    graph.write_causal_graph(graph.CausalGraph(version="causal-graph-1", nodes=[
        graph.Node(name="Baking", datasets=[graph.AttachedDataset(
            dataset="clean-timed-1", unit_key="order_id",
            columns=["ended", "began", "heat", "Baking: duration in hours"])]),
        graph.Node(name="Order", datasets=[graph.AttachedDataset(
            dataset=ORDERS, columns=["value"], unit_key="order_id")])],
        edges=[("Baking", "Order")]), study)

    def name_the_graph(content: dict[str, object]) -> None:
        if has_graph:
            content["inputs"]["causal_graphs"] = ["causal-graph-1"]

    datasets = [ORDERS, "clean-timed-1"]
    [plan, *_] = run_plan_of(study, ["amount", "heat"], datasets=datasets,
                             change=name_the_graph).proposals
    result = read_step_result(study, ["amount", "heat"], datasets=datasets,
                              change=name_the_graph)
    [record] = [item.data for item in result.artifacts
                if item.id.startswith(steps_explore_dataset.LINKS_RECORD)]
    assert record["links"][0]["known_at"] == known_at
    assert said in plan.evidence and said in shown_links_of(result)


@pytest.mark.parametrize("known_at", [None, "ended"])
def test_a_later_date_than_the_default_is_warned_of_with_its_rows(
        tmp_path: Path, known_at: str | None) -> None:
    study = write_planted_study(tmp_path / "study")
    bakes = write_timed_bakes(study, split_date="ended")
    write_timed = bakes.assign(audited=bakes["ended"] + pd.to_timedelta(
        np.where(np.arange(len(bakes)) < 40, 1, -1), "h"))
    write_clean(study, "clean-checked-1", write_timed,
                {"order_id": IDENTIFIER, "booked": TIMESTAMP, "began": TIMESTAMP,
                 "ended": TIMESTAMP, "heat": NUMBER, "audited": TIMESTAMP},
                unit_key="order_id", date_column="ended")

    def name_known_at(content: dict[str, object]) -> None:
        content["links"]["datasets"] = [{"dataset": "clean-checked-1", "keys": None,
                                         "known_at": known_at, "fixed": False, "notes": ""}]

    datasets = [ORDERS, "clean-checked-1"]
    [plan, *_] = run_plan_of(study, ["amount", "heat"], datasets=datasets,
                             change=name_known_at).proposals
    shown = re.sub(r"</?code>", "", shown_links_of(read_step_result(
        study, ["amount", "heat"], datasets=datasets, change=name_known_at)))
    if known_at is not None:
        assert plan.warn == [] and "audited" not in shown
        return
    [warning] = plan.warn
    for said in (warning, shown):
        assert re.search(r"audited is later than its ended on 40 of", said)
        assert "before it was known" in said and "known_at" in said
        assert "booked is later" not in said and "began is later" not in said


def test_a_row_whose_matches_have_no_time_is_counted_apart(tmp_path: Path) -> None:
    study = write_planted_study(tmp_path / "study")
    _, bakes, _ = planted_tables()
    timed = bakes["baked_at"].where(~bakes["order_id"].isin(order_ids(ORDER_COUNT)[-60:]))
    write_clean(study, "clean-untimed-1", bakes.assign(baked_at=timed),
                {"order_id": IDENTIFIER, "baked_at": TIMESTAMP, "oven_temp": NUMBER},
                unit_key="order_id", date_column="baked_at")
    orders, _, _ = planted_tables()
    untimed = orders["order_id"].isin(set(bakes["order_id"][timed.isna()])).sum()
    result = read_step_result(study, ["amount", "oven_temp"],
                              datasets=[ORDERS, "clean-untimed-1"])
    assert untimed > 40
    assert f"{untimed} had only matches with no time" in shown_links_of(result)


# --- The models' costs ------------------------------------------------------------------------


def test_the_models_costs_count_the_columns_of_linked_datasets(tmp_path: Path) -> None:
    study = write_planted_study(tmp_path / "study")
    terms = []
    for number, predictors in enumerate((["amount"], ["amount", "crew", "oven_temp"])):
        run = linked_explore_run(study, predictors, datasets=[ORDERS, BAKES, SITES],
                                 name=f"costs{number}")
        library = run_plan.model_library_of(read_content(run._folder), study)
        terms.append(library["targets"][0]["sizes"]["q"])
    assert terms == [2, 4], "each number Predictor is one term beside the intercept"


# --- One dataset stays as it is ---------------------------------------------------------------


def test_where_one_dataset_holds_every_predictor_nothing_is_linked_or_written(
        tmp_path: Path) -> None:
    study = write_planted_study(tmp_path / "study")
    profiles = []
    for name, datasets in (("alone", [ORDERS]), ("beside", [ORDERS, BAKES])):
        run = linked_explore_run(study, ["amount", "site"], datasets=datasets, name=name)
        result = steps_explore_dataset.clean_dataset_and_objective(
            StepInputs(run_file=read_content(run._folder), study_folder=study))
        assert result.study_items == [] and result.proposals == []
        profiles.append([artifact.data for artifact in result.artifacts
                         if artifact.id == "profile:explore-value"])
    assert profiles[0] == profiles[1]
    assert derived_sets_of(study) == []


# --- What the Report says ---------------------------------------------------------------------


@pytest.mark.parametrize(("count", "why"), [
    (NO_KEY, "no key"), (NO_MATCH, "no match"), (ONLY_LATE, "only after the cutoff")])
def test_the_report_counts_the_rows_that_read_nothing_by_why(
        joined_run: JoinedRun, count: int, why: str) -> None:
    _, run, _ = joined_run
    assert re.search(rf"\b{count}\b[^.]{{0,60}}{why}", report_words(run))


def test_the_report_warns_where_many_rows_share_one_upstream_row(joined_run: JoinedRun) -> None:
    _, run, _ = joined_run
    words = report_words(run)
    assert re.search(rf"\b{len(SITE_NAMES)} (distinct|different)\b", words)
    assert "may be too narrow" in words


def test_the_narrow_intervals_are_warned_of_beside_the_ranking_too(
        joined_run: JoinedRun) -> None:
    study, run, _ = joined_run
    words = report_words(run)
    ranked = words.index("ranked by how large a difference")
    [warned] = re.findall(r"[^.]*many rows share one row of another dataset[^.]*\.",
                          words[ranked:])
    assert joined(study, "crew").name in warned and "too small" in warned
    assert joined(study, "oven_temp").name not in warned


def test_the_report_says_the_run_made_the_derived_set(joined_run: JoinedRun) -> None:
    study, run, _ = joined_run
    words = report_words(run)
    assert f"This run made the Derived set {derived_sets_of(study)[-1].name}" in words
    assert "Selected Derived sets" not in words


def test_the_report_claims_no_more_of_a_link_than_was_checked(joined_run: JoinedRun) -> None:
    _, run, _ = joined_run
    words = report_words(run)
    assert "What was checked about this link" in words
    for too_much in ("can be trusted", "a right key would.", "which is what chance gives",
                     "every interval resamples whole Units", "Every check passed."):
        assert too_much not in words


def test_the_report_says_as_the_plan_does_what_is_known_of_the_target_s_own_columns(
        joined_run: JoinedRun) -> None:
    _, run, _ = joined_run
    words = report_words(run)
    assert re.search(r"lists each one as not known, unless [^.]*columns\.known_times", words)
    assert "no time of their own" not in words


def test_the_report_shows_each_link_s_evidence_and_that_a_match_proves_no_key(
        joined_run: JoinedRun) -> None:
    _, run, _ = joined_run
    words = report_words(run)
    assert "with the keys shuffled" in words
    assert BAKES in words and SITES in words
    assert "Finding a match doesn&#x27;t show that a key is right" in words


def test_the_report_of_a_linked_run_passes_every_check(joined_run: JoinedRun) -> None:
    _, run, _ = joined_run
    entry = report_checks.report_path(run._folder)
    assert joined_columns(joined_run[0])
    assert report_checks.problems_in_report(entry, is_effects=False) == []


# --- A pair across two datasets ---------------------------------------------------------------


def pair_tables(*, confirmation_seed: int | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Orders whose value follows their `load` and their bake's `oven_temp` only together, in
    every part alike. With a seed, the Confirmation orders' values, and their bakes' readings,
    are drawn anew."""
    count = 960
    rng = np.random.default_rng(23)
    load, temp = rng.choice([-3.0, -1.0, 1.0, 3.0], count), rng.choice([-1.0, 1.0], count)
    value = 20 + 5 * load * temp + rng.normal(size=count)
    if confirmation_seed is not None:
        anew = np.random.default_rng(confirmation_seed)
        held_out = np.arange(count) >= count // 3 * 2
        temp[held_out] = anew.normal(50, 5, held_out.sum())
        value[held_out] = anew.normal(-300, 90, held_out.sum())
    keys, shipped = order_ids(count), shipped_hourly(count)
    orders = pd.DataFrame({"order_id": keys, "shipped": shipped, "load": load,
                           "amount": rng.normal(size=count), "value": value})
    bakes = pd.DataFrame({"order_id": keys, "baked_at": shipped - 6 * HOUR, "oven_temp": temp})
    return orders, bakes.iloc[rng.permutation(count)].reset_index(drop=True)


def go_to_the_models(run: Run) -> None:
    """Go on to the models step's own stop, which comes before the Confirmation part is
    opened."""
    with fewer_resamples(), stub_report_in_place([]):
        for _ in range(4):
            printed_by(run.go)
            if (run._folder / "packet" / "table" / "model-scores-value.csv").is_file():
                return
            printed_by(run.accept_all)
            printed_by(lambda: decide_warned(run))
    raise AssertionError("The run never fitted its models.")


def found_pairs(run: Run) -> list[list[str]]:
    """The columns of each pair Validation kept."""
    return [sorted(item["columns"]) for item in read_content(run._folder)["proposals"]
            if item["id"].startswith("interaction:")]


def assert_the_planted_pair_was_found(run: Run) -> None:
    pairs = found_pairs(run)
    across = [pair for pair in pairs
              if "load" in pair and any("oven_temp" in name for name in pair)]
    assert across, (
        f"the pair across the two datasets isn't among those found: {pairs}")


def test_confirmation_values_change_nothing_a_linked_run_chooses(tmp_path: Path) -> None:
    chosen = []
    for seed in (None, 5):
        study = tmp_path / f"study-{seed}"
        eh.new_study(study)
        orders, bakes = pair_tables(confirmation_seed=seed)
        write_clean(study, ORDERS, orders,
                    {"order_id": IDENTIFIER, "shipped": TIMESTAMP, "load": NUMBER,
                     "amount": NUMBER, "value": NUMBER},
                    unit_key="order_id", date_column="shipped")
        write_clean(study, BAKES, bakes,
                    {"order_id": IDENTIFIER, "baked_at": TIMESTAMP, "oven_temp": NUMBER},
                    unit_key="order_id", date_column="baked_at")
        run = linked_explore_run(study, ["load", "amount", "oven_temp"],
                                 datasets=[ORDERS, BAKES], scope="full")
        go_to_the_models(run)
        assert_the_planted_pair_was_found(run)
        scores = run._folder / "packet" / "table" / "model-scores-value.csv"
        chosen.append((found_pairs(run), scores.read_text(encoding="utf-8-sig")))
    assert chosen[0] == chosen[1]


def pair_run_from_raw_data(study: Path) -> Run:
    """An explore run over the pair's tables, each prepared from its own Raw data file."""
    eh.new_study(study)
    for name, table, date in zip(("orders", "bakes"), pair_tables(), ("shipped", "baked_at"),
                                 strict=True):
        table.to_csv(study / "raw" / f"{name}.csv", index=False)
        prepare = new_run(study, "prepare", name)

        def name_the_data(content: dict[str, object], *, source: str = f"{name}.csv",
                          date: str = date) -> None:
            content["inputs"]["raw_data_sources"] = [source]
            content["split"].update(date_column=date, unit_key="order_id")

        edit_run_file(prepare._folder, name_the_data)
        with stub_report_in_place([]):
            go_to_the_end(opened_run(study, name), decide_warned)
    return linked_explore_run(study, ["load", "amount", "oven_temp"],
                              datasets=[ORDERS, BAKES], scope="full")


def test_a_pair_across_two_datasets_is_found_from_the_raw_data_on(tmp_path: Path) -> None:
    run = pair_run_from_raw_data(tmp_path / "study")
    go_to_the_models(run)
    assert_the_planted_pair_was_found(run)


def test_a_model_that_reads_a_linked_column_predicts_new_rows(tmp_path: Path) -> None:
    study = tmp_path / "study"
    run = pair_run_from_raw_data(study)
    orders, _ = pair_tables()
    finish(run)
    model = run.model("value", "ols")
    new_rows = study / "new.csv"
    orders.head(20).to_csv(new_rows, index=False)
    linked = joined(study, "oven_temp")
    with pytest.raises(Refused, match=linked.name):
        model.predict(new_rows)
    orders.head(20).assign(**{linked.name: linked.head(20)}).to_csv(new_rows, index=False)
    with model.predict(new_rows).open(encoding="utf-8", newline="") as written:
        predicted = [float(row["prediction"]) for row in csv.DictReader(written)]
    assert len(predicted) == 20
    assert np.isfinite(predicted).all()
    # A later run on the same rows compares its models with this run's, by the same reader.
    [compared] = predictions.paired_targets_of(run._folder, run._folder, "value")
    assert compared.models


# --- What says that explore and effects read the links ----------------------------------------


def test_the_dashboard_shows_the_links_panel_for_explore_and_effects() -> None:
    shown = {name for name, sections in dashboard.sections_of_workflows().items()
             if "links" in sections}
    assert shown == {"explore", "effects"}


def test_nothing_still_says_that_no_step_reads_the_links() -> None:
    [links_rule] = re.findall(r"- `links`,.*?(?=\n- `)", run_file.__doc__, flags=re.DOTALL)
    assert "No step reads it yet" not in links_rule
    copilot = Path(__file__).parents[2] / "copilot" / "02-writing-a-run-file.md"
    assert "not read yet" not in copilot.read_text(encoding="utf-8")


# --- Time and memory --------------------------------------------------------------------------


@pytest.mark.scaling
@pytest.mark.parametrize("step", ["read", "plan"])
def test_reading_linked_columns_scales_with_the_rows(tmp_path: Path, step: str) -> None:
    def job_at(count: int) -> Callable[[], object]:
        study = tmp_path / f"study-{count}"
        if not study.exists():
            eh.new_study(study)
            rng = np.random.default_rng(29)
            keys, shipped = order_ids(count), shipped_hourly(count)
            shipped = shipped[0] + (shipped - shipped[0]) // 60
            of_order = rng.permutation(np.tile(np.arange(count), 2))
            write_clean(study, ORDERS, pd.DataFrame({
                "order_id": keys, "shipped": shipped, "amount": rng.normal(size=count),
                "value": rng.normal(size=count)}),
                {"order_id": IDENTIFIER, "shipped": TIMESTAMP, "amount": NUMBER,
                 "value": NUMBER}, unit_key="order_id", date_column="shipped")
            write_clean(study, BAKES, pd.DataFrame({
                "order_id": keys[of_order],
                "baked_at": shipped[of_order] - rng.integers(1, 86_400, 2 * count
                                                             ).astype("timedelta64[s]"),
                "oven_temp": rng.normal(size=2 * count)}),
                {"order_id": IDENTIFIER, "baked_at": TIMESTAMP, "oven_temp": NUMBER},
                unit_key="order_id", date_column="baked_at")
            linked_explore_run(study, ["amount", "oven_temp"], datasets=[ORDERS, BAKES])
        [run_folder] = study.glob("run-explore-*")
        content = read_content(run_folder)
        inputs = StepInputs(run_file=content, study_folder=study)
        if step == "plan":
            # Only a full run's plan measures the linked columns.
            content["analysis"]["explore"] = "full"
            return lambda: run_plan.run_plan_result(inputs, "explore")
        return lambda: steps_explore_dataset.clean_dataset_and_objective(inputs)

    scaling.check_time_scales(job_at, scaling.ROWS)
    if step == "plan":
        return
    # The evidence's own bound, which test_links.py holds, is the most this step may add.
    scaling.check_peak_grows_at_most(job_at, scaling.ROWS, 2 * scaling.COLUMN_COPIES_BYTES)


WIDE_ROWS = 50_000


def write_wide_study(study: Path, *, datasets: int, columns: int, targets: int = 1
                     ) -> StepInputs:
    """What the read step takes over 50,000 orders and that many linked datasets, each with a
    row for each order and that many number columns, all offered as Predictors of each of that
    many Targets."""
    count = WIDE_ROWS
    eh.new_study(study)
    rng = np.random.default_rng(31)
    keys, shipped = order_ids(count), shipped_hourly(count)
    more_targets = {f"value_{number}": rng.normal(size=count) for number in range(1, targets)}
    write_clean(study, ORDERS, pd.DataFrame({
        "order_id": keys, "shipped": shipped, "value": rng.normal(size=count),
        **more_targets}),
        {"order_id": IDENTIFIER, "shipped": TIMESTAMP, "value": NUMBER,
         **dict.fromkeys(more_targets, NUMBER)},
        unit_key="order_id", date_column="shipped")
    names, offered = [ORDERS], []
    for dataset in range(datasets):
        read = {f"reading_{dataset}_{number}": rng.normal(size=count)
                for number in range(columns)}
        names.append(f"clean-stage{dataset}-1")
        offered += read
        write_clean(study, names[-1],
                    pd.DataFrame({"order_id": keys, "known_at": shipped - HOUR, **read}),
                    {"order_id": IDENTIFIER, "known_at": TIMESTAMP,
                     **dict.fromkeys(read, NUMBER)},
                    unit_key="order_id", date_column="known_at")
    run = linked_explore_run(study, offered, datasets=names)
    content = read_content(run._folder)
    content["objective"]["targets"] += [
        {"target": target, "predictors": offered, "notes": ""} for target in more_targets]
    return StepInputs(run_file=content, study_folder=study)


@pytest.mark.scaling
@pytest.mark.parametrize(("count_of", "counts"), [("datasets", (2, 4)), ("columns", (8, 16))])
def test_reading_linked_columns_scales_with_the_datasets_and_columns(
        tmp_path: Path, count_of: str, counts: tuple[int, int]) -> None:
    inputs = {count: write_wide_study(tmp_path / f"study-{count}",
                                      **{"datasets": 1, "columns": 1, count_of: count})
              for count in counts}

    def job_at(count: int) -> Callable[[], object]:
        return lambda: steps_explore_dataset.clean_dataset_and_objective(inputs[count])

    scaling.check_time_scales(job_at, counts)
    scaling.check_peak_flat(job_at, counts)


@pytest.mark.scaling
@pytest.mark.parametrize(("count_of", "counts", "bytes_a_row"), [
    ("datasets", (2, 4), 256), ("columns", (8, 16), 32), ("targets", (2, 4), 8)])
def test_measuring_linked_columns_scales_with_the_datasets_columns_and_targets(
        tmp_path: Path, count_of: str, counts: tuple[int, int], bytes_a_row: int) -> None:
    inputs = {}
    for count in counts:
        inputs[count] = write_wide_study(tmp_path / f"study-{count}",
                                         **{"datasets": 1, "columns": 4, count_of: count})
        # Only a full run's plan measures the linked columns.
        inputs[count].run_file["analysis"]["explore"] = "full"

    def job_at(count: int) -> Callable[[], object]:
        return lambda: run_plan.run_plan_result(inputs[count], "explore")

    scaling.check_time_scales(job_at, counts)
    # The search for possible children reads a Target's Predictors together, so each linked
    # column's few numbers a row are held at once. Nothing is held for each Target.
    scaling.check_peak_grows_at_most(job_at, counts, bytes_a_row * WIDE_ROWS)
