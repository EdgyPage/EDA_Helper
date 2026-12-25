"""Checking and searching a Causal graph against the data, `eda_helper/graph_data.py`.

Every test draws its data from a graph it makes itself, so what the data should say is known:
the partial correlation held to the textbook formula on normal scores and binned adjustment
done by hand; a true graph's check not contradicted and a false one's failing the right
independence; the tiered PC-stable search recovering 30-column skeletons as rows grow;
the time limit stopping it; keyless Nodes tested on day-level rows; later Nodes tested
on the Units that reached them; and the memory the table holds.
"""

from __future__ import annotations

import dataclasses
import itertools
import re
import tracemalloc
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from scipy import stats

from eda_helper import graph_data
from eda_helper.refusals import Refused
from scaling import check_time_scales

# The five kinds of column each Node of the 30-column graph holds, as the column cache stores
# them: a measure, a skewed measure, a yes/no, an ordinal of 5 levels and a category of 4.
KINDS = ["normal", "skewed", "yes/no", "ordinal", "category"]
NODES = ["Order", "Pick", "Pack", "Ship", "Deliver", "Outcome"]


# --- Synthetic data from known graphs -----------------------------------------------------

def _normal_scores(values: np.ndarray) -> np.ndarray:
    """Van der Waerden's normal scores of `values`, by hand: the normal quantile of each value's
    rank over n + 1, ties given their average rank."""
    return stats.norm.ppf(stats.rankdata(values) / (len(values) + 1))


def _residuals(values: np.ndarray, design: np.ndarray) -> np.ndarray:
    """What least squares on `design` (a constant added) leaves of `values`."""
    with_constant = np.column_stack([np.ones(len(values)), design])
    coefficients, *_ = np.linalg.lstsq(with_constant, values, rcond=None)
    return values - with_constant @ coefficients


def _dummies(codes: np.ndarray) -> np.ndarray:
    """One 0/1 column for each value of `codes` but the first."""
    values = np.unique(codes)
    return np.column_stack([(codes == value).astype(float) for value in values[1:]])


def _decile_bins(values: np.ndarray) -> np.ndarray:
    """Each value's tenth of `values`, by hand: 0 below the 10th percentile, 9 from the 90th."""
    edges = np.quantile(values, np.arange(1, 10) / 10)
    return np.searchsorted(edges, values, side="right")


def _graph_columns(rows: int, seed: int) -> tuple[dict[str, np.ndarray], dict[str, list[str]],
                                                  list[str], set[frozenset[str]]]:
    """Columns drawn from a known Causal graph of 6 Nodes in time order, 5 columns each (one of
    each of KINDS, in a shuffled order inside the Node), 30 in all. Returns the columns, each
    Node's columns, the category columns, and the true links between columns.

    Each column after the first has a parent earlier in its own Node (half the time) and one or
    two in earlier Nodes. A child reads each parent's value as stored (a skewed parent on its
    log scale; a category parent through a table of level effects), weighted 0.3 to 0.5 with a
    random sign, plus normal noise, then is made into its kind."""
    rng = np.random.default_rng(seed)
    order = [(node, kind) for node in NODES for kind in rng.permutation(KINDS)]
    names = [f"{node.lower()}_{kind.replace('/', '_')}" for node, kind in order]
    nodes = {node: [name for name, (of, _) in zip(names, order, strict=True) if of == node]
             for node in NODES}
    columns: dict[str, np.ndarray] = {}
    signals: dict[str, np.ndarray] = {}
    links: set[frozenset[str]] = set()
    for index, (name, (node, kind)) in enumerate(zip(names, order, strict=True)):
        parents = _parents_drawn(rng, names, order, index, node)
        latent = rng.normal(0.0, 1.0, rows)
        for parent in parents:
            latent += rng.choice([-1.0, 1.0]) * rng.uniform(0.3, 0.5) * signals[parent]
            links.add(frozenset((parent, name)))
        columns[name], signals[name] = _made_into(kind, latent, rng)
    category = [name for name, (_, kind) in zip(names, order, strict=True)
                if kind == "category"]
    return columns, nodes, category, links


