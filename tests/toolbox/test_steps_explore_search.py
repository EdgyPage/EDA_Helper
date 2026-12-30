"""explore's guided search: the plain fit beside the search's candidates, on small Studies of
their own.
"""

from __future__ import annotations

import contextlib
import dataclasses
import gc
import itertools
import json
import re
import weakref
from collections.abc import Callable, Iterator
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from sklearn.neighbors import KNeighborsRegressor
from sklearn.neighbors._base import KNeighborsMixin
from sklearn.tree import DecisionTreeClassifier

import eda_helper as eh
from eda_helper import (costs, halving, interactions, missing_data, model_cards,
                        predictor_record, reduction, report, report_explore,
                        report_explore_leaderboards, report_explore_models, run_file, run_plan,
                        run_summary, screens, search, shuffle_test, target_gate,
                        understanding, workflows)
from eda_helper import (steps_explore, steps_explore_confirmation, steps_explore_dataset,
                        steps_explore_grid, steps_explore_model_sizes, steps_explore_models,
                        steps_explore_pruning, steps_explore_search,
                        steps_explore_search_candidates, steps_explore_search_families,
                        steps_explore_search_fits, steps_explore_search_gate,
                        steps_explore_search_halving, steps_explore_search_lists,
                        steps_explore_search_neighbours, steps_explore_search_path,
                        steps_explore_search_rounds, suite_models)
from eda_helper import run as run_module
from eda_helper.artifacts import artifact_id_of, artifact_of
from eda_helper.clean_dataset import PARTS, open_clean_dataset
from eda_helper.guide import entries_of
from eda_helper.model_cards import card_id_of
from eda_helper.records import (
    ArtifactData,
    ModelToWrite,
    Proposal,
    SearchCandidate,
    SearchStageResult,
    StageComparison,
    StageTrial,
    StepInputs,
    StepResult,
)
from eda_helper.refusals import Refused, refuse
from eda_helper.report import ReportPlan
from eda_helper.report_results import RUN_RECORD
from eda_helper.run import Run
from eda_helper.steps_explore_interactions import INTERACTION_SCREEN, INTERACTION_TESTS
from eda_helper.text import number_text
from eda_helper.workflows import Step, Workflow

import scaling
from explore_walks import ACCEPTED, RESAMPLES, fewer_resamples
from test_comparing import shown
from test_model_cards import lists_in, shown_card
from test_model_weights import check_files_alone
from test_run import stub_report
from test_run_plan import plan_of, plant_finished_run
from test_steps_explore import (_rote_feature_inputs, _rote_feature_rows, interaction_study,
                                SEARCH_GAIN, through_segments)
from test_steps_explore_features import STAFF_BY_SITE
from test_suite_models import model_rows


# --- The guided search: the plain fit beside the search's candidates --------------------------


# The modules that read the search's private functions.
SEARCH_MODULES = (steps_explore_model_sizes, steps_explore_search,
                  steps_explore_search_candidates, steps_explore_search_families,
                  steps_explore_search_fits, steps_explore_search_gate,
                  steps_explore_search_halving, steps_explore_search_lists,
                  steps_explore_search_neighbours, steps_explore_search_path,
                  steps_explore_search_rounds)


def patch_where_read(monkeypatch: pytest.MonkeyPatch, name: str, planted: object) -> None:
    """Put `planted` in place of the search's function `name`, in every module that reads it."""
    for module in SEARCH_MODULES:
        if hasattr(module, name):
            monkeypatch.setattr(module, name, planted)


# How many fits the search's allowance buys in the scaling tests, and twice that.
SEARCH_FITS = (8, 16)


# The small budget the search's tests spend where they don't read the budget: 6 fits a model.
SMALL_BUDGET = "2 minutes"


def searched(inputs: StepInputs, setting: str = "default") -> StepResult:
    """The models step of `inputs` at the Run file's `suite.search` `setting`, within
    SMALL_BUDGET."""
    inputs.run_file["suite"].update(search=setting, budget=SMALL_BUDGET)
    with fewer_resamples():
        return steps_explore_models.models(inputs)


def ungated_interaction_study(folder: Path) -> StepInputs:
    """`interaction_study` with the Target gate off, for the tests of the search itself."""
    inputs = interaction_study(folder)
    inputs.run_file["suite"]["rounds"] = "off"
    return inputs


def board_in(result: StepResult, target: str = "value") -> pd.DataFrame:
    """The models step's leaderboard of `target`: every candidate ranked."""
    return artifact_of(result, artifact_id_of("table:leaderboard", target)).data


def plain_rows(board: pd.DataFrame) -> pd.Series:
    """Which of a leaderboard's rows are the plain fit's."""
    return board["plain_fit"].astype(bool)


def through_confirmation(inputs: StepInputs) -> dict[str, StepResult]:
    """The models, Segments and Confirmation steps of `inputs`, run one after another, with the
    default search within SMALL_BUDGET."""
    inputs.run_file["suite"].update(search="default", budget=SMALL_BUDGET)
    through_segments(inputs)
    with fewer_resamples():
        inputs.earlier["confirmation"] = steps_explore_confirmation.confirmation(inputs)
    return inputs.earlier


def test_the_search_off_ranks_only_the_plain_fit(tmp_path: Path) -> None:
    board = board_in(searched(interaction_study(tmp_path), "off"))
    assert plain_rows(board).all()


def test_the_default_search_ranks_its_candidates_beside_the_plain_fit_with_their_choices(
        tmp_path: Path) -> None:
    (tmp_path / "off").mkdir()
    (tmp_path / "default").mkdir()
    off = board_in(searched(interaction_study(tmp_path / "off"), "off"))
    board = board_in(searched(ungated_interaction_study(tmp_path / "default")))
    plain = board[plain_rows(board)]
    assert sorted(plain["model"]) == sorted(off["model"]), "the plain fit, always beside"
    found = board[~plain_rows(board)]
    assert len(found), "the search's candidates, every one in the Data packet table"
    assert board["model"].is_unique
    assert board["slot"].tolist() == list(range(1, len(board) + 1))
    for stage, options in search.stage_options_of("numeric").items():
        assert set(found[stage].astype(str)) <= set(options), stage


def test_a_planted_variant_that_helps_wins_the_search_and_is_confirmed(tmp_path: Path) -> None:
    # The site slopes differ, so the screened interaction helps the straight-line stand-in;
    # the plain fit, with no interaction accepted, misses it.
    earlier = through_confirmation(ungated_interaction_study(tmp_path))
    board = board_in(earlier["models"])
    winner = board.iloc[0]
    assert not winner["plain_fit"], "a searched variant wins on the Validation part"
    assert str(winner["interactions"]) != "0", "the planted slope by site, found"
    gain = artifact_of(earlier["confirmation"],
                       artifact_id_of(SEARCH_GAIN, "value")).data.iloc[0]
    assert gain["winner"] == winner["model"], "the winner stays the one chosen on Validation"
    assert gain["plain_fit"] == board.loc[plain_rows(board), "model"].iloc[0]
    assert gain["gain_low"] > 0, "confirmed: the gain's interval leaves out 0"


