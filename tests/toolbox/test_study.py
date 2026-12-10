"""The Study, `eda_helper/study.py` (build ticket 32): the folder for one business problem,
made by `new_study` and opened by `open_study`; its runs, started by `new_run` and opened again
by `open_run`; a run's step fingerprints (`run.step_fingerprints_of`); and its overview page
(`run.write_overview`). The next version name of anything it keeps is `paths`', tested in
`test_paths.py`.

Each test makes a Study in `tmp_path`, with synthetic Run files and stand-in Study items (a
folder holding a copy of the Run file that made it), never real data.
"""

from __future__ import annotations

import html
import re
import shutil
from pathlib import Path

import pytest

import eda_helper as eh
import offline_policy
from test_dashboard import take_away_of
from eda_helper import checkpoints, page, run_file, workflows
from eda_helper.records import StepResult
from eda_helper.refusals import Refused
from eda_helper.run import Run, step_fingerprints_of
from eda_helper.study import Study

# How the text writes a count of Workflows.
NUMBER_WORDS = {5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine"}

TOOLBOX = Path(eh.__file__).parent


def test_a_new_study_has_the_layout(tmp_path: Path) -> None:
    folder = tmp_path / "late-orders"
    study = eh.new_study(folder)
    assert isinstance(study, Study)
    assert sorted(path.name for path in folder.iterdir()) == [
        "cleaning", "dashboard.html", "overview.html", "raw"]
    assert list((folder / "raw").iterdir()) == []
    assert [path.name for path in (folder / "cleaning").iterdir()] == ["cleaning_template.py"]
    assert ((folder / "cleaning" / "cleaning_template.py").read_bytes()
            == (TOOLBOX / "cleaning_template.py").read_bytes())
    assert (folder / "dashboard.html").read_bytes() == (TOOLBOX / "dashboard.html").read_bytes()


def test_a_new_study_goes_in_an_empty_folder_too(tmp_path: Path) -> None:
    eh.new_study(tmp_path)
    assert (tmp_path / "raw").is_dir()


def test_a_new_study_refuses_a_folder_that_holds_anything(tmp_path: Path) -> None:
    (tmp_path / "notes.txt").write_text("mine", encoding="utf-8")
    with pytest.raises(Refused, match="isn't empty"):
        eh.new_study(tmp_path)
    assert sorted(path.name for path in tmp_path.iterdir()) == ["notes.txt"]


def test_a_new_study_over_a_study_says_to_open_it(tmp_path: Path) -> None:
    eh.new_study(tmp_path)
    with pytest.raises(Refused, match="open_study"):
        eh.new_study(tmp_path)


def test_a_new_study_refuses_a_file(tmp_path: Path) -> None:
    file = tmp_path / "orders.csv"
    file.write_text("a\n1\n", encoding="utf-8")
    with pytest.raises(Refused, match="is a file"):
        eh.new_study(file)


def test_a_study_opens_again(tmp_path: Path) -> None:
    eh.new_study(tmp_path)
    (tmp_path / "overview.html").unlink()
    assert isinstance(eh.open_study(str(tmp_path)), Study)
    assert (tmp_path / "overview.html").is_file()


def test_a_study_opened_by_a_relative_folder_is_named_by_its_real_folder(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    eh.new_study(tmp_path / "late-orders")
    (tmp_path / "late-orders" / "run-folder").mkdir()
    (tmp_path / "not-a-study" / "inside").mkdir(parents=True)
    monkeypatch.chdir(tmp_path / "late-orders" / "run-folder")
    eh.open_study("..")
    overview = (tmp_path / "late-orders" / "overview.html").read_text(encoding="utf-8")
    assert "Study overview: late-orders" in overview
    monkeypatch.chdir(tmp_path / "not-a-study" / "inside")
    with pytest.raises(Refused, match="not-a-study isn't a Study"):
        eh.open_study("..")


def test_opening_a_folder_that_isn_t_a_study_is_refused(tmp_path: Path) -> None:
    (tmp_path / "raw").mkdir()
    with pytest.raises(Refused, match="isn't a Study"):
        eh.open_study(tmp_path)
    with pytest.raises(Refused, match="isn't a Study"):
        eh.open_study(tmp_path / "missing")


def test_opening_a_study_brings_its_dashboard_up_to_the_toolbox_s(tmp_path: Path) -> None:
    eh.new_study(tmp_path)
    (tmp_path / "dashboard.html").write_text("an older Dashboard", encoding="utf-8")
    eh.open_study(tmp_path)
    assert ((tmp_path / "dashboard.html").read_bytes()
            == (TOOLBOX / "dashboard.html").read_bytes())


def test_a_new_run_gets_its_folder_and_a_starting_run_file(tmp_path: Path) -> None:
    study = eh.new_study(tmp_path)
    run = study.new_run("explore", "first-look")
    assert isinstance(run, Run)
    run_folder = tmp_path / "run-explore-first-look-1"
    # Its take-away Dashboard is tested below.
    assert sorted(path.name for path in run_folder.iterdir()) == [
        "dashboard-run-explore-first-look-1.html", "run-explore-first-look-1.ipynb", "run.json"]
    assert run_file.read_run_file(run_folder / "run.json") == run_file.starting_run_file(
        "explore")


def test_a_new_run_writes_its_take_away_dashboard_holding_its_starting_run_file(
        tmp_path: Path) -> None:
    study = eh.new_study(tmp_path)
    study.new_run("explore", "first-look")
    study.new_run("explore", "first-look")
    for version in (1, 2):
        run_folder = tmp_path / f"run-explore-first-look-{version}"
        take_away, inputs = take_away_of(run_folder)
        assert inputs["run_file"] == run_file.starting_run_file("explore")
        assert page.problems_in_page(take_away) == []
        assert offline_policy.external_references(take_away) == []


def test_a_second_run_of_one_name_is_the_next_version_and_the_first_is_kept(
        tmp_path: Path) -> None:
    study = eh.new_study(tmp_path)
    study.new_run("prepare", "orders")
    first = tmp_path / "run-prepare-orders-1" / "run.json"
    edited = run_file.starting_run_file("prepare")
    edited["objective"]["question"] = "What do the orders hold?"
    run_file.write_run_file(edited, first)
    text = first.read_bytes()
    study.new_run("prepare", "orders")
    assert first.read_bytes() == text
    assert (run_file.read_run_file(tmp_path / "run-prepare-orders-2" / "run.json")
            == run_file.starting_run_file("prepare"))


@pytest.mark.parametrize(("workflow", "name", "message"), [
    ("cleaning", "first-look", "isn't a Workflow"),
    ("explore", "First Look", "can't name a run"),
    ("explore", "look-2", "can't name a run"),
    ("explore", "", "can't name a run"),
    ("explore", "../elsewhere", "can't name a run"),
])
def test_a_new_run_refuses_a_workflow_or_name_before_making_anything(
        tmp_path: Path, workflow: str, name: str, message: str) -> None:
    study = eh.new_study(tmp_path)
    before = sorted(path.name for path in tmp_path.iterdir())
    with pytest.raises(Refused, match=message):
        study.new_run(workflow, name)
    assert sorted(path.name for path in tmp_path.iterdir()) == before


def test_open_run_prints_how_far_a_new_run_got(tmp_path: Path,
                                               capsys: pytest.CaptureFixture[str]) -> None:
    study = eh.new_study(tmp_path)
    study.new_run("prepare", "orders")
    capsys.readouterr()
    run = study.open_run("orders")
    assert isinstance(run, Run)
    printed = capsys.readouterr().out
    assert printed.startswith(
        "Opened the run run-prepare-orders-1.\n"
        "None of this run's 8 steps is done yet. Call run.go() to start at raw_data_profile.\n"
        "  next   raw_data_profile\n"
        "  to do  cleaning_scripts\n")


def save_finished_step(study_folder: Path, run_folder_name: str, step: str) -> None:
    """Save `step` as finished, as the runner would, under its fingerprint now."""
    run_folder = study_folder / run_folder_name
    fingerprints = step_fingerprints_of(study_folder,
                                        run_file.read_run_file(run_folder / "run.json"))
    checkpoints.write_checkpoint(run_folder, step, fingerprints[step], StepResult())


def test_open_run_prints_the_steps_done_and_where_the_run_carries_on(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    study = eh.new_study(tmp_path)
    study.new_run("prepare", "orders")
    save_finished_step(tmp_path, "run-prepare-orders-1", "raw_data_profile")
    capsys.readouterr()
    study.open_run("orders")
    lines = capsys.readouterr().out.splitlines()
    assert lines[1] == ("1 of this run's 8 steps is done, each saved as a Checkpoint. Call "
                        "run.go() to carry on at cleaning_scripts.")
    assert lines[2:4] == ["  done   raw_data_profile", "  next   cleaning_scripts"]


def test_a_changed_input_makes_open_run_say_the_step_runs_again(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    study = eh.new_study(tmp_path)
    study.new_run("prepare", "orders")
    save_finished_step(tmp_path, "run-prepare-orders-1", "raw_data_profile")
    path = tmp_path / "run-prepare-orders-1" / "run.json"
    edited = run_file.read_run_file(path)
    edited["inputs"]["raw_data_sources"] = ["orders.zip"]
    run_file.write_run_file(edited, path)
    capsys.readouterr()
    study.open_run("orders")
    lines = capsys.readouterr().out.splitlines()
    assert lines[1].startswith("None of this run's 8 steps is done yet.")
    assert lines[2].startswith("  next   raw_data_profile: runs again from its start")


def test_a_step_s_fingerprint_changes_with_what_it_reads_and_the_steps_before_it(
        tmp_path: Path) -> None:
    eh.new_study(tmp_path)
    (tmp_path / "cleaning" / "orders-1.py").write_text("# first\n", encoding="utf-8")
    starting = run_file.starting_run_file("prepare")
    starting["cleaning_scripts"] = ["orders-1.py"]
    before = step_fingerprints_of(tmp_path, starting)
    assert list(before) == ["raw_data_profile", "cleaning_scripts", "type_proposals",
                            "column_proposals", "data_quality", "transform_proposals",
                            "split_proposal", "clean_dataset_export"]
    with_objective = run_file.starting_run_file("prepare")
    with_objective["cleaning_scripts"] = ["orders-1.py"]
    with_objective["objective"]["question"] = "Which orders are late?"
    assert step_fingerprints_of(tmp_path, with_objective) == before
    (tmp_path / "cleaning" / "orders-1.py").write_text("# second\n", encoding="utf-8")
    after = step_fingerprints_of(tmp_path, starting)
    assert after["raw_data_profile"] == before["raw_data_profile"]
    assert after["cleaning_scripts"] != before["cleaning_scripts"]
    assert after["clean_dataset_export"] != before["clean_dataset_export"]


def test_open_run_opens_the_latest_version_of_a_name_and_says_so(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    study = eh.new_study(tmp_path)
    study.new_run("explore", "first-look")
    study.new_run("explore", "first-look")
    capsys.readouterr()
    study.open_run("first-look")
    assert capsys.readouterr().out.startswith(
        "Opened the run run-explore-first-look-2, the latest of 2 runs named first-look. To "
        "open another, give its folder's name, such as run-explore-first-look-1.\n")
    study.open_run("run-explore-first-look-1")
    assert capsys.readouterr().out.startswith("Opened the run run-explore-first-look-1.\n")


def test_open_run_refuses_a_name_no_run_has(tmp_path: Path) -> None:
    study = eh.new_study(tmp_path)
    with pytest.raises(Refused, match="has no runs yet"):
        study.open_run("first-look")
    study.new_run("prepare", "orders")
    with pytest.raises(Refused, match="Its runs are: run-prepare-orders-1"):
        study.open_run("first-look")


def test_open_run_refuses_a_name_two_workflows_share(tmp_path: Path) -> None:
    study = eh.new_study(tmp_path)
    study.new_run("prepare", "orders")
    study.new_run("explore", "orders")
    with pytest.raises(Refused, match="run-explore-orders-1, run-prepare-orders-1"):
        study.open_run("orders")


def overview_rows(study_folder: Path) -> list[list[str]]:
    """Each row of the overview's table of runs, header first, each cell's text with its
    markup taken out and its HTML codes read back."""
    text = (study_folder / "overview.html").read_text(encoding="utf-8")
    rows = []
    for row in re.findall(r"<tr>(.*?)</tr>", text, re.DOTALL):
        cells = re.findall(r"<t[hd]>(.*?)</t[hd]>", row, re.DOTALL)
        rows.append([html.unescape(re.sub(r"<br>", "; ", re.sub(r"<(?!br>)[^>]+>", "", cell)))
                     for cell in cells])
    return rows


def edit_run_file(path: Path, objective: str, inputs: dict[str, list[str]]) -> None:
    """Write the Run file at `path` again with the Objective's question and the inputs
    given."""
    edited = run_file.read_run_file(path)
    edited["objective"]["question"] = objective
    edited["objective"]["targets"] = [{"target": "late", "predictors": ["site"], "notes": ""}]
    for key, names in inputs.items():
        edited["inputs"][key] = names
    run_file.write_run_file(edited, path)


def make_study_item(study_folder: Path, name: str, run_folder_name: str) -> None:
    """A stand-in for a Clean dataset the run `run_folder_name` made: its folder, holding a
    copy of the run's Run file as it is now, as prepare's export keeps one."""
    (study_folder / name).mkdir()
    shutil.copyfile(study_folder / run_folder_name / "run.json",
                    study_folder / name / "run.json")


def test_the_overview_names_each_run_its_objective_and_which_run_fed_which(
        tmp_path: Path) -> None:
    study = eh.new_study(tmp_path)
    study.new_run("prepare", "orders")
    edit_run_file(tmp_path / "run-prepare-orders-1" / "run.json", "What do the orders hold?",
                  {"raw_data_sources": ["orders.zip"]})
    make_study_item(tmp_path, "clean-orders-1", "run-prepare-orders-1")
    # The prepare run's Run file changes after the export; its earlier text is kept in its
    # history/ folder, which still names the run that made the Clean dataset.
    edit_run_file(tmp_path / "run-prepare-orders-1" / "run.json", "What do the orders hold, "
                  "and which are late?", {"raw_data_sources": ["orders.zip"]})
    study.new_run("explore", "first-look")
    edit_run_file(tmp_path / "run-explore-first-look-1" / "run.json",
                  "Which Predictors relate to late orders?",
                  {"clean_datasets": ["clean-orders-1"], "derived_sets": ["periods-weekly-1"]})
    study.new_run("periods", "weekly")
    eh.open_study(tmp_path)
    assert overview_rows(tmp_path) == [
        ["Run", "Workflow", "Objective", "Targets", "Reads", "Read by"],
        ["run-explore-first-look-1", "explore", "Which Predictors relate to late orders?",
         "late", "clean-orders-1, made by run-prepare-orders-1; periods-weekly-1, traced to "
         "no run", "no run yet"],
        ["run-periods-weekly-1", "periods", "No question written yet", "none yet",
         "nothing yet", "no run yet"],
        ["run-prepare-orders-1", "prepare", "What do the orders hold, and which are late?",
         "late", "raw/orders.zip", "run-explore-first-look-1"],
    ]


def test_the_overview_of_a_study_with_no_runs_says_how_to_start_one(tmp_path: Path) -> None:
    eh.new_study(tmp_path)
    text = (tmp_path / "overview.html").read_text(encoding="utf-8")
    assert "No run yet" in text
    assert "new_run" in text


def test_the_overview_says_which_run_file_can_t_be_read_and_lists_the_rest(
        tmp_path: Path) -> None:
    study = eh.new_study(tmp_path)
    study.new_run("prepare", "orders")
    study.new_run("explore", "first-look")
    (tmp_path / "run-prepare-orders-1" / "run.json").write_text("{", encoding="utf-8")
    eh.open_study(tmp_path)
    rows = overview_rows(tmp_path)
    assert [row[0] for row in rows[1:]] == ["run-explore-first-look-1", "run-prepare-orders-1"]
    assert rows[2][2].startswith("Its Run file can't be read: ")


def test_the_overview_escapes_what_a_run_file_says_and_keeps_the_page_rules(
        tmp_path: Path) -> None:
    study = eh.new_study(tmp_path)
    study.new_run("explore", "first-look")
    hostile = '</td><script>alert("x")</script><!-- & \'quoted\''
    edit_run_file(tmp_path / "run-explore-first-look-1" / "run.json", hostile, {})
    eh.open_study(tmp_path)
    text = (tmp_path / "overview.html").read_text(encoding="utf-8")
    assert "<script>" not in text
    assert overview_rows(tmp_path)[1][2] == hostile
    assert page.problems_in_page(text) == []
    assert offline_policy.external_references(text) == []


def test_the_overview_says_a_prepare_run_uses_no_target(tmp_path: Path) -> None:
    study = eh.new_study(tmp_path)
    study.new_run("prepare", "orders")
    assert overview_rows(tmp_path)[1][3] == "not used by prepare"


@pytest.mark.parametrize("workflow", ["experiment", "forecast"])
def test_a_new_run_of_a_0_4_workflow_starts_with_its_notebook_and_run_file(
        tmp_path: Path, workflow: str) -> None:
    study = eh.new_study(tmp_path)
    study.new_run(workflow, "first-look")
    run_folder = tmp_path / f"run-{workflow}-first-look-1"
    assert sorted(path.name for path in run_folder.iterdir()) == [
        f"dashboard-run-{workflow}-first-look-1.html", f"run-{workflow}-first-look-1.ipynb",
        "run.json"]
    assert run_file.read_run_file(run_folder / "run.json") == run_file.starting_run_file(
        workflow)
    assert workflow in (study.new_run.__doc__ or "")


def test_new_run_s_text_counts_and_names_every_workflow_and_says_factor() -> None:
    # The starter text a person reads before a first run: how many Workflows there are, each
    # by name with what it does, the experiment's in the glossary's word for what it set.
    text = Study.new_run.__doc__ or ""
    names = list(workflows.WORKFLOWS)
    counted = re.search(r"one of the (\w+) Workflows", text)
    assert counted is not None
    assert counted.group(1) == NUMBER_WORDS[len(names)]
    for name in names:
        assert f'- "{name}" ' in text, name
    (experiment,) = [line for line in text.splitlines() if '- "experiment" ' in line]
    assert "Factor" in experiment
