"""Summaries of a linked dataset with several rows a Unit, beside the last value (0.6's ticket
18): the mean, lowest and highest of each number column, the count of rows and the time since
the last one, each a Predictor list of its own that the search may give a Family.

The seams are the read step, whose profile lists the summary columns by the list that reads
them (`summary_lists`) and whose Derived set holds them; the Run plan's Search plan; and one run
of explore to its end (`followed_run`), whose Target follows the mean of an order's bakes.
Every expected number is worked out here row by row, from the planted tables.
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
from eda_helper import links, run_file, run_log, run_plan, steps_explore_dataset
from eda_helper.artifacts import artifact_of
from eda_helper.guide import entries_of
from eda_helper.records import StepInputs, StepResult
from eda_helper.report_explore_leaderboards import summary_lists_text
from eda_helper.run import Run

import test_steps_explore
from explore_walks import (edit_run_file, fewer_resamples, go_to_the_end_keeping_the_list,
                           opened_run, read_content)
from test_comparing import shown
from test_steps_explore_links import (AFTER_THE_OUTCOME, BAKES, CATEGORY, DATE, HOUR,
                                      IDENTIFIER, NUMBER, ORDERS, SITES, TIMESTAMP,
                                      linked_explore_run, order_ids, report_words, run_plan_of,
                                      shipped_hourly, write_clean)
from test_steps_explore_search import (model_warnings_of, pinned_to, searched,
                                       yes_no_list_study)

# The five lists, by the name each has at the search's predictors stage.
SUMMARIES = ["mean", "lowest", "highest", "count", "time_since_last"]
ORDER_COUNT = 300
FLAG, COUNT = {"type": "boolean"}, {"type": "integer"}
ORDER_TYPES = {"order_id": IDENTIFIER, "shipped": TIMESTAMP, "promised": TIMESTAMP,
               "shipped_on": DATE, "site": CATEGORY, "amount": NUMBER, "value": NUMBER}
BAKE_TYPES = {"order_id": IDENTIFIER, "baked_at": TIMESTAMP, "oven_temp": NUMBER,
              "trays": COUNT, "oven": CATEGORY, "checked": FLAG}
# The orders with no bake at all, and those with one only after they were shipped.
WITHOUT_A_BAKE, ONLY_LATER = range(10, 20), range(20, 30)


# --- The planted tables and what the read step makes of them ----------------------------------


def orders_table(count: int = ORDER_COUNT) -> pd.DataFrame:
    rng = np.random.default_rng(41)
    shipped = shipped_hourly(count)
    amount = rng.normal(50, 10, count)
    return pd.DataFrame({
        "order_id": order_ids(count), "shipped": shipped, "promised": shipped - 30 * HOUR,
        "shipped_on": np.datetime_as_string(shipped, unit="D"),
        "site": np.resize(["Bath", "Hull", "York"], count), "amount": amount,
        "value": amount + rng.normal(0, 5, count)})


def bakes_table(orders: pd.DataFrame) -> pd.DataFrame:
    """One to six bakes before each order was shipped, some readings missing, and for every
    third order one more at that very time or later, which says AFTER_THE_OUTCOME. A few bakes
    have no time."""
    rng = np.random.default_rng(42)
    pieces = []
    for place, (key, shipped) in enumerate(zip(orders["order_id"], orders["shipped"],
                                               strict=True)):
        early = 0 if place in (*WITHOUT_A_BAKE, *ONLY_LATER) else 1 + place % 6
        late = place not in WITHOUT_A_BAKE and (place in ONLY_LATER or place % 3 == 0)
        minutes = [*rng.integers(1, 4_000, early), *[-90 * (place % 2)][:int(late)]]
        temps = np.where(rng.random(early) < 0.2, np.nan, rng.normal(200, 10, early))
        pieces.append(pd.DataFrame({
            "order_id": key,
            "baked_at": shipped - pd.to_timedelta(np.array(minutes, dtype=float), unit="m"),
            "oven_temp": np.concatenate([temps, [AFTER_THE_OUTCOME][:int(late)]])}))
    bakes = pd.concat([piece for piece in pieces if len(piece)], ignore_index=True)
    bakes["baked_at"] = bakes["baked_at"].astype("datetime64[s]")
    bakes = bakes.iloc[rng.permutation(len(bakes))].reset_index(drop=True)
    bakes["trays"] = rng.integers(1, 9, len(bakes))
    bakes["oven"] = rng.choice(["north", "south"], len(bakes))
    bakes["checked"] = rng.random(len(bakes)) < 0.5
    bakes.loc[bakes.index[:5], "baked_at"] = pd.NaT
    return bakes


def write_study(study: Path, orders: pd.DataFrame, bakes: pd.DataFrame,
                *, parts: list[int] | None = None, baked_at: dict[str, str] = TIMESTAMP
                ) -> Path:
    eh.new_study(study)
    write_clean(study, ORDERS, orders, {name: ORDER_TYPES[name] for name in orders},
                unit_key="order_id", date_column="shipped", parts=parts)
    types = BAKE_TYPES | {"baked_at": baked_at}
    write_clean(study, BAKES, bakes, {name: types[name] for name in bakes},
                unit_key="order_id", date_column="baked_at")
    return study


def read_step(study: Path, predictors: list[str], *, datasets: list[str] | None = None,
              outcome: str = "shipped", cutoff: str | None = None) -> StepResult:
    """The read step's result for a run that goes on to a search."""
    run = linked_explore_run(study, predictors, datasets=datasets or [ORDERS, BAKES],
                             scope="full", name=f"read{len(list(study.glob('run-*')))}")
    content = read_content(run._folder)
    content["suite"]["search"] = "default"
    content["effects"]["outcome_time_column"] = outcome
    content["links"]["cutoff_column"] = cutoff
    return steps_explore_dataset.clean_dataset_and_objective(
        StepInputs(run_file=content, study_folder=study))


