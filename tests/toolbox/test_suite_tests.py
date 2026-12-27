"""The test grid, `eda_helper/suite_tests.py`: each test held to SciPy or statsmodels, or to a
value worked by hand where neither has it at the floor; the grid's choice of rows for each
Target and Predictor type; what each failed assumption says; the Test ledger; and the ranking
by effect size in business units with Benjamini-Hochberg across a Target's Predictors."""

from __future__ import annotations

import ast
import dataclasses
import inspect
import itertools
import json
import math
import tracemalloc
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import scaling
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import special, stats
from statsmodels.stats.anova import anova_lm
from statsmodels.stats.oneway import anova_oneway

from eda_helper import associations, effect_sizes, intervals, page, suite_tests
from eda_helper.artifacts import ARTIFACT_ID, artifact_id_of
from eda_helper.records import StepResult
from eda_helper.text import number_text, p_value_text
from eda_helper.wording import banned_phrases_in

ROOT = Path(__file__).resolve().parents[2]
RNG = np.random.default_rng(26)
ROWS = 300


def _number(values: np.ndarray | list[float], name: str) -> pd.Series:
    """A number column, as `open_clean_dataset` gives one: float64."""
    return pd.Series(np.asarray(values, dtype=np.float64), name=name)


def _category(values: np.ndarray | list[str], name: str,
              categories: list[str] | None = None, ordered: bool = False) -> pd.Series:
    """A category column, ordered for an ordinal one, as `open_clean_dataset` gives one."""
    return pd.Series(pd.Categorical(values, categories=categories, ordered=ordered), name=name)


def _yes_no(values: np.ndarray | list[bool], name: str) -> pd.Series:
    """A yes/no column: a Categorical of False and True."""
    return pd.Series(pd.Categorical(values, categories=[False, True]), name=name)


SITE_NAMES = np.array(["east", "north", "south"])
SITE_CODES = RNG.integers(0, 3, ROWS)
STAFF_VALUES = RNG.normal(10.0, 2.0, ROWS)
WEEKEND_VALUES = RNG.random(ROWS) < 0.4
REVENUE_VALUES = (100.0 + 12.0 * (SITE_CODES == 2) + 3.0 * STAFF_VALUES
                  + 8.0 * WEEKEND_VALUES + RNG.normal(0.0, 15.0, ROWS))
LATE_VALUES = RNG.random(ROWS) < 1 / (1 + np.exp(-(STAFF_VALUES - 10.0) / 2.0))
COLUMNS = {
    "revenue": _number(REVENUE_VALUES, "revenue"),
    "staff": _number(STAFF_VALUES, "staff"),
    "site": _category(SITE_NAMES[SITE_CODES], "site"),
    "weekend": _yes_no(WEEKEND_VALUES, "weekend"),
    "late": _yes_no(LATE_VALUES, "late"),
    "size": _category(RNG.choice(["small", "medium", "large"], ROWS), "size",
                      categories=["small", "medium", "large"], ordered=True),
    "channel": _category(RNG.choice(["web", "phone", "shop"], ROWS), "channel"),
    "rating": _category(RNG.choice(["low", "mid", "high"], ROWS), "rating",
                        categories=["low", "mid", "high"], ordered=True),
}


def _outcome(outcomes: list[suite_tests.Outcome], test: str) -> suite_tests.Outcome:
    """The outcome of the test named `test` among `outcomes`."""
    named = [outcome for outcome in outcomes if outcome.test == test]
    assert len(named) == 1, [outcome.test for outcome in outcomes]
    return named[0]


def _outcomes_of(target: str, predictor: str, columns: dict[str, pd.Series] = COLUMNS,
                 unit_key: str | None = None) -> list[suite_tests.Outcome]:
    """Every test the grid runs on one Target and Predictor, seeded."""
    pair = suite_tests.pair_of(columns, target, predictor, unit_key=unit_key)
    return suite_tests.outcomes_of(pair, seed=7, level=0.95)


def _groups(target: str, predictor: str, columns: dict[str, pd.Series] = COLUMNS
            ) -> list[np.ndarray]:
    """The Target's values in each of the Predictor's levels, in the levels' order."""
    target_values = columns[target].to_numpy(dtype=np.float64)
    levels = columns[predictor].cat.categories
    return [target_values[(columns[predictor] == level).to_numpy()] for level in levels]


def _has_parameter(function: object, name: str) -> bool:
    """Whether the installed library's `function` takes the argument `name`: at the newest
    release a test also holds the Toolbox to the library's own version of a test."""
    return name in inspect.signature(function).parameters


# --- The grid: which rows each Target and Predictor type run ------------------------------


@pytest.mark.parametrize(("target", "predictor", "shape"), [
    ("revenue", "staff", suite_tests.TWO_MEASURES),
    ("revenue", "weekend", suite_tests.MEASURE_IN_TWO_GROUPS),
    ("revenue", "site", suite_tests.MEASURE_IN_GROUPS),
    ("revenue", "size", suite_tests.MEASURE_IN_GROUPS),
    ("late", "staff", suite_tests.MEASURE_IN_TWO_GROUPS),
    ("channel", "staff", suite_tests.MEASURE_IN_GROUPS),
    ("late", "weekend", suite_tests.SHARES_IN_TWO_GROUPS),
    ("late", "site", suite_tests.SHARES_IN_GROUPS),
    ("channel", "site", suite_tests.TABLE),
    ("channel", "weekend", suite_tests.TABLE),
    ("rating", "weekend", suite_tests.ORDERED_IN_TWO_GROUPS),
    ("rating", "site", suite_tests.ORDERED_IN_GROUPS),
    ("rating", "staff", suite_tests.ORDERED_PAIR),
    ("rating", "size", suite_tests.ORDERED_PAIR),
])
def test_the_grid_picks_the_shape_of_each_target_and_predictor_type(
        target: str, predictor: str, shape: str) -> None:
    assert suite_tests.pair_of(COLUMNS, target, predictor).shape == shape


@pytest.mark.parametrize(("target", "predictor", "tests"), [
    ("revenue", "staff", ["correlation", "spearman"]),
    ("revenue", "weekend", ["welch_t", "mann_whitney", "f_two_variances", "levene",
                            "brown_forsythe"]),
    ("revenue", "site", ["welch_anova", "games_howell", "kruskal_wallis", "levene",
                         "brown_forsythe"]),
    ("late", "weekend", ["two_proportions"]),
    ("late", "site", ["chi_square"]),
    ("channel", "site", ["chi_square"]),
    ("rating", "weekend", ["mann_whitney"]),
    ("rating", "site", ["kruskal_wallis"]),
    ("rating", "staff", ["spearman"]),
])
def test_the_grid_runs_each_shape_s_rows_in_the_table_s_order(
        target: str, predictor: str, tests: list[str]) -> None:
    assert [outcome.test for outcome in _outcomes_of(target, predictor)] == tests


def test_every_grid_row_has_its_own_guide_entry_naming_it() -> None:
    for row in [*suite_tests.TESTS, *suite_tests.STANDARD_TESTS]:
        text = (ROOT / "docs/guide" / f"{row.guide_entry}.md").read_text(encoding="utf-8")
        assert f"`suite_tests: {row.name}`" in text, row.name
    text = (ROOT / "docs/guide/two-way-anova.md").read_text(encoding="utf-8")
    assert "`suite_tests.two_way_anova`" in text


def test_every_row_runs_always_or_when_named() -> None:
    assert {row.tier for row in suite_tests.TESTS} == {"always"}
    assert {row.tier for row in suite_tests.STANDARD_TESTS} == {"named"}


# --- A measure in two groups ---------------------------------------------------------------


def test_welch_s_t_is_scipy_s_with_the_difference_in_means_then_hedges_g() -> None:
    no, yes = _groups("revenue", "weekend")
    outcome = _outcome(_outcomes_of("revenue", "weekend"), "welch_t")
    scipy_result = stats.ttest_ind(yes, no, equal_var=False)

    assert outcome.statistic == pytest.approx(scipy_result.statistic)
    assert outcome.df == pytest.approx((scipy_result.df,))
    assert outcome.p_value == pytest.approx(scipy_result.pvalue)
    assert outcome.n == ROWS
    assert outcome.in_units == effect_sizes.mean_difference(yes, no, seed=7, level=0.95)
    assert outcome.standardized == effect_sizes.hedges_g(yes, no, seed=7, level=0.95)
    # The comparison names the column whose levels make the groups.
    assert outcome.compared == "weekend yes less no"


def test_mann_whitney_is_scipy_s_with_the_median_difference_then_the_rank_biserial() -> None:
    no, yes = _groups("revenue", "weekend")
    outcome = _outcome(_outcomes_of("revenue", "weekend"), "mann_whitney")
    scipy_result = stats.mannwhitneyu(yes, no)

    assert outcome.statistic == pytest.approx(scipy_result.statistic)
    assert outcome.p_value == pytest.approx(scipy_result.pvalue)
    assert outcome.in_units == effect_sizes.median_difference(yes, no, seed=7, level=0.95)
    assert outcome.standardized == effect_sizes.rank_biserial(yes, no, level=0.95)


def test_the_rank_tests_are_worded_as_differences_in_distribution_never_in_medians() -> None:
    outcomes = [*_outcomes_of("revenue", "weekend"), *_outcomes_of("revenue", "site")]
    for test in ("mann_whitney", "kruskal_wallis"):
        note = _outcome(outcomes, test).note
        assert "difference in distribution" in note
        assert "in median" not in note
    # A correlation has no groups, so Spearman's isn't worded as a difference between them.
    assert "difference in distribution" not in _outcome(
        _outcomes_of("revenue", "staff"), "spearman").note


