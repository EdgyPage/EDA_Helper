"""The proposed, named and out models of `eda_helper/suite_models.py` (build ticket 35): each
proposal fires on synthetic data built to need it and not otherwise, and is a Proposal with
its evidence, never a silent switch; a named model runs only when the Run file's `suite` names
it; an out model can't be run; each proposed or named model matches a direct library fit of
the same rows; and the proposed tier fits a million rows within the memory budget."""

from __future__ import annotations

import tracemalloc
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm
from scipy import special
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.ensemble import RandomForestRegressor

from eda_helper import run_file, suite_models
from eda_helper.clean_dataset import PARTS
from eda_helper.refusals import Refused
from eda_helper.suite_transforms import smeared_means
from eda_helper.wording import banned_phrases_in

GUIDE = Path(__file__).resolve().parents[2] / "docs" / "guide"

SITES = ["north", "south", "east"]
SITE_SHIFTS = np.array([0.0, 1.0, -0.5])
CLASSES = ["parcel", "pallet", "letter"]
TRAINING, VALIDATION = 0, 1
ROWS = 2000
SETS = {"full": ["x1", "x2", "site"]}
PROPOSED = ["gamma_regression", "log_ols", "negative_binomial_regression", "robust_regression",
            "elastic_net", "random_forest"]
NAMED = ["naive_bayes", "lda", "qda", "knn", "linear_svm", "linear_svr",
         "approximate_kernel_svm", "bayesian_network"]
# The Box–Cox λ of a Target whose λ interval lies below 1 but within 0.9 to 1.1 (0.2 ticket
# 19, Q14).
NEAR_ONE_LAMBDA = 0.95
OUT = ["kernel_svm", "uncapped_random_forest", "hierarchical_clustering", "deep_learning",
       "energy_based_models", "hidden_markov_models", "markov_random_fields"]


# --- Synthetic data, each Target built to need one model or not -------------------------------


def base_columns(rows: int = ROWS, seed: int = 1) -> tuple[dict[str, pd.Series], np.ndarray,
                                                           np.random.Generator]:
    """Columns as `clean_dataset.open_clean_dataset` gives them, `target` still to add: `x1`
    and `x2` numbers, `site` a category, `unit` each row's Unit, `part` the Split's part
    (60/20/20); with each row's planted linear part, 0.5 + x1 - 0.8·x2 + the site's shift, and
    the generator that drew them."""
    rng = np.random.default_rng(seed)
    x1 = rng.normal(size=rows)
    x2 = rng.normal(size=rows)
    site = rng.integers(0, len(SITES), rows)
    columns = {
        "x1": pd.Series(x1, name="x1"),
        "x2": pd.Series(x2, name="x2"),
        "site": categories(site, SITES, "site"),
        "unit": categories(rng.integers(0, 60, rows), [f"U{n}" for n in range(60)], "unit"),
        "part": categories(rng.choice(3, size=rows, p=[0.6, 0.2, 0.2]), PARTS, "part"),
    }
    return columns, 0.5 + x1 - 0.8 * x2 + SITE_SHIFTS[site], rng


def categories(codes: np.ndarray, levels: list[object], name: str) -> pd.Series:
    """A category column as the Clean dataset opens one: a Categorical over its codes."""
    dtype = pd.CategoricalDtype(levels)
    return pd.Series(pd.Categorical.from_codes(codes, dtype=dtype), name=name)


