"""The scripts every explore run writes, and the call that builds them again (0.6 build ticket
27).

Publishing leaves in the Data packet, for each model, a recipe and its Replay script in `replay`
(`test_replay_script.py`), and where the run saved the model's weights, a recipe and the script
that predicts new rows in `predict` (`test_predict_script.py`).

- `Run.build_scripts(model)` builds the scripts of `model` again, a model's identifier such as
  "late-logit-full" or the name of a script of estimates, from the recipes in the run's Data
  packet and nothing else of the Study. It returns the scripts' paths, the Replay script's
  first. A name with no recipe is refused with the names there are.
- **A refusal costs one script.** Where the builder doesn't know a step, or the run log lacks
  what a recipe needs, that model or Target has no script of that kind. The Report, the Model
  card, the packet's README and what `run.go()` prints name the model and the reason, and the
  Leaderboard's row says "no Replay script" beside the numbers, which stay, and links to the
  reason. Right after the run they say what helps, and what the log lacks in words. A fault in
  the code still stops the run.

The Study and its run are `test_predict_script.py`'s.
"""

from __future__ import annotations

import dataclasses
import json
import re
import shutil
from collections.abc import Callable
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

import pytest

from eda_helper import (predict_script, predict_script_text, replay_estimates, replay_recipe,
                        replay_script, report_explore_leaderboards, run_log,
                        steps_explore_models)
from eda_helper.guide import entries_of
from eda_helper.predict_script import no_script_lines, scripts_html
from eda_helper.refusals import Refused
from eda_helper.run_log.actions import ACTIONS
from explore_walks import (decide_warned, fewer_resamples, go_to_the_end, opened_run,
                           printed_by)
from report_checks import (Element, elements_of, file_names_in, links, published_text, text_of,
                           topic_path, tree_of)
from test_predict_script import (FUEL, LATE, VALUE_LINE, Explored, explored, planned_run,
                                 small_walk)

_ = small_walk, explored  # The fixtures of the run this module's tests read.

NO_SCRIPT = "no Replay script"
# A step only the logit's Replay script has, and one only the predicting scripts of the two
# models that read a lag have.
LOGIT_STEP, LAG_STEP = "fit_generalized_line", "read_earlier_rows"
LAG_MODELS = {FUEL, "fuel_cost-shallow_tree-full"}


def scripts_in(packet: Path) -> dict[str, bytes]:
    """Each file of the scripts in `packet`, by its path there: recipes, scripts and functions
    files."""
    return {path.relative_to(packet).as_posix(): path.read_bytes()
            for folder in ("replay", "predict") for path in sorted((packet / folder).iterdir())
            if path.is_file()}


def models_in(files: dict[str, bytes]) -> list[str]:
    """The models that have a Replay script's recipe among `files`."""
    return [Path(name).stem for name in files if re.fullmatch(r"replay/.*\.json", name)]


def build_scripts(explored: Explored, model: str) -> list[Path]:
    """What `Run.build_scripts` returns for `model`."""
    built: list[Path] = []
    run = opened_run(explored.study_folder, explored.run_folder.name)
    printed_by(lambda: built.extend(run.build_scripts(model)))
    return built


# --- Building a script again ------------------------------------------------------------------


def test_every_script_is_built_again_the_same_from_its_recipe_alone(explored: Explored) -> None:
    packet = explored.run_folder / "packet"
    before = scripts_in(packet)
    models = models_in(before)
    names = file_names_in(packet)
    assert {names[model] for model in (LATE, FUEL, VALUE_LINE)} <= set(models)
    for name in before:
        if name.endswith(".py"):
            (packet / name).unlink()
    # Nothing else of the run or the Study's data is there to read.
    for file in (explored.study_folder / "raw").iterdir():
        file.unlink()
    for folder in (*explored.study_folder.glob("clean-*"), explored.run_folder / "models",
                   explored.run_folder / "checkpoints", packet / "model-card"):
        shutil.rmtree(folder)
    (packet / "run-log.csv").unlink()
    for model in models:
        assert build_scripts(explored, model) == [
            packet / "replay" / f"{model}.py", packet / "predict" / f"{model}-predict.py"]
    assert scripts_in(packet) == before


