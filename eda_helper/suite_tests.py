"""The tests table: the test grid by Target type and Predictor type, one row per test with
its function, the pairs it runs on, when it runs, its role and its tier.

explore's step runs `grid_of` over every Target and each of its Predictors. `pair_of` reads one
Target and one Predictor on the rows both have and names the pair's shape from their two types,
as the test grid does (`GRID`): a measure in two groups or more, two measures, shares of
yes in groups, a table of two category columns, or an ordered Target. Each row of `TESTS` lists
the shapes it runs on and when (always, where the rows pair up by Unit, where a group has
values beyond its box plot's outer fences, where every expected count is 5 or more, or where one
is under it), and `outcomes_of` runs every row that fits. Every test function has one shape: it
takes the `Pair`, a seed and the run's confidence level, and returns an `Outcome`.

What every pair gets:

- Welch's t-test and Welch's ANOVA always, never chosen by a check on the spreads, with
  Games-Howell's follow-up of every pair of levels after Welch's ANOVA;
- the rank test (Mann-Whitney, Wilcoxon's signed-rank, Kruskal-Wallis, Spearman, and Mood's
  median where a group has extreme outliers) always beside it, as a check that the result
  doesn't rest on how the values are spread, counted once with it; where the two disagree at
  the level 1 minus the run's confidence sets (the 5% level at 95%), the claim says so. A rank
  test of groups is read as a difference in distribution, never as one in medians alone;
- the paired t-test and Wilcoxon's signed-rank test in place of Welch's and Mann-Whitney's
  where every Unit has one row in each of two levels; the chi-square test or the two-proportion
  z-test for shares and tables, and Fisher's exact test in place of either where an expected
  count is under 5; Levene's, Brown-Forsythe's and F for the spreads; Pearson's and Spearman's
  correlations for two measures;
- each outcome: its statistic, degrees of freedom, exact p-value and rows; its effect in the
  Target's units, then standardized, each with its interval at the run's confidence level
  (`effect_sizes`, `associations`); each assumption it checked and whether it held; where one
  failed, which test to read instead. A claim whose every test failed an assumption is greyed
  with the reason, never dropped;
- per Target, its Predictors ranked by the size of their effect in the Target's units, with
  Benjamini-Hochberg across them (`grid_of`).

A declared hypothesis's `direction`, "greater" or "less", runs one-sided each test that has a
one-sided form (the t-tests, the two-proportion z-test, Mann-Whitney's and Wilcoxon's tests and
the two correlation tests, each a `TestRow` with `one_sided`): its p-value looks one way only,
as SciPy's or statsmodels' `alternative=` does, and each effect gives a one-sided bound at the
run's level, its open end infinite. Every other test, and every exploratory one, stays
two-sided, and a declared claim resting on a test with no one-sided form says so and why.

The tests the Run file names against a standard value (one proportion, one standard deviation)
are `STANDARD_TESTS`, and the two-way ANOVA is `two_way_anova`. SciPy at the Toolbox's oldest
supported version (1.14) has neither Welch's ANOVA (statsmodels' is used), nor Games-Howell,
nor Fisher's exact test beyond 2 by 2: the last two are written here, each held to values worked
by hand. Each row's Statistics guide entry names its sources.
"""

from __future__ import annotations

import dataclasses
import json
import math
import warnings
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy import special, stats
from statsmodels.stats.oneway import anova_oneway
from statsmodels.stats.proportion import confint_proportions_2indep, proportions_ztest

from . import associations
from .artifacts import artifact_id_of
from .associations import Association, kind_of
from .cache import exact_quantiles, file_names_of
# Cochran's rule and a group's skew are effect_sizes' own, used here rather than written
# twice.
from .effect_sizes import (EPSILON_SQUARED, GREATER, LESS, MOODS_MEDIAN_V, ODDS_RATIO,
                           SMALL_OR_SKEWED, TWO_SIDED, Effect, bound_of, bound_text,
                           direction_of, epsilon_squared, hedges_g,
                           is_small_or_skewed, mean_difference, median_difference,
                           moods_median_cramers_v, odds_ratio, omega_squared, one_sided_of,
                           percentile_contrast, rank_biserial, risk_difference, skew_of,
                           two_sided_level_of)
from .clean_dataset import unit_numbers_in_code_order_of
from .intervals import (benjamini_hochberg_adjusted, bootstrap_interval, interval_ends_of,
                        level_text, normal_reach_of, resamples_of, significance_level_of,
                        unit_codes_of)
from .records import ArtifactData, Claim, LedgerEntry, StepResult
from .refusals import refuse
from .run_file import STANDARD_TEST_NAMES
from .suite_transforms import numbers_of
from .text import number_text, p_value_text
from .wording import joined_as_list

# The fewest expected counts a chi-square p-value wants in each cell (SciPy's chi2_contingency).
FEWEST_EXPECTED = 5
# The fewest rows a group wants for Kruskal-Wallis's chi-square p-value (NIST 7.4.1: more
# than 4).
FEWEST_RANKED_ROWS = 5
# A value further than this many times the spread of its group's middle half past the group's
# quartiles is beyond its box plot's outer fences, an extreme outlier (NIST 1.3.3.7), which
# runs Mood's median test. The inner fences, at 1.5, would run it on almost any large group.
OUTER_FENCE = 3.0
# How many tables Fisher's exact test beyond 2 by 2 draws for its p-value.
FISHER_TABLES = 10_000
# The fewest rows a level of a grouping column needs to be a group; a level with fewer is left
# out of the pair, and the pair's note says so.
FEWEST_ROWS_A_LEVEL = 2
FEWEST_LEVELS = 2
# Games-Howell reads the studentized range at infinite degrees of freedom past these many,
# where it is quick to work out. A p-value then moves by under 0.0005 for up to 100 levels.
# An interval is then under 0.6% narrower for up to 200 levels; up to its cut-off, the
# degrees of freedom are rounded down to a whole number, so each critical value is worked out
# once per distinct whole number, and the interval is never narrower than at the pair's own
# degrees of freedom.
P_VALUE_INFINITE_DF = 10_000
CRITICAL_VALUE_INFINITE_DF = 1_000
# Games-Howell's critical values (`studentized_range_quantiles`): Newton's method stops once a
# step moves a quantile by under QUANTILE_TOLERANCE of itself, and leaves a quantile to SciPy
# after QUANTILE_STEPS, working QUANTILE_BLOCK quantiles at a time (each step then holds a few
# arrays of 4 MB). Each step's integrals are Gauss-Legendre sums of QUADRATURE_NODES points:
# over a standard normal out to NORMAL_EDGE standard deviations either side, and over the
# spread where it and the range have a chance above NEGLIGIBLE of being lower, with the range
# certainly below WIDEST_RANGE. With these, every quantile from 2 to 200 groups, at 1 to 1,000
# degrees of freedom and levels 0.8 to 0.999, is within 1e-6 of itself of SciPy's (1e-7 up to
# 100 groups).
QUANTILE_TOLERANCE = 1e-10
QUANTILE_STEPS = 50
QUANTILE_BLOCK = 32
QUADRATURE_NODES = 128
NORMAL_EDGE = 9.0
NEGLIGIBLE = 1e-15
WIDEST_RANGE = 20.0
_RANGE_NODES, _RANGE_WEIGHTS = np.polynomial.legendre.leggauss(QUADRATURE_NODES)
_RANGE_NODES = _RANGE_NODES * NORMAL_EDGE
_RANGE_WEIGHTS = _RANGE_WEIGHTS * NORMAL_EDGE * stats.norm.pdf(_RANGE_NODES)
_SPREAD_NODES, _SPREAD_WEIGHTS = np.polynomial.legendre.leggauss(QUADRATURE_NODES)

# The shapes a Target and a Predictor make together.
TWO_MEASURES = "two measures"
MEASURE_IN_TWO_GROUPS = "a measure in two groups"
MEASURE_IN_GROUPS = "a measure in three or more groups"
SHARES_IN_TWO_GROUPS = "a yes/no Target's shares in two groups"
SHARES_IN_GROUPS = "a yes/no Target's shares in three or more groups"
TABLE = "a table of two category columns"
ORDERED_IN_TWO_GROUPS = "an ordered Target in two groups"
ORDERED_IN_GROUPS = "an ordered Target in three or more groups"
ORDERED_PAIR = "an ordered Target against a measure or an ordered column"
UNTESTABLE = "not testable"

# The test grid: what each Target type (first) and Predictor type (second) make, with
# two levels in the grouping column and with three or more. Against a yes/no or category
# Target, a measure is compared across the Target's levels; an ordered Predictor of a number
# or a yes/no or category Target is read as its levels.
GRID = {
    ("number", "number"): (TWO_MEASURES, TWO_MEASURES),
    ("number", "yes/no"): (MEASURE_IN_TWO_GROUPS, MEASURE_IN_GROUPS),
    ("number", "category"): (MEASURE_IN_TWO_GROUPS, MEASURE_IN_GROUPS),
    ("number", "ordinal"): (MEASURE_IN_TWO_GROUPS, MEASURE_IN_GROUPS),
    ("yes/no", "number"): (MEASURE_IN_TWO_GROUPS, MEASURE_IN_GROUPS),
    ("yes/no", "yes/no"): (SHARES_IN_TWO_GROUPS, SHARES_IN_GROUPS),
    ("yes/no", "category"): (SHARES_IN_TWO_GROUPS, SHARES_IN_GROUPS),
    ("yes/no", "ordinal"): (SHARES_IN_TWO_GROUPS, SHARES_IN_GROUPS),
    ("category", "number"): (MEASURE_IN_TWO_GROUPS, MEASURE_IN_GROUPS),
    ("category", "yes/no"): (TABLE, TABLE),
    ("category", "category"): (TABLE, TABLE),
    ("category", "ordinal"): (TABLE, TABLE),
    ("ordinal", "number"): (ORDERED_PAIR, ORDERED_PAIR),
    ("ordinal", "ordinal"): (ORDERED_PAIR, ORDERED_PAIR),
    ("ordinal", "yes/no"): (ORDERED_IN_TWO_GROUPS, ORDERED_IN_GROUPS),
    ("ordinal", "category"): (ORDERED_IN_TWO_GROUPS, ORDERED_IN_GROUPS),
}

# When a row runs, beyond its shapes.
ALWAYS = "always"
PAIRED = "the rows pair up by Unit"
UNPAIRED = "the rows don't pair up by Unit"
OUTLIERS = "a group has values beyond its box plot's outer fences"
COUNTS_ENOUGH = "every expected count is 5 or more"
COUNTS_FEW = "an expected count is under 5"
# A row's role: the test a claim rests on; the rank test beside it, counted once with it; a
# check of the spreads; a follow-up of every pair of levels. Only the first two make a claim.
PRIMARY = "primary"
RANK = "rank"
CHECK = "check"
FOLLOW_UP = "follow-up"

# `effect_sizes.percentile_contrast`'s measure.
PERCENTILE_CHANGE = "change from the Predictor's 25th to its 75th percentile"
# Each effect size's Statistics guide entry, by the measure its `Effect` names.
EFFECT_GUIDE_ENTRIES = {
    "difference in means": "mean-difference",
    "Hedges' g": "hedges-g",
    "difference in medians": "median-difference",
    "rank-biserial correlation": "rank-biserial",
    "omega squared": "omega-squared",
    EPSILON_SQUARED: "epsilon-squared",
    MOODS_MEDIAN_V: "cramers-v-moods-median",
    "difference in shares of yes": "risk-difference",
    ODDS_RATIO: "odds-ratio",
    PERCENTILE_CHANGE: "percentile-contrast",
    "Pearson r": "pearson-r",
    "Spearman rho": "spearman-rho",
    "Cramér's V, bias-corrected": "cramers-v",
}

# The tests of groups' means, whose claims give the groups' spreads where a rank test parts.
WELCH_TESTS = ("welch_t", "welch_anova")
# The most levels of one value that a note names one by one.
MOST_LEVELS_NAMED = 6
# How a rank test is read.
DISTRIBUTION_NOTE = ("Read as a difference in distribution between the groups: {test} asks "
                     "whether a value from one group tends to be larger than one from "
                     "another, which a difference in spread or shape can show as well as a "
                     "shift.")
COCHRAN_RULE = ("each group's mean close to normal (Cochran's rule: at least 30 rows, and more "
                "rows than 25 times its squared skew)")
# The columns of a Target's ranking table, one row per Predictor.
RANKING_COLUMNS = ["rank", "predictor", "test", "measure", "estimate", "low", "high",
                   "standardized measure", "standardized", "standardized low",
                   "standardized high", "p-value", "adjusted p-value", "n", "rank test",
                   "rank test p-value", "tests agree", "ranked by", "greyed reason"]
# How statsmodels' two-proportion z-test names each one-sided direction.
PROPORTIONS_ALTERNATIVES = {TWO_SIDED: TWO_SIDED, GREATER: "larger", LESS: "smaller"}
# Which way the Target goes in each one-sided direction: in its units, and for a standardized
# effect, on its scale.
GOES = {GREATER: "higher", LESS: "lower"}
GOES_STANDARDIZED = {GREATER: "above 0", LESS: "below 0"}