def test_the_two_variance_tests_are_scipy_s_levene_centred_on_the_mean_and_the_median() -> None:
    groups = _groups("revenue", "site")
    outcomes = _outcomes_of("revenue", "site")
    levene = stats.levene(*groups, center="mean")
    brown_forsythe = stats.levene(*groups, center="median")

    assert _outcome(outcomes, "levene").statistic == pytest.approx(levene.statistic)
    assert _outcome(outcomes, "levene").p_value == pytest.approx(levene.pvalue)
    assert _outcome(outcomes, "brown_forsythe").p_value == pytest.approx(brown_forsythe.pvalue)
    assert _outcome(outcomes, "brown_forsythe").df == (2, ROWS - 3)


def test_f_for_two_variances_is_the_ratio_of_variances_on_scipy_s_f_distribution() -> None:
    no, yes = _groups("revenue", "weekend")
    outcome = _outcome(_outcomes_of("revenue", "weekend"), "f_two_variances")
    ratio = yes.var(ddof=1) / no.var(ddof=1)
    first_df, second_df = len(yes) - 1, len(no) - 1
    p_value = 2 * min(stats.f.cdf(ratio, first_df, second_df),
                      stats.f.sf(ratio, first_df, second_df))

    assert outcome.statistic == pytest.approx(ratio)
    assert outcome.df == (first_df, second_df)
    assert outcome.p_value == pytest.approx(p_value)
    # The ratio of standard deviations, with the F distribution's interval (NIST 1.3.5.9).
    assert outcome.standardized.estimate == pytest.approx(math.sqrt(ratio))
    assert outcome.standardized.interval == pytest.approx(
        (math.sqrt(ratio / stats.f.ppf(0.975, first_df, second_df)),
         math.sqrt(ratio / stats.f.ppf(0.025, first_df, second_df))))


def test_a_yes_no_target_against_a_number_gives_the_change_in_its_share_of_yes() -> None:
    outcome = _outcome(_outcomes_of("late", "staff"), "welch_t")
    late = COLUMNS["late"].astype(bool).to_numpy().astype(np.float64)
    staff = COLUMNS["staff"].to_numpy()
    fitted = sm.OLS(late, sm.add_constant(staff)).fit(cov_type="HC3")
    low_slope, high_slope = fitted.conf_int(0.05)[1]
    spread = np.quantile(staff, 0.75) - np.quantile(staff, 0.25)

    # Welch's t on the Predictor in the Target's two groups, and in the Target's units the
    # change in its share of yes from the Predictor's 25th to its 75th percentile.
    assert outcome.statistic == pytest.approx(
        stats.ttest_ind(staff[late == 1], staff[late == 0], equal_var=False).statistic)
    assert outcome.in_units.estimate == pytest.approx(fitted.params[1] * spread)
    assert outcome.in_units.interval == pytest.approx((low_slope * spread, high_slope * spread))
    assert outcome.in_units.interval_method == (
        "the slope's interval (HC3 standard error) times the spread from the 25th to the "
        "75th percentile")
    # Hedges' g compares the Predictor across the Target's groups; the change reads the
    # Target along the Predictor, and the claim names each with its own columns.
    assert outcome.compared == "late yes less no"
    claim = suite_tests.grid_of(COLUMNS, {"late": ["staff"]}, seed=7, level=0.95).claims[0]
    assert claim.text.startswith("late by staff: change in the share of yes from staff's 25th "
                                 "to its 75th percentile ")
    assert "; late yes less no, Hedges' g " in claim.text


# --- Paired rows ------------------------------------------------------------------------------


def _paired_columns() -> dict[str, pd.Series]:
    """Forty Units, each with one row before and one after a change."""
    rng = np.random.default_rng(3)
    before = rng.normal(50.0, 6.0, 40)
    after = before + rng.normal(2.0, 3.0, 40)
    units = [f"U{number:02d}" for number in range(40)]
    order = rng.permutation(80)
    return {
        "minutes": _number(np.concatenate([before, after])[order], "minutes"),
        "when": _category(np.repeat(["before", "after"], 40)[order], "when",
                          categories=["before", "after"]),
        "unit_id": _category(np.array(units * 2)[order], "unit_id"),
    }


def test_rows_that_pair_up_by_unit_run_the_paired_t_and_wilcoxon_in_place_of_welch() -> None:
    columns = _paired_columns()
    frame = pd.DataFrame(columns)
    wide = frame.pivot(index="unit_id", columns="when", values="minutes")
    outcomes = _outcomes_of("minutes", "when", columns, unit_key="unit_id")

    assert [outcome.test for outcome in outcomes] == ["paired_t", "wilcoxon"]
    paired = stats.ttest_rel(wide["after"], wide["before"])
    assert outcomes[0].statistic == pytest.approx(paired.statistic)
    assert outcomes[0].p_value == pytest.approx(paired.pvalue)
    differences = wide["after"] - wide["before"]
    assert outcomes[0].in_units.estimate == pytest.approx(differences.mean())
    interval = paired.confidence_interval(0.95)
    assert outcomes[0].in_units.interval == pytest.approx((interval.low, interval.high))
    wilcoxon = stats.wilcoxon(wide["after"], wide["before"])
    assert outcomes[1].statistic == pytest.approx(wilcoxon.statistic)
    assert outcomes[1].p_value == pytest.approx(wilcoxon.pvalue)


def test_a_pair_s_units_are_numbered_as_unit_codes_of_numbers_them() -> None:
    columns = _paired_columns()
    keys = np.arange(80, 0, -1) % 23 + 0.5
    keys[::9] = np.nan
    columns["unit_id"] = _number(keys, "unit_id")
    pair = suite_tests.pair_of(columns, "minutes", "when", unit_key="unit_id")
    assert np.array_equal(pair.units, intervals.unit_codes_of(keys[~np.isnan(keys)]))


def test_units_seen_in_one_level_only_are_not_paired() -> None:
    columns = _paired_columns()
    columns["unit_id"] = _category([f"V{number}" for number in range(80)], "unit_id")
    assert _outcomes_of("minutes", "when", columns, unit_key="unit_id")[0].test == "welch_t"


# --- A measure in three or more groups -------------------------------------------------------


def test_welch_s_anova_is_statsmodels_with_the_largest_gap_then_omega_squared() -> None:
    groups = _groups("revenue", "site")
    outcome = _outcome(_outcomes_of("revenue", "site"), "welch_anova")
    labels = np.concatenate([[index] * len(group) for index, group in enumerate(groups)])
    library = anova_oneway(np.concatenate(groups), labels, use_var="unequal")

    assert outcome.statistic == pytest.approx(library.statistic)
    assert outcome.df == pytest.approx(tuple(library.df))
    assert outcome.p_value == pytest.approx(library.pvalue)
    if _has_parameter(stats.f_oneway, "equal_var"):
        assert outcome.p_value == pytest.approx(stats.f_oneway(*groups, equal_var=False).pvalue)
    assert outcome.standardized == effect_sizes.omega_squared(groups, seed=7, level=0.95)
    means = [group.mean() for group in groups]
    highest, lowest = SITE_NAMES[np.argmax(means)], SITE_NAMES[np.argmin(means)]
    assert outcome.in_units.estimate == pytest.approx(max(means) - min(means))
    assert outcome.in_units.measure == (
        f"largest gap between two levels' means ({highest} less {lowest})")


# Three sites of which two hold one value each. A tenth has no exact binary form, so the
# variance of ten of them comes out a hair above 0.
ONE_VALUE_SITES = {
    "revenue": pd.Series([0.1] * 10 + [0.3] * 10 + [0.0, 0.1, 0.2, 0.5, 0.9] * 2,
                         name="revenue"),
    "site": pd.Series(pd.Categorical(["north"] * 10 + ["south"] * 10 + ["east"] * 10),
                      name="site")}


def test_welch_s_anova_names_the_groups_of_one_value_and_what_to_read_instead() -> None:
    """The made Studies of Replay scripts found it: a level of few rows holds one value."""
    outcomes = _outcomes_of("revenue", "site", ONE_VALUE_SITES)
    outcome = _outcome(outcomes, "welch_anova")
    assert np.isnan(outcome.p_value) and np.isnan(outcome.statistic)
    assert "north and south each hold one value" in outcome.note
    assert "east" not in outcome.note
    assert "read Kruskal-Wallis's test, run beside it" in outcome.note
    assert outcome.note.count("Kruskal-Wallis") == 1
    assert np.isfinite(_outcome(outcomes, "kruskal_wallis").p_value)


def test_a_claim_with_no_p_value_says_why_and_never_that_two_tests_part() -> None:
    grid = suite_tests.grid_of(ONE_VALUE_SITES, {"revenue": ["site"]}, seed=7, level=0.95)
    (claim,) = grid.claims
    assert "north and south each hold one value" in claim.text
    assert "one is below the" not in claim.text
    (ranking,) = [artifact.data for artifact in grid.artifacts
                  if isinstance(artifact.data, pd.DataFrame)]
    assert ranking["tests agree"].isna().all()


def test_two_groups_of_one_value_each_have_no_interval_and_the_note_says_why() -> None:
    """Games-Howell's interval would have no width, which reads as certainty."""
    outcome = _outcome(_outcomes_of("revenue", "site", ONE_VALUE_SITES), "games_howell")
    table = outcome.follow_ups.set_index(["first", "second"])
    alike = table.loc[("north", "south")]
    assert alike["difference"] == pytest.approx(0.2)
    assert alike[["low", "high", "t", "df", "p_value"]].isna().all()
    others = table.drop(index=("north", "south"))
    assert len(others) == 2
    assert (others["high"] > others["low"]).all() and others["p_value"].notna().all()
    assert "north and south each hold one value" in outcome.note
    assert "no interval" in outcome.note


