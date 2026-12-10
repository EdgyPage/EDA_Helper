"""explore's guided search: the plain fit beside the search's candidates, on small Studies of
their own.
"""

from __future__ import annotations

import dataclasses
import json
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda_helper import search
from eda_helper import (steps_explore_confirmation, steps_explore_models,
                        steps_explore_segments, suite_models)
from eda_helper.artifacts import artifact_id_of, artifact_of
from eda_helper.records import (
    StepInputs,
    StepResult,
)

import scaling
from explore_walks import fewer_resamples
from test_steps_explore import (_rote_feature_inputs, _rote_feature_rows, interaction_study,
                                SEARCH_GAIN)


# --- The guided search: the plain fit beside the search's candidates --------------------------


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
    with fewer_resamples():
        inputs.earlier["models"] = steps_explore_models.models(inputs)
        inputs.earlier["segments_and_leads"] = steps_explore_segments.segments_and_leads(inputs)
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
    board = board_in(searched(interaction_study(tmp_path / "default")))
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
    earlier = through_confirmation(interaction_study(tmp_path))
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
    inputs = interaction_study(tmp_path)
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
    inputs = interaction_study(tmp_path)
    inputs.run_file["suite"]["pin"] = {"ols": {"interactions": 0}}
    board = board_in(searched(inputs))
    pinned = board[~plain_rows(board)]
    assert len(pinned), "the pinned model, fitted at its pinned choices"
    assert set(pinned["interactions"].astype(str)) == {"0"}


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
    minutes = search.DEFAULT_BUDGET_MINUTES * fits / search.FIRST_RUN_FITS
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
