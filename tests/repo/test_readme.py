"""The README `main` ships, written from its template `docs/main-readme.md` (build ticket 52;
v1-30 Q124, v1-05): a tutorial over the example Study, `eh.example_study`.

The tutorial is followed block by block as a person follows it, in a work folder, by the full
prepare and explore walks themselves (`explore_walks.follow_tutorial`, build ticket 06):
the tests read those shared walks (`explore_walks.tutorial_walked`) and build none, so what
the README tells a person to run is the run the rest of the suite tests.

The tests hold the README to the committed code (every call a public name its signature
takes, every file name one the walk or the download holds, every Run file key one the Run file
has, every quoted print one the walk printed) and to `docs/agents/instruction-rules.md`.
"""

from __future__ import annotations

import ast
import contextlib
import csv
import html
import importlib.metadata
import io
import json
import re
import sys
from collections import Counter
from pathlib import Path

import pytest

import copilot_eval
import eda_helper as eh
import export_main
import local_paths
import run_tests
import test_registry
from eda_helper import report_history, run_file, wording
from eda_helper.report_statements import NO_LONGER_MADE
from eda_helper import leads as leads_module
from eda_helper.refusals import Refused

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests" / "toolbox"))

import explore_walks  # noqa: E402  (tests/toolbox, put on the path above)
from test_requirements import FLOOR, is_installed, pins_of  # noqa: E402  (tests/repo)
from explore_walks import (blocks_of, calls_in, LEFT_FOR_YOU, LIBRARIES,  # noqa: E402
                           notebook_of, OWN_NOTEBOOK, PATH_LINES, path_named, python_blocks,
                           RUN_IS_DONE, RUN_WAITS, Tutorial, TUTORIAL, TUTORIAL_TARGETS,
                           tutorial_text, write_run_file)

CONTEXT = ROOT / "CONTEXT.md"
INLINE_CODE = re.compile(r"`([^`\n]+)`")
# What the README quotes the Toolbox printing, each seen printed in the walk.
QUOTED_PRINTS = [
    "Started the run run-prepare-orders-1",
    "Opened the run run-prepare-orders-1.",
    "None of this run's 8 steps is done yet",
    "Step 3 of 8: Propose each column's type",
    RUN_WAITS,
    "Proposals accepted in bulk: 14",
    LEFT_FOR_YOU,
    "Decided type:billing_date: change.",
    "done before, kept from its Checkpoint",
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
    "The checks of each column's role found no problem.",
    "No Proposal waits for a Decision now",
]
# What the README says explore's second stop makes, by the kind each Proposal's id starts with
# and its Target. They are a person's run, at the floor pins (requirements.txt) and the
# Toolbox's own `intervals.RESAMPLES`. The walk's few resamples (`explore_walks.RESAMPLES`) give
# other intervals, so it also makes MADE_AT_FEW_RESAMPLES, and prints FLOOR_COUNTS. All are held
# only at the floor, since newer libraries may make one or two more or fewer (user decision
# 2026-12-14; at the newest, the interaction screen passes one more Interaction feature).
README_COUNTS = {("feature", "order_value"): 8, ("interaction", "order_value"): 8,
                 ("model", "order_value"): 5, ("feature", "late"): 5,
                 ("interaction", "late"): 3, ("model", "late"): 0}
LATE_FOREST = "model:late:random_forest"
MADE_AT_FEW_RESAMPLES = ["feature:late:splines:distance_km_log", LATE_FOREST]
FLOOR_COUNTS = [f"Proposals accepted in bulk: "
                f"{sum(README_COUNTS.values()) + len(MADE_AT_FEW_RESAMPLES)}"]
# The headings of each Report the README names, by run.
REPORT_HEADINGS = {
    "run-prepare-orders-1": ["Topic index", "The Raw data", "Each column", "The Types form",
                             "The transforms", "The Split", "Test ledger"],
    "run-explore-order-value-1": [
        "Topic index", "The Run plan", "Predictors ranked by effect size",
        "Collinearity", "Features and pruning", "Candidate comparison",
        "Validation performance", "Model checks", "Segments", "Leads", "The Confirmation part",
    ],
}
# What the download holds, beside the README, each named in its list.
SHIPPED = ["eda_helper/", "eda_helper/guide.html", "copilot/", "copilot/00-start-here.md",
           "CHANGES.md", "LICENSE", "requirements.txt"]
