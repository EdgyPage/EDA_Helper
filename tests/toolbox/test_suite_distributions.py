"""The distributions table, `eda_helper/suite_distributions.py`: each fit recovers the
parameters of a sample the test draws from a known distribution, the AIC rank picks the
distribution that drew it, a row fits only its column types and values, the sample is seeded
and stated, and every row has its Statistics guide entry."""

from __future__ import annotations

import ast
import dataclasses
import re
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pytest
from scipy import stats

from eda_helper import suite_distributions
from eda_helper.cache import CODED_TYPES, DATE_TYPES, MEASURE_TYPES, exact_quantiles
from eda_helper.refusals import Refused

GUIDE = Path(__file__).resolve().parents[2] / "docs" / "guide"
ROWS = 20_000


def _drawn(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


# Each distribution the table fits, with a sample drawn from it, the column type that sample
# would be cached as, and the parameters that drew it, by the names the fit gives them.
SAMPLES: dict[str, tuple[np.ndarray, str, dict[str, float]]] = {
    "normal": (_drawn(1).normal(10.0, 2.0, ROWS), "numeric",
               {"mean": 10.0, "standard deviation": 2.0}),
    "lognormal": (_drawn(2).lognormal(1.0, 0.5, ROWS), "numeric",
                  {"mean of the log": 1.0, "standard deviation of the log": 0.5}),
    "gamma": (_drawn(3).gamma(2.5, 3.0, ROWS), "numeric", {"shape": 2.5, "scale": 3.0}),
    "weibull": (4.0 * _drawn(4).weibull(1.7, ROWS), "numeric", {"shape": 1.7, "scale": 4.0}),
    "exponential": (_drawn(5).exponential(3.0, ROWS), "numeric", {"scale": 3.0}),
    "beta": (_drawn(6).beta(2.0, 5.0, ROWS), "numeric", {"a": 2.0, "b": 5.0}),
    "poisson": (_drawn(7).poisson(4.0, ROWS).astype(float), "integer", {"mean": 4.0}),
    "negative_binomial": (_drawn(8).negative_binomial(3, 0.4, ROWS).astype(float), "integer",
                          {"size": 3.0, "probability": 0.4}),
}


def _row(name: str) -> suite_distributions.DistributionRow:
    return next(row for row in suite_distributions.DISTRIBUTIONS if row.name == name)


def _fit(fits: suite_distributions.DistributionFits, name: str) -> suite_distributions.Fit:
    return next(fit for fit in fits.fits if fit.distribution == name)


def test_the_table_holds_the_eight_distributions_v1_17_names() -> None:
    names = [row.name for row in suite_distributions.DISTRIBUTIONS]
    assert names == ["normal", "lognormal", "gamma", "weibull", "exponential", "beta",
                     "poisson", "negative_binomial"]
    assert all(row.tier == "always" for row in suite_distributions.DISTRIBUTIONS)


@pytest.mark.parametrize("name", list(SAMPLES))
def test_each_fit_recovers_the_parameters_that_drew_its_sample(name: str) -> None:
    values, _, parameters = SAMPLES[name]
    fit = _row(name).function(values)
    assert fit.distribution == name
    assert fit.n == ROWS
    assert list(fit.parameters) == list(parameters)
    for parameter, drawn_with in parameters.items():
        assert fit.parameters[parameter] == pytest.approx(drawn_with, rel=0.05), parameter


@pytest.mark.parametrize("name", ["normal", "lognormal", "gamma", "weibull", "beta",
                                  "negative_binomial"])
def test_the_aic_rank_picks_the_distribution_that_drew_the_sample(name: str) -> None:
    values, column_type, _ = SAMPLES[name]
    fits = suite_distributions.fits_of(values, column_type, seed=11)
    assert fits.aic_ranks[name] == 1
    assert fits.aic_differences[name] == 0.0
    assert all(difference >= 0.0 for difference in fits.aic_differences.values())


@pytest.mark.parametrize(("name", "column_type"), [("exponential", "numeric"),
                                                   ("poisson", "integer")])
def test_the_aic_rank_picks_a_special_case_most_of_the_time(name: str,
                                                            column_type: str) -> None:
    # The exponential is the gamma and the Weibull with shape 1, and the Poisson is the
    # negative binomial with an endless size, so the wider fit always matches a draw at
    # least as well; AIC's penalty of 2 for the extra parameter picks the special case only
    # most of the time (about 84% for the exponential), and loses it by little otherwise.
    ranked_first = 0
    for seed in range(20):
        if name == "exponential":
            values = _drawn(100 + seed).exponential(3.0, ROWS)
        else:
            values = _drawn(100 + seed).poisson(4.0, ROWS).astype(float)
        fits = suite_distributions.fits_of(values, column_type, seed=seed)
        ranked_first += fits.aic_ranks[name] == 1
        assert fits.aic_differences[name] < 6.0
    assert ranked_first >= 14


def test_count_fits_and_measure_fits_are_ranked_apart() -> None:
    # A density and a probability aren't on one scale, so an integer column's normal fit is
    # ranked among the continuous fits and its Poisson fit among the count fits.
    values, column_type, _ = SAMPLES["poisson"]
    fits = suite_distributions.fits_of(values, column_type, seed=11)
    assert {fit.distribution for fit in fits.fits} == {"normal", "poisson",
                                                       "negative_binomial"}
    assert fits.aic_ranks["normal"] == 1 and fits.aic_ranks["poisson"] == 1
    assert fits.aic_ranks["negative_binomial"] == 2


def test_the_aic_is_twice_the_parameters_less_twice_the_log_likelihood() -> None:
    values, _, _ = SAMPLES["gamma"]
    fit = _row("gamma").function(values)
    expected = stats.gamma(2.5, scale=3.0).logpdf(values).sum()
    assert fit.log_likelihood >= expected
    assert fit.aic == pytest.approx(2 * 2 - 2 * fit.log_likelihood)
    assert _row("exponential").function(values).aic == pytest.approx(
        2 * 1 - 2 * _row("exponential").function(values).log_likelihood)


# scipy 1.17 and later warn that `anderson` will need a p-value `method`, which scipy 1.14,
# the floor, doesn't take. The test reads only the statistic, which no method changes.
@pytest.mark.filterwarnings("ignore:As of SciPy 1.17:FutureWarning")
def test_the_anderson_darling_statistic_matches_scipy_for_the_exponential() -> None:
    # scipy's exponential test estimates the scale by the mean, as the fit does.
    values, _, _ = SAMPLES["exponential"]
    fit = _row("exponential").function(values)
    assert fit.anderson_darling == pytest.approx(stats.anderson(values, "expon").statistic)


def test_the_anderson_darling_statistic_grows_with_rows_and_its_size_per_row_does_not() -> None:
    small = _drawn(21).lognormal(1.0, 0.8, 20_000)
    large = _drawn(22).lognormal(1.0, 0.8, 80_000)
    misfit_small = _row("normal").function(small)
    misfit_large = _row("normal").function(large)
    assert misfit_large.anderson_darling > 3 * misfit_small.anderson_darling
    assert misfit_large.anderson_darling_per_row == pytest.approx(
        misfit_small.anderson_darling_per_row, rel=0.15)
    assert misfit_small.anderson_darling_per_row == pytest.approx(
        misfit_small.anderson_darling / 20_000)
    assert _row("lognormal").function(small).anderson_darling < 5.0
    assert misfit_small.anderson_darling > 100.0


def test_a_count_fit_s_anderson_darling_is_small_for_its_own_draw_and_large_otherwise() -> None:
    poisson_values, _, _ = SAMPLES["poisson"]
    spread_values, _, _ = SAMPLES["negative_binomial"]
    assert _row("poisson").function(poisson_values).anderson_darling < 5.0
    assert _row("poisson").function(spread_values).anderson_darling > 100.0
    assert _row("negative_binomial").function(spread_values).anderson_darling < 5.0


def test_a_count_fit_s_anderson_darling_sums_the_definition_over_its_cells() -> None:
    # A² = n Σ (S_j − H_j)² p_j / (H_j (1 − H_j)): the definition's integral over the fitted
    # distribution's cells 0 to the largest count, by hand for six values.
    values = np.array([0.0, 1.0, 1.0, 2.0, 2.0, 5.0])
    fit = _row("poisson").function(values)
    fitted = stats.poisson(values.mean())
    cells = np.arange(6)
    share_at_or_below = np.array([1, 3, 5, 5, 5, 6]) / 6
    at_or_below = fitted.cdf(cells)
    terms = ((share_at_or_below - at_or_below) ** 2 * fitted.pmf(cells)
             / (at_or_below * fitted.sf(cells)))
    assert fit.anderson_darling == pytest.approx(6 * terms.sum())


@pytest.mark.parametrize("name", list(SAMPLES))
def test_shape_of_is_the_scipy_distribution_each_fit_fitted(name: str) -> None:
    values, _, _ = SAMPLES[name]
    fit = _row(name).function(values)
    shape = suite_distributions.shape_of(fit)
    assert shape.ppf(suite_distributions.QQ_PROBABILITIES) == pytest.approx(fit.qq_fitted,
                                                                            rel=1e-9)


def test_the_q_q_points_are_the_fitted_and_observed_quantiles_at_100_probabilities() -> None:
    values, _, _ = SAMPLES["gamma"]
    fit = _row("gamma").function(values)
    probabilities = suite_distributions.QQ_PROBABILITIES
    assert len(probabilities) == 100
    assert probabilities[0] == pytest.approx(0.005)
    assert probabilities[-1] == pytest.approx(0.995)
    fitted = stats.gamma(fit.parameters["shape"], scale=fit.parameters["scale"])
    assert fit.qq_fitted == pytest.approx(fitted.ppf(probabilities))
    assert fit.qq_observed == pytest.approx(exact_quantiles(values, list(probabilities)))
    assert fit.qq_correlation > 0.999
    assert _row("normal").function(_drawn(23).exponential(1.0, ROWS)).qq_correlation < 0.97


def test_a_row_fits_only_its_column_types() -> None:
    nine = set(MEASURE_TYPES + DATE_TYPES + CODED_TYPES)
    for row in suite_distributions.DISTRIBUTIONS:
        assert set(row.column_types) <= set(MEASURE_TYPES) <= nine
    assert _row("poisson").column_types == ("integer",)
    assert _row("negative_binomial").column_types == ("integer",)
    values, _, _ = SAMPLES["poisson"]
    as_numeric = suite_distributions.fits_of(values, "numeric", seed=1)
    assert "poisson" not in as_numeric.aic_ranks
    assert as_numeric.not_fitted["poisson"] == (
        "it fits only integer columns, and this column is numeric")


@pytest.mark.parametrize("column_type", DATE_TYPES + CODED_TYPES)
def test_a_column_that_isn_t_a_measure_gets_no_fit_and_says_why(column_type: str) -> None:
    codes = np.zeros(50, dtype=np.int8)
    fits = suite_distributions.fits_of(codes, column_type, seed=1)
    assert fits.fits == []
    assert set(fits.not_fitted) == {row.name for row in suite_distributions.DISTRIBUTIONS}
    assert fits.not_fitted["normal"] == (
        f"it fits only numeric and integer columns, and this column is {column_type}")


def test_a_row_fits_only_values_inside_its_range() -> None:
    with_negatives = _drawn(31).normal(0.0, 1.0, 1_000)
    fits = suite_distributions.fits_of(with_negatives, "numeric", seed=1)
    assert [fit.distribution for fit in fits.fits] == ["normal"]
    assert fits.not_fitted["gamma"] == (
        "it fits only values above zero, and this column has zero or negative values")
    assert fits.not_fitted["beta"] == (
        "it fits only values between 0 and 1, and this column has values outside them")
    shares = suite_distributions.fits_of(_drawn(32).beta(2.0, 2.0, 1_000), "numeric", seed=1)
    assert "beta" in shares.aic_ranks
    negative_counts = suite_distributions.fits_of(np.array([-1.0, 0.0, 2.0] * 10), "integer",
                                                  seed=1)
    assert negative_counts.not_fitted["poisson"] == (
        "it fits only counts, whole numbers from 0 to 1,000,000, and this column has other "
        "values")


def test_too_few_values_or_one_value_gets_no_fit_and_says_why() -> None:
    few = suite_distributions.fits_of(np.array([1.0, 2.0, 3.0, np.nan]), "numeric", seed=1)
    assert few.fits == []
    assert few.not_fitted["normal"] == (
        "only 3 values were present in the sample, and a fit needs at least 20")
    same = suite_distributions.fits_of(np.full(40, 7.0), "numeric", seed=1)
    assert same.not_fitted["gamma"] == "every value is the same, so there is no spread to fit"


def test_missing_values_are_left_out_of_each_fit() -> None:
    values = SAMPLES["normal"][0].copy()
    values[::4] = np.nan
    fits = suite_distributions.fits_of(values, "numeric", seed=1)
    assert _fit(fits, "normal").n == ROWS - ROWS // 4
    assert fits.sample.size == ROWS


def test_the_sample_is_at_most_200_000_rows_seeded_and_stated() -> None:
    values = _drawn(41).normal(0.0, 1.0, 250_000)
    fits = suite_distributions.fits_of(values, "numeric", seed=7)
    assert fits.sample.population == 250_000
    assert fits.sample.size == 200_000 == len(fits.sample.rows)
    assert fits.sample.seed == 7
    assert fits.sample.method == "simple random sample of rows, without replacement"
    assert _fit(fits, "normal").n == 200_000
    again = suite_distributions.fits_of(values, "numeric", seed=7)
    assert np.array_equal(again.sample.rows, fits.sample.rows)
    assert _fit(again, "normal").parameters == _fit(fits, "normal").parameters
    other = suite_distributions.fits_of(values, "numeric", seed=8)
    assert not np.array_equal(other.sample.rows, fits.sample.rows)


def test_the_column_s_skew_is_given_beside_its_fits() -> None:
    # v1-10: at this many rows, skew and the Q–Q correlation say how far from a bell curve a
    # column is; a normality p-value would only say "far".
    values, _, _ = SAMPLES["lognormal"]
    fits = suite_distributions.fits_of(values, "numeric", seed=1)
    assert fits.skew == pytest.approx(stats.skew(values, bias=False))
    assert fits.skew > 1.0
    assert np.isnan(suite_distributions.fits_of(np.zeros(30), "categorical", seed=1).skew)
    assert np.isnan(suite_distributions.fits_of(np.full(30, 2.0), "numeric", seed=1).skew)


def test_a_small_column_is_fitted_on_every_row() -> None:
    fits = suite_distributions.fits_of(SAMPLES["gamma"][0], "numeric", seed=1)
    assert fits.sample.method == "every row"
    assert fits.sample.size == ROWS


def test_a_column_and_its_transform_are_fitted_on_the_same_rows() -> None:
    raw = _drawn(42).lognormal(1.0, 0.5, 250_000)
    before = suite_distributions.fits_of(raw, "numeric", seed=3)
    after = suite_distributions.fits_of(np.log(raw), "numeric", seed=3)
    assert np.array_equal(before.sample.rows, after.sample.rows)
    assert before.aic_ranks["lognormal"] == 1
    assert after.aic_ranks["normal"] == 1
    assert _fit(after, "normal").parameters["mean"] == pytest.approx(
        _fit(before, "lognormal").parameters["mean of the log"])


def test_an_unknown_column_type_is_refused() -> None:
    with pytest.raises(Refused, match="isn't one of the nine column types"):
        suite_distributions.fits_of(np.ones(30), "float", seed=1)


def _runs_as(entry: Path) -> str:
    match = re.search(r"^Runs as: (.+)$", entry.read_text(encoding="utf-8"), re.MULTILINE)
    assert match is not None, entry.name
    return match.group(1)


@pytest.mark.parametrize("row", suite_distributions.DISTRIBUTIONS,
                         ids=[row.name for row in suite_distributions.DISTRIBUTIONS])
def test_every_row_has_its_guide_entry(row: suite_distributions.DistributionRow) -> None:
    entry = GUIDE / f"{row.guide_entry}.md"
    assert entry.is_file()
    assert _runs_as(entry) == f"`suite_distributions: {row.name}`"


def test_reading_anderson_darling_as_a_size_has_its_guide_entry() -> None:
    entry = GUIDE / "anderson-darling.md"
    assert entry.is_file()
    assert _runs_as(entry) == "`suite_distributions.fits_of`"


def test_every_fit_has_one_shape() -> None:
    fit_functions: list[Callable[[np.ndarray], suite_distributions.Fit]] = [
        row.function for row in suite_distributions.DISTRIBUTIONS]
    for function, (values, _, _) in zip(fit_functions, SAMPLES.values(), strict=True):
        assert isinstance(function(values), suite_distributions.Fit)


def test_every_record_here_is_frozen_and_built_by_name() -> None:
    records = [value for value in vars(suite_distributions).values()
               if dataclasses.is_dataclass(value)
               and value.__module__ == suite_distributions.__name__]
    assert records
    for record in records:
        assert record.__dataclass_params__.frozen, record.__name__
        assert all(field.kw_only for field in dataclasses.fields(record)), record.__name__


def test_no_number_here_is_written_by_a_format_spec() -> None:
    # Every number a person reads goes through `text.number_text`.
    tree = ast.parse(Path(suite_distributions.__file__).read_text(encoding="utf-8"))
    specs = [f"line {node.lineno}: {ast.unparse(node.value)}" for node in ast.walk(tree)
             if isinstance(node, ast.FormattedValue) and node.format_spec is not None]
    assert specs == []