def summary_lists_of(result: StepResult) -> dict[str, list[str]]:
    """The summary columns each list adds to the last values, by the list's name."""
    return artifact_of(result, "profile:explore-value").data.get("summary_lists", {})


def summary_of(result: StepResult, kind: str, raw_column: str = "") -> np.ndarray:
    """The one column the list `kind` adds, or the one of several made from `raw_column`."""
    names = [name for name in summary_lists_of(result).get(kind, []) if raw_column in name]
    assert len(names) == 1, f"{kind} of {raw_column or 'the rows'} is in {names}"
    [derived] = result.study_items
    return derived.linked_columns[names[0]].astype(float).to_numpy()


def bakes_before(orders: pd.DataFrame, bakes: pd.DataFrame, cutoff: str
                 ) -> list[pd.DataFrame]:
    """Each order's own bakes known strictly before its `cutoff`, found one order at a time."""
    return [bakes[(bakes["order_id"] == key) & (bakes["baked_at"] < before)]
            for key, before in zip(orders["order_id"], orders[cutoff], strict=True)]


# --- What a summary holds ---------------------------------------------------------------------


@pytest.mark.parametrize("cutoff", ["shipped", "promised"])
def test_each_summary_reads_only_the_rows_known_before_the_cutoff(tmp_path: Path, cutoff: str
                                                                  ) -> None:
    orders = orders_table()
    bakes = bakes_table(orders)
    result = read_step(write_study(tmp_path / "study", orders, bakes),
                       ["amount", "oven_temp", "trays"],
                       cutoff=None if cutoff == "shipped" else cutoff)
    assert list(summary_lists_of(result)) == SUMMARIES
    read = bakes_before(orders, bakes, cutoff)
    for column in ("oven_temp", "trays"):
        for kind, summarize in (("mean", pd.Series.mean), ("lowest", pd.Series.min),
                                ("highest", pd.Series.max)):
            np.testing.assert_allclose(summary_of(result, kind, column),
                                       [summarize(rows[column]) for rows in read])
    np.testing.assert_array_equal(summary_of(result, "count"), [len(rows) for rows in read])
    since = [(before - rows["baked_at"].max()) / pd.Timedelta(hours=1)
             for before, rows in zip(orders[cutoff], read, strict=True)]
    np.testing.assert_allclose(summary_of(result, "time_since_last"), since)


