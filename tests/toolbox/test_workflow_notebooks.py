"""The Workflow notebooks, `eda_helper/notebooks.py` (build ticket 48): the notebook `new_run`
writes into each run's folder, from its Workflow's own definition (gap G1).

A notebook is read here as Jupyter reads it, from its JSON. The offline policy refuses `exec`,
so a test runs a notebook's code cells as a person would, one statement at a time, by making
each statement's call directly: the call's public name is looked up in the Copilot
evaluation's table of the eleven (`copilot_eval.PUBLIC_CALLS`), its arguments read with
`ast.literal_eval`. A placeholder the notebook asks the person to fill in, such as
`<proposal id>`, is filled in as the person would, from what the run printed.

The prepare then explore notebooks run on the example Study to their Reports, the explore
run's suite drawing its bootstraps `RESAMPLES` times rather than 2,000.
"""

from __future__ import annotations

import ast
import contextlib
import dataclasses
import html
import io
import json
import re
from collections.abc import Iterator
from pathlib import Path

import pytest

import copilot_eval
import eda_helper as eh
import local_paths
import report_checks
from eda_helper import forecasting, intervals, notebooks, run_file, wording
from eda_helper.refusals import Refused
from eda_helper.study import Study
from eda_helper.workflows import WORKFLOWS

STUDY = "late-orders"
CONTEXT = Path(__file__).parents[2] / "CONTEXT.md"
# The one part of a notebook's code that isn't a public name: the first cell's line that lets
# Python find the Toolbox two folders up from the run's folder (the ticket's Comments).
PATH_LINES = [ast.dump(statement) for statement in
              ast.parse('import sys\nsys.path.insert(0, "../..")').body]
RESAMPLES = 20
# How a person answers a Proposal that warns: the change its warning asks for, else accept.
DAY_FIRST = {"type": "date", "format": "%d/%m/%Y"}
GIVEN_REASON = "Checked against how the order system writes it."


def run_name_of(workflow: str) -> str:
    """The folder's name of a first run of `workflow` named first-look."""
    return f"run-{workflow}-first-look-1"


def notebook_of(workflow: str) -> dict[str, object]:
    """The notebook of a first run of `workflow` in the Study `STUDY`, as Jupyter reads it."""
    return json.loads(notebooks.notebook_text(workflow, run_name_of(workflow), STUDY))


def written_notebook(run_folder: Path) -> dict[str, object]:
    """The notebook `new_run` wrote into `run_folder`, as Jupyter reads it."""
    return json.loads((run_folder / f"{run_folder.name}.ipynb").read_text(encoding="utf-8"))


def cell_texts(notebook: dict[str, object], kind: str) -> list[str]:
    """The text of each of the notebook's cells of `kind`, "code" or "markdown", in order."""
    return ["".join(cell["source"]) for cell in notebook["cells"] if cell["cell_type"] == kind]


def all_text(notebook: dict[str, object]) -> str:
    """Every cell's text, in order, a blank line between cells."""
    return "\n\n".join("".join(cell["source"]) for cell in notebook["cells"])


def statements_of(text: str) -> list[ast.stmt]:
    """A code cell's statements, but the line that lets Python find the Toolbox."""
    return [statement for statement in ast.parse(text).body
            if ast.dump(statement) not in PATH_LINES]


def calls_in(text: str) -> list[str]:
    """The name of each call a code cell makes, such as "go" for `run.go()`."""
    names = []
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            names.append(node.func.attr)
    return names


def cell_calling(notebook: dict[str, object], name: str) -> str:
    """The text of the one code cell that calls the public name `name`."""
    (text,) = [text for text in cell_texts(notebook, "code") if name in calls_in(text)]
    return text


def filled(value: object, answers: dict[str, object]) -> object:
    """A call's argument as the person fills it in: a placeholder that is the whole value
    becomes its answer, and one inside a string is written in."""
    if not isinstance(value, str):
        return value
    if value in answers:
        return answers[value]
    for placeholder, answer in answers.items():
        value = value.replace(placeholder, str(answer))
    return value