def planted(kind: str, rows: int = ROWS) -> dict[str, pd.Series]:
    """Columns with a Target of `kind`: "even" (a positive number whose misses are the same
    size at every level), "skewed" (a positive number whose misses grow with its level, as
    log-normal ones do), "zeros" (skewed, with zeros), "poisson" and "overdispersed" (counts,
    the second spread far wider than Poisson's), "outliers" (even, with 5% of rows 40 too
    high), "bend" (a number that curves with x1), "yes_no" and "classes"."""
    columns, linear, rng = base_columns(rows)
    noise = rng.normal(size=rows)
    if kind == "even":
        target = 20.0 + 2.0 * linear + noise
    if kind in ("skewed", "zeros"):
        target = np.exp(1.0 + 0.4 * linear + 0.6 * noise)
    if kind == "zeros":
        target[:40] = 0.0
    if kind == "poisson":
        target = rng.poisson(np.exp(0.4 * linear)).astype(float)
    if kind == "overdispersed":
        mean = np.exp(0.4 * linear + 0.5)
        target = rng.negative_binomial(1.0, 1.0 / (1.0 + mean)).astype(float)
    if kind == "outliers":
        target = 20.0 + 2.0 * linear + noise + np.where(rng.random(rows) < 0.05, 40.0, 0.0)
    if kind == "bend":
        target = 4.0 + 3.0 * columns["x1"].to_numpy() ** 2 + noise
    if kind == "yes_no":
        yes = rng.random(rows) < special.expit(linear)
        columns["target"] = categories(yes.astype(int), [False, True], "target")
        return columns
    if kind == "classes":
        utilities = np.column_stack([np.zeros(rows), linear, 0.6 * columns["x2"] - 0.4])
        chosen = np.argmax(utilities + rng.gumbel(size=(rows, 3)), axis=1)
        columns["target"] = categories(chosen, CLASSES, "target")
        return columns
    columns["target"] = pd.Series(target, name="target")
    return columns


TYPES = {"even": "numeric", "skewed": "numeric", "zeros": "numeric", "poisson": "integer",
         "overdispersed": "integer", "outliers": "numeric", "bend": "numeric",
         "yes_no": "boolean", "classes": "categorical"}


@cache
def model_rows(kind: str) -> suite_models.ModelRows:
    """The planted columns of `kind` as the models read them, Units from `unit`."""
    return suite_models.model_rows_of(planted(kind), "target", TYPES[kind], SETS,
                                      unit_key="unit", seed=7, level=0.95)


@cache
def always_fits(kind: str) -> suite_models.ModelFits:
    """Every always-run model of the planted Target of `kind`."""
    return suite_models.fitted_models_of(model_rows(kind))


@cache
def checks(kind: str) -> pd.DataFrame:
    """The model checks of the planted Target of `kind`, scored on its Validation part."""
    rows = model_rows(kind)
    fits = always_fits(kind)
    scores = suite_models.validation_scores_of(fits.fits, rows, seed=11)
    return suite_models.model_checks_of(rows, fits, scores)


def proposed_rows(kind: str) -> list[str]:
    """The rows the checks of `kind` propose."""
    table = checks(kind)
    return list(table.loc[table["proposed"], "model"])


def fitted(kind: str, row: str) -> suite_models.FittedModel:
    """The model of `row` fitted on the full Predictors of `kind`'s planted Target."""
    return suite_models.model_row(row).fit(model_rows(kind), "full")


def training(columns: dict[str, pd.Series]) -> np.ndarray:
    """The Training part's rows."""
    return np.flatnonzero(columns["part"].array.codes == TRAINING)


def design_of(columns: dict[str, pd.Series], rows: np.ndarray,
              constant: bool = True) -> np.ndarray:
    """The design a library fit reads: a constant, x1, x2, then site's levels south and east
    as 0/1 columns against north."""
    site = columns["site"].array.codes[rows]
    parts = [columns["x1"].to_numpy()[rows], columns["x2"].to_numpy()[rows],
             (site == 1).astype(float), (site == 2).astype(float)]
    if constant:
        parts.insert(0, np.ones(len(rows)))
    return np.column_stack(parts)


def sample_positions(rows: suite_models.ModelRows) -> np.ndarray:
    """The row positions of the stated sample of complete Training rows."""
    return np.flatnonzero(rows.part == TRAINING)[rows.sample.rows]


# --- The table --------------------------------------------------------------------------------


def test_every_tier_holds_its_rows() -> None:
    by_tier = {tier: [row.name for row in suite_models.MODELS if row.tier == tier]
               for tier in run_file.TIERS}

    assert by_tier["proposed"] == PROPOSED
    assert by_tier["run when named"] == NAMED
    assert by_tier["out"] == OUT


