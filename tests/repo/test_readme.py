"""The README `main` ships, written from its template `docs/main-readme.md` (build ticket 52;
v1-30 Q124, v1-05): a tutorial over the example Study, `eh.example_study`.

The tutorial is run here as a person follows it, on a temporary work folder: each ```python
block in order, in the notebook its first line names (`# In first-steps.ipynb`, the person's
own notebook in the work folder, or `# In run-....ipynb`, a run's Workflow notebook, in its
run's folder), and each ```json block written into the Run file of the run started last, as a
text editor would, or saved as the Dashboard's `run.edit.json` when the next block applies an
edit. A `run.go()` block whose first line says "again at each stop" is run as its text says:
step 4's cell, `run.accept_all()`, and `run.go()` again, at each stop, until the run is done.

The offline policy refuses `exec`, so a block's statements are read with `ast` and each public
call made directly through the Copilot evaluation's table of the eleven
(`copilot_eval.PUBLIC_CALLS`), its arguments read with `ast.literal_eval`. The suite's
bootstraps draw `RESAMPLES` resamples here rather than 2,000, so the walk takes minutes.

The other tests hold the README to the committed code (every call a public name its signature
takes, every file name one the walk or the download holds, every Run file key one the Run file
has, every quoted print one the walk printed) and to `docs/agents/instruction-rules.md`.
"""

from __future__ import annotations

import ast
import contextlib
import csv
import dataclasses
import html
import io
import json
import re
from pathlib import Path

import numpy
import pandas
import pytest
import scipy
import sklearn
import statsmodels

import copilot_eval
import eda_helper as eh
import export_main
import local_paths
from eda_helper import intervals, run_file, wording
from eda_helper import leads as leads_module
from eda_helper.refusals import Refused

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / export_main.README_TEMPLATE
CONTEXT = ROOT / "CONTEXT.md"
RESAMPLES = 20
# The person's own notebook, which sits in the work folder beside `eda_helper/`.
OWN_NOTEBOOK = "first-steps.ipynb"
# The first line of every Python block: the notebook it runs in.
NOTEBOOK_LINE = re.compile(r"# In (\S+\.ipynb)")
# A go block run again after step 4's cell at each stop, until the run is done.
AT_EACH_STOP = "again at each stop"
RUN_WAITS = "the run waits here for your Decision"
RUN_IS_DONE = "The run is done"
LEFT_FOR_YOU = "Left for you"
# More stops than any run of the tutorial makes: a run still waiting after these never ends.
MOST_STOPS = 8
STARTED = re.compile(r"Started the run (\S+)\. ")
BLOCK = re.compile(r"^```(\w*)\n(.*?)^```", re.DOTALL | re.MULTILINE)
INLINE_CODE = re.compile(r"`([^`\n]+)`")
# The libraries the setup's check prints, by the names a notebook imports them as.
LIBRARIES = {"numpy": numpy, "pandas": pandas, "scipy": scipy, "sklearn": sklearn,
             "statsmodels": statsmodels}
# The two lines of a Workflow notebook's first cell that aren't public names (build 48).
PATH_LINES = [ast.dump(statement) for statement in
              ast.parse('import sys\nsys.path.insert(0, "../..")').body]
