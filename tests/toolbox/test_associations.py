"""The association matrix, `eda_helper/associations.py`: each measure held to SciPy, to
statsmodels or to a value worked by hand, each cell labelled with its measure, and each
interval made the way its Statistics guide entry says."""

from __future__ import annotations

import dataclasses
import math

import numpy as np
import pandas as pd
import pytest
import statsmodels.formula.api as smf
from scipy import stats

from eda_helper import associations, effect_sizes, intervals
from eda_helper.refusals import Refused

RNG = np.random.default_rng(13)
ROWS = 400
SPEND = pd.Series(RNG.normal(100.0, 15.0, ROWS), name="spend")
VISITS = pd.Series(0.04 * SPEND + RNG.normal(0.0, 1.0, ROWS), name="visits")
SITE = pd.Series(pd.Categorical(RNG.choice(["north", "south", "east"], ROWS)), name="site")
RETURNED = pd.Series(pd.Categorical(RNG.random(ROWS) < 0.3, categories=[False, True]),
                     name="returned")
SIZE = pd.Series(pd.Categorical(RNG.choice(["small", "medium", "large"], ROWS),
                                categories=["small", "medium", "large"], ordered=True),
                 name="size")


def _table_as_columns(table: list[list[int]]) -> tuple[pd.Series, pd.Series]:
    """Two category columns whose cross-table is `table`, rows by columns."""
    rows = []
    columns = []
    for row, counts in enumerate(table):
        for column, count in enumerate(counts):
            rows += [f"r{row}"] * count
            columns += [f"c{column}"] * count
    return (pd.Series(pd.Categorical(rows), name="first"),
            pd.Series(pd.Categorical(columns), name="second"))


def test_pearson_s_r_and_its_interval_are_scipy_s() -> None:
    association = associations.pearson(SPEND, VISITS, level=0.95)
    scipy_result = stats.pearsonr(SPEND, VISITS)
    interval = scipy_result.confidence_interval(0.95)
    assert association.measure == "Pearson r"
    assert association.estimate == pytest.approx(scipy_result.statistic)
    assert association.interval == pytest.approx((interval.low, interval.high))
    assert association.interval_method == "Fisher's z"
    assert (association.first, association.second, association.n) == ("spend", "visits", 400)


def test_spearman_s_rho_is_scipy_s_with_fieller_s_interval() -> None:
    association = associations.spearman(SPEND, VISITS, level=0.95)
    rho = stats.spearmanr(SPEND, VISITS).statistic
    # Fieller, Hartley and Pearson (1957): Fisher's z of rho has a variance of about
    # 1.06 / (n - 3).
    margin = 1.959964 * math.sqrt(1.06 / (400 - 3))
    assert association.measure == "Spearman rho"
    assert association.estimate == pytest.approx(rho)
    assert association.interval == pytest.approx(
        (math.tanh(math.atanh(rho) - margin), math.tanh(math.atanh(rho) + margin)))
    assert association.interval_method == "Fisher's z, variance 1.06 / (n - 3)"


def test_the_point_biserial_r_is_scipy_s() -> None:
    association = associations.point_biserial(RETURNED, SPEND, level=0.95)
    flags = RETURNED.cat.codes.to_numpy()
    expected = stats.pointbiserialr(flags, SPEND)
    interval = stats.pearsonr(flags, SPEND).confidence_interval(0.95)
    assert association.measure == "point-biserial r"
    assert association.estimate == pytest.approx(expected.statistic)
    assert association.interval == pytest.approx((interval.low, interval.high))


