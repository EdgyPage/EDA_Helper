"""Links between datasets, `eda_helper/links.py`: which rows of another dataset match a Target
row and were known before its cutoff, what each link's evidence shows, and what it marks.

Every table here is made by the test: orders, each a Target row with its outcome time, and the
bakes, products or staffing that share its keys.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable

import numpy as np
import pandas as pd
import pytest

import scaling
from eda_helper import graph, links, run_file
from eda_helper.refusals import Refused
from eda_helper.text import percent_text

BAKES = "clean-bakes-1"
DAY = np.timedelta64(24 * 3600, "s")
HOUR = np.timedelta64(3600, "s")
NOON = "2026-01-02 12:00"


def a_link(**changes: object) -> links.Link:
    """The bakes, linked to the orders by `order_id`, with nothing else named."""
    return dataclasses.replace(
        links.Link(dataset=BAKES, keys=["order_id"], known_at=None, fixed=False), **changes)


def times_of(*texts: str | None) -> pd.Series:
    return pd.Series(pd.to_datetime(list(texts), format="mixed")).astype("datetime64[s]")


def cutoffs_at(*texts: str | None) -> np.ndarray:
    return times_of(*texts).to_numpy()


def rows_read(matches: links.Matches) -> list[list[int]]:
    """The rows of the other dataset read for each Target row, in the order they were known."""
    return [matches.rows[start:start + count].tolist()
            for start, count in zip(matches.starts, matches.counts, strict=True)]


def read_for_one_order(baked: pd.Series, cutoff: str | None) -> list[int]:
    """The bakes of order A-01, baked at `baked`, read before `cutoff`."""
    bakes = pd.DataFrame({"order_id": ["A-01"] * len(baked), "baked": baked})
    [read] = rows_read(links.matches_of(
        a_link(), pd.DataFrame({"order_id": ["A-01"]}), bakes, cutoffs_at(cutoff),
        time_column="baked"))
    return read


# --- What the Run file names ------------------------------------------------------------------


def a_linked_run_file(*named: dict[str, object]) -> dict[str, object]:
    written = run_file.starting_run_file("explore")
    written["split"]["unit_key"] = "order_id"
    written["links"]["datasets"] = list(named)
    return written


def test_a_dataset_the_run_file_gives_no_link_is_linked_by_the_unit_key() -> None:
    assert links.link_of(a_linked_run_file(), BAKES) == a_link()


def test_a_link_takes_what_the_run_file_names() -> None:
    written = a_linked_run_file(
        {"dataset": "clean-staffing-1", "keys": ["site", "day"], "known_at": "posted",
         "fixed": False, "notes": ""},
        {"dataset": "clean-products-1", "keys": None, "known_at": None, "fixed": True,
         "notes": ""})
    assert links.link_of(written, "clean-staffing-1") == links.Link(
        dataset="clean-staffing-1", keys=["site", "day"], known_at="posted", fixed=False)
    # A link that names no keys keeps the Unit key.
    assert links.link_of(written, "clean-products-1") == links.Link(
        dataset="clean-products-1", keys=["order_id"], known_at=None, fixed=True)


# --- Each Target row's cutoff -----------------------------------------------------------------


def test_with_no_link_named_the_refusal_names_what_to_fill_in() -> None:
    written = run_file.starting_run_file("effects")
    with pytest.raises(Refused) as refused:
        links.link_of(written, BAKES)
    text = str(refused.value)
    # Only explore reads the links until 0.6's ticket 32, so no other Workflow is named.
    assert "effects" not in text
    assert 0 < text.index("links.datasets") < text.index("split.unit_key")


def test_the_cutoff_is_the_outcome_time() -> None:
    orders = pd.DataFrame({"shipped": times_of(NOON, None)})
    np.testing.assert_array_equal(links.cutoffs_of(orders, "shipped", None),
                                  cutoffs_at(NOON, None))


def test_a_named_cutoff_is_used_and_never_one_past_the_outcome() -> None:
    orders = pd.DataFrame({
        "shipped": times_of(NOON, NOON, NOON, None),
        "promised": times_of("2026-01-01 09:00", "2026-01-03 09:00", None, "2026-01-01 09:00")})
    # A row that has only one of the two times can't be shown to have been early enough.
    np.testing.assert_array_equal(links.cutoffs_of(orders, "shipped", "promised"),
                                  cutoffs_at("2026-01-01 09:00", NOON, None, None))


# --- The rows known before the cutoff ---------------------------------------------------------


def test_only_rows_known_strictly_before_the_cutoff_are_read() -> None:
    baked = times_of("2026-01-02 11:59:59", NOON, "2026-01-02 12:00:01", None,
                     "2026-01-01 08:00")
    # In the order they were known: neither the tie, the later one nor the one with no time.
    assert read_for_one_order(baked, NOON) == [4, 0]


def test_a_target_row_with_no_cutoff_reads_nothing() -> None:
    assert read_for_one_order(times_of("2026-01-01 08:00"), None) == []


@pytest.mark.parametrize(("baked", "shipped", "read", "rests"), [
    pytest.param(["2026-01-02", "2026-01-01", "2026-01-03"], NOON, 0, True,
                 id="only the bakes have no hour"),
    pytest.param(["2026-01-02", "2026-01-01", "2026-01-03"], "2026-01-02", 0, True,
                 id="neither has an hour"),
    pytest.param(["2026-01-02 09:00", "2026-01-01 09:00", "2026-01-03 00:00"], "2026-01-02",
                 0, True, id="only the outcome has no hour"),
    pytest.param(["2026-01-01", "2026-01-03"], NOON, 0, False, id="no bake that day"),
    pytest.param(["2026-01-02 12:00", "2026-01-02 11:00"], NOON, 1, False, id="both have"),
])
def test_a_row_of_the_cutoff_s_own_day_is_read_where_one_of_them_has_no_hour(
        baked: list[str], shipped: str, read: int, rests: bool) -> None:
    orders = pd.DataFrame({"order_id": ["A-01"], "shipped": times_of(shipped)})
    bakes = pd.DataFrame({"order_id": ["A-01"] * len(baked), "baked": times_of(*baked)})
    earliest, latest = links.cutoff_bounds_of(orders, "shipped", None)
    np.testing.assert_array_equal(latest, links.cutoffs_of(orders, "shipped", None))
    last = links.matches_of(a_link(), orders, bakes, latest, time_column="baked").last_rows
    assert last.tolist() == [read]
    assert links.rests_on_a_date(last, bakes["baked"], earliest).tolist() == [rests]


def test_an_outcome_with_only_a_date_gives_way_to_a_cutoff_with_an_hour() -> None:
    orders = pd.DataFrame({"shipped": times_of("2026-01-02", "2026-01-02"),
                           "promised": times_of("2026-01-02 09:00", "2026-01-03 09:00")})
    earliest, latest = links.cutoff_bounds_of(orders, "shipped", "promised")
    np.testing.assert_array_equal(earliest, cutoffs_at("2026-01-02", "2026-01-02"))
    np.testing.assert_array_equal(latest, cutoffs_at("2026-01-02 09:00", "2026-01-02 23:59:59"))


def test_a_date_with_no_hour_is_read_the_day_after() -> None:
    assert read_for_one_order(times_of("2026-01-02"), "2026-01-03 00:00") == [0]


@pytest.mark.parametrize(("known_at", "end_column", "read"), [
    pytest.param(None, None, [0, 1, 2], id="its time, with no end"),
    pytest.param(None, "ended", [0, 1], id="its end, not its start"),
    pytest.param("entered", "ended", [0], id="the column named"),
])
def test_a_row_is_known_at_the_column_named_else_its_end_else_its_time(
        known_at: str | None, end_column: str | None, read: list[int]) -> None:
    bakes = pd.DataFrame({
        "order_id": ["A-01"] * 3,
        "started": times_of("2026-01-01 08:00", "2026-01-01 09:00", "2026-01-01 10:00"),
        "ended": times_of("2026-01-01 08:30", "2026-01-01 09:30", "2026-01-03 10:30"),
        "entered": times_of("2026-01-01 09:00", "2026-01-04 09:00", "2026-01-04 10:00")})
    matches = links.matches_of(a_link(known_at=known_at), pd.DataFrame({"order_id": ["A-01"]}),
                               bakes, cutoffs_at(NOON), time_column="started",
                               end_column=end_column)
    assert rows_read(matches) == [read]


def test_a_dataset_with_no_times_is_left_out_until_its_values_are_said_to_be_fixed() -> None:
    orders = pd.DataFrame({"order_id": ["A-01", "A-02", "A-03"]})
    weights = pd.DataFrame({"order_id": ["A-02", "A-01"], "weight": [2.0, 1.0]})
    cutoffs = cutoffs_at(NOON, NOON, None)

    left_out = links.matches_of(a_link(), orders, weights, cutoffs)
    assert rows_read(left_out) == [[], [], []]
    assert BAKES in left_out.left_out
    assert "fixed" in left_out.left_out

    fixed = links.matches_of(a_link(fixed=True), orders, weights, cutoffs)
    assert rows_read(fixed) == [[1], [0], []]
    assert fixed.left_out == ""


# --- Keys, matched as written -----------------------------------------------------------------


@pytest.mark.parametrize(("order_keys", "bake_keys", "read"), [
    pytest.param(["A-01", "A-02"], ["a-1", "A-02"], [[], [1]], id="another spelling"),
    pytest.param([71, 85], ["71", "85"], [[], []], id="a number and its text"),
    # A missing key turns a column of whole numbers into decimals: 71.0 is still 71.
    pytest.param([71, 85], [np.nan, 71.0], [[1], []], id="a number and its decimal"),
    pytest.param(["A-01", None], [None, "A-01"], [[1], []], id="missing keys"),
    pytest.param(pd.Categorical(["A-01", "A-02"]), pd.Categorical(["A-02", "B-01"]),
                 [[], [0]], id="categories in another order"),
])
def test_keys_match_only_as_written(order_keys: object, bake_keys: object,
                                    read: list[list[int]]) -> None:
    bakes = pd.DataFrame({"order_id": bake_keys, "baked": times_of(*["2026-01-01 08:00"] * 2)})
    matches = links.matches_of(a_link(), pd.DataFrame({"order_id": order_keys}), bakes,
                               cutoffs_at(NOON, NOON), time_column="baked")
    assert rows_read(matches) == read


def test_a_link_of_two_keys_needs_both() -> None:
    orders = pd.DataFrame({"site": ["Leeds", "York", "Leeds", "York"],
                           "line": ["1", "1", "2", None]})
    crews = pd.DataFrame({"site": ["York", "Leeds", "York"], "line": ["1", "1", None],
                          "posted": times_of(*["2026-01-01 08:00"] * 3)})
    matches = links.matches_of(a_link(keys=["site", "line"]), orders, crews,
                               cutoffs_at(*[NOON] * 4), time_column="posted")
    assert rows_read(matches) == [[1], [0], [], []]


def test_the_last_row_read_is_the_one_merge_asof_gives() -> None:
    rng = np.random.default_rng(16)
    start = np.datetime64("2026-01-01T00:00:00", "s")
    # Few keys and few seconds, so ties with the cutoff and between rows are common.
    orders = pd.DataFrame({
        "site": rng.choice(["Leeds", "York", "Hull"], 600), "line": rng.integers(0, 20, 600),
        "shipped": start + rng.integers(0, 200, 600).astype("timedelta64[s]")})
    bakes = pd.DataFrame({
        "site": rng.choice(["York", "Leeds", "Bath"], 900), "line": rng.integers(0, 25, 900),
        "baked": start + rng.integers(1, 200, 900).astype("timedelta64[s]")})
    matches = links.matches_of(a_link(keys=["site", "line"]), orders, bakes,
                               links.cutoffs_of(orders, "shipped", None), time_column="baked")

    joined = pd.merge_asof(
        orders.assign(order=np.arange(600)).sort_values("shipped", kind="stable"),
        bakes.assign(bake=np.arange(900)).sort_values("baked", kind="stable"),
        left_on="shipped", right_on="baked", by=["site", "line"], allow_exact_matches=False)
    expected = joined.sort_values("order")["bake"].fillna(-1).to_numpy(dtype=int)
    assert 0 < (expected == -1).sum() < 600
    np.testing.assert_array_equal(matches.last_rows, expected)

    # Every row read, not the last alone, is one a plain look-up finds.
    for number in range(0, 600, 50):
        order = orders.iloc[number]
        found = bakes[(bakes["site"] == order["site"]) & (bakes["line"] == order["line"])
                      & (bakes["baked"] < order["shipped"])].sort_values("baked", kind="stable")
        assert rows_read(matches)[number] == found.index.tolist()


# --- What each link's evidence shows ----------------------------------------------------------

ORDERS = 2_000


def orders_over_a_year(rng: np.random.Generator) -> pd.DataFrame:
    shipped = np.datetime64("2025-01-01T12:00:00", "s") + (
        rng.integers(0, 365 * 86_400, ORDERS).astype("timedelta64[s]"))
    return pd.DataFrame({"order_id": [f"A-{number:05d}" for number in range(1, ORDERS + 1)],
                         "shipped": shipped})


def bakes_of(orders: pd.DataFrame, rng: np.random.Generator, each: int = 1) -> pd.DataFrame:
    """`each` bakes of every order, in the two days before it shipped."""
    rows = np.tile(np.arange(len(orders)), each)
    before = rng.integers(3600, 2 * 86_400, len(rows)).astype("timedelta64[s]")
    return pd.DataFrame({"order_id": orders["order_id"].to_numpy()[rows],
                         "baked": orders["shipped"].to_numpy()[rows] - before,
                         "line": rng.choice(["A", "B"], len(rows)),
                         "temp": rng.normal(200, 5, len(rows))})


def evidence_of(orders: pd.DataFrame, bakes: pd.DataFrame, **changes: object
                ) -> links.LinkEvidence:
    return links.evidence_of(a_link(**changes), orders, bakes,
                             links.cutoffs_of(orders, "shipped", None), time_column="baked",
                             seed=16)


def test_the_evidence_counts_matches_and_rows_per_key() -> None:
    orders = pd.DataFrame({"order_id": ["A-01", "A-02", "A-03", "A-04", None],
                           "shipped": times_of(*[NOON] * 5)})
    bakes = pd.DataFrame({
        "order_id": ["A-01", "A-01", "A-01", "A-02", "A-03", "B-01", None],
        "baked": times_of(*["2026-01-01 08:00"] * 4, "2026-01-05 08:00",
                          *["2026-01-01 08:00"] * 2)})
    evidence = evidence_of(orders, bakes)
    assert evidence.target_rows == 5
    assert evidence.rows_matched == 3
    # A-03's only bake is after its outcome.
    assert evidence.rows_known_before == 2
    # The bakes' keys have 3, 1, 1 and 1 rows.
    assert evidence.rows_per_key_median == 1
    assert evidence.rows_per_key_most == 3
    # Of the five pairs of an order and a bake that share a key, four are in order.
    assert evidence.in_order_share == pytest.approx(0.8)


def test_a_true_key_runs_the_right_way_and_shuffled_keys_do_half_the_time() -> None:
    rng = np.random.default_rng(1)
    orders = orders_over_a_year(rng)
    evidence = evidence_of(orders, bakes_of(orders, rng, each=2))
    assert evidence.rows_matched == ORDERS
    assert evidence.in_order_share == 1.0
    assert evidence.shuffled_in_order_share == pytest.approx(0.5, abs=0.06)


def test_a_key_that_traces_nothing_matches_every_row_and_looks_like_shuffled_keys() -> None:
    rng = np.random.default_rng(2)
    orders = orders_over_a_year(rng)
    bakes = bakes_of(orders, rng)
    bakes["order_id"] = rng.permutation(bakes["order_id"].to_numpy())
    evidence = evidence_of(orders, bakes)
    assert evidence.rows_matched == ORDERS
    assert evidence.in_order_share == pytest.approx(evidence.shuffled_in_order_share, abs=0.06)


def shuffled_keys(bakes: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """`bakes` with a key that traces nothing: every order's key, on another order's bake."""
    return bakes.assign(order_id=rng.permutation(bakes["order_id"].to_numpy()))


@pytest.mark.parametrize("seed", [20, 21, 22])
def test_a_key_that_does_no_better_than_shuffled_keys_is_marked(seed: int) -> None:
    rng = np.random.default_rng(seed)
    orders = orders_over_a_year(rng)
    evidence = evidence_of(orders, shuffled_keys(bakes_of(orders, rng), rng))
    assert evidence.order_sign == links.LIKE_SHUFFLED
    text = the_mark(evidence, links.NO_BETTER_THAN_SHUFFLED)
    for share in (evidence.in_order_share, evidence.shuffled_in_order_share):
        assert percent_text(share, whole_bare=True) in text
    assert "could be chance" in text
    assert "at its source" in text
    assert "could be chance" in evidence.text


@pytest.mark.parametrize("seed", [20, 21, 22])
@pytest.mark.parametrize("late", [0, 800], ids=["all in order", "some after the outcome"])
def test_a_right_key_beats_shuffled_keys_and_is_not_marked(seed: int, late: int) -> None:
    rng = np.random.default_rng(seed)
    orders = orders_over_a_year(rng)
    bakes = bakes_of(orders, rng)
    bakes.loc[:late, "baked"] += 3 * DAY
    evidence = evidence_of(orders, bakes)
    assert evidence.order_sign == links.ABOVE_SHUFFLED
    assert marked(evidence) == []
    assert f"more than in any of the {links.SHUFFLES} shuffles" in evidence.text
    assert "as a right key would" not in evidence.text


def bakes_before_every_order(orders: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Bakes a year early, all but three, so nearly any key finds one known in time."""
    bakes = bakes_of(orders, rng)
    baked = bakes["baked"] - 366 * DAY
    baked.iloc[:3] = orders["shipped"].iloc[:3] + 400 * DAY
    return bakes.assign(baked=baked)


