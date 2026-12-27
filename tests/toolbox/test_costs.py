"""Each method's stated cost: the costs section of `eda_helper/rules.json`, and its one
evaluator, `eda_helper/costs.py`.

A stated cost is data both the Toolbox's Python and the Dashboard's script fill in: each
method's big O as text, and its time and memory as lists of terms, each a coefficient and the
powers of the run's sizes. These tests fill the costs in at the sizes of a run 1,000,000 rows
by 40 columns (one number Target, 39 Predictors, about 40 design terms, the Split's default
shares) and check each gives the count its formula gives; check every model row and every
Workflow step has a cost; check the data's shape; and check the sizes the code fixes are the
code's own numbers."""

from __future__ import annotations

import datetime
import math
import re
import time
from pathlib import Path
from typing import NamedTuple

import pandas as pd
import pytest

from eda_helper import (
    bayesian_network,
    capability,
    costs,
    drift,
    forecasting,
    graphical_models,
    halving,
    interactions,
    intervals,
    locations,
    outliers,
    period_search,
    period_tests,
    reduction,
    rules,
    run_file,
    run_plan,
    run_summary,
    screens,
    search,
    segments,
    split,
    steps_describe,
    streamed_fits,
    suite_distributions,
    suite_models,
    suite_tests,
    survival,
    text_features,
    understanding,
    workflows,
)
from eda_helper.records import StepInputs
from scaling import FLAT_PEAK_GROWTH, GROWTH_LIMIT, ROWS
from test_run_plan import write_clean_dataset

COSTS = rules.RULES["costs"]
# Every model row's name.
MODEL_NAMES = {row.name for row in suite_models.MODELS}

# A run 1,000,000 rows by 40 columns: one number Target, 39 Predictors, 40 design terms, and
# the default shares of 0.6, 0.2 and 0.2.
AT_A_MILLION_ROWS = {"n": 1_000_000, "n_tv": 800_000, "n_tr": 600_000, "n_v": 200_000,
                     "n_c": 200_000, "p": 39, "q": 40, "K": 1}


def calls_of(workflow: str, step: str) -> dict[str, dict[str, int]]:
    """Each method a Workflow's step calls in the stated costs, with the powers of its calls."""
    return {entry["method"]: entry["powers"] for entry in COSTS["steps"][workflow][step]}


def log2_of(value: float) -> float:
    """The log the costs count, base 2 and at least 1."""
    return max(1.0, math.log2(value))


# --- Each cost, filled in, gives the count its formula gives -------------------------------

def test_streamed_ols_counts_two_passes_of_rows_by_terms_squared_and_terms_cubed() -> None:
    cost = costs.method_cost_of("ols", AT_A_MILLION_ROWS)
    assert cost.operations == 2 * 600_000 * 40**2 + 40**3
    assert cost.memory_bytes == 8 * 1_000_000 + 8 * 40**2 + 8 * 1_000_000


def test_a_glm_counts_each_pass_up_to_its_most_and_one_more() -> None:
    cost = costs.method_cost_of("logit", AT_A_MILLION_ROWS)
    assert cost.operations == (100 + 1) * 600_000 * 40**2 + 40**3


def test_a_sampled_fit_reads_at_most_the_sample_s_rows() -> None:
    cost = costs.method_cost_of("lda", AT_A_MILLION_ROWS)
    assert cost.operations == 200_000 * 40**2
    small = costs.method_cost_of("lda", {**AT_A_MILLION_ROWS, "n_tr": 1_000})
    assert small.operations == 1_000 * 40**2


@pytest.mark.parametrize("name", ["quantile_median", "quantile_p90"])
@pytest.mark.parametrize(("training", "settings", "sample"), [
    (600_000, {}, 50_000),
    (600_000, {"sample_rows": 400_000}, 50_000),
    (600_000, {"sample_rows": 25_000}, 25_000),
    (10_000, {}, 10_000),
])
def test_quantile_cost_uses_the_capped_training_sample(
        name: str, training: int, settings: dict[str, object], sample: int) -> None:
    sizes = {**AT_A_MILLION_ROWS, "n_tr": training, "q": 4, "quantile_iterations": 3}
    cost = costs.model_cost_of(name, sizes, settings)
    assert cost.operations == 4 * sample * 4**2 + 3 * 4**3
    assert cost.memory_bytes == 24 * sample * 4


def test_gradient_boosting_is_binning_and_each_tree_s_splits() -> None:
    cost = costs.method_cost_of("gradient_boosting", AT_A_MILLION_ROWS)
    assert cost.operations == 8 * 200_000 * 39 + 100 * 39 * 200_000 * 5


def test_the_shallow_tree_counts_the_log_of_its_rows() -> None:
    cost = costs.method_cost_of("shallow_tree", AT_A_MILLION_ROWS)
    assert cost.operations == pytest.approx(3 * 39 * 200_000 * math.log2(200_000))


def test_the_validation_scores_resample_every_validation_row() -> None:
    cost = costs.method_cost_of("validation_scores", AT_A_MILLION_ROWS)
    expected = 6 * 2_000 * 200_000 + 200_000 * math.log2(200_000)
    assert cost.operations == pytest.approx(expected)
    assert 2.4e9 < cost.operations < 2.5e9


def test_kruskal_wallis_s_bootstrap_reuses_the_value_order() -> None:
    cost = costs.method_cost_of("many_group_tests", {**AT_A_MILLION_ROWS, "k": 3})
    expected = 3 * 600_000 * math.log2(600_000) + 3 * 2_000 * 600_000 + 2 * 3**2
    assert cost.operations == pytest.approx(expected)
    assert cost.memory_bytes == 96 * 600_000 + 8 * 2_000


def test_describe_association_intervals_count_selected_pairs_on_the_sample() -> None:
    sizes = {**AT_A_MILLION_ROWS, "k": 12, "interval_pairs": 7}
    result = costs.step_cost_of("describe", "associations", sizes)
    pairs = 39**2
    n, sample, bootstraps = 600_000, 200_000, 2_000
    work = pairs * (n * math.log2(n) + 12**2 + math.log2(pairs))
    work += 7 * (sample * math.log2(sample) + bootstraps * (sample + 12**2))
    assert result.operations == pytest.approx(work)
    assert result.sizes["m_a"] == sample
    assert result.sizes["interval_pairs"] == 7