@pytest.mark.per_model
@pytest.mark.parametrize("row", [row.name for row in suite_models.MODELS])
def test_each_row_has_its_functions_a_guide_entry_and_an_alternative(row: str) -> None:
    model = suite_models.model_row(row)
    assert callable(model.fit) and callable(model.predict)
    assert set(model.target_types) <= set(suite_models.TARGET_TYPES)
    assert (GUIDE / f"{model.guide_entry}.md").is_file(), row
    assert model.alternative.endswith("."), row


def test_only_the_always_run_rows_run_unless_named() -> None:
    always = [row.name for row in suite_models.rows_for("boolean")]

    assert always == ["baseline", "logit", "gradient_boosting", "shallow_tree"]
    assert [row.name for row in suite_models.rows_for("boolean", ["lda", "naive_bayes"])] == [
        *always, "naive_bayes", "lda"]
    assert [fit.row for fit in always_fits("yes_no").fits] == always


def test_a_named_model_runs_beside_the_always_run_ones_and_never_replaces_one() -> None:
    result = suite_models.fitted_models_of(model_rows("yes_no"), ["lda"])

    assert [fit.name for fit in result.fits] == [
        "baseline (full)", "logit (full)", "gradient_boosting (full)", "shallow_tree (full)",
        "lda (full)"]


def test_a_model_named_for_a_target_type_it_does_not_read_is_skipped_with_a_warning() -> None:
    result = suite_models.fitted_models_of(model_rows("even"), ["lda"])

    assert "lda" not in [fit.row for fit in result.fits]
    assert any("LDA" in warning and "wasn't fitted" in warning for warning in result.warnings)


@pytest.mark.parametrize("name", OUT)
def test_an_out_model_can_not_be_run(name: str) -> None:
    with pytest.raises(Refused, match="out of the suite"):
        suite_models.rows_for("numeric", [name])
    with pytest.raises(Refused, match="out of the suite"):
        suite_models.fitted_models_of(model_rows("even"), [name])
    with pytest.raises(Refused, match="out of the suite"):
        suite_models.model_row(name).fit(model_rows("even"), "full")


def test_a_name_the_table_lacks_is_refused() -> None:
    with pytest.raises(Refused, match="no model named"):
        suite_models.rows_for("numeric", ["random_forrest"])


# --- Each proposal fires where the data needs it, and not otherwise ---------------------------


@pytest.mark.parametrize(("kind", "row", "is_proposed"), [
    ("skewed", "gamma_regression", True),
    ("skewed", "log_ols", True),
    ("even", "gamma_regression", False),
    ("even", "log_ols", False),
    ("zeros", "gamma_regression", False),
    ("zeros", "log_ols", False),
    ("overdispersed", "negative_binomial_regression", True),
    ("poisson", "negative_binomial_regression", False),
    ("outliers", "robust_regression", True),
    ("even", "robust_regression", False),
    ("bend", "random_forest", True),
    ("even", "random_forest", False),
    ("yes_no", "random_forest", False),
])
def test_each_proposal_fires_on_the_data_built_to_need_it_and_not_otherwise(
        kind: str, row: str, is_proposed: bool) -> None:
    assert (row in proposed_rows(kind)) == is_proposed


@pytest.mark.parametrize("kind", ["even", "poisson", "yes_no"])
def test_a_target_that_needs_no_other_model_gets_no_proposal(kind: str) -> None:
    assert proposed_rows(kind) == []


def test_every_check_a_target_type_takes_has_a_row_with_its_reason() -> None:
    assert list(checks("even")["model"]) == ["gamma_regression", "log_ols", "robust_regression",
                                             "elastic_net", "random_forest"]
    assert list(checks("poisson")["model"]) == ["negative_binomial_regression", "random_forest"]
    assert list(checks("yes_no")["model"]) == ["random_forest"]
    for kind in ("even", "poisson", "yes_no", "skewed"):
        table = checks(kind)
        assert list(table.columns) == list(suite_models.CHECK_COLUMNS)
        assert all(reason.endswith(".") for reason in table["reason"])