def test_an_order_with_no_row_before_its_cutoff_has_a_count_of_0_and_the_rest_missing(
        tmp_path: Path) -> None:
    orders = orders_table()
    result = read_step(write_study(tmp_path / "study", orders, bakes_table(orders)),
                       ["amount", "oven_temp"])
    without = [*WITHOUT_A_BAKE, *ONLY_LATER]
    assert summary_of(result, "count")[without].tolist() == [0.0] * len(without)
    for kind in ("mean", "lowest", "highest", "time_since_last"):
        assert np.isnan(summary_of(result, kind)[without]).all(), kind


@pytest.mark.parametrize(("outcome", "baked_at", "hours_before", "since", "unit"), [
    pytest.param("shipped", TIMESTAMP, [30, 6], 6.0, "hours", id="both have hours"),
    # Shipped at noon: 12 hours before is that day, and 60 hours before two days earlier.
    pytest.param("shipped", DATE, [60, 12], 0.0, "days", id="the bakes have only dates"),
    pytest.param("shipped_on", TIMESTAMP, [60, 3], 0.0, "days",
                 id="the outcome has only a date"),
    pytest.param("shipped_on", DATE, [84, 60], 2.0, "days", id="neither has an hour"),
])
def test_the_time_since_the_last_row_is_in_hours_or_in_whole_days(
        tmp_path: Path, outcome: str, baked_at: dict[str, str], hours_before: list[int],
        since: float, unit: str) -> None:
    orders = orders_table(120)
    # Every order at noon of its own day, with one bake the day after that is never read.
    shipped = np.datetime64("2024-01-01T12:00:00", "s") + np.arange(120) * 24 * HOUR
    orders["shipped"] = shipped
    orders["shipped_on"] = np.datetime_as_string(shipped, unit="D")
    offsets = [-hours for hours in hours_before] + [24]
    baked = np.concatenate([shipped + offset * HOUR for offset in offsets])
    if baked_at == DATE:
        baked = np.datetime_as_string(baked, unit="D")
    bakes = pd.DataFrame({"order_id": np.tile(orders["order_id"], 3), "baked_at": baked,
                          "oven_temp": np.repeat([180.0, 210.0, AFTER_THE_OUTCOME], 120)})
    result = read_step(write_study(tmp_path / "study", orders, bakes, baked_at=baked_at),
                       ["amount", "oven_temp"], outcome=outcome)
    # A row of the outcome's own day is read, as the last value reads it (D33).
    assert set(summary_of(result, "count")) == {2.0}
    assert set(summary_of(result, "mean")) == {195.0}
    assert set(summary_of(result, "time_since_last")) == {since}
    [name] = summary_lists_of(result)["time_since_last"]
    [entry] = [entry for entry in result.lineage_entries if entry.column == name]
    assert unit in entry.reason


# --- Which datasets and columns offer summaries -----------------------------------------------


def test_a_dataset_with_one_row_a_key_before_each_cutoff_offers_no_summary(tmp_path: Path
                                                                           ) -> None:
    orders = orders_table()
    keys, shipped = orders["order_id"], orders["shipped"]
    # Two rows a key, but only one of them known in time.
    once = pd.DataFrame({"order_id": [*keys, *keys],
                         "baked_at": [*(shipped - 6 * HOUR), *(shipped + 6 * HOUR)],
                         "oven_temp": np.random.default_rng(43).normal(200, 10, 2 * len(keys))})
    result = read_step(write_study(tmp_path / "once", orders, once), ["amount", "oven_temp"])
    assert summary_lists_of(result) == {}
    [derived] = result.study_items
    assert len(derived.linked_columns) == 1, "the last value alone"
    # The first of the Training orders was baked twice in time.
    twice = pd.concat([once, once.head(1).assign(baked_at=shipped[0] - 9 * HOUR)],
                      ignore_index=True)
    result = read_step(write_study(tmp_path / "twice", orders, twice), ["amount", "oven_temp"])
    assert list(summary_lists_of(result)) == SUMMARIES