@dataclass(frozen=True, kw_only=True)
class Pair:
    """One Target and one Predictor on the rows both have, read once for every test of the
    pair, and built once, whole, by `pair_of`.

    `target` and `predictor` are the two columns on those rows, and `target_values` and
    `predictor_values` the same as numbers, a category's as its codes. `shape` is what the two
    types make (`GRID`), or `UNTESTABLE`, with `untestable` saying why. In a shape of groups,
    `groups` hold the measured column's values in each level of the other, in the levels'
    order, named by `levels`; `measured_is_target` says whether the measured column is the
    Target (a measure against a yes/no or category Target is measured across its levels).
    `units` is each of the pair's rows' Unit, where a Unit key is named, as
    `intervals.unit_codes_of` numbers the Units of the rows both have. `paired`
    holds the measure in each of two levels, Unit by Unit in one order, where every Unit has
    one row in each; otherwise it is empty. `spreads` are the groups' standard deviations,
    which stay once the rows are let go. `notes` say what was left out and how the rows sit
    by Unit. `n` is how many rows the pair holds."""

    target: pd.Series
    predictor: pd.Series
    target_kind: str
    predictor_kind: str
    shape: str
    target_values: np.ndarray
    predictor_values: np.ndarray
    measured_is_target: bool = True
    groups: list[np.ndarray] = field(default_factory=list)
    levels: list[str] = field(default_factory=list)
    units: np.ndarray | None = None
    paired: list[np.ndarray] = field(default_factory=list)
    spreads: list[float] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    untestable: str | None = None
    n: int


@dataclass(frozen=True, kw_only=True)
class Assumption:
    """One assumption a test leans on, in plain words, whether it held on these rows, and the
    evidence, such as "the smallest group, south, has 8 rows"."""

    name: str
    held: bool
    evidence: str


@dataclass(frozen=True, kw_only=True)
class Outcome:
    """One test's outcome on one Target and one Predictor.

    `test` names its row; `statistic` is the test's own (its row says which), `df` its degrees
    of freedom (empty where it has none), `p_value` exact and `n` the rows tested. `compared`
    says which level less which, where an effect is a difference. `in_units` is the effect in
    the Target's units, given first, and `standardized` the effect free of units, second; either
    is None where the pair has none. `assumptions` are those checked; `note` says what a reader
    must know, such as which test to read instead. `follow_ups` is Games-Howell's table of
    every pair of levels. `direction` is the way the p-value and the effects' intervals look:
    `TWO_SIDED`, or a declared hypothesis's `GREATER` or `LESS`, where each interval is a
    one-sided bound, its other end infinite."""

    test: str
    target: str
    predictor: str
    statistic: float
    df: tuple[float, ...]
    p_value: float
    n: int
    compared: str = ""
    in_units: Effect | None = None
    standardized: Effect | None = None
    assumptions: list[Assumption] = field(default_factory=list)
    note: str = ""
    follow_ups: pd.DataFrame | None = None
    direction: str = TWO_SIDED


@dataclass(frozen=True, kw_only=True)
class TestRow:
    """One row of the tests table: the test's `name` and `title`, its `function`, the pair
    `shapes` it runs on, when it runs there (`runs_when`), its `role` (the test a claim rests
    on, the rank test beside it, a check of the spreads, or a follow-up), the name of its
    `statistic`, its `tier` (every grid row is "always": run on every pair it fits) and the file
    name of its Statistics guide entry, in docs/guide/, without its extension. `one_sided`
    says the test has a one-sided form, which a declared hypothesis's direction runs: its
    `function` then takes the direction too, after the level."""

    name: str
    title: str
    function: (Callable[[Pair, int, float], Outcome]
               | Callable[[Pair, int, float, str], Outcome])
    shapes: tuple[str, ...]
    runs_when: str
    role: str
    statistic: str
    tier: str
    guide_entry: str
    one_sided: bool = False


@dataclass(frozen=True, kw_only=True)
class StandardRow:
    """One row of the table of tests against a standard value the Run file names: the test's
    `name` and `title`, its `function` (a column, the standard and the run's confidence
    level), the column types it takes,
    the name of its `statistic`, its `tier` ("named": run only when the Run file names it) and
    its Statistics guide entry."""

    name: str
    title: str
    function: Callable[[pd.Series, float, float], Outcome]
    column_kinds: tuple[str, ...]
    statistic: str
    tier: str
    guide_entry: str


# --- Reading a pair -----------------------------------------------------------------------


def pair_of(columns: dict[str, pd.Series], target: str, predictor: str,
            unit_key: str | None = None) -> Pair:
    """The Target `target` and the Predictor `predictor` of `columns`, as `open_clean_dataset`
    gives them, on the rows both have (and the Unit key, where `unit_key` names it), with
    their shape and, in a shape of groups, the groups. A level with fewer than 2 rows is left
    out, and the pair's notes say so. A date is refused, as `associations.kind_of` does."""
    kinds = (kind_of(columns[target]), kind_of(columns[predictor]))
    present = columns[target].notna().to_numpy() & columns[predictor].notna().to_numpy()
    units = None
    if unit_key is not None:
        present &= columns[unit_key].notna().to_numpy()
        units = unit_codes_of(unit_numbers_in_code_order_of(columns[unit_key])[present])
    target_rows = _rows_of(columns[target], present)
    predictor_rows = _rows_of(columns[predictor], present)
    if GRID[kinds][0] in (TWO_MEASURES, ORDERED_PAIR, TABLE):
        return _two_columns_pair_of(target_rows, predictor_rows, kinds, units)
    return _groups_pair_of(target_rows, predictor_rows, kinds, units)


def _rows_of(column: pd.Series, present: np.ndarray) -> pd.Series:
    """`column` on the `present` rows, numbered from 0, with no unused level."""
    rows = column[present].reset_index(drop=True)
    if isinstance(rows.dtype, pd.CategoricalDtype):
        return rows.cat.remove_unused_categories()
    return rows


def _level_names(column: pd.Series) -> list[str]:
    """A category's levels as a Report names them: "no" and "yes" for a yes/no column."""
    if kind_of(column) == "yes/no":
        return ["no", "yes"]
    return [str(level) for level in column.cat.categories]


def _two_columns_pair_of(target: pd.Series, predictor: pd.Series, kinds: tuple[str, str],
                         units: np.ndarray | None) -> Pair:
    """The Pair of two measures, an ordered column and another, or a table of two category
    columns: both columns as numbers, why it can't be tested where it can't, and where Units
    repeat, a note saying so."""
    shape = GRID[kinds][0]
    target_values, predictor_values = numbers_of(target), numbers_of(predictor)
    if shape == TABLE:
        untestable = _why_table_untestable(target, predictor)
    else:
        untestable = _why_two_columns_untestable(target, predictor, target_values,
                                                 predictor_values)
    notes = []
    if units is not None and untestable is None:
        notes = _repeated_units_notes(units)
    if untestable is not None:
        shape = UNTESTABLE
    return Pair(target=target, predictor=predictor, target_kind=kinds[0],
                predictor_kind=kinds[1], shape=shape, target_values=target_values,
                predictor_values=predictor_values, units=units, notes=notes,
                untestable=untestable, n=len(target))


def _groups_pair_of(target: pd.Series, predictor: pd.Series, kinds: tuple[str, str],
                    units: np.ndarray | None) -> Pair:
    """The Pair of a measured column in the levels of the other: each level with at least 2
    rows a group of the measured column's values, the other levels' rows left out of the pair
    and noted; and, where Units are named, the rows paired by Unit or their repeats noted. The
    Target is measured unless it is a yes/no or category Target against a measure."""
    measured_is_target = kinds[1] != "number"
    grouping = target
    if measured_is_target:
        grouping = predictor
    counts = grouping.value_counts(sort=False)
    left_out = [str(level) for level, count in counts.items() if count < FEWEST_ROWS_A_LEVEL]
    notes = []
    if left_out:
        kept = grouping.isin(counts[counts >= FEWEST_ROWS_A_LEVEL].index).to_numpy()
        target, predictor, grouping = (_rows_of(target, kept), _rows_of(predictor, kept),
                                       _rows_of(grouping, kept))
        if units is not None:
            units = units[kept]
        notes.append(f"Left out: {', '.join(left_out)} of {grouping.name}, with fewer than "
                     f"{number_text(FEWEST_ROWS_A_LEVEL)} rows each.")
    target_values, predictor_values = numbers_of(target), numbers_of(predictor)
    measured, codes = target_values, predictor_values
    if not measured_is_target:
        measured, codes = predictor_values, target_values
    levels = _level_names(grouping)
    groups = [measured[codes == code] for code in range(len(levels))]
    shape = GRID[kinds][0]
    if len(groups) > FEWEST_LEVELS:
        shape = GRID[kinds][1]
    untestable = _why_groups_untestable(shape, target, predictor, groups, str(grouping.name))
    paired = []
    if units is not None and untestable is None:
        paired, unit_notes, untestable = _unit_reading_of(shape, measured_is_target, units,
                                                          target_values, predictor_values)
        notes += unit_notes
    spreads = []
    if untestable is None:
        spreads = [float(np.std(group, ddof=1)) for group in groups]
    else:
        shape = UNTESTABLE
    return Pair(target=target, predictor=predictor, target_kind=kinds[0],
                predictor_kind=kinds[1], shape=shape, target_values=target_values,
                predictor_values=predictor_values, measured_is_target=measured_is_target,
                groups=groups, levels=levels, units=units, paired=paired, spreads=spreads,
                notes=notes, untestable=untestable, n=len(target))


def _why_table_untestable(target: pd.Series, predictor: pd.Series) -> str | None:
    """Why a table of the two columns' levels, or a yes/no Target's shares in groups, can't
    be tested, or None when it can."""
    if min(_table_of(target, predictor).shape) < FEWEST_LEVELS:
        return (f"{target.name} or {predictor.name} holds only one level in the rows both "
                "have, so neither can be tested against the other.")
    return None


def _why_two_columns_untestable(target: pd.Series, predictor: pd.Series,
                                target_values: np.ndarray,
                                predictor_values: np.ndarray) -> str | None:
    """Why two measures, or an ordered column and another, can't be tested, or None."""
    if len(target_values) < associations.FEWEST_PAIRED_ROWS:
        return (f"Only {number_text(len(target_values))} rows have both {target.name} and "
                f"{predictor.name}, too few to test.")
    if np.ptp(target_values) == 0 or np.ptp(predictor_values) == 0:
        return (f"{target.name} or {predictor.name} holds only one value in the rows both "
                "have, so neither can be tested against the other.")
    return None


def _why_groups_untestable(shape: str, target: pd.Series, predictor: pd.Series,
                           groups: list[np.ndarray], grouping: str) -> str | None:
    """Why a measure, or a yes/no Target's shares, in the levels of the column `grouping`
    can't be tested, or None."""
    if shape in (SHARES_IN_TWO_GROUPS, SHARES_IN_GROUPS):
        return _why_table_untestable(target, predictor)
    if len(groups) < FEWEST_LEVELS:
        return (f"{grouping} has fewer than two levels with "
                f"{number_text(FEWEST_ROWS_A_LEVEL)} rows or more.")
    if all(np.ptp(group) == 0 for group in groups):
        return "Each group holds one value repeated, so there is no spread to test against."
    return None


def _unit_reading_of(shape: str, measured_is_target: bool, units: np.ndarray,
                     target_values: np.ndarray, predictor_values: np.ndarray
                     ) -> tuple[list[np.ndarray], list[str], str | None]:
    """How a measure's rows in two levels sit by Unit: paired, the measure in each level Unit
    by Unit, where every Unit has one row in each, with a note saying so, and why the pair
    can't be tested where every Unit's value moves by the same amount; otherwise not paired,
    with a note where Units repeat. As (paired, notes, why untestable)."""
    if shape == MEASURE_IN_TWO_GROUPS and measured_is_target:
        frame = pd.DataFrame({"unit": units, "level": predictor_values,
                              "value": target_values})
        rows_a_unit = frame.groupby(["unit", "level"]).size()
        if (rows_a_unit == 1).all() and len(rows_a_unit) == 2 * frame["unit"].nunique():
            wide = frame.pivot(index="unit", columns="level", values="value")
            paired = [wide[0.0].to_numpy(), wide[1.0].to_numpy()]
            notes = [f"Paired: each of {number_text(len(wide))} Units has one row in each "
                     "level."]
            if _is_one_difference(*paired):
                return paired, notes, ("Every Unit's value moves by the same amount between "
                                       "the two levels, so there is no spread to test against.")
            return paired, notes, None
    return [], _repeated_units_notes(units), None


def _is_one_difference(first: np.ndarray, second: np.ndarray) -> bool:
    """Whether every pair of `first` and `second` differs by the same amount, but for the
    rounding of the two."""
    rounding = 4 * np.finfo(np.float64).eps * max(np.abs(first).max(), np.abs(second).max())
    return bool(np.ptp(second - first) <= rounding)


def _repeated_units_notes(units: np.ndarray) -> list[str]:
    """A note where Units repeat, which tests of independent rows don't allow; none where
    each Unit has one row."""
    most = int(np.bincount(units).max())
    if most > 1:
        return [f"Units appear more than once (up to {number_text(most)} rows each), so rows "
                "of one Unit may move together, and these p-values may be too small and the "
                "intervals too narrow."]
    return []