def test_a_target_with_zeros_says_why_neither_log_model_is_proposed() -> None:
    table = checks("zeros").set_index("model")

    assert "zeros or negatives" in table.at["gamma_regression", "reason"]
    assert "zeros or negatives" in table.at["log_ols", "reason"]


def test_a_lambda_interval_below_1_but_within_0_9_to_1_1_proposes_no_log_model() -> None:
    # 0.2 ticket 19, Q14: so near 1, a log or the Gamma model would change little.
    columns, linear, rng = base_columns()
    near_one = (NEAR_ONE_LAMBDA * (12.0 + 2.5 * linear + 0.2 * rng.normal(size=ROWS)) + 1) ** (
        1 / NEAR_ONE_LAMBDA)
    columns["target"] = pd.Series(near_one, name="target")
    rows = suite_models.model_rows_of(columns, "target", "numeric", SETS, unit_key="unit",
                                      seed=7, level=0.95)
    table = pd.DataFrame(suite_models.skew_checks_of(rows)).set_index("model")

    for name in ("gamma_regression", "log_ols"):
        assert 0.9 <= table.at[name, "interval_low"] < table.at[name, "interval_high"] < 1.0
        assert not table.at[name, "proposed"]
        assert "wholly within 0.9 to 1.1" in table.at[name, "reason"]


def test_an_even_target_s_reason_never_calls_its_lambda_near_one_below_1() -> None:
    # The near-1 reason is for an interval below 1 only; one around 1 shows no growth at all.
    table = checks("even").set_index("model")
    assert table.at["gamma_regression", "interval_high"] >= 1.0
    assert "doesn't lie below 1" in table.at["gamma_regression", "reason"]
    assert "0.9 to 1.1" not in table.at["gamma_regression", "reason"]


def test_the_skew_check_reads_box_cox_from_the_residuals_and_states_lambda() -> None:
    table = checks("skewed").set_index("model")

    assert table.at["gamma_regression", "measure"] == "residual Box–Cox λ"
    assert table.at["gamma_regression", "interval_high"] < 1.0
    assert -0.3 < table.at["gamma_regression", "estimate"] < 0.3
    assert "λ" in table.at["log_ols", "reason"]


def test_many_predictors_propose_elastic_net_and_a_few_do_not() -> None:
    columns = planted("even")
    rng = np.random.default_rng(5)
    noise_names = [f"n{number}" for number in range(22)]
    for name in noise_names:
        columns[name] = pd.Series(rng.normal(size=ROWS), name=name)
    sets = {"full": ["x1", "x2", "site", *noise_names]}
    rows = suite_models.model_rows_of(columns, "target", "numeric", sets, seed=7, level=0.95)

    many = suite_models.many_predictors_check_of(rows)
    few = suite_models.many_predictors_check_of(model_rows("even"))

    assert many["proposed"] and many["estimate"] == 26
    assert not few["proposed"] and few["estimate"] == 4
    assert "only if OLS" in many["reason"] and "Validation" in many["reason"]


def test_the_overdispersion_check_finds_the_planted_spread_and_none_in_poisson_counts() -> None:
    wide = suite_models.overdispersion_of(model_rows("overdispersed"),
                                          {fit.row: fit for fit in
                                           always_fits("overdispersed").fits}["poisson"])
    even = suite_models.overdispersion_of(model_rows("poisson"),
                                          {fit.row: fit for fit in
                                           always_fits("poisson").fits}["poisson"])

    # The negative binomial was drawn with α 1: the variance is the mean plus its square.
    assert 0.6 < wide.alpha < 1.4 and wide.interval_low > 0
    assert wide.pearson_ratio > 1.5
    assert even.interval_low < 0 < even.interval_high
    assert 0.85 < even.pearson_ratio < 1.15
    assert wide.rows_used == int(np.sum(model_rows("overdispersed").part == TRAINING))