def test_a_fixed_dataset_with_no_times_offers_no_time_since_the_last(tmp_path: Path) -> None:
    orders = orders_table()
    study = write_study(tmp_path / "study", orders, bakes_table(orders))
    # A column already named as a summary would be keeps its own values.
    sites = pd.DataFrame({"site": ["Bath", "Bath", "Hull", "Hull", "Hull", "York"],
                          "crew": [4.0, 8.0, 3.0, 6.0, 12.0, 5.0],
                          "crew_mean": [100.0, 101.0, 102.0, 103.0, 104.0, 105.0]})
    write_clean(study, SITES, sites, {"site": CATEGORY, "crew": NUMBER, "crew_mean": NUMBER},
                unit_key=None, date_column=None)
    result = read_step(study, ["amount", "crew", "crew_mean"], datasets=[ORDERS, SITES])
    lists = summary_lists_of(result)
    assert list(lists) == ["mean", "lowest", "highest", "count"]
    [derived] = result.study_items
    made = [name for names in lists.values() for name in names]
    assert len(made) == 2 * 3 + 1
    assert len(derived.linked_columns) == len(made) + 2, "no summary takes a column's name"
    means = [sorted(set(derived.linked_columns[name].astype(float))) for name in lists["mean"]]
    assert sorted(means) == [[5.0, 6.0, 7.0], [100.5, 103.0, 105.0]]
    assert set(summary_of(result, "count")) == {1.0, 2.0, 3.0}


def test_a_category_and_a_yes_no_column_have_no_mean_lowest_or_highest(tmp_path: Path) -> None:
    orders = orders_table()
    study = write_study(tmp_path / "study", orders, bakes_table(orders))
    lists = summary_lists_of(read_step(study, ["amount", "oven", "checked"]))
    assert {name: len(columns) for name, columns in lists.items()} == {
        "count": 1, "time_since_last": 1}


def test_a_summary_is_no_predictor_offered_and_its_lineage_says_how_it_was_read(tmp_path: Path
                                                                                ) -> None:
    orders = orders_table()
    study = write_study(tmp_path / "study", orders, bakes_table(orders))
    result = read_step(study, ["amount", "oven_temp"])
    lists = summary_lists_of(result)
    assert list(lists) == SUMMARIES
    made = {name for names in lists.values() for name in names}
    profile = artifact_of(result, "profile:explore-value").data
    # So the tests, the screens, the interactions and the rote features don't read it.
    assert len(profile["predictors"]) == 2 and made.isdisjoint(profile["predictors"])
    for kind, [name] in lists.items():
        [entry] = [entry for entry in result.lineage_entries if entry.column == name]
        assert BAKES in entry.reason and "order_id" in entry.reason, kind
        assert "before" in entry.reason and "cutoff" in entry.reason, kind
        if kind in ("mean", "lowest", "highest"):
            assert entry.raw_columns == ["oven_temp"]
            assert kind in entry.reason


# --- The Run plan counts their fits, and a pin may name them ----------------------------------


def test_the_search_plan_counts_the_fits_the_summary_lists_take(tmp_path: Path) -> None:
    orders = orders_table()
    bakes = bakes_table(orders)
    first_known = bakes[bakes["baked_at"].notna()].sort_values("baked_at").drop_duplicates(
        "order_id").reset_index(drop=True)

    def search_for(content: dict[str, object]) -> None:
        content["suite"].update(only=["ols", "knn"], search="default")

    plans = {}
    for name, table in (("several", bakes), ("one", first_known)):
        study = write_study(tmp_path / name, orders, table)
        plans[name] = artifact_of(
            run_plan_of(study, ["amount", "oven_temp"], datasets=[ORDERS, BAKES], scope="full",
                        change=search_for), run_plan.SEARCH_PLAN_ID)
    rows = {name: plan.data.set_index("stage") for name, plan in plans.items()}
    added = rows["several"]["fits"] - rows["one"]["fits"]
    assert added["predictors"] == 2 * len(SUMMARIES), "two stand-ins try each list"
    assert added["knn_predictors"] == len(SUMMARIES)
    for stage in ("predictors", "knn_predictors"):
        listed = {name: table.loc[stage, "options"].split(", ") for name, table in rows.items()}
        assert [name for name in listed["several"] if name not in listed["one"]] == SUMMARIES
    said = [sentence for sentence in plans["several"].caption.split(". ")
            if "summar" in sentence]
    assert any(re.search(r"\b15\b[^.]*\bfits\b", sentence) for sentence in said), said
    assert "summar" not in plans["one"].caption


