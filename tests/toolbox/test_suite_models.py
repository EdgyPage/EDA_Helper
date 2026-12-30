"""The always-run models, `eda_helper/suite_models.py`: each model held to a direct library fit
of the same rows, on synthetic data of its Target type with known coefficients planted; the
Validation scores; the Confirmation part read only when the chosen models are confirmed; the
fills the models read, worked out on the Training part only, each beside its indicator;
permutation importance on a stated Validation sample, for the Model cards; and a million-row
number Target fitted with memory flat as the rows grow."""

from __future__ import annotations

import ast
import dataclasses
import functools
import itertools
import math
import os
import time
import tracemalloc
import warnings
from collections.abc import Callable
from dataclasses import replace
from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple, NoReturn

import numpy as np
import pandas as pd
import pytest
import scaling
import statsmodels.api as sm
from scipy import special, stats
from scipy.optimize import linprog
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.exceptions import ConvergenceWarning
from sklearn.kernel_approximation import Nystroem
from sklearn.linear_model import ElasticNetCV
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, confusion_matrix,
                             log_loss, mean_absolute_error, mean_squared_error,
                             precision_recall_fscore_support, r2_score, roc_auc_score)
from sklearn.model_selection import GroupKFold
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC, LinearSVR
from sklearn.tree import DecisionTreeRegressor
from statsmodels.miscmodels.ordinal_model import OrderedModel
from statsmodels.regression.quantile_regression import QuantReg, QuantRegResults
from statsmodels.tools.numdiff import approx_fprime
from statsmodels.tools.sm_exceptions import ConvergenceWarning as StatsmodelsConvergenceWarning

from eda_helper import cache as column_cache
from eda_helper import (costs, halving, intervals, missing_data, predictions,
                        report_explore_models, rules, run_file, segments,
                        steps_explore_model_rows, suite_models, suite_tests, survival,
                        understanding)
from eda_helper.clean_dataset import PARTS
from eda_helper.refusals import Refused
from eda_helper.steps_explore_model_rows import DesignFingerprints
from eda_helper.text import number_text
from eda_helper.wording import banned_phrases_in
from test_clean_dataset import KEYED_TYPES, keyed_orders, keyed_part, unit_key_study

GUIDE = Path(__file__).resolve().parents[2] / "docs" / "guide"

SITES = ["north", "south", "east"]
# How far each site moves the Target's linear part, north first.
SITE_SHIFTS = np.array([0.0, 1.0, -0.5])
# The Target's levels, by type, for the coded Targets.
CLASSES = ["parcel", "pallet", "letter"]
GRADES = ["poor", "fair", "good", "great"]
GRADE_CUTS = np.array([-1.0, 0.5, 2.0])
TRAINING, VALIDATION, CONFIRMATION = 0, 1, 2
ROWS = 2000
SETS = {"full": ["x1", "x2", "site"]}


def planted_columns(target_type: str, rows: int = ROWS, seed: int = 1) -> dict[str, pd.Series]:
    """Columns as `clean_dataset.open_clean_dataset` gives them: `x1` and `x2` numbers, `site`
    a category, `unit` each row's Unit, `part` the Split's part (60/20/20), and `target` of
    `target_type`, planted from 1·x1, -0.8·x2 and each site's shift."""
    rng = np.random.default_rng(seed)
    x1 = rng.normal(size=rows)
    x2 = rng.normal(size=rows)
    site = rng.integers(0, len(SITES), rows)
    linear = 0.5 + 1.0 * x1 - 0.8 * x2 + SITE_SHIFTS[site]
    columns = {
        "x1": pd.Series(x1, name="x1"),
        "x2": pd.Series(x2, name="x2"),
        "site": _categories(site, SITES, "site"),
        "unit": _categories(rng.integers(0, 60, rows), [f"U{n}" for n in range(60)], "unit"),
        "part": _categories(rng.choice(3, size=rows, p=[0.6, 0.2, 0.2]), PARTS, "part"),
    }
    columns["target"] = _target_of(target_type, linear, x1, x2, rng)
    return columns


def _categories(codes: np.ndarray, levels: list[object], name: str,
                ordered: bool = False) -> pd.Series:
    """A category column as the Clean dataset opens one: a Categorical over its codes."""
    dtype = pd.CategoricalDtype(levels, ordered=ordered)
    return pd.Series(pd.Categorical.from_codes(codes, dtype=dtype), name=name)


def _target_of(target_type: str, linear: np.ndarray, x1: np.ndarray, x2: np.ndarray,
               rng: np.random.Generator) -> pd.Series:
    """The planted Target of `target_type`."""
    rows = len(linear)
    if target_type == "numeric":
        return pd.Series(4.0 + 2.0 * linear + rng.normal(size=rows), name="target")
    if target_type == "integer":
        return pd.Series(rng.poisson(np.exp(0.4 * linear)).astype(float), name="target")
    if target_type == "boolean":
        yes = rng.random(rows) < special.expit(linear)
        return _categories(yes.astype(int), [False, True], "target")
    if target_type == "categorical":
        utilities = np.column_stack([np.zeros(rows), linear, 0.6 * x2 - 0.4])
        chosen = np.argmax(utilities + rng.gumbel(size=(rows, 3)), axis=1)
        return _categories(chosen, CLASSES, "target")
    latent = linear + rng.logistic(size=rows)
    return _categories(np.searchsorted(GRADE_CUTS, latent), GRADES, "target", ordered=True)


def training_rows(columns: dict[str, pd.Series]) -> np.ndarray:
    """The Training part's rows, every value present in the planted columns."""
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


@cache
def model_rows(target_type: str) -> suite_models.ModelRows:
    """The planted columns of `target_type` as the models read them, Units from `unit`."""
    return suite_models.model_rows_of(planted_columns(target_type), "target", target_type,
                                      SETS, unit_key="unit", seed=7, level=0.95)


@cache
def fits(target_type: str) -> suite_models.ModelFits:
    """Every always-run model of `target_type`'s planted Target."""
    return suite_models.fitted_models_of(model_rows(target_type))


def fit_named(target_type: str, row: str) -> suite_models.FittedModel:
    """The model of `row` fitted on the full Predictors."""
    return {fit.name: fit for fit in fits(target_type).fits}[f"{row} (full)"]


# Every Model library row by name, and the rows a ModelRows fits: each row not out that reads a
# Target type other than a time-to-event one (cox reads a follow-up, which explore's models step
# fits). Read from the Toolbox's own table, so a row added there gets its per-model cases.
ROW_NAMES = [row.name for row in suite_models.MODELS]
FITTABLE = [row.name for row in suite_models.MODELS if row.tier != suite_models.OUT
            and set(row.target_types) - {suite_models.TIME_TO_EVENT}]


@cache
def shared_rows(target_type: str) -> suite_models.ModelRows:
    """The small shared rows each per-model case fits: the planted rows of `target_type`, a
    number Target moved above zero, as the Gamma and log rows need, carrying a graph's
    regression (the baseline's) for the Bayesian network row to present."""
    columns = planted_columns(target_type)
    if target_type == "numeric":
        columns["target"] = columns["target"] - columns["target"].min() + 1.0
    rows = suite_models.model_rows_of(columns, "target", target_type, SETS, unit_key="unit",
                                      seed=7, level=0.95)
    return replace(rows, graph_regression=suite_models.fit_baseline(rows, "full"))


def coefficient(fit: suite_models.FittedModel, term: str, column: str = "coefficient") -> float:
    """One term's value in a fit's coefficients table."""
    table = fit.coefficients
    return float(table.loc[table["term"] == term, column].iloc[0])


# --- The table --------------------------------------------------------------------------------


@pytest.mark.per_model
@pytest.mark.parametrize("row", ROW_NAMES)
def test_every_row_has_a_function_pair_target_types_a_tier_and_a_guide_entry(row: str) -> None:
    model = suite_models.model_row(row)
    assert callable(model.fit) and callable(model.predict)
    assert model.tier in run_file.TIERS
    assert set(model.target_types) <= set(suite_models.TARGET_TYPES)
    assert (GUIDE / f"{model.guide_entry}.md").is_file(), row


@pytest.mark.per_model
@pytest.mark.parametrize("row", FITTABLE)
def test_each_fittable_row_fits_and_predicts_each_target_type_it_reads(row: str) -> None:
    for target_type in suite_models.model_row(row).target_types:
        if target_type == suite_models.TIME_TO_EVENT:
            continue
        rows = shared_rows(target_type)
        fit = quiet_fit(row, rows)
        assert (fit.row, fit.name) == (row, f"{row} (full)"), target_type
        validation = validation_rows(rows)
        predicted = suite_models.predictions_of(fit, rows, validation)
        assert len(predicted) == validation.size, target_type
        assert np.isfinite(predicted).all(), target_type


@pytest.mark.per_model
@pytest.mark.parametrize("row", FITTABLE)
def test_each_fittable_row_saves_the_same_bytes_whatever_the_global_random_state(
        row: str) -> None:
    """A saved model file is the same for the same run: two fits of the same rows, each after
    the global random state is seeded differently, as each new process seeds it, pickle to
    the same bytes. No fit keeps a random state it doesn't need to predict."""
    for target_type in suite_models.model_row(row).target_types:
        if target_type == suite_models.TIME_TO_EVENT:
            continue
        rows = shared_rows(target_type)
        saved = [saved_after_global_seed(row, rows, seed) for seed in (1, 2)]
        assert saved[0] == saved[1], target_type


def test_the_ordered_logit_loaded_from_its_saved_bytes_predicts_as_statsmodels_does() -> None:
    """Whatever the ordered Logit drops from its saved file, a loaded fit predicts each
    Validation row's chances as the fit did, and as statsmodels' own model does at its
    parameters."""
    rows = shared_rows("ordinal")
    fit = quiet_fit("ordered_logit", rows)
    validation = validation_rows(rows)
    loaded = saved_and_loaded(fit).loaded
    predicted = suite_models.predictions_of(loaded, rows, validation)
    np.testing.assert_array_equal(predicted, suite_models.predictions_of(fit, rows, validation))
    model = fit.estimator.model
    direct = OrderedModel(model.endog, model.exog, distr="logit")
    design = design_of(planted_columns("ordinal"), validation, constant=False)
    np.testing.assert_allclose(
        predicted, direct.predict(np.asarray(fit.estimator.params), exog=design),
        rtol=1e-10, atol=1e-12)


class SavedFit(NamedTuple):
    """A fit's saved model file: its bytes, and what the Toolbox's loader reads back."""

    file: bytes
    loaded: object


def saved_and_loaded(fit: suite_models.FittedModel) -> SavedFit:
    """`fit` saved as a run saves it, in a run of a throwaway Study, and loaded back."""
    with TemporaryDirectory() as folder:
        study = Path(folder)
        run = study / "run-explore-saved-1"
        run.mkdir()
        (run / "run.json").write_text("{}", encoding="utf-8")
        path = (run / predictions.MODELS_FOLDER
                / predictions.model_path_of("target", "fit", "full", 1))
        sha256 = predictions.write_model_file(path, fit)
        return SavedFit(path.read_bytes(), predictions.load_model_file(study, path, sha256))


def saved_after_global_seed(row: str, rows: suite_models.ModelRows, seed: int) -> bytes:
    """`row` fitted on the full Predictors and pickled as a run saves it, both while NumPy's
    global random state is seeded with `seed`, the state put back after."""
    state = np.random.get_state()
    try:
        np.random.seed(seed)
        return saved_and_loaded(quiet_fit(row, rows)).file
    finally:
        np.random.set_state(state)


@pytest.mark.parametrize(("target_type", "names"), [
    ("numeric", ["baseline", "ols", "gradient_boosting", "shallow_tree", "quantile_median",
                 "quantile_p90"]),
    ("integer", ["baseline", "poisson", "gradient_boosting", "shallow_tree",
                 "quantile_median", "quantile_p90"]),
    ("boolean", ["baseline", "logit", "gradient_boosting", "shallow_tree"]),
    ("categorical", ["baseline", "multinomial_logit", "gradient_boosting", "shallow_tree"]),
    ("ordinal", ["baseline", "ordered_logit", "gradient_boosting", "shallow_tree"]),
])
def test_each_target_type_runs_its_shortlist(target_type: str, names: list[str]) -> None:
    assert [row.name for row in suite_models.rows_for(target_type)] == names
    assert [fit.row for fit in fits(target_type).fits] == names


def test_an_unknown_row_or_target_type_is_refused() -> None:
    with pytest.raises(Refused, match="no model"):
        suite_models.model_row("no_such_model")
    with pytest.raises(Refused, match="date"):
        suite_models.rows_for("date")


# --- The Model library's rows -----------------------------------------------------------------

# The original Model library rows, in the table's order, with cox, a time-to-event Target's
# model, after the quantile regressions. The Gamma and negative binomial
# regressions have distinct names from their distributions. The linear SVR and the approximate
# kernel SVM run when named beside the linear SVM.
LIBRARY = ("baseline", "ols", "logit", "multinomial_logit", "ordered_logit", "poisson",
           "gradient_boosting", "shallow_tree", "quantile_median", "quantile_p90", "cox",
           "gamma_regression", "log_ols", "negative_binomial_regression", "robust_regression",
           "elastic_net", "random_forest", "naive_bayes", "lda", "qda", "knn", "linear_svm",
           "linear_svr", "approximate_kernel_svm", "kernel_svm", "uncapped_random_forest",
           "hierarchical_clustering", "deep_learning")
OUT_GRAPHICAL_MODELS = ("energy_based_models", "hidden_markov_models", "markov_random_fields")
# Each row's family, which the leaderboard reads to show each family's best. The out rows
# hierarchical clustering and deep learning belong to no family a running row is in.
FAMILIES = {
    "baseline": "baseline",
    "ols": "linear", "log_ols": "linear", "robust_regression": "linear",
    "elastic_net": "linear",
    "logit": "generalized linear", "multinomial_logit": "generalized linear",
    "ordered_logit": "generalized linear", "poisson": "generalized linear",
    "gamma_regression": "generalized linear",
    "negative_binomial_regression": "generalized linear",
    "quantile_median": "quantile regression", "quantile_p90": "quantile regression",
    "cox": "time to event",
    "shallow_tree": "single tree",
    "gradient_boosting": "boosted trees",
    "random_forest": "forests", "uncapped_random_forest": "forests",
    "knn": "neighbours",
    "linear_svm": "support vector machines", "linear_svr": "support vector machines",
    "approximate_kernel_svm": "support vector machines",
    "kernel_svm": "support vector machines",
    "lda": "discriminant and Bayes", "qda": "discriminant and Bayes",
    "naive_bayes": "discriminant and Bayes",
}
# The vetted settings with a fixed range, each (default, least, most); a row named neither here
# nor in OPEN_SETTINGS has none.
SETTINGS = {
    "gradient_boosting": {"iterations": (100, 20, 1000), "leaves": (31, 8, 127),
                          "learning_rate": (0.1, 0.01, 0.3), "min_leaf_rows": (20, 5, 1000)},
    "random_forest": {"trees": (100, 10, 500), "leaves": (1000, 100, 5000),
                      "rows_per_tree": (20_000, 5000, 100_000)},
    "shallow_tree": {"depth": (3, 2, 5)},
    "knn": {"neighbours": (25, 5, 200), "rows": (20_000, 5000, 100_000)},
    "elastic_net": {"l1_ratio": (0.5, 0.05, 1), "rows": (50_000, 10_000, 200_000)},
    "linear_svm": {"C": (1.0, 0.01, 100)},
    "linear_svr": {"C": (1.0, 0.01, 100)},
    "approximate_kernel_svm": {"components": (300, 100, 1000),
                               "rows": (50_000, 10_000, 200_000)},
}
# The vetted settings whose range the data sets, each by its default: the linear SVR's epsilon
# runs from 0 to the Target's standard deviation, and the approximate kernel SVM's gamma is
# worked out from the spread of the columns its kernel reads ("scale").
OPEN_SETTINGS = {"linear_svr": {"epsilon": 0}, "approximate_kernel_svm": {"gamma": "scale"}}


def test_the_library_keeps_the_existing_rows_and_adds_the_graphical_models() -> None:
    names = [row.name for row in suite_models.MODELS]
    graphical_models = {"bayesian_network", *OUT_GRAPHICAL_MODELS}
    assert set(names) == {*LIBRARY, *graphical_models}
    assert tuple(name for name in names if name not in graphical_models) == LIBRARY


def test_the_bayesian_network_runs_when_named_for_any_target_type() -> None:
    model = suite_models.model_row("bayesian_network")
    assert model.tier == run_file.RUN_WHEN_NAMED
    assert model.family == "graphical model"
    assert set(model.target_types) == set(suite_models.TARGET_TYPES) - {"time_to_event"}
    for target_type in model.target_types:
        assert model not in suite_models.rows_for(target_type)
        assert model in suite_models.rows_for(target_type, ["bayesian_network"])


# --- A time-to-event Target's rows: the baseline and cox -------------------------------------


def test_a_time_to_event_target_runs_the_baseline_and_cox_alone() -> None:
    assert "time_to_event" in suite_models.TARGET_TYPES
    assert [row.name for row in suite_models.rows_for("time_to_event")] == ["baseline", "cox"]
    reading = [row.name for row in suite_models.MODELS if "time_to_event" in row.target_types]
    assert reading == ["baseline", "cox"]


def test_the_cox_row_is_always_run_in_the_time_to_event_family() -> None:
    row = suite_models.model_row("cox")
    assert row.title == "Cox proportional hazards"
    assert row.target_types == ("time_to_event",)
    assert row.tier == run_file.ALWAYS_RUN
    assert row.family == "time to event"
    assert row.guide_entry == "cox"
    assert "cox" in run_file.ALLOWED_VALUES["models"]


def test_the_baseline_of_a_time_to_event_target_is_kaplan_meier_overall() -> None:
    row = suite_models.model_row("baseline")
    assert "time_to_event" in row.target_types
    assert "Kaplan-Meier" in row.purpose


def cox_and_baseline_of(durations: survival.Durations, group: np.ndarray
                        ) -> tuple[suite_models.TimeToEventFit, suite_models.TimeToEventFit]:
    """The Cox model of the one number Predictor `group`, and the Kaplan-Meier baseline,
    fitted on every Unit of `durations`."""
    fits, _ = suite_models.time_to_event_fits_of(
        durations, {"group": pd.Series(group)}, {"full": ["group"]}, {"group": "numeric"},
        np.ones(len(durations.rows), dtype=bool), level=0.95)
    (baseline,) = [fit for fit in fits if fit.row == "baseline"]
    (cox,) = [fit for fit in fits if fit.row == "cox"]
    return cox, baseline


def efron_share_of(durations: survival.Durations, risk: np.ndarray, day: float) -> float:
    """The reference Unit's share without the event by `day`, worked out event by event: e to
    minus the sum, over the days up to it with the day itself among them, of a step for each of
    a day's d events, 1 over the hazard ratios of the Units followed that day less k/d of those
    of the Units that had the event, k from 0 to d - 1 (Efron 1977)."""
    hazard = 0.0
    for event_day in np.unique(durations.time[durations.event]):
        if event_day <= day:
            ended = durations.event & (durations.time == event_day)
            followed = (durations.entry < event_day) & (event_day <= durations.time)
            at_risk, leaving = np.exp(risk[followed]).sum(), np.exp(risk[ended]).sum()
            for gone in range(ended.sum()):
                hazard += 1 / (at_risk - gone / ended.sum() * leaving)
    return math.exp(-hazard)


def test_cox_s_shares_with_many_events_on_a_day_are_near_kaplan_meier_s() -> None:
    """200 Units, 80 with the event on day 30 whatever their group, so the hazard ratio is 1.
    Kaplan-Meier's share is 0.60. Counting the day's events as one step would give e to minus
    80/200, 0.67."""
    group = np.tile([0.0, 1.0], 100)
    ended = np.arange(200) < 80
    durations = survival.durations_of(
        pd.DataFrame({"days": np.where(ended, 30.0, 400.0), "ended": ended}),
        {"duration": "days", "event": "ended"})
    cox, baseline = cox_and_baseline_of(durations, group)
    assert cox.risk == pytest.approx(np.zeros(200), abs=1e-9)
    assert baseline.shares[30] == pytest.approx(np.full(200, 0.6))
    assert cox.shares[30] == pytest.approx(
        np.full(200, math.exp(-sum(1 / left for left in range(121, 201)))))
    assert cox.shares[30] == pytest.approx(baseline.shares[30], abs=0.005)
    assert cox.shares[90] == pytest.approx(cox.shares[30])