def test_each_proposal_is_a_proposal_with_its_evidence_and_the_table_it_cites() -> None:
    proposals = suite_models.model_proposals_of(checks("skewed"), "table:model-checks")
    table = checks("skewed")

    assert [proposal.id for proposal in proposals] == [
        f"model:target:{row}" for row in table.loc[table["proposed"], "model"]]
    assert [proposal.id for proposal in proposals][:2] == ["model:target:gamma_regression",
                                                           "model:target:log_ols"]
    for proposal in proposals:
        assert proposal.step == "models"
        assert proposal.columns == ["target"]
        assert proposal.artifact_ids == ["table:model-checks"]
        assert proposal.change == {"add_model": proposal.id.split(":")[-1]}
    assert "λ" in proposals[0].evidence and "λ" in proposals[1].evidence
    assert suite_models.model_proposals_of(checks("even"), "table:model-checks") == []


def test_a_proposal_fits_nothing_until_its_model_is_added() -> None:
    rows = model_rows("skewed")
    before = suite_models.fitted_models_of(rows)
    after = suite_models.fitted_models_of(rows, ["gamma_regression", "log_ols"])

    assert "gamma_regression" not in [fit.row for fit in before.fits]
    assert [fit.row for fit in after.fits][-2:] == ["gamma_regression", "log_ols"]


# --- Each proposed model against a direct library fit -----------------------------------------


def test_gamma_matches_statsmodels_with_the_log_link_on_every_training_row() -> None:
    columns = planted("skewed")
    rows = training(columns)
    family = sm.families.Gamma(link=sm.families.links.Log())
    direct = sm.GLM(columns["target"].to_numpy()[rows], design_of(columns, rows),
                    family=family).fit(cov_type="HC0")
    fit = fitted("skewed", "gamma_regression")

    np.testing.assert_allclose(fit.coefficients["coefficient"], direct.params, rtol=1e-6)
    np.testing.assert_allclose(fit.coefficients["standard_error"], direct.bse, rtol=1e-5)
    assert fit.sample is None and fit.rows_used == len(rows)
    predicted = suite_models.predictions_of(fit, model_rows("skewed"), rows[:50])
    np.testing.assert_allclose(predicted, direct.predict(design_of(columns, rows[:50])),
                               rtol=1e-6)


def test_log_ols_is_ols_on_the_log_and_predicts_smeared_means() -> None:
    columns = planted("skewed")
    rows = training(columns)
    log_target = np.log(columns["target"].to_numpy()[rows])
    direct = sm.OLS(log_target, design_of(columns, rows)).fit(cov_type="HC3")
    fit = fitted("skewed", "log_ols")

    np.testing.assert_allclose(fit.coefficients["coefficient"], direct.params, rtol=1e-8)
    np.testing.assert_allclose(fit.coefficients["standard_error"], direct.bse, rtol=1e-6)
    some = rows[:50]
    expected = smeared_means(design_of(columns, some) @ direct.params, direct.resid)
    np.testing.assert_allclose(suite_models.predictions_of(fit, model_rows("skewed"), some),
                               expected, rtol=1e-8)
    assert np.all(expected > np.exp(design_of(columns, some) @ direct.params))


def test_a_log_model_of_a_target_with_zeros_is_refused_with_its_alternative() -> None:
    result = suite_models.fitted_models_of(model_rows("zeros"), ["log_ols", "gamma_regression"])

    assert "log_ols" not in [fit.row for fit in result.fits]
    assert "gamma_regression" not in [fit.row for fit in result.fits]
    refusals = [warning for warning in result.warnings if "Proposed instead" in warning]
    assert len(refusals) == 2
    assert any(warning.startswith("The Gamma model") for warning in refusals)
    assert all("read OLS and quantile regression" in warning for warning in refusals)


def test_the_negative_binomial_finds_the_planted_spread_on_every_training_row() -> None:
    fit = fitted("overdispersed", "negative_binomial_regression")

    assert 0.7 < fit.estimator.alpha < 1.3
    assert fit.sample is None
    assert abs(fit.coefficients.set_index("term").at["x1", "coefficient"] - 0.4) < 0.1


