"""Fits that read every row in chunks and hold only a small state, since statsmodels has no
streaming fit and its own fits need several copies of the rows at once (measured at +336 MiB
to +1,783 MiB on a 168 MiB design).

- `ols_fit`: least squares by incremental QR, with classical, HC3 or clustered standard
  errors, the robust ones from a second pass over the rows.
- `glm_fit`: Logit, Poisson, negative binomial and Gamma models by iteratively reweighted least
  squares, one pass over the rows per iteration.
- `design_chunks`: the design a fit reads, chunk by chunk, for predictions made from its
  coefficients, such as a standardized share.
- `sample_for_fit`: the seeded 200,000-row sample a fit that can't stream is given instead,
  such as a multinomial, ordered or quantile model or HistGradientBoosting.
- `one_sided_coefficient`: a single coefficient's one-sided p-value and bound, for a declared
  hypothesis's direction, "greater" or "less".

Each fit gives what statsmodels' summary gives for explanation (coefficients, standard errors,
intervals at the confidence `level` it is given, exact p-values, degrees of freedom, rows used)
and states the rows it read: N, n, how they were chosen and the seed, as every fit in a Report
does. A row missing its Target, a Predictor or its cluster is left out of the fit and counted.

The columns come as the column cache holds them (`cache.cached_column`): a measure as float64,
missing as NaN; a category as integer codes into its levels, missing as -1. A column named in
`levels` is a category: each of its levels but the first becomes a 0/1 term, named
`"<column>=<level>"`, against the first.

"Cluster" here is the statistical sense, as in clustered standard errors: rows that share a
value of one column, such as a day, and may move together. It is not a Segment found by
clustering. Clustered standard errors hold each cluster's running sum, k values a cluster,
beside the k×k state: small for days, but a column with a value per row would hold a copy of
the rows' scores.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, replace
from typing import Protocol

import numpy as np
from scipy import linalg, special, stats

from .cache import stated_sample
from .effect_sizes import GREATER, LESS
from .intervals import interval_ends_of
from .records import Sample
from .refusals import refuse
from .text import number_text

# How many rows a fit that can't stream is given, drawn at random with a stated seed.
SAMPLE_ROWS = 200_000
# How many values one chunk's design holds at most, a constant and every term of each row:
# 8 MB of float64, so a chunk and the few working copies a pass makes of it stay small.
CHUNK_VALUES = 1_000_000
# The fewest rows a chunk holds, however many terms a model has.
FEWEST_CHUNK_ROWS = 1_000
# A term whose part not explained by the terms before it is smaller than this share of its
# own size is taken as a combination of them.
COLLINEAR_SHARE = 1e-8
# The GLM families `glm_fit` fits, each with the link statsmodels' summary would name: the
# logit link for Logit, the log link for the other three.
FAMILIES = ("Logit", "Poisson", "negative binomial", "Gamma")
# The most passes over the rows a GLM's iterations may take before it is refused as unsettled.
MOST_PASSES = 100
# An iteration has settled when no coefficient moves by more than this share of the largest.
SETTLED_SHARE = 1e-10
# The standard errors each kind of fit gives.
OLS_STANDARD_ERRORS = ("classical", "HC3", "clustered")
GLM_STANDARD_ERRORS = ("classical", "HC0", "clustered")
# How close to 0 or 1 a Logit's mean may come, as statsmodels' logit link clips it, so a
# Predictor that splits yes from no runs the coefficients off without dividing by zero.
CLOSEST_TO_EDGE = float(np.finfo(np.float64).eps)


@dataclass(frozen=True, kw_only=True)
class StreamedFit:
    """One fitted model, with what statsmodels' summary gives for explanation.

    `terms` names each coefficient in order, "constant" first; `coefficients`,
    `standard_errors`, `statistics` (each coefficient over its standard error), `p_values` and
    the interval at the run's confidence level from `interval_low` to `interval_high` follow
    that order, and so do the rows and columns of `covariance`, the coefficients' covariance,
    whose diagonal's square roots are the standard errors. `standard_error_kind` is "classical",
    "HC3", "HC0" or "clustered". Each p-value and interval comes from the t distribution with
    `t_df` degrees of freedom, or from the normal distribution where `t_df` is None.
    `residual_df` is the rows used less the terms; `clusters` the number of clusters for
    clustered standard
    errors, else None.

    The rows: `population` (N) rows were offered, `size` (n) of them read, chosen as `method`
    says with `seed` (None when every row was read); `rows_used` had every value the model
    needs and `rows_left_out` missed one. `dispersion` is the residual variance for least
    squares, the estimated scale for Gamma and 1 otherwise; `alpha` is the negative binomial's
    overdispersion, else None; `r_squared` is least squares' share of the Target's variation
    explained, else None; `passes` counts the passes over the rows.
    """

    model: str
    terms: list[str]
    coefficients: np.ndarray
    standard_errors: np.ndarray
    covariance: np.ndarray
    statistics: np.ndarray
    p_values: np.ndarray
    interval_low: np.ndarray
    interval_high: np.ndarray
    standard_error_kind: str
    t_df: int | None
    residual_df: int
    clusters: int | None
    population: int
    size: int
    method: str
    seed: int | None
    rows_used: int
    rows_left_out: int
    dispersion: float
    alpha: float | None
    r_squared: float | None
    passes: int
    aliased_terms: tuple[str, ...] = ()


@dataclass(frozen=True, kw_only=True)
class _Chunk:
    """One chunk's complete rows: the design (a constant, then each term), the Target, and
    each row's cluster, or None; and how many of the chunk's rows missed a value."""

    design: np.ndarray
    target: np.ndarray
    clusters: np.ndarray | None
    rows_left_out: int


@dataclass(frozen=True, kw_only=True)
class _FinalSums:
    """What a GLM's last pass, at its settled coefficients, adds up over the rows: the
    triangle R of the weighted design (RᵀR is the expected information, XᵀWX), the Pearson
    sum of squared residuals each over its variance, and the rows used and left out; and for
    robust standard errors, the observed information (the negative of the log-likelihood's
    second derivatives, at dispersion 1), the sum over rows of each row's score times its
    transpose (HC0's middle), and each cluster's summed scores."""

    triangle: np.ndarray
    pearson_sum: float
    observed_information: np.ndarray
    middle: np.ndarray
    cluster_sums: dict[object, np.ndarray]
    rows_used: int
    rows_left_out: int


def sample_for_fit(population: int, seed: int) -> Sample:
    """The rows a fit that can't stream is fitted on, out of `population` rows: SAMPLE_ROWS
    of them drawn at random by `cache.stated_sample` with `seed`, or every row when there are
    no more. The sample holds the N, n, method and seed the Report states beside the fit."""
    return stated_sample(population, SAMPLE_ROWS, seed)


def ols_fit(target: np.ndarray, predictors: dict[str, np.ndarray], *,
            standard_errors: str, level: float, levels: dict[str, list[str]] | None = None,
            clusters: np.ndarray | None = None, chunk_rows: int | None = None,
            generated: frozenset[str] = frozenset()) -> StreamedFit:
    """Least squares of `target` on a constant and `predictors`, reading the rows in chunks,
    each coefficient's interval at confidence `level`.

    `standard_errors` is "classical", "HC3" (each row's squared residual inflated by its
    leverage, robust to a spread that changes from row to row), or "clustered", robust to
    rows that share a cluster, such as a day, moving together: `clusters` gives each row's
    cluster. Classical and HC3 p-values use the t distribution with the residual degrees of
    freedom, clustered ones with one less than the clusters. `levels` names the category
    columns among `predictors`, each with its levels in code order. `chunk_rows` sets how many
    rows a chunk holds; the Toolbox picks it from the number of terms when it is None.
    """
    if levels is None:
        levels = {}
    _check_fit_request(standard_errors, OLS_STANDARD_ERRORS, target, predictors, levels,
                       clusters)
    terms = _terms_in(predictors, levels)
    rows_per_chunk = _chunk_rows_of(len(terms), chunk_rows)
    triangle, rows_used, rows_left_out = _least_squares_triangle(
        target, predictors, levels, clusters, rows_per_chunk)
    all_terms = terms
    selected = independent_generated_terms(
        triangle[:, :-1], list(predictors), levels, generated)
    if selected is not None:
        terms = [all_terms[index] for index in selected]
        triangle = _merged_triangle(np.empty((0, len(terms) + 1)),
                                    triangle[:, [*selected, -1]])
    coefficients, inverse = _solution_of(triangle, terms)
    residual_df = rows_used - len(terms)
    residual_sum = float(triangle[-1, -1] ** 2)
    total_sum = float(np.sum(triangle[1:, -1] ** 2))
    dispersion = residual_sum / residual_df
    covariance = dispersion * inverse
    t_df = residual_df
    cluster_count = None
    passes = 1
    if standard_errors in ("HC3", "clustered"):
        original = None
        if standard_errors == "HC3" and generated:
            flags = _generated_term_flags(list(predictors), levels, generated)
            if selected is not None:
                flags = flags[selected]
            if flags.any():
                original = _original_hc3_design(triangle, terms, flags)
        middle, cluster_sums = _least_squares_middle(
            target, predictors, levels, clusters, rows_per_chunk, coefficients, inverse,
            selected, original=original)
        if cluster_sums is not None:
            cluster_count = len(cluster_sums)
            t_df = cluster_count - 1
            covariance = _clustered_sandwich_of(inverse, cluster_sums, rows_used, len(terms))
        else:
            covariance = (np.full_like(inverse, np.nan) if middle is None
                          else _sandwich_of(inverse, middle))
        passes = 2
    fit = _fit_of(
        model="OLS", terms=terms, coefficients=coefficients, covariance=covariance,
        standard_error_kind=standard_errors, t_df=t_df, residual_df=residual_df,
        clusters=cluster_count, population=len(target), rows_used=rows_used,
        rows_left_out=rows_left_out, dispersion=dispersion, alpha=None,
        r_squared=1.0 - residual_sum / total_sum, passes=passes, level=level)
    return _restore_aliased_terms(fit, all_terms, selected)


def _least_squares_middle(target: np.ndarray, predictors: dict[str, np.ndarray],
                          levels: dict[str, list[str]], clusters: np.ndarray | None,
                          rows_per_chunk: int, coefficients: np.ndarray,
                          inverse: np.ndarray, selected: list[int] | None, *,
                          original: tuple[np.ndarray, np.ndarray] | None
                          ) -> tuple[np.ndarray | None, np.ndarray | None]:
    """What least squares' robust sandwich is made of, from a second pass over the rows once
    the coefficients are known. Without clusters it is HC3's middle, and None for the
    clusters: the sum over rows of x xᵀ e² / (1 - h)², where e is the row's residual and h its
    leverage, x (XᵀX)⁻¹ xᵀ. With them it is None for the middle and each cluster's summed
    x e, one row a cluster."""
    middle = np.zeros_like(inverse)
    cluster_sums: dict[object, np.ndarray] = {}
    defined = True
    for chunk in _row_chunks(target, predictors, levels, clusters, rows_per_chunk, selected):
        residuals = chunk.target - chunk.design @ coefficients
        if chunk.clusters is None:
            leverages = np.einsum("ij,jk,ik->i", chunk.design, inverse, chunk.design)
            singleton = leverages >= 1.0 - COLLINEAR_SHARE
            if singleton.any():
                _check_supplied_leverage(chunk.design, singleton, leverages, original)
                defined = False
            if not defined:
                continue
            scores = chunk.design * (residuals / (1.0 - leverages))[:, np.newaxis]
            middle += scores.T @ scores
        else:
            scores = chunk.design * residuals[:, np.newaxis]
            _add_cluster_sums(cluster_sums, chunk.clusters, scores)
    if clusters is None:
        return middle if defined else None, None
    return None, _stacked(cluster_sums)


def _original_hc3_design(triangle: np.ndarray, terms: list[str], generated: np.ndarray
                         ) -> tuple[np.ndarray, np.ndarray]:
    """Recover the supplied terms' inverse cross-product on the same complete rows."""
    supplied = np.flatnonzero(~generated)
    named = [terms[index] for index in supplied]
    design = triangle[:, np.r_[supplied, -1]]
    reduced = _merged_triangle(np.empty((0, len(named) + 1)), design)
    _, inverse = _solution_of(reduced, named)
    return supplied, inverse


def _check_supplied_leverage(design: np.ndarray, singleton: np.ndarray, leverages: np.ndarray,
                             original: tuple[np.ndarray, np.ndarray] | None) -> None:
    """Refuse if an original term alone can fix a coefficient on a single row."""
    if original is None:
        _check_no_row_sets_a_coefficient(leverages)
        return
    columns, inverse = original
    supplied = design[np.ix_(singleton, columns)]
    original_leverage = np.einsum("ij,jk,ik->i", supplied, inverse, supplied)
    _check_no_row_sets_a_coefficient(original_leverage)


def _check_no_row_sets_a_coefficient(leverages: np.ndarray) -> None:
    """Refuse HC3 standard errors when a row's leverage is 1: that row alone sets a
    coefficient, such as the only row of a category's level, so its residual is 0 and HC3
    would divide by zero."""
    if (leverages >= 1.0 - COLLINEAR_SHARE).any():
        refuse("One row alone fixes one of the model's coefficients (such as the only row "
               "with one level of a category), so HC3 standard errors, which allow the spread "
               "to change from row to row, can't be worked out. Merge that level into "
               "another, leave it out, or ask for classical standard errors.")


def _add_cluster_sums(cluster_sums: dict[object, np.ndarray], labels: np.ndarray,
                      scores: np.ndarray) -> None:
    """Add each row's `scores` into its cluster's running sum in `cluster_sums`, keyed by the
    cluster's label, so a cluster split across chunks sums whole."""
    unique, which = np.unique(labels, return_inverse=True)
    sums = np.zeros((len(unique), scores.shape[1]))
    np.add.at(sums, which, scores)
    for label, row_sum in zip(unique.tolist(), sums, strict=True):
        if label in cluster_sums:
            cluster_sums[label] += row_sum
        else:
            cluster_sums[label] = row_sum


def _stacked(cluster_sums: dict[object, np.ndarray]) -> np.ndarray:
    """Each cluster's summed scores, one row a cluster."""
    return np.array(list(cluster_sums.values()))


def _sandwich_of(bread: np.ndarray, middle: np.ndarray) -> np.ndarray:
    """The robust covariance bread × middle × bread."""
    return bread @ middle @ bread


def _clustered_sandwich_of(bread: np.ndarray, cluster_sums: np.ndarray, rows_used: int,
                           term_count: int) -> np.ndarray:
    """The clustered covariance bread × middle × bread, the middle the sum over clusters of
    the outer product of each cluster's summed scores (`cluster_sums`, one row a cluster),
    scaled by the small-sample correction G/(G-1) × (n-1)/(n-k) for G clusters, n rows and k
    terms, as statsmodels and Stata scale it (Cameron and Miller 2015). It is worked out as
    Hᵀ H, H each cluster's sums times the bread, so each variance is a sum of squares: where
    the clusters leave a coefficient no spread at all, such as two clusters each with one
    value of the predictor, rounding can't take its variance below 0."""
    cluster_count = len(cluster_sums)
    if cluster_count < 2:
        refuse("Every complete row is in one cluster (one group of rows that may move "
               "together, such as one day's rows), so clustered standard errors can't be "
               "worked out. Give clusters that split the rows, such as each row's day, or ask "
               "for other standard errors.")
    correction = (cluster_count / (cluster_count - 1)
                  * (rows_used - 1) / (rows_used - term_count))
    half = cluster_sums @ bread
    return correction * (half.T @ half)


def glm_fit(family: str, target: np.ndarray, predictors: dict[str, np.ndarray], *,
            standard_errors: str, level: float, levels: dict[str, list[str]] | None = None,
            clusters: np.ndarray | None = None, chunk_rows: int | None = None,
            generated: frozenset[str] = frozenset()) -> StreamedFit:
    """A generalized linear model of `target` on a constant and `predictors`, by iteratively
    reweighted least squares, one pass over the rows per iteration, until the coefficients
    settle; then one more pass for the standard errors. Each coefficient's interval is at
    confidence `level`.

    `family` is one of FAMILIES: "Logit" for a yes/no Target coded 0 and 1, "Poisson" for
    counts, "negative binomial" for counts more spread out than Poisson's (its overdispersion,
    alpha, is estimated with the coefficients, by maximum likelihood), or "Gamma" for a
    positive measure. `standard_errors` is "classical", "HC0" (robust to a model whose
    variance is wrong) or "clustered" by `clusters`, as in `ols_fit`. Classical and HC0
    p-values use the normal distribution, as statsmodels' do; clustered ones the t
    distribution with one less than the clusters. `levels` and `chunk_rows` are as in
    `ols_fit`.
    """
    if levels is None:
        levels = {}
    if family not in FAMILIES:
        refuse(f"There is no streamed GLM of the family {family!r}. The families are "
               f"{', '.join(FAMILIES)}.")
    _check_fit_request(standard_errors, GLM_STANDARD_ERRORS, target, predictors, levels,
                       clusters)
    terms = _terms_in(predictors, levels)
    rows_per_chunk = _chunk_rows_of(len(terms), chunk_rows)
    all_terms = terms
    selected = None
    if generated:
        triangle, _, _ = _least_squares_triangle(target, predictors, levels, clusters,
                                                  rows_per_chunk)
        selected = independent_generated_terms(
            triangle[:, :-1], list(predictors), levels, generated)
        if selected is not None:
            terms = [all_terms[index] for index in selected]
    coefficients, alpha, passes = _irls_solution(family, target, predictors, levels,
                                                 clusters, rows_per_chunk, terms, selected)
    final = _final_sums_of(family, target, predictors, levels, clusters, rows_per_chunk,
                            coefficients, alpha, selected)
    residual_df = final.rows_used - len(terms)
    dispersion = 1.0
    if family == "Gamma":
        dispersion = final.pearson_sum / residual_df
    _, inverse = _solution_of(final.triangle, terms)
    covariance = dispersion * inverse
    t_df = None
    cluster_count = None
    if standard_errors == "HC0":
        covariance = _sandwich_of(np.linalg.inv(final.observed_information), final.middle)
    if standard_errors == "clustered":
        cluster_count = len(final.cluster_sums)
        covariance = _clustered_sandwich_of(np.linalg.inv(final.observed_information),
                                            _stacked(final.cluster_sums), final.rows_used,
                                            len(terms))
        t_df = cluster_count - 1
    model_alpha = None
    if family == "negative binomial":
        model_alpha = alpha
    fit = _fit_of(
        model=family, terms=terms, coefficients=coefficients, covariance=covariance,
        standard_error_kind=standard_errors, t_df=t_df, residual_df=residual_df,
        clusters=cluster_count, population=len(target), rows_used=final.rows_used,
        rows_left_out=final.rows_left_out, dispersion=dispersion, alpha=model_alpha,
        r_squared=None, passes=passes + 1 + int(bool(generated)), level=level)
    return _restore_aliased_terms(fit, all_terms, selected)


def _irls_solution(family: str, target: np.ndarray, predictors: dict[str, np.ndarray],
                   levels: dict[str, list[str]], clusters: np.ndarray | None,
                   rows_per_chunk: int, terms: list[str], selected: list[int] | None
                   ) -> tuple[np.ndarray, float, int]:
    """The GLM's settled coefficients, its alpha (1 but for the negative binomial), and the
    passes taken. Each pass solves one weighted least squares from the rows; for the negative
    binomial it also takes one Newton step in log alpha, so both settle together at their
    joint maximum likelihood."""
    coefficients = None
    log_alpha = 0.0
    for passes in range(1, MOST_PASSES + 1):
        triangle, alpha_slope, alpha_curve = _iteration_sums(
            family, target, predictors, levels, clusters, rows_per_chunk, coefficients,
            float(np.exp(log_alpha)), len(terms), selected)
        new_coefficients, _ = _solution_of(triangle, terms)
        alpha_step = 0.0
        if family == "negative binomial" and coefficients is not None:
            alpha_step = _log_alpha_step(alpha_slope, alpha_curve)
        settled = (coefficients is not None
                   and _has_settled(coefficients, new_coefficients, alpha_step))
        coefficients = new_coefficients
        log_alpha += alpha_step
        if settled:
            return coefficients, float(np.exp(log_alpha)), passes
    refuse(f"The {family} model didn't settle in {MOST_PASSES} passes over the rows. A "
           "Predictor may split the Target's values perfectly (for a yes/no Target, every yes "
           "on one side), or, for the negative binomial, the counts may be no more spread out "
           "than Poisson's, so fit the Poisson model instead.")


def _has_settled(old: np.ndarray, new: np.ndarray, alpha_step: float) -> bool:
    """Whether one iteration moved no coefficient, nor log alpha, by more than SETTLED_SHARE
    of the largest coefficient (or of 1, when every coefficient is smaller)."""
    largest = max(1.0, float(np.max(np.abs(new))))
    return bool(np.max(np.abs(new - old)) <= SETTLED_SHARE * largest
                and abs(alpha_step) <= SETTLED_SHARE)


def _iteration_sums(family: str, target: np.ndarray, predictors: dict[str, np.ndarray],
                    levels: dict[str, list[str]], clusters: np.ndarray | None,
                    rows_per_chunk: int, coefficients: np.ndarray | None,
                    alpha: float, term_count: int, selected: list[int] | None
                    ) -> tuple[np.ndarray, float, float]:
    """One iteration's pass over the rows: the triangle R of the weighted design and working
    response, [√w X, √w z], whose solution is the next coefficients; and for the negative
    binomial, the first and second derivatives of the log-likelihood in log alpha at the
    current means. The first pass, with no coefficients yet, starts from means near the
    Target's own values, as statsmodels does."""
    triangle = np.zeros((0, term_count + 1))
    alpha_slope = 0.0
    alpha_curve = 0.0
    for chunk in _row_chunks(target, predictors, levels, clusters, rows_per_chunk, selected):
        if coefficients is None:
            _check_target_values(family, chunk.target)
            mean = _starting_mean_of(family, chunk.target)
            linear = _linear_of(family, mean)
        else:
            linear = chunk.design @ coefficients
            mean = _mean_of(family, linear)
        slope = _link_slope_of(family, mean)
        weights = 1.0 / (slope**2 * _variance_of(family, mean, alpha))
        working = linear + (chunk.target - mean) * slope
        root = np.sqrt(weights)
        block = np.column_stack([chunk.design * root[:, np.newaxis], working * root])
        triangle = _merged_triangle(triangle, block)
        if family == "negative binomial" and coefficients is not None:
            chunk_slope, chunk_curve = _alpha_derivatives_of(chunk.target, mean, alpha)
            alpha_slope += chunk_slope
            alpha_curve += chunk_curve
    return triangle, alpha_slope, alpha_curve


def _final_sums_of(family: str, target: np.ndarray, predictors: dict[str, np.ndarray],
                   levels: dict[str, list[str]], clusters: np.ndarray | None,
                   rows_per_chunk: int, coefficients: np.ndarray, alpha: float,
                   selected: list[int] | None) -> _FinalSums:
    """The last pass over the rows, at the settled coefficients: everything the standard
    errors need. A row's score is x (y - μ) / (g'(μ) V(μ)), for the link g and variance V;
    its observed information is x xᵀ w (1 + (y - μ) c / (g'(μ) V(μ))), where w is its IRLS
    weight and c = V(μ) g''(μ) + V'(μ) g'(μ), which is 0 for Logit and Poisson, alpha for
    the negative binomial and 1 for Gamma on the log link (as statsmodels' GLM works them)."""
    term_count = len(coefficients)
    triangle = np.zeros((0, term_count + 1))
    pearson_sum = 0.0
    observed_information = np.zeros((term_count, term_count))
    middle = np.zeros((term_count, term_count))
    cluster_sums: dict[object, np.ndarray] = {}
    rows_used = 0
    rows_left_out = 0
    for chunk in _row_chunks(target, predictors, levels, clusters, rows_per_chunk, selected):
        mean = _mean_of(family, chunk.design @ coefficients)
        variance = _variance_of(family, mean, alpha)
        slope = _link_slope_of(family, mean)
        weights = 1.0 / (slope**2 * variance)
        root = np.sqrt(weights)
        block = np.column_stack([chunk.design * root[:, np.newaxis], np.zeros(len(mean))])
        triangle = _merged_triangle(triangle, block)
        pearson_sum += float(np.sum((chunk.target - mean) ** 2 / variance))
        score_factors = (chunk.target - mean) / (slope * variance)
        observed = weights * (1.0 + score_factors * _curvature_of(family, alpha))
        observed_information += (chunk.design * observed[:, np.newaxis]).T @ chunk.design
        scores = chunk.design * score_factors[:, np.newaxis]
        middle += scores.T @ scores
        if chunk.clusters is not None:
            _add_cluster_sums(cluster_sums, chunk.clusters, scores)
        rows_used += len(chunk.target)
        rows_left_out += chunk.rows_left_out
    return _FinalSums(triangle=triangle, pearson_sum=pearson_sum,
                      observed_information=observed_information, middle=middle,
                      cluster_sums=cluster_sums, rows_used=rows_used,
                      rows_left_out=rows_left_out)


def _curvature_of(family: str, alpha: float) -> float:
    """V(μ) g''(μ) + V'(μ) g'(μ), the part of a row's observed information that is zero on
    average: 0 for the logit and Poisson links, which are their families' own; alpha for the
    negative binomial on the log link; 1 for Gamma on the log link."""
    if family == "negative binomial":
        return alpha
    if family == "Gamma":
        return 1.0
    return 0.0


def _check_target_values(family: str, values: np.ndarray) -> None:
    """Refuse a Target value the family can't model: other than 0 or 1 for Logit, a negative
    or fractional count for Poisson and the negative binomial, zero or less for Gamma."""
    if family == "Logit" and not np.isin(values, (0.0, 1.0)).all():
        refuse("A Logit model needs a yes/no Target coded 0 and 1, but this Target has "
               "other values. Check the Target's type.")
    if family in ("Poisson", "negative binomial") and not (
            (values >= 0).all() and (values == np.round(values)).all()):
        refuse(f"A {family} model needs a Target of counts (0, 1, 2 and so on), but this "
               "Target has negative or fractional values. Check the Target's type.")
    if family == "Gamma" and not (values > 0).all():
        refuse("A Gamma model needs a Target above zero, but this Target has values of zero "
               "or less. Check the Target's type.")


def _starting_mean_of(family: str, values: np.ndarray) -> np.ndarray:
    """The means the first pass starts from, near the Target's values but inside the range
    the link allows: halfway to one half for Logit, half a count up for counts."""
    if family == "Logit":
        return (values + 0.5) / 2.0
    if family == "Gamma":
        return values
    return values + 0.5


def _linear_of(family: str, mean: np.ndarray) -> np.ndarray:
    """The link of `mean`: the log-odds for Logit, the log for the other families."""
    if family == "Logit":
        return special.logit(mean)
    return np.log(mean)


def _mean_of(family: str, linear: np.ndarray) -> np.ndarray:
    """The mean the linear predictor `linear` gives, through the inverse of the link."""
    if family == "Logit":
        return np.clip(special.expit(linear), CLOSEST_TO_EDGE, 1.0 - CLOSEST_TO_EDGE)
    return np.exp(linear)


def _link_slope_of(family: str, mean: np.ndarray) -> np.ndarray:
    """The link's derivative at `mean`: 1 / (μ(1 - μ)) for the logit, 1 / μ for the log."""
    if family == "Logit":
        return 1.0 / (mean * (1.0 - mean))
    return 1.0 / mean


def _variance_of(family: str, mean: np.ndarray, alpha: float) -> np.ndarray:
    """The family's variance at `mean`, up to its dispersion: μ(1 - μ) for Logit, μ for
    Poisson, μ + αμ² for the negative binomial, μ² for Gamma."""
    if family == "Logit":
        return mean * (1.0 - mean)
    if family == "Poisson":
        return mean
    if family == "negative binomial":
        return mean + alpha * mean**2
    return mean**2


def _alpha_derivatives_of(values: np.ndarray, mean: np.ndarray,
                          alpha: float) -> tuple[float, float]:
    """The first and second derivatives, in log alpha, of the negative binomial's
    log-likelihood of the counts `values` at `mean`, worked out in r = 1/alpha, where they
    are shortest, from the log-likelihood's terms lgamma(y + r) - lgamma(r)
    + r log(r / (r + μ)) + y log(μ / (r + μ)), lgamma being the log of the gamma function;
    then d/dlog α = -r d/dr. The test against statsmodels'
    NegativeBinomial holds them."""
    r = 1.0 / alpha
    first_in_r = np.sum(special.digamma(values + r) - special.digamma(r) + np.log(r)
                        - np.log(r + mean) + 1.0 - (r + values) / (r + mean))
    second_in_r = np.sum(special.polygamma(1, values + r) - special.polygamma(1, r) + 1.0 / r
                         - 1.0 / (r + mean) - (mean - values) / (r + mean) ** 2)
    return float(-r * first_in_r), float(r * first_in_r + r**2 * second_in_r)


def _log_alpha_step(slope: float, curve: float) -> float:
    """One Newton step in log alpha toward the likelihood's peak, or a step of 1 uphill
    where the likelihood isn't curving down, at most 1 either way."""
    if curve < 0.0:
        return float(np.clip(-slope / curve, -1.0, 1.0))
    return float(np.sign(slope))


def _merged_triangle(triangle: np.ndarray, block: np.ndarray) -> np.ndarray:
    """The upper triangle R of the QR decomposition of every row merged so far, `triangle`,
    with one more chunk's rows, `block`: the QR of the two stacked. Only R is kept, a square
    the width of `block`, so the state stays this small however many rows are merged (the
    idea behind R's biglm package)."""
    return np.linalg.qr(np.vstack([triangle, block]), mode="r")


def _least_squares_triangle(target: np.ndarray, predictors: dict[str, np.ndarray],
                            levels: dict[str, list[str]], clusters: np.ndarray | None,
                            rows_per_chunk: int) -> tuple[np.ndarray, int, int]:
    """The upper triangle R of the QR decomposition of [design, Target] over every complete
    row, merged chunk by chunk, with the rows used and the rows left out. Its last column
    holds the Target's coordinates: the last squared is the residual sum of squares, and,
    since the first term is the constant, the sum of the others squared is the total sum of
    squares about the Target's mean."""
    triangle = np.zeros((0, len(_terms_in(predictors, levels)) + 1))
    rows_used = 0
    rows_left_out = 0
    for chunk in _row_chunks(target, predictors, levels, clusters, rows_per_chunk):
        block = np.column_stack([chunk.design, chunk.target])
        triangle = _merged_triangle(triangle, block)
        rows_used += len(chunk.target)
        rows_left_out += chunk.rows_left_out
    return triangle, rows_used, rows_left_out


def _solution_of(triangle: np.ndarray, terms: list[str]) -> tuple[np.ndarray, np.ndarray]:
    """The coefficients that solve the triangle R of [design, response], and the inverse of
    the design's cross-product, (XᵀX)⁻¹ = R⁻¹R⁻ᵀ. Refused when a term is a combination of the
    terms before it, since the model can't then tell their effects apart."""
    design_part = triangle[:-1, :-1]
    _check_no_combination(design_part, terms)
    coefficients = linalg.solve_triangular(design_part, triangle[:-1, -1])
    root_inverse = linalg.solve_triangular(design_part, np.eye(len(terms)))
    return coefficients, root_inverse @ root_inverse.T


def independent_generated_terms(triangle: np.ndarray, predictors: list[str],
                                levels: dict[str, list[str]], generated: frozenset[str]
                                ) -> list[int] | None:
    """Keep the original design, except for generated terms that add no independent column."""
    if not generated:
        return None
    optional = _generated_term_flags(predictors, levels, generated)
    basis = np.empty(triangle.shape)
    kept = []
    rank = 0
    for index, may_drop in enumerate(optional):
        vector = triangle[:, index]
        whole = np.linalg.norm(vector)
        active = basis[:, :rank]
        remainder = vector - active @ (active.T @ vector)
        remainder -= active @ (active.T @ remainder)
        independent = np.linalg.norm(remainder) > COLLINEAR_SHARE * whole
        if independent:
            basis[:, rank] = remainder / np.linalg.norm(remainder)
            rank += 1
        if independent or not may_drop:
            kept.append(index)
    return kept if len(kept) < len(optional) else None


def _generated_term_flags(predictors: list[str], levels: dict[str, list[str]],
                          generated: frozenset[str]) -> np.ndarray:
    """Mark each design term that came from a generated Predictor."""
    optional = [False]
    for name in predictors:
        count = len(levels[name]) - 1 if name in levels else 1
        optional.extend([name in generated] * count)
    return np.array(optional, dtype=bool)


def _restore_aliased_terms(fit: StreamedFit, terms: list[str], selected: list[int] | None
                           ) -> StreamedFit:
    """Restore the model design's term order with no inference for the omitted terms."""
    if selected is None:
        return fit
    omitted = sorted(set(range(len(terms))) - set(selected))
    filled = {}
    for name in ("coefficients", "standard_errors", "statistics", "p_values",
                 "interval_low", "interval_high"):
        expanded = np.full(len(terms), 0.0 if name == "coefficients" else np.nan)
        expanded[selected] = getattr(fit, name)
        filled[name] = expanded
    covariance = np.full((len(terms), len(terms)), np.nan)
    covariance[np.ix_(selected, selected)] = fit.covariance
    return replace(fit, terms=terms, covariance=covariance, **filled,
                   aliased_terms=tuple(terms[index] for index in omitted))


def _check_no_combination(design_part: np.ndarray, terms: list[str]) -> None:
    """Refuse when a term is (nearly) a combination of the terms before it: in the triangle R,
    the diagonal holds the size of each term's part the earlier terms don't explain, and the
    column the size of the whole term."""
    if len(design_part) < len(terms):
        refuse(f"There are no more complete rows than the model's {number_text(len(terms))} "
               "terms, so it can't be fitted. Offer fewer Predictors, or rows with fewer "
               "missing values.")
    for column, term in enumerate(terms):
        whole = np.linalg.norm(design_part[: column + 1, column])
        if whole == 0.0 or abs(design_part[column, column]) <= COLLINEAR_SHARE * whole:
            refuse(f"The term {term!r} is a combination of the terms before it (or never "
                   "varies), so the model can't tell their effects apart. Leave one of them "
                   "out of the Predictors.")


def _fit_of(*, model: str, terms: list[str], coefficients: np.ndarray,
                covariance: np.ndarray, standard_error_kind: str, t_df: int | None,
                residual_df: int, clusters: int | None, population: int, rows_used: int,
                rows_left_out: int, dispersion: float, alpha: float | None,
                r_squared: float | None, passes: int, level: float) -> StreamedFit:
    """The fit's record, with each coefficient's standard error, statistic, p-value and
    interval at confidence `level` worked out from its covariance, by the t distribution with
    `t_df` degrees of freedom, or the normal where `t_df` is None. Every row was read, so
    N = n."""
    standard_errors = np.sqrt(np.diag(covariance))
    statistics = coefficients / standard_errors
    distribution = _distribution_of(t_df)
    p_values = 2.0 * distribution.sf(np.abs(statistics))
    reach = distribution.ppf(interval_ends_of(level)[1]) * standard_errors
    return StreamedFit(
        model=model, terms=terms, coefficients=coefficients, standard_errors=standard_errors,
        covariance=covariance, statistics=statistics, p_values=p_values,
        interval_low=coefficients - reach, interval_high=coefficients + reach,
        standard_error_kind=standard_error_kind, t_df=t_df, residual_df=residual_df,
        clusters=clusters, population=population, size=population, method="every row",
        seed=None, rows_used=rows_used, rows_left_out=rows_left_out, dispersion=dispersion,
        alpha=alpha, r_squared=r_squared, passes=passes)


def one_sided_coefficient(fit: StreamedFit, term: str, *, direction: str,
                          level: float) -> tuple[float, float]:
    """The coefficient of `term` in `fit`, tested one-sided in `direction`: its p-value, the
    chance of a statistic at least as far that way were the coefficient 0, and its one-sided
    bound at confidence `level`, the lower for `GREATER` and the upper for `LESS`. Both read
    the distribution the fit's two-sided p-values read: the t with `t_df` degrees of freedom,
    or the normal."""
    if direction not in (GREATER, LESS):
        refuse(f'A one-sided test goes "{GREATER}" or "{LESS}", not {direction!r}: give one '
               "of the two.")
    if term not in fit.terms:
        refuse(f"The fit has no term {term!r}: name one of {', '.join(fit.terms)}.")
    position = fit.terms.index(term)
    distribution = _distribution_of(fit.t_df)
    coefficient = float(fit.coefficients[position])
    error = float(fit.standard_errors[position])
    reach = float(distribution.ppf(level)) * error
    statistic = coefficient / error
    if direction == GREATER:
        return float(distribution.sf(statistic)), coefficient - reach
    return float(distribution.cdf(statistic)), coefficient + reach


class _Distribution(Protocol):
    """What a fit's p-values and intervals read of a SciPy distribution, the normal or a
    frozen t, which share no public SciPy type: its tails and its quantiles."""

    def sf(self, x: np.ndarray | float) -> np.ndarray | float: ...

    def cdf(self, x: np.ndarray | float) -> np.ndarray | float: ...

    def ppf(self, q: np.ndarray | float) -> np.ndarray | float: ...


def _distribution_of(t_df: int | None) -> _Distribution:
    """The distribution a fit's p-values and intervals read, as SciPy gives it: the t with
    `t_df` degrees of freedom, or the normal where `t_df` is None."""
    if t_df is None:
        return stats.norm
    return stats.t(t_df)


def _check_fit_request(standard_errors: str, kinds: tuple[str, ...], target: np.ndarray,
                       predictors: dict[str, np.ndarray], levels: dict[str, list[str]],
                       clusters: np.ndarray | None) -> None:
    """Refuse a fit asked for standard errors it doesn't give (`kinds` are those it does),
    clusters given without clustered standard errors or the other way round, a column whose
    rows don't line up with the Target's, or `levels` for a column that isn't a Predictor."""
    if standard_errors not in kinds:
        refuse(f"This fit doesn't give {standard_errors!r} standard errors. It gives "
               f"{', '.join(kinds)}: classical ones assume the spread is even, HC3 and HC0 "
               "allow it to change from row to row, and clustered ones allow the rows of one "
               "cluster (a group such as one day's rows) to move together.")
    if standard_errors == "clustered" and clusters is None:
        refuse("Clustered standard errors need the clusters: give each row's cluster, the "
               "group of rows it may move together with, such as its day, as `clusters`.")
    if standard_errors != "clustered" and clusters is not None:
        refuse(f"Clusters were given, but the standard errors asked for are "
               f"{standard_errors!r}. Ask for clustered standard errors, or leave the "
               "clusters out.")
    for name, values in predictors.items():
        if len(values) != len(target):
            refuse(f"The Predictor {name!r} has {number_text(len(values))} rows but the "
                   f"Target has {number_text(len(target))}, so their rows don't line up. Give "
                   "columns of the same rows.")
    if clusters is not None and len(clusters) != len(target):
        refuse(f"The clusters have {number_text(len(clusters))} rows but the Target has "
               f"{number_text(len(target))}, so their rows don't line up. Give columns of the "
               "same rows.")
    for name in levels:
        if name not in predictors:
            refuse(f"Levels were given for {name!r}, which isn't one of the Predictors.")


def _terms_in(predictors: dict[str, np.ndarray], levels: dict[str, list[str]]) -> list[str]:
    """The model's terms in order: the constant, then each Predictor, a category as one term
    for each of its levels but the first."""
    terms = ["constant"]
    for name in predictors:
        if name in levels:
            terms.extend(f"{name}={level}" for level in levels[name][1:])
        else:
            terms.append(name)
    return terms


def design_chunks(target: np.ndarray, predictors: dict[str, np.ndarray], *,
                  levels: dict[str, list[str]] | None = None,
                  chunk_rows: int | None = None) -> Iterator[np.ndarray]:
    """Each chunk's design, as `ols_fit` and `glm_fit` read it from the same arguments: a
    constant, then each term in the fit's `terms` order, on the chunk's complete rows only. A
    fit's coefficients times a chunk's design give that chunk's predictions on the linear
    scale, so a caller can predict every row a chunk at a time, such as with one column set
    to a value of its own."""
    if levels is None:
        levels = {}
    rows_per_chunk = _chunk_rows_of(len(_terms_in(predictors, levels)), chunk_rows)
    for chunk in _row_chunks(target, predictors, levels, None, rows_per_chunk):
        yield chunk.design


def _chunk_rows_of(term_count: int, chunk_rows: int | None) -> int:
    """How many rows one chunk holds: `chunk_rows` when given, else as many as keep the
    chunk's design within CHUNK_VALUES values, and at least FEWEST_CHUNK_ROWS."""
    if chunk_rows is not None:
        return chunk_rows
    return max(FEWEST_CHUNK_ROWS, CHUNK_VALUES // term_count)


def _row_chunks(target: np.ndarray, predictors: dict[str, np.ndarray],
               levels: dict[str, list[str]], clusters: np.ndarray | None,
               rows_per_chunk: int, selected: list[int] | None = None) -> Iterator[_Chunk]:
    """Each chunk of `rows_per_chunk` rows in turn, its design built and its incomplete rows
    left out: the one place a fit reads its rows."""
    for start in range(0, len(target), rows_per_chunk):
        stop = min(start + rows_per_chunk, len(target))
        columns = [np.ones(stop - start)]
        missing = _missing_in(target[start:stop])
        for name, values in predictors.items():
            part = values[start:stop]
            missing |= _missing_in(part)
            if name in levels:
                if (part >= len(levels[name])).any():
                    refuse(f"The category {name!r} has a stored value with no level of "
                           f"its own (it has {number_text(len(levels[name]))} levels), so "
                           "its stored "
                           "values and its levels don't match. Export the Clean dataset "
                           "again from its Raw data.")
                columns.extend((part == code).astype(np.float64)
                               for code in range(1, len(levels[name])))
            else:
                columns.append(np.asarray(part, dtype=np.float64))
        cluster_part = None
        if clusters is not None:
            missing |= _missing_in(clusters[start:stop])
            cluster_part = clusters[start:stop][~missing]
        complete = ~missing
        if selected is not None:
            columns = [columns[index] for index in selected]
        yield _Chunk(design=np.column_stack(columns)[complete],
                     target=np.asarray(target[start:stop], dtype=np.float64)[complete],
                     clusters=cluster_part, rows_left_out=int(missing.sum()))


def _missing_in(values: np.ndarray) -> np.ndarray:
    """Which of `values` are missing, as the column cache marks them: NaN in a measure, NaT
    in a date, a negative code in a category."""
    if values.dtype.kind == "f":
        return np.isnan(values)
    if values.dtype.kind == "M":
        return np.isnat(values)
    if values.dtype.kind in "iu":
        return values < 0
    return np.zeros(len(values), dtype=bool)