def call_made(call: ast.Call, names: dict[str, object], answers: dict[str, object]) -> object:
    """Make the public call `call` directly, its arguments filled in from `answers`."""
    owner = call.func.value.id
    function = copilot_eval.PUBLIC_CALLS[call.func.attr]
    arguments = [filled(ast.literal_eval(argument), answers) for argument in call.args]
    keywords = {keyword.arg: filled(ast.literal_eval(keyword.value), answers)
                for keyword in call.keywords}
    if names[owner] is eh:
        return function(*arguments, **keywords)
    return function(names[owner], *arguments, **keywords)


def run_cell(text: str, names: dict[str, object],
             answers: dict[str, object] | None = None) -> str:
    """Run a code cell's statements in order, each public call made directly, with `names`
    the notebook's names so far; return what it printed."""
    if answers is None:
        answers = {}
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        for statement in statements_of(text):
            if isinstance(statement, ast.Import):
                (alias,) = statement.names
                assert (alias.name, alias.asname) == ("eda_helper", "eh")
                names["eh"] = eh
            elif isinstance(statement, ast.Assign):
                (target,) = statement.targets
                names[target.id] = call_made(statement.value, names, answers)
            else:
                assert isinstance(statement, ast.Expr), ast.unparse(statement)
                call_made(statement.value, names, answers)
    return printed.getvalue()


# --- The file Jupyter opens -------------------------------------------------------------------


@pytest.mark.parametrize("workflow", list(WORKFLOWS))
def test_each_notebook_is_a_notebook_jupyter_opens(workflow: str) -> None:
    notebook = notebook_of(workflow)
    assert set(notebook) == {"cells", "metadata", "nbformat", "nbformat_minor"}
    assert (notebook["nbformat"], notebook["nbformat_minor"]) == (4, 4)
    assert notebook["metadata"]["kernelspec"]["name"] == "python3"
    assert notebook["metadata"]["language_info"]["name"] == "python"
    for cell in notebook["cells"]:
        assert cell["cell_type"] in ("markdown", "code")
        assert all(isinstance(line, str) for line in cell["source"])
        assert all(line.endswith("\n") for line in cell["source"][:-1])
        assert not cell["source"][-1].endswith("\n")
        if cell["cell_type"] == "code":
            assert set(cell) == {"cell_type", "execution_count", "metadata", "outputs",
                                 "source"}
            assert (cell["execution_count"], cell["outputs"]) == (None, [])
        else:
            assert set(cell) == {"cell_type", "metadata", "source"}


def test_new_run_writes_the_notebook_in_the_run_s_folder_and_says_where(
        tmp_path: Path) -> None:
    study = eh.new_study(tmp_path / STUDY)
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        study.new_run("explore", "first-look")
    run_folder = tmp_path / STUDY / "run-explore-first-look-1"
    notebook_path = run_folder / "run-explore-first-look-1.ipynb"
    assert sorted(path.name for path in run_folder.iterdir()) == [
        "dashboard-run-explore-first-look-1.html", "run-explore-first-look-1.ipynb", "run.json"]
    assert notebook_path.read_text(encoding="utf-8") == notebooks.notebook_text(
        "explore", "run-explore-first-look-1", STUDY)
    assert str(notebook_path) in printed.getvalue()
    assert "Workflow notebook" in printed.getvalue()
    assert "Workflow notebook" in Study.new_run.__doc__
    assert ".ipynb" in Study.new_run.__doc__


# --- Its code: the public names, and nothing to study first -----------------------------------


@pytest.mark.parametrize("workflow", list(WORKFLOWS))
def test_each_code_cell_calls_only_the_public_names(workflow: str) -> None:
    notebook = notebook_of(workflow)
    codes = cell_texts(notebook, "code")
    problems = []
    for text in codes:
        tree = ast.Module(body=statements_of(text), type_ignores=[])
        modules, functions, cell_problems = copilot_eval.toolbox_imports(tree)
        problems += cell_problems
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                name, call_problems = copilot_eval.public_name_called(node, {"eh"}, functions)
                problems += call_problems
                if name is not None:
                    problems += copilot_eval.signature_problems(name, node)
            assert not isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.Lambda))
    assert problems == []
    assert "from __future__" not in "".join(codes)
    # The path line is the first cell's alone.
    assert [statement for text in codes[1:] for statement in ast.parse(text).body
            if ast.dump(statement) in PATH_LINES] == []


