"""The Copilot files, `copilot/` (build ticket 50; v1-28 Q112-Q116).

Each file's first line names the Toolbox's version as `eda_helper/version.txt` holds it, and
each is at most 9,000 characters, spaces and line breaks included (Q113, Q116). Each is written
to `docs/agents/instruction-rules.md`: a literal opening, its terms, its numbered steps, and a
self-check that closes it, with each id it gives (P1, R1, W1, C1) given once, since the
Copilot proxy names them. Each teaches only what the Toolbox holds: file 01 writes every public
name with its arguments and the Study's folders; file 02 names only the Run file's sections and
keys, and every JSON block in it is sections the Run file check takes; every Python block in
file 03 is a Cleaning script the Toolbox's own loader runs on synthetic Raw data; every other
Python block calls only public names. Every sentence passes the banned wording, no file names a
planning record (each file `tools/test_registry.py` lists), and every file has its evaluation
tasks, dev and held-out, in `tools/copilot_tasks/`.

For 0.2 (build ticket 45; 0.2-43 Q1 to Q4), file 00 names the twelve files, gives index
lines P8 to P11 and rules R10 to R13, keeps every id it gave, and its Terms hold the 0.2
words; each old file points to a new one; 01 teaches `run.model` and the take-away
Dashboard, 05 the Run summary, and 07 a warning in the run's output; and their task sets
hold the new routing, Run summary and warning tasks. Since 00's Rules split into file 24,
and those from R21 on into file 40 with the list of files, which a person loads beside 00, the
rules and ids are read from the three together.

For 0.4 (build ticket 30; G7), file 12 teaches an experiment run: it names the `experiment`
Workflow and each key of its Run file section, its JSON blocks are an experiment's sections
the Run file check takes, it teaches the experiment's checks before its effects by the
Artifacts the Report cites; its task set edits an
experiment's Run file and explains an experiment's Report.

For 0.3 (build ticket 43; G16), file 05 teaches each part 0.3 adds to a Report, by its
Artifact id or name, and has a rule writing a p-value last, after the interval and n; file 06
shows the data's Markov blanket beside the drawn graph's and words "what if" inside "If the
drawn graph is right". Each task set gains two to four tasks explaining them, held-out ones
among them.
"""

from __future__ import annotations

import inspect
import json
import re
from pathlib import Path

import pytest

import copilot_eval
import test_registry
from eda_helper import paths
from eda_helper.cleaning import cleaning_script_records
from eda_helper.paths import REPORT_FILE
from eda_helper.run import Run, take_away_name
from eda_helper.run_file import SECTION_KEYS, SECTIONS, WORKFLOWS, problems_in_run_file
from eda_helper.run_file import starting_run_file
from eda_helper.run_plan import BLANKET_TABLE, LEADERBOARD_PREFIX
from eda_helper.run_summary import ARTIFACT_ID as RUN_SUMMARY_ARTIFACT
from eda_helper.steps_describe import GGM_ID
from eda_helper.steps_effects import BLANKETS_ID, WHAT_IF_ID
from eda_helper.steps_experiment import (BALANCE_ID, BEST_PREFIX, EFFECTS_PREFIX,
                                         SAMPLE_RATIO_ID)
from eda_helper.steps_explore import (ADVERSARIAL_ID, PSI_PARTS_ID, PSI_YEARS_ID, SEARCH_PATH,
                                      UNUSUAL_ROWS_ID)
from eda_helper.steps_explore_interactions import ACCEPTED_INTERACTIONS
from eda_helper.steps_explore_model_costs import CONFIRMATION_COST_DECISION, COST_DECISION
from eda_helper.steps_explore_segments import INTERACTION_SEGMENTS
from eda_helper.wording import banned_phrases_in