def test_log_ols_keeps_every_training_row_s_residual() -> None:
    ols = costs.method_cost_of("ols", AT_A_MILLION_ROWS)
    log_ols = costs.method_cost_of("log_ols", AT_A_MILLION_ROWS)
    assert log_ols.memory_bytes - ols.memory_bytes == 8 * 600_000


def test_the_day_grain_period_search_holds_seven_tables_of_days_squared() -> None:
    cost = costs.method_cost_of("period_search", {"W": 3_650, "years": 10})
    assert cost.memory_bytes == 56 * 3_650**2
    assert 7e8 < cost.memory_bytes < 8e8
    assert cost.operations == 8 * 3_650**2 + 3_650**2 + 2_809 * 10 * 8


def test_a_segment_table_pays_for_its_rows_and_for_each_segment() -> None:
    sizes = {**AT_A_MILLION_ROWS, "segment_rows": 8 * 200_000, "S": 1_850}
    cost = costs.method_cost_of("segment_tables", sizes)
    assert cost.operations == 5 * 2_000 * 8 * 200_000 + 5 * 2_000 * 1_850


def test_fast_screens_every_pair_on_the_capped_training_sample() -> None:
    sizes = {**AT_A_MILLION_ROWS, "interaction_pairs": 741}
    screened = costs.method_cost_of("interaction_screen", sizes)
    small = costs.method_cost_of("interaction_screen", sizes | {"n_tr": 1_000})
    assert screened.operations == 148_200_000  # 200,000 rows × 39 choose 2
    assert small.operations == 741_000


def test_isolation_forest_scores_with_100_trees_of_depth_eight() -> None:
    cost = costs.method_cost_of("isolation_forest", AT_A_MILLION_ROWS)
    assert cost.operations == 480_000_000  # 600,000 Training rows × 100 × log₂(256)


def test_one_robust_covariance_step_is_sample_rows_by_predictors_squared() -> None:
    cost = costs.method_cost_of("min_cov_det", AT_A_MILLION_ROWS)
    assert cost.operations == 304_200_000  # 200,000 × 39²


def test_population_stability_index_counts_one_pass_per_column() -> None:
    cost = costs.method_cost_of("population_stability_index", AT_A_MILLION_ROWS)
    assert cost.operations == 39_000_000


def test_permutation_importance_counts_five_sampled_predictions_per_predictor() -> None:
    cost = costs.method_cost_of("permutation_importance",
                                AT_A_MILLION_ROWS | {"prediction_operations": 40})
    assert cost.operations == 156_000_000  # 39 × 5 × 20,000 × 40 design terms


def test_model_curve_counts_twenty_predictions_of_its_two_thousand_rows() -> None:
    cost = costs.method_cost_of("model_curve",
                                AT_A_MILLION_ROWS | {"prediction_operations": 40})
    assert cost.operations == 1_600_000  # 20 × 2,000 × 40 design terms
    assert cost.memory_bytes >= 8_160  # 20 mean predictions and 50 lines of 20 points


@pytest.mark.parametrize("name", ["permutation_importance", "model_curve"])
def test_prediction_work_is_given_by_the_fitted_model(name: str) -> None:
    with pytest.raises(ValueError, match='"prediction_operations"'):
        costs.method_cost_of(name, AT_A_MILLION_ROWS)
    linear = costs.method_cost_of(name, AT_A_MILLION_ROWS | {"prediction_operations": 40})
    nonlinear = costs.method_cost_of(name, AT_A_MILLION_ROWS | {"prediction_operations": 600})
    assert nonlinear.operations == 15 * linear.operations


def test_conformal_end_quantiles_count_two_fits_on_the_quantile_sample() -> None:
    one = costs.method_cost_of("quantile_median", AT_A_MILLION_ROWS)
    ends = costs.method_cost_of("conformal_end_quantile_fits", AT_A_MILLION_ROWS)
    assert ends.operations == 2 * one.operations
    assert ends.sizes["m_q"] == 50_000


def test_the_plan_shows_projected_work_separately_from_observed_empty_steps(
        tmp_path: Path) -> None:
    plan = run_plan._estimate_artifact(
        AT_A_MILLION_ROWS, tmp_path, "explore", {})[0].data.set_index("step")
    assert plan.at["unusual_rows_and_drift", "operations"] == 0
    assert "isolation forest" in plan.at["unusual_rows_and_drift", "projected_work"]
    assert "480 million operations per fit" in plan.at[
        "unusual_rows_and_drift", "projected_work"]
    models = plan.at["models", "projected_work"]
    assert "five extra fits per applicable model" in models
    assert "gradient boosting" in models and "explanatory model" in models
    assert "fit work depends" in models


def test_bin_selection_counts_active_candidates_and_their_actual_model_work() -> None:
    linear = costs.method_cost_of("ols", AT_A_MILLION_ROWS)
    binned = costs.method_cost_of("ols", AT_A_MILLION_ROWS | {"q": 43})
    sizes = AT_A_MILLION_ROWS | {
        "quantile_bin_candidates": 3,
        "quantile_bin_fit_operations": linear.operations + binned.operations + 200_000 * 83,
        "quantile_bin_fit_peak_bytes": max(linear.memory_bytes, binned.memory_bytes),
    }
    trial = costs.method_cost_of("quantile_bin_selection", sizes)
    added_candidate = costs.method_cost_of(
        "quantile_bin_selection", sizes | {"quantile_bin_candidates": 4})
    assert trial.operations == pytest.approx(
        3 * 600_000 * math.log2(600_000) + sizes["quantile_bin_fit_operations"])
    assert added_candidate.operations - trial.operations == pytest.approx(
        600_000 * math.log2(600_000))


def test_target_encoding_counts_observed_unit_level_pairs() -> None:
    sizes = AT_A_MILLION_ROWS | {
        "target_encoding_training_rows": 590_000, "target_encoding_levels": 30,
        "target_encoding_units": 100_000, "target_encoding_unit_level_pairs": 200_000,
    }
    encoding = costs.method_cost_of("target_encoding", sizes)
    assert encoding.operations == 1_590_000
    assert encoding.memory_bytes == 8 * 1_000_000 + 16 * (30 + 100_000 + 200_000)


