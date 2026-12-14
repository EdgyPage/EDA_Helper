"""explore's steps on the example Study at its full size and suite (`explored_full`,
`explore_walks.walked_example`): the tests that need what the full example plants found, its
Period levels as Segments; and the fills, whose tests run the small example's models step
(`explored_small`) again with more of the example's values made missing as the Clean dataset
is opened (`planted_models`, `filled_models`). Their walks are made as `test_steps_explore.py`
says.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda_helper import conformal
from eda_helper import (steps_explore, steps_explore_confirmation, steps_explore_dataset,
                        steps_explore_segments)
from eda_helper.artifacts import artifact_id_of
from eda_helper.clean_dataset import open_clean_dataset, write_derived_set
from eda_helper.records import (
    Proposal,
    StepInputs,
    StepResult,
)

from explore_walks import (decide_warned, edit_run_file, Explored, explored_example,
                           fewer_resamples, go_to_the_end, new_explore_run, planted_models_of,
                           read_content, stub_report_in_place, TARGETS,
                           TUTORIAL_TARGETS)
from test_steps_explore import (artifact, confirmation_models, leaderboard, leaderboard_size,
                                LEADERBOARD_VIEWS, model_cards_in)


@pytest.fixture(scope="module")
def explored_full(tmp_path_factory: pytest.TempPathFactory) -> Explored:
    """The example Study's explore run, at its full size and suite: for the tests that need
    what it plants found."""
    return explored_example(tmp_path_factory, tmp_path_factory.mktemp("example"))


@pytest.fixture(scope="module")
def explored_small(tmp_path_factory: pytest.TempPathFactory) -> Explored:
    """The small example's explore run, whose models step the fills' tests run again."""
    return explored_example(tmp_path_factory, tmp_path_factory.mktemp("small"), small=True)


# --- The leaderboard: every model ranked per Target, and what Confirmation checks -------------


@pytest.mark.parametrize(("target", "label"), [view for view in LEADERBOARD_VIEWS
                                              if view[0] in TUTORIAL_TARGETS])
def test_confirmation_checks_the_winner_and_each_other_family_s_best_in_the_top_slots(
        explored_full: Explored, target: str, label: str) -> None:
    board = leaderboard(explored_full, target, label)
    top = board[board["slot"] <= leaderboard_size(explored_full)]
    winner = top.iloc[0]
    others = top[top["family"] != winner["family"]].drop_duplicates("family")
    # Each kept model with interactions is also checked, beside its plain full fit, and the
    # best plain fit, so the search's gain over it is measured.
    augmented = f"({steps_explore.WITH_INTERACTIONS})"
    kept = [model for model in board["model"] if model.endswith(augmented)]
    plain = board.loc[board["plain_fit"].astype(bool), "model"].iloc[0]
    chosen = {winner["model"], *others["model"], *kept,
              *(model.replace(augmented, "(full)") for model in kept), plain}
    checked = board.loc[board["checked_on_confirmation"].astype(bool), "model"].tolist()
    assert checked == [model for model in board["model"] if model in chosen]


PERIOD_LEVELS = ("Period 1 (2025-01-06 to 2025-03-30)",
                 "Period 2 (2025-03-31 to 2025-06-29)", "outside")


PERIOD_SET_NAME = "periods-for-segments-1"


@pytest.fixture(scope="module")
def period_set(explored_full: Explored) -> str:
    """A saved Period set with rows of every level on both parts of the Split."""
    (clean,) = explored_full.study_folder.glob("clean-*")
    dates = open_clean_dataset(clean, ["order_date"])["order_date"]
    # Give the saved levels rows in both parts so this test can exercise re-forming
    # without depending on which dates the example's Split happened to hold out.
    values = np.resize(PERIOD_LEVELS, len(dates))
    write_derived_set(explored_full.study_folder / PERIOD_SET_NAME, clean,
                      {"period": pd.Series(pd.Categorical(values))}, lineage={})
    return PERIOD_SET_NAME


def test_explore_scores_period_levels_as_separate_segments(explored_full: Explored,
                                                          period_set: str) -> None:
    content = read_content(explored_full.run_folder)
    content["inputs"]["derived_sets"] = [period_set]
    content["columns"]["period_columns"] = ["period", "order_date"]
    content["objective"]["targets"] = [
        entry for entry in content["objective"]["targets"] if entry["target"] == "order_value"]
    earlier = dict(explored_full.results)
    inputs = StepInputs(run_file=content, earlier=earlier,
                        study_folder=explored_full.study_folder)
    earlier["clean_dataset_and_objective"] = (
        steps_explore_dataset.clean_dataset_and_objective(inputs))
    with fewer_resamples():
        validation = steps_explore_segments.segments_and_leads(inputs)
    items = {item.id: item.data for item in validation.artifacts}
    best = items["table:best-models-order_value"]
    overall = best.loc[best["segment"] == "overall", "best_model"].item()
    table = items[artifact_id_of("table:segments", "order_value", str(overall))]
    period_rows = table[table["segment"].str.contains("period = ", regex=False)]
    assert set(period_rows["segment"]) == {f"period = {name}" for name in PERIOD_LEVELS}
    assert set(period_rows["columns"]) == {"period"}
    assert "site = north" in set(table["segment"])
    # Confirmation re-forms the ranked, worst-looking naive Segment. Choose one of the
    # Period levels as that Segment so the test does not depend on the model's ranking.
    chosen = table["segment"] == "period = outside"
    assert table.loc[chosen, "ranked"].item()
    table["worst_looking"] = chosen
    earlier["segments_and_leads"] = validation
    with fewer_resamples():
        confirmation = steps_explore_confirmation.confirmation(inputs)
    (checked,) = [item for item in confirmation.artifacts
                  if item.id == "table:segments-confirmation-order_value"]
    assert "period = outside" in set(checked.data["segment"])


def test_explore_forms_segments_when_the_only_predictor_is_a_period_column(
        explored_full: Explored, period_set: str, tmp_path: Path) -> None:
    study_folder = tmp_path / "study"
    shutil.copytree(explored_full.study_folder, study_folder)
    run = new_explore_run(study_folder, {"order_value": ["period"]}, slug="period-only")

    def use_period(content: dict[str, object]) -> None:
        content["inputs"]["derived_sets"] = [period_set]
        content["columns"]["period_columns"] = ["period"]
        content["suite"]["only"] = ["ols"]

    edit_run_file(run._folder, use_period)
    results = []
    with stub_report_in_place(results), fewer_resamples():
        go_to_the_end(run, decide_warned)
    validation = results[-1]["segments_and_leads"]
    (segments,) = [item.data for item in validation.artifacts
                   if item.id == "table:segments-order_value-ols-full"]
    assert set(segments["segment"]) == {"overall", *[f"period = {name}"
                                                    for name in PERIOD_LEVELS]}
    confirmation = results[-1]["confirmation"]
    (checked,) = [item.data for item in confirmation.artifacts
                  if item.id == "table:segments-confirmation-order_value"]
    assert checked["segment"].str.startswith("period = ").any()


# --- Prediction intervals: each model's calibrated on Validation, by site -----------------


@pytest.mark.parametrize("target", TUTORIAL_TARGETS)
def test_the_models_step_calibrates_each_model_s_interval_on_validation_by_site(
        explored_full: Explored, target: str) -> None:
    # The full example: the smaller one's sites are each under the Validation rows a level
    # needs to be calibrated alone.
    table = artifact(explored_full, artifact_id_of("table:prediction-intervals", target)).data
    assert set(table["model"]) >= confirmation_models(explored_full, target)
    assert set(table["target_coverage"]) == {conformal.DEFAULT_COVERAGE}
    # A number Target's interval is a half width, or a calibrated widening of its fitted
    # quantile ends; a class Target's set keeps each class whose chance reaches a threshold.
    value = "half_width" if target == "order_value" else "threshold"
    some_level_alone = False
    for model, rows in table.groupby("model"):
        pooled = rows[rows["grouping_column"] == ""]
        assert len(pooled) == 1, model
        pooled_value = float(pooled[value].item())
        assert np.isfinite(pooled_value), model
        if value == "threshold":
            assert 0 <= pooled_value <= 1, model
        levels = rows[rows["grouping_column"] == "site"]
        assert not levels.empty, "Mondrian: one row per level of each Grouping column"
        small = levels["validation_rows"] < conformal.MIN_LEVEL_VALIDATION_ROWS
        assert (levels["uses_pooled"].astype(bool) == small).all(), model
        assert (levels.loc[small, value] == pooled_value).all(), model
        some_level_alone |= bool((~small).any())
    assert some_level_alone, "the example's sites each have hundreds of Validation rows"


# --- Fills: a model's missing values given a value, on the Training part only ----------------


@pytest.fixture(scope="module")
def planted_models(explored_small: Explored,
                   tmp_path_factory: pytest.TempPathFactory) -> StepResult:
    return planted_models_of(tmp_path_factory, explored_small)


@pytest.fixture(scope="module")
def filled_models(explored_small: Explored,
                  tmp_path_factory: pytest.TempPathFactory) -> StepResult:
    return planted_models_of(tmp_path_factory, explored_small, filled=True)


def fill_proposals(result: StepResult) -> list[Proposal]:
    """The fill Proposals of a models step's result."""
    return [proposal for proposal in result.proposals if proposal.id.startswith("fill:")]


