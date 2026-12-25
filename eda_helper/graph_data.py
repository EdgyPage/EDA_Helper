"""Everything that tests a Causal graph against the data, read off one cross-product table:
the partial correlation with binned adjustment, the check of a drawn graph, and the
tiered PC-stable search, proposed as a new graph version.

**The table.** `cross_product_table` reads each column once, over one part of the Split, and
sums the cross-products of a small set of basis columns built from them: one table of a few
hundred columns square, however many rows there are. Every test after that is a small matrix
calculation on the table, so the rows cost one pass and nothing more. A column enters the table
two ways:

- as a column being tested: its normal scores (the normal quantile of its rank, which lets a
  skewed measure, an ordinal and a yes/no share one scale), or for a category, one 0/1 column
  for each of its levels but the most common (its 9 most common levels, and one for the rest);
- as a column being adjusted for (a control column): its normal scores, as a straight line,
  and one 0/1 column for each of its values when it has 10 or fewer, else for each tenth of
  its values (10 bins, fewer when ties merge them). Adjusting for the bins removes any
  step-shaped curve the column has on the others, not only a straight line; the straight line
  removes what the column still does inside each bin, which in a chain of strong links would
  otherwise leave the chain's ends related given its middle. A category adjusts by its levels,
  its 9 most common and one for the rest.

**The test.** `partial_correlation` measures how related two lists of columns stay once a third
list is adjusted for: the largest correlation between what the adjustment leaves of each (for
two single columns, the partial correlation of their normal scores). It is given as a strength
from 0 to 1 with its interval at the run's confidence level, beside the noise floor (the
strength chance alone would give at this many rows) and the threshold it is judged against:
0.02, or twice the noise floor where that is higher. At a million rows every p-value is tiny, so
no p-value is given.

**The check of a drawn graph.** `graph_check` measures each independence a drawn graph
implies (`graph.implied_independences` makes the list); a graph none of whose
independences reaches its threshold is "not contradicted by the data".

**The search.** `graph_search` runs PC-stable's search for links (Colombo and Maathuis 2014)
over the columns, with the Nodes' time order as tiers: it starts with every pair linked and
drops a pair once some set of other columns, none from a later Node, brings its strength below
the threshold, trying sets of 0 columns, then 1, up to 4. It reads the Training part and
measures each link it keeps again on the Validation part. It estimates each round's cost
before starting it and stops at the time limit, saying how far it got. Its links are proposed
at Node level, as a new Causal graph version; links inside one Node have no time order, so
they are shown undirected, as information only.

**Units and days.** The rows are one per Unit. A test that involves a Node whose datasets have
no Unit key (a keyless Node, such as staffing per day) runs instead on one row per day: each
Unit column averaged per day (a category as its share of each level), beside the keyless
Node's values, always adjusted for the calendar (the trend over the dates, as a straight line
and in 10 bins; the season, as the day of the year in 10 bins; and the weekday). A Unit counts
as having reached a Node when it has every column of that Node and of each Node before it; a
test reads only the Units that reached the latest Node it involves, and says so.

Each column comes as the column cache holds it (`cache.cached_column`): a measure as float64,
missing as NaN; a yes/no, ordinal or category as integer codes, missing as -1. A column named
in `nominal` is a category with no order; any other coded column is read in its codes' order.
"""

from __future__ import annotations

import itertools
import math
import time
from collections.abc import Iterator
from dataclasses import dataclass, replace

import numpy as np
from scipy import stats

from .cache import exact_quantiles
from .intervals import (level_text, normal_reach_of, percentile_interval_of, resamples_of,
                        unit_codes_of, unit_count_batches, unit_resampled_intervals_of)
from .records import Proposal
from .refusals import refuse
from .text import duration_text, number_text

# The weakest strength a link may have and still be kept.
THRESHOLD = 0.02
# How many bins a control column is adjusted in, at most.
BINS = 10
# The time limit a search stops at, in seconds, unless the Run file sets another.
TIME_LIMIT_SECONDS = 600
# The largest set of control columns the search tries.
DEEPEST_SET = 4
# A threshold is never below this many noise floors.
FLOORS_IN_A_THRESHOLD = 2
# What a check of a drawn graph can find, said wherever one passes.
LOOKED_FOR = ("The check looks for straight-line links only, so a link of another shape, "
              "such as one that rises and then falls, could be there and not show.")
# How many values one chunk of the basis holds: 8 MB of float64.
CHUNK_VALUES = 1_000_000
# The budget for test-specific grouped products, 64 MiB of float64.
UNIT_PRODUCT_VALUES = 8 * 2**20
# The fewest rows a test must have left over, beyond the columns it reads, to be measured.
FEWEST_SPARE_ROWS = 30
# An eigenvalue this small a share of the largest is taken as zero: that direction is a
# combination of the others, such as two bins that hold the same rows.
SMALLEST_SHARE = 1e-10
# The calendar columns every day-level test adjusts for, named so no column of a Clean
# dataset can share a name with them.
CALENDAR = ("(trend)", "(season)", "(weekday)")
# 1970-01-01, day 0 of numpy's dates, was a Thursday: weekday 3, counting Monday as 0.
WEEKDAY_OF_DAY_ZERO = 3


@dataclass(frozen=True, kw_only=True)
class CrossProducts:
    """One cross-product table: over one row per Unit (`rows_are` "Units") or one per day
    ("days").

    `nodes` are the Nodes it holds, in time order, and `node_of` gives each column's place in
    that list. `products[i]` sums the basis's cross-products over the rows that reached Node
    `nodes[i]`, `rows[i]` of them, out of `total_rows`. `tested` and `adjusting` give each
    column's basis columns when it is tested and when it is adjusted for; `always` are the
    basis columns every test adjusts for (the constant, and at day level the calendar's), and
    `groups` how many bins or levels each column is adjusted in."""

    rows_are: str
    nodes: list[str]
    node_of: dict[str, int]
    products: np.ndarray
    rows: list[int]
    total_rows: int
    tested: dict[str, list[int]]
    adjusting: dict[str, list[int]]
    always: list[int]
    groups: dict[str, int]


@dataclass(frozen=True, kw_only=True)
class CrossProductTable:
    """What `cross_product_table` builds from one part of the Split (`part`, such as
    "Training"): each Node's columns, in time order, the keyless Nodes among them, and the
    tables of Unit rows and of day rows (None where no test needs one). `level` is the run's
    confidence level, which every strength's interval read off the table is at."""

    part: str
    level: float
    nodes: dict[str, list[str]]
    keyless_nodes: list[str]
    units: CrossProducts | None
    days: CrossProducts | None


@dataclass(frozen=True, kw_only=True)
class PartialCorrelation:
    """How related the columns `first` and `second` stay once the columns `given` are adjusted
    for: `strength`, from 0 to 1, with its interval at confidence `level` from `low` to `high`;
    the `noise_floor` chance alone would reach; and the `threshold` it is judged against, 0.02
    or twice the noise floor. It read `rows` rows (`rows_are` "Units" or "days") of the `part`,
    only the Units that reached the Node `among_units_that_reached` where that is not None.
    `adjusted_in` gives how many bins or levels each given column was adjusted in. A test with
    too few independent observations has no strength, and says why. Same-part tests also
    give the distinct `units` in their complete rows. Both threshold properties
    return False when the test could not measure a strength."""

    first: list[str]
    second: list[str]
    given: list[str]
    strength: float
    low: float
    high: float
    level: float
    noise_floor: float
    threshold: float
    rows: int
    rows_are: str
    part: str
    among_units_that_reached: str | None
    adjusted_in: dict[str, int]
    why_not_testable: str | None = None
    units: int | None = None

    @property
    def reaches_threshold(self) -> bool:
        """Whether the test measured a strength at or above its threshold."""
        return self.why_not_testable is None and self.strength >= self.threshold

    @property
    def falls_below_threshold(self) -> bool:
        """Whether the test measured a strength below its threshold."""
        return self.why_not_testable is None and self.strength < self.threshold


@dataclass(frozen=True, kw_only=True)
class CheckedIndependence:
    """One independence a drawn graph implies, measured: `first_node` and `second_node`
    should be unrelated once `given_nodes` are known. `contradicted` when the measured
    strength reaches its threshold. `sentence` says it in plain words."""

    first_node: str
    second_node: str
    given_nodes: list[str]
    measured: PartialCorrelation
    contradicted: bool
    sentence: str


@dataclass(frozen=True, kw_only=True)
class GraphCheck:
    """The check of one drawn graph: each independence it implies, measured, and a
    `sentence` on the whole, "not contradicted by the data" when none reaches its threshold."""

    independences: list[CheckedIndependence]
    sentence: str