SHIPPED_FOLDERS = ("eda_helper/", "copilot/")
# The model Proposals explore's step 7 makes and waits for, which the README's step 19 accepts
# at that stop and its step 21 reads (0.2 ticket 19, Q8). The walk makes LATE_FOREST too, which
# the README says a person may see.
MODELS_ACCEPTED = ["model:order_value:gamma_regression", "model:order_value:log_ols",
                   "model:order_value:robust_regression", "model:order_value:elastic_net",
                   "model:order_value:random_forest"]
# How the Report marks a Proposal its step no longer made, as the README's step 21 quotes it.
NO_LONGER_FOUND = "The step that made this Proposal ran again"
# How the README's step 20 tells late's Leads from order_value's at harbour.
SMALL_LATE_GAPS = ("There the miss is only a little larger than overall, while at `harbour` it "
                   "reaches several times the overall miss.")
# File names the brief sections give as examples, which the walk doesn't make.
EXAMPLES_NOT_WALKED = ["clean-staffing-1", "causal-graph-1.json", "run-periods-busy-weeks-1",
                       "packet/cleaning/", "new-orders.csv", "predictions.csv"]
# Why every shared-gap Lead of the example is partial, as the README's step 20 says it: two
# years of data, and a Lead's persistence is tested only from three
# (`leads.YEARS_TO_TEST_PERSISTENCE`). It quotes how the page opens each.
PARTIAL_LEAD_OPENS = "Lead that didn't pass every check"
EVERY_LEAD_PARTIAL = (f'opens "{PARTIAL_LEAD_OPENS}". With two years of data, as here, every '
                      "one of them does: whether a Lead's extra miss persists into later data "
                      "is tested only with three years or more.")
# What the periods paragraph says of the Period set a periods run may not write.
PERIOD_SET_ONLY_WHEN_KEPT = ("writes a **Period set**, the Derived set holding its Period "
                             "column, only when it keeps a Period, which the example may not")



@pytest.fixture(scope="module")
def walked(tmp_path_factory: pytest.TempPathFactory) -> Tutorial:
    return explore_walks.tutorial_walked(tmp_path_factory)


# The full walks the tutorial's blocks build (build ticket 06, T07), which this file reads.
TUTORIAL_WALKS = ("example-prepare", "example-explore")
THIS_FILE = "tests/repo/test_readme.py"


@pytest.mark.parametrize("walk_name", TUTORIAL_WALKS)
def test_the_full_walk_is_built_from_the_tutorial_so_an_edit_to_it_builds_it_again(
        walk_name: str) -> None:
    # The walk runs the README's blocks, so the README is among the sources its cached build
    # is keyed on, and a change to the tutorial walks it again.
    assert TUTORIAL.resolve() in test_registry.sources_of(walk_name)


def test_this_file_reads_the_shared_walks_and_builds_none() -> None:
    assert set(TUTORIAL_WALKS) <= run_tests.walks_read([THIS_FILE])[THIS_FILE]
    tree = ast.parse((ROOT / THIS_FILE).read_text(encoding="utf-8"))
    called = {node.func.attr if isinstance(node.func, ast.Attribute) else
              getattr(node.func, "id", "") for node in ast.walk(tree)
              if isinstance(node, ast.Call)}
    assert {"copied_build", "mktemp"} & called == set()


def test_the_tutorial_opens_each_runs_own_report_overview() -> None:
    text = tutorial_text()
    for run in REPORT_HEADINGS:
        assert f"`practice/{run}/overview.html`" in text
    assert "/report.html" not in text


def test_the_tutorial_distinguishes_saving_a_report_from_sharing_topics() -> None:
    text = " ".join(tutorial_text().split())
    assert "run.snapshot_report" in text
    assert "run.export_topics" in text
    assert "Data packet" in text
    assert "notes" in text
    assert re.search(r"(whole|entire) folder", text, re.IGNORECASE)