def _table_of(target: pd.Series, predictor: pd.Series) -> np.ndarray:
    """The counts of a pair's Target levels (down) by its Predictor levels (across), with no
    empty row or column."""
    table = pd.crosstab(target.cat.codes, predictor.cat.codes).to_numpy()
    return table[table.sum(axis=1) > 0][:, table.sum(axis=0) > 0]


def outcomes_of(pair: Pair, seed: int, level: float,
                direction: str = TWO_SIDED) -> list[Outcome]:
    """Every test of `TESTS` that runs on `pair`, in the table's order: each row whose shapes
    hold the pair's and whose condition holds, seeded with `seed` for the bootstrap intervals,
    each interval at confidence `level`. A declared hypothesis's `direction`, `GREATER` or
    `LESS`, runs each row with a one-sided form one-sided; every other row runs two-sided. An
    empty list for a pair that can't be tested."""
    outcomes = []
    for row in TESTS:
        if pair.shape not in row.shapes or not CONDITIONS[row.runs_when](pair):
            continue
        if row.one_sided:
            outcomes.append(row.function(pair, seed, level, direction))
        else:
            outcomes.append(row.function(pair, seed, level))
    return outcomes


# --- When a row runs -----------------------------------------------------------------------


def _always(pair: Pair) -> bool:
    """Every pair of a row's shapes."""
    return True


def _is_paired(pair: Pair) -> bool:
    """Whether every Unit has one row in each of the two levels."""
    return len(pair.paired) > 0


def _is_unpaired(pair: Pair) -> bool:
    """Whether the rows don't pair up by Unit."""
    return len(pair.paired) == 0


def _is_unpaired_with_outliers(pair: Pair) -> bool:
    """Whether the rows don't pair up and some group has a value beyond its box plot's outer
    fences, while some value lies above the median of all the rows and some not (so Mood's
    median test has a table to read)."""
    values = np.concatenate(pair.groups)
    grand_median = float(np.median(values))
    if _is_paired(pair) or values.max() <= grand_median:
        return False
    for group in pair.groups:
        low, high = exact_quantiles(group, [0.25, 0.75])
        reach = OUTER_FENCE * (high - low)
        if group.min() < low - reach or group.max() > high + reach:
            return True
    return False


def _has_enough_counts(pair: Pair) -> bool:
    """Whether every expected count of the pair's table is 5 or more."""
    return _smallest_expected(_table_of(pair.target, pair.predictor)) >= FEWEST_EXPECTED


def _has_few_counts(pair: Pair) -> bool:
    """Whether an expected count of the pair's table is under 5."""
    return not _has_enough_counts(pair)


def _smallest_expected(table: np.ndarray) -> float:
    """The smallest count a table's cells would hold if its rows and columns were unrelated."""
    return float(stats.contingency.expected_freq(table).min())


# --- A measure in groups --------------------------------------------------------------------


def welch_t(pair: Pair, seed: int, level: float, direction: str = TWO_SIDED) -> Outcome:
    """Welch's t-test of the second group's mean less the first's, with the difference in
    means then Hedges' g; against a yes/no Target, the change in its share of yes from the
    Predictor's 25th to its 75th percentile in place of the difference in means. One-sided
    in `direction` where it isn't `TWO_SIDED`."""
    first, second = pair.groups
    with warnings.catch_warnings():
        # A group of one value has no spread to lose precision in: the other's gives the test.
        warnings.filterwarnings("ignore", "Precision loss occurred", RuntimeWarning)
        result = stats.ttest_ind(second, first, equal_var=False, alternative=direction)
    effect_level = two_sided_level_of(level, direction)
    in_units = None
    if pair.measured_is_target:
        in_units = mean_difference(second, first, seed, effect_level)
    elif pair.target_kind == "yes/no":
        in_units = _change_across_percentiles(pair.predictor_values, pair.target_values,
                                             effect_level)
    assumption = _means_assumption(pair)
    note = _spreads_note(pair.groups, "Welch's t-test", level)
    if not assumption.held:
        note += " A group is too small or skewed, so read Mann-Whitney's test, run beside it."
    return _outcome_of(pair, "welch_t", float(result.statistic), (float(result.df),),
                       float(result.pvalue), in_units=in_units,
                       standardized=hedges_g(second, first, seed, effect_level),
                       assumptions=[assumption], note=note, direction=direction)


def mann_whitney(pair: Pair, seed: int, level: float, direction: str = TWO_SIDED) -> Outcome:
    """Mann-Whitney's test of the second group against the first, with the difference in
    medians (for a measured Target) then the rank-biserial correlation. One-sided in
    `direction` where it isn't `TWO_SIDED`."""
    first, second = pair.groups
    result = stats.mannwhitneyu(second, first, alternative=direction)
    effect_level = two_sided_level_of(level, direction)
    in_units = None
    if pair.measured_is_target and pair.target_kind == "number":
        in_units = median_difference(second, first, seed, effect_level)
    return _outcome_of(pair, "mann_whitney", float(result.statistic), (),
                       float(result.pvalue), in_units=in_units,
                       standardized=rank_biserial(second, first, effect_level),
                       note=DISTRIBUTION_NOTE.format(test="Mann-Whitney's test"),
                       direction=direction)


def paired_t(pair: Pair, seed: int, level: float, direction: str = TWO_SIDED) -> Outcome:
    """The paired t-test of the second level's value less the first's, Unit by Unit, with the
    mean of those differences and its interval (the bootstrap's where the differences are too
    few or skewed for their mean to be close to normal). A standardized effect isn't given.
    One-sided in `direction` where it isn't `TWO_SIDED`."""
    first, second = pair.paired
    differences = second - first
    result = stats.ttest_rel(second, first, alternative=direction)
    held = not is_small_or_skewed([differences])
    if held:
        # SciPy's interval of a one-sided test is the one-sided bound at `level` already.
        interval = result.confidence_interval(level)
        bounds, method = (float(interval.low), float(interval.high)), "paired t interval"
    else:
        effect_level = two_sided_level_of(level, direction)
        bounds = bootstrap_interval([differences], _mean_of, seed, effect_level)
        method = (f"percentile bootstrap, {number_text(resamples_of(effect_level))} "
                  f"resamples, seed {seed}, {SMALL_OR_SKEWED}")
    in_units = Effect(measure="mean of the paired differences",
                      estimate=float(differences.mean()), interval=bounds,
                      interval_method=method, standardized=False, n=2 * len(differences))
    assumption = Assumption(
        name="the paired differences' mean close to normal (Cochran's rule)", held=held,
        evidence=(f"{number_text(len(differences))} pairs, skew "
                  f"{number_text(skew_of(differences))}"))
    note = ""
    if not held:
        note = "The differences are too few or skewed, so read Wilcoxon's signed-rank test."
    return _outcome_of(pair, "paired_t", float(result.statistic), (float(result.df),),
                       float(result.pvalue), in_units=in_units, assumptions=[assumption],
                       note=note, direction=direction)


def wilcoxon(pair: Pair, seed: int, level: float, direction: str = TWO_SIDED) -> Outcome:
    """Wilcoxon's signed-rank test of the paired differences, second level less first, with
    their median and its bootstrap interval. A standardized effect isn't given. One-sided in
    `direction` where it isn't `TWO_SIDED`."""
    first, second = pair.paired
    differences = second - first
    result = stats.wilcoxon(second, first, alternative=direction)
    effect_level = two_sided_level_of(level, direction)
    in_units = Effect(measure="median of the paired differences",
                      estimate=float(np.median(differences)),
                      interval=bootstrap_interval([differences], _median_of, seed,
                                                  effect_level),
                      interval_method=(f"percentile bootstrap, "
                                       f"{number_text(resamples_of(effect_level))} resamples, "
                                       f"seed {seed}, since no analytic interval exists"),
                      standardized=False, n=2 * len(differences))
    note = ("Read as a difference in distribution: Wilcoxon's signed-rank test asks whether "
            "the paired differences tend to fall more on one side of zero than the other.")
    return _outcome_of(pair, "wilcoxon", float(result.statistic), (), float(result.pvalue),
                       in_units=in_units, note=note, direction=direction)


def welch_anova(pair: Pair, seed: int, level: float) -> Outcome:
    """Welch's ANOVA of the groups' means (statsmodels' `anova_oneway`), with the largest gap
    between two levels' means and its Games-Howell interval, then omega squared."""
    values = np.concatenate(pair.groups)
    labels = np.repeat(np.arange(len(pair.groups)), [len(group) for group in pair.groups])
    with np.errstate(divide="ignore", invalid="ignore"):
        result = anova_oneway(values, labels, use_var="unequal")
    in_units = None
    if pair.measured_is_target and pair.target_kind == "number":
        in_units = _largest_gap_of(_games_howell_intervals(pair.groups, pair.levels, level),
                                   len(pair.target))
    assumption = _means_assumption(pair)
    note = _spreads_note(pair.groups, "Welch's ANOVA", level)
    statistic, p_value = float(result.statistic), float(result.pvalue)
    df = tuple(float(each) for each in result.df)
    of_one_value = _levels_of_one_value(pair.groups, pair.levels)
    if of_one_value:
        # Rounding can leave such a group a spread just above 0, and so all the weight.
        statistic, df, p_value = math.nan, (), math.nan
        note += (f" {_holding_one_value_text(of_one_value)} repeated, a spread of 0, which "
                 "Welch's ANOVA can't weigh. So it gives no p-value: read Kruskal-Wallis's "
                 "test, run beside it.")
    elif not assumption.held:
        note += (" A group is too small or skewed, so read Kruskal-Wallis's test, run beside "
                 "it.")
    return _outcome_of(pair, "welch_anova", statistic, df, p_value, in_units=in_units,
                       standardized=omega_squared(pair.groups, seed, level),
                       assumptions=[assumption], note=note)


def _levels_of_one_value(groups: list[np.ndarray], levels: list[str]) -> list[str]:
    """The `levels` whose group of `groups` holds one value alone."""
    return [level for group, level in zip(groups, levels, strict=True) if np.ptp(group) == 0]


def _holding_one_value_text(levels: list[str]) -> str:
    """That `levels` hold one value each, as a sentence opens: "north holds one value"."""
    if len(levels) == 1:
        return f"{levels[0]} holds one value"
    if len(levels) > MOST_LEVELS_NAMED:
        others = len(levels) - MOST_LEVELS_NAMED + 1
        levels = [*levels[:-others], f"{number_text(others)} other levels"]
    return f"{joined_as_list(levels)} each hold one value"


def games_howell(pair: Pair, seed: int, level: float) -> Outcome:
    """Games and Howell's follow-up of Welch's ANOVA: every pair of levels' difference in
    means, with its p-value and its interval, each allowing for every pair compared, in
    `follow_ups`. The outcome's own statistic and p-value are those of the pair with the
    largest gap."""
    table = games_howell_table(pair.groups, pair.levels, level)
    largest = table.loc[table["difference"].abs().idxmax()]
    in_units = None
    if pair.measured_is_target and pair.target_kind == "number":
        in_units = _largest_gap_of(table, len(pair.target))
    note = ("Each pair's p-value and interval allow for every pair of levels compared, and "
            "for their spreads differing.")
    of_one_value = _levels_of_one_value(pair.groups, pair.levels)
    if len(of_one_value) > 1:
        note += (f" {_holding_one_value_text(of_one_value)} repeated, so nothing in the data "
                 "says how far a difference between two of them could move: it has no interval "
                 "and no p-value.")
    return _outcome_of(pair, "games_howell", float(largest["t"]), (float(largest["df"]),),
                       float(largest["p_value"]),
                       compared=f"{largest['second']} less {largest['first']}",
                       in_units=in_units, note=note, follow_ups=table)


def games_howell_table(groups: list[np.ndarray], levels: list[str],
                       level: float) -> pd.DataFrame:
    """Games and Howell's (1976) test of every pair of groups, each named by its level in
    `levels`: the second's mean less the first's, Welch's standard error and degrees of
    freedom, and the p-value and the interval at confidence `level` from the studentized range
    over all the groups, so each allows for every pair. Every pair is worked out at once:
    the p-values in one call, at infinite degrees of freedom past `P_VALUE_INFINITE_DF`, and
    the intervals by `_games_howell_intervals`."""
    table = _games_howell_intervals(groups, levels, level)
    df = table["df"].to_numpy()
    p_value_df = np.where(df > P_VALUE_INFINITE_DF, np.inf, df)
    table["p_value"] = stats.studentized_range.sf(
        np.abs(table["t"].to_numpy()) * math.sqrt(2), len(groups), p_value_df)
    return table