@dataclass(frozen=True, kw_only=True)
class ColumnLink:
    """A link the search kept between two columns: `weakest` is its smallest strength over
    every set tried, on the Training part, and `validation` the same test on the Validation
    part. `directed` when the two are in different Nodes, from the earlier; a link inside one
    Node has no time order, so it is undirected."""

    first: str
    second: str
    first_node: str
    second_node: str
    directed: bool
    weakest: PartialCorrelation
    validation: PartialCorrelation


@dataclass(frozen=True, kw_only=True)
class NodeLink:
    """A link the search proposes between two Nodes, from `cause`, the earlier, to `effect`:
    `strongest` is the strongest of the column links between them. `drawn_in` names the drawn
    graph versions that also draw it. `sentence` says it in plain words."""

    cause: str
    effect: str
    strongest: ColumnLink
    drawn_in: list[str]
    sentence: str


@dataclass(frozen=True, kw_only=True)
class GraphSearch:
    """What the search found. `ran` is False where even its first round would pass the time
    limit; `stopped_early` where it ran but a later round would. `largest_set_tested` is the
    most columns it adjusted for at once, after `tests` tests in `seconds`. `column_links`
    are every link it kept, `node_links` those between Nodes. `not_supported` lists, for each
    drawn graph version, a sentence for each drawn link the data doesn't support. `sentences`
    say what a reader must know first, such as where it stopped. `proposal` is the found graph
    as a new Causal graph version, None when the search didn't run."""

    part: str
    threshold: float
    ran: bool
    stopped_early: bool
    largest_set_tested: int | None
    tests: int
    seconds: float
    column_links: list[ColumnLink]
    node_links: list[NodeLink]
    not_supported: dict[str, list[str]]
    sentences: list[str]
    proposal: Proposal | None


@dataclass(frozen=True, kw_only=True)
class _Column:
    """One column made ready for a table, over its rows: its normal scores as float32, 0
    where missing (None for a category, which is tested by its levels), and each row's bin
    or level, from 0 to `group_count` - 1, -1 where missing."""

    name: str
    scores: np.ndarray | None
    groups: np.ndarray
    group_count: int


@dataclass(frozen=True, kw_only=True)
class SamePartCrossProducts:
    """Cross-products for columns from the same Split part without a Node order.

    Each column's rank and bin or level basis is prepared once. Tests among complete
    columns share one table. A test involving missing values uses the rows present in
    every column that test reads.
    """

    part: str
    level: float
    plans: dict[str, _Column]
    complete: CrossProductTable | None
    units: np.ndarray | None
    unit_count: int


@dataclass(frozen=True, kw_only=True)
class _UnitProductBasis:
    """One association's basis with compact Unit codes on its complete rows."""

    plans: list[_Column]
    tested: dict[str, list[int]]
    dummies: dict[str, list[int]]
    width: int
    chosen: list[int]
    codes: np.ndarray
    unit_count: int


@dataclass(frozen=True, kw_only=True)
class _UnitProductContrast:
    """The tested and adjusting blocks selected from a shared matrix."""

    selection: tuple[np.ndarray, np.ndarray]
    first_count: int
    second_count: int


@dataclass(frozen=True, kw_only=True)
class _Measure:
    """A test's raw result: the strength, the rows read, the products table read, the
    Node whose Units it was limited to, and the rank of the adjusting columns and of each
    tested list after adjustment."""

    strength: float
    rows: int
    products: CrossProducts
    level: int
    given_rank: int
    first_rank: int
    second_rank: int


# --- The table ------------------------------------------------------------------------------

def same_part_cross_products(columns: dict[str, np.ndarray], *, nominal: list[str],
                             part: str, level: float, rows: np.ndarray,
                             unit_codes: np.ndarray | None = None
                             ) -> SamePartCrossProducts:
    """Prepare same-part tests of the named columns on the supplied row positions."""
    plans = {}
    available = []
    for name, column in columns.items():
        values = _values_of(column, rows, name)
        finite = np.isfinite(values)
        values[~finite] = np.nan
        plan = _column_plan(name, values, name in nominal)
        plans[name] = plan
        if finite.all():
            available.append(plan)
    complete = None
    if available:
        complete = _same_part_table(available, part, level)
    units = None
    unit_count = len(rows)
    if unit_codes is not None and len(rows):
        codes = unit_codes_of(unit_codes[rows])
        unit_count = int(codes.max()) + 1
        if unit_count < len(rows):
            units = codes
    return SamePartCrossProducts(part=part, level=level, plans=plans, complete=complete,
                                 units=units, unit_count=unit_count)


def _same_part_table(plans: list[_Column], part: str, level: float) -> CrossProductTable:
    """Build a single cross-product matrix over rows present for all supplied plans."""
    blocks = {plan.name: [plan.name] for plan in plans}
    nodes = {part: list(blocks)}
    products = _cross_products(plans, blocks, nodes, [], "rows")
    return CrossProductTable(part=part, level=level, nodes=nodes,
                             keyless_nodes=[], units=products, days=None)


def cross_product_table(columns: dict[str, np.ndarray], nodes: dict[str, list[str]], *,
                        nominal: list[str], part: str, level: float,
                        rows: np.ndarray | None = None,
                        unit_days: np.ndarray | None = None,
                        keyless_columns: dict[str, np.ndarray] | None = None,
                        keyless_days: np.ndarray | None = None) -> CrossProductTable:
    """The cross-product table of one part of the Split, `part` (such as "Training"), read in
    one pass over the column cache, holding each column's normal scores (4 bytes a row) and
    bins (1 byte) and one chunk of the basis at a time.

    `columns` holds one row per Unit, as the column cache gives each; `rows` are the part's
    row numbers (every row when None). `nodes` lists each Node's columns, in time order.
    `nominal` names the categories, which have no order. A keyless Node's columns come in
    `keyless_columns` instead, one row per day of `keyless_days`, and then `unit_days` gives
    each Unit row's day, so Unit columns can be averaged per day. `level` is the run's
    confidence level, which every strength's interval read off the table is at."""
    keyless = dict(keyless_columns) if keyless_columns is not None else {}
    _check_table_request(columns, nodes, keyless, unit_days, keyless_days)
    keyless_nodes = [node for node, names in nodes.items() if names[0] in keyless]
    unit_nodes = {node: names for node, names in nodes.items() if node not in keyless_nodes}
    day_order = None
    sorted_days = np.zeros(0, dtype=np.int64)
    day_of_row = None
    if keyless_nodes:
        day_order, sorted_days = _keyless_order_of(keyless_days)
    if keyless_nodes and unit_nodes:
        day_of_row = _day_of_row(_part_of(unit_days, rows), sorted_days)
    unit_plans, day_means = _unit_plans_of(columns, unit_nodes, nominal, rows, day_of_row,
                                           len(sorted_days))
    units = None
    if unit_plans:
        units = _cross_products(unit_plans, {plan.name: [plan.name] for plan in unit_plans},
                                unit_nodes, [], "Units")
    days = None
    if keyless_nodes:
        days = _day_products(day_means, nodes, keyless, keyless_nodes, nominal, day_order,
                             sorted_days)
    return CrossProductTable(part=part, level=level,
                             nodes={node: list(names) for node, names in nodes.items()},
                             keyless_nodes=keyless_nodes, units=units, days=days)


def _unit_plans_of(columns: dict[str, np.ndarray], unit_nodes: dict[str, list[str]],
                   nominal: list[str], rows: np.ndarray | None, day_of_row: np.ndarray | None,
                   day_count: int) -> tuple[list[_Column], dict[str, dict[str, np.ndarray]]]:
    """Each Unit column made ready for the Unit table, one at a time, and where a keyless
    Node needs them, its means per day, taken while its values are in memory."""
    plans = []
    day_means = {}
    for names in unit_nodes.values():
        for name in names:
            values = _values_of(columns[name], rows, name)
            plan = _column_plan(name, values, name in nominal)
            plans.append(plan)
            if day_of_row is not None:
                day_means[name] = _day_means(values, plan, day_of_row, day_count)
    return plans, day_means