@pytest.mark.parametrize("workflow", list(WORKFLOWS))
def test_each_notebook_calls_its_workflow_s_public_names_in_order(workflow: str) -> None:
    calls = [calls_in(text) for text in cell_texts(notebook_of(workflow), "code")]
    expected = [["insert", "open_study", "open_run"], ["go"], ["accept_all"], ["decide"]]
    if workflow == "prepare":
        expected.append(["to_csv"])
    assert calls == expected
    first = cell_texts(notebook_of(workflow), "code")[0]
    assert f'eh.open_study("../../{STUDY}")' in first
    assert f'study.open_run("{run_name_of(workflow)}")' in first
    assert first.splitlines()[-1] == f'# run.apply_edit("{notebooks.EDIT_FILE}")'


@pytest.mark.parametrize("workflow", list(WORKFLOWS))
def test_the_first_cell_opens_the_run_and_prints_how_far_it_got(
        workflow: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    study = eh.new_study(tmp_path / STUDY)
    with contextlib.redirect_stdout(io.StringIO()):
        study.new_run(workflow, "first-look")
    run_folder = tmp_path / STUDY / run_name_of(workflow)
    notebook = written_notebook(run_folder)
    monkeypatch.chdir(run_folder)
    names: dict[str, object] = {}
    printed = run_cell(cell_texts(notebook, "code")[0], names)
    steps = len(WORKFLOWS[workflow].steps)
    assert printed.startswith(f"Opened the run {run_folder.name}.\nNone of this run's "
                              f"{steps} steps is done yet.")
    assert names["run"]._folder.resolve() == run_folder.resolve()
    # The overview names the Study, not "..".
    assert f"Study overview: {STUDY}" in (tmp_path / STUDY / "overview.html").read_text(
        encoding="utf-8")


def step_text(notebook: dict[str, object], number: int) -> str:
    """The text cell of the notebook's own step `number`."""
    (text,) = [text for text in cell_texts(notebook, "markdown")
               if text.startswith(f"## Step {number}. ")]
    return text


def rules_quoting(text: str, printed: str) -> list[str]:
    """The if/then rules of `text` whose condition, the first words it quotes in backticks,
    `printed` holds."""
    rules = []
    for line in text.splitlines():
        quoted = re.search(r"`([^`]+)`", line)
        if line.startswith("- If ") and quoted is not None and quoted.group(1) in printed:
            rules.append(line)
    return rules


@pytest.mark.parametrize("workflow", list(WORKFLOWS))
def test_step_2_s_rules_say_what_applying_an_edit_again_and_an_empty_edit_print(
        workflow: str, tmp_path: Path) -> None:
    study = eh.new_study(tmp_path / STUDY)
    with contextlib.redirect_stdout(io.StringIO()):
        run = study.new_run(workflow, "first-look")
    run_folder = tmp_path / STUDY / run_name_of(workflow)
    current = run_file.read_run_file(run_folder / "run.json")
    unchanged = {"base_hash": run_file.hash_of(current), "run_file": current}
    (run_folder / "unchanged.json").write_text(json.dumps(unchanged), encoding="utf-8")
    proposed = json.loads(json.dumps(current))
    proposed["objective"]["question"] = "What goes with late orders?"
    edit = {"base_hash": run_file.hash_of(current), "run_file": proposed}
    (run_folder / notebooks.EDIT_FILE).write_text(json.dumps(edit), encoding="utf-8")
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        run.apply_edit(run_folder / "unchanged.json")
        run.apply_edit(run_folder / notebooks.EDIT_FILE)
    nothing_printed, applied_printed = printed.getvalue().split("\n", 1)
    assert "Applied." in applied_printed
    with pytest.raises(Refused) as again:
        run.apply_edit(run_folder / notebooks.EDIT_FILE)
    text = step_text(notebook_of(workflow), 2)
    # Applied a second time, the same edit is refused: its Run file has changed since. The
    # rule that says so tells it apart by the Run file already holding the edit.
    refused_rules = rules_quoting(text, str(again.value))
    (applied_again,) = [rule for rule in refused_rules if "applied already" in rule]
    assert "applied the edit before" in applied_again
    assert len(refused_rules) == 2
    # An edit that changes nothing was saved with no change in it: it isn't applied already.
    (nothing,) = rules_quoting(text, nothing_printed.replace("unchanged.json",
                                                             notebooks.EDIT_FILE))
    assert "applied already" not in nothing


# --- Its text: the instruction rules ----------------------------------------------------------


@pytest.mark.parametrize("workflow", list(WORKFLOWS))
def test_the_text_keeps_the_instruction_rules_shape(workflow: str) -> None:
    notebook = notebook_of(workflow)
    texts = cell_texts(notebook, "markdown")
    text = all_text(notebook)
    assert "Follow these steps in order, as written" in texts[0]
    assert "## The words it uses" in text
    steps = re.findall(r"^## Step (\d+)\. ", text, flags=re.MULTILINE)
    assert [int(number) for number in steps] == list(range(1, len(steps) + 1))
    for part in re.split(r"^(?=## )", text, flags=re.MULTILINE):
        if part.startswith("## Step "):
            assert "Goal:" in part and "Action:" in part and "Done when" in part, part
    assert len(re.findall(r"^- If ", text, flags=re.MULTILINE)) >= 6
    assert texts[-1].startswith("## Self-check\n")
    assert len(re.findall(r"^- ", texts[-1], flags=re.MULTILINE)) >= 4
    # The Workflow's steps, from its own definition, Decisions marked.
    for step in WORKFLOWS[workflow].steps:
        assert step.title in text
    assert text.count("◆") >= sum(step.decision for step in WORKFLOWS[workflow].steps)
    # More than one example of a Decision.
    assert text.count("run.decide(") >= 3


@pytest.mark.parametrize("workflow", ["explore", "describe"])
def test_the_notebook_lists_unusual_rows_and_drift_as_a_workflow_step(workflow: str) -> None:
    published = "\n".join(cell_texts(notebook_of(workflow), "markdown"))
    assert "Find unusual rows and measure drift" in published


def run_file_step_of(workflow: str) -> str:
    """The text of the notebook's step that says what to write in the Run file."""
    (step,) = [part for part in re.split(r"^(?=## )", all_text(notebook_of(workflow)),
                                         flags=re.MULTILINE)
               if part.startswith("## Step ") and "`objective.question`" in part]
    return step


def test_the_experiment_notebook_says_to_declare_a_hypothesis_its_run_needs() -> None:
    # An experiment's Objective declares at least one hypothesis, each naming a Target and a
    # term of the design, or the run stops at its effects step.
    step = run_file_step_of("experiment")
    assert "`objective.hypotheses`" in step
    (line,) = [line for line in step.splitlines() if "`objective.hypotheses`" in line]
    for key in run_file.HYPOTHESIS_KEYS:
        assert f'"{key}"' in line, key


def test_the_experiment_notebook_defines_a_factor_as_the_glossary_does() -> None:
    # A Factor is the glossary's word for a column the experiment set at random; the
    # experiment's notebook says it as that word, defined in its list of words.
    text = all_text(notebook_of("experiment"))
    assert "**Factor**:" in text
    words = text.split("## The words it uses", 1)[1].split("\n## ", 1)[0]
    (definition,) = [line for line in words.splitlines() if "**Factor**:" in line]
    assert "at random" in definition
    (line,) = [line for line in run_file_step_of("experiment").splitlines()
               if "`experiment.factors`" in line]
    assert "Factor" in line


def test_the_explore_notebook_says_the_target_gate_stops_no_search() -> None:
    (rounds,) = [line for line in run_file_step_of("explore").splitlines()
                 if "`suite.rounds`" in line]
    assert re.search(r"\banyway\b", rounds) and "skips the search" not in rounds, rounds


def test_the_forecast_notebook_names_its_optional_grouping_column() -> None:
    # One series for each level of an optional Grouping column, the top levels each on their
    # own and the rest together as "Other".
    step = run_file_step_of("forecast")
    (line,) = [line for line in step.splitlines() if "`forecast.group`" in line]
    assert "Grouping column" in line
    assert str(forecasting.TOP_LEVELS) in line
    assert '"Other"' in line
    assert "`null`" in line


def glossary_terms() -> list[str]:
    """Every term `CONTEXT.md` defines."""
    return re.findall(r"^\*\*(.+?)\*\*:$", CONTEXT.read_text(encoding="utf-8"),
                      flags=re.MULTILINE)


@pytest.mark.parametrize("workflow", list(WORKFLOWS))
def test_each_glossary_word_is_defined_where_it_is_first_used(workflow: str) -> None:
    # The title names the run by its folder, which holds its Workflow's name, such as
    # describe, a glossary word the list of words just below defines.
    _, text = all_text(notebook_of(workflow)).split("\n", 1)
    undefined = []
    for term in glossary_terms():
        first = re.search(rf"\b{re.escape(term)}s?\b", text)
        if first is not None and not text[:first.start()].endswith("**"):
            undefined.append(f"{term}: {text[max(0, first.start() - 60):first.end()]!r}")
    assert undefined == []


@pytest.mark.parametrize("workflow", list(WORKFLOWS))
def test_the_text_holds_no_banned_wording_and_no_local_path(workflow: str) -> None:
    text = all_text(notebook_of(workflow))
    assert wording.banned_phrases_in(text, is_effects=workflow == "effects",
                                     inside_conditional=False) == []
    assert local_paths.findings_in(notebooks.notebook_text(workflow, run_name_of(workflow),
                                                           STUDY), "notebook.ipynb") == []


# --- prepare, then explore, run from their notebooks to their Reports -------------------------


@dataclasses.dataclass
class Walked:
    """The example Study, its prepare and explore runs walked from their notebooks to their
    Reports: each run's folder and everything the notebooks' cells printed."""

    study_folder: Path
    prepare_folder: Path
    explore_folder: Path
    printed: list[str]


@contextlib.contextmanager
def fewer_resamples() -> Iterator[None]:
    """The suite's bootstraps at RESAMPLES resamples, while the block runs."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(intervals, "RESAMPLES", RESAMPLES)
        yield


def answers_to_open_warnings(run_folder: Path) -> list[dict[str, object]]:
    """The person's answer to each open Proposal that warns, as step 5 fills in its cell: the
    change a date's warning asks for, day first, or else accept, each with a reason."""
    content = run_file.read_run_file(run_folder / "run.json")
    answers = []
    for proposal in content["proposals"]:
        if proposal["warn"] and proposal["id"] not in content["decisions"]:
            answer: object = "accept"
            if "day first" in " ".join(proposal["warn"]):
                answer = DAY_FIRST
            answers.append({notebooks.PROPOSAL_ID: proposal["id"], notebooks.ANSWER: answer,
                            notebooks.REASON: GIVEN_REASON})
    return answers


def walk(run_folder: Path, *, apply_an_edit: bool) -> list[str]:
    """Run the run's notebook as its text says: step 2 (with the Dashboard's edit, where
    `apply_an_edit`), then step 3, and after each stop step 4, and step 5 for each Proposal
    left, until step 3 prints that the run is done. Return what each cell printed."""
    notebook = written_notebook(run_folder)
    first = cell_texts(notebook, "code")[0]
    if apply_an_edit:
        first = first.replace("# run.apply_edit(", "run.apply_edit(")
    names: dict[str, object] = {}
    printed = []
    with pytest.MonkeyPatch.context() as patch:
        patch.chdir(run_folder)
        printed.append(run_cell(first, names))
        for _ in range(10):
            printed.append(run_cell(cell_calling(notebook, "go"), names))
            if notebooks.RUN_IS_DONE in printed[-1]:
                return printed
            assert notebooks.RUN_WAITS in printed[-1]
            printed.append(run_cell(cell_calling(notebook, "accept_all"), names))
            for answers in answers_to_open_warnings(run_folder):
                printed.append(run_cell(cell_calling(notebook, "decide"), names, answers))
    raise AssertionError("The run never finished:\n" + "\n".join(printed))


def save_a_dashboard_edit(run_folder: Path) -> None:
    """Save `run.edit.json` in the run's folder, as the Dashboard does once the person has
    named the Raw data and the date column, and the person has moved it there."""
    current = run_file.read_run_file(run_folder / "run.json")
    proposed = json.loads(json.dumps(current))
    proposed["inputs"]["raw_data_sources"] = ["orders.zip"]
    proposed["split"]["date_column"] = "order_date"
    edit = {"base_hash": run_file.hash_of(current), "run_file": proposed}
    (run_folder / notebooks.EDIT_FILE).write_text(json.dumps(edit, indent=2),
                                                  encoding="utf-8")


def write_the_explore_run_file(run_folder: Path, clean_dataset: str) -> None:
    """Write the explore run's Objective and Clean dataset in its Run file, as a text editor
    would."""
    content = run_file.read_run_file(run_folder / "run.json")
    content["objective"]["question"] = "What goes with late orders?"
    content["objective"]["targets"] = [
        {"target": "late", "predictors": ["site", "items", "distance_km"], "notes": ""}]
    content["inputs"]["clean_datasets"] = [clean_dataset]
    run_file.write_run_file(content, run_folder / "run.json")


@pytest.fixture(scope="module")
def walked(tmp_path_factory: pytest.TempPathFactory) -> Walked:
    study_folder = tmp_path_factory.mktemp("example") / STUDY
    printed = []
    with contextlib.redirect_stdout(io.StringIO()):
        study = eh.example_study(study_folder)
        study.new_run("prepare", "first-look")
    prepare_folder = study_folder / "run-prepare-first-look-1"
    save_a_dashboard_edit(prepare_folder)
    printed += walk(prepare_folder, apply_an_edit=True)
    (clean_folder,) = study_folder.glob("clean-*")
    notebook = written_notebook(prepare_folder)
    with pytest.MonkeyPatch.context() as patch:
        patch.chdir(prepare_folder)
        names = {"eh": eh}
        printed.append(run_cell(cell_calling(notebook, "to_csv"), names,
                                {notebooks.CLEAN_DATASET: clean_folder.name}))
    with contextlib.redirect_stdout(io.StringIO()):
        eh.open_study(study_folder).new_run("explore", "first-look")
    explore_folder = study_folder / "run-explore-first-look-1"
    write_the_explore_run_file(explore_folder, clean_folder.name)
    with fewer_resamples():
        printed += walk(explore_folder, apply_an_edit=False)
    return Walked(study_folder=study_folder, prepare_folder=prepare_folder,
                  explore_folder=explore_folder, printed=printed)


def check_report(folder: Path, printed: list[str]) -> None:
    """The overview named at completion presents findings before links to Topics."""
    entry = report_checks.report_path(folder)
    assert any(notebooks.RUN_IS_DONE in output and entry.name in output for output in printed)
    written = entry.read_text(encoding="utf-8")
    opening, topics = written.split('<section id="topics">')
    if folder.name == run_name_of("prepare"):
        assert "exported the Clean dataset" in opening
    elif folder.name == run_name_of("experiment"):
        assert "result for " in opening
    else:
        assert '<section id="findings">' in opening
    assert '<a href="' in topics.split("</section>")[0]


def test_prepare_s_notebook_applies_the_edit_and_runs_to_its_report(walked: Walked) -> None:
    assert "Applied." in walked.printed[0]
    check_report(walked.prepare_folder, walked.printed)
    text = all_text(notebook_of("prepare"))
    assert "open the `overview.html`" in text
    assert "report.html" not in text.replace("historical `report.html`", "")
    (clean_folder,) = walked.study_folder.glob("clean-*")
    assert (walked.prepare_folder / f"{clean_folder.name}.csv").is_file()


def test_explore_s_notebook_runs_on_prepare_s_clean_dataset_to_its_report(
        walked: Walked) -> None:
    check_report(walked.explore_folder, walked.printed)


def test_what_the_text_quotes_is_what_the_toolbox_printed(walked: Walked) -> None:
    printed = "\n".join(walked.printed)
    for phrase in notebooks.QUOTED_PRINTS:
        assert phrase in printed, phrase
    text = all_text(notebook_of("prepare"))
    for phrase in notebooks.QUOTED_PRINTS:
        assert f"`{phrase}" in text, phrase


def test_what_the_text_quotes_and_no_walk_prints_is_in_the_toolbox_s_text() -> None:
    toolbox = "\n".join(path.read_text(encoding="utf-8")
                        for path in Path(eh.__file__).parent.rglob("*.py"))
    text = "\n".join(all_text(notebook_of(workflow)) for workflow in WORKFLOWS)
    for phrase in notebooks.OTHER_QUOTED:
        assert phrase in toolbox, phrase
        assert phrase in text, phrase


def test_the_self_check_holds_on_a_run_that_leaves_a_proposal_open(walked: Walked) -> None:
    # A step not marked ◆ may leave a Proposal open: the run goes on without it, and the
    # Report lists it as still open. (Explore leaves none open once its models
    # step is marked ◆, ticket 59's Q8; the walk then holds the self-check trivially.)
    content = run_file.read_run_file(walked.explore_folder / "run.json")
    left_open = [proposal["id"] for proposal in content["proposals"]
                 if proposal["id"] not in content["decisions"]]
    written = html.unescape(report_checks.published_text(walked.explore_folder))
    for proposal_id in left_open:
        assert proposal_id in written, proposal_id
    for workflow in WORKFLOWS:
        self_check = cell_texts(notebook_of(workflow), "markdown")[-1]
        (decisions_line,) = [line for line in self_check.splitlines() if "`decisions`" in line]
        assert "still open" in decisions_line, workflow
        assert "step not marked ◆" in decisions_line, workflow


def test_the_written_notebooks_hold_no_local_path(walked: Walked) -> None:
    for folder in (walked.prepare_folder, walked.explore_folder):
        text = (folder / f"{folder.name}.ipynb").read_text(encoding="utf-8")
        assert local_paths.findings_in(text, "notebook.ipynb") == []
        assert str(walked.study_folder.parent) not in text


# --- experiment and forecast, run from their notebooks on the example Study -------------------


# What a person writes in each new Workflow's Run file for the example Study's Clean dataset,
# section by section, as the notebook's step that says what to write asks.
RUN_FILES_WRITTEN: dict[str, dict[str, dict[str, object]]] = {
    "experiment": {
        "objective": {
            "question": "Does the order value differ by site?",
            "targets": [{"target": "order_value", "predictors": ["site"], "notes": ""}],
            "hypotheses": [{"target": "order_value", "predictors": ["site"],
                            "claim": "The order value differs by site.",
                            "direction": "two-sided", "notes": ""}]},
        "experiment": {"factors": ["site"]},
    },
    "forecast": {
        "objective": {"question": "What will each site's orders be worth in the weeks ahead?"},
        "forecast": {"date": "order_date",
                     "measures": [{"measure": "order_value", "how": "sum"}],
                     "group": "site", "horizon": 13},
    },
}


def write_the_run_file(run_folder: Path, clean_dataset: str,
                       sections: dict[str, dict[str, object]]) -> None:
    """Write the run's Clean dataset and each of `sections`' keys in its Run file, as a text
    editor would."""
    content = run_file.read_run_file(run_folder / "run.json")
    content["inputs"]["clean_datasets"] = [clean_dataset]
    for section, keys in sections.items():
        content[section].update(keys)
    run_file.write_run_file(content, run_folder / "run.json")


@pytest.fixture(scope="module")
def walked_new_workflows(walked: Walked) -> dict[str, list[str]]:
    """Each new Workflow's run of the example Study's Clean dataset, run from its notebook to
    its Report: what each cell printed, by Workflow."""
    (clean_folder,) = walked.study_folder.glob("clean-*")
    printed = {}
    for workflow, sections in RUN_FILES_WRITTEN.items():
        with contextlib.redirect_stdout(io.StringIO()):
            eh.open_study(walked.study_folder).new_run(workflow, "first-look")
        run_folder = walked.study_folder / run_name_of(workflow)
        write_the_run_file(run_folder, clean_folder.name, sections)
        printed[workflow] = walk(run_folder, apply_an_edit=False)
    return printed


@pytest.mark.parametrize("workflow", list(RUN_FILES_WRITTEN))
def test_each_new_workflow_s_notebook_runs_top_to_bottom_on_the_example_study(
        walked: Walked, walked_new_workflows: dict[str, list[str]], workflow: str) -> None:
    run_folder = walked.study_folder / run_name_of(workflow)
    check_report(run_folder, walked_new_workflows[workflow])
    text = (run_folder / f"{run_folder.name}.ipynb").read_text(encoding="utf-8")
    assert local_paths.findings_in(text, "notebook.ipynb") == []
    # Every key the person wrote is one the notebook's step names.
    step = run_file_step_of(workflow)
    for section, keys in RUN_FILES_WRITTEN[workflow].items():
        for key in keys:
            assert f"`{section}.{key}`" in step, f"{section}.{key}"