def _parents_drawn(rng: np.random.Generator, names: list[str], order: list[tuple[str, str]],
                   index: int, node: str) -> list[str]:
    """A column's parents: one earlier in its own Node half the time, and one or two in the
    Nodes before it."""
    same = [names[i] for i in range(index) if order[i][0] == node]
    earlier = [names[i] for i in range(index) if order[i][0] != node]
    parents = []
    if same and rng.uniform() < 0.5:
        parents.append(str(rng.choice(same)))
    if earlier:
        chosen = rng.choice(earlier, rng.integers(1, 3), replace=False)
        parents += [str(name) for name in chosen]
    return parents


def _made_into(kind: str, latent: np.ndarray,
               rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """The column of `kind` made from `latent`, as the column cache stores it, and the signal
    a child of it reads, standardized."""
    if kind == "normal":
        return latent, _standardized(latent)
    if kind == "skewed":
        return np.exp(0.6 * latent), _standardized(latent)
    if kind == "yes/no":
        codes = (latent > np.quantile(latent, 0.7)).astype(np.int8)
        return codes, _standardized(codes.astype(float))
    shares = [0.25, 0.5, 0.75]
    if kind == "ordinal":
        shares = [0.2, 0.4, 0.6, 0.8]
    cuts = np.quantile(latent, shares)
    codes = np.searchsorted(cuts, latent).astype(np.int8)
    if kind == "ordinal":
        return codes, _standardized(codes.astype(float))
    labels = rng.permutation(4).astype(np.int8)
    effects = np.array([-1.0, 1.2, 0.3, -0.6])
    return labels[codes], _standardized(effects[labels[codes]])


def _standardized(values: np.ndarray) -> np.ndarray:
    return (values - values.mean()) / values.std()


def _node_links(links: set[frozenset[str]],
                nodes: dict[str, list[str]]) -> set[tuple[str, str]]:
    """The links between Nodes the column links make, each from the earlier Node."""
    node_of = {column: node for node, columns in nodes.items() for column in columns}
    found = set()
    for link in links:
        first, second = sorted(link, key=lambda column: NODES.index(node_of[column]))
        if node_of[first] != node_of[second]:
            found.add((node_of[first], node_of[second]))
    return found


def _chain(rows: int, seed: int) -> dict[str, np.ndarray]:
    """Three measures in a chain, x → m → y, each link strong, and z unrelated to all."""
    rng = np.random.default_rng(seed)
    x = rng.normal(0.0, 1.0, rows)
    m = 0.6 * x + rng.normal(0.0, 1.0, rows)
    y = 0.6 * m + rng.normal(0.0, 1.0, rows)
    return {"x": x, "m": m, "y": y, "z": rng.normal(0.0, 1.0, rows)}


CHAIN_NODES = {"First": ["x"], "Middle": ["m"], "Last": ["y"], "Apart": ["z"]}


# --- The table and its partial correlation ----------------------------------------------

def test_normal_scores_put_ties_at_the_mean_of_their_ranks() -> None:
    values = np.array([5.0, 2.0, 7.0, 2.0, 10.0])
    expected = stats.norm.ppf(np.array([3.0, 1.5, 4.0, 1.5, 5.0]) / 6)

    assert graph_data.normal_scores_of(values) == pytest.approx(expected)


def test_with_no_set_the_strength_is_the_correlation_of_normal_scores() -> None:
    columns = _chain(5000, seed=1)
    table = graph_data.cross_product_table(columns, CHAIN_NODES, nominal=[], part="Training",
                                           level=0.95)
    measured = graph_data.partial_correlation(table, ["x"], ["m"], [])
    expected = abs(np.corrcoef(_normal_scores(columns["x"]),
                               _normal_scores(columns["m"]))[0, 1])
    assert measured.strength == pytest.approx(expected, abs=1e-9)
    assert measured.rows == 5000
    assert measured.rows_are == "Units"


def test_a_set_column_of_few_values_is_adjusted_by_each_of_its_values() -> None:
    # x and y both follow an ordinal z of 3 levels and nothing else: given z they are apart,
    # and the strength is the correlation of what z's levels leave of their normal scores.
    rng = np.random.default_rng(2)
    z = rng.integers(0, 3, 8000).astype(np.int8)
    x = z + rng.normal(0.0, 1.0, 8000)
    y = 2.0 * z + rng.normal(0.0, 1.0, 8000)
    table = graph_data.cross_product_table({"x": x, "y": y, "z": z},
                                           {"Z": ["z"], "X": ["x"], "Y": ["y"]}, nominal=[],
                                           part="Training", level=0.95)
    given = graph_data.partial_correlation(table, ["x"], ["y"], ["z"])
    expected = abs(np.corrcoef(_residuals(_normal_scores(x), _dummies(z)),
                               _residuals(_normal_scores(y), _dummies(z)))[0, 1])
    assert given.strength == pytest.approx(expected, abs=1e-9)
    assert given.strength < 0.05
    assert graph_data.partial_correlation(table, ["x"], ["y"], []).strength > 0.4


def test_a_set_column_of_many_values_is_adjusted_as_a_line_and_in_ten_bins() -> None:
    # x and y each follow z through a curve no straight line removes; a straight line in z's
    # normal scores and ten bins of z together do, near enough, and the strength is what they
    # leave, done by hand.
    rng = np.random.default_rng(3)
    z = rng.normal(0.0, 1.0, 20_000)
    x = np.abs(z) + rng.normal(0.0, 0.3, 20_000)
    y = z ** 2 + rng.normal(0.0, 0.3, 20_000)
    table = graph_data.cross_product_table({"x": x, "y": y, "z": z},
                                           {"Z": ["z"], "X": ["x"], "Y": ["y"]}, nominal=[],
                                           part="Training", level=0.95)
    given = graph_data.partial_correlation(table, ["x"], ["y"], ["z"])
    held = np.column_stack([_normal_scores(z), _dummies(_decile_bins(z))])
    expected = abs(np.corrcoef(_residuals(_normal_scores(x), held),
                               _residuals(_normal_scores(y), held))[0, 1])
    assert given.strength == pytest.approx(expected, abs=1e-9)
    assert graph_data.partial_correlation(table, ["x"], ["y"], []).strength > 0.6
    assert given.adjusted_in == {"z": 10}


def _strong_chain(rows: int, seed: int, curved: bool) -> dict[str, np.ndarray]:
    """x → m → y with strong links: m correlates 0.7 with x, and y 0.8 with m, through a
    straight line or, where `curved`, through a curve that bends at m's top."""
    rng = np.random.default_rng(seed)
    x = rng.normal(0.0, 1.0, rows)
    m = 0.7 * x + np.sqrt(1 - 0.7**2) * rng.normal(0.0, 1.0, rows)
    follows = m
    if curved:
        follows = m + 0.3 * np.maximum(m, 0.0) ** 2
    y = 0.8 * follows / follows.std() + np.sqrt(1 - 0.8**2) * rng.normal(0.0, 1.0, rows)
    return {"x": x, "m": m, "y": y}


@pytest.mark.parametrize("curved", [False, True])
def test_a_strong_chain_s_ends_read_apart_given_its_middle(curved: bool) -> None:
    # Ten bins of m alone leave m varying inside each bin, most in the open-ended top and
    # bottom bins, and in a chain this strong that left about 0.05 between x and y (build
    # 15), above the 0.02 threshold. With m's normal score held as well, little is left.
    table = graph_data.cross_product_table(_strong_chain(200_000, seed=31, curved=curved),
                                           {"First": ["x"], "Middle": ["m"], "Last": ["y"]},
                                           nominal=[], part="Validation", level=0.95)
    assert graph_data.partial_correlation(table, ["x"], ["y"], []).strength > 0.5
    given = graph_data.partial_correlation(table, ["x"], ["y"], ["m"])
    assert given.strength < 0.005
    assert given.strength < given.threshold


def test_the_strength_carries_its_interval_its_noise_floor_and_the_threshold_used() -> None:
    columns = _chain(2000, seed=4)
    table = graph_data.cross_product_table(columns, CHAIN_NODES, nominal=[], part="Training",
                                           level=0.95)
    measured = graph_data.partial_correlation(table, ["x"], ["y"], ["m"])
    assert measured.low <= measured.strength <= measured.high
    assert measured.low >= 0.0
    # Fisher's z: the normal's 97.5th percentile (about 1.96) standard errors of
    # 1 / sqrt(n - |set| - 3) either side, the set here being m's normal score and its 9 bin
    # columns; the low end is held at 0, the strength's floor.
    z = np.arctanh(measured.strength)
    reach = stats.norm.ppf(0.975) / np.sqrt(2000 - 10 - 3)
    assert measured.high == pytest.approx(np.tanh(z + reach))
    assert measured.low == pytest.approx(max(0.0, np.tanh(z - reach)))
    # Two single columns: a floor of 2 / sqrt(n - the set's size and the constant), and a
    # threshold never below twice it, here above 0.02.
    assert measured.noise_floor == pytest.approx(2 / np.sqrt(2000 - 11))
    assert measured.threshold == pytest.approx(2 * measured.noise_floor)
    assert not hasattr(measured, "p_value")


@pytest.mark.parametrize("level", [0.90, 0.99])
def test_the_strength_s_interval_is_at_the_run_s_level(level: float) -> None:
    columns = _chain(5000, seed=1)
    table = graph_data.cross_product_table(columns, CHAIN_NODES, nominal=[], part="Training",
                                           level=level)
    measured = graph_data.partial_correlation(table, ["x"], ["m"], [])
    reach = stats.norm.ppf(1 - (1 - level) / 2) / np.sqrt(5000 - 0 - 3)
    z = np.arctanh(measured.strength)
    assert measured.low > 0.0
    assert (measured.low, measured.high) == pytest.approx((np.tanh(z - reach),
                                                           np.tanh(z + reach)))
    assert f"({level:.0%} interval " in graph_data.strength_text(measured)



def test_a_category_enters_as_one_column_for_each_level_but_the_first() -> None:
    # y follows a category's levels in no order a ranking of its codes could see.
    rng = np.random.default_rng(5)
    site = rng.integers(0, 4, 10_000).astype(np.int8)
    y = np.array([0.0, 2.0, -2.0, 0.1])[site] + rng.normal(0.0, 1.0, 10_000)
    nodes = {"Site": ["site"], "Revenue": ["y"]}
    as_category = graph_data.cross_product_table({"site": site, "y": y}, nodes,
                                                 nominal=["site"], part="Training", level=0.95)
    as_ordered = graph_data.cross_product_table({"site": site, "y": y}, nodes, nominal=[],
                                                part="Training", level=0.95)
    assert len(as_category.units.tested["site"]) == 3
    assert graph_data.partial_correlation(as_category, ["site"], ["y"], []).strength > 0.7
    assert graph_data.partial_correlation(as_ordered, ["site"], ["y"], []).strength < 0.3


def test_a_set_of_one_value_too_many_for_the_rows_is_not_testable() -> None:
    columns = _chain(40, seed=6)
    table = graph_data.cross_product_table(columns, CHAIN_NODES, nominal=[], part="Training",
                                           level=0.95)
    measured = graph_data.partial_correlation(table, ["x"], ["y"], ["m", "z"])
    assert np.isnan(measured.strength)
    assert "too few" in measured.why_not_testable


def test_a_column_not_in_any_node_is_refused() -> None:
    columns = _chain(100, seed=7)
    with pytest.raises(Refused, match="w"):
        graph_data.cross_product_table(columns, {**CHAIN_NODES, "Extra": ["w"]}, nominal=[],
                                       part="Training", level=0.95)
    table = graph_data.cross_product_table(columns, CHAIN_NODES, nominal=[], part="Training",
                                           level=0.95)
    with pytest.raises(Refused, match="w"):
        graph_data.partial_correlation(table, ["x"], ["w"], [])


def test_a_date_column_is_refused_with_what_to_give_instead() -> None:
    columns = {**_chain(100, seed=8),
               "day": np.datetime64("2025-01-01") + np.arange(100).astype("timedelta64[D]")}
    with pytest.raises(Refused, match="day"):
        graph_data.cross_product_table(columns, {**CHAIN_NODES, "When": ["day"]}, nominal=[],
                                       part="Training", level=0.95)


def test_a_strength_in_words_writes_its_numbers_as_a_report_does() -> None:
    # As every number a person reads: four significant figures, thousands separated.
    measured = graph_data.PartialCorrelation(
        first=["x"], second=["y"], given=[], strength=0.12345, low=0.0001234, high=0.2,
        level=0.95, noise_floor=0.01, threshold=0.02, rows=1234, rows_are="Units",
        part="Training", among_units_that_reached=None, adjusted_in={})
    assert graph_data.strength_text(measured) == (
        "strength 0.1235 (95% interval below 0.001 to 0.2) given nothing else, "
        "on 1,234 Units of the Training part")


# --- Later Nodes, and keyless Nodes -------------------------------------------------------

def test_tests_on_a_later_node_use_only_the_units_that_reached_it_and_say_so() -> None:
    columns = _chain(6000, seed=9)
    reached = np.random.default_rng(9).uniform(size=6000) < 0.6
    columns["y"] = np.where(reached, columns["y"], np.nan)
    table = graph_data.cross_product_table(columns, CHAIN_NODES, nominal=[], part="Training",
                                           level=0.95)
    early = graph_data.partial_correlation(table, ["x"], ["m"], [])
    late = graph_data.partial_correlation(table, ["x"], ["y"], ["m"])
    assert early.rows == 6000 and early.among_units_that_reached is None
    assert late.rows == int(reached.sum())
    assert late.among_units_that_reached == "Last"
    assert (f"among the {late.rows:,} Units of the Training part that reached Last"
            in graph_data.strength_text(late))
    assert graph_data.measured_on_text(late) == (
        f"among the {late.rows:,} Units of the Training part that reached Last")
    assert graph_data.measured_on_text(early) == "on 6,000 Units of the Training part"


def _staffing_days(seed: int, staffing_matters: bool) -> tuple[dict[str, np.ndarray],
                                                               dict[str, np.ndarray],
                                                               np.ndarray, np.ndarray]:
    """Two years of orders, a few hundred a day, and a keyless staffing count per day. Both
    rise over the two years and dip at weekends; orders' size follows staffing on its day only
    when `staffing_matters`."""
    rng = np.random.default_rng(seed)
    days = np.datetime64("2024-01-01") + np.arange(730).astype("timedelta64[D]")
    day_number = np.arange(730)
    # 2024-01-01 was a Monday, so days 5 and 6 of each week are the weekend.
    calendar = day_number / 365 + np.where(day_number % 7 >= 5, -1.0, 0.0)
    staffing = 20 + 2 * calendar + rng.normal(0.0, 1.0, 730)
    unit_day = rng.integers(0, 730, 200_000)
    size = 1.5 * calendar[unit_day] + rng.normal(0.0, 1.0, 200_000)
    if staffing_matters:
        size += 0.8 * (staffing - 20 - 2 * calendar)[unit_day]
    return {"order_size": size}, {"staff": staffing}, days[unit_day], days


def test_a_keyless_node_is_tested_on_day_rows_adjusted_for_trend_season_and_weekday() -> None:
    units, keyless, unit_days, days = _staffing_days(10, staffing_matters=False)
    nodes = {"Staffing": ["staff"], "Orders": ["order_size"]}
    table = graph_data.cross_product_table(units, nodes, nominal=[], part="Training",
                                           unit_days=unit_days, keyless_columns=keyless,
                                           keyless_days=days, level=0.95)
    apart = graph_data.partial_correlation(table, ["staff"], ["order_size"], [])
    assert apart.rows_are == "days" and apart.rows == 730
    assert apart.strength < apart.threshold
    assert "on 730 days of the Training part" in graph_data.strength_text(apart)
    # The calendar alone relates the two day series strongly, by hand: the adjustment is
    # what brought it below.
    day_codes = (unit_days - days[0]).astype(int)
    daily_size = (np.bincount(day_codes, weights=units["order_size"], minlength=730)
                  / np.bincount(day_codes, minlength=730))
    assert np.corrcoef(daily_size, keyless["staff"])[0, 1] > 0.5
    units, keyless, unit_days, days = _staffing_days(11, staffing_matters=True)
    table = graph_data.cross_product_table(units, nodes, nominal=[], part="Training",
                                           unit_days=unit_days, keyless_columns=keyless,
                                           keyless_days=days, level=0.95)
    assert graph_data.partial_correlation(table, ["staff"], ["order_size"], []).strength > 0.3


def test_a_keyless_node_without_days_is_refused() -> None:
    units, keyless, _, _ = _staffing_days(12, staffing_matters=False)
    with pytest.raises(Refused, match="day"):
        graph_data.cross_product_table(units, {"Staffing": ["staff"], "Orders": ["order_size"]},
                                       nominal=[], part="Training", keyless_columns=keyless,
                                       level=0.95)


# --- The check of a drawn graph -----------------------------------------------------------

def _chain_independences(drawn: list[tuple[str, str]]) -> list[tuple[str, str, list[str]]]:
    """The independences a drawn graph over CHAIN_NODES implies, made by hand here (ticket
    14's function makes them in a run): each unjoined pair, given both Nodes' parents."""
    names = list(CHAIN_NODES)
    parents = {name: [cause for cause, effect in drawn if effect == name] for name in names}
    found = []
    for index, first in enumerate(names):
        for second in names[index + 1:]:
            if (first, second) in drawn or (second, first) in drawn:
                continue
            given = [name for name in names if name in parents[first] + parents[second]]
            found.append((first, second, given))
    return found


def test_a_true_graph_is_not_contradicted() -> None:
    table = graph_data.cross_product_table(_chain(50_000, seed=13), CHAIN_NODES, nominal=[],
                                           part="Validation", level=0.95)
    drawn = [("First", "Middle"), ("Middle", "Last")]
    check = graph_data.graph_check(table, _chain_independences(drawn))
    assert len(check.independences) == 4
    assert not [claim for claim in check.independences if claim.contradicted]
    assert check.sentence.startswith("The drawn graph is not contradicted by the data.")
    # What was looked for: a link of another shape could be there and not show.
    assert "straight-line links" in check.sentence
    passed = check.independences[0].sentence
    assert "as the drawn graph says" not in passed
    assert passed.endswith("below the threshold 0.02: no link as strong as the threshold, so "
                           "this pair doesn't contradict the drawn graph.")


def test_a_graph_missing_a_true_link_fails_that_independence_and_no_other() -> None:
    table = graph_data.cross_product_table(_chain(50_000, seed=14), CHAIN_NODES, nominal=[],
                                           part="Validation", level=0.95)
    drawn = [("Middle", "Last")]
    check = graph_data.graph_check(table, _chain_independences(drawn))
    failed = [claim for claim in check.independences if claim.contradicted]
    assert [(claim.first_node, claim.second_node) for claim in failed] == [("First", "Middle")]
    assert failed[0].sentence.startswith("First and Middle stay related given nothing else")
    assert "which the drawn graph says they shouldn't" in failed[0].sentence
    assert "1 of the 5 independences" in check.sentence
    assert "significant" not in check.sentence + failed[0].sentence


def test_a_check_of_an_unknown_node_is_refused() -> None:
    table = graph_data.cross_product_table(_chain(200, seed=15), CHAIN_NODES, nominal=[],
                                           part="Validation", level=0.95)
    with pytest.raises(Refused, match="Elsewhere"):
        graph_data.graph_check(table, [("First", "Elsewhere", [])])


# --- The search ---------------------------------------------------------------------------

type GraphTables = tuple[graph_data.CrossProductTable, graph_data.CrossProductTable]
type PlantedGraph = tuple[graph_data.CrossProductTable, graph_data.CrossProductTable,
                          dict[str, list[str]], set[frozenset[str]]]

GRAPH_ROWS = (80_000, 160_000)


def _split_graph_tables(columns: dict[str, np.ndarray], nodes: dict[str, list[str]],
                        category: list[str], rows: int) -> GraphTables:
    training_end = rows * 3 // 4
    training = graph_data.cross_product_table(columns, nodes, nominal=category,
                                              part="Training", rows=np.arange(training_end),
                                              level=0.95)
    validation = graph_data.cross_product_table(columns, nodes, nominal=category,
                                                part="Validation",
                                                rows=np.arange(training_end, rows), level=0.95)
    return training, validation


@pytest.fixture(scope="module")
def thirty_columns() -> PlantedGraph:
    """Tables for 120,000 Training and 40,000 Validation rows, Nodes and true links."""
    rows = GRAPH_ROWS[1]
    columns, nodes, category, links = _graph_columns(rows, seed=21)
    return (*_split_graph_tables(columns, nodes, category, rows), nodes, links)


def _graph_table_job_at(rows: int) -> Callable[[], GraphTables]:
    columns, nodes, category, _ = _graph_columns(rows, seed=21)

    def make_tables() -> GraphTables:
        return _split_graph_tables(columns, nodes, category, rows)

    return make_tables


@pytest.mark.scaling
@pytest.mark.slow
def test_building_thirty_column_graph_tables_scales_with_rows() -> None:
    check_time_scales(_graph_table_job_at, GRAPH_ROWS)


@pytest.mark.slow
def test_the_search_recovers_the_planted_skeletons_with_bounded_work_growth(
        thirty_columns: PlantedGraph) -> None:
    smaller = GRAPH_ROWS[0]
    columns, nodes, category, links = _graph_columns(smaller, seed=21)
    small_graph = (*_split_graph_tables(columns, nodes, category, smaller), nodes, links)
    tests_made = []
    for training, validation, nodes, links in (small_graph, thirty_columns):
        search = graph_data.graph_search(training, validation, drawn={})
        assert search.ran and not search.stopped_early
        assert {frozenset((link.first, link.second)) for link in search.column_links} == links
        found = {(link.cause, link.effect) for link in search.node_links}
        assert found == _node_links(links, nodes)
        tests_made.append(search.tests)
    smaller_tests, larger_tests = tests_made
    print(f"Graph tests at {GRAPH_ROWS[0]:,} and {GRAPH_ROWS[1]:,} rows: "
          f"{smaller_tests:,} to {larger_tests:,} ({larger_tests / smaller_tests:.2f}x).")
    assert larger_tests <= 2 * smaller_tests


def test_each_link_found_is_measured_again_on_the_validation_part(
        thirty_columns: PlantedGraph) -> None:
    training, validation, _, _ = thirty_columns
    search = graph_data.graph_search(training, validation, drawn={})
    for link in search.column_links:
        assert link.weakest.part == "Training"
        assert link.validation.part == "Validation"
        assert link.validation.given == link.weakest.given
        assert link.validation.strength > link.weakest.threshold / 2


def test_links_inside_one_node_stay_undirected_and_out_of_the_proposal(
        thirty_columns: PlantedGraph) -> None:
    training, validation, nodes, links = thirty_columns
    search = graph_data.graph_search(training, validation, drawn={})
    node_of = {column: node for node, columns in nodes.items() for column in columns}
    inside = [link for link in search.column_links
              if node_of[link.first] == node_of[link.second]]
    assert inside
    assert all(not link.directed for link in inside)
    assert all(link.directed for link in search.column_links if link not in inside)
    proposed = search.proposal.change["edges"]
    assert all(edge["cause"] != edge["effect"] for edge in proposed)
    assert {(edge["cause"], edge["effect"]) for edge in proposed} == _node_links(links, nodes)


def test_the_proposal_is_a_new_causal_graph_version_with_its_evidence(
        thirty_columns: PlantedGraph) -> None:
    training, validation, _, _ = thirty_columns
    search = graph_data.graph_search(training, validation, drawn={})
    proposal = search.proposal
    assert proposal.step == "graph_search"
    assert proposal.change["nodes"] == NODES
    assert "Training part" in proposal.change["notes"]
    assert "0.02" in proposal.change["notes"]
    assert "new version" in proposal.evidence
    sentence = search.node_links[0].sentence
    assert "or something unmeasured may affect both" in sentence
    assert "; measured again, strength " in sentence
    assert "Units of the Validation part" in sentence


def test_a_drawn_link_the_data_does_not_support_is_listed_in_the_tickets_words(
        thirty_columns: PlantedGraph) -> None:
    training, validation, nodes, links = thirty_columns
    true_links = _node_links(links, nodes)
    later_pairs = [(cause, effect) for cause, effect in itertools.combinations(NODES, 2)]
    missing = [pair for pair in later_pairs if pair not in true_links]
    drawn = sorted(true_links)[:2] + missing[:1]
    search = graph_data.graph_search(training, validation, drawn={"causal-graph-2": drawn})
    sentences = search.not_supported["causal-graph-2"]
    assert len(sentences) == 1
    cause, effect = missing[0]
    assert sentences[0].startswith(
        f"{cause} → {effect} is not supported by the data: strength ")
    assert re.search(r": strength 0\.\d+ \(95% interval 0\.?\d* to 0\.\d+\) given .+, "
                     r"below the threshold 0\.02, on 120,000 Units of the Training part\.$",
                     sentences[0])


def _dense_columns(rows: int, count: int, seed: int) -> tuple[dict[str, np.ndarray],
                                                              dict[str, list[str]]]:
    """`count` measures that all follow one cause nobody measured, so every pair stays related
    given any set: the search's most expensive case, each in a Node of its own."""
    rng = np.random.default_rng(seed)
    hidden = rng.normal(0.0, 1.0, rows)
    columns = {f"c{i:02d}": hidden + rng.normal(0.0, 1.0, rows) for i in range(count)}
    return columns, {f"N{i:02d}": [name] for i, name in enumerate(columns)}


def test_the_time_limit_stops_the_search_and_says_how_deep_it_got(
        monkeypatch: pytest.MonkeyPatch) -> None:
    columns, nodes = _dense_columns(20_000, 30, seed=22)
    training = graph_data.cross_product_table(columns, nodes, nominal=[], part="Training",
                                              level=0.95)
    # Round one needs 435 tests. Round two tries many conditioning sets per pair.
    # Fix the clock and test cost so the deadline falls between the rounds.
    monkeypatch.setattr(graph_data, "time", SimpleNamespace(perf_counter=lambda: 0.0))
    monkeypatch.setattr(graph_data, "_seconds_per_test", lambda *_: 0.001)
    search = graph_data.graph_search(training, training, drawn={}, time_limit_seconds=1.0)
    assert search.ran and search.stopped_early
    assert search.largest_set_tested == 0
    assert search.sentences[0].startswith("The search stopped after testing sets of up to 0 ")
    assert "Links kept were not tested against larger sets" in search.sentences[0]
    assert len(search.column_links) == 30 * 29 // 2


def test_a_limit_too_short_for_the_first_round_tests_each_drawn_link_instead() -> None:
    columns = _chain(20_000, seed=23)
    columns["y"] = np.random.default_rng(99).normal(0.0, 1.0, 20_000)
    table = graph_data.cross_product_table(columns, CHAIN_NODES, nominal=[], part="Training",
                                           level=0.95)
    drawn = {"causal-graph-1": [("First", "Middle"), ("Middle", "Last")]}
    search = graph_data.graph_search(table, table, drawn=drawn, time_limit_seconds=0)
    assert not search.ran
    assert search.proposal is None
    assert search.sentences[0].startswith("The search was not run")
    sentences = search.not_supported["causal-graph-1"]
    assert len(sentences) == 1
    assert sentences[0].startswith("Middle → Last is not supported by the data: strength ")
    assert "given First" not in sentences[0]


# --- Memory -------------------------------------------------------------------------------

def _cached(folder: Path, columns: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """`columns` written as `.npy` files and mapped back without being read, as the column
    cache holds them."""
    for name, values in columns.items():
        np.save(folder / f"{name}.npy", values)
    return {name: np.load(folder / f"{name}.npy", mmap_mode="r") for name in columns}


def test_the_table_holds_a_few_bytes_a_row_a_column_and_one_chunk(tmp_path: Path) -> None:
    # 200,000 rows of 30 columns: the table holds each column's normal scores (4 bytes a row)
    # and bins (1 byte), and one chunk of the basis, never the rows of every column at once in
    # float64. At research v1-27's million rows that is about 150 MB and the chunk, well under
    # its 750 MiB.
    columns, nodes, category, _ = _graph_columns(200_000, seed=24)
    cached = _cached(tmp_path, columns)
    del columns
    tracemalloc.start()
    tracemalloc.reset_peak()
    graph_data.cross_product_table(cached, nodes, nominal=category, part="Training", level=0.95)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert peak < 200_000 * 30 * 8 + 48 * 2 ** 20


def test_every_record_here_is_frozen_and_built_by_name() -> None:
    records = [value for value in vars(graph_data).values()
               if isinstance(value, type) and dataclasses.is_dataclass(value)
               and value.__module__ == graph_data.__name__]
    loose = [record.__name__ for record in records
             if not record.__dataclass_params__.frozen
             or not all(field.kw_only for field in dataclasses.fields(record))]
    assert records
    assert loose == []
