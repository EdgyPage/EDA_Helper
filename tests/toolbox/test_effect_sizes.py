"""The effect sizes the libraries lack, `eda_helper/effect_sizes.py`: each held to a worked
value from its source, or to the library that gives it, and each interval to the method its
entry in the Statistics guide names."""

from __future__ import annotations

import dataclasses
import tracemalloc
from collections.abc import Callable

import numpy as np
import pytest
import scaling
from scipy import stats
from scipy.stats import contingency
from statsmodels.stats.proportion import confint_proportions_2indep

from eda_helper import effect_sizes, intervals
from eda_helper.refusals import Refused


def _with_mean_and_sd(mean: float, sd: float, size: int, seed: int) -> np.ndarray:
    """`size` values drawn near-normal, then moved to exactly `mean` and sample SD `sd`."""
    drawn = np.random.default_rng(seed).normal(0.0, 1.0, size)
    return mean + sd * (drawn - drawn.mean()) / drawn.std(ddof=1)


# Borenstein, Hedges, Higgins and Rothstein (2009), Introduction to Meta-Analysis, ch. 4: a
# treated group of 50 with mean 103 and SD 5.5 against a control group of 50 with mean 100 and
# SD 4.5.
TREATED = _with_mean_and_sd(103.0, 5.5, 50, seed=1)
CONTROL = _with_mean_and_sd(100.0, 4.5, 50, seed=2)


def test_the_difference_in_means_takes_welch_s_interval_from_scipy() -> None:
    effect = effect_sizes.mean_difference(TREATED, CONTROL, seed=1, level=0.95)
    welch = stats.ttest_ind(TREATED, CONTROL, equal_var=False).confidence_interval(0.95)
    assert effect.estimate == pytest.approx(3.0)
    assert effect.interval == pytest.approx((welch.low, welch.high))
    assert effect.interval_method == "Welch's t interval"
    assert effect.standardized is False and effect.n == 100


def test_a_small_group_takes_the_bootstrap_interval_and_says_so() -> None:
    small = _with_mean_and_sd(10.0, 2.0, 12, seed=3)
    effect = effect_sizes.mean_difference(small, CONTROL, seed=4, level=0.95)
    assert effect.interval_method == (
        "percentile bootstrap, 2,000 resamples, seed 4, since a group is under 30 rows or too "
        "skewed for its size (Cochran's rule)")
    assert effect.interval[0] < effect.estimate < effect.interval[1]


def test_a_group_skewed_for_its_size_takes_the_bootstrap_interval() -> None:
    # Cochran (1977, section 2.15): the normal approximation to a mean wants more than
    # 25 times the squared skew in rows. Lognormal with sigma 1.5 has skew far past 2, so 100
    # rows are too few.
    skewed = np.random.default_rng(5).lognormal(0.0, 1.5, 100)
    assert 100 <= 25 * stats.skew(skewed) ** 2
    effect = effect_sizes.mean_difference(skewed, CONTROL, seed=6, level=0.95)
    assert effect.interval_method.startswith("percentile bootstrap")


def test_cohen_s_d_and_its_interval_match_borenstein_s_worked_example() -> None:
    effect = effect_sizes.cohens_d(TREATED, CONTROL, seed=1, level=0.95)
    standard_error = 0.2044
    assert effect.estimate == pytest.approx(0.5970, abs=1e-4)
    assert effect.interval == pytest.approx(
        (0.5970 - 1.96 * standard_error, 0.5970 + 1.96 * standard_error), abs=2e-4)
    assert effect.measure == "Cohen's d" and effect.standardized is True


def test_hedges_g_and_its_interval_match_borenstein_s_worked_example() -> None:
    effect = effect_sizes.hedges_g(TREATED, CONTROL, seed=1, level=0.95)
    standard_error = 0.2028
    assert effect.estimate == pytest.approx(0.5924, abs=1e-4)
    assert effect.interval == pytest.approx(
        (0.5924 - 1.96 * standard_error, 0.5924 + 1.96 * standard_error), abs=2e-4)
    assert effect.measure == "Hedges' g"


def test_two_groups_with_no_spread_at_all_are_refused() -> None:
    with pytest.raises(Refused, match="no spread within"):
        effect_sizes.cohens_d(np.full(40, 2.0), np.full(40, 3.0), seed=1, level=0.95)


def test_a_group_of_one_value_is_refused() -> None:
    with pytest.raises(Refused, match="at least 2 values"):
        effect_sizes.mean_difference(np.array([1.0]), CONTROL, seed=1, level=0.95)