def test_a_largest_gap_between_two_groups_of_one_value_has_no_interval() -> None:
    columns = ONE_VALUE_SITES | {
        "revenue": ONE_VALUE_SITES["revenue"].replace({0.3: 7.7})}
    for test in ("welch_anova", "games_howell"):
        effect = _outcome(_outcomes_of("revenue", "site", columns), test).in_units
        assert effect.estimate == pytest.approx(7.6)
        assert np.isnan(effect.interval).all()
        assert effect.interval_method.startswith("no interval")


def test_the_f_test_takes_no_ratio_of_a_group_of_one_value() -> None:
    sites = pd.Categorical(["north"] * 10 + ["east"] * 10)
    columns = {"revenue": ONE_VALUE_SITES["revenue"].drop(range(10, 20)).reset_index(drop=True),
               "site": pd.Series(sites)}
    outcome = _outcome(_outcomes_of("revenue", "site", columns), "f_two_variances")
    assert np.isnan(outcome.p_value) and outcome.standardized is None
    assert "north holds one value" in outcome.note


def test_units_that_all_move_alike_but_for_rounding_are_not_tested() -> None:
    before = np.array([0.1, 0.7, 1.3, 2.9, 4.1, 5.3, 6.7, 7.1, 8.3, 9.9])
    after = before + 0.1
    assert np.ptp(after - before) > 0
    columns = {"score": pd.Series(np.concatenate([before, after])),
               "when": pd.Series(pd.Categorical(["a"] * 10 + ["b"] * 10)),
               "person": pd.Series(pd.Categorical([f"P{number}" for number in range(10)] * 2))}
    pair = suite_tests.pair_of(columns, "score", "when", unit_key="person")
    assert "moves by the same amount" in pair.untestable


def test_a_measure_of_one_value_has_no_test_of_its_spread() -> None:
    outcome = suite_tests.one_variance(pd.Series([0.1] * 50, name="weight"), standard=2.0,
                                       level=0.95)
    assert np.isnan(outcome.p_value)
    assert outcome.in_units is None and outcome.standardized is None
    assert "holds one value" in outcome.note


def _games_howell_by_hand(first: np.ndarray, second: np.ndarray, groups: int,
                          level: float = 0.95) -> tuple[float, float, float, float]:
    """Games and Howell's (1976) test of one pair: the second's mean less the first's, its
    p-value on the studentized range at Welch's degrees of freedom (infinite past 10,000),
    and its interval at confidence `level`, whose critical value is the studentized range's
    at those degrees of freedom rounded down to a whole number (infinite past 1,000)."""
    first_share = first.var(ddof=1) / len(first)
    second_share = second.var(ddof=1) / len(second)
    error = math.sqrt(first_share + second_share)
    df = (first_share + second_share) ** 2 / (first_share ** 2 / (len(first) - 1)
                                              + second_share ** 2 / (len(second) - 1))
    difference = second.mean() - first.mean()
    p_value_df = df
    if df > 10_000:
        p_value_df = math.inf
    p_value = stats.studentized_range.sf(abs(difference) / error * math.sqrt(2), groups,
                                         p_value_df)
    critical_df = math.floor(df)
    if df > 1_000:
        critical_df = math.inf
    margin = stats.studentized_range.ppf(level, groups, critical_df) / math.sqrt(2) * error
    return difference, p_value, difference - margin, difference + margin


def _evenly_spread_groups(sizes: list[int], means: list[float],
                          spreads: list[float]) -> list[np.ndarray]:
    """Groups of the given sizes, means and standard deviations, each value a normal
    quantile at evenly spaced shares, so the groups are the same on every computer and
    every library version."""
    return [mean + spread * stats.norm.ppf((np.arange(size) + 0.5) / size)
            for size, mean, spread in zip(sizes, means, spreads, strict=True)]


# Groups whose pairs' degrees of freedom run from under 10 to over 40,000, and each pair's
# p-value as the Toolbox gave it before its critical values were worked out once per distinct
# degrees of freedom: then, the studentized range's p-value and critical value were each
# worked out pair by pair at Welch's exact degrees of freedom.
GAMES_HOWELL_CASES = {
    "under ten": (([4, 6, 9], [10.0, 12.0, 15.0], [1.0, 3.0, 2.0]),
                  [0.334403, 0.000238069, 0.133372]),
    "hundreds": (([40, 60, 80, 100, 120], [0.0, 0.5, 1.0, 0.2, 0.8],
                  [1.0, 2.0, 1.5, 1.0, 3.0]),
                 [0.466409, 0.000295282, 0.820269, 0.0883359, 0.483492, 0.813335, 0.930762,
                  0.000667407, 0.971145, 0.242918]),
    "just past a thousand": (
        ([600, 650, 700, 750, 800, 850, 900, 950, 1000, 1100],
         [0.0, 0.05, 0.1, 0.15, 0.2, 0.12, 0.08, 0.03, 0.18, 0.25],
         [1.0, 1.1, 0.9, 1.2, 1.0, 0.8, 1.3, 1.0, 1.1, 0.9]),
        [0.997894, 0.681217, 0.266409, 0.00837874, 0.302978, 0.943194, 0.999905, 0.0278312,
         1.74723e-05, 0.996168, 0.835195, 0.178794, 0.936342, 0.999975, 0.999998, 0.359779,
         0.00364302, 0.99644, 0.571622, 0.999986, 0.999998, 0.896574, 0.825922, 0.0205627,
         0.996823, 0.999898, 0.980955, 0.456219, 0.999948, 0.641071, 0.743034, 0.494952,
         0.0147808, 0.999995, 0.982516, 0.998847, 0.514563, 0.940489, 0.026563, 0.995724,
         0.735449, 0.0307046, 0.0520548, 9.64917e-06, 0.85471]),
    "thousands": (
        ([1500, 1700, 1900, 2100, 2300, 2500, 2000, 1800],
         [0.0, 0.04, 0.08, 0.02, 0.1, 0.06, 0.12, 0.03],
         [1.0, 1.2, 0.9, 1.1, 1.0, 1.3, 0.8, 1.0]),
        [0.970253, 0.23182, 0.999226, 0.0529199, 0.727383, 0.00340611, 0.989534, 0.952385,
         0.999504, 0.702968, 0.999604, 0.271116, 0.999995, 0.554322, 0.997476, 0.998857,
         0.826444, 0.753049, 0.188676, 0.950243, 0.0191042, 0.99999, 0.932082, 0.996178,
         0.337044, 0.550037, 0.989775, 0.0486865]),
    "tens of thousands": (([20000, 30000, 25000, 40000], [0.0, 0.01, 0.025, 0.02],
                           [1.0, 1.1, 0.9, 1.0]),
                          [0.718627, 0.0300195, 0.0958644, 0.293409, 0.603116, 0.912064]),
}


@pytest.mark.parametrize("case", list(GAMES_HOWELL_CASES))
def test_games_howell_s_p_values_match_those_it_gave_pair_by_pair_to_the_third_decimal(
        case: str) -> None:
    shape, p_values = GAMES_HOWELL_CASES[case]
    groups = _evenly_spread_groups(*shape)
    levels = [f"level {index}" for index in range(len(groups))]
    table = suite_tests.games_howell_table(groups, levels, 0.95)
    assert np.abs(table["p_value"].to_numpy() - np.array(p_values)).max() < 0.0005


@pytest.mark.parametrize("case", ["under ten", "hundreds", "tens of thousands"])
def test_games_howell_s_critical_value_is_at_whole_degrees_of_freedom_infinite_past_1000(
        case: str) -> None:
    shape, _ = GAMES_HOWELL_CASES[case]
    groups = _evenly_spread_groups(*shape)
    levels = [f"level {index}" for index in range(len(groups))]
    table = suite_tests.games_howell_table(groups, levels, 0.95)
    for row, (first, second) in zip(table.to_dict("records"),
                                    itertools.combinations(groups, 2), strict=True):
        difference, p_value, low, high = _games_howell_by_hand(first, second, len(groups))
        assert (row["difference"], row["p_value"], row["low"], row["high"]) == pytest.approx(
            (difference, p_value, low, high))


def test_games_howell_holds_each_pair_to_the_studentized_range_worked_by_hand() -> None:
    groups = _groups("revenue", "site")
    outcome = _outcome(_outcomes_of("revenue", "site"), "games_howell")
    table = outcome.follow_ups

    assert list(zip(table["first"], table["second"], strict=True)) == [
        ("east", "north"), ("east", "south"), ("north", "south")]
    for row, (first, second) in zip(table.itertuples(), itertools.combinations(groups, 2),
                                    strict=True):
        difference, p_value, low, high = _games_howell_by_hand(first, second, 3)
        assert (row.difference, row.p_value, row.low, row.high) == pytest.approx(
            (difference, p_value, low, high))


@pytest.mark.parametrize("level", [0.90, 0.99])
def test_games_howell_s_intervals_are_at_the_run_s_level(level: float) -> None:
    groups = _groups("revenue", "site")
    table = suite_tests.games_howell_table(groups, ["east", "north", "south"], level)
    for row, (first, second) in zip(table.to_dict("records"),
                                    itertools.combinations(groups, 2), strict=True):
        _, _, low, high = _games_howell_by_hand(first, second, 3, level)
        assert (row["low"], row["high"]) == pytest.approx((low, high))


@pytest.mark.parametrize(("level", "groups"), [(0.95, 2), (0.99, 3), (0.95, 10), (0.90, 40)])
def test_the_studentized_range_s_quantiles_are_scipy_s_to_a_millionth(level: float,
                                                                      groups: int) -> None:
    df = np.array([1.0, 2.0, 5.0, 30.0, 1_000.0, math.inf])
    quantiles = suite_tests.studentized_range_quantiles(level, groups, df)
    expected = [stats.studentized_range.ppf(level, groups, value) for value in df]
    assert quantiles == pytest.approx(expected, rel=1e-6)