def test_the_tutorial_s_blocks_run_in_order_on_the_example_study(walked: Tutorial) -> None:
    study = walked.work / "practice"
    for run in REPORT_HEADINGS:
        assert (study / run / "overview.html").is_file(), run
    assert (study / "clean-orders-1" / "columns.json").is_file()
    assert (study / "run-prepare-orders-1" / "clean-orders-1.csv").is_file()
    # prepare and explore each end done.
    assert len([text for text in walked.printed if RUN_IS_DONE in text]) == 2
    assert (walked.work / "q3-review").is_dir()


def test_every_proposal_is_decided_the_models_the_readme_names_among_them(
        walked: Tutorial) -> None:
    explore = walked.work / "practice" / "run-explore-order-value-1"
    content = run_file.read_run_file(explore / "run.json")
    assert set(content["decisions"]) == {proposal["id"] for proposal in content["proposals"]}
    models = [proposal["id"] for proposal in content["proposals"]
              if proposal["id"].startswith("model:")]
    assert models == [*MODELS_ACCEPTED, LATE_FOREST]
    for proposal_id in models:
        assert content["decisions"][proposal_id]["answer"] == "accept"
        assert f"`{proposal_id}`" in tutorial_text()
    prepare = run_file.read_run_file(walked.work / "practice" / "run-prepare-orders-1"
                                     / "run.json")
    assert set(prepare["decisions"]) == {proposal["id"] for proposal in prepare["proposals"]}
    # The Split, which misses its balance rule, was decided with the README's reason.
    assert prepare["decisions"]["split"]["reason"] in tutorial_text()
    # The Confirmation part was opened once for each Target, as the README's step 21 says.
    with (explore / "packet" / "table" / "confirmation-openings.csv").open(
            encoding="utf-8", newline="") as file:
        openings = [row["piece"] for row in csv.DictReader(file)]
    assert openings == list(TUTORIAL_TARGETS)


def kind_and_target_of(proposal_id: str) -> tuple[str, str]:
    """A models step's Proposal's kind and Target, from its id: `model:late:random_forest`, or
    `interaction:late-<name>`."""
    kind, rest = proposal_id.split(":", 1)
    return kind, re.split("[:-]", rest)[0]


@pytest.mark.skipif(not is_installed(pins_of(FLOOR)), reason="the counts are the floor pins'")
def test_the_second_stop_makes_the_readme_s_counts_but_for_what_few_resamples_add(
        walked: Tutorial) -> None:
    content = run_file.read_run_file(walked.work / "practice" / "run-explore-order-value-1"
                                     / "run.json")
    made = [proposal["id"] for proposal in content["proposals"]
            if proposal["id"].split(":")[0] in ("feature", "interaction", "model")]
    assert set(MADE_AT_FEW_RESAMPLES) <= set(made)
    counted = Counter(kind_and_target_of(proposal_id) for proposal_id in made
                      if proposal_id not in MADE_AT_FEW_RESAMPLES)
    assert counted == Counter(README_COUNTS)


def test_the_readme_s_table_of_proposals_adds_up_to_the_count_it_quotes() -> None:
    step = step_of(tutorial_text(), 19)
    rows = re.findall(r"^  \| `(\w+):` \|.*\| (\d+) \| (\d+) \|$", step, flags=re.MULTILINE)
    said = {(kind, target): int(count) for kind, *counts in rows
            for target, count in zip(TUTORIAL_TARGETS, counts, strict=True)}
    assert said == README_COUNTS
    total = sum(README_COUNTS.values())
    assert f"`Proposals accepted in bulk: {total}`" in step
    assert f"with {total} Proposals" in step


def test_the_pruning_the_readme_describes_is_the_one_proposed(walked: Tutorial) -> None:
    content = run_file.read_run_file(walked.work / "practice" / "run-explore-order-value-1"
                                     / "run.json")
    (pruning,) = [proposal for proposal in content["proposals"]
                  if proposal["id"].startswith("prune:order_value:")]
    assert pruning["change"] == {"drop": ["distance_km", "fuel_cost"],
                                 "keep": ["travel_minutes"]}