ROOT = Path(__file__).resolve().parents[2]
COPILOT = ROOT / "copilot"
FILES = sorted(COPILOT.glob("*.md"))
# The Toolbox's name and version, as version.txt holds them: "EDA Helper 0.1.0".
VERSION = (ROOT / "eda_helper" / "version.txt").read_text(encoding="utf-8").strip()
MOST_CHARACTERS = 9000
# What a shipped file never names: a planning record, its tickets, gaps or questions.
# Ids match by case, so a Study named "q3-review" is no question id.
PLANNING_RECORD = re.compile(r"\.scratch|(?i:\bticket\b|build map)|\bG\d+\b|\bD\d\d\b|"
                             r"\bQ\d+\b|\bv0\d?b-\d+")
# The eight Copilot files v1-28 Q113 names: 00 to 03 are ticket 50's, 04 to 07 ticket 51's.
PLANNED = ("00-start-here.md", "01-studies-and-runs.md", "02-writing-a-run-file.md",
           "03-a-cleaning-script.md", "04-answering-proposals.md", "05-reading-a-report.md",
           "06-the-causal-graph.md", "07-fixing-a-refusal.md")
# The four files 0.2 adds (0.2-43 Q1): 08 is ticket 41's, 09 and 11 ticket 43's, 10 ticket 46's.
ADDED_IN_0_2 = ("08-choosing-models.md", "09-graphs-and-notes.md",
                "10-a-run-s-models-afterwards.md", "11-describe-and-comparing-runs.md")
START_HERE = COPILOT / "00-start-here.md"
# The Rules 00 split into, which a person loads beside 00: R1 to R7 and R10 on (R8 and R9,
# which every request keeps, stay in 00). The ids 00 gave are pinned in them together. File 40
# lists the files too.
THE_FILES = COPILOT / "40-the-files-and-more-rules.md"
ROUTING_RULES = (COPILOT / "24-when-two-index-lines-fit.md", THE_FILES)
STUDIES_AND_RUNS = COPILOT / "01-studies-and-runs.md"
RUN_FILE = COPILOT / "02-writing-a-run-file.md"
EXPERIMENT_RUN = COPILOT / "12-an-experiment-run.md"
CLEANING_SCRIPT = COPILOT / "03-a-cleaning-script.md"
READING_A_REPORT = COPILOT / "05-reading-a-report.md"
# The file 05 split its model and data parts into (0.4 build ticket 39).
MODEL_AND_DATA_PARTS = COPILOT / "18-a-report-s-model-and-data-parts.md"
# The glossary 00 split its Terms into (0.4 build ticket 39): every word the files use.
GLOSSARY = COPILOT / "17-what-a-word-means.md"
FIXING_A_REFUSAL = COPILOT / "07-fixing-a-refusal.md"
# The files whose text is an effects run's, where causal words may sit inside "If the drawn
# graph is right": 06; 27, which reads its Report's events and Units; 29, which reads its log;
# and 38, which reads what an effect depends on.
EFFECTS_FILES = ("06-the-causal-graph.md", "27-an-effects-report-s-events-and-units.md",
                 "29-what-a-log-holds.md", "38-what-an-effect-depends-on.md")
BLOCK = re.compile(r"```(\w*)\n(.*?)```", re.DOTALL)
# An id a file gives, at the start of a bullet or of a table's row: `- **R1**` or `| P1 |`.
GIVEN_ID = re.compile(r"^(?:- \*\*|\| )([A-Z]\d+)\b", re.MULTILINE)
# A Run file name in backticks, such as `objective.targets` or `split.floors.rows`.
DOTTED_NAME = re.compile(r"`([a-z_]+)\.([a-z_]+)")
# Synthetic Raw data with every column file 03's examples clean.
RAW_ORDERS = """order_id,site,customer,weight_kg,weight,ship_date,price
1,harbour,C-104,12.5,12 kg,2025-03-01,"$1,200.50"
2,TEST,TEST-9,-999,3 lb,1900-01-01,(40.00)
3,airport,C-221,N/A,NULL,2025-03-04,$15.00
4,harbour,TEST-1,7.25,7 kg,,"(1,005.10)"
"""


