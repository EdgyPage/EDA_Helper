"""The Replay scripts of an effects run (0.6 build ticket 34, part 2).

Publishing leaves one script for each Target in the Data packet's `replay` folder:
`effects-<Target>.json`, its recipe, `effects-<Target>.py` and its functions file, `<Target>`
written as `artifacts.id_name_of` writes it. `test_replay_script.py` describes the files, and
`replayed_estimates.py` what a script's result holds. Each is made from the run log alone.

A Study whose Clean datasets hold no Raw data sources, as those of `test_steps_effects.py`, gets
its scripts too: they start from the Clean dataset and say so.

A script names what it doesn't make again: the graph search, the Bayesian network, the what-ifs
and the Markov blankets, and the pairs a graph leaves unjoined where it doesn't compare them.
"""

from __future__ import annotations

import contextlib
import dataclasses
import shutil
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pytest

import eda_helper as eh
import test_steps_effects as effects_study
import test_steps_effects_dependence as dependence_study
import test_steps_effects_questions as questions_study
from eda_helper import replay_script, run_file
from eda_helper.artifacts import id_name_of
from eda_helper.guide import entries_of
from eda_helper.records import LogRow
from eda_helper.replay_recipe import (_where_it_starts, estimates_recipes_in,
                                      write_replay_scripts)
from eda_helper.units import REACHED_THE_END
from eda_helper.wording import joined_as_list
from explore_walks import opened_run, printed_by
from made_estimates import estimated_study, made_effects
from replayed_estimates import (COMPARED, numbers_of, replay_problems, replayed_in, rows_in,
                                scores_of, scripts_in, shape_problems, table_problems,
                                targets_estimated_in, unsorted_numbers_of, words_of)
from report_checks import links, published_text, text_of, topic_path, tree_of
from test_replay_script import Replayed, finished, rebuilt_with
from test_run_log import files_not_made_again

# The made Study run from its Raw data: a number and a yes/no Target, a dataset linked by site
# and day, missing values, and odd names and levels.
FROM_RAW_DATA = 5
RUNS = ("deliveries", "dependences", "questions", "events", "from raw data")
NOT_COVERED = ("graph search", "Bayesian network", "what-if", "Markov blanket")


@dataclass(frozen=True, kw_only=True)
class Estimated:
    """An effects run gone to its end, its Targets, and what its scripts left."""

    study_folder: Path
    run_folder: Path
    targets: list[str]
    ran: dict[str, Replayed]

    @property
    def rows(self) -> list[LogRow]:
        return rows_in(self.run_folder)

    def rows_for(self, target: str) -> list[LogRow]:
        """The rows `target`'s script answers for: its own, and the pairs of Nodes checked under
        a graph, for every Target."""
        return [row for row in self.rows if row.target == target
                or row.action == "graph_checked"]


def script_of(target: str) -> str:
    """The name of `target`'s script."""
    return f"effects-{id_name_of(target)}"


def went_to_its_end(folder: Path, change: Callable[[dict[str, object]], None],
                    away: Path, *, has_real_report: bool = False) -> Estimated:
    """The effects run of the Study in `folder`, its Run file changed by `change`, and its
    scripts run from `away`. Its Report is a stub unless `has_real_report`."""
    run = eh.open_study(folder).new_run("effects", "delivery")
    run_folder = folder / "run-effects-delivery-1"
    effects_study.edit_run_file(run_folder, change)
    with contextlib.nullcontext() if has_real_report else effects_study.stub_report_in_place():
        effects_study.printed_by(run.go)
        run.decide("run-plan", "accept", reason=effects_study.PLAN_REASON)
        effects_study.printed_by(run.go)
    content = run_file.read_run_file(run_folder / "run.json")
    return Estimated(study_folder=folder, run_folder=run_folder,
                     targets=targets_estimated_in(run_folder, [
                         each["target"] for each in content["objective"]["targets"]]),
                     ran=replayed_in(run_folder, away))