def test_confirmation_scores_the_winner_each_family_s_best_and_the_plain_fit_once(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []
    original = steps_explore_confirmation.confirmation_scores_of

    def counted(fits: list[suite_models.FittedModel], chosen: list[str],
                rows: suite_models.ModelRows, seed: int, **options: object
                ) -> suite_models.ModelScores:
        calls.append(list(chosen))
        return original(fits, chosen, rows, seed, **options)

    monkeypatch.setattr(steps_explore_confirmation, "confirmation_scores_of", counted)
    inputs = ungated_interaction_study(tmp_path)
    inputs.run_file["suite"]["only"] = ["ols", "gradient_boosting"]
    earlier = through_confirmation(inputs)
    board = board_in(earlier["models"])
    top = board[board["slot"] <= inputs.run_file["suite"]["leaderboard"]]
    winner = top.iloc[0]
    others = top[top["family"] != winner["family"]].drop_duplicates("family")
    plain = board.loc[plain_rows(board), "model"].iloc[0]
    expected = list(dict.fromkeys([winner["model"], *others["model"], plain]))
    checked = board.loc[board["checked_on_confirmation"].astype(bool), "model"].tolist()
    assert sorted(checked) == sorted(expected)
    assert len(calls) == 1, "one opening, one set of Unit resamples for every candidate"
    assert set(expected) <= set(calls[0])


def test_a_pinned_model_skips_every_stage(tmp_path: Path) -> None:
    inputs = ungated_interaction_study(tmp_path)
    inputs.run_file["suite"]["pin"] = {"ols": {"interactions": 0}}
    board = board_in(searched(inputs))
    pinned = board[~plain_rows(board)]
    assert len(pinned), "the pinned model, fitted at its pinned choices"
    assert set(pinned["interactions"].astype(str)) == {"0"}


@pytest.mark.parametrize(("model", "requested"), [
    ("shallow_tree", {"depth": 2}),
    ("approximate_kernel_svm", {"components": 120, "gamma": 0.3})])
def test_a_pinned_model_is_fitted_at_the_run_file_s_settings(
        tmp_path: Path, model: str, requested: dict[str, int | float]) -> None:
    # The Target is a number, so the kernel SVM's columns have no cap.
    inputs = ungated_interaction_study(tmp_path)
    inputs.run_file["suite"].update(only=[model], pin={model: {"interactions": 0}},
                                    settings={model: requested})
    result = searched(inputs)
    board = board_in(result)
    name, = board.loc[~plain_rows(board), "model"]
    settings = {entry["setting"]: entry["value"]
                for entry in card_json_of(result, "value", name)["settings"]}
    assert settings | requested == settings
    assert set(settings) == set(run_file.SETTINGS[model])
    fit, = [item.fit for item in result.study_items
            if isinstance(item, ModelToWrite) and item.fit.name == name]
    if model == "shallow_tree":
        assert fit.estimator.tree.max_depth == 2
    else:
        assert fit.estimator.kernel_columns == 120


def rare_class_inputs(folder: Path) -> StepInputs:
    """A yes/no Target whose yes is under 10% of each part, rising with `staff`."""
    table = _rote_feature_rows(320, 0)
    rng = np.random.default_rng(91)
    staff = rng.normal(size=len(table))
    table["staff"] = staff
    table["value"] = np.where(staff + rng.normal(scale=0.5, size=len(table)) > 1.6, "true",
                              "false")
    return _rote_feature_inputs(folder, table, ["staff", "site"], split_date=None,
                                kinds={"value": "boolean"})


def test_a_smote_run_counts_real_rows_only_in_every_n(tmp_path: Path) -> None:
    inputs = rare_class_inputs(tmp_path)
    inputs.run_file["suite"]["add"] = ["smote"]
    inputs.run_file["suite"]["pin"] = {"logit": {"weights": "smote"}}
    result = searched(inputs)
    board = board_in(result)
    assert "smote" in set(board["class_balance"].astype(str)), "a fit on synthetic rows"
    item_id = artifact_id_of("table:model-rows", "value")
    (rows,) = [item.data for item in result.artifacts if item.id == item_id]
    assert rows.set_index("part").at["training", "complete"] == 320, "real Training rows"
    real_part = 320
    assert all(item.n <= real_part for item in result.artifacts if item.n is not None)
    assert all(claim.n <= real_part for claim in result.claims if claim.n is not None)
    assert all(entry.n <= real_part for entry in result.ledger_entries if entry.n is not None)


def search_with_fits_at(inputs: StepInputs, fits: int) -> Callable[[], object]:
    """The models step of `inputs` with an allowance of `fits` fits: a first run's budget,
    read as fits in proportion to the default's."""
    content = json.loads(json.dumps(inputs.run_file))
    minutes = search.DEFAULT_BUDGET_MINUTES * fits / search.DEFAULT_BUDGET_FITS
    content["suite"]["budget"] = f"{minutes:g} minutes"
    content["suite"]["search"] = "default"
    changed = dataclasses.replace(inputs, run_file=content)
    return lambda: steps_explore_models.models(changed)


def search_scale_inputs(folder: Path) -> StepInputs:
    """A number Target of `scaling.ROWS[0]` rows, read by explore, with two models to search."""
    inputs = _rote_feature_inputs(folder, _rote_feature_rows(scaling.ROWS[0] // 3, 0),
                                  ["amount", "site"], split_date=None)
    inputs.run_file["suite"]["only"] = ["ols", "gradient_boosting"]
    return inputs


@pytest.mark.scaling
@pytest.mark.slow
def test_the_search_at_most_2_5_times_as_long_doubling_its_candidates(tmp_path: Path) -> None:
    inputs = search_scale_inputs(tmp_path)
    with fewer_resamples():
        scaling.check_time_scales(lambda fits: search_with_fits_at(inputs, fits), SEARCH_FITS)


@pytest.mark.scaling
@pytest.mark.slow
def test_the_search_holds_memory_flat_as_its_candidates_double(tmp_path: Path) -> None:
    inputs = search_scale_inputs(tmp_path)
    with fewer_resamples():
        scaling.check_peak_flat(lambda fits: search_with_fits_at(inputs, fits), SEARCH_FITS)


# --- The search's path: what was tried, and why the winner won -------------------------------


# The path's Artifacts, one of each per Target searched (`artifact_id_of(prefix, target)`):
# - STAGES_TABLE: one row per stage, option and stand-in model, its `stage`, `option`,
#   `stand_in`, Validation `validation_score` (a loss) with its interval `validation_low` to
#   `validation_high`, and `chosen`, true on the option that stand-in chose there;
# - RUNGS_TABLE: one row per model and halving round, its `model`, `rung` (1 to 3), how many of
#   its candidates `entered` the round and how many `went_on` to the next;
# - PATH_TABLE: the best Validation score so far, `best_validation_score`, at each count of
#   fits spent, `fits_spent`;
# - SEARCH_PROFILE: `candidates`, how many candidates the search tried, and `past_budget`,
#   the warning that the search went past its budget, or None within it.
STAGES_TABLE = "table:search-stages"
RUNGS_TABLE = "table:search-rungs"
PATH_TABLE = "table:search-path"
SEARCH_PROFILE = "profile:search"


@dataclasses.dataclass
class Recorded:
    """What the search's own functions returned during one models step: each stage result
    `search.run_search` gave, and each candidate `run_halving` gave."""

    stages: list[object] = dataclasses.field(default_factory=list)
    halved: list[object] = dataclasses.field(default_factory=list)


def recorded_search(monkeypatch: pytest.MonkeyPatch) -> Recorded:
    """Record what `search.run_search` and the models step's `run_halving` return."""
    recorded = Recorded()
    run_search = search.run_search
    run_halving = steps_explore_search_halving.run_halving

    def searched_and_kept(*args: object, **options: object) -> object:
        stages, candidates = run_search(*args, **options)
        recorded.stages += stages
        return stages, candidates

    def halved_and_kept(*args: object, **options: object) -> object:
        candidates = run_halving(*args, **options)
        recorded.halved += candidates
        return candidates

    monkeypatch.setattr(search, "run_search", searched_and_kept)
    monkeypatch.setattr(steps_explore_search_halving, "run_halving", halved_and_kept)
    return recorded


def path_item(result: StepResult, prefix: str, target: str = "value") -> object:
    """The path's Artifact `prefix` of `target` in the models step's `result`."""
    return artifact_of(result, artifact_id_of(prefix, target)).data


def test_the_kernel_search_draw_uses_only_the_class_target_s_training_rows(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # 642 Training rows give 428 per calibration fold and a cap of 107.
    # The same Split leaves both kinds of number Target at their usual 300.
    model = "approximate_kernel_svm"
    recorded = recorded_search(monkeypatch)
    for kind, expected in [("numeric", 300), ("integer", 300), ("boolean", 107)]:
        folder = tmp_path / kind
        folder.mkdir()
        table = _rote_feature_rows(642, 0)
        if kind == "integer":
            table["value"] = np.rint(table["value"] + 2).astype(int)
        if kind == "boolean":
            table["value"] = np.where(table["value"] > 10, "true", "false")
        inputs = _rote_feature_inputs(folder, table, ["amount", "site"], split_date=None,
                                      kinds={"value": kind})
        inputs.run_file["suite"]["only"] = [model]
        recorded.halved.clear()
        result = searched(inputs)
        draws = [fit.settings["components"] for fit in recorded.halved if fit.model == model]
        card = card_json_of(result, "value", f"{model} (full)")
        settings = {entry["setting"]: entry["value"] for entry in card["settings"]}
        assert settings["components"] == 300, "the plain fit keeps the requested default"
        assert expected in draws, kind
        if kind == "boolean":
            assert all(100 <= count <= expected for count in draws)
            assert len(draws) == len(set(draws))
            assert card["kernel_columns"] == expected
        else:
            assert {"kernel_columns", "fold_iterations", "kernel_column_note"}.isdisjoint(card)


@pytest.mark.parametrize(("requested", "used"), [
    ({}, 200), ({"rows": 803, "components": 165}, 133), ({"rows": 803, "components": 120}, 120),
])
def test_a_pinned_class_kernel_card_keeps_the_run_file_request_and_caps_its_sample(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, requested: dict[str, int],
        used: int) -> None:
    model = "approximate_kernel_svm"
    table = _rote_feature_rows(1_200, 0)
    table["value"] = np.where(table["value"] > 10, "true", "false")
    inputs = _rote_feature_inputs(tmp_path, table, ["amount"], split_date=None,
                                  kinds={"value": "boolean"})
    inputs.run_file["suite"].update(only=[model], pin={model: {"interactions": 0}},
                                    settings={model: requested})
    run_search = search.run_search
    attempts = []

    def resume(*args: object, fit_pinned: Callable[..., object], **options: object) -> object:
        def old_pin(*pin: object) -> None:
            attempts.append("old")

        def new_pin(*pin: object) -> object:
            attempts.append("new")
            return fit_pinned(*pin)

        options["run_folder"] = tmp_path
        if not attempts:
            # Before the cap, a refused pin was saved with just the shared inputs.
            with pytest.warns(suite_models.SkippedFitWarning, match="Pinned model"):
                run_search(*args, models=options["models"], pinned=options["pinned"],
                           fit_stage=options["fit_stage"], halve=options["halve"],
                           fit_pinned=old_pin, seed=options["seed"], run_folder=tmp_path,
                           input_fingerprint=options["input_fingerprint"],
                           checkpoint_scope=options["checkpoint_scope"])
        return run_search(*args, fit_pinned=new_pin, **options)

    monkeypatch.setattr(search, "run_search", resume)
    for _ in range(2):
        result = searched(inputs)
        board = board_in(result)
        name, = board.loc[~plain_rows(board), "model"]
        card = card_json_of(result, "value", name)
        settings = {entry["setting"]: entry["value"] for entry in card["settings"]}
        assert settings["rows"] == requested.get("rows", 50_000)
        assert settings["components"] == requested.get("components", 300)
        assert card["kernel_columns"] == used
    assert attempts == ["old", "new"]


def test_the_capped_kernel_search_reuses_a_plain_fit_with_a_different_row_limit(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    model = "approximate_kernel_svm"
    table = _rote_feature_rows(600, 0)
    table["value"] = np.where(table["value"] > 10, "true", "false")
    inputs = _rote_feature_inputs(tmp_path, table, ["amount"], split_date=None,
                                  kinds={"value": "boolean"})
    inputs.run_file["suite"].update(only=[model], settings={model: {"rows": 10_000}})
    fits = []
    fit = model_cards.fitted_on_list

    def counted(rows: suite_models.ModelRows, name: str, *args: object,
                **options: object) -> object:
        fits.append(name)
        return fit(rows, name, *args, **options)

    monkeypatch.setattr(steps_explore_search_fits, "fitted_on_list", counted)
    result = searched(inputs)
    assert model not in fits, "10,000 and 50,000 both use all 600 rows and 100 columns"
    assert plain_rows(board_in(result)).all()
    card = card_json_of(result, "value", f"{model} (full)")
    settings = {entry["setting"]: entry["value"] for entry in card["settings"]}
    assert settings["rows"] == 10_000 and settings["components"] == 300
    assert card["kernel_columns"] == 100


@pytest.mark.parametrize(("small_rows", "expected"), [(600, 100), (0, 250)])
def test_kernel_draw_counts_whole_units_in_the_first_round_that_can_fit(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, small_rows: int, expected: int
        ) -> None:
    # A Unit larger than the first limit waits until the second round. If no
    # other Unit fits, the first usable round reads all 1,500 rows.
    limits = (700, 2_000, 3_000)
    monkeypatch.setattr(halving, "RUNG_TRAINING_ROWS", limits)
    monkeypatch.setattr(steps_explore_search_halving, "RUNG_TRAINING_ROWS", limits)
    table = _rote_feature_rows(1_500, 0)
    table.loc[small_rows:1_499, "unit_id"] = "large"
    table["value"] = np.where(table["amount"] % 100 >= 50, "true", "false")
    inputs = _rote_feature_inputs(tmp_path, table, ["amount"], split_date=None,
                                  kinds={"value": "boolean"})
    model = "approximate_kernel_svm"
    # Its first 600 rows hold no relation the Target gate can find, so the gate is off.
    inputs.run_file["suite"].update(only=[model], rounds="off")
    recorded = recorded_search(monkeypatch)
    if small_rows:
        searched(inputs)
    else:
        with pytest.warns(UserWarning, match="round 1 has no Training"):
            searched(inputs)
    draws = [fit.settings["components"] for fit in recorded.halved if fit.model == model]
    assert max(draws) == expected


def test_kernel_draw_counts_added_training_rows_without_merging_distinct_fits(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    model = "approximate_kernel_svm"
    table = _rote_feature_rows(1_200, 0)
    table["value"] = np.where(table["amount"] % 10 == 0, "true", "false")
    inputs = _rote_feature_inputs(tmp_path, table, ["amount"], split_date=None,
                                  kinds={"value": "boolean"})
    inputs.run_file["suite"].update(only=[model], add=["random_oversampling"],
                                    search="default", budget="4 minutes")
    # Give halving a known stage choice. Balancing 1,080 against 120 gives
    # 2,160 fitting rows and a limit of 360, so the default keeps all 300.
    def balanced(*args: object,
                 halve: Callable[[dict[str, dict[str, str]]], list[SearchCandidate]],
                 **kwargs: object) -> tuple[list[SearchStageResult], list[SearchCandidate]]:
        return [], halve({model: {"class_balance": "random_oversampling"}})

    fitted_columns = set()
    kernel = suite_models.Nystroem

    def counted_kernel(**settings: object) -> object:
        fitted_columns.add(settings["n_components"])
        return kernel(**settings)

    monkeypatch.setattr(suite_models, "Nystroem", counted_kernel)
    monkeypatch.setattr(search, "run_search", balanced)
    recorded = recorded_search(monkeypatch)
    with fewer_resamples():
        result = steps_explore_models.models(inputs)
    draws = {fit.settings["components"]: fit.validation_score for fit in recorded.halved}
    assert 300 in draws and max(draws) <= 360
    # Each count drawn is a fit of its own, even where two of them score alike.
    above = {count for count in draws if count > 200}
    assert len(above) >= 2 and above <= fitted_columns
    board = board_in(result)
    assert "random_oversampling" in set(board["class_balance"].astype(str))


# The memory limit on a drawn fit. The search's profile holds `memory_limit`, the sentence on
# the pairs of `rows` and `components` the limit left out of the draw, or that no pair was
# within it. It is absent or None where every pair was within it, and it never goes on
# `skipped`, the fits that failed.


def kernel_memory_limited_to(monkeypatch: pytest.MonkeyPatch, cells: int, classes: int
                             ) -> None:
    """Scale the kernel SVM's stated memory so a fit of `cells` rows times columns, on a
    Target of `classes` classes (1 for a number), is the most the 1 GiB limit allows. A small
    Study then meets the limit a large one does."""
    stated = costs.model_cost_of
    scale = 2**30 / ((3 + classes) * 8 * (cells + 0.5))

    def scaled(model: str, *sizes: object) -> costs.StatedCost:
        cost = stated(model, *sizes)
        if model != "approximate_kernel_svm":
            return cost
        return dataclasses.replace(cost, memory_bytes=cost.memory_bytes * scale)

    monkeypatch.setattr(costs, "model_cost_of", scaled)
    monkeypatch.setattr(steps_explore_search_halving, "model_cost_of", scaled)


def planned_kernel_columns(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """The `components` of each kernel SVM candidate the models step then plans."""
    columns = []
    run_halving = steps_explore_search_halving.run_halving

    def kept(planned: list[halving.HalvingCandidate], *args: object, **options: object
             ) -> list[SearchCandidate]:
        columns.extend(fit.settings["components"] for fit in planned
                       if fit.model == "approximate_kernel_svm")
        return run_halving(planned, *args, **options)

    monkeypatch.setattr(steps_explore_search_halving, "run_halving", kept)
    return columns


@pytest.mark.parametrize(("cells", "most"), [
    pytest.param(None, 300, id="every-pair-within"),
    pytest.param(1_500 * 103, 103, id="upper-boundary"),
    pytest.param(1_500 * 100, 100, id="only-the-fewest-columns"),
    pytest.param(1_500 * 100 - 1, None, id="no-pair-within"),
])
def test_the_kernel_draw_keeps_a_full_fit_within_the_memory_limit_and_its_path_says_so(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, cells: int | None, most: int | None
        ) -> None:
    # Round one reads 700 rows and the last all 1,500. Counting only round one would let
    # through more than twice the columns. Every rows setting reads all 1,500.
    limits = (700, 2_000, 3_000)
    monkeypatch.setattr(halving, "RUNG_TRAINING_ROWS", limits)
    monkeypatch.setattr(steps_explore_search_halving, "RUNG_TRAINING_ROWS", limits)
    if cells is not None:
        kernel_memory_limited_to(monkeypatch, cells, classes=1)
    columns = planned_kernel_columns(monkeypatch)
    inputs = _rote_feature_inputs(tmp_path, _rote_feature_rows(1_500, 0), ["amount"],
                                  split_date=None)
    model = "approximate_kernel_svm"
    # The Target gate is off, since its own sentences name memory too.
    inputs.run_file["suite"].update(only=[model, "shallow_tree"], rounds="off")
    result = searched(inputs)

    if most is None:
        assert columns == []
    else:
        assert columns[0] == most, "the default, within the limit"
    if cells is not None:
        assert all(100 <= count <= most for count in columns)
    card = card_json_of(result, "value", f"{model} (full)")
    settings = {entry["setting"]: entry["value"] for entry in card["settings"]}
    assert settings["components"] == 300, "the plain fit is made as before"
    rungs = path_item(result, RUNGS_TABLE)
    assert "shallow_tree" in set(rungs["model"]), "the other model is still searched"

    profile = path_item(result, SEARCH_PROFILE)
    assert "skipped" not in profile, "the limit is no failed fit"
    said = profile.get("memory_limit")
    inputs.earlier["models"] = result
    _, path = report_explore.model_selection(inputs, report.links_of(inputs, ["amount"]))
    if cells is None:
        assert said is None
        assert "memory" not in path.finding
        return
    assert model in said and "memory" in said
    if most is not None:
        assert "rows" in said and "components" in said
        assert f"1,500 rows can have up to {most} kernel columns" in said
    assert said in path.finding


def test_the_memory_limit_counts_the_rows_class_balancing_adds(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Balancing 1,080 against 120 gives 2,160 fitting rows. The limit allows 150 columns
    # there. Counting only the 1,200 real rows would allow 270.
    model = "approximate_kernel_svm"
    table = _rote_feature_rows(1_200, 0)
    table["value"] = np.where(table["amount"] % 10 == 0, "true", "false")
    inputs = _rote_feature_inputs(tmp_path, table, ["amount"], split_date=None,
                                  kinds={"value": "boolean"})
    inputs.run_file["suite"].update(only=[model], add=["random_oversampling"])

    def balanced(*args: object,
                 halve: Callable[[dict[str, dict[str, str]]], list[SearchCandidate]],
                 **kwargs: object) -> tuple[list[SearchStageResult], list[SearchCandidate]]:
        return [], halve({model: {"class_balance": "random_oversampling"}})

    monkeypatch.setattr(search, "run_search", balanced)
    kernel_memory_limited_to(monkeypatch, 2_160 * 150, classes=2)
    columns = planned_kernel_columns(monkeypatch)
    searched(inputs)
    assert columns[0] == 150
    assert all(100 <= count <= 150 for count in columns)


def test_a_pinned_kernel_fit_keeps_its_run_file_settings_over_the_memory_limit(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    model = "approximate_kernel_svm"
    kernel_memory_limited_to(monkeypatch, 320 * 100, classes=1)
    inputs = _rote_feature_inputs(tmp_path, _rote_feature_rows(320, 0), ["amount"],
                                  split_date=None)
    inputs.run_file["suite"].update(only=[model], pin={model: {"interactions": 0}},
                                    settings={model: {"components": 120}})
    result = searched(inputs)
    board = board_in(result)
    name, = board.loc[~plain_rows(board), "model"]
    fit, = [item.fit for item in result.study_items
            if isinstance(item, ModelToWrite) and item.fit.name == name]
    assert fit.estimator.kernel_columns == 120
    assert path_item(result, SEARCH_PROFILE).get("memory_limit") is None, "no draw to limit"


def test_the_path_holds_each_stage_s_trials_with_intervals_and_each_stand_in_s_choice(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    recorded = recorded_search(monkeypatch)
    result = searched(ungated_interaction_study(tmp_path))
    table = path_item(result, STAGES_TABLE)
    # The Families' choice fits nothing: it reads fits made before it, and the leaderboard
    # names those that decided it.
    stages = [stage for stage in recorded.stages if stage.stage != FAMILY_STAGE]
    assert stages, "the search ran its stages"
    expected = sorted((stage.stage, trial.option, trial.stand_in)
                      for stage in stages for trial in stage.trials)
    assert sorted(zip(table["stage"], table["option"].astype(str), table["stand_in"])) == (
        expected), "every option tried, by each stand-in"
    assert (table["validation_low"] <= table["validation_score"]).all()
    assert (table["validation_score"] <= table["validation_high"]).all()
    chosen = table[table["chosen"].astype(bool)]
    assert sorted(zip(chosen["stage"], chosen["stand_in"], chosen["option"].astype(str))) == (
        sorted((stage.stage, stand_in, option) for stage in stages
               for stand_in, option in stage.choices.items())), "each stand-in's choice"


def test_the_path_counts_the_candidates_entering_each_rung_and_going_on(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    recorded = recorded_search(monkeypatch)
    result = searched(ungated_interaction_study(tmp_path))
    rungs = path_item(result, RUNGS_TABLE)
    assert recorded.halved, "the halving ran"
    for model in {candidate.model for candidate in recorded.halved}:
        reached = [candidate.rung for candidate in recorded.halved if candidate.model == model]
        own = rungs[rungs["model"] == model].sort_values("rung")
        assert len(own), model
        for row in own.itertuples():
            assert row.entered == sum(rung >= row.rung for rung in reached), (model, row.rung)
            assert row.went_on == sum(rung > row.rung for rung in reached), (model, row.rung)
    assert path_item(result, SEARCH_PROFILE)["candidates"] == len(recorded.halved), (
        "the candidates tried, every one the halving scored")


def test_the_path_s_best_score_so_far_only_improves_as_the_fits_are_spent(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    recorded = recorded_search(monkeypatch)
    result = searched(ungated_interaction_study(tmp_path))
    path = path_item(result, PATH_TABLE)
    fits = path["fits_spent"].tolist()
    best = path["best_validation_score"].to_numpy(dtype=float)
    assert len(fits) >= 2
    assert fits[0] >= 1 and all(later > earlier for earlier, later in zip(fits, fits[1:]))
    assert fits[-1] >= len(recorded.halved), "every candidate's fit, spent"
    assert (np.diff(best) <= 0).all(), "a loss: the best so far never rises"
    found = min(candidate.validation_score for candidate in recorded.halved)
    assert best[-1] <= found + 1e-9, "the best found at the end"


def budgeted_search(folder: Path, monkeypatch: pytest.MonkeyPatch, *, fits: int,
                    training_limit: int, validation_limit: int
                    ) -> tuple[StepInputs, StepResult]:
    """The models step on 300 Training and 300 Validation rows, its budget `fits` fits past
    the stages', the halving's row limits lowered to stand for a larger Study. It searches
    linear_svr alone, whose settings all cost the same, so each fit buys one candidate."""
    limits = (training_limit, 2 * training_limit, 3 * training_limit)
    monkeypatch.setattr(halving, "RUNG_TRAINING_ROWS", limits)
    monkeypatch.setattr(steps_explore_search_halving, "RUNG_TRAINING_ROWS", limits)
    monkeypatch.setattr(halving, "RUNG_VALIDATION_ROWS", validation_limit)
    inputs = _rote_feature_inputs(folder, _rote_feature_rows(300, 0), ["amount"],
                                  split_date=None)
    inputs.run_file["suite"]["only"] = ["linear_svr"]
    # One Predictor leaves no interactions, and every list that keeps it is the full list, so
    # no stage has two options to compare and the halving has the whole budget.
    with fewer_resamples():
        result = search_with_fits_at(inputs, fits)()
    assert path_item(result, STAGES_TABLE).empty
    return inputs, result


@pytest.mark.parametrize(("training_limit", "validation_limit", "expected"), [
    pytest.param(300, 300, 14, id="every-round-repeats"),
    pytest.param(300, 299, 12, id="last-round-scores-more-validation-rows"),
    pytest.param(299, 300, 9, id="more-training-rows-than-the-first-limit"),
])
def test_the_budget_buys_candidates_at_the_fits_their_rounds_make(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, training_limit: int,
        validation_limit: int, expected: int) -> None:
    # 14 fits buy 14 candidates at 1 fit each, 12 at 1 + 1/9, or 9 at 1 + 1/3 + 1/9.
    _, result = budgeted_search(tmp_path, monkeypatch, fits=14, training_limit=training_limit,
                                validation_limit=validation_limit)
    assert path_item(result, SEARCH_PROFILE)["candidates"] == expected
    rungs = path_item(result, RUNGS_TABLE)
    assert rungs.loc[rungs["rung"] == 1, "entered"].sum() == expected


def test_a_round_the_budget_does_not_pay_for_fits_no_model(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fitted_choice = steps_explore_search_fits._fitted_choice
    settings_loss = steps_explore_search_halving._settings_loss
    fits_made = 0
    fits_by_score = []

    def counted_fit(*args: object) -> object:
        nonlocal fits_made
        fits_made += 1
        return fitted_choice(*args)

    def counted_score(*args: object) -> object:
        before = fits_made
        loss = settings_loss(*args)
        fits_by_score.append(fits_made - before)
        return loss

    patch_where_read(monkeypatch, "_fitted_choice", counted_fit)
    monkeypatch.setattr(steps_explore_search_halving, "_settings_loss", counted_score)
    _, result = budgeted_search(tmp_path, monkeypatch, fits=14, training_limit=300,
                                validation_limit=300)
    entered = path_item(result, RUNGS_TABLE).set_index("rung")["entered"]
    assert entered.to_dict() == {1: 14, 2: 5, 3: 2}
    assert len(fits_by_score) == 21, "a score asked for each candidate in each round"
    # The default's score can come from the plain fit, made before the halving.
    assert sum(fits_by_score[:14]) in (13, 14)
    assert sum(fits_by_score[14:]) == 0, "the later rounds read their scores again"


def test_the_path_says_how_its_fits_spent_differ_from_the_fits_the_budget_pays_for(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    inputs, result = budgeted_search(tmp_path, monkeypatch, fits=5, training_limit=300,
                                     validation_limit=300)
    inputs.earlier["models"] = result
    _, path, _ = report_explore.model_selection(inputs, report.links_of(inputs, ["amount"]))
    said = " ".join(path.finding.split())
    assert "The graph counts every Validation score the search asked for" in said
    sentences = re.split(r"(?<=[.])\s+", said)
    assert any("budget" in sentence and "fit" in sentence and
               re.search(r"\b(again|repeat\w*|already)\b", sentence)
               for sentence in sentences), "what the budget doesn't pay for"
    count = path_item(result, SEARCH_PROFILE)["candidates"]
    assert f"Choosing the best of {count} candidates on the Validation part" in said


def test_a_search_past_its_budget_carries_the_warning_into_its_path(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    budget_warning = search.past_budget_warning
    hours = 10 * search.SECONDS_IN_A_MINUTE * search.MINUTES_IN_AN_HOUR
    monkeypatch.setattr(search, "past_budget_warning",
                        lambda minutes, seconds: budget_warning(minutes, seconds + hours))
    with pytest.warns(UserWarning, match="past its budget"):
        result = searched(ungated_interaction_study(tmp_path))
    warned = path_item(result, SEARCH_PROFILE)["past_budget"]
    assert warned is not None and warned.startswith("The search took 6"), warned
    assert "past its budget of 2 minutes" in warned


def test_a_search_within_its_budget_carries_no_warning(tmp_path: Path) -> None:
    result = searched(ungated_interaction_study(tmp_path))
    assert path_item(result, SEARCH_PROFILE)["past_budget"] is None


# --- A search fit whose chances are missing: skipped, not a stop ------------------------------


def class_study(folder: Path, *, noise: float = 0.8) -> StepInputs:
    """A Target of three classes that `staff` sorts exactly at zero noise. With the default
    noise the multinomial Logit fits and predicts every chance."""
    table = _rote_feature_rows(320, 0)
    rng = np.random.default_rng(91)
    staff = rng.normal(size=len(table))
    table["staff"] = staff
    noisy = staff + rng.normal(scale=noise, size=len(table))
    table["value"] = np.select([noisy < -0.5, noisy < 0.5], ["low", "middle"], "high")
    inputs = _rote_feature_inputs(folder, table, ["staff", "site"], split_date=None,
                                  kinds={"value": "categorical"})
    inputs.run_file["suite"]["add"] = ["multinomial_logit"]
    return inputs


def search_fits_predict_missing_chances(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make each of the search's own multinomial Logit fits (its list named "search") predict
    a missing chance for every row, as the multinomial Logit does on a Target its Predictors
    sort exactly (scikit-learn's wine data); the plain fit's chances stay as they are."""
    rows = list(suite_models.MODELS)
    place = [row.name for row in rows].index("multinomial_logit")
    plain = rows[place]

    def predict(fit: suite_models.FittedModel, model_rows: suite_models.ModelRows,
                positions: np.ndarray) -> np.ndarray:
        chances = plain.predict(fit, model_rows, positions)
        if fit.predictor_set == "search":
            return np.full(np.shape(chances), np.nan)
        return chances
    rows[place] = dataclasses.replace(plain, predict=predict)
    monkeypatch.setattr(suite_models, "MODELS", tuple(rows))


@pytest.mark.scaling
@pytest.mark.slow
def test_validation_keeps_reasons_without_each_refused_models_predictions(
        monkeypatch: pytest.MonkeyPatch) -> None:
    rows = model_rows("categorical")
    baseline = suite_models.fit_baseline(rows, "full")
    logit = suite_models.fit_multinomial_logit(rows, "full")
    search_fits_predict_missing_chances(monkeypatch)

    def job_at(count: int) -> Callable[[], object]:
        fits = [dataclasses.replace(logit, name=f"variant {i}", predictor_set="search")
                for i in range(count)]

        def score() -> None:
            scores = suite_models.validation_scores_of([baseline, *fits], rows, 7)
            assert len(scores.refusals) == count
            assert list(scores.predictions) == [baseline.name]

        return score

    with fewer_resamples():
        scaling.check_peak_flat(job_at, (2, 16))


def trials_of(result: StepResult, stand_in: str) -> pd.DataFrame:
    """The search stages table's rows of `stand_in`, in a fixed order."""
    table = path_item(result, STAGES_TABLE)
    own = table[table["stand_in"] == stand_in].astype({"option": str})
    return own.sort_values(["stage", "option"]).reset_index(drop=True)


def path_text(result: StepResult) -> str:
    """Everything the search's path Artifacts say: their captions and their data."""
    items = [artifact_of(result, artifact_id_of(prefix, "value"))
             for prefix in (STAGES_TABLE, RUNGS_TABLE, PATH_TABLE, SEARCH_PROFILE)]
    return "\n".join(f"{item.caption}\n{item.data}" for item in items)


def assert_missing_chance_reason(evidence: str) -> None:
    """The reader can tell why the model couldn't be scored."""
    reason = evidence.lower()
    assert "chance" in reason and ("missing" in reason or "no chance" in reason), evidence
    assert "scor" in reason, evidence


@pytest.mark.parametrize("setting", ["off", "default"])
def test_a_plain_fit_with_missing_chances_is_refused_while_other_models_score(
        tmp_path: Path, setting: str) -> None:
    inputs = class_study(tmp_path, noise=0.0)
    inputs.run_file["suite"]["only"] = ["multinomial_logit", "shallow_tree"]
    result = searched(inputs, setting)
    logit = "multinomial_logit (full)"
    for label in ("low", "middle", "high"):
        board = board_in(result, f"value-{label}").set_index("model")
        assert board.index.is_unique
        refused = board.loc[logit]
        assert refused["plain_fit"] and pd.isna(refused["auc"])
        assert not refused["checked_on_confirmation"]
        assert_missing_chance_reason(refused["refusal"])
        assert board.loc[["baseline (full)", "shallow_tree (full)"], "auc"].notna().all()
    card = card_json_of(result, "value", logit)
    assert_missing_chance_reason(json.dumps(card))
    assert card["importances"]["table"] == []
    assert_missing_chance_reason(card["importances"]["not_measured"])


def test_a_missing_chance_excludes_a_fit_from_interactions_segments_and_confirmation(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    inputs = rare_class_inputs(tmp_path)
    inputs.run_file["combinations"] = [STAFF_BY_SITE]
    inputs.run_file["suite"]["only"] = ["logit", "shallow_tree"]
    predict = DecisionTreeClassifier.predict_proba
    fit = DecisionTreeClassifier.fit
    refitted = []

    def fit_tree(tree: DecisionTreeClassifier, *args: object, **kwargs: object
                 ) -> DecisionTreeClassifier:
        if "models" in inputs.earlier:
            refitted.append(tree)
        return fit(tree, *args, **kwargs)

    def one_missing(tree: DecisionTreeClassifier, matrix: np.ndarray) -> np.ndarray:
        chances = predict(tree, matrix)
        chances[0, 1] = np.nan
        return chances

    monkeypatch.setattr(DecisionTreeClassifier, "predict_proba", one_missing)
    monkeypatch.setattr(DecisionTreeClassifier, "fit", fit_tree)
    results = through_confirmation(inputs)
    board = board_in(results["models"]).set_index("model")
    assert_missing_chance_reason(board.at["shallow_tree (full)", "refusal"])
    confirmed = artifact_of(results["confirmation"],
                            artifact_id_of("table:confirmation-scores", "value")).data
    assert "logit (full)" in set(confirmed["model"])
    assert not confirmed["model"].str.startswith("shallow_tree").any()
    assert not refitted, "Segments and Confirmation skip a refused plain fit before fitting"


@pytest.mark.parametrize("last_round", [1, 2])
def test_a_halving_refusal_counts_the_candidate_and_its_last_round(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, last_round: int) -> None:
    inputs = class_study(tmp_path)
    inputs.run_file["suite"]["only"] = ["multinomial_logit"]
    run_halving = steps_explore_search_halving.run_halving
    attempts = []

    def fit(model: str, choices: dict, settings: dict, train: np.ndarray,
            valid: np.ndarray) -> tuple[float, tuple[float, float]] | suite_models.ScoreRefusal:
        attempts.append(model)
        if len(attempts) == last_round:
            return suite_models.ScoreRefusal(reason="Missing chances on Validation.")
        return 1.0, (0.0, 2.0)

    def halve(*args: object, **options: object) -> object:
        return run_halving(*args, **{**options, "fit": fit})

    monkeypatch.setattr(steps_explore_search_halving, "run_halving", halve)
    result = searched(inputs)
    assert attempts == ["multinomial_logit"] * last_round
    profile = path_item(result, SEARCH_PROFILE)
    assert profile["candidates"] == 1
    assert any(f"round {last_round}" in line and "Missing chances" in line
               for line in profile["skipped"])
    rounds = path_item(result, RUNGS_TABLE)
    assert rounds["model"].tolist() == attempts
    assert rounds["rung"].tolist() == list(range(1, last_round + 1))
    assert rounds["entered"].tolist() == [1] * last_round
    assert rounds["went_on"].tolist() == [1] * (last_round - 1) + [0]


def test_a_search_fit_that_predicts_missing_chances_is_skipped_not_a_stop(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "every").mkdir()
    (tmp_path / "missing").mkdir()
    every = searched(class_study(tmp_path / "every"))
    search_fits_predict_missing_chances(monkeypatch)
    result = searched(class_study(tmp_path / "missing"))
    board = board_in(result, "value-low")
    assert "multinomial_logit (full)" in set(board["model"]), "the plain fit, still ranked"
    assert board["auc"].notna().all(), "every candidate ranked was scored"
    logit = trials_of(result, "multinomial_logit")
    assert logit["validation_score"].notna().all()
    before = trials_of(every, "multinomial_logit")
    assert len(logit) < len(before), "the stand-in's trial with missing chances, skipped"
    kept = set(zip(logit["stage"], logit["option"]))
    assert kept < set(zip(before["stage"], before["option"]))
    pd.testing.assert_frame_equal(trials_of(result, search.TREE_STAND_IN),
                                  trials_of(every, search.TREE_STAND_IN))
    baseline = board_in(every, "value-low").query("model == 'baseline (full)'")
    pd.testing.assert_frame_equal(board.query("model == 'baseline (full)'")
                                  .drop(columns=["slot"]).reset_index(drop=True),
                                  baseline.drop(columns=["slot"]).reset_index(drop=True))
    search_path_text = path_text(result)
    assert "multinomial" in search_path_text and "missing" in search_path_text, (
        "the search's path says which fit it skipped, and why")
    assert_missing_chance_reason(search_path_text)


# --- Model cards: every stage's choice, and the exact refit from a card -----------------------


# A searched model's card, as its JSON copy holds it, beyond what `test_model_cards` reads:
# - `dataset`, the Clean dataset's folder name, whose columns `model_cards.design_of` reads;
# - `choices`, the choice at each stage of the search (`search.stage_options_of`'s stages), by
#   stage, as the leaderboard's columns name it;
# - `interactions`, one `{"name", ...}` per interaction feature the model reads, and `features`,
#   one `{"name", ...}` per rote feature, with the values fitted on Training it replays with.
# `model_cards.design_of(card, columns)` rebuilds, from the Clean dataset's `columns` and the
# card alone, the rows the model read; `model_cards.refit_of(card, rows)` fits the card's
# model again on them at its recorded choices, never searching again.


def card_json_of(result: StepResult, target: str, name: str) -> dict[str, object]:
    """The Model card of the fit `name`, such as "ols (full)", as its JSON copy holds it."""
    card = artifact_of(result, card_id_of(target, name))
    return json.loads(json.dumps(card.data, allow_nan=False))


def test_each_searched_card_records_every_stage_s_choice_as_the_leaderboard_ranks_it(
        tmp_path: Path) -> None:
    result = searched(ungated_interaction_study(tmp_path))
    board = board_in(result)
    assert (~plain_rows(board)).any(), "the search's candidates, carded"
    for row in board.to_dict("records"):
        card = card_json_of(result, "value", str(row["model"]))
        for stage in search.stage_options_of("numeric"):
            assert str(card["choices"][stage]) == str(row[stage]), (row["model"], stage)
        # The stage's choice caps the interactions read ("10", up to ten): the study may make
        # fewer. Each entry's `made` names the Predictors it makes, such as "<name>=<level>".
        read = card["interactions"]
        assert len(read) <= int(row["interactions"]), row["model"]
        made = [column for entry in read for column in entry["made"]]
        assert all(entry["made"] for entry in read), row["model"]
        predictors = [entry["name"] for entry in card["predictors"]]
        assert set(made) <= set(predictors), row["model"]


def rote_feature_study(folder: Path) -> StepInputs:
    """A number Target with a many-level category, dates and lags: rote features to replay."""
    table = _rote_feature_rows(320, 1)
    return _rote_feature_inputs(folder, table, ["site", "vendor", "amount", "reading_0"],
                                named=True)


def smote_study(folder: Path) -> StepInputs:
    """A rare yes whose Logit is pinned to SMOTE: a class-balanced fit to replay."""
    inputs = rare_class_inputs(folder)
    inputs.run_file["suite"]["add"] = ["smote"]
    inputs.run_file["suite"]["pin"] = {"logit": {"weights": "smote"}}
    return inputs


def curved_target(latent: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """A Target that bends with three hidden numbers, plus noise. It isn't skewed, so no
    quantile regression is fitted for its intervals, which is slow on such alike columns."""
    first, second, third = latent.T
    return np.sin(1.5 * first) + second * third + rng.normal(scale=0.3, size=len(latent))


def neighbour_study(folder: Path, table: pd.DataFrame, columns: dict[str, np.ndarray],
                    target: np.ndarray, *, kind: str = "numeric") -> StepInputs:
    """An explore run on `columns` that fits kNN alone beside the baseline, the Target gate and
    the interactions off."""
    table = table.assign(**columns, value=target)
    inputs = _rote_feature_inputs(folder, table, list(columns), split_date=None,
                                  kinds={"value": kind})
    inputs.run_file["suite"].update(only=["knn"], rounds="off", interactions=0)
    return inputs


def mixed_study(folder: Path) -> StepInputs:
    """Three hidden numbers seen through 20 columns, each at its own scale,
    beside a category and the nine 0/1 columns of a ten-level batch, which blur the distances.
    A batch moves the Target a little, so elastic net keeps some of those. kNN is clearly best
    on the few principal components."""
    table = _rote_feature_rows(800, 0)
    rng = np.random.default_rng(37)
    latent = rng.normal(size=(len(table), 3))
    mixed = latent @ rng.normal(size=(3, 20)) + 0.02 * rng.normal(size=(len(table), 20))
    columns = {f"reading_{place}": mixed[:, place] * 10.0 ** (place % 7 - 3)
               for place in range(20)}
    batch = rng.integers(0, 10, len(table))
    target = curved_target(latent, rng)
    for level in range(1, 10):
        columns[f"flag_{level}"] = (batch == level).astype(float)
        target += (-1) ** level * 0.3 * (batch == level)
    columns["site"] = table["site"].to_numpy()
    return neighbour_study(folder, table, columns, target)


def sheet_study(folder: Path) -> StepInputs:
    """Three hidden numbers seen through 24 columns alone, so the principal
    components hold what the full design does. kNN scores a little better on them, by less
    than the noise."""
    table = _rote_feature_rows(800, 0)
    rng = np.random.default_rng(31)
    latent = rng.normal(size=(len(table), 3))
    mixed = latent @ rng.normal(size=(3, 24)) + 0.02 * rng.normal(size=(len(table), 24))
    return neighbour_study(folder, table, {f"reading_{place}": mixed[:, place]
                                           for place in range(24)},
                           curved_target(latent, rng))


def few_columns_study(folder: Path) -> StepInputs:
    """12 independent columns, each moving the Target."""
    table = _rote_feature_rows(500, 0)
    rng = np.random.default_rng(30)
    drawn = rng.normal(size=(len(table), 12))
    target = drawn[:, ::2].sum(axis=1) + np.sin(2 * drawn[:, 1::2]).sum(axis=1)
    return neighbour_study(folder, table, {f"reading_{place}": drawn[:, place]
                                           for place in range(12)},
                           target + rng.normal(scale=0.5, size=len(table)))


def noise_study(folder: Path, *, kind: str = "numeric", confirmation_signal: float = 0.0
                ) -> StepInputs:
    """24 independent columns the Target never reads on Training and Validation. On
    Confirmation it follows the first by `confirmation_signal`. A boolean Target is whether
    that number is over 0."""
    table = _rote_feature_rows(500, 0)
    rng = np.random.default_rng(30)
    drawn = rng.normal(size=(len(table), 24))
    number = rng.normal(size=len(table))
    number[1000:] += confirmation_signal * drawn[1000:, 0]
    target = number if kind == "numeric" else np.where(number > 0, "true", "false")
    return neighbour_study(folder, table, {f"reading_{place}": drawn[:, place]
                                           for place in range(24)}, target, kind=kind)


# --- A pair with no main effect, of two categories, or with a filled value --------------------


def lone_pair_study(folder: Path, kind: str = "numbers") -> StepInputs:
    """A Target that follows two Predictors only together, the same way in each part: neither
    has a main effect. They are two numbers ("numbers"), the same with a value missing in
    every 17th row and filled ("filled"), or two categories ("categories"). With "nothing",
    the Target is noise."""
    table = _rote_feature_rows(320, 0)
    position = np.arange(len(table))
    table["unit_id"] = (position // 8).astype(str)
    first = np.array([-3, -1, 1, 3])[position % 4]
    second = np.where(position // 4 % 2 == 0, -1, 1)
    noise = np.random.default_rng(14).normal(size=len(table))
    if kind == "categories":
        names = ["site", "vendor"]
        table["site"] = np.where(first > 0, "north", "south")
        table["vendor"] = np.where(second > 0, "acme", "bolt")
        table["value"] = 20 + 5 * np.sign(first) * second + noise
    else:
        names = ["staff", "load"]
        table["staff"] = first.astype(float)
        table["load"] = second.astype(float)
        table["value"] = 20 + (0 if kind == "nothing" else 5) * first * second + noise
    if kind == "filled":
        table.loc[position % 17 == 0, "staff"] = np.nan
    inputs = _rote_feature_inputs(folder, table, names, split_date=None)
    inputs.run_file["suite"].update(rounds="off", interactions=10)
    if kind == "filled":
        inputs.run_file["columns"]["fills"] = {"staff": "median"}
    return inputs


def category_pair_study(folder: Path) -> StepInputs:
    """`lone_pair_study` of two categories."""
    return lone_pair_study(folder, "categories")


def filled_pair_study(folder: Path) -> StepInputs:
    """`lone_pair_study` of two numbers, one with missing values that are filled."""
    return lone_pair_study(folder, "filled")


def interaction_proposals(result: StepResult) -> list[Proposal]:
    """The Proposals of the pairs Validation kept."""
    return [item for item in result.proposals if item.id.startswith("interaction:")]


def accepted_filled_pair_study(folder: Path) -> StepInputs:
    """`filled_pair_study` with each pair Validation kept accepted."""
    inputs = filled_pair_study(folder)
    inputs.run_file["combinations"] = [
        interactions.saved_interaction_of(dataclasses.asdict(item))
        for item in interaction_proposals(searched(inputs))]
    return inputs


def models_text(inputs: StepInputs, result: StepResult) -> str:
    """What the Report's model selection and Predictor sections say of the models step."""
    inputs.earlier["models"] = result
    links = report.links_of(inputs, inputs.run_file["objective"]["targets"][0]["predictors"])
    parts = [*report_explore.model_selection(inputs, links),
             *report_explore.feature_engineering(inputs, links)]
    return " ".join(" ".join(shown("".join([part.finding, part.graph, part.how_we_know,
                                            part.detail])) for part in parts).split())


@pytest.mark.parametrize("kind", ["numbers", "categories", "filled"])
def test_a_pair_with_no_main_effect_is_kept_and_a_searched_model_reads_it(
        tmp_path: Path, kind: str) -> None:
    inputs = lone_pair_study(tmp_path, kind)
    pair = set(inputs.run_file["objective"]["targets"][0]["predictors"])
    result = searched(inputs)

    kept = interaction_proposals(result)
    assert kept, "the planted pair is offered, and proven on Validation"
    assert all(set(item.columns) == pair for item in kept)
    board = board_in(result)
    winner = board.iloc[0]
    assert not winner["plain_fit"], "only a model that reads the pair can predict the Target"
    card = card_json_of(result, "value", str(winner["model"]))
    read = [entry for entry in card["interactions"] if entry["made"]]
    assert read, "the searched model reads the pair"
    predictors = {entry["name"] for entry in card["predictors"]}
    assert {name for entry in read for name in entry["made"]} <= predictors
    plain = board[plain_rows(board)]
    assert winner["median_error"] < plain["median_error"].min() / 2, (
        "and the pair explains the Target")


def models_read(result: StepResult) -> list[dict[str, object]]:
    """Each part's rows the plain fits read, as their Model card counts them."""
    return card_json_of(result, "value", "ols (full)")["left_out"]["parts"]


def test_an_accepted_pair_with_a_filled_value_costs_the_models_no_rows(tmp_path: Path) -> None:
    offered = searched(filled_pair_study(tmp_path / "offered"))
    accepted = searched(accepted_filled_pair_study(tmp_path / "accepted"))
    setup = path_item(accepted, steps_explore.MODELS_PROFILE)
    assert setup["interactions"], "the models read the accepted pair"
    assert models_read(accepted) == models_read(offered)


def test_a_target_of_pure_noise_keeps_no_pair(tmp_path: Path) -> None:
    result = searched(lone_pair_study(tmp_path, "nothing"))
    tested = artifact_of(result, artifact_id_of(INTERACTION_TESTS, "value")).data
    assert len(tested), "the pair was offered and tested"
    assert not tested["kept"].any()
    assert interaction_proposals(result) == []


def refuse_every_replay(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make every interaction one that can't be fitted again."""
    def refused(*_args: object, **_options: object) -> None:
        refuse("The planted reason it can't be fitted.")

    monkeypatch.setattr(interactions, "replay_interaction_of", refused)


def test_a_kept_pair_no_model_could_be_fitted_with_is_named_in_the_report_with_its_reason(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    refuse_every_replay(monkeypatch)
    inputs = lone_pair_study(tmp_path)
    result = searched(inputs)
    assert interaction_proposals(result), "Validation kept the pair"
    text = models_text(inputs, result)
    reason = "The planted reason it can't be fitted."
    assert reason in text
    said = text[max(0, text.index(reason) - 300):text.index(reason)]
    assert "staff" in said and "load" in said, "the reason names the pair it is for"
    assert "The guided search fitted its models without 1 interaction" in said
    assert "was skipped" not in said, "and names it once"
    after = text[text.index(reason):]
    assert "If you accept an interaction below" in after and "If you reject it" in after


def test_a_card_whose_interaction_can_t_be_fitted_again_says_only_why(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    result = searched(lone_pair_study(tmp_path))
    card = card_json_of(result, "value", str(board_in(result).iloc[0]["model"]))
    assert card["design"]["search_interactions"], "the search read the pair"
    columns = open_clean_dataset(tmp_path / str(card["dataset"]))
    refuse_every_replay(monkeypatch)
    with pytest.raises(Refused, match="could not be fitted again") as refusal:
        model_cards.design_of(card, columns)
    said = str(refusal.value)
    assert "The planted reason it can't be fitted." in said
    assert "guided search" not in said and "If you accept" not in said


@pytest.mark.parametrize(("kind", "warned"), [("categories", True), ("numbers", False)])
def test_the_report_says_an_accepted_category_pair_s_rare_levels_are_read_as_one(
        tmp_path: Path, kind: str, warned: bool) -> None:
    inputs = lone_pair_study(tmp_path, kind)
    result = searched(inputs)
    said = "fewer than 100 Training rows as one level" in models_text(inputs, result)
    assert said == warned


def test_the_screen_s_caption_names_no_pair_that_did_not_qualify(tmp_path: Path) -> None:
    result = searched(lone_pair_study(tmp_path), "off")
    screen = artifact_of(result, artifact_id_of(INTERACTION_SCREEN, "value"))
    assert screen.data["rank"].notna().all()
    assert "did not qualify" not in screen.caption
    assert "A fast_score of 0 means" in screen.caption


@pytest.mark.parametrize("kind", ["numbers", "categories", "filled"])
def test_a_kept_pair_asks_each_stand_in_for_one_more_choice(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str) -> None:
    recorded = recorded_search(monkeypatch)
    searched(lone_pair_study(tmp_path, kind))
    (stage,) = [stage for stage in recorded.stages if stage.stage == "interactions"]
    assert stage.options == ["0", "10"]
    tried = [(trial.stand_in, trial.option) for trial in stage.trials]
    stand_ins = {stand_in for stand_in, _ in tried}
    assert sorted(tried) == sorted((stand_in, option) for stand_in in stand_ins
                                   for option in ("0", "10")), "with the pair, and without it"


STUDIES = {"interactions": interaction_study, "rote features": rote_feature_study,
           "smote": smote_study, "reduced neighbours": mixed_study,
           "a pair of categories": category_pair_study, "a filled pair": filled_pair_study,
           "an accepted filled pair": accepted_filled_pair_study}


@pytest.mark.parametrize("study", list(STUDIES))
def test_each_card_s_design_and_refit_give_its_saved_model_s_predictions(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, study: str) -> None:
    result = searched(STUDIES[study](tmp_path))
    saved = [item for item in result.study_items if isinstance(item, ModelToWrite)]
    assert saved, "the models step hands its fits to the runner to save"

    def searched_again(*_args: object, **_options: object) -> None:
        raise AssertionError("a refit fits the card's choices, never a new search")

    monkeypatch.setattr(search, "run_search", searched_again)
    monkeypatch.setattr(steps_explore_search_halving, "run_halving", searched_again)
    for item in saved:
        card = card_json_of(result, item.target, item.fit.name)
        columns = open_clean_dataset(tmp_path / str(card["dataset"]))
        design = model_cards.design_of(card, columns)
        if item.fit.row == "baseline":  # the baseline reads no Predictor of its list
            assert item.fit.predictors == [], item.fit.name
        else:
            assert design.predictor_sets[item.fit.predictor_set] == item.fit.predictors
        positions = np.flatnonzero(design.part >= 0)
        assert len(positions), item.fit.name
        refit = model_cards.refit_of(card, design)
        np.testing.assert_allclose(
            suite_models.predictions_of(refit, design, positions),
            suite_models.predictions_of(item.fit, design, positions),
            rtol=1e-9, atol=1e-12, err_msg=item.fit.name)
        longest = max(lists_in(card), key=len, default=[])
        assert len(longest) < len(positions) / 10, f"{item.fit.name}: no list as long as rows"


# --- A stopped search carries on from its Checkpoints -----------------------------------------


class StoppedSearch(Exception):
    """A person's interrupt, in the middle of the guided search."""


@dataclasses.dataclass
class StageFits:
    """How many stage fits the guided search made while `stage_fits_counted` ran."""

    made: int = 0


@contextlib.contextmanager
def stage_fits_counted(stop_after: int | None = None) -> Iterator[StageFits]:
    """Count each stage fit `search.run_search` makes for as long as the block runs, stopping
    the search (`StoppedSearch`) after `stop_after` of them, when given."""
    counted = StageFits()
    real = search.run_search

    def counting(*args: object, fit_stage: Callable[..., object], **kwargs: object) -> object:
        def fit_and_count(*fit_args: object) -> object:
            if counted.made == stop_after:
                raise StoppedSearch(f"stopped mid-search after {stop_after} stage fits")
            counted.made += 1
            return fit_stage(*fit_args)
        return real(*args, fit_stage=fit_and_count, **kwargs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(search, "run_search", counting)
        yield counted


def searching_run(folder: Path, monkeypatch: pytest.MonkeyPatch,
                  make_study: Callable[[Path], StepInputs] = ungated_interaction_study
                  ) -> tuple[Run, Path]:
    """A new explore run in a new Study at `folder`, on the Clean dataset `make_study` makes
    there: a Workflow of explore's read step, a pruning step that prunes nothing and explore's
    models step, which searches within SMALL_BUDGET and stops for no Decision. Its run folder
    too."""
    run = eh.new_study(folder).new_run("explore", "search")
    run_folder = folder / "run-explore-search-1"
    made = make_study(folder).run_file
    content = run_file.read_run_file(run_folder / "run.json")
    for section in ("objective", "inputs", "columns", "suite"):
        content[section] = made[section]
    content["suite"].update(search="default", budget=SMALL_BUDGET)
    run_file.write_run_file(content, run_folder / "run.json")
    explore = workflows.WORKFLOWS["explore"]
    read_step, models_step = (
        dataclasses.replace(step, decision=False) for step in explore.steps
        if step.function in (steps_explore_dataset.clean_dataset_and_objective,
                             steps_explore_models.models))

    def collinearity_and_pruning(inputs: StepInputs) -> StepResult:
        return StepResult()

    pruning = Step(function=collinearity_and_pruning, title="Prune nothing",
                   reads=("objective",))
    monkeypatch.setitem(workflows.WORKFLOWS, "explore", Workflow(
        name="explore", start_materials=("synthetic data",), end_goal="a stub Report",
        steps=(read_step, pruning, models_step), report=stub_report,
        report_reads=("objective", "decisions")))
    return run, run_folder


def change_budget(run_folder: Path, budget: str) -> None:
    """Set the Run file's `suite.budget` in `run_folder` to `budget`."""
    content = run_file.read_run_file(run_folder / "run.json")
    content["suite"]["budget"] = budget
    run_file.write_run_file(content, run_folder / "run.json")


def test_a_resumed_search_makes_only_the_stage_fits_not_made_before_its_stop(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    unstopped, _ = searching_run(tmp_path / "unstopped", monkeypatch)
    with fewer_resamples(), stage_fits_counted() as whole:
        unstopped.go()
    assert whole.made > 2, "a search of more stage fits than it stops after"
    run, _ = searching_run(tmp_path / "stopped", monkeypatch)
    with fewer_resamples():
        with (stage_fits_counted(stop_after=2) as before,
              pytest.raises(StoppedSearch, match="mid-search")):
            run.go()
        with stage_fits_counted() as after:
            run.go()
    assert before.made == 2
    assert after.made == whole.made - before.made, "the fits made before the stop, kept"


def test_a_changed_input_no_stage_fit_reads_makes_none_again(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # D13: each fit is kept under its own design, not under the models step's fingerprint.
    run, run_folder = searching_run(tmp_path, monkeypatch)
    with fewer_resamples():
        with stage_fits_counted() as first:
            run.go()
        content = run_file.read_run_file(run_folder / "run.json")
        content["objective"]["targets"][0]["notes"] = "Read again; no fit reads these notes."
        run_file.write_run_file(content, run_folder / "run.json")
        with stage_fits_counted() as changed:
            run.go()
    assert first.made > 0
    assert changed.made == 0, "every stage fit's design is as it was: each one read back"


def test_an_input_changed_back_reads_back_every_stage_fit_made_before_its_change(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run, run_folder = searching_run(tmp_path, monkeypatch)
    with fewer_resamples():
        with stage_fits_counted() as first:
            run.go()
        change_budget(run_folder, "3 minutes")
        run.go()
        change_budget(run_folder, SMALL_BUDGET)
        with stage_fits_counted() as changed_back:
            run.go()
    assert first.made > 0
    assert changed_back.made == 0, "each stage fit of the first budget, read back"


# --- The Target gate: a warning before the search --------------------------------------------


# The gate's record, one for each Target the gate looked at (`artifact_id_of(TARGET_GATE,
# target)`), its data the fields of `target_gate.TargetGate`: `measure`, `copies`, `seed`,
# `baseline`, `linear`, `neighbours`, `at_least_as_good`, `p` and `why_not`, and for the rows
# shuffled inside each Unit `at_least_as_good_within`, `p_within` and `why_not_within`. A Target
# the gate didn't look at (`suite.rounds` or `suite.search` is "off") has none. A failed
# check is a warning in the Report: the Target is searched all the same.
TARGET_GATE = "profile:target-gate"


def gate_study(folder: Path, *, signal: float = 0.0, confirmation_signal: float | None = None,
               kind: str = "numeric", unit_rows: int = 4, one_value_a_unit: bool = False
               ) -> StepInputs:
    """A Target of noise plus `signal` times `staff`, in dollars, beside `load`, which never
    moves it. On the Confirmation part the signal is `confirmation_signal`, where given. A
    boolean Target is whether that number is over 0. Each Unit has `unit_rows` rows, all with
    the Target of its first where `one_value_a_unit`. `pay`, a column for a second Target,
    follows `staff` in every part."""
    table = _rote_feature_rows(320, 0)
    rng = np.random.default_rng(51)
    table["staff"] = rng.normal(size=len(table))
    table["load"] = rng.normal(size=len(table))
    signals = np.full(len(table), signal)
    if confirmation_signal is not None:
        signals[640:] = confirmation_signal
    number = signals * table["staff"] + rng.normal(size=len(table))
    if one_value_a_unit:
        number = np.repeat(number.to_numpy()[::unit_rows], unit_rows)
    table["pay"] = 2.0 * table["staff"] + rng.normal(size=len(table))
    table["value"] = number if kind == "numeric" else np.where(number > 0, "true", "false")
    table["unit_id"] = (np.arange(len(table)) // unit_rows).astype(str)
    inputs = _rote_feature_inputs(folder, table, ["staff", "load"], split_date=None,
                                  kinds={"value": kind})
    inputs.run_file["objective"]["targets"][0]["units"] = "dollars"
    return inputs


def gate_record(result: StepResult, target: str = "value") -> dict[str, object] | None:
    """The gate's record of `target` in the models step's `result`, or None."""
    found = artifact_of(result, artifact_id_of(TARGET_GATE, target), missing_ok=True)
    return None if found is None else found.data


def was_searched(result: StepResult, target: str = "value") -> bool:
    """Whether `target` has a search path. Its leaderboard has searched fits only then, and
    may have none: a search that keeps every plain choice adds no fit."""
    path = artifact_of(result, artifact_id_of(SEARCH_PROFILE, target), missing_ok=True)
    has_fits = not plain_rows(board_in(result, target)).all()
    assert path is not None or not has_fits, "a searched fit came without a search path"
    return path is not None


def assert_both_tests_failed(record: dict[str, object]) -> None:
    """Neither of the gate's two tests found evidence, and the record keeps both p-values."""
    assert record["p"] > shuffle_test.ALPHA
    assert record["p_within"] > shuffle_test.ALPHA


@pytest.mark.parametrize("kind", ["numeric", "boolean"])
def test_a_target_that_fails_the_gate_is_searched_as_without_it_and_keeps_its_evidence(
        tmp_path: Path, kind: str) -> None:
    found = {}
    for rounds in ("gate", "off"):
        (tmp_path / rounds).mkdir()
        inputs = gate_study(tmp_path / rounds, kind=kind)
        inputs.run_file["suite"]["only"] = ["ols" if kind == "numeric" else "logit"]
        found[rounds] = searched(at_level(inputs, rounds))
    record = gate_record(found["gate"])
    assert record is not None, "the check's result stays in the record"
    assert_both_tests_failed(record)
    assert gate_record(found["off"]) is None
    assert path_item(found["gate"], SEARCH_PROFILE)["candidates"] > 0
    pd.testing.assert_frame_equal(board_in(found["gate"]), board_in(found["off"]))


def test_a_planted_relation_passes_the_gate_and_is_searched(tmp_path: Path) -> None:
    result = searched(gate_study(tmp_path, signal=2.0))
    record = gate_record(result)
    assert record is not None
    assert record["p"] <= shuffle_test.ALPHA
    # The search's best fit here is the plain fit itself, which adds no leaderboard row
    # (`_searched_fits_of`), so its path shows that it ran, not `was_searched`.
    assert path_item(result, SEARCH_PROFILE)["candidates"] > 0
    assert len(path_item(result, STAGES_TABLE)) > 0, "the search scored its stages' options"


def test_a_relation_every_unit_repeats_passes_the_gate_and_is_searched(tmp_path: Path) -> None:
    # Every Unit of `interaction_study` has the same Predictor rows, so a swap of whole Units
    # changes almost nothing.
    result = searched(interaction_study(tmp_path))
    record = gate_record(result)
    assert record is not None
    assert record["p"] > shuffle_test.ALPHA
    assert record["p_within"] <= shuffle_test.ALPHA
    assert path_item(result, SEARCH_PROFILE)["candidates"] > 0


@pytest.mark.parametrize("kind", ["numeric", "boolean"])
def test_the_gate_reads_the_training_and_validation_rows_and_moves_whole_units(
        tmp_path: Path, kind: str) -> None:
    inputs = gate_study(tmp_path, signal=0.1, kind=kind)
    columns = open_clean_dataset(tmp_path / "clean-orders-1",
                                 ["staff", "load", "value", "unit_id"])
    design = np.column_stack([columns["staff"], columns["load"]]).astype(float)
    values = columns["value"].to_numpy()
    expected = target_gate.target_gate_of(
        "value", kind, training_design=design[:320], training_values=values[:320],
        validation_design=design[320:640], validation_values=values[320:640],
        seed=steps_explore.SEED, units=np.arange(320) // 4)
    record = gate_record(searched(inputs))
    assert record is not None
    for name in ("measure", "copies", "seed", "at_least_as_good", "at_least_as_good_within",
                 "why_not", "why_not_within"):
        assert record[name] == getattr(expected, name), name
    for name in ("baseline", "linear", "neighbours", "p", "p_within"):
        assert record[name] == pytest.approx(getattr(expected, name)), name


def test_no_confirmation_value_changes_the_gate_s_record(tmp_path: Path) -> None:
    records = []
    for name, confirmation_signal in (("noise", 0.0), ("signal", 5.0)):
        (tmp_path / name).mkdir()
        records.append(gate_record(searched(gate_study(
            tmp_path / name, confirmation_signal=confirmation_signal))))
    assert records[0] is not None
    assert records[0] == records[1]


def test_a_gated_run_repeats_exactly(tmp_path: Path) -> None:
    results = []
    for name in ("first", "second"):
        (tmp_path / name).mkdir()
        results.append(searched(gate_study(tmp_path / name, signal=2.0)))
    first, second = results
    assert gate_record(first) is not None
    assert gate_record(first) == gate_record(second)
    pd.testing.assert_frame_equal(board_in(first), board_in(second))


def test_the_gate_checks_nothing_where_there_is_no_search(tmp_path: Path) -> None:
    (tmp_path / "default").mkdir()
    (tmp_path / "off").mkdir()
    assert gate_record(searched(gate_study(tmp_path / "default"))) is not None
    assert gate_record(searched(gate_study(tmp_path / "off"), "off")) is None


def test_a_target_the_gate_cannot_check_says_why_and_is_searched(tmp_path: Path) -> None:
    # Two Units a part have too few orders, and one Target value a Unit leaves nothing to
    # shuffle inside it.
    result = searched(gate_study(tmp_path, unit_rows=160, one_value_a_unit=True))
    record = gate_record(result)
    assert record is not None
    assert "Units" in record["why_not"]
    assert "Unit" in record["why_not_within"]
    assert (record["p"], record["p_within"]) == (None, None)
    assert path_item(result, SEARCH_PROFILE)["candidates"] > 0


def test_a_filled_predictor_and_a_category_enter_the_gate_with_no_cell_missing(
        tmp_path: Path) -> None:
    inputs = interaction_study(tmp_path, with_fill=True)
    inputs.run_file["columns"]["fills"] = {"staff": "median"}
    result = searched(inputs)
    record = gate_record(result)
    assert record is not None
    assert record["why_not"] == ""
    assert np.isfinite([record["baseline"], record["linear"], record["neighbours"]]).all()


def test_a_target_that_fails_the_gate_is_searched_beside_the_model_the_run_file_pins(
        tmp_path: Path) -> None:
    inputs = gate_study(tmp_path)
    inputs.run_file["suite"].update(only=["ols"], pin={"shallow_tree": {"interactions": 0}})
    result = searched(inputs)
    board = board_in(result)
    record = gate_record(result)
    assert record is not None and record["p"] > shuffle_test.ALPHA
    assert path_item(result, SEARCH_PROFILE)["candidates"] > 0
    assert board["model"].str.startswith("shallow_tree").sum() == 1


def test_the_gate_checks_each_target_on_its_own_and_every_one_is_searched(
        tmp_path: Path) -> None:
    inputs = gate_study(tmp_path)
    content = json.loads(json.dumps(inputs.run_file))
    (noise,) = content["objective"]["targets"]
    content["objective"]["targets"].append({**noise, "target": "pay"})
    inputs = dataclasses.replace(inputs, run_file=content)
    inputs.earlier[steps_explore.STEP_TWO] = (
        steps_explore_dataset.clean_dataset_and_objective(inputs))
    result = searched(inputs)
    assert_both_tests_failed(gate_record(result))
    assert gate_record(result, "pay")["p"] <= shuffle_test.ALPHA
    for target in ("value", "pay"):
        assert path_item(result, SEARCH_PROFILE, target)["candidates"] > 0, target


def test_the_run_summary_says_no_search_stopped_where_the_gate_found_nothing(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    given = []

    def kept_report(inputs: StepInputs) -> ReportPlan:
        given.append(inputs)
        return stub_report(inputs)

    run, _ = searching_run(tmp_path, monkeypatch, make_study=gate_study)
    explore = workflows.WORKFLOWS["explore"]
    monkeypatch.setitem(workflows.WORKFLOWS, "explore",
                        dataclasses.replace(explore, report=kept_report))
    with fewer_resamples():
        run.go()
    summary = artifact_of(given[-1].earlier[RUN_RECORD], run_summary.ARTIFACT_ID)
    assert "search stopped" not in summary.caption


# --- What the wider search finds, and what it doesn't ----------------------------------------


# Each kind of Target and its misses with the pair's strength, the noise columns beside the pair
# and the seed of a sample on which both the gate's tests fail and the search finds the pair. It
# doesn't on every sample: of seeds 2 to 16 of the normal one, it found the pair in 5.
PAIR_SAMPLES = {("numeric", "normal"): (1.5, 20, 16), ("numeric", "heavy-tailed"): (1.5, 20, 2),
                ("boolean", "normal"): (1.2, 38, 3)}
# How a number Target's misses are drawn: with a few far rows, or none.
MISSES = {"normal": lambda rng, rows: rng.normal(size=rows),
          "heavy-tailed": lambda rng, rows: rng.standard_t(2, size=rows)}


def pair_study(folder: Path, kind: str, *, only: list[str], related: bool = True,
               misses: str = "normal") -> StepInputs:
    """A Target moved only by the product of `reading_0` and `reading_1`, among columns that
    say nothing, or by no column where not `related`, with the plain fits `only` names and the
    rest of the Target drawn as `misses` says (MISSES)."""
    strength, noise, seed = PAIR_SAMPLES[kind, misses]
    table = _rote_feature_rows(600, 0)
    rng = np.random.default_rng(seed)
    drawn = rng.normal(size=(len(table), 2 + noise))
    number = MISSES[misses](rng, len(table))
    if related:
        number += strength * drawn[:, 0] * drawn[:, 1]
    columns = {f"reading_{place}": drawn[:, place] for place in range(drawn.shape[1])}
    table = table.assign(**columns, value=(
        number if kind == "numeric" else np.where(number > 0, "true", "false")))
    inputs = _rote_feature_inputs(folder, table, list(columns), split_date=None,
                                  kinds={"value": kind})
    inputs.run_file["suite"].update(only=only, interactions=0)
    return inputs


@pytest.mark.parametrize(("kind", "misses"), list(PAIR_SAMPLES))
def test_a_target_held_only_by_a_pair_is_searched_and_its_model_kept(
        tmp_path: Path, kind: str, misses: str) -> None:
    # The gate misses the pair among so many columns, and so does a plain fit that adds the
    # Predictors up. Only the search tries their product.
    model = "ols" if kind == "numeric" else "logit"
    inputs = pair_study(tmp_path, kind, only=[model], misses=misses)
    inputs.run_file["suite"]["interactions"] = 1
    result = searched(inputs)
    assert_both_tests_failed(gate_record(result))
    (judged,) = ruled_out_of(result)["models"]
    assert judged["model"] == model and not judged["dropped"]
    pick = board_in(result).iloc[0]
    assert pick["model"] == judged["fit"] and not pick["plain_fit"]


@pytest.mark.parametrize(("kind", "misses"), list(PAIR_SAMPLES))
def test_a_target_of_pure_noise_is_searched_and_the_baseline_is_its_pick(
        tmp_path: Path, kind: str, misses: str) -> None:
    result = searched(pair_study(tmp_path, kind, only=["gradient_boosting"], related=False,
                                 misses=misses))
    assert_both_tests_failed(gate_record(result))
    assert path_item(result, SEARCH_PROFILE)["candidates"] > 0
    found = ruled_out_of(result)
    assert [row["model"] for row in found["models"] if row["dropped"]] == ["gradient_boosting"]
    assert len(found["cycles"]) == 1, "the lists the search tried, on the record"
    assert board_in(result).dropna(subset="slot")["model"].tolist() == ["baseline (full)"]


def test_where_every_model_is_pinned_the_gate_still_does_not_look(tmp_path: Path) -> None:
    inputs = pair_study(tmp_path, "numeric", only=["gradient_boosting"])
    inputs.run_file["suite"]["pin"] = {"gradient_boosting": {"interactions": 0}}
    assert gate_record(searched(inputs)) is None


# --- The predictors stage: every Predictor unless another list is shown better -----


def predictor_list_study(folder: Path, *, rows_per_part: int, copies: int, noise: int,
                         seed: int) -> StepInputs:
    """A Target linear in three signals, among `copies` near copies of them and `noise`
    Predictors it never reads."""
    table = _rote_feature_rows(rows_per_part, 0)
    rng = np.random.default_rng(seed)
    signals = rng.normal(size=(len(table), 3))
    predictors = {f"signal_{place}": signals[:, place] for place in range(3)}
    for place in range(copies):
        predictors[f"copy_{place}"] = (signals[:, place % 3]
                                       + rng.normal(scale=0.05, size=len(table)))
    for place in range(noise):
        predictors[f"noise_{place}"] = rng.normal(size=len(table))
    table = table.assign(**predictors)
    table["value"] = signals @ np.array([3.0, 2.0, 1.0]) + rng.normal(size=len(table))
    return _rote_feature_inputs(folder, table, list(predictors), split_date=None)


def with_pruning_accepted(inputs: StepInputs) -> StepInputs:
    """`inputs` with the pruning step run and each of its Proposals accepted."""
    pruning = steps_explore_pruning.collinearity_and_pruning(inputs)
    inputs.earlier[steps_explore_models.PRUNING_STEP] = pruning
    inputs.run_file["decisions"] = {proposal.id: dict(ACCEPTED) for proposal in
                                    pruning.proposals}
    return inputs


def tied_lists_study(folder: Path) -> StepInputs:
    """OLS scores a little better on the pruned list, by less than the noise: the copies the
    accepted pruning drops carry nothing new."""
    return with_pruning_accepted(
        predictor_list_study(folder, rows_per_part=240, copies=6, noise=3, seed=3))


def clear_list_study(folder: Path) -> StepInputs:
    """43 Predictors on 60 Training rows: OLS is clearly better on elastic net's list. The
    trees score a little better on it too, by less than the noise."""
    return predictor_list_study(folder, rows_per_part=60, copies=0, noise=40, seed=5)


def predictors_stage_of(recorded: Recorded) -> SearchStageResult:
    """The one predictors stage a recorded search gave."""
    (found,) = [stage for stage in recorded.stages if stage.stage == "predictors"]
    return found


def assert_paired_gains(stage: SearchStageResult) -> None:
    """Each comparison's gain is the "full" list's loss less the alternative's, inside its
    interval, and the alternative is the list with the smallest loss."""
    for made in stage.comparisons:
        losses = {trial.option: trial.validation_score for trial in stage.trials
                  if trial.stand_in == made.stand_in}
        assert made.current == "full"
        assert losses[made.alternative] == min(losses.values())
        assert made.gain == pytest.approx(losses["full"] - losses[made.alternative])
        assert made.gain > 0


SCREEN_NAMES = ("grid", "mutual_information", "relief", "stability")


def screen_giving(name: str, listed: list[str], unconverged_fits: int = 0) -> screens.Screen:
    """A screen's result that offers `listed`, one more Predictor kept before VIF pruning. Its
    evidence judges no Predictor."""
    return screens.Screen(name=name, kept=(*listed, "noise_39"), pruned=tuple(listed),
                          evidence=pd.DataFrame(columns=["predictor", "adjusted p-value"]),
                          unconverged_fits=unconverged_fits)


def planted_screens(monkeypatch: pytest.MonkeyPatch, lists: dict[str, list[str]],
                    unconverged_fits: int = 0) -> None:
    """Make each screen give its list in `lists`, an empty one where it has none there."""
    for name in SCREEN_NAMES:
        found = screen_giving(name, lists.get(name, []),
                              unconverged_fits if name == "stability" else 0)
        monkeypatch.setattr(screens, name, lambda *_, found=found, **__: found)


@pytest.fixture
def screens_keep_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Leave the predictors stage "full", "pruned" and elastic net's list alone, for the tests
    of its rule."""
    planted_screens(monkeypatch, {})


@pytest.mark.usefixtures("screens_keep_nothing")
def test_a_pruned_list_better_by_less_than_the_noise_is_not_chosen(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    recorded = recorded_search(monkeypatch)
    result = searched(tied_lists_study(tmp_path))
    stage = predictors_stage_of(recorded)
    # Elastic net keeps every Predictor here, so its list is the full one.
    assert stage.options == ["full", "pruned"]
    assert stage.choices == {"ols": "full", search.TREE_STAND_IN: "full"}
    (made,) = stage.comparisons
    assert (made.stand_in, made.alternative) == ("ols", "pruned")
    assert_paired_gains(stage)
    assert made.interval[0] <= 0 < made.interval[1]
    table = trials_of(result, "ols")
    lists = table[table["stage"] == "predictors"].set_index("option")
    assert set(lists.index) == set(stage.options), "every list's score, still shown"
    assert lists["validation_score"].idxmin() == "pruned"
    assert lists.index[lists["chosen"].astype(bool)].tolist() == ["full"]


@pytest.mark.usefixtures("screens_keep_nothing")
def test_a_list_clearly_better_on_paired_validation_rows_is_chosen(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    recorded = recorded_search(monkeypatch)
    result = searched(clear_list_study(tmp_path))
    stage = predictors_stage_of(recorded)
    assert stage.choices == {"ols": "elastic_net", search.TREE_STAND_IN: "full"}
    assert_paired_gains(stage)
    ols, trees = stage.comparisons
    assert (ols.stand_in, trees.stand_in) == ("ols", search.TREE_STAND_IN)
    assert ols.interval[0] > 0
    assert trees.interval[0] <= 0 < trees.interval[1]
    # Each Family's own reasons follow the stand-ins'.
    assert path_item(result, SEARCH_PROFILE)["comparisons"][:2] == [ols.reason, trees.reason]


@pytest.mark.usefixtures("screens_keep_nothing")
def test_a_search_whose_best_list_is_every_predictor_says_nothing_new(tmp_path: Path) -> None:
    # Its Artifacts stay byte for byte as they were.
    result = searched(ungated_interaction_study(tmp_path))
    table = path_item(result, STAGES_TABLE)
    chosen = table[(table["stage"] == "predictors") & table["chosen"].astype(bool)]
    assert set(chosen["option"]) == {"full"}
    assert "comparisons" not in path_item(result, SEARCH_PROFILE)


@pytest.mark.usefixtures("screens_keep_nothing")
def test_the_paired_comparison_makes_no_fit_of_its_own(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fitted_on_list = steps_explore_search_fits.fitted_on_list
    run_halving = steps_explore_search_halving.run_halving
    made = []
    at_halving = []

    def counted(rows: suite_models.ModelRows, model: str, set_name: str, listed: list[str],
                *args: object, **options: object) -> object:
        made.append((model, tuple(listed)))
        return fitted_on_list(rows, model, set_name, listed, *args, **options)

    def halve(*args: object, **options: object) -> object:
        at_halving.append(len(made))
        return run_halving(*args, **options)

    monkeypatch.setattr(steps_explore_search_fits, "fitted_on_list", counted)
    monkeypatch.setattr(steps_explore_search_halving, "run_halving", halve)
    recorded = recorded_search(monkeypatch)
    searched(clear_list_study(tmp_path))
    assert len(predictors_stage_of(recorded).comparisons) == 2
    # OLS on every Predictor is the plain fit, its loss already kept.
    stage_fits = made[:at_halving[0]]
    assert sorted((model, len(listed) == 43) for model, listed in stage_fits) == [
        (search.TREE_STAND_IN, False), (search.TREE_STAND_IN, True), ("ols", False)]


@pytest.mark.usefixtures("screens_keep_nothing")
def test_the_search_holds_at_most_two_fits_a_stand_in_to_compare_and_none_in_halving(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    keep_to_compare = steps_explore_search_fits._keep_to_compare
    run_halving = steps_explore_search_halving.run_halving
    searches = []
    lists = set()
    counts = []
    counts_at_halving = []

    def counted(found: object, stand_in: str, full_key: tuple[object, ...],
                key: tuple[object, ...], fit: object) -> None:
        keep_to_compare(found, stand_in, full_key, key, fit)
        searches.append(found)
        lists.add((stand_in, key[1]))
        counts.append(len(found.fits_to_compare[stand_in]))

    def halve(*args: object, **options: object) -> object:
        counts_at_halving.append(len(searches[-1].fits_to_compare))
        return run_halving(*args, **options)

    monkeypatch.setattr(steps_explore_search_fits, "_keep_to_compare", counted)
    monkeypatch.setattr(steps_explore_search_halving, "run_halving", halve)
    searched(with_pruning_accepted(
        predictor_list_study(tmp_path, rows_per_part=60, copies=6, noise=40, seed=5)))
    assert len(lists) == 6, "three different lists by two stand-ins"
    assert max(counts) == 2
    assert set(counts_at_halving) == {0}


@pytest.mark.usefixtures("screens_keep_nothing")
@pytest.mark.parametrize("stop_after", [1, 2, 3])
def test_a_search_stopped_within_the_predictors_stage_resumes_to_the_same_comparison(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, stop_after: int) -> None:
    recorded = recorded_search(monkeypatch)
    unstopped, _ = searching_run(tmp_path / "unstopped", monkeypatch, clear_list_study)
    with fewer_resamples(), stage_fits_counted() as whole:
        unstopped.go()
    expected = predictors_stage_of(recorded)
    assert len(expected.comparisons) == 2
    assert whole.made == 4, "two lists by two stand-ins, the only stage"
    recorded.stages.clear()
    run, _ = searching_run(tmp_path / "stopped", monkeypatch, clear_list_study)
    with fewer_resamples():
        with stage_fits_counted(stop_after=stop_after), pytest.raises(StoppedSearch):
            run.go()
        with stage_fits_counted() as after:
            run.go()
    assert after.made == whole.made - stop_after
    assert predictors_stage_of(recorded) == expected


@pytest.mark.usefixtures("screens_keep_nothing")
def test_the_run_summary_says_how_the_search_chose_its_predictor_list(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run, _ = searching_run(tmp_path, monkeypatch, clear_list_study)
    records = []

    def kept_report(inputs: StepInputs) -> report.ReportPlan:
        records.append(inputs.earlier[RUN_RECORD])
        return stub_report(inputs)

    monkeypatch.setitem(workflows.WORKFLOWS, "explore", dataclasses.replace(
        workflows.WORKFLOWS["explore"], report=kept_report))
    with fewer_resamples():
        run.go()
    caption = artifact_of(records[-1], run_summary.ARTIFACT_ID).caption
    # The rule itself is Model selection's to give.
    assert "compared Predictor lists" in caption and "Model selection" in caption


@pytest.mark.usefixtures("screens_keep_nothing")
def test_a_searched_model_s_card_says_how_the_search_chose_its_predictor_list(
        tmp_path: Path) -> None:
    result = searched(clear_list_study(tmp_path))
    board = board_in(result)
    model = str(board.loc[~plain_rows(board), "model"].iloc[0])
    card = json.dumps(card_json_of(result, "value", model))
    assert "every Predictor unless" in card and "paired Validation interval" in card
    assert search.PREDICTOR_LIST_CHANGE in card


@pytest.mark.usefixtures("screens_keep_nothing")
def test_the_report_says_which_list_was_kept_and_whether_another_was_shown_better(
        tmp_path: Path) -> None:
    inputs = clear_list_study(tmp_path)
    inputs.earlier["models"] = searched(inputs)
    reasons = path_item(inputs.earlier["models"], SEARCH_PROFILE)["comparisons"]
    assert "was shown better" in reasons[0] and "was not shown better" in reasons[1]
    predictors = inputs.run_file["objective"]["targets"][0]["predictors"]
    links = report.links_of(inputs, predictors)
    _, path, _ = report_explore.model_selection(inputs, links)
    text = " ".join(shown(path.finding).split())
    for reason in reasons:
        assert reason in text
    assert "elastic_net (frozen)" in text and "full (frozen)" in text
    assert "froze each stand-in's option with the smallest score" not in text
    assert "every Predictor unless" in text


# --- Each Family's one Predictor list, chosen on its own models' fits ------------------------


# The stage that chose each Family's list: its trials name the model fitted, its choices and
# comparisons the Family. The leaderboard's `family_list` gives each model's Family's list, and
# `family_list_decided_by` names the fits that decided it, each with its list.
FAMILY_STAGE = "family_predictors"


def family_study(folder: Path, models: list[str], *, pruned: bool = False) -> StepInputs:
    """Few signals among many Predictors on 60 Training rows, for `models` alone:
    `clear_list_study`, or with `pruned` 30 near copies that an accepted pruning drops."""
    if pruned:
        inputs = with_pruning_accepted(
            predictor_list_study(folder, rows_per_part=60, copies=30, noise=3, seed=5))
    else:
        inputs = clear_list_study(folder)
    inputs.run_file["suite"].update(only=models)
    return inputs


def family_stage_of(recorded: Recorded) -> SearchStageResult:
    """The one stage of a recorded search that chose each Family's list."""
    found = [stage for stage in recorded.stages if stage.stage == FAMILY_STAGE]
    assert len(found) == 1, "one choice of each Family's list"
    return found[0]


def halved_lists_of(recorded: Recorded) -> dict[str, set[str]]:
    """The Predictor lists each model's halving candidates read."""
    lists: dict[str, set[str]] = {}
    for candidate in recorded.halved:
        lists.setdefault(candidate.model, set()).add(candidate.stage_choices["predictors"])
    return lists


def searched_fits_of(result: StepResult) -> dict[str, suite_models.FittedModel]:
    """The search's fit of each model, by the model."""
    board = board_in(result)
    names = set(board.loc[~plain_rows(board), "model"])
    return {item.fit.row: item.fit for item in result.study_items
            if isinstance(item, ModelToWrite) and item.fit.name in names}


@pytest.mark.usefixtures("screens_keep_nothing")
def test_each_family_reads_the_one_list_its_own_fits_show_better(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    recorded = recorded_search(monkeypatch)
    inputs = family_study(tmp_path, ["ols", "robust_regression", "random_forest"])
    result = searched(inputs)
    stage = family_stage_of(recorded)
    assert stage.choices == {"linear": "elastic_net", "forests": "full"}
    assert halved_lists_of(recorded) == {
        "ols": {"elastic_net"}, "robust_regression": {"elastic_net"},
        "random_forest": {"full"}}
    (made,) = stage.comparisons
    assert made.stand_in == "linear" and made.interval[0] > 0
    fits = searched_fits_of(result)
    assert fits["ols"].predictors == fits["robust_regression"].predictors
    assert len(fits["ols"].predictors) == 24, "elastic net's list, in the saved models too"
    # The leaderboard names the list and what decided it, on every row of the Family.
    board = board_in(result).set_index("model")
    linear = board[board["family"] == "linear"]
    assert set(linear["family_list"]) == {"elastic_net"}
    (decided_by,) = set(linear["family_list_decided_by"])
    assert "ols" in decided_by and "elastic_net" in decided_by and "full" in decided_by
    assert set(board.loc[board["family"] == "forests", "family_list"]) == {"full"}
    # Each searched model's card gives its Family's reason, not a stand-in's.
    for fit in (fits["ols"], fits["robust_regression"]):
        choice = card_json_of(result, "value", fit.name)["list_choice"]
        assert made.reason in choice
        assert "stand-in" not in choice
    # And the Report shows both.
    inputs.earlier["models"] = result
    links = report.links_of(inputs, inputs.run_file["objective"]["targets"][0]["predictors"])
    text = " ".join(" ".join(shown(part.finding) for part in
                             report_explore.model_selection(inputs, links)).split())
    assert made.reason in text
    assert decided_by in text


@pytest.mark.usefixtures("screens_keep_nothing")
def test_a_family_keeps_the_full_list_where_one_model_s_gain_is_not_its_best_fit_s(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # OLS is clearly better on elastic net's list, but the elastic net model on every Predictor
    # is better still.
    recorded = recorded_search(monkeypatch)
    searched(family_study(tmp_path, ["ols", "elastic_net"]))
    ols = next(made for made in predictors_stage_of(recorded).comparisons
               if made.stand_in == "ols")
    assert ols.interval[0] > 0
    assert family_stage_of(recorded).choices == {"linear": "full"}
    assert halved_lists_of(recorded) == {"ols": {"full"}, "elastic_net": {"full"}}


@pytest.mark.usefixtures("screens_keep_nothing")
def test_a_family_s_best_fits_are_paired_though_different_models_made_them(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    recorded = recorded_search(monkeypatch)
    result = searched(family_study(tmp_path, ["ols", "elastic_net"], pruned=True))
    stage = family_stage_of(recorded)
    best = {option: min((trial for trial in stage.trials if trial.option == option),
                        key=lambda trial: trial.validation_score)
            for option in ("full", "pruned")}
    assert (best["full"].stand_in, best["pruned"].stand_in) == ("elastic_net", "ols")
    (made,) = stage.comparisons
    assert (made.stand_in, made.alternative) == ("linear", "pruned")
    assert made.gain == pytest.approx(
        best["full"].validation_score - best["pruned"].validation_score)
    assert made.interval[0] <= 0 < made.interval[1]
    assert set(stage.choices.values()) == {"full"}
    board = board_in(result)
    (decided_by,) = set(board.loc[board["family"] == "linear", "family_list_decided_by"])
    for name in ("elastic_net", "ols", "full", "pruned"):
        assert name in decided_by


@pytest.mark.parametrize("searched_board", [True, False])
def test_the_leaderboard_names_the_family_s_list_column_only_where_it_has_one(
        searched_board: bool) -> None:
    board = pd.DataFrame({"family": ["linear"], "family_list": ["full"],
                          "family_list_decided_by": ["ols on the full list"]})
    text = report_explore_leaderboards.family_lists_sentence(board, searched_board)
    assert ('column "family\'s list"' in text) is searched_board
    assert ("ranks none of the models the search tried" in text) is not searched_board
    assert "linear, the full list (decided by ols on the full list)" in text


@pytest.mark.usefixtures("screens_keep_nothing")
def test_a_family_s_choice_makes_no_fit_of_its_own(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fitted_on_list = steps_explore_search_fits.fitted_on_list
    run_halving = steps_explore_search_halving.run_halving
    made = []
    at_halving = []

    def counted(rows: suite_models.ModelRows, model: str, set_name: str, listed: list[str],
                *args: object, **options: object) -> object:
        made.append((model, len(listed)))
        return fitted_on_list(rows, model, set_name, listed, *args, **options)

    def halve(*args: object, **options: object) -> object:
        at_halving.append(len(made))
        return run_halving(*args, **options)

    monkeypatch.setattr(steps_explore_search_fits, "fitted_on_list", counted)
    monkeypatch.setattr(steps_explore_search_halving, "run_halving", halve)
    recorded = recorded_search(monkeypatch)
    searched(family_study(tmp_path, ["ols", "robust_regression", "random_forest"]))
    assert family_stage_of(recorded).comparisons
    # The two stand-ins' own stage fits: OLS on every Predictor is the plain fit.
    assert sorted(made[:at_halving[0]]) == [
        (search.TREE_STAND_IN, 24), (search.TREE_STAND_IN, 43), ("ols", 24)]


@pytest.mark.usefixtures("screens_keep_nothing")
def test_a_pinned_model_keeps_its_list_where_its_family_changes_to_another(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    recorded = recorded_search(monkeypatch)
    inputs = family_study(tmp_path, ["ols", "robust_regression"])
    # Round 3 would drop the pinned model on these few rows, and a dropped fit isn't saved.
    inputs.run_file["suite"]["rounds"] = "off"
    inputs.run_file["suite"]["pin"] = {"robust_regression": {"predictors": "full"}}
    result = searched(inputs)
    assert family_stage_of(recorded).choices == {"linear": "elastic_net"}
    assert halved_lists_of(recorded) == {"ols": {"elastic_net"}}
    fits = searched_fits_of(result)
    assert len(fits["robust_regression"].predictors) == 43
    assert len(fits["ols"].predictors) == 24


@pytest.mark.usefixtures("screens_keep_nothing")
def test_a_family_with_no_score_on_the_full_list_says_so_and_takes_the_smallest_loss(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    loss_of = steps_explore_search_fits._loss_of
    planted = "Its planted score is missing."

    def unscored_on_every_predictor(rows: suite_models.ModelRows, positions: np.ndarray,
                                    fits: list[suite_models.FittedModel],
                                    **options: object) -> object:
        if len(fits) == 1 and fits[0].row != search.TREE_STAND_IN and len(
                fits[0].predictors) == 43:
            return suite_models.ScoreRefusal(reason=planted)
        return loss_of(rows, positions, fits, **options)

    patch_where_read(monkeypatch, "_loss_of", unscored_on_every_predictor)
    recorded = recorded_search(monkeypatch)
    result = searched(family_study(tmp_path, ["ols", "robust_regression"]))
    stage = family_stage_of(recorded)
    assert stage.choices == {"linear": "elastic_net"}
    (made,) = stage.comparisons
    assert made.interval is None and "no paired Validation interval" in made.reason
    assert halved_lists_of(recorded)["robust_regression"] == {"elastic_net"}
    text = path_text(result)
    assert made.reason in text and planted in text


@pytest.mark.usefixtures("screens_keep_nothing")
def test_knn_s_family_is_chosen_once_by_knn_s_own_comparison(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    recorded = recorded_search(monkeypatch)
    inputs = predictor_list_study(tmp_path, rows_per_part=400, copies=0, noise=30, seed=2)
    inputs.run_file["suite"].update(only=["knn", "ols"], rounds="off", interactions=0)
    result = searched(inputs)
    own = [made for stage in recorded.stages for made in stage.comparisons
           if made.stand_in in ("knn", "neighbours")]
    assert [made.alternative for made in own] == ["elastic_net"]
    assert halved_lists_of(recorded)["knn"] == {"elastic_net"}
    assert "neighbours" not in family_stage_of(recorded).choices
    board = board_in(result)
    neighbours = board[board["family"] == "neighbours"]
    assert set(neighbours["family_list"]) == {"elastic_net"}


def test_a_family_that_kept_the_full_list_says_whether_it_had_another_to_compare() -> None:
    trials = [StageTrial(option=option, stand_in=model, validation_score=loss,
                         validation_interval=(loss - 0.5, loss + 0.5))
              for model, option, loss in (("ols", "full", 1.0), ("ols", "pruned", 2.0),
                                          ("random_forest", "full", 1.0))]
    stage = SearchStageResult(stage=FAMILY_STAGE, options=["full", "pruned"], trials=trials,
                              choices={"linear": "full", "forests": "full"})
    reasons = {family: steps_explore_search_families._kept_full_reason(family, [stage])
               for family in stage.choices}
    assert "no fit of its models on another list had a smaller" in reasons["linear"]
    assert "had no scored fit of its models on another list" in reasons["forests"]


# --- The four Predictor screens, options of the predictors stage -----------------------------


GRID_STEP = "predictors_against_targets"


def with_test_grid(inputs: StepInputs) -> StepInputs:
    """`inputs` with the test grid's step run, whose tests the grid screen reads."""
    inputs.earlier[GRID_STEP] = steps_explore_grid.predictors_against_targets(inputs)
    return inputs


def yes_no_list_study(folder: Path) -> StepInputs:
    """A yes/no Target set by three signals among 40 Predictors it never reads, on 200
    Training rows: a logit on every Predictor is clearly worse than on the signals. Elastic
    net's list is a number Target's only, so the screens' are the only shorter ones."""
    table = _rote_feature_rows(200, 0)
    rng = np.random.default_rng(5)
    signals = rng.normal(size=(len(table), 3))
    predictors = {f"signal_{place}": signals[:, place] for place in range(3)}
    predictors |= {f"noise_{place}": rng.normal(size=len(table)) for place in range(40)}
    table = table.assign(**predictors)
    table["value"] = (signals @ np.full(3, 1.5)
                      + rng.logistic(size=len(table)) > 0)
    inputs = _rote_feature_inputs(folder, table, list(predictors), split_date=None,
                                  kinds={"value": "boolean"})
    inputs.run_file["suite"]["only"] = ["logit"]
    inputs.run_file["suite"]["rounds"] = "off"
    return inputs


def recorded_screens(monkeypatch: pytest.MonkeyPatch) -> list[screens.Screen]:
    """Record what each screen gives, in the order the models step runs them."""
    given = []

    def recording(run_screen: Callable[..., screens.Screen]) -> Callable[..., screens.Screen]:
        def run_and_keep(*args: object) -> screens.Screen:
            given.append(run_screen(*args))
            return given[-1]
        return run_and_keep

    for name in SCREEN_NAMES:
        monkeypatch.setattr(screens, name, recording(getattr(screens, name)))
    return given


def recorded_stage_lists(monkeypatch: pytest.MonkeyPatch) -> dict[tuple[str, str], list[str]]:
    """Record the Predictors of each stage fit asked for, by its stand-in and option."""
    stage_loss = steps_explore_search_fits._stage_loss
    lists = {}

    def recording(found: object, stage: str, stand_in: str, choices: dict[str, str],
                  *args: object) -> object:
        if stage == "predictors":
            lists[stand_in, choices["predictors"]] = found.listed(choices)
        return stage_loss(found, stage, stand_in, choices, *args)

    patch_where_read(monkeypatch, "_stage_loss", recording)
    return lists


def predictors_table(result: StepResult) -> pd.DataFrame:
    """The search stages table's rows of the predictors stage."""
    table = path_item(result, STAGES_TABLE)
    return table[table["stage"] == "predictors"]


def test_each_screen_runs_once_and_its_pruned_list_is_an_option_every_stand_in_scores(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    given = recorded_screens(monkeypatch)
    lists = recorded_stage_lists(monkeypatch)
    recorded = recorded_search(monkeypatch)
    result = searched(with_test_grid(yes_no_list_study(tmp_path)))
    assert sorted(screen.name for screen in given) == sorted(SCREEN_NAMES)
    distinct = {frozenset(screen.pruned) for screen in given if screen.pruned}
    assert len(distinct) >= 2, "screens that disagree, so more than one option is tried"
    stage = predictors_stage_of(recorded)
    assert stage.options[0] == "full"
    assert set(stage.options[1:]) <= set(SCREEN_NAMES)
    assert len(stage.options) == 1 + len(distinct)
    by_name = {screen.name: set(screen.pruned) for screen in given}
    for stand_in in ("logit", search.TREE_STAND_IN):
        assert len(lists[stand_in, "full"]) == 43
        for option in stage.options[1:]:
            assert set(lists[stand_in, option]) == by_name[option], option
    table = predictors_table(result)
    assert len(table) == 2 * len(stage.options), "every list's score, shown"
    assert table["validation_score"].notna().all()


def test_a_screen_s_list_shown_better_is_chosen_and_confirmed_without_running_it_again(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    given = recorded_screens(monkeypatch)
    recorded = recorded_search(monkeypatch)
    earlier = through_confirmation(with_test_grid(yes_no_list_study(tmp_path)))
    stage = predictors_stage_of(recorded)
    assert_paired_gains(stage)
    chosen = stage.choices["logit"]
    assert chosen in SCREEN_NAMES
    (logit,) = [made for made in stage.comparisons if made.stand_in == "logit"]
    assert logit.alternative == chosen and logit.interval[0] > 0
    assert len(given) == len(SCREEN_NAMES), "the later steps read the list the search saved"
    board = board_in(earlier["models"])
    (model,) = board.loc[~plain_rows(board) & (board["predictors"] == chosen)
                         & board["model"].str.startswith("logit"), "model"]
    card = card_json_of(earlier["models"], "value", str(model))
    (screen,) = [screen for screen in given if screen.name == chosen]
    assert {entry["name"] for entry in card["predictors"]} == set(screen.pruned)


def test_identical_lists_are_one_option_fitted_once_that_carries_every_name(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    inputs = with_test_grid(yes_no_list_study(tmp_path))
    every = inputs.run_file["objective"]["targets"][0]["predictors"]
    planted_screens(monkeypatch, {
        "grid": every, "mutual_information": ["signal_0", "signal_1"],
        "relief": ["signal_0", "signal_1"], "stability": ["signal_2"]})
    recorded = recorded_search(monkeypatch)
    with stage_fits_counted() as counted:
        result = searched(inputs)
    assert predictors_stage_of(recorded).options == ["full", "mutual_information", "stability"]
    assert counted.made == 2 * 3, "three lists by two stand-ins"
    # `same_list_as` names the other lists an option's own list is, "" where there are none.
    names = predictors_table(result).groupby("option")["same_list_as"].unique()
    assert {option: list(others) for option, others in names.items()} == {
        "full": ["grid"], "mutual_information": ["relief"], "stability": [""]}


def test_a_screen_that_keeps_nothing_offers_no_list(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    planted_screens(monkeypatch, {"relief": ["signal_0"]})
    recorded = recorded_search(monkeypatch)
    searched(with_test_grid(yes_no_list_study(tmp_path)))
    assert predictors_stage_of(recorded).options == ["full", "relief"]


def test_the_grid_s_list_keeps_a_predictor_a_declared_hypothesis_names(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # The grid tests it in the declared family's table, apart from the other Predictors.
    inputs = yes_no_list_study(tmp_path)
    inputs.run_file["objective"]["hypotheses"] = [
        {"claim": "The first signal moves the Target.", "target": "value",
         "predictors": ["signal_0"], "direction": "two-sided"}]
    given = recorded_screens(monkeypatch)
    searched(with_test_grid(inputs))
    (grid,) = [screen for screen in given if screen.name == "grid"]
    assert {"signal_0", "signal_1", "signal_2"} <= set(grid.kept)


def test_no_screen_runs_without_a_search(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    given = recorded_screens(monkeypatch)
    searched(with_test_grid(yes_no_list_study(tmp_path)), "off")
    assert given == []


def test_a_changed_screen_s_list_is_fitted_not_read_back(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def stopped(*_: object, **__: object) -> None:
        raise StoppedSearch("stopped with every stage's fits saved")

    monkeypatch.setattr(steps_explore_search_halving, "run_halving", stopped)
    run, _ = searching_run(tmp_path, monkeypatch, yes_no_list_study)
    fits_made = []
    for listed in (["signal_0"], ["signal_1", "signal_2"]):
        planted_screens(monkeypatch, {"relief": listed})
        with fewer_resamples(), stage_fits_counted() as counted, pytest.raises(StoppedSearch):
            run.go()
        fits_made.append(counted.made)
    assert fits_made == [4, 4], "two lists by two stand-ins, made again for the new list"


@pytest.mark.parametrize("sampled", [True, False])
def test_the_path_says_when_stability_selection_read_a_sample_of_the_training_rows(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, sampled: bool) -> None:
    planted_screens(monkeypatch, {"stability": ["signal_0"]})
    monkeypatch.setattr(screens, "STABILITY_ROWS", 97 if sampled else 200)
    text = path_text(searched(with_test_grid(yes_no_list_study(tmp_path))))
    assert bool(re.search(r"sample[^.]*\b97\b", text)) == sampled


@pytest.mark.parametrize("unconverged_fits", [0, 1_234])
def test_the_path_counts_stability_selection_s_fits_that_did_not_converge(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, unconverged_fits: int) -> None:
    planted_screens(monkeypatch, {"stability": ["signal_0"]}, unconverged_fits)
    text = path_text(searched(with_test_grid(yes_no_list_study(tmp_path))))
    assert ("1,234" in text) == (unconverged_fits > 0)
    assert ("converge" in text) == (unconverged_fits > 0)


# --- The lists each stand-in would really fit, the Run plan's count of them, and their pins ---


def rote_list_study(folder: Path) -> StepInputs:
    """A Target linear in three signals, beside noise and a many-level vendor, whose frequency
    is the one rote feature. OLS keeps the rote features "on" and the trees turn them "off",
    each by a little, so the two would fit some Predictor lists differently."""
    table = _rote_feature_rows(200, 0)
    rng = np.random.default_rng(5)
    signals = rng.normal(size=(len(table), 3))
    predictors = {f"signal_{place}": signals[:, place] for place in range(3)}
    predictors |= {f"noise_{place}": rng.normal(size=len(table)) for place in range(4)}
    table = table.assign(**predictors)
    table["value"] = signals @ np.array([3.0, 2.0, 1.0]) + rng.normal(size=len(table))
    inputs = _rote_feature_inputs(folder, table, [*predictors, "vendor"], split_date=None)
    inputs.run_file["suite"].update(rounds="off", interactions=0)
    return inputs


def test_each_stand_in_fits_once_the_lists_its_rote_features_choice_makes_alike(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    planted_screens(monkeypatch, {"mutual_information": ["vendor_frequency"],
                                  "relief": ["signal_0", "vendor_frequency"],
                                  "stability": ["signal_0"]})
    lists = recorded_stage_lists(monkeypatch)
    with stage_fits_counted() as counted:
        result = searched(rote_list_study(tmp_path))
    table = path_item(result, STAGES_TABLE)
    rote = table[(table["stage"] == "rote_features") & table["chosen"].astype(bool)]
    assert dict(zip(rote["stand_in"], rote["option"])) == {
        "ols": "on", search.TREE_STAND_IN: "off"}
    # Without the rote feature, relief's list is stability's. The list of the rote feature
    # alone has nothing left to try, so no row names it. Elastic net keeps them all.
    shown_lists = predictors_table(result)
    named = {(row.stand_in, row.option): row.same_list_as for row in shown_lists.itertuples()}
    assert named == {
        ("ols", "full"): "elastic_net", ("ols", "mutual_information"): "",
        ("ols", "relief"): "", ("ols", "stability"): "",
        (search.TREE_STAND_IN, "full"): "elastic_net",
        (search.TREE_STAND_IN, "relief"): "stability"}
    assert set(lists) == set(named), "a list is asked for only where it has a row"
    for stand_in in ("ols", search.TREE_STAND_IN):
        fitted = [frozenset(listed) for (model, _), listed in lists.items()
                  if model == stand_in]
        assert len(set(fitted)) == len(fitted), "no two rows are the same fit"
    assert dict(zip(shown_lists["stand_in"], shown_lists["rote_features_left_out"])) == {
        "ols": False, search.TREE_STAND_IN: True}
    assert {(row.stand_in, row.option): row.predictors.split(", ")
            for row in shown_lists.itertuples()} == lists
    counts = {(row.stand_in, row.option): row.predictor_count
              for row in shown_lists.itertuples()}
    assert counts == {asked: len(listed) for asked, listed in lists.items()}
    assert counted.made == 2 * 2 + 4 + 2, "the rote features stage, then each one's lists"
    # The path counts the fits made, and none for a list left out as another's.
    halved = path_item(result, RUNGS_TABLE)["entered"].sum()
    assert path_item(result, PATH_TABLE)["fits_spent"].max() == counted.made + halved


# What each screen keeps in `seven_lists_study`, no two the same.
SEVEN_LISTS_SCREENS = {
    "grid": ["signal_0", "signal_1"], "mutual_information": ["signal_0", "signal_2"],
    "relief": ["signal_0"], "stability": ["signal_1"]}


def seven_lists_study(folder: Path) -> StepInputs:
    """`predictor_list_study` with no rote feature and no interaction, whose accepted pruning
    drops the copies and whose elastic net drops some of the noise."""
    inputs = with_pruning_accepted(
        predictor_list_study(folder, rows_per_part=240, copies=3, noise=20, seed=3))
    inputs.run_file["suite"].update(rounds="off", interactions=0)
    return inputs


@pytest.mark.parametrize(("only", "stage_fits"), [
    # Seven lists by two stand-ins; then kNN's own comparison of them and its reduced list.
    (["ols"], 14), (["ols", "knn"], 14 + 8)])
def test_the_run_plan_counts_the_stage_fits_a_small_search_makes(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, only: list[str], stage_fits: int
        ) -> None:
    planted_screens(monkeypatch, SEVEN_LISTS_SCREENS)
    inputs = with_test_grid(seven_lists_study(tmp_path))
    inputs.run_file["suite"].update(only=only, search="default", budget=SMALL_BUDGET)
    planned = artifact_of(plan_of(tmp_path, inputs.run_file), run_plan.SEARCH_PLAN_ID).data
    with stage_fits_counted() as counted:
        searched(inputs)
    assert counted.made == stage_fits, "every list different, and no other stage"
    fits = planned.set_index("stage")["fits"]
    assert fits["predictors"] == 14
    assert fits.drop("models").sum() == counted.made


def halving_fits_of(result: StepResult, target: str) -> int:
    """The halving fits the search of `target` made where every round reads the same rows, so
    each candidate is fitted once and its score read again."""
    rungs = path_item(result, RUNGS_TABLE, target)
    fits = int(rungs.loc[rungs["rung"] == 1, "entered"].sum())
    assert fits == path_item(result, SEARCH_PROFILE, target)["candidates"]
    return fits


@pytest.mark.parametrize("only", [
    # ols has no setting to draw, and a boosted fit's settings change what one costs.
    ["ols", "gradient_boosting"],
    # kNN's own list fits are not taken off what the budget leaves the halving.
    ["gradient_boosting", "knn"]])
def test_the_run_plan_counts_the_halving_fits_the_search_makes_whatever_ran_before(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, only: list[str]) -> None:
    # Every list is different, so the stages make every fit the plan counts for them.
    planted_screens(monkeypatch, SEVEN_LISTS_SCREENS)
    inputs = with_test_grid(seven_lists_study(tmp_path))
    minutes = search.DEFAULT_BUDGET_MINUTES * 30 / search.DEFAULT_BUDGET_FITS
    inputs.run_file["suite"].update(only=only, search="default", budget=f"{minutes:g} minutes")

    def planned_fits() -> int:
        plan = artifact_of(plan_of(tmp_path, inputs.run_file), run_plan.SEARCH_PLAN_ID).data
        return int(plan.set_index("stage").at["models", "fits"])
    planned = {"no earlier run": planned_fits()}
    plant_finished_run(tmp_path, 1, 1.0, {"models": 1e9})
    planned["a slow run"] = planned_fits()
    plant_finished_run(tmp_path, 2, 1e-12, {"models": 1e9})
    planned["a fast run"] = planned_fits()
    with fewer_resamples():
        made = halving_fits_of(steps_explore_models.models(inputs), "value")
    assert planned == dict.fromkeys(planned, made)


def model_warnings_of(result: StepResult) -> str:
    """The models step's warnings on its Target, as one text."""
    found = artifact_of(result, artifact_id_of("table:model-warnings", "value"),
                        missing_ok=True)
    return "" if found is None else " ".join(found.data["warning"])


def pinned_to(inputs: StepInputs, model: str, listed: str) -> StepInputs:
    """`inputs` fitting `model` alone, pinned to the Predictor list named `listed`."""
    inputs.run_file["suite"].update(only=[model], rounds="off",
                                    pin={model: {"predictors": listed}})
    return inputs


def test_a_model_pinned_to_a_screen_s_list_runs_that_screen_alone_and_is_fitted_on_it(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    planted_screens(monkeypatch, {"relief": ["signal_0", "signal_1"]})
    given = recorded_screens(monkeypatch)
    result = searched(pinned_to(yes_no_list_study(tmp_path), "logit", "relief"))
    assert [screen.name for screen in given] == ["relief"]
    board = board_in(result)
    (model,) = board.loc[board["predictors"] == "relief", "model"]
    card = card_json_of(result, "value", str(model))
    assert {entry["name"] for entry in card["predictors"]} == {"signal_0", "signal_1"}
    assert "can't fit" not in model_warnings_of(result)


def test_a_pinned_screen_s_list_survives_a_stopped_and_resumed_run(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    planted_screens(monkeypatch, {"relief": ["signal_0", "signal_1"]})
    run, _ = searching_run(tmp_path, monkeypatch,
                           lambda folder: pinned_to(yes_no_list_study(folder), "logit",
                                                    "relief"))
    run_search = search.run_search
    pinned_fits = []
    sittings = []

    def stopped_once(*args: object, fit_pinned: Callable[..., object], **options: object
                     ) -> object:
        def fit_and_keep(*fit_args: object) -> object:
            pinned_fits.append(fit_args)
            return fit_pinned(*fit_args)
        stages, candidates = run_search(*args, fit_pinned=fit_and_keep, **options)
        sittings.append(candidates)
        if len(sittings) == 1:
            raise StoppedSearch("stopped once the pinned fit was saved")
        return stages, candidates

    monkeypatch.setattr(search, "run_search", stopped_once)
    with fewer_resamples():
        with pytest.raises(StoppedSearch):
            run.go()
        run.go()
    assert len(pinned_fits) == 1, "the fit made before the stop, kept"
    stopped, resumed = sittings
    assert resumed == stopped
    (candidate,) = resumed
    assert candidate.stage_choices["predictors"] == "relief"


@pytest.mark.parametrize(("listed", "reason"), [
    ("relief", r"\b(kept|keeps) no\b"),
    # These inputs hold no result of the test grid's step.
    ("grid", r"one-Predictor tests|test grid")])
def test_a_pinned_screen_s_list_that_can_t_be_fitted_is_refused_with_the_reason(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, listed: str, reason: str) -> None:
    planted_screens(monkeypatch, {})
    result = searched(pinned_to(yes_no_list_study(tmp_path), "logit", listed))
    said = model_warnings_of(result)
    assert f"pinned to {listed}" in said
    assert re.search(reason, said), said


def with_blanket(inputs: StepInputs, found: list[str], unavailable: str | None = None
                 ) -> StepInputs:
    """`inputs` with a Run plan whose Markov blanket for the Target is `found`."""
    inputs.earlier["run_plan_proposal"] = StepResult(artifacts=[ArtifactData(
        id=artifact_id_of(run_plan.BLANKET_SOURCE, "value"), kind="test result",
        title="Source of the Markov blanket", caption="Columns offered.", n=200,
        data={"selected_predictors": found, "why_not_searched": unavailable})])
    return inputs


def test_a_model_pinned_to_the_blanket_is_fitted_on_the_one_the_run_plan_found(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    planted_screens(monkeypatch, {})
    # A Predictor a leave-out Decision dropped since is no longer offered.
    inputs = with_blanket(yes_no_list_study(tmp_path), ["signal_0", "signal_2", "left_out"])
    result = searched(pinned_to(inputs, "logit", "blanket"))
    board = board_in(result)
    (model,) = board.loc[board["predictors"] == "blanket", "model"]
    card = card_json_of(result, "value", str(model))
    assert {entry["name"] for entry in card["predictors"]} == {"signal_0", "signal_2"}
    assert "can't fit" not in model_warnings_of(result)


@pytest.mark.parametrize(("found", "unavailable", "reason"), [
    ([], None, "holds none of the Predictors offered"),
    ([], "The blanket needs the saved Unit groups.", "saved Unit groups"),
    (None, None, "holds no Markov blanket")])
def test_a_pinned_blanket_the_run_plan_didn_t_find_is_refused_with_the_reason(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, found: list[str] | None,
        unavailable: str | None, reason: str) -> None:
    planted_screens(monkeypatch, {})
    inputs = yes_no_list_study(tmp_path)
    if found is not None:
        inputs = with_blanket(inputs, found, unavailable)
    said = model_warnings_of(searched(pinned_to(inputs, "logit", "blanket")))
    assert "pinned to blanket" in said and reason in said


def test_a_pinned_blanket_is_no_list_another_model_s_search_tries(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    planted_screens(monkeypatch, {"relief": ["signal_0"]})
    recorded = recorded_search(monkeypatch)
    inputs = with_blanket(yes_no_list_study(tmp_path), ["signal_1"])
    inputs.run_file["suite"].update(only=["logit", "shallow_tree"],
                                    pin={"logit": {"predictors": "blanket"}})
    searched(inputs)
    assert predictors_stage_of(recorded).options == ["full", "relief"]


def test_knn_pinned_to_its_reduced_list_is_fitted_on_the_principal_components(
        tmp_path: Path) -> None:
    result = searched(pinned_to(mixed_study(tmp_path), "knn", "reduced"))
    fit = searched_knn_of(result)
    assert board_in(result).set_index("model").loc[fit.name, "predictors"] == "reduced"
    measured = card_json_of(result, "value", fit.name)["neighbour_space"]
    assert measured["kept_components"] is not None


def test_knn_pinned_to_a_reduced_list_of_a_narrow_design_is_told_why_it_has_none(
        tmp_path: Path) -> None:
    result = searched(pinned_to(few_columns_study(tmp_path), "knn", "reduced"))
    said = model_warnings_of(result)
    assert "pinned to reduced" in said
    assert re.search(r"\bcolumns\b", said), said


# --- kNN's own Predictor lists: the reduced space beside the full design -----


PLAIN_KNN = "knn (full)"


@pytest.fixture
def without_screens(monkeypatch: pytest.MonkeyPatch) -> None:
    """No Predictor screen's list, for the tests of kNN's reduced space, which a screen's short
    list can beat."""
    def no_lists(*_: object) -> tuple[dict[str, list[str]], list[str]]:
        return {}, []

    monkeypatch.setattr(steps_explore_search_lists, "_screen_lists_of", no_lists)


def knn_lists_halved(recorded: Recorded) -> set[str]:
    """The Predictor lists the halving's kNN candidates read."""
    return {candidate.stage_choices["predictors"] for candidate in recorded.halved
            if candidate.model == "knn"}


def knn_reason_of(result: StepResult) -> str:
    """The search's one reason for the list kNN reads, from its path."""
    (reason,) = [each for each in path_item(result, SEARCH_PROFILE).get("comparisons", [])
                 if re.search(r"knn|k-nearest", each, re.IGNORECASE)]
    return reason


def searched_knn_of(result: StepResult) -> suite_models.FittedModel:
    """The kNN fit the search adds beside the plain one."""
    (found,) = [item.fit for item in result.study_items if isinstance(item, ModelToWrite)
                and item.fit.row == "knn" and item.fit.name != PLAIN_KNN]
    return found


def rows_and_columns_of(card: dict[str, object], folder: Path, predictors: list[str]
                        ) -> tuple[suite_models.ModelRows, dict[str, pd.Series]]:
    """The rows a Model card's fit read, and its `predictors` as pandas columns."""
    rows = model_cards.design_of(card, open_clean_dataset(folder / str(card["dataset"])))
    columns = {}
    for name in predictors:
        values = np.asarray(rows.predictors[name])
        if name in rows.levels:
            values = pd.Categorical.from_codes(values.astype(int), categories=rows.levels[name])
        columns[name] = pd.Series(values)
    return rows, columns


def test_knn_compares_its_reduced_space_with_the_screens_lists(tmp_path: Path) -> None:
    lists = path_item(searched(mixed_study(tmp_path)), SEARCH_PROFILE)[
        run_summary.NEIGHBOUR_LISTS]
    assert {"full", "reduced"} < set(lists)
    assert set(lists) & set(SCREEN_NAMES)


@pytest.mark.usefixtures("without_screens")
def test_the_stages_table_counts_the_components_of_the_reduced_fit_already_made(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    count_components = steps_explore_search_neighbours._component_count_of
    counts = []

    def counted_without_a_fit(*args: object) -> int | None:
        with pytest.MonkeyPatch.context() as patch:
            patch_where_read(patch, "_fitted_choice", None)
            counts.append(count_components(*args))
        return counts[-1]

    patch_where_read(monkeypatch, "_component_count_of", counted_without_a_fit)
    searched(mixed_study(tmp_path))
    (count,) = counts
    assert 2 <= count <= 4, "three planted dimensions"


@pytest.mark.usefixtures("without_screens")
def test_knn_reads_the_reduced_space_where_validation_shows_it_better(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    recorded = recorded_search(monkeypatch)
    result = searched(mixed_study(tmp_path))
    assert knn_lists_halved(recorded) == {"reduced"}
    reason = knn_reason_of(result)
    assert "reduced" in reason and "was shown better" in reason
    assert "paired Validation interval" in reason
    board = board_in(result).set_index("model")
    fit = searched_knn_of(result)
    assert board.loc[fit.name, "predictors"] == "reduced"
    assert board.loc[PLAIN_KNN, "predictors"] == "full"
    # The stand-ins' own stage is left as it was.
    stage = predictors_stage_of(recorded)
    assert stage.options == ["full", "elastic_net"]
    assert set(stage.choices) == {"ols", search.TREE_STAND_IN}
    choice = card_json_of(result, "value", fit.name)["list_choice"]
    assert reason in choice
    assert "stand-in" not in choice, "kNN's list was compared with kNN itself"


@pytest.mark.usefixtures("without_screens")
def test_the_reduced_space_is_fitted_on_training_and_reused_for_every_later_row(
        tmp_path: Path) -> None:
    result = searched(mixed_study(tmp_path))
    fit = searched_knn_of(result)
    card = card_json_of(result, "value", fit.name)
    rows, columns = rows_and_columns_of(card, tmp_path, fit.predictors)
    training = np.flatnonzero(rows.part == 0)
    space = reduction.fit_neighbour_space(columns, training, seed=rows.seed)
    measured = card["neighbour_space"]
    assert measured["kept_components"] == space.kept_components
    assert 2 <= space.kept_components <= 4, "three planted dimensions"
    assert measured["design_columns"] == space.design_columns
    for name in ("intrinsic_dimension", "contrast", "reduced_contrast"):
        assert measured[name] == pytest.approx(getattr(space, name), rel=1e-6), name
    settings = {each["setting"]: each["value"] for each in card["settings"]}
    nearest = KNeighborsRegressor(n_neighbors=settings["neighbours"]).fit(
        space.transform(columns, training).to_numpy(), rows.values[training])
    for part in (1, 2):  # Validation, then Confirmation
        later = np.flatnonzero(rows.part == part)
        np.testing.assert_allclose(
            suite_models.predictions_of(fit, rows, later),
            nearest.predict(space.transform(columns, later).to_numpy()), rtol=1e-9, atol=1e-9)


@pytest.mark.usefixtures("without_screens")
def test_knn_keeps_the_full_design_where_the_reduced_space_is_not_shown_better(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    recorded = recorded_search(monkeypatch)
    result = searched(sheet_study(tmp_path))
    assert knn_lists_halved(recorded) == {"full"}
    reason = knn_reason_of(result)
    assert "reduced" in reason and "was not shown better" in reason
    measured = card_json_of(result, "value", PLAIN_KNN)["neighbour_space"]
    assert measured["design_columns"] == 24 and measured["kept_components"] is None
    assert measured["intrinsic_dimension"] == pytest.approx(3, abs=0.7)
    assert measured["contrast"] > 0


@pytest.mark.usefixtures("without_screens")
def test_knn_reads_another_list_where_its_own_scores_show_that_one_better(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # OLS and the trees keep all 33 Predictors, 30 of them noise, which swamps the distances.
    recorded = recorded_search(monkeypatch)
    inputs = predictor_list_study(tmp_path, rows_per_part=400, copies=0, noise=30, seed=2)
    inputs.run_file["suite"].update(only=["knn"], rounds="off", interactions=0)
    result = searched(inputs)
    assert set(predictors_stage_of(recorded).choices.values()) == {"full"}
    assert knn_lists_halved(recorded) == {"elastic_net"}
    reason = knn_reason_of(result)
    assert "elastic_net" in reason and "was shown better" in reason


@pytest.mark.parametrize(("study", "columns", "dimensions"), [
    (few_columns_study, 12, (8, 14)), (noise_study, 24, (14, 26))])
def test_neither_measure_disqualifies_knn_and_a_narrow_design_is_never_reduced(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
        study: Callable[[Path], StepInputs], columns: int, dimensions: tuple[int, int]) -> None:
    recorded = recorded_search(monkeypatch)
    result = searched(study(tmp_path))
    assert "reduced" not in knn_lists_halved(recorded)
    assert PLAIN_KNN in set(board_in(result)["model"])
    measured = card_json_of(result, "value", PLAIN_KNN)["neighbour_space"]
    assert measured["design_columns"] == columns
    assert measured["kept_components"] is None and measured["reduced_contrast"] is None
    assert dimensions[0] < measured["intrinsic_dimension"] < dimensions[1]
    assert measured["contrast"] > 0


@pytest.mark.usefixtures("without_screens")
def test_a_design_past_the_fit_memory_limit_leaves_knn_its_full_list(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Room for the principal components of at most 20 columns, where the design has 24.
    monkeypatch.setattr(reduction, "_FIT_WORKSPACE_BYTES",
                        20 * 20 * reduction._BYTES_PER_MATRIX_CELL)
    recorded = recorded_search(monkeypatch)
    result = searched(sheet_study(tmp_path))
    assert knn_lists_halved(recorded) == {"full"}
    assert PLAIN_KNN in set(board_in(result)["model"])
    measured = card_json_of(result, "value", PLAIN_KNN)["neighbour_space"]
    assert measured["design_columns"] == 24 and measured["kept_components"] is None
    assert "fit memory limit" in path_text(result)


@pytest.mark.usefixtures("without_screens")
def test_confirmation_opens_on_the_knn_fit_the_reduced_space_won(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    scored = {}
    original = steps_explore_confirmation.confirmation_scores_of

    def kept(fits: list[suite_models.FittedModel], chosen: list[str],
             rows: suite_models.ModelRows, seed: int, **options: object
             ) -> suite_models.ModelScores:
        scored.update({fit.name: (fit, rows) for fit in fits if fit.name in chosen})
        return original(fits, chosen, rows, seed, **options)

    monkeypatch.setattr(steps_explore_confirmation, "confirmation_scores_of", kept)
    earlier = through_confirmation(mixed_study(tmp_path))
    fit = searched_knn_of(earlier["models"])
    assert board_in(earlier["models"]).set_index("model").loc[
        fit.name, "predictors"] == "reduced"
    opened, rows = scored[fit.name]
    positions = np.flatnonzero(rows.part == 2)
    np.testing.assert_allclose(suite_models.predictions_of(opened, rows, positions),
                               suite_models.predictions_of(fit, rows, positions),
                               rtol=1e-9, atol=1e-9)


@pytest.mark.usefixtures("without_screens")
def test_a_search_stopped_after_knn_s_comparison_resumes_to_the_same_candidates(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    recorded = recorded_search(monkeypatch)
    unstopped, _ = searching_run(tmp_path / "unstopped", monkeypatch, mixed_study)
    with fewer_resamples():
        unstopped.go()
    expected = list(recorded.halved)
    assert knn_lists_halved(recorded) == {"reduced"}
    recorded.halved.clear()

    def stopped(*_args: object, **_options: object) -> None:
        raise StoppedSearch("stopped as the halving begins")

    run, _ = searching_run(tmp_path / "stopped", monkeypatch, mixed_study)
    with fewer_resamples():
        with monkeypatch.context() as patch:
            patch.setattr(steps_explore_search_halving, "run_halving", stopped)
            with pytest.raises(StoppedSearch):
                run.go()
        run.go()
    assert recorded.halved == expected


@pytest.mark.usefixtures("without_screens")
def test_a_knn_card_shows_its_space_and_both_measures_in_words(tmp_path: Path) -> None:
    result = searched(mixed_study(tmp_path))
    fit = searched_knn_of(result)
    for name in (fit.name, PLAIN_KNN):
        card = artifact_of(result, card_id_of("value", name))
        saved, words = shown_card(card, tmp_path)
        measured = saved["neighbour_space"]
        assert "intrinsic dimension" in words and "relative contrast" in words
        assert f"{measured['design_columns']} columns" in words
        if name == fit.name:
            assert f"{measured['kept_components']} principal components" in words
        else:
            assert "as is" in words


def test_the_run_summary_names_the_change_to_what_knn_reads(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run, _ = searching_run(tmp_path, monkeypatch, mixed_study)
    records = []

    def kept_report(inputs: StepInputs) -> report.ReportPlan:
        records.append(inputs.earlier[RUN_RECORD])
        return stub_report(inputs)

    monkeypatch.setitem(workflows.WORKFLOWS, "explore", dataclasses.replace(
        workflows.WORKFLOWS["explore"], report=kept_report))
    with fewer_resamples():
        run.go()
    caption = artifact_of(records[-1], run_summary.ARTIFACT_ID).caption
    assert "nearest neighbours" in caption and "principal components" in caption
    assert "version 0.5" in caption


def few_directions_rows(training_rows: int, columns: int, *, validation_rows: int = 0
                        ) -> suite_models.ModelRows:
    """Rows whose every column is made by three hidden numbers, so kNN keeps the same few
    principal components at any size."""
    rng = np.random.default_rng(41)
    row_count = training_rows + validation_rows
    latent = rng.normal(size=(row_count, 3))
    mixed = latent @ rng.normal(size=(3, columns)) + 0.02 * rng.normal(
        size=(row_count, columns))
    names = [f"reading_{place}" for place in range(columns)]
    table = {name: pd.Series(mixed[:, place]) for place, name in enumerate(names)}
    table["target"] = pd.Series(latent[:, 0])
    table["part"] = pd.Series(pd.Categorical(
        np.repeat(PARTS[:2], [training_rows, validation_rows]), categories=PARTS))
    return suite_models.model_rows_of(table, "target", "numeric", {"full": names}, seed=7,
                                      level=0.95, settings={"knn": {"rows": training_rows}})


def reduced_knn_job(training_rows: int, columns: int) -> Callable[[], object]:
    """kNN fitted on `training_rows` rows' principal components, then predicting 2,000 of
    them."""
    rows = dataclasses.replace(few_directions_rows(training_rows, columns),
                               reduce_neighbours=True)

    def fit_and_predict() -> None:
        fit = suite_models.fit_knn(rows, "full")
        assert fit.rows_used == training_rows
        assert fit.neighbour_space.kept_components <= 4
        suite_models.predict_knn(fit, rows, np.arange(2_000))

    return fit_and_predict


@pytest.mark.scaling
@pytest.mark.slow
def test_a_reduced_knn_fit_scales_with_the_rows_it_keeps_and_with_its_columns() -> None:
    # Past the 5,000 rows the distances are measured on, up to the most rows kNN may keep.
    scaling.check_time_scales(lambda rows: reduced_knn_job(rows, 20), (50_000, 100_000))
    scaling.check_time_scales(lambda columns: reduced_knn_job(20_000, columns), (20, 40))


def knn_check_job(training_rows: int, columns: int, *, predictors: str
                  ) -> Callable[[], object]:
    """The search's shuffle check of kNN on the `predictors` list, with 10,000 Validation
    rows."""
    rows = few_directions_rows(training_rows, columns, validation_rows=10_000)
    inputs = SimpleNamespace(run_file={"objective": {"targets": [{"target": "target"}]}})
    found = SimpleNamespace(rows=rows, plain={}, straightening_powers=lambda choices: {},
                            listed=lambda choices: rows.predictor_sets["full"])

    def check() -> None:
        result = steps_explore_search_neighbours._neighbour_check_of(
            inputs, found, {search.PREDICTORS_STAGE: predictors})
        assert result.ran and result.linear is None

    return check


@pytest.mark.scaling
@pytest.mark.slow
@pytest.mark.parametrize("predictors", [search.EVERY_PREDICTOR, search.REDUCED_LIST])
def test_knn_s_check_scales_with_its_columns_and_stops_growing_past_the_sample(
        predictors: str) -> None:
    # Past the 15 columns from which scikit-learn compares every pair of rows.
    scaling.check_time_scales(
        lambda columns: knn_check_job(20_000, columns, predictors=predictors), (40, 80))
    # Both sizes are past the first round's Training rows, the most the check reads.
    assert halving.RUNG_TRAINING_ROWS[0] <= 30_000
    scaling.check_peak_flat(
        lambda rows: knn_check_job(rows, 40, predictors=predictors), (30_000, 60_000))


def test_the_statistics_guide_explains_both_measures_of_knn_s_space() -> None:
    dimension, contrast = entries_of(["intrinsic-dimension", "relative-contrast"])
    assert "TwoNN" in dimension
    assert "nearest" in contrast and "farthest" in contrast


# --- kNN refused where its nearest rows predict no better than on shuffled Targets ---------


def many_small_slopes_study(folder: Path) -> StepInputs:
    """24 independent columns that each move the Target a little in a straight line, under
    twice as much noise. A linear fit adds them up, so the Target gate passes, but the nearest
    rows in 24 directions show nothing."""
    table = _rote_feature_rows(500, 0)
    rng = np.random.default_rng(3)
    drawn = rng.normal(size=(len(table), 24))
    slopes = np.where(np.arange(24) % 2, 1, -1) / np.sqrt(24)
    inputs = neighbour_study(folder, table, {f"reading_{place}": drawn[:, place]
                                             for place in range(24)},
                             drawn @ slopes + 2 * rng.normal(size=len(table)))
    inputs.run_file["suite"]["rounds"] = "gate"
    return inputs


def neighbourhood_study(folder: Path) -> StepInputs:
    """The product of two columns, which no straight line in either sees and the nearest rows
    do."""
    table = _rote_feature_rows(500, 0)
    rng = np.random.default_rng(5)
    first, second = rng.normal(size=(2, len(table)))
    inputs = neighbour_study(folder, table, {"first": first, "second": second},
                             first * second + rng.normal(scale=0.3, size=len(table)))
    inputs.run_file["suite"]["rounds"] = "gate"
    return inputs


def repeated_units_study(folder: Path) -> StepInputs:
    """`interaction_study` for kNN: every Unit has the same Predictor rows, so only a shuffle
    inside each Unit breaks the relation."""
    inputs = interaction_study(folder)
    inputs.run_file["suite"].update(only=["knn"], interactions=0)
    return inputs


def noise_past_the_gate(folder: Path, **options: object) -> StepInputs:
    """`noise_study` with the checks before the search on: the Target gate's, which only warns,
    and kNN's own, which decides."""
    inputs = noise_study(folder, **options)
    inputs.run_file["suite"]["rounds"] = "gate"
    return inputs


def knn_refusal_of(result: StepResult) -> str:
    """Why the plain kNN fit has no rank, from the leaderboard; empty where it has one."""
    row = board_in(result).set_index("model").loc[PLAIN_KNN]
    refusal = row.get("refusal", "")
    assert bool(refusal) == pd.isna(row["slot"]), "a refused model has no rank, and says why"
    return refusal


def assert_refused_by_shuffles(refusal: str) -> None:
    """The refusal gives each kind of shuffle's p, the count of shuffles and the seed. The
    studies' rows share Units, so both kinds failed."""
    assert "nearest" in refusal, refusal
    assert re.search(rf"\b{shuffle_test.DEFAULT_COPIES}\b", refusal), refusal
    assert f"seed {steps_explore.SEED}" in refusal
    assert "whole Units" in refusal and "inside each Unit" in refusal
    shown_p = [float(each) for each in re.findall(r"p = (\d\.\d+)", refusal)]
    assert len(shown_p) == 2 and min(shown_p) > shuffle_test.ALPHA, refusal
    assert "1 Target in 10" in refusal, "two tries at 0.05 pass noise up to 1 time in 10"
    assert "contrast" not in refusal, "the contrast is no gate"


@pytest.mark.usefixtures("without_screens")
@pytest.mark.parametrize("kind", ["numeric", "boolean"])
def test_knn_is_refused_on_a_noise_target_after_its_lists_are_compared(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str) -> None:
    recorded = recorded_search(monkeypatch)
    result = searched(noise_past_the_gate(tmp_path, kind=kind))
    refusal = knn_refusal_of(result)
    assert_refused_by_shuffles(refusal)
    assert "reduced" in path_item(result, SEARCH_PROFILE)[run_summary.NEIGHBOUR_LISTS]
    assert not knn_lists_halved(recorded), "no setting of a refused model is tried"
    assert set(board_in(result)["model"]) == {"baseline (full)", PLAIN_KNN}
    # The card keeps what kNN's distances measured, beside the refusal.
    saved, words = shown_card(artifact_of(result, card_id_of("value", PLAIN_KNN)), tmp_path)
    assert saved["importances"]["not_measured"] == refusal
    assert saved["refused_by_neighbour_check"]
    assert saved["neighbour_space"]["contrast"] > 0
    assert refusal in words and "relative contrast" in words
    assert "class balancing" not in words, "none ran"


@pytest.mark.usefixtures("without_screens")
def test_rounds_off_searches_knn_on_a_noise_target_without_its_check(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    recorded = recorded_search(monkeypatch)
    result = searched(noise_study(tmp_path))
    assert knn_refusal_of(result) == ""
    assert knn_lists_halved(recorded)


@pytest.mark.usefixtures("without_screens")
def test_knn_is_refused_where_only_a_linear_fit_carried_the_target_past_the_gate(
        tmp_path: Path) -> None:
    result = searched(many_small_slopes_study(tmp_path))
    record = gate_record(result)
    assert record is not None and record["p"] <= shuffle_test.ALPHA
    assert_refused_by_shuffles(knn_refusal_of(result))


@pytest.mark.usefixtures("without_screens")
@pytest.mark.parametrize("study", [neighbourhood_study, repeated_units_study])
def test_knn_is_kept_where_its_nearest_rows_see_the_relation(
        tmp_path: Path, study: Callable[[Path], StepInputs]) -> None:
    result = searched(study(tmp_path))
    record = gate_record(result)
    assert record is not None
    assert record["neighbours"] < record["baseline"] / 1.5 < record["linear"]
    if study is repeated_units_study:
        assert record["p"] > shuffle_test.ALPHA, "a swap of whole Units sees nothing here"
    assert knn_refusal_of(result) == ""


@pytest.mark.usefixtures("without_screens")
def test_no_confirmation_value_changes_knn_s_refusal(tmp_path: Path) -> None:
    refusals = []
    for name, signal in (("noise", 0.0), ("signal", 5.0)):
        (tmp_path / name).mkdir()
        refusals.append(knn_refusal_of(searched(noise_past_the_gate(
            tmp_path / name, confirmation_signal=signal))))
    assert refusals[0]
    assert refusals[0] == refusals[1]


@pytest.mark.usefixtures("without_screens")
def test_knn_s_shuffle_test_reads_the_gate_s_bounded_sample_and_says_so(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    limits = (200, 400, 500)
    monkeypatch.setattr(halving, "RUNG_TRAINING_ROWS", limits)
    monkeypatch.setattr(steps_explore_search_halving, "RUNG_TRAINING_ROWS", limits)
    refusal = knn_refusal_of(searched(noise_past_the_gate(tmp_path)))
    assert "200 of the 500 Training rows" in refusal


@pytest.mark.usefixtures("without_screens")
def test_knn_s_shuffles_search_for_the_nearest_rows_once(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    searches = []
    kneighbors = KNeighborsMixin.kneighbors

    def counted(*args: object, **options: object) -> object:
        searches.append(1)
        return kneighbors(*args, **options)

    monkeypatch.setattr(KNeighborsMixin, "kneighbors", counted)
    assert knn_refusal_of(searched(noise_past_the_gate(tmp_path)))
    assert len(searches) < shuffle_test.DEFAULT_COPIES, "no copy searches again"


@pytest.mark.usefixtures("without_screens")
def test_the_later_steps_leave_a_refused_knn_out(tmp_path: Path) -> None:
    inputs = noise_past_the_gate(tmp_path)
    inputs.run_file["suite"]["only"] = ["knn", "shallow_tree"]
    results = through_confirmation(inputs)
    assert knn_refusal_of(results["models"])
    confirmed = artifact_of(results["confirmation"],
                            artifact_id_of("table:confirmation-scores", "value")).data
    assert "shallow_tree (full)" in set(confirmed["model"])
    assert not confirmed["model"].str.startswith("knn").any()


# --- What a kNN card says of its list and its distances -------------------------------------


@pytest.mark.usefixtures("without_screens")
def test_a_searched_knn_card_gives_its_own_result_first_with_the_measure_and_both_losses(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    recorded = recorded_search(monkeypatch)
    result = searched(mixed_study(tmp_path))
    fit = searched_knn_of(result)
    choice = card_json_of(result, "value", fit.name)["list_choice"]
    (stage,) = [each for each in recorded.stages if each.stage == search.NEIGHBOUR_STAGE]
    losses = {trial.option: trial.validation_score for trial in stage.trials}
    assert "median miss" in choice, "the Report's name for a number Target's search score"
    for option in ("full", "reduced"):
        assert number_text(losses[option]) in choice, option
    assert choice.index("was shown better") < choice.index(search.PREDICTOR_LIST_RULE)
    _, words = shown_card(artifact_of(result, card_id_of("value", fit.name)), tmp_path)
    # Where the search turned off `site_frequency`, "every Predictor" is one fewer than the
    # plain fit's, and the card says so. The newest libraries' trees keep it here.
    assert ("rote features" in words) == ("site_frequency" not in fit.predictors)


@pytest.mark.usefixtures("without_screens")
def test_a_knn_card_says_what_one_contrast_is_and_claims_no_more_than_it_shows(
        tmp_path: Path) -> None:
    result = searched(neighbourhood_study(tmp_path))
    _, words = shown_card(artifact_of(result, card_id_of("value", PLAIN_KNN)), tmp_path)
    assert "relative contrast" in words
    assert "good or bad by itself" in words
    assert "the nearest rows say little" not in words
    assert "hold the rows' main patterns" not in words
    assert "class balancing" not in words, "a number Target has no classes to balance"


def test_a_knn_card_says_class_balancing_added_rows_only_where_it_ran(tmp_path: Path) -> None:
    inputs = rare_class_inputs(tmp_path)
    inputs.run_file["suite"].update(only=["knn"], add=["smote"], interactions=0,
                                    pin={"knn": {"weights": "smote"}})
    result = searched(inputs)
    fit = searched_knn_of(result)
    for name, balanced in ((fit.name, True), (PLAIN_KNN, False)):
        _, words = shown_card(artifact_of(result, card_id_of("value", name)), tmp_path)
        assert ("class balancing added" in words) == balanced, name


def test_a_saved_knn_s_card_still_says_class_balancing_added_rows(tmp_path: Path) -> None:
    """The runner puts the hashes of a saved model's files on its card, beside what the card
    says of its rows' weights."""
    inputs = rare_class_inputs(tmp_path)
    inputs.run_file["suite"].update(only=["knn"], add=["smote"], interactions=0,
                                    pin={"knn": {"weights": "smote"}})
    result = searched(inputs)
    name = searched_knn_of(result).name
    card = artifact_of(result, card_id_of("value", name))
    weights = dict(card.data["weights"])
    assert weights["class_balance"] == "smote"
    run_folder = tmp_path / "run-explore-saved-1"
    (run_folder / "models").mkdir(parents=True)
    run_module._write_step_models(run_folder, result, set())
    saved, words = shown_card(card, tmp_path)
    assert saved["weights"] == weights
    assert {Path(file).suffix for file in saved["weight_files"]} == {".npz", ".json"}
    assert "class balancing added" in words


# --- The search's rounds, which only remove, and the record of every Predictor -------------


# What the rounds ruled out, one for each searched Target, its data:
# - `rounds`, the Run file's level;
# - `models`, one for each model compared with the baseline (none at "gate"): its `model`, its
#   best fit's name `fit`, the paired Validation `gain` (the baseline's loss less that fit's:
#   the mean absolute miss for a number, 1 - AUC for a yes/no and log loss for more classes)
#   from `gain_low` to `gain_high`, and `dropped`;
# - `cycles`, one for each time the search fitted its lists: its `lists`, each different list's
#   Predictors by its first name, and `removed`, the Predictors that left every list before the
#   next cycle, so none in the last.
# A run at "off", and one with no search, has neither this nor the record.
RULED_OUT = "profile:ruled-out"
# The record of every Predictor: one row each, with the fields of
# `predictor_record.PredictorRow` as its columns; `reliance` holds its readings' sentences.
PREDICTOR_RECORD = "table:predictor-record"
FOUR_CLASSES = {predictor_record.NOISE, predictor_record.REDUNDANT,
                predictor_record.INTERACTION_ONLY, predictor_record.UNCERTAIN}
NOISE_NAMES = [f"noise_{place}" for place in range(6)]


def at_level(inputs: StepInputs, level: str) -> StepInputs:
    """`inputs` with the Run file's `suite.rounds` at `level`."""
    inputs.run_file["suite"]["rounds"] = level
    return inputs


def ruled_out_of(result: StepResult, target: str = "value") -> dict[str, object]:
    """What the rounds ruled out for `target`."""
    return path_item(result, RULED_OUT, target)


def record_of(result: StepResult, target: str = "value") -> pd.DataFrame:
    """The record of every Predictor of `target`, by its name."""
    table = path_item(result, PREDICTOR_RECORD, target)
    assert table["predictor"].is_unique
    return table.set_index("predictor")


def product_study(folder: Path) -> StepInputs:
    """`neighbourhood_study` with OLS beside kNN: the nearest rows see the product of two
    columns, and a straight line does no better than the median."""
    inputs = neighbourhood_study(folder)
    inputs.run_file["suite"]["only"] = ["ols", "knn"]
    return inputs


def shrinking_study(folder: Path) -> StepInputs:
    """OLS on three clear signals and six Predictors the Target never reads."""
    inputs = predictor_list_study(folder, rows_per_part=240, copies=0, noise=6, seed=3)
    inputs.run_file["suite"]["interactions"] = 0
    return at_level(inputs, "shrink")


def near_copies_study(folder: Path) -> StepInputs:
    """Three signals, a near copy of each and 40 noise Predictors on 60 Training rows, with the
    test grid run: OLS is clearly best on a screen's short list, which has one of each pair."""
    return at_level(with_test_grid(predictor_list_study(
        folder, rows_per_part=60, copies=3, noise=40, seed=5)), "one")


def importance_measured_for(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Record the fits whose permutation importance the models step measures with intervals."""
    measured = []
    measure = understanding.permutation_importances_of

    def recording(fit: suite_models.FittedModel, *args: object, **options: object
                  ) -> understanding.Importances:
        if options.get("resamples") != 0:
            measured.append(fit.name)
        return measure(fit, *args, **options)

    monkeypatch.setattr(understanding, "permutation_importances_of", recording)
    monkeypatch.setattr(model_cards, "permutation_importances_of", recording, raising=False)
    return measured


def planted_importance(monkeypatch: pytest.MonkeyPatch,
                       holds_zero: Callable[[list[str]], list[str]]) -> None:
    """Every importance interval lies above 0 but those of the Predictors `holds_zero` picks
    from a fit's own."""
    measure = understanding.permutation_importances_of

    def planted(fit: suite_models.FittedModel, *args: object, **options: object
                ) -> understanding.Importances:
        measured = measure(fit, *args, **(options | {"resamples": 0}))
        unclear = set(holds_zero(list(fit.predictors)))
        table = measured.table.assign(importance=0.5, interval_high=1.0)
        table["interval_low"] = [-0.5 if unclear & set(names) else 0.1
                                 for names in table["predictors"]]
        return dataclasses.replace(measured, table=table, resamples=RESAMPLES)

    monkeypatch.setattr(understanding, "permutation_importances_of", planted)


def assert_only_removes(cycles: list[dict[str, object]]) -> None:
    """Each cycle's lists hold just what the cycle before kept, and the last removed none."""
    for cycle in cycles:
        lists = [frozenset(listed) for listed in cycle["lists"].values()]
        assert len(lists) == len(set(lists)), "each different list once"
    for before, after in itertools.pairwise(cycles):
        assert before["removed"], "a round that removes nothing is the last"
        assert set(after["lists"]["full"]) == (set(before["lists"]["full"])
                                               - set(before["removed"]))
        for listed in after["lists"].values():
            assert not set(listed) & set(before["removed"])
    assert cycles[-1]["removed"] == []


def test_a_run_file_without_the_rounds_runs_one_cycle(tmp_path: Path) -> None:
    result = searched(gate_study(tmp_path, signal=2.0))
    found = ruled_out_of(result)
    assert found["rounds"] == "one"
    assert len(found["cycles"]) == 1


@pytest.mark.usefixtures("without_screens")
def test_a_model_no_better_than_the_baseline_keeps_its_score_but_loses_its_rank(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    measured = importance_measured_for(monkeypatch)
    result = searched(at_level(product_study(tmp_path), "one"))
    compared = {row["model"]: row for row in ruled_out_of(result)["models"]}
    assert set(compared) == {"ols", "knn"}, "the baseline isn't compared with itself"
    assert compared["ols"]["dropped"] and not compared["knn"]["dropped"]
    board = board_in(result).set_index("model")
    missed = path_item(result, "table:model-scores").set_index("model")["mean_absolute_error"]
    for row in compared.values():
        assert row["dropped"] == (not row["gain_low"] > 0)
        assert row["gain_low"] <= row["gain"] <= row["gain_high"]
        assert row["gain"] == pytest.approx(missed["baseline (full)"] - missed[row["fit"]])
        fits = board[board.index.str.startswith(row["model"])]
        assert board.loc[row["fit"], "median_error"] == fits["median_error"].min(), "its best"
    dropped = board[board.index.str.startswith("ols")]
    assert dropped["slot"].isna().all(), "no slot and no pick"
    assert np.isfinite(dropped["median_error"].astype(float)).all(), "its score, still shown"
    assert dropped["refusal"].str.contains("baseline").all(), "with the reason"
    assert number_text(compared["ols"]["gain_low"]) in dropped["refusal"].iloc[0]
    kept = board[~board.index.str.startswith("ols")]
    assert kept["slot"].notna().all() and kept["refusal"].eq("").all()
    assert not [name for name in measured if name.startswith("ols")]
    assert [name for name in measured if name.startswith("knn")]


@pytest.mark.usefixtures("without_screens")
def test_a_dropped_model_s_card_says_why_its_importance_was_not_measured(
        tmp_path: Path) -> None:
    result = searched(at_level(product_study(tmp_path), "one"))
    card = card_json_of(result, "value", "ols (full)")
    assert card["importances"]["table"] == []
    assert "baseline" in card["importances"]["not_measured"]
    assert card["importances"]["not_measured"].startswith("This run dropped ols:")
    assert "refused_by_neighbour_check" not in card
    assert card["predictors"], "the rest of the card, as before"


@pytest.mark.usefixtures("without_screens")
def test_a_dropped_model_has_no_segment_table(tmp_path: Path) -> None:
    inputs = at_level(product_study(tmp_path), "one")
    inputs.run_file["suite"].update(search="default", budget=SMALL_BUDGET)
    segments_step = through_segments(inputs)["segments_and_leads"]
    # Each compared model has a table of its own, named in its id, and a best model's name is
    # in the table of the best.
    texts = [f"{artifact.id} {artifact.data.to_csv()}" for artifact in segments_step.artifacts
             if isinstance(artifact.data, pd.DataFrame)]
    assert any("knn" in text for text in texts), "the surviving model's Segments"
    assert not any(re.search(r"\bols\b", text) for text in texts)


@pytest.mark.usefixtures("without_screens")
def test_the_gate_level_drops_no_model_and_searches_as_off_does(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    measured = importance_measured_for(monkeypatch)
    boards = {}
    for level in ("off", "gate"):
        (tmp_path / level).mkdir()
        result = searched(at_level(product_study(tmp_path / level), level))
        boards[level] = board_in(result)
    pd.testing.assert_frame_equal(boards["off"], boards["gate"])
    assert "ols (full)" in measured
    assert ruled_out_of(result)["models"] == []


def test_the_baseline_is_the_pick_where_no_model_beats_it(tmp_path: Path) -> None:
    result = searched(at_level(gate_study(tmp_path), "one"))
    (ols,) = ruled_out_of(result)["models"]
    assert ols["model"] == "ols" and ols["dropped"]
    board = board_in(result)
    assert board.loc[board["slot"].notna(), "model"].tolist() == ["baseline (full)"]
    assert not record_of(result)["in_pick"].any(), "the baseline reads no Predictor"


@pytest.mark.parametrize("signal", [0.0, 2.0])
@pytest.mark.parametrize("level", ["gate", "one", "shrink"])
def test_every_predictor_is_in_the_record_at_every_level(
        tmp_path: Path, level: str, signal: float) -> None:
    # A signal of 0 fails the gate.
    result = searched(at_level(gate_study(tmp_path, signal=signal), level))
    record = record_of(result)
    assert {"staff", "load"} <= set(record.index)
    pick = str(board_in(result).dropna(subset="slot").iloc[0]["model"])
    read = {entry["name"] for entry in card_json_of(result, "value", pick)["predictors"]}
    for name in ("staff", "load"):
        assert record.loc[name, "in_pick"] == (name in read), name
    left_out = record[~record["in_pick"].astype(bool)]
    assert set(left_out["kind"]) <= FOUR_CLASSES
    assert left_out["evidence"].str.len().gt(0).all()


@pytest.mark.parametrize(("level", "setting"), [("off", "default"), ("one", "off")])
def test_the_rounds_add_nothing_where_they_are_off_or_there_is_no_search(
        tmp_path: Path, level: str, setting: str) -> None:
    result = searched(at_level(gate_study(tmp_path, signal=2.0), level), setting)
    for prefix in (RULED_OUT, PREDICTOR_RECORD):
        assert artifact_of(result, artifact_id_of(prefix, "value"), missing_ok=True) is None
    assert "refusal" not in board_in(result), "no model dropped"


def test_the_record_classes_what_the_pick_leaves_out_and_names_its_near_copy(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    recorded = recorded_search(monkeypatch)
    result = searched(near_copies_study(tmp_path))
    record = record_of(result)
    assert len(record) == 46, "every Predictor offered"
    in_pick = set(record.index[record["in_pick"].astype(bool)])
    pick = str(board_in(result).iloc[0]["model"])
    assert in_pick == {entry["name"] for entry in
                       card_json_of(result, "value", pick)["predictors"]}
    # `signal_n` and `copy_n` are near copies of each other.
    pairs = {f"{kind}_{place}": f"{other}_{place}" for place in range(3)
             for kind, other in (("signal", "copy"), ("copy", "signal"))}
    repeats = [name for name, copy in pairs.items() if copy in in_pick and name not in in_pick]
    assert repeats, "the pick reads one of a pair"
    for name in repeats:
        assert record.loc[name, "kind"] == predictor_record.REDUNDANT, name
        assert record.loc[name, "partner"] == pairs[name]
        assert abs(record.loc[name, "correlation"]) >= predictor_record.NEAR_COPY
        # The two lists compared differ in many Predictors, so no gain is this one's own.
        assert "not isolated" in record.loc[name, "contribution"]
    noise = record[record.index.str.startswith("noise")]
    assert (noise["kind"] == predictor_record.NOISE).mean() > 0.8
    (cycle,) = ruled_out_of(result)["cycles"]
    assert set(cycle["lists"]) == set(predictors_stage_of(recorded).options)
    assert len(cycle["lists"]["full"]) == 46
    assert_only_removes([cycle])


def test_a_missing_measurement_leaves_a_predictor_uncertain_never_noise(
        tmp_path: Path) -> None:
    # The test grid's result isn't there, so no Predictor has its own association measured.
    inputs = near_copies_study(tmp_path)
    del inputs.earlier[GRID_STEP]
    record = record_of(searched(inputs))
    noise = record[record.index.str.startswith("noise") & ~record["in_pick"].astype(bool)]
    assert len(noise)
    assert not (record["kind"] == predictor_record.NOISE).any()
    assert noise["association"].str.contains("unavailable").all()


@pytest.mark.usefixtures("without_screens")
def test_only_surviving_models_say_whether_they_relied_on_a_predictor(tmp_path: Path) -> None:
    record = record_of(searched(at_level(product_study(tmp_path), "one")))
    for name in ("first", "second"):
        reliance = record.loc[name, "reliance"]
        assert re.search(r"\bknn\b[^.]* relied on it", reliance), reliance
        assert not re.search(r"\bols\b", reliance), reliance


def test_round_four_removes_what_no_model_needs_unless_a_screen_kept_it(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    planted_screens(monkeypatch, {})
    # ReliefF kept `noise_0`, though its VIF pruning then left it out. Elastic net's list and
    # the pruned one aren't screens, and protect nothing.
    relief = dataclasses.replace(screen_giving("relief", ["signal_0"]),
                                 kept=("signal_0", "noise_0"))
    monkeypatch.setattr(screens, "relief", lambda *_, **__: relief)
    planted_importance(monkeypatch, lambda read: [name for name in read
                                                  if name.startswith("noise")])
    result = searched(shrinking_study(tmp_path))
    cycles = ruled_out_of(result)["cycles"]
    assert_only_removes(cycles)
    assert len(cycles) == 2
    assert sorted(cycles[0]["removed"]) == NOISE_NAMES[1:]
    record = record_of(result)
    assert {*NOISE_NAMES, "signal_0", "signal_1", "signal_2"} <= set(record.index), (
        "a removed Predictor never leaves the record")


def test_the_shrinking_stops_after_three_cycles(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Each cycle's own fits show one more Predictor they don't need, six times if let.
    planted_screens(monkeypatch, {})
    planted_importance(monkeypatch, lambda read: [name for name in read
                                                  if name.startswith("noise")][-1:])
    cycles = ruled_out_of(searched(shrinking_study(tmp_path)))["cycles"]
    assert_only_removes(cycles)
    assert [len(cycle["removed"]) for cycle in cycles] == [1, 1, 0]


def test_a_cycle_searched_again_lets_its_fits_go(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    planted_screens(monkeypatch, {})
    planted_importance(monkeypatch, lambda read: [name for name in read
                                                  if name.startswith("noise")][-1:])
    search_cycle = steps_explore_search_rounds._search_cycle_of
    fitted = []
    held = []

    def recording(*args: object) -> object:
        gc.collect()
        held.append(sum(fit() is not None for fit in fitted))
        cycle = search_cycle(*args)
        fitted.extend(weakref.ref(fit) for fit in cycle.fits)
        return cycle

    monkeypatch.setattr(steps_explore_search_rounds, "_search_cycle_of", recording)
    searched(shrinking_study(tmp_path))
    assert len(held) == 3 and fitted, "each cycle searched, and fits made"
    assert held == [0, 0, 0], "the searched fits still held when each cycle starts"


def test_shrinking_that_removes_nothing_is_one_cycle_s_search(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    planted_screens(monkeypatch, {})
    planted_importance(monkeypatch, lambda read: [])
    found = {}
    for level in ("one", "shrink"):
        (tmp_path / level).mkdir()
        found[level] = searched(at_level(shrinking_study(tmp_path / level), level))
        assert len(ruled_out_of(found[level])["cycles"]) == 1
    pd.testing.assert_frame_equal(board_in(found["one"]), board_in(found["shrink"]))


# --- Round 3's measure for each Target type, its correction and its ties -------------------


# A Target of each type on 200 Validation rows, 1 Training row for each, beside one column no
# planted fit reads.
JUDGED_ROWS = 200
CLASS_LABELS = ["high", "low", "middle"]


def judged_rows(kind: str, *, scale: float = 1.0) -> suite_models.ModelRows:
    """`JUDGED_ROWS` Training rows then as many Validation rows of a Target of `kind`: normal
    numbers times `scale`, one yes in three rows, or as many of each of CLASS_LABELS."""
    rng = np.random.default_rng(15)
    count = 2 * JUDGED_ROWS
    if kind == "numeric":
        target = pd.Series(scale * rng.normal(size=count))
    else:
        codes = np.arange(count) % len(CLASS_LABELS)
        target = pd.Series(pd.Categorical.from_codes(codes, categories=CLASS_LABELS))
        if kind == "boolean":
            target = pd.Series(pd.Categorical(codes == 1, categories=[False, True]))
    part = pd.Series(pd.Categorical(np.repeat(PARTS[:2], JUDGED_ROWS), categories=PARTS))
    table = {"load": pd.Series(rng.normal(size=count)), "target": target, "part": part}
    return suite_models.model_rows_of(table, "target", kind, {"full": ["load"]}, seed=7,
                                      level=0.95)


def baseline_answer(rows: suite_models.ModelRows) -> np.ndarray:
    """What the baseline predicts for each of `rows`."""
    fit = suite_models.fit_baseline(rows, "full")
    return suite_models.predictions_of(fit, rows, np.arange(len(rows.values)))


def leaning(rows: suite_models.ModelRows, share: float) -> np.ndarray:
    """The baseline's predictions moved `share` of the way to each row's real Target."""
    actual = rows.values
    if len(rows.classes) > 2:
        actual = np.eye(len(rows.classes))[actual.astype(int)]
    return (1 - share) * baseline_answer(rows) + share * actual


def judged_by_name(rows: suite_models.ModelRows, predictions: dict[str, np.ndarray]
                   ) -> dict[str, steps_explore_search_rounds._JudgedModel]:
    """Round 3's answer for each model of `predictions`, which holds what each fit predicts on
    every row by the fit's name, such as "ols (full)"; the baseline is the real one."""
    predictions = {"baseline (full)": baseline_answer(rows), **predictions}
    planted = {name.partition(" ")[0] for name in predictions}

    def predict(fit: SimpleNamespace, _rows: suite_models.ModelRows, positions: np.ndarray
                ) -> np.ndarray:
        return predictions[fit.name][positions]

    models = tuple(dataclasses.replace(row, predict=predict) if row.name in planted else row
                   for row in suite_models.MODELS)
    fits = [SimpleNamespace(name=name, row=name.partition(" ")[0], straightened=None)
            for name in predictions]
    with pytest.MonkeyPatch.context() as patch, fewer_resamples():
        patch.setattr(suite_models, "MODELS", models)
        judged = steps_explore_search_rounds._judged_models_of(rows, fits, "one")
    return {model.model: model for model in judged}


def test_a_number_target_s_models_are_judged_by_their_mean_absolute_miss() -> None:
    rows = judged_rows("numeric")
    actual, baseline = rows.values, baseline_answer(rows)
    limit = np.quantile(np.abs(actual - baseline), 0.7)
    far = np.abs(actual - baseline) > limit
    # `ols` helps only the rows the baseline misses by most, and leaves them past the median
    # miss, which stays as it was. `robust_regression` is nearer on most rows, so its median
    # miss is smaller, and far off on the rest.
    helps_far = np.where(far, actual - limit * np.sign(actual - baseline), baseline)
    hurts_far = np.where(far, baseline - 9 * np.sign(actual - baseline),
                         (actual + baseline) / 2)
    judged = judged_by_name(rows, {"ols (full)": helps_far,
                                                "robust_regression (full)": hurts_far})
    on = slice(JUDGED_ROWS, None)
    for model, predicted in (("ols", helps_far), ("robust_regression", hurts_far)):
        gain = np.mean(np.abs(actual - baseline)[on]) - np.mean(np.abs(actual - predicted)[on])
        assert judged[model].gain == pytest.approx(gain), model
        low, high = judged[model].interval
        assert low <= gain <= high
    assert not judged["ols"].reason
    assert "robust_regression" in judged["robust_regression"].reason


def test_the_mean_absolute_miss_counts_each_row_by_its_weight() -> None:
    rows = judged_rows("numeric")
    weights = np.where(np.arange(len(rows.values)) % 4 == 0, 5.0, 1.0)
    rows = dataclasses.replace(rows, weights=weights)
    predicted = np.where(weights > 1, rows.values, baseline_answer(rows))
    judged = judged_by_name(rows, {"ols (full)": predicted})["ols"]
    missed = np.abs(rows.values - baseline_answer(rows)) - np.abs(rows.values - predicted)
    assert judged.gain == pytest.approx(np.average(missed[JUDGED_ROWS:],
                                                   weights=weights[JUDGED_ROWS:]))


def test_a_yes_no_target_s_models_are_judged_by_auc_and_more_classes_by_log_loss() -> None:
    rows = judged_rows("boolean")
    # Every yes above every no, at chances so low that their log loss is far worse than the
    # baseline's.
    ranks_well = 0.001 + 0.001 * rows.values
    judged = judged_by_name(rows, {"logit (full)": ranks_well})["logit"]
    assert judged.gain == pytest.approx(0.5) and not judged.reason
    rows = judged_rows("categorical")
    chances = leaning(rows, 0.3)
    actual = rows.values.astype(int)
    every = np.arange(len(actual))
    judged = judged_by_name(rows, {"multinomial_logit (full)": chances}
                            )["multinomial_logit"]
    gained = np.log(chances[every, actual]) - np.log(baseline_answer(rows)[every, actual])
    assert judged.gain == pytest.approx(gained[JUDGED_ROWS:].mean()) and not judged.reason


@pytest.mark.parametrize("kind", ["numeric", "boolean", "categorical"])
def test_only_a_yes_no_target_s_intervals_allow_for_every_fit_compared(
        kind: str) -> None:
    rows = judged_rows(kind)
    # The best fit ranks some rows wrong, so an AUC has an interval.
    best = leaning(rows, 0.2)
    turned = np.arange(len(best)) % 5 == 0
    best[turned] = 2 * baseline_answer(rows)[turned] - best[turned]
    weaker = (best + baseline_answer(rows)) / 2
    alone = {"gradient_boosting (full)": best}
    # Two of the four fits are of one model: every fit counts, not every model.
    beside = alone | {"gradient_boosting (search)": weaker, "random_forest (full)": weaker,
                      "random_forest (search)": weaker}
    corrected = dataclasses.replace(rows, level=1 - (1 - rows.level) / 4)
    expected_on = corrected if kind == "boolean" else rows
    found = judged_by_name(rows, beside)["gradient_boosting"]
    expected = judged_by_name(expected_on, alone)["gradient_boosting"]
    assert found.best.name == "gradient_boosting (full)"
    assert found.gain == expected.gain
    assert found.interval == pytest.approx(expected.interval)
    assert found.level == pytest.approx(expected_on.level)
    if kind == "boolean":
        uncorrected = judged_by_name(rows, alone)["gradient_boosting"]
        assert found.interval[0] < uncorrected.interval[0]


def test_a_dropped_yes_no_model_s_reason_gives_the_level_its_interval_was_made_at() -> None:
    rows = judged_rows("boolean")
    noise = np.random.default_rng(3).uniform(0.3, 0.7, size=(5, len(rows.values)))
    names = ["logit", "random_forest", "gradient_boosting", "shallow_tree", "knn"]
    judged = judged_by_name(rows, {f"{name} (full)": noise[place]
                                                for place, name in enumerate(names)})
    # 5% shared among five fits.
    dropped = [model for model in judged.values() if model.reason]
    assert dropped
    for model in dropped:
        assert "99%" in model.reason, model.reason


@pytest.mark.parametrize("kind", ["numeric", "boolean", "categorical"])
def test_a_fit_that_gives_the_baseline_s_own_answer_gains_nothing(
        kind: str) -> None:
    rows = judged_rows(kind)
    # Rounding alone sets the two apart, and by luck always towards the real Target.
    model = {"numeric": "ols", "boolean": "logit", "categorical": "multinomial_logit"}[kind]
    judged = judged_by_name(rows, {f"{model} (full)": leaning(rows, 1e-14)})[model]
    assert judged.gain == 0
    assert model in judged.reason, "dropped, as it says nothing the baseline doesn't"


@pytest.mark.parametrize("scale", [1e-12, 1e9])
def test_a_tie_with_the_baseline_is_told_on_a_target_of_any_scale(
        scale: float) -> None:
    rows = judged_rows("numeric", scale=scale)
    judged = judged_by_name(rows, {"ols (full)": leaning(rows, 1e-14),
                                                "knn (full)": leaning(rows, 0.5)})
    assert judged["ols"].gain == 0 and judged["ols"].reason
    assert judged["knn"].gain > 0 and not judged["knn"].reason


def test_each_class_s_pick_is_a_fit_that_was_shown_to_beat_the_baseline(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Each class's board ranks by AUC. The plain fit gives each row's own class a higher chance
    # than the other rows get, so it would lead every board, at chances so far off that its log
    # loss is much worse than the baseline's. The search's fit is the one that beats it.
    plain = suite_models.model_row("multinomial_logit")

    def predict(fit: suite_models.FittedModel, rows: suite_models.ModelRows,
                positions: np.ndarray) -> np.ndarray:
        if fit.predictor_set != "full":
            return plain.predict(fit, rows, positions)
        chances = np.tile([0.97, 0.01, 0.01], (len(positions), 1))
        chances[np.arange(len(positions)), rows.values[positions].astype(int)] += 0.01
        return chances

    monkeypatch.setattr(suite_models, "MODELS", tuple(
        dataclasses.replace(row, predict=predict) if row.name == plain.name else row
        for row in suite_models.MODELS))
    inputs = at_level(class_study(tmp_path), "one")
    inputs.run_file["suite"].update(only=["multinomial_logit"], add=[])
    result = searched(inputs)
    (judged,) = ruled_out_of(result)["models"]
    assert not judged["dropped"] and judged["fit"] != "multinomial_logit (full)"
    prefix = artifact_id_of("table:leaderboard", "value")
    boards = [item.data for item in result.artifacts if item.id.startswith(prefix)]
    assert len(boards) == 3, "one for each class"
    for board in boards:
        assert "multinomial_logit (full)" in set(board["model"]), "its score, still shown"
        assert board.loc[board["slot"] == 1, "model"].tolist() == [judged["fit"]]


def judged_models_job(monkeypatch: pytest.MonkeyPatch, validation_rows: int, models: int
                      ) -> Callable[[], object]:
    """The rounds' comparison of `models` models with the baseline on `validation_rows` rows,
    each model's predictions made as it is read."""
    rows = few_directions_rows(100, 4, validation_rows=validation_rows)

    def predicted(fit: SimpleNamespace, rows: suite_models.ModelRows, positions: np.ndarray
                  ) -> np.ndarray:
        if fit.row == run_plan.BASELINE_ROW:
            return np.zeros(len(positions))
        return rows.values[positions] * 0.5

    patch_where_read(monkeypatch, "predictions_of", predicted)
    names = [run_plan.BASELINE_ROW, *(f"model {place}" for place in range(models))]
    fits = [SimpleNamespace(row=name, name=name) for name in names]

    def judge() -> None:
        with fewer_resamples():
            judged = steps_explore_search_rounds._judged_models_of(rows, fits, "one")
        assert len(judged) == models and not any(model.reason for model in judged)

    return judge


@pytest.mark.scaling
@pytest.mark.slow
def test_comparing_the_models_with_the_baseline_scales_with_the_models(
        monkeypatch: pytest.MonkeyPatch) -> None:
    scaling.check_time_scales(lambda models: judged_models_job(monkeypatch, 50_000, models),
                              (4, 8))
    scaling.check_peak_flat(lambda models: judged_models_job(monkeypatch, 50_000, models),
                            (4, 8))


def test_the_record_of_a_target_of_classes_names_the_class_its_model_is_chosen_for(
        tmp_path: Path) -> None:
    inputs = class_study(tmp_path)
    inputs.run_file["suite"]["only"] = ["multinomial_logit"]
    result = searched(inputs)
    caption = artifact_of(result, artifact_id_of(PREDICTOR_RECORD, "value")).caption
    first = artifact_of(result, artifact_id_of("table:model-scores", "value")).data["class"]
    named = next(label for label in first if label)
    assert f"the chosen model for value = {named}" in caption
    assert "Another class can have another chosen model" in caption


def test_one_cycle_removes_no_predictor_whatever_the_importance(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    planted_screens(monkeypatch, {})
    planted_importance(monkeypatch, lambda read: read)
    (cycle,) = ruled_out_of(searched(at_level(shrinking_study(tmp_path), "one")))["cycles"]
    assert cycle["removed"] == []


@pytest.mark.parametrize("level", ["one", "shrink"])
def test_a_run_repeats_exactly_from_its_seed_at_every_level(
        tmp_path: Path, level: str) -> None:
    results = []
    for name in ("first", "second"):
        (tmp_path / name).mkdir()
        results.append(searched(at_level(shrinking_study(tmp_path / name), level)))
    first, second = results
    assert ruled_out_of(first) == ruled_out_of(second)
    pd.testing.assert_frame_equal(board_in(first), board_in(second))
    pd.testing.assert_frame_equal(record_of(first), record_of(second))


def test_no_confirmation_value_changes_what_the_rounds_rule_out(tmp_path: Path) -> None:
    found = []
    for name, confirmation_signal in (("same", 2.0), ("reversed", -2.0)):
        (tmp_path / name).mkdir()
        found.append(searched(at_level(gate_study(
            tmp_path / name, signal=2.0, confirmation_signal=confirmation_signal), "shrink")))
    assert ruled_out_of(found[0]) == ruled_out_of(found[1])
    pd.testing.assert_frame_equal(record_of(found[0]), record_of(found[1]))


def test_the_later_steps_read_a_target_whose_every_model_was_dropped(tmp_path: Path) -> None:
    earlier = through_confirmation(at_level(gate_study(tmp_path), "one"))
    confirmed = artifact_of(earlier["confirmation"],
                            artifact_id_of("table:confirmation-scores", "value")).data
    assert set(confirmed["model"]) == {"baseline (full)"}


def test_the_guide_tells_the_search_s_rounds_from_halving_s() -> None:
    (entry,) = entries_of(["guided-search"])
    for level in ("off", "gate", "one", "shrink"):
        assert re.search(rf'"{level}"|&quot;{level}&quot;', entry), level
    assert "halving rounds" in entry


# --- Which fits' permutation importance is measured -----------------------------------------


def with_one_slot(inputs: StepInputs) -> StepInputs:
    """`inputs` with one model shown on each leaderboard, so most fits are outside it."""
    inputs.run_file["suite"]["leaderboard"] = 1
    return inputs


def two_winners_study(folder: Path) -> StepInputs:
    """Three classes: `load` makes a row more likely "line" the higher it is, which a straight
    line ranks best, and every other row is "far" or "near" by how far `staff` is from 0, which
    it can't rank."""
    table = _rote_feature_rows(320, 0)
    rng = np.random.default_rng(62)
    for name in ("staff", "load"):
        table[name] = rng.normal(size=len(table))
    line = rng.random(len(table)) < 1 / (1 + np.exp(-2.0 * table["load"]))
    table["value"] = np.select([line, table["staff"].abs() > 0.67], ["line", "far"], "near")
    inputs = _rote_feature_inputs(folder, table, ["staff", "load"], split_date=None,
                                  kinds={"value": "categorical"})
    inputs.run_file["suite"]["only"] = ["multinomial_logit", "shallow_tree", "naive_bayes"]
    return inputs


def winners_of(result: StepResult) -> list[str]:
    """The model in the first slot of each leaderboard of "value", one for each view."""
    prefix = artifact_id_of("table:leaderboard", "value")
    return [str(board.data.dropna(subset="slot").iloc[0]["model"])
            for board in result.artifacts if board.id.startswith(prefix)]


def assert_importance_only_for(result: StepResult, measured: list[str], needed: set[str]
                               ) -> None:
    """Only the `needed` fits were `measured`, each once, and each other card says why not. The
    baseline has no Predictor to shuffle, so either is right for it."""
    baseline = "baseline (full)"
    assert sorted(set(measured) - {baseline}) == sorted(needed - {baseline})
    assert len(measured) == len(set(measured)), "each fit once"
    # A card's "model" is its row alone, such as "ols", so its id tells which fit it is of.
    prefix = card_id_of("value", "")
    cards = {item.id: item.data["importances"] for item in result.artifacts
             if item.id.startswith(prefix)}
    del cards[card_id_of("value", baseline)]
    for name in needed - {baseline}:
        importances = cards.pop(card_id_of("value", name))
        assert importances["table"], name
        assert "not_measured" not in importances, name
    for card_id, importances in cards.items():
        assert importances["table"] == [], card_id
        assert importances["not_measured"], card_id


def test_importance_is_measured_once_for_the_models_any_class_s_leaderboard_shows(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    measured = importance_measured_for(monkeypatch)
    result = searched(with_one_slot(two_winners_study(tmp_path)), "off")
    winners = winners_of(result)
    assert len(winners) == 3 and len(set(winners)) == 2, "two classes share a winner"
    assert_importance_only_for(result, measured, set(winners))
    (outside,) = {"multinomial_logit (full)", "shallow_tree (full)",
                  "naive_bayes (full)"} - set(winners)
    why = card_json_of(result, "value", outside)["importances"]["not_measured"]
    assert "leaderboard" in why.lower()


@pytest.mark.parametrize("level", ["gate", "one"])
def test_importance_is_also_measured_for_the_fits_the_record_reads(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, level: str) -> None:
    measured = importance_measured_for(monkeypatch)
    inputs = with_one_slot(at_level(gate_study(tmp_path, signal=2.0), level))
    inputs.run_file["suite"]["only"] = ["ols", "shallow_tree"]
    result = searched(inputs)
    board = board_in(result)
    # The record judges each surviving model by its best fit, shown on the leaderboard or not.
    best = {board.loc[board["model"].str.startswith(model), "model"].iloc[0]
            for model in ("ols", "shallow_tree")}
    assert_importance_only_for(result, measured, best | set(winners_of(result)))
    reliance = record_of(result).loc["staff", "reliance"]
    for name in best:
        assert name in reliance
    assert "not measured" not in reliance


@pytest.mark.usefixtures("without_screens")
def test_a_dropped_model_is_not_measured_whatever_the_leaderboard_shows(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    measured = importance_measured_for(monkeypatch)
    result = searched(with_one_slot(at_level(product_study(tmp_path), "one")))
    (best_knn,) = [row["fit"] for row in ruled_out_of(result)["models"] if not row["dropped"]]
    assert_importance_only_for(result, measured, {best_knn, *winners_of(result)})
    assert board_in(result)["model"].str.startswith("ols").any(), "still shown"
    why = card_json_of(result, "value", "ols (full)")["importances"]["not_measured"]
    assert "baseline" in why, "its own reason, not the leaderboard's"


def test_the_shorter_lists_measure_no_fit_twice(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    planted_screens(monkeypatch, {})
    planted_importance(monkeypatch, lambda read: [name for name in read
                                                  if name in NOISE_NAMES])
    measured = []
    planted = understanding.permutation_importances_of

    def recording(fit: suite_models.FittedModel, *args: object, **options: object
                  ) -> understanding.Importances:
        measured.append(fit.name)
        return planted(fit, *args, **options)

    monkeypatch.setattr(understanding, "permutation_importances_of", recording)
    result = searched(with_one_slot(shrinking_study(tmp_path)))
    assert len(ruled_out_of(result)["cycles"]) > 1, "searched again on shorter lists"
    assert len(measured) == len(set(measured)), measured
    (winner,) = winners_of(result)
    assert card_json_of(result, "value", winner)["importances"]["table"]


def test_a_model_dropped_after_an_earlier_cycle_measured_it_shows_no_interval(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    planted_screens(monkeypatch, {})
    planted_importance(monkeypatch, lambda read: [name for name in read
                                                  if name in NOISE_NAMES])
    measured = importance_measured_for(monkeypatch)
    judge = steps_explore_search_rounds._judged_models_of
    cycles = itertools.count(1)

    def judged(rows: suite_models.ModelRows, fits: list[suite_models.FittedModel], level: str
               ) -> list[object]:
        # The plain fit is OLS's best in the first cycle, and OLS is dropped in the second.
        plain = next(fit for fit in fits if fit.row == "ols")
        reason = "" if next(cycles) == 1 else "OLS no longer beats the baseline."
        return [dataclasses.replace(model, best=plain, reason=reason)
                if model.model == "ols" else model for model in judge(rows, fits, level)]

    patch_where_read(monkeypatch, "_judged_models_of", judged)
    result = searched(shrinking_study(tmp_path))
    assert len(ruled_out_of(result)["cycles"]) > 1, "searched again on shorter lists"
    assert "ols (full)" in measured
    importances = card_json_of(result, "value", "ols (full)")["importances"]
    assert importances["table"] == []
    assert importances["not_measured"].startswith("OLS no longer beats the baseline.")
    assert "An earlier cycle measured its importance" in importances["not_measured"]
    # 62's reader, stop 1: "was measured", then "was not measured", on one card.
    assert importances["not_measured"].endswith("so this card shows no importance table.")
    _, words = shown_card(artifact_of(result, card_id_of("value", "ols (full)")), tmp_path)
    assert "was not measured" not in words


# --- Models read beside their size ----------------------------------------------------------


# The leaderboard's `predictor_count` is how many Predictors each fit reads, an interaction
# counted by the Predictors it is made from, `size_group` the count's group, and
# `best_with_fewer` the best ranked model that reads strictly fewer, empty where none does. The
# baseline reads none: its count is 0, it has no group, and it isn't a model with fewer.
# SIZE_GROUPS has a row for each group a ranked model is in: its best `model`, that model's
# `predictor_count`, its loss less the overall best's (`loss_less_best`, `_low` and `_high` too,
# paired on the same resamples) and `within_best`. There is one table for each leaderboard.
SIZE_GROUPS = "table:size-groups"
# One table a Target, a row for each `model` searched: `best_list`, the list its best fit
# reads, with its `best_count` and `best_loss`, and `smallest_list`, the smallest list within
# one standard error of it, with `smallest_count`, `smallest_loss` and the paired
# `loss_less_best`, with `_low` and `_high`.
SMALLEST_LISTS = "table:smallest-lists"


@pytest.mark.parametrize(("count", "group"), [
    (0, ""), (1, "1-2"), (2, "1-2"), (3, "3-4"), (4, "3-4"), (5, "5-8"), (8, "5-8"),
    (9, "9-16"), (16, "9-16"), (17, "17+"), (400, "17+")])
def test_a_model_s_size_group_doubles_from_two_predictors(count: int, group: str) -> None:
    assert steps_explore_model_sizes._size_group_of(count) == group


def assert_sizes_read_from(board: pd.DataFrame, groups: pd.DataFrame, measure: str,
                           sign: int) -> None:
    """The size columns of `board` and its table of `groups` say what its ranked rows, best
    first, do. `sign` times `measure` is the loss, the smaller the better."""
    ranked = board[board["slot"].notna() & ~board["model"].str.startswith("baseline")]
    seen = ranked.to_dict("records")
    for row in seen:
        assert row["size_group"] == steps_explore_model_sizes._size_group_of(
            row["predictor_count"])
        fewer = [other["model"] for other in seen
                 if other["predictor_count"] < row["predictor_count"]]
        assert row["best_with_fewer"] == (fewer[0] if fewer else ""), row["model"]
        if fewer:
            score = ranked.set_index("model").at[fewer[0], measure]
            assert row["score_with_fewer"] == score, row["model"]
        else:
            assert pd.isna(row["score_with_fewer"]), row["model"]
    assert groups["size_group"].is_unique
    assert set(groups["size_group"]) == set(ranked["size_group"]), "only groups with a model"
    winner = seen[0]
    for found in groups.to_dict("records"):
        best = next(row for row in seen if row["size_group"] == found["size_group"])
        assert (found["model"], found["predictor_count"]) == (best["model"],
                                                             best["predictor_count"])
        less = sign * (best[measure] - winner[measure])
        assert found["loss_less_best"] == pytest.approx(less, abs=1e-9)
        assert found["loss_less_best_low"] <= found["loss_less_best_high"]
        assert bool(found["within_best"]) == (found["loss_less_best_low"] <= 0)
        if best is winner:
            assert found["loss_less_best_low"] == found["loss_less_best_high"] == 0


SIGNAL_NAMES = [f"signal_{place}" for place in range(3)]


def test_the_leaderboard_groups_models_by_the_predictors_each_fit_reads(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    planted_screens(monkeypatch, {"mutual_information": SIGNAL_NAMES})
    result = searched(family_study(tmp_path, ["ols", "gradient_boosting"]))
    board = board_in(result)
    groups = path_item(result, SIZE_GROUPS)
    assert_sizes_read_from(board, groups, "median_error", 1)
    by_group = groups.set_index("size_group")
    # OLS takes the short list and wins; the longest list's best is clearly worse.
    assert set(by_group.index) == {"3-4", "17+"}
    assert by_group.at["3-4", "model"] == board["model"].iloc[0]
    assert by_group.at["3-4", "predictor_count"] == 3
    assert not by_group.at["17+", "within_best"]
    counts = board.set_index("model")["predictor_count"]
    assert counts["ols (full)"] == 43
    assert counts["baseline (full)"] == 0, "the baseline reads none of its list"
    assert board.set_index("model").at["baseline (full)", "size_group"] == ""


@pytest.mark.usefixtures("screens_keep_nothing")
def test_the_best_model_with_fewer_predictors_can_be_in_the_same_size_group(
        tmp_path: Path) -> None:
    result = searched(family_study(tmp_path, ["ols"]))
    board = board_in(result)
    assert_sizes_read_from(board, path_item(result, SIZE_GROUPS), "median_error", 1)
    models = board.set_index("model")
    assert models.at["ols (full)", "size_group"] == "17+"
    shorter = models.at["ols (full)", "best_with_fewer"]
    assert models.at[shorter, "predictor_count"] == 24
    assert models.at[shorter, "size_group"] == "17+"
    assert models.at[shorter, "best_with_fewer"] == "", "no model read fewer"


def test_an_interaction_counts_the_predictors_it_is_made_from(tmp_path: Path) -> None:
    board = board_in(searched(ungated_interaction_study(tmp_path)))
    assert str(board["interactions"].iloc[0]) != "0", "the winner reads the planted interaction"
    assert board["predictor_count"].iloc[0] == 2, "staff and site, not a third"


def test_a_missing_indicator_counts_as_the_predictor_it_marks() -> None:
    fills = [missing_data.Fill(column="load", how="mean", value=1.0, indicator="load missing")]
    fits = [SimpleNamespace(row=row, name=row, predictors=["load", "load missing", "pair"])
            for row in ("ols", run_plan.BASELINE_ROW)]
    setup = {"search": {"interaction_sources": {"pair": ["load", "site"]}}}
    counts = steps_explore_model_sizes._predictor_counts_of(fits, fills, setup)
    assert counts == {"ols": 2, run_plan.BASELINE_ROW: 0}


def test_a_yes_no_target_s_groups_lose_auc(tmp_path: Path,
                                           monkeypatch: pytest.MonkeyPatch) -> None:
    planted_screens(monkeypatch, {"mutual_information": SIGNAL_NAMES})
    result = searched(yes_no_list_study(tmp_path))
    groups = path_item(result, SIZE_GROUPS)
    assert_sizes_read_from(board_in(result), groups, "auc", -1)
    assert set(groups["size_group"]) == {"3-4", "17+"}


def test_each_class_s_leaderboard_has_its_own_size_groups(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    planted_screens(monkeypatch, {"mutual_information": ["load"]})
    inputs = two_winners_study(tmp_path)
    inputs.run_file["suite"]["pin"] = {
        "multinomial_logit": {"predictors": "mutual_information"}}
    result = searched(inputs)
    prefix = artifact_id_of("table:leaderboard", "value")
    boards = [item for item in result.artifacts if item.id.startswith(prefix)]
    assert len(boards) == 3
    for board in boards:
        groups = artifact_of(result, board.id.replace("table:leaderboard", SIZE_GROUPS)).data
        assert_sizes_read_from(board.data, groups, "auc", -1)


def short_relation_study(folder: Path) -> StepInputs:
    """A Target set by three clear signals, with six more Predictors that each move it a very
    little: OLS is best on all nine, by less than one standard error."""
    table = _rote_feature_rows(400, 0)
    rng = np.random.default_rng(55)
    signals = rng.normal(size=(len(table), 3))
    faint = rng.normal(size=(len(table), 6))
    predictors = {name: signals[:, place] for place, name in enumerate(SIGNAL_NAMES)}
    predictors |= {f"faint_{place}": faint[:, place] for place in range(6)}
    table = table.assign(**predictors)
    table["value"] = (signals @ np.array([3.0, 2.0, 1.0]) + faint @ np.full(6, 0.12)
                      + rng.normal(size=len(table)))
    inputs = _rote_feature_inputs(folder, table, list(predictors), split_date=None)
    inputs.run_file["suite"]["only"] = ["ols"]
    return inputs


def smallest_of(result: StepResult, model: str) -> dict[str, object]:
    """The one row of `model` in the table of each model's smallest list."""
    table = path_item(result, SMALLEST_LISTS)
    (row,) = table[table["model"] == model].to_dict("records")
    return row


def test_a_model_on_a_short_relation_shows_its_short_list_beside_its_best(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    planted_screens(monkeypatch, {"mutual_information": SIGNAL_NAMES})
    recorded = recorded_search(monkeypatch)
    result = searched(short_relation_study(tmp_path))
    # The stage's own scores say which lists are within one standard error of the best.
    trials = {trial.option: trial for trial in predictors_stage_of(recorded).trials
              if trial.stand_in == "ols"}
    best, short = trials["full"], trials["mutual_information"]
    low, high = best.validation_interval
    standard_error = (high - low) / (2 * 1.959964)
    behind = short.validation_score - best.validation_score
    assert 0 < behind <= standard_error, "the study's own check"
    found = smallest_of(result, "ols")
    assert (found["best_list"], found["best_count"]) == ("full", 9)
    assert (found["smallest_list"], found["smallest_count"]) == ("mutual_information", 3)
    assert found["best_loss"] == pytest.approx(best.validation_score)
    assert found["smallest_loss"] == pytest.approx(short.validation_score)
    assert found["loss_less_best"] == pytest.approx(behind)
    assert found["loss_less_best_low"] <= behind <= found["loss_less_best_high"]
    assert found["loss_less_best_high"] - found["loss_less_best_low"] < high - low, "paired"
    # It is shown, never picked: no fit on it is ranked or saved.
    assert family_stage_of(recorded).choices == {"linear": "full"}
    assert 3 not in board_in(result)["predictor_count"].tolist()
    assert all(len(item.fit.predictors) == 9 for item in result.study_items
               if isinstance(item, ModelToWrite) and item.fit.row == "ols")


def test_a_list_worse_by_more_than_one_standard_error_is_not_the_smallest(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # The screen's list misses two of the three signals.
    planted_screens(monkeypatch, {"mutual_information": ["signal_2"]})
    found = smallest_of(searched(short_relation_study(tmp_path)), "ols")
    assert found["smallest_list"] == found["best_list"] != "mutual_information"
    assert found["smallest_count"] == found["best_count"]
    assert (found["loss_less_best"] == found["loss_less_best_low"]
            == found["loss_less_best_high"] == 0)


def test_the_sizes_and_the_smallest_lists_make_no_fit_of_their_own(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    planted_screens(monkeypatch, {"mutual_information": SIGNAL_NAMES})
    fitted_on_list = steps_explore_search_fits.fitted_on_list
    made = []

    def counted(rows: suite_models.ModelRows, model: str, set_name: str, listed: list[str],
                *args: object, **options: object) -> object:
        made.append((model, len(listed)))
        return fitted_on_list(rows, model, set_name, listed, *args, **options)

    monkeypatch.setattr(steps_explore_search_fits, "fitted_on_list", counted)
    result = searched(short_relation_study(tmp_path))
    assert smallest_of(result, "ols")["smallest_list"] == "mutual_information"
    # Each stand-in's stage fits alone: OLS on every Predictor is the plain fit, read again.
    assert sorted(made) == [
        (search.TREE_STAND_IN, 3), (search.TREE_STAND_IN, 9), ("ols", 3)]


def test_a_stopped_search_resumes_to_the_same_smallest_lists(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    planted_screens(monkeypatch, {"mutual_information": SIGNAL_NAMES})
    tables = []

    def kept_report(inputs: StepInputs) -> report.ReportPlan:
        tables.append(path_item(inputs.earlier["models"], SMALLEST_LISTS))
        return stub_report(inputs)

    def run_in(name: str) -> Run:
        run, _ = searching_run(tmp_path / name, monkeypatch, short_relation_study)
        monkeypatch.setitem(workflows.WORKFLOWS, "explore", dataclasses.replace(
            workflows.WORKFLOWS["explore"], report=kept_report))
        return run

    with fewer_resamples():
        run_in("unstopped").go()
        stopped = run_in("stopped")
        with stage_fits_counted(stop_after=2), pytest.raises(StoppedSearch):
            stopped.go()
        stopped.go()
    whole, resumed = tables
    assert "mutual_information" in set(whole["smallest_list"])
    pd.testing.assert_frame_equal(resumed, whole)


def test_the_report_shows_each_size_group_s_best_and_each_model_s_smallest_list(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    planted_screens(monkeypatch, {"mutual_information": SIGNAL_NAMES})
    inputs = short_relation_study(tmp_path)
    inputs.earlier["models"] = searched(inputs)
    links = report.links_of(inputs, inputs.run_file["objective"]["targets"][0]["predictors"])
    html = " ".join(part.finding for part in report_explore.model_selection(inputs, links))
    board = html[html.index("The leaderboard of"):]
    top = board[board.index("<table"):board.index("</table>")]
    for header in ("Predictors", "size group", "best model with fewer Predictors",
                   "median error of that model with fewer Predictors"):
        assert re.search(rf"<th[^>]*>\s*{header}\s*</th>", top), header
    # Every OLS fit here reads all nine Predictors.
    assert "none used fewer" in shown(top)
    text = " ".join(shown(html).split())
    assert "9-16" in text, "the one group with a model"
    assert re.search(r"smallest list[^.]*one standard error", text), "the rule"
    assert re.search(r"(?:never|not|isn't) (?:the pick|picked)", text)
    assert "need not be the shortest list tried" in text
    lists = html[html.index(artifact_id_of(SMALLEST_LISTS, "value")):]
    assert {"mutual_information", "full"} <= set(re.findall(r"\w+", shown(lists)))
    assert "#guide-one-se-rule" in html


def scored_lists_job(monkeypatch: pytest.MonkeyPatch, validation_rows: int, lists: int
                     ) -> Callable[[], object]:
    """One model scored on `lists` Predictor lists, a fit each, then its smallest list."""
    rows = few_directions_rows(100, 4, validation_rows=validation_rows)
    validation = np.arange(100, 100 + validation_rows)
    options = [f"list {place}" for place in range(lists)]

    def predicted(fit: SimpleNamespace, rows: suite_models.ModelRows, positions: np.ndarray
                  ) -> np.ndarray:
        return rows.values[positions] * (1 - 0.001 * fit.count)

    def fitted(_found: object, model: str, _set_name: str, choices: dict[str, str],
               *_: object) -> tuple[SimpleNamespace, list[str]]:
        return SimpleNamespace(row=model, count=options.index(choices["predictors"])), []

    monkeypatch.setattr(steps_explore_search_fits, "predictions_of", predicted)
    patch_where_read(monkeypatch, "_fitted_choice", fitted)
    monkeypatch.setattr(steps_explore_search_fits, "_keep_if_best", lambda *_: None)
    patch_where_read(monkeypatch, "_fit_key",
                     lambda _found, _model, choices, *_: choices["predictors"])

    def score() -> None:
        found = SimpleNamespace(rows=rows, training=np.arange(100), validation=validation,
                                plain_fits={}, losses={}, loss_draws={},
                                neighbour_refusals=[])
        scored = []
        with fewer_resamples():
            for place, option in enumerate(options):
                choices = {"predictors": option}
                loss, interval = steps_explore_search_fits._score_on_validation(
                    found, "ols", choices, {}, found.training, validation,
                    keep=lambda *_: None)
                scored.append(steps_explore_model_sizes._ScoredList(
                    option=option, predictor_count=lists - place, loss=loss,
                    interval=interval, choices=choices))
            monkeypatch.setattr(steps_explore_model_sizes, "_scored_lists_of",
                                lambda *_: scored)
            (row,) = steps_explore_model_sizes._smallest_lists_of(found, [], ["ols"], [], {})
        assert len(found.loss_draws) == lists and row["best_list"] == options[0]

    return score


@pytest.mark.scaling
@pytest.mark.slow
def test_a_model_s_lists_scale_with_the_lists_and_keep_the_peak_nearly_flat(
        monkeypatch: pytest.MonkeyPatch) -> None:
    scaling.check_time_scales(lambda lists: scored_lists_job(monkeypatch, 50_000, lists),
                              (4, 8))
    scaling.check_peak_flat(lambda lists: scored_lists_job(monkeypatch, 50_000, lists), (4, 8))


def size_groups_job(class_count: int, models: int) -> Callable[[], object]:
    """The size groups of every class's leaderboard, `models` models ranked on 20,000 rows."""
    row_count = 20_000
    rng = np.random.default_rng(55)
    labels = [f"class {code}" for code in range(class_count)]
    names = [f"model {place}" for place in range(models)]
    rows = SimpleNamespace(target="value", target_type="categorical", classes=labels,
                           values=rng.integers(0, class_count, row_count), units=None,
                           weights=None, level=0.95)
    # The chances are the scores' own, made before the job.
    scores = SimpleNamespace(positions=np.arange(row_count), predictions={
        name: rng.random((row_count, class_count)) for name in names})
    board = SimpleNamespace(data=pd.DataFrame({
        "slot": range(1, models + 1), "model": names, "auc": np.linspace(0.9, 0.6, models),
        "predictor_count": 2 ** np.arange(1, models + 1)}).assign(
            size_group=lambda data: data["predictor_count"].map(
                steps_explore_model_sizes._size_group_of)))

    def group() -> None:
        with fewer_resamples():
            tables = steps_explore_model_sizes._size_group_tables_of(
                rows, scores, [board] * class_count)
        assert [len(table.data) for table in tables] == [min(models, 5)] * class_count

    return group


@pytest.mark.scaling
@pytest.mark.slow
def test_the_size_groups_scale_with_classes_and_keep_the_peak_nearly_flat() -> None:
    scaling.check_time_scales(lambda classes: size_groups_job(classes, 5), (4, 8))
    scaling.check_peak_flat(lambda classes: size_groups_job(classes, 5), (4, 8))


def test_the_statistics_guide_explains_the_one_se_rule() -> None:
    (entry,) = entries_of(["one-se-rule"])
    text = " ".join(shown(entry).split())
    assert "standard error" in text and "Validation" in text
    assert re.search(r"(?:never|not|isn't) (?:the pick|picked)", text)


# --- The beginner readers' stops (0.5 build ticket 66) ---------------------------------------


def memory_limit_said(folder: Path, monkeypatch: pytest.MonkeyPatch, cells: int) -> str:
    """What the search's path says of the kernel SVM's memory limit on 1,500 Training rows,
    where a fit of `cells` rows times columns is the most it allows."""
    limits = (700, 2_000, 3_000)
    monkeypatch.setattr(halving, "RUNG_TRAINING_ROWS", limits)
    monkeypatch.setattr(steps_explore_search_halving, "RUNG_TRAINING_ROWS", limits)
    kernel_memory_limited_to(monkeypatch, cells, classes=1)
    inputs = _rote_feature_inputs(folder, _rote_feature_rows(1_500, 0), ["amount"],
                                  split_date=None)
    inputs.run_file["suite"].update(only=["approximate_kernel_svm", "shallow_tree"],
                                    rounds="off")
    return path_item(searched(inputs), SEARCH_PROFILE)["memory_limit"]


def test_the_memory_limit_is_said_as_kernel_columns_at_a_row_count(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # 36's reader, stops 1, 2 and 5: "at most 26,843,545 rows times components".
    said = memory_limit_said(tmp_path, monkeypatch, 1_500 * 103)
    assert "rows times" not in said and f"{1_500 * 103:,}" not in said, said
    assert re.search(r"1,500 (?:Training )?rows[^.]*\b103 kernel columns", said), said
    assert re.search(r"\bclasses\b", said), "the limit falls with more classes"
    assert "plain fit" in said and "estimated" in said, said


def test_a_model_left_out_for_memory_is_not_said_to_need_it_for_certain(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # 36's reader, stop 4: the figure is a formula's estimate.
    said = memory_limit_said(tmp_path, monkeypatch, 1_500 * 100 - 1)
    assert "would need" not in said and "estimated" in said, said
    assert re.search(r"plain fit[^.]*\bno such limit\b|no such limit[^.]*plain fit", said), said


def test_a_card_says_a_comparison_was_made_with_the_rote_features_its_model_lacks() -> None:
    # 56's reader, stop 5: the card called the shorter list "every Predictor".
    family_choice = SearchStageResult(
        stage=search.FAMILY_STAGE, options=["full", "pruned"], choices={"linear": "full"},
        trials=[], comparisons=[StageComparison(
            stand_in="linear", current="full", alternative="pruned", gain=0.4,
            interval=(-0.1, 0.9), reason="The linear Family kept the full list.")])
    record = {"candidates": [{"model": "ols", "name": "ols (searched 1)"}],
              "choices": {"ols (searched 1)": {"rote_features": "off"}}}
    found = SimpleNamespace(lists={}, features=["vendor_frequency"], training=np.arange(100))
    steps_explore_search_families._add_choice_reasons(record, found, [family_choice], {})
    said = record["list_choices"]["ols (searched 1)"]
    assert "here every Predictor means" not in said
    assert re.search(r"\bcompar\w+[^.]*\brote features\b[^.]*\bon\b"
                     r"|\brote features\b[^.]*\bon\b[^.]*\bcompar\w+", said), said


def test_the_smallest_lists_show_the_cutoff_and_what_to_pin(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # 55's reader, stops 2 and 5: one name can have two counts, and the rule's own number was
    # missing.
    planted_screens(monkeypatch, {"mutual_information": SIGNAL_NAMES})
    inputs = short_relation_study(tmp_path)
    inputs.earlier["models"] = searched(inputs)
    links = report.links_of(inputs, inputs.run_file["objective"]["targets"][0]["predictors"])
    markup = report_explore_models._smallest_lists_html(links, "value")
    table = markup[markup.index("<table"):]
    headers = [shown(cell) for cell in re.findall(r"<th[^>]*>(.*?)</th>", table, re.DOTALL)]
    assert [header for header in headers if "standard error" in header], headers
    assert [header for header in headers if "suite.pin" in header], headers
    pin = json.dumps({"ols": {"predictors": "mutual_information"}})[1:-2]
    assert pin in shown(table), "the pin to copy, with the search's other choices after it"
    # Its over-claims: no verdict from one interval, and no rate without its trials.
    assert "too often worse" not in " ".join(shown(markup).split())


# --- Each model that depends on scale picks its own preparation (0.6 build ticket 42) ---------


# The stage that chooses it, the last before the settings: its trials, choices and comparisons
# name the model fitted. "as_is" is today's scaling, and "straightened" straightens each skewed
# number column first. A `suite.pin` key of the same name fixes it, and a Model card's `choices`
# hold it.
PREPARATION_STAGE = "preparation"
STRAIGHTENED = "straightened"
# The models that choose one, each with the skewed Study that only a straightened column fits.
# kNN needs a second column that counts: on one alone, a power hardly changes which rows are
# nearest.
PREPARED_MODELS = {"ols": "curve", "quantile_median": "curve", "elastic_net": "curve",
                   "linear_svr": "curve", "knn": "curve and line", "logit": "yes or no",
                   "linear_svm": "yes or no"}
# Models of a number Target that never choose one: trees, and one that was not measured.
UNPREPARED_MODELS = ["shallow_tree", "random_forest", "gradient_boosting", "robust_regression"]


def skewed_study(folder: Path, kind: str, models: list[str], *, rows_per_part: int = 600,
                 change: Callable[[pd.DataFrame], None] | None = None) -> StepInputs:
    """An explore run that fits `models` on `amount`, a number with a long right tail, beside
    `pressure`, with no interaction. The Target is a straight line in the log of `amount`
    ("curve"), and in `pressure` as well ("curve and line"), or a yes/no one in the logs of
    both, both skewed ("yes or no"); a straight line in `amount` as it is ("line"); or noise
    ("nothing"). With "no skew", `amount` is a bell curve and `is_rush` is 1 on few rows, a
    skew no power can straighten. `change` edits the table before it is written."""
    table = _rote_feature_rows(rows_per_part, 0)
    rng = np.random.default_rng(47 if kind == "nothing" else 42)
    size, pressure, noise = rng.normal(size=(3, len(table)))
    amount = np.exp(3 + 1.2 * size)
    names = ["amount", "pressure"]
    if kind == "yes or no":
        value = 3 * size - 3 * pressure + rng.logistic(size=len(table)) > 0
        pressure = np.exp(1.2 * pressure)
    else:
        value = {"curve": 5 * size + noise, "curve and line": 5 * size + 5 * pressure + noise,
                 "no skew": 5 * size + noise,
                 "line": amount / 20 + noise, "nothing": noise}[kind]
    if kind == "no skew":
        amount = 50 + 9 * size
        table["is_rush"] = (rng.random(len(table)) < 0.05).astype(float)
        names.append("is_rush")
    table = table.assign(amount=amount, pressure=pressure, value=value)
    if change is not None:
        change(table)
    inputs = _rote_feature_inputs(folder, table, names, split_date=None,
                                  kinds={"value": "boolean"} if kind == "yes or no" else None)
    inputs.run_file["suite"].update(only=models, rounds="off", interactions=0)
    return inputs


def pinned_preparation(folder: Path, model: str, *, option: str = STRAIGHTENED,
                       change: Callable[[pd.DataFrame], None] | None = None) -> StepInputs:
    """`skewed_study` of `model` alone, its preparation pinned to `option`."""
    inputs = skewed_study(folder, PREPARED_MODELS[model], [model], change=change)
    inputs.run_file["suite"]["pin"] = {model: {PREPARATION_STAGE: option}}
    return inputs


def preparation_stages_of(recorded: Recorded) -> list[SearchStageResult]:
    """The preparation stages a recorded search gave."""
    return [stage for stage in recorded.stages if stage.stage == PREPARATION_STAGE]


def searched_fit_of(result: StepResult, model: str) -> suite_models.FittedModel:
    """The one fit of `model` the search adds beside the plain one."""
    (found,) = [item.fit for item in result.study_items if isinstance(item, ModelToWrite)
                and item.fit.row == model and item.fit.name != f"{model} (full)"]
    return found


def rows_of_card(result: StepResult, folder: Path, name: str) -> suite_models.ModelRows:
    """The rows the fit `name` reads, made from its Model card and the Clean dataset."""
    card = card_json_of(result, "value", name)
    return model_cards.design_of(card, open_clean_dataset(folder / str(card["dataset"])))


def assert_shown_better_or_kept(stage: SearchStageResult) -> None:
    """Each model takes the straightened columns just where their paired interval says so."""
    assert stage.options == ["as_is", STRAIGHTENED]
    better = {made.stand_in for made in stage.comparisons
              if made.interval is not None and made.interval[0] > 0}
    assert {model for model, option in stage.choices.items()
            if option == STRAIGHTENED} == better
    for made in stage.comparisons:
        assert (made.current, made.alternative) == ("as_is", STRAIGHTENED)


@pytest.mark.parametrize("model", list(PREPARED_MODELS))
def test_a_skewed_column_that_helps_only_when_straightened_is_found_and_used(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, model: str) -> None:
    recorded = recorded_search(monkeypatch)
    result = searched(skewed_study(tmp_path, PREPARED_MODELS[model], [model]))
    (stage,) = preparation_stages_of(recorded)
    assert_shown_better_or_kept(stage)
    assert stage.choices == {model: STRAIGHTENED}
    assert {candidate.stage_choices[PREPARATION_STAGE]
            for candidate in recorded.halved} == {STRAIGHTENED}
    fit = searched_fit_of(result, model)
    assert card_json_of(result, "value", fit.name)["choices"][PREPARATION_STAGE] == (
        STRAIGHTENED)
    if PREPARED_MODELS[model] != "yes or no":
        board = board_in(result).set_index("model")["median_error"]
        assert board[fit.name] < 0.9 * board[f"{model} (full)"], "and the fit reads it so"


@pytest.mark.parametrize("kind", ["line", "nothing"])
def test_where_nothing_is_planted_for_scaling_today_s_preparation_stays(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str) -> None:
    models = ["ols", "quantile_median", "elastic_net", "linear_svr"]
    recorded = recorded_search(monkeypatch)
    searched(skewed_study(tmp_path, kind, models))
    (stage,) = preparation_stages_of(recorded)
    assert_shown_better_or_kept(stage)
    assert stage.choices == dict.fromkeys(models, "as_is")
    assert {candidate.stage_choices[PREPARATION_STAGE]
            for candidate in recorded.halved} == {"as_is"}


def test_only_a_model_that_scaling_can_change_spends_a_fit_on_it(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A tree spends none, and a run with no skewed number column none at all."""
    recorded = recorded_search(monkeypatch)
    searched(skewed_study(tmp_path / "skewed", "curve", ["ols", *UNPREPARED_MODELS]))
    (stage,) = preparation_stages_of(recorded)
    assert set(stage.choices) == {"ols"}
    tried = [(trial.stand_in, trial.option) for trial in stage.trials]
    assert sorted(tried) == [("ols", "as_is"), ("ols", STRAIGHTENED)], "one more fit"
    recorded.stages.clear()
    searched(skewed_study(tmp_path / "none", "no skew", ["ols", "elastic_net", "knn"]))
    assert recorded.stages and not preparation_stages_of(recorded)


@pytest.mark.parametrize("model", ["ols", "elastic_net", "knn", "logit"])
def test_how_a_column_is_straightened_is_learned_from_training_rows_alone(
        tmp_path: Path, model: str) -> None:
    def stretched(table: pd.DataFrame) -> None:
        later = np.arange(len(table)) >= len(table) // 3
        table.loc[later, "amount"] = table.loc[later, "amount"] ** 2 + 1_000

    predicted = []
    for name, change in (("as made", None), ("later rows changed", stretched)):
        folder = tmp_path / name
        result = searched(pinned_preparation(folder, model, change=change))
        fit = searched_fit_of(result, model)
        assert card_json_of(result, "value", fit.name)["choices"][PREPARATION_STAGE] == (
            STRAIGHTENED)
        rows = rows_of_card(result, folder, fit.name)
        predicted.append(suite_models.predictions_of(
            fit, rows, np.flatnonzero(rows.part == suite_models.TRAINING)))
    np.testing.assert_array_equal(*predicted)


def test_no_confirmation_row_changes_the_preparation_or_its_scores(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def reversed_confirmation(table: pd.DataFrame) -> None:
        last = np.arange(len(table)) >= 2 * len(table) // 3
        table.loc[last, "value"] = -table.loc[last, "value"]
        table.loc[last, "amount"] = 1 / table.loc[last, "amount"]

    recorded = recorded_search(monkeypatch)
    for name, change in (("as made", None), ("changed", reversed_confirmation)):
        searched(skewed_study(tmp_path / name, "curve", ["ols"], change=change))
    first, second = preparation_stages_of(recorded)
    assert first == second


def test_a_pinned_preparation_is_used_and_leaves_no_stage(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    recorded = recorded_search(monkeypatch)
    for option in ("as_is", STRAIGHTENED):
        result = searched(pinned_preparation(tmp_path / option, "ols", option=option))
        card = card_json_of(result, "value", searched_fit_of(result, "ols").name)
        assert card["choices"][PREPARATION_STAGE] == option
    assert recorded.stages == []


def test_a_search_stopped_after_the_preparation_stage_resumes_to_the_same_choice(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def study(folder: Path) -> StepInputs:
        return skewed_study(folder, "curve", ["ols"])

    recorded = recorded_search(monkeypatch)
    unstopped, _ = searching_run(tmp_path / "unstopped", monkeypatch, study)
    with fewer_resamples():
        unstopped.go()
    expected, stages = list(recorded.halved), preparation_stages_of(recorded)
    assert len(stages) == 1
    recorded.halved.clear()
    recorded.stages.clear()

    def stopped(*_args: object, **_options: object) -> None:
        raise StoppedSearch("stopped as the halving begins")

    run, _ = searching_run(tmp_path / "stopped", monkeypatch, study)
    with fewer_resamples():
        with monkeypatch.context() as patch:
            patch.setattr(steps_explore_search_halving, "run_halving", stopped)
            with pytest.raises(StoppedSearch):
                run.go()
        run.go()
    assert recorded.halved == expected
    assert preparation_stages_of(recorded) == stages


@pytest.mark.parametrize("model", list(PREPARED_MODELS))
def test_a_straightened_model_s_card_and_weights_files_give_its_predictions(
        tmp_path: Path, model: str) -> None:
    result = searched(pinned_preparation(tmp_path, model))
    fit = searched_fit_of(result, model)
    card = card_json_of(result, "value", fit.name)
    assert card["choices"][PREPARATION_STAGE] == STRAIGHTENED
    rows = rows_of_card(result, tmp_path, fit.name)
    positions = np.flatnonzero(rows.part >= 0)
    np.testing.assert_allclose(
        suite_models.predictions_of(model_cards.refit_of(card, rows), rows, positions),
        suite_models.predictions_of(fit, rows, positions), rtol=1e-9, atol=1e-12)
    # The files read each column as the dataset holds it, in its own units.
    check_files_alone({model: (fit, rows)}, tmp_path)


def test_a_card_says_a_column_was_straightened_and_gives_its_effect_in_own_units(
        tmp_path: Path) -> None:
    """A card's `straightened` has an entry for each such column: how much the prediction
    changes (`effect`) between the column's lower and upper Training quartiles (`low` and
    `high`), in the column's own units, the other Predictors held."""
    result = searched(pinned_preparation(tmp_path, "ols"))
    fit = searched_fit_of(result, "ols")
    saved, words = shown_card(artifact_of(result, card_id_of("value", fit.name)), tmp_path)
    (entry,) = saved["straightened"]
    assert entry["predictor"] == "amount"
    rows = rows_of_card(result, tmp_path, fit.name)
    training = np.flatnonzero(rows.part == suite_models.TRAINING)
    low, high = np.quantile(rows.predictors["amount"][training], [0.25, 0.75])
    assert (entry["low"], entry["high"]) == pytest.approx((low, high), rel=0.01)
    ends = []
    for value in (entry["low"], entry["high"]):
        held = dataclasses.replace(rows, predictors=rows.predictors | {
            "amount": np.full(len(rows.part), value)})
        ends.append(suite_models.predictions_of(fit, held, training[:1])[0])
    assert entry["effect"] == pytest.approx(ends[1] - ends[0], rel=1e-6)
    (sentence,) = [said for said in re.split(r"(?<=[.])\s", words)
                   if "straightened" in said and "amount" in said]
    for end in ("low", "high", "effect"):
        assert number_text(entry[end]) in words, end
    assert f"n = {number_text(entry['sample']['size'])}" in words, "the rows averaged over"
    plain, words = shown_card(artifact_of(result, card_id_of("value", "ols (full)")), tmp_path)
    assert not plain.get("straightened") and "straightened" not in words, sentence


@pytest.mark.parametrize("zeros", [False, True])
def test_a_straightened_model_s_formula_can_be_worked_by_hand_from_its_card(
        tmp_path: Path, zeros: bool) -> None:
    """From the card alone: the power's formula, and what a value below every Training one is
    read as, which Box–Cox raises to the smallest and Yeo–Johnson reads as it is."""
    def with_zeros(table: pd.DataFrame) -> None:
        if zeros:
            table.loc[::9, "amount"] = 0

    result = searched(pinned_preparation(tmp_path, "ols", change=with_zeros))
    fit = searched_fit_of(result, "ols")
    saved, words = shown_card(artifact_of(result, card_id_of("value", fit.name)), tmp_path)
    (entry,) = saved["straightened"]
    lam = entry["power"]["lambda"]
    shown_lam = number_text(lam, pastable=True)
    rows = rows_of_card(result, tmp_path, fit.name)
    smallest = rows.predictors["amount"][rows.part == suite_models.TRAINING].min()
    values = np.array([smallest / 2 - (1 if zeros else 0), 20.0])
    if zeros:
        assert f"((amount + 1)^{shown_lam} - 1) / {shown_lam}" in words
        below = number_text(2 - lam, pastable=True)
        assert f"-((1 - amount)^{below} - 1) / {below}" in words
        by_hand = np.array([-((1 - values[0]) ** (2 - lam) - 1) / (2 - lam),
                            ((values[1] + 1) ** lam - 1) / lam])
    else:
        assert f"(amount^{shown_lam} - 1) / {shown_lam}" in words
        least = number_text(smallest, pastable=True)
        assert f"raise any amount below {least}, its smallest Training value, to {least}" in (
            words)
        by_hand = (np.array([smallest, values[1]]) ** lam - 1) / lam
    terms = {item["term"]: item["coefficient"] for item in saved["coefficients"]}
    expected = np.full(2, terms.pop("constant"))
    for term, coefficient in terms.items():
        expected += coefficient * (by_hand if "amount" in term else 2.0)
    moved = dataclasses.replace(rows, predictors={
        name: np.where(np.arange(len(rows.part)) == 0, values[0], values[1])
        if name == "amount" else np.full(len(rows.part), 2.0) for name in rows.predictors})
    np.testing.assert_allclose(suite_models.predictions_of(fit, moved, np.arange(2)), expected,
                               rtol=1e-9)


def test_a_straightened_column_s_effect_is_not_told_as_what_changing_it_would_do(
        tmp_path: Path) -> None:
    result = searched(pinned_preparation(tmp_path, "ols"))
    fit = searched_fit_of(result, "ols")
    _, words = shown_card(artifact_of(result, card_id_of("value", fit.name)), tmp_path)
    assert "not what changing the column would do to value" in words


def test_the_report_says_which_preparation_was_taken_and_what_the_other_scored(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    recorded = recorded_search(monkeypatch)
    inputs = skewed_study(tmp_path, "curve", ["ols"])
    result = searched(inputs)
    (stage,) = preparation_stages_of(recorded)
    (comparison,) = stage.comparisons
    assert "was shown better" in comparison.reason
    text = models_text(inputs, result)
    assert comparison.reason in text
    table = trials_of(result, "ols")
    table = table[table["stage"] == PREPARATION_STAGE].set_index("option")
    assert table.index[table["chosen"].astype(bool)].tolist() == [STRAIGHTENED]
    for trial in stage.trials:
        assert table.loc[trial.option, "validation_score"] == trial.validation_score
        assert number_text(trial.validation_score) in comparison.reason


# --- Pairs offered from the raw and from the straightened columns ----------------------------


def skewed_pair_study(folder: Path) -> StepInputs:
    """A Target that follows two skewed numbers only together, by the product of their logs."""
    table = _rote_feature_rows(600, 0)
    first, second, noise = np.random.default_rng(42).normal(size=(3, len(table)))
    table = table.assign(staff=np.exp(3 + 1.2 * first), load=np.exp(1 + 1.2 * second),
                         value=20 + 5 * first * second + noise)
    inputs = _rote_feature_inputs(folder, table, ["staff", "load"], split_date=None)
    inputs.run_file["suite"].update(rounds="off", interactions=10)
    return inputs


def straightened_proposals(result: StepResult) -> list[Proposal]:
    """The Proposals of the products of straightened columns that Validation kept."""
    return [item for item in interaction_proposals(result)
            if item.change["operation"] == "product" and item.change.get("straightened")]


def test_a_product_of_two_skewed_columns_is_found_from_its_straightened_form(
        tmp_path: Path) -> None:
    result = searched(skewed_pair_study(tmp_path))
    tested = artifact_of(result, artifact_id_of(INTERACTION_TESTS, "value")).data
    assert (tested["operation"] == "product").sum() == 2, "raw and straightened, both tested"
    (kept,) = straightened_proposals(result)
    assert set(kept.change["straightened"]) == {"staff", "load"}
    assert "straightened" in kept.evidence
    board = board_in(result)
    card = card_json_of(result, "value", str(board.iloc[0]["model"]))
    assert kept.change["name"] in {entry["name"] for entry in card["interactions"]}, (
        "the winner reads it")
    assert board.iloc[0]["median_error"] < board[plain_rows(board)]["median_error"].min() / 2


def test_an_accepted_straightened_product_is_read_as_the_search_tested_it(
        tmp_path: Path) -> None:
    (kept,) = straightened_proposals(searched(skewed_pair_study(tmp_path / "offered")))
    inputs = skewed_pair_study(tmp_path / "accepted")
    saved = interactions.saved_interaction_of(dataclasses.asdict(kept))
    assert saved["parameters"]["straightened"] == kept.change["straightened"]
    inputs.run_file["combinations"] = [json.loads(json.dumps(saved))]
    result = searched(inputs)
    fit, = [item.fit for item in result.study_items if isinstance(item, ModelToWrite)
            and saved["name"] in item.fit.predictors and "searched" not in item.fit.name][:1]
    found = rows_of_card(result, tmp_path / "accepted", fit.name).predictors[saved["name"]]
    columns = open_clean_dataset(tmp_path / "accepted" / "clean-orders-1")
    expected = np.log(columns["staff"]) * np.log(columns["load"])
    logs = np.column_stack([np.log(columns["staff"]), np.log(columns["load"]),
                            np.ones(len(found)), found])
    left = expected - logs @ np.linalg.lstsq(logs, expected, rcond=None)[0]
    assert np.var(left) < 0.02 * np.var(expected), "the product of the straightened columns"
    _, words = shown_card(artifact_of(result, card_id_of("value", fit.name)), tmp_path)
    assert f"The interaction {saved['name']} was made from its skewed columns straightened" in (
        words), "its card says so"


@pytest.mark.scaling
@pytest.mark.slow
def test_a_fit_on_straightened_columns_scales_with_the_rows(tmp_path: Path) -> None:
    def job_at(rows: int) -> Callable[[], object]:
        inputs = skewed_study(tmp_path / f"{rows}", "curve", ["ols"], rows_per_part=rows // 3)
        inputs.run_file["suite"]["pin"] = {"ols": {PREPARATION_STAGE: STRAIGHTENED}}

        def search_it() -> None:
            result = searched(inputs)
            card = card_json_of(result, "value", searched_fit_of(result, "ols").name)
            assert card["choices"][PREPARATION_STAGE] == STRAIGHTENED

        return search_it

    scaling.check_time_scales(job_at, scaling.ROWS)


@dataclasses.dataclass(frozen=True, kw_only=True)
class SkewedRows:
    """The fields of a `ModelRows` that finding and applying a power read."""

    predictors: dict[str, np.ndarray]
    predictor_sets: dict[str, list[str]]
    part: np.ndarray
    levels: dict[str, list[str]] = dataclasses.field(default_factory=dict)
    seed: int = 0


def skewed_rows(columns: int) -> SkewedRows:
    """100,000 Training rows of `columns` skewed Predictors."""
    rng = np.random.default_rng(42)
    predictors = {f"p{place}": rng.lognormal(size=100_000) for place in range(columns)}
    return SkewedRows(predictors=predictors, predictor_sets={"full": list(predictors)},
                      part=np.zeros(100_000, dtype=np.int8))


@pytest.mark.scaling
@pytest.mark.slow
def test_straightening_more_columns_adds_one_copy_of_each_and_no_more() -> None:
    def powers_at(columns: int) -> Callable[[], object]:
        rows = skewed_rows(columns)
        assert len(steps_explore_search_lists._powers_of(rows, set())) == columns
        return lambda: steps_explore_search_lists._powers_of(rows, set())

    def rows_at(columns: int) -> Callable[[], object]:
        rows = skewed_rows(columns)
        powers = steps_explore_search_lists._powers_of(rows, set())
        return lambda: suite_models.straightened_rows_of(rows, powers)

    scaling.check_time_scales(powers_at, (4, 8))
    scaling.check_peak_flat(powers_at, (2, 8))
    # 8 bytes a value, and a little for each column's name and array.
    scaling.check_peak_grows_at_most(rows_at, (2, 8), 8 * 100_000 + 2_048)