def text_of(path: Path) -> str:
    """A Copilot file's text."""
    return path.read_text(encoding="utf-8")


def blocks_of(path: Path, language: str) -> list[str]:
    """The code of each fenced block of `language` in a Copilot file, in order."""
    return [code for found, code in BLOCK.findall(text_of(path)) if found == language]


def plain_signature(name: str) -> str:
    """A public name's call as the Copilot files write it, its arguments without their types:
    `decide(proposal_id, answer, *, reason="")`."""
    signature = inspect.signature(copilot_eval.PUBLIC_CALLS[name])
    parts = []
    for parameter in signature.parameters.values():
        if parameter.name == "self":
            continue
        if parameter.kind is parameter.KEYWORD_ONLY and "*" not in parts:
            parts.append("*")
        part = parameter.name
        if parameter.default is not parameter.empty:
            part += "=" + json.dumps(parameter.default)
        parts.append(part)
    return f"{name}({', '.join(parts)})"


@pytest.mark.parametrize("path", FILES)
def test_current_report_directions_use_the_overview(path: Path) -> None:
    text = text_of(path)
    for line in text.splitlines():
        if REPORT_FILE in line:
            assert path.name.startswith("01-") and re.search(r"older|historical|legacy", line)
    if path.name[:2] in {"01", "05", "06", "09", "10", "11", "12", "13", "15"}:
        assert paths.OVERVIEW in text


def test_notes_show_a_topic_qualified_heading_and_keep_graph_ids() -> None:
    text = text_of(COPILOT / "09-graphs-and-notes.md")
    assert re.search(r"## eda\.[a-z-]+", text)
    assert "## graph:" in text


def test_the_folder_holds_files_00_to_03() -> None:
    # Any later file is a Copilot file too: test_copilot_content_complete.py holds the folder's
    # names and counts its files.
    assert [path.name for path in FILES][:4] == list(PLANNED[:4])


def test_start_here_names_each_file_the_folder_holds() -> None:
    # The list of files is loaded beside it.
    assert f"`{THE_FILES.name}`" in text_of(START_HERE)
    text = text_of(THE_FILES)
    for path in FILES[1:]:
        assert f"`{path.name}`" in text, path.name


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.name)
def test_each_file_s_header_names_the_toolbox_version(path: Path) -> None:
    first_line = text_of(path).splitlines()[0]
    assert first_line.startswith("# ")
    assert VERSION in first_line


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.name)
def test_each_file_is_at_most_nine_thousand_characters(path: Path) -> None:
    text = text_of(path)
    assert len(text) <= MOST_CHARACTERS
    # As a Windows editor saves it, each line break two characters.
    assert len(text.replace("\n", "\r\n")) <= MOST_CHARACTERS


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.name)
def test_each_file_has_the_instruction_rules_shape(path: Path) -> None:
    text = text_of(path)
    opening = text.split("\n## ", 1)[0]
    assert "in order, as written" in opening
    headings = re.findall(r"^## (.+)$", text, re.MULTILINE)
    assert "Terms" in headings
    assert "Steps" in headings
    assert headings[-1] == "Self-check"
    steps = text.split("\n## Steps\n", 1)[1].split("\n## ", 1)[0]
    assert re.search(r"^1\. ", steps, re.MULTILINE)
    self_check = text.split("\n## Self-check\n", 1)[1]
    assert re.search(r"^- \*\*C1\*\*", self_check, re.MULTILINE)


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.name)
def test_each_id_a_file_gives_is_given_once(path: Path) -> None:
    given = GIVEN_ID.findall(text_of(path))
    assert given
    assert len(given) == len(set(given)), sorted(given)


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.name)
def test_no_sentence_uses_banned_wording(path: Path) -> None:
    found = banned_phrases_in(text_of(path), is_effects=path.name in EFFECTS_FILES,
                              inside_conditional=False)
    assert found == []