def test_a_studentized_range_quantile_newton_s_method_leaves_unsettled_is_scipy_s(
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(suite_tests, "QUANTILE_STEPS", 1)
    df = np.array([3.0, 40.0])
    quantiles = suite_tests.studentized_range_quantiles(0.95, 5, df)
    expected = [stats.studentized_range.ppf(0.95, 5, value) for value in df]
    assert quantiles == pytest.approx(expected, rel=1e-12)


def _games_howell_job_at(rows: int, levels: int) -> Callable[[], object]:
    """Games-Howell's job on `rows` rows split among `levels` levels, its groups made first."""
    rng = np.random.default_rng([16, rows, levels])
    codes = rng.integers(0, levels, rows)
    values = rng.normal(100.0, 15.0, rows) + codes
    groups = [values[codes == code] for code in range(levels)]
    names = [f"level {code}" for code in range(levels)]

    def job() -> object:
        return suite_tests.games_howell_table(groups, names, 0.95)

    return job


@pytest.mark.scaling
@pytest.mark.slow
def test_games_howell_s_time_scales_with_its_rows() -> None:
    def job_at(rows: int) -> Callable[[], object]:
        return _games_howell_job_at(rows, 5)

    scaling.check_time_scales(job_at, scaling.ROWS)


@pytest.mark.scaling
@pytest.mark.slow
def test_games_howell_s_time_scales_with_its_levels() -> None:
    # Doubling the levels makes about four times the pairs, each pair's p-value a quick call
    # at these degrees of freedom: no pair works out its own critical value.
    def job_at(levels: int) -> Callable[[], object]:
        return _games_howell_job_at(scaling.ROWS[0], levels)

    scaling.check_time_scales(job_at, (5, 10))


@pytest.mark.skipif(not _has_parameter(stats.tukey_hsd, "equal_var"),
                    reason="SciPy has Games-Howell from 1.16; the floor is held by hand above")
def test_games_howell_is_scipy_s_where_scipy_has_it() -> None:
    groups = _groups("revenue", "site")
    table = _outcome(_outcomes_of("revenue", "site"), "games_howell").follow_ups
    library = stats.tukey_hsd(*groups, equal_var=False)
    interval = library.confidence_interval(0.95)
    for row, (first, second) in zip(table.itertuples(), [(0, 1), (0, 2), (1, 2)], strict=True):
        assert row.p_value == pytest.approx(library.pvalue[first, second], abs=1e-6)
        low, high = -interval.high[first, second], -interval.low[first, second]
        # The Toolbox's critical value is at the degrees of freedom rounded down to a whole
        # number, SciPy's at the exact ones: a few hundred here, so the half-widths agree to
        # well within 0.1%.
        assert (row.low + row.high) / 2 == pytest.approx((low + high) / 2, abs=1e-6)
        assert row.high - row.low == pytest.approx(high - low, rel=1e-3)
        assert row.high - row.low >= high - low - 1e-9


def test_kruskal_wallis_is_scipy_s_with_epsilon_squared() -> None:
    groups = _groups("revenue", "site")
    outcome = _outcome(_outcomes_of("revenue", "site"), "kruskal_wallis")
    scipy_result = stats.kruskal(*groups)

    assert outcome.statistic == pytest.approx(scipy_result.statistic)
    assert outcome.p_value == pytest.approx(scipy_result.pvalue)
    assert outcome.df == (2,)
    assert outcome.standardized == effect_sizes.epsilon_squared(groups, seed=7, level=0.95)
    assert outcome.in_units is None


def _with_outliers() -> dict[str, pd.Series]:
    """Revenue by site, with a few values far beyond the box plot's outer fences."""
    revenue = REVENUE_VALUES.copy()
    revenue[:4] = [900.0, 950.0, 1000.0, 1100.0]
    return {**COLUMNS, "revenue": _number(revenue, "revenue")}


def test_mood_s_median_runs_only_where_a_group_has_outliers_and_is_scipy_s() -> None:
    columns = _with_outliers()
    groups = _groups("revenue", "site", columns)
    outcome = _outcome(_outcomes_of("revenue", "site", columns), "moods_median")
    scipy_result = stats.median_test(*groups)

    assert outcome.statistic == pytest.approx(scipy_result.statistic)
    assert outcome.p_value == pytest.approx(scipy_result.pvalue)
    assert outcome.standardized == effect_sizes.moods_median_cramers_v(groups, seed=7,
                                                                       level=0.95)
    assert "moods_median" not in [outcome.test for outcome in _outcomes_of("revenue", "site")]


# --- Two measures ----------------------------------------------------------------------------


def test_correlation_is_scipy_s_pearson_with_the_change_from_the_25th_to_the_75th() -> None:
    revenue, staff = COLUMNS["revenue"].to_numpy(), COLUMNS["staff"].to_numpy()
    outcome = _outcome(_outcomes_of("revenue", "staff"), "correlation")
    pearson = stats.pearsonr(staff, revenue)
    fitted = sm.OLS(revenue, sm.add_constant(staff)).fit(cov_type="HC3")
    spread = np.quantile(staff, 0.75) - np.quantile(staff, 0.25)

    assert outcome.statistic == pytest.approx(pearson.statistic)
    assert outcome.p_value == pytest.approx(pearson.pvalue)
    assert outcome.df == (ROWS - 2,)
    assert outcome.in_units.estimate == pytest.approx(fitted.params[1] * spread)
    assert outcome.in_units.interval == pytest.approx(
        tuple(fitted.conf_int(0.05)[1] * spread))
    assert outcome.standardized.estimate == pytest.approx(
        associations.pearson(COLUMNS["staff"], COLUMNS["revenue"], level=0.95).estimate)
    claim = suite_tests.grid_of(COLUMNS, {"revenue": ["staff"]}, seed=7, level=0.95).claims[0]
    assert claim.text.startswith("revenue by staff: change from staff's 25th to its 75th ")


def test_spearman_is_scipy_s_with_its_fisher_z_interval() -> None:
    outcome = _outcome(_outcomes_of("revenue", "staff"), "spearman")
    scipy_result = stats.spearmanr(COLUMNS["staff"], COLUMNS["revenue"])
    association = associations.spearman(COLUMNS["staff"], COLUMNS["revenue"], level=0.95)

    assert outcome.statistic == pytest.approx(scipy_result.statistic)
    assert outcome.p_value == pytest.approx(scipy_result.pvalue)
    assert outcome.standardized.interval == pytest.approx(association.interval)


# --- Shares and tables -------------------------------------------------------------------


def test_two_proportions_is_the_pooled_z_worked_by_hand_with_the_risk_difference() -> None:
    no, yes = _groups("late", "weekend")
    outcome = _outcome(_outcomes_of("late", "weekend"), "two_proportions")
    pooled = (yes.sum() + no.sum()) / (len(yes) + len(no))
    error = math.sqrt(pooled * (1 - pooled) * (1 / len(yes) + 1 / len(no)))
    z = (yes.mean() - no.mean()) / error

    # NIST 7.3.3: the pooled share under the hypothesis of no gap; z squared is the
    # chi-square of the 2-by-2 table without Yates' correction.
    assert outcome.statistic == pytest.approx(z)
    assert outcome.p_value == pytest.approx(2 * stats.norm.sf(abs(z)))
    table = [[no.sum(), len(no) - no.sum()], [yes.sum(), len(yes) - yes.sum()]]
    assert z ** 2 == pytest.approx(stats.chi2_contingency(table, correction=False).statistic)
    assert outcome.in_units == effect_sizes.risk_difference(yes, no, level=0.95)
    assert outcome.standardized == effect_sizes.odds_ratio(yes, no, level=0.95)


def test_a_yes_no_target_s_claim_writes_its_share_gap_in_percentage_points() -> None:
    # As the Report's ranked line does: a share of 0.1394 reads 13.94 percentage points, its
    # interval on the same scale, every number as `page.number_text` writes it.
    outcome = _outcome(_outcomes_of("late", "weekend"), "two_proportions")
    claim = suite_tests.grid_of(COLUMNS, {"late": ["weekend"]}, seed=7, level=0.95).claims[0]
    effect = outcome.in_units
    low, high = effect.interval
    expected = (f"difference in shares of yes {page.number_text(effect.estimate * 100)} "
                f"percentage points (95% interval {page.number_text(low * 100)} to "
                f"{page.number_text(high * 100)})")
    assert expected in claim.text
    assert f"odds ratio {page.number_text(outcome.standardized.estimate)} " in claim.text
    # The claim's Effect line gives the same points, named; the Artifact keeps the share.
    assert claim.effect_in_units == pytest.approx(effect.estimate * 100)
    assert claim.interval == pytest.approx((low * 100, high * 100))
    assert claim.units == "percentage points"
    assert outcome.in_units.estimate == pytest.approx(effect.estimate)


@pytest.mark.parametrize(("rows", "interval"), [
    (ROWS, "Woolf's log interval, since each group has 10 or more yes and 10 or more no"),
    (30, "exact conditional interval, since a group has under 10 yes or under 10 no")])
def test_an_odds_ratio_s_claim_says_which_interval_it_uses(rows: int, interval: str) -> None:
    columns = {name: column[:rows] for name, column in COLUMNS.items()}
    claim = suite_tests.grid_of(columns, {"late": ["weekend"]}, seed=7, level=0.95).claims[0]
    odds = _outcome(_outcomes_of("late", "weekend", columns), "two_proportions").standardized
    low, high = odds.interval
    assert (f"odds ratio {page.number_text(odds.estimate)} "
            f"(95% interval {page.number_text(low)} "
            f"to {page.number_text(high)}, {interval})") in claim.text
    # Only the odds ratio, whose interval is of two kinds, names its own.
    assert "Newcombe" not in claim.text


def test_a_target_s_named_units_follow_its_effect_in_its_units() -> None:
    # 0.2 ticket 19 Q16: the Run file may name a Target's units; the claim then writes them
    # after the effect in those units, and carries them on its Effect line.
    claim = suite_tests.grid_of(COLUMNS, {"revenue": ["weekend"]}, seed=7,
                                units_of={"revenue": "dollars"}, level=0.95).claims[0]
    outcome = _outcome(_outcomes_of("revenue", "weekend"), "welch_t")
    assert f"{page.number_text(outcome.in_units.estimate)} dollars (95% interval" in claim.text
    assert claim.units == "dollars"
    standardized = page.number_text(outcome.standardized.estimate)
    assert f"{standardized} dollars" not in claim.text
    unnamed = suite_tests.grid_of(COLUMNS, {"revenue": ["weekend"]}, seed=7,
                                  level=0.95).claims[0]
    assert "dollars" not in unnamed.text and unnamed.units == ""


def test_a_yes_no_target_keeps_percentage_points_whatever_units_are_named() -> None:
    claim = suite_tests.grid_of(COLUMNS, {"late": ["weekend"]}, seed=7,
                                units_of={"late": "orders"}, level=0.95).claims[0]
    assert claim.units == "percentage points"


def test_a_claim_writes_numbers_as_the_page_does_with_a_true_minus() -> None:
    claim = suite_tests.grid_of(COLUMNS, {"revenue": ["weekend"]}, seed=7, level=0.95).claims[0]
    outcome = _outcome(_outcomes_of("revenue", "weekend"), "welch_t")
    assert f"t = {page.number_text(outcome.statistic)}" in claim.text
    assert page.number_text(outcome.in_units.estimate) in claim.text
    assert page.number_text(outcome.standardized.estimate) in claim.text
    assert "percentage points" not in claim.text
    # No hyphen stands for a minus sign: each negative number takes a true minus.
    for number in ("-0", "-1", "-2", "-3", "-4", "-5", "-6", "-7", "-8", "-9"):
        assert f" {number}" not in claim.text and f"({number}" not in claim.text


def test_chi_square_is_scipy_s_with_the_bias_corrected_cramers_v_of_associations() -> None:
    outcome = _outcome(_outcomes_of("channel", "site"), "chi_square")
    table = pd.crosstab(COLUMNS["channel"], COLUMNS["site"]).to_numpy()
    scipy_result = stats.chi2_contingency(table, correction=False)
    association = associations.cramers_v(COLUMNS["channel"], COLUMNS["site"], seed=7,
                                         level=0.95)

    assert outcome.statistic == pytest.approx(scipy_result.statistic)
    assert outcome.p_value == pytest.approx(scipy_result.pvalue)
    assert outcome.df == (scipy_result.dof,)
    assert outcome.standardized.estimate == pytest.approx(association.estimate)
    assert outcome.standardized.interval == pytest.approx(association.interval)
    assert outcome.in_units is None


def test_a_yes_no_target_in_three_groups_gives_the_largest_gap_in_shares_of_yes() -> None:
    groups = _groups("late", "site")
    outcome = _outcome(_outcomes_of("late", "site"), "chi_square")
    shares = [group.mean() for group in groups]
    highest, lowest = int(np.argmax(shares)), int(np.argmin(shares))

    assert outcome.in_units.estimate == pytest.approx(shares[highest] - shares[lowest])
    assert outcome.in_units.measure == (
        f"largest gap between two levels' shares of yes ({SITE_NAMES[highest]} less "
        f"{SITE_NAMES[lowest]})")
    assert "widened for the 3 pairs (Bonferroni)" in outcome.in_units.interval_method


def _table_as_columns(table: list[list[int]]) -> dict[str, pd.Series]:
    """A Target and a Predictor whose cross-table is `table`, the Target's levels down."""
    target = []
    predictor = []
    for row, counts in enumerate(table):
        for column, count in enumerate(counts):
            target += [f"t{row}"] * count
            predictor += [f"p{column}"] * count
    return {"kind": _category(target, "kind"), "group": _category(predictor, "group")}


def test_fisher_s_exact_test_runs_in_place_of_chi_square_where_a_count_is_small() -> None:
    columns = _table_as_columns([[3, 1], [1, 3]])
    outcomes = _outcomes_of("kind", "group", columns)

    assert [outcome.test for outcome in outcomes] == ["fisher_exact"]
    assert outcomes[0].p_value == pytest.approx(stats.fisher_exact([[3, 1], [1, 3]]).pvalue)
    assert "so Fisher's exact test runs in place of the chi-square test" in outcomes[0].note
    assert outcomes[0].assumptions[0].held is False


def _exact_p_value_by_enumeration(table: np.ndarray) -> float:
    """Fisher's exact p-value of a small table, by listing every table with its row and
    column totals: the summed chance of those no more likely than the one seen."""
    rows, columns = table.sum(axis=1), table.sum(axis=0)

    def log_chance(cells: np.ndarray) -> float:
        return float(special.gammaln(rows + 1).sum() + special.gammaln(columns + 1).sum()
                     - special.gammaln(table.sum() + 1) - special.gammaln(cells + 1).sum())

    seen = log_chance(table)
    total = 0.0
    first_rows = itertools.product(*[range(int(total) + 1) for total in columns])
    for first_row in first_rows:
        second_row = columns - np.array(first_row)
        if sum(first_row) != rows[0] or (second_row < 0).any():
            continue
        cells = np.array([first_row, second_row])
        if log_chance(cells) <= seen + 1e-7:
            total += math.exp(log_chance(cells))
    return total


def test_fisher_s_exact_test_beyond_two_by_two_matches_the_tables_listed_by_hand() -> None:
    table = np.array([[1, 4, 0], [5, 1, 3]])
    columns = _table_as_columns(table.tolist())
    outcome = _outcomes_of("kind", "group", columns)[0]

    assert outcome.test == "fisher_exact"
    # 10,000 tables drawn: a p-value near 0.08 is held to within 0.01.
    assert outcome.p_value == pytest.approx(_exact_p_value_by_enumeration(table), abs=0.01)
    assert "10,000 tables drawn at random with the same row and column totals, seed 7" in (
        outcome.note)


def test_fisher_s_exact_test_gives_r_s_value_for_agresti_s_job_satisfaction_table() -> None:
    # R's fisher.test help page: Agresti (2002, p. 57), job satisfaction by income, p = 0.7827.
    job = [[1, 2, 1, 0], [3, 3, 6, 1], [10, 10, 14, 9], [6, 7, 12, 11]]
    outcome = _outcomes_of("kind", "group", _table_as_columns(job))[0]
    assert outcome.p_value == pytest.approx(0.7827, abs=0.01)


# --- Tests against a standard value, run when the Run file names it -------------------------


def test_one_proportion_is_scipy_s_exact_binomial_test() -> None:
    outcome = suite_tests.one_proportion(COLUMNS["late"], standard=0.4, level=0.95)
    late = COLUMNS["late"].astype(bool).to_numpy()
    library = stats.binomtest(int(late.sum()), len(late), 0.4)
    interval = library.proportion_ci(0.95)

    assert outcome.p_value == pytest.approx(library.pvalue)
    assert outcome.in_units.estimate == pytest.approx(late.mean() - 0.4)
    assert outcome.in_units.interval == pytest.approx((interval.low - 0.4, interval.high - 0.4))


def test_one_variance_is_the_chi_square_on_scipy_s_distribution() -> None:
    staff = COLUMNS["staff"].to_numpy()
    outcome = suite_tests.one_variance(COLUMNS["staff"], standard=1.8, level=0.95)
    statistic = (len(staff) - 1) * staff.var(ddof=1) / 1.8 ** 2
    df = len(staff) - 1

    # NIST 1.3.5.8: T = (N - 1)(s / sigma0)^2 on N - 1 degrees of freedom.
    assert outcome.statistic == pytest.approx(statistic)
    assert outcome.p_value == pytest.approx(2 * min(stats.chi2.cdf(statistic, df),
                                                    stats.chi2.sf(statistic, df)))
    assert outcome.standardized.interval == pytest.approx(
        (math.sqrt(statistic / stats.chi2.ppf(0.975, df)) ,
         math.sqrt(statistic / stats.chi2.ppf(0.025, df))))


# --- Two-way ANOVA, run when named ---------------------------------------------------------


def test_two_way_anova_takes_type_ii_sums_of_squares_and_no_interaction_by_default() -> None:
    # Unbalanced: the sites hold different shares of weekend rows by chance.
    frame = pd.DataFrame({"revenue": COLUMNS["revenue"], "site": COLUMNS["site"],
                          "weekend": COLUMNS["weekend"].astype(str)})
    library = anova_lm(smf.ols("revenue ~ C(site) + C(weekend)", frame).fit(), typ=2)
    outcomes = suite_tests.two_way_anova(COLUMNS["revenue"], COLUMNS["site"],
                                         COLUMNS["weekend"])

    assert [outcome.predictor for outcome in outcomes] == ["site", "weekend"]
    for outcome, term in zip(outcomes, ["C(site)", "C(weekend)"], strict=True):
        assert outcome.statistic == pytest.approx(library.loc[term, "F"])
        assert outcome.p_value == pytest.approx(library.loc[term, "PR(>F)"])
        assert outcome.df == pytest.approx((library.loc[term, "df"],
                                            library.loc["Residual", "df"]))


def test_two_way_anova_tests_the_interaction_only_when_asked() -> None:
    frame = pd.DataFrame({"revenue": COLUMNS["revenue"], "site": COLUMNS["site"],
                          "weekend": COLUMNS["weekend"].astype(str)})
    library = anova_lm(smf.ols("revenue ~ C(site) * C(weekend)", frame).fit(), typ=2)
    outcomes = suite_tests.two_way_anova(COLUMNS["revenue"], COLUMNS["site"],
                                         COLUMNS["weekend"], interaction=True)

    assert [outcome.predictor for outcome in outcomes] == ["site", "weekend",
                                                           "site by weekend"]
    for outcome, term in zip(outcomes, ["C(site)", "C(weekend)", "C(site):C(weekend)"],
                             strict=True):
        assert outcome.statistic == pytest.approx(library.loc[term, "F"])
        assert outcome.p_value == pytest.approx(library.loc[term, "PR(>F)"])


# --- Assumptions: what failed, and which test ran instead ------------------------------------


def test_a_small_group_s_note_names_the_rank_test_to_read_instead() -> None:
    columns = {"revenue": _number(np.r_[RNG.normal(100, 10, 200), RNG.normal(110, 10, 8)],
                                  "revenue"),
               "weekend": _yes_no([False] * 200 + [True] * 8, "weekend")}
    outcome = _outcome(_outcomes_of("revenue", "weekend", columns), "welch_t")

    assert outcome.assumptions[0].held is False
    assert "8 rows" in outcome.assumptions[0].evidence
    assert "so read Mann-Whitney's test, run beside it" in outcome.note
    # The claim carries the note too, so the Report's reader is told which test to read.
    claim = suite_tests.grid_of(columns, {"revenue": ["weekend"]}, seed=7, level=0.95).claims[0]
    assert "so read Mann-Whitney's test, run beside it" in claim.text


def test_spreads_that_differ_are_said_with_brown_forsythe_s_p_value_and_welch_runs() -> None:
    columns = {"revenue": _number(np.r_[RNG.normal(100, 5, 150), RNG.normal(100, 30, 150)],
                                  "revenue"),
               "weekend": _yes_no([False] * 150 + [True] * 150, "weekend")}
    outcome = _outcome(_outcomes_of("revenue", "weekend", columns), "welch_t")
    groups = _groups("revenue", "weekend", columns)
    p_value = stats.levene(*groups, center="median").pvalue

    assert p_value < 0.05
    assert outcome.note.startswith(
        f"Brown-Forsythe's test detected a difference in the groups' spreads "
        f"({p_value_text(p_value)}), so Welch's t-test")
    assert banned_phrases_in(outcome.note, is_effects=False, inside_conditional=False) == []


def test_a_claim_is_greyed_with_its_reason_where_no_test_s_assumptions_hold() -> None:
    columns = {"revenue": _number(np.r_[RNG.normal(100, 10, 100), RNG.normal(105, 10, 100),
                                        [90.0, 130.0, 111.0]], "revenue"),
               "site": _category(["east"] * 100 + ["north"] * 100 + ["south"] * 3, "site")}
    result = suite_tests.grid_of(columns, {"revenue": ["site"]}, seed=7, level=0.95)

    claim = result.claims[0]
    assert claim.greyed_reason is not None
    assert "Welch's ANOVA" in claim.greyed_reason
    assert "Kruskal-Wallis" in claim.greyed_reason
    assert claim.assumptions != {} and not all(claim.assumptions.values())


def test_a_predictor_with_one_level_is_not_tested_and_says_why() -> None:
    columns = {"revenue": COLUMNS["revenue"],
               "site": _category(["east"] * ROWS, "site")}
    result = suite_tests.grid_of(columns, {"revenue": ["site"]}, seed=7, level=0.95)

    assert result.ledger_entries[0].method == "not tested"
    assert "site has fewer than two levels" in result.ledger_entries[0].note
    assert result.claims[0].greyed_reason == result.ledger_entries[0].note


def test_units_seen_more_than_once_are_said_in_the_claim() -> None:
    columns = {**COLUMNS, "unit_id": _category([f"U{number % 50}" for number in range(ROWS)],
                                               "unit_id")}
    result = suite_tests.grid_of(columns, {"revenue": ["weekend"]}, seed=7,
                                 unit_key="unit_id", level=0.95)
    assert "Units appear more than once (up to 6 rows each)" in result.claims[0].text


# --- The grid over every Target and Predictor -------------------------------------------------


PREDICTORS_OF = {"revenue": ["staff", "weekend", "site", "size"],
                 "late": ["staff", "weekend", "site"]}


@pytest.fixture(scope="module")
def grid() -> StepResult:
    """The grid over two Targets and their Predictors, seeded."""
    return suite_tests.grid_of(COLUMNS, PREDICTORS_OF, seed=7, level=0.95)


def test_every_test_run_is_in_the_test_ledger(grid: StepResult) -> None:
    for target, predictors in PREDICTORS_OF.items():
        for predictor in predictors:
            entries = [entry for entry in grid.ledger_entries
                       if entry.target == target and entry.columns == [predictor]]
            tests = [outcome.test for outcome in _outcomes_of(target, predictor)]
            assert sorted({entry.method for entry in entries}) == sorted(tests)
    games_howell = [entry for entry in grid.ledger_entries if entry.method == "games_howell"]
    # One entry for each pair of levels: three sites, and three sizes.
    assert len(games_howell) == 6


def test_each_grid_claim_has_its_own_ledger_row_even_when_predictors_are_reordered() -> None:
    first = suite_tests.grid_of(COLUMNS, {"revenue": ["staff", "weekend", "site"]},
                                seed=7, level=0.95)
    second = suite_tests.grid_of(COLUMNS, {"revenue": ["site", "weekend", "staff"]},
                                 seed=7, level=0.95)
    first_ids = {tuple(claim.citations): claim.ledger_id for claim in first.claims}
    second_ids = {tuple(claim.citations): claim.ledger_id for claim in second.claims}
    assert len(first_ids) == 3
    assert all(first_ids.values())
    assert len(set(first_ids.values())) == 3
    assert first_ids == second_ids


def test_grid_preserves_distinctions_between_predictors_with_edge_hyphens() -> None:
    names = ["staff", "staff-", "-staff", "STAFF"]
    columns = {"revenue": COLUMNS["revenue"]}
    columns.update({name: COLUMNS["staff"].rename(name) for name in names})
    result = suite_tests.grid_of(columns, {"revenue": names}, seed=7, level=0.95)
    ids = {claim.ledger_id.casefold() for claim in result.claims}
    assert len(ids) == len(names)
    assert ids <= {row.artifact_id.casefold() for row in result.ledger_entries}


def test_each_target_s_predictors_are_ranked_by_effect_size_in_business_units(
        grid: StepResult) -> None:
    for target in PREDICTORS_OF:
        ranking = _ranking(grid, target)
        sizes = ranking["estimate"].abs().to_list()
        assert sizes == sorted(sizes, reverse=True)
        assert ranking["rank"].to_list() == list(range(1, len(ranking) + 1))
        assert sorted(ranking["predictor"]) == sorted(PREDICTORS_OF[target])


def _ranking(grid: StepResult, target: str) -> pd.DataFrame:
    """The ranking table of `target` among the grid's Artifacts."""
    named = [artifact for artifact in grid.artifacts
             if artifact.id == f"table:tests-ranked-{target}"]
    assert len(named) == 1
    return named[0].data


def test_benjamini_hochberg_runs_across_a_target_s_predictors_counting_each_pair_once(
        grid: StepResult) -> None:
    for target in PREDICTORS_OF:
        ranking = _ranking(grid, target)
        assert ranking["adjusted p-value"].to_list() == pytest.approx(
            intervals.benjamini_hochberg_adjusted(ranking["p-value"].to_list()))
        adjusted = [entry for entry in grid.ledger_entries
                    if entry.target == target and entry.adjusted_p_value is not None]
        assert len(adjusted) == len(PREDICTORS_OF[target])
        assert {entry.family for entry in grid.ledger_entries} == {"exploratory"}


def test_the_rank_test_beside_welch_s_is_in_the_ranking_with_whether_they_agree(
        grid: StepResult) -> None:
    ranking = _ranking(grid, "revenue").set_index("predictor")
    assert ranking.loc["weekend", "test"] == "welch_t"
    assert ranking.loc["weekend", "rank test"] == "mann_whitney"
    assert ranking.loc["site", "rank test"] == "kruskal_wallis"
    assert ranking["tests agree"].isin([True, False]).all()


def test_tests_that_disagree_are_flagged_in_the_claim() -> None:
    # One group a few far values above the other: the means differ less than the ranks do.
    rng = np.random.default_rng(11)
    low = rng.normal(100.0, 2.0, 60)
    high = rng.normal(101.5, 2.0, 60)
    high[:3] = [10.0, 15.0, 20.0]
    columns = {"revenue": _number(np.r_[low, high], "revenue"),
               "weekend": _yes_no([False] * 60 + [True] * 60, "weekend")}
    result = suite_tests.grid_of(columns, {"revenue": ["weekend"]}, seed=7, level=0.95)
    welch = [entry for entry in result.ledger_entries if entry.method == "welch_t"][0]
    rank = [entry for entry in result.ledger_entries if entry.method == "mann_whitney"][0]

    assert (welch.p_value < 0.05) != (rank.p_value < 0.05)
    assert ("original p-values for Welch's t-test and Mann-Whitney's test"
            in result.claims[0].text)


def _two_groups_at_p_near_three_hundredths() -> dict[str, pd.Series]:
    """Revenue in two groups of 60 whose means differ at Welch's p of about 0.03: below 0.10
    and 0.05, above 0.01."""
    rng = np.random.default_rng(5)
    no, yes = rng.normal(100.0, 4.0, 60), rng.normal(101.6, 4.0, 60) - 0.4
    return {"revenue": _number(np.r_[no, yes], "revenue"),
            "weekend": _yes_no([False] * 60 + [True] * 60, "weekend")}


@pytest.mark.parametrize(("level", "written"), [(0.90, "90% interval"), (0.99, "99% interval")])
def test_an_interval_leaves_out_0_exactly_when_p_is_below_1_less_the_level(
        level: float, written: str) -> None:
    columns = _two_groups_at_p_near_three_hundredths()
    pair = suite_tests.pair_of(columns, "revenue", "weekend")
    welch = _outcome(suite_tests.outcomes_of(pair, seed=7, level=level), "welch_t")
    no, yes = pair.groups
    library = stats.ttest_ind(yes, no, equal_var=False).confidence_interval(level)
    low, high = welch.in_units.interval

    assert 0.01 < welch.p_value < 0.05
    assert (low, high) == pytest.approx((library.low, library.high))
    assert (low > 0 or high < 0) == (welch.p_value < 1 - level)
    claim = suite_tests.grid_of(columns, {"revenue": ["weekend"]}, seed=7,
                                level=level).claims[0]
    assert written in claim.text and "95% interval" not in claim.text


@pytest.mark.parametrize(("level", "disagree"), [(0.90, True), (0.95, True), (0.99, False)])
def test_tests_are_flagged_as_disagreeing_at_the_run_s_level(level: float,
                                                              disagree: bool) -> None:
    # A few far values in the higher group: Welch's p near 0.2, Mann-Whitney's near 0.02.
    rng = np.random.default_rng(11)
    low = rng.normal(100.0, 2.0, 60)
    high = rng.normal(100.8, 2.0, 60)
    high[:3] = [10.0, 15.0, 20.0]
    columns = {"revenue": _number(np.r_[low, high], "revenue"),
               "weekend": _yes_no([False] * 60 + [True] * 60, "weekend")}
    result = suite_tests.grid_of(columns, {"revenue": ["weekend"]}, seed=7, level=level)
    welch = [entry for entry in result.ledger_entries if entry.method == "welch_t"][0]
    rank = [entry for entry in result.ledger_entries if entry.method == "mann_whitney"][0]

    assert ((welch.p_value < 1 - level) != (rank.p_value < 1 - level)) == disagree
    assert ("cutoff and the other is at or above it" in result.claims[0].text) == disagree
    if disagree:
        assert f"below the {intervals.level_text(1 - level)} cutoff" in result.claims[0].text


def test_a_claim_whose_mean_and_rank_tests_part_gives_the_groups_spreads() -> None:
    # One site's orders are far more spread, with a higher mean and the same median: Welch's
    # ANOVA detects a gap, the rank test doesn't, and every group is large enough for its mean.
    harbour, central, north = _evenly_spread_groups([400] * 3, [100.0] * 3, [60.0, 5.0, 6.0])
    harbour = np.where(harbour > 100, 100 + (harbour - 100) * 1.5, harbour)
    columns = {"revenue": _number(np.r_[harbour, central, north], "revenue"),
               "site": _category(["harbour"] * 400 + ["central"] * 400 + ["north"] * 400,
                                 "site")}
    claim = suite_tests.grid_of(columns, {"revenue": ["site"]}, seed=7, level=0.95,
                                units_of={"revenue": "dollars"}).claims[0]
    assert "did not hold" not in " ".join(claim.assumptions)
    assert "cutoff and the other is at or above it" in claim.text
    assert "Brown-Forsythe's test detected a difference in the groups' spreads" in claim.text
    widest, narrowest = (number_text(float(np.std(group, ddof=1)))
                         for group in (harbour, central))
    assert (f"The groups' standard deviations of revenue run from {narrowest} dollars "
            f"(central) to {widest} dollars (harbour).") in claim.text


def test_every_claim_cites_artifacts_the_grid_writes(grid: StepResult) -> None:
    ids = {artifact.id for artifact in grid.artifacts}
    for claim in grid.claims:
        assert claim.citations and set(claim.citations) <= ids
        assert claim.primary is False
    for artifact in grid.artifacts:
        assert ARTIFACT_ID.fullmatch(artifact.id) is not None
        if artifact.kind == "test result":
            json.dumps(artifact.data, allow_nan=False)
    for entry in grid.ledger_entries:
        assert entry.artifact_id in ids


def test_an_outcome_s_artifact_data_is_outcome_data_of_it_with_the_pair_s_notes(
        grid: StepResult) -> None:
    welch = _outcome(_outcomes_of("revenue", "weekend"), "welch_t")
    pair = suite_tests.pair_of(COLUMNS, "revenue", "weekend")
    written = [artifact.data for artifact in grid.artifacts
               if artifact.kind == "test result" and artifact.data.get("predictor") == "weekend"
               and artifact.data.get("test") == "Welch's t-test"]
    data = suite_tests.outcome_data_of(welch, pair.notes)

    assert written == [data]
    assert data["p-value"] == pytest.approx(welch.p_value)
    assert suite_tests.outcome_data_of(welch)["note"] == welch.note.strip()
    json.dumps(data, allow_nan=False)


def test_each_claim_carries_n_its_interval_and_both_effects(
        grid: StepResult) -> None:
    claim = [claim for claim in grid.claims if claim.text.startswith("revenue by weekend")][0]
    welch = _outcome(_outcomes_of("revenue", "weekend"), "welch_t")

    assert claim.n == ROWS
    assert claim.effect_in_units == pytest.approx(welch.in_units.estimate)
    assert claim.interval == pytest.approx(welch.in_units.interval)
    assert claim.effect_standardized == pytest.approx(welch.standardized.estimate)
    assert claim.standardized_measure == "Hedges' g"
    assert claim.guide_entries[:2] == ["guide-welch-t", "guide-mann-whitney"]
    assert claim.ledger_id is not None

    # Every sentence of every claim starts with a capital, a test named with "the" too.
    for each in grid.claims:
        for sentence in each.text.split(". ")[1:]:
            assert sentence[:1] == sentence[:1].upper(), sentence


def test_no_claim_note_or_assumption_holds_banned_wording(
        grid: StepResult) -> None:
    texts = [claim.text for claim in grid.claims]
    texts += [entry.note for entry in grid.ledger_entries]
    for target, predictors in PREDICTORS_OF.items():
        for predictor in predictors:
            for outcome in _outcomes_of(target, predictor):
                texts.append(outcome.note)
                for assumption in outcome.assumptions:
                    texts += [assumption.name, assumption.evidence]
    for text in texts:
        assert banned_phrases_in(text, is_effects=False, inside_conditional=False) == [], text
        assert "in median" not in text


# --- Memory: a Target's Pairs one at a time ---------------------------------------------------

# Rows enough that a Pair's own rows outweigh what a test holds while it runs.
MANY_ROWS = 100_000
MANY_PREDICTORS = 8


def _many_rows_columns() -> dict[str, pd.Series]:
    """A number Target, MANY_PREDICTORS number Predictors and a Unit key of a text level per
    row, on MANY_ROWS rows, as `open_clean_dataset` gives them."""
    rng = np.random.default_rng(64)
    columns = {"value": _number(rng.normal(size=MANY_ROWS), "value"),
               "unit_id": _category([f"U{number:07d}" for number in range(MANY_ROWS)],
                                    "unit_id")}
    for number in range(MANY_PREDICTORS):
        columns[f"p{number}"] = _number(rng.normal(size=MANY_ROWS), f"p{number}")
    return columns


def _grid_peak_mib(columns: dict[str, pd.Series], predictors: list[str]) -> float:
    """The most memory, in MiB, `grid_of` allocates over `predictors` of the Target "value",
    rows paired by the Unit key, at RESAMPLES resamples for speed."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(intervals, "RESAMPLES", 20)
        tracemalloc.start()
        try:
            suite_tests.grid_of(columns, {"value": predictors}, seed=7, unit_key="unit_id",
                                level=0.95)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
    return peak / 2**20


def test_a_target_s_pairs_are_held_one_at_a_time_so_more_predictors_take_no_more_memory(
) -> None:
    # Ticket 64: at a million rows by 40 columns, every Pair held at once, each with its own
    # copy of the Unit key, took explore past 2 GB.
    columns = _many_rows_columns()
    one = _grid_peak_mib(columns, ["p0"])
    every = _grid_peak_mib(columns, [f"p{number}" for number in range(MANY_PREDICTORS)])
    # Before the fix each Pair held at once added about a quarter of `one` (eight took 56 MiB
    # against 20 for one); what the Pairs' results keep adds about a quarter across all eight.
    assert every < 1.5 * one, (one, every)


# --- One way: records, numbers in text and Artifact ids --------------------------------------


def test_every_record_here_is_frozen_and_built_by_name() -> None:
    records = [value for value in vars(suite_tests).values()
               if dataclasses.is_dataclass(value) and value.__module__ == suite_tests.__name__]
    assert records
    for record in records:
        assert record.__dataclass_params__.frozen, record.__name__
        assert all(field.kw_only for field in dataclasses.fields(record)), record.__name__


def test_no_number_here_is_written_by_a_format_spec() -> None:
    # Every number a person reads goes through `text.number_text`.
    tree = ast.parse(Path(suite_tests.__file__).read_text(encoding="utf-8"))
    specs = [f"line {node.lineno}: {ast.unparse(node.value)}" for node in ast.walk(tree)
             if isinstance(node, ast.FormattedValue) and node.format_spec is not None]
    assert specs == []


def test_a_test_s_caption_writes_its_p_value_and_rows_with_the_shared_formatters(
        grid: StepResult) -> None:
    captions = [(artifact.caption, artifact.data) for artifact in grid.artifacts
                if artifact.kind == "test result" and artifact.data.get("p-value") is not None]
    assert captions
    for caption, data in captions:
        assert f"{p_value_text(data['p-value'])}, n = {number_text(data['n'])}" in caption


def test_a_target_s_ranking_table_takes_its_id_from_artifact_id_of() -> None:
    columns = {"order value": _number(REVENUE_VALUES, "order value"),
               "staff": COLUMNS["staff"]}
    tested = suite_tests.grid_of(columns, {"order value": ["staff"]}, seed=5, level=0.95)
    ids = [artifact.id for artifact in tested.artifacts if artifact.kind == "table"]
    assert ids == [artifact_id_of("table:tests-ranked", "order value")]


# --- One-sided tests of a declared hypothesis -------------------------------------------------

# Each test with a one-sided form, the pair it runs on here, and how SciPy or statsmodels names
# each direction. "greater" says the Predictor moves the Target up: the first level the
# comparison names ("weekend yes less no") is the higher, or the slope is above 0.
ONE_SIDED_FORMS = [("welch_t", "revenue", "weekend"), ("mann_whitney", "revenue", "weekend"),
                   ("two_proportions", "late", "weekend"), ("correlation", "revenue", "staff"),
                   ("spearman", "revenue", "staff")]
OPEN_END = {"greater": (0, math.inf), "less": (1, -math.inf)}


def _one_sided_p_value(test: str, target: str, predictor: str, direction: str) -> float:
    """The library's one-sided p-value of `test` on the pair, its `alternative=` set to
    `direction`."""
    if test in ("correlation", "spearman"):
        x, y = COLUMNS[predictor].to_numpy(), COLUMNS[target].to_numpy()
        function = stats.pearsonr if test == "correlation" else stats.spearmanr
        return float(function(x, y, alternative=direction).pvalue)
    no, yes = _groups(target, predictor)
    if test == "welch_t":
        return float(stats.ttest_ind(yes, no, equal_var=False, alternative=direction).pvalue)
    if test == "mann_whitney":
        return float(stats.mannwhitneyu(yes, no, alternative=direction).pvalue)
    named = {"greater": "larger", "less": "smaller"}[direction]
    return float(sm.stats.proportions_ztest([yes.sum(), no.sum()], [len(yes), len(no)],
                                            alternative=named)[1])


def _one_sided_outcomes_of(target: str, predictor: str, direction: str,
                           columns: dict[str, pd.Series] = COLUMNS,
                           unit_key: str | None = None) -> list[suite_tests.Outcome]:
    """Every test the grid runs on one Target and Predictor, seeded, for a hypothesis declared
    in `direction`."""
    pair = suite_tests.pair_of(columns, target, predictor, unit_key=unit_key)
    return suite_tests.outcomes_of(pair, seed=7, level=0.95, direction=direction)


@pytest.mark.parametrize("direction", ["greater", "less"])
@pytest.mark.parametrize(("test", "target", "predictor"), ONE_SIDED_FORMS)
def test_each_one_sided_form_is_the_library_s_alternative(test: str, target: str,
                                                         predictor: str,
                                                         direction: str) -> None:
    outcome = _outcome(_one_sided_outcomes_of(target, predictor, direction), test)
    assert outcome.p_value == pytest.approx(_one_sided_p_value(test, target, predictor,
                                                               direction))


@pytest.mark.parametrize("direction", ["greater", "less"])
@pytest.mark.parametrize(("test", "target", "predictor"),
                         [form for form in ONE_SIDED_FORMS if form[0] != "spearman"])
def test_a_one_sided_effect_s_interval_is_open_on_the_side_not_declared(
        test: str, target: str, predictor: str, direction: str) -> None:
    # A one-sided bound at 95% is the same end of the two-sided interval at 90%: one tail of
    # 5% either way, at the same seed.
    one_sided = _outcome(_one_sided_outcomes_of(target, predictor, direction), test).in_units
    pair = suite_tests.pair_of(COLUMNS, target, predictor)
    two_sided = _outcome(suite_tests.outcomes_of(pair, seed=7, level=0.90), test).in_units
    kept, open_end = OPEN_END[direction]
    expected = [two_sided.interval[kept], open_end]
    if direction == "less":
        expected.reverse()
    assert one_sided.estimate == pytest.approx(two_sided.estimate)
    assert one_sided.interval == pytest.approx(tuple(expected))


@pytest.mark.parametrize("direction", ["greater", "less"])
def test_welch_s_one_sided_bound_is_scipy_s(direction: str) -> None:
    no, yes = _groups("revenue", "weekend")
    outcome = _outcome(_one_sided_outcomes_of("revenue", "weekend", direction), "welch_t")
    interval = stats.ttest_ind(yes, no, equal_var=False,
                               alternative=direction).confidence_interval(0.95)
    assert outcome.in_units.interval == pytest.approx((interval.low, interval.high))


@pytest.mark.parametrize("direction", ["greater", "less"])
def test_the_paired_t_test_s_one_sided_form_is_scipy_s(direction: str) -> None:
    columns = _paired_columns()
    wide = pd.DataFrame(columns).pivot(index="unit_id", columns="when", values="minutes")
    outcome = _outcome(_one_sided_outcomes_of("minutes", "when", direction, columns,
                                              unit_key="unit_id"), "paired_t")
    paired = stats.ttest_rel(wide["after"], wide["before"], alternative=direction)
    interval = paired.confidence_interval(0.95)
    assert outcome.p_value == pytest.approx(paired.pvalue)
    assert outcome.in_units.interval == pytest.approx((interval.low, interval.high))


def test_two_sided_is_the_default_and_changes_nothing() -> None:
    pair = suite_tests.pair_of(COLUMNS, "revenue", "weekend")
    assert (suite_tests.outcomes_of(pair, seed=7, level=0.95, direction="two-sided")
            == suite_tests.outcomes_of(pair, seed=7, level=0.95))


@pytest.mark.parametrize(("target", "predictor"), [("revenue", "site"), ("late", "site"),
                                                   ("rating", "site"), ("channel", "weekend")])
def test_a_test_with_no_one_sided_form_runs_two_sided(target: str, predictor: str) -> None:
    pair = suite_tests.pair_of(COLUMNS, target, predictor)
    declared = suite_tests.outcomes_of(pair, seed=7, level=0.95, direction="greater")
    plain = suite_tests.outcomes_of(pair, seed=7, level=0.95)
    assert ([(outcome.test, outcome.p_value, outcome.in_units, outcome.standardized)
             for outcome in declared]
            == [(outcome.test, outcome.p_value, outcome.in_units, outcome.standardized)
                for outcome in plain])


def _declared_grid(direction: str, columns: dict[str, pd.Series] = COLUMNS,
                   predictor: str = "weekend") -> StepResult:
    """The grid of revenue against one Predictor, in dollars, the hypothesis on it declared in
    `direction`."""
    return suite_tests.grid_of(columns, {"revenue": [predictor]}, seed=7, level=0.95,
                               units_of={"revenue": "dollars"},
                               directions_of={"revenue": {predictor: direction}})


def test_a_declared_greater_writes_its_lower_bound_and_one_sided_p_value() -> None:
    no, yes = _groups("revenue", "weekend")
    welch = stats.ttest_ind(yes, no, equal_var=False, alternative="greater")
    bound = welch.confidence_interval(0.95).low
    tested = _declared_grid("greater")
    (claim,) = tested.claims
    assert bound > 0
    assert f"at least {number_text(bound)} dollars higher" in claim.text
    assert "(95% lower bound, one-sided as declared; n = 300)" in claim.text
    assert claim.interval == pytest.approx((bound, math.inf))
    (entry,) = [entry for entry in tested.ledger_entries if entry.method == "welch_t"]
    assert claim.ledger_id == entry.artifact_id
    assert entry.p_value == pytest.approx(welch.pvalue)
    assert entry.interval == pytest.approx((bound, math.inf))
    # Holm's adjustment across the declared hypotheses reads the ranking's one-sided p-value.
    (ranking,) = [artifact.data for artifact in tested.artifacts if artifact.kind == "table"]
    assert ranking["p-value"].to_list() == pytest.approx([welch.pvalue])


def test_a_declared_less_writes_its_upper_bound() -> None:
    flipped = {**COLUMNS, "weekend": _yes_no(~WEEKEND_VALUES, "weekend")}
    no, yes = _groups("revenue", "weekend", flipped)
    welch = stats.ttest_ind(yes, no, equal_var=False, alternative="less")
    bound = welch.confidence_interval(0.95).high
    tested = _declared_grid("less", flipped)
    (claim,) = tested.claims
    assert bound < 0
    assert f"at least {number_text(-bound)} dollars lower" in claim.text
    assert "(95% upper bound, one-sided as declared; n = 300)" in claim.text
    (entry,) = [entry for entry in tested.ledger_entries if entry.method == "welch_t"]
    assert claim.ledger_id == entry.artifact_id
    assert entry.p_value == pytest.approx(welch.pvalue)
    assert claim.interval == pytest.approx((-math.inf, bound))


def test_an_estimate_the_other_way_from_the_declared_one_is_said_plainly() -> None:
    no, yes = _groups("revenue", "weekend")
    estimate = yes.mean() - no.mean()
    (claim,) = _declared_grid("less").claims
    assert estimate > 0
    assert (f"went the other way from the one declared: {number_text(estimate)} dollars "
            "higher") in claim.text


def test_a_declared_direction_on_a_test_with_no_one_sided_form_warns_it_is_two_sided() -> None:
    declared = _declared_grid("greater", predictor="site")
    plain = suite_tests.grid_of(COLUMNS, {"revenue": ["site"]}, seed=7, level=0.95,
                                units_of={"revenue": "dollars"})
    (claim,) = declared.claims
    assert "tested two-sided" in claim.text
    assert ([entry.p_value for entry in declared.ledger_entries]
            == [entry.p_value for entry in plain.ledger_entries])


def test_a_one_sided_test_s_ledger_entry_names_its_direction() -> None:
    entries = [entry for entry in _declared_grid("greater").ledger_entries
               if entry.method in ("welch_t", "mann_whitney")]
    assert len(entries) == 2
    for entry in entries:
        assert "one-sided" in entry.note and "greater" in entry.note, entry.note


def test_the_one_and_two_sided_tests_entry_says_only_a_declared_hypothesis_is_one_sided(
        ) -> None:
    text = (ROOT / "docs/guide/one-and-two-sided-tests.md").read_text(encoding="utf-8")
    for words in ("one-sided", "two-sided", "declared hypothes", "direction"):
        assert words in text, words
