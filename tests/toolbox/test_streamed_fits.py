"""Streamed fits, `eda_helper/streamed_fits.py`: each fit read in chunks, held to statsmodels'
fit of the same rows all at once, to 1e-8 in coefficients and standard errors; the same for
any chunk size; and its memory flat as the rows grow."""

from __future__ import annotations

import dataclasses
import tracemalloc
from pathlib import Path

import numpy as np
import pytest
import statsmodels.api as sm
from scipy import stats

from eda_helper import streamed_fits
from eda_helper.refusals import Refused

SITE_LEVELS = ["north", "south", "west"]


def _table(rows: int, seed: int) -> dict[str, np.ndarray]:
    """Synthetic columns as the column cache holds them: two measures on different scales, a
    site stored as codes into SITE_LEVELS, and a day, with a numeric Target whose noise grows
    with x1 and shares a shock within each day, and a Target for each GLM family named by the
    family: yes/no as 0 and 1, counts, overdispersed counts (alpha 0.5) and a positive
    measure."""
    rng = np.random.default_rng(seed)
    x1 = rng.normal(0.0, 1.0, rows)
    x2 = rng.uniform(0.0, 1000.0, rows)
    site = rng.integers(0, 3, rows)
    day = np.datetime64("2025-01-01") + rng.integers(0, 60, rows).astype("timedelta64[D]")
    day_shock = rng.normal(0.0, 1.0, 60)[(day - np.datetime64("2025-01-01")).astype(int)]
    noise = rng.normal(0.0, 1.0, rows) * (1.0 + np.abs(x1))
    numeric = 3.0 + 0.5 * x1 - 0.002 * x2 + np.array([0.0, 0.4, -0.3])[site] + day_shock + noise
    linear = 0.3 + 0.4 * x1 - 0.0008 * x2 + np.array([0.0, 0.3, -0.2])[site] + 0.3 * day_shock
    mean = np.exp(linear)
    return {"x1": x1, "x2": x2, "site": site, "day": day, "numeric": numeric,
            "Logit": (rng.uniform(size=rows) < 1.0 / (1.0 + np.exp(-linear))).astype(float),
            "Poisson": rng.poisson(mean).astype(float),
            "negative binomial": rng.negative_binomial(2.0, 2.0 / (2.0 + mean)).astype(float),
            "Gamma": rng.gamma(3.0, mean / 3.0)}


def _design(table: dict[str, np.ndarray]) -> np.ndarray:
    """The design statsmodels is given: a constant, x1, x2, and one 0/1 column for each site
    but the first."""
    site = table["site"]
    return np.column_stack([np.ones(len(site)), table["x1"], table["x2"],
                            (site == 1).astype(float), (site == 2).astype(float)])