# What the README quotes the Toolbox printing, each seen printed in the walk.
QUOTED_PRINTS = [
    "Started the run run-prepare-orders-1",
    "Opened the run run-prepare-orders-1.",
    "Step 3 of 8: Propose each column's type",
    RUN_WAITS,
    "Proposals accepted in bulk: 14",
    LEFT_FOR_YOU,
    "Decided type:billing_date: change.",
    "Step 7 of 8",
    "Skipped, since each carries a warning or a refusal, and left open for your Decision: "
    "1 Proposal.",
    "Decided split: accept.",
    "Wrote the Clean dataset clean-orders-1",
    RUN_IS_DONE,
    "Applied.",
    "Step 1 of 9: Propose the Run plan",
    "Step 6 of 9: Measure how much the Predictors overlap",
    "Step 7 of 9: Fit the models",
    "Every check passed.",
    "No Proposal waits for a Decision now",
]
# The headings of each Report the README names, by run.
REPORT_HEADINGS = {
    "run-prepare-orders-1": ["Summary", "The Raw data", "Each column", "The Types form",
                             "The transforms", "The Split", "Test ledger"],
    "run-explore-order-value-1": ["Summary", "The Run plan", "Predictors ranked by effect size",
                                  "Collinearity and pruning", "Models", "Segments", "Leads",
                                  "The Confirmation part", "Test ledger"],
}
# What the download holds, beside the README, each named in its list.
SHIPPED = ["eda_helper/", "eda_helper/guide.html", "copilot/", "copilot/00-start-here.md",
           "CHANGES.md", "LICENSE", "requirements.txt"]
SHIPPED_FOLDERS = ("eda_helper/", "copilot/")
# The model Proposals explore's step 6 makes and waits for, which the README's step 19
# accepts at that stop and its step 21 reads (0.2 ticket 19, Q8).
MODELS_ACCEPTED = ["model:order_value:gamma_regression", "model:order_value:log_ols",
                   "model:order_value:robust_regression", "model:order_value:elastic_net",
                   "model:order_value:random_forest"]
# File names the brief sections give as examples, which the walk doesn't make.
EXAMPLES_NOT_WALKED = ["clean-staffing-1", "causal-graph-1.json", "run-periods-busy-weeks-1"]
# Why every Lead of the example is partial, as the README's step 20 says it: two years of data,
# and a Lead's persistence is tested only from three (`leads.YEARS_TO_TEST_PERSISTENCE`).
EVERY_LEAD_PARTIAL = ("With two years of data, as here, every Lead is marked Partial: whether "
                      "a Lead's extra miss persists into later data is tested only with three "
                      "years or more.")
# What the periods paragraph says of the Period set a periods run may not write.
PERIOD_SET_ONLY_WHEN_KEPT = ("writes a **Period set**, the Derived set holding its Period "
                             "column, only when it keeps a Period, which the example may not")


def readme_text() -> str:
    return TEMPLATE.read_text(encoding="utf-8")


def blocks_of(text: str) -> list[tuple[str, str]]:
    """Each fenced block of the README, as its language and its text, in order."""
    return BLOCK.findall(text)


def python_blocks(text: str) -> list[str]:
    return [code for language, code in blocks_of(text) if language == "python"]


def notebook_of(code: str) -> str:
    """The notebook a Python block runs in, from its first line."""
    match = NOTEBOOK_LINE.match(code)
    assert match is not None, f"A Python block doesn't start by naming its notebook:\n{code}"
    return match.group(1)


def calls_in(code: str) -> list[str]:
    """The name of each call a block makes, in order, such as "go" for `run.go()`."""
    names = []
    for node in ast.walk(ast.parse(code)):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            names.append(node.func.attr)
    return names


# --- Running the tutorial ---------------------------------------------------------------------


@dataclasses.dataclass
class Notebook:
    """One notebook of the walk: the folder it runs in and its names so far."""

    folder: Path
    names: dict[str, object]


@dataclasses.dataclass
class Walked:
    """The work folder the tutorial was followed in, and what each block printed."""

    work: Path
    printed: list[str]


def library_version_printed(call: ast.Call) -> str:
    """The text of the setup's `print("numpy", numpy.__version__)`."""
    parts = []
    for argument in call.args:
        if isinstance(argument, ast.Attribute):
            assert isinstance(argument.value, ast.Name), ast.unparse(argument)
            parts.append(str(getattr(LIBRARIES[argument.value.id], argument.attr)))
        else:
            parts.append(str(ast.literal_eval(argument)))
    return " ".join(parts)