def _check_table_request(columns: dict[str, np.ndarray], nodes: dict[str, list[str]],
                         keyless: dict[str, np.ndarray], unit_days: np.ndarray | None,
                         keyless_days: np.ndarray | None) -> None:
    """Refuse a table that can't be built: a Node's column not given, a column in two Nodes,
    a Node with columns of both kinds, a date column, or a keyless Node without its days."""
    seen: set[str] = set()
    for node, names in nodes.items():
        if not names:
            refuse(f"The Node {node} lists no column, so it can't be tested against the data.")
        missing = [name for name in names if name not in columns and name not in keyless]
        if missing:
            refuse(f"The Node {node} lists {', '.join(missing)}, which isn't among the columns "
                   "given, so it can't be tested against the data.")
        twice = [name for name in names if name in seen]
        if twice:
            refuse(f"{', '.join(twice)} is listed under two Nodes; give each column one Node.")
        seen.update(names)
        if len({name in keyless for name in names}) > 1:
            refuse(f"The Node {node} mixes columns with a Unit key and columns without one; "
                   "give it columns of one kind.")
    for name in seen:
        values = keyless.get(name, columns.get(name))
        if np.issubdtype(values.dtype, np.datetime64):
            refuse(f"{name} is a date, which can't be tested as a column here; give it as a "
                   "number, such as the days since the first date.")
    if keyless and keyless_days is None:
        refuse("Columns with no Unit key were given without `keyless_days`, the day of each "
               "of their rows, so they can't be lined up with the Units.")
    if keyless and len(keyless) < len(seen) and unit_days is None:
        refuse("Columns with no Unit key were given without `unit_days`, the day of each Unit "
               "row, so the Units' columns can't be summarized per day.")


def _values_of(column: np.ndarray, rows: np.ndarray | None, name: str) -> np.ndarray:
    """The part's values of one cached column as float64, missing as NaN: a code of -1 is
    missing."""
    values = np.asarray(column if rows is None else column[rows])
    if np.issubdtype(values.dtype, np.integer):
        numbers = values.astype(np.float64)
        numbers[values < 0] = np.nan
        return numbers
    if not np.issubdtype(values.dtype, np.floating):
        refuse(f"{name} holds {values.dtype} values, which can't be tested as a column here.")
    return values.astype(np.float64, copy=False)


def _part_of(values: np.ndarray | None, rows: np.ndarray | None) -> np.ndarray | None:
    """`values` at the part's rows."""
    if values is None or rows is None:
        return values
    return values[rows]


def _column_plan(name: str, values: np.ndarray, is_category: bool) -> _Column:
    """One column made ready for a table: a category by its levels, any other by its normal
    scores and its bins."""
    if is_category:
        return _category_plan(name, values)
    return _ordered_plan(name, values)


def normal_scores_of(values: np.ndarray) -> np.ndarray:
    """Put values on the normal scale, using the mean rank for ties.

    Filter missing values before calling. The scores follow the order of the input.
    """
    return stats.norm.ppf(stats.rankdata(values) / (values.size + 1))


def _ordered_plan(name: str, values: np.ndarray) -> _Column:
    """A measure or a coded column read in order: its normal scores (van der Waerden's, the
    normal quantile of its rank over n + 1, ties at their average rank), and each row's value
    when it has 10 or fewer, else its tenth of the values."""
    present = ~np.isnan(values)
    kept = values[present]
    scores = np.zeros(len(values), dtype=np.float32)
    groups = np.full(len(values), -1, dtype=np.int8)
    if kept.size == 0:
        return _Column(name=name, scores=scores, groups=groups, group_count=0)
    scores[present] = normal_scores_of(kept)
    distinct = np.unique(kept)
    if distinct.size <= BINS:
        bins = np.searchsorted(distinct, kept)
    else:
        tenths = [step / BINS for step in range(1, BINS)]
        edges = np.unique(exact_quantiles(kept, tenths))
        bins = np.searchsorted(edges, kept, side="right")
    used, groups[present] = np.unique(bins, return_inverse=True)
    return _Column(name=name, scores=scores, groups=groups, group_count=len(used))


def _category_plan(name: str, values: np.ndarray) -> _Column:
    """A category: each row's level, its 9 most common levels apart and the rest as one,
    the most common first."""
    present = ~np.isnan(values)
    groups = np.full(len(values), -1, dtype=np.int8)
    levels, of_level, counts = np.unique(values[present], return_inverse=True,
                                         return_counts=True)
    by_count = np.argsort(-counts, kind="stable")
    place = np.empty(len(levels), dtype=np.int64)
    place[by_count] = np.arange(len(levels))
    groups[present] = np.minimum(place, BINS - 1)[of_level]
    return _Column(name=name, scores=None, groups=groups, group_count=min(len(levels), BINS))