def published_page_text(run: Path, key: str) -> str:
    """Read the named pages, including continuations, from the current publication."""
    folder = report_history.published_folder(run / "overview.html")
    return "\n".join(html.unescape(path.read_text(encoding="utf-8"))
                     for path in folder.glob(f"{key}*.html"))


def test_the_lead_the_tutorial_points_to_is_in_the_report(walked: Tutorial) -> None:
    tables = walked.work / "practice" / "run-explore-order-value-1" / "packet" / "table"

    def times_worse(target: str, place: str = "") -> list[float]:
        """How many times the overall miss each of the Target's Leads at `place` misses by."""
        with (tables / f"leads-{target}.csv").open(encoding="utf-8", newline="") as file:
            return [float(lead["error_here"]) / float(lead["error_overall"])
                    for lead in csv.DictReader(file) if place in lead["segment"]]

    at_harbour = times_worse("order_value", "harbour")
    assert len(at_harbour) >= 2 and max(at_harbour) > 3
    late = times_worse("late")
    assert late and all(1 < times < 1.25 for times in late)
    text = re.sub(r"\s+", " ", tutorial_text())
    assert SMALL_LATE_GAPS in text and "`packet/table/leads-late.csv`" in text


def test_the_model_late_s_rerun_no_longer_proposes_is_kept_with_its_evidence(
        walked: Tutorial) -> None:
    explore = walked.work / "practice" / "run-explore-order-value-1"
    content = run_file.read_run_file(explore / "run.json")
    (kept,) = [proposal for proposal in content["proposals"]
               if proposal["id"] == LATE_FOREST]
    assert kept["no_longer_made"] is True
    page_text = published_page_text(explore, "diagnostics")
    assert kept["evidence"] in page_text and NO_LONGER_MADE in page_text
    assert f"`{NO_LONGER_FOUND}`" in tutorial_text()
    assert NO_LONGER_MADE.startswith(NO_LONGER_FOUND)


def test_every_lead_is_partial_as_the_readme_says_since_two_years_are_too_few(
        walked: Tutorial) -> None:
    path = (walked.work / "practice" / "run-explore-order-value-1" / "packet" / "table"
            / "leads-order_value.csv")
    with path.open(encoding="utf-8", newline="") as file:
        leads = list(csv.DictReader(file))
    assert leads
    for lead in leads:
        assert lead["sentence"].startswith("Partial Lead"), lead["segment"]
        assert "persistence_not_testable" in lead["not_passed"], lead["segment"]
    assert PARTIAL_LEAD_OPENS in published_page_text(path.parents[2], "segments_and_leads")
    assert leads_module.YEARS_TO_TEST_PERSISTENCE == 3
    assert EVERY_LEAD_PARTIAL in re.sub(r"\s+", " ", tutorial_text())


def test_the_periods_paragraph_says_a_period_set_is_written_only_when_a_period_is_kept(
        ) -> None:
    periods = re.sub(r"\s+", " ", tutorial_text()).split("- **periods** ")[1].split("- **")[0]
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
    write_run_file({"objective": {"question": "What goes with order value?"}}, run_folder,
                     as_an_edit=True)
    with contextlib.redirect_stdout(printed):
        run.apply_edit(run_folder / "run.edit.json")
    assert "Applied." in printed.getvalue()
    with pytest.raises(Refused) as again:
        run.apply_edit(run_folder / "run.edit.json")
    step = step_of(tutorial_text(), 16)
    refused_rules = rules_quoting(step, str(again.value))
    assert len(refused_rules) == 2
    (applied_again,) = [rule for rule in refused_rules if "applied already" in rule]
    assert "applied the edit before" in applied_again
    (nothing,) = rules_quoting(step, nothing_printed)
    assert "applied already" not in nothing


def prints_to_check() -> list[str]:
    """The quoted prints the walk must have printed: every one at the floor pins, and all but
    the counts a borderline screen can tip on any other versions."""
    return QUOTED_PRINTS + FLOOR_COUNTS if is_installed(pins_of(FLOOR)) else QUOTED_PRINTS