def call_made(call: ast.Call, notebook: Notebook) -> object:
    """Make the public call `call` directly, as the notebook would."""
    assert isinstance(call.func, ast.Attribute), ast.unparse(call)
    owner = call.func.value
    assert isinstance(owner, ast.Name), ast.unparse(call)
    function = copilot_eval.PUBLIC_CALLS[call.func.attr]
    arguments = [ast.literal_eval(argument) for argument in call.args]
    keywords = {keyword.arg: ast.literal_eval(keyword.value) for keyword in call.keywords}
    if notebook.names[owner.id] is eh:
        return function(*arguments, **keywords)
    return function(notebook.names[owner.id], *arguments, **keywords)


def statement_run(statement: ast.stmt, notebook: Notebook, work: Path) -> None:
    """Run one statement of a block, as Python would in the notebook's folder."""
    if isinstance(statement, ast.Import):
        for alias in statement.names:
            if alias.name == "eda_helper":
                assert alias.asname == "eh"
                notebook.names["eh"] = eh
            elif alias.name != "sys":
                notebook.names[alias.name] = LIBRARIES[alias.name]
    elif ast.dump(statement) in PATH_LINES:
        # The Workflow notebook's line finds the Toolbox two folders up: the work folder,
        # which holds eda_helper/ in the README's layout.
        assert (notebook.folder / "../..").resolve() == work.resolve()
    elif isinstance(statement, ast.Assign):
        (target,) = statement.targets
        assert isinstance(target, ast.Name) and isinstance(statement.value, ast.Call)
        notebook.names[target.id] = call_made(statement.value, notebook)
    else:
        assert isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call), (
            ast.unparse(statement))
        call = statement.value
        if isinstance(call.func, ast.Name) and call.func.id == "print":
            print(library_version_printed(call))
        else:
            call_made(call, notebook)


def block_run(code: str, notebook: Notebook, work: Path) -> str:
    """Run a block's statements in order in the notebook's folder; return what it printed."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed), pytest.MonkeyPatch.context() as patch:
        patch.chdir(notebook.folder)
        for statement in ast.parse(code).body:
            statement_run(statement, notebook, work)
    return printed.getvalue()


def go_until_done(code: str, notebook: Notebook, work: Path) -> list[str]:
    """Run a go block as its first line says: at each stop, step 4's cell, then the block
    again, until the run is done, or until step 4's cell leaves a Proposal under "Left for
    you", which the README's next block decides, as its step 11 does the Split. Return what
    each cell printed."""
    printed = [block_run(code, notebook, work)]
    for _ in range(MOST_STOPS):
        if RUN_IS_DONE in printed[-1]:
            return printed
        assert RUN_WAITS in printed[-1], printed[-1]
        printed.append(block_run("run.accept_all()", notebook, work))
        if LEFT_FOR_YOU in printed[-1]:
            return printed
        printed.append(block_run(code, notebook, work))
    raise AssertionError("The run never finished:\n" + "\n".join(printed))


def path_named(name: str, work: Path) -> Path:
    """The one file or folder named `name` anywhere in the work folder."""
    (path,) = work.rglob(name)
    return path


def notebook_folder(name: str, work: Path) -> Path:
    """The folder the notebook `name` runs in: the work folder for the person's own, the
    run's folder for a Workflow notebook."""
    if name == OWN_NOTEBOOK:
        return work
    return path_named(name, work).parent


def edit_is_applied_next(blocks: list[tuple[str, str]], number: int) -> bool:
    """Whether the next Python block after block `number` applies a Dashboard edit, so a JSON
    block there is saved as `run.edit.json` rather than written into `run.json`."""
    later = [code for language, code in blocks[number + 1:] if language == "python"]
    return bool(later) and "apply_edit" in calls_in(later[0])