def test_a_script_built_again_follows_its_recipe(explored: Explored) -> None:
    packet = explored.run_folder / "packet"
    name = file_names_in(packet)[LATE]
    recipe = packet / "replay" / f"{name}.json"
    content = json.loads(recipe.read_text(encoding="utf-8"))
    content["published"][0]["value"] = 0.123456789
    recipe.write_text(json.dumps(content), encoding="utf-8")
    build_scripts(explored, LATE)
    module = replay_script.functions_module_of(name)
    assert "0.123456789" in recipe.with_name(f"{module}.py").read_text(encoding="utf-8")


def test_a_model_with_one_recipe_gets_that_script_alone(explored: Explored) -> None:
    packet = explored.run_folder / "packet"
    name = file_names_in(packet)[LATE]
    for path in (packet / "predict").glob(f"{name}-predict.*"):
        path.unlink()
    assert build_scripts(explored, LATE) == [packet / "replay" / f"{name}.py"]
    assert not (packet / "predict" / f"{name}-predict.py").exists()


def test_a_name_with_no_recipe_is_refused_with_the_names_there_are(explored: Explored) -> None:
    before = scripts_in(explored.run_folder / "packet")
    with pytest.raises(Refused) as refused:
        build_scripts(explored, "late-crystal_ball-full")
    assert "late-crystal_ball-full" in str(refused.value)
    assert LATE in str(refused.value)
    assert scripts_in(explored.run_folder / "packet") == before


def test_a_model_s_scripts_are_named_by_its_number_and_built_by_it_or_its_older_name(
        explored: Explored) -> None:
    card = explored.card(FUEL)
    by_number = build_scripts(explored, str(card["number"]))
    assert [path.name for path in by_number] == [
        f"model-{card['number']}.py", f"model-{card['number']}-predict.py"]
    assert build_scripts(explored, FUEL) == by_number
    # A script opens with the name a person reads.
    for path in by_number:
        assert card["full_name"] in " ".join(path.read_text(encoding="utf-8").split())


def test_the_leaderboards_and_the_cards_show_a_model_s_number_beside_its_full_name(
        small_walk: Explored) -> None:
    card = small_walk.card(FUEL)
    number, full_name = card["number"], card["full_name"]
    page = tree_of(topic_path(small_walk.run_folder, "model_selection").read_text(
        encoding="utf-8"))
    named = [" ".join(text_of(row).split()) for row in elements_of(page) if row.tag == "tr"]
    assert [row for row in named if full_name in row and re.search(rf"\b{number}\b", row)]
    shown = [" ".join(text_of(each).split())
             for each in elements_of(tree_of(published_text(small_walk.run_folder)))
             if "model-card" in each.classes()]
    assert [text for text in shown if full_name in text and re.search(rf"\b{number}\b", text)]


def test_the_log_of_a_run_from_before_the_numbers_still_gives_its_recipe_under_its_name(
        small_walk: Explored) -> None:
    rows = []
    for row in run_log.read_log(small_walk.run_folder / "packet"):
        if row.action == "model_tried":
            continue
        parameters = {name: value for name, value in row.parameters.items()
                      if name not in ("fit", "decision")}
        rows.append(dataclasses.replace(row, parameters=parameters))
    recipe = replay_recipe.recipe_from_log(rows, FUEL)
    assert recipe["model"] == FUEL
    assert recipe["steps"] and recipe["published"]


def test_a_run_with_no_packet_is_refused_and_told_what_to_do(explored: Explored) -> None:
    shutil.rmtree(explored.run_folder / "packet")
    with pytest.raises(Refused, match=r"run\.go\(\)"):
        build_scripts(explored, LATE)


def test_the_statistics_guide_names_the_call() -> None:
    (entry,) = entries_of(["replay-script"])
    assert "build_scripts" in entry


# --- What a run leaves ------------------------------------------------------------------------