def test_a_fill_is_proposed_past_10_percent_ranked_by_the_rows_each_column_costs(
        explored_small: Explored, planted_models: StepResult) -> None:
    assert fill_proposals(explored_small.results["models"]) == [], "the example drops under 10%"
    (proposal,) = fill_proposals(planted_models)
    assert proposal.id == "fill:order_value"
    assert proposal.columns[:2] == ["distance_km", "travel_minutes"]
    categories = {"site", "channel", "priority"}
    assert set(proposal.columns) <= set(TARGETS["order_value"]) - categories
    assert proposal.change == {"fills": dict.fromkeys(proposal.columns, "median")}
    assert proposal.evidence.index("distance_km") < proposal.evidence.index("travel_minutes")
    assert "distance_km_was_missing" in proposal.evidence
    made = {item.id for item in planted_models.artifacts}
    assert proposal.artifact_ids and set(proposal.artifact_ids) <= made


def test_an_accepted_fill_fills_its_columns_beside_their_indicators_with_lineage(
        filled_models: StepResult) -> None:
    (entry,) = [entry for entry in filled_models.lineage_entries
                if entry.column == "distance_km" and "filled" in entry.reason]
    assert re.search(r"filled with the Training median [\d.,]+ where missing \([\d,]+ rows\); "
                     r"distance_km_was_missing marks them", entry.reason), entry.reason
    assert entry.step == "models"
    coefficients = artifact_id_of("table:coefficients", "order_value")
    terms = {str(term) for item in filled_models.artifacts
             if item.id.startswith(coefficients) and "term" in item.data
             for term in item.data["term"]}
    assert {"distance_km_was_missing", "travel_minutes_was_missing"} <= terms


def test_the_models_read_the_rows_a_fill_keeps(planted_models: StepResult,
                                               filled_models: StepResult) -> None:
    def training_rows_read(result: StepResult) -> int:
        (rows,) = [item.data for item in result.artifacts
                   if item.id == artifact_id_of("table:model-rows", "order_value")]
        return int(rows.set_index("part").at["training", "complete"])

    assert training_rows_read(filled_models) > training_rows_read(planted_models)


# --- Model cards: one per fitted model, travelling in the models step's result ----------------


def test_a_default_run_s_cards_say_suite_only_chose_none(explored_full: Explored) -> None:
    for target in TUTORIAL_TARGETS:
        cards = model_cards_in(explored_full.results["models"], target)
        assert cards, target
        for card in cards.values():
            assert card.data["chosen_by_only"] is False, card.id