def written_run_file(edit: dict[str, object], run_folder: Path, as_an_edit: bool) -> None:
    """Write a JSON block's sections into the run's Run file, as a text editor would, or save
    them as the Dashboard's `run.edit.json` in the run's folder."""
    current = run_file.read_run_file(run_folder / "run.json")
    proposed = json.loads(json.dumps(current))
    for section, value in edit.items():
        if isinstance(value, dict):
            proposed[section].update(value)
        else:
            proposed[section] = value
    if as_an_edit:
        text = json.dumps({"base_hash": run_file.hash_of(current), "run_file": proposed},
                          indent=2)
        (run_folder / "run.edit.json").write_text(text, encoding="utf-8")
    else:
        run_file.write_run_file(proposed, run_folder / "run.json")


def walk(text: str, work: Path) -> list[str]:
    """Follow the tutorial's blocks in order in `work`; return what each cell printed."""
    blocks = blocks_of(text)
    notebooks: dict[str, Notebook] = {}
    printed: list[str] = []
    started_run: Path | None = None
    for number, (language, code) in enumerate(blocks):
        if language == "text":
            # A drawing of the folders, nothing to run.
            continue
        if language == "json":
            assert started_run is not None, "A Run file is written before any run is started."
            as_an_edit = edit_is_applied_next(blocks, number)
            written_run_file(json.loads(code), started_run, as_an_edit)
            continue
        assert language == "python", f"A block that isn't Python, JSON or text:\n{code}"
        name = notebook_of(code)
        if name not in notebooks:
            notebooks[name] = Notebook(folder=notebook_folder(name, work), names={})
        if AT_EACH_STOP in code.splitlines()[0]:
            printed += go_until_done(code, notebooks[name], work)
        else:
            printed.append(block_run(code, notebooks[name], work))
        for match in STARTED.finditer(printed[-1]):
            started_run = path_named(match.group(1), work)
    return printed


@pytest.fixture(scope="module")
def walked(tmp_path_factory: pytest.TempPathFactory) -> Walked:
    work = tmp_path_factory.mktemp("work")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(intervals, "RESAMPLES", RESAMPLES)
        printed = walk(readme_text(), work)
    return Walked(work=work, printed=printed)


def test_the_tutorial_s_blocks_run_in_order_on_the_example_study(walked: Walked) -> None:
    study = walked.work / "practice"
    for run in REPORT_HEADINGS:
        assert (study / run / "report.html").is_file(), run
    assert (study / "clean-orders-1" / "columns.json").is_file()
    assert (study / "run-prepare-orders-1" / "clean-orders-1.csv").is_file()
    # prepare and explore each end done.
    assert len([text for text in walked.printed if RUN_IS_DONE in text]) == 2
    assert (walked.work / "q3-review").is_dir()


def test_every_proposal_is_decided_the_models_the_readme_names_among_them(
        walked: Walked) -> None:
    explore = walked.work / "practice" / "run-explore-order-value-1"
    content = run_file.read_run_file(explore / "run.json")
    assert set(content["decisions"]) == {proposal["id"] for proposal in content["proposals"]}
    models = [proposal["id"] for proposal in content["proposals"]
              if proposal["id"].startswith("model:")]
    assert models == MODELS_ACCEPTED
    for proposal_id in models:
        assert content["decisions"][proposal_id]["answer"] == "accept"
        assert f"`{proposal_id}`" in readme_text()
    prepare = run_file.read_run_file(walked.work / "practice" / "run-prepare-orders-1"
                                     / "run.json")
    assert set(prepare["decisions"]) == {proposal["id"] for proposal in prepare["proposals"]}
    # The Split, which misses its balance rule, was decided with the README's reason.
    assert prepare["decisions"]["split"]["reason"] in readme_text()
    # The Confirmation part was opened once, as the README's step 21 says.
    openings = (explore / "packet" / "table" / "confirmation-openings.csv").read_text(
        encoding="utf-8")
    assert len(openings.strip().splitlines()) == 2


def test_the_pruning_the_readme_describes_is_the_one_proposed(walked: Walked) -> None:
    content = run_file.read_run_file(walked.work / "practice" / "run-explore-order-value-1"
                                     / "run.json")
    (pruning,) = [proposal for proposal in content["proposals"]
                  if proposal["id"].startswith("prune:order_value:")]
    assert pruning["change"] == {"drop": ["distance_km", "fuel_cost"],
                                 "keep": ["travel_minutes"]}


