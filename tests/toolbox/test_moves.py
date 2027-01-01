"""Every move has one shape: what the guided search may try stands behind `moves.Move`, the
search knows none by name, and one record holds what was offered, fitted and chosen, and why.
"""

from __future__ import annotations

import ast
import dataclasses
import inspect
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda_helper import (
    checkpoints, moves, paths, search, steps_explore, steps_explore_model_replay,
    steps_explore_model_rows, steps_explore_models, steps_explore_search, suite_models,
)
from eda_helper.artifacts import artifact_id_of, artifact_of
from eda_helper.branch import Branch
from eda_helper.records import StepInputs, StepResult
from eda_helper.steps_explore import MODELS_PROFILE, SEED
from eda_helper.steps_explore_model_rows import FitCheckpoints

from explore_searches import (PATH_TABLE, SEARCH_PROFILE, SMALL_BUDGET, STAGES_TABLE,
                              path_item)
from explore_walks import fewer_resamples
from test_steps_explore import _rote_feature_inputs, _rote_feature_rows


# The moves in the order the search tries them, which makes a column's flags before the
# ratios and a curve last: their names are the stages' in the record, the Checkpoints and the
# Report.
MOVE_NAMES = ["missing_values", "rote_features", "zero_flags", "median_flags", "flags_together",
              "interactions", "predictors", "class_balance", "preparation"]
NOTHING_KEPT = FitCheckpoints(run_folder=None)

# The made-up move below: the column it adds, and what it says of itself.
WAVE = "staff_wave"
WAVE_WORDS = "whether to read the wave of staff"
WAVE_WHY = "the Target rises and falls three times as staff grows"
TREE = "gradient_boosting"


def move_study(folder: Path, *, target_type: str = "numeric",
               models: tuple[str, ...] = ("ols",), interactions: int = 0, wave: bool = False
               ) -> StepInputs:
    """A Study whose Target follows `staff` with a slope for each site and the log of a skewed
    column, `orders`, or with `wave` a sine of `staff` alone, which no straight line can
    follow. A yes/no Target says yes on about one row in ten. The search runs one cycle."""
    table = _rote_feature_rows(240, 0)
    rng = np.random.default_rng(52)
    staff = rng.uniform(-3, 3, len(table))
    orders = np.exp(rng.normal(size=len(table)))
    if wave:
        value = 5 * np.sin(3 * staff)
    else:
        value = staff * np.where(table["site"] == "north", 6, -3) + 4 * np.log(orders)
    value = value + rng.normal(scale=0.4, size=len(table))
    if target_type == "boolean":
        value = np.where(value > np.quantile(value, 0.9), "true", "false")
    table = table.assign(staff=staff, orders=orders, value=value)
    inputs = _rote_feature_inputs(folder, table, ["staff", "orders", "site"], grouping=True,
                                  split_date=None, kinds={"value": target_type})
    inputs.run_file["suite"].update(only=list(models), search="default", budget=SMALL_BUDGET,
                                    rounds="gate", interactions=interactions)
    if target_type == "boolean":
        inputs.run_file["suite"]["add"] = ["random_oversampling"]
    return inputs


def search_of(inputs: StepInputs, saved: FitCheckpoints = NOTHING_KEPT
              ) -> steps_explore_search.SearchedBranch:
    """The search of the one branch of all rows."""
    with fewer_resamples():
        return steps_explore_search.search_branch(inputs, Branch(target="value"), saved)


# --- A move the search has never heard of ----------------------------------------------------


class WaveMove(moves.Move):
    """A move made up here: read the sine of `staff` beside every other Predictor, or don't.
    It says nothing of how it is fitted, so the search's stand-ins try each option."""

    name = "wave"
    words = WAVE_WORDS
    plain = "off"

    def offer(self, start: moves.Start) -> moves.Offer:
        recipe = {"column": "staff", "times": 3.0}
        return moves.Offer(options=("off", "on"), scores={"on": 0.9}, reason=WAVE_WHY,
                           rows=with_wave(start.rows, start.columns, recipe),
                           saved={"wave": recipe})

    def leave(self, reads: moves.Reads, option: str) -> moves.Reads:
        if option == "off":
            return reads
        return dataclasses.replace(reads, predictors=[*reads.predictors, WAVE])

    def replay(self, rows: suite_models.ModelRows, columns: dict[str, pd.Series],
               saved: dict[str, object]) -> suite_models.ModelRows:
        return with_wave(rows, columns, saved["wave"])


def with_wave(rows: suite_models.ModelRows, columns: dict[str, pd.Series],
              recipe: dict[str, object]) -> suite_models.ModelRows:
    """`rows` holding the made-up move's column too, which no list of theirs names."""
    wave = np.sin(recipe["times"] * columns[recipe["column"]])
    return suite_models.with_numbers_beside(rows, {**columns, WAVE: wave}, [WAVE])[0]


