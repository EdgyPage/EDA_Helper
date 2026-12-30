"""One Run log holds each Target's search as a tree of branches, and a set of models can be
traced from it (0.7 build ticket 30).

These tests set this interface:

- Every row of the search is about one `branch`, and its `place` counts the Target's search in
  the order it ran, from 1, across its branches. A row holds full-precision scores.
- `branch_opened`: a branch, with its `parent` ("" for a first one), `depth` (0 for a first
  one), `cycle`, `rule`, `rows` (how many of each part), `measure` (the loss's name), the
  `columns` it may read (None: every one offered), the `graphs` that limit them, by version,
  the `models` it may fit and `models_left_out`, why by name. `not_searched` is true for a
  branch the search passed by, and the reason says why. `units` are the loss's, where known.
- `option_offered`: one `option` of a `stage`, with its cheap `score` or None.
- `option_refused`: an option that a `model` had no fit of, with why; "" for the whole model.
- `option_scored`: a `model`'s fit of an option, by its number `fit`, with its Validation
  `score`, `low` and `high`, None where it has none. `read_back` is true where an earlier row
  of the search is about the same fit.
- `option_chosen`: what a `model` or Family took at a `stage`, with the `decision`'s own id and
  the `fit` taken, or None. A paired comparison adds `gain`, `gain_low`, `gain_high` and the
  `tolerance` the gain had to pass. A split's names the branches it `opens`, and a later one
  that takes branches away names them in `closes`.
- `set_frozen`: a whole answer: its id `set`, the fit that serves each of its `branches`, all
  its `fits` and the `fallback`, the fit of every row no branch serves.
- `run_log.search_of(rows)`: the search as the log's standing rows tell it, frozen. `branches`
  are in order, each with its `identifier`, `target`, `parent`, `depth`, `cycle`, `rule`,
  `rows`, `not_searched` and `taken_away`, the last two "" or why. `steps_at(branch)` gives the
  rows about a branch after the one that opened it, by place, and `path_to(branch)` the ids
  from its first branch to it. `sets` holds each set's parameters by its id. `unavailable`
  says, a sentence each, what a log from before these rows can't tell.
- The register's `scores` hold a "training loss" beside each "validation loss", and `stands` is
  true for a fit the models step's last pass made or read.
- A recipe names its model's `branch` and the `sets` the model is in.
"""

from __future__ import annotations

import dataclasses
import json
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from eda_helper import (graph, model_cards, moves, run_log, steps_explore_dataset,
                        steps_explore_models, steps_explore_search_neighbours,
                        suite_models)
from eda_helper.graph import AttachedDataset, CausalGraph, Node
from eda_helper.records import LogRow, StepInputs
from eda_helper.replay_recipe import replayed_model_of
from eda_helper.run import Run
from eda_helper.run_log.log import with_step_rows, write_log
from eda_helper.split import PARTS
from eda_helper.steps_explore import STEP_TWO
from eda_helper.steps_explore_search import SearchedBranch, search_branch

from explore_walks import edit_run_file, fewer_resamples
from scaling import check_time_scales
from test_fit_numbers import MOST_BYTES_A_FIT, TRAINING_ROWS, Numbered, finished_run
from test_moves import move_study
from test_steps_explore_links import ORDERS


BRANCH = "value-branch-1"
OFFERED, REFUSED, SCORED, CHOSEN = ("option_offered", "option_refused", "option_scored",
                                    "option_chosen")
STEPS = (OFFERED, REFUSED, SCORED, CHOSEN)
MODELS = ("ols", "knn", "shallow_tree")
WHY_REFUSED = "One class has too few rows."


@dataclasses.dataclass(frozen=True)
class Searched:
    """What the models step found for one Target: its `branch`'s search and its log's rows."""

    branch: SearchedBranch
    rows: list[LogRow]

    @property
    def entries(self) -> list[moves.Entry]:
        """The search's own record."""
        return self.branch.tried.entries

    def steps(self) -> list[LogRow]:
        """The log's rows about the branch, after the one that opened it."""
        return run_log.search_of(self.rows).steps_at(BRANCH)

    def picked(self) -> int:
        """The number of the fit that came first on the leaderboard."""
        (picked,) = [row.model for row in self.rows if row.action == "model_picked"]
        (number,) = [row.parameters["fit"] for row in self.rows
                     if row.action == "model_fitted" and row.model == picked]
        return number