def test_the_lead_the_tutorial_points_to_is_in_the_report(walked: Walked) -> None:
    leads = (walked.work / "practice" / "run-explore-order-value-1" / "packet" / "table"
             / "leads-order_value.csv").read_text(encoding="utf-8")
    assert "harbour" in leads
    assert "harbour" in readme_text()


def test_every_lead_is_partial_as_the_readme_says_since_two_years_are_too_few(
        walked: Walked) -> None:
    path = (walked.work / "practice" / "run-explore-order-value-1" / "packet" / "table"
            / "leads-order_value.csv")
    with path.open(encoding="utf-8", newline="") as file:
        leads = list(csv.DictReader(file))
    assert leads
    for lead in leads:
        assert lead["sentence"].startswith("Partial Lead"), lead["segment"]
        assert "persistence_not_testable" in lead["not_passed"], lead["segment"]
    assert leads_module.YEARS_TO_TEST_PERSISTENCE == 3
    assert EVERY_LEAD_PARTIAL in re.sub(r"\s+", " ", readme_text())


def test_the_periods_paragraph_says_a_period_set_is_written_only_when_a_period_is_kept(
        ) -> None:
    periods = re.sub(r"\s+", " ", readme_text()).split("- **periods** ")[1].split("- **")[0]
    assert PERIOD_SET_ONLY_WHEN_KEPT in periods


def step_of(text: str, number: int) -> str:
    """The README's step `number`, from its heading to the next heading."""
    (step,) = [step for step in steps_of(text) if step.startswith(f"### Step {number}. ")]
    return step


def rules_quoting(text: str, printed: str) -> list[str]:
    """The if/then rules of `text` whose condition, the first words it quotes in backticks,
    `printed` holds."""
    rules = []
    # A rule wrapped onto lines indented by two is read as one line.
    for line in text.replace("\n  ", " ").splitlines():
        quoted = re.search(r"`([^`]+)`", line)
        if line.startswith("- If ") and quoted is not None and quoted.group(1) in printed:
            rules.append(line)
    return rules


def test_step_16_s_rules_say_what_applying_the_edit_again_and_an_empty_edit_print(
        tmp_path: Path) -> None:
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        run = eh.new_study(tmp_path / "practice").new_run("explore", "order-value")
    run_folder = tmp_path / "practice" / "run-explore-order-value-1"
    current = run_file.read_run_file(run_folder / "run.json")
    unchanged = {"base_hash": run_file.hash_of(current), "run_file": current}
    (run_folder / "run.edit.json").write_text(json.dumps(unchanged), encoding="utf-8")
    with contextlib.redirect_stdout(printed):
        run.apply_edit(run_folder / "run.edit.json")
    nothing_printed = printed.getvalue().splitlines()[-1]
    written_run_file({"objective": {"question": "What goes with order value?"}}, run_folder,
                     as_an_edit=True)
    with contextlib.redirect_stdout(printed):
        run.apply_edit(run_folder / "run.edit.json")
    assert "Applied." in printed.getvalue()
    with pytest.raises(Refused) as again:
        run.apply_edit(run_folder / "run.edit.json")
    step = step_of(readme_text(), 16)
    refused_rules = rules_quoting(step, str(again.value))
    assert len(refused_rules) == 2
    (applied_again,) = [rule for rule in refused_rules if "applied already" in rule]
    assert "applied the edit before" in applied_again
    (nothing,) = rules_quoting(step, nothing_printed)
    assert "applied already" not in nothing


def test_what_the_readme_quotes_the_toolbox_printed(walked: Walked) -> None:
    printed = "\n".join(walked.printed)
    text = readme_text()
    for phrase in QUOTED_PRINTS:
        assert phrase in printed, phrase
        assert f"`{phrase}" in text, phrase