@pytest.fixture(scope="module")
def runs(tmp_path_factory: pytest.TempPathFactory) -> Callable[[str], Estimated]:
    """Each of RUNS by its name, run once."""
    made: dict[str, Estimated] = {}

    def run_of(name: str) -> Estimated:
        if name not in made:
            made[name] = _run_named(name, tmp_path_factory.mktemp(name.replace(" ", "-")))
        return made[name]
    return run_of


def _run_named(name: str, folder: Path) -> Estimated:
    study, away = folder / "study", folder / "away"
    if name == "deliveries":
        # A number and a category exposure, two Targets, a Segment for each site, two graphs.
        effects_study.make_study(study, order_exposures=["items", "site"], orders_a_day=10)
        return went_to_its_end(study, effects_study.name_the_run, away)
    if name == "dependences":
        dependence_study.make_study(study)
        return went_to_its_end(study, dependence_study.name_the_run, away,
                               has_real_report=True)
    if name == "questions":
        questions_study.make_study(study)
        return went_to_its_end(study, questions_study.name_the_run, away)
    if name == "events":
        effects_study.make_events_study(study)
        return went_to_its_end(study, effects_study.name_the_events_run, away)
    done = estimated_study(made_effects(FROM_RAW_DATA), study)
    return Estimated(study_folder=study, run_folder=done.run_folder, targets=done.targets,
                     ran=replayed_in(done.run_folder, away))


@pytest.fixture(params=RUNS)
def estimated(request: pytest.FixtureRequest, runs: Callable[[str], Estimated]) -> Estimated:
    """Each run in turn."""
    return runs(request.param)


# --- Every number -----------------------------------------------------------------------------


def test_each_number_published_on_a_target_is_made_again_by_its_script(
        estimated: Estimated, request: pytest.FixtureRequest) -> None:
    expected = {script_of(target): estimated.rows_for(target) for target in estimated.targets}
    has_raw_data = "from raw data" in request.node.name
    assert replay_problems(estimated.ran, expected, has_raw_data=has_raw_data) == {}


def test_the_runs_between_them_publish_each_kind_of_number(
        runs: Callable[[str], Estimated]) -> None:
    """The study's own check: no number is left untested since no run has one."""
    rows = [row for name in RUNS for row in runs(name).rows]
    models = {row.parameters["model"] for row in rows if row.action == "effect_estimated"}
    assert models == {"OLS", "Logit", "MCB"}
    for action in ("effect_estimated", "dependence_tested", "graph_question_asked"):
        found = {measure for _, measure, _ in numbers_of(rows, {action: COMPARED[action]})}
        assert found == set(COMPARED[action]), action


def test_an_estimate_added_with_no_part_of_a_script_is_found(estimated: Estimated) -> None:
    """A number the log gains that no list names, or one a table gains that no script compares,
    fails here until a script makes it."""
    assert unsorted_numbers_of(estimated.rows) == set()
    row = next(row for row in estimated.rows if row.action == "effect_estimated")
    added = dataclasses.replace(row, parameters=row.parameters | {"median_effect": 0.25})
    assert unsorted_numbers_of([added]) == {("effect_estimated", "median_effect")}
    assert estimated.ran, "the run has no Replay script"
    assert table_problems(estimated.run_folder, estimated.ran.values()) == []


# --- What a script says -----------------------------------------------------------------------


def test_a_script_names_what_it_doesn_t_make_again(estimated: Estimated) -> None:
    scripts = scripts_in(estimated.run_folder)
    assert set(scripts) == {script_of(target) for target in estimated.targets}
    for name, script in scripts.items():
        said = words_of(script.read_text(encoding="utf-8")).lower()
        for part in NOT_COVERED:
            assert part.lower() in said, (name, part)
        compares_pairs = any(score["measure"] in ("strength", "threshold")
                             for score in scores_of(estimated.ran[name]))
        assert compares_pairs or "unjoined" in said, name


