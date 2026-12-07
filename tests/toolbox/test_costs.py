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

import math
import re

import pytest

from eda_helper import (
    costs,
    intervals,
    period_search,
    period_tests,
    rules,
    segments,
    split,
    steps_describe,
    streamed_fits,
    suite_distributions,
    suite_models,
    suite_tests,
    workflows,
)

COSTS = rules.RULES["costs"]
# Every model row's name.
MODEL_NAMES = {row.name for row in suite_models.MODELS}

# A run 1,000,000 rows by 40 columns: one number Target, 39 Predictors, 40 design terms, and
# the default shares of 0.6, 0.2 and 0.2.
AT_A_MILLION_ROWS = {"n": 1_000_000, "n_tv": 800_000, "n_tr": 600_000, "n_v": 200_000,
                     "n_c": 200_000, "p": 39, "q": 40, "K": 1}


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
    expected = 3 * 800_000 * math.log2(800_000) + 3 * 2_000 * 800_000 + 2 * 3**2
    assert cost.operations == pytest.approx(expected)
    assert cost.memory_bytes == 96 * 800_000 + 8 * 2_000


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
    cost = costs.method_cost_of("number_pair_tests", {"n_tv": 1})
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


WORKFLOW_STEPS = [(workflow.name, step.function.__name__)
                  for workflow in workflows.WORKFLOWS.values() for step in workflow.steps]


@pytest.mark.parametrize(("workflow", "step"), WORKFLOW_STEPS)
def test_every_workflow_step_has_a_cost(workflow: str, step: str) -> None:
    assert COSTS["steps"].get(workflow, {}).get(step), (
        f"{workflow}'s step {step} has no stated cost in rules.json")


def test_every_step_with_a_cost_is_a_workflow_s_step() -> None:
    held = [(workflow, step) for workflow, steps in COSTS["steps"].items() for step in steps]
    assert sorted(held) == sorted(WORKFLOW_STEPS)


def test_every_step_fitting_models_names_a_size_for_each_model_it_fits() -> None:
    """A model fit in a step is called once for each time the run fits it, a size of its own
    the run fills in (0 when the run doesn't fit it)."""
    for workflow, steps in COSTS["steps"].items():
        for step, calls in steps.items():
            for called in calls:
                if called["method"] in MODEL_NAMES:
                    assert called["powers"] == {f"{called['method']}_fits": 1}, (workflow, step)


# --- The data's shape -----------------------------------------------------------------------

def every_term() -> list[tuple[str, dict[str, object]]]:
    """Each term of the costs, a method's time or memory or a step's calls, with where it is."""
    terms = [(f"{name}.{kind}", term) for name, method in COSTS["methods"].items()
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
    method = COSTS["methods"][name]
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
    called = {called["method"] for steps in COSTS["steps"].values()
              for calls in steps.values() for called in calls}
    assert set(COSTS["methods"]) - called - MODEL_NAMES == set()


# --- The sizes the code fixes are the code's own numbers -----------------------------------

CODE_SIZES = {
    "B": intervals.RESAMPLES,
    "P": period_tests.PERMUTATIONS,
    "F": suite_tests.FISHER_TABLES,
    "sample_rows": streamed_fits.SAMPLE_ROWS,
    "association_interval_cap": steps_describe.INTERVAL_ROWS,
    "interval_pairs": steps_describe.TOP_PAIRS,
    "quantile_rows": suite_models.QUANTILE_SAMPLE_ROWS,
    "distribution_rows": suite_distributions.MOST_ROWS,
    "elastic_net_rows": suite_models.ELASTIC_NET_ROWS,
    "knn_rows": suite_models.KNN_ROWS,
    "cluster_rows": segments.CLUSTER_SAMPLE_ROWS,
    "energy_rows": split.ENERGY_SAMPLE_ROWS,
    "chunk_values": streamed_fits.CHUNK_VALUES,
    "predict_rows": suite_models.PREDICT_ROWS,
    "glm_passes": streamed_fits.MOST_PASSES,
    "newton_iterations": suite_models.MOST_ITERATIONS,
    "bfgs_iterations": suite_models.MOST_ITERATIONS,
    "huber_iterations": suite_models.MOST_ITERATIONS,
    "largest_count": suite_distributions.LARGEST_COUNT,
    "trees": suite_models.FOREST_TREES,
    "leaves": suite_models.FOREST_LEAVES,
    "rows_per_tree": suite_models.FOREST_ROWS_PER_TREE,
    "most_periods": period_search.MOST_PERIODS,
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