@pytest.fixture
def wave_added(monkeypatch: pytest.MonkeyPatch) -> None:
    """The made-up move beside the Toolbox's own, and nothing else changed: whatever reads the
    moves, the search and Replay alike, reads `steps_explore_search.MOVES` when it runs."""
    monkeypatch.setattr(steps_explore_search, "MOVES",
                        (WaveMove(), *steps_explore_search.MOVES))


@pytest.fixture
def waved(tmp_path: Path, wave_added: None) -> tuple[StepInputs, StepResult]:
    """A models step whose search has the made-up move, with what it read."""
    inputs = move_study(tmp_path, wave=True)
    with fewer_resamples():
        return inputs, steps_explore_models.models(inputs)


def test_a_made_up_move_is_offered_fitted_and_chosen(tmp_path: Path, wave_added: None) -> None:
    found = search_of(move_study(tmp_path, wave=True))
    entries = [entry for entry in found.tried.entries if entry.step == "wave"]
    assert [(entry.kind, entry.model, entry.option) for entry in entries] == [
        ("offer", "", "off"), ("offer", "", "on"),
        ("fit", "ols", "off"), ("fit", "ols", "on"), ("fit", TREE, "off"), ("fit", TREE, "on"),
        ("choice", "ols", "on"), ("choice", TREE, "on")]
    # An offer's score is the move's cheap one, and a fit's and a choice's the Validation loss.
    assert [entry.score for entry in entries[:2]] == [None, 0.9]
    assert {entry.reason for entry in entries[:2]} == {WAVE_WHY}
    losses = {(entry.model, entry.option): entry.score for entry in entries[2:6]}
    assert losses["ols", "on"] < losses["ols", "off"] / 3
    assert [entry.score for entry in entries[6:]] == [losses["ols", "on"], losses[TREE, "on"]]
    assert all(entry.reason for entry in entries[6:])
    # The branch it leaves: the search's own fit reads the column, and no plain fit does.
    (searched,) = [fit for fit in found.fits.fits if "searched" in fit.name]
    assert WAVE in searched.predictors
    assert not [fit.name for fit in found.plain_fits.fits if WAVE in fit.predictors]
    choices = found.record["search"]["choices"]
    assert choices[searched.name]["wave"] == "on"
    assert choices["ols (full)"]["wave"] == "off"


def test_a_made_up_move_is_in_the_stages_table_and_the_run_log(
        waved: tuple[StepInputs, StepResult]) -> None:
    _, result = waved
    table = path_item(result, STAGES_TABLE)
    own = table[table["stage"] == "wave"]
    assert list(own.loc[own["chosen"].astype(bool), "option"]) == ["on", "on"]
    rows = [row for row in result.log_rows if row.action == "search_option_chosen"
            and row.parameters["stage"] == "wave"]
    assert [(row.answer, row.parameters["stand_in"]) for row in rows] == [
        ("on", "ols"), ("on", TREE)]
    assert all(WAVE_WORDS in row.reason for row in rows)


def test_a_later_step_makes_a_made_up_move_again(
        waved: tuple[StepInputs, StepResult]) -> None:
    inputs, result = waved
    profile = artifact_of(result, artifact_id_of(MODELS_PROFILE, "value"))
    # A later sitting reads the record from its file.
    assert json.loads(json.dumps(profile.data))["search"]["wave"] == {
        "column": "staff", "times": 3.0}
    inputs.earlier["models"] = result
    rows, fits = steps_explore_model_replay._rows_and_fits_again_of(
        inputs, steps_explore._profile_of(inputs.earlier, "value"))
    (searched,) = [fit for fit in fits.fits if "searched" in fit.name]
    assert WAVE in searched.predictors
    with fewer_resamples():
        again = suite_models.validation_scores_of(fits.fits, rows, SEED).table
    scored = artifact_of(result, artifact_id_of("table:model-scores", "value")).data
    column = "mean_absolute_error"
    np.testing.assert_allclose(again.set_index("model")[column][searched.name],
                               scored.set_index("model")[column][searched.name], rtol=1e-9)


# --- The search knows no move ----------------------------------------------------------------


def test_every_move_of_the_search_has_the_one_shape() -> None:
    assert [move.name for move in steps_explore_search.MOVES] == MOVE_NAMES
    for move in steps_explore_search.MOVES:
        assert isinstance(move, moves.Move)
        assert move.words, move.name


def test_the_search_is_given_the_branch_the_moves_and_the_record() -> None:
    given = list(inspect.signature(search.run_search).parameters)
    assert given[:3] == ["branch", "moves", "record"]
    # What one move or another needs is the move's own to say.
    assert not {"options", "fit_stage", "compare_lists", "stage_inputs", "distinct_lists",
                "preparations"} & set(given)