@pytest.mark.parametrize("name", ["deliveries", "dependences"])
def test_a_script_lists_what_is_held_fixed_with_the_log_s_reason(
        runs: Callable[[str], Estimated], name: str) -> None:
    """The graph chose it, not the script, so it is a plain list in the script to read."""
    estimated = runs(name)
    chosen = [row for row in estimated.rows if row.action == "adjustment_set_chosen"]
    assert any(row.parameters["held_fixed"] for row in chosen)
    for target in estimated.targets:
        script = scripts_in(estimated.run_folder).get(script_of(target))
        assert script is not None, f"{target} has no Replay script"
        said = words_of(script.read_text(encoding="utf-8"))
        assert "if the graph is right" in said.lower(), target
        read = chosen
        if target == REACHED_THE_END:
            # A model with a column that only Units that reached the end have a value of gives
            # no estimate, so the script has no step to say what it holds fixed.
            made = {(row.parameters["graph"], row.column) for row in estimated.rows
                    if row.action == "effect_estimated" and row.target == target}
            read = [row for row in chosen if (row.parameters["graph"], row.column) in made]
            assert read
        for row in read:
            for column, why in row.parameters["reasons"].items():
                assert column in said, (target, column)
                assert words_of(why) in said, (target, row.column, column)


def test_a_test_of_a_dependence_names_the_columns_its_own_estimate_holds_fixed(
        runs: Callable[[str], Estimated]) -> None:
    estimated = runs("dependences")
    tested = [row for row in estimated.rows if row.action == "dependence_tested"]
    assert tested
    for row in tested:
        said = words_of(scripts_in(estimated.run_folder)[script_of(row.target)]
                        .read_text(encoding="utf-8"))
        held = joined_as_list(row.parameters["held_fixed"])
        assert words_of(f"This test's estimate holds {held} fixed. That list is its") in said


@pytest.mark.parametrize("name", RUNS)
def test_the_script_the_packet_and_the_report_name_where_a_script_starts(
        runs: Callable[[str], Estimated], name: str) -> None:
    """The Report said "from the Raw data" of a script that could only start from the Clean
    dataset, so its first message read as a mistake of the reader's."""
    estimated = runs(name)
    named = {row.dataset: row.parameters["sources"] for row in estimated.rows
             if row.action == "dataset_used"}
    says = "It starts from the Raw data, and cleans it again."
    if not any(named.values()):
        says = "It starts from the Clean dataset"
    readme = (estimated.run_folder / "packet" / "README.md").read_text(encoding="utf-8")
    texts = [readme, *(script.read_text(encoding="utf-8")
                       for script in scripts_in(estimated.run_folder).values())]
    if name == "dependences":
        texts.append(text_of(tree_of(topic_path(estimated.run_folder, "effect_estimation")
                                     .read_text(encoding="utf-8"))))
    for text in texts:
        said = words_of(text)
        assert says in said
        if not any(named.values()):
            assert words_of("since the run doesn't say which Raw data rows") in said


def test_each_dataset_with_no_raw_data_rows_is_named_beside_the_others() -> None:
    raw = {"function": "read_dataset_rows", "parameters": {"clean_dataset": None}}
    clean = [{"function": "read_clean_rows", "parameters": {"clean_dataset": name}}
             for name in ("clean-a-1", "clean-b-1")]
    assert _where_it_starts([raw]) == "It starts from the Raw data, and cleans it again."
    assert "from the Raw data, except for clean-a-1:" in _where_it_starts([raw, clean[0]])
    assert "from the Clean datasets clean-a-1 and clean-b-1, since" in _where_it_starts(clean)


def test_a_script_is_two_files_of_steps_and_copies_and_is_built_from_the_log_alone(
        estimated: Estimated, tmp_path: Path) -> None:
    assert len(scripts_in(estimated.run_folder)) == len(estimated.targets)
    assert shape_problems(estimated.run_folder) == []
    assert files_not_made_again(estimated.run_folder / "packet", tmp_path / "again") == []


# --- Where something differs or is gone -------------------------------------------------------


@pytest.fixture
def copied(runs: Callable[[str], Estimated], tmp_path: Path) -> Estimated:
    """A copy of the run from Raw data for one test to change."""
    whole = runs("from raw data")
    assert scripts_in(whole.run_folder), "the run has no Replay script"
    folder = tmp_path / "study"
    shutil.copytree(whole.study_folder, folder)
    return dataclasses.replace(whole, study_folder=folder,
                               run_folder=folder / whole.run_folder.name)