@pytest.mark.parametrize("listed", SUMMARIES)
def test_a_pin_may_name_a_summary_list(listed: str) -> None:
    written = run_file.starting_run_file("explore")
    written["suite"]["pin"] = {"ols": {"predictors": listed}}
    problems = run_file.problems_in_run_file(written)
    assert not [problem for problem in problems if "suite.pin" in problem]


def test_a_pinned_summary_list_with_nothing_to_summarize_is_refused_with_the_reason(
        tmp_path: Path) -> None:
    said = model_warnings_of(searched(pinned_to(yes_no_list_study(tmp_path), "logit", "mean")))
    assert "pinned to mean" in said
    assert re.search(r"\bmean\b[^.]*\blinked dataset", said), said


# --- The search, run to its end ---------------------------------------------------------------


FOLLOWED_PARTS = [480, 240, 240]


@pytest.fixture(scope="module")
def followed_run(tmp_path_factory: pytest.TempPathFactory) -> Run:
    """explore by least squares, to its end, on orders whose value follows the mean of the two
    to six bakes before each, and its last bake only through that."""
    count = sum(FOLLOWED_PARTS)
    rng = np.random.default_rng(44)
    orders = orders_table(count)
    several = 2 + np.arange(count) % 5
    of_order = np.repeat(np.arange(count), several)
    temps = rng.normal(200, 10, len(of_order))
    minutes = rng.integers(1, 9_000, len(of_order)).astype("timedelta64[m]")
    bakes = pd.DataFrame({"order_id": orders["order_id"].to_numpy()[of_order],
                          "baked_at": orders["shipped"].to_numpy()[of_order] - minutes,
                          "oven_temp": temps})
    means = np.bincount(of_order, weights=temps) / several
    orders["value"] = 0.2 * orders["amount"] + 3 * means + rng.normal(0, 3, count)
    study = write_study(tmp_path_factory.mktemp("followed") / "study", orders, bakes,
                        parts=FOLLOWED_PARTS)
    run = linked_explore_run(study, ["amount", "oven_temp"], datasets=[ORDERS, BAKES],
                             scope="full")
    edit_run_file(run._folder, lambda content: content["suite"].update(
        search="default", budget="2 minutes"))
    run = opened_run(study, "linked")
    with fewer_resamples():
        go_to_the_end_keeping_the_list(run)
    return run


def packet_table(run: Run, name: str) -> pd.DataFrame:
    return test_steps_explore.packet_table(run._folder / "packet" / "table" / f"{name}.csv")


def predictors_by_list(run: Run) -> dict[str, list[str]]:
    """What least squares read on each list of the predictors stage, by the list's name."""
    stages = packet_table(run, "search-stages-value")
    tried = stages[(stages["stage"] == "predictors") & (stages["stand_in"] == "ols")]
    return {option: listed.split(", ") for option, listed in
            zip(tried["option"], tried["predictors"], strict=True)}


def test_each_summary_is_a_list_beside_the_last_values_that_every_stand_in_tries(
        followed_run: Run) -> None:
    stages = packet_table(followed_run, "search-stages-value")
    tried = stages[stages["stage"] == "predictors"].groupby("stand_in")["option"].agg(set)
    assert len(tried) == 2
    assert all(options.issuperset(SUMMARIES) for options in tried), tried.to_dict()
    listed = predictors_by_list(followed_run)
    for kind in SUMMARIES:
        added = [name for name in listed[kind] if name not in listed["full"]]
        assert set(listed["full"]) <= set(listed[kind]), "the last values stay"
        assert len(added) == 1, f"{kind} adds its own summary alone: {added}"