def _games_howell_intervals(groups: list[np.ndarray], levels: list[str],
                            level: float) -> pd.DataFrame:
    """`games_howell_table` without its p-values, the slow part, which Welch's ANOVA's
    largest gap doesn't read: each pair's difference, interval, t and degrees of freedom, the
    critical values from `_critical_values_of`."""
    sizes = np.array([len(group) for group in groups], dtype=np.float64)
    means = np.array([group.mean() for group in groups])
    # Rounding can leave a group of one value a variance just above 0.
    shares = np.array([0.0 if np.ptp(group) == 0 else group.var(ddof=1)
                       for group in groups]) / sizes
    # Each pair of groups, as a first and a second index: (0, 1), (0, 2), ..., (1, 2), ...
    first, second = np.triu_indices(len(groups), k=1)
    error = np.sqrt(shares[first] + shares[second])
    difference = means[second] - means[first]
    # Two groups that each hold one value have no spread, so no degrees of freedom, no t and
    # no interval: one of no width would read as certainty.
    error[error == 0] = math.nan
    with np.errstate(invalid="ignore"):
        df = (shares[first] + shares[second]) ** 2 / (
            shares[first] ** 2 / (sizes[first] - 1) + shares[second] ** 2 / (sizes[second] - 1))
        t = difference / error
    margin = _critical_values_of(level, len(groups), df) / math.sqrt(2) * error
    names = np.array(levels, dtype=object)
    return pd.DataFrame({"first": names[first], "second": names[second],
                         "difference": difference, "low": difference - margin,
                         "high": difference + margin, "t": t, "df": df})


def _critical_values_of(level: float, groups: int, df: np.ndarray) -> np.ndarray:
    """The studentized range's critical value at confidence `level` for `groups` groups, at
    each of `df`, the pairs' degrees of freedom, rounded down to a whole number, or infinite
    past `CRITICAL_VALUE_INFINITE_DF`: each distinct value worked out once, all at once
    (`studentized_range_quantiles`)."""
    whole = np.floor(df)
    whole[df > CRITICAL_VALUE_INFINITE_DF] = np.inf
    distinct, where = np.unique(whole, return_inverse=True)
    return studentized_range_quantiles(level, groups, distinct)[where]


def studentized_range_quantiles(level: float, groups: int, df: np.ndarray) -> np.ndarray:
    """The studentized range's quantile at `level` for `groups` groups at each of `df`, the
    degrees of freedom: SciPy's `studentized_range.ppf`, worked out for every value at once.
    At infinite degrees of freedom it is SciPy's, a quick one-dimensional integral. Elsewhere
    Newton's method starts there and steps on the log of the quantile, where the upper tail's
    log is close to a straight line, until a step moves it by under QUANTILE_TOLERANCE;
    `_studentized_range_tail` gives each step's tail and density. SciPy's own search takes
    about fifteen of its numerical integrals for each value; this takes five or so steps for
    QUANTILE_BLOCK values together, which bounds the memory a step takes."""
    df = np.asarray(df, dtype=np.float64)
    infinite_df = float(stats.studentized_range.ppf(level, groups, np.inf))
    quantiles = np.full(df.shape, infinite_df)
    for start in range(0, len(df), QUANTILE_BLOCK):
        block = slice(start, start + QUANTILE_BLOCK)
        quantiles[block] = _quantiles_from(quantiles[block], level, groups, df[block])
    return quantiles


def _quantiles_from(start: np.ndarray, level: float, groups: int,
                    df: np.ndarray) -> np.ndarray:
    """`studentized_range_quantiles` at each of `df`, by Newton's method from `start`; a
    value not settled in QUANTILE_STEPS steps is SciPy's own."""
    log_quantile = np.log(start)
    moving = np.isfinite(df)
    for _ in range(QUANTILE_STEPS):
        if not moving.any():
            return np.exp(log_quantile)
        quantile = np.exp(log_quantile[moving])
        tail, density = _studentized_range_tail(quantile, groups, df[moving])
        step = (np.log(tail) - math.log1p(-level)) * tail / (density * quantile)
        log_quantile[moving] += step
        moving[moving] = np.abs(step) > QUANTILE_TOLERANCE
    log_quantile[moving] = np.log(stats.studentized_range.ppf(level, groups, df[moving]))
    return np.exp(log_quantile)