def test_the_search_names_no_move() -> None:
    # Each Family's list and kNN's own are steps of the search that choose among Predictor
    # lists, so "predictors" is a word it may still use.
    tree = ast.parse(Path(search.__file__).read_text(encoding="utf-8"))
    said = {node.value for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)}
    assert not said & (set(MOVE_NAMES) - {"predictors"})


# --- One record ------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def searched_study(tmp_path_factory: pytest.TempPathFactory
                   ) -> steps_explore_search.SearchedBranch:
    """The search of a Study that tries every kind of move a number Target has with nothing
    missing, and kNN's own lists."""
    inputs = move_study(tmp_path_factory.mktemp("moves"), models=("ols", "knn", "shallow_tree"),
                        interactions=1)
    return search_of(inputs)


def test_the_stages_table_is_read_from_the_record(
        searched_study: steps_explore_search.SearchedBranch) -> None:
    found, result = searched_study, searched_study.result
    table = path_item(result, STAGES_TABLE)
    stages = list(dict.fromkeys(table["stage"]))
    assert {"rote_features", "interactions", "predictors", "knn_predictors",
            "preparation"} <= set(stages)
    entries = [entry for entry in found.tried.entries if entry.step in stages]
    fitted = [(entry.step, entry.model, entry.option, entry.score) for entry in entries
              if entry.kind == "fit" and entry.score is not None]
    assert fitted == list(table[["stage", "stand_in", "option", "validation_score"]].itertuples(
        index=False, name=None))
    chosen = table[table["chosen"].astype(bool)]
    assert [(entry.step, entry.model, entry.option) for entry in entries
            if entry.kind == "choice"] == list(
                chosen[["stage", "stand_in", "option"]].itertuples(index=False, name=None))


def test_the_record_holds_offers_then_fits_then_choices_with_their_reasons(
        searched_study: steps_explore_search.SearchedBranch) -> None:
    found, result = searched_study, searched_study.result
    entries = found.tried.entries
    for name in ("rote_features", "interactions", "predictors", "preparation"):
        own = [entry for entry in entries if entry.step == name]
        kinds = [entry.kind for entry in own]
        assert kinds == sorted(kinds, key=["offer", "fit", "choice"].index), name
        assert set(kinds) == {"offer", "fit", "choice"}, name
        assert all(entry.reason for entry in own if entry.kind != "fit"), name
        assert ({entry.option for entry in own if entry.kind == "fit"}
                <= {entry.option for entry in own if entry.kind == "offer"}), name
    # Why a list or a preparation was taken is said once, and the search's profile reads it.
    profile = path_item(result, SEARCH_PROFILE)
    said = [reason for name in ("comparisons", "preparation_reasons")
            for reason in profile.get(name, [])]
    assert said
    assert set(said) <= {entry.reason for entry in entries if entry.kind == "choice"}


def test_the_path_is_read_from_the_record(
        searched_study: steps_explore_search.SearchedBranch) -> None:
    found, result = searched_study, searched_study.result
    stages = set(path_item(result, STAGES_TABLE)["stage"])
    losses = [entry.score for entry in found.tried.entries
              if entry.kind == "fit" and entry.step in {*stages, "halving"}]
    path = path_item(result, PATH_TABLE)
    assert path["fits_spent"].iloc[-1] == len(losses)
    best = np.fmin.accumulate(np.array(losses, dtype=float))
    np.testing.assert_array_equal(path["best_validation_score"],
                                  best[path["fits_spent"].to_numpy() - 1])


def test_a_resumed_search_has_the_record_of_one_never_stopped(tmp_path: Path) -> None:
    inputs = move_study(tmp_path, interactions=1)
    folder = tmp_path / "run"
    folder.mkdir()
    saved = FitCheckpoints(run_folder=folder)
    first, resumed = search_of(inputs, saved), search_of(inputs, saved)
    assert first.tried.entries
    assert resumed.tried == first.tried


# --- A run finds what one before this version's moves saved ----------------------------------