def test_the_report_headings_the_readme_names_are_in_each_report(walked: Walked) -> None:
    text = readme_text()
    for run, headings in REPORT_HEADINGS.items():
        report = html.unescape((walked.work / "practice" / run / "report.html")
                               .read_text(encoding="utf-8"))
        for heading in headings:
            assert f">{heading}<" in report, (run, heading)
            assert f'"{heading}"' in text, heading


def test_every_file_name_is_one_the_walk_or_the_download_holds(walked: Walked) -> None:
    made = [path.relative_to(walked.work).as_posix() for path in walked.work.rglob("*")]
    missing = []
    for name in file_names_in(readme_text()):
        if name in (OWN_NOTEBOOK, *EXAMPLES_NOT_WALKED):
            continue
        if name.startswith(SHIPPED_FOLDERS) or name in SHIPPED:
            if not (ROOT / name).exists():
                missing.append(name)
            continue
        wanted = name.rstrip("/")
        if not any(path == wanted or path.endswith(f"/{wanted}") for path in made):
            missing.append(name)
    assert missing == []
    for name in SHIPPED:
        assert (ROOT / name).exists(), name


def file_names_in(text: str) -> list[str]:
    """Every file or folder name the README writes in backticks, such as `run.json` or
    `practice/raw/`, leaving out placeholders such as `<work folder>`."""
    names = []
    for span in INLINE_CODE.findall(text):
        is_a_path = re.fullmatch(r"\w[\w.-]*(/[\w.-]+)*/?", span) is not None
        has_a_suffix = re.search(r"\.(json|ipynb|html|csv|zip|py|md|txt)$", span) is not None
        if is_a_path and (span.endswith("/") or has_a_suffix or span in ("LICENSE",)):
            names.append(span)
    return names


# --- The README holds to the committed code ---------------------------------------------------


def problems_in_code(code: str) -> list[str]:
    """What is wrong with a block or an inline call: none when every call is a public name
    with arguments its signature takes. The setup's library check and the Workflow notebook's
    path line are the two parts that aren't public names, and are left out here."""
    statements = []
    for statement in ast.parse(code).body:
        is_library_import = isinstance(statement, ast.Import) and all(
            alias.name in LIBRARIES for alias in statement.names)
        is_print = (isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call)
                    and isinstance(statement.value.func, ast.Name)
                    and statement.value.func.id == "print")
        if not (is_library_import or is_print or ast.dump(statement) in PATH_LINES):
            statements.append(statement)
    tree = ast.Module(body=statements, type_ignores=[])
    modules, functions, problems = copilot_eval.toolbox_imports(tree)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name, call_problems = copilot_eval.public_name_called(node, modules | {"eh"},
                                                                  functions)
            problems += call_problems
            if name is not None:
                problems += copilot_eval.signature_problems(name, node)
        if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.Lambda)):
            problems.append(f"defines {ast.unparse(node)[:40]}")
    return problems


def test_every_block_and_inline_call_names_only_public_names() -> None:
    text = readme_text()
    problems = []
    for code in python_blocks(text):
        problems += problems_in_code(code)
    inline_calls = [span for span in INLINE_CODE.findall(text)
                    if re.fullmatch(r"(\w+ = )?[\w.]+\(.*\)", span) is not None]
    for span in inline_calls:
        problems += [f"{span}: {problem}" for problem in problems_in_code(span)]
    assert problems == []
    assert len(inline_calls) >= 5
    assert "from __future__" not in text


def test_each_workflow_notebook_block_is_one_of_its_notebook_s_cells(walked: Walked) -> None:
    for code in python_blocks(readme_text()):
        name = notebook_of(code)
        if name == OWN_NOTEBOOK:
            continue
        notebook = json.loads(path_named(name, walked.work).read_text(encoding="utf-8"))
        cells = ["".join(cell["source"]) for cell in notebook["cells"]
                 if cell["cell_type"] == "code"]
        # Step 2's cell as written, and with the `# ` deleted before its apply_edit.
        edited = cells[0].replace("# run.apply_edit(", "run.apply_edit(")
        called = calls_in(code)
        assert called in [calls_in(cell) for cell in [*cells, edited]], (name, called)
        if "insert" in called:
            shown = code_lines(code.split("\n", 1)[1])
            assert shown in [code_lines(cells[0]), code_lines(edited)]