def _studentized_range_tail(quantile: np.ndarray, groups: int,
                            df: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The studentized range's upper tail beyond each of `quantile` for `groups` groups, at
    each of `df`, finite degrees of freedom, and its density there. The studentized range is
    the range of `groups` standard normals over an independent spread s, the square root of
    a chi-square over its degrees of freedom; its distribution is the range's
    (`_normal_range_distribution`) at quantile times s, averaged over s. The average is a
    Gauss-Legendre sum on the log of s, over where both s and the range at quantile times s
    have a chance above NEGLIGIBLE of being lower, and the range is not certainly below
    quantile times s: past WIDEST_RANGE it is, so that part adds s's own upper tail there."""
    # The range is below width w with a chance under groups (w / sqrt(2 pi))^(groups - 1),
    # under NEGLIGIBLE below `narrowest`.
    narrowest = math.sqrt(2 * math.pi) * (NEGLIGIBLE / groups) ** (1 / (groups - 1))
    low = np.maximum(np.log(stats.chi2.ppf(NEGLIGIBLE, df) / df) / 2,
                     np.log(narrowest / quantile))
    high = np.minimum(np.log(stats.chi2.isf(NEGLIGIBLE, df) / df) / 2,
                      np.log(WIDEST_RANGE / quantile))
    # Where s is almost certainly too small for the range to reach, a span left to sum over.
    low = np.minimum(low, high - 1)
    half = (high - low) / 2
    log_spread = ((low + high) / 2)[:, None] + half[:, None] * _SPREAD_NODES
    spread = np.exp(log_spread)
    shape = df[:, None] / 2
    # s's density on the log of s: 2 (df/2)^(df/2) / Gamma(df/2) s^df exp(-df s^2 / 2).
    log_density = (shape * np.log(shape) - special.gammaln(shape) + math.log(2)
                   + 2 * shape * log_spread - shape * spread ** 2)
    weights = _SPREAD_WEIGHTS * half[:, None] * np.exp(log_density)
    below, density = _normal_range_distribution(quantile[:, None] * spread, groups)
    beyond = stats.chi2.sf(df * (WIDEST_RANGE / quantile) ** 2, df)
    tail = 1 - np.sum(weights * below, axis=1) - beyond
    return tail, np.sum(weights * spread * density, axis=1)


def _normal_range_distribution(width: np.ndarray, groups: int) -> tuple[np.ndarray, np.ndarray]:
    """The chance that the range of `groups` standard normals is below each of `width`, and
    its density there: the integral over z of groups phi(z) (Phi(z) - Phi(z - width))^(groups
    - 1), the highest at z and the rest within `width` below it, as a Gauss-Legendre sum over
    z from -NORMAL_EDGE to NORMAL_EDGE."""
    shifted = _RANGE_NODES - width[..., None]
    within = special.ndtr(_RANGE_NODES) - special.ndtr(shifted)
    all_but_one = within ** (groups - 2)
    below = groups * np.sum(_RANGE_WEIGHTS * all_but_one * within, axis=-1)
    density = groups * (groups - 1) * np.sum(
        _RANGE_WEIGHTS * stats.norm.pdf(shifted) * all_but_one, axis=-1)
    return below, density


def kruskal_wallis(pair: Pair, seed: int, level: float) -> Outcome:
    """Kruskal and Wallis's test of the groups, with epsilon squared."""
    result = stats.kruskal(*pair.groups)
    sizes = [len(group) for group in pair.groups]
    smallest = int(np.argmin(sizes))
    assumption = Assumption(
        name=(f"each group has at least {number_text(FEWEST_RANKED_ROWS)} rows, for the test's "
              "chi-square p-value"),
        held=min(sizes) >= FEWEST_RANKED_ROWS,
        evidence=(f"the smallest group, {pair.levels[smallest]}, has "
                  f"{number_text(min(sizes))} rows"))
    note = DISTRIBUTION_NOTE.format(test="Kruskal-Wallis's test")
    if not assumption.held:
        note += " A group is too small for its p-value to be more than rough."
    return _outcome_of(pair, "kruskal_wallis", float(result.statistic),
                       (len(pair.groups) - 1,), float(result.pvalue),
                       standardized=epsilon_squared(pair.groups, seed, level),
                       assumptions=[assumption], note=note)


def moods_median(pair: Pair, seed: int, level: float) -> Outcome:
    """Mood's median test of the groups (SciPy's, its ties counted below), with Cramer's V of
    its table; run where a group has values beyond its box plot's outer fences."""
    result = stats.median_test(*pair.groups)
    assumption = _counts_assumption(result.table)
    note = ("Run because a group has values beyond its box plot's outer fences (3 times the "
            "spread of its middle half past its quartiles). Mood's median test "
            "asks whether the groups' shares of values above the median of all the rows "
            "differ, so a few far values weigh no more than any other.")
    return _outcome_of(pair, "moods_median", float(result.statistic),
                       (len(pair.groups) - 1,), float(result.pvalue),
                       standardized=moods_median_cramers_v(pair.groups, seed, level),
                       assumptions=[assumption], note=note)


def levene(pair: Pair, seed: int, level: float) -> Outcome:
    """Levene's test of the groups' spreads, centred on each group's mean."""
    result = stats.levene(*pair.groups, center="mean")
    note = ("Levene's test, centred on each group's mean, asks whether the groups' spreads "
            "differ; for skewed groups read Brown-Forsythe's, centred on the median.")
    return _outcome_of(pair, "levene", float(result.statistic), _spread_df(pair.groups),
                       float(result.pvalue), note=note)


def brown_forsythe(pair: Pair, seed: int, level: float) -> Outcome:
    """Brown and Forsythe's test of the groups' spreads: Levene's, centred on each group's
    median, which holds up for skewed groups (NIST 1.3.5.10)."""
    result = stats.levene(*pair.groups, center="median")
    note = ("Brown-Forsythe's test asks whether the groups' spreads differ, centred on each "
            "group's median so it holds up for skewed groups.")
    return _outcome_of(pair, "brown_forsythe", float(result.statistic),
                       _spread_df(pair.groups), float(result.pvalue), note=note)


def f_two_variances(pair: Pair, seed: int, level: float) -> Outcome:
    """The F-test of two variances, the second group's over the first's, on SciPy's F
    distribution (NIST 1.3.5.9), with the ratio of their standard deviations and its
    interval at confidence `level`."""
    first, second = pair.groups
    first_df, second_df = len(second) - 1, len(first) - 1
    note = ("The F-test leans on each group following a normal distribution, which no check "
            "here shows; Brown-Forsythe's test, beside it, doesn't lean on that.")
    of_one_value = _levels_of_one_value(pair.groups, pair.levels)
    if of_one_value:
        return _outcome_of(pair, "f_two_variances", math.nan, (first_df, second_df), math.nan,
                           note=f"{_holding_one_value_text(of_one_value)} repeated, a spread "
                                "of 0, so no ratio can be taken.")
    ratio = float(second.var(ddof=1) / first.var(ddof=1))
    p_value = 2 * min(stats.f.cdf(ratio, first_df, second_df),
                      stats.f.sf(ratio, first_df, second_df))
    lower_end, upper_end = interval_ends_of(level)
    standardized = Effect(
        measure="ratio of standard deviations", estimate=math.sqrt(ratio),
        interval=(math.sqrt(ratio / stats.f.ppf(upper_end, first_df, second_df)),
                  math.sqrt(ratio / stats.f.ppf(lower_end, first_df, second_df))),
        interval_method="F distribution interval", standardized=True,
        n=len(first) + len(second))
    return _outcome_of(pair, "f_two_variances", ratio, (first_df, second_df),
                       float(min(p_value, 1.0)), standardized=standardized, note=note)


# --- Two measures, and ordered columns ------------------------------------------------------


def correlation(pair: Pair, seed: int, level: float, direction: str = TWO_SIDED) -> Outcome:
    """Pearson's r and its test (SciPy's `pearsonr`), with the change in the Target from the
    Predictor's 25th to its 75th percentile, then r with its Fisher's z interval. One-sided
    in `direction` where it isn't `TWO_SIDED`."""
    x, y = pair.predictor_values, pair.target_values
    result = stats.pearsonr(x, y, alternative=direction)
    effect_level = two_sided_level_of(level, direction)
    held = not is_small_or_skewed([x, y])
    assumption = Assumption(
        name=("rows enough for the slope's p-value: at least 30, and neither column too "
              "skewed for its size (Cochran's rule)"),
        held=held, evidence=(f"{number_text(len(x))} rows; skew {number_text(skew_of(y))} in "
                             f"{pair.target.name}, {number_text(skew_of(x))} in "
                             f"{pair.predictor.name}"))
    note = ""
    if not held:
        note = "The rows are too few or skewed, so read Spearman's rho, run beside it."
    return _outcome_of(pair, "correlation", float(result.statistic), (len(x) - 2,),
                       float(result.pvalue),
                       in_units=_change_across_percentiles(x, y, effect_level),
                       standardized=_effect_of(associations.pearson(pair.predictor,
                                                                    pair.target, effect_level)),
                       assumptions=[assumption], note=note, direction=direction)


def spearman(pair: Pair, seed: int, level: float, direction: str = TWO_SIDED) -> Outcome:
    """Spearman's rho and its test (SciPy's `spearmanr`), an ordered column read by its
    levels' order, with rho and its Fisher's z interval. One-sided in `direction` where it
    isn't `TWO_SIDED`."""
    result = stats.spearmanr(pair.predictor_values, pair.target_values, alternative=direction)
    effect_level = two_sided_level_of(level, direction)
    note = ("Spearman's rho asks whether one column tends to rise or fall as the other "
            "rises, in a straight line or not, reading only the values' order.")
    return _outcome_of(pair, "spearman", float(result.statistic),
                       (len(pair.target_values) - 2,), float(result.pvalue),
                       standardized=_effect_of(associations.spearman(
                           pair.predictor, pair.target, effect_level)),
                       note=note, direction=direction)


# --- Shares and tables ----------------------------------------------------------------------


def two_proportions(pair: Pair, seed: int, level: float,
                    direction: str = TWO_SIDED) -> Outcome:
    """The two-proportion z-test of the second group's share of yes less the first's, the
    share pooled under no gap (NIST 7.3.3), with the difference in shares then the odds
    ratio. One-sided in `direction` where it isn't `TWO_SIDED`."""
    first, second = pair.groups
    z, p_value = proportions_ztest([second.sum(), first.sum()], [len(second), len(first)],
                                   alternative=PROPORTIONS_ALTERNATIVES[direction])
    in_units, standardized = _share_effects(pair, seed, two_sided_level_of(level, direction))
    table = _table_of(pair.target, pair.predictor)
    return _outcome_of(pair, "two_proportions", float(z), (), float(p_value),
                       in_units=in_units, standardized=standardized,
                       assumptions=[_counts_assumption(table)], direction=direction)


def chi_square(pair: Pair, seed: int, level: float) -> Outcome:
    """The chi-square test of the pair's table (SciPy's, without Yates' correction), with the
    largest gap between two levels' shares of yes for a yes/no Target, then the
    bias-corrected Cramér's V."""
    table = _table_of(pair.target, pair.predictor)
    result = stats.chi2_contingency(table, correction=False)
    in_units, standardized = _share_effects(pair, seed, level)
    return _outcome_of(pair, "chi_square", float(result.statistic), (int(result.dof),),
                       float(result.pvalue), in_units=in_units, standardized=standardized,
                       assumptions=[_counts_assumption(table)])


def fisher_exact(pair: Pair, seed: int, level: float) -> Outcome:
    """Fisher's exact test of the pair's table, in place of the chi-square test or the
    two-proportion z-test where an expected count is under 5: SciPy's for 2 by 2, and beyond
    that a p-value from `FISHER_TABLES` tables drawn with the table's own row and column
    totals, seeded. Its statistic is the chance of the table seen."""
    table = _table_of(pair.target, pair.predictor)
    replaced = "the chi-square test"
    if pair.shape == SHARES_IN_TWO_GROUPS:
        replaced = "the two-proportion z-test"
    note = (f"An expected count is under {number_text(FEWEST_EXPECTED)} (the smallest is "
            f"{number_text(_smallest_expected(table))}), so Fisher's exact test runs in place "
            f"of {replaced}.")
    if table.shape == (2, 2):
        p_value = float(stats.fisher_exact(table).pvalue)
    else:
        p_value = _fisher_p_value_drawn(table, seed)
        note += (f" Its p-value is from {number_text(FISHER_TABLES)} tables drawn at random "
                 f"with the same row and column totals, seed {seed}.")
    in_units, standardized = _share_effects(pair, seed, level)
    return _outcome_of(pair, "fisher_exact", math.exp(_log_chance_of(table)), (), p_value,
                       in_units=in_units, standardized=standardized,
                       assumptions=[_counts_assumption(table)], note=note)


def _log_chance_of(table: np.ndarray) -> float:
    """The log of the chance of `table` among all tables with its row and column totals (the
    hypergeometric chance Fisher's exact test sums)."""
    totals = (special.gammaln(table.sum(axis=1) + 1).sum()
              + special.gammaln(table.sum(axis=0) + 1).sum())
    return float(totals - special.gammaln(table.sum() + 1) - special.gammaln(table + 1).sum())


def _fisher_p_value_drawn(table: np.ndarray, seed: int) -> float:
    """Fisher's exact p-value of a table beyond 2 by 2, estimated: the share of
    `FISHER_TABLES` tables, drawn at random with the table's row and column totals, that are
    no more likely than it, counting it among them ((1 + as likely or less) / (1 + drawn)),
    as R's `fisher.test` does when it simulates."""
    rng = np.random.default_rng(seed)
    row_totals = table.sum(axis=1)
    column_totals = table.sum(axis=0)
    # A drawn table is no more likely than the one seen when the sum of the logs of its
    # cells' factorials is at least as large; the margins' part of the chance is the same.
    seen = float(special.gammaln(table + 1).sum())
    as_likely_or_less = 0
    for _ in range(FISHER_TABLES):
        left = column_totals.copy()
        cells = 0.0
        for row_total in row_totals[:-1]:
            drawn = rng.multivariate_hypergeometric(left, row_total)
            cells += special.gammaln(drawn + 1).sum()
            left = left - drawn
        cells += special.gammaln(left + 1).sum()
        if cells >= seen - 1e-7:
            as_likely_or_less += 1
    return (1 + as_likely_or_less) / (1 + FISHER_TABLES)


def _share_effects(pair: Pair, seed: int, level: float) -> tuple[Effect | None, Effect]:
    """A shares' or table's effects, each with its interval at confidence `level`: for a
    yes/no Target in two groups, the difference in shares of yes then the odds ratio; in three
    or more, the largest gap between two levels' shares then Cramér's V; for a category
    Target, Cramér's V alone."""
    if pair.shape == SHARES_IN_TWO_GROUPS:
        first, second = pair.groups
        return risk_difference(second, first, level), odds_ratio(second, first, level)
    cramers_v = _effect_of(associations.cramers_v(pair.target, pair.predictor, seed, level))
    if pair.shape == SHARES_IN_GROUPS:
        return _largest_share_gap_of(pair, level), cramers_v
    return None, cramers_v


def _largest_share_gap_of(pair: Pair, level: float) -> Effect:
    """The largest gap between two levels' shares of yes, the highest less the lowest, with
    Newcombe's interval at confidence `level` widened for every pair of levels (Bonferroni),
    since the pair was picked for its gap."""
    shares = [float(group.mean()) for group in pair.groups]
    highest, lowest = int(np.argmax(shares)), int(np.argmin(shares))
    pairs = len(shares) * (len(shares) - 1) // 2
    high, low = pair.groups[highest], pair.groups[lowest]
    bounds = confint_proportions_2indep(high.sum(), len(high), low.sum(), len(low),
                                        method="newcomb",
                                        alpha=significance_level_of(level) / pairs)
    return Effect(
        measure=(f"largest gap between two levels' shares of yes ({pair.levels[highest]} less "
                 f"{pair.levels[lowest]})"),
        estimate=shares[highest] - shares[lowest],
        interval=(float(bounds[0]), float(bounds[1])),
        interval_method=(f"Newcombe's hybrid score interval, widened for the "
                         f"{number_text(pairs)} pairs (Bonferroni)"),
        standardized=False, n=len(pair.target))


# --- Tests against a standard value, run when the Run file names one ------------------------


def one_proportion(values: pd.Series, standard: float, level: float) -> Outcome:
    """The exact binomial test of a yes/no column's share of yes against the `standard` share
    (SciPy's `binomtest`), with the share less the standard and its exact interval at
    confidence `level`."""
    if kind_of(values) != "yes/no":
        refuse(f"The one-proportion test reads a yes/no column, and {values.name} isn't one.")
    present = values.dropna()
    yes = int((present.cat.codes == 1).sum())
    result = stats.binomtest(yes, len(present), standard)
    interval = result.proportion_ci(level)
    in_units = Effect(measure="share of yes less the standard",
                      estimate=yes / len(present) - standard,
                      interval=(float(interval.low) - standard,
                                float(interval.high) - standard),
                      interval_method="exact (Clopper-Pearson) interval", standardized=False,
                      n=len(present))
    return Outcome(test="one_proportion", target=str(values.name),
                   predictor=f"the standard {number_text(standard)}", statistic=float(yes),
                   df=(), p_value=float(result.pvalue), n=len(present), in_units=in_units)


def one_variance(values: pd.Series, standard: float, level: float) -> Outcome:
    """The chi-square test of a measure's standard deviation against the `standard` one, on
    SciPy's chi-square distribution (NIST 1.3.5.8), with the standard deviation less the
    standard, then their ratio, each with its interval at confidence `level`."""
    if kind_of(values) != "number":
        refuse(f"The one-variance test reads a number column, and {values.name} isn't one.")
    present = values.dropna().to_numpy(dtype=np.float64)
    df = len(present) - 1
    if np.ptp(present) == 0:
        return Outcome(test="one_variance", target=str(values.name),
                       predictor=f"the standard {number_text(standard)}", statistic=math.nan,
                       df=(df,), p_value=math.nan, n=len(present),
                       note=f"{values.name} holds one value repeated, so its standard "
                            "deviation is 0, and nothing in the data says how far that could "
                            "move: the test gives no p-value and no interval.")
    statistic = df * present.var(ddof=1) / standard ** 2
    p_value = 2 * min(stats.chi2.cdf(statistic, df), stats.chi2.sf(statistic, df))
    lower_end, upper_end = interval_ends_of(level)
    low_ratio = math.sqrt(statistic / stats.chi2.ppf(upper_end, df))
    high_ratio = math.sqrt(statistic / stats.chi2.ppf(lower_end, df))
    deviation = float(present.std(ddof=1))
    in_units = Effect(measure="standard deviation less the standard",
                      estimate=deviation - standard,
                      interval=(low_ratio * standard - standard,
                                high_ratio * standard - standard),
                      interval_method="chi-square interval", standardized=False,
                      n=len(present))
    standardized = Effect(measure="ratio of the standard deviation to the standard",
                          estimate=deviation / standard, interval=(low_ratio, high_ratio),
                          interval_method="chi-square interval", standardized=True,
                          n=len(present))
    return Outcome(test="one_variance", target=str(values.name),
                   predictor=f"the standard {number_text(standard)}",
                   statistic=float(statistic), df=(df,), p_value=float(min(p_value, 1.0)),
                   n=len(present), in_units=in_units, standardized=standardized)


# --- The two-way ANOVA, run when the Run file names two Predictors --------------------------


def two_way_anova(target: pd.Series, first: pd.Series, second: pd.Series, *,
                  interaction: bool = False) -> list[Outcome]:
    """The two-way ANOVA of a number Target by two category Predictors, with Type II sums of
    squares, each Predictor's measured after the other's, so their order doesn't matter when
    the levels' counts are unbalanced; the interaction is tested only when `interaction` asks.
    One outcome per term, each with its partial eta squared and no interval for it."""
    present = target.notna().to_numpy() & first.notna().to_numpy() & second.notna().to_numpy()
    y = target[present].to_numpy(dtype=np.float64)
    first_columns = _indicator_columns(first[present])
    second_columns = _indicator_columns(second[present])
    main_effects = [first_columns, second_columns]
    # Each term: its name, the model with it, and the model without it (Type II: a main
    # effect after the other, the interaction after both).
    terms = [(str(first.name), main_effects, [second_columns]),
             (str(second.name), main_effects, [first_columns])]
    full = main_effects
    if interaction:
        full = [*main_effects, _interaction_columns(first_columns, second_columns)]
        terms.append((f"{first.name} by {second.name}", full, main_effects))
    residual_sum, residual_rank = _residual_sum_of(y, full)
    residual = (residual_sum, len(y) - residual_rank)
    return [_anova_term(target, name, y, with_term, without_term, residual)
            for name, with_term, without_term in terms]


def _interaction_columns(first_columns: np.ndarray, second_columns: np.ndarray) -> np.ndarray:
    """The interaction's columns: each of the first Predictor's 0/1 columns times each of the
    second's."""
    products = []
    for one in range(first_columns.shape[1]):
        products.append(first_columns[:, [one]] * second_columns)
    return np.hstack(products)


def _anova_term(target: pd.Series, name: str, y: np.ndarray, with_term: list[np.ndarray],
                without_term: list[np.ndarray], residual: tuple[float, int]) -> Outcome:
    """One term's row of the two-way ANOVA: the sum of squares it adds to the model without
    it, its F against the full model's residual, and its partial eta squared."""
    residual_sum, residual_df = residual
    with_sum, with_rank = _residual_sum_of(y, with_term)
    without_sum, without_rank = _residual_sum_of(y, without_term)
    term_sum, term_df = without_sum - with_sum, with_rank - without_rank
    statistic = (term_sum / term_df) / (residual_sum / residual_df)
    standardized = Effect(measure="partial eta squared",
                          estimate=term_sum / (term_sum + residual_sum),
                          interval=(math.nan, math.nan),
                          interval_method="no interval is made for partial eta squared",
                          standardized=True, n=len(y))
    note = ("Type II sums of squares: each Predictor measured after the other, so their "
            "order doesn't matter when the levels' counts are unbalanced.")
    return Outcome(test="two_way_anova", target=str(target.name), predictor=name,
                   statistic=float(statistic), df=(float(term_df), float(residual_df)),
                   p_value=float(stats.f.sf(statistic, term_df, residual_df)), n=len(y),
                   standardized=standardized, note=note)


def _indicator_columns(column: pd.Series) -> np.ndarray:
    """A category's levels as 0/1 columns, the first level left out as the baseline."""
    codes = column.cat.codes.to_numpy()
    levels = range(1, len(column.cat.categories))
    return np.column_stack([(codes == level).astype(np.float64) for level in levels])


def _residual_sum_of(y: np.ndarray, blocks: list[np.ndarray]) -> tuple[float, int]:
    """The residual sum of squares of `y` on an intercept and the `blocks` of columns, by
    least squares, and the rank of that design."""
    design = np.hstack([np.ones((len(y), 1)), *blocks])
    coefficients, _, rank, _ = np.linalg.lstsq(design, y, rcond=None)
    residuals = y - design @ coefficients
    return float(residuals @ residuals), int(rank)


# --- Effects and assumptions the tests share --------------------------------------------------


def _means_assumption(pair: Pair) -> Assumption:
    """Whether each group's mean is close to normal by Cochran's rule (`effect_sizes`), with
    the first group that fails it, or the smallest, as evidence."""
    failing = [index for index, group in enumerate(pair.groups)
               if is_small_or_skewed([group])]
    index = int(np.argmin([len(group) for group in pair.groups]))
    if failing:
        index = failing[0]
    group = pair.groups[index]
    return Assumption(name=COCHRAN_RULE, held=not failing,
                      evidence=(f"{pair.levels[index]} has {number_text(len(group))} rows and "
                                f"skew {number_text(skew_of(group))}"))


def _counts_assumption(table: np.ndarray) -> Assumption:
    """Whether every expected count of `table` is 5 or more, with the smallest."""
    smallest = _smallest_expected(table)
    return Assumption(name=f"every expected count is {number_text(FEWEST_EXPECTED)} or more",
                      held=smallest >= FEWEST_EXPECTED,
                      evidence=f"the smallest expected count is {number_text(smallest)}")


def _spreads_note(groups: list[np.ndarray], test: str, level: float) -> str:
    """What Brown-Forsythe's test says of the groups' spreads, judged at confidence `level`,
    beside a Welch test, which allows them to differ and runs either way."""
    p_value = float(stats.levene(*groups, center="median").pvalue)
    if p_value < significance_level_of(level):
        return (f"Brown-Forsythe's test detected a difference in the groups' spreads "
                f"({p_value_text(p_value)}), so {test}, which allows for one, "
                "runs as it always does.")
    return (f"{test} allows the groups' spreads to differ, and runs whether they do or not "
            f"(Brown-Forsythe {p_value_text(p_value)}).")


def _spreads_sentence(pair: Pair, target_units: str) -> str:
    """The narrowest and the widest of the pair's groups, by the standard deviation of the
    measured column, in `target_units` where that column is the Target and has units."""
    measured, unit = pair.predictor.name, ""
    if pair.measured_is_target:
        measured = pair.target.name
        if target_units != "":
            unit = f" {target_units}"
    narrowest, widest = int(np.argmin(pair.spreads)), int(np.argmax(pair.spreads))
    return (f"The groups' standard deviations of {measured} run from "
            f"{number_text(pair.spreads[narrowest])}{unit} ({pair.levels[narrowest]}) to "
            f"{number_text(pair.spreads[widest])}{unit} ({pair.levels[widest]}).")


def _spread_df(groups: list[np.ndarray]) -> tuple[int, int]:
    """The degrees of freedom of a test of k groups' spreads: k - 1 and n - k."""
    rows = sum(len(group) for group in groups)
    return (len(groups) - 1, rows - len(groups))


def _largest_gap_of(table: pd.DataFrame, n: int) -> Effect:
    """The largest gap between two levels' means in Games-Howell's `table`, the higher less
    the lower, with its interval, which allows for every pair compared; `n` is the rows of
    all the groups."""
    largest = table.loc[table["difference"].abs().idxmax()]
    higher, lower = largest["second"], largest["first"]
    estimate, interval = float(largest["difference"]), (float(largest["low"]),
                                                        float(largest["high"]))
    if estimate < 0:
        higher, lower = lower, higher
        estimate, interval = -estimate, (-interval[1], -interval[0])
    method = "Games-Howell interval, which allows for every pair"
    if math.isnan(interval[0]):
        method = "no interval, since each of the two levels holds one value repeated"
    return Effect(measure=f"largest gap between two levels' means ({higher} less {lower})",
                  estimate=estimate, interval=interval, interval_method=method,
                  standardized=False, n=n)


def _change_across_percentiles(x: np.ndarray, y: np.ndarray, level: float) -> Effect:
    """How far the least-squares slope of `y` on `x` moves `y` as `x` goes from its 25th to
    its 75th percentile (`effect_sizes.percentile_contrast`), its interval at confidence
    `level` from the slope's HC3 standard error, which allows the spread of `y` to change with
    `x`."""
    centred = x - x.mean()
    spread = float(centred @ centred)
    slope = float(centred @ (y - y.mean())) / spread
    residuals = y - y.mean() - slope * centred
    leverage = 1 / len(x) + centred ** 2 / spread
    error = math.sqrt(float(((centred * residuals / (1 - leverage)) ** 2).sum()) / spread ** 2)
    margin = normal_reach_of(level) * error
    effect = percentile_contrast(tuple(exact_quantiles(x, [0.25, 0.75])), slope,
                                 (slope - margin, slope + margin), len(x))
    return dataclasses.replace(effect, interval_method=(
        "the slope's interval (HC3 standard error) times the spread from the 25th to the 75th "
        "percentile"))


def _effect_of(association: Association) -> Effect:
    """An association from `associations` as a standardized effect."""
    return Effect(measure=association.measure, estimate=association.estimate,
                  interval=association.interval, interval_method=association.interval_method,
                  standardized=True, n=association.n)


def _mean_of(groups: list[np.ndarray]) -> float:
    """The mean of the one group."""
    return float(groups[0].mean())


def _median_of(groups: list[np.ndarray]) -> float:
    """The median of the one group."""
    return float(np.median(groups[0]))


def _grouping_of(pair: Pair) -> str:
    """The column whose levels make the pair's groups: the Predictor's, or the Target's where
    the Predictor is the measure compared across them."""
    if pair.measured_is_target:
        return str(pair.predictor.name)
    return str(pair.target.name)


def _outcome_of(pair: Pair, test: str, statistic: float, df: tuple[float, ...],
                p_value: float, *, in_units: Effect | None = None,
                standardized: Effect | None = None,
                assumptions: list[Assumption] | None = None, note: str = "",
                compared: str | None = None, follow_ups: pd.DataFrame | None = None,
                direction: str = TWO_SIDED) -> Outcome:
    """An `Outcome` of `test` on all of `pair`'s rows, its difference read as the second level
    less the first where there are two levels and `compared` doesn't say otherwise. Run in a
    one-sided `direction`, each effect's interval, made at `two_sided_level_of`, becomes its
    one-sided bound (`effect_sizes.one_sided_of`)."""
    if compared is None:
        compared = ""
        if len(pair.levels) == FEWEST_LEVELS:
            compared = f"{_grouping_of(pair)} {pair.levels[1]} less {pair.levels[0]}"
    if assumptions is None:
        assumptions = []
    return Outcome(test=test, target=str(pair.target.name), predictor=str(pair.predictor.name),
                   statistic=statistic, df=df, p_value=p_value, n=len(pair.target),
                   compared=compared, in_units=one_sided_of(in_units, direction),
                   standardized=one_sided_of(standardized, direction),
                   assumptions=assumptions, note=note, follow_ups=follow_ups,
                   direction=direction)


# --- The grid over every Target and its Predictors --------------------------------------------


def grid_of(columns: dict[str, pd.Series], predictors_of: dict[str, list[str]], seed: int,
            unit_key: str | None = None, *, level: float,
            units_of: dict[str, str] | None = None,
            directions_of: dict[str, dict[str, str]] | None = None) -> StepResult:
    """Every test of every Target, the keys of `predictors_of`, against each of its
    Predictors, as a step's result: an Artifact for each test's outcome, a Test ledger entry
    for each test (and each pair of levels Games-Howell compares), one exploratory claim per
    Target and Predictor, and per Target a table of its Predictors ranked by the size of their
    effect in the Target's units, with Benjamini-Hochberg across them, each pair counted once
    (the rank test beside a test is its check, not a second finding). A Target with no effect
    in its units (a category or ordered Target) is ranked by its standardized effects, which
    the table says. Seeded with `seed`; each interval at confidence `level`, and a test and
    its rank test part where one p-value is below 1 minus `level` and the other not; rows of
    one Unit are paired, or noted, by `unit_key`.
    `units_of` holds the units the Run file names for a Target, such as "dollars", which its
    claims write after each effect in its units; a Target it doesn't name has none written.
    `directions_of` holds, by Target and then Predictor, the direction a declared hypothesis
    gives a pair, `GREATER` or `LESS`: its tests with a one-sided form run one-sided, its claim
    gives the one-sided bound, or says the estimate went the other way, or that no one-sided
    form exists, and its ledger entries name the direction. A pair it doesn't name runs
    two-sided."""
    if units_of is None:
        units_of = {}
    if directions_of is None:
        directions_of = {}
    names = file_names_of(sorted(columns))
    artifacts, ledger_entries, claims = [], [], []
    for target, predictors in predictors_of.items():
        directions = {predictor: directions_of.get(target, {}).get(predictor, TWO_SIDED)
                      for predictor in predictors}
        tested = [_tested_pair_of(columns, target, predictor, unit_key, seed, level,
                                  directions[predictor])
                  for predictor in predictors]
        ranking = _ranking_of(tested, level)
        artifacts.append(ArtifactData(
            id=artifact_id_of("table:tests-ranked", target), kind="table",
            title=f"{target}'s Predictors ranked by effect size",
            caption=(f"Each Predictor of {target}, ranked by the size of its effect, with "
                     "Benjamini-Hochberg's adjusted p-value across them."),
            n=int(ranking["n"].max()), data=ranking))
        adjusted = dict(zip(ranking["predictor"], ranking["adjusted p-value"], strict=True))
        for pair, outcomes in tested:
            if pair.untestable is None:
                ids = [_artifact_id(names, pair, outcome.test) for outcome in outcomes]
            else:
                ids = [_artifact_id(names, pair, "not-tested")]
            direction = directions[str(pair.predictor.name)]
            artifacts += _artifacts_of(pair, outcomes, ids)
            ledger_entries += _ledger_entries_of(pair, outcomes, ids,
                                                 adjusted[str(pair.predictor.name)], direction)
            claims.append(_claim_of(pair, outcomes, ids, units_of.get(target, ""), level,
                                    direction))
    return StepResult(artifacts=artifacts, ledger_entries=ledger_entries, claims=claims)


def _tested_pair_of(columns: dict[str, pd.Series], target: str, predictor: str,
                    unit_key: str | None, seed: int, level: float,
                    direction: str) -> tuple[Pair, list[Outcome]]:
    """One Target and Predictor's Pair (`pair_of`) and its tests' outcomes (`outcomes_of`, in
    `direction`),
    the Pair's rows let go once its tests have run, so a Target's Pairs never hold their rows
    all at once: the Pair keeps only what its Artifacts, ledger entries and claim read. Every
    field of `Pair` that holds rows is emptied here, and a field added to it that holds rows
    is emptied here too."""
    pair = pair_of(columns, target, predictor, unit_key)
    outcomes = outcomes_of(pair, seed, level, direction)
    without_rows = dataclasses.replace(
        pair, target=_no_rows_of(pair.target), predictor=_no_rows_of(pair.predictor),
        target_values=np.empty(0), predictor_values=np.empty(0), groups=[], units=None,
        paired=[])
    return without_rows, outcomes


def _no_rows_of(column: pd.Series) -> pd.Series:
    """`column`'s name and type with none of its rows, holding nothing of the rows it had."""
    return pd.Series([], dtype=column.dtype, name=column.name)


def _artifact_id(names: dict[str, str], pair: Pair, test: str) -> str:
    """The id of a test's Artifact in the grid: its Target, Predictor and test, each column
    named as its file name, `names`, such as `test:grid-order_value-site-welch_anova`."""
    target = names[str(pair.target.name)]
    predictor = names[str(pair.predictor.name)]
    return artifact_id_of("test:grid", f"{target}-{predictor}-{test}")


def ledger_id_of(artifact_id: str, row: str) -> str:
    """The Test ledger ID of a test identified by `row` within a shared Artifact."""
    return f"{artifact_id}/{row}"


def ledger_note_of(*fields: str) -> str:
    """Join row identity fields, quoting any that could be mistaken for two fields."""
    parts = []
    for value in fields:
        if any(char in value for char in ',"\r\n'):
            value = json.dumps(value, ensure_ascii=False)
        parts.append(value)
    return ", ".join(parts)


def _row_of(test: str) -> TestRow:
    """The row of `TESTS` named `test`."""
    return [row for row in TESTS if row.name == test][0]


def _main_and_beside(outcomes: list[Outcome]) -> tuple[Outcome | None, list[Outcome]]:
    """The outcome a pair's claim rests on (its primary test's, or its rank test's where
    there is no primary) and the rank tests run beside it."""
    claimed = [outcome for outcome in outcomes if _row_of(outcome.test).role in (PRIMARY, RANK)]
    if not claimed:
        return None, []
    return claimed[0], claimed[1:]


def _ranking_of(tested: list[tuple[Pair, list[Outcome]]], level: float) -> pd.DataFrame:
    """One Target's Predictors ranked by the size of their effect in the Target's units, else
    their standardized effect, with Benjamini-Hochberg's adjusted p-value across them; a
    test and its rank test agree or part at confidence `level`."""
    rows = [_ranking_row(pair, outcomes, level) for pair, outcomes in tested]
    ranking = pd.DataFrame(rows, columns=RANKING_COLUMNS[1:])
    tested_rows = ranking["p-value"].notna()
    ranking["adjusted p-value"] = math.nan
    if tested_rows.any():
        ranking.loc[tested_rows, "adjusted p-value"] = benjamini_hochberg_adjusted(
            ranking.loc[tested_rows, "p-value"].to_list())
    size = ranking["estimate"].abs()
    if size.isna().all():
        size = ranking["standardized"].abs()
    ranking = ranking.iloc[size.sort_values(ascending=False, na_position="last").index]
    ranking = ranking.reset_index(drop=True)
    ranking.insert(0, "rank", range(1, len(ranking) + 1))
    return ranking


def _ranking_row(pair: Pair, outcomes: list[Outcome], level: float) -> list[object]:
    """A Predictor's row of its Target's ranking, past the rank, its tests' agreement judged
    at confidence `level`."""
    main, beside = _main_and_beside(outcomes)
    if main is None:
        return [str(pair.predictor.name), "not tested", "", math.nan, math.nan, math.nan, "",
                math.nan, math.nan, math.nan, math.nan, math.nan, pair.n, "",
                math.nan, None, "", pair.untestable]
    in_units = _effect_parts(main.in_units)
    standardized = _effect_parts(main.standardized)
    ranked_by = "the Target's units"
    if main.in_units is None:
        ranked_by = "the standardized effect"
    rank_test, rank_p, agree = "", math.nan, None
    if beside:
        rank_test, rank_p = beside[0].test, beside[0].p_value
        if not math.isnan(main.p_value):
            agree = not _is_disagreeing(main, beside, level)
    return [str(pair.predictor.name), main.test, *in_units, *standardized, main.p_value,
            math.nan, main.n, rank_test, rank_p, agree, ranked_by,
            _greyed_reason(main, beside)]


def _effect_parts(effect: Effect | None) -> list[object]:
    """An effect's measure, estimate and interval, or blanks for none."""
    if effect is None:
        return ["", math.nan, math.nan, math.nan]
    return [effect.measure, effect.estimate, *effect.interval]


def _is_disagreeing(main: Outcome, beside: list[Outcome], level: float) -> bool:
    """Whether a rank test beside the main test parts from it at confidence `level`: one
    p-value below 1 minus the level (0.05 at 0.95) and the other not. A main test with no
    p-value parts from none. It decides nothing else."""
    if math.isnan(main.p_value):
        return False
    judged_at = significance_level_of(level)
    below = main.p_value < judged_at
    return any((outcome.p_value < judged_at) != below for outcome in beside)


def _greyed_reason(main: Outcome, beside: list[Outcome]) -> str | None:
    """Why a claim is shown greyed: every test it rests on failed an assumption, each
    named with what failed; None when one test's assumptions hold."""
    reasons = []
    for outcome in [main, *beside]:
        failures = [assumption for assumption in outcome.assumptions if not assumption.held]
        if not failures:
            return None
        reasons += [f"{_row_of(outcome.test).title} wants {assumption.name}, and "
                    f"{assumption.evidence}" for assumption in failures]
    return f"No test's assumptions hold: {'; '.join(reasons)}."


def _artifacts_of(pair: Pair, outcomes: list[Outcome], ids: list[str]) -> list[ArtifactData]:
    """Each test's outcome on the pair as a test result Artifact, or, for a pair that can't be
    tested, one saying why."""
    if pair.untestable is not None:
        return [ArtifactData(id=ids[0], kind="test result",
                             title=f"{pair.target.name} by {pair.predictor.name}: not tested",
                             caption=pair.untestable, n=pair.n,
                             data={"target": str(pair.target.name),
                                   "predictor": str(pair.predictor.name),
                                   "not tested": pair.untestable})]
    artifacts = []
    for outcome, artifact_id in zip(outcomes, ids, strict=True):
        title = _row_of(outcome.test).title
        artifacts.append(ArtifactData(
            id=artifact_id, kind="test result",
            title=f"{outcome.target} by {outcome.predictor}: {title}",
            caption=_test_sentence(outcome), n=outcome.n,
            data=outcome_data_of(outcome, pair.notes)))
    return artifacts


def outcome_data_of(outcome: Outcome, notes: list[str] | None = None) -> dict[str, object]:
    """One test's `outcome` as the JSON values its test result Artifact holds, a missing
    number as None: the test, its statistic, p-value, effect sizes, assumptions and note,
    with `notes` added to the note, such as a `Pair`'s on the rows it left out."""
    if notes is None:
        notes = []
    row = _row_of(outcome.test)
    data = {"test": row.title, "target": outcome.target, "predictor": outcome.predictor,
            "statistic": row.statistic, "value": _json_value(outcome.statistic),
            "df": [_json_value(df) for df in outcome.df],
            "p-value": _json_value(outcome.p_value), "n": outcome.n,
            "compared": outcome.compared, "direction": outcome.direction,
            "in units": _effect_data(outcome.in_units),
            "standardized": _effect_data(outcome.standardized),
            "assumptions": [{"assumption": assumption.name, "held": assumption.held,
                             "evidence": assumption.evidence}
                            for assumption in outcome.assumptions],
            "note": " ".join([outcome.note, *notes]).strip()}
    if outcome.follow_ups is not None:
        data["pairs of levels"] = [_json_row(pair_row)
                                   for pair_row in outcome.follow_ups.to_dict(orient="records")]
    return data


def _json_row(row: dict[str, object]) -> dict[str, object]:
    """A table's row as JSON values."""
    return {key: _json_value(value) for key, value in row.items()}


def _effect_data(effect: Effect | None) -> dict[str, object] | None:
    """An effect as JSON values."""
    if effect is None:
        return None
    return {"measure": effect.measure, "estimate": _json_value(effect.estimate),
            "95% interval": [_json_value(bound) for bound in effect.interval],
            "interval method": effect.interval_method, "n": effect.n}


def _json_value(value: object) -> object:
    """A value as JSON holds it: None for a missing or endless number, a plain float or int
    for a NumPy one, and any other value as it is."""
    if isinstance(value, (float, np.floating)):
        if not math.isfinite(value):
            return None
        return float(value)
    if isinstance(value, np.integer):
        return int(value)
    return value


def _ledger_entries_of(pair: Pair, outcomes: list[Outcome], ids: list[str],
                       adjusted_p_value: float, direction: str) -> list[LedgerEntry]:
    """The Test ledger's entries for one pair: one per test, Games-Howell's one per pair of
    levels; the main test's carries Benjamini-Hochberg's adjusted p-value, its rank test none,
    being counted once with it. A pair that can't be tested has one entry saying why. Where a
    declared hypothesis gives the pair a `direction`, each test's note says whether it ran
    one-sided in it or two-sided, with no one-sided form."""
    if pair.untestable is not None:
        return [LedgerEntry(method="not tested", family="exploratory", shown=True,
                            target=str(pair.target.name), columns=[str(pair.predictor.name)],
                            n=pair.n, artifact_id=ids[0], note=pair.untestable)]
    main, _ = _main_and_beside(outcomes)
    entries = []
    for outcome, artifact_id in zip(outcomes, ids, strict=True):
        if outcome.test == "games_howell":
            entries += _games_howell_entries(outcome, artifact_id)
            continue
        effect = outcome.in_units
        if effect is None:
            effect = outcome.standardized
        role = _row_of(outcome.test).role
        adjusted = None
        if outcome is main:
            adjusted = _json_value(adjusted_p_value)
        entries.append(LedgerEntry(
            method=outcome.test, family="exploratory", shown=role in (PRIMARY, RANK),
            target=outcome.target, columns=[outcome.predictor], n=outcome.n,
            estimate=_effect_estimate(effect), interval=_effect_interval(effect),
            p_value=outcome.p_value, adjusted_p_value=adjusted, artifact_id=artifact_id,
            note=f"{_direction_note(outcome, direction)}{_ledger_note(outcome, main)}"))
    return entries


def _ledger_note(outcome: Outcome, main: Outcome | None) -> str:
    """What the ledger says of a test beyond its numbers: how a rank test is counted."""
    if main is None or outcome is main or _row_of(outcome.test).role != RANK:
        return outcome.note
    return (f"A check beside {_row_of(main.test).title}, counted once with it in the "
            f"Benjamini-Hochberg adjustment across the Target's Predictors. {outcome.note}")


def _direction_note(outcome: Outcome, declared: str) -> str:
    """How a test of a pair a declared hypothesis gives the direction `declared` ran, as the
    ledger's note opens with it: one-sided in that direction, or two-sided for a test with no
    one-sided form; empty for a two-sided hypothesis, and for a check of the spreads, which
    the hypothesis isn't about."""
    if declared == TWO_SIDED or _row_of(outcome.test).role not in (PRIMARY, RANK):
        return ""
    if outcome.direction == TWO_SIDED:
        return (f"Tested two-sided, though declared \"{declared}\": "
                f"{_row_of(outcome.test).title} has no one-sided form. ")
    return (f"Tested one-sided, as declared: \"{declared}\", that {outcome.predictor} goes "
            f"with {outcome.target} {GOES[declared]}; its p-value looks that way only. ")


def _games_howell_entries(outcome: Outcome, artifact_id: str) -> list[LedgerEntry]:
    """One Test ledger entry for each pair of levels Games-Howell compares."""
    entries = []
    # One row per pair of levels: a summary table, read as records.
    for row in outcome.follow_ups.to_dict("records"):
        entries.append(LedgerEntry(
            method="games_howell", family="exploratory", shown=False, target=outcome.target,
            columns=[outcome.predictor], n=outcome.n, estimate=float(row["difference"]),
            interval=(float(row["low"]), float(row["high"])), p_value=float(row["p_value"]),
            artifact_id=artifact_id,
            note=(f"{row['second']} less {row['first']}; the p-value allows for every pair "
                  "of levels compared.")))
    return entries


def _in_points(effect: Effect) -> Effect:
    """A yes/no Target's effect in its units, a share, in percentage points, as a claim shows
    it (0.139 is 13.9 points); the Artifacts keep the share."""
    low, high = effect.interval
    return dataclasses.replace(effect, estimate=effect.estimate * 100.0,
                               interval=(low * 100.0, high * 100.0))


def _effect_estimate(effect: Effect | None) -> float | None:
    """An effect's estimate, or None for no effect."""
    if effect is None:
        return None
    return effect.estimate


def _effect_interval(effect: Effect | None) -> tuple[float, float] | None:
    """An effect's interval, or None for no effect."""
    if effect is None:
        return None
    return effect.interval


def _claim_of(pair: Pair, outcomes: list[Outcome], ids: list[str], target_units: str,
              level: float, direction: str) -> Claim:
    """The pair's exploratory claim: its effects and the test it rests on, the rank test
    beside it, whether they part at confidence `level` (with the groups' spreads where a test
    of means does), and what the pair's rows hold; greyed with its reason where no test's
    assumptions hold, or where no test could run.
    `target_units` are the units the Run file names for the Target, such as "dollars", or
    empty where it names none. Where a declared hypothesis gives the pair a one-sided
    `direction` and the test it rests on has no one-sided form, the claim says it was tested
    two-sided, and why."""
    heading = f"{pair.target.name} by {pair.predictor.name}"
    main, beside = _main_and_beside(outcomes)
    if main is None:
        return Claim(text=f"{heading}: not tested. {pair.untestable}", n=pair.n,
                     primary=False, citations=ids, target=str(pair.target.name),
                     greyed_reason=pair.untestable)
    points = pair.target_kind == "yes/no"
    sentences = [f"{heading}: {_effects_sentence(main, points, target_units, level)}. "
                 f"{_test_statistic(main)}."]
    if direction != TWO_SIDED and main.direction == TWO_SIDED:
        sentences.append(f"The hypothesis was declared \"{direction}\", but "
                         f"{_row_of(main.test).title} has no one-sided form, so it is tested "
                         f"two-sided: {_why_no_one_sided_form(pair)}.")
    sentences += _check_sentences(pair, main, beside, target_units, level)
    sentences += pair.notes
    in_units, units = main.in_units, ""
    if in_units is not None:
        units = target_units
    if points and in_units is not None:
        in_units, units = _in_points(in_units), "percentage points"
    headline = in_units
    if headline is None:
        headline = main.standardized
    claimed = [main, *beside]
    tested = [outcome for outcome in outcomes if outcome in claimed]
    ledger_id = ids[outcomes.index(main)] if math.isfinite(main.p_value) else None
    return Claim(
        text=" ".join(sentences), n=main.n, primary=False,
        citations=[artifact_id for outcome, artifact_id in zip(outcomes, ids, strict=True)
                   if outcome in claimed],
        target=main.target, estimate=_effect_estimate(headline),
        interval=_effect_interval(headline), effect_in_units=_effect_estimate(in_units),
        units=units,
        effect_standardized=_effect_estimate(main.standardized),
        standardized_measure=_measure_of(main.standardized),
        guide_entries=_guide_entries_of(tested),
        assumptions=_assumptions_of(tested), greyed_reason=_greyed_reason(main, beside),
        ledger_id=ledger_id)


def _check_sentences(pair: Pair, main: Outcome, beside: list[Outcome], target_units: str,
                     level: float) -> list[str]:
    """What the rank tests run `beside` a claim's `main` test add to it: each one's statistic,
    whether it parts from the main test at confidence `level`, and the main test's note where
    an assumption failed or it has no p-value. Where a rank test parts from a test of means, the
    note and the groups' spreads are given whether or not an assumption failed."""
    sentences = [f"{_test_statistic(outcome)}, run beside it as a check."
                 for outcome in beside]
    for outcome in beside:
        if _is_disagreeing(main, [outcome], level):
            sentences.append(
                f"Of the original p-values for {_row_of(main.test).title} and "
                f"{_row_of(outcome.test).title}, one is below the "
                f"{level_text(significance_level_of(level))} cutoff and the other is at or "
                "above it.")
    is_parting = main.test in WELCH_TESTS and _is_disagreeing(main, beside, level)
    if (is_parting or math.isnan(main.p_value)
            or not all(assumption.held for assumption in main.assumptions)):
        sentences.append(main.note)
    if is_parting:
        sentences.append(_spreads_sentence(pair, target_units))
    return sentences


def _effects_sentence(outcome: Outcome, points: bool, target_units: str,
                      level: float) -> str:
    """An outcome's effects, in the Target's units first, as a Report writes them: the
    comparison of levels before the first effect it applies to, and the change across the
    Predictor's percentiles named with the Predictor. `points` says the Target is a yes/no,
    whose effect in its units is a share, written in percentage points as the Report's
    ranked line writes it; the Outcome keeps the share itself. Any other effect in the
    Target's units is followed by `target_units`, the units the Run file names, where it
    names some. Each interval is at confidence `level`, as "95% interval" at 0.95; an odds
    ratio's names its kind, exact or Woolf's, since the size of the table decides it. An
    outcome run one-sided gives the first effect as `_one_sided_text` writes it, and each
    other effect with its one-sided bound."""
    parts = []
    compared = outcome.compared
    for effect, standardized in ((outcome.in_units, False), (outcome.standardized, True)):
        if effect is None:
            continue
        unit = ""
        if target_units != "" and not standardized:
            unit = f" {target_units}"
        if points and not standardized:
            effect, unit = _in_points(effect), " percentage points"
        measure = effect.measure
        if measure == PERCENTILE_CHANGE:
            measure = f"change from {outcome.predictor}'s 25th to its 75th percentile"
            if outcome.test == "welch_t":
                measure = measure.replace("change", "change in the share of yes", 1)
        elif compared:
            measure = f"{compared}, {measure}"
            compared = ""
        if outcome.direction != TWO_SIDED and not parts:
            parts.append(f"{measure}: {_one_sided_text(effect, outcome, unit, level)}")
        else:
            parts.append(f"{measure} {number_text(effect.estimate)}{unit} "
                         f"({_interval_text(effect, level)})")
    return "; ".join(parts)


def _interval_text(effect: Effect, level: float) -> str:
    """An effect's interval at confidence `level` as a claim writes it: "95% interval 4 to
    20", or for a one-sided bound, its kept end (`effect_sizes.bound_text`), "95% lower
    bound 4"; an odds ratio's names its kind, and an interval that couldn't be made says
    so."""
    low, high = effect.interval
    if math.isnan(low) or math.isnan(high):
        return "no interval"
    interval = f"{level_text(level)} interval {number_text(low)} to {number_text(high)}"
    if direction_of(effect.interval) != TWO_SIDED:
        interval = bound_text(effect.interval, level)
    if effect.measure == ODDS_RATIO:
        interval = f"{interval}, {effect.interval_method}"
    return interval


def _one_sided_text(effect: Effect, outcome: Outcome, unit: str, level: float) -> str:
    """The effect a one-sided claim rests on, read against the direction declared: where its
    bound lies on that side of 0, how far the Target goes at least ("at least 9.5 dollars
    higher (95% lower bound, one-sided as declared; n = 300)"); where its estimate went the
    other way, that said plainly, with its size; else its estimate and the bound that reaches
    past 0. `unit` follows each number in the Target's units, as " dollars"."""
    direction = outcome.direction
    other_direction = LESS
    sign = 1
    if direction == LESS:
        other_direction, sign = GREATER, -1
    words = GOES
    if effect.standardized:
        words = GOES_STANDARDIZED
    side, bound = bound_of(effect.interval)
    stated = f"{level_text(level)} {side} bound"
    rows = f"n = {number_text(outcome.n)}"
    size = f"{number_text(abs(effect.estimate))}{unit}"
    if sign * effect.estimate < 0:
        return (f"the estimate went the other way from the one declared: {size} "
                f"{words[other_direction]} ({stated} {number_text(bound)}{unit}, one-sided as "
                f"declared; {rows})")
    if sign * bound > 0:
        return (f"at least {number_text(abs(bound))}{unit} {words[direction]} ({stated}, "
                f"one-sided as declared; {rows}), estimated at {size} {words[direction]}")
    return (f"{size} {words[direction]}, but its {stated}, one-sided as declared, is "
            f"{number_text(bound)}{unit}, so these rows don't show it going the declared "
            f"way ({rows})")


def _why_no_one_sided_form(pair: Pair) -> str:
    """Why the test a pair's claim rests on has no one-sided form: Fisher's exact test in
    place of the two-proportion z-test, a table of two category columns, or three or more
    levels, where a difference has no one way to go."""
    if pair.shape == SHARES_IN_TWO_GROUPS:
        return ("an expected count is under 5, so Fisher's exact test runs in place of the "
                "two-proportion z-test, and the Toolbox reads it two-sided")
    if pair.shape == TABLE:
        return "a table of two category columns has no one way for a difference to go"
    return (f"{_grouping_of(pair)} has three or more levels, and a difference among them has "
            "no one way to go")


def _test_statistic(outcome: Outcome) -> str:
    """A test's name, statistic and degrees of freedom, where it gives them."""
    row = _row_of(outcome.test)
    degrees = ""
    if outcome.df:
        degrees = f", df = {' and '.join(number_text(df) for df in outcome.df)}"
    title = row.title[:1].upper() + row.title[1:]
    return f"{title}: {row.statistic} = {number_text(outcome.statistic)}{degrees}"


def _test_sentence(outcome: Outcome) -> str:
    """A test's statistic, degrees of freedom, exact p-value and rows."""
    return (f"{_test_statistic(outcome)}, {p_value_text(outcome.p_value)}, "
            f"n = {number_text(outcome.n)}")


def _measure_of(effect: Effect | None) -> str:
    """An effect's measure, or empty text for none."""
    if effect is None:
        return ""
    return effect.measure


def _guide_entries_of(outcomes: list[Outcome]) -> list[str]:
    """The Statistics guide entries a claim links: its tests' first, then its effects'."""
    entries = [f"guide-{_row_of(outcome.test).guide_entry}" for outcome in outcomes]
    for outcome in outcomes:
        for effect in (outcome.in_units, outcome.standardized):
            entry = EFFECT_GUIDE_ENTRIES.get(_measure_of(effect))
            if entry is not None and f"guide-{entry}" not in entries:
                entries.append(f"guide-{entry}")
    return entries


def _assumptions_of(outcomes: list[Outcome]) -> dict[str, bool]:
    """Each assumption a claim's tests checked, named with its test, and whether it held."""
    held = {}
    for outcome in outcomes:
        for assumption in outcome.assumptions:
            held[f"{_row_of(outcome.test).title}: {assumption.name}"] = assumption.held
    return held


# --- The tables ----------------------------------------------------------------------------

MEASURES_IN_GROUPS = (MEASURE_IN_TWO_GROUPS, MEASURE_IN_GROUPS)
SHARES_AND_TABLES = (SHARES_IN_TWO_GROUPS, SHARES_IN_GROUPS, TABLE)

# The tests table, in the order a pair runs its rows.
TESTS = [
    TestRow(name="welch_t", title="Welch's t-test", function=welch_t,
            shapes=(MEASURE_IN_TWO_GROUPS,), runs_when=UNPAIRED, role=PRIMARY, statistic="t",
            tier="always", guide_entry="welch-t", one_sided=True),
    TestRow(name="paired_t", title="the paired t-test", function=paired_t,
            shapes=(MEASURE_IN_TWO_GROUPS,), runs_when=PAIRED, role=PRIMARY, statistic="t",
            tier="always", guide_entry="paired-t", one_sided=True),
    TestRow(name="welch_anova", title="Welch's ANOVA", function=welch_anova,
            shapes=(MEASURE_IN_GROUPS,), runs_when=ALWAYS, role=PRIMARY, statistic="F",
            tier="always", guide_entry="welch-anova"),
    TestRow(name="games_howell", title="Games-Howell's follow-up", function=games_howell,
            shapes=(MEASURE_IN_GROUPS,), runs_when=ALWAYS, role=FOLLOW_UP, statistic="t",
            tier="always", guide_entry="games-howell"),
    TestRow(name="correlation", title="Pearson's correlation test", function=correlation,
            shapes=(TWO_MEASURES,), runs_when=ALWAYS, role=PRIMARY, statistic="r",
            tier="always", guide_entry="correlation-test", one_sided=True),
    TestRow(name="two_proportions", title="the two-proportion z-test",
            function=two_proportions, shapes=(SHARES_IN_TWO_GROUPS,),
            runs_when=COUNTS_ENOUGH, role=PRIMARY, statistic="z", tier="always",
            guide_entry="two-proportions", one_sided=True),
    TestRow(name="chi_square", title="the chi-square test", function=chi_square,
            shapes=(SHARES_IN_GROUPS, TABLE), runs_when=COUNTS_ENOUGH, role=PRIMARY,
            statistic="chi-square", tier="always", guide_entry="chi-square"),
    TestRow(name="fisher_exact", title="Fisher's exact test", function=fisher_exact,
            shapes=SHARES_AND_TABLES, runs_when=COUNTS_FEW, role=PRIMARY,
            statistic="the chance of the table seen", tier="always",
            guide_entry="fisher-exact"),
    TestRow(name="mann_whitney", title="Mann-Whitney's test", function=mann_whitney,
            shapes=(MEASURE_IN_TWO_GROUPS, ORDERED_IN_TWO_GROUPS), runs_when=UNPAIRED,
            role=RANK, statistic="U", tier="always", guide_entry="mann-whitney",
            one_sided=True),
    TestRow(name="wilcoxon", title="Wilcoxon's signed-rank test", function=wilcoxon,
            shapes=(MEASURE_IN_TWO_GROUPS,), runs_when=PAIRED, role=RANK, statistic="W",
            tier="always", guide_entry="wilcoxon-signed-rank", one_sided=True),
    TestRow(name="kruskal_wallis", title="Kruskal-Wallis's test", function=kruskal_wallis,
            shapes=(MEASURE_IN_GROUPS, ORDERED_IN_GROUPS), runs_when=ALWAYS, role=RANK,
            statistic="H", tier="always", guide_entry="kruskal-wallis"),
    TestRow(name="spearman", title="Spearman's correlation test", function=spearman,
            shapes=(TWO_MEASURES, ORDERED_PAIR), runs_when=ALWAYS, role=RANK,
            statistic="rho", tier="always", guide_entry="spearman-test", one_sided=True),
    TestRow(name="moods_median", title="Mood's median test", function=moods_median,
            shapes=MEASURES_IN_GROUPS, runs_when=OUTLIERS, role=RANK, statistic="chi-square",
            tier="always", guide_entry="moods-median"),
    TestRow(name="f_two_variances", title="the F-test of two variances",
            function=f_two_variances, shapes=(MEASURE_IN_TWO_GROUPS,), runs_when=UNPAIRED,
            role=CHECK, statistic="F", tier="always", guide_entry="f-two-variances"),
    TestRow(name="levene", title="Levene's test", function=levene, shapes=MEASURES_IN_GROUPS,
            runs_when=UNPAIRED, role=CHECK, statistic="W", tier="always",
            guide_entry="levene"),
    TestRow(name="brown_forsythe", title="Brown-Forsythe's test", function=brown_forsythe,
            shapes=MEASURES_IN_GROUPS, runs_when=UNPAIRED, role=CHECK, statistic="W",
            tier="always", guide_entry="brown-forsythe"),
]

# When each `runs_when` holds of a pair.
CONDITIONS: dict[str, Callable[[Pair], bool]] = {
    ALWAYS: _always, PAIRED: _is_paired, UNPAIRED: _is_unpaired,
    OUTLIERS: _is_unpaired_with_outliers,
    COUNTS_ENOUGH: _has_enough_counts, COUNTS_FEW: _has_few_counts,
}

# The tests against a standard value the Run file names.
ONE_PROPORTION, ONE_VARIANCE = STANDARD_TEST_NAMES
STANDARD_TESTS = [
    StandardRow(name=ONE_PROPORTION, title="the one-proportion test",
                function=one_proportion, column_kinds=("yes/no",), statistic="yes count",
                tier="named", guide_entry="one-proportion"),
    StandardRow(name=ONE_VARIANCE, title="the chi-square test of one standard deviation",
                function=one_variance, column_kinds=("number",), statistic="chi-square",
                tier="named", guide_entry="one-variance"),
]