def test_adversarial_importance_uses_the_prediction_cap_for_boosting() -> None:
    sizes = AT_A_MILLION_ROWS | {"boosting_iterations": 80, "boosting_depth": 4}
    importance = costs.method_cost_of("adversarial_permutation_importance", sizes)
    assert importance.operations == 39 * 5 * 20_000 * 80 * 4
    assert importance.sizes["m_adversarial_importance"] == 20_000


def test_a_learning_curve_pays_for_five_candidate_fits_and_five_validation_scores() -> None:
    sizes = AT_A_MILLION_ROWS | worked_sample_fits(AT_A_MILLION_ROWS)
    curve = costs.method_cost_of("learning_curve", sizes | {"prediction_operations": 40})
    score = costs.method_cost_of("validation_scores", AT_A_MILLION_ROWS)
    assert curve.operations == pytest.approx(
        387_500 * 40 + sizes["learning_fit_operations"]
        + 5 * (200_000 * 40 + score.operations))


def test_bayesian_network_adds_the_stated_costs_of_its_nodes() -> None:
    parent = costs.method_cost_of("ols", AT_A_MILLION_ROWS | {"q": 4})
    child = costs.method_cost_of("logit", AT_A_MILLION_ROWS | {"q": 7})
    network = costs.method_cost_of("bayesian_network", AT_A_MILLION_ROWS | {
        "node_operations": parent.operations + child.operations,
        "node_memory_bytes": parent.memory_bytes + child.memory_bytes,
    })
    assert network.operations == 2_988_600_407
    assert network.memory_bytes == 32_000_520


@pytest.mark.parametrize(("stand_in", "extra_work"), [
    ("search_stage_ols", 80_000_000),  # 2 QR passes of 25,000 extra rows by 40² terms
    ("search_stage_gradient_boosting", 592_800_000),  # (8 + 100 × 6) × 25,000 × 39
])
def test_a_stage_spends_at_most_50_000_training_rows_on_each_stand_in(
        stand_in: str, extra_work: int) -> None:
    capped = costs.method_cost_of(stand_in, AT_A_MILLION_ROWS)
    at_cap = costs.method_cost_of(stand_in, AT_A_MILLION_ROWS | {"n_tr": 50_000})
    smaller = costs.method_cost_of(stand_in, AT_A_MILLION_ROWS | {"n_tr": 25_000})
    assert capped.operations == at_cap.operations
    assert capped.operations - smaller.operations == pytest.approx(extra_work)


def test_a_cost_names_the_sizes_it_read_filled_in() -> None:
    cost = costs.method_cost_of("lda", AT_A_MILLION_ROWS)
    assert cost.sizes == {"m": 200_000, "q": 40}


def test_an_out_model_costs_nothing() -> None:
    cost = costs.method_cost_of("kernel_svm", {})
    assert (cost.operations, cost.memory_bytes, cost.sizes) == (0, 0, {})


# --- The evaluator --------------------------------------------------------------------------

def test_a_size_given_is_read_before_its_default() -> None:
    fewer = costs.method_cost_of("validation_scores", {**AT_A_MILLION_ROWS, "B": 5_000})
    assert fewer.operations == pytest.approx(6 * 5_000 * 200_000 + 200_000 * math.log2(200_000))


def test_a_size_given_is_read_before_the_rule_that_works_it_out() -> None:
    cost = costs.method_cost_of("lda", {**AT_A_MILLION_ROWS, "m": 10})
    assert cost.operations == 10 * 40**2


def test_a_log_of_a_size_under_two_counts_one() -> None:
    cost = costs.method_cost_of("number_pair_tests", {"n_selected": 1})
    assert cost.operations == 1 + 1


def test_a_size_the_cost_needs_and_isn_t_given_is_a_value_error() -> None:
    with pytest.raises(ValueError, match='"q"'):
        costs.method_cost_of("ols", {"n": 10, "n_tr": 10})


def test_a_size_worked_out_from_others_names_them_when_one_isn_t_given() -> None:
    with pytest.raises(ValueError, match='"m", or each size it is worked out from: n_tr'):
        costs.method_cost_of("lda", {"q": 40})


def test_a_size_the_costs_don_t_know_is_a_value_error() -> None:
    with pytest.raises(ValueError, match='"rows"'):
        costs.method_cost_of("ols", {**AT_A_MILLION_ROWS, "rows": 10})


def test_a_method_or_step_the_costs_don_t_hold_is_a_value_error() -> None:
    with pytest.raises(ValueError, match='"lasso"'):
        costs.method_cost_of("lasso", AT_A_MILLION_ROWS)
    with pytest.raises(ValueError, match='"fitting"'):
        costs.step_cost_of("explore", "fitting", AT_A_MILLION_ROWS)
    with pytest.raises(ValueError, match='"lasso"'):
        costs.big_o_of("lasso")


def test_the_big_o_is_the_method_s_text() -> None:
    assert costs.big_o_of("baseline") == "O(n_tr)"


def test_a_step_counts_each_method_by_its_calls_and_holds_the_largest_memory() -> None:
    sizes = {**AT_A_MILLION_ROWS, "targets": 1}
    step = costs.step_cost_of("explore", "collinearity_and_pruning", sizes)
    methods = [costs.method_cost_of(name, sizes)
               for name in ("vif", "condition_indices", "vif_pruning")]
    assert step.operations == sum(cost.operations for cost in methods)
    assert step.memory_bytes == max(cost.memory_bytes for cost in methods)


def test_a_step_counts_a_method_once_for_each_call() -> None:
    one = costs.step_cost_of("explore", "models", {**AT_A_MILLION_ROWS, "targets": 1,
                                                    "ols_fits": 1})
    two = costs.step_cost_of("explore", "models", {**AT_A_MILLION_ROWS, "targets": 1,
                                                    "ols_fits": 2})
    per_fit = [costs.method_cost_of(name, AT_A_MILLION_ROWS).operations
               for name in ("ols", "predictions", "validation_scores")]
    assert two.operations - one.operations == pytest.approx(sum(per_fit))