@pytest.mark.parametrize("name", test_registry.COPILOT_FILES)
def test_no_file_names_a_planning_record(name: str) -> None:
    assert PLANNING_RECORD.findall(text_of(COPILOT / name)) == []


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.name)
def test_each_file_has_dev_and_held_out_tasks(path: Path) -> None:
    task_file = ROOT / copilot_eval.TASKS / f"{path.stem}.toml"
    tasks = copilot_eval.tasks_from_text(task_file.read_text(encoding="utf-8"), task_file.name)
    assert {task.split for task in tasks} == {"dev", "held_out"}


@pytest.mark.parametrize("name", list(copilot_eval.PUBLIC_CALLS))
def test_studies_and_runs_writes_each_public_name_with_its_arguments(name: str) -> None:
    assert plain_signature(name) in text_of(STUDIES_AND_RUNS)


def test_studies_and_runs_names_the_study_s_folders_and_files() -> None:
    text = text_of(STUDIES_AND_RUNS)
    names = [f"{paths.RAW_FOLDER}/", f"{paths.CLEANING_FOLDER}/", paths.CLEANING_TEMPLATE,
             paths.DASHBOARD, paths.OVERVIEW, paths.RUN_FILE,
             f"{paths.RUN_PREFIX}-<workflow>-<name>-<n>/", "<run folder>.ipynb"]
    for name in names:
        assert f"`{name}`" in text, name
    for workflow in WORKFLOWS:
        assert f'"{workflow}"' in text, workflow


@pytest.mark.parametrize("path", [path for path in FILES if path != CLEANING_SCRIPT],
                         ids=lambda path: path.name)
def test_each_notebook_cell_calls_only_public_names(path: Path) -> None:
    task = copilot_eval.Task(id="T0000", file=path.name, split="dev", kind="notebook_code",
                             prompt="", good_answer="")
    for code in blocks_of(path, "python"):
        assert copilot_eval.notebook_code_problems(task, f"```python\n{code}```") == [], code


def test_writing_a_run_file_names_every_section_and_workflow() -> None:
    text = text_of(RUN_FILE)
    for name in (*SECTIONS, *WORKFLOWS):
        assert f"`{name}`" in text or f'"{name}"' in text, name


def test_writing_a_run_file_names_each_scope_setting() -> None:
    text = text_of(RUN_FILE)
    for section in ("analysis", "report"):
        for key in SECTION_KEYS[section]:
            assert f"`{section}.{key}`" in text


def test_only_the_report_definition_can_name_the_file_as_a_filename() -> None:
    text = f"- **Report**: `{paths.OVERVIEW}`, set `report.html` and `report.unknown`."
    assert run_file_names(text) == [("report", "html"), ("report", "unknown")]


def run_file_names(text: str) -> list[tuple[str, str]]:
    definition = f"- **Report**: `{paths.OVERVIEW}`"
    return DOTTED_NAME.findall(text.replace(definition, "", 1))


@pytest.mark.parametrize("path", [RUN_FILE, EXPERIMENT_RUN, COPILOT / "13-a-forecast-run.md"])
def test_it_names_only_the_run_file_s_keys(path: Path) -> None:
    named = run_file_names(text_of(path))
    assert named
    if path.name.startswith("13-"):
        assert any(section == "forecast" for section, _ in named)
    for section, key in named:
        if section in SECTIONS:
            assert key in SECTION_KEYS.get(section, ()), f"{section}.{key}"


def test_each_json_block_is_sections_the_run_file_check_takes() -> None:
    blocks = blocks_of(RUN_FILE, "json")
    assert len(blocks) >= 2
    for code in blocks:
        sections = json.loads(code)
        assert set(sections) <= set(SECTIONS)
        # A block of the effects section is an effects run's; any other, an explore run's.
        workflow = sections.get("workflow", "effects" if "effects" in sections else "explore")
        assert problems_in_run_file({**starting_run_file(workflow), **sections}) == []


