"""The runs of explore's guided search that several test files make, on small Studies of their
own, and the readers of what a search returned.
"""

from __future__ import annotations

import contextlib
import dataclasses
import json
from collections.abc import Callable, Iterator
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
from eda_helper import run_file, screens, search, workflows
from eda_helper import (steps_explore_confirmation, steps_explore_dataset, steps_explore_grid,
                        steps_explore_model_sizes, steps_explore_models, steps_explore_pruning,
                        steps_explore_search, steps_explore_search_candidates,
                        steps_explore_search_families, steps_explore_search_fits,
                        steps_explore_search_gate, steps_explore_search_halving,
                        steps_explore_search_lists, steps_explore_search_moves,
                        steps_explore_search_neighbours, steps_explore_search_path,
                        steps_explore_search_rounds, suite_models)
from eda_helper.artifacts import artifact_id_of, artifact_of
from eda_helper.clean_dataset import PARTS
from eda_helper.model_cards import card_id_of
from eda_helper.moves import MEDIAN_FLAGS_STAGE, OfferedMove, Record
from eda_helper.records import SearchStageResult, StepInputs, StepResult
from eda_helper.run import Run
from eda_helper.workflows import Step, Workflow

from explore_walks import ACCEPTED, fewer_resamples
from test_run import stub_report
from test_steps_explore import (_rote_feature_inputs, _rote_feature_rows, interaction_study,
                                through_segments)


# --- The guided search: the plain fit beside the search's candidates --------------------------


# The modules that read the search's private functions.
SEARCH_MODULES = (steps_explore_model_sizes, steps_explore_search,
                  steps_explore_search_candidates, steps_explore_search_families,
                  steps_explore_search_fits, steps_explore_search_gate,
                  steps_explore_search_halving, steps_explore_search_lists,
                  steps_explore_search_moves, steps_explore_search_neighbours,
                  steps_explore_search_path, steps_explore_search_rounds)


def patch_where_read(monkeypatch: pytest.MonkeyPatch, name: str, planted: object) -> None:
    """Put `planted` in place of the search's function `name`, in every module that reads it."""
    for module in SEARCH_MODULES:
        if hasattr(module, name):
            monkeypatch.setattr(module, name, planted)


def leave_out_median_flags(monkeypatch: pytest.MonkeyPatch) -> None:
    """Search with no flag above a number's median, which nearly every Study is offered, for a
    test that counts another stage's fits or compares another stage's options."""
    monkeypatch.setattr(steps_explore_search, "MOVES", tuple(
        move for move in steps_explore_search.MOVES if move.name != MEDIAN_FLAGS_STAGE))


@pytest.fixture
def without_median_flags(monkeypatch: pytest.MonkeyPatch) -> None:
    """`leave_out_median_flags` for one whole test."""
    leave_out_median_flags(monkeypatch)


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
    in the record of `search.run_search`, and each candidate `run_halving` gave."""

    stages: list[object] = dataclasses.field(default_factory=list)
    halved: list[object] = dataclasses.field(default_factory=list)


def recorded_search(monkeypatch: pytest.MonkeyPatch) -> Recorded:
    """Record the stages of `search.run_search`, and what the models step's `run_halving`
    returns."""
    recorded = Recorded()
    run_search = search.run_search
    run_halving = steps_explore_search_halving.run_halving

    def searched_and_kept(branch: object, tried: object, record: Record, *args: object,
                          **options: object) -> object:
        candidates = run_search(branch, tried, record, *args, **options)
        recorded.stages += record.stages
        return candidates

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


# --- A search fit whose chances are missing: skipped, not a stop ------------------------------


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


# --- Model cards: every stage's choice, and the exact refit from a card -----------------------


# A searched model's card, as its JSON copy holds it, beyond what `test_model_cards` reads:
# - `dataset`, the Clean dataset's folder name, whose columns `model_cards.design_of` reads;
# - `choices`, the choice at each stage of the search (`moves.stage_options_of`'s stages), by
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

    def counting(branch: object, tried: list[OfferedMove], *args: object, **kwargs: object
                 ) -> object:
        def fit_and_count(fit: Callable[..., object], *fit_args: object) -> object:
            if counted.made == stop_after:
                raise StoppedSearch(f"stopped mid-search after {stop_after} stage fits")
            counted.made += 1
            return fit(*fit_args)
        # A move each model tries for itself isn't counted.
        tried = [offered if offered.move.by_model else dataclasses.replace(
            offered, fit=partial(fit_and_count, offered.fit)) for offered in tried]
        return real(branch, tried, *args, **kwargs)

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


# --- The Target gate: a warning before the search --------------------------------------------


# The gate's record, one for each Target the gate looked at (`artifact_id_of(TARGET_GATE,
# target)`), its data the fields of `target_gate.TargetGate`: `measure`, `copies`, `seed`,
# `baseline`, `linear`, `neighbours`, `at_least_as_good`, `p` and `why_not`, and for the rows
# shuffled inside each Unit `at_least_as_good_within`, `p_within` and `why_not_within`. A Target
# the gate didn't look at (`suite.rounds` or `suite.search` is "off") has none. A failed
# check is a warning in the Report: the Target is searched all the same.
TARGET_GATE = "profile:target-gate"


def gate_record(result: StepResult, target: str = "value") -> dict[str, object] | None:
    """The gate's record of `target` in the models step's `result`, or None."""
    found = artifact_of(result, artifact_id_of(TARGET_GATE, target), missing_ok=True)
    return None if found is None else found.data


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
    inputs.earlier[steps_explore_search.PRUNING_STEP] = pruning
    inputs.run_file["decisions"] = {proposal.id: dict(ACCEPTED) for proposal in
                                    pruning.proposals}
    return inputs


def clear_list_study(folder: Path) -> StepInputs:
    """43 Predictors on 60 Training rows: OLS is clearly better on elastic net's list. The
    trees score a little better on it too, by less than the noise."""
    return predictor_list_study(folder, rows_per_part=60, copies=0, noise=40, seed=5)


def predictors_stage_of(recorded: Recorded) -> SearchStageResult:
    """The one predictors stage a recorded search gave."""
    (found,) = [stage for stage in recorded.stages if stage.stage == "predictors"]
    return found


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


# --- kNN's own Predictor lists: the reduced space beside the full design -----


@pytest.fixture
def without_screens(monkeypatch: pytest.MonkeyPatch) -> None:
    """No Predictor screen's list, for the tests of kNN's reduced space, which a screen's short
    list can beat."""
    def no_lists(*_: object) -> tuple[dict[str, list[str]], list[str]]:
        return {}, []

    monkeypatch.setattr(steps_explore_search_moves, "_screen_lists_of", no_lists)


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


# --- kNN refused where its nearest rows predict no better than on shuffled Targets ---------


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