def test_robust_regression_matches_statsmodels_huber_on_its_stated_sample() -> None:
    rows = model_rows("outliers")
    positions = sample_positions(rows)
    columns = planted("outliers")
    direct = sm.RLM(columns["target"].to_numpy()[positions], design_of(columns, positions),
                    M=sm.robust.norms.HuberT()).fit()
    fit = fitted("outliers", "robust_regression")

    np.testing.assert_allclose(fit.coefficients["coefficient"], direct.params, rtol=1e-6)
    assert fit.sample is rows.sample
    # Robust regression shrugs off the 5% of rows 40 too high; OLS's constant rises 2.
    assert abs(fit.coefficients.set_index("term").at["constant", "coefficient"] - 21.0) < 0.3


def test_the_outlier_check_names_the_coefficient_robust_regression_moves() -> None:
    check = suite_models.outlier_check_of(model_rows("outliers"))

    assert check["proposed"]
    assert "constant" in check["reason"]
    assert check["estimate"] > check["threshold"]


def test_elastic_net_shows_coefficients_without_intervals_and_infers_on_validation() -> None:
    columns = planted("even")
    rng = np.random.default_rng(5)
    noise_names = [f"n{number}" for number in range(6)]
    for name in noise_names:
        columns[name] = pd.Series(rng.normal(size=ROWS), name=name)
    sets = {"full": ["x1", "x2", "site", *noise_names]}
    rows = suite_models.model_rows_of(columns, "target", "numeric", sets, unit_key="unit",
                                      seed=7, level=0.95)
    fit = suite_models.fit_elastic_net(rows, "full")
    table = fit.coefficients.set_index("term")

    assert table["standard_error"].isna().all() and table["interval_low"].isna().all()
    assert abs(table.at["x1", "coefficient"] - 2.0) < 0.2
    inference = suite_models.elastic_net_inference_of(fit, rows)
    validation = np.flatnonzero(rows.part == VALIDATION)
    kept = [term for term in table.index[1:] if table.at[term, "coefficient"] != 0]
    assert list(inference["term"]) == ["constant", *kept]
    design = np.column_stack([design_of(columns, validation),
                              *[columns[name].to_numpy()[validation] for name in noise_names]])
    terms = ["constant", "x1", "x2", "site=south", "site=east", *noise_names]
    kept_columns = [terms.index(term) for term in ["constant", *kept]]
    direct = sm.OLS(rows.values[validation], design[:, kept_columns]).fit(cov_type="HC3")
    np.testing.assert_allclose(inference["coefficient"], direct.params, rtol=1e-8)
    np.testing.assert_allclose(inference["standard_error"], direct.bse, rtol=1e-6)


def test_the_random_forest_is_capped_and_predicts_as_scikit_learn_does() -> None:
    rows = model_rows("bend")
    fit = fitted("bend", "random_forest")
    forest = fit.estimator

    assert len(forest.estimators_) == suite_models.FOREST_TREES
    assert max(tree.get_n_leaves() for tree in forest.estimators_) <= suite_models.FOREST_LEAVES
    positions = sample_positions(rows)
    columns = planted("bend")
    matrix = np.column_stack([columns["x1"].to_numpy(), columns["x2"].to_numpy(),
                              columns["site"].array.codes.astype(float)])
    direct = RandomForestRegressor(
        n_estimators=suite_models.FOREST_TREES, max_leaf_nodes=suite_models.FOREST_LEAVES,
        max_samples=min(suite_models.FOREST_ROWS_PER_TREE, len(positions)),
        random_state=rows.seed).fit(matrix[positions], rows.values[positions])
    validation = np.flatnonzero(rows.part == VALIDATION)
    np.testing.assert_allclose(suite_models.predictions_of(fit, rows, validation),
                               direct.predict(matrix[validation]))


# --- The named models -------------------------------------------------------------------------