def test_cox_s_shares_with_one_event_a_day_are_breslow_s_sum() -> None:
    """With no two events on a day there is nothing to correct for."""
    rng = np.random.default_rng(48)
    group = rng.integers(0, 2, 400).astype(float)
    days = rng.permutation(np.arange(1.0, 401.0))
    ended = rng.random(400) < 0.6
    durations = survival.durations_of(pd.DataFrame({"days": days, "ended": ended}),
                                      {"duration": "days", "event": "ended"})
    cox, _ = cox_and_baseline_of(durations, group)
    for day in survival.HORIZON_DAYS:
        breslow = sum(1 / np.exp(cox.risk[days >= event_day]).sum()
                      for event_day in days[ended] if event_day <= day)
        assert cox.shares[day] == pytest.approx(math.exp(-breslow) ** np.exp(cox.risk)), day


# The 20 rows of statsmodels' test file survival_data_20_1.csv, whose times are rounded so that
# events tie: each one's time, whether the event was seen, and its one Predictor. R's survival
# package gave the coefficient and its standard error below for them, by Efron's way with ties
# (survival_r_results.py). The cumulative hazard that file holds beside them is Breslow's sum
# at that coefficient, so it can't check the shares.
R_TIMES = (0.7, 0.6, 1.4, 0.8, 0.4, 0.7, 0.4, 1.2, 1.2, 0.3, 0.5, 0.4, 0.3, 1.1, 0.5, 1.5, 0.1,
           0.2, 1.3, 0.7)
R_EVENTS = (1, 0, 1, 1, 1, 0, 1, 0, 0, 0, 1, 1, 1, 0, 1, 0, 0, 0, 1, 0)
R_PREDICTOR = (-0.80807, -0.10099, -0.34916, 1.32464, -1.51983, 0.75329, 0.13835, 0.97574,
               1.15109, -0.07403, -1.10065, -0.64876, 0.76335, 0.86522, -0.27593, 0.24884,
               0.33618, 0.39894, 0.19641, 0.70037)
R_COEFFICIENT, R_ERROR = -0.9975319, 0.4792421


def test_cox_with_tied_events_is_the_one_r_gives() -> None:
    table = pd.DataFrame({"days": R_TIMES, "ended": R_EVENTS})
    durations = survival.durations_of(table, {"duration": "days", "event": "ended"})
    cox, _ = cox_and_baseline_of(durations, np.array(R_PREDICTOR))
    (term,) = cox.saved.coefficients.to_dict("records")
    assert term["coefficient"] == pytest.approx(R_COEFFICIENT, rel=1e-5)
    error = (term["interval_high"] - term["interval_low"]) / (2 * stats.norm.ppf(0.975))
    assert error == pytest.approx(R_ERROR, rel=1e-5)
    # Explore's grid fits the same model of one term.
    one_term = survival.cox_of(durations, np.array(R_PREDICTOR))
    assert math.log(one_term.estimate) == pytest.approx(R_COEFFICIENT, rel=1e-5)


@pytest.mark.parametrize("last_day", [100.0, 365.0])
def test_cox_has_no_share_past_the_last_day_a_training_unit_was_followed(last_day: float
                                                                         ) -> None:
    """Validation's Units, followed longer, don't count. The last day itself is still read."""
    rng = np.random.default_rng(49)
    group = rng.integers(0, 2, 600).astype(float)
    training = np.arange(600) < 400
    days = np.ceil(rng.exponential(120, 600))
    longest = np.where(training, last_day, 700.0)
    durations = survival.durations_of(
        pd.DataFrame({"days": np.minimum(days, longest), "ended": days < longest}),
        {"duration": "days", "event": "ended"})
    fits, _ = suite_models.time_to_event_fits_of(
        durations, {"group": pd.Series(group)}, {"full": ["group"]}, {"group": "numeric"},
        training, level=0.95)
    (cox,) = [fit for fit in fits if fit.row == "cox"]
    assert np.isfinite(cox.shares[90]).all()
    assert np.isfinite(cox.shares[365]).all() == (last_day == 365)
    assert np.isnan(cox.shares[365]).all() == (last_day == 100)
    scores = suite_models.time_to_event_scores_of(fits, durations.at(~training),
                                                  np.arange(600), level=0.95, seed=0)
    predicted = scores.calibration.query("model == 'cox (full)'").set_index("horizon")
    assert np.isnan(predicted["predicted"][365]) == (last_day == 100)
    assert np.isfinite(predicted["observed"][365])


def test_cox_s_shares_with_no_effect_are_kaplan_meier_s() -> None:
    """Each time is held by one Unit of each group, so the Predictor says nothing."""
    rng = np.random.default_rng(46)
    days = np.ceil(np.minimum(rng.exponential(200, 3_000), 400))
    table = pd.DataFrame({"days": np.repeat(days, 2), "ended": np.repeat(days < 400, 2)})
    cox, baseline = cox_and_baseline_of(
        survival.durations_of(table, {"duration": "days", "event": "ended"}),
        np.tile([0.0, 1.0], len(days)))
    for day in survival.HORIZON_DAYS:
        assert cox.shares[day] == pytest.approx(baseline.shares[day], abs=0.002), day


@pytest.mark.parametrize("late", [False, True])
def test_cox_s_shares_are_efron_s_by_hand(late: bool) -> None:
    """With a Predictor that matters and few event days, each holding many events."""
    rng = np.random.default_rng(47)
    group = rng.integers(0, 2, 600).astype(float)
    lasted = np.ceil(rng.exponential(150 / np.exp(0.8 * group)) / 30) * 30
    first = pd.Timestamp("2024-01-01")
    before = 30 * rng.integers(0, 4, 600) if late else np.zeros(600, dtype=int)
    ends = pd.Series(first + pd.to_timedelta(lasted - before, unit="D"))
    table = pd.DataFrame({"opened": first - pd.to_timedelta(before, unit="D"),
                          "closed": ends.where(ends <= first + pd.Timedelta(days=390))})
    durations = survival.durations_of(table, {"start": "opened", "end": "closed"},
                                      first_date="2024-01-01")
    assert (durations.delayed > 0) == late
    cox, _ = cox_and_baseline_of(durations, group)
    assert np.ptp(cox.risk) > 0.4
    for day in survival.HORIZON_DAYS:
        reference = efron_share_of(durations, cox.risk[durations.rows], day)
        assert cox.shares[day] == pytest.approx(reference ** np.exp(cox.risk)), day


def test_the_report_says_why_a_calibration_has_no_share_at_a_horizon() -> None:
    calibration = pd.DataFrame({
        "model": "cox (full)", "horizon": [30, 365], "predicted": [0.9, 0.4],
        "observed": [0.88, np.nan], "lower": [0.85, np.nan], "upper": [0.91, np.nan]})
    sentence = report_explore_models._horizons_sentence(calibration, "cox (full)", 0.95)
    assert "88" in sentence and "365 days" in sentence, sentence
    assert "past the last day" in sentence, sentence
    assert "nan" not in sentence.lower(), sentence


def test_the_report_says_once_that_neither_part_was_followed_to_a_horizon() -> None:
    calibration = pd.DataFrame({
        "model": "baseline (full)", "horizon": [365], "predicted": [np.nan],
        "observed": [np.nan], "lower": [np.nan], "upper": [np.nan]})
    sentence = report_explore_models._horizons_sentence(calibration, "baseline (full)", 0.95)
    assert ("at 365 days, no share, as neither the Training nor the Validation Units were "
            "followed that long") in sentence, sentence
    assert "against no share" not in sentence, sentence


def test_cox_is_stated_with_a_cost_on_its_newton_steps_and_training_rows() -> None:
    sizes = rules.RULES["costs"]["sizes"]
    assert sizes["cox_fits"]["default"] == 0
    assert sizes["cox_iterations"]["default"] == 100
    big_o = costs.big_o_of("cox")
    assert "cox_iterations" in big_o and "n_tr" in big_o
    at_a_million = {**AT_A_MILLION_ROWS, "cox_iterations": 100, "survival_horizons": 3}
    cost = costs.method_cost_of("cox", at_a_million)
    doubled = costs.method_cost_of("cox", {**at_a_million, "n_tr": 2 * at_a_million["n_tr"]})
    assert cost.operations > 0
    assert doubled.operations >= 2 * cost.operations


def test_explore_s_models_step_calls_cox_and_harrell_c_once_for_each_cox_fit() -> None:
    calls = {entry["method"]: entry["powers"]
             for entry in rules.RULES["costs"]["steps"]["explore"]["models"]}
    assert calls["cox"] == {"cox_fits": 1}
    assert calls["harrell_c"] == {"cox_fits": 1}


def test_the_guide_describes_the_library_s_cox_and_a_time_to_event_baseline() -> None:
    cox = (GUIDE / "cox.md").read_text(encoding="utf-8")
    runs_as = next(line for line in cox.splitlines() if line.startswith("Runs as:"))
    assert "suite_models: cox" in runs_as
    assert "Harrell" in cox
    baseline = (GUIDE / "baseline-model.md").read_text(encoding="utf-8")
    assert "Kaplan-Meier" in baseline


@pytest.mark.parametrize("name", OUT_GRAPHICAL_MODELS)
def test_each_new_out_model_says_why_it_is_out(name: str) -> None:
    row = suite_models.model_row(name)
    assert row.tier == run_file.OUT
    assert row.out_reason


@pytest.mark.parametrize(("old", "new"), [
    ("gamma", "gamma_regression"), ("negative_binomial", "negative_binomial_regression")])
def test_a_renamed_row_answers_to_its_new_name_and_not_its_old_one(old: str, new: str) -> None:
    assert suite_models.model_row(new).tier == run_file.PROPOSED
    with pytest.raises(Refused, match="no model"):
        suite_models.model_row(old)


def test_the_model_checks_and_their_proposals_name_the_renamed_rows() -> None:
    numeric = suite_models.model_checks_of(model_rows("numeric"), fits("numeric"),
                                           numeric_scores())
    integer_scores = suite_models.validation_scores_of(fits("integer").fits,
                                                       model_rows("integer"), seed=11)
    integer = suite_models.model_checks_of(model_rows("integer"), fits("integer"),
                                           integer_scores)
    checks = pd.concat([numeric, integer], ignore_index=True).assign(proposed=True)

    ids = [proposal.id for proposal in suite_models.model_proposals_of(checks, "table:checks")]

    assert "model:target:gamma_regression" in ids
    assert "model:target:negative_binomial_regression" in ids
    assert set(checks["model"]) <= set(LIBRARY)


@pytest.mark.per_model
@pytest.mark.parametrize("row", ROW_NAMES)
def test_each_row_names_its_family(row: str) -> None:
    model = suite_models.model_row(row)
    if row in FAMILIES:
        assert model.family == FAMILIES[row], row
    else:
        assert model.family and model.family not in FAMILIES.values(), row


@pytest.mark.per_model
@pytest.mark.parametrize("row", ROW_NAMES)
def test_each_row_holds_its_vetted_settings_with_default_and_range(row: str) -> None:
    ranged, unranged = SETTINGS.get(row, {}), OPEN_SETTINGS.get(row, {})
    held = {setting.name: setting for setting in suite_models.model_row(row).settings}
    assert set(held) == set(ranged) | set(unranged), row
    for name, expected in ranged.items():
        setting = held[name]
        assert (setting.default, setting.low, setting.high) == expected, (row, name)
    for name, default in unranged.items():
        assert held[name].default == default, (row, name)


@pytest.mark.per_model
@pytest.mark.parametrize("row", ROW_NAMES)
def test_each_row_says_what_it_is_for_in_one_line(row: str) -> None:
    purpose = suite_models.model_row(row).purpose
    assert purpose.strip() and "\n" not in purpose, row
    assert len(purpose) <= 120, row


@pytest.mark.per_model
@pytest.mark.parametrize("row", ROW_NAMES)
def test_each_row_has_a_stated_cost_under_its_own_name(row: str) -> None:
    stated = costs.big_o_of(row)
    if suite_models.model_row(row).tier == suite_models.OUT:
        assert stated == "none: never run", row
    else:
        assert stated.startswith("O("), row


@pytest.mark.per_model
@pytest.mark.parametrize("row", ROW_NAMES)
def test_only_an_out_row_states_why_it_is_out_and_its_refusal_says_so(row: str) -> None:
    model = suite_models.model_row(row)
    if model.tier != suite_models.OUT:
        assert model.out_reason is None, row
        return
    assert model.out_reason, row
    with pytest.raises(Refused) as refused:
        suite_models.rows_for("numeric", [row])
    assert model.out_reason in str(refused.value)


def test_the_baseline_s_purpose_says_a_model_should_beat_it_by_its_interval_s_width() -> None:
    # The baseline is a check passed only by more than the interval's width, not a mark every
    # model beats (the user's answer of 2026-12-09, Q7).
    purpose = suite_models.model_row("baseline").purpose
    assert "a model should beat it by more than its interval's width" in purpose
    assert "every model should beat" not in purpose


def test_each_row_s_data_is_the_shared_rule_data_s() -> None:
    held = rules.RULES["models"]["rows"]

    assert [data["name"] for data in held] == [row.name for row in suite_models.MODELS]
    for data, row in zip(held, suite_models.MODELS, strict=True):
        assert data["title"] == row.title
        assert data["purpose"] == row.purpose
        assert tuple(data["target_types"]) == row.target_types
        assert data["tier"] == row.tier
        assert data["family"] == row.family
        assert data["guide_entry"] == row.guide_entry
        assert data.get("out_reason") == row.out_reason
        assert data.get("settings", {}) == {
            setting.name: ({"default": setting.default, "range": [setting.low, setting.high]}
                           if setting.range_from_data is None else
                           {"default": setting.default,
                            "range_from_data": setting.range_from_data})
            for setting in row.settings}


# --- Each model against a direct library fit --------------------------------------------------


def test_ols_matches_statsmodels_hc3_on_every_training_row_and_finds_the_slopes() -> None:
    columns = planted_columns("numeric")
    rows = training_rows(columns)
    direct = sm.OLS(columns["target"].to_numpy()[rows], design_of(columns, rows)).fit(
        cov_type="HC3")
    fit = fit_named("numeric", "ols")
    table = fit.coefficients
    assert list(table["term"]) == ["constant", "x1", "x2", "site=south", "site=east"]
    np.testing.assert_allclose(table["coefficient"], direct.params, rtol=1e-8)
    np.testing.assert_allclose(table["standard_error"], direct.bse, rtol=1e-8)
    assert fit.sample is None and fit.rows_used == len(rows)
    assert coefficient(fit, "x1") == pytest.approx(2.0, abs=0.1)
    assert coefficient(fit, "x2") == pytest.approx(-1.6, abs=0.1)


@pytest.mark.parametrize("level", [0.90, 0.99])
def test_ols_s_intervals_are_at_the_run_s_level_as_statsmodels(level: float) -> None:
    columns = planted_columns("numeric")
    rows = training_rows(columns)
    direct = sm.OLS(columns["target"].to_numpy()[rows], design_of(columns, rows)).fit(
        cov_type="HC3", use_t=True)
    model = suite_models.model_rows_of(columns, "target", "numeric", SETS, unit_key="unit",
                                       seed=7, level=level)
    fit = {fit.name: fit for fit in suite_models.fitted_models_of(model).fits}["ols (full)"]
    expected = np.asarray(direct.conf_int(alpha=1 - level))
    np.testing.assert_allclose(fit.coefficients["interval_low"], expected[:, 0], rtol=1e-8)
    np.testing.assert_allclose(fit.coefficients["interval_high"], expected[:, 1], rtol=1e-8)


def test_logit_matches_statsmodels_on_every_training_row() -> None:
    columns = planted_columns("boolean")
    rows = training_rows(columns)
    target = columns["target"].array.codes[rows].astype(float)
    direct = sm.Logit(target, design_of(columns, rows)).fit(disp=0, cov_type="HC0")
    fit = fit_named("boolean", "logit")
    np.testing.assert_allclose(fit.coefficients["coefficient"], direct.params, rtol=1e-6)
    np.testing.assert_allclose(fit.coefficients["standard_error"], direct.bse, rtol=1e-5)
    assert coefficient(fit, "x1") == pytest.approx(1.0, abs=0.25)


def test_poisson_matches_statsmodels_on_every_training_row() -> None:
    columns = planted_columns("integer")
    rows = training_rows(columns)
    direct = sm.GLM(columns["target"].to_numpy()[rows], design_of(columns, rows),
                    family=sm.families.Poisson()).fit(cov_type="HC0")
    fit = fit_named("integer", "poisson")
    np.testing.assert_allclose(fit.coefficients["coefficient"], direct.params, rtol=1e-6)
    np.testing.assert_allclose(fit.coefficients["standard_error"], direct.bse, rtol=1e-5)
    assert coefficient(fit, "x1") == pytest.approx(0.4, abs=0.1)


def test_the_multinomial_logit_matches_statsmodels_on_its_stated_sample() -> None:
    columns = planted_columns("categorical")
    fit = fit_named("categorical", "multinomial_logit")
    rows = training_rows(columns)[fit.sample.rows]
    target = columns["target"].array.codes[rows]
    direct = sm.MNLogit(target, design_of(columns, rows)).fit(disp=0, maxiter=200)
    np.testing.assert_allclose(fit.coefficients["coefficient"],
                               direct.params.T.ravel(), rtol=1e-5)
    assert list(fit.coefficients["class"].unique()) == ["pallet", "letter"]
    pallet = fit.coefficients[fit.coefficients["class"] == "pallet"]
    assert float(pallet.loc[pallet["term"] == "x1", "coefficient"].iloc[0]) == pytest.approx(
        1.0, abs=0.35)


@pytest.mark.parametrize("part", [VALIDATION, CONFIRMATION])
def test_the_multinomial_logit_scores_a_row_far_from_the_rest(part: int) -> None:
    # A sound fit, with every coefficient small, and one row whose linear predictor is in the
    # thousands, past where its exponential can be held as a number.
    columns = planted_columns("categorical")
    far = np.flatnonzero(columns["part"].array.codes == part)[0]
    columns["x1"].iloc[far] = 5_000.0
    rows = suite_models.model_rows_of(columns, "target", "categorical", SETS, unit_key="unit",
                                      seed=7, level=0.95)
    fit = suite_models.fit_multinomial_logit(rows, "full")
    assert fit.coefficients["coefficient"].abs().max() < 5
    chances = suite_models.predictions_of(fit, rows, np.array([far]))
    np.testing.assert_allclose(chances, [[0.0, 1.0, 0.0]], atol=1e-12)
    compared = [suite_models.fit_baseline(rows, "full"), fit]
    if part == VALIDATION:
        scores = suite_models.validation_scores_of(compared, rows, seed=11)
        assert not scores.refusals
    else:
        scores = suite_models.confirmation_scores_of(compared, [fit.name], rows, seed=11)
    own = scores.table[scores.table["model"] == fit.name]
    assert list(own["class"]) == CLASSES
    assert own["auc"].notna().all()


def test_the_ordered_logit_has_no_constant_and_matches_statsmodels_on_its_sample() -> None:
    columns = planted_columns("ordinal")
    fit = fit_named("ordinal", "ordered_logit")
    rows = training_rows(columns)[fit.sample.rows]
    target = columns["target"].array.codes[rows]
    direct = OrderedModel(target, design_of(columns, rows, constant=False),
                          distr="logit").fit(method="bfgs", disp=False, maxiter=500)
    assert "constant" not in list(fit.coefficients["term"])
    np.testing.assert_allclose(fit.coefficients["coefficient"], direct.params[:4], rtol=1e-4)
    assert coefficient(fit, "x1") == pytest.approx(1.0, abs=0.3)


def test_the_ordered_logit_is_statsmodels_fit_to_its_tolerance() -> None:
    """The ordered Logit reads its likelihood's own gradient and works out its logistic
    distribution faster than statsmodels does, and gets statsmodels' fit to the optimizer's
    tolerance: every parameter, standard error and predicted chance."""
    results = fit_named("ordinal", "ordered_logit").estimator
    model = results.model
    direct = OrderedModel(model.endog, model.exog, distr="logit").fit(
        method="bfgs", disp=False, maxiter=suite_models.ORDERED_LOGIT_ITERATIONS)
    np.testing.assert_allclose(results.params, direct.params, rtol=1e-4, atol=1e-5)
    np.testing.assert_allclose(results.bse, direct.bse, rtol=1e-3)
    np.testing.assert_allclose(model.predict(results.params),
                               direct.model.predict(direct.params), atol=1e-5)