def test_the_correlation_ratio_is_the_root_of_the_anova_s_share_corrected_for_chance() -> None:
    # Hays' omega squared from the one-way ANOVA: (SS between - (k - 1) MS within) /
    # (SS total + MS within), the share eta squared gives less what chance alone puts between
    # the levels, as Cramér's V takes out Bergsma's correction.
    lifted = SPEND + SITE.map({"north": 0.0, "south": 6.0, "east": 12.0}).astype(float)
    lifted.name = "spend"
    association = associations.correlation_ratio(SITE, lifted, seed=3, level=0.95)
    frame = pd.DataFrame({"spend": lifted, "site": SITE.astype(str)})
    fit = smf.ols("spend ~ C(site)", data=frame).fit()
    between, within = fit.ess, fit.ssr
    omega_squared = (between - 2 * fit.mse_resid) / (between + within + fit.mse_resid)
    assert association.measure == "correlation ratio eta, bias-corrected"
    assert association.estimate == pytest.approx(math.sqrt(omega_squared))
    groups = [lifted[SITE == level].to_numpy() for level in SITE.cat.categories]
    share = effect_sizes.omega_squared(groups, seed=3, level=0.95)
    assert association.interval == pytest.approx(
        (math.sqrt(share.interval[0]), math.sqrt(share.interval[1])))
    assert association.interval_method == share.interval_method


def test_the_correlation_ratio_can_skip_the_bootstrap_and_keep_the_estimate(
        monkeypatch: pytest.MonkeyPatch) -> None:
    site = pd.Series(pd.Categorical(["north"] * 4 + ["south"] * 4 + ["east"]), name="site")
    spend = pd.Series([1.0, 2.0, 3.0, 20.0, 5.0, 6.0, 7.0, 30.0, 10.0], name="spend")
    with_interval = associations.correlation_ratio(site, spend, seed=3, level=0.95)
    assert with_interval.interval_method.startswith("percentile bootstrap")
    assert all(math.isfinite(bound) for bound in with_interval.interval)

    monkeypatch.setattr(effect_sizes, "bootstrap_replicates",
                        lambda *_: pytest.fail("An estimate alone needs no bootstrap"))
    estimate_only = associations.correlation_ratio(site, spend, seed=3, level=None)
    assert all(math.isnan(bound) for bound in estimate_only.interval)
    assert estimate_only.interval_method == ""
    assert dataclasses.replace(estimate_only, interval=with_interval.interval,
                               interval_method=with_interval.interval_method) == with_interval


def test_a_category_of_many_small_levels_and_no_real_link_gives_eta_near_0_in_its_interval(
        ) -> None:
    # 60 levels of 12 rows, the number the same normal in each: chance alone gave the
    # uncorrected eta 0.25, an interval above it (0.32 to 0.43), and a rank among the
    # strongest pairs. Corrected, it is 0, inside its interval.
    rng = np.random.default_rng(41)
    level = pd.Series(pd.Categorical(np.repeat([f"s{number}" for number in range(60)], 12)),
                      name="supplier")
    number = pd.Series(rng.normal(50.0, 8.0, 720), name="minutes")
    association = associations.correlation_ratio(level, number, seed=41, level=0.95)
    low, high = association.interval
    assert association.estimate < 0.1
    assert low <= association.estimate <= high


def test_cramer_s_v_takes_bergsma_s_correction_worked_by_hand() -> None:
    # 100 rows: expected counts 20, 20, 10 in each row, so chi-squared is 4 x 10^2 / 20 = 20
    # and phi squared 0.2. Bergsma's correction: 0.2 - (2 x 1) / 99 = 0.179798; the rows
    # count as 2 - 1 / 99 = 1.989899 and the columns as 3 - 4 / 99 = 2.959596, so
    # V = sqrt(0.179798 / 0.989899) = 0.426184. Uncorrected it would be sqrt(0.2) = 0.4472.
    first, second = _table_as_columns([[30, 10, 10], [10, 30, 10]])
    association = associations.cramers_v(first, second, seed=1, level=0.95)
    assert association.measure == "Cramér's V, bias-corrected"
    assert association.estimate == pytest.approx(0.426184, abs=1e-6)
    assert association.n == 100