def test_the_counts_a_borderline_screen_can_tip_are_checked_printed_only_at_the_floor(
        monkeypatch: pytest.MonkeyPatch) -> None:
    floor = pins_of(FLOOR)
    installed = dict(floor)
    monkeypatch.setattr(importlib.metadata, "version", lambda name: installed[name])
    assert prints_to_check() == QUOTED_PRINTS + FLOOR_COUNTS
    installed["scikit-learn"] = "1.9.1"
    assert prints_to_check() == QUOTED_PRINTS


def test_what_the_readme_quotes_the_toolbox_printed(walked: Tutorial) -> None:
    printed = "\n".join(walked.printed)
    for phrase in prints_to_check():
        assert phrase in printed, phrase
    text = tutorial_text()
    for phrase in QUOTED_PRINTS:
        assert f"`{phrase}" in text, phrase


def test_the_report_headings_the_readme_names_are_in_each_report(walked: Tutorial) -> None:
    text = tutorial_text()
    for run, headings in REPORT_HEADINGS.items():
        folder = walked.work / "practice" / run
        page_text = (folder / "overview.html").read_text(encoding="utf-8")
        page_text += published_page_text(folder, "")
        for heading in headings:
            if run.startswith("run-explore") and heading not in ("Topic index", "The Run plan"):
                for target in TUTORIAL_TARGETS:
                    assert f">{target} — {heading}<" in page_text, (run, heading)
            else:
                assert f">{heading}<" in page_text, (run, heading)
            assert f'"{heading}"' in text, heading


def test_every_file_name_is_one_the_walk_or_the_download_holds(walked: Tutorial) -> None:
    made = [path.relative_to(walked.work).as_posix() for path in walked.work.rglob("*")]
    missing = []
    for name in file_names_in(tutorial_text()):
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
    text = tutorial_text()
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


def test_each_workflow_notebook_block_is_one_of_its_notebook_s_cells(walked: Tutorial) -> None:
    for code in python_blocks(tutorial_text()):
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
    text = tutorial_text()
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
                if section == "decisions":
                    # Its keys are Proposals, each with its Decision.
                    assert all(set(decision) == set(run_file.DECISION_KEYS)
                               for decision in value.values()), section
                elif isinstance(value, dict):
                    assert set(value) <= set(run_file.SECTION_KEYS[section]), section


# --- The README keeps the instruction rules ---------------------------------------------------


def steps_of(text: str) -> list[str]:
    """Each step's text, from its `### Step N.` heading to the next heading."""
    return re.findall(r"^### Step \d+\. .*?(?=^#{2,3} |\Z)", text,
                      flags=re.MULTILINE | re.DOTALL)


def test_the_text_keeps_the_instruction_rules_shape() -> None:
    text = tutorial_text()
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
    text = re.sub(r"\s+", " ", tutorial_text())
    undefined = []
    for term in glossary_terms():
        first = re.search(rf"\b{re.escape(term)}s?\b", text)
        if first is not None and not text[:first.start()].endswith("**"):
            undefined.append(f"{term}: {text[max(0, first.start() - 60):first.end()]!r}")
    assert undefined == []


def test_the_text_holds_no_banned_wording_and_no_local_path() -> None:
    text = tutorial_text()
    assert wording.banned_phrases_in(text, is_effects=False, inside_conditional=False) == []
    assert local_paths.findings_in(text, export_main.README_TEMPLATE) == []


def test_what_main_ships_is_named_in_one_list() -> None:
    text = tutorial_text()
    holds = text.split("## What this download holds\n")[1].split("\n## ")[0]
    for name in ("eda_helper/", "eda_helper/guide.html", "copilot/", "CHANGES.md", "LICENSE",
                 "requirements.txt"):
        assert f"`{name}`" in holds, name
    assert "MIT No Attribution" in holds
    assert text.count("## What this download holds") == 1
    assert text.count(export_main.VERSION_MARKER) == 1


def test_the_tutorial_says_what_empty_topic_lists_do() -> None:
    # Ticket 11, stop 3: an empty `report.topics` publishes no Topic pages; an empty
    # `report.export_topics` is refused.
    text = " ".join(explore_walks.tutorial_text().split())
    assert re.search(r"empty `report\.topics` list publishes no Topic pages", text)
    assert re.search(r"empty `report\.export_topics` list is refused", text)
    assert "selects no Topic" not in text