def test_a_model_the_run_doesn_t_fit_adds_nothing_to_the_models_step() -> None:
    sizes = {**AT_A_MILLION_ROWS, "targets": 1}
    step = costs.step_cost_of("explore", "models", sizes)
    checks = costs.method_cost_of("model_checks", sizes)
    assert step.operations == checks.operations


# --- Every model row and every step has a cost ----------------------------------------------

@pytest.mark.parametrize("name", sorted(MODEL_NAMES))
def test_every_model_row_has_a_cost(name: str) -> None:
    assert name in COSTS["methods"], f"the model {name} has no stated cost in rules.json"


V03_METHODS = (
    "interaction_screen", "tree_pairs", "rulefit", "interaction_test",
    "iamb", "graphical_lasso", "bayesian_network", "what_if",
    "isolation_forest", "min_cov_det", "population_stability_index",
    "adversarial_validation", "adversarial_permutation_importance",
    "permutation_importance", "model_curve", "learning_curve",
    "conformal_quantiles", "conformal_sets", "conformal_coverage",
    "conformal_end_quantile_fits",
    "cost_threshold", "cost_confirmation",
    "date_parts", "days_between", "holidays", "missing_indicator", "missing_level",
    "clipping", "quantile_bins", "quantile_bin_selection", "splines", "one_hot",
    "frequency_encoding",
    "target_encoding", "ordered_codes", "threshold_indicators", "length", "prefix",
    "group_mean", "group_deviation", "group_rank", "group_count", "lag", "rolling_window",
    "class_weights", "rare_class_sample", "random_oversampling", "smote", "smote_nc",
    "platt_sigmoid", "cluster_means", "pca", "famd", "pls", "lda_projection",
    "iterative_imputation",
    "search_stage_ols", "search_stage_logit", "search_stage_multinomial_logit",
    "search_stage_ordered_logit", "search_stage_poisson", "search_stage_gradient_boosting",
    "halving_rung_1", "halving_rung_2", "halving_rung_3",
)


@pytest.mark.parametrize("name", V03_METHODS)
def test_each_v03_method_counts_its_stated_terms_at_the_worked_size(name: str) -> None:
    assert costs.big_o_of(name).startswith("O(")
    method = costs._method_of(name)
    assert method["time"], name
    assert method["memory"], name
    assert method["source"].strip(), name
    stated = costs.method_cost_of(name, worked_sizes())
    assert stated.operations > 0
    assert stated.memory_bytes > 0
    assert stated.operations == pytest.approx(worked_total(method["time"], stated.sizes))
    assert stated.memory_bytes == pytest.approx(worked_total(method["memory"], stated.sizes))


def worked_sizes() -> dict[str, float]:
    """One number Target, a mix of countable features, and explicit nested model work."""
    sizes = AT_A_MILLION_ROWS | {
        "c": 40, "p_m": 24, "u": 100_000, "k": 30, "feature_columns": 8,
        "group_levels": 12, "feature_folds": 5, "holiday_dates": 80,
        "interaction_pairs": math.comb(39, 2), "tree_split_ancestor_visits": 2_500,
        "tree_pair_slots": 420, "rulefit_rules": 150, "rulefit_sweeps": 25,
        "iamb_checks": 220, "iamb_validation_members": 6,
        "graphical_lasso_penalties": 16, "graphical_lasso_iterations": 30,
        "what_if_live_columns": 7, "what_if_draw_operations": 60,
        "prediction_operations": 40, "interaction_predict_operations": 41,
        "conformal_grouping_passes": 2, "conformal_quantile_slots": 13,
        "conformal_coverage_rows": 400_000, "cost_threshold_candidates": 101,
        "target_encoding_training_rows": 590_000, "target_encoding_levels": 30,
        "target_encoding_units": 100_000, "target_encoding_unit_level_pairs": 200_000,
        "text_characters": 14_000_000, "augmented_rows": 30_000, "smote_neighbours": 5,
        "platt_iterations": 40, "projection_components": 12, "projection_iterations": 40,
        "imputation_rounds": 5, "imputation_columns": 8, "imputation_regression_iterations": 20,
        "quantile_bin_candidates": 3,
    }
    interaction = costs.method_cost_of("ols", sizes | {"q": 41})
    sizes |= {"interaction_fit_operations": interaction.operations,
              "interaction_fit_peak_bytes": interaction.memory_bytes}
    nodes = [costs.method_cost_of("ols", sizes | {"q": 4}),
             costs.method_cost_of("logit", sizes | {"q": 7, "K": 2})]
    sizes |= {"node_operations": sum(node.operations for node in nodes),
              "node_memory_bytes": sum(node.memory_bytes for node in nodes)}
    bin_fits = [costs.method_cost_of("ols", sizes | {"q": terms}) for terms in (40, 43, 46)]
    sizes |= {"quantile_bin_fit_operations": (sum(fit.operations for fit in bin_fits)
                                              + 200_000 * (40 + 43 + 46)),
              "quantile_bin_fit_peak_bytes": max(fit.memory_bytes for fit in bin_fits)}
    return sizes | worked_sample_fits(sizes)


def worked_sample_fits(sizes: dict[str, float]) -> dict[str, float]:
    """Fill the five learning-curve fits and the three halving rungs with OLS work."""
    caps = COSTS["sizes"]
    learning_fits = [costs.method_cost_of("ols", sizes | {
        "n_tr": caps[f"learning_curve_{number}_rows"]["default"]}) for number in range(1, 6)]
    work = {"learning_fit_operations": sum(fit.operations for fit in learning_fits),
            "learning_fit_peak_bytes": max(fit.memory_bytes for fit in learning_fits)}
    for number in range(1, 4):
        rows = caps[f"halving_rung_{number}_rows"]["default"]
        fit = costs.method_cost_of("ols", sizes | {"n_tr": rows})
        work |= {f"halving_fit_{number}_operations": fit.operations,
                 f"halving_fit_{number}_peak_bytes": fit.memory_bytes}
    return work


def worked_total(terms: list[dict[str, object]], sizes: dict[str, float]) -> float:
    """Fill in a printed sum of terms using the reported sizes from the worked example."""
    return math.fsum(
        term["coefficient"] * math.prod(pow(sizes[name], power)
                                        for name, power in term["powers"].items())
        * (log2_of(sizes[term["log"]]) if "log" in term else 1)
        for term in terms
    )