def ran_for(copied: Estimated, target: str, tmp_path: Path) -> Replayed:
    """What `target`'s script leaves of the changed Study."""
    return finished(scripts_in(copied.run_folder)[script_of(target)], tmp_path / "away")


def test_a_changed_cell_of_raw_data_is_named_and_the_script_finishes(copied: Estimated,
                                                                     tmp_path: Path) -> None:
    path = copied.study_folder / "raw" / "orders.csv"
    # A row's end holds its two Targets' values, and no other row ends as this one is made to.
    lines = path.read_text(encoding="utf-8").rstrip("\n").split("\n")
    kept, _, late = lines[-1].rsplit(",", 2)
    path.write_text("\n".join([*lines[:-1], f"{kept},999.5,{late}", ""]), encoding="utf-8")
    ran = ran_for(copied, "value", tmp_path)
    assert ran.result["verdict"] != "matches"
    assert "orders.csv" in ran.result["verdict"]
    assert all(score["reproduced"] is not None for score in ran.result["scores"])


@pytest.mark.parametrize("lost", ["orders", "readings"])
def test_without_a_raw_data_file_it_starts_from_that_clean_dataset(
        copied: Estimated, tmp_path: Path, lost: str) -> None:
    (copied.study_folder / "raw" / f"{lost}.csv").unlink()
    ran = ran_for(copied, "late", tmp_path)
    assert replay_problems({"late": ran}, {"late": copied.rows_for("late")},
                           has_raw_data=False) == {}
    assert f"{lost}.csv" in ran.result["verdict"]


def test_without_the_clean_dataset_too_it_claims_no_match(copied: Estimated,
                                                          tmp_path: Path) -> None:
    (copied.study_folder / "raw" / "orders.csv").unlink()
    shutil.rmtree(copied.study_folder / "clean-orders-1")
    ran = ran_for(copied, "value", tmp_path)
    assert ran.result["verdict"].startswith("Not reproduced: ")
    assert "matches" not in ran.printed
    assert all(score["reproduced"] is None for score in scores_of(ran))


def test_a_published_estimate_that_doesn_t_follow_is_named(copied: Estimated,
                                                           tmp_path: Path) -> None:
    script = scripts_in(copied.run_folder)[script_of("value")]

    def tamper(recipe: dict[str, object]) -> None:
        number = next(each for each in recipe["published"] if each["measure"] == "estimate")
        number["value"] *= 1.01

    ran = finished(rebuilt_with(script.with_suffix(".json"), tamper), tmp_path / "away")
    assert ran.result["verdict"].startswith("doesn't match")
    [sentence] = ran.result["differences"]
    assert "estimate" in sentence


# --- The Report and the packet ----------------------------------------------------------------


def test_a_script_that_can_t_be_made_costs_its_own_target_alone(
        runs: Callable[[str], Estimated], tmp_path: Path) -> None:
    """The log's rows of one Target lack a value its script needs. The others' are written, and
    the Report's paragraph says why the first has none."""
    estimated = runs("deliveries")
    rows = [row if row.target != "late" or row.action != "effect_estimated" else
            dataclasses.replace(row, parameters={
                name: value for name, value in row.parameters.items() if name != "held_fixed"})
            for row in estimated.rows]
    packet = tmp_path / "packet"
    packet.mkdir()
    said = text_of(tree_of(write_replay_scripts(packet, rows, links(), workflow="effects")))
    assert {path.stem for path in (packet / "replay").glob("effects-*.json")} == {
        script_of("delivery_days"), script_of(REACHED_THE_END)}
    sentence = next(part for part in said.split(". ") if "late" in part and "has no" in part)
    assert "held_fixed" in sentence
    readme = (packet / "README.md").read_text(encoding="utf-8")
    assert "held_fixed" in readme