# Three groups worked by hand: group means 2, 5 and 8 about a grand mean of 5, so the sum of
# squares between groups is 3 * (9 + 0 + 9) = 54 and within is 3 * 2 = 6.
THREE_GROUPS = [np.array([1.0, 2.0, 3.0]), np.array([4.0, 5.0, 6.0]),
                np.array([7.0, 8.0, 9.0])]


def test_omega_squared_takes_hays_correction() -> None:
    # (54 - 2 * 1) / (60 + 1), with 6 / 6 = 1 the mean square within groups.
    assert effect_sizes.omega_squared(THREE_GROUPS, seed=1,
                                      level=0.95).estimate == pytest.approx(52 / 61)


def test_omega_squared_is_0_where_the_groups_differ_less_than_chance_would_make_them() -> None:
    same_means = [np.array([1.0, 2.0, 3.0]), np.array([1.0, 2.0, 3.0]),
                  np.array([3.0, 1.0, 2.0])]
    assert effect_sizes.omega_squared(same_means, seed=1, level=0.95).estimate == 0.0


def _three_normal_groups(size: int, seed: int) -> list[np.ndarray]:
    """Three groups of `size` with means 0, 0.5 and 1 and SD 1: 1/7 of the variance lies
    between groups, the population's share both eta squared and omega squared estimate."""
    rng = np.random.default_rng(seed)
    return [rng.normal(mean, 1.0, size) for mean in (0.0, 0.5, 1.0)]


def test_omega_squared_agrees_with_statsmodels_anova_table() -> None:
    import pandas as pd
    from statsmodels.formula.api import ols
    from statsmodels.stats.anova import anova_lm

    groups = _three_normal_groups(60, seed=3)
    frame = pd.DataFrame({"y": np.concatenate(groups), "g": np.repeat(["a", "b", "c"], 60)})
    table = anova_lm(ols("y ~ C(g)", data=frame).fit())
    between, within = table["sum_sq"]
    mean_square_within = table["mean_sq"].iloc[1]
    effect = effect_sizes.omega_squared(groups, seed=1, level=0.95)
    assert effect.estimate == pytest.approx((between - 2 * mean_square_within)
                                            / (between + within + mean_square_within))
    assert effect.interval_method == "noncentral F (Steiger 2004)"


def test_the_noncentral_f_interval_covers_the_population_share_about_95_times_in_100() -> None:
    found = [effect_sizes.omega_squared(_three_normal_groups(40, seed), seed=1,
                                        level=0.95).interval
             for seed in range(200)]
    held = [low <= 1 / 7 <= high for low, high in found]
    assert 0.91 <= sum(held) / len(held) <= 0.99


def test_groups_no_further_apart_than_chance_give_an_interval_from_zero() -> None:
    # Steiger (2004): when the F-test's p-value is above 0.025, no noncentrality is ruled out
    # at the low end, so the interval starts at 0.
    rng = np.random.default_rng(9)
    same = [rng.normal(5.0, 1.0, 40) for _ in range(3)]
    assert stats.f_oneway(*same).pvalue > 0.025
    effect = effect_sizes.omega_squared(same, seed=1, level=0.95)
    assert effect.interval[0] == 0.0 and effect.estimate < effect.interval[1] < 0.2


def _centred_share_interval(groups: list[np.ndarray],
                            statistic: Callable[[list[np.ndarray]], float], seed: int,
                            level: float) -> tuple[float, float]:
    """A share's bootstrap interval as the Toolbox makes it, from the plain resamples: their
    percentile interval moved by their mean less the estimate, kept within 0 to 1."""
    replicates = intervals.bootstrap_replicates(groups, statistic, seed, level)
    low, high = intervals.percentile_interval_of(replicates, level)
    bias = replicates.mean() - statistic(groups)
    return (max(low - bias, 0.0), min(high - bias, 1.0))


def _many_small_groups_of_one_spread() -> list[np.ndarray]:
    """60 groups of 12 rows drawn from one normal: no real difference between them, but chance
    alone puts spread between 60 small groups' means."""
    rng = np.random.default_rng(41)
    return [rng.normal(50.0, 8.0, 12) for _ in range(60)]