def test_a_run_stopped_and_carried_on_writes_the_same_scripts(
        small_walk: Explored, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The run stops in the models step, with one Target's models fitted and saved."""
    folder = tmp_path / "study"
    name = small_walk.run_folder.name
    shutil.copytree(small_walk.study_folder, folder, ignore=shutil.ignore_patterns(name))
    run_folder = planned_run(folder)
    assert run_folder.name == name
    models_of = steps_explore_models._models_of
    fitted = []

    def stops_at_the_second(inputs: object, target: str, **options: object) -> object:
        if fitted:
            raise KeyboardInterrupt
        result = models_of(inputs, target, **options)
        fitted.append(target)
        return result

    with fewer_resamples():
        with monkeypatch.context() as patch:
            patch.setattr(steps_explore_models, "_models_of", stops_at_the_second)
            with pytest.raises(KeyboardInterrupt):
                go_to_the_end(opened_run(folder, name), decide_warned)
        assert len(fitted) == 1
        kept = list((run_folder / "checkpoints" / "models").rglob("*.json"))
        assert kept, "The stopped run kept no fit to carry on from."
        printed = go_to_the_end(opened_run(folder, name), decide_warned)
    assert "done before, kept from its Checkpoint." in printed[0]
    whole, carried_on = (scripts_in(each / "packet") for each in (small_walk.run_folder,
                                                                  run_folder))
    assert list(carried_on) == list(whole)
    assert [file for file in whole if carried_on[file] != whole[file]] == []


def test_the_trace_has_a_line_for_each_recipe_and_what_was_built_from_it(small_walk: Explored
                                                                         ) -> None:
    packet = small_walk.run_folder / "packet"
    files = scripts_in(packet)
    assert f"predict/{file_names_in(packet)[LATE]}-predict.json" in files
    trace = json.loads((packet / "trace.json").read_text(encoding="utf-8"))["files"]
    assert {name: trace.get(name) for name in files} == {
        name: {"sha256": sha256(held).hexdigest(), "step": "report"}
        for name, held in files.items()}


# --- A script that can't be written -----------------------------------------------------------


def published_again(explored: Explored) -> str:
    """Write the finished run's Report again; return what the run printed."""
    with fewer_resamples():
        printed = printed_by(opened_run(explored.study_folder, explored.run_folder.name).go)
    assert "no step ran" in printed
    return printed


def leaderboard_rows_of(run_folder: Path) -> dict[str, list[list[str]]]:
    """The cells of each row the Leaderboards show, by the model its name links to."""
    rows: dict[str, list[list[str]]] = {}
    page = tree_of(topic_path(run_folder, "model_selection").read_text(encoding="utf-8"))
    for table in elements_of(page):
        if table.tag != "table" or "against the winner" not in text_of(table):
            continue
        for row in elements_of(table):
            named = re.findall(r"#life-([\w-]+)", " ".join(
                each.attributes.get("href") or "" for each in elements_of(row)))
            if row.tag == "tr" and named:
                rows.setdefault(named[0], []).append(
                    [text_of(cell) for cell in elements_of(row) if cell.tag == "td"])
    return rows


def card_of(run_folder: Path, model: str) -> str:
    """The text of the Model card of `model` in the Report."""
    root: Element = tree_of(published_text(run_folder))
    (card,) = {text for each in elements_of(root) if "model-card" in each.classes()
               and f"Its identifier: {model}." in (text := " ".join(text_of(each).split()))}
    return card


def lines_with(text: str, *parts: str) -> list[str]:
    """The lines of `text` that hold each of `parts`."""
    return [line for line in text.splitlines() if all(part in line for part in parts)]


def readme_of(run_folder: Path) -> str:
    """The Data packet's README."""
    return (run_folder / "packet" / "README.md").read_text(encoding="utf-8")


def assert_only_lost(before: dict[str, bytes], after: dict[str, bytes], lost: set[str]) -> None:
    """`after` has every script of `before`, the same byte for byte, but those of `lost`."""
    kept = {name: held for name, held in before.items() if name.endswith(".py")}
    assert {name for name in kept if name not in after
            and not name.endswith("_functions.py")} == lost
    assert {name for name, held in kept.items() if name in after and after[name] != held
            } == set()


def test_a_step_the_builder_does_not_know_costs_one_model_its_replay_script_alone(
        explored: Explored, monkeypatch: pytest.MonkeyPatch) -> None:
    before = scripts_in(explored.run_folder / "packet")
    rows_before = leaderboard_rows_of(explored.run_folder)
    assert LATE in rows_before
    assert len(rows_before) > 1
    assert not [cell for rows in rows_before.values() for row in rows for cell in row
                if NO_SCRIPT in cell]
    monkeypatch.delitem(replay_script.STEPS, LOGIT_STEP)
    printed = published_again(explored)
    after = scripts_in(explored.run_folder / "packet")
    name = file_names_in(explored.run_folder / "packet")[LATE]
    assert_only_lost(before, after, {f"replay/{name}.py"})
    # Which model and which step, in each place a person looks.
    assert lines_with(printed, LATE, LOGIT_STEP)
    readme = readme_of(explored.run_folder)
    assert lines_with(readme, LATE, LOGIT_STEP)
    card = card_of(explored.run_folder, LATE)
    assert NO_SCRIPT in card
    assert LOGIT_STEP in card
    assert f"predict/{name}-predict.py" in card
    assert NO_SCRIPT not in card_of(explored.run_folder, "late-shallow_tree-full")
    decided = published_text(explored.run_folder)
    for text in (readme, decided):
        assert f"replay/{name}.py" not in text
    # The Leaderboard marks it, and keeps every number.
    rows = leaderboard_rows_of(explored.run_folder)
    assert set(rows) == set(rows_before)
    for model, held in rows.items():
        for row, row_before in zip(held, rows_before[model], strict=True):
            assert (NO_SCRIPT in " ".join(row)) == (model == LATE), model
            assert [cell for cell in row_before if re.fullmatch(r"[\d.]+", cell)] == [
                cell for cell in row if re.fullmatch(r"[\d.]+", cell)]


def test_a_step_the_builder_does_not_know_costs_a_model_its_predicting_script_alone(
        explored: Explored, monkeypatch: pytest.MonkeyPatch) -> None:
    before = scripts_in(explored.run_folder / "packet")
    monkeypatch.delitem(predict_script_text.STEPS, LAG_STEP)
    printed = published_again(explored)
    names = file_names_in(explored.run_folder / "packet")
    assert_only_lost(before, scripts_in(explored.run_folder / "packet"),
                     {f"predict/{names[model]}-predict.py" for model in LAG_MODELS})
    readme = readme_of(explored.run_folder)
    for model in LAG_MODELS:
        assert lines_with(printed, model, LAG_STEP)
        assert lines_with(readme, model, LAG_STEP)
        card = card_of(explored.run_folder, model)
        assert "no script that predicts" in card
        assert LAG_STEP in card
        assert f"replay/{names[model]}.py" in card
        assert f"predict/{names[model]}-predict.py" not in readme
    assert "no script that predicts" not in card_of(explored.run_folder, LATE)
    for model, held in leaderboard_rows_of(explored.run_folder).items():
        for row in held:
            assert ("no script that predicts" in " ".join(row)) == (model in LAG_MODELS), model
            assert NO_SCRIPT not in " ".join(row)


def what_a_run_says(explored: Explored, printed: str) -> dict[str, str]:
    """Each place that says what to do about a script a run couldn't write, as one line."""
    return {name: " ".join(text.split()) for name, text in {
        "print": printed, "README": readme_of(explored.run_folder),
        "Report": text_of(tree_of(published_text(explored.run_folder)))}.items()}


def test_right_after_a_run_a_refused_script_says_what_helps(
        explored: Explored, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delitem(replay_script.STEPS, LOGIT_STEP)
    for place, said in what_a_run_says(explored, published_again(explored)).items():
        assert f"one of the script's steps ({LOGIT_STEP})" in said, place
        assert "Every number in the Report stands" in said, place
        assert "nothing you did caused it" in said, place
        # The one other model of its Target with both scripts that isn't the baseline.
        assert "use another model that has one: late-shallow_tree-full." in said, place
        assert "tell whoever maintains the Toolbox" in said, place
        for advice in ("that wrote the recipe", "Restore the run", "or make a new run"):
            assert advice not in said, (place, advice)


def test_a_script_built_again_says_what_builds_it(explored: Explored,
                                                  monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delitem(replay_script.STEPS, LOGIT_STEP)
    with pytest.raises(Refused) as refused:
        build_scripts(explored, LATE)
    said = str(refused.value)
    assert "the version of EDA Helper that wrote the recipe" in said
    assert "restore the run's Data packet" in said
    assert "maintains the Toolbox" not in said


def test_what_the_log_can_lack_is_said_in_words() -> None:
    for name, action in ACTIONS.items():
        for value in (*action.parameters, *action.may_fill):
            words = replay_estimates._words_for(value, name)
            assert " " in words, (name, value)
            assert not re.search(r"[;:]|\. ", words), words


def scripts_cells_of(run_folder: Path) -> dict[str, set[tuple[str, str]]]:
    """What each row of the Leaderboards marks of its model's scripts, by the model, with where
    each mark links."""
    cells: dict[str, set[tuple[str, str]]] = {}
    page = tree_of(topic_path(run_folder, "model_selection").read_text(encoding="utf-8"))
    for row in elements_of(page):
        found = [(text_of(each), each.attributes.get("href") or "") for each in elements_of(row)
                 if each.tag == "a"] if row.tag == "tr" else []
        named = [href.partition("#life-")[2] for _, href in found if "#life-" in href]
        if named:
            cells.setdefault(named[0], set()).update(
                each for each in found if each[0].startswith("no "))
    return cells


def without_the_tree_s_weights(value: object) -> object:
    """`value` with no weights in the card of late's shallow tree, as of a fit not saved."""
    if isinstance(value, dict):
        return {name: without_the_tree_s_weights(held) for name, held in value.items()
                if not (name == "weight_files"
                        and value.get("model_id") == "late-shallow_tree-full")}
    if isinstance(value, list):
        return [without_the_tree_s_weights(held) for held in value]
    return value


def test_the_leaderboard_marks_a_model_whose_weights_were_not_saved(explored: Explored
                                                                   ) -> None:
    unsaved = "late-shallow_tree-full"
    for path in sorted((explored.run_folder / "checkpoints").rglob("*.json")):
        held = json.loads(path.read_text(encoding="utf-8"))
        path.write_text(json.dumps(without_the_tree_s_weights(held), ensure_ascii=False),
                        encoding="utf-8")
    printed = published_again(explored)
    cells = scripts_cells_of(explored.run_folder)
    ((mark, _),) = cells.pop(unsaved)
    assert mark == "no script that predicts new rows"
    assert not any(cells.values())
    assert "didn't save it" in card_of(explored.run_folder, unsaved)
    # The run chose not to save it, so there is no fault to print.
    assert unsaved not in printed


def test_the_leaderboard_s_mark_links_to_the_reason(explored: Explored,
                                                    monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delitem(replay_script.STEPS, LOGIT_STEP)
    published_again(explored)
    ((mark, href),) = scripts_cells_of(explored.run_folder)[LATE]
    assert mark == NO_SCRIPT
    name, _, anchor = href.partition("#")
    (page,) = [path for path in explored.run_folder.rglob("*.html") if path.name == name]
    (card,) = [each for each in elements_of(tree_of(page.read_text(encoding="utf-8")))
               if each.attributes.get("id") == anchor]
    assert LOGIT_STEP in text_of(card)


def test_a_mark_links_to_the_life_of_a_model_with_no_card() -> None:
    lacking = replace(links(), no_script={"replay": {"late-cox-full": "the log is short"}})
    mark = report_explore_leaderboards._script_mark("late-cox-full", lacking)
    assert 'href="#life-late-cox-full"' in mark.html


def test_a_reason_both_scripts_share_is_said_once() -> None:
    both = replace(links(), no_script={kind: {LATE: "the log is short"}
                                       for kind in ("replay", "predict")})
    said = text_of(tree_of(scripts_html(LATE, both)))
    assert said == ("It has no Replay script and no script that predicts new rows, because "
                    "the log is short.")


def change_the_log(run_folder: Path, change: Callable[[dict[str, object]], bool]) -> None:
    """Change the run log the Checkpoints in `run_folder` hold: `change` edits a row, and says
    whether to keep it."""
    changed = 0

    def walk(value: object) -> object:
        nonlocal changed
        if isinstance(value, dict):
            return {name: walk(held) for name, held in value.items()}
        if not isinstance(value, list):
            return value
        kept = []
        for held in value:
            if isinstance(held, dict) and {"action", "parameters", "target"} <= set(held):
                whole = json.dumps(held)
                keep = change(held)
                changed += not keep or json.dumps(held) != whole
                if not keep:
                    continue
            kept.append(walk(held))
        return kept

    for path in sorted((run_folder / "checkpoints").rglob("*.json")):
        content = walk(json.loads(path.read_text(encoding="utf-8")))
        path.write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")
    assert changed, "The Checkpoints hold no such row of the log."


def without_the_target_s_row(row: dict[str, object]) -> bool:
    """Leaves out the row that says how the run read the Target late."""
    return (row["action"], row["target"]) != ("target_read", "late")


def without_the_class_balance(row: dict[str, object]) -> bool:
    """Takes from the logit's row how its classes were balanced."""
    if row["action"] == "model_fitted" and row["model"] == LATE:
        row["parameters"].pop("class_balance", None)
    return True


@pytest.mark.parametrize(("change", "lost", "named"), [
    (without_the_target_s_row, {LATE, "late-baseline-full", "late-shallow_tree-full"},
     "how the run read the Target (target_read)"),
    (without_the_class_balance, {LATE},
     "how the classes were balanced for the fit (class_balance, in model_fitted)")],
    ids=["row", "value"])
def test_a_log_that_lacks_a_value_costs_its_own_models_their_scripts_alone(
        explored: Explored, change: Callable[[dict[str, object]], bool], lost: set[str],
        named: str) -> None:
    before = scripts_in(explored.run_folder / "packet")
    change_the_log(explored.run_folder, change)
    printed = published_again(explored)
    names = file_names_in(explored.run_folder / "packet")
    assert_only_lost(before, scripts_in(explored.run_folder / "packet"), {
        file for model in lost for file in (f"replay/{names[model]}.py",
                                            f"predict/{names[model]}-predict.py")})
    for model in lost:
        assert lines_with(printed, model, named)
        assert lines_with(readme_of(explored.run_folder), model, named)
        card = card_of(explored.run_folder, model)
        assert NO_SCRIPT in card
        assert named in card
    # A balance the log lacks is never read as none.
    decided = published_text(explored.run_folder)
    assert ("say how its classes were balanced" in decided) == (
        "class_balance" in named)
    assert ("but its other settings are known" in decided) == ("class_balance" in named)
    # No other model of late has a script where the log lacks how the Target was read.
    assert ("To get the script, keep this run's Data packet" in printed) == (
        "target_read" in named)


def test_a_script_that_can_not_be_built_again_stays_as_it_was_and_the_other_is_built(
        explored: Explored, monkeypatch: pytest.MonkeyPatch) -> None:
    packet = explored.run_folder / "packet"
    before = scripts_in(packet)
    name = file_names_in(packet)[LATE]
    (packet / "predict" / f"{name}-predict.py").unlink()
    monkeypatch.delitem(replay_script.STEPS, LOGIT_STEP)
    with pytest.raises(Refused) as refused:
        build_scripts(explored, LATE)
    assert LOGIT_STEP in str(refused.value)
    assert f"{name}-predict.py was built" in str(refused.value)
    assert scripts_in(packet) == before


def test_the_print_names_the_file_that_names_every_model_it_leaves_out() -> None:
    few, many = ({f"late-ols-{number}": "the log is short" for number in range(count)}
                 for count in (3, 4))
    assert len(no_script_lines(replace(links(), no_script={"replay": few}))) == 1
    shortened, more = no_script_lines(replace(links(), no_script={"replay": many}))
    assert "late-ols-0 and 3 others have no Replay script" in shortened
    assert "README.md" in more
    assert no_script_lines(links()) == []


def test_the_report_names_every_model_with_no_replay_script() -> None:
    reasons = {f"late-ols-{number}": "the log is short" for number in range(5)}
    said = text_of(tree_of(replay_recipe._replay_html(dict(reasons), reasons, [], links())))
    assert all(name in said for name in reasons)
    assert said.count("the log is short") == 1


def test_the_report_says_what_a_match_shows_and_which_column_marks_a_row_unlike_training(
        ) -> None:
    # 0.6's ticket 30: two readers found neither on the pages.
    said = text_of(tree_of(replay_recipe._replay_html({"late-ols": None}, {}, [], links())))
    assert "That doesn't show that the choices were good ones." in said
    predicts = text_of(tree_of(predict_script._predict_html(["predict/late.py"], 1, {}, {})))
    assert "outside_training says yes where a row is unlike Training's" in predicts


def test_a_predicting_script_opens_with_the_column_to_filter_on_first(explored: Explored
                                                                      ) -> None:
    script = explored.script(LATE)
    opening = " ".join(script.read_text(encoding="utf-8").split('"""')[1].split())
    assert "Filter on its column `outside_training` first" in opening


def test_a_fault_in_the_builder_still_stops_the_run(explored: Explored,
                                                    monkeypatch: pytest.MonkeyPatch) -> None:
    """Only the Toolbox's own refusals cost a script and no more."""
    monkeypatch.setitem(replay_script.STEPS, LOGIT_STEP, None)
    with pytest.raises(AttributeError):
        published_again(explored)