def test_each_cleaning_script_runs_through_the_toolbox_on_raw_data(tmp_path: Path) -> None:
    scripts = blocks_of(CLEANING_SCRIPT, "python")
    assert len(scripts) >= 3
    (tmp_path / "raw").mkdir()
    (tmp_path / "cleaning").mkdir()
    source = tmp_path / "raw" / "orders.csv"
    source.write_text(RAW_ORDERS, encoding="utf-8")
    for number, script in enumerate(scripts, start=1):
        assert copilot_eval.unsafe_reason_of(copilot_eval.ast.parse(script), script) is None
        (tmp_path / "cleaning" / f"orders-{number}.py").write_text(script, encoding="utf-8")
        (record,) = cleaning_script_records([source], tmp_path / "cleaning",
                                            [f"orders-{number}.py"])
        assert record.rows_in == 4
        changed = (record.rows_out < 4 or record.columns_added or record.columns_removed
                   or record.columns_changed)
        assert changed, script


def test_reading_a_report_words_primary_as_the_glossary_does() -> None:
    # 0.2 ticket 19, Q27: only declared hypotheses, and the Confirmation part's checks of them,
    # are primary; a claim never answers the Objective by being primary.
    text = " ".join(text_of(COPILOT / "05-reading-a-report.md").split())
    assert "answers the Objective" not in text
    # The Report's badge for a primary claim reads "Declared hypothesis".
    assert ("**Declared hypothesis**: a primary claim, about a hypothesis declared before the "
            "run saw its results, or the Confirmation part's check of one.") in text
    # Its example of a primary claim names the hypothesis it is about.
    assert ("It is a Declared hypothesis, a primary claim: the run's Objective declared a "
            "hypothesis on items") in text


def test_writing_a_run_file_shows_the_confidence_level_and_a_hypothesis_s_direction() -> None:
    text = text_of(RUN_FILE)
    assert "`objective.confidence`" in text
    assert '"direction"' in text
    for value in ("two-sided", "greater", "less"):
        assert f'"{value}"' in text, value


# --- The 0.2 rewrite of 00 and the pointers (build ticket 45; 0.2-43 Q1 to Q4) -------------

# An Index row of file 00: `| P8 | "words", ... | 08 |`, its id and the file it loads.
INDEX_ROW = re.compile(r"^\| (P\d+) \|.*\| (\d\d) \|[ \t]*$", re.MULTILINE)
# The ids 00 gave in 0.1, which keep their meaning (0.2-43 Q2).
GIVEN_IN_0_1 = ("P1", "P2", "P3", "P4", "P5", "P6", "P7", "R1", "R2", "R3", "R4", "R5", "R6",
                "R7", "R8", "R9", "A1", "A2", "C1", "C2", "C3", "C4")
# The rules 0.2 adds to 00, each with the files it names (0.2-43 Q2).
RULES_ADDED = {"R10": ("08", "02"), "R11": ("09", "05"), "R12": ("10",), "R13": ("11",)}
# The 0.2 words (CONTEXT.md) 00's Terms define, one for each thing the new files and the
# pointers teach.
WORDS_ADDED = ("Model library", "Model card", "Graph request", "Analyst note", "Run summary",
               "Take-away Dashboard")


def section_of(text: str, heading: str) -> str:
    """The text under a file's `## heading`, up to the next heading of its level."""
    return text.split(f"\n## {heading}", 1)[1].split("\n## ", 1)[0]


def rule_text(text: str, rule_id: str) -> str:
    """The text of the bullet `- **<rule_id>**`, its wrapped lines joined."""
    found = re.search(rf"^- \*\*{rule_id}\*\*(.*?)(?=^- \*\*|^#|\Z)", text,
                      re.MULTILINE | re.DOTALL)
    assert found, rule_id
    return " ".join(found.group(1).split())


def tasks_of(stem: str) -> list[copilot_eval.Task]:
    task_file = ROOT / copilot_eval.TASKS / f"{stem}.toml"
    return copilot_eval.tasks_from_text(task_file.read_text(encoding="utf-8"), task_file.name)