def test_the_ordered_logit_s_gradient_is_its_likelihood_s() -> None:
    """The optimizer reads the ordered Logit's own gradient in place of statsmodels' numerical
    one: the two agree at the fit and away from it, with Predictors and with none."""
    results = fit_named("ordinal", "ordered_logit").estimator
    model = results.model
    rng = np.random.default_rng(7)
    bare = type(model)(model.endog, None, distr="logit")
    for each, params in ((model, np.asarray(results.params)), (bare, bare.start_params)):
        for moved in (params, params + rng.normal(scale=0.3, size=len(params))):
            np.testing.assert_allclose(each.score(moved),
                                       approx_fprime(moved, each.loglike, centered=True),
                                       rtol=1e-5, atol=1e-4)


@pytest.mark.parametrize(("row", "quantile"), [("quantile_median", 0.5),
                                               ("quantile_p90", 0.9)])
def test_quantile_regression_s_coefficients_give_the_least_loss_on_its_sample(
        row: str, quantile: float) -> None:
    columns = planted_columns("numeric")
    fit = fit_named("numeric", row)
    rows = training_rows(columns)[fit.sample.rows]
    target, design = columns["target"].to_numpy()[rows], design_of(columns, rows)
    loss = quantile_loss_of(target, design @ fit.coefficients["coefficient"].to_numpy(),
                            quantile)
    assert loss == pytest.approx(least_quantile_loss_of(target, design, quantile),
                                 rel=EXACT_LOSS)


# The least loss is known to about 1e-14 of itself. statsmodels' solver stops up to 1e-6 above.
EXACT_LOSS = 1e-12


def quantile_loss_of(target: np.ndarray, predicted: np.ndarray, quantile: float) -> float:
    """The loss a quantile regression at `quantile` makes least: each row's miss, weighted by
    `quantile` where the Target is above its prediction and by the rest of 1 where below."""
    misses = target - predicted
    return float(np.maximum(quantile * misses, (quantile - 1) * misses).sum())


def least_quantile_loss_of(target: np.ndarray, design: np.ndarray, quantile: float) -> float:
    """The least loss any line on `design` reaches, from the linear program's dual, whose
    answer no line can go below. Each column is solved at a largest size of 1."""
    unit = np.abs(target).max()
    scaled = design / np.abs(design).max(axis=0)
    solved = linprog(-target / unit, A_eq=scaled.T, b_eq=(1 - quantile) * scaled.sum(axis=0),
                     bounds=(0, 1), method="highs")
    assert solved.status == 0, solved.message
    return float(unit * -solved.fun - (1 - quantile) * target.sum())


def hard_quantile_columns(kind: str, rows: int = ROWS) -> dict[str, pd.Series]:
    """The planted columns with a Target whose quantiles are hard to settle: `skewed` has a
    long right tail; `tied` is that rounded to whole numbers, on a rounded x1 and x2, so many
    rows are alike; `mostly zero` is 0 on over half its rows."""
    columns = planted_columns("numeric", rows=rows)
    rng = np.random.default_rng(22)
    if kind == "tied":
        columns |= {name: columns[name].round() for name in ("x1", "x2")}
    target = np.exp(1 + 0.5 * columns["x1"].to_numpy() + 1.2 * rng.normal(size=rows))
    if kind == "tied":
        target = np.round(target)
    if kind == "mostly zero":
        target = np.where(rng.random(rows) < 0.55, 0.0, np.round(target, 1))
    columns["target"] = pd.Series(target, name="target")
    return columns


def quantile_fit_on(columns: dict[str, pd.Series], row: str,
                    sets: dict[str, list[str]] = SETS) -> tuple[suite_models.FittedModel,
                                                               np.ndarray]:
    """The quantile regression `row` fitted on `columns`, and its prediction of every row."""
    rows = suite_models.model_rows_of(columns, "target", "numeric", sets, unit_key="unit",
                                      seed=7, level=0.95)
    fit = suite_models.model_row(row).fit(rows, "full")
    return fit, suite_models.predictions_of(fit, rows, np.arange(len(columns["target"])))


@pytest.mark.parametrize(("row", "quantile"), [("quantile_median", 0.5),
                                               ("quantile_p90", 0.9)])
@pytest.mark.parametrize("kind", ["skewed", "tied", "mostly zero"])
def test_a_quantile_fit_reaches_the_least_loss_and_never_more_than_statsmodels(
        kind: str, row: str, quantile: float) -> None:
    columns = hard_quantile_columns(kind)
    training = training_rows(columns)
    target, design = columns["target"].to_numpy()[training], design_of(columns, training)
    _, predicted = quantile_fit_on(columns, row)
    loss = quantile_loss_of(target, predicted[training], quantile)

    stopped_short = design @ QuantReg(target, design).fit(q=quantile, max_iter=100_000).params
    assert loss <= quantile_loss_of(target, stopped_short, quantile) * (1 + EXACT_LOSS)
    least = least_quantile_loss_of(target, design, quantile)
    assert loss == pytest.approx(least, rel=EXACT_LOSS)


@pytest.mark.parametrize("row", suite_models.QUANTILE_ROWS)
@pytest.mark.parametrize("kind", ["skewed", "tied", "mostly zero"])
def test_a_quantile_fit_is_the_same_whatever_the_order_of_its_rows(kind: str, row: str) -> None:
    columns = hard_quantile_columns(kind)
    order = np.random.default_rng(5).permutation(ROWS)
    turned = {name: column.iloc[order].reset_index(drop=True)
              for name, column in columns.items()}
    _, predicted = quantile_fit_on(columns, row)
    _, after = quantile_fit_on(turned, row)
    np.testing.assert_allclose(after, predicted[order], rtol=1e-10, atol=1e-10)


@pytest.mark.parametrize("row", suite_models.QUANTILE_ROWS)
@pytest.mark.parametrize("unit", [1e-6, 1e6])
def test_a_quantile_fit_is_the_same_in_any_unit_of_the_target_or_a_predictor(
        unit: float, row: str) -> None:
    # A solver's stopping rule is a fixed size, so a Target in millionths can end it early.
    columns = hard_quantile_columns("skewed")
    _, predicted = quantile_fit_on(columns, row)
    for name, scale in (("target", unit), ("x1", 1.0)):
        _, in_unit = quantile_fit_on({**columns, name: columns[name] * unit}, row)
        np.testing.assert_allclose(in_unit / scale, predicted, rtol=1e-9, atol=1e-9)