def test_cramer_s_v_is_one_for_a_perfect_table_even_corrected() -> None:
    first, second = _table_as_columns([[50, 0], [0, 50]])
    assert associations.cramers_v(first, second, seed=1,
                                  level=0.95).estimate == pytest.approx(1.0)


@pytest.mark.parametrize("counts", [(7, 5, 3), (351, 339, 210), (33, 31, 37, 25), (40, 60)],
                         ids=str)
def test_a_perfect_cramer_s_v_is_no_more_than_1_and_inside_its_interval(counts: tuple[int, ...]
                                                                       ) -> None:
    """Rounding put V a hair above 1, and outside its own interval of 1 to 1."""
    first, second = _table_as_columns(np.diag(counts).tolist())
    association = associations.cramers_v(first, second, seed=1, level=0.95)
    low, high = association.interval
    assert association.estimate == pytest.approx(1.0) and associations.is_perfect(
        association.estimate)
    assert 0 <= low <= association.estimate <= high <= 1


@pytest.mark.parametrize("slope", [3.3, -0.1])
def test_a_perfect_correlation_is_within_its_range_and_its_interval(slope: float) -> None:
    x = pd.Series(np.random.default_rng(3).normal(size=700), name="x")
    y = pd.Series(slope * x + 1.7, name="y")
    late = pd.Series(pd.Categorical(x > 0, categories=[False, True]), name="late")
    paid = pd.Series(np.where(x > 0, slope, 0.7), name="paid")
    for association in (associations.pearson(x, y, 0.95), associations.spearman(x, y, 0.95),
                        associations.point_biserial(late, paid, 0.95)):
        low, high = association.interval
        assert associations.is_perfect(association.estimate)
        assert -1 <= low <= association.estimate <= high <= 1


@pytest.mark.parametrize(("estimate", "interval", "said"), [
    (0.7, (0.5, 0.8), "It is strong"), (-0.7, (-0.8, -0.5), "It is strong"),
    (0.7, (0.49, 0.8), "isn't shown to be strong"),
    (-0.45, (-0.6, -0.3), "isn't shown to be strong"),
    (0.16, (0.0, 0.23), "though weak"), (-0.1, (-0.29, 0.1), "though weak"),
    (0.2, (float("nan"), float("nan")), "how strong it is isn't known"),
    (1.0, (1.0, 1.0), "one column is made from the other"),
])
def test_a_pair_is_strong_only_where_its_whole_interval_is(
        estimate: float, interval: tuple[float, float], said: str) -> None:
    sentence = associations.strength_sentence_of(estimate, *interval)
    assert said in sentence
    assert ("It is strong" in sentence) == (said in ("It is strong",
                                                     "one column is made from the other"))
    reaches_0 = interval[0] <= 0 <= interval[1]
    assert ("reaches 0" in sentence) == reaches_0


def test_the_correction_takes_out_what_chance_alone_puts_in_cramer_s_v() -> None:
    rng = np.random.default_rng(4)
    first = pd.Series(pd.Categorical(rng.choice(list("abcdef"), 300)), name="first")
    second = pd.Series(pd.Categorical(rng.choice(list("uvwxyz"), 300)), name="second")
    corrected = associations.cramers_v(first, second, seed=1, level=0.95).estimate
    table = pd.crosstab(first, second).to_numpy()
    uncorrected = stats.contingency.association(table, method="cramer")
    assert corrected < 0.5 * uncorrected


def test_cramer_s_v_s_interval_is_a_seeded_bootstrap_of_the_table() -> None:
    first, second = _table_as_columns([[30, 10, 10], [10, 30, 10]])
    association = associations.cramers_v(first, second, seed=7, level=0.95)
    again = associations.cramers_v(first, second, seed=7, level=0.95)
    assert association.interval == again.interval
    assert association.interval[0] < association.estimate < association.interval[1]
    assert association.interval_method == (
        "percentile bootstrap of the table, centred on the estimate, 2,000 resamples, seed 7, "
        "since no analytic interval exists")