@pytest.mark.parametrize(("action", "lost"), [
    ("column_read", "read_as"), ("column_read", "type"), ("dataset_used", "sources"),
    ("dataset_used", "has_left_out"), ("effect_estimated", "graph")])
def test_a_log_that_lacks_what_every_script_reads_never_stops_the_report(
        action: str, lost: str, runs: Callable[[str], Estimated], tmp_path: Path) -> None:
    rows = [row if row.action != action else dataclasses.replace(row, parameters={
        name: value for name, value in row.parameters.items() if name != lost})
        for row in runs("deliveries").rows]
    said = text_of(tree_of(write_replay_scripts(tmp_path, rows, links(), workflow="effects")))
    assert not (tmp_path / "replay").exists()
    assert "has no Replay script" in said
    assert f"doesn't hold {lost} in a row of {action}" in said


def test_a_dataset_or_column_with_no_row_in_the_log_never_stops_the_report(
        runs: Callable[[str], Estimated], tmp_path: Path) -> None:
    logged = runs("deliveries").rows
    for action in ("dataset_used", "column_read"):
        rows = [row for row in logged if row.action != action]
        assert "has no Replay script" in text_of(tree_of(
            write_replay_scripts(tmp_path, rows, links(), workflow="effects"))), action


def test_no_page_points_to_a_script_the_builder_refused(
        runs: Callable[[str], Estimated], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
        ) -> None:
    """The Report is written again by a Toolbox that can't write a step each script has. Beside
    each Target's estimates it says why there is no script, as the run's print does."""
    whole = runs("dependences")
    folder = tmp_path / "study"
    shutil.copytree(whole.study_folder, folder)
    run_folder = folder / whole.run_folder.name
    recipes, _ = estimates_recipes_in(whole.rows)
    step = next(iter(recipes.values()))["steps"][-1]["function"]
    monkeypatch.delitem(replay_script.STEPS, step)
    printed = printed_by(opened_run(folder, run_folder.name).go)
    assert "no step ran" in printed
    pages = {key: text_of(tree_of(topic_path(run_folder, key).read_text(encoding="utf-8")))
             for key in ("effect_estimation", "how_this_run_decided")}
    assert not list((run_folder / "packet" / "replay").glob("effects-*.py"))
    readme = (run_folder / "packet" / "README.md").read_text(encoding="utf-8")
    for name in recipes:
        assert [line for line in readme.splitlines() if name in line and step in line], name
        assert [line for line in printed.splitlines() if name in line and step in line], name
        for key, page in pages.items():
            assert f"{name} has no Replay script" in page, (key, name)
            assert step in page, (key, name)
            assert f"replay/{name}.py" not in page, (key, name)


def test_the_report_names_each_target_s_script_and_never_says_it_matched(
        runs: Callable[[str], Estimated]) -> None:
    estimated = runs("dependences")
    pages = {key: text_of(tree_of(topic_path(estimated.run_folder, key)
                                  .read_text(encoding="utf-8")))
             for key in ("effect_estimation", "how_this_run_decided")}
    for target in estimated.targets:
        for key, page in pages.items():
            assert f"replay/{script_of(target)}.py" in page, (key, target)
    for key, page in pages.items():
        assert "README.md" in page or "python replay/" in page, key
        assert "The Toolbox hasn't run" in page, key
    said = text_of(tree_of(published_text(estimated.run_folder))).lower()
    for claim in ("script matched", "scripts matched", "script matches", "scripts match "):
        assert claim not in said, claim


def test_the_packet_s_readme_says_how_to_run_a_script_and_what_its_numbers_are(
        estimated: Estimated) -> None:
    readme = (estimated.run_folder / "packet" / "README.md").read_text(encoding="utf-8")
    assert f"python replay/{script_of(sorted(estimated.targets)[0])}.py" in readme
    assert "estimate" in readme.lower()
    assert "makes one model and its scores again" not in readme


def test_the_statistics_guide_s_entry_tells_of_effects_and_experiment_s_scripts() -> None:
    [entry] = entries_of(["replay-script"])
    for word in ("effects-", "experiment.py"):
        assert word in entry, word