def test_the_run_log_says_what_each_summary_list_it_names_holds(followed_run: Run) -> None:
    rows = run_log.read_log(followed_run._folder / "packet")
    reasons = [row.reason for row in rows if row.action == "predictor_list_chosen"
               and row.answer in links.SUMMARY_LISTS]
    assert any("This one is every Predictor and the mean of each linked number column over its "
               "rows" in reason for reason in reasons)


def test_a_family_takes_the_summary_its_target_follows(followed_run: Run) -> None:
    board = packet_table(followed_run, "leaderboard-value")
    plain = board["plain_fit"].astype(bool)
    best = board.iloc[0]
    assert (best["predictors"], best["family_list"]) == ("mean", "mean")
    of_family = plain & board["model"].str.startswith("ols")
    # The noise about the mean has a median miss of about 2; the last value leaves far more.
    assert best["median_error"] < board.loc[of_family, "median_error"].min() / 2


def test_no_interaction_offered_reads_a_summary(followed_run: Run) -> None:
    listed = predictors_by_list(followed_run)
    made = {name for kind in SUMMARIES for name in listed.get(kind, [])} - set(listed["full"])
    assert len(made) == len(SUMMARIES)
    offered = [column for proposal in read_content(followed_run._folder)["proposals"]
               if proposal["id"].startswith("interaction:") for column in proposal["columns"]]
    assert made.isdisjoint(offered)


def test_a_node_s_gain_counts_the_summary_the_chosen_model_reads(followed_run: Run) -> None:
    listed = predictors_by_list(followed_run)
    assert "mean" in listed, "the search tried no summary"
    [mean] = set(listed["mean"]) - set(listed["full"])
    gains = packet_table(followed_run, "node-gains-value").set_index("dataset")
    assert mean in gains.loc[BAKES, "columns"]
    winner = packet_table(followed_run, "leaderboard-value").iloc[0]
    last = gains.iloc[-1]
    assert last["score"] == pytest.approx(winner[last["measure"]])


def test_the_report_names_the_summary_lists_and_what_they_hold(followed_run: Run) -> None:
    said = [sentence for sentence in report_words(followed_run).split(". ")
            if "summar" in sentence and all(kind in sentence for kind in SUMMARIES)]
    assert any("last value" in sentence for sentence in said), said


def test_the_report_names_the_summary_the_chosen_model_reads_beside_those_offered(
        followed_run: Run) -> None:
    [summary] = {name for name in predictors_by_list(followed_run)["mean"]
                 if name not in predictors_by_list(followed_run)["full"]}
    assert f"The chosen model also reads {summary}, made from" in report_words(followed_run)


@pytest.mark.parametrize("tried", [["count"], ["count", "time_since_last"],
                                   ["mean", "lowest", "highest", "count"], SUMMARIES])
def test_the_report_describes_only_the_summary_lists_that_were_tried(tried: list[str]) -> None:
    text = summary_lists_text(["full", "pruned", *tried])
    assert [kind for kind in SUMMARIES if re.search(rf"\b{kind}\b", text)] == tried


def test_the_report_describes_no_summary_list_where_none_was_tried() -> None:
    assert summary_lists_text(["full", "pruned"]) == ""


def test_the_guide_says_a_summary_reads_a_row_of_the_cutoff_s_own_day_with_a_warning() -> None:
    (entry,) = entries_of(["columns-from-linked-datasets"])
    said = [sentence for sentence in " ".join(shown(entry).split()).split(". ")
            if "summaries" in sentence and "own day" in sentence]
    assert any("warns" in sentence for sentence in said), said


def test_the_guide_says_what_a_summary_reads_and_what_does_not_read_it() -> None:
    (entry,) = entries_of(["columns-from-linked-datasets"])
    text = " ".join(shown(entry).split())
    for kind in SUMMARIES:
        assert re.search(rf"\b{kind}\b", text), kind
    said = [sentence for sentence in text.split(". ") if "summar" in sentence
            and "interaction screen" in sentence and "rote features" in sentence]
    assert any(re.search(r"n't|\bnot\b|\bneither\b", sentence, re.IGNORECASE)
               for sentence in said), said