WORKFLOW_STEPS = [(workflow.name, step.function.__name__)
                  for workflow in workflows.BUILT_WORKFLOWS.values() for step in workflow.steps]


@pytest.mark.parametrize(("workflow", "step"), WORKFLOW_STEPS)
def test_every_workflow_step_has_a_cost(workflow: str, step: str) -> None:
    assert COSTS["steps"].get(workflow, {}).get(step), (
        f"{workflow}'s step {step} has no stated cost in rules.json")


def test_every_step_with_a_cost_is_a_workflow_s_step() -> None:
    held = [(workflow, step) for workflow, steps in COSTS["steps"].items() for step in steps]
    assert sorted(held) == sorted(WORKFLOW_STEPS)


@pytest.mark.parametrize(("workflow", "step", "methods"), [
    ("explore", "unusual_rows_and_drift",
     {"isolation_forest", "min_cov_det", "population_stability_index",
      "adversarial_validation"}),
    ("describe", "unusual_rows_and_drift",
     {"isolation_forest", "min_cov_det", "population_stability_index",
      "adversarial_validation", "graphical_lasso"}),
    ("explore", "models",
     {"interaction_screen", "tree_pairs", "rulefit", "interaction_test", "iamb",
      "graphical_lasso", "bayesian_network", "permutation_importance",
      "model_curve", "learning_curve", "conformal_quantiles", "cost_threshold",
      "search_stage_ols", "search_stage_logit", "search_stage_multinomial_logit",
      "search_stage_ordered_logit", "search_stage_poisson", "search_stage_gradient_boosting",
      "halving_rung_1", "halving_rung_2", "halving_rung_3"}),
    ("explore", "confirmation",
     {"confirmation_scores", "conformal_coverage", "cost_confirmation"}),
    ("effects", "node_effects", {"bayesian_network", "what_if"}),
])
def test_v03_steps_price_their_new_work(workflow: str, step: str, methods: set[str]) -> None:
    called = set(calls_of(workflow, step))
    assert methods <= called
    assert "empty_step" not in called


# --- Each 0.4 method's stated cost grows as its scaling test measures ------------------------

# Each 0.4 method, by the Workflow that runs it. A method of a Workflow not yet built may wait
# for its steps; once the Workflow is built, a step reads it.
V04_METHODS = {
    "capability_week_resampling": "explore",
    "mcb": "explore",
    "kaplan_meier": "explore",
    "harrell_c": "explore",
    "bag_of_words": "explore",
    "tfidf": "explore",
    "top_terms": "explore",
    "nearest_site": "explore",
    "location_clusters": "explore",
    "weekly_series": "forecast",
    "rolling_origins_seasonal_naive": "forecast",
    "rolling_origins_ets": "forecast",
    "rolling_origins_arima": "forecast",
    "rolling_origins_stl": "forecast",
    "experiment_fits": "experiment",
    "experiment_balance": "experiment",
}

# A run at the scaling tests' first size: 250,000 rows in the Split's default shares, ten
# columns, a number Target, 52 weeks, and one of each count the 0.4 methods read. A 0.4 cost
# reads only these sizes and those with a default or a rule to work them out.
AT_THE_SCALING_ROWS = {
    "n": ROWS[0], "n_tv": 200_000, "n_tr": 150_000, "n_v": 50_000, "n_c": 50_000,
    "c": 10, "p": 9, "q": 10, "K": 1, "k": 8, "W": 52, "spread_periods": 50,
    "sites": 1_000, "forecast_series": 2, "forecast_weeks": 156, "balance_columns": 4,
}
ROW_SIZES = {name: AT_THE_SCALING_ROWS[name] for name in ("n", "n_tv", "n_tr", "n_v", "n_c")}

class ScalingTest(NamedTuple):
    """A scaling test of a 0.4 method: the sizes it doubles, from where they start, and
    whether it holds the peak flat as they double."""

    method: str
    start: dict[str, int]
    peak_flat: bool


V04_GROWTH = [
    ScalingTest("capability_week_resampling", ROW_SIZES, peak_flat=False),
    ScalingTest("capability_week_resampling", {"W": 52}, peak_flat=True),
    ScalingTest("mcb", ROW_SIZES, peak_flat=False),
    ScalingTest("mcb", {"k": 500}, peak_flat=True),
    ScalingTest("mcb", {"spread_periods": 500}, peak_flat=True),
    ScalingTest("kaplan_meier", ROW_SIZES, peak_flat=False),
    ScalingTest("kaplan_meier", {"k": 4}, peak_flat=True),
    ScalingTest("harrell_c", ROW_SIZES, peak_flat=False),
    ScalingTest("bag_of_words", ROW_SIZES, peak_flat=True),
    ScalingTest("bag_of_words", {"text_terms": 50}, peak_flat=True),
    ScalingTest("top_terms", ROW_SIZES, peak_flat=False),
    ScalingTest("nearest_site", ROW_SIZES, peak_flat=False),
    ScalingTest("nearest_site", {"sites": 1_000}, peak_flat=True),
    ScalingTest("weekly_series", ROW_SIZES, peak_flat=True),
    *[ScalingTest(f"rolling_origins_{method}", {"forecast_series": 2}, peak_flat=True)
      for method in ("seasonal_naive", "ets", "arima", "stl")],
    ScalingTest("experiment_fits", ROW_SIZES, peak_flat=False),
    ScalingTest("experiment_balance", {"balance_columns": 4}, peak_flat=True),
]


def growth_test_id(test: ScalingTest) -> str:
    """The method and the sizes its scaling test doubles, as `mcb-k`."""
    return "-".join([test.method, *test.start])


@pytest.mark.parametrize("name", list(V04_METHODS))
def test_each_v04_method_counts_its_stated_terms(name: str) -> None:
    assert name in COSTS["methods"], f"the 0.4 method {name} has no stated cost in rules.json"
    assert costs.big_o_of(name).startswith("O(")
    method = costs._method_of(name)
    assert method["time"] and method["memory"] and method["source"].strip(), name
    stated = costs.method_cost_of(name, AT_THE_SCALING_ROWS)
    assert stated.operations > 0
    assert stated.memory_bytes > 0
    assert stated.operations == pytest.approx(worked_total(method["time"], stated.sizes))
    assert stated.memory_bytes == pytest.approx(worked_total(method["memory"], stated.sizes))