def test_a_category_of_many_small_levels_gives_cramer_s_v_an_interval_holding_it() -> None:
    # 120 levels against 3, unrelated, 2,400 rows. Each resampled table puts chance's
    # association in a second time, so the plain percentile interval sat wholly above the
    # estimate (0.05 beside 0.19 to 0.25). Centred in V squared, where chance's share adds,
    # it holds the estimate and reaches the 0 the columns truly share.
    rng = np.random.default_rng(5)
    many = pd.Series(pd.Categorical(rng.integers(0, 120, 2400)), name="many")
    three = pd.Series(pd.Categorical(rng.integers(0, 3, 2400)), name="three")
    association = associations.cramers_v(many, three, seed=5, level=0.95)
    low, high = association.interval
    assert low == 0.0 and association.estimate <= high < 0.2


def test_cramer_s_v_s_interval_is_the_root_of_its_square_s_centred_interval() -> None:
    first, second = _table_as_columns([[30, 10, 10], [10, 30, 10]])
    table = pd.crosstab(first, second).to_numpy()
    estimate = associations.cramers_v(first, second, seed=7, level=0.95).estimate
    rng = np.random.default_rng(7)
    replicates = np.array([
        associations.cramers_v(*_table_as_columns(
            rng.multinomial(100, table.ravel() / 100).reshape(table.shape).tolist()),
            seed=0, level=None).estimate
        for _ in range(2000)])
    low, high = intervals.centred_interval_of(replicates ** 2, estimate ** 2, 0.95)
    assert associations.cramers_v(first, second, seed=7, level=0.95).interval == (
        pytest.approx((math.sqrt(max(low, 0.0)), math.sqrt(min(high, 1.0)))))


def test_cramer_s_v_s_bootstrap_covers_the_truth_about_95_in_100() -> None:
    # Two columns drawn from a table of known shares; the share-level V (Cramér's V of the
    # shares themselves, which needs no correction) is the truth each interval aims at.
    shares = np.array([[0.2, 0.1, 0.1], [0.1, 0.3, 0.2]])
    expected = np.outer(shares.sum(axis=1), shares.sum(axis=0))
    truth = math.sqrt(((shares - expected) ** 2 / expected).sum() / 1)
    rng = np.random.default_rng(11)
    covered = 0
    for trial in range(100):
        counts = rng.multinomial(300, shares.ravel()).reshape(2, 3)
        first, second = _table_as_columns(counts.tolist())
        low, high = associations.cramers_v(first, second, seed=trial, level=0.95).interval
        covered += low <= truth <= high
    assert 88 <= covered <= 100


def test_missing_values_leave_out_only_the_rows_a_pair_lacks() -> None:
    spend = SPEND.copy()
    spend.iloc[:10] = np.nan
    association = associations.pearson(spend, VISITS, level=0.95)
    assert association.n == 390
    expected = stats.pearsonr(spend.iloc[10:], VISITS.iloc[10:]).statistic
    assert association.estimate == pytest.approx(expected)
    site = SITE.copy()
    site.iloc[:5] = np.nan
    assert associations.correlation_ratio(site, SPEND, seed=1, level=0.95).n == 395


def test_a_column_with_one_value_has_no_measure_and_says_why() -> None:
    flat = pd.Series(np.full(ROWS, 3.0), name="flat")
    association = associations.pearson(flat, SPEND, level=0.95)
    assert math.isnan(association.estimate)
    assert all(math.isnan(bound) for bound in association.interval)
    assert association.note == "flat holds only one value in the rows both columns have."