@pytest.mark.parametrize("measure", [effect_sizes.omega_squared, effect_sizes.epsilon_squared])
def test_a_share_s_bootstrap_interval_is_centred_on_its_estimate(
        measure: Callable[..., effect_sizes.Effect]) -> None:
    # Resampling small groups puts chance's spread between their means a second time, so the
    # plain percentile interval sat wholly above the estimate (epsilon squared 0.062 beside
    # 0.102 to 0.180). Centred, it runs either side of the estimate and stays a share.
    effect = measure(_many_small_groups_of_one_spread(), seed=41, level=0.95)
    low, high = effect.interval
    assert 0 <= low <= effect.estimate <= high <= 1
    assert effect.interval_method.startswith(
        "percentile bootstrap centred on the estimate, 2,000 resamples, seed 41")


def _corrected_epsilon_squared(groups: list[np.ndarray]) -> float:
    """Kruskal-Wallis H less its chance value k - 1, over n - k, set to 0 below 0: Kelley's
    epsilon squared of the ranks (Tomczak and Tomczak 2014's eta squared H), from SciPy's H."""
    k, n = len(groups), sum(map(len, groups))
    return max((stats.kruskal(*groups).statistic - (k - 1)) / (n - k), 0.0)


def test_epsilon_squared_is_kruskal_wallis_h_less_its_chance_value_over_n_less_k() -> None:
    # Tomczak and Tomczak (2014): (H - k + 1) / (n - k), the ranks' share between the groups
    # less what chance alone puts there. Worked by hand: ranks 1-3 against 4-6 give
    # H = 12 / 42 * (36 + 225) / 3 - 21 = 27 / 7, so (27 / 7 - 1) / (6 - 2) = 5 / 7.
    effect = effect_sizes.epsilon_squared(
        [np.array([1.0, 2.0, 3.0]), np.array([4.0, 5.0, 6.0])], seed=1, level=0.95)
    assert effect.estimate == pytest.approx(5 / 7)
    assert effect.measure == "epsilon squared (Kruskal-Wallis), bias-corrected"
    assert effect.interval_method.endswith("since no analytic interval exists")


def test_epsilon_squared_s_bootstrap_interval_holds_its_estimate() -> None:
    groups = _three_normal_groups(50, seed=4)
    effect = effect_sizes.epsilon_squared(groups, seed=2, level=0.95)
    h = stats.kruskal(*groups).statistic
    assert effect.estimate == pytest.approx((h - 2) / 147)
    assert effect.interval[0] < effect.estimate < effect.interval[1]


def test_groups_differing_by_chance_alone_give_an_epsilon_squared_interval_from_zero() -> None:
    # Uncorrected, 60 groups of 12 from one normal read about (k - 1) / (n - 1) = 0.08 and
    # the interval left out 0. Corrected, chance's share is taken out and 0 stays in.
    groups = _many_small_groups_of_one_spread()
    effect = effect_sizes.epsilon_squared(groups, seed=41, level=0.95)
    assert effect.estimate == pytest.approx(_corrected_epsilon_squared(groups))
    assert effect.estimate < 0.02
    assert effect.interval[0] == 0.0