def test_start_here_s_index_gives_a_line_to_each_new_file_and_keeps_the_old_lines() -> None:
    rows = dict(INDEX_ROW.findall(section_of(text_of(START_HERE), "Index")))
    # The lines P1 to P13 keep loading the file of their number; a later line, a later file.
    for number in range(1, 14):
        assert rows[f"P{number}"] == f"{number:02d}", number


def routing_text() -> str:
    """00's text and its Rules', which arm R loads together."""
    return "\n".join(map(text_of, (START_HERE, *ROUTING_RULES)))


def test_start_here_gives_the_rules_for_the_new_files() -> None:
    text = routing_text()
    for rule_id, numbers in RULES_ADDED.items():
        rule = rule_text(text, rule_id)
        for number in numbers:
            assert re.search(rf"\b{number}\b", rule), (rule_id, number, rule)


def test_start_here_keeps_every_id_it_gave() -> None:
    given = set(GIVEN_ID.findall(routing_text()))
    assert set(GIVEN_IN_0_1) <= given, sorted(set(GIVEN_IN_0_1) - given)
    # R1 still sends a refusal to 07.
    assert "07" in rule_text(routing_text(), "R1")


def test_start_here_s_terms_define_the_0_2_words() -> None:
    # 00's Terms point to the glossary, which defines every word.
    assert GLOSSARY.name in section_of(text_of(START_HERE), "Terms")
    terms = section_of(text_of(GLOSSARY), "Terms")
    glossary = (ROOT / "CONTEXT.md").read_text(encoding="utf-8")
    for word in WORDS_ADDED:
        assert f"**{word}**:" in glossary, word
        assert f"**{word}**" in terms, word


@pytest.mark.parametrize("path", [COPILOT / name for name in PLANNED[1:]],
                         ids=lambda path: path.name)
def test_each_old_file_points_to_a_new_file(path: Path) -> None:
    text = text_of(path)
    assert any(f"`{name}`" in text for name in ADDED_IN_0_2), path.name


def test_studies_and_runs_teaches_run_model() -> None:
    assert copilot_eval.PUBLIC_CALLS.get("model") is Run.model
    assert plain_signature("model") in text_of(STUDIES_AND_RUNS)


def test_studies_and_runs_teaches_the_take_away_dashboard() -> None:
    text = " ".join(text_of(STUDIES_AND_RUNS).split())
    assert "take-away Dashboard" in text
    assert f"`{take_away_name('<run folder>')}`" in text


def test_reading_a_report_teaches_the_run_summary() -> None:
    text = " ".join(text_of(READING_A_REPORT).split())
    assert "Run summary" in text
    assert f"`{RUN_SUMMARY_ARTIFACT}`" in text


def test_fixing_a_refusal_keeps_its_job_and_gains_a_warning_step() -> None:
    text = text_of(FIXING_A_REFUSAL)
    assert "Fixing a refusal" in text.splitlines()[0]
    steps = " ".join(section_of(text, "Steps").split())
    assert "A warning in the run's output" in steps
    assert "`Warning:`" in text


def test_start_here_s_tasks_route_to_the_new_files_by_the_new_rules() -> None:
    routes = [task.routes_to for task in tasks_of("00-start-here")
              if task.kind == "routing"]
    # One each for R10, R11 and R13; R12's routing is plain.
    for number in ("08", "09", "11"):
        assert any(number in route for route in routes), number


def test_reading_a_report_s_tasks_explain_a_run_summary() -> None:
    assert any(task.kind == "report_explanation" and RUN_SUMMARY_ARTIFACT in task.report
               for task in tasks_of("05-reading-a-report"))


def test_fixing_a_refusal_s_tasks_include_a_warning() -> None:
    tasks = tasks_of("07-fixing-a-refusal")
    assert any("Warning:" in task.prompt and "Refused:" not in task.prompt for task in tasks)




def test_the_folder_holds_the_experiment_run_file() -> None:
    assert EXPERIMENT_RUN in FILES