def _cross_products(plans: list[_Column], blocks: dict[str, list[str]],
                    nodes: dict[str, list[str]], always_plans: list[str],
                    rows_are: str) -> CrossProducts:
    """The cross-products of the basis the plans make, summed in chunks of rows by the last
    Node each row reached. `blocks` names each column's plans (a category's day-level
    shares are several); `nodes` lists each Node's columns; `always_plans` are adjusted for
    in every test."""
    tested_of, dummies_of, width = _layout_of(plans)
    adjusting_of = _adjusting_of(plans, tested_of, dummies_of)
    reached = _reached_of(plans, blocks, nodes)
    node_count = len(nodes)
    sums = np.zeros((node_count + 1, width, width))
    row_count = len(plans[0].groups)
    chunk_rows = max(1, CHUNK_VALUES // width)
    for start in range(0, row_count, chunk_rows):
        stop = min(start + chunk_rows, row_count)
        basis = _basis_of(plans, tested_of, dummies_of, width, start, stop)
        levels = reached[start:stop]
        for level in np.unique(levels[levels > 0]):
            chosen = basis[levels == level]
            sums[level] += chosen.T @ chosen
    counts = np.bincount(reached, minlength=node_count + 1)
    always = [0]
    for name in always_plans:
        always += adjusting_of[name]
    return CrossProducts(
        rows_are=rows_are, nodes=list(nodes), node_of=_tiers_of(nodes),
        products=np.cumsum(sums[::-1], axis=0)[::-1][1:],
        rows=[int(count) for count in np.cumsum(counts[::-1])[::-1][1:]], total_rows=row_count,
        tested=_joined(tested_of, blocks), adjusting=_joined(adjusting_of, blocks),
        always=always, groups=_groups_of(plans, blocks))


def _layout_of(plans: list[_Column]) -> tuple[dict[str, list[int]], dict[str, list[int]], int]:
    """Where each plan's basis columns sit, after the constant at 0: tested (its score, or a
    category's level columns) and its 0/1 columns (one for each bin or level, the first left
    out as the baseline). Returns both and the basis's width."""
    tested: dict[str, list[int]] = {}
    dummies_of: dict[str, list[int]] = {}
    width = 1
    for plan in plans:
        if plan.scores is not None:
            tested[plan.name] = [width]
            width += 1
        dummies = list(range(width, width + max(plan.group_count - 1, 0)))
        width += len(dummies)
        dummies_of[plan.name] = dummies
        if plan.scores is None:
            tested[plan.name] = dummies
    return tested, dummies_of, width


def _adjusting_of(plans: list[_Column], tested_of: dict[str, list[int]],
                  dummies_of: dict[str, list[int]]) -> dict[str, list[int]]:
    """The basis columns that hold each plan fixed: a category's level columns; any other
    column's normal scores, as a straight line, beside its bins. A column still varies inside
    a bin, most in the open-ended top and bottom bins, so where two tested columns both follow
    it strongly, bins alone leave part of it behind: in a chain x → m → y with links of
    correlation 0.7 and 0.8, about 0.05 between x and y given m."""
    adjusting = {}
    for plan in plans:
        adjusting[plan.name] = list(dummies_of[plan.name])
        if plan.scores is not None:
            adjusting[plan.name] = tested_of[plan.name] + adjusting[plan.name]
    return adjusting


def _reached_of(plans: list[_Column], blocks: dict[str, list[str]],
                nodes: dict[str, list[str]]) -> np.ndarray:
    """For each row, how many Nodes it reached: the count of Nodes, in time order, before the
    first where it misses a column."""
    groups_of = {plan.name: plan.groups for plan in plans}
    reached = np.full(len(plans[0].groups), len(nodes), dtype=np.int8)
    for index in reversed(range(len(nodes))):
        names = list(nodes.values())[index]
        present = np.ones(len(reached), dtype=bool)
        for name in names:
            for member in blocks[name]:
                present &= groups_of[member] >= 0
        reached[~present] = index
    return reached


def _basis_of(plans: list[_Column], tested_of: dict[str, list[int]],
              dummies_of: dict[str, list[int]], width: int, start: int,
              stop: int) -> np.ndarray:
    """The basis for rows `start` to `stop`: the constant, each column's normal scores, and
    a 0/1 column for each bin or level but the first."""
    basis = np.zeros((stop - start, width))
    basis[:, 0] = 1.0
    for plan in plans:
        if plan.scores is not None:
            basis[:, tested_of[plan.name][0]] = plan.scores[start:stop]
        groups = plan.groups[start:stop]
        in_a_dummy = np.flatnonzero(groups > 0)
        if in_a_dummy.size:
            first = dummies_of[plan.name][0]
            basis[in_a_dummy, first - 1 + groups[in_a_dummy].astype(np.int64)] = 1.0
    return basis


def _joined(of_plan: dict[str, list[int]],
            blocks: dict[str, list[str]]) -> dict[str, list[int]]:
    """Each column's basis columns, its plans' joined."""
    joined = {}
    for name, members in blocks.items():
        indices: list[int] = []
        for member in members:
            indices += of_plan[member]
        joined[name] = indices
    return joined


def _groups_of(plans: list[_Column], blocks: dict[str, list[str]]) -> dict[str, int]:
    """How many bins or levels each column is adjusted in, its plans' added."""
    count_of = {plan.name: plan.group_count for plan in plans}
    groups = {}
    for name, members in blocks.items():
        groups[name] = 0
        for member in members:
            groups[name] += count_of[member]
    return groups


# --- Day-level rows, for keyless Nodes ------------------------------------------------------

def _keyless_order_of(keyless_days: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The order that sorts a keyless Node's rows by day, and its days as day numbers, in
    that order."""
    day_numbers = keyless_days.astype("datetime64[D]").astype(np.int64)
    order = np.argsort(day_numbers, kind="stable")
    sorted_days = day_numbers[order]
    if np.any(np.diff(sorted_days) == 0):
        refuse("`keyless_days` names a day twice; a keyless Node has one row a day.")
    return order, sorted_days


def _day_products(day_means: dict[str, dict[str, np.ndarray]], nodes: dict[str, list[str]],
                  keyless: dict[str, np.ndarray], keyless_nodes: list[str],
                  nominal: list[str], day_order: np.ndarray,
                  sorted_days: np.ndarray) -> CrossProducts:
    """The table of day rows: each day of the keyless Nodes, each Unit column's mean that day
    (a category's share of each level but the first), each keyless column's value, and the
    calendar, always adjusted for."""
    plans: list[_Column] = []
    blocks: dict[str, list[str]] = {}
    for name, members in day_means.items():
        blocks[name] = list(members)
        plans += [_ordered_plan(member, values) for member, values in members.items()]
    for node in keyless_nodes:
        for name in nodes[node]:
            values = _values_of(keyless[name], day_order, name)
            plans.append(_column_plan(name, values, name in nominal))
            blocks[name] = [name]
    plans += [_ordered_plan(name, values)
              for name, values in _calendar_of(sorted_days).items()]
    blocks.update({name: [name] for name in CALENDAR})
    # The trend is held fixed as a straight line as well as in its bins, as every column held
    # fixed is: a trend shared by two day series rises within each bin too.
    return _cross_products(plans, blocks, nodes, list(CALENDAR), "days")


def _day_of_row(unit_days: np.ndarray, sorted_days: np.ndarray) -> np.ndarray:
    """Each Unit row's place among the keyless Node's days, -1 for a day it doesn't have."""
    numbers = unit_days.astype("datetime64[D]").astype(np.int64)
    places = np.searchsorted(sorted_days, numbers)
    places[places == len(sorted_days)] = 0
    places[sorted_days[places] != numbers] = -1
    return places


def _day_means(values: np.ndarray, plan: _Column, day_of_row: np.ndarray,
               day_count: int) -> dict[str, np.ndarray]:
    """A Unit column per day: its mean over the Units that have it that day, or for a
    category, its share of each level but the first, each a column of its own; NaN on a day
    no Unit has it."""
    usable = (day_of_row >= 0) & (plan.groups >= 0)
    days = day_of_row[usable]
    counts = np.bincount(days, minlength=day_count).astype(np.float64)
    counts[counts == 0] = np.nan
    if plan.scores is not None:
        return {plan.name: np.bincount(days, weights=values[usable], minlength=day_count)
                / counts}
    groups = plan.groups[usable]
    return {f"{plan.name} (level {level})":
            np.bincount(days, weights=(groups == level).astype(np.float64),
                        minlength=day_count) / counts
            for level in range(1, plan.group_count)}


def _calendar_of(sorted_days: np.ndarray) -> dict[str, np.ndarray]:
    """The calendar of each day: its number (the trend), its day of the year (the season)
    and its weekday."""
    dates = sorted_days.astype("datetime64[D]")
    day_of_year = (dates - dates.astype("datetime64[Y]")).astype(np.int64)
    weekday = (sorted_days + WEEKDAY_OF_DAY_ZERO) % 7
    return dict(zip(CALENDAR, [sorted_days.astype(np.float64), day_of_year.astype(np.float64),
                               weekday.astype(np.float64)], strict=True))


# --- The test -------------------------------------------------------------------------------

def partial_correlation(table: CrossProductTable | SamePartCrossProducts,
                        first: list[str], second: list[str],
                        given: list[str], *,
                        threshold: float = THRESHOLD) -> PartialCorrelation:
    """How related the columns `first` and `second` stay once the columns `given` are
    adjusted for, read off `table`, with its interval, noise floor and the threshold it is
    judged against (`threshold`, or twice the noise floor where that is higher)."""
    names = [*first, *second, *given]
    units = None
    if isinstance(table, SamePartCrossProducts):
        table, units = _same_part_table_for_test(table, names)
    _check_columns(table, names)
    return _record_of(table, _measure_of(table, first, second, given), first, second, given,
                      threshold, units=units)


def _same_part_table_for_test(table: SamePartCrossProducts, names: list[str]
                             ) -> tuple[CrossProductTable, int]:
    """Reuse the complete table, or scope the row filter to the columns in this test."""
    complete = table.complete
    if complete is not None and all(name in complete.units.tested for name in names):
        return complete, table.unit_count
    plans = [table.plans[name] for name in dict.fromkeys(names)]
    test = _same_part_table(plans, table.part, table.level)
    if table.units is None:
        return test, test.units.rows[0]
    return test, len(np.unique(table.units[_complete_case_rows(plans)]))


def _complete_case_rows(plans: list[_Column]) -> np.ndarray:
    """Rows with values in every column an association reads."""
    present = np.ones(len(plans[0].groups), dtype=bool)
    for plan in plans:
        present &= plan.groups >= 0
    return present


def same_part_on_complete_rows(table: SamePartCrossProducts, names: list[str]
                               ) -> SamePartCrossProducts:
    """Keep the same measured rows for all tests comparing these columns."""
    complete = table.complete
    if complete is not None and all(name in complete.units.tested for name in names):
        return table
    plans = [table.plans[name] for name in dict.fromkeys(names)]
    keep = _complete_case_rows(plans)
    held = [_kept_basis_rows(plan, keep) for plan in plans]
    complete = _same_part_table(held, table.part, table.level)
    units = None
    count = complete.units.total_rows
    if table.units is not None and count:
        codes = unit_codes_of(table.units[keep])
        count = int(codes.max()) + 1
        if count < len(codes):
            units = codes
    return SamePartCrossProducts(part=table.part, level=table.level,
                                 plans={plan.name: plan for plan in held}, complete=complete,
                                 units=units, unit_count=count)


def resampled_partial_correlation(table: SamePartCrossProducts, measured: PartialCorrelation,
                                   *, seed: int) -> PartialCorrelation:
    """Measure interval uncertainty by drawing whole Units behind a same-part test.

    Ranks, bins and levels stay fixed at the original part's basis. Refitting the
    adjustment on the weighted cross-products accounts for its variation across draws.
    One row per Unit retains the usual analytic interval.
    """
    return resampled_partial_correlations(table, {"strength": measured}, seed=seed)["strength"]


def resampled_partial_correlations(table: SamePartCrossProducts,
                                    measured: dict[str, PartialCorrelation], *, seed: int
                                    ) -> dict[str, PartialCorrelation]:
    """Share Unit draws and products across measured links on the same set of columns."""
    groups: dict[frozenset[str], dict[str, PartialCorrelation]] = {}
    for name, link in measured.items():
        if link.why_not_testable or link.units == link.rows:
            continue
        names = frozenset([*link.first, *link.second, *link.given])
        groups.setdefault(names, {})[name] = link
    result = dict(measured)
    for group in groups.values():
        basis, contrasts = _unit_product_basis(table, group)
        for name, (low, high) in _unit_product_intervals(basis, contrasts, seed,
                                                        table.level).items():
            if math.isfinite(low):
                result[name] = replace(measured[name], low=low, high=high)
            else:
                result[name] = replace(measured[name], why_not_testable=(
                    "some Unit resamples had too little variation to measure this link"))
    return result


def _unit_product_basis(table: SamePartCrossProducts, group: dict[str, PartialCorrelation]
                        ) -> tuple[_UnitProductBasis, dict[str, _UnitProductContrast]]:
    """Lay out the union of basis terms used by tests on the same complete rows."""
    measured = list(group.values())[0]
    names = [*measured.first, *measured.second, *measured.given]
    plans = [table.plans[name] for name in dict.fromkeys(names)]
    codes = table.units
    if measured.rows < len(codes):
        keep = _complete_case_rows(plans)
        plans = [_kept_basis_rows(plan, keep) for plan in plans]
        codes = unit_codes_of(codes[keep])
    tested, dummies, width = _layout_of(plans)
    adjusted = _adjusting_of(plans, tested, dummies)
    chosen, contrasts = _unit_product_contrasts(group, tested, adjusted)
    basis = _UnitProductBasis(plans=plans, tested=tested, dummies=dummies, width=width,
                              chosen=chosen, codes=codes, unit_count=measured.units)
    return basis, contrasts


def _unit_product_contrasts(group: dict[str, PartialCorrelation], tested: dict[str, list[int]],
                             adjusted: dict[str, list[int]]
                             ) -> tuple[list[int], dict[str, _UnitProductContrast]]:
    """Keep a shared basis order while preserving each test's own block order."""
    columns: dict[int, int] = {}
    contrasts = {}
    for name, link in group.items():
        first = _indices_of(tested, link.first)
        second = _indices_of(tested, link.second)
        selected = first + second + [0] + _indices_of(adjusted, link.given)
        positions = [columns.setdefault(index, len(columns)) for index in selected]
        contrasts[name] = _UnitProductContrast(selection=np.ix_(positions, positions),
                                               first_count=len(first), second_count=len(second))
    return list(columns), contrasts


def _kept_basis_rows(plan: _Column, keep: np.ndarray) -> _Column:
    """Keep the rows present in the columns this association measures."""
    scores = None if plan.scores is None else plan.scores[keep]
    return replace(plan, scores=scores, groups=plan.groups[keep])


def _unit_product_intervals(basis: _UnitProductBasis,
                            contrasts: dict[str, _UnitProductContrast], seed: int, level: float
                            ) -> dict[str, tuple[float, float]]:
    """Draw Unit counts against a packed cross-product matrix, in bounded batches."""
    width = len(basis.chosen)
    first, second = np.triu_indices(width)
    draws = resamples_of(level)
    if basis.unit_count * len(first) > UNIT_PRODUCT_VALUES >= draws * len(first):
        packed = _packed_products_by_term(basis, first, second, draws, seed)
        measured = _packed_strengths(packed, width, first, second, contrasts)
        return {name: percentile_interval_of(values, level)
                for name, values in measured.items()}
    products = None
    if basis.unit_count * len(first) <= UNIT_PRODUCT_VALUES:
        products = _grouped_products(basis, first, second)

    def strengths(counts: np.ndarray) -> dict[str, np.ndarray]:
        batch_size = max(1, UNIT_PRODUCT_VALUES // len(first))
        values = {name: np.empty(len(counts)) for name in contrasts}
        for start in range(0, len(counts), batch_size):
            stop = min(start + batch_size, len(counts))
            packed = _packed_products(basis, first, second, counts[start:stop], products)
            measured = _packed_strengths(packed, width, first, second, contrasts)
            for name, batch in measured.items():
                values[name][start:stop] = batch
        return values

    return unit_resampled_intervals_of(strengths, basis.codes, seed, level)


def _packed_products_by_term(basis: _UnitProductBasis, first: np.ndarray, second: np.ndarray,
                              draws: int, seed: int) -> np.ndarray:
    """Reuse each block of grouped products across identical batches of Unit draws."""
    packed = np.empty((draws, len(first)))
    for span, products in _grouped_product_blocks(basis, first, second):
        offset = 0
        for counts in unit_count_batches(basis.unit_count, len(basis.codes), draws, seed):
            end = offset + len(counts)
            packed[offset:end, span] = counts @ products
            offset = end
    return packed


def _packed_products(basis: _UnitProductBasis, first: np.ndarray, second: np.ndarray,
                     counts: np.ndarray, products: np.ndarray | None) -> np.ndarray:
    """Apply Unit draws to packed products, streaming terms if the cache would be wide."""
    if products is not None:
        return counts @ products
    packed = np.empty((len(counts), len(first)))
    for span, block in _grouped_product_blocks(basis, first, second):
        packed[:, span] = counts @ block
    return packed


def _grouped_product_blocks(basis: _UnitProductBasis, first: np.ndarray, second: np.ndarray
                            ) -> Iterator[tuple[slice, np.ndarray]]:
    """Yield only as many terms as fit in one bounded grouped-product buffer."""
    terms = max(1, UNIT_PRODUCT_VALUES // basis.unit_count)
    for start in range(0, len(first), terms):
        span = slice(start, start + terms)
        yield span, _grouped_products(basis, first[span], second[span])


def _grouped_products(basis: _UnitProductBasis, first: np.ndarray, second: np.ndarray
                      ) -> np.ndarray:
    """Sum terms into each Unit's sufficient statistics without materializing all rows."""
    sums = np.zeros((len(first), basis.unit_count))
    chunk_rows = max(1, CHUNK_VALUES // basis.width)
    for start in range(0, len(basis.codes), chunk_rows):
        stop = min(start + chunk_rows, len(basis.codes))
        data = _basis_of(basis.plans, basis.tested, basis.dummies, basis.width, start, stop)
        codes = basis.codes[start:stop]
        for row, (a, b) in enumerate(zip(first, second, strict=True)):
            products = data[:, basis.chosen[a]] * data[:, basis.chosen[b]]
            np.add.at(sums[row], codes, products)
    return sums.T


def _resampled_strength(matrix: np.ndarray, first: int, second: int) -> float:
    """Read one resample's strength, requiring both tested columns to vary."""
    tested = first + second
    rows = matrix[tested, tested]
    variances = np.diag(matrix)[:tested] - matrix[:tested, tested] ** 2 / rows
    if variances[:first].max() <= 0 or variances[first:].max() <= 0:
        return math.nan
    left, _ = _left_after(matrix, tested)
    strength, _, _ = _largest_correlation(left, first, np.diag(matrix)[:tested])
    return strength


def _packed_strengths(packed: np.ndarray, width: int, first: np.ndarray, second: np.ndarray,
                       contrasts: dict[str, _UnitProductContrast]) -> dict[str, np.ndarray]:
    """Read each draw's strength from one unpacked cross-product matrix at a time."""
    values = {name: np.empty(len(packed)) for name in contrasts}
    matrix = np.empty((width, width))
    for index, sums in enumerate(packed):
        matrix[first, second] = matrix[second, first] = sums
        for name, contrast in contrasts.items():
            selected = matrix[contrast.selection]
            values[name][index] = _resampled_strength(
                selected, contrast.first_count, contrast.second_count)
    return values


def strength_text(measured: PartialCorrelation) -> str:
    """A measured strength in words, such as, at 0.95, "strength 0.004 (95% interval 0.001
    to 0.007) given m, on 120,000 Units of the Training part"."""
    if measured.why_not_testable is not None:
        return measured.why_not_testable
    return (f"{_figures_of(measured)} given {_names_text(measured.given)}"
            f"{_rows_text(measured)}")


def _figures_of(measured: PartialCorrelation) -> str:
    return (f"strength {number_text(measured.strength)} ({level_text(measured.level)} interval "
            f"{number_text(measured.low)} to {number_text(measured.high)})")


def _rows_text(measured: PartialCorrelation) -> str:
    """Which rows a test read, in words, after a comma."""
    return f", {measured_on_text(measured)}"


def measured_on_text(measured: PartialCorrelation) -> str:
    """Which rows a test read, and of which part of the Split, in words: "on 120,000 Units of
    the Validation part", "among the 90,000 Units of the Training part that reached Pack",
    "on 730 days of the Training part"."""
    reached = measured.among_units_that_reached
    part = f"the {measured.part} part"
    if measured.rows_are == "days" and reached is not None:
        return (f"on the {number_text(measured.rows)} days of {part} with a value for every "
                f"Node up to {reached}")
    if measured.rows_are == "days":
        return f"on {number_text(measured.rows)} days of {part}"
    if reached is not None:
        return f"among the {number_text(measured.rows)} Units of {part} that reached {reached}"
    return f"on {number_text(measured.rows)} Units of {part}"


def _names_text(names: list[str]) -> str:
    if not names:
        return "nothing else"
    return ", ".join(names)


def _check_columns(table: CrossProductTable, names: list[str]) -> None:
    """Refuse a column the table doesn't hold."""
    held = _columns_of_nodes(table, list(table.nodes))
    unknown = [name for name in names if name not in held]
    if unknown:
        refuse(f"{', '.join(unknown)} isn't a column of any Node in this table; test only "
               f"the columns of {', '.join(table.nodes)}.")


def _measure_of(table: CrossProductTable, first: list[str], second: list[str],
             given: list[str]) -> _Measure:
    """The strength of one test, read off the Unit table, or the day table where a column
    is a keyless Node's: the largest correlation between what the adjustment leaves of
    `first` and of `second`."""
    products = _products_for(table, [*first, *second, *given])
    level = max(products.node_of[name] for name in [*first, *second, *given])
    first_indices = _indices_of(products.tested, first)
    second_indices = _indices_of(products.tested, second)
    given_indices = products.always + _indices_of(products.adjusting, given)
    chosen = first_indices + second_indices + given_indices
    sums = products.products[level][np.ix_(chosen, chosen)]
    tested_count = len(first_indices) + len(second_indices)
    left, given_rank = _left_after(sums, tested_count)
    strength, first_rank, second_rank = _largest_correlation(
        left, len(first_indices), np.diag(sums)[:tested_count])
    return _Measure(strength=strength, rows=products.rows[level], products=products,
                    level=level, given_rank=given_rank, first_rank=first_rank,
                    second_rank=second_rank)


def _products_for(table: CrossProductTable, names: list[str]) -> CrossProducts:
    """The Unit table, unless a column is a keyless Node's: then the day table."""
    units = table.units
    if units is not None and all(name in units.node_of for name in names):
        return units
    if table.days is None:
        refuse(f"{', '.join(names)} can't be tested together: a column with no Unit key "
               "needs the table built with its days.")
    return table.days


def _indices_of(of_column: dict[str, list[int]], names: list[str]) -> list[int]:
    indices: list[int] = []
    for name in names:
        indices += of_column[name]
    return indices


def _left_after(sums: np.ndarray, tested_count: int) -> tuple[np.ndarray, int]:
    """What adjusting for the last columns of `sums` leaves of the cross-products of the
    first `tested_count` (a Schur complement, with the pseudo-inverse, so columns that
    repeat each other cost nothing), and the rank of the adjusting columns."""
    adjusting = sums[tested_count:, tested_count:]
    values, vectors = np.linalg.eigh(adjusting)
    kept = values > values[-1] * SMALLEST_SHARE
    whitened = sums[:tested_count, tested_count:] @ (vectors[:, kept] / np.sqrt(values[kept]))
    return sums[:tested_count, :tested_count] - whitened @ whitened.T, int(kept.sum())


def _largest_correlation(left: np.ndarray, first_count: int,
                         before: np.ndarray) -> tuple[float, int, int]:
    """The largest correlation between the first `first_count` columns of `left` and the
    rest (their largest canonical correlation; for two single columns, their correlation),
    and the rank each side keeps. A column the adjustment explains wholly (all but a
    `SMALLEST_SHARE` of its sum of squares `before`) is nothing left to relate."""
    first_whitening = _whitening_of(left[:first_count, :first_count], before[:first_count])
    second_whitening = _whitening_of(left[first_count:, first_count:], before[first_count:])
    first_rank = first_whitening.shape[1]
    second_rank = second_whitening.shape[1]
    if first_rank == 0 or second_rank == 0:
        return 0.0, max(first_rank, 1), max(second_rank, 1)
    between = first_whitening.T @ left[:first_count, first_count:] @ second_whitening
    largest = float(np.linalg.svd(between, compute_uv=False)[0])
    return min(largest, 1.0), first_rank, second_rank


def _whitening_of(block: np.ndarray, before: np.ndarray) -> np.ndarray:
    """A matrix that turns a block of columns into uncorrelated columns of unit size,
    dropping the directions the adjustment left nothing of."""
    values, vectors = np.linalg.eigh(block)
    kept = values > before.max(initial=0.0) * SMALLEST_SHARE
    return vectors[:, kept] / np.sqrt(values[kept])


def _record_of(table: CrossProductTable, measure: _Measure, first: list[str],
               second: list[str], given: list[str], threshold: float, *,
               units: int | None = None) -> PartialCorrelation:
    """A measured test as its record: the strength's Fisher z interval at the table's
    confidence level (1 / sqrt(n - |set| - 3) its standard error, the set counted by its basis
    columns), the noise floor
    (sqrt(a) + sqrt(b)) / sqrt(n - |set|), and the threshold."""
    products = measure.products
    observations = measure.rows if units is None else units
    spare = observations - measure.given_rank - measure.first_rank - measure.second_rank
    floor = math.inf
    if observations > measure.given_rank:
        floor = ((math.sqrt(measure.first_rank) + math.sqrt(measure.second_rank))
                 / math.sqrt(observations - measure.given_rank))
    reached = None
    if products.rows_are != "rows" and measure.rows < products.total_rows:
        reached = products.nodes[measure.level]
    record = PartialCorrelation(
        first=list(first), second=list(second), given=list(given), strength=math.nan,
        low=math.nan, high=math.nan, level=table.level, noise_floor=floor,
        threshold=max(threshold, FLOORS_IN_A_THRESHOLD * floor), rows=measure.rows,
        rows_are=products.rows_are, part=table.part, among_units_that_reached=reached,
        adjusted_in={name: products.groups[name] for name in given}, units=units)
    if spare < FEWEST_SPARE_ROWS:
        needed = observations - spare + FEWEST_SPARE_ROWS
        label = products.rows_are if units is None else "Units"
        return replace(record, why_not_testable=(
            f"too few {label} to test {_names_text(first)} against "
            f"{_names_text(second)} given {_names_text(given)}: it needs at least "
            f"{number_text(needed)} ({number_text(FEWEST_SPARE_ROWS)} more than the columns "
            f"it reads) and has {number_text(observations)}"))
    for tested in (first, second):
        if not _indices_of(products.tested, tested):
            return replace(record, why_not_testable=(
                f"{_names_text(tested)} has fewer than two observed levels"))
    if observations < measure.rows:
        return replace(record, strength=measure.strength)
    half_width = normal_reach_of(table.level) / math.sqrt(observations - measure.given_rank - 2)
    centre = math.atanh(min(measure.strength, 1 - 1e-12))
    return replace(record, strength=measure.strength,
                   low=max(0.0, math.tanh(centre - half_width)),
                   high=math.tanh(centre + half_width))


# --- The check of a drawn graph -------------------------------------------------------------

def graph_check(table: CrossProductTable, independences: list[tuple[str, str, list[str]]], *,
                threshold: float = THRESHOLD) -> GraphCheck:
    """Each independence a drawn graph implies, measured on `table` (the Validation part's,
    in an effects run): each is a first Node, a second, and the Nodes given
    (`graph.implied_independences` lists them). The graph is "not contradicted by the data"
    when none reaches its threshold. No p-value is combined across them: at this many rows
    every graph would fail."""
    checked = []
    for first, second, given in independences:
        _check_nodes(table, [first, second, *given])
        measured = partial_correlation(table, table.nodes[first], table.nodes[second],
                                       _columns_of_nodes(table, given), threshold=threshold)
        contradicted = measured.reaches_threshold
        checked.append(CheckedIndependence(
            first_node=first, second_node=second, given_nodes=list(given), measured=measured,
            contradicted=contradicted,
            sentence=_independence_sentence(first, second, given, measured, contradicted)))
    return GraphCheck(independences=checked, sentence=_check_sentence(checked))


def _check_nodes(table: CrossProductTable, names: list[str]) -> None:
    unknown = [name for name in names if name not in table.nodes]
    if unknown:
        refuse(f"{', '.join(unknown)} isn't a Node of this table; check only the Nodes "
               f"{', '.join(table.nodes)}.")


def _columns_of_nodes(table: CrossProductTable, nodes: list[str]) -> list[str]:
    columns: list[str] = []
    for node in nodes:
        columns += table.nodes[node]
    return columns


def _independence_sentence(first: str, second: str, given: list[str],
                           measured: PartialCorrelation, contradicted: bool) -> str:
    """One checked independence in words."""
    if measured.why_not_testable is not None:
        return (f"{first} and {second} given {_names_text(given)} can't be tested: "
                f"{measured.why_not_testable}.")
    if contradicted:
        return (f"{first} and {second} stay related given {_names_text(given)}: "
                f"{_figures_of(measured)}{_rows_text(measured)}, at or above the threshold "
                f"{number_text(measured.threshold)}, which the drawn graph says they "
                "shouldn't.")
    return (f"{first} and {second}, given {_names_text(given)}: {_figures_of(measured)}"
            f"{_rows_text(measured)}, below the threshold {number_text(measured.threshold)}: "
            "no link as strong as the threshold, so this pair doesn't contradict the drawn "
            "graph.")


def _check_sentence(checked: list[CheckedIndependence]) -> str:
    """The check of a whole graph in words."""
    contradicted = [claim for claim in checked if claim.contradicted]
    untested = [claim for claim in checked if claim.measured.why_not_testable is not None]
    if contradicted:
        return (f"The data contradicts {number_text(len(contradicted))} of the "
                f"{number_text(len(checked))} independences the drawn graph implies.")
    if checked and len(untested) == len(checked):
        return (f"None of the {number_text(len(checked))} independences the drawn graph "
                "implies could be tested, so the data can't say whether the graph fits.")
    sentence = f"The drawn graph is not contradicted by the data. {LOOKED_FOR}"
    if untested:
        sentence += (f" {number_text(len(untested))} of the {number_text(len(checked))} "
                     "independences it implies couldn't be tested.")
    return sentence


# --- The search -----------------------------------------------------------------------------

def graph_search(training: CrossProductTable, validation: CrossProductTable, *,
                 drawn: dict[str, list[tuple[str, str]]], threshold: float = THRESHOLD,
                 time_limit_seconds: float = TIME_LIMIT_SECONDS,
                 deepest_set: int = DEEPEST_SET) -> GraphSearch:
    """PC-stable's search for links, with the Nodes' time order as tiers, on the `training`
    table; each link it keeps is measured again on `validation`. A pair of columns is linked
    until some set of others, none from a later Node and each still linked to one of the
    pair, brings its strength below `threshold`; sets of 0 columns are tried first, then 1, up
    to `deepest_set`, each round on the links the round before left (so the order the pairs
    are tried in changes nothing). Before each round it estimates the round's time, and stops
    where the round would pass `time_limit_seconds`.

    `drawn` gives each drawn graph's links, by version, as (cause, effect) Node pairs: each
    the data doesn't support is listed in words. Where the search can't run at all, each
    drawn link is tested instead, given the other drawn causes of the Node it points into."""
    for links in drawn.values():
        for cause, effect in links:
            _check_nodes(training, [cause, effect])
    columns = _columns_of_nodes(training, list(training.nodes))
    tier = _tiers_of(training.nodes)
    started = time.perf_counter()
    rounds = _search_rounds(training, columns, tier, threshold, time_limit_seconds,
                            deepest_set, started)
    seconds = time.perf_counter() - started
    if rounds.largest_set_tested is None:
        return _search_not_run(training, validation, drawn, threshold, rounds, seconds,
                               time_limit_seconds)
    return _search_result(training, validation, drawn, threshold, rounds, seconds,
                          time_limit_seconds)


@dataclass(frozen=True, kw_only=True)
class _Rounds:
    """The search's state: which columns are still linked to which, the weakest test of each
    pair tried, the largest set tried, the tests made, and, where it stopped before a round,
    that round's tests and estimated seconds."""

    linked: dict[str, set[str]]
    weakest: dict[tuple[str, str], PartialCorrelation]
    largest_set_tested: int | None
    tests: int
    stopped_before: tuple[int, float] | None


def _tiers_of(nodes: dict[str, list[str]]) -> dict[str, int]:
    """Each column's tier: its Node's place in time order."""
    tiers = {}
    for index, names in enumerate(nodes.values()):
        for name in names:
            tiers[name] = index
    return tiers


def _node_name_of(nodes: dict[str, list[str]]) -> dict[str, str]:
    """Each column's Node, by name."""
    node_of = {}
    for node, names in nodes.items():
        for name in names:
            node_of[name] = node
    return node_of


def _search_rounds(table: CrossProductTable, columns: list[str], tier: dict[str, int],
                   threshold: float, time_limit_seconds: float, deepest_set: int,
                   started: float) -> _Rounds:
    """The search's rounds, sets of 0 columns first, each on the links the round before
    left, until no pair has a set of the next size to try, the deepest set is tried, or the
    next round's estimated time would pass the time limit."""
    linked = {name: set(columns) - {name} for name in columns}
    weakest: dict[tuple[str, str], PartialCorrelation] = {}
    largest_set_tested = None
    tests = 0
    stopped_before = None
    for size in range(deepest_set + 1):
        work = _round_work(columns, linked, tier, size)
        needed = 0
        for _, _, candidate_lists in work:
            needed += sum(math.comb(len(candidates), size) for candidates in candidate_lists)
        if needed == 0:
            if size == 0:
                largest_set_tested = 0
            break
        estimate = needed * _seconds_per_test(table, work, size)
        if time.perf_counter() - started + estimate > time_limit_seconds:
            stopped_before = (needed, estimate)
            break
        for first, second, candidate_lists in work:
            tests += _test_pair(table, first, second, candidate_lists, size, threshold,
                                linked, weakest)
        largest_set_tested = size
    return _Rounds(linked=linked, weakest=weakest, largest_set_tested=largest_set_tested,
                   tests=tests, stopped_before=stopped_before)


def _round_work(columns: list[str], linked: dict[str, set[str]], tier: dict[str, int],
                size: int) -> list[tuple[str, str, list[list[str]]]]:
    """Each linked pair a round tests, with the columns each of the two offers for its sets:
    those still linked to it as the round starts (PC-stable), from no later Node than the
    later of the pair. A pair with no list long enough is left out."""
    position = {name: index for index, name in enumerate(columns)}
    work = []
    for first in columns:
        for second in sorted(linked[first], key=position.__getitem__):
            if position[second] < position[first]:
                continue
            latest = max(tier[first], tier[second])
            candidate_lists = []
            for base in (first, second):
                offered = sorted((name for name in linked[base] - {first, second}
                                  if tier[name] <= latest), key=position.__getitem__)
                if len(offered) >= size:
                    candidate_lists.append(offered)
            if size == 0:
                # Every pair has one set of no columns, whichever of the two offers it.
                candidate_lists = candidate_lists[:1]
            if candidate_lists:
                work.append((first, second, candidate_lists))
    return work


def _seconds_per_test(table: CrossProductTable, work: list[tuple[str, str, list[list[str]]]],
                      size: int) -> float:
    """A round's time per test, timed on its first test, three times."""
    first, second, candidate_lists = work[0]
    given = list(candidate_lists[0][:size])
    started = time.perf_counter()
    for _ in range(3):
        _measure_of(table, [first], [second], given)
    return (time.perf_counter() - started) / 3


def _test_pair(table: CrossProductTable, first: str, second: str,
               candidate_lists: list[list[str]], size: int, threshold: float,
               linked: dict[str, set[str]],
               weakest: dict[tuple[str, str], PartialCorrelation]) -> int:
    """Test one pair given each set of `size` from its candidates, keeping its weakest test in
    `weakest`, and unlink it in `linked` at the first set that brings it below its threshold.
    The tests made."""
    tried: set[tuple[str, ...]] = set()
    for candidates in candidate_lists:
        for chosen in itertools.combinations(candidates, size):
            if chosen in tried:
                continue
            tried.add(chosen)
            measured = _record_of(table, _measure_of(table, [first], [second], list(chosen)),
                                  [first], [second], list(chosen), threshold)
            if measured.why_not_testable is not None:
                continue
            weakest_so_far = weakest.get((first, second))
            if weakest_so_far is None or measured.strength < weakest_so_far.strength:
                weakest[(first, second)] = measured
            if measured.falls_below_threshold:
                linked[first].discard(second)
                linked[second].discard(first)
                return len(tried)
    return len(tried)


def _search_result(training: CrossProductTable, validation: CrossProductTable,
                   drawn: dict[str, list[tuple[str, str]]], threshold: float, rounds: _Rounds,
                   seconds: float, time_limit_seconds: float) -> GraphSearch:
    """What a search that ran found: its links, each measured again on the Validation part,
    its Node links, the drawn links the data doesn't support, and its Proposal."""
    column_links = _column_links_of(training, validation, rounds, threshold)
    node_links = _node_links_of(column_links, drawn)
    sentences = []
    if rounds.stopped_before is not None:
        needed, estimate = rounds.stopped_before
        sentences.append(
            "The search stopped after testing sets of up to "
            f"{number_text(rounds.largest_set_tested)} columns: sets of "
            f"{number_text(rounds.largest_set_tested + 1)} would need about "
            f"{number_text(needed)} tests (about {_search_time_text(estimate)}), past the time "
            f"limit of {_search_time_text(time_limit_seconds)}. Links kept were not tested "
            "against larger sets, so some may be weaker than shown. Links not kept are "
            "unaffected: each was dropped for a set that was tested.")
    sentences.append(
        "Each link found means the earlier Node may affect the later one, or something "
        "unmeasured may affect both. A link is kept only for the sets tried: a set the search "
        "doesn't try, larger or holding a later Node's columns, might still bring it below the "
        "threshold.")
    untested = [link for link in column_links if link.weakest.why_not_testable is not None]
    if untested:
        sentences.append(
            f"{number_text(len(untested))} of the links kept couldn't be tested, for too few "
            "rows: they are kept because nothing removed them, not because the data showed "
            "them.")
    found = {(link.cause, link.effect) for link in node_links}
    not_supported = {}
    for version, links in drawn.items():
        not_supported[version] = [_dropped_sentence(training, rounds, cause, effect)
                                  for cause, effect in links if (cause, effect) not in found]
    return GraphSearch(
        part=training.part, threshold=threshold, ran=True,
        stopped_early=rounds.stopped_before is not None,
        largest_set_tested=rounds.largest_set_tested, tests=rounds.tests, seconds=seconds,
        column_links=column_links, node_links=node_links, not_supported=not_supported,
        sentences=sentences,
        proposal=_proposal_of(training, validation, node_links, rounds, threshold))


def _column_links_of(training: CrossProductTable, validation: CrossProductTable,
                     rounds: _Rounds, threshold: float) -> list[ColumnLink]:
    """Every link the search kept, in column order, each measured again on the Validation
    part given the set that made it weakest."""
    columns = _columns_of_nodes(training, list(training.nodes))
    node_of = _node_name_of(training.nodes)
    links = []
    for index, first in enumerate(columns):
        for second in columns[index + 1:]:
            if second not in rounds.linked[first]:
                continue
            weakest = rounds.weakest.get((first, second))
            if weakest is None:
                weakest = partial_correlation(training, [first], [second], [],
                                              threshold=threshold)
            links.append(ColumnLink(
                first=first, second=second, first_node=node_of[first],
                second_node=node_of[second], directed=node_of[first] != node_of[second],
                weakest=weakest,
                validation=partial_correlation(validation, [first], [second], weakest.given,
                                               threshold=threshold)))
    return links


def _node_links_of(column_links: list[ColumnLink],
                   drawn: dict[str, list[tuple[str, str]]]) -> list[NodeLink]:
    """The links between Nodes, each from the earlier, with the strongest column link
    between the two."""
    strongest: dict[tuple[str, str], ColumnLink] = {}
    for link in column_links:
        if not link.directed:
            continue
        pair = (link.first_node, link.second_node)
        if pair not in strongest or _strength_of(link) > _strength_of(strongest[pair]):
            strongest[pair] = link
    node_links = []
    for (cause, effect), link in strongest.items():
        node_links.append(NodeLink(
            cause=cause, effect=effect, strongest=link,
            drawn_in=[version for version, links in drawn.items() if (cause, effect) in links],
            sentence=_node_link_sentence(cause, effect, link)))
    return node_links


def _node_link_sentence(cause: str, effect: str, link: ColumnLink) -> str:
    """A Node link in words: the column pair behind it, its weakest strength on the Training
    part and the set that gave it, the same test on the Validation part, and what it may
    mean."""
    validation = link.validation
    measured_again = f"{_figures_of(validation)}{_rows_text(validation)}"
    if validation.why_not_testable is not None:
        measured_again = f"not measured: {validation.why_not_testable}"
    return (f"{cause} → {effect}: {cause} comes first, and {link.first} and {link.second} "
            f"stay related given every set tried. The weakest was "
            f"{strength_text(link.weakest)}; measured again, {measured_again}. "
            f"{cause} may affect {effect}, or something unmeasured may "
            "affect both.")


def _strength_of(link: ColumnLink) -> float:
    """A link's weakest strength, an untestable one counted as 0."""
    if math.isnan(link.weakest.strength):
        return 0.0
    return link.weakest.strength


def _dropped_sentence(training: CrossProductTable, rounds: _Rounds, cause: str,
                      effect: str) -> str:
    """Why a drawn link isn't supported: of the column pairs between its two Nodes, all
    dropped, the one that came nearest to being kept, given the set that dropped it."""
    nearest = None
    for first in training.nodes[cause]:
        for second in training.nodes[effect]:
            measured = rounds.weakest.get((first, second))
            if measured is None:
                measured = rounds.weakest.get((second, first))
            if measured is None:
                continue
            if nearest is None or measured.strength > nearest.strength:
                nearest = measured
    if nearest is None:
        return f"{cause} → {effect} couldn't be tested: too few rows for any of its tests."
    return _not_supported_sentence(cause, effect, nearest)


def _not_supported_sentence(cause: str, effect: str, measured: PartialCorrelation) -> str:
    """A drawn link the data doesn't support, in fixed words: its strength, interval and set,
    then the threshold it fell below, then the rows it read."""
    if measured.why_not_testable is not None:
        return f"{cause} → {effect} couldn't be tested: {measured.why_not_testable}."
    return (f"{cause} → {effect} is not supported by the data: {_figures_of(measured)} given "
            f"{_names_text(measured.given)}, below the threshold "
            f"{number_text(measured.threshold)}"
            f"{_rows_text(measured)}.")


def _proposal_of(training: CrossProductTable, validation: CrossProductTable,
                 node_links: list[NodeLink], rounds: _Rounds, threshold: float) -> Proposal:
    """The found graph as a Proposal for the Causal graph's next version."""
    notes = (f"Found by the tiered PC-stable search on the {training.part} part: a link kept "
             f"where its weakest partial correlation over every set tried reached its "
             f"threshold ({number_text(threshold)}, or twice the noise floor where that is "
             f"higher), with sets of up to {number_text(rounds.largest_set_tested)} columns "
             f"tried; each link's strength measured again on the {validation.part} part.")
    return Proposal(
        id="graph_search:found-graph", step="graph_search",
        columns=_columns_of_nodes(training, list(training.nodes)),
        change={"nodes": list(training.nodes),
                "edges": [{"cause": link.cause, "effect": link.effect} for link in node_links],
                "notes": notes},
        evidence=(f"The graph the data suggests, from {number_text(rounds.tests)} tests: "
                  f"{number_text(len(node_links))} links between Nodes. Accepted, it is saved "
                  "as the Causal graph's new version, beside the drawn ones, never merged with "
                  "them."))


def _search_not_run(training: CrossProductTable, validation: CrossProductTable,
                    drawn: dict[str, list[tuple[str, str]]], threshold: float,
                    rounds: _Rounds, seconds: float, time_limit_seconds: float) -> GraphSearch:
    """Where even the first round would pass the time limit: each drawn link tested on the
    Validation part instead, given the other drawn causes of the Node it points into."""
    needed, estimate = rounds.stopped_before
    not_supported: dict[str, list[str]] = {}
    for version, links in drawn.items():
        sentences = []
        for cause, effect in links:
            others = [other for other, into in links if into == effect and other != cause]
            measured = partial_correlation(validation, training.nodes[cause],
                                           training.nodes[effect],
                                           _columns_of_nodes(training, others),
                                           threshold=threshold)
            if measured.falls_below_threshold or measured.why_not_testable is not None:
                sentences.append(_not_supported_sentence(cause, effect, measured))
        not_supported[version] = sentences
    return GraphSearch(
        part=training.part, threshold=threshold, ran=False, stopped_early=False,
        largest_set_tested=None, tests=0, seconds=seconds, column_links=[], node_links=[],
        not_supported=not_supported,
        sentences=["The search was not run: its first round would need about "
                   f"{number_text(needed)} tests (about {_search_time_text(estimate)}), "
                   f"past the time limit of {_search_time_text(time_limit_seconds)}. "
                   "Instead, each drawn link is tested given the drawn graph's other arrows "
                   "into the Node it points into."],
        proposal=None)


def _search_time_text(seconds: float) -> str:
    """Choose seconds under two minutes, minutes under two hours, and hours beyond that."""
    if seconds < 1:
        return "under a second"
    if seconds < 120:
        return duration_text(seconds)
    if seconds < 7200:
        return duration_text(seconds / 60, "minute")
    return duration_text(seconds / 3600, "hour")
