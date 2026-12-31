"""Every fit the models step begins has a number, and the register says what each one was
(0.7 build ticket 05).

These tests set this interface:

- A fit takes the next number of its run as it begins, from 1, across the run's Targets: the
  plain fits, the helpers', each stage's comparisons, each round of the halving and the final
  fits. One that fails has a number too. A fit read again keeps the number of the first, and an
  option refused before a fit begins has none.
- `moves.Entry.number`: the number of the fit an entry of the search's record is about, or None.
- The Run log's action `model_tried`: one row for each fit begun, its number the parameter
  `fit`. The `model_fitted` row of a model that has a Model card holds its number as `fit` too.
  The log's `model` column and a card's `model_id` keep the older identifier, such as
  "value-ols-full", and `run_log.follow_model` finds a model by either.
- `run_log.register_of(rows)`: the register, a DataFrame with a row for each number and the
  columns REGISTER_COLUMNS, from the log's rows alone; None for a log from before the numbers.
  Any row whose parameters name a `set` and its `fits` puts these fits in that set.
  `kept` marks the fits a Model card holds. `decision` is the id of what kept or rejected a
  fit, which the parameter `decision` of a log's row holds with its reason, or "" for a fit
  nothing decided on.
- `packet/model-register.csv`: the register, each list and dict as JSON, behind a first column
  `run` that names the run.
- A Model card and the leaderboard's table hold `number` and `full_name`. A model's saved files
  are `models/<Target>/model-<number>.*`.
"""

from __future__ import annotations

import csv
import dataclasses
import json
import shutil
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda_helper import (cache, model_cards, moves, predictions, run_log,
                        steps_explore_search_fits, suite_models)
from eda_helper.fit_numbers import FITS_FILE
from eda_helper.records import LogRow, StepInputs
from eda_helper.run import Run
from eda_helper.run_log.log import write_log
from eda_helper.steps_explore_model_rows import FitCheckpoints

from explore_searches import searching_run
from explore_walks import fewer_resamples
from scaling import check_time_scales
from test_moves import move_study, search_of


REGISTER_COLUMNS = [
    "number", "full_name", "target", "model", "settings", "predictors", "segment_rule",
    "branch", "sets", "sample", "rows", "scores", "kept", "stands",
    "decision", "reason", "hash"]
REGISTER_FILE = "model-register.csv"
TRAINING_ROWS = 240
# The most a fit's row may add to the Run log: a table of a thousand fits stays near 2 MB.
MOST_BYTES_A_FIT = 2_048


@dataclasses.dataclass(frozen=True)
class Begun:
    """A fit the models step began: its Target, its model, the name of its Predictor list
    ("full" for a plain fit) and whether it failed."""

    target: str
    model: str
    listed: str
    failed: bool


@contextmanager
def fits_begun() -> Iterator[list[Begun]]:
    """Each fit begun meanwhile, in order. Every one begins in `fit_with_warnings`."""
    begin = suite_models.fit_with_warnings
    begun: list[Begun] = []

    def noted(row: suite_models.ModelRow, rows: suite_models.ModelRows, set_name: str,
              **named: object) -> tuple[suite_models.FittedModel | None, list[str]]:
        made = begin(row, rows, set_name, **named)
        begun.append(Begun(target=rows.target, model=row.name, listed=set_name,
                           failed=made[0] is None))
        return made

    with pytest.MonkeyPatch.context() as patch:
        for name, module in list(sys.modules.items()):
            if (name.startswith("eda_helper")
                    and getattr(module, "fit_with_warnings", None) is begin):
                patch.setattr(module, "fit_with_warnings", noted)
        yield begun


# --- The number, as the search gives it ------------------------------------------------------