def test_the_experiment_run_file_names_its_workflow_and_each_key_of_its_section() -> None:
    text = text_of(EXPERIMENT_RUN)
    assert '"experiment"' in text
    for key in SECTION_KEYS["experiment"]:
        if key != "notes":
            assert f"`experiment.{key}`" in text, key


def test_each_json_block_of_the_experiment_run_file_is_an_experiment_s_sections() -> None:
    blocks = blocks_of(EXPERIMENT_RUN, "json")
    assert any("experiment" in json.loads(code) for code in blocks)
    for code in blocks:
        sections = json.loads(code)
        assert set(sections) <= set(SECTIONS)
        assert sections.get("workflow", "experiment") == "experiment"
        assert problems_in_run_file({**starting_run_file("experiment"), **sections}) == []


def test_the_experiment_run_file_teaches_the_checks_before_the_effects() -> None:
    text = text_of(EXPERIMENT_RUN)
    for artifact in (SAMPLE_RATIO_ID, BALANCE_ID, EFFECTS_PREFIX, BEST_PREFIX):
        assert f"`{artifact}" in text, artifact
    steps = section_of(text, "Steps")
    assert steps.index(SAMPLE_RATIO_ID) < steps.index(EFFECTS_PREFIX)
    assert steps.index(BALANCE_ID) < steps.index(EFFECTS_PREFIX)


def test_the_experiment_run_s_tasks_edit_an_experiment_s_run_file() -> None:
    edits = [task for task in tasks_of(EXPERIMENT_RUN.stem) if task.kind == "run_file_edit"]
    assert any(task.start_workflow == "experiment"
               and any(path.startswith("experiment.") for path in task.expect)
               for task in edits)
    assert {task.split for task in edits} == {"dev", "held_out"}


def test_the_experiment_run_s_tasks_explain_an_experiment_s_report() -> None:
    assert any(task.kind == "report_explanation"
               and (SAMPLE_RATIO_ID in task.report or BALANCE_ID in task.report)
               for task in tasks_of(EXPERIMENT_RUN.stem))


# 0.3's Reports, taught in 05 and 06 (build ticket 43; G16). Each part of explore's and
# describe's Reports 0.3 adds, by the Artifact ids or words 05 names it with: any one will do.
COVERAGE_ID = "table:confirmation-coverage"
REPORT_PARTS_ADDED = {
    "the search's path": (SEARCH_PATH, "The search's path"),
    "the leaderboard": (LEADERBOARD_PREFIX,),
    "the plain fit": ("plain fit",),
    "kept interactions": (ACCEPTED_INTERACTIONS,),
    "an interaction's Segment column": (INTERACTION_SEGMENTS,),
    "permutation importance": ("permutation importance",),
    "model curves": ("model curve",),
    "learning curves": ("learning curve",),
    "conformal coverage": (COVERAGE_ID,),
    "decisions from error costs": (COST_DECISION, CONFIRMATION_COST_DECISION),
    "unusual rows": (UNUSUAL_ROWS_ID,),
    "drift": (PSI_PARTS_ID, PSI_YEARS_ID),
    "adversarial validation": (ADVERSARIAL_ID,),
    "the Markov blanket": (BLANKET_TABLE,),
    "the Gaussian graphical model": (GGM_ID,),
}
CAUSAL_GRAPH = COPILOT / EFFECTS_FILES[0]
# The tasks each file held before 0.3, and after it: 0.3's tasks are numbered between them.
TASKS_BEFORE_0_3 = {READING_A_REPORT.stem: 9, CAUSAL_GRAPH.stem: 5}
TASKS_AFTER_0_3 = {READING_A_REPORT.stem: 12, CAUSAL_GRAPH.stem: 7}


def flat_text(path: Path) -> str:
    """A Copilot file's text with its line breaks and runs of spaces as one space."""
    return " ".join(text_of(path).split())


def tasks_added_in_0_3(stem: str) -> list[copilot_eval.Task]:
    return [task for task in tasks_of(stem)
            if TASKS_BEFORE_0_3[stem] < int(task.id[-2:]) <= TASKS_AFTER_0_3[stem]]


