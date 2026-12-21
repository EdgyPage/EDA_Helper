"""Research scope at the Run plan, discovery steps and saved results."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import report_checks

import eda_helper as eh
from eda_helper.report_figures import MODEL_CURVE_SECTION
from eda_helper import (cache, clean_dataset, run_file, search, steps_describe, steps_explore,
                        steps_explore_dataset, steps_explore_distributions,
                        steps_explore_pruning, suite_models)
from eda_helper.artifacts import artifact_of
from eda_helper import run_summary
from eda_helper.records import StepInputs
from eda_helper.run import step_fingerprints_of

from explore_walks import (decide_warned, edit_run_file, fewer_resamples, go_to_the_end,
                           new_explore_run, read_content)
from test_run_plan import CLEAN, explore_run_file, prepare_run_file
from test_run_summary import row_at
from test_report import charts_by_id, graph_request, graphs_inputs, graphs_page_of

TARGETS = {"value": ["amount", "reading"]}


@pytest.fixture
def study(tmp_path: Path) -> Path:
    """120 eligible Training rows, an excluded row and two distinct held-out parts."""
    folder = tmp_path / "study"
    eh.new_study(folder)
    rng = np.random.default_rng(93)
    table = pd.DataFrame(rng.normal(size=(201, 3)), columns=["value", "amount", "reading"])
    table["value"] = np.arange(201, dtype=float)
    table["reading"] = table["amount"] + 0.01 * table["reading"]
    table.loc[[120, 121, 161], "value"] = [9000, 7000, 8000]
    types = {name: {"type": "numeric"} for name in table}
    table["day"] = "2024-01-01"
    table.loc[120:, "day"] = "2030-01-01"
    types["day"] = {"type": "date", "format": "%Y-%m-%d"}
    cache.write_column_cache([table.astype(str)], types, folder / "cache")
    prepared = folder / "prepare.json"
    run_file.write_run_file(prepare_run_file(None), prepared)
    clean_dataset.write_clean_dataset(
        folder / CLEAN, cache_folder=folder / "cache", cached_columns=list(table),
        new_columns={"split_left_out": pd.Series(table.index == 120)},
        part=pd.Series(np.repeat(clean_dataset.PARTS, [121, 40, 40])),
        lineage={"entries": [], "cleaning_scripts": []}, profile={}, run_file=prepared)
    return folder


@pytest.mark.parametrize(("workflow", "scope"), [("explore", "eda"), ("describe", "training")])
def test_requested_graphs_respect_training_scope(
        study: Path, workflow: str, scope: str) -> None:
    folder = study / f"{workflow}-orders-1"
    folder.mkdir()
    inputs = graphs_inputs(folder, [
        graph_request("histogram", "value", parts=["training"]),
        graph_request("histogram", "value", parts=["validation"]),
        graph_request("model_curve", "value", "amount") | {"model": "ols"}])
    inputs.run_file[MODEL_CURVE_SECTION] = lambda request: pytest.fail(
        "Training-only graphs opened a saved model")
    inputs.run_file["inputs"]["clean_datasets"] = [CLEAN]
    inputs.run_file["workflow"] = workflow
    inputs.run_file["analysis"] = {workflow: scope}
    charts = charts_by_id(graphs_page_of(inputs))
    assert "graph:histogram-value-validation" not in charts
    assert "drawn from 120 rows" in charts["graph:histogram-value-training"].source_line


@pytest.mark.parametrize(("scope", "rows"), [("training", 120), ("whole_population", 200)])
def test_discovery_costs_count_eligible_rows_without_changing_prediction_sizes(
        study: Path, scope: str, rows: int) -> None:
    content = run_file.starting_run_file("describe")
    content["inputs"]["clean_datasets"] = [CLEAN]
    content["analysis"]["describe"] = scope
    sizes = run_summary.dataset_sizes_of(content, study).sizes
    for step in ("associations", "collinearity", "weekly_charts", "row_groups"):
        assert f"n_selected = {rows}" in row_at(step, sizes, workflow="describe").big_o
    content = explore_run_file(targets=TARGETS, grouping=[], periods=[], clean_datasets=[CLEAN])
    content["analysis"]["describe"] = scope
    sizes = run_summary.dataset_sizes_of(content, study).sizes
    assert "n_selected = 120" in row_at("predictors_against_targets", sizes).big_o
    assert (sizes["n_tr"], sizes["n_tv"], sizes["n"]) == (121, 161, 201)


@pytest.mark.parametrize("scope", ["full", "eda"])
def test_explore_distributions_use_only_eligible_training(study: Path, scope: str) -> None:
    content = explore_run_file(targets=TARGETS, grouping=[], periods=[], clean_datasets=[CLEAN])
    content["analysis"]["explore"] = scope
    inputs = StepInputs(run_file=content, study_folder=study)
    dataset = steps_explore_dataset.clean_dataset_and_objective(inputs)
    inputs.earlier["clean_dataset_and_objective"] = dataset
    result = steps_explore_distributions.distributions(inputs)
    quantiles = artifact_of(result, "table:quantiles-value")
    assert quantiles.n == 120
    assert quantiles.data.set_index("column").at["value", "maximum"] == 119
    assert "Validation" not in quantiles.caption
    assert artifact_of(dataset, "profile:explore-value").data["years_of_history"] == 0.003
    for item in dataset.artifacts:
        if item.id == "table:target-by-part-value":
            assert set(item.data["part"]) == {"training"}


def test_discovery_can_run_with_held_out_values_unavailable(
        study: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep the Split intact, but let no discovery step index beyond Training."""
    def training_only(folder: Path, columns: list[str] | None = None) -> dict[str, pd.Series]:
        opened = clean_dataset.open_clean_dataset(folder, columns)
        for name in {"value", "amount", "reading"}.intersection(opened):
            opened[name] = opened[name].iloc[:120]
        return opened

    for module in (steps_explore, steps_explore_dataset, steps_describe):
        monkeypatch.setattr(module, "open_clean_dataset", training_only)
    content = explore_run_file(targets=TARGETS, grouping=[], periods=[], clean_datasets=[CLEAN])
    content["analysis"]["explore"] = "eda"
    inputs = StepInputs(run_file=content, study_folder=study)
    dataset = steps_explore_dataset.clean_dataset_and_objective(inputs)
    inputs.earlier["clean_dataset_and_objective"] = dataset
    overlap = steps_explore_pruning.collinearity_and_pruning(inputs)
    assert artifact_of(overlap, "table:collinearity-value").n == 120
    assert overlap.proposals == []
    describe = run_file.starting_run_file("describe")
    describe["inputs"]["clean_datasets"] = [CLEAN]
    result = steps_describe.distributions(StepInputs(run_file=describe, study_folder=study))
    assert artifact_of(result, "table:quantiles").n == 120