def staffing_of_every_site(orders: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """A row a day for each of the orders' `order_id`s, here two sites, all through the year."""
    days = np.datetime64("2025-01-01T06:00:00", "s") + np.arange(365) * DAY
    return pd.DataFrame({"order_id": np.repeat(["Leeds", "York"], 365),
                         "baked": np.tile(days, 2)})


@pytest.mark.parametrize("seed", [20, 21, 22])
@pytest.mark.parametrize("is_right", [True, False], ids=["right key", "wrong key"])
def test_where_shuffled_keys_do_as_well_as_a_right_key_the_share_can_t_tell(
        seed: int, is_right: bool) -> None:
    rng = np.random.default_rng(seed)
    orders = orders_over_a_year(rng)
    bakes = bakes_before_every_order(orders, rng)
    evidence = evidence_of(orders, bakes if is_right else shuffled_keys(bakes, rng))
    assert evidence.rows_matched == ORDERS
    assert evidence.order_sign == links.CANNOT_TELL
    assert marked(evidence) == []
    assert "can't tell" in evidence.text


def test_a_key_whose_rows_run_all_year_can_t_be_told_by_its_times() -> None:
    rng = np.random.default_rng(23)
    orders = orders_over_a_year(rng).assign(order_id=rng.choice(["Leeds", "York"], ORDERS))
    evidence = evidence_of(orders, staffing_of_every_site(orders, rng))
    assert evidence.order_sign in (links.CANNOT_TELL, links.ABOVE_SHUFFLED)
    assert marked(evidence) == []


def test_a_right_key_of_rows_with_only_a_date_isn_t_marked() -> None:
    orders = orders_over_a_year(np.random.default_rng(32))
    bakes = pd.DataFrame({"order_id": orders["order_id"],
                          "baked": orders["shipped"].dt.normalize()})
    evidence = evidence_of(orders, bakes)
    assert evidence.rows_known_before == ORDERS
    assert evidence.order_sign == links.ABOVE_SHUFFLED
    assert marked(evidence) == []


def test_a_key_whose_rows_come_after_the_outcome_is_marked_but_not_as_chance() -> None:
    rng = np.random.default_rng(24)
    orders = orders_over_a_year(rng)
    bakes = bakes_of(orders, rng)
    evidence = evidence_of(orders, bakes.assign(baked=bakes["baked"] + 3 * DAY))
    assert evidence.order_sign == links.BELOW_SHUFFLED
    text = the_mark(evidence, links.NO_BETTER_THAN_SHUFFLED)
    assert "chance" not in text
    assert "after the cutoff" in text


def test_kinds_of_row_that_run_opposite_ways_are_not_called_chance() -> None:
    rng = np.random.default_rng(25)
    orders = orders_over_a_year(rng)
    bakes = bakes_of(orders, rng)
    is_rework = (bakes["line"] == "B").to_numpy()
    bakes.loc[is_rework, "baked"] += 3 * DAY
    evidence = evidence_of(orders, bakes)
    assert evidence.order_sign == links.KINDS_DIFFER
    assert marked(evidence) == [links.TWO_PROCESSES]


def test_the_evidence_says_that_coverage_doesn_t_prove_a_key() -> None:
    rng = np.random.default_rng(3)
    orders = orders_over_a_year(rng)
    evidence = evidence_of(orders, bakes_of(orders.iloc[:1_500], rng))
    assert BAKES in evidence.text
    assert "order_id" in evidence.text
    assert "1,500" in evidence.text
    assert "2,000" in evidence.text
    assert "doesn't show that a key is right" in evidence.text
    assert "shuffled" in evidence.text


def test_values_said_to_be_fixed_have_no_order_to_show() -> None:
    orders = pd.DataFrame({"order_id": ["A-01", "A-02"], "shipped": times_of(NOON, NOON)})
    weights = pd.DataFrame({"order_id": ["A-01", "B-01"], "weight": [1.0, 2.0]})
    evidence = links.evidence_of(a_link(fixed=True), orders, weights,
                                 links.cutoffs_of(orders, "shipped", None), seed=16)
    assert evidence.rows_matched == 1
    assert evidence.in_order_share is None
    assert evidence.shuffled_in_order_share is None
    assert "1 Target row can read a row, since the Run file says" in evidence.text
    assert "known before the cutoff" not in evidence.text


def test_the_same_seed_gives_the_same_evidence_and_changes_no_table() -> None:
    rng = np.random.default_rng(4)
    orders = orders_over_a_year(rng)
    bakes = bakes_of(orders, rng)
    before = orders.copy(), bakes.copy()
    assert evidence_of(orders, bakes) == evidence_of(orders, bakes)
    pd.testing.assert_frame_equal(orders, before[0])
    pd.testing.assert_frame_equal(bakes, before[1])


# --- What looks wrong, marked and never repaired ----------------------------------------------


def marked(evidence: links.LinkEvidence) -> list[str]:
    return [mark.kind for mark in evidence.marks]


def the_mark(evidence: links.LinkEvidence, kind: str) -> str:
    """The text of the only mark, of `kind`, which leaves the repair to a Cleaning script."""
    [mark] = evidence.marks
    assert mark.kind == kind
    assert BAKES in mark.text
    assert "Cleaning script" in mark.text
    return mark.text


@pytest.mark.parametrize("rewrite", [
    pytest.param(str.lower, id="case"),
    pytest.param(lambda key: key.replace("-", " "), id="separator"),
    pytest.param(lambda key: f"A-{int(key[2:])}", id="leading zeros"),
])
def test_keys_written_two_ways_are_marked_not_matched(rewrite: Callable[[str], str]) -> None:
    rng = np.random.default_rng(5)
    orders = orders_over_a_year(rng)
    bakes = bakes_of(orders, rng)
    bakes["order_id"] = [rewrite(key) if number < 300 else key
                         for number, key in enumerate(bakes["order_id"])]
    evidence = evidence_of(orders, bakes)
    text = the_mark(evidence, links.WRITTEN_TWO_WAYS)
    assert "300" in text
    assert any(key in text and rewrite(key) in text for key in orders["order_id"][:300])
    assert evidence.rows_matched == ORDERS - 300


def test_only_the_key_written_two_ways_is_marked_in_a_link_of_two() -> None:
    rng = np.random.default_rng(6)
    orders = orders_over_a_year(rng).assign(site=rng.choice(["Leeds", "York"], ORDERS))
    bakes = bakes_of(orders, rng)
    bakes["site"] = orders["site"].str.upper()
    text = the_mark(evidence_of(orders, bakes, keys=["order_id", "site"]),
                    links.WRITTEN_TWO_WAYS)
    assert "LEEDS" in text or "YORK" in text


@pytest.mark.parametrize("in_bakes", [True, False], ids=["bakes", "orders"])
def test_a_second_spelling_beside_the_matching_one_is_marked(in_bakes: bool) -> None:
    rng = np.random.default_rng(18)
    orders = orders_over_a_year(rng)
    bakes = bakes_of(orders, rng)
    table = bakes if in_bakes else orders
    again = table.iloc[:40].assign(order_id=table["order_id"].iloc[:40].str.lower())
    table = pd.concat([table, again], ignore_index=True)
    evidence = evidence_of(orders, table) if in_bakes else evidence_of(table, bakes)
    text = the_mark(evidence, links.WRITTEN_TWO_WAYS)
    assert "40 keys" in text
    assert any(key.lower() in text and key in text for key in orders["order_id"][:40])
    assert evidence.rows_matched == ORDERS


def test_numbered_pieces_that_only_look_alike_are_not_marked() -> None:
    # Lot 1's piece 23 and lot 12's piece 3 are two things, and both datasets hold both.
    keys = [f"{lot}-{piece}" for lot in range(1, 41) for piece in range(1, 41)]
    orders = pd.DataFrame({"order_id": keys[:1_200], "shipped": times_of(*[NOON] * 1_200)})
    bakes = pd.DataFrame({"order_id": keys, "baked": times_of(*["2026-01-01 08:00"] * 1_600)})
    assert marked(evidence_of(orders, bakes)) == []


def test_keys_used_again_long_after_are_marked() -> None:
    rng = np.random.default_rng(7)
    orders = orders_over_a_year(rng)
    bakes = bakes_of(orders, rng, each=3)
    # Sixty orders' numbers were given to other orders two years before.
    again = bakes.iloc[:60].assign(baked=bakes["baked"].iloc[:60] - 730 * DAY)
    text = the_mark(evidence_of(orders, pd.concat([bakes, again], ignore_index=True)),
                    links.REUSED)
    assert "60" in text


def test_a_column_filled_for_one_kind_of_row_alone_marks_two_processes() -> None:
    rng = np.random.default_rng(8)
    orders = orders_over_a_year(rng)
    bakes = bakes_of(orders, rng)
    is_rework = bakes["line"] == "B"
    bakes["temp"] = bakes["temp"].mask(is_rework)
    bakes["rework_hours"] = pd.Series(rng.normal(5, 1, ORDERS)).where(is_rework)
    text = the_mark(evidence_of(orders, bakes), links.TWO_PROCESSES)
    assert "line" in text
    assert "temp" in text or "rework_hours" in text


def test_a_kind_of_row_that_comes_after_the_outcome_marks_two_processes() -> None:
    rng = np.random.default_rng(9)
    orders = orders_over_a_year(rng)
    bakes = bakes_of(orders, rng)
    is_rework = (bakes["line"] == "B").to_numpy()
    bakes.loc[is_rework, "baked"] = orders["shipped"].to_numpy()[is_rework] + DAY
    assert "line" in the_mark(evidence_of(orders, bakes), links.TWO_PROCESSES)


def one_bake_each(orders: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    return bakes_of(orders, rng)


def several_bakes_with_uneven_gaps(orders: pd.DataFrame, rng: np.random.Generator
                                   ) -> pd.DataFrame:
    bakes = bakes_of(orders, rng, each=4)
    before = (rng.exponential(36, len(bakes)) * 3600).astype("timedelta64[s]")
    shipped = np.tile(orders["shipped"].to_numpy(), 4)
    return bakes.assign(baked=shipped - HOUR - before)


def values_missing_in_every_kind_of_row(orders: pd.DataFrame, rng: np.random.Generator
                                        ) -> pd.DataFrame:
    bakes = bakes_of(orders, rng)
    bakes["temp"] = bakes["temp"].mask(rng.uniform(size=len(bakes)) < 0.4)
    # Four rows of a rare line happen to have none: too few to say anything.
    bakes.loc[:3, "line"] = "C"
    bakes.loc[:3, "temp"] = np.nan
    return bakes


def bakes_of_some_orders(orders: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    others = orders.assign(order_id="B" + orders["order_id"].str[1:])
    return pd.concat([bakes_of(orders.iloc[:1_200], rng), bakes_of(others, rng)],
                     ignore_index=True)


@pytest.mark.parametrize("make", [one_bake_each, several_bakes_with_uneven_gaps,
                                  values_missing_in_every_kind_of_row, bakes_of_some_orders])
@pytest.mark.parametrize("seed", [10, 11, 12])
def test_clean_data_is_not_marked(
        make: Callable[[pd.DataFrame, np.random.Generator], pd.DataFrame], seed: int) -> None:
    rng = np.random.default_rng(seed)
    orders = orders_over_a_year(rng)
    assert marked(evidence_of(orders, make(orders, rng))) == []


def test_a_key_that_repeats_every_day_is_not_marked_as_reused() -> None:
    rng = np.random.default_rng(13)
    orders = orders_over_a_year(rng).assign(site=rng.choice(["Leeds", "York"], ORDERS))
    days = np.datetime64("2025-01-01T06:00:00", "s") + np.arange(365) * DAY
    staffing = pd.DataFrame({"site": np.repeat(["Leeds", "York"], 365),
                             "baked": np.tile(days, 2), "staff": rng.integers(5, 15, 730)})
    assert marked(evidence_of(orders, staffing, keys=["site"])) == []


# --- Time and memory --------------------------------------------------------------------------


def many_orders_and_bakes(count: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """`count` orders, and two bakes of each in no order, keyed as a Clean dataset holds keys:
    codes into the different ones."""
    rng = np.random.default_rng(17)
    keys = np.array([f"A-{number:07d}" for number in range(count)], dtype=object)
    codes = rng.permutation(np.tile(np.arange(count), 2))
    shipped = np.datetime64("2025-01-01T12:00:00", "s") + (
        rng.integers(0, 365 * 86_400, count).astype("timedelta64[s]"))
    orders = pd.DataFrame({"order_id": pd.Categorical.from_codes(np.arange(count), keys),
                           "shipped": shipped})
    bakes = pd.DataFrame({"order_id": pd.Categorical.from_codes(codes, keys.copy()),
                          "baked": shipped[codes] - rng.integers(3600, 86_400, 2 * count
                                                                 ).astype("timedelta64[s]"),
                          "line": pd.Categorical(rng.choice(["A", "B"], 2 * count)),
                          "temp": rng.normal(size=2 * count)})
    return orders, bakes


@pytest.mark.scaling
def test_reading_a_link_scales_with_the_rows() -> None:
    def job_at(count: int) -> Callable[[], links.Matches]:
        orders, bakes = many_orders_and_bakes(count)
        cutoffs = links.cutoffs_of(orders, "shipped", None)

        def read() -> links.Matches:
            return links.matches_of(a_link(), orders, bakes, cutoffs, time_column="baked")

        assert (read().counts == 2).all()
        return read

    # The rows' sort and the look-up of their keys, in memory that no cache holds, take 2.2 to
    # 2.4 times as long for twice the rows on a quiet machine.
    scaling.check_time_scales(job_at, scaling.ROWS, turns=12)
    # For each order and its two bakes: their codes, times and places, sorted, and the table
    # that matches the two datasets' different keys.
    scaling.check_peak_grows_at_most(job_at, scaling.ROWS, scaling.COLUMN_COPIES_BYTES)


@pytest.mark.scaling
def test_a_link_s_evidence_scales_with_the_rows() -> None:
    def job_at(count: int) -> Callable[[], links.LinkEvidence]:
        orders, bakes = many_orders_and_bakes(count)

        def show() -> links.LinkEvidence:
            return evidence_of(orders, bakes)

        assert show().rows_matched == count
        return show

    scaling.check_time_scales(job_at, scaling.ROWS)
    # The reader's own, and a few numbers a row for the shuffled keys and the checks.
    scaling.check_peak_grows_at_most(job_at, scaling.ROWS, 2 * scaling.COLUMN_COPIES_BYTES)


def summing_up(count: int, columns: int) -> Callable[[], list[links.Summary]]:
    """The summaries of that many number columns over the two bakes of each of `count`
    orders."""
    orders, bakes = many_orders_and_bakes(count)
    cutoffs = links.cutoffs_of(orders, "shipped", None)
    matches = links.matches_of(a_link(), orders, bakes, cutoffs, time_column="baked")
    rng = np.random.default_rng(23)
    numbers = {f"temp_{number}": rng.normal(size=len(bakes)) for number in range(columns)}

    def sum_up() -> list[links.Summary]:
        return links.summaries_of(matches, numbers, bakes["baked"], cutoffs, in_days=False)

    # Three of each number column, the count and the time since the last.
    assert len(sum_up()) == 3 * columns + 2
    return sum_up


@pytest.mark.scaling
def test_summing_up_a_link_s_rows_scales_with_the_rows() -> None:
    def job_at(count: int) -> Callable[[], list[links.Summary]]:
        return summing_up(count, columns=1)

    scaling.check_time_scales(job_at, scaling.ROWS)
    scaling.check_peak_grows_at_most(job_at, scaling.ROWS, scaling.COLUMN_COPIES_BYTES)


@pytest.mark.scaling
def test_summing_up_a_link_s_rows_scales_with_its_number_columns() -> None:
    orders = 50_000

    def job_at(columns: int) -> Callable[[], list[links.Summary]]:
        return summing_up(orders, columns)

    scaling.check_time_scales(job_at, (8, 16))
    # Each column more holds its three summaries, a number an order each, and nothing it was
    # worked out from.
    scaling.check_peak_grows_at_most(job_at, (8, 16), 3 * 8 * orders + 10_000)


def a_wide_link(*, keys: int = 1, kinds: int = 1, gapped: int = 1) -> Callable[[], object]:
    """A link's evidence over 50,000 orders and two bakes of each, with that many key columns,
    columns of kinds and columns with gaps."""
    rng = np.random.default_rng(19)
    orders, bakes = many_orders_and_bakes(50_000)
    names = ["order_id"]
    for number in range(1, keys):
        names.append(f"key_{number}")
        for table in (orders, bakes):
            table[names[-1]] = table["order_id"]
    for number in range(kinds):
        bakes[f"kind_{number}"] = pd.Categorical(rng.choice(["A", "B", "C"], len(bakes)))
    for number in range(gapped):
        values = rng.normal(size=len(bakes))
        bakes[f"gapped_{number}"] = np.where(rng.uniform(size=len(bakes)) < 0.4, np.nan, values)
    return lambda: evidence_of(orders, bakes, keys=names)


@pytest.mark.scaling
@pytest.mark.parametrize(("count_of", "counts"), [
    ("keys", (2, 4)), ("kinds", (8, 16)), ("gapped", (8, 16))])
def test_a_link_s_evidence_scales_with_its_columns(count_of: str, counts: tuple[int, int]
                                                   ) -> None:
    def job_at(count: int) -> Callable[[], object]:
        return a_wide_link(**{count_of: count})

    scaling.check_time_scales(job_at, counts)
    scaling.check_peak_flat(job_at, counts)


# --- The order in which the datasets are added as Nodes ---------------------------------------


def a_graph(places: dict[str, list[str]], edges: list[tuple[str, str]]) -> graph.CausalGraph:
    """A graph whose Nodes, by name, each measure the datasets listed."""
    nodes = [graph.Node(name=name, datasets=[
        graph.AttachedDataset(dataset=dataset, unit_key="order_id", columns=[f"{name}_value"])
        for dataset in datasets]) for name, datasets in places.items()]
    return graph.CausalGraph(version="causal-graph-1", nodes=nodes, edges=edges)


# Mixes are typically known 6 hours before the cutoff and bakes 48; sites never change.
LINK_RECORDS = [{"dataset": "mixes", "known_at": "mixed_at", "typical_lead_hours": 6.0},
                {"dataset": "sites", "known_at": None, "typical_lead_hours": None},
                {"dataset": "bakes", "known_at": "baked_at", "typical_lead_hours": 48.0}]


ALL_READ = {"sites", "bakes", "mixes", "orders"}


@pytest.mark.parametrize(("graphs", "read", "expected", "set_by"), [
    ([], ALL_READ, ["sites", "bakes", "mixes", "orders"], None),
    # The bakes have a second Node after the mixes, so they stand after them; nothing is drawn
    # to or from the sites, which keep time's place.
    ([a_graph({"Bake": ["bakes"], "Mix": ["mixes"], "Cool": ["bakes"], "Site": ["sites"],
               "Order": ["orders"]},
              [("Bake", "Mix"), ("Mix", "Cool"), ("Cool", "Order")])],
     ALL_READ, ["sites", "mixes", "bakes", "orders"], "causal-graph-1"),
    # A graph with no Node for the sites doesn't say where they stand, which matters only to a
    # model that reads them.
    ([a_graph({"Mix": ["mixes"], "Bake": ["bakes"], "Order": ["orders"]},
              [("Mix", "Bake"), ("Bake", "Order")])],
     ALL_READ, ["sites", "bakes", "mixes", "orders"], None),
    ([a_graph({"Mix": ["mixes"], "Bake": ["bakes"], "Order": ["orders"]},
              [("Mix", "Bake"), ("Bake", "Order")])],
     {"bakes", "mixes", "orders"}, ["mixes", "bakes", "orders"], "causal-graph-1")])
def test_the_nodes_order_is_the_graph_s_that_names_all_a_model_reads_else_time_s(
        graphs: list[graph.CausalGraph], read: set[str], expected: list[str],
        set_by: str | None) -> None:
    orders = links.node_orders_of("orders", LINK_RECORDS, graphs)
    assert links.node_order_of(orders, read) == (expected, set_by)


def test_a_typical_lead_is_the_median_over_the_rows_that_read_a_value() -> None:
    known = times_of("2024-01-01 00:00:00", "2024-01-01 12:00:00")
    cutoffs = cutoffs_at("2024-01-02 00:00:00", "2024-01-02 00:00:00", "2024-01-09 00:00:00")
    assert links.typical_lead_of(known, np.array([0, 1, -1]), cutoffs) == 18.0
    assert links.typical_lead_of(known, np.array([-1, -1, -1]), cutoffs) is None