def test_the_matrix_labels_each_cell_with_the_measure_its_types_call_for() -> None:
    columns = {"spend": SPEND, "visits": VISITS, "site": SITE, "returned": RETURNED,
               "size": SIZE}
    matrix = associations.association_matrix(columns, seed=5, level=0.95)
    measures = {(row.first, row.second): [] for row in matrix.itertuples()}
    for row in matrix.itertuples():
        measures[(row.first, row.second)].append(row.measure)
    assert measures == {
        ("spend", "visits"): ["Pearson r", "Spearman rho"],
        ("spend", "site"): ["correlation ratio eta, bias-corrected"],
        ("spend", "returned"): ["point-biserial r"],
        ("spend", "size"): ["Spearman rho"],
        ("visits", "site"): ["correlation ratio eta, bias-corrected"],
        ("visits", "returned"): ["point-biserial r"],
        ("visits", "size"): ["Spearman rho"],
        ("site", "returned"): ["Cramér's V, bias-corrected"],
        ("site", "size"): ["Cramér's V, bias-corrected"],
        ("returned", "size"): ["Spearman rho"],
    }
    assert list(matrix.columns) == ["first", "second", "measure", "estimate", "low", "high",
                                    "interval method", "n", "note"]


def test_the_matrix_s_cells_are_the_measures_own_answers() -> None:
    matrix = associations.association_matrix({"site": SITE, "spend": SPEND}, seed=5, level=0.95)
    row = matrix.iloc[0]
    alone = associations.correlation_ratio(SITE, SPEND, seed=5, level=0.95)
    assert (row["first"], row["second"]) == ("site", "spend")
    assert row["estimate"] == pytest.approx(alone.estimate)
    assert (row["low"], row["high"]) == pytest.approx(alone.interval)


def test_an_integer_column_counts_as_a_number() -> None:
    counts = pd.Series(np.arange(ROWS) % 7, name="items")
    assert associations.kind_of(counts) == "number"
    assert associations.pearson(counts, SPEND, level=0.95).estimate == pytest.approx(
        stats.pearsonr(counts, SPEND).statistic)


def test_a_date_column_is_refused_with_what_to_use_instead() -> None:
    dates = pd.Series(pd.date_range("2025-01-01", periods=ROWS, freq="D"), name="ordered_on")
    with pytest.raises(Refused, match="ordered_on is a date"):
        associations.association_matrix({"spend": SPEND, "ordered_on": dates}, seed=1,
                                        level=0.95)


def test_every_record_here_is_frozen_and_built_by_name() -> None:
    records = [value for value in vars(associations).values()
               if isinstance(value, type) and dataclasses.is_dataclass(value)
               and value.__module__ == associations.__name__]
    loose = [record.__name__ for record in records
             if not record.__dataclass_params__.frozen
             or not all(field.kw_only for field in dataclasses.fields(record))]
    assert records
    assert loose == []


@pytest.mark.parametrize("level", [0.90, 0.99])
def test_each_interval_is_scipy_s_or_the_worked_one_at_the_level(level: float) -> None:
    pearson = associations.pearson(SPEND, VISITS, level=level)
    interval = stats.pearsonr(SPEND, VISITS).confidence_interval(level)
    assert pearson.interval == pytest.approx((interval.low, interval.high))
    spearman = associations.spearman(SPEND, VISITS, level=level)
    rho = stats.spearmanr(SPEND, VISITS).statistic
    margin = stats.norm.ppf((1 + level) / 2) * math.sqrt(1.06 / (400 - 3))
    assert spearman.interval == pytest.approx(
        (math.tanh(math.atanh(rho) - margin), math.tanh(math.atanh(rho) + margin)))


def test_cramer_s_v_at_99_percent_draws_5000_tables_and_widens() -> None:
    first, second = _table_as_columns([[30, 10, 10], [10, 30, 10]])
    narrow = associations.cramers_v(first, second, seed=1, level=0.90)
    wide = associations.cramers_v(first, second, seed=1, level=0.99)
    assert "5,000 resamples" in wide.interval_method
    assert wide.interval[0] < narrow.interval[0] < narrow.interval[1] < wide.interval[1]