# Each Checkpoint of the search below as the code before the moves saved it (commit
# `862ce4d2`): the names under the start of the fingerprint they share. None where a
# fingerprint holds a Validation loss, whose last digits a library's version can change.
SAVED_BEFORE = {
    "numeric": {
        "d4840bba5516": (
            "stage/rote_features stage/rote_features/gradient_boosting/off "
            "stage/rote_features/gradient_boosting/on stage/rote_features/ols/off "
            "stage/rote_features/ols/on"),
        "ab25e87e30f4": (
            "stage/interactions stage/interactions/gradient_boosting/0 "
            "stage/interactions/gradient_boosting/10 stage/interactions/ols/0 "
            "stage/interactions/ols/10"),
        "4ba5845cf23b": (
            "stage/predictors stage/predictors/gradient_boosting/comparison "
            "stage/predictors/gradient_boosting/elastic_net "
            "stage/predictors/gradient_boosting/full "
            "stage/predictors/gradient_boosting/mutual_information "
            "stage/predictors/gradient_boosting/stability "
            "stage/predictors/ols/elastic_net stage/predictors/ols/full "
            "stage/predictors/ols/mutual_information stage/predictors/ols/stability"),
        "09dec87fb8ed": (
            "stage/knn_predictors stage/knn_predictors/knn/elastic_net "
            "stage/knn_predictors/knn/full "
            "stage/knn_predictors/knn/mutual_information "
            "stage/knn_predictors/knn/stability stage/predictors/knn/comparison"),
        None: (
            "runner-up/knn/interactions runner-up/shallow_tree/interactions "
            "stage/family_predictors"),
        "980eadfb5577": (
            "stage/preparation stage/preparation/knn/as_is "
            "stage/preparation/knn/comparison stage/preparation/knn/straightened"),
    },
    "boolean": {
        "551dc127e4d5": (
            "stage/rote_features stage/rote_features/gradient_boosting/off "
            "stage/rote_features/gradient_boosting/on stage/rote_features/logit/off "
            "stage/rote_features/logit/on"),
        "e431aae347d7": (
            "stage/interactions stage/interactions/gradient_boosting/0 "
            "stage/interactions/gradient_boosting/10 stage/interactions/logit/0 "
            "stage/interactions/logit/10"),
        "b61253d2e621": (
            "stage/predictors stage/predictors/gradient_boosting/full "
            "stage/predictors/gradient_boosting/mutual_information "
            "stage/predictors/gradient_boosting/relief stage/predictors/logit/full "
            "stage/predictors/logit/mutual_information stage/predictors/logit/relief"),
        "03a66172729a": (
            "stage/class_balance stage/class_balance/gradient_boosting/none "
            "stage/class_balance/gradient_boosting/random_oversampling "
            "stage/class_balance/logit/none "
            "stage/class_balance/logit/random_oversampling"),
        "b690d971f162": (
            "stage/knn_predictors stage/knn_predictors/knn/full "
            "stage/knn_predictors/knn/mutual_information "
            "stage/knn_predictors/knn/relief"),
        None: (
            "runner-up/knn/interactions runner-up/shallow_tree/interactions "
            "stage/family_predictors"),
        "76b537debcd6": (
            "stage/preparation stage/preparation/knn/as_is "
            "stage/preparation/knn/straightened"),
    },
}


@pytest.mark.parametrize("target_type", ["numeric", "boolean"])
def test_a_resumed_search_finds_what_a_run_before_the_moves_saved(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, target_type: str) -> None:
    saved = {}

    def design_of(_: object, rows: suite_models.ModelRows, names: list[str],
                  fitted: dict[str, object]) -> str:
        # What the design says beside the data: a power's last digits are a library's.
        said = {**fitted, "powers": sorted(fitted.get("powers", {}))}
        return checkpoints.fingerprint_of("design", [], {"names": list(names), "fitted": said},
                                          "", earlier_fingerprint="")

    def noted(self: checkpoints.ModelsCheckpoints, name: tuple[str, ...], fingerprint: str,
              result: dict[str, object]) -> None:
        saved["/".join([*self.scope, *name])] = fingerprint[:12]

    monkeypatch.setattr(steps_explore_model_rows.DesignFingerprints, "of", design_of)
    monkeypatch.setattr(checkpoints.ModelsCheckpoints, "write", noted)
    monkeypatch.setattr(paths, "toolbox_version", lambda: "0.7")
    # The median's flags are offered to nearly every run, so one saved before them does search
    # again. Every other move leaves what it saved as it was.
    monkeypatch.setattr(steps_explore_search, "MOVES", tuple(
        move for move in steps_explore_search.MOVES if move.name != moves.MEDIAN_FLAGS_STAGE))
    inputs = move_study(tmp_path, target_type=target_type, models=("knn", "shallow_tree"),
                        interactions=1)
    folder = tmp_path / "run"
    folder.mkdir()
    search_of(inputs, FitCheckpoints(run_folder=folder))
    searches = {}
    for name, start in saved.items():
        if name.startswith("search/value/"):
            holds_loss = "family_predictors" in name or "/runner-up/" in name
            searches.setdefault(None if holds_loss else start, []).append(
                name.removeprefix("search/value/"))
    assert {start: " ".join(sorted(names)) for start, names in searches.items()} == (
        SAVED_BEFORE[target_type])