def test_each_fit_of_a_search_has_the_next_number_and_one_read_again_keeps_its_first(
        tmp_path: Path) -> None:
    inputs = move_study(tmp_path, models=("ols", "knn", "shallow_tree"), interactions=1)
    with fits_begun() as begun:
        entries = search_of(inputs).tried.entries
    assert {entry.number for entry in entries if entry.kind == moves.OFFER} == {None}
    numbers = [entry.number for entry in entries if entry.kind in (moves.FIT, moves.READ)]
    assert None not in numbers
    # An entry's number is that of a fit of its own model.
    for entry in entries:
        if entry.kind == moves.FIT:
            assert begun[entry.number - 1].model == entry.model, entry
    asked = {entry.number for entry in entries if entry.kind == moves.FIT}
    assert {begun[number - 1].listed for number in asked} >= {"full", "search"}, (
        "The search read no plain fit, or made none of its own.")
    # Each stage's own fits come after those of the stages before it.
    latest, seen = 0, set()
    for step in ("rote_features", "interactions", "predictors", "preparation"):
        new = {entry.number for entry in entries
               if entry.kind == moves.FIT and entry.step == step
               and begun[entry.number - 1].listed == "search"}
        new = {number for number in new if number not in seen}
        assert new and min(new) > latest, step
        seen |= new
        latest = max(new)
    # What a Family's choice reads was fitted before.
    assert {entry.number for entry in entries if entry.kind == moves.READ} <= asked