@pytest.mark.parametrize("row", ["naive_bayes", "lda", "qda", "knn", "linear_svm"])
@pytest.mark.parametrize("kind", ["yes_no", "classes"])
def test_each_named_model_gives_each_class_its_chance(kind: str, row: str) -> None:
    rows = model_rows(kind)
    fit = fitted(kind, row)
    validation = np.flatnonzero(rows.part == VALIDATION)
    chances = suite_models.predictions_of(fit, rows, validation)

    if kind == "yes_no":
        assert chances.shape == (len(validation),)
        assert np.all((chances >= 0) & (chances <= 1))
    else:
        assert chances.shape == (len(validation), len(CLASSES))
        np.testing.assert_allclose(chances.sum(axis=1), 1.0, atol=1e-6)


def test_qda_is_set_aside_when_a_class_holds_a_column_still() -> None:
    # A class whose rows all hold one value of a column has no spread on it, so QDA's chances
    # for every row are missing; the run sets QDA aside with a warning rather than scoring it
    # (the every-model profile met this on wide number columns).
    columns = planted("yes_no")
    still = columns["x2"].to_numpy().copy()
    still[columns["target"].to_numpy().astype(bool)] = 3.0
    columns["x2"] = pd.Series(still, name="x2")
    rows = suite_models.model_rows_of(columns, "target", "boolean", SETS, unit_key="unit",
                                      seed=7, level=0.95)

    fit, warned = suite_models.fit_with_warnings(suite_models.model_row("qda"), rows, "full")

    assert fit is None
    assert len(warned) == 1 and "one value" in warned[0]
    assert suite_models.model_row("qda").alternative in warned[0]


def test_lda_matches_scikit_learn_on_its_stated_sample() -> None:
    rows = model_rows("yes_no")
    columns = planted("yes_no")
    positions = sample_positions(rows)
    direct = LinearDiscriminantAnalysis().fit(design_of(columns, positions, constant=False),
                                              rows.values[positions])
    validation = np.flatnonzero(rows.part == VALIDATION)

    np.testing.assert_allclose(
        suite_models.predictions_of(fitted("yes_no", "lda"), rows, validation),
        direct.predict_proba(design_of(columns, validation, constant=False))[:, 1])


def test_naive_bayes_streams_every_training_row_and_knn_states_its_own_sample() -> None:
    rows = model_rows("yes_no")
    bayes = fitted("yes_no", "naive_bayes")
    neighbours = fitted("yes_no", "knn")

    assert bayes.sample is None
    assert bayes.rows_used == int(np.sum(rows.part == TRAINING))
    assert neighbours.sample.size == min(suite_models.KNN_ROWS, bayes.rows_used)
    assert neighbours.sample.seed == rows.seed


def test_knn_predicts_a_number_target_as_its_neighbours_mean() -> None:
    rows = model_rows("even")
    validation = np.flatnonzero(rows.part == VALIDATION)
    predicted = suite_models.predictions_of(fitted("even", "knn"), rows, validation)

    assert predicted.shape == (len(validation),)
    assert np.corrcoef(predicted, rows.values[validation])[0, 1] > 0.8


# --- Memory -----------------------------------------------------------------------------------


def million_row_columns(rows: int, kind: str) -> dict[str, pd.Series]:
    """`rows` rows of a positive, skewed number Target ("skewed") or an overdispersed count
    ("counts") on two numbers and a category, made before memory is measured, as a Clean
    dataset's mapped columns are there before a step reads them."""
    rng = np.random.default_rng(9)
    x1, x2 = rng.normal(size=rows), rng.normal(size=rows)
    site = rng.integers(0, len(SITES), rows).astype(np.int8)
    linear = 0.3 * x1 - 0.2 * x2 + SITE_SHIFTS[site]
    if kind == "skewed":
        target = np.exp(1.0 + linear + 0.6 * rng.normal(size=rows))
    else:
        mean = np.exp(0.5 + linear)
        target = rng.negative_binomial(1.0, 1.0 / (1.0 + mean)).astype(float)
    return {"x1": pd.Series(x1, name="x1"), "x2": pd.Series(x2, name="x2"),
            "site": categories(site, SITES, "site"), "target": pd.Series(target),
            "part": categories(rng.choice(3, size=rows, p=[0.6, 0.2, 0.2]).astype(np.int8),
                               PARTS, "part")}