def code_lines(text: str) -> list[str]:
    """A cell's lines but its comments, blank lines kept."""
    return [line for line in text.splitlines() if not line.startswith("#")]


def test_every_run_file_key_is_one_the_run_file_holds() -> None:
    text = readme_text()
    names = re.findall(r"`([a-z_]+)\.([a-z_]+)`", text)
    sections = [section for section, _ in names if section in run_file.SECTION_KEYS]
    assert len(sections) >= 6
    for section, key in names:
        if section in run_file.SECTION_KEYS:
            assert key in run_file.SECTION_KEYS[section], f"{section}.{key}"
    for language, code in blocks_of(text):
        if language == "json":
            for section, value in json.loads(code).items():
                assert section in run_file.SECTIONS, section
                if isinstance(value, dict):
                    assert set(value) <= set(run_file.SECTION_KEYS[section]), section


# --- The README keeps the instruction rules ---------------------------------------------------


def steps_of(text: str) -> list[str]:
    """Each step's text, from its `### Step N.` heading to the next heading."""
    return re.findall(r"^### Step \d+\. .*?(?=^#{2,3} |\Z)", text,
                      flags=re.MULTILINE | re.DOTALL)


def test_the_text_keeps_the_instruction_rules_shape() -> None:
    text = readme_text()
    assert "Follow the steps in order, as written" in text
    numbers = re.findall(r"^### Step (\d+)\. ", text, flags=re.MULTILINE)
    assert [int(number) for number in numbers] == list(range(1, len(numbers) + 1))
    assert len(numbers) >= 15
    for step in steps_of(text):
        for part in ("Goal:", "Action:", "You get:", "Done when"):
            assert part in step, (part, step[:80])
    assert len(re.findall(r"^\s*- If ", text, flags=re.MULTILINE)) >= 15
    self_check = text.split("\n## Self-check\n")[1]
    assert "\n## " not in self_check
    assert len(re.findall(r"^- ", self_check, flags=re.MULTILINE)) >= 6
    # More than one example of a Decision, and of a Run file.
    assert text.count("run.decide(") >= 4
    assert len([language for language, _ in blocks_of(text) if language == "json"]) >= 2


def glossary_terms() -> list[str]:
    """Every term `CONTEXT.md` defines."""
    return re.findall(r"^\*\*(.+?)\*\*:$", CONTEXT.read_text(encoding="utf-8"),
                      flags=re.MULTILINE)


def test_each_glossary_word_is_defined_where_it_is_first_used() -> None:
    # Line ends read as spaces, so a term wrapped over two lines is still found.
    text = re.sub(r"\s+", " ", readme_text())
    undefined = []
    for term in glossary_terms():
        first = re.search(rf"\b{re.escape(term)}s?\b", text)
        if first is not None and not text[:first.start()].endswith("**"):
            undefined.append(f"{term}: {text[max(0, first.start() - 60):first.end()]!r}")
    assert undefined == []


def test_the_text_holds_no_banned_wording_and_no_local_path() -> None:
    text = readme_text()
    assert wording.banned_phrases_in(text, is_effects=False, inside_conditional=False) == []
    assert local_paths.findings_in(text, export_main.README_TEMPLATE) == []


def test_what_main_ships_is_named_in_one_list() -> None:
    text = readme_text()
    holds = text.split("## What this download holds\n")[1].split("\n## ")[0]
    for name in ("eda_helper/", "eda_helper/guide.html", "copilot/", "CHANGES.md", "LICENSE",
                 "requirements.txt"):
        assert f"`{name}`" in holds, name
    assert "MIT No Attribution" in holds
    assert text.count("## What this download holds") == 1
    assert text.count(export_main.VERSION_MARKER) == 1