def searched_by(inputs: StepInputs) -> Searched:
    """The models step on `inputs`, which has one Target."""
    branches = []

    def noted(*given: object, **named: object) -> SearchedBranch:
        branches.append(search_branch(*given, **named))
        return branches[-1]

    with pytest.MonkeyPatch.context() as patch, fewer_resamples():
        patch.setattr(steps_explore_models, "search_branch", noted)
        result = steps_explore_models.models(inputs)
    (branch,) = branches
    return Searched(branch=branch, rows=result.log_rows)


@pytest.fixture(scope="module")
def searched(tmp_path_factory: pytest.TempPathFactory) -> Searched:
    """The search of a number Target that names `logit` too, which can't predict one. No test
    changes it."""
    inputs = move_study(tmp_path_factory.mktemp("searched"), models=MODELS, interactions=1)
    inputs.run_file["suite"]["add"] = ["logit"]
    return searched_by(inputs)


# --- What the search did, a row for each thing -----------------------------------------------


def test_the_first_branch_has_a_row_with_its_rows_its_models_and_who_was_left_out(
        searched: Searched) -> None:
    (branch,) = run_log.search_of(searched.rows).branches
    assert (branch.identifier, branch.target, branch.parent, branch.depth, branch.cycle) == (
        BRANCH, "value", "", 0, 1)
    assert (branch.rule, branch.not_searched, branch.taken_away) == ("all rows", "", "")
    assert branch.rows["training"] == branch.rows["validation"] == TRAINING_ROWS
    (opened,) = [row for row in searched.rows if row.action == "branch_opened"]
    said = opened.parameters
    assert (said["place"], said["measure"]) == (1, "median miss")
    assert set(MODELS) <= set(said["models"])
    # A Family skipped before any fit.
    assert "logit" not in said["models"]
    assert said["models_left_out"]["logit"]
    assert (said["columns"], said["graphs"]) == (None, [])


def test_each_entry_of_the_search_s_record_has_one_row_in_the_order_it_was_made(
        searched: Searched) -> None:
    kinds = {moves.OFFER: OFFERED, moves.FIT: SCORED, moves.READ: SCORED, moves.CHOICE: CHOSEN}
    steps = searched.steps()
    assert [(row.action, row.parameters["stage"], row.parameters.get("model", ""),
             row.parameters["option"], row.parameters["cycle"]) for row in steps] == [
        (kinds[entry.kind], entry.step, entry.model, entry.option, entry.cycle)
        for entry in searched.entries]
    places = [row.parameters["place"] for row in steps]
    assert places == list(range(2, len(places) + 2))
    for row, entry in zip(steps, searched.entries, strict=True):
        assert row.target == "value"
        assert row.parameters["branch"] == BRANCH
        # Every digit, so that a comparison made again from the log comes out the same.
        assert row.parameters["score"] == entry.score
        if row.action == SCORED:
            assert row.parameters["fit"] == entry.number
            assert (row.parameters["low"], row.parameters["high"]) == (
                entry.interval or (None, None))


def test_each_offer_and_each_choice_says_why(searched: Searched) -> None:
    for row, entry in zip(searched.steps(), searched.entries, strict=True):
        if row.action in (OFFERED, CHOSEN):
            assert entry.reason.rstrip(".").lower() in row.reason.lower()


def test_a_fit_read_back_is_told_from_one_just_made_and_names_the_first(searched: Searched
                                                                       ) -> None:
    met: set[int] = set()
    read_back = []
    for row in searched.steps():
        if row.action == SCORED:
            number = row.parameters["fit"]
            assert row.parameters["read_back"] is (number in met), row
            if number in met:
                read_back.append(number)
            met.add(number)
    assert read_back
    tried = {row.parameters["fit"] for row in searched.rows if row.action == "model_tried"}
    assert met <= tried


