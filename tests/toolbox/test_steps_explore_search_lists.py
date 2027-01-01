"""The Predictor lists explore's guided search compares, on small Studies of their own: the
predictors stage, each Family's one list, the Predictor screens, the pins of a list, and what
kNN reads (its reduced space, its refusal and its card).
"""

from __future__ import annotations

import dataclasses
import json
import re
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from sklearn.neighbors import KNeighborsRegressor
from sklearn.neighbors._base import KNeighborsMixin

from eda_helper import (halving, model_cards, reduction, report, report_explore,
                        report_explore_leaderboards, run_plan, run_summary, screens, search,
                        shuffle_test, workflows)
from eda_helper import (steps_explore, steps_explore_confirmation, steps_explore_models,
                        steps_explore_search_families, steps_explore_search_fits,
                        steps_explore_search_halving, steps_explore_search_neighbours,
                        suite_models)
from eda_helper import run as run_module
from eda_helper.artifacts import artifact_id_of, artifact_of
from eda_helper.clean_dataset import open_clean_dataset
from eda_helper.guide import entries_of
from eda_helper.model_cards import card_id_of
from eda_helper.records import (ArtifactData, ModelToWrite, SearchStageResult, StageTrial,
                                StepInputs, StepResult)
from eda_helper.report_results import RUN_RECORD
from eda_helper.text import number_text

import scaling
from explore_walks import fewer_resamples
from test_comparing import shown
from test_model_cards import shown_card
from test_run import stub_report
from test_run_plan import plan_of, plant_finished_run
from test_steps_explore import _rote_feature_inputs, _rote_feature_rows, interaction_study
from explore_searches import (FAMILY_STAGE, PATH_TABLE, RUNGS_TABLE, Recorded, SCREEN_NAMES,
                              SEARCH_PROFILE, SMALL_BUDGET, STAGES_TABLE, StoppedSearch,
                              board_in, card_json_of, clear_list_study, curved_target,
                              family_stage_of, family_study, few_directions_rows, gate_record,
                              leave_out_median_flags, mixed_study, neighbour_study,
                              neighbourhood_study, patch_where_read, path_item, path_text,
                              plain_rows, planted_screens, predictor_list_study,
                              predictors_stage_of, rare_class_inputs, recorded_search,
                              searched, searching_run, stage_fits_counted,
                              through_confirmation, trials_of, ungated_interaction_study,
                              with_pruning_accepted, with_test_grid, yes_no_list_study)
from explore_searches import (  # noqa: F401 (fixtures)
    screens_keep_nothing, without_median_flags, without_screens)


# --- Model cards: every stage's choice, and the exact refit from a card -----------------------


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


# --- The predictors stage: every Predictor unless another list is shown better -----


def tied_lists_study(folder: Path) -> StepInputs:
    """OLS scores a little better on the pruned list, by less than the noise: the copies the
    accepted pruning drops carry nothing new."""
    return with_pruning_accepted(
        predictor_list_study(folder, rows_per_part=240, copies=6, noise=3, seed=3))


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


@pytest.mark.usefixtures("screens_keep_nothing", "without_median_flags")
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


@pytest.mark.usefixtures("screens_keep_nothing", "without_median_flags")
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


@pytest.fixture(scope="module")
def unstopped_search(tmp_path_factory: pytest.TempPathFactory) -> tuple[SearchStageResult, int]:
    """The search of `clear_list_study` run to its end where no screen keeps a Predictor: its
    predictors stage, and how many stage fits it made. Each stop is compared with this one."""
    with pytest.MonkeyPatch.context() as patch:
        planted_screens(patch, {})
        leave_out_median_flags(patch)
        recorded = recorded_search(patch)
        run, _ = searching_run(tmp_path_factory.mktemp("unstopped") / "study", patch,
                               clear_list_study)
        with fewer_resamples(), stage_fits_counted() as whole:
            run.go()
    return predictors_stage_of(recorded), whole.made


@pytest.mark.usefixtures("screens_keep_nothing", "without_median_flags")
@pytest.mark.parametrize("stop_after", [1, 2, 3])
def test_a_search_stopped_within_the_predictors_stage_resumes_to_the_same_comparison(
        unstopped_search: tuple[SearchStageResult, int], tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch, stop_after: int) -> None:
    expected, whole_made = unstopped_search
    assert len(expected.comparisons) == 2
    assert whole_made == 4, "two lists by two stand-ins, the only stage"
    recorded = recorded_search(monkeypatch)
    run, _ = searching_run(tmp_path / "stopped", monkeypatch, clear_list_study)
    with fewer_resamples():
        with stage_fits_counted(stop_after=stop_after), pytest.raises(StoppedSearch):
            run.go()
        with stage_fits_counted() as after:
            run.go()
    assert after.made == whole_made - stop_after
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


@pytest.mark.usefixtures("screens_keep_nothing", "without_median_flags")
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


@pytest.mark.usefixtures("without_median_flags")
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


@pytest.mark.usefixtures("without_median_flags")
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


@pytest.mark.usefixtures("without_median_flags")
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
    # The median's flags off and on, then seven lists, by two stand-ins; then kNN's own
    # comparison of the lists and its reduced list.
    (["ols"], 4 + 14), (["ols", "knn"], 4 + 14 + 8)])
def test_the_run_plan_counts_the_stage_fits_a_small_search_makes(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, only: list[str], stage_fits: int
        ) -> None:
    planted_screens(monkeypatch, SEVEN_LISTS_SCREENS)
    inputs = with_test_grid(seven_lists_study(tmp_path))
    inputs.run_file["suite"].update(only=only, search="default", budget=SMALL_BUDGET)
    planned = artifact_of(plan_of(tmp_path, inputs.run_file), run_plan.SEARCH_PLAN_ID).data
    with stage_fits_counted() as counted:
        searched(inputs)
    assert counted.made == stage_fits, "every list different, and one stage more"
    fits = planned.set_index("stage")["fits"]
    assert (fits["median_flags"], fits["predictors"]) == (4, 14)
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

    def stopped_once(branch: object, tried: object, record: object, steps: search.OwnSteps,
                     **options: object) -> object:
        def fit_and_keep(*fit_args: object) -> object:
            pinned_fits.append(fit_args)
            return steps.fit_pinned(*fit_args)
        candidates = run_search(branch, tried, record,
                                dataclasses.replace(steps, fit_pinned=fit_and_keep), **options)
        sittings.append(candidates)
        if len(sittings) == 1:
            raise StoppedSearch("stopped once the pinned fit was saved")
        return candidates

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


@pytest.mark.usefixtures("without_screens", "without_median_flags")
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


@pytest.mark.usefixtures("without_screens", "without_median_flags")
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


@pytest.mark.usefixtures("without_screens", "without_median_flags")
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


@pytest.mark.usefixtures("without_screens", "without_median_flags")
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


@pytest.mark.usefixtures("without_screens", "without_median_flags")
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


@pytest.mark.usefixtures("without_screens", "without_median_flags")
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