@pytest.mark.parametrize("rounded", [False, True])
def test_epsilon_squared_reuses_the_value_order_across_seeded_resamples(
        rounded: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    groups = _three_normal_groups(29, seed=9)
    groups[0] = groups[0][:-4]
    if rounded:
        groups = [np.round(group, 0) for group in groups]
    expected = _centred_share_interval(groups, _corrected_epsilon_squared, 12, 0.95)
    kruskal = stats.kruskal
    calls = []

    def run_kruskal(*values: np.ndarray) -> object:
        calls.append(len(values))
        return kruskal(*values)

    monkeypatch.setattr(stats, "kruskal", run_kruskal)
    outcome = effect_sizes.epsilon_squared(groups, seed=12, level=0.95)
    np.testing.assert_allclose(outcome.interval, expected, rtol=1e-11, atol=1e-13)
    assert calls == [len(groups)]

def test_epsilon_squared_s_tied_resamples_match_scipy_s_to_the_last_bit() -> None:
    # Every value tied: the resamples' own arithmetic must match SciPy's exactly, or a limit
    # near zero lands on the other side of it.
    groups = [np.repeat([0.0, 1.0], 10), np.repeat([0.0, 1.0], 10)]
    result = effect_sizes.epsilon_squared(groups, seed=12, level=0.95)
    np.testing.assert_array_equal(result.interval, _centred_share_interval(
        groups, _corrected_epsilon_squared, 12, 0.95))


def test_epsilon_squared_interval_is_undefined_if_a_large_draw_is_all_tied(
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(intervals, "resamples_of", lambda _level: 12)
    groups = [np.zeros(150_000), np.zeros(266_134)]
    groups[1][-1] = 1.0
    result = effect_sizes.epsilon_squared(groups, seed=12, level=0.95)
    assert np.isnan(result.interval).all()


@pytest.mark.parametrize("offset", [0, 2**60])
def test_epsilon_squared_bootstrap_accepts_numeric_objects(offset: int) -> None:
    values = ([1, 2, 3], [3, 4, 5])
    groups = [np.array([offset + value for value in group], dtype=object) for group in values]
    numeric = [np.array(group, dtype=float) for group in values]
    result = effect_sizes.epsilon_squared(groups, seed=12, level=0.95)
    expected = effect_sizes.epsilon_squared(numeric, seed=12, level=0.95)
    assert result.estimate == expected.estimate
    np.testing.assert_array_equal(result.interval, expected.interval)


def test_epsilon_squared_keeps_missing_numeric_objects_in_their_groups() -> None:
    numeric = [np.array([1., np.nan, 3.]), np.array([3., 4., 5.])]
    groups = [group.astype(object) for group in numeric]
    expected = effect_sizes.epsilon_squared(numeric, seed=12, level=0.95)
    result = effect_sizes.epsilon_squared(groups, seed=12, level=0.95)
    assert np.isnan(result.estimate)
    np.testing.assert_array_equal(result.interval, expected.interval)


@pytest.mark.scaling
@pytest.mark.slow
def test_epsilon_squared_scales_when_rows_double(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(intervals, "resamples_of", lambda _level: 32)

    def job_at(rows: int) -> Callable[[], effect_sizes.Effect]:
        rng = np.random.default_rng(19)
        groups = list(np.array_split(rng.normal(size=rows), 4))
        return lambda: effect_sizes.epsilon_squared(groups, seed=12, level=0.95)

    scaling.check_time_scales(job_at, scaling.ROWS)


@pytest.mark.scaling
@pytest.mark.slow
def test_epsilon_squared_scales_and_keeps_peak_flat_when_draws_double(
        monkeypatch: pytest.MonkeyPatch) -> None:
    rng = np.random.default_rng(19)
    groups = list(np.array_split(rng.normal(size=scaling.ROWS[0]), 4))

    def job_at(draws: int) -> Callable[[], effect_sizes.Effect]:
        return lambda: measure(draws)

    def measure(draws: int) -> effect_sizes.Effect:
        with monkeypatch.context() as patch:
            patch.setattr(intervals, "resamples_of", lambda _level: draws)
            return effect_sizes.epsilon_squared(groups, seed=12, level=0.95)

    scaling.check_time_scales(job_at, (32, 64))
    scaling.check_peak_flat(job_at, (32, 64))


def test_the_rank_biserial_correlation_counts_the_pairs_each_way() -> None:
    # Kerby (2014): the share of pairs where the first group is larger, less the share where
    # it is smaller. Of the 9 pairs here, 3 favour the first group and 6 the second.
    effect = effect_sizes.rank_biserial(np.array([1.0, 3.0, 5.0]), np.array([2.0, 4.0, 6.0]),
                                        level=0.95)
    assert effect.estimate == pytest.approx(3 / 9 - 6 / 9)


def test_the_rank_biserial_interval_is_brunner_and_munzel_s_moved_onto_its_scale() -> None:
    from statsmodels.stats.nonparametric import rank_compare_2indep

    rng = np.random.default_rng(6)
    first, second = rng.exponential(2.0, 60), rng.exponential(1.0, 80)
    effect = effect_sizes.rank_biserial(first, second, level=0.95)
    low, high = rank_compare_2indep(first, second).conf_int()
    assert effect.interval == pytest.approx((2 * low - 1, 2 * high - 1))
    assert effect.interval_method == "Brunner-Munzel interval"


def _bergsma_v(table: np.ndarray) -> float:
    """Cramér's V of `table` with Bergsma's (2013) correction, from SciPy's chi-square:
    phi squared less (r - 1)(c - 1) / (n - 1), over the smaller of the corrected rows and
    columns less 1, each corrected as r - (r - 1)^2 / (n - 1)."""
    n = table.sum()
    rows, columns = table.shape
    phi_squared = stats.chi2_contingency(table, correction=False).statistic / n
    corrected = max(phi_squared - (rows - 1) * (columns - 1) / (n - 1), 0.0)
    smaller = min(rows - (rows - 1) ** 2 / (n - 1), columns - (columns - 1) ** 2 / (n - 1))
    return float(np.sqrt(corrected / (smaller - 1)))


def test_mood_s_median_cramers_v_reads_the_table_above_and_below_the_grand_median() -> None:
    # The grand median of 1 to 8 is 4.5: the first group has 1 value above it and 3 below,
    # the second 3 and 1. Chi-square of that table is 2, so phi squared is 2 / 8 = 0.25.
    # Bergsma's correction: 0.25 - 1 / 7 = 3 / 28, over 2 - 1 / 7 - 1 = 6 / 7, so
    # V = sqrt(1 / 8) = 0.3536. Uncorrected it would be 0.5.
    effect = effect_sizes.moods_median_cramers_v(
        [np.array([1.0, 2.0, 3.0, 7.0]), np.array([4.0, 5.0, 6.0, 8.0])], seed=1, level=0.95)
    assert effect.estimate == pytest.approx(np.sqrt(1 / 8))
    assert effect.measure == "Cramer's V (Mood's median), bias-corrected"


def test_groups_differing_by_chance_alone_give_a_mood_s_median_v_interval_from_zero() -> None:
    # Uncorrected, 60 groups of 12 from one normal read V of about 0.3 and every resample sat
    # above it. Corrected and centred, the interval holds its estimate and reaches 0.
    groups = _many_small_groups_of_one_spread()
    effect = effect_sizes.moods_median_cramers_v(groups, seed=41, level=0.95)
    low, high = effect.interval
    assert effect.estimate < 0.15
    assert low == 0.0 and effect.estimate <= high <= 1
    assert effect.interval_method.startswith(
        "percentile bootstrap centred on the estimate, 2,000 resamples, seed 41")


def test_mood_s_median_v_s_interval_is_the_root_of_its_square_s_centred_interval() -> None:
    # V's resamples carry chance's share a second time in V squared, where it adds, so the
    # interval is V squared's centred one, kept within 0 to 1, then rooted.
    groups = _three_normal_groups(25, seed=7)
    groups[0] = groups[0] + 0.8

    def v_of(drawn: list[np.ndarray]) -> float:
        return _bergsma_v(stats.median_test(*drawn).table)

    replicates = intervals.bootstrap_replicates(groups, v_of, 3, 0.95)
    low, high = intervals.centred_interval_of(replicates ** 2, v_of(groups) ** 2, 0.95)
    effect = effect_sizes.moods_median_cramers_v(groups, seed=3, level=0.95)
    assert effect.interval == pytest.approx(
        (np.sqrt(max(low, 0.0)), np.sqrt(min(high, 1.0))))


def test_groups_split_wholly_by_the_grand_median_give_a_cramers_v_of_one() -> None:
    effect = effect_sizes.moods_median_cramers_v(
        [np.array([1.0, 2.0, 3.0, 4.0]), np.array([5.0, 6.0, 7.0, 8.0])], seed=1, level=0.95)
    assert effect.estimate == pytest.approx(1.0)


def test_the_difference_in_medians_takes_the_bootstrap_interval() -> None:
    first = np.array([1.0, 2.0, 3.0, 4.0, 100.0])
    second = np.array([0.0, 1.0, 1.5, 2.0, 2.5, 50.0])
    effect = effect_sizes.median_difference(first, second, seed=3, level=0.95)
    assert effect.estimate == pytest.approx(3.0 - 1.75)
    assert effect.interval_method.startswith("percentile bootstrap, 2,000 resamples, seed 3")
    assert effect.standardized is False


def test_the_risk_difference_matches_newcombe_s_worked_example() -> None:
    # Newcombe (1998), example (a): 56 of 70 against 48 of 80, a difference of 0.2, with his
    # hybrid score interval (method 10) of 0.0524 to 0.3339.
    first = np.array([True] * 56 + [False] * 14)
    second = np.array([True] * 48 + [False] * 32)
    effect = effect_sizes.risk_difference(first, second, level=0.95)
    assert effect.estimate == pytest.approx(0.2)
    assert effect.interval == pytest.approx((0.0524, 0.3339), abs=1e-4)
    assert effect.interval_method == "Newcombe's hybrid score interval"


def test_the_odds_ratio_matches_fisher_s_tea_tasting_table() -> None:
    # Fisher's lady tasting tea, as R's fisher.test gives it: the conditional maximum
    # likelihood odds ratio is 6.408309.
    first = np.array([True, True, True, False])
    second = np.array([True, False, False, False])
    effect = effect_sizes.odds_ratio(first, second, level=0.95)
    assert effect.estimate == pytest.approx(6.408309, abs=1e-4)
    assert effect.interval[0] < 1 < effect.interval[1]
    assert effect.interval_method == (
        "exact conditional interval, since a group has under 10 yes or under 10 no")


def test_the_odds_ratio_of_a_table_with_every_cell_at_10_or_more_is_woolf_s() -> None:
    # 56 and 14 against 48 and 32, worked by hand: the sample odds ratio (56 x 32) / (14 x 48)
    # is 2.6667; Woolf's standard error of its log is sqrt(1/56 + 1/14 + 1/48 + 1/32) =
    # 0.37599, so its 95% interval is exp(ln 2.6667 -/+ 1.95996 x 0.37599), 1.2762 to 5.5720.
    first = np.array([True] * 56 + [False] * 14)
    second = np.array([True] * 48 + [False] * 32)
    effect = effect_sizes.odds_ratio(first, second, level=0.95)
    assert effect.estimate == pytest.approx(2.6667, abs=1e-4)
    assert effect.interval == pytest.approx((1.2762, 5.5720), abs=1e-4)
    assert effect.interval_method == (
        "Woolf's log interval, since each group has 10 or more yes and 10 or more no")


@pytest.mark.parametrize(("smallest", "method"), [(9, "exact"), (10, "Woolf's")])
def test_the_odds_ratio_is_exact_only_with_a_cell_under_10(smallest: int, method: str) -> None:
    # Every cell but the first group's no is far over 10.
    first = np.array([True] * 40 + [False] * smallest)
    second = np.array([True] * 30 + [False] * 35)
    effect = effect_sizes.odds_ratio(first, second, level=0.95)
    assert effect.interval_method.startswith(method)
    kind = {"exact": "conditional", "Woolf's": "sample"}[method]
    library = contingency.odds_ratio([[40, smallest], [30, 35]], kind=kind)
    assert effect.estimate == pytest.approx(library.statistic)
    assert effect.interval == pytest.approx(tuple(library.confidence_interval(0.95)))


def _odds_ratio_job_at(rows: int) -> Callable[[], object]:
    """The odds ratio's job on two groups of `rows` rows in all, made first."""
    rng = np.random.default_rng([16, rows])
    first = rng.random(rows // 2) < 0.3
    second = rng.random(rows - rows // 2) < 0.2

    def job() -> object:
        return effect_sizes.odds_ratio(first, second, level=0.95)

    return job


@pytest.mark.scaling
@pytest.mark.slow
def test_the_odds_ratio_s_time_scales_with_its_rows() -> None:
    scaling.check_time_scales(_odds_ratio_job_at, scaling.ROWS)


def test_counting_true_false_groups_copies_none_of_their_rows() -> None:
    # Two True/False groups of 250,000 rows each are counted where they lie: under a byte
    # for each row, where a widened copy of each group would take eight.
    rows = 500_000
    job = _odds_ratio_job_at(rows)
    tracemalloc.start()
    try:
        job()
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert peak < rows, peak


def test_a_yes_no_group_that_isn_t_yes_or_no_is_refused() -> None:
    with pytest.raises(Refused, match="yes or no"):
        effect_sizes.risk_difference(np.array([0.0, 1.0, 2.0]), np.array([True, False]),
                                     level=0.95)


def test_the_percentile_contrast_moves_the_slope_across_the_middle_half() -> None:
    # A slope of 1.5 dollars a unit, interval 1.0 to 2.0, over a Predictor whose 25th and
    # 75th percentiles are 10 and 30 units: 30 dollars, 20 to 40.
    effect = effect_sizes.percentile_contrast((10.0, 30.0), 1.5, (1.0, 2.0), n=500)
    assert (effect.estimate, effect.interval, effect.n) == (30.0, (20.0, 40.0), 500)
    assert effect.measure == "change from the Predictor's 25th to its 75th percentile"


def test_a_falling_slope_keeps_its_interval_in_order() -> None:
    effect = effect_sizes.percentile_contrast((10.0, 30.0), -1.5, (-2.0, -1.0), n=500)
    assert effect.interval == (-40.0, -20.0)


def test_percentiles_out_of_order_are_refused() -> None:
    with pytest.raises(Refused, match="25th"):
        effect_sizes.percentile_contrast((30.0, 10.0), 1.5, (1.0, 2.0), n=500)


def test_mood_s_median_cramers_v_reads_scipy_s_own_table() -> None:
    groups = _three_normal_groups(25, seed=7)
    effect = effect_sizes.moods_median_cramers_v(groups, seed=1, level=0.95)
    assert effect.estimate == pytest.approx(_bergsma_v(stats.median_test(*groups).table))


def test_groups_each_of_one_repeated_value_still_have_an_epsilon_squared() -> None:
    # Ranks need no spread within groups: 1, 1, 1 against 2, 2, 2 are wholly apart.
    effect = effect_sizes.epsilon_squared([np.full(3, 1.0), np.full(3, 2.0)], seed=1,
                                          level=0.95)
    assert 0.0 < effect.estimate <= 1.0


def test_groups_all_of_one_value_are_refused_by_the_rank_measures() -> None:
    with pytest.raises(Refused, match="can't differ"):
        effect_sizes.epsilon_squared([np.full(3, 1.0), np.full(4, 1.0)], seed=1, level=0.95)


def test_groups_that_don_t_overlap_have_a_rank_biserial_of_minus_one_and_no_interval() -> None:
    effect = effect_sizes.rank_biserial(np.arange(1.0, 11.0), np.arange(11.0, 21.0), level=0.95)
    assert effect.estimate == -1.0
    assert np.isnan(effect.interval[0]) and np.isnan(effect.interval[1])


def test_the_rank_biserial_interval_stays_within_minus_one_to_one() -> None:
    # Brunner and Munzel's interval runs below 0 here (-0.03 to 0.07 for the probability).
    first = np.array([1.0, 2, 3, 4, 5, 6, 7, 8, 9, 12])
    second = np.array([10.0, 11, 13, 14, 15, 16, 17, 18, 19, 20])
    effect = effect_sizes.rank_biserial(first, second, level=0.95)
    assert effect.interval[0] == -1.0 and effect.estimate < effect.interval[1] < 1.0


def test_every_record_here_is_frozen_and_built_by_name() -> None:
    records = [value for value in vars(effect_sizes).values()
               if isinstance(value, type) and dataclasses.is_dataclass(value)
               and value.__module__ == effect_sizes.__name__]
    loose = [record.__name__ for record in records
             if not record.__dataclass_params__.frozen
             or not all(field.kw_only for field in dataclasses.fields(record))]
    assert records
    assert loose == []


# --- At other confidence levels: each interval is the library's or the worked value's --------

@pytest.mark.parametrize("level", [0.90, 0.99])
def test_the_difference_in_means_takes_welch_s_interval_at_the_level(level: float) -> None:
    effect = effect_sizes.mean_difference(TREATED, CONTROL, seed=1, level=level)
    welch = stats.ttest_ind(TREATED, CONTROL, equal_var=False).confidence_interval(level)
    assert effect.interval == pytest.approx((welch.low, welch.high))


@pytest.mark.parametrize("level", [0.90, 0.99])
def test_cohen_s_d_reaches_the_level_s_normal_quantile(level: float) -> None:
    # Borenstein's standard error of d, 0.2044, times the level's normal quantile each side.
    effect = effect_sizes.cohens_d(TREATED, CONTROL, seed=1, level=level)
    reach = stats.norm.ppf((1 + level) / 2) * 0.2044
    assert effect.interval == pytest.approx((0.5970 - reach, 0.5970 + reach), abs=2e-4)


@pytest.mark.parametrize("level", [0.90, 0.99])
def test_the_share_and_odds_intervals_are_the_libraries_at_the_level(level: float) -> None:
    first = np.array([True] * 56 + [False] * 14)
    second = np.array([True] * 48 + [False] * 32)
    risk = effect_sizes.risk_difference(first, second, level=level)
    assert risk.interval == pytest.approx(confint_proportions_2indep(
        56, 70, 48, 80, method="newcomb", alpha=1 - level))
    odds = effect_sizes.odds_ratio(first, second, level=level)
    woolf = contingency.odds_ratio([[56, 14], [48, 32]], kind="sample").confidence_interval(
        level)
    assert odds.interval == pytest.approx((woolf.low, woolf.high))
    small = effect_sizes.odds_ratio(first[-20:], second, level=level)
    exact = contingency.odds_ratio([[6, 14], [48, 32]]).confidence_interval(level)
    assert small.interval == pytest.approx((exact.low, exact.high))


@pytest.mark.parametrize("level", [0.90, 0.99])
def test_omega_squared_s_interval_ends_are_steiger_s_at_the_level(level: float) -> None:
    # Steiger (2004), worked back from each end: the noncentrality lambda = n eta / (1 - eta)
    # under which the observed F sits at the end's percentile of the noncentral F.
    groups = _three_normal_groups(40, 3)
    effect = effect_sizes.omega_squared(groups, seed=1, level=level)
    f_value = stats.f_oneway(*groups).statistic
    ends = [(1 + level) / 2, (1 - level) / 2]
    for share, below in zip(effect.interval, ends, strict=True):
        noncentrality = 120 * share / (1 - share)
        assert stats.ncf.cdf(f_value, 2, 117, noncentrality) == pytest.approx(below, abs=1e-6)


@pytest.mark.parametrize("level", [0.90, 0.99])
def test_the_rank_biserial_interval_is_brunner_and_munzel_s_at_the_level(level: float) -> None:
    from statsmodels.stats.nonparametric import rank_compare_2indep

    rng = np.random.default_rng(6)
    first, second = rng.exponential(2.0, 60), rng.exponential(1.0, 80)
    effect = effect_sizes.rank_biserial(first, second, level=level)
    low, high = rank_compare_2indep(first, second).conf_int(alpha=1 - level)
    assert effect.interval == pytest.approx((2 * low - 1, 2 * high - 1))


@pytest.mark.parametrize("level", [0.90, 0.99])
def test_the_difference_in_medians_is_its_resamples_percentiles_at_the_level(
        level: float) -> None:
    # The worked value: the same seeded resamples, each group drawn within itself, and the
    # level's two percentiles of their differences in medians.
    effect = effect_sizes.median_difference(TREATED, CONTROL, seed=3, level=level)
    rng = np.random.default_rng(3)
    replicates = []
    for _ in range(intervals.resamples_of(level)):
        drawn = [group[rng.integers(0, len(group), len(group))] for group in (TREATED, CONTROL)]
        replicates.append(np.median(drawn[0]) - np.median(drawn[1]))
    assert effect.interval == pytest.approx(tuple(np.quantile(replicates, [(1 - level) / 2,
                                                                           (1 + level) / 2])))



def test_a_bootstrap_interval_at_99_percent_states_its_5000_resamples() -> None:
    effect = effect_sizes.median_difference(TREATED, CONTROL, seed=3, level=0.99)
    assert effect.interval_method.startswith("percentile bootstrap, 5,000 resamples, seed 3")


@pytest.mark.parametrize("sizes", [(246, 200), (117, 101, 109, 119), (1300, 1298)], ids=str)
def test_groups_told_apart_perfectly_give_a_share_of_1_inside_its_interval(
        sizes: tuple[int, ...]) -> None:
    """Rounding put each a hair outside its range, or its own interval."""
    groups = [np.full(size, float(number)) for number, size in enumerate(sizes)]
    for effect in (effect_sizes.epsilon_squared(groups, seed=1, level=0.95),
                   effect_sizes.moods_median_cramers_v(groups[:2], seed=1, level=0.95)):
        low, high = effect.interval
        assert effect.estimate == pytest.approx(1.0)
        assert 0 <= low <= effect.estimate <= high <= 1


# --- Eta squared where a number is all but made from the category -----------------------------


@pytest.mark.parametrize("between_df,within_df", [(1, 30), (2, 597), (9, 990)])
@pytest.mark.parametrize("share_below", [0.975, 0.025])
def test_the_far_out_noncentral_f_gives_scipy_s_share(between_df: int, within_df: int,
                                                      share_below: float) -> None:
    rows = between_df + within_df + 1
    f_value = 99 * within_df / between_df
    where = effect_sizes._noncentrality_where(f_value, between_df, within_df, share_below)
    far_out = effect_sizes._share_below_far_out(f_value, between_df, within_df, where)
    assert far_out == pytest.approx(share_below, abs=1e-3 if rows < 100 else 1e-4)


def test_a_number_made_from_the_category_with_a_little_noise_gets_an_interval() -> None:
    """SciPy's own sum all but hangs at this noncentrality, near 10 to the 16th."""
    rng = np.random.default_rng(3)
    groups = [10.0 * level + rng.normal(0, 1e-6, 200) for level in range(3)]
    low, high = effect_sizes._noncentral_f_interval(groups, 0.95)
    assert 1 - 1e-12 < low <= high <= 1