def _predictors(table: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """The Predictors every fit here is given, as the column cache gives them."""
    return {"x1": table["x1"], "x2": table["x2"], "site": table["site"]}


def test_ols_with_classical_errors_matches_statsmodels() -> None:
    table = _table(5000, seed=1)
    fit = streamed_fits.ols_fit(table["numeric"], _predictors(table),
                                levels={"site": SITE_LEVELS}, standard_errors="classical",
                                chunk_rows=700, level=0.95)
    full = sm.OLS(table["numeric"], _design(table)).fit()
    assert fit.terms == ["constant", "x1", "x2", "site=south", "site=west"]
    np.testing.assert_allclose(fit.coefficients, full.params, rtol=1e-8, atol=1e-12)
    np.testing.assert_allclose(fit.standard_errors, full.bse, rtol=1e-8)
    np.testing.assert_allclose(fit.p_values, full.pvalues, rtol=1e-6, atol=1e-300)
    interval = full.conf_int(0.05)
    np.testing.assert_allclose(fit.interval_low, interval[:, 0], rtol=1e-8)
    np.testing.assert_allclose(fit.interval_high, interval[:, 1], rtol=1e-8)
    assert fit.residual_df == full.df_resid == 4995
    assert fit.t_df == 4995
    assert fit.rows_used == 5000
    assert abs(fit.r_squared - full.rsquared) < 1e-10


def test_ols_with_hc3_errors_matches_statsmodels() -> None:
    table = _table(5000, seed=2)
    fit = streamed_fits.ols_fit(table["numeric"], _predictors(table),
                                levels={"site": SITE_LEVELS}, standard_errors="HC3",
                                chunk_rows=700, level=0.95)
    full = sm.OLS(table["numeric"], _design(table)).fit(cov_type="HC3", use_t=True)
    np.testing.assert_allclose(fit.coefficients, full.params, rtol=1e-8, atol=1e-12)
    np.testing.assert_allclose(fit.standard_errors, full.bse, rtol=1e-8)
    np.testing.assert_allclose(fit.p_values, full.pvalues, rtol=1e-6, atol=1e-300)
    assert fit.standard_error_kind == "HC3"
    assert fit.t_df == 4995
    assert fit.passes == 2


def test_ols_clustered_by_day_matches_statsmodels() -> None:
    table = _table(5000, seed=3)
    fit = streamed_fits.ols_fit(table["numeric"], _predictors(table),
                                levels={"site": SITE_LEVELS}, standard_errors="clustered",
                                clusters=table["day"], chunk_rows=700, level=0.95)
    days = np.unique(table["day"], return_inverse=True)[1]
    full = sm.OLS(table["numeric"], _design(table)).fit(
        cov_type="cluster", cov_kwds={"groups": days}, use_t=True)
    np.testing.assert_allclose(fit.coefficients, full.params, rtol=1e-8, atol=1e-12)
    np.testing.assert_allclose(fit.standard_errors, full.bse, rtol=1e-8)
    np.testing.assert_allclose(fit.p_values, full.pvalues, rtol=1e-6, atol=1e-300)
    interval = full.conf_int(0.05)
    np.testing.assert_allclose(fit.interval_low, interval[:, 0], rtol=1e-8)
    assert fit.clusters == 60
    assert fit.t_df == 59


@pytest.mark.parametrize("seed", range(20))
def test_a_clustered_variance_the_clusters_leave_no_spread_never_rounds_below_0(
        seed: int) -> None:
    # Two groups' lines, as the slope contrast fits them: the second group's two clusters each
    # hold one predictor value, so its line runs through both clusters' means and leaves its
    # intercept and slope no spread between clusters. Worked out as bread × middle × bread,
    # their variances round to about ±1e-32, and a square root of one below 0 warns.
    rng = np.random.default_rng(seed)
    predictor = np.repeat([0.0, 0.0, 0.0, 0.7, 0.77], [1, 4, 4, 4, 4])
    predictor[9:13] = rng.uniform(-1, 1)
    first = np.repeat([1.0, 1.0, 0.0, 1.0, 0.0], [1, 4, 4, 4, 4])
    target = rng.normal(size=17) + 20 * (np.arange(17) >= 9)
    clusters = np.repeat([104, 105, 106, 157, 158], [1, 4, 4, 4, 4])
    fit = streamed_fits.ols_fit(
        target, {"predictor": predictor, "first level": first,
                 "slope contrast": predictor * first},
        standard_errors="clustered", clusters=clusters, level=0.95)
    assert (np.diag(fit.covariance) >= 0).all()
    assert np.isfinite(fit.standard_errors).all()


@pytest.mark.parametrize("standard_errors", ["classical", "HC3", "clustered"])
def test_ols_gives_the_same_fit_for_any_chunk_size(standard_errors: str) -> None:
    table = _table(3001, seed=4)
    clusters = None
    if standard_errors == "clustered":
        clusters = table["day"]
    fits = [streamed_fits.ols_fit(table["numeric"], _predictors(table),
                                  levels={"site": SITE_LEVELS},
                                  standard_errors=standard_errors, clusters=clusters,
                                  chunk_rows=rows, level=0.95)
            for rows in (7, 250, 3001, 10_000)]
    for fit in fits[1:]:
        np.testing.assert_allclose(fit.coefficients, fits[0].coefficients, rtol=1e-10)
        np.testing.assert_allclose(fit.standard_errors, fits[0].standard_errors, rtol=1e-10)


def test_a_row_missing_any_value_is_left_out_and_counted() -> None:
    table = _table(4000, seed=5)
    table["numeric"][::17] = np.nan
    table["x1"][3::29] = np.nan
    table["site"][5::31] = -1
    table["day"][7::37] = np.datetime64("NaT", "D")
    fit = streamed_fits.ols_fit(table["numeric"], _predictors(table),
                                levels={"site": SITE_LEVELS}, standard_errors="clustered",
                                clusters=table["day"], chunk_rows=500, level=0.95)
    complete = (~np.isnan(table["numeric"]) & ~np.isnan(table["x1"]) & (table["site"] >= 0)
                & ~np.isnat(table["day"]))
    days = np.unique(table["day"][complete], return_inverse=True)[1]
    full = sm.OLS(table["numeric"][complete], _design(table)[complete]).fit(
        cov_type="cluster", cov_kwds={"groups": days})
    np.testing.assert_allclose(fit.coefficients, full.params, rtol=1e-8, atol=1e-12)
    np.testing.assert_allclose(fit.standard_errors, full.bse, rtol=1e-8)
    assert fit.rows_used == int(complete.sum())
    assert fit.rows_left_out == 4000 - int(complete.sum())


# The statsmodels family each GLM is held to, with its link.
STATSMODELS_FAMILIES = {
    "Logit": sm.families.Binomial(),
    "Poisson": sm.families.Poisson(),
    "Gamma": sm.families.Gamma(sm.families.links.Log()),
}


@pytest.mark.parametrize("family", ["Logit", "Poisson", "Gamma"])
def test_glm_with_classical_errors_matches_statsmodels(family: str) -> None:
    table = _table(5000, seed=6)
    fit = streamed_fits.glm_fit(family, table[family], _predictors(table),
                                levels={"site": SITE_LEVELS}, standard_errors="classical",
                                chunk_rows=700, level=0.95)
    full = sm.GLM(table[family], _design(table), family=STATSMODELS_FAMILIES[family]).fit(
        tol=1e-12, tol_criterion="params")
    np.testing.assert_allclose(fit.coefficients, full.params, rtol=1e-8, atol=1e-12)
    np.testing.assert_allclose(fit.standard_errors, full.bse, rtol=1e-8)
    np.testing.assert_allclose(fit.p_values, full.pvalues, rtol=1e-6, atol=1e-300)
    interval = full.conf_int(0.05)
    np.testing.assert_allclose(fit.interval_low, interval[:, 0], rtol=1e-8, atol=1e-12)
    np.testing.assert_allclose(fit.dispersion, full.scale, rtol=1e-8)
    assert fit.model == family
    assert fit.t_df is None
    assert fit.residual_df == 4995


def test_negative_binomial_matches_statsmodels_maximum_likelihood_and_its_glm() -> None:
    # statsmodels' NegativeBinomial estimates alpha with the coefficients by maximum
    # likelihood; its GLM family takes alpha as known. The streamed fit estimates both, as
    # the first does, and gives the standard errors the second gives at that alpha.
    table = _table(5000, seed=7)
    target = table["negative binomial"]
    fit = streamed_fits.glm_fit("negative binomial", target, _predictors(table),
                                levels={"site": SITE_LEVELS}, standard_errors="classical",
                                chunk_rows=700, level=0.95)
    likelihood = sm.NegativeBinomial(target, _design(table)).fit(
        method="newton", tol=1e-12, maxiter=100, disp=False)
    np.testing.assert_allclose(fit.coefficients, likelihood.params[:-1], rtol=1e-8, atol=1e-12)
    np.testing.assert_allclose(fit.alpha, likelihood.params[-1], rtol=1e-8)
    family = sm.families.NegativeBinomial(alpha=fit.alpha)
    full = sm.GLM(target, _design(table), family=family).fit(tol=1e-12, tol_criterion="params")
    np.testing.assert_allclose(fit.coefficients, full.params, rtol=1e-8, atol=1e-12)
    np.testing.assert_allclose(fit.standard_errors, full.bse, rtol=1e-8)
    assert 0.3 < fit.alpha < 0.7


@pytest.mark.parametrize("family", ["Logit", "Poisson", "negative binomial", "Gamma"])
@pytest.mark.parametrize("standard_errors", ["HC0", "clustered"])
def test_glm_with_robust_errors_matches_statsmodels(family: str, standard_errors: str) -> None:
    table = _table(5000, seed=8)
    clusters = None
    if standard_errors == "clustered":
        clusters = table["day"]
    fit = streamed_fits.glm_fit(family, table[family], _predictors(table),
                                levels={"site": SITE_LEVELS}, standard_errors=standard_errors,
                                clusters=clusters, chunk_rows=700, level=0.95)
    if family == "negative binomial":
        statsmodels_family = sm.families.NegativeBinomial(alpha=fit.alpha)
    else:
        statsmodels_family = STATSMODELS_FAMILIES[family]
    days = np.unique(table["day"], return_inverse=True)[1]
    model = sm.GLM(table[family], _design(table), family=statsmodels_family)
    if standard_errors == "HC0":
        full = model.fit(tol=1e-12, tol_criterion="params", cov_type="HC0")
    else:
        full = model.fit(tol=1e-12, tol_criterion="params", cov_type="cluster",
                         cov_kwds={"groups": days}, use_t=True)
    np.testing.assert_allclose(fit.coefficients, full.params, rtol=1e-8, atol=1e-12)
    np.testing.assert_allclose(fit.standard_errors, full.bse, rtol=1e-8)
    np.testing.assert_allclose(fit.p_values, full.pvalues, rtol=1e-6, atol=1e-300)
    interval = full.conf_int(0.05)
    np.testing.assert_allclose(fit.interval_high, interval[:, 1], rtol=1e-8, atol=1e-12)
    np.testing.assert_allclose(fit.covariance, full.cov_params(), rtol=1e-8, atol=1e-18)
    assert fit.standard_error_kind == standard_errors


@pytest.mark.parametrize("family", ["Logit", "Poisson", "negative binomial", "Gamma"])
def test_a_glm_gives_the_same_fit_for_any_chunk_size(family: str) -> None:
    table = _table(3001, seed=9)
    fits = [streamed_fits.glm_fit(family, table[family], _predictors(table),
                                  levels={"site": SITE_LEVELS}, standard_errors="clustered",
                                  clusters=table["day"], chunk_rows=rows, level=0.95)
            for rows in (7, 250, 3001, 10_000)]
    for fit in fits[1:]:
        np.testing.assert_allclose(fit.coefficients, fits[0].coefficients, rtol=1e-9)
        np.testing.assert_allclose(fit.standard_errors, fits[0].standard_errors, rtol=1e-9)


@pytest.mark.parametrize("standard_errors", ["classical", "HC3", "clustered"])
def test_an_ols_fit_gives_its_coefficients_covariance(standard_errors: str) -> None:
    table = _table(4000, seed=12)
    clusters = None
    if standard_errors == "clustered":
        clusters = table["day"]
    fit = streamed_fits.ols_fit(table["numeric"], _predictors(table),
                                levels={"site": SITE_LEVELS}, standard_errors=standard_errors,
                                clusters=clusters, chunk_rows=900, level=0.95)
    np.testing.assert_allclose(np.sqrt(np.diag(fit.covariance)), fit.standard_errors,
                               rtol=1e-12)
    np.testing.assert_allclose(fit.covariance, fit.covariance.T, rtol=1e-12, atol=1e-18)
    if standard_errors == "clustered":
        assert fit.clusters == 60
    else:
        assert fit.clusters is None


def test_design_chunks_are_the_design_a_fit_reads_its_incomplete_rows_left_out() -> None:
    table = _table(2500, seed=13)
    table["x1"][[3, 1200]] = np.nan
    chunks = list(streamed_fits.design_chunks(table["numeric"], _predictors(table),
                                              levels={"site": SITE_LEVELS}, chunk_rows=1000))
    complete = ~np.isnan(table["x1"])
    assert [len(chunk) for chunk in chunks] == [999, 999, 500]
    np.testing.assert_array_equal(np.vstack(chunks), _design(table)[complete])


def _ols_of(table: dict[str, np.ndarray], **settings: object) -> streamed_fits.StreamedFit:
    """`ols_fit` on `table`'s numeric Target and Predictors, with HC3 errors unless
    `settings` say otherwise."""
    arguments = {"levels": {"site": SITE_LEVELS}, "standard_errors": "HC3"} | settings
    return streamed_fits.ols_fit(table["numeric"], _predictors(table), **arguments, level=0.95)


@pytest.mark.parametrize(("settings", "message"), [
    ({"standard_errors": "HC1"}, "standard errors"),
    ({"standard_errors": "clustered"}, "clusters"),
    ({"clusters": np.zeros(400, dtype=int)}, "clustered"),
    ({"standard_errors": "clustered", "clusters": np.zeros(399, dtype=int)}, "rows"),
    ({"levels": {"region": ["a", "b"]}}, "region"),
])
def test_ols_refuses_a_request_it_cant_fit(settings: dict[str, object], message: str) -> None:
    with pytest.raises(Refused, match=message):
        _ols_of(_table(400, seed=10), **settings)


def test_a_fit_with_no_more_complete_rows_than_terms_is_refused() -> None:
    table = _table(400, seed=18)
    table["x1"][5:] = np.nan
    with pytest.raises(Refused, match="no more complete rows"):
        _ols_of(table)


def test_clustered_errors_with_every_row_in_one_cluster_are_refused() -> None:
    with pytest.raises(Refused, match="one cluster"):
        _ols_of(_table(400, seed=19), standard_errors="clustered",
                clusters=np.zeros(400, dtype=int))


def test_hc3_with_a_row_that_alone_sets_a_coefficient_is_refused() -> None:
    table = _table(400, seed=20)
    table["site"][table["site"] == 2] = 1
    table["site"][7] = 2
    with pytest.raises(Refused, match="alone fixes one of the model.s coefficients"):
        _ols_of(table)


def test_a_predictor_named_clusters_is_still_checked_for_its_rows() -> None:
    table = _table(400, seed=21)
    predictors = _predictors(table) | {"clusters": np.zeros(399)}
    with pytest.raises(Refused, match="'clusters' has 399 rows"):
        streamed_fits.ols_fit(table["numeric"], predictors, levels={"site": SITE_LEVELS},
                              standard_errors="clustered", clusters=table["day"], level=0.95)


def test_a_term_that_is_a_combination_of_others_is_refused_by_name() -> None:
    table = _table(400, seed=11)
    predictors = _predictors(table) | {"x1 doubled": 2.0 * table["x1"]}
    with pytest.raises(Refused, match="'x1 doubled' is a combination"):
        streamed_fits.ols_fit(table["numeric"], predictors, levels={"site": SITE_LEVELS},
                              standard_errors="classical", level=0.95)


def test_a_level_no_row_has_is_refused_by_name() -> None:
    table = _table(400, seed=12)
    with pytest.raises(Refused, match="'site=east'"):
        streamed_fits.ols_fit(table["numeric"], _predictors(table),
                              levels={"site": SITE_LEVELS + ["east"]},
                              standard_errors="classical", level=0.95)


def test_a_category_coded_beyond_its_levels_is_refused() -> None:
    table = _table(400, seed=13)
    table["site"][10] = 3
    with pytest.raises(Refused, match="site"):
        _ols_of(table)


@pytest.mark.parametrize(("family", "bad_value"), [
    ("Logit", 2.0), ("Poisson", -1.0), ("negative binomial", 0.5), ("Gamma", 0.0)])
def test_a_glm_refuses_a_target_its_family_cant_model(family: str, bad_value: float) -> None:
    table = _table(400, seed=14)
    table[family][3] = bad_value
    with pytest.raises(Refused, match="Target"):
        streamed_fits.glm_fit(family, table[family], _predictors(table),
                              levels={"site": SITE_LEVELS}, standard_errors="classical",
                              level=0.95)


@pytest.mark.parametrize(("family", "standard_errors", "message"), [
    ("Probit", "classical", "Probit"),
    ("Logit", "HC3", "standard errors"),
])
def test_a_glm_refuses_a_family_or_errors_it_doesn_t_fit(family: str, standard_errors: str,
                                                          message: str) -> None:
    table = _table(400, seed=15)
    with pytest.raises(Refused, match=message):
        streamed_fits.glm_fit(family, table["Logit"], _predictors(table),
                              levels={"site": SITE_LEVELS}, standard_errors=standard_errors,
                              level=0.95)


def test_a_logit_whose_predictor_splits_yes_from_no_is_refused_as_unsettled() -> None:
    table = _table(400, seed=16)
    separated = (table["x1"] > 0).astype(float)
    with pytest.raises(Refused, match="didn't settle"):
        streamed_fits.glm_fit("Logit", separated, {"x1": table["x1"]},
                              standard_errors="classical", level=0.95)


@pytest.mark.parametrize("model", ["OLS", "Poisson"])
def test_a_streamed_fit_states_that_it_read_every_row(model: str) -> None:
    table = _table(2000, seed=17)
    table["x1"][::10] = np.nan
    if model == "OLS":
        fit = _ols_of(table)
    else:
        fit = streamed_fits.glm_fit("Poisson", table["Poisson"], _predictors(table),
                                    levels={"site": SITE_LEVELS}, standard_errors="HC0",
                                    level=0.95)
    assert (fit.population, fit.size, fit.method, fit.seed) == (2000, 2000, "every row", None)
    assert (fit.rows_used, fit.rows_left_out) == (1800, 200)


def test_a_fit_that_can_t_stream_is_given_a_seeded_sample_of_200_000_rows() -> None:
    sample = streamed_fits.sample_for_fit(1_000_000, seed=20261203)
    assert (sample.population, sample.size, sample.seed) == (1_000_000, 200_000, 20261203)
    assert "sample" in sample.method
    assert len(np.unique(sample.rows)) == 200_000
    again = streamed_fits.sample_for_fit(1_000_000, seed=20261203)
    np.testing.assert_array_equal(sample.rows, again.rows)


def test_a_fit_on_no_more_rows_than_the_sample_reads_every_row() -> None:
    sample = streamed_fits.sample_for_fit(150_000, seed=1)
    assert (sample.population, sample.size, sample.method) == (150_000, 150_000, "every row")


def _cached_columns(folder: Path, rows: int) -> dict[str, np.ndarray]:
    """`_table`'s columns written as `.npy` files in `folder` a slice at a time and mapped
    back without being read, as the column cache holds them, so the rows never sit in memory
    at once."""
    names = ["x1", "x2", "site", "day", "numeric", "Logit"]
    first = _table(10, seed=0)
    files = {name: np.lib.format.open_memmap(folder / f"{name}.npy", mode="w+",
                                             dtype=first[name].dtype, shape=(rows,))
             for name in names}
    for start in range(0, rows, 100_000):
        part = _table(min(100_000, rows - start), seed=start)
        for name in names:
            files[name][start:start + len(part[name])] = part[name]
    for column in files.values():
        column.flush()
    return {name: np.load(folder / f"{name}.npy", mmap_mode="r") for name in names}


def _peak_bytes_of_fit(columns: dict[str, np.ndarray], model: str) -> int:
    """The most memory Python and numpy held at once while fitting `model` on `columns`."""
    tracemalloc.start()
    tracemalloc.reset_peak()
    if model == "OLS":
        streamed_fits.ols_fit(columns["numeric"], _predictors(columns),
                              levels={"site": SITE_LEVELS}, standard_errors="HC3",
                              chunk_rows=20_000, level=0.95)
    else:
        streamed_fits.glm_fit("Logit", columns["Logit"], _predictors(columns),
                              levels={"site": SITE_LEVELS}, standard_errors="clustered",
                              clusters=columns["day"], chunk_rows=20_000, level=0.95)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return peak


@pytest.mark.scaling
@pytest.mark.parametrize("model", ["OLS", "Logit"])
def test_memory_stays_flat_as_the_rows_grow(model: str, tmp_path: Path) -> None:
    # Ten times the rows: the peak stays that of one chunk, far below the design's size
    # (1,000,000 rows × 5 terms × 8 bytes = 40 MB) that statsmodels would hold several of.
    (tmp_path / "small").mkdir()
    (tmp_path / "large").mkdir()
    small = _peak_bytes_of_fit(_cached_columns(tmp_path / "small", 100_000), model)
    large = _peak_bytes_of_fit(_cached_columns(tmp_path / "large", 1_000_000), model)
    assert large < 1.2 * small + 1_000_000
    assert large < 10_000_000


def test_a_yes_no_target_coded_as_the_cache_codes_it_leaves_out_its_missing_rows() -> None:
    # The column cache codes a yes/no column 0 and 1, missing as -1.
    table = _table(4000, seed=22)
    codes = table["Logit"].astype(np.int8)
    codes[::13] = -1
    table["x2"][4::23] = np.nan
    fit = streamed_fits.glm_fit("Logit", codes, _predictors(table),
                                levels={"site": SITE_LEVELS}, standard_errors="classical",
                                chunk_rows=600, level=0.95)
    complete = (codes >= 0) & ~np.isnan(table["x2"])
    full = sm.GLM(codes[complete].astype(float), _design(table)[complete],
                  family=sm.families.Binomial()).fit(tol=1e-12, tol_criterion="params")
    np.testing.assert_allclose(fit.coefficients, full.params, rtol=1e-8, atol=1e-12)
    np.testing.assert_allclose(fit.standard_errors, full.bse, rtol=1e-8)
    assert fit.rows_left_out == 4000 - int(complete.sum())


def test_every_record_here_is_frozen_and_built_by_name() -> None:
    records = [value for value in vars(streamed_fits).values()
               if isinstance(value, type) and dataclasses.is_dataclass(value)
               and value.__module__ == streamed_fits.__name__]
    loose = [record.__name__ for record in records
             if not record.__dataclass_params__.frozen
             or not all(field.kw_only for field in dataclasses.fields(record))]
    assert records
    assert loose == []


@pytest.mark.parametrize("level", [0.90, 0.99])
def test_each_fit_s_intervals_are_statsmodels_at_the_level(level: float) -> None:
    table = _table(5000, seed=1)
    fit = streamed_fits.ols_fit(table["numeric"], _predictors(table),
                                levels={"site": SITE_LEVELS}, standard_errors="classical",
                                chunk_rows=700, level=level)
    interval = sm.OLS(table["numeric"], _design(table)).fit().conf_int(1 - level)
    np.testing.assert_allclose(fit.interval_low, interval[:, 0], rtol=1e-8)
    np.testing.assert_allclose(fit.interval_high, interval[:, 1], rtol=1e-8)
    fit = streamed_fits.glm_fit("Poisson", table["Poisson"], _predictors(table),
                                levels={"site": SITE_LEVELS}, standard_errors="classical",
                                chunk_rows=700, level=level)
    interval = sm.GLM(table["Poisson"], _design(table), family=STATSMODELS_FAMILIES[
        "Poisson"]).fit(tol=1e-12, tol_criterion="params").conf_int(1 - level)
    np.testing.assert_allclose(fit.interval_low, interval[:, 0], rtol=1e-8, atol=1e-12)
    np.testing.assert_allclose(fit.interval_high, interval[:, 1], rtol=1e-8, atol=1e-12)


# --- A single coefficient, one-sided, for a declared hypothesis -------------------------------


@pytest.mark.parametrize("direction", ["greater", "less"])
def test_a_single_coefficient_s_one_sided_form_is_scipy_s_slope_test(direction: str) -> None:
    rng = np.random.default_rng(4)
    x = rng.normal(0.0, 1.0, 400)
    y = 2.0 + 0.3 * x + rng.normal(0.0, 1.5, 400)
    fit = streamed_fits.ols_fit(y, {"x": x}, standard_errors="classical", level=0.95)
    slope = stats.linregress(x, y, alternative=direction)
    reach = stats.t(398).ppf(0.95) * slope.stderr
    bound = slope.slope - reach if direction == "greater" else slope.slope + reach
    p_value, one_sided_bound = streamed_fits.one_sided_coefficient(
        fit, "x", direction=direction, level=0.95)
    assert p_value == pytest.approx(slope.pvalue, rel=1e-8)
    assert one_sided_bound == pytest.approx(bound, rel=1e-8)


@pytest.mark.parametrize("direction", ["greater", "less"])
def test_a_glm_coefficient_s_one_sided_form_reads_the_normal(direction: str) -> None:
    table = _table(5000, seed=6)
    fit = streamed_fits.glm_fit("Logit", table["Logit"], _predictors(table),
                                levels={"site": SITE_LEVELS}, standard_errors="classical",
                                level=0.90)
    full = sm.GLM(table["Logit"], _design(table), family=STATSMODELS_FAMILIES["Logit"]).fit(
        tol=1e-12, tol_criterion="params")
    z = full.params[1] / full.bse[1]
    reach = stats.norm.ppf(0.90) * full.bse[1]
    expected = ((stats.norm.sf(z), full.params[1] - reach) if direction == "greater"
                else (stats.norm.cdf(z), full.params[1] + reach))
    assert streamed_fits.one_sided_coefficient(fit, "x1", direction=direction,
                                               level=0.90) == pytest.approx(expected, rel=1e-6)


@pytest.mark.parametrize("family", ["OLS", "Logit"])
def test_only_generated_aliases_leave_the_identifiable_fit_unchanged(family: str) -> None:
    table = _table(600, seed=74)
    x = table["x1"]
    original = {"x": x}
    duplicated = {"x": x, "copy": 2 * x, "constant_marker": np.zeros(len(x))}
    expected = _alias_fit(family, table, original)
    with pytest.raises(Refused, match="combination"):
        _alias_fit(family, table, duplicated)
    with pytest.raises(Refused, match="combination"):
        _alias_fit(family, table, duplicated, generated=frozenset({"constant_marker"}))
    generated = frozenset({"copy", "constant_marker"})
    fitted = _alias_fit(family, table, duplicated, generated=generated)
    assert fitted.aliased_terms == ("copy", "constant_marker")
    np.testing.assert_allclose(fitted.coefficients[:2], expected.coefficients,
                               rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(fitted.standard_errors[:2], expected.standard_errors,
                               rtol=1e-12, atol=1e-12)
    assert np.isnan(fitted.standard_errors[2:]).all()
    np.testing.assert_array_equal(fitted.coefficients[2:], [0, 0])


def _alias_fit(family: str, rows: dict[str, np.ndarray], predictors: dict[str, np.ndarray], *,
               generated: frozenset[str] = frozenset()) -> streamed_fits.StreamedFit:
    """Fit the same test design by OLS or Logit."""
    if family == "OLS":
        return streamed_fits.ols_fit(rows["numeric"], predictors, standard_errors="HC3",
                                    level=0.95, generated=generated)
    return streamed_fits.glm_fit(family, rows[family], predictors, standard_errors="HC0",
                                level=0.95, generated=generated)


def test_a_generated_alias_does_not_hide_a_supplied_hc3_singleton() -> None:
    rows = _table(600, seed=74)
    singleton = np.zeros(600)
    singleton[-1] = 1
    predictors = {"supplied": singleton, "generated": 2 * singleton}
    with pytest.raises(Refused, match="One row alone"):
        _alias_fit("OLS", rows, predictors, generated=frozenset({"generated"}))
    predictors["generated"] = rows["x1"]
    with pytest.raises(Refused, match="One row alone"):
        _alias_fit("OLS", rows, predictors, generated=frozenset({"generated"}))
    predictors = {"supplied": rows["x1"], "generated": singleton}
    fitted = _alias_fit("OLS", rows, predictors, generated=frozenset({"generated"}))
    assert np.isfinite(fitted.coefficients).all()
    assert np.isnan(fitted.standard_errors).all()