def test_each_choice_names_the_fit_it_took_and_has_an_id_of_its_own(searched: Searched
                                                                    ) -> None:
    steps = searched.steps()
    scored = {(row.parameters["fit"], row.parameters["score"]) for row in steps
              if row.action == SCORED}
    chosen = [row.parameters for row in steps if row.action == CHOSEN]
    assert chosen
    for choice in chosen:
        if choice["score"] is not None:
            assert (choice["fit"], choice["score"]) in scored, choice
    decisions = [choice["decision"] for choice in chosen]
    assert all(decisions)
    assert len(set(decisions)) == len(decisions)


def test_a_paired_choice_holds_its_gain_and_what_it_had_to_pass(searched: Searched) -> None:
    compared = 0
    for row, entry in zip(searched.steps(), searched.entries, strict=True):
        if entry.comparison is None or entry.comparison.interval is None:
            continue
        compared += 1
        gain = [row.parameters[name] for name in ("gain", "gain_low", "gain_high", "tolerance")]
        assert gain == [entry.comparison.gain, *entry.comparison.interval, 0]
    assert compared


def test_an_option_refused_before_its_fit_has_a_row_with_why_and_no_number(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    balanced = model_cards._class_balanced_rows

    def refused(rows: suite_models.ModelRows, listed: list[str], method: str,
                training: np.ndarray) -> tuple[suite_models.ModelRows | None, str]:
        if method != "none":
            return None, WHY_REFUSED
        return balanced(rows, listed, method, training)

    monkeypatch.setattr(model_cards, "_class_balanced_rows", refused)
    found = searched_by(move_study(tmp_path, target_type="boolean", models=("logit",)))
    rows = [row for row in found.steps() if row.action == REFUSED]
    assert ("logit", "random_oversampling") in {
        (row.parameters["model"], row.parameters["option"]) for row in rows}
    for row in rows:
        assert row.parameters["stage"] == moves.CLASS_BALANCE_STAGE
        assert WHY_REFUSED in row.reason
        assert "fit" not in row.parameters


def test_a_model_a_check_refuses_has_a_row_with_why_before_its_settings_are_tried(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    why = "It predicted the Validation rows no better than chance often does."
    monkeypatch.setattr(steps_explore_search_neighbours, "_neighbour_check_of",
                        lambda *_: SimpleNamespace(failed=True, neighbour_refusal=why))
    inputs = move_study(tmp_path, models=("ols", "knn"))
    inputs.run_file["objective"]["targets"][0]["units"] = "dollars"
    found = searched_by(inputs)
    (row,) = [row for row in found.steps() if row.action == REFUSED]
    assert (row.parameters["model"], row.parameters["option"], row.reason) == ("knn", "", why)
    assert not [step for step in found.steps() if step.parameters["stage"] == moves.HALVING_STEP
                and step.action == SCORED and step.parameters["model"] == "knn"]
    # The loss is a miss, so the branch's row says what it is counted in.
    (opened,) = [row for row in found.rows if row.action == "branch_opened"]
    assert opened.parameters["units"] == "dollars"


def test_a_branch_a_graph_limits_names_its_columns_and_the_graph_s_version(tmp_path: Path
                                                                          ) -> None:
    inputs = move_study(tmp_path)
    listed = {"Staffing": ["staff"], "Sale": ["value", "site"], "Invoice": ["orders"]}
    graph.write_causal_graph(CausalGraph(
        version="causal-graph-1",
        nodes=[Node(name=name, datasets=[AttachedDataset(dataset=ORDERS, columns=columns)])
               for name, columns in listed.items()],
        edges=[("Staffing", "Sale"), ("Sale", "Invoice")]), inputs.study_folder)
    inputs.run_file["inputs"]["causal_graphs"] = ["causal-graph-1"]
    inputs.earlier[STEP_TWO] = steps_explore_dataset.clean_dataset_and_objective(inputs)
    found = searched_by(inputs)
    (opened,) = [row for row in found.rows if row.action == "branch_opened"]
    assert opened.parameters["graphs"] == ["causal-graph-1"]
    assert opened.parameters["columns"] == list(found.branch.branch.columns)
    assert "orders" not in opened.parameters["columns"]


# --- Training beside Validation --------------------------------------------------------------


def test_each_scored_fit_has_its_loss_on_training_beside_that_on_validation(searched: Searched
                                                                           ) -> None:
    register = run_log.register_of(searched.rows).set_index("number")
    scored = [scores for scores in register["scores"] if "validation loss" in scores]
    assert scored
    assert all("training loss" in scores for scores in scored)
    rows, fits = searched.branch.rows, searched.branch.plain_fits.fits
    training = np.flatnonzero(rows.part == PARTS.index("training"))
    for fit in fits:
        if fit.row in MODELS:
            missed = np.abs(rows.values[training]
                            - suite_models.predictions_of(fit, rows, training))
            assert register.at[fit.number, "scores"]["training loss"] == pytest.approx(
                np.median(missed), rel=1e-9), fit.row


def test_a_fit_that_did_better_on_training_and_lost_can_be_found(searched: Searched) -> None:
    scores = run_log.register_of(searched.rows).set_index("number")["scores"]
    steps = [row for row in searched.steps() if row.action in (SCORED, CHOSEN)]
    fits: dict[tuple[str, str], list[int]] = {}
    lost = []
    for row in steps:
        stage = (row.parameters["stage"], row.parameters["model"])
        if row.action == SCORED:
            fits.setdefault(stage, []).append(row.parameters["fit"])
        elif row.parameters["fit"] is not None:
            taken = scores[row.parameters["fit"]]
            lost += [number for number in fits.get(stage, [])
                     if scores[number]["training loss"] < taken["training loss"]
                     and scores[number]["validation loss"] > taken["validation loss"]]
    assert lost


# --- The set, and what names it --------------------------------------------------------------


def test_the_run_s_answer_is_one_frozen_set_of_the_model_picked(searched: Searched) -> None:
    ((name, held),) = run_log.search_of(searched.rows).sets.items()
    picked = searched.picked()
    assert held["set"] == name
    assert held["branches"] == {BRANCH: picked}
    assert (held["fits"], held["fallback"]) == ([picked], picked)
    sets = run_log.register_of(searched.rows).set_index("number")["sets"]
    assert sets[picked] == [name]
    assert not any(sets.drop(picked))


def test_the_record_can_not_be_changed(searched: Searched) -> None:
    record = run_log.search_of(searched.rows)
    with pytest.raises(dataclasses.FrozenInstanceError):
        record.branches = ()
    with pytest.raises(dataclasses.FrozenInstanceError):
        record.branches[0].parent = "another"


def test_a_feature_check_s_full_name_says_which_feature(searched: Searched) -> None:
    register = run_log.register_of(searched.rows)
    checks = register[register["full_name"].str.contains("to check")]
    plain = set(checks["predictors"].iloc[0])
    named = set()
    for full_name, predictors in zip(checks["full_name"], checks["predictors"], strict=True):
        added = [name for name in predictors if name not in plain]
        if added:
            (source,) = [name for name in ("staff", "orders") if added[0].startswith(name)]
            assert source in full_name, (full_name, added)
            named.add(source)
    assert named == {"staff", "orders"}


# --- What changes nothing --------------------------------------------------------------------


def outcome_of(rows: list[LogRow]) -> list[tuple[object, ...]]:
    """What a search tried and took, in order, without its scores."""
    return [(row.action, *(row.parameters.get(name) for name in ("stage", "model", "option")))
            for row in run_log.search_of(rows).steps_at(BRANCH)]


def test_the_order_of_the_predictors_changes_no_offer_and_no_choice(tmp_path: Path) -> None:
    def ordered(folder: str, predictors: list[str]) -> Searched:
        inputs = move_study(tmp_path / folder, models=MODELS, interactions=1)
        inputs.run_file["objective"]["targets"][0]["predictors"] = predictors
        inputs.earlier[STEP_TWO] = steps_explore_dataset.clean_dataset_and_objective(inputs)
        return searched_by(inputs)

    first = ordered("first", ["staff", "orders", "site"])
    other = ordered("other", ["site", "orders", "staff"])
    assert outcome_of(first.rows)
    assert outcome_of(other.rows) == outcome_of(first.rows)


def test_a_longer_leaderboard_changes_no_step_no_set_and_no_prediction(
        searched: Searched, tmp_path: Path) -> None:
    inputs = move_study(tmp_path, models=MODELS, interactions=1)
    inputs.run_file["suite"].update(add=["logit"], leaderboard=5)
    shorter = searched_by(inputs)
    assert shorter.steps() == [
        dataclasses.replace(row, number=other.number)
        for row, other in zip(searched.steps(), shorter.steps(), strict=True)]
    assert (run_log.search_of(shorter.rows).sets == run_log.search_of(searched.rows).sets)
    positions = np.arange(len(searched.branch.rows.part))
    for mine, other in zip(searched.branch.fits.fits, shorter.branch.fits.fits, strict=True):
        np.testing.assert_array_equal(
            suite_models.predictions_of(mine, searched.branch.rows, positions),
            suite_models.predictions_of(other, shorter.branch.rows, positions))


# --- A run that goes on after a change -------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Changed:
    """A run whose Predictors were changed after it was done, then gone through again, and how
    many fits it had before."""

    run: Numbered
    fits_before: int


@pytest.fixture(scope="module")
def changed(tmp_path_factory: pytest.TempPathFactory) -> Changed:
    """The run. No test changes it."""
    before = []

    def predictors_changed(content: dict[str, object]) -> None:
        content["objective"]["targets"][0]["predictors"] = ["staff", "amount", "site"]

    def go(run: Run) -> None:
        run.go()
        register = run_log.register_of(run_log.read_log(run._folder / "packet"))
        before.append(int(register["number"].max()))
        edit_run_file(run._folder, predictors_changed)
        run.go()

    run = finished_run(tmp_path_factory.mktemp("changed"), lambda folder: move_study(
        folder, models=("ols", "shallow_tree"), interactions=1), go)
    return Changed(run=run, fits_before=before[0])


def test_the_register_says_which_of_two_fits_of_one_name_stands(changed: Changed) -> None:
    register = changed.run.register()
    # Two fits of one name, one from each time.
    plain = register[register["full_name"] == "OLS for value on every Predictor offered"]
    assert plain["stands"].tolist() == [False, True]
    for number, kept, stands in zip(register["number"], register["kept"], register["stands"],
                                    strict=True):
        # The baseline reads no Predictor, so the second pass read the first one's back.
        assert stands == (number > changed.fits_before or kept), number


def test_the_search_after_a_change_is_told_once_in_the_order_it_ran(changed: Changed) -> None:
    rows = changed.run.rows()
    record = run_log.search_of(rows)
    assert len(record.branches) == 1
    assert len(record.sets) == 1
    steps = record.steps_at(BRANCH)
    assert [row.parameters["place"] for row in steps] == list(range(2, len(steps) + 2))
    stands = changed.run.register()["stands"]
    assert all(stands[row.parameters["fit"]] for row in steps if row.action == SCORED)


def test_a_recipe_names_its_model_s_branch_and_its_sets(changed: Changed) -> None:
    rows = changed.run.rows()
    ((name, held),) = run_log.search_of(rows).sets.items()
    in_set = 0
    for model, card in changed.run.cards().items():
        head = replayed_model_of(rows, model).recipe_head()
        assert head["branch"] == BRANCH
        assert head["sets"] == ([name] if card["number"] in held["fits"] else []), model
        in_set += len(head["sets"])
    assert in_set == 1


# --- A tree of branches, on a record made here -----------------------------------------------

FIRST, NORTH, SOUTH, WEST, RUSH, CALM = (f"value-branch-{number}" for number in range(1, 7))
TOO_FEW = "It has 3 Training rows, and a branch needs 400."
AT_THE_LIMIT = "The Run file allows 3 Segments, and there are 3."
NOT_BETTER = "On Validation its models weren't shown better than the all-rows model."


class MadeSearch:
    """The log of a search made up here, row by row, in the actions a run writes."""

    def __init__(self) -> None:
        self.rows: list[LogRow] = []

    def add(self, action: str, branch: str, reason: str, **parameters: object) -> None:
        """Add the search's next row, about `branch`."""
        run_log.record_action(self.rows, action, target="value", reason=reason, parameters={
            "branch": branch, "place": len(self.rows) + 1, "cycle": 1, **parameters})

    def open(self, branch: str, parent: str, depth: int, rule: str, training: int,
             reason: str = "The search opened it.", **more: object) -> None:
        """Open `branch`, under `parent`."""
        self.add("branch_opened", branch, reason, parent=parent, depth=depth, rule=rule,
                 rows={"training": training, "validation": training}, measure="median miss",
                 columns=None, graphs=[], models=["ols"], models_left_out={}, **more)

    def fit(self, branch: str, number: int, score: float, option: str = "full") -> None:
        """Score the fit `number` at `branch`."""
        self.add(SCORED, branch, "It was fitted.", stage="plain_fit", model="ols",
                 option=option, fit=number, read_back=False, score=score, low=score - 1,
                 high=score + 1)

    def choose(self, branch: str, stage: str, option: str, reason: str, **more: object
               ) -> None:
        """Take `option` at `branch`."""
        self.add(CHOSEN, branch, reason, stage=stage, model="", option=option, fit=None,
                 score=None, decision=f"{branch}:{stage}:{len(self.rows)}", **more)


def split_search() -> MadeSearch:
    """A search that split its rows by site, passed one site by at the limit and one with too
    few rows, and split the north again."""
    made = MadeSearch()
    made.open(FIRST, "", 0, "all rows", 1_000)
    made.fit(FIRST, 1, 5.0)
    for option, score in (("by site", 40.0), ("by weekday", 2.0)):
        made.add(OFFERED, FIRST, "The residuals differ by it.", stage="split", option=option,
                 score=score)
    made.choose(FIRST, "split", "by site", "It had the largest score.",
                opens=[NORTH, SOUTH, WEST])
    made.open(NORTH, FIRST, 1, "site is north", 600)
    made.fit(NORTH, 2, 4.0)
    made.choose(NORTH, "split", "by priority", "It had the largest score.", opens=[RUSH, CALM])
    made.open(RUSH, NORTH, 2, "site is north and priority is rush", 300)
    made.fit(RUSH, 3, 3.5)
    made.open(CALM, NORTH, 2, "site is north and priority is calm", 300)
    made.fit(CALM, 4, 3.6)
    made.open(SOUTH, FIRST, 1, "site is south", 397, AT_THE_LIMIT, not_searched=True)
    made.open(WEST, FIRST, 1, "site is west", 3, TOO_FEW, not_searched=True)
    return made


def test_a_nested_split_is_a_tree_of_branches_each_with_its_path() -> None:
    record = run_log.search_of(split_search().rows)
    assert [(branch.identifier, branch.parent, branch.depth) for branch in record.branches] == [
        (FIRST, "", 0), (NORTH, FIRST, 1), (RUSH, NORTH, 2), (CALM, NORTH, 2),
        (SOUTH, FIRST, 1), (WEST, FIRST, 1)]
    assert not any(branch.taken_away for branch in record.branches)
    assert record.path_to(RUSH) == [FIRST, NORTH, RUSH]
    assert record.path_to(FIRST) == [FIRST]
    assert [row.parameters["fit"] for row in record.steps_at(RUSH)] == [3]
    assert [row.action for row in record.steps_at(FIRST)] == [SCORED, OFFERED, OFFERED, CHOSEN]


def test_a_skipped_sibling_and_an_unsupported_branch_are_found_with_why() -> None:
    record = run_log.search_of(split_search().rows)
    assert {branch.identifier: branch.not_searched for branch in record.branches
            if branch.not_searched} == {SOUTH: AT_THE_LIMIT, WEST: TOO_FEW}
    assert record.steps_at(WEST) == []


def test_a_split_pruned_later_keeps_its_branches_and_says_why_they_went() -> None:
    made = split_search()
    before = {row.action for row in made.rows}
    made.choose(FIRST, "prune", "keep the parent's model", NOT_BETTER, closes=[NORTH])
    # Taking a split away needs no kind of row that growing it didn't.
    assert {row.action for row in made.rows} == before
    record = run_log.search_of(made.rows)
    # What was under it went with it.
    assert {branch.identifier: branch.taken_away for branch in record.branches} == {
        FIRST: "", NORTH: NOT_BETTER, RUSH: NOT_BETTER, CALM: NOT_BETTER, SOUTH: "", WEST: ""}
    assert [row.parameters["fit"] for row in record.steps_at(RUSH)] == [3]


def test_two_sets_of_one_tree_can_share_a_fit() -> None:
    made = split_search()
    for name, branches in (("set-1", {FIRST: 1}), ("set-2", {FIRST: 1, NORTH: 2})):
        run_log.record_action(made.rows, "set_frozen", target="value", reason="It was chosen.",
                              parameters={"set": name, "branches": branches,
                                          "fits": list(branches.values()), "fallback": 1})
    sets = run_log.search_of(made.rows).sets
    assert [sets[name]["fits"] for name in ("set-1", "set-2")] == [[1], [1, 2]]


def test_a_step_that_changes_when_a_run_goes_on_keeps_its_place() -> None:
    """The log adds a changed row at its end, so the place, and not the row's number, orders the
    search."""
    first, again = split_search().rows, split_search().rows
    changed_row = again[2]
    again[2] = dataclasses.replace(changed_row, reason="The residuals differ by it no more.")
    rows = with_step_rows([], "models", first, [], ["value"])
    rows = with_step_rows(rows, "models", again, [], ["value"])
    assert len(rows) == len(first) + 1
    steps = run_log.search_of(rows).steps_at(FIRST)
    assert [row.parameters["place"] for row in steps] == [2, 3, 4, 5]
    assert steps[1].reason == again[2].reason


# --- A log from before these rows ------------------------------------------------------------


def test_an_older_log_opens_says_what_it_can_not_tell_and_stays_as_it_was(
        searched: Searched, tmp_path: Path) -> None:
    assert run_log.search_of(searched.rows).unavailable == ()
    older = [row for row in searched.rows
             if row.action not in (*STEPS, "branch_opened", "set_frozen")]
    write_log(tmp_path, older)
    kept = {path.name: path.read_bytes() for path in tmp_path.iterdir()}
    record = run_log.search_of(run_log.read_log(tmp_path))
    assert record.branches == ()
    assert record.sets == {}
    said = " ".join(record.unavailable)
    assert all(word in said for word in ("branch", "offered", "set"))
    assert all(sentence.endswith(".") for sentence in record.unavailable)
    assert {path.name: path.read_bytes() for path in tmp_path.iterdir()} == kept


# --- At size ---------------------------------------------------------------------------------


def test_the_search_s_own_rows_add_little_for_each_fit(searched: Searched) -> None:
    added = [row for row in searched.rows if row.action in (*STEPS, "branch_opened")]
    assert added
    size = sum(len(json.dumps(dataclasses.asdict(row))) for row in added)
    assert size / len(run_log.register_of(searched.rows)) <= MOST_BYTES_A_FIT


@pytest.mark.scaling
def test_the_record_s_time_follows_its_branches() -> None:
    def job_of(count: int) -> Callable[[], None]:
        """A job that reads a search of `count` branches, each under the first."""
        made = MadeSearch()
        names = [f"value-branch-{number}" for number in range(2, count + 1)]
        made.open(FIRST, "", 0, "all rows", 1_000)
        made.choose(FIRST, "split", "by site", "It had the largest score.", opens=names)
        for number, name in enumerate(names, start=1):
            made.open(name, FIRST, 1, f"site is {number}", 400)
            made.fit(name, number, 4.0)
        made.choose(FIRST, "prune", "keep the parent's model", NOT_BETTER, closes=names)

        def read() -> None:
            record = run_log.search_of(made.rows)
            assert all(record.steps_at(name) for name in names)

        return read

    check_time_scales(job_of, (1_000, 2_000))