@pytest.mark.parametrize(("scope", "rows", "maximum", "label"), [
    ("training", 120, 119, "training"),
    ("whole_population", 200, 8000, "population"),
])
def test_describe_labels_the_eligible_population(
        study: Path, scope: str, rows: int, maximum: int, label: str) -> None:
    content = run_file.starting_run_file("describe")
    content["inputs"]["clean_datasets"] = [CLEAN]
    content["analysis"]["describe"] = scope
    result = steps_describe.distributions(StepInputs(run_file=content, study_folder=study))
    quantiles = artifact_of(result, "table:quantiles")
    assert quantiles.n == rows
    assert quantiles.data.set_index("column").at["value", "maximum"] == maximum
    assert label in quantiles.caption.lower()


@pytest.mark.parametrize(("workflow", "scope"), [
    ("explore", "eda"), ("describe", "whole_population"),
])
def test_scope_change_invalidates_saved_findings(
        study: Path, workflow: str, scope: str) -> None:
    content = run_file.starting_run_file(workflow)
    content["inputs"]["clean_datasets"] = [CLEAN]
    default = step_fingerprints_of(study, content)
    content["analysis"][workflow] = scope
    changed = step_fingerprints_of(study, content)
    assert changed["distributions"] != default["distributions"]
    if workflow == "explore":
        assert {"models", "confirmation"} <= default.keys()
        assert changed["run_plan_proposal"] != default["run_plan_proposal"]


def test_eda_finishes_with_overlap_and_selected_derived_set_without_fitting(
        study: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    derived = "features-orders-1"
    amount = clean_dataset.open_clean_dataset(study / CLEAN, ["amount"])["amount"]
    clean_dataset.write_derived_set(
        study / derived, study / CLEAN, {"copy": amount.copy()},
        {"entries": [], "cleaning_scripts": []})
    run = new_explore_run(study, {"value": ["amount", "reading", "copy"]})

    def configure(content: dict[str, object]) -> None:
        content["analysis"]["explore"] = "eda"
        content["inputs"]["derived_sets"] = [derived]
        content["suite"]["search"] = run_file.starting_run_file("explore")["suite"]["search"]

    def unexpected(*args: object, **kwargs: object) -> None:
        pytest.fail("EDA called predictive fitting or search")

    edit_run_file(run._folder, configure)
    monkeypatch.setattr(search, "run_search", unexpected)
    monkeypatch.setattr(suite_models, "fit_with_warnings", unexpected)
    with fewer_resamples():
        go_to_the_end(run, decide_warned)
    assert (run._folder / "packet/table/collinearity-value.csv").is_file()
    assert derived in report_checks.published_text(run._folder)
    assert not any(p["id"].startswith("prune:") for p in read_content(run._folder)["proposals"])
    assert not list((run._folder / "packet/table").glob("confirmation-scores*"))


@pytest.mark.slow
def test_switch_from_full_to_eda_keeps_only_current_steps_active(study: Path) -> None:
    from test_run import summary_lines

    run = new_explore_run(study, TARGETS)
    with fewer_resamples():
        go_to_the_end(run, decide_warned)
        assert "models" in {line["step"] for line in summary_lines(run._folder)}
        before = read_content(run._folder)
        assert any(p["id"].startswith("prune:") for p in before["proposals"])
        edit_run_file(run._folder, lambda content: content["analysis"].update(explore="eda"))
        go_to_the_end(run, decide_warned)
    assert "models" not in {line["step"] for line in summary_lines(run._folder)}
    assert "models" in (run._folder / "run-record.json").read_text(encoding="utf-8")
    after = read_content(run._folder)
    assert before["decisions"].keys() <= after["decisions"].keys()
    for proposal in after["proposals"]:
        if proposal["step"] != "run_plan_proposal":
            assert proposal["no_longer_made"]