@pytest.mark.parametrize(("name", "start", "peak_flat"), V04_GROWTH,
                         ids=[growth_test_id(test) for test in V04_GROWTH])
def test_each_v04_cost_grows_as_its_scaling_test_measures(name: str, start: dict[str, int],
                                                          peak_flat: bool) -> None:
    """Doubling what the method's scaling test doubles grows the stated operations, by at most
    the scaling tests' bound; where the test holds the peak flat, the stated memory stays flat
    by the same rule."""
    before = costs.method_cost_of(name, AT_THE_SCALING_ROWS | start)
    after = costs.method_cost_of(
        name, AT_THE_SCALING_ROWS | {size: 2 * value for size, value in start.items()})
    growth = after.operations / before.operations
    assert 1 < growth <= GROWTH_LIMIT, f"{name}'s stated time grows {growth:.2f} times"
    if peak_flat:
        assert after.memory_bytes <= FLAT_PEAK_GROWTH * before.memory_bytes, (
            f"{name}'s stated memory grows "
            f"{after.memory_bytes / before.memory_bytes:.2f} times")


def test_harrell_s_c_counts_its_sort_of_every_validation_row() -> None:
    """Harrell's C is written by ranks, O(n log n): a term of rows times their log, and no
    term of rows squared, as a count of every pair would be."""
    terms = costs._method_of("harrell_c")["time"]
    assert any(term.get("log") in ROW_SIZES and set(term["powers"]) & set(ROW_SIZES)
               for term in terms)
    assert all(power < 2 for term in terms for size, power in term["powers"].items()
               if size in ROW_SIZES)


def test_confirmation_scores_by_harrell_s_c() -> None:
    assert "harrell_c" in calls_of("explore", "confirmation")


@pytest.mark.parametrize("workflow", ["explore", "describe"])
def test_unusual_rows_has_a_work_projection_and_an_empty_stub_records_zero(
        workflow: str, tmp_path: Path) -> None:
    name = "unusual_rows_and_drift"
    (step,) = [entry for entry in workflows.WORKFLOWS[workflow].steps
               if entry.function.__name__ == name]
    # A starting Run file names no Target, so explore's step reads no Clean dataset.
    inputs = StepInputs(run_file=run_file.starting_run_file("explore"))
    if workflow == "describe":
        # A valid Split with only identifiers leaves no Predictors to analyze.
        clean = write_clean_dataset(tmp_path, pd.DataFrame({"unit_id": ["a", "b"]}),
                                    {"unit_id": {"type": "identifier"}}, unit_key=None)
        content = run_file.starting_run_file("describe")
        content["inputs"]["clean_datasets"] = [clean.name]
        inputs = StepInputs(study_folder=tmp_path, run_file=content)
    start = datetime.datetime.now(datetime.UTC)
    tick = time.perf_counter()
    result = step.function(inputs)
    elapsed = time.perf_counter() - tick
    row = run_summary.run_summary_row_of(
        workflow=workflow, step=name, piece="", sitting=1, start=start,
        seconds=elapsed, memory_peak_mib=0, sizes=AT_A_MILLION_ROWS | result.sizes,
    )
    assert row.operations == 0
    assert row.seconds == elapsed
    assert row.big_o == "no method calls recorded"
    # Project only the isolation forest, with one call at the worked Training size.
    forest = [entry for entry in COSTS["steps"][workflow][name]
              if entry["method"] == "isolation_forest"]
    assert len(forest) == 1, f"{workflow}'s step should price the isolation forest"
    calls = dict.fromkeys(forest[0]["powers"], 1)
    estimate = costs.step_cost_of(workflow, name, AT_A_MILLION_ROWS | calls)
    assert estimate.operations == 480_000_000
    assert estimate.memory_bytes == costs.method_cost_of(
        "isolation_forest", AT_A_MILLION_ROWS).memory_bytes > 0


def test_every_step_fitting_models_names_a_size_for_each_model_it_fits() -> None:
    """A model fit in a step is called once for each time the run fits it, a size of its own
    the run fills in (0 when the run doesn't fit it)."""
    for workflow, steps in COSTS["steps"].items():
        for step, calls in steps.items():
            for called in calls:
                key = workflow, step, called["method"]
                if key == ("explore", "models", "bayesian_network"):
                    # Explore's node_operations already includes the work over all Targets.
                    assert called["powers"] == {}
                    continue
                if called["method"] in MODEL_NAMES:
                    assert called["powers"] == {f"{called['method']}_fits": 1}, (workflow, step)


# --- The data's shape -----------------------------------------------------------------------

def every_term() -> list[tuple[str, dict[str, object]]]:
    """Each term of the costs, a method's time or memory or a step's calls, with where it is."""
    methods = {name: costs._method_of(name) for name in COSTS["methods"]}
    terms = [(f"{name}.{kind}", term) for name, method in methods.items()
             for kind in ("time", "memory") for term in method[kind]]
    terms += [(f"{workflow}.{step}", called) for workflow, steps in COSTS["steps"].items()
              for step, calls in steps.items() for called in calls]
    return terms


def test_every_method_has_its_big_o_its_time_its_memory_and_its_source() -> None:
    for name, method in COSTS["methods"].items():
        assert set(method) == {"big_o", "time", "memory", "source"}, name
        assert method["big_o"].strip(), name
        assert method["source"].strip(), name


@pytest.mark.parametrize(("where", "term"), every_term())
def test_every_term_is_a_coefficient_and_powers_of_known_sizes(where: str,
                                                               term: dict[str, object]) -> None:
    assert isinstance(term["coefficient"], int | float), where
    assert set(term["powers"]) <= set(COSTS["sizes"]), where
    assert all(isinstance(power, int | float) for power in term["powers"].values()), where
    if "log" in term:
        assert term["log"] in COSTS["sizes"], where


