"""One search that any rows can run: a branch says which rows, columns and models a Target's
search may use, and the search of a branch gets what a run limited the same way gets.
"""

from __future__ import annotations

import dataclasses
import sys
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda_helper import (graph, run, steps_explore_dataset, steps_explore_models,
                        steps_explore_search, suite_models)
from eda_helper.artifacts import artifact_id_of, artifact_of
from eda_helper.branch import Branch
from eda_helper.clean_dataset import PARTS
from eda_helper.records import StepInputs
from eda_helper.steps_explore import SEED, STEP_TWO
from eda_helper.steps_explore_model_rows import FitCheckpoints

from explore_searches import SMALL_BUDGET
from explore_walks import fewer_resamples
from test_bayesian_network import drawn_graph
from test_steps_explore import _rote_feature_inputs, _rote_feature_rows, interaction_study
from test_steps_explore_features import STAFF_BY_SITE


PREDICTORS = ["staff", "orders", "site", "amount"]
# Each part's rows, half of them each region's: 8 rows a Unit, one region after the other.
ROWS_PER_PART = 640
NOTHING_KEPT = FitCheckpoints(run_folder=None)


def two_regions() -> tuple[pd.DataFrame, np.ndarray]:
    """A Study's rows, and which are the east's. The east's Target follows `staff` with a slope
    for each site, and the log of `orders`. The west's follows `amount` alone. What a search
    learns on Training before its first fit differs too: the west holds no depot, and its
    `staff` has another median."""
    table = _rote_feature_rows(ROWS_PER_PART, 0)
    row = np.arange(len(table))
    rng = np.random.default_rng(40)
    east = row // 8 % 2 == 0
    north = row % 8 < 4
    staff, amount = rng.normal(size=(2, len(table)))
    orders = np.exp(rng.normal(size=len(table)))
    table["unit_id"] = (row // 8).astype(str)
    table["site"] = np.where(north, "north", "south")
    table.loc[east & (row % 32 == 0), "site"] = "depot"
    table["value"] = np.where(east, 20 + staff * np.where(north, 6, -3) + 2 * np.log(orders),
                              5 * amount) + rng.normal(scale=0.4, size=len(table))
    table["staff"], table["orders"], table["amount"] = staff, orders, amount
    table.loc[~east & (row % 5 == 0), "staff"] = 9
    table.loc[row % 17 == 0, "staff"] = np.nan
    # No fill is named for `amount`, so only a model that may read it loses these rows.
    table.loc[row % 11 == 0, "amount"] = np.nan
    return table, east


def region_study(folder: Path, table: pd.DataFrame, *, rows: np.ndarray | None = None,
                 predictors: list[str] = PREDICTORS, only: tuple[str, ...] = ("ols",)
                 ) -> StepInputs:
    """A Study of the `rows` of `table` alone, or of them all, each in its own part."""
    part = np.repeat(PARTS, ROWS_PER_PART)
    if rows is not None:
        table, part = table[rows].reset_index(drop=True), part[rows]
    folder.mkdir()
    inputs = _rote_feature_inputs(folder, table, predictors, grouping=True, split_date=None,
                                  part=pd.Series(part))
    inputs.run_file["columns"]["fills"] = {"staff": "median"}
    inputs.run_file["suite"].update(only=list(only), search="default", budget=SMALL_BUDGET,
                                    interactions=1)
    return inputs


def search_of(inputs: StepInputs, branch: Branch, saved: FitCheckpoints = NOTHING_KEPT
              ) -> steps_explore_search.SearchedBranch:
    with fewer_resamples():
        return steps_explore_search.search_branch(inputs, branch, saved)


def check_same_search(found: steps_explore_search.SearchedBranch,
                      alone: steps_explore_search.SearchedBranch, rows: np.ndarray) -> None:
    """`found`, the search of a branch of a Study, is `alone`, the search of a Study limited as
    the branch is, whose rows are the Study's at the positions `rows`: the same features,
    lists, choices and reasons, the same fits, and the same predictions and scores."""
    assert found.record == alone.record
    assert [fit.name for fit in found.fits.fits] == [fit.name for fit in alone.fits.fits]
    assert any("searched" in fit.name for fit in found.fits.fits)
    assert found.fits.warnings == alone.fits.warnings
    # Every row outside the branch is one no model reads, in every part.
    np.testing.assert_array_equal(found.rows.part[rows], alone.rows.part)
    assert (np.delete(found.rows.part, rows) == -1).all()
    read = np.flatnonzero(alone.rows.part >= 0)
    for ours, theirs in zip(found.fits.fits, alone.fits.fits, strict=True):
        assert ours.rows_used == theirs.rows_used
        np.testing.assert_array_equal(
            suite_models.predictions_of(ours, found.rows, rows[read]),
            suite_models.predictions_of(theirs, alone.rows, read), err_msg=ours.name)
    with fewer_resamples():
        scores = [suite_models.validation_scores_of(each.fits.fits, each.rows, SEED).table
                  for each in (found, alone)]
    pd.testing.assert_frame_equal(*scores, check_exact=True)


@pytest.mark.parametrize("region", ["east", "west"])
def test_a_branch_of_half_the_rows_gets_what_a_study_of_those_rows_alone_gets(
        tmp_path: Path, region: str) -> None:
    table, east = two_regions()
    inside = east if region == "east" else ~east
    models = ("ols", "knn", "shallow_tree")
    whole = region_study(tmp_path / "whole", table, only=models)
    half = region_study(tmp_path / "half", table, rows=inside, only=models)
    branch = Branch(target="value", rule=f"region is {region}", rows=inside)
    found = search_of(whole, branch)
    assert found.branch is branch
    check_same_search(found, search_of(half, Branch(target="value")), np.flatnonzero(inside))


def test_a_branch_limited_to_some_columns_gets_what_a_run_file_naming_only_those_gets(
        tmp_path: Path) -> None:
    # The Study's named combination reads `amount`, so the branch has no use for it, and the
    # rows missing only `amount` are the branch's to read.
    table, _ = two_regions()
    whole = region_study(tmp_path / "whole", table)
    whole.run_file["combinations"] = [STAFF_BY_SITE | {
        "name": "amount by site", "columns": ["amount", "site"]}]
    named = region_study(tmp_path / "named", table, predictors=["staff", "site"])
    found = search_of(whole, Branch(target="value", columns=("staff", "site")))
    assert not [name for name in found.rows.predictors if "amount" in name or "orders" in name]
    check_same_search(found, search_of(named, Branch(target="value")), np.arange(len(table)))


def test_a_branch_limited_to_one_kind_of_model_gets_what_a_run_file_naming_it_gets(
        tmp_path: Path) -> None:
    # The east's rows alone: on both regions' rows no search of kNN beats its plain fit.
    table, east = two_regions()
    whole = region_study(tmp_path / "whole", table, rows=east,
                         only=("ols", "knn", "shallow_tree"))
    named = region_study(tmp_path / "named", table, rows=east, only=("knn",))
    found = search_of(whole, Branch(target="value", models=("knn",)))
    assert {fit.row for fit in found.fits.fits} == {"baseline", "knn"}
    check_same_search(found, search_of(named, Branch(target="value")), np.arange(east.sum()))


def test_a_branch_never_reads_back_what_another_branch_saved(tmp_path: Path) -> None:
    table, east = two_regions()
    inputs = region_study(tmp_path / "study", table)
    folder = inputs.study_folder / "explore-orders-1"
    folder.mkdir()
    files = run._FitFiles(study_folder=inputs.study_folder, run_folder=folder)
    saved = FitCheckpoints(run_folder=folder, save=files.save, load=files.load)
    branch = Branch(target="value", rule="region is east", rows=east)
    alone = search_of(inputs, branch)
    search_of(inputs, Branch(target="value"), saved)
    # The branch's own search, then what a resumed run reads back of it.
    for _ in range(2):
        found = search_of(inputs, branch, saved)
        check_same_search(found, alone, np.arange(len(table)))


def test_the_models_step_searches_one_branch_of_all_rows_for_each_target(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    inputs = interaction_study(tmp_path, two_targets=True)
    predictors = ["staff", "site"]
    inputs.run_file["objective"]["targets"].append(
        {"target": "second_value", "predictors": predictors, "notes": ""})
    inputs.earlier[STEP_TWO] = steps_explore_dataset.clean_dataset_and_objective(inputs)
    searches = []

    def noted(*args: object, **options: object) -> steps_explore_search.SearchedBranch:
        searches.append(steps_explore_search.search_branch(*args, **options))
        return searches[-1]

    monkeypatch.setattr(steps_explore_models, "search_branch", noted)
    inputs.run_file["suite"].update(search="default", budget=SMALL_BUDGET)
    with fewer_resamples():
        result = steps_explore_models.models(inputs)
    assert [(each.branch.target, each.branch.rule) for each in searches] == [
        ("value", "all rows"), ("second_value", "all rows")]
    for each in searches:
        scored = artifact_of(result, artifact_id_of("table:model-scores", each.branch.target))
        assert set(scored.data["model"]) == {fit.name for fit in each.fits.fits}
        assert set(predictors) <= set(each.rows.predictors)


def test_every_fit_of_the_models_step_begins_in_one_place(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # The plain fits, those with an accepted interaction, the graph's, the search's and a
    # learning curve's.
    inputs = interaction_study(tmp_path)
    graph.write_causal_graph(drawn_graph({"Staff": ["staff"], "Value": ["value"]},
                                         [("Staff", "Value")]), tmp_path)
    inputs.run_file["combinations"] = [STAFF_BY_SITE]
    inputs.run_file["suite"].update(
        only=["ols", "shallow_tree", "bayesian_network"], add=["learning_curve:ols"],
        search="default", budget=SMALL_BUDGET)
    begun = []

    def noting(row: suite_models.ModelRow) -> Callable[..., suite_models.FittedModel]:
        fit = row.fit

        def noted(rows: suite_models.ModelRows, set_name: str) -> suite_models.FittedModel:
            caller = sys._getframe(1).f_code
            begun.append((row.name, f"{Path(caller.co_filename).name}: {caller.co_name}"))
            return fit(rows, set_name)

        return noted

    noted_rows = tuple(dataclasses.replace(row, fit=noting(row)) for row in suite_models.MODELS)
    monkeypatch.setattr(suite_models, "MODELS", noted_rows)
    with fewer_resamples():
        steps_explore_models.models(inputs)
    assert {name for name, _ in begun} >= {"baseline", "ols", "shallow_tree",
                                           "bayesian_network"}
    assert len({place for _, place in begun}) == 1, sorted(set(begun))