def test_an_option_refused_before_its_fit_begins_takes_no_number(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    balanced = model_cards._class_balanced_rows

    def refused(rows: suite_models.ModelRows, listed: list[str], method: str,
                training: np.ndarray) -> tuple[suite_models.ModelRows | None, str]:
        if method != "none":
            return None, "One class has too few rows."
        return balanced(rows, listed, method, training)

    monkeypatch.setattr(model_cards, "_class_balanced_rows", refused)
    inputs = move_study(tmp_path, target_type="boolean", models=("logit",))
    with fits_begun() as begun:
        entries = search_of(inputs).tried.entries
    balance = {entry.option: entry for entry in entries
               if entry.kind == moves.FIT and entry.step == moves.CLASS_BALANCE_STAGE
               and entry.model == "logit"}
    assert balance["random_oversampling"].score is None
    assert balance["random_oversampling"].number is None
    assert balance["none"].number is not None
    assert max(entry.number or 0 for entry in entries) <= len(begun)


# --- The register, from a run ----------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Numbered:
    """A finished run's folder, and the fits its models step began."""

    folder: Path
    begun: list[Begun]

    @property
    def packet(self) -> Path:
        """Its Data packet."""
        return self.folder / "packet"

    def rows(self) -> list[LogRow]:
        """Its Run log."""
        return run_log.read_log(self.packet)

    def register(self) -> pd.DataFrame:
        """Its register, by number."""
        return run_log.register_of(self.rows()).set_index("number", drop=False)

    def cards(self) -> dict[str, dict[str, object]]:
        """Its Model cards, by their older identifier."""
        cards = [json.loads(path.read_text(encoding="utf-8"))
                 for path in sorted((self.packet / "model-card").glob("*.json"))]
        return {card["model_id"]: card for card in cards}

    def hash_of(self, model: str) -> str:
        """The register's hash of the model with the older identifier `model`."""
        return self.register().at[self.cards()[model]["number"], "hash"]


def study_of(*, depth: int, second_target: bool = False) -> Callable[[Path], StepInputs]:
    """What makes a Study with a searched OLS and a shallow tree `depth` deep: 0 is a depth no
    tree can have, so its every fit fails. `logit` is named to run and can't read a number
    Target. `second_target` adds a Target no Predictor explains."""

    def study(folder: Path) -> StepInputs:
        inputs = move_study(folder, models=("ols", "shallow_tree"), interactions=1)
        inputs.run_file["suite"].update(add=["logit"],
                                        settings={"shallow_tree": {"depth": depth}})
        if second_target:
            targets = inputs.run_file["objective"]["targets"]
            targets.append({**targets[0], "target": "amount"})
        return inputs

    return study


def finished_run(folder: Path, study: Callable[[Path], StepInputs],
                 go: Callable[[Run], None] = Run.go,
                 change: Callable[[Path], None] | None = None) -> Numbered:
    """A run of `study` in `folder`, gone through by `go`, its Clean dataset first given the
    `change`."""
    with pytest.MonkeyPatch.context() as patch:
        run, run_folder = searching_run(folder, patch, study)
        if change is not None:
            change(folder / "clean-orders-1")
        with fits_begun() as begun, fewer_resamples():
            go(run)
    return Numbered(folder=run_folder, begun=begun)


def table_in(path: Path) -> pd.DataFrame:
    """The CSV file at `path`, each cell as text but a fit's number."""
    with path.open(encoding="utf-8", newline="") as opened:
        header, *rows = csv.reader(opened)
    return pd.DataFrame(rows, columns=header).astype({"number": int})


@pytest.fixture(scope="module")
def whole(tmp_path_factory: pytest.TempPathFactory) -> Numbered:
    """A run of two Targets, in one sitting. No test changes it."""
    return finished_run(tmp_path_factory.mktemp("whole"), study_of(depth=0, second_target=True))


@pytest.fixture(scope="module")
def deeper(tmp_path_factory: pytest.TempPathFactory) -> Numbered:
    """A run of the first of `whole`'s Targets alone, with another setting for the tree."""
    return finished_run(tmp_path_factory.mktemp("deeper"), study_of(depth=3))


def test_every_fit_begun_has_one_number_and_one_row_of_the_register(whole: Numbered) -> None:
    register = whole.register()
    assert list(register.columns) == REGISTER_COLUMNS
    assert register["number"].tolist() == list(range(1, len(whole.begun) + 1))
    assert list(zip(register["target"], register["model"], strict=True)) == [
        (fit.target, fit.model) for fit in whole.begun]
    assert set(register["target"]) == {"value", "amount"}
    tried = [row.parameters["fit"] for row in whole.rows() if row.action == "model_tried"]
    assert tried == register["number"].tolist()


def test_a_fit_that_failed_has_its_number_with_its_reason_and_no_score(whole: Numbered
                                                                       ) -> None:
    register = whole.register()
    failed = [number for number, fit in enumerate(whole.begun, start=1) if fit.failed]
    assert {whole.begun[number - 1].model for number in failed} == {"shallow_tree"}
    for number in failed:
        row = register.loc[number]
        assert "max_depth" in row["reason"]
        assert row["scores"] == {}
        assert not row["kept"]


def test_a_model_the_target_can_not_have_is_no_fit(whole: Numbered) -> None:
    assert "logit" not in set(whole.register()["model"])


def test_the_register_says_what_each_fit_was(whole: Numbered) -> None:
    register, cards = whole.register(), whole.cards()
    assert register["hash"].map(bool).all()
    assert register["full_name"].map(bool).all()
    assert set(register["segment_rule"]) == {"all rows"}
    # One Branch and one set for each Target today.
    assert register["branch"].map(bool).all()
    assert (register.groupby("target")["branch"].nunique() == 1).all()
    in_a_set = register[register["sets"].map(bool)]
    assert sorted(in_a_set["target"]) == ["amount", "value"]
    assert in_a_set["kept"].all()
    for sample in register["sample"]:
        assert {"seed", "fingerprint"} <= set(sample)
    for card in cards.values():
        row = register.loc[card["number"]]
        assert (row["target"], row["model"]) == (card["target"], card["model"])
        assert row["predictors"] == [each["name"] for each in card["predictors"]]
        assert row["scores"]
    assert register.loc[cards["value-ols-full"]["number"], "rows"] == TRAINING_ROWS
    assert register.loc[cards["value-ols-full"]["number"], "full_name"] != (
        register.loc[cards["value-ols-searched-1"]["number"], "full_name"])


def test_the_register_says_which_fits_were_kept_and_names_the_decision(whole: Numbered
                                                                       ) -> None:
    register = whole.register()
    kept = {card["number"] for card in whole.cards().values()}
    assert set(register.index[register["kept"].astype(bool)]) == kept
    said = {row.parameters["decision"]: row.reason for row in whole.rows()
            if row.parameters.get("decision")}
    decided = register[register["decision"].map(bool)]
    assert kept <= set(decided.index)
    assert set(decided["decision"]) <= set(said)
    # A fit that lost its comparison names what decided against it.
    assert not decided["kept"].all()


def test_each_fit_the_search_passed_over_names_what_it_lost_to(whole: Numbered) -> None:
    register = whole.register()
    searched = register[register["full_name"].str.contains("tried by the search")
                        & (register["model"] == "ols")]
    assert len(searched)
    assert searched["decision"].map(bool).all(), searched[["full_name", "decision"]]


def test_the_packet_holds_the_register_and_names_its_run(whole: Numbered) -> None:
    saved = table_in(whole.packet / REGISTER_FILE)
    assert list(saved.columns) == ["run", *REGISTER_COLUMNS]
    assert set(saved["run"]) == {whole.folder.name}
    register = whole.register()
    for name in ("number", "full_name", "hash"):
        assert saved[name].tolist() == register[name].tolist()
    for name in ("settings", "predictors", "sample", "scores", "sets"):
        assert saved[name].map(json.loads).tolist() == register[name].tolist()


def test_two_sets_can_share_a_fit(whole: Numbered) -> None:
    rows = whole.rows()
    for name, fits in (("set-1", [1, 2]), ("set-2", [2])):
        rows.append(LogRow(number=len(rows) + 1, action="set_frozen", by="toolbox",
                           reason="It was so.", parameters={"set": name, "fits": fits}))
    sets = run_log.register_of(rows).set_index("number")["sets"]
    assert [sets[1], sets[2], sets[3]] == [["set-1"], ["set-1", "set-2"], []]


def test_a_fit_adds_little_to_the_run_log(whole: Numbered) -> None:
    sizes = [len(json.dumps(dataclasses.asdict(row))) for row in whole.rows()
             if row.action == "model_tried"]
    assert sizes
    assert np.mean(sizes) <= MOST_BYTES_A_FIT


# --- Stopped and carried on ------------------------------------------------------------------


def test_a_run_stopped_and_carried_on_gives_the_numbers_one_sitting_gives(
        whole: Numbered, tmp_path: Path) -> None:
    fitted_on_list = steps_explore_search_fits.fitted_on_list

    def stopping_at(stops: Callable[[str, int], bool]) -> Callable[..., object]:
        count = 0

        def fitted(rows: suite_models.ModelRows, *given: object, **named: object) -> object:
            nonlocal count
            count += 1
            if stops(rows.target, count):
                raise KeyboardInterrupt
            return fitted_on_list(rows, *given, **named)

        return fitted

    def go(run: Run) -> None:
        # In the first Target's search, then in the second's, with the first done.
        for stops in (lambda _, count: count == 4, lambda target, _: target == "amount"):
            with pytest.MonkeyPatch.context() as patch:
                patch.setattr(steps_explore_search_fits, "fitted_on_list", stopping_at(stops))
                with pytest.raises(KeyboardInterrupt):
                    run.go()
        run.go()

    carried_on = finished_run(tmp_path, study_of(depth=0, second_target=True), go)
    pd.testing.assert_frame_equal(carried_on.register(), whole.register(), check_exact=True)
    for name in ("run-log.csv", REGISTER_FILE):
        assert (carried_on.packet / name).read_bytes() == (whole.packet / name).read_bytes()
    numbers = [{model: card["number"] for model, card in run.cards().items()}
               for run in (carried_on, whole)]
    assert numbers[0] == numbers[1]


def test_a_search_stopped_anywhere_and_carried_on_gives_the_same_numbers(tmp_path: Path
                                                                        ) -> None:
    """In a stage, between two, in the halving and at the last fits. A search that goes on
    makes some fits again that one sitting would still hold, and those are no new fits."""
    inputs = move_study(tmp_path, models=("ols", "knn", "shallow_tree"), interactions=1)
    fit = suite_models._fit_or_failure

    def searched(folder: Path, stop: int | None = None) -> tuple[list[moves.Entry], int, str]:
        """The record and the fits of the search in `folder`, stopped at its fit `stop`."""
        folder.mkdir(exist_ok=True)
        made = 0

        def stopping(*given: object) -> object:
            nonlocal made
            made += 1
            if made == stop:
                raise KeyboardInterrupt
            return fit(*given)

        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(suite_models, "_fit_or_failure", stopping)
            entries = search_of(inputs, FitCheckpoints(run_folder=folder)).tried.entries
        known: dict[int, dict[str, object]] = {}
        for line in (folder / FITS_FILE).read_text(encoding="utf-8").splitlines():
            learned = json.loads(line)
            known.setdefault(learned["fit"], {}).update(learned)
        return entries, made, json.dumps(known, sort_keys=True)

    entries, count, fits = searched(tmp_path / "whole")
    for stop in (count // 4, count // 2, 3 * count // 4, count - 1):
        folder = tmp_path / f"stopped-{stop}"
        with pytest.raises(KeyboardInterrupt):
            searched(folder, stop)
        again, _, fits_again = searched(folder)
        assert again == entries, stop
        assert fits_again == fits, stop


# --- The hash: the same fit in another run ---------------------------------------------------


def test_the_same_model_in_two_runs_has_the_same_hash_and_a_changed_setting_another(
        whole: Numbered, deeper: Numbered) -> None:
    for model in ("value-baseline-full", "value-ols-full", "value-ols-searched-1"):
        assert deeper.hash_of(model) == whole.hash_of(model), model
    register = whole.register()
    trees = register[(register["target"] == "value") & (register["model"] == "shallow_tree")]
    assert deeper.hash_of("value-shallow_tree-full") not in set(trees["hash"])
    # The two Targets' fits on the same rows, Predictors and settings are two fits.
    assert whole.hash_of("amount-ols-full") != whole.hash_of("value-ols-full")


def test_fits_on_other_training_rows_have_other_hashes(deeper: Numbered, tmp_path: Path
                                                       ) -> None:
    def move_one_row(clean: Path) -> None:
        """Move the first Training row to Validation."""
        path = clean / f"{cache.read_column_entry(clean, 'part')['file']}.npy"
        values = np.load(path)
        assert values[0] != values[TRAINING_ROWS]
        values[0] = values[TRAINING_ROWS]
        np.save(path, values)

    moved = finished_run(tmp_path, study_of(depth=3), change=move_one_row)
    for model in ("value-baseline-full", "value-ols-full", "value-shallow_tree-full"):
        assert moved.hash_of(model) != deeper.hash_of(model), model


# --- The number, where a person reads it -----------------------------------------------------


def test_cards_the_leaderboard_and_the_saved_files_use_the_number(whole: Numbered) -> None:
    cards, register = whole.cards(), whole.register()
    assert {card["target"] for card in cards.values()} == {"value", "amount"}
    assert len({card["number"] for card in cards.values()}) == len(cards)
    for card in cards.values():
        number, full_name = card["number"], card["full_name"]
        assert full_name == register.at[number, "full_name"]
        assert card["target"] in full_name
        assert suite_models.model_row(card["model"]).title.lower() in full_name.lower()
        saved = whole.folder / "models" / card["target"]
        assert {path.name for path in saved.glob(f"model-{number}.*")} == {
            f"model-{number}{ending}" for ending in (".json", ".npz", ".pkl")}
        assert set(card["weight_files"]) == {f"model-{number}.json", f"model-{number}.npz"}
    for target in ("value", "amount"):
        board = table_in(whole.packet / "table" / f"leaderboard-{target}.csv")
        for _, row in board.iterrows():
            card = cards[row["model_id"]]
            assert (row["number"], row["full_name"]) == (card["number"], card["full_name"])


def test_the_run_log_follows_a_model_by_its_number_or_its_older_name(whole: Numbered) -> None:
    rows = whole.rows()
    for model, card in whole.cards().items():
        followed = run_log.follow_model(rows, str(card["number"]))
        assert followed == run_log.follow_model(rows, model)
        (fitted,) = [row for row in followed if row.action == "model_fitted"]
        assert fitted.parameters["fit"] == card["number"]


# --- A run saved before the numbers ----------------------------------------------------------


def test_the_log_of_an_older_run_opens_and_says_it_has_no_register(
        whole: Numbered, tmp_path: Path) -> None:
    rows = []
    for row in whole.rows():
        if row.action != "model_tried":
            parameters = {name: value for name, value in row.parameters.items()
                          if name not in ("fit", "decision")}
            rows.append(dataclasses.replace(row, parameters=parameters))
    write_log(tmp_path, rows)
    older = run_log.read_log(tmp_path)
    followed = run_log.follow_model(older, "value-ols-full")
    assert "model_fitted" in {row.action for row in followed}
    assert run_log.register_of(older) is None


def test_a_model_an_older_run_saved_under_its_name_still_opens(whole: Numbered, tmp_path: Path
                                                              ) -> None:
    folder = tmp_path / whole.folder.name
    shutil.copytree(whole.folder, folder)
    index = folder / "models" / "models.json"
    hashes = json.loads(index.read_text(encoding="utf-8"))
    for path in sorted((folder / "packet" / "model-card").glob("*.json")):
        card = json.loads(path.read_text(encoding="utf-8"))
        card.pop("full_name")
        numbered = f"model-{card.pop('number')}"
        older = f"{card['model']}-{card['predictor_set']}"
        for saved in sorted((folder / "models" / card["target"]).glob(f"{numbered}.*")):
            saved.rename(saved.with_name(f"{older}{saved.suffix}"))
        card["weight_files"] = {name.replace(numbered, older): sha256
                                for name, sha256 in card["weight_files"].items()}
        hashes[f"{card['target']}/{older}.pkl"] = hashes.pop(
            f"{card['target']}/{numbered}.pkl")
        path.write_text(json.dumps(card), encoding="utf-8")
    index.write_text(json.dumps(hashes), encoding="utf-8")
    predictions.open_saved_model(folder, "value", "ols", "full", allow_refit=False)


# --- At size ---------------------------------------------------------------------------------


@pytest.mark.scaling
def test_the_register_s_time_follows_its_fits(whole: Numbered) -> None:
    tried = next(row for row in whole.rows() if row.action == "model_tried")

    def register_job(count: int) -> Callable[[], pd.DataFrame]:
        """A job that makes the register of a log of `count` fits."""
        rows = [dataclasses.replace(tried, number=number,
                                    parameters={**tried.parameters, "fit": number})
                for number in range(1, count + 1)]
        return lambda: run_log.register_of(rows)

    assert len(register_job(10)()) == 10
    check_time_scales(register_job, (4_000, 8_000))


def test_a_column_whose_name_holds_braces_is_named_as_it_is() -> None:
    # The name of a list or a feature is the person's own text, and never a pattern to fill in.
    checked = model_cards.full_name_of("ols", "value", "feature check: 2 bins of {braces}", 21,
                                       {})
    assert checked == "OLS for value on 21 Predictors to check 2 bins of {braces}"
    listed = model_cards.full_name_of("ols", "{odd}", "{odd}", 3, {})
    assert listed == "OLS for {odd} on the {odd}"