@pytest.mark.parametrize("name", list(COSTS["methods"]))
def test_a_big_o_names_each_size_its_time_reads(name: str) -> None:
    """The big O is written in the sizes' own names, so a page can show each size's number
    beside it."""
    method = costs._method_of(name)
    for term in method["time"]:
        sizes = list(term["powers"])
        if "log" in term:
            sizes.append(term["log"])
        for size in sizes:
            assert re.search(rf"(?<![A-Za-z0-9_]){re.escape(size)}(?![A-Za-z0-9_])",
                             method["big_o"]), f"{name}'s big O doesn't name {size}"


def test_every_step_calls_a_method_the_costs_hold() -> None:
    for workflow, steps in COSTS["steps"].items():
        for step, calls in steps.items():
            for called in calls:
                assert called["method"] in COSTS["methods"], (workflow, step)


def test_every_size_has_a_meaning_and_at_most_one_way_to_fill_it() -> None:
    for name, size in COSTS["sizes"].items():
        assert size["meaning"].strip(), name
        assert set(size) - {"meaning"} <= {"default", "least_of", "sum_of"}, name
        assert len(set(size) - {"meaning"}) <= 1, name


def test_a_size_worked_out_from_others_names_only_sizes_before_it() -> None:
    names = list(COSTS["sizes"])
    for position, (name, size) in enumerate(COSTS["sizes"].items()):
        for other in size.get("least_of", []) + size.get("sum_of", []):
            assert other in names[:position], f"{name} reads {other}"


def test_every_method_is_read_by_a_step_or_is_a_model_row() -> None:
    """Or is a method of a Workflow not built yet, whose steps come with it."""
    called = {called["method"] for steps in COSTS["steps"].values()
              for calls in steps.values() for called in calls}
    waiting = {name for name, workflow in V04_METHODS.items()
               if workflow not in workflows.BUILT_WORKFLOWS}
    assert set(COSTS["methods"]) - called - MODEL_NAMES - waiting == set()


# --- The sizes the code fixes are the code's own numbers -----------------------------------

CODE_SIZES = {
    "B": intervals.RESAMPLES,
    "P": period_tests.PERMUTATIONS,
    "F": suite_tests.FISHER_TABLES,
    "sample_rows": streamed_fits.SAMPLE_ROWS,
    "association_interval_cap": steps_describe.INTERVAL_ROWS,
    "interval_pairs": steps_describe.TOP_PAIRS,
    "quantile_rows": suite_models.QUANTILE_SAMPLE_ROWS,
    "distribution_rows": suite_distributions.FITTED_ROWS,
    "elastic_net_rows": suite_models.ELASTIC_NET_ROWS,
    "knn_rows": suite_models.KNN_ROWS,
    "cluster_rows": segments.CLUSTER_SAMPLE_ROWS,
    "energy_rows": split.ENERGY_SAMPLE_ROWS,
    "chunk_values": streamed_fits.CHUNK_VALUES,
    "predict_rows": suite_models.PREDICT_ROWS,
    "glm_passes": streamed_fits.MOST_PASSES,
    "newton_iterations": suite_models.MOST_ITERATIONS,
    "huber_iterations": suite_models.MOST_ITERATIONS,
    "largest_count": suite_distributions.LARGEST_COUNT,
    "trees": suite_models.FOREST_TREES,
    "leaves": suite_models.FOREST_LEAVES,
    "rows_per_tree": suite_models.FOREST_ROWS_PER_TREE,
    "most_periods": period_search.MOST_PERIODS,
    "interaction_screen_rows": interactions.SCREEN_ROWS,
    "interaction_screen_bins": interactions.SCREEN_BINS,
    "graphical_lasso_rows": graphical_models.GRAPHICAL_LASSO_ROWS,
    "graphical_lasso_folds": graphical_models.GRAPHICAL_LASSO_FOLDS,
    "what_if_units": bayesian_network.WHAT_IF_UNITS,
    "isolation_trees": outliers.ISOLATION_TREES,
    "isolation_tree_rows": outliers.ISOLATION_TREE_ROWS,
    "robust_covariance_rows": outliers.ROBUST_COVARIANCE_ROWS,
    "drift_bins": drift.DRIFT_BINS,
    "adversarial_rows": drift.ADVERSARIAL_ROWS,
    "importance_rows": understanding.IMPORTANCE_ROWS,
    "importance_repeats": understanding.IMPORTANCE_REPEATS,
    "model_curve_points": understanding.MODEL_CURVE_POINTS,
    "model_curve_rows": understanding.MODEL_CURVE_ROWS,
    "model_curve_ice_lines": understanding.INDIVIDUAL_PREDICTION_LINES,
    "search_stage_rows": search.STAGE_TRAINING_ROWS,
    "search_stand_in_trees": search.STAND_IN_TREES,
    "search_stand_in_depth": search.STAND_IN_DEPTH,
    "halving_validation_rows": halving.RUNG_VALIDATION_ROWS,
    **{f"halving_rung_{rung}_rows": rows
       for rung, rows in enumerate(halving.RUNG_TRAINING_ROWS, start=1)},
    **{f"learning_curve_{fit}_rows": rows
       for fit, rows in enumerate(understanding.LEARNING_CURVE_ROWS, start=1)},
    "percentile_method_values": capability.PERCENTILE_METHOD_VALUES,
    "kaplan_meier_levels": survival.KAPLAN_MEIER_LEVELS,
    "survival_horizons": len(survival.HORIZON_DAYS),
    "text_sample_rows": text_features.TEXT_SAMPLE_ROWS,
    "text_terms": text_features.TERMS,
    "terms_per_level": text_features.TERMS_PER_LEVEL,
    "tfidf_components": text_features.TFIDF_COMPONENTS,
    "most_location_clusters": locations.MOST_CLUSTERS,
    "horizon_weeks": forecasting.HORIZON_WEEKS,
    "neighbour_distance_rows": reduction.NEIGHBOUR_SAMPLE_ROWS,
    "information_copies": screens.MUTUAL_INFORMATION_COPIES,
    "relief_rows": screens.RELIEF_ROWS,
    "relief_neighbours": screens.RELIEF_NEIGHBOURS,
    "relief_copies": screens.RELIEF_COPIES,
    "stability_rows": screens.STABILITY_ROWS,
    "stability_halves": 2 * screens.HALF_PAIRS,
    "stability_penalties": screens.PENALTIES,
}