def test_the_proposed_tier_and_its_checks_fit_a_million_rows_within_the_budget() -> None:
    rows = 1_000_000
    skewed = million_row_columns(rows, "skewed")
    counts = million_row_columns(rows, "counts")
    tracemalloc.start()
    numbers = suite_models.model_rows_of(skewed, "target", "numeric", SETS, seed=3, level=0.95)
    checked = [*suite_models.skew_checks_of(numbers), suite_models.outlier_check_of(numbers),
               suite_models.many_predictors_check_of(numbers)]
    fits = [suite_models.model_row(name).fit(numbers, "full")
            for name in ("gamma_regression", "log_ols", "robust_regression", "elastic_net",
                         "random_forest")]
    whole = suite_models.model_rows_of(counts, "target", "integer", SETS, seed=3, level=0.95)
    poisson = suite_models.fit_poisson(whole, "full")
    spread = suite_models.overdispersion_of(whole, poisson)
    fits.append(suite_models.fit_negative_binomial_regression(whole, "full"))
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()

    assert [check["model"] for check in checked] == ["gamma_regression", "log_ols",
                                                     "robust_regression", "elastic_net"]
    assert len(fits) == 6 and spread.alpha > 0.5
    # Measured at 61 MB: two Targets' masks and codes, log-OLS's residuals, and the fits and
    # checks on the 200,000-row sample, well inside the 1 GB the work computer works in.
    # statsmodels' own RLM took 515 MB for robust regression alone on that sample.
    assert peak < 100_000_000


# --- What a user reads ------------------------------------------------------------------------


def every_sentence_a_user_reads() -> list[str]:
    """Every alternative, check reason, Proposal evidence, warning and refusal this ticket's
    rows write."""
    tiers = ("proposed", "run when named", "out")
    sentences = [row.alternative for row in suite_models.MODELS if row.tier in tiers]
    for kind in ("skewed", "even", "zeros", "overdispersed", "poisson", "outliers", "bend",
                 "yes_no"):
        sentences += list(checks(kind)["reason"])
        sentences += [proposal.evidence for proposal in
                      suite_models.model_proposals_of(checks(kind), "table:model-checks")]
    sentences += suite_models.fitted_models_of(model_rows("even"), ["lda"]).warnings
    sentences += suite_models.fitted_models_of(model_rows("zeros"), ["log_ols"]).warnings
    for name in [*OUT, "no_such_model"]:
        with pytest.raises(Refused) as refused:
            suite_models.rows_for("numeric", [name])
        sentences.append(str(refused.value))
    return sentences


def test_no_sentence_a_user_reads_holds_banned_wording() -> None:
    sentences = every_sentence_a_user_reads()
    assert len(sentences) > 30
    for sentence in sentences:
        assert banned_phrases_in(sentence, is_effects=False, inside_conditional=False) == [], (
            sentence)


def test_robust_regression_gives_no_standard_error_to_terms_that_repeat_each_other() -> None:
    """X'X has no inverse then, and rounding, by the processor, says whether numpy finds one.
    Every other term has the standard error it has without the repeat."""
    rng = np.random.default_rng(47)
    size, twice = rng.normal(5000, 900, 400), rng.integers(0, 2, 400).astype(float)
    design = np.column_stack([np.ones(400), size, twice, twice, np.zeros(400)])
    target = 3 + 0.01 * size + 2 * twice + rng.normal(size=400)
    errors = suite_models._huber_fit(target, design).standard_errors
    alone = suite_models._huber_fit(target, design[:, :3]).standard_errors
    assert np.isnan(errors).tolist() == [False, False, True, True, True]
    np.testing.assert_allclose(errors[:2], alone[:2], rtol=0.02)
    assert np.isfinite(alone).all()