def passages_of(path: Path) -> list[str]:
    """A file's paragraphs and bullets, each with its wrapped lines joined."""
    pieces = re.split(r"\n\s*\n|\n(?=- |\d+\. )", text_of(path))
    return [" ".join(piece.split()) for piece in pieces]


@pytest.mark.parametrize("part", REPORT_PARTS_ADDED)
def test_reading_a_report_teaches_each_part_0_3_adds(part: str) -> None:
    text = (flat_text(READING_A_REPORT) + flat_text(MODEL_AND_DATA_PARTS)).lower()
    assert any(name.lower() in text for name in REPORT_PARTS_ADDED[part]), part


def test_reading_a_report_has_a_rule_writing_the_p_value_last() -> None:
    rules = section_of(text_of(READING_A_REPORT), "Rules")
    bullets = [" ".join(found.split()) for found in
               re.findall(r"^- \*\*R\d+\*\*(.*?)(?=^- \*\*|\Z)", rules,
                          re.MULTILINE | re.DOTALL)]
    p_value_rules = [bullet for bullet in bullets if "p-value" in bullet.lower()]
    assert any("last" in rule and "interval" in rule and re.search(r"\bn\b", rule)
               for rule in p_value_rules), p_value_rules


def test_the_causal_graph_puts_the_data_s_blanket_beside_the_drawn_graph_s() -> None:
    passages = [passage for passage in passages_of(CAUSAL_GRAPH) if BLANKETS_ID in passage]
    assert any("Only in the graph" in passage and "Only in the data" in passage
               for passage in passages), passages


def test_the_causal_graph_words_what_if_inside_if_the_drawn_graph_is_right() -> None:
    text = flat_text(CAUSAL_GRAPH)
    assert "`effects.what_if`" in text
    passages = [passage for passage in passages_of(CAUSAL_GRAPH) if WHAT_IF_ID in passage]
    assert passages
    assert all("If the drawn graph is right" in passage for passage in passages), passages


@pytest.mark.parametrize("path", [READING_A_REPORT, CAUSAL_GRAPH], ids=lambda path: path.name)
def test_two_to_four_new_tasks_in_each_file_s_set_some_held_out(path: Path) -> None:
    added = tasks_added_in_0_3(path.stem)
    assert 2 <= len(added) <= 4, [task.id for task in added]
    assert "held_out" in {task.split for task in added}


def test_reading_a_report_s_new_tasks_explain_parts_0_3_adds() -> None:
    names = [name for names in REPORT_PARTS_ADDED.values() for name in names
             if ":" in name]
    added = tasks_added_in_0_3(READING_A_REPORT.stem)
    assert added
    for task in added:
        assert task.kind == "report_explanation", task.id
        assert any(name in task.report for name in names), task.id


def test_the_causal_graph_s_new_tasks_explain_the_blanket_and_what_if() -> None:
    added = tasks_added_in_0_3(CAUSAL_GRAPH.stem)
    explained = [task for task in added if task.kind == "report_explanation"]
    assert any(BLANKETS_ID in task.report for task in explained)
    assert any(WHAT_IF_ID in task.report and task.is_effects for task in explained)


def test_graphs_and_notes_reads_a_graph_s_id_from_its_caption_not_its_folded_source_line(
        ) -> None:
    # Report readability build 13 (02's beginner reader, stop 3): the Source line is folded
    # into How we know, so a graph's id is read from the bold text its caption opens with.
    text = text_of(COPILOT / "09-graphs-and-notes.md")
    # Each list item or paragraph, its wrapped lines joined.
    items = [" ".join(item.split()) for item in re.split(r"\n(?=- )|\n\s*\n", text)]
    reading_the_source_line = [item for item in items
                               if "Source line" in item and re.search(r"\bids?\b", item)]
    assert reading_the_source_line == []
    assert re.search(r"\*\*Graph id\*\*:[^\n]*caption", text)