@pytest.mark.parametrize("name", list(CODE_SIZES))
def test_a_size_the_code_fixes_defaults_to_the_code_s_number(name: str) -> None:
    assert COSTS["sizes"][name]["default"] == CODE_SIZES[name]


def test_a_balanced_tree_s_depth_is_the_log_of_its_leaves() -> None:
    sizes = COSTS["sizes"]
    assert sizes["forest_depth"]["default"] == math.ceil(math.log2(suite_models.FOREST_LEAVES))
    assert sizes["boosting_depth"]["default"] == math.ceil(math.log2(31))


# --- A model's cost with the Run file's settings filled in ----------------------------------
# `model_cost_of(model, sizes, settings)` reads `settings` as the Run file's `suite.settings`
# holds them: each model's settings by its name, and `sample_rows`, shared by every sampled
# model. Each setting fills the size its cost names; a setting no cost reads changes nothing.

def test_with_no_settings_a_model_costs_its_stated_cost() -> None:
    for name in sorted(MODEL_NAMES - {row.name for row in suite_models.MODELS
                                      if row.tier == suite_models.OUT}):
        sizes = {**AT_A_MILLION_ROWS, "K": 2}
        assert costs.model_cost_of(name, sizes, {}) == costs.method_cost_of(name, sizes), name


def test_the_forest_s_trees_and_leaves_fill_its_nodes_and_its_depth() -> None:
    settings = {"random_forest": {"trees": 300, "leaves": 5000, "rows_per_tree": 50_000}}
    cost = costs.model_cost_of("random_forest", AT_A_MILLION_ROWS, settings)
    assert cost == costs.method_cost_of("random_forest", {
        **AT_A_MILLION_ROWS, "trees": 300, "leaves": 5000, "rows_per_tree": 50_000,
        "forest_depth": math.ceil(math.log2(5000))})
    assert cost.memory_bytes == 4 * 200_000 * 39 + 16 * 300 * 5000 * 1


def test_gradient_boosting_s_iterations_and_leaves_fill_its_trees_and_their_depth() -> None:
    settings = {"gradient_boosting": {"iterations": 300, "leaves": 127, "learning_rate": 0.05,
                                      "min_leaf_rows": 100}}
    cost = costs.model_cost_of("gradient_boosting", AT_A_MILLION_ROWS, settings)
    assert cost == costs.method_cost_of("gradient_boosting", {
        **AT_A_MILLION_ROWS, "boosting_iterations": 300,
        "boosting_depth": math.ceil(math.log2(127))})


def test_knn_s_cost_counts_measuring_its_space_and_reducing_it() -> None:
    # Beside the fit and its predictions: the distances of at most 5,000 of the rows it keeps,
    # and the products of its columns that its principal components are read from.
    def operations(rows: int, columns: int) -> float:
        sizes = {**AT_A_MILLION_ROWS, "n_tr": rows, "n_v": 1, "q": columns}
        return costs.model_cost_of("knn", sizes, {"knn": {"rows": rows}}).operations

    # With one row to predict, the fit and its prediction take 2 operations a row and column.
    assert operations(5_000, 40) >= 5_000 ** 2 * 40 + 5_000 * 40 ** 2
    assert operations(50_000, 40) >= 5_000 ** 2 * 40 + 50_000 * 40 ** 2
    assert operations(50_000, 40) < 50_000 ** 2 * 40, "the distances' rows are capped"


def test_knn_s_rows_fill_the_rows_it_keeps_and_its_neighbours_cost_nothing() -> None:
    settings = {"knn": {"rows": 100_000, "neighbours": 200}}
    cost = costs.model_cost_of("knn", AT_A_MILLION_ROWS, settings)
    assert cost == costs.method_cost_of("knn", {**AT_A_MILLION_ROWS, "knn_rows": 100_000})
    assert cost.memory_bytes == 8 * 100_000 * 40 + 64 * 1024 * 1024


def test_elastic_net_s_rows_fill_the_rows_it_reads() -> None:
    settings = {"elastic_net": {"rows": 200_000, "l1_ratio": 0.9}}
    assert costs.model_cost_of("elastic_net", AT_A_MILLION_ROWS, settings) == (
        costs.method_cost_of("elastic_net", {**AT_A_MILLION_ROWS, "elastic_net_rows": 200_000}))


def test_the_approximate_kernel_svm_s_rows_and_components_fill_its_kernel_columns() -> None:
    settings = {"approximate_kernel_svm": {"rows": 200_000, "components": 1000}}
    assert costs.model_cost_of("approximate_kernel_svm", AT_A_MILLION_ROWS, settings) == (
        costs.method_cost_of("approximate_kernel_svm", {
            **AT_A_MILLION_ROWS, "kernel_rows": 200_000, "kernel_components": 1000}))


@pytest.mark.parametrize("name", ["lda", "gradient_boosting", "multinomial_logit",
                                  "linear_svr"])
def test_sample_rows_fills_the_rows_every_sampled_model_reads(name: str) -> None:
    sizes = {**AT_A_MILLION_ROWS, "K": 3}
    cost = costs.model_cost_of(name, sizes, {"sample_rows": 500_000})
    assert cost == costs.method_cost_of(name, {**sizes, "sample_rows": 500_000})
    assert cost.memory_bytes > costs.method_cost_of(name, sizes).memory_bytes


def test_the_sampled_design_is_sample_rows_by_terms_by_8_bytes_twice() -> None:
    cost = costs.model_cost_of("lda", AT_A_MILLION_ROWS, {"sample_rows": 500_000})
    assert cost.memory_bytes == 16 * 500_000 * 40


def test_one_model_s_settings_never_change_another_s_cost() -> None:
    settings = {"gradient_boosting": {"leaves": 127, "iterations": 1000},
                "knn": {"rows": 100_000}, "elastic_net": {"rows": 200_000}}
    for name in ("random_forest", "approximate_kernel_svm", "lda"):
        assert costs.model_cost_of(name, AT_A_MILLION_ROWS, settings) == (
            costs.method_cost_of(name, AT_A_MILLION_ROWS)), name