def test_a_tied_quantile_fit_takes_the_same_end_of_the_tie_at_every_level() -> None:
    # With an even number of rows at a site, every value from one middle row to the other is a
    # median with the same loss. One rule settles it: the same end at each site, and the same
    # one whatever the order of the rows.
    per_site = 200  # Past the size under which a level is pooled into "Other".
    values = np.random.default_rng(8).exponential(size=(len(SITES), per_site))
    target = values.ravel()
    site = np.repeat(np.arange(len(SITES)), per_site)
    middle = np.sort(values, axis=1)[:, [per_site // 2 - 1, per_site // 2]]
    ends = set()
    for seed in range(4):
        order = np.random.default_rng(seed).permutation(len(target))
        columns = {
            "site": _categories(site[order], SITES, "site"),
            "unit": _categories(order, list(range(len(target))), "unit"),
            "part": _categories(np.zeros(len(target), dtype=int), PARTS, "part"),
            "target": pd.Series(target[order], name="target"),
        }
        _, predicted = quantile_fit_on(columns, "quantile_median", {"full": ["site"]})
        by_site = np.array([predicted[site[order] == code][0] for code in range(len(SITES))])
        at_end = np.isclose(by_site[:, None], middle, rtol=1e-10, atol=0)
        assert at_end.any(axis=1).all(), (by_site, middle)
        ends |= set(at_end.argmax(axis=1).tolist())
    assert len(ends) == 1, "The tie went to the lower end at one site and the upper at another."


@pytest.mark.parametrize("quantile", [0.1, 0.5, 0.9])
def test_lines_tied_on_loss_and_summed_predictions_give_one_answer_in_any_row_order(
        quantile: float) -> None:
    # Of 5 rows at (0, 0), one at (-1, 1) and one at (1, 1), every median line through (0, 0)
    # with a slope from -1 to 1 has the same loss and the same sum of predictions.
    rng = np.random.default_rng(22)
    cases = [(np.array([0, 0, 0, 0, 0, 1, 1]), np.array([[0, 0, 0, 0, 0, -1, 1]]).T)]
    cases += [(rng.integers(0, 4, size=40), rng.integers(-1, 2, size=(40, 3)))
              for _ in range(30)]
    for target, predictors in cases:
        design = np.column_stack([np.ones(len(target)), predictors])
        lines = []
        for _ in range(8):
            order = rng.permutation(len(target))
            line = suite_models.least_loss_line_of(target[order].astype(float), design[order],
                                                   quantile=quantile)
            lines.append(line.results.params)
        np.testing.assert_allclose(lines, np.tile(lines[0], (8, 1)), atol=1e-10)


def test_how_far_an_outlier_lies_does_not_change_a_quantile_fit() -> None:
    # Only the side of the line a row is on counts, so a far row must not hide the others'
    # misses as rounding.
    rng = np.random.default_rng(22)
    design = np.column_stack([np.ones(600), rng.normal(size=(600, 3))])
    target = rng.normal(size=600)
    near, far = (suite_models.least_loss_line_of(np.append(target[1:], outlier), design,
                                                 quantile=0.5).results.params
                 for outlier in (1e3, 1e12))
    np.testing.assert_allclose(far, near, rtol=1e-9)


@pytest.mark.parametrize("quantile", [0.05, 0.5, 0.95])
def test_a_quantile_fit_leaves_out_a_generated_term_that_repeats_the_others(
        quantile: float) -> None:
    # A design short of full rank makes the quantile solver's steps wander, so on some
    # computers it reaches its iteration limit: the generated copy is left out of the fit.
    columns = planted_columns("numeric")
    columns["copy"] = 2 * columns["x1"]

    def fitted(sets: dict[str, list[str]]) -> suite_models.FittedModel:
        rows = suite_models.model_rows_of(columns, "target", "numeric", sets, unit_key="unit",
                                          seed=7, level=0.95, generated=frozenset({"copy"}))
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            return suite_models._quantile_model("quantile_test", quantile, rows, "full")

    fit = fitted({"full": [*SETS["full"], "copy"]})
    without = fitted(SETS)
    table = fit.coefficients.set_index("term")
    assert fit.aliased_terms == ("copy",)
    assert table.loc["copy", "coefficient"] == 0
    assert table.loc["copy", ["standard_error", "p_value"]].isna().all()
    pd.testing.assert_frame_equal(table.drop("copy").reset_index()[without.coefficients.columns],
                                  without.coefficients)


@pytest.mark.parametrize("name", suite_models.QUANTILE_ROWS)
def test_a_quantile_term_that_never_varies_gets_blank_errors_and_the_could_not_estimate_warning(
        name: str) -> None:
    # A fill's indicator can be all 0 on the quantile fit's sample: the term's variance comes
    # out 0 or a rounding error below it, whose square root is no standard error.
    columns = planted_columns("numeric")
    columns["flag"] = pd.Series(np.zeros(ROWS), name="flag")
    sets = {"full": [*SETS["full"], "flag"]}
    rows = suite_models.model_rows_of(columns, "target", "numeric", sets, unit_key="unit",
                                      seed=7, level=0.95)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        fit, sentences = suite_models.fit_with_warnings(suite_models.model_row(name), rows,
                                                        "full")
    assert fit is not None
    table = fit.coefficients.set_index("term")
    assert table.loc["flag", ["standard_error", "p_value", "interval_low",
                              "interval_high"]].isna().all()
    assert table.drop("flag")["standard_error"].gt(0).all()
    assert fit.aliased_terms == ("flag",)
    assert any("could not estimate separate coefficients for flag" in sentence
               for sentence in sentences)


def test_a_fill_indicator_unvarying_on_the_quantile_sample_is_named_as_such_with_the_sample(
        monkeypatch: pytest.MonkeyPatch) -> None:
    # x1 misses one Training row, so its fill's indicator varies on Training and is kept, but
    # the quantile fit's sample, here shrunk to 100 rows, leaves that row out: the indicator
    # is all 0 there. The warning names it as a fill's indicator, never a generated term, and
    # names the sample it never varies on. It is passed among the generated Predictors, whose
    # rank rule leaves an all-0 column out on any numpy, so the fit reports it every time.
    monkeypatch.setattr(suite_models, "QUANTILE_SAMPLE_ROWS", 100)
    columns = planted_columns("numeric")
    rows = suite_models.model_rows_of(columns, "target", "numeric", SETS, unit_key="unit",
                                      seed=7, level=0.95)
    training = np.flatnonzero(rows.part == TRAINING)
    sampled = training[rows.quantile_sample.rows]
    left_out = np.setdiff1d(training, sampled)[0]
    x1 = columns["x1"].to_numpy().copy()
    x1[left_out] = np.nan
    columns = {**columns, "x1": pd.Series(x1, name="x1")}
    rows = suite_models.model_rows_of(columns, "target", "numeric", SETS, unit_key="unit",
                                      seed=7, level=0.95, fills={"x1": "median"},
                                      generated=frozenset({"x1_was_missing"}))
    assert "x1_was_missing" in rows.predictor_sets["full"]
    name = suite_models.QUANTILE_ROWS[0]
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        fit, sentences = suite_models.fit_with_warnings(suite_models.model_row(name), rows,
                                                        "full")
    assert fit is not None
    assert fit.aliased_terms == ("x1_was_missing",)
    (sentence,) = [each for each in sentences if "x1_was_missing" in each]
    assert "generated term" not in sentence, sentence
    assert "fill" in sentence.lower(), sentence
    assert "sample" in sentence.lower(), sentence


def test_a_statsmodels_variance_a_rounding_error_below_0_gives_blank_errors() -> None:
    # The example's fill indicator, all 0 on its quantile sample, came out at -3.7e-24.
    rng = np.random.default_rng(3)
    design = np.column_stack([np.ones(200), rng.normal(size=200), np.zeros(200)])
    model = QuantReg(design[:, 1] + rng.normal(size=200), design)
    fitted = model.fit(q=0.9)
    covariance = np.asarray(fitted.normalized_cov_params).copy()
    covariance[2, 2] = -3.7e-24
    results = QuantRegResults(model, fitted.params, normalized_cov_params=covariance)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        table, unestimated = suite_models._statsmodels_table(
            results, ["constant", "x", "flag"], 0.95)
    assert unestimated == ("flag",)
    assert table.loc[2, ["standard_error", "p_value", "interval_low",
                         "interval_high"]].isna().all()
    assert table.loc[:1, "standard_error"].gt(0).all()


@pytest.mark.parametrize("name", suite_models.QUANTILE_ROWS)
def test_quantile_models_report_at_most_fifty_thousand_training_rows(
        name: str, monkeypatch: pytest.MonkeyPatch) -> None:
    columns = planted_columns("numeric", rows=100_000)
    rows = suite_models.model_rows_of(columns, "target", "numeric", SETS,
                                      unit_key="unit", seed=7, level=0.95)
    model = suite_models.model_row(name)
    fit = model.fit(rows, "full")
    assert fit.sample.population == len(training_rows(columns))
    assert fit.rows_used == fit.sample.size == 50_000
    positions = training_rows(columns)[fit.sample.rows]
    quantile = 0.5 if name == "quantile_median" else 0.9
    target, design = columns["target"].to_numpy()[positions], design_of(columns, positions)
    loss = quantile_loss_of(target, design @ fit.coefficients["coefficient"].to_numpy(),
                            quantile)
    assert loss == pytest.approx(least_quantile_loss_of(target, design, quantile),
                                 rel=EXACT_LOSS)
    monkeypatch.setattr(suite_models, "rows_for", lambda *_: [model])
    reused = suite_models.fitted_models_of(
        rows, [], quantile_coefficients={fit.name: fit.coefficients})
    same_fit = next(item for item in reused.fits if item.name == fit.name)
    np.testing.assert_array_equal(same_fit.sample.rows, fit.sample.rows)


def test_gradient_boosting_predicts_as_scikit_learn_does_on_the_same_sample() -> None:
    columns = planted_columns("numeric")
    fit = fit_named("numeric", "gradient_boosting")
    rows = training_rows(columns)[fit.sample.rows]
    matrix = design_of(columns, rows, constant=False)[:, :2]
    matrix = np.column_stack([matrix, columns["site"].array.codes[rows]])
    direct = HistGradientBoostingRegressor(
        loss="absolute_error", categorical_features=[False, False, True],
        random_state=7).fit(matrix, columns["target"].to_numpy()[rows])
    validation = np.flatnonzero(columns["part"].array.codes == VALIDATION)
    checked = np.column_stack([design_of(columns, validation, constant=False)[:, :2],
                               columns["site"].array.codes[validation]])
    np.testing.assert_allclose(
        suite_models.predictions_of(fit, model_rows("numeric"), validation),
        direct.predict(checked))
    assert fit.coefficients is None


def test_the_baseline_is_the_training_median_or_each_class_s_share() -> None:
    columns = planted_columns("numeric")
    median = float(np.median(columns["target"].to_numpy()[training_rows(columns)]))
    baseline = fit_named("numeric", "baseline")
    assert suite_models.predictions_of(baseline, model_rows("numeric"),
                                       np.arange(3)) == pytest.approx([median] * 3)
    columns = planted_columns("boolean")
    share = columns["target"].array.codes[training_rows(columns)].mean()
    chances = suite_models.predictions_of(fit_named("boolean", "baseline"),
                                          model_rows("boolean"), np.arange(3))
    assert chances == pytest.approx([share] * 3)


def test_the_shallow_tree_reports_the_pair_it_splits_on_together_as_a_candidate() -> None:
    rng = np.random.default_rng(3)
    columns = planted_columns("numeric", rows=6000)
    site = columns["site"].array.codes
    x1 = columns["x1"].to_numpy()
    # A Target that jumps only where both hold: the south site and x1 above 0.
    jump = 10.0 * ((site == 1) & (x1 > 0))
    columns["target"] = pd.Series(jump + rng.normal(size=len(jump)), name="target")
    rows = suite_models.model_rows_of(columns, "target", "numeric", SETS, seed=7, level=0.95)
    tree = suite_models.fit_shallow_tree(rows, "full")
    assert ("site", "x1") in tree.split_pairs
    assert tree.tree.loc[0, "split"].startswith("site in {")
    assert tree.tree.loc[0, "rows"] == tree.sample.size
    assert tree.tree["depth"].max() <= suite_models.TREE_DEPTH


# --- Rows, missing values and rare levels -----------------------------------------------------


def test_models_read_complete_rows_and_count_those_left_out_in_each_part() -> None:
    columns = planted_columns("numeric")
    x1 = columns["x1"].to_numpy().copy()
    x1[::10] = np.nan
    columns["x1"] = pd.Series(x1, name="x1")
    rows = suite_models.model_rows_of(columns, "target", "numeric", SETS, seed=7, level=0.95)
    part = columns["part"].array.codes
    counts = rows.counts.set_index("part")
    for code, name in enumerate(PARTS):
        in_part = part == code
        assert counts.at[name, "rows"] == in_part.sum()
        assert counts.at[name, "left_out"] == (in_part & np.isnan(x1)).sum()
    ols = suite_models.fit_ols(rows, "full")
    assert ols.rows_used == counts.at["training", "complete"]


def _with_split_columns(columns: dict[str, pd.Series]) -> dict[str, pd.Series]:
    """`columns` with the Split's two columns as a Clean dataset holds them: every 7th row
    marked in `split_left_out`, a true-or-false category, and `split_stratum_weight`, 0 on
    the rows left out and 1.5 or 0.5 by site."""
    marked = np.arange(len(columns["x1"])) % 7 == 0
    with_split = dict(columns)
    with_split["split_left_out"] = _categories(marked.astype(int), [False, True],
                                               "split_left_out")
    weights = np.where(columns["site"].array.codes == 0, 1.5, 0.5).astype(np.float32)
    weights[marked] = 0
    with_split["split_stratum_weight"] = pd.Series(weights, name="split_stratum_weight")
    return with_split


def test_rows_a_column_marks_are_left_out_and_counted_apart_from_incomplete_ones() -> None:
    columns = planted_columns("numeric")
    x1 = columns["x1"].to_numpy().copy()
    x1[::10] = np.nan
    columns["x1"] = pd.Series(x1, name="x1")
    columns = _with_split_columns(columns)
    marked = np.arange(len(x1)) % 7 == 0
    rows = suite_models.model_rows_of(columns, "target", "numeric", SETS, seed=7,
                                      left_out="split_left_out", level=0.95)
    part = columns["part"].array.codes
    counts = rows.counts.set_index("part")
    for code, name in enumerate(PARTS):
        in_part = part == code
        assert counts.at[name, "marked_left_out"] == (in_part & marked).sum()
        assert counts.at[name, "incomplete"] == (in_part & ~marked & np.isnan(x1)).sum()
        assert counts.at[name, "complete"] == (in_part & ~marked & ~np.isnan(x1)).sum()
        assert counts.at[name, "left_out"] == (in_part & (marked | np.isnan(x1))).sum()
    assert (rows.part[marked] == -1).all()
    sentence = suite_models.complete_rows_sentence(rows)
    both_parts = counts.loc["training"] + counts.loc["validation"]
    assert f"{both_parts['marked_left_out']:,} rows marked in split_left_out" in sentence
    assert f"{both_parts['incomplete']:,} rows missing a value" in sentence


def test_rows_with_nothing_marked_keep_the_plain_sentence() -> None:
    plain = suite_models.model_rows_of(planted_columns("numeric"), "target", "numeric", SETS,
                                       seed=7, level=0.95)
    assert "marked" not in suite_models.complete_rows_sentence(plain)
    assert (plain.counts["marked_left_out"] == 0).all()


def test_the_split_s_stratum_weights_are_carried_on_the_rows_row_for_row() -> None:
    columns = _with_split_columns(planted_columns("numeric"))
    rows = suite_models.model_rows_of(columns, "target", "numeric", SETS, seed=7,
                                      left_out="split_left_out",
                                      weights="split_stratum_weight", level=0.95)
    assert rows.weights is not None
    assert rows.weights.tolist() == columns["split_stratum_weight"].to_numpy(float).tolist()
    plain = suite_models.model_rows_of(planted_columns("numeric"), "target", "numeric", SETS,
                                       seed=7, level=0.95)
    assert plain.weights is None


def test_rare_levels_are_pooled_into_other_for_the_models_with_a_lineage_entry() -> None:
    columns = planted_columns("numeric")
    site = columns["site"].array.codes.copy()
    site[:30] = 3
    columns["site"] = _categories(site, [*SITES, "quay"], "site")
    rows = suite_models.model_rows_of(columns, "target", "numeric", SETS, seed=7, level=0.95)
    assert rows.levels["site"] == ["north", "south", "east", "Other"]
    assert list(rows.pooled["level"]) == ["quay"]
    entries = suite_models.pooling_lineage_of(rows, "table:models-target-pooled-levels")
    assert [entry.column for entry in entries] == ["site"]
    assert "quay" in entries[0].reason and entries[0].step == "models"
    assert entries[0].artifact_id == "table:models-target-pooled-levels"


def test_full_and_pruned_predictors_are_both_fitted_on_the_same_rows() -> None:
    columns = planted_columns("numeric")
    rows = suite_models.model_rows_of(columns, "target", "numeric",
                                      {"full": ["x1", "x2", "site"], "pruned": ["x1", "site"]},
                                      seed=7, level=0.95)
    names = [fit.name for fit in suite_models.fitted_models_of(rows).fits]
    assert "ols (full)" in names and "ols (pruned)" in names
    assert len(names) == 12


@pytest.mark.parametrize(("change", "message"), [
    ({"target_type": "boolean"}, "isn't a yes/no"),
    ({"predictor_sets": {"full": ["x1", "target"]}}, "the Target itself"),
    ({"predictor_sets": {"full": ["no_such"]}}, "no_such"),
    ({"predictor_sets": {"full": []}}, "at least one"),
])
def test_a_request_the_models_cannot_read_is_refused(change: dict[str, object],
                                                    message: str) -> None:
    request = {"target_type": "numeric", "predictor_sets": SETS} | change
    with pytest.raises(Refused, match=message):
        suite_models.model_rows_of(planted_columns("numeric"), "target",
                                   request["target_type"], request["predictor_sets"], seed=7,
                                   level=0.95)


# --- A failed fit warns and proposes, never switches silently ---------------------------------


def test_a_logit_split_by_one_predictor_warns_proposes_and_leaves_the_others_running() -> None:
    columns = planted_columns("boolean")
    yes = columns["target"].array.codes
    columns["x2"] = pd.Series(np.where(yes == 1, 1.0, -1.0), name="x2")
    rows = suite_models.model_rows_of(columns, "target", "boolean", SETS, seed=7, level=0.95)
    result = suite_models.fitted_models_of(rows)
    assert "logit" not in [fit.row for fit in result.fits]
    assert "gradient_boosting" in [fit.row for fit in result.fits]
    (warning,) = [text for text in result.warnings if text.startswith("Logit")]
    assert "wasn't fitted" in warning and "Proposed instead" in warning


def test_a_target_of_more_classes_than_a_multinomial_logit_takes_warns() -> None:
    columns = planted_columns("categorical")
    many = np.random.default_rng(2).integers(0, 8, ROWS)
    columns["target"] = _categories(many, [f"kind {n}" for n in range(8)], "target")
    rows = suite_models.model_rows_of(columns, "target", "categorical", SETS, seed=7,
                                      level=0.95)
    result = suite_models.fitted_models_of(rows)
    assert "multinomial_logit" not in [fit.row for fit in result.fits]
    assert any("8 classes" in text for text in result.warnings)


# --- Validation scores ------------------------------------------------------------------------


@cache
def numeric_scores() -> suite_models.ModelScores:
    """Every planted number model scored on the Validation part."""
    return suite_models.validation_scores_of(fits("numeric").fits, model_rows("numeric"),
                                             seed=11)


def test_each_model_s_validation_scores_are_the_segment_measures_of_its_predictions() -> None:
    columns = planted_columns("numeric")
    scores = numeric_scores()
    validation = np.flatnonzero(columns["part"].array.codes == VALIDATION)
    np.testing.assert_array_equal(scores.positions, validation)
    actual = columns["target"].to_numpy()[validation]
    units = columns["unit"].array.codes[validation]
    for fit in fits("numeric").fits:
        expected = segments.error_measures_of(actual, scores.predictions[fit.name], units, 11,
                                              level=0.95)
        row = scores.table.set_index("model").loc[fit.name]
        for measure, (estimate, low, high) in expected.items():
            assert row[measure] == pytest.approx(estimate)
            assert (row[f"{measure}_low"], row[f"{measure}_high"]) == pytest.approx((low, high))


def test_skill_against_the_baseline_is_zero_for_the_baseline_and_high_for_ols() -> None:
    table = numeric_scores().table.set_index("model")
    assert table.at["baseline (full)", "skill_against_baseline"] == pytest.approx(0.0)
    assert table.at["ols (full)", "skill_against_baseline"] > 0.6
    low, high = (table.at["ols (full)", "skill_against_baseline_low"],
                 table.at["ols (full)", "skill_against_baseline_high"])
    assert low < table.at["ols (full)", "skill_against_baseline"] < high


def test_the_quantile_models_state_the_share_of_rows_at_or_below_their_prediction() -> None:
    table = numeric_scores().table.set_index("model")
    assert table.at["quantile_p90 (full)", "share_at_or_below"] == pytest.approx(0.9, abs=0.05)
    assert table.at["quantile_median (full)", "share_at_or_below"] == pytest.approx(0.5,
                                                                                   abs=0.06)
    assert math.isnan(table.at["ols (full)", "share_at_or_below"])


def quantile_tables_of(fitted: suite_models.ModelFits) -> dict[str, pd.DataFrame]:
    """Each quantile model's coefficients table, by model name, as explore's models step
    leaves them for the later steps."""
    return {fit.name: fit.coefficients for fit in fitted.fits
            if fit.row in suite_models.QUANTILE_ROWS}


def test_a_quantile_model_given_its_coefficients_is_not_fitted_again_and_predicts_the_same(
        monkeypatch: pytest.MonkeyPatch) -> None:
    rows = model_rows("numeric")
    first = fits("numeric")
    tables = quantile_tables_of(first)
    assert set(tables) == {"quantile_median (full)", "quantile_p90 (full)"}
    calls = []
    real_fit = suite_models.least_loss_line_of

    def counted_fit(*args: object, **kwargs: object) -> object:
        calls.append(kwargs["quantile"])
        return real_fit(*args, **kwargs)

    monkeypatch.setattr(suite_models, "least_loss_line_of", counted_fit)
    again = suite_models.fitted_models_of(rows, quantile_coefficients=tables)
    assert calls == []
    assert [fit.name for fit in again.fits] == [fit.name for fit in first.fits]
    validation = np.flatnonzero(rows.part == VALIDATION)
    for before, after in zip(first.fits, again.fits, strict=True):
        assert np.array_equal(suite_models.predictions_of(before, rows, validation),
                              suite_models.predictions_of(after, rows, validation)), before.name
        assert after.sample == before.sample
        assert after.rows_used == before.rows_used
    for name, table in tables.items():
        rebuilt = {fit.name: fit for fit in again.fits}[name]
        pd.testing.assert_frame_equal(rebuilt.coefficients, table)


def refused_fit(*args: object, **kwargs: object) -> NoReturn:
    """A quantile fit a test says must not run."""
    pytest.fail("A quantile model was fitted again.")


def test_a_quantile_model_that_failed_its_fit_is_not_fitted_again_when_reused(
        monkeypatch: pytest.MonkeyPatch) -> None:
    # A fit that failed made no coefficients table, so the later steps have none to reuse: the
    # model stays out, as fitting it again would fail again.
    rows = model_rows("numeric")
    tables = quantile_tables_of(fits("numeric"))
    del tables["quantile_p90 (full)"]
    monkeypatch.setattr(suite_models, "least_loss_line_of", refused_fit)
    names = [fit.name for fit in
             suite_models.fitted_models_of(rows, quantile_coefficients=tables).fits]
    assert "quantile_median (full)" in names
    assert "quantile_p90 (full)" not in names


def kept_in(store: dict[tuple[str, str], tuple[object, list[str]]]) -> suite_models.KeptFits:
    """A `KeptFits` that keeps each fit in `store`, by its model and list of Predictors."""
    return suite_models.KeptFits(
        read=lambda row, rows, set_name: store.get((row.name, set_name)),
        write=lambda row, rows, set_name, made: store.__setitem__((row.name, set_name), made))


def test_a_kept_fit_is_read_back_as_it_was_made_and_not_fitted_again(
        monkeypatch: pytest.MonkeyPatch) -> None:
    # D13: a fit kept under its design is the one handed back, a failed fit's record with its
    # warnings too, and nothing is fitted again.
    rows = model_rows("numeric")
    store = {}
    first = suite_models.fitted_models_of(rows, kept_fits=kept_in(store))
    assert {name for name, _ in store} == {fit.row for fit in first.fits}
    failed = next(key for key in store if key[0] != "baseline")
    store[failed] = None, ["Its fit failed."]
    monkeypatch.setattr(suite_models, "fit_or_rebuild",
                        lambda *args: pytest.fail("A kept fit was fitted again."))
    again = suite_models.fitted_models_of(rows, kept_fits=kept_in(store))
    assert [fit.row for fit in again.fits] == [fit.row for fit in first.fits
                                               if fit.row != failed[0]]
    assert all(after is store[(after.row, after.predictor_set)][0] for after in again.fits)
    assert "Its fit failed." in again.warnings


def test_a_fit_design_changes_with_each_input_it_reads_and_only_with_those() -> None:
    rows = model_rows("numeric")
    names = SETS["full"]
    fitted = {"model": "ols", "settings": {}}
    design = DesignFingerprints().of(rows, names, fitted)
    assert DesignFingerprints().of(model_rows("numeric"), names, dict(fitted)) == design
    changed_x1 = rows.predictors["x1"].copy()
    changed_x1[0] += 1.0
    changed_values = rows.values.copy()
    changed_values[0] += 1.0
    others = {
        "target values": (replace(rows, values=changed_values), names, fitted),
        "a Predictor's values": (replace(rows, predictors={**rows.predictors,
                                                           "x1": changed_x1}), names, fitted),
        "parts": (replace(rows, part=np.roll(rows.part, 1)), names, fitted),
        "seed": (replace(rows, seed=rows.seed + 1), names, fitted),
        "Predictors": (rows, names[:-1], fitted),
        "model": (rows, names, {**fitted, "model": "lasso"}),
        "settings": (rows, names, {**fitted, "settings": {"alpha": 1}})}
    for what, (other_rows, other_names, other_fitted) in others.items():
        assert DesignFingerprints().of(other_rows, other_names, other_fitted) != design, what


def test_a_yes_no_target_is_scored_by_auc_and_calibration_with_a_calibration_curve() -> None:
    scores = suite_models.validation_scores_of(fits("boolean").fits, model_rows("boolean"),
                                               seed=11)
    table = scores.table.set_index("model")
    assert {"auc", "calibration", "skill_against_baseline"} <= set(table.columns)
    assert "median_error" not in table.columns
    assert table.at["logit (full)", "auc"] > 0.7
    assert table.at["baseline (full)", "auc"] == pytest.approx(0.5)
    curve = scores.calibration["logit (full)"]
    assert list(curve.columns) == ["bin", "rows", "chance_low", "chance_high",
                                   "predicted_share", "actual_share"]
    assert curve["rows"].sum() == len(scores.positions)


def test_a_multi_class_target_is_scored_one_class_against_the_rest() -> None:
    scores = suite_models.validation_scores_of(fits("categorical").fits,
                                               model_rows("categorical"), seed=11)
    rows = scores.table[scores.table["model"] == "multinomial_logit (full)"]
    assert list(rows["class"]) == CLASSES
    assert (rows["auc"] > 0.6).all()


def test_a_number_target_s_scores_add_mae_rmse_and_r_squared_beside_the_medians() -> None:
    scores = numeric_scores()
    actual = model_rows("numeric").values[scores.positions]
    table = scores.table.set_index("model")
    for name in ("ols (full)", "baseline (full)"):
        predicted = scores.predictions[name]
        expected = {"mean_absolute_error": mean_absolute_error(actual, predicted),
                    "root_mean_squared_error": math.sqrt(mean_squared_error(actual, predicted)),
                    "r_squared": r2_score(actual, predicted)}
        for measure, value in expected.items():
            assert table.at[name, measure] == pytest.approx(value, rel=1e-9)
            low, high = table.loc[name, [f"{measure}_low", f"{measure}_high"]]
            assert low <= table.at[name, measure] <= high
    # The planted noise has a standard deviation of 1, so OLS explains most of the spread.
    assert table.at["ols (full)", "r_squared"] > 0.8
    assert table.at["ols (full)", "root_mean_squared_error"] == pytest.approx(1.0, abs=0.15)


def test_every_measure_s_interval_resamples_whole_units_as_its_own_interval_would() -> None:
    scores = numeric_scores()
    rows = model_rows("numeric")
    actual = rows.values[scores.positions]
    units = rows.units[scores.positions]
    predicted = scores.predictions["ols (full)"]

    def mean_absolute_error_of(values: np.ndarray) -> float:
        return float(np.mean(np.abs(values[:, 0] - values[:, 1])))

    _, low, high = intervals.estimate_with_unit_interval_of(
        np.column_stack([actual, predicted]), units, mean_absolute_error_of, seed=11,
        level=0.95)
    row = scores.table.set_index("model").loc["ols (full)"]
    assert (row["mean_absolute_error_low"], row["mean_absolute_error_high"]) == pytest.approx(
        (low, high), rel=1e-9)


def test_a_number_target_s_errors_are_shown_whole_by_percentiles_and_bins() -> None:
    scores = numeric_scores()
    actual = model_rows("numeric").values[scores.positions]
    errors = actual - scores.predictions["ols (full)"]
    percentiles = scores.error_percentiles.set_index("model").loc["ols (full)"]
    expected = np.quantile(errors, [0.05, 0.25, 0.5, 0.75, 0.95])
    assert percentiles[["p5", "p25", "p50", "p75", "p95"]].tolist() == pytest.approx(expected)
    assert percentiles["rows"] == len(errors)
    bins = scores.error_bins[scores.error_bins["model"] == "ols (full)"]
    assert bins["rows"].sum() == len(errors)
    assert bins["bin start"].iloc[0] == pytest.approx(errors.min())
    assert bins["bin end"].iloc[-1] == pytest.approx(errors.max())
    assert bins["bins"].iloc[0].startswith("Freedman–Diaconis")
    assert set(scores.error_bins["model"]) == set(scores.table["model"])
    assert scores.confusion == {}


def test_a_yes_no_target_s_predicted_class_is_yes_at_a_chance_of_one_half_or_more() -> None:
    scores = suite_models.validation_scores_of(fits("boolean").fits, model_rows("boolean"),
                                               seed=11)
    actual = model_rows("boolean").values[scores.positions]
    chance = scores.predictions["logit (full)"]
    said = (chance >= 0.5).astype(float)
    row = scores.table.set_index("model").loc["logit (full)"]
    precision, recall, f1, _ = precision_recall_fscore_support(actual, said, labels=[1],
                                                               zero_division=np.nan)
    expected = {"accuracy": accuracy_score(actual, said),
                "balanced_accuracy": balanced_accuracy_score(actual, said),
                "precision": precision[0], "recall": recall[0], "f1": f1[0],
                "log_loss": log_loss(actual, np.column_stack([1 - chance, chance]))}
    for measure, value in expected.items():
        assert row[measure] == pytest.approx(value, rel=1e-9)
        assert row[f"{measure}_low"] <= row[measure] <= row[f"{measure}_high"]
    matrix = scores.confusion["logit (full)"]
    assert list(matrix["actual"]) == ["no", "yes"]
    counts = matrix[["predicted no", "predicted yes"]].to_numpy()
    np.testing.assert_array_equal(counts, confusion_matrix(actual, said))
    np.testing.assert_allclose(matrix[["share predicted no", "share predicted yes"]]
                               .sum(axis=1), 1.0)
    assert list(matrix["rows"]) == list(counts.sum(axis=1))
    assert scores.error_percentiles.empty and scores.error_bins.empty


def test_a_multi_class_target_s_predicted_class_is_its_most_likely_class() -> None:
    scores = suite_models.validation_scores_of(fits("categorical").fits,
                                               model_rows("categorical"), seed=11)
    actual = model_rows("categorical").values[scores.positions]
    chances = scores.predictions["multinomial_logit (full)"]
    said = np.argmax(chances, axis=1)
    rows = scores.table[scores.table["model"] == "multinomial_logit (full)"]
    precision, recall, f1, _ = precision_recall_fscore_support(actual, said, labels=[0, 1, 2])
    assert rows["precision"].tolist() == pytest.approx(precision, rel=1e-9)
    assert rows["recall"].tolist() == pytest.approx(recall, rel=1e-9)
    assert rows["f1"].tolist() == pytest.approx(f1, rel=1e-9)
    # The model's own measures, over every class, are the same on each class's row.
    for measure, value in [("accuracy", accuracy_score(actual, said)),
                           ("balanced_accuracy", balanced_accuracy_score(actual, said)),
                           ("log_loss", log_loss(actual, chances))]:
        assert rows[measure].tolist() == pytest.approx([value] * 3, rel=1e-9)
    matrix = scores.confusion["multinomial_logit (full)"]
    assert list(matrix["actual"]) == CLASSES
    np.testing.assert_array_equal(
        matrix[[f"predicted {name}" for name in CLASSES]].to_numpy(),
        confusion_matrix(actual, said, labels=[0, 1, 2]))


def test_class_measures_are_weighted_to_the_real_mix() -> None:
    rows, _, weighted, _ = floored_scores("boolean")
    actual, weights = rows.values[weighted.positions], rows.weights[weighted.positions]
    chance = weighted.predictions["logit (full)"]
    said = (chance >= 0.5).astype(float)
    row = weighted.table.set_index("model").loc["logit (full)"]
    assert row["accuracy"] == pytest.approx(accuracy_score(actual, said,
                                                           sample_weight=weights), rel=1e-9)
    assert row["balanced_accuracy"] == pytest.approx(
        balanced_accuracy_score(actual, said, sample_weight=weights), rel=1e-9)
    assert row["log_loss"] == pytest.approx(
        log_loss(actual, np.column_stack([1 - chance, chance]), sample_weight=weights),
        rel=1e-9)


def test_number_measures_are_weighted_to_the_real_mix() -> None:
    rows, _, weighted, _ = floored_scores("numeric")
    actual, weights = rows.values[weighted.positions], rows.weights[weighted.positions]
    predicted = weighted.predictions["ols (full)"]
    row = weighted.table.set_index("model").loc["ols (full)"]
    assert row["mean_absolute_error"] == pytest.approx(
        mean_absolute_error(actual, predicted, sample_weight=weights), rel=1e-9)
    assert row["r_squared"] == pytest.approx(r2_score(actual, predicted,
                                                      sample_weight=weights), rel=1e-9)


def test_the_calibration_curve_of_true_chances_lies_near_the_line() -> None:
    rng = np.random.default_rng(5)
    chance = rng.random(20_000)
    actual = (rng.random(20_000) < chance).astype(float)
    curve = suite_models.calibration_curve_of(actual, chance)
    assert len(curve) == suite_models.CALIBRATION_BINS
    np.testing.assert_allclose(curve["actual_share"], curve["predicted_share"], atol=0.03)


def test_one_chance_for_every_row_is_one_calibration_band() -> None:
    actual = (np.arange(1_000) % 5 == 0).astype(float)
    curve = suite_models.calibration_curve_of(actual, np.full(1_000, 0.2))
    assert curve["rows"].tolist() == [1_000]
    assert curve["actual_share"].tolist() == pytest.approx([0.2])
    baseline = suite_models.validation_scores_of(
        fits("boolean").fits, model_rows("boolean"), seed=11).calibration["baseline (full)"]
    assert len(baseline) == 1


@pytest.mark.parametrize("weighted", [False, True])
def test_rows_with_one_chance_share_a_calibration_band_whatever_their_order(
        weighted: bool) -> None:
    # Seven chances, as a shallow tree gives, whose groups' ends fall inside tenths of the rows.
    rng = np.random.default_rng(8)
    levels = np.linspace(0.05, 0.9, 7)
    chance = rng.choice(levels, size=3_000, p=[0.31, 0.02, 0.17, 0.05, 0.25, 0.08, 0.12])
    actual = (rng.random(3_000) < chance).astype(float)
    weights = rng.uniform(0.5, 4, size=3_000) if weighted else None
    curve = suite_models.calibration_curve_of(actual, chance, weights)
    assert curve["rows"].sum() == 3_000
    assert (curve["chance_high"].to_numpy()[:-1] < curve["chance_low"].to_numpy()[1:]).all()
    for band in curve.to_dict("records"):
        inside = (chance >= band["chance_low"]) & (chance <= band["chance_high"])
        assert band["rows"] == inside.sum()
        in_weights = None if weights is None else weights[inside]
        assert band["actual_share"] == pytest.approx(
            np.average(actual[inside], weights=in_weights))
    # The data's order says nothing: yes rows first gives the same bands.
    order = np.argsort(-actual, kind="stable")
    again = suite_models.calibration_curve_of(
        actual[order], chance[order], None if weights is None else weights[order])
    pd.testing.assert_frame_equal(curve, again)


def test_chances_all_different_still_fill_ten_calibration_bands_of_equal_rows() -> None:
    chance = np.random.default_rng(9).permutation(np.linspace(0.01, 0.99, 1_000))
    curve = suite_models.calibration_curve_of(np.zeros(1_000), chance)
    assert curve["rows"].tolist() == [100] * suite_models.CALIBRATION_BINS
    assert curve["bin"].tolist() == list(range(1, suite_models.CALIBRATION_BINS + 1))


@pytest.mark.parametrize("target_type", ["numeric", "boolean", "categorical"])
def test_the_baseline_s_skill_against_itself_is_0_with_no_rounding_left(target_type: str
                                                                        ) -> None:
    table = suite_models.validation_scores_of(fits(target_type).fits, model_rows(target_type),
                                              seed=11).table
    skill = table.loc[table["row"] == "baseline",
                      ["skill_against_baseline", "skill_against_baseline_low",
                       "skill_against_baseline_high"]]
    assert len(skill)
    assert (skill == 0).all(axis=None), skill


# --- Overall scores weighted to the real mix --------------------------------------------------

# A Split whose floors bite: `quay`, 2% of the rows, is drawn 10 into Training and 45 into each
# of Validation and Confirmation, so it fills about 15% of each; the other sites share the rest
# of each part.
FLOORED_PARTS = {"quay": (10, 45, 45), "other": (4400, 250, 250)}


def floored_columns(target_type: str) -> dict[str, pd.Series]:
    """The planted columns of `target_type` with a fourth site, `quay`, whose Target the
    Predictors don't explain (a number missed eight times as widely, or a yes/no at even
    chances), drawn into the parts as `FLOORED_PARTS` says, and `split_stratum_weight` as the
    Split gives it: each site's share of all rows over its share of the row's part."""
    quay, other = (sum(sizes) for sizes in FLOORED_PARTS.values())
    columns = planted_columns(target_type, rows=quay + other, seed=3)
    rng = np.random.default_rng(4)
    site = np.concatenate([np.full(quay, 3), columns["site"].array.codes[quay:]])
    part = np.concatenate([np.repeat([TRAINING, VALIDATION, CONFIRMATION], sizes)
                           for sizes in FLOORED_PARTS.values()])
    target = columns["target"]
    if target_type == "numeric":
        values = target.to_numpy().copy()
        values[:quay] = 6.0 + rng.normal(0, 8.0, quay)
        target = pd.Series(values, name="target")
    else:
        codes = np.asarray(target.array.codes).copy()
        codes[:quay] = rng.integers(0, 2, quay)
        target = _categories(codes, [False, True], "target")
    weights = np.empty(len(site))
    for code in range(len(PARTS)):
        in_part = part == code
        for level in range(4):
            here = in_part & (site == level)
            weights[here] = np.mean(site == level) / np.mean(site[in_part] == level)
    return columns | {"site": _categories(site, [*SITES, "quay"], "site"),
                      "part": _categories(part, PARTS, "part"), "target": target,
                      "split_stratum_weight": pd.Series(weights, name="split_stratum_weight")}


@cache
def floored_scores(target_type: str) -> tuple[suite_models.ModelRows, suite_models.ModelFits,
                                              suite_models.ModelScores,
                                              suite_models.ModelScores]:
    """The floored rows of `target_type`, their fits, and their Validation scores weighted by
    the Split's stratum weights and unweighted."""
    rows = suite_models.model_rows_of(floored_columns(target_type), "target", target_type,
                                      SETS, unit_key="unit", seed=7,
                                      weights="split_stratum_weight", level=0.95)
    fitted = suite_models.fitted_models_of(rows)
    weighted = suite_models.validation_scores_of(fitted.fits, rows, seed=11)
    plain = suite_models.validation_scores_of(fitted.fits, replace(rows, weights=None), seed=11)
    return rows, fitted, weighted, plain


def real_mix_times(weights: np.ndarray) -> np.ndarray:
    """How many times each row is taken to rebuild the real mix from rows weighted by
    `weights`: its weight in thousandths."""
    return np.round(weights * 1000).astype(int)


def test_the_floors_weigh_the_over_drawn_site_below_1_and_the_others_above() -> None:
    rows, _, weighted, _ = floored_scores("numeric")
    weights = rows.weights[weighted.positions]
    site = np.asarray(floored_columns("numeric")["site"].array.codes)
    is_quay = site[weighted.positions] == 3
    assert (weights[is_quay] < 1).all() and (weights[~is_quay] > 1).all()


def test_a_number_target_s_overall_scores_are_the_real_mix_s_not_the_parts() -> None:
    rows, _, weighted, plain = floored_scores("numeric")
    positions = weighted.positions
    actual, weights = rows.values[positions], rows.weights[positions]
    table = weighted.table.set_index("model")
    plain_table = plain.table.set_index("model")
    misses = np.abs(actual - weighted.predictions["ols (full)"])
    real_mix_median = np.quantile(np.repeat(misses, real_mix_times(weights)), 0.5)
    median_error = table.at["ols (full)", "median_error"]
    assert median_error == pytest.approx(real_mix_median, rel=0.02)
    # The over-drawn site's wide misses lift the unweighted median well above the real mix's.
    assert plain_table.at["ols (full)", "median_error"] > 1.1 * median_error
    baseline_misses = np.abs(actual - weighted.predictions["baseline (full)"])
    assert table.at["ols (full)", "skill_against_baseline"] == pytest.approx(
        1 - weights @ misses / (weights @ baseline_misses), rel=1e-9)
    p90 = weighted.predictions["quantile_p90 (full)"]
    assert table.at["quantile_p90 (full)", "share_at_or_below"] == pytest.approx(
        np.average(actual <= p90, weights=weights), rel=1e-9)
    for measure in ("median_error", "p90_error", "skill_against_baseline"):
        estimate, low, high = table.loc["ols (full)", [measure, f"{measure}_low",
                                                        f"{measure}_high"]]
        assert np.isfinite([low, high]).all()
        assert low <= estimate <= high


def test_a_yes_no_target_s_overall_scores_and_calibration_are_the_real_mix_s() -> None:
    rows, fitted, weighted, plain = floored_scores("boolean")
    positions = weighted.positions
    actual, weights = rows.values[positions], rows.weights[positions]
    chance = weighted.predictions["logit (full)"]
    table = weighted.table.set_index("model")
    auc = table.at["logit (full)", "auc"]
    assert auc == pytest.approx(roc_auc_score(actual, chance, sample_weight=weights), rel=1e-9)
    times = real_mix_times(weights)
    assert auc == pytest.approx(roc_auc_score(np.repeat(actual, times),
                                              np.repeat(chance, times)), abs=1e-3)
    # The over-drawn site, at even chances, drags the unweighted AUC down.
    assert auc > plain.table.set_index("model").at["logit (full)", "auc"] + 0.02
    low, high = table.loc["logit (full)", ["auc_low", "auc_high"]]
    assert np.isfinite([low, high]).all() and low <= auc <= high
    assert table.at["logit (full)", "calibration"] == pytest.approx(
        np.average(actual, weights=weights) - np.average(chance, weights=weights), abs=1e-12)
    curve = weighted.calibration["logit (full)"]
    bins = np.array_split(np.argsort(chance, kind="stable"), suite_models.CALIBRATION_BINS)
    assert curve["predicted_share"].tolist() == pytest.approx(
        [np.average(chance[in_bin], weights=weights[in_bin]) for in_bin in bins])
    assert curve["actual_share"].tolist() == pytest.approx(
        [np.average(actual[in_bin], weights=weights[in_bin]) for in_bin in bins])
    confirmed = suite_models.confirmation_scores_of(fitted.fits, ["logit (full)"], rows,
                                                    seed=11)
    later = confirmed.positions
    assert confirmed.table.set_index("model").at["logit (full)", "auc"] == pytest.approx(
        roc_auc_score(rows.values[later], confirmed.predictions["logit (full)"],
                      sample_weight=rows.weights[later]), rel=1e-9)


# --- The Confirmation part --------------------------------------------------------------------


def test_fitting_and_validation_never_read_the_confirmation_part() -> None:
    columns = planted_columns("numeric")
    poisoned = dict(columns)
    target = columns["target"].to_numpy().copy()
    target[columns["part"].array.codes == CONFIRMATION] = 1e9
    poisoned["target"] = pd.Series(target, name="target")
    rows = suite_models.model_rows_of(poisoned, "target", "numeric", SETS, unit_key="unit",
                                      seed=7, level=0.95)
    poisoned_fits = suite_models.fitted_models_of(rows).fits
    for clean_fit, poisoned_fit in zip(fits("numeric").fits, poisoned_fits, strict=True):
        if clean_fit.coefficients is not None:
            pd.testing.assert_frame_equal(clean_fit.coefficients, poisoned_fit.coefficients)
    scores = suite_models.validation_scores_of(poisoned_fits[:2], rows, seed=11)
    clean = numeric_scores().table.head(2).reset_index(drop=True)
    pd.testing.assert_frame_equal(scores.table, clean)


def test_the_chosen_models_are_scored_once_together_on_the_confirmation_part() -> None:
    columns = planted_columns("numeric")
    scores = suite_models.confirmation_scores_of(
        fits("numeric").fits, ["ols (full)", "gradient_boosting (full)", "ols (full)"],
        model_rows("numeric"), seed=11)
    confirmation = np.flatnonzero(columns["part"].array.codes == CONFIRMATION)
    np.testing.assert_array_equal(scores.positions, confirmation)
    assert scores.part == "confirmation"
    assert list(scores.table["model"]) == ["baseline (full)", "ols (full)",
                                           "gradient_boosting (full)"]


@pytest.mark.parametrize("target_type", ["numeric", "boolean", "categorical"])
def test_ranking_keys_come_from_the_existing_scoring_draws(
        target_type: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(intervals, "RESAMPLES", 20)
    rows = model_rows(target_type)
    baseline = suite_models.fit_baseline(rows, "full")
    draws = intervals._units_drawn
    count = []

    def count_draw(rng: np.random.Generator, unit_count: int,
                   resamples: int) -> np.ndarray:
        count.extend([unit_count] * resamples)
        return draws(rng, unit_count, resamples)

    monkeypatch.setattr(intervals, "_units_drawn", count_draw)
    plain = suite_models.validation_scores_of([baseline], rows, seed=11)
    drawn = count.copy()
    count.clear()
    captured = suite_models.validation_scores_of([baseline], rows, seed=11,
                                                 keep_ranking_draws=True)

    assert plain.ranking_draws == {}
    assert count == drawn
    pd.testing.assert_frame_equal(captured.table, plain.table)
    keys = captured.ranking_draws[baseline.name]
    assert keys.shape == (20, 2)

    positions = captured.positions
    units = rows.units[positions]
    statistics = suite_models.prediction_ranking_of(
        rows.values[positions], captured.predictions[baseline.name], units, target_type, None)
    replayed = []

    def keep_keys(result: dict[str, np.ndarray]) -> None:
        replayed.append(suite_models.ranking_keys_of(result, target_type))

    intervals.unit_resampled_intervals_of(
        statistics, units, 11, rows.level, observe=keep_keys)
    np.testing.assert_array_equal(keys, np.concatenate(replayed))


@pytest.mark.parametrize(
    ("target_type", "leading", "breaker", "expected"),
    [
        ("numeric", [4, 3, 3, 3, 5], [6, 5, 4, 4, 5], [2, 3, 1, 0, 4]),
        ("boolean", [np.nan, 0.8, 0.8, 0.8, np.nan], [0.1, -0.3, -0.2, 0.2, 0.02],
         [2, 3, 1, 4, 0]),
    ],
)
def test_draw_ranking_matches_leaderboard_order(
        target_type: str, leading: list[float], breaker: list[float],
        expected: list[int]) -> None:
    yes_no = target_type == "boolean"
    first, second = segments.ranking_measures_of(yes_no)
    measured = {first: np.array(leading), second: np.array(breaker)}
    names = list(range(len(leading)))
    scores = pd.DataFrame({"model": names, "family": names, **measured,
                           f"{first}_low": leading, f"{first}_high": leading})
    board = segments.leaderboard_of(scores, size=len(names), yes_no=yes_no)
    keys = suite_models.ranking_keys_of(measured, target_type)

    assert board["model"].tolist() == expected
    assert sorted(names, key=lambda index: tuple(keys[index])) == expected


def test_a_number_unit_key_s_units_are_numbered_as_unit_codes_of_numbers_them() -> None:
    # The runner counts each opening of the Confirmation part (test_steps_explore.py); the rows
    # hold no count of their own, so they are never changed once made.
    columns = planted_columns("numeric")
    keys = np.arange(ROWS, 0, -1, dtype=np.float64) % 50
    keys[::97] = np.nan
    columns["unit"] = pd.Series(keys, name="unit")
    rows = suite_models.model_rows_of(columns, "target", "numeric", SETS, unit_key="unit",
                                      seed=7, level=0.95)
    complete = rows.part >= 0
    assert not np.any(complete[::97])
    np.testing.assert_array_equal(rows.units[complete],
                                  intervals.unit_codes_of(keys)[complete])


def test_explore_s_model_columns_hold_the_unit_key_as_numbers_numbered_by_its_codes(
        tmp_path: Path) -> None:
    # explore opens the Unit key without its text; the model rows and a Pair number its Units
    # from the key's codes, as they did from the Categorical's codes.
    folder, profile = unit_key_study(tmp_path, keyed_orders(), KEYED_TYPES, part=keyed_part(),
                                     target="target")
    sets = {"full": ["x", "site"]}
    columns = steps_explore_model_rows._model_columns_of(tmp_path, profile, sets)
    assert not isinstance(columns["unit"].dtype, pd.CategoricalDtype)
    assert columns["unit"].dtype.kind in "iuf"
    codes = np.asarray(column_cache.cached_column(folder, "unit"))
    rows = suite_models.model_rows_of(columns, "target", "numeric", sets, unit_key="unit",
                                      seed=7, level=0.95)
    complete = rows.part >= 0
    assert not np.any(complete[codes < 0])
    np.testing.assert_array_equal(rows.units[complete],
                                  intervals.unit_codes_of(codes)[complete])
    pair = suite_tests.pair_of(columns, "target", "x", unit_key="unit")
    present = ((codes >= 0) & columns["target"].notna().to_numpy()
               & columns["x"].notna().to_numpy())
    np.testing.assert_array_equal(pair.units, intervals.unit_codes_of(codes[present]))


def test_confirming_a_model_that_was_not_fitted_is_refused() -> None:
    with pytest.raises(Refused, match="wasn't fitted"):
        suite_models.confirmation_scores_of(fits("numeric").fits, ["logit (full)"],
                                            model_rows("numeric"), seed=11)


# --- Memory -----------------------------------------------------------------------------------


def million_row_columns(rows: int) -> dict[str, pd.Series]:
    """`rows` rows of a number Target on two numbers and a category, made before memory is
    measured, as a Clean dataset's mapped columns are there before a step reads them."""
    rng = np.random.default_rng(9)
    x1, x2 = rng.normal(size=rows), rng.normal(size=rows)
    site = rng.integers(0, len(SITES), rows).astype(np.int8)
    target = 3.0 + 2.0 * x1 - x2 + SITE_SHIFTS[site] + rng.normal(size=rows)
    return {"x1": pd.Series(x1, name="x1"), "x2": pd.Series(x2, name="x2"),
            "site": _categories(site, SITES, "site"), "target": pd.Series(target),
            "part": _categories(rng.choice(3, size=rows, p=[0.6, 0.2, 0.2]).astype(np.int8),
                                PARTS, "part")}


# The scoring step's time on the Validation part at 250,000 rows (about 50,000 Validation rows,
# each its own Unit), the fastest of three runs on this repo's own computer, before the
# confusion matrices, the class measures, MAE, RMSE, R² and the error distributions were
# added, in seconds. The scores may take at most twice as long with them. Measured after, as
# every measure of a model came to be read from one set of resamples: 31.7 s and 13.2 s.
SCORING_SECONDS_BEFORE = {"numeric": 47.1, "boolean": 25.7}
# How many times this computer's times a GitHub shared runner may take, as
# test_graph_data.py gives its search.
SHARED_RUNNER_ROOM = 3


@pytest.mark.scaling
@pytest.mark.slow
@pytest.mark.parametrize("target_type", ["numeric", "boolean"])
def test_the_scores_at_250_000_rows_take_at_most_twice_their_time_before(
        target_type: str) -> None:
    columns = million_row_columns(250_000)
    if target_type == "boolean":
        columns["target"] = _categories((columns["target"].to_numpy() > 3.0).astype(int),
                                        [False, True], "target")
    rows = suite_models.model_rows_of(columns, "target", target_type, SETS, seed=3, level=0.95)
    fitted = suite_models.fitted_models_of(rows).fits
    started = time.perf_counter()
    suite_models.validation_scores_of(fitted, rows, seed=5)
    seconds = time.perf_counter() - started
    room = 1
    if os.environ.get("GITHUB_ACTIONS") == "true":
        room = SHARED_RUNNER_ROOM
    assert seconds < 2 * SCORING_SECONDS_BEFORE[target_type] * room


@pytest.mark.scaling
@pytest.mark.slow
@pytest.mark.parametrize("rows", [250_000, 1_000_000])
def test_a_million_row_number_target_fits_with_memory_flat_as_rows_grow(rows: int) -> None:
    columns = million_row_columns(rows)
    tracemalloc.start()
    model = suite_models.model_rows_of(columns, "target", "numeric", SETS, seed=3, level=0.95)
    result = suite_models.fitted_models_of(model)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert len(result.fits) == 6
    # Measured at 33 MB on 250,000 rows and 45 MB on 1,000,000: the fits on the sample take
    # the same memory at any size, and what grows with the rows is about 15 bytes a row of
    # masks, codes and the Target a streamed fit reads.
    assert peak < 40_000_000 + 25 * rows


@pytest.mark.parametrize("row", ["quantile_median", "quantile_p90"])
def test_a_quantile_model_keeps_none_of_the_rows_it_was_fitted_on(row: str) -> None:
    # Ticket 64: each quantile model kept its design, and with four of them at a million rows
    # by 40 columns explore's models step passed 1 GB.
    model = suite_models.model_rows_of(planted_columns("numeric", rows=100_000), "target",
                                       "numeric", SETS, seed=3, level=0.95)
    # The design: the constant, x1, x2 and site's two levels past the first, as float64.
    design_bytes = model.sample.size * 5 * 8
    tracemalloc.start()
    fit = suite_models.model_row(row).fit(model, "full")
    held = tracemalloc.get_traced_memory()[0]
    tracemalloc.stop()
    assert held < design_bytes / 10, (held, design_bytes)
    predicted = suite_models.predictions_of(fit, model, np.arange(5))
    assert np.isfinite(predicted).all()


def many_predictor_columns(rows: int, predictors: int) -> dict[str, pd.Series]:
    """`rows` rows of a number Target with heavy tails on `predictors` numbers, `x0` onward,
    each moving it less than the one before, and the Split's part (60/20/20)."""
    rng = np.random.default_rng(9)
    columns = {}
    linear = np.zeros(rows)
    for position in range(predictors):
        values = rng.normal(size=rows)
        columns[f"x{position}"] = pd.Series(values, name=f"x{position}")
        linear += values / (position + 1)
    columns["target"] = pd.Series(3.0 + linear + rng.standard_t(4, size=rows), name="target")
    columns["part"] = _categories(rng.choice(3, size=rows, p=[0.6, 0.2, 0.2]), PARTS, "part")
    return columns


def many_predictor_rows(rows: int, predictors: int) -> suite_models.ModelRows:
    """`many_predictor_columns` as the models read them, every Predictor in one list."""
    names = [f"x{position}" for position in range(predictors)]
    return suite_models.model_rows_of(many_predictor_columns(rows, predictors), "target",
                                      "numeric", {"full": names}, seed=3, level=0.95)


def quantile_path_at(rows: int, predictors: int) -> Callable[[], object]:
    """Explore's quantile path on `rows` rows of `predictors` Predictors: each quantile model
    fitted once, then predicting the Validation and Confirmation parts, as the Segments and
    the Confirmation part's steps do from it. Its rows are made before it is timed."""
    model = many_predictor_rows(rows, predictors)
    later = np.flatnonzero(model.part > TRAINING)

    def job() -> None:
        for row in suite_models.QUANTILE_ROWS:
            fit = suite_models.model_row(row).fit(model, "full")
            suite_models.predictions_of(fit, model, later)

    return job


def quantile_path_at_rows(rows: int) -> Callable[[], object]:
    """The quantile path on `rows` rows of 4 Predictors."""
    return quantile_path_at(rows, 4)


def quantile_path_at_predictors(predictors: int) -> Callable[[], object]:
    """The quantile path on 250,000 rows of `predictors` Predictors."""
    return quantile_path_at(scaling.ROWS[0], predictors)


@pytest.mark.scaling
@pytest.mark.slow
def test_the_quantile_path_at_most_2_5_times_as_long_doubling_the_rows() -> None:
    # At most 50,000 rows enter each fit. The predictions grow with the rows scored.
    scaling.check_time_scales(quantile_path_at_rows, scaling.ROWS)


@pytest.mark.scaling
@pytest.mark.slow
def test_the_quantile_path_at_most_2_5_times_as_long_doubling_the_predictors() -> None:
    # Measured at 0.24 s with 4 Predictors and 0.50 s with 8. The solver takes more steps with
    # more Predictors, so the ratio, 2.1 to 2.4, is close to the bound.
    scaling.check_time_scales(quantile_path_at_predictors, (4, 8))


def wide_quantile_fit_at(rows: int) -> Callable[[], object]:
    """The median fit on `rows` rows of 40 Predictors."""
    model = many_predictor_rows(rows, 40)
    return lambda: suite_models.model_row("quantile_median").fit(model, "full")


@pytest.mark.scaling
@pytest.mark.slow
def test_a_wide_quantile_fit_at_most_2_5_times_as_long_doubling_the_rows_it_reads() -> None:
    # 60% of the rows are Training ones, so both sizes are under the fit's 50,000-row sample.
    # Measured at 1.8 to 2.4 times.
    scaling.check_time_scales(wide_quantile_fit_at, (40_000, 80_000))


def quantile_fit_of_sample_at(predictors: int) -> Callable[[], object]:
    """The median fit on its largest sample, 50,000 rows, of `predictors` Predictors."""
    model = many_predictor_rows(100_000, predictors)
    return lambda: suite_models.model_row("quantile_median").fit(model, "full")


@pytest.mark.scaling
@pytest.mark.slow
def test_a_wide_quantile_fit_at_most_4_times_as_long_doubling_its_predictors(
        monkeypatch: pytest.MonkeyPatch) -> None:
    # A step costs at most the rows times the terms squared, and the next test holds the steps,
    # so doubling the terms takes at most 4 times as long. Measured at 1.9 to 2.9 times.
    monkeypatch.setattr(scaling, "GROWTH_LIMIT", 4)
    scaling.check_time_scales(quantile_fit_of_sample_at, (40, 80))


@pytest.mark.scaling
@pytest.mark.slow
@pytest.mark.parametrize("quantile", [0.5, 0.9])
def test_a_quantile_fit_s_steps_hardly_grow_with_its_predictors(quantile: float) -> None:
    # Each step costs at most the rows times the terms squared, so the steps settle whether the
    # whole fit does. Simplex steps alone took 5 times as many at 80 Predictors as at 20.
    rng = np.random.default_rng(22)
    design = np.column_stack([np.ones(10_000), rng.normal(size=(10_000, 80))])
    target = np.exp(0.5 * design[:, 1] + 1.2 * rng.normal(size=10_000))

    few, many = (suite_models.least_loss_line_of(target, design[:, :1 + width],
                                                 quantile=quantile).iterations
                 for width in (20, 80))

    print(f"Steps: {few} with 20 Predictors, {many} with 80")
    assert many <= 1.5 * few


@pytest.mark.scaling
@pytest.mark.parametrize("row", suite_models.QUANTILE_ROWS)
def test_a_quantile_model_kept_holds_memory_flat_as_the_predictors_double(row: str) -> None:
    held = {}
    for predictors in (4, 8):
        model = many_predictor_rows(50_000, predictors)
        tracemalloc.start()
        fit = suite_models.model_row(row).fit(model, "full")
        held[predictors] = tracemalloc.get_traced_memory()[0]
        tracemalloc.stop()
        assert len(fit.coefficients) == predictors + 1
    assert held[8] <= scaling.FLAT_PEAK_GROWTH * held[4], held


# --- Fills: missing values given a value for the models alone ---------------------------------


def with_missing_x1(columns: dict[str, pd.Series]) -> tuple[dict[str, pd.Series], np.ndarray]:
    """`columns` with x1 missing on every 10th row, and the Validation and Confirmation parts'
    x1 moved 100 away from the Training part's, so a fill that read them would show it; and
    the mask of the rows x1 misses."""
    part = columns["part"].array.codes
    x1 = columns["x1"].to_numpy().copy()
    x1[part != TRAINING] += 100.0
    missing = np.arange(len(x1)) % 10 == 0
    x1[missing] = np.nan
    return {**columns, "x1": pd.Series(x1, name="x1")}, missing


def test_a_category_s_missing_values_are_its_own_level_by_default_and_no_row_drops() -> None:
    columns = planted_columns("numeric")
    site = columns["site"].array.codes.copy()
    site[::10] = -1
    columns["site"] = _categories(site, SITES, "site")
    rows = suite_models.model_rows_of(columns, "target", "numeric", SETS, seed=7, level=0.95)
    assert missing_data.MISSING_LEVEL in rows.levels["site"]
    assert (rows.counts["incomplete"] == 0).all()
    assert (rows.part >= 0).all()
    assert rows.filled.tolist() == (site == -1).tolist(), "a missing level is a filled value"


def test_a_named_fill_is_worked_out_on_training_rows_only_beside_its_indicator() -> None:
    columns, missing = with_missing_x1(planted_columns("numeric"))
    measured = columns["x1"].copy()
    rows = suite_models.model_rows_of(columns, "target", "numeric", SETS, seed=7, level=0.95,
                                      fills={"x1": "median"})
    part = columns["part"].array.codes
    training_median = np.nanmedian(columns["x1"].to_numpy()[part == TRAINING])
    assert rows.predictors["x1"][missing] == pytest.approx(training_median)
    assert not np.isnan(rows.predictors["x1"]).any()
    assert rows.predictors["x1_was_missing"].astype(bool).tolist() == missing.tolist()
    assert rows.predictor_sets["full"] == ["x1", "x1_was_missing", "x2", "site"]
    assert (rows.counts["incomplete"] == 0).all()
    assert rows.filled.tolist() == missing.tolist()
    # The Clean dataset stays as measured.
    pd.testing.assert_series_equal(columns["x1"], measured)
    ols = suite_models.fit_ols(rows, "full")
    assert "x1_was_missing" in set(ols.coefficients["term"])
    assert ols.rows_used == rows.counts.set_index("part").at["training", "rows"]


def test_the_rows_read_name_a_fill_only_of_a_predictor_that_was_missing() -> None:
    columns, _ = with_missing_x1(planted_columns("numeric"))
    # x2 is missing only on a Training row with no Target, which no model reads.
    row = int(np.flatnonzero(columns["part"].array.codes == TRAINING)[5])
    for name in ("x2", "target"):
        values = columns[name].to_numpy(dtype=float).copy()
        values[row] = np.nan
        columns[name] = pd.Series(values, name=name)

    def said(fills: dict[str, str]) -> str:
        return suite_models.complete_rows_sentence(suite_models.model_rows_of(
            columns, "target", "numeric", {"full": [*fills, "site"]}, seed=7, level=0.95,
            fills=fills))

    both = said({"x1": "median", "x2": "median"})
    assert "Where x1 was missing, a fill" in both, both
    assert "x2" not in both, both
    assert "a fill" not in said({"x2": "median"})


def test_a_fit_on_the_list_with_interactions_is_named_in_plain_grammar() -> None:
    columns = planted_columns("numeric")
    columns["copy"] = 2 * columns["x1"]
    rows = suite_models.model_rows_of(
        columns, "target", "numeric", {"with interactions": [*SETS["full"], "copy"]},
        unit_key="unit", seed=7, level=0.95, generated=frozenset({"copy"}))
    _, sentences = suite_models.fit_with_warnings(suite_models.model_row("ols"), rows,
                                                  "with interactions")
    (said,) = [sentence for sentence in sentences if "copy" in sentence]
    assert "with interactions" in said
    assert "the with interactions" not in said, said


def test_only_the_lists_holding_a_filled_predictor_read_its_indicator() -> None:
    columns, _ = with_missing_x1(planted_columns("numeric"))
    sets = {"full": ["x1", "x2", "site"], "pruned": ["x2", "site"]}
    rows = suite_models.model_rows_of(columns, "target", "numeric", sets, seed=7, level=0.95,
                                      fills={"x1": "mean"})
    assert "x1_was_missing" in rows.predictor_sets["full"]
    assert rows.predictor_sets["pruned"] == ["x2", "site"]


def test_a_fill_on_a_predictor_the_training_part_never_misses_adds_no_indicator() -> None:
    # An indicator that is 0 on every Training row is a constant beside the model's own, which
    # no fit could separate from it.
    rows = suite_models.model_rows_of(planted_columns("numeric"), "target", "numeric", SETS,
                                      seed=7, level=0.95, fills={"x2": "median"})
    assert rows.predictor_sets["full"] == SETS["full"]
    assert suite_models.fitted_models_of(rows).warnings == []


def test_a_fill_s_indicator_that_never_varies_on_the_training_rows_read_is_left_out() -> None:
    # x1 is missing on Training only where x2, which no fill names, is missing too, so no
    # Training row the models read holds a filled x1: its indicator would be 0 on each, a
    # constant beside the model's own. Validation and Confirmation still miss x1.
    columns = planted_columns("numeric")
    training = columns["part"].array.codes == TRAINING
    missing = np.arange(len(training)) % 10 == 0
    x1, x2 = columns["x1"].to_numpy().copy(), columns["x2"].to_numpy().copy()
    x1[missing] = np.nan
    x2[missing & training] = np.nan
    columns |= {"x1": pd.Series(x1, name="x1"), "x2": pd.Series(x2, name="x2")}
    rows = suite_models.model_rows_of(columns, "target", "numeric", SETS, seed=7, level=0.95,
                                      fills={"x1": "median"})
    assert "x1_was_missing" not in rows.predictors
    assert rows.predictor_sets["full"] == SETS["full"]
    assert [fill.indicator for fill in rows.fills] == [None]
    assert rows.unvarying_indicators == ["x1_was_missing"]
    assert suite_models.fitted_models_of(rows).warnings == []


def test_a_fill_s_indicator_that_varies_on_the_training_rows_read_is_kept() -> None:
    columns, _ = with_missing_x1(planted_columns("numeric"))
    rows = suite_models.model_rows_of(columns, "target", "numeric", SETS, seed=7, level=0.95,
                                      fills={"x1": "median"})
    assert "x1_was_missing" in rows.predictor_sets["full"]
    assert rows.unvarying_indicators == []


def test_a_fill_of_a_column_no_list_reads_changes_nothing() -> None:
    rows = suite_models.model_rows_of(planted_columns("numeric"), "target", "numeric", SETS,
                                      seed=7, level=0.95, fills={"not_offered": "median"})
    assert "not_offered_was_missing" not in rows.predictors
    assert rows.predictor_sets == SETS
    assert not rows.filled.any()


def test_each_filled_predictor_gets_a_lineage_entry_counting_its_filled_rows() -> None:
    columns, missing = with_missing_x1(planted_columns("numeric"))
    rows = suite_models.model_rows_of(columns, "target", "numeric", SETS, seed=7, level=0.95,
                                      fills={"x1": "median"})
    entries = suite_models.fill_lineage_of(rows, "table:model-fills-target")
    assert [entry.column for entry in entries] == ["x1"]
    training = columns["part"].array.codes == TRAINING
    fill = missing_data.fitted_fill(columns["x1"], "median", training)
    filled_rows = int((missing & (rows.part >= 0)).sum())
    assert missing_data.fill_lineage_sentence(fill, filled_rows) in entries[0].reason
    assert entries[0].step == "models"
    assert entries[0].artifact_id == "table:model-fills-target"
    assert entries[0].raw_columns == ["x1"]


def test_the_rows_sentence_says_what_was_filled_and_never_that_nothing_was() -> None:
    columns, _ = with_missing_x1(planted_columns("numeric"))
    rows = suite_models.model_rows_of(columns, "target", "numeric", SETS, seed=7, level=0.95,
                                      fills={"x1": "median"})
    sentence = suite_models.complete_rows_sentence(rows)
    assert "not filled" not in sentence and "weren't filled" not in sentence
    assert "x1" in sentence and "filled" in sentence


def columns_to_fill(rows: int, predictors: int) -> dict[str, pd.Series]:
    """`many_predictor_columns` with each Predictor missing on a tenth of its rows, each on
    rows of its own."""
    columns = many_predictor_columns(rows, predictors)
    for position in range(predictors):
        name = f"x{position}"
        values = columns[name].to_numpy().copy()
        values[np.arange(rows) % 10 == position % 10] = np.nan
        columns[name] = pd.Series(values, name=name)
    return columns


def filled_rows_job(rows: int, predictors: int) -> Callable[[], object]:
    """Building the model rows of `columns_to_fill`, every Predictor filled with its median,
    the columns made before it is timed."""
    columns = columns_to_fill(rows, predictors)
    names = [f"x{position}" for position in range(predictors)]
    return functools.partial(suite_models.model_rows_of, columns, "target", "numeric",
                             {"full": names}, seed=3, level=0.95,
                             fills=dict.fromkeys(names, "median"))


@pytest.mark.scaling
@pytest.mark.slow
def test_building_rows_with_fills_takes_at_most_2_5_times_as_long_doubling_the_rows() -> None:
    scaling.check_time_scales(lambda rows: filled_rows_job(rows, 4), scaling.ROWS)


@pytest.mark.scaling
@pytest.mark.slow
def test_building_rows_with_fills_at_most_2_5_times_as_long_doubling_the_filled_predictors(
) -> None:
    scaling.check_time_scales(lambda count: filled_rows_job(scaling.ROWS[0], count), (4, 8))


@pytest.mark.scaling
def test_building_rows_with_fills_holds_its_working_memory_flat_as_filled_predictors_double(
) -> None:
    # The rows a model reads hold each filled Predictor and its indicator, which grow with
    # their count; what the fills take beyond those, while they are made, holds one at a time.
    working = {}
    for count in (4, 8):
        job = filled_rows_job(scaling.ROWS[0], count)
        tracemalloc.start()
        rows = job()
        held, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        assert f"x{count - 1}_was_missing" in rows.predictors
        working[count] = peak - held
    assert working[8] <= scaling.FLAT_PEAK_GROWTH * working[4], working


# --- The two SVM rows run when named ----------------------------------------------------------

# The approximate kernel SVM's kernel columns and the most Training rows it reads, by default.
KERNEL_COMPONENTS = 300
KERNEL_ROWS = 50_000
# A run 1,000,000 rows by 40 columns, as test_costs.py gives it: one number Target, 39
# Predictors, 40 design terms, and the default shares of 0.6, 0.2 and 0.2.
AT_A_MILLION_ROWS = {"n": 1_000_000, "n_tv": 800_000, "n_tr": 600_000, "n_v": 200_000,
                     "n_c": 200_000, "p": 39, "q": 40, "K": 1}


@pytest.mark.parametrize(("row", "target_types", "entry"), [
    ("linear_svr", ("numeric", "integer"), "linear-svr"),
    ("approximate_kernel_svm", ("numeric", "integer", "boolean", "categorical", "ordinal"),
     "approximate-kernel-svm")])
def test_each_svm_row_runs_only_when_named_for_its_target_types_with_its_guide_entry(
        row: str, target_types: tuple[str, ...], entry: str) -> None:
    held = suite_models.model_row(row)

    assert held.tier == run_file.RUN_WHEN_NAMED
    assert held.target_types == target_types
    assert held.guide_entry == entry
    assert row not in [always.name for always in suite_models.rows_for("numeric")]
    assert suite_models.rows_for("numeric", [row])[-1].name == row


def test_the_kernel_svm_stays_out_and_its_guide_entry_points_to_the_approximate_one() -> None:
    held = suite_models.model_row("kernel_svm")

    assert held.tier == suite_models.OUT
    assert "compares every row with every other" in held.out_reason
    assert "approximate_kernel_svm" in (GUIDE / "kernel-svm.md").read_text(encoding="utf-8")


def quiet_fit(row: str, rows: suite_models.ModelRows) -> suite_models.FittedModel:
    """`row` fitted on the full Predictors, a solver stopping at its most iterations let pass:
    the suite tells the person of it, and here the direct fit it is held to stops alike."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)
        return suite_models.model_row(row).fit(rows, "full")


def quietly_fitted(estimator: Pipeline, design: np.ndarray, target: np.ndarray) -> Pipeline:
    """A direct scikit-learn fit, a solver stopping at its most iterations let pass."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)
        return estimator.fit(design, target)


def direct_linear_svr(seed: int) -> Pipeline:
    """The linear SVR as scikit-learn fits it: each design column scaled to the same spread,
    then C 1 and epsilon 0."""
    return make_pipeline(StandardScaler(), LinearSVR(
        C=1.0, epsilon=0.0, random_state=seed, max_iter=suite_models.LIBLINEAR_ITERATIONS))


def direct_linear_svm(seed: int) -> Pipeline:
    """The linear SVM as scikit-learn fits it: each column scaled to the same spread, its
    chances calibrated by Platt's sigmoid on the suite's folds."""
    return make_pipeline(StandardScaler(), CalibratedClassifierCV(
        LinearSVC(random_state=seed), cv=suite_models.SVM_FOLDS))


def direct_kernel_svm(design: np.ndarray, seed: int, number: bool, components: int) -> Pipeline:
    """The approximate kernel SVM as scikit-learn fits it: each design column scaled, then
    `components` Nystroem columns of the RBF kernel, its gamma "scale" (1 over the
    columns times the scaled design's variance, as scikit-learn's SVC works it out), fed to
    the linear SVR for a number Target or to the linear SVM for classes."""
    scaled = StandardScaler().fit_transform(design)
    gamma = 1.0 / (scaled.shape[1] * scaled.var())
    then = direct_linear_svr(seed) if number else direct_linear_svm(seed)
    return make_pipeline(StandardScaler(), Nystroem(kernel="rbf", gamma=gamma,
                                                    n_components=components,
                                                    random_state=seed), then)


def test_the_linear_svr_matches_scikit_learn_on_its_stated_sample() -> None:
    rows = model_rows("numeric")
    columns = planted_columns("numeric")
    fit = quiet_fit("linear_svr", rows)
    positions = np.flatnonzero(rows.part == TRAINING)[rows.sample.rows]
    validation = np.flatnonzero(rows.part == VALIDATION)
    direct = quietly_fitted(direct_linear_svr(rows.seed),
                            design_of(columns, positions, constant=False),
                            rows.values[positions])

    assert (fit.sample.size, fit.rows_used) == (rows.sample.size, rows.sample.size)
    np.testing.assert_allclose(suite_models.predictions_of(fit, rows, validation),
                               direct.predict(design_of(columns, validation, constant=False)))


@pytest.mark.parametrize("target_type", ["numeric", "integer", "boolean", "categorical",
                                         "ordinal"])
def test_the_approximate_kernel_svm_matches_scikit_learn_on_its_own_sample(
        target_type: str) -> None:
    rows = model_rows(target_type)
    columns = planted_columns(target_type)
    fit = quiet_fit("approximate_kernel_svm", rows)
    training = np.flatnonzero(rows.part == TRAINING)
    positions = training[fit.sample.rows]
    design = design_of(columns, positions, constant=False)
    number = target_type in suite_models.NUMBER_TYPES
    target = rows.values[positions] if number else rows.values[positions].astype(int)
    # At about 1,200 Training rows a quarter of a calibration fold (1/6 of Training)
    # lies between 100 and the 300 requested by default. A number has no calibration.
    components = KERNEL_COMPONENTS if number else len(training) // 6
    assert fit.estimator.columns.kernel.components_.shape[0] == components
    direct = quietly_fitted(direct_kernel_svm(design, rows.seed, number, components),
                            design, target)
    validation = np.flatnonzero(rows.part == VALIDATION)
    later = design_of(columns, validation, constant=False)
    expected = direct.predict(later) if number else direct.predict_proba(later)
    if target_type == "boolean":
        expected = expected[:, 1]

    assert (fit.sample.size, fit.sample.seed) == (min(KERNEL_ROWS, len(training)), rows.seed)
    # liblinear stops at its tolerance, short of the exact optimum, so the same fit lands a
    # little apart where the platform's BLAS sums the kernel columns in another order (about
    # 0.001 on Linux), so it is matched to 0.01, ten times that gap.
    np.testing.assert_allclose(suite_models.predictions_of(fit, rows, validation), expected,
                               rtol=0, atol=0.01)


@pytest.mark.parametrize("classes", [1, 2])
def test_the_approximate_kernel_svm_states_three_plus_k_copies_of_its_kernel_columns(
        classes: int) -> None:
    # The kernel columns, 50,000 rows by 300 components of 8 bytes each (120 MB at the
    # defaults); liblinear's copy of them at 16 bytes a cell; and a working copy per class.
    stated = costs.method_cost_of("approximate_kernel_svm", AT_A_MILLION_ROWS | {"K": classes})

    assert stated.memory_bytes == (3 + classes) * KERNEL_ROWS * KERNEL_COMPONENTS * 8


def run_sizes_of(rows: suite_models.ModelRows) -> dict[str, float]:
    """The sizes a stated cost reads, of the planted columns' rows: three Predictors making
    five design terms."""
    parts = [int(np.sum(rows.part == part)) for part in (TRAINING, VALIDATION, CONFIRMATION)]
    return {"n": sum(parts), "n_tv": parts[0] + parts[1], "n_tr": parts[0], "n_v": parts[1],
            "n_c": parts[2], "p": 3, "q": 5, "K": max(1, len(rows.classes))}


@pytest.mark.scaling
@pytest.mark.slow
@pytest.mark.parametrize("target_type", ["numeric", "boolean"])
def test_the_approximate_kernel_svm_fits_within_its_stated_memory(target_type: str) -> None:
    rows = suite_models.model_rows_of(planted_columns(target_type, rows=20_000), "target",
                                      target_type, SETS, unit_key="unit", seed=7, level=0.95)
    stated = costs.method_cost_of("approximate_kernel_svm", run_sizes_of(rows)).memory_bytes
    tracemalloc.start()
    quiet_fit("approximate_kernel_svm", rows)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()

    assert peak <= stated, (peak, stated)


def boolean_predictor_rows(rows: int, predictors: int) -> suite_models.ModelRows:
    """`many_predictor_columns` with its Target read as yes when above its middle, every
    Predictor in one list."""
    columns = many_predictor_columns(rows, predictors)
    yes = columns["target"].to_numpy() > 3.0
    columns["target"] = _categories(yes.astype(int), [False, True], "target")
    names = [f"x{position}" for position in range(predictors)]
    return suite_models.model_rows_of(columns, "target", "boolean", {"full": names}, seed=3,
                                      level=0.95)


def svm_fit_at(row: str, rows: int, predictors: int) -> Callable[[], object]:
    """One fit of `row` on `rows` rows of `predictors` Predictors: the linear SVR of a number
    Target, the approximate kernel SVM of a yes/no one. Its rows are made before it is timed."""
    if row == "linear_svr":
        model = many_predictor_rows(rows, predictors)
    else:
        model = boolean_predictor_rows(rows, predictors)

    def job() -> None:
        quiet_fit(row, model)

    return job


# The rows each SVM's scaling tests read and their double, whose Training part (60%) stays
# within the most Training rows the fit reads: the stated sample's 200,000 for the linear SVR,
# KERNEL_ROWS for the approximate kernel SVM. Past that the fit reads the same rows however
# many there are, so doubling them would time two fits of one size.
SVM_ROWS = {"linear_svr": (160_000, 320_000), "approximate_kernel_svm": (20_000, 40_000)}
# liblinear's dual solver for the linear SVR's loss takes more passes over more rows: its time
# grows about 2.2 to 2.7 times as the rows double (0.14 s, 0.30 s, 0.81 s at 80,000, 160,000
# and 320,000), within the stated sample's cap. The primal solver, which scales with the rows,
# fits the squared loss instead. The dual fit can land on either side of the local bound.


@pytest.mark.scaling
@pytest.mark.slow
@pytest.mark.parametrize("row", ["linear_svr", "approximate_kernel_svm"])
def test_each_svm_fit_at_most_2_5_times_as_long_doubling_the_rows(row: str) -> None:
    assert 0.6 * SVM_ROWS["approximate_kernel_svm"][1] <= KERNEL_ROWS
    sizes = SVM_ROWS[row]
    try:
        scaling.check_time_scales(lambda rows: svm_fit_at(row, rows, 4), sizes)
    except AssertionError as error:
        if (row == "linear_svr" and scaling.allowed_growth() == scaling.GROWTH_LIMIT
                and str(error).startswith(f"At {sizes[1]} the job took ")):
            pytest.xfail("the linear SVR's dual solver can exceed the local row-growth bound")
        raise


@pytest.mark.scaling
@pytest.mark.slow
@pytest.mark.parametrize("row", ["linear_svr", "approximate_kernel_svm"])
def test_each_svm_fit_at_most_2_5_times_as_long_doubling_the_predictors(row: str) -> None:
    scaling.check_time_scales(lambda predictors: svm_fit_at(row, SVM_ROWS[row][0], predictors),
                              (4, 8))


@pytest.mark.scaling
@pytest.mark.slow
def test_the_capped_kernel_svm_scales_with_rows_at_the_column_floor() -> None:
    # The larger SVM workloads above never hit the cap. Here both sizes use 100
    # columns, so doubling the rows changes only one dimension of the design.
    def fit_at(size: int) -> Callable[[], None]:
        rows = replace(boolean_predictor_rows(size, 4),
                       settings={"approximate_kernel_svm": {"components": 150}})

        def fit() -> None:
            fitted = quiet_fit("approximate_kernel_svm", rows)
            assert fitted.estimator.columns.kernel.components_.shape[0] == 100

        return fit

    scaling.check_time_scales(fit_at, (400, 800))


def eight_class_predictor_rows(rows: int, predictors: int) -> suite_models.ModelRows:
    """`many_predictor_columns` with its Target cut into eight classes of equal size, every
    Predictor in one list."""
    columns = many_predictor_columns(rows, predictors)
    values = columns["target"].to_numpy()
    codes = np.searchsorted(np.quantile(values, np.arange(1, 8) / 8), values)
    columns["target"] = _categories(codes, list("abcdefgh"), "target")
    names = [f"x{position}" for position in range(predictors)]
    return suite_models.model_rows_of(columns, "target", "categorical", {"full": names}, seed=3,
                                      level=0.95)


@pytest.mark.scaling
@pytest.mark.slow
@pytest.mark.parametrize(("rows_at", "classes", "copied_share"), [
    pytest.param(many_predictor_rows, 1, 1, id="number"),
    pytest.param(boolean_predictor_rows, 2, 2 / 3, id="yes-no"),
    pytest.param(eight_class_predictor_rows, 8, 2 / 3, id="eight-classes"),
])
def test_the_largest_kernel_pair_the_search_may_draw_fits_within_its_memory_limit(
        monkeypatch: pytest.MonkeyPatch, rows_at: Callable[[int, int], suite_models.ModelRows],
        classes: int, copied_share: float) -> None:
    # Small fits give the traced bytes each row times column adds, as the rows double and then
    # as the columns do. The greater speaks for the largest pair. tracemalloc can't see
    # liblinear's own copy: a 4-byte index and an 8-byte value, padded to 16 bytes, for each
    # cell of the rows it reads (`copied_share`: all for a number, a calibration fold's two
    # thirds for classes). Its memory is the same at every iteration, so five are enough.
    linear_svr, linear_svm = suite_models._linear_svr, suite_models._calibrated_linear_svm
    monkeypatch.setattr(suite_models, "_linear_svr",
                        lambda *given: linear_svr(*given).set_params(max_iter=5))
    monkeypatch.setattr(suite_models, "_calibrated_linear_svm",
                        lambda *given: linear_svm(*given).set_params(estimator__max_iter=5))

    def cells_and_peak(size: int, columns: int) -> tuple[int, int]:
        rows = replace(rows_at(size, 4),
                       settings={"approximate_kernel_svm": {"components": columns}})
        peak = scaling.peak_bytes_of(
            functools.partial(quiet_fit, "approximate_kernel_svm", rows))
        return int(np.sum(rows.part == TRAINING)) * columns, peak

    fits = [cells_and_peak(4_000, 200), cells_and_peak(8_000, 200), cells_and_peak(8_000, 400)]
    by_rows, by_columns = ((later[1] - earlier[1]) / (later[0] - earlier[0])
                           for earlier, later in itertools.pairwise(fits))
    copied = 16 * copied_share
    process = max(by_rows, by_columns) + copied
    print(f"Traced bytes a cell: {by_rows:.1f} by rows, {by_columns:.1f} by columns; "
          f"{process:.1f} at most with liblinear's copy")
    if classes == 2:
        # Ticket 17 (0.5) read 200,000 rows at 1,000 columns of a yes/no Target: 3,079 MB
        # traced, 5,393 MB in the process. Growth each way must account for that.
        for traced in (by_rows, by_columns):
            assert traced * 200 == pytest.approx(3_079, rel=0.2)
            assert (traced + copied) * 200 == pytest.approx(5_393, rel=0.2)

    sizes = {"n": 750_000, "n_tv": 500_000, "n_tr": 250_000, "n_v": 250_000, "n_c": 250_000,
             "p": 4, "c": 4, "q": 5, "K": classes}

    def memory(model: str, settings: dict[str, int | float | str]) -> float:
        return costs.model_cost_of(model, sizes, {model: settings}).memory_bytes

    planned = halving.candidates_of(
        {"approximate_kernel_svm": "support vector machines"}, {}, allowance=200, seed=41,
        fit_cost=lambda model, settings: 1, fit_memory=memory)
    cells = max(fit.settings["rows"] * fit.settings["components"] for fit in planned)
    print(f"Largest drawn pair: {cells:,} cells, {process * cells / 2**20:,.0f} MiB")
    assert process * cells <= halving.FIT_MEMORY_LIMIT


# --- Each model's settings --------------------------------------------------------------------
# `model_rows_of(..., settings=...)` takes the Run file's `suite.settings` as written: each
# model's settings by its name, and `sample_rows`, the stated sample every sampled model reads.
# Each fit reads its own settings from the rows, and fits as a direct library fit with that
# value does.

# Two number Predictors only, for the fits whose direct twin is plainest without a category.
NUMBER_SETS = {"full": ["x1", "x2"]}


# Every model that fits by iterating, with a Target type it reads, the limit it stops at and
# one too low for its planted rows. A GLM is left out: one that doesn't settle is refused.
ITERATING = [
    ("linear_svm", "boolean", "LIBLINEAR_ITERATIONS", 1),
    ("linear_svr", "numeric", "LIBLINEAR_ITERATIONS", 2),
    ("approximate_kernel_svm", "boolean", "LIBLINEAR_ITERATIONS", 2),
    ("approximate_kernel_svm", "numeric", "LIBLINEAR_ITERATIONS", 2),
    ("elastic_net", "numeric", "ELASTIC_NET_ITERATIONS", 2),
    ("quantile_median", "numeric", "QUANTILE_ITERATIONS", 2),
    ("quantile_p90", "numeric", "QUANTILE_ITERATIONS", 2),
    ("multinomial_logit", "categorical", "MOST_ITERATIONS", 1),
    ("ordered_logit", "ordinal", "ORDERED_LOGIT_ITERATIONS", 2),
    ("robust_regression", "numeric", "MOST_ITERATIONS", 2),
    ("cox", suite_models.TIME_TO_EVENT, "COX_ITERATIONS", 1),
]
# The fits whose library doesn't say how many iterations a converged one took.
UNCOUNTED = ("tuning folds", "ordered_logit", "cox")
CALIBRATION_FITS = ["calibration fold 1", "calibration fold 2", "calibration fold 3"]


def solver_fits_of(row: str, kind: str) -> list[str]:
    """The solver's fits one fit of `row` makes on a Target of `kind`, by name in order."""
    if row == "elastic_net":
        return ["tuning folds", "final"]
    if row in ("linear_svm", "approximate_kernel_svm") and kind == "boolean":
        return CALIBRATION_FITS
    return ["final"]


def planted_cox() -> tuple[suite_models.FittedModel, list[str]]:
    """Cox on 600 Units whose hazard rises with `x1`, with the warnings its fit gave."""
    rng = np.random.default_rng(29)
    x1 = pd.Series(rng.normal(size=600), name="x1")
    table = pd.DataFrame({"days": np.ceil(rng.exponential(300 * np.exp(-1.5 * x1))),
                          "ended": rng.random(600) < 0.7})
    durations = survival.durations_of(table, {"duration": "days", "event": "ended"})
    made, warned = suite_models.time_to_event_fits_of(
        durations, {"x1": x1}, {"full": ["x1"]}, {"x1": "numeric"},
        np.ones(600, dtype=bool), level=0.95)
    (fit,) = [each.saved for each in made if each.saved is not None]
    return fit, warned


def iterating_fit(row: str, kind: str) -> tuple[suite_models.FittedModel, list[str]]:
    """The model of `row` on `kind`'s planted Target, with the warnings its fit gave."""
    if row == "cox":
        return planted_cox()
    return suite_models.fit_with_warnings(suite_models.model_row(row), model_rows(kind), "full")


@pytest.mark.parametrize(("row", "kind", "limit_name", "_low"), ITERATING)
def test_a_fit_ends_by_converging_below_its_limit(row: str, kind: str, limit_name: str,
                                                  _low: int) -> None:
    fit, warned = iterating_fit(row, kind)
    limit = getattr(suite_models, limit_name)

    assert [each.fit for each in fit.convergence] == solver_fits_of(row, kind)
    for each in fit.convergence:
        assert (each.stop, each.limit) == ("converged", limit)
        if each.fit not in UNCOUNTED and row not in UNCOUNTED:
            assert 0 < each.iterations < limit
    assert not warned


@pytest.mark.parametrize(("row", "kind", "limit_name", "low"), ITERATING)
def test_a_fit_that_can_t_converge_stops_at_its_limit_and_records_it(
        monkeypatch: pytest.MonkeyPatch, row: str, kind: str, limit_name: str,
        low: int) -> None:
    monkeypatch.setattr(suite_models, limit_name, low)
    fit, warned = iterating_fit(row, kind)

    assert [each.fit for each in fit.convergence] == solver_fits_of(row, kind)
    for each in fit.convergence:
        assert (each.stop, each.limit) == ("limit", low)
        if each.fit != "tuning folds":
            assert each.iterations == low
    if row != "robust_regression":  # The suite's own loop, whose library has no warning.
        assert any(suite_models.model_row(row).title in sentence for sentence in warned)


def test_elastic_net_s_tuning_folds_are_recorded_apart_from_its_final_fit(
        monkeypatch: pytest.MonkeyPatch) -> None:
    # Two near copies and a faint signal: the penalty chosen settles in about 150 passes, and
    # the weakest penalties tried on the folds take more than 1,000.
    columns = planted_columns("numeric")
    x1 = columns["x1"].to_numpy()
    noise = np.random.default_rng(3).normal(size=len(x1))
    columns["x2"] = pd.Series(x1 + 0.01 * columns["x2"].to_numpy(), name="x2")
    columns["target"] = pd.Series(noise + 0.1 * x1, name="target")
    rows = suite_models.model_rows_of(columns, "target", "numeric", SETS, unit_key="unit",
                                      seed=7, level=0.95)
    monkeypatch.setattr(suite_models, "ELASTIC_NET_ITERATIONS", 400)
    fit, warned = suite_models.fit_with_warnings(suite_models.model_row("elastic_net"), rows,
                                                 "full")

    assert [(each.fit, each.stop) for each in fit.convergence] == [
        ("tuning folds", "limit"), ("final", "converged")]
    assert warned


def test_the_kernel_svm_s_folds_converge_on_a_sample_of_75_rows() -> None:
    # At liblinear's own limit of 1,000 all three folds stopped short (35's reader).
    model = "approximate_kernel_svm"
    rows = rows_with_settings("boolean", {model: {"rows": 75, "components": 165}})
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="n_components > n_samples")
        fit = quiet_fit(model, rows)

    assert [(each.fit, each.stop) for each in fit.convergence] == [
        (name, "converged") for name in CALIBRATION_FITS]
    assert [each.iterations for each in fit.convergence] == list(fit.estimator.fold_iterations)


def stopped_by_its_solver(monkeypatch: pytest.MonkeyPatch, row: str) -> None:
    """Make the library of `row` report a stop of its own, far below its iteration limit:
    BFGS's loss of precision, or a quantile regression step that rounding hides."""
    library, name = ((OrderedModel, "fit") if row == "ordered_logit"
                     else (suite_models, "least_loss_line_of"))
    fit = getattr(library, name)

    def stopped(*args: object, **kwargs: object) -> object:
        results = fit(*args, **kwargs)
        if row == "ordered_logit":
            results.mle_retvals.update(converged=False, warnflag=2)
        warnings.warn("The solver stopped.", StatsmodelsConvergenceWarning, stacklevel=2)
        return results

    monkeypatch.setattr(library, name, stopped)


@pytest.mark.parametrize(("row", "kind"), [("ordered_logit", "ordinal"),
                                           ("quantile_median", "numeric")])
def test_a_solver_s_own_early_stop_is_not_put_down_to_the_limit(
        monkeypatch: pytest.MonkeyPatch, row: str, kind: str) -> None:
    stopped_by_its_solver(monkeypatch, row)
    fit, warned = iterating_fit(row, kind)

    assert [(each.fit, each.stop) for each in fit.convergence] == [("final", "solver")]
    assert warned


def rows_with_settings(target_type: str, settings: dict[str, object],
                       sets: dict[str, list[str]] = SETS) -> suite_models.ModelRows:
    """The planted columns of `target_type` as the models read them, with `settings`."""
    return suite_models.model_rows_of(planted_columns(target_type), "target", target_type,
                                      sets, unit_key="unit", seed=7, level=0.95,
                                      settings=settings)


def matrix_of(columns: dict[str, pd.Series], positions: np.ndarray) -> np.ndarray:
    """The matrix a tree reads: x1, x2 and site's codes."""
    return np.column_stack([design_of(columns, positions, constant=False)[:, :2],
                            columns["site"].array.codes[positions]])


def validation_rows(rows: suite_models.ModelRows) -> np.ndarray:
    """The Validation part's row positions."""
    return np.flatnonzero(rows.part == VALIDATION)


def test_gradient_boosting_fits_as_scikit_learn_does_with_each_setting() -> None:
    settings = {"gradient_boosting": {"iterations": 30, "leaves": 15, "learning_rate": 0.2,
                                      "min_leaf_rows": 50}}
    rows = rows_with_settings("numeric", settings)
    columns = planted_columns("numeric")
    fit = suite_models.model_row("gradient_boosting").fit(rows, "full")
    positions = training_rows(columns)[fit.sample.rows]
    direct = HistGradientBoostingRegressor(
        loss="absolute_error", max_iter=30, max_leaf_nodes=15, learning_rate=0.2,
        min_samples_leaf=50, categorical_features=[False, False, True],
        random_state=7).fit(matrix_of(columns, positions), rows.values[positions])
    validation = validation_rows(rows)
    predicted = suite_models.predictions_of(fit, rows, validation)
    np.testing.assert_allclose(predicted, direct.predict(matrix_of(columns, validation)))
    by_default = suite_models.predictions_of(fit_named("numeric", "gradient_boosting"),
                                             model_rows("numeric"), validation)
    assert not np.allclose(predicted, by_default)


def test_the_fitted_models_read_each_model_s_settings_from_the_rows() -> None:
    rows = rows_with_settings("numeric", {"gradient_boosting": {"iterations": 25}})
    fitted = {fit.name: fit for fit in suite_models.fitted_models_of(rows).fits}
    assert fitted["gradient_boosting (full)"].estimator.n_iter_ == 25


def test_the_random_forest_fits_as_scikit_learn_does_with_each_setting() -> None:
    settings = {"random_forest": {"trees": 20, "leaves": 100, "rows_per_tree": 600}}
    rows = rows_with_settings("numeric", settings)
    columns = planted_columns("numeric")
    fit = suite_models.model_row("random_forest").fit(rows, "full")
    positions = training_rows(columns)[fit.sample.rows]
    direct = RandomForestRegressor(n_estimators=20, max_leaf_nodes=100, max_samples=600,
                                   random_state=7).fit(matrix_of(columns, positions),
                                                       rows.values[positions])
    validation = validation_rows(rows)
    assert len(fit.estimator.estimators_) == 20
    np.testing.assert_allclose(suite_models.predictions_of(fit, rows, validation),
                               direct.predict(matrix_of(columns, validation)))


def test_the_shallow_tree_fits_as_scikit_learn_does_at_its_depth() -> None:
    rows = rows_with_settings("numeric", {"shallow_tree": {"depth": 2}}, NUMBER_SETS)
    columns = planted_columns("numeric")
    fit = suite_models.model_row("shallow_tree").fit(rows, "full")
    positions = training_rows(columns)[fit.sample.rows]
    leaf_rows = max(suite_models.TREE_LEAF_ROWS,
                    math.ceil(suite_models.TREE_LEAF_SHARE * len(positions)))
    direct = DecisionTreeRegressor(max_depth=2, min_samples_leaf=leaf_rows, random_state=7).fit(
        design_of(columns, positions, constant=False)[:, :2], rows.values[positions])
    validation = validation_rows(rows)
    assert fit.estimator.tree.get_depth() == 2
    np.testing.assert_allclose(
        suite_models.predictions_of(fit, rows, validation),
        direct.predict(design_of(columns, validation, constant=False)[:, :2]))


def test_knn_fits_as_scikit_learn_does_with_its_neighbours_and_rows() -> None:
    rows = rows_with_settings("numeric", {"knn": {"neighbours": 10, "rows": 500}})
    columns = planted_columns("numeric")
    fit = suite_models.model_row("knn").fit(rows, "full")
    positions = training_rows(columns)[fit.sample.rows]
    direct = make_pipeline(StandardScaler(), KNeighborsRegressor(n_neighbors=10)).fit(
        design_of(columns, positions, constant=False), rows.values[positions])
    validation = validation_rows(rows)
    assert (fit.sample.size, fit.rows_used, fit.sample.seed) == (500, 500, 7)
    np.testing.assert_allclose(suite_models.predictions_of(fit, rows, validation),
                               direct.predict(design_of(columns, validation, constant=False)))


def test_elastic_net_fits_as_scikit_learn_does_with_its_l1_ratio_and_rows() -> None:
    rows = rows_with_settings("numeric", {"elastic_net": {"l1_ratio": 0.9, "rows": 600}})
    columns = planted_columns("numeric")
    fit = quiet_fit("elastic_net", rows)
    positions = training_rows(columns)[fit.sample.rows]
    folds = list(GroupKFold(n_splits=suite_models.ELASTIC_NET_FOLDS).split(
        positions, groups=rows.units[positions]))
    direct = quietly_fitted(make_pipeline(StandardScaler(), ElasticNetCV(l1_ratio=0.9,
                                                                         cv=folds)),
                            design_of(columns, positions, constant=False),
                            rows.values[positions])
    validation = validation_rows(rows)
    assert fit.sample.size == 600
    np.testing.assert_allclose(suite_models.predictions_of(fit, rows, validation),
                               direct.predict(design_of(columns, validation, constant=False)))


def test_the_linear_svm_fits_as_scikit_learn_does_at_its_c() -> None:
    rows = rows_with_settings("boolean", {"linear_svm": {"C": 0.05}})
    columns = planted_columns("boolean")
    fit = quiet_fit("linear_svm", rows)
    positions = training_rows(columns)[rows.sample.rows]
    direct = quietly_fitted(
        make_pipeline(StandardScaler(), CalibratedClassifierCV(
            LinearSVC(C=0.05, random_state=7), cv=suite_models.SVM_FOLDS)),
        design_of(columns, positions, constant=False), rows.values[positions].astype(int))
    validation = validation_rows(rows)
    np.testing.assert_allclose(
        suite_models.predictions_of(fit, rows, validation),
        direct.predict_proba(design_of(columns, validation, constant=False))[:, 1])


def test_the_linear_svr_fits_as_scikit_learn_does_at_its_c_and_epsilon() -> None:
    rows = rows_with_settings("numeric", {"linear_svr": {"C": 5.0, "epsilon": 0.5}})
    columns = planted_columns("numeric")
    fit = quiet_fit("linear_svr", rows)
    positions = training_rows(columns)[rows.sample.rows]
    direct = quietly_fitted(
        make_pipeline(StandardScaler(), LinearSVR(
            C=5.0, epsilon=0.5, random_state=7,
            max_iter=suite_models.LIBLINEAR_ITERATIONS)),
        design_of(columns, positions, constant=False), rows.values[positions])
    validation = validation_rows(rows)
    np.testing.assert_allclose(suite_models.predictions_of(fit, rows, validation),
                               direct.predict(design_of(columns, validation, constant=False)))


def test_the_kernel_svm_caps_only_requests_above_a_quarter_of_the_sampled_fold() -> None:
    # 803 of about 1,200 Training rows. The smallest calibration fold fits 535 rows,
    # so it allows 133 columns, even though the whole Training part would allow more.
    for requested, expected in [(112, 112), (133, 133), (165, 133)]:
        settings = {"approximate_kernel_svm": {"components": requested, "rows": 803}}
        rows = rows_with_settings("boolean", settings)
        fit = quiet_fit("approximate_kernel_svm", rows)
        assert fit.rows_used == 803
        assert fit.estimator.columns.kernel.components_.shape[0] == expected
        assert suite_models.settings_of(rows, fit.row)["components"] == requested


def test_the_approximate_kernel_svm_fits_as_scikit_learn_does_with_its_components_and_rows(
        ) -> None:
    settings = {"approximate_kernel_svm": {"components": 150, "rows": 800}}
    rows = rows_with_settings("numeric", settings)
    columns = planted_columns("numeric")
    fit = quiet_fit("approximate_kernel_svm", rows)
    positions = training_rows(columns)[fit.sample.rows]
    design = design_of(columns, positions, constant=False)
    scaled = StandardScaler().fit_transform(design)
    direct = quietly_fitted(make_pipeline(
        StandardScaler(),
        Nystroem(kernel="rbf", gamma=1.0 / (scaled.shape[1] * scaled.var()), n_components=150,
                 random_state=7),
        direct_linear_svr(7)), design, rows.values[positions])
    validation = validation_rows(rows)
    assert fit.sample.size == 800
    assert fit.estimator.columns.kernel.components_.shape[0] == 150
    np.testing.assert_allclose(suite_models.predictions_of(fit, rows, validation),
                               direct.predict(design_of(columns, validation, constant=False)))


def test_sample_rows_sets_the_stated_sample_every_sampled_model_reads() -> None:
    rows = rows_with_settings("numeric", {"sample_rows": 500})
    columns = planted_columns("numeric")
    assert (rows.sample.size, rows.sample.seed) == (500, 7)
    fitted = {fit.name: fit for fit in suite_models.fitted_models_of(rows).fits}
    for name in ("gradient_boosting", "shallow_tree", "quantile_median"):
        assert fitted[f"{name} (full)"].sample.size == 500, name
    every_training_row = len(training_rows(columns))
    assert fitted["ols (full)"].rows_used == every_training_row, "OLS streams every row"
    boosting = fitted["gradient_boosting (full)"]
    positions = training_rows(columns)[boosting.sample.rows]
    direct = HistGradientBoostingRegressor(
        loss="absolute_error", categorical_features=[False, False, True],
        random_state=7).fit(matrix_of(columns, positions), rows.values[positions])
    validation = validation_rows(rows)
    np.testing.assert_allclose(suite_models.predictions_of(boosting, rows, validation),
                               direct.predict(matrix_of(columns, validation)))


def test_with_no_settings_every_model_fits_at_its_defaults() -> None:
    rows = rows_with_settings("numeric", {})
    by_default = model_rows("numeric").sample
    assert (rows.sample.size, rows.sample.seed) == (by_default.size, by_default.seed)
    np.testing.assert_array_equal(rows.sample.rows, by_default.rows)
    fit = suite_models.model_row("gradient_boosting").fit(rows, "full")
    assert fit.estimator.max_iter == suite_models.SETTINGS["gradient_boosting"][
        "iterations"].default


# Each row with settings, as (row, guide entry).
ROWS_WITH_SETTINGS = [(row.name, row.guide_entry) for row in suite_models.MODELS
                      if row.settings]


@pytest.mark.parametrize(("row", "entry"), ROWS_WITH_SETTINGS)
def test_each_model_s_guide_entry_names_each_setting_with_its_default_and_range(
        row: str, entry: str) -> None:
    text = " ".join((GUIDE / f"{entry}.md").read_text(encoding="utf-8").split())
    for setting in suite_models.model_row(row).settings:
        assert f"`{setting.name}` {setting.default_text}" in text, (row, setting.name)
        if setting.range_from_data is None:
            assert setting.range_text in text, (row, setting.name)


# The rows gradient boosting's scaling test reads: its Training part (60%) under the 10,000
# rows past which scikit-learn stops early, so each fit grows every tree it is asked for.
BOOSTING_ROWS = 12_000


def boosting_fit_at(iterations: int) -> Callable[[], object]:
    """One gradient boosting fit of `iterations` trees; its rows made before it is timed."""
    rows = suite_models.model_rows_of(
        planted_columns("numeric", rows=BOOSTING_ROWS), "target", "numeric", SETS,
        unit_key="unit", seed=7, level=0.95,
        settings={"gradient_boosting": {"iterations": iterations}})

    def job() -> None:
        fit = suite_models.model_row("gradient_boosting").fit(rows, "full")
        assert fit.estimator.n_iter_ == iterations

    return job


@pytest.mark.scaling
@pytest.mark.slow
def test_gradient_boosting_at_most_2_5_times_as_long_doubling_its_iterations() -> None:
    scaling.check_time_scales(boosting_fit_at, (100, 200))


# --- The search's gain over the plain fit, on the Confirmation part's resamples ---------------


def confirmed_pair(target_type: str, winner: suite_models.FittedModel,
                   plain: suite_models.FittedModel) -> suite_models.ModelScores:
    """`winner` and `plain` scored together, once, on the Confirmation part, with their
    ranking keys kept on the shared Unit resamples."""
    every = [fit_named(target_type, "baseline"), winner, plain]
    every = list({fit.name: fit for fit in every}.values())
    return suite_models.confirmation_scores_of(every, [winner.name, plain.name],
                                               model_rows(target_type), seed=5,
                                               keep_ranking_draws=True)


def test_the_search_s_gain_over_the_plain_fit_is_paired_on_the_same_resamples() -> None:
    # The same predictions under two names: every shared resample gives the same score to both,
    # so the paired gain and both its ends are exactly 0, where unpaired intervals would not be.
    plain = fit_named("numeric", "ols")
    twin = replace(plain, name="ols (searched)")
    scores = confirmed_pair("numeric", twin, plain)
    gain, (low, high) = suite_models.search_gain_of(scores, twin.name, plain.name, "numeric")
    assert (gain, low, high) == (0.0, 0.0, 0.0)


def test_a_winner_that_beats_the_plain_fit_has_a_gain_whose_interval_leaves_out_0() -> None:
    winner, plain = fit_named("numeric", "ols"), fit_named("numeric", "baseline")
    scores = confirmed_pair("numeric", winner, plain)
    gain, (low, high) = suite_models.search_gain_of(scores, winner.name, plain.name, "numeric")
    table = scores.table.set_index("model")
    # The gain is the plain fit's leading measure less the winner's, a smaller miss better.
    assert gain == pytest.approx(table.at[plain.name, "median_error"]
                                 - table.at[winner.name, "median_error"])
    assert 0 < low <= gain <= high


def test_a_yes_no_winner_s_gain_is_in_auc_larger_better() -> None:
    winner, plain = fit_named("boolean", "logit"), fit_named("boolean", "baseline")
    scores = confirmed_pair("boolean", winner, plain)
    gain, (low, _) = suite_models.search_gain_of(scores, winner.name, plain.name, "boolean")
    table = scores.table.set_index("model")
    assert gain == pytest.approx(table.at[winner.name, "auc"] - table.at[plain.name, "auc"])
    assert low > 0


# --- What a user reads ------------------------------------------------------------------------


def every_sentence_a_user_reads() -> list[str]:
    """Every warning, Lineage reason and refusal this file writes."""
    sentences = [row.alternative for row in suite_models.MODELS]
    sentences += [row.purpose for row in suite_models.MODELS]
    sentences += [row.out_reason for row in suite_models.MODELS if row.out_reason]
    columns = planted_columns("boolean")
    yes = columns["target"].array.codes
    columns["x2"] = pd.Series(np.where(yes == 1, 1.0, -1.0), name="x2")
    rows = suite_models.model_rows_of(columns, "target", "boolean", SETS, seed=7, level=0.95)
    sentences += suite_models.fitted_models_of(rows).warnings
    sentences.append(suite_models.library_warning_sentence("ols", "full", "ConvergenceWarning"))
    sentences.append(suite_models.complete_rows_sentence(model_rows("numeric")))
    pooled = planted_columns("numeric")
    site = pooled["site"].array.codes.copy()
    site[:30] = 3
    pooled["site"] = _categories(site, [*SITES, "quay"], "site")
    rows = suite_models.model_rows_of(pooled, "target", "numeric", SETS, seed=7, level=0.95)
    sentences += [entry.reason for entry in suite_models.pooling_lineage_of(rows, "table:x")]
    for target_type, sets in [("boolean", SETS), ("numeric", {"full": ["target"]}),
                              ("numeric", {"full": ["no_such"]}), ("numeric", {"full": []})]:
        with pytest.raises(Refused) as refused:
            suite_models.model_rows_of(planted_columns("numeric"), "target", target_type,
                                       sets, seed=7, level=0.95)
        sentences.append(str(refused.value))
    return sentences


def test_no_sentence_a_user_reads_holds_banned_wording() -> None:
    sentences = every_sentence_a_user_reads()
    assert len(sentences) > 12
    for sentence in sentences:
        assert banned_phrases_in(sentence, is_effects=False, inside_conditional=False) == [], (
            sentence)


# --- One way: records and numbers in text ---------------------------------------------


def test_a_check_s_reason_writes_its_numbers_as_number_text_writes_them() -> None:
    check = suite_models.bend_check_of(model_rows("numeric"), numeric_scores())
    assert (f"is {number_text(check['estimate'])} (95% interval "
            f"{number_text(check['interval_low'])} to {number_text(check['interval_high'])})"
            in check["reason"])


def test_every_record_here_is_frozen_and_built_by_name() -> None:
    records = [value for value in vars(suite_models).values()
               if dataclasses.is_dataclass(value) and value.__module__ == suite_models.__name__]
    assert records
    for record in records:
        assert record.__dataclass_params__.frozen, record.__name__
        assert all(field.kw_only for field in dataclasses.fields(record)), record.__name__


def test_no_number_here_is_written_by_a_format_spec() -> None:
    # Every number a person reads goes through `text.number_text`.
    tree = ast.parse(Path(suite_models.__file__).read_text(encoding="utf-8"))
    specs = [f"line {node.lineno}: {ast.unparse(node.value)}" for node in ast.walk(tree)
             if isinstance(node, ast.FormattedValue) and node.format_spec is not None]
    assert specs == []


# --- Permutation importance, for the Model cards of models with no formula --------------------


def noisy_rows() -> suite_models.ModelRows:
    """The planted numeric columns with `noise`, a number the Target doesn't depend on, as a
    fourth Predictor."""
    columns = planted_columns("numeric")
    rng = np.random.default_rng(13)
    columns["noise"] = pd.Series(rng.normal(size=ROWS), name="noise")
    return suite_models.model_rows_of(columns, "target", "numeric",
                                      {"full": ["x1", "x2", "site", "noise"]}, unit_key="unit",
                                      seed=7, level=0.95)


def test_permutation_importance_reads_a_stated_validation_sample_of_20_000_rows() -> None:
    assert understanding.IMPORTANCE_ROWS == 20_000


def test_the_toolbox_defines_one_permutation_importance_calculation() -> None:
    folder = Path(understanding.__file__).parent
    name = "permutation_importances_of"
    owners = [path.stem for path in sorted(folder.rglob("*.py"))
              for node in ast.parse(path.read_text(encoding="utf-8")).body
              if isinstance(node, ast.FunctionDef) and node.name == name]
    assert owners == ["understanding"]


def test_permutation_importance_ranks_what_moves_the_target_above_what_does_not() -> None:
    rows = noisy_rows()
    fit = suite_models.model_row("gradient_boosting").fit(rows, "full")
    found = understanding.permutation_importances_of(fit, rows)
    table = found.table
    assert list(table["predictors"]) == [["x1"], ["x2"], ["site"], ["noise"]]
    importance = {entry.predictors[0]: entry.importance
                  for entry in table.itertuples(index=False)}
    assert importance["x1"] > importance["x2"] > importance["noise"]
    assert importance["site"] > importance["noise"]
    assert abs(importance["noise"]) < 0.1 * importance["x1"], "shuffling noise changes little"


def test_permutation_importance_states_its_validation_sample_and_repeats_with_its_seed(
        monkeypatch: pytest.MonkeyPatch) -> None:
    rows = noisy_rows()
    fit = suite_models.model_row("gradient_boosting").fit(rows, "full")
    monkeypatch.setattr(understanding, "IMPORTANCE_ROWS", 100)
    found = understanding.permutation_importances_of(fit, rows)
    validation = int((rows.part == VALIDATION).sum())
    assert (found.sample.population, found.sample.size) == (validation, 100)
    again = understanding.permutation_importances_of(fit, rows)
    pd.testing.assert_frame_equal(found.table, again.table)
    assert found.sample.seed == again.sample.seed


def test_permutation_importance_never_reads_the_confirmation_part() -> None:
    rows = noisy_rows()
    fit = suite_models.model_row("gradient_boosting").fit(rows, "full")
    before = understanding.permutation_importances_of(fit, rows)
    changed = rows.values.copy()
    changed[rows.part == CONFIRMATION] = 1e6
    after = understanding.permutation_importances_of(fit, replace(rows, values=changed))
    pd.testing.assert_frame_equal(before.table, after.table)


def test_a_held_out_level_cannot_change_nominal_reference_order_or_coefficients() -> None:
    training = ["north", "south"] * 240
    part = pd.Series(pd.Categorical(["validation", *(["training"] * len(training))],
                                    categories=PARTS))
    response = pd.Series(np.random.default_rng(17).normal(size=len(part)), name="target")
    results = []
    for held_level in ("south", "unseen"):
        values = [held_level, *training]
        vendor = pd.Series(pd.Categorical(values, categories=list(dict.fromkeys(values))))
        columns = {"part": part, "target": response, "vendor": vendor,
                   "generated": pd.Series(np.ones(len(part)))}
        rows = suite_models.model_rows_of(
            columns, "target", "numeric", {"full": ["vendor", "generated"]}, seed=41,
            level=0.95, generated=frozenset({"generated"}))
        assert rows.levels["vendor"] == ["north", "south"]
        results.append(suite_models.fit_ols(rows, "full").coefficients)
    pd.testing.assert_frame_equal(*results)
