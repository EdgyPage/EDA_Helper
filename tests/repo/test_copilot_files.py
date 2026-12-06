"""The Copilot files, `copilot/` (build ticket 50; v1-28 Q112-Q116).

Each file's first line names the Toolbox's version as `eda_helper/version.txt` holds it, and
each is at most 9,000 characters, spaces and line breaks included (Q113, Q116). Each is written
to `docs/agents/instruction-rules.md`: a literal opening, its terms, its numbered steps, and a
self-check that closes it, with each id it gives (P1, R1, W1, C1) given once, since the
Copilot proxy names them. Each teaches only what the Toolbox holds: file 01 writes every public
name with its arguments and the Study's folders; file 02 names only the Run file's sections and
keys, and every JSON block in it is sections the Run file check takes; every Python block in
file 03 is a Cleaning script the Toolbox's own loader runs on synthetic Raw data; every other
Python block calls only public names. Every sentence passes the banned wording, and every file
has its evaluation tasks, dev and held-out, in `tools/copilot_tasks/`.
"""

from __future__ import annotations

import inspect
import json
import re
from pathlib import Path

import pytest

import copilot_eval
from eda_helper import paths
from eda_helper.cleaning import cleaning_script_records
from eda_helper.run_file import SECTION_KEYS, SECTIONS, WORKFLOWS, problems_in_run_file
from eda_helper.run_file import starting_run_file
from eda_helper.wording import banned_phrases_in

ROOT = Path(__file__).resolve().parents[2]
COPILOT = ROOT / "copilot"
FILES = sorted(COPILOT.glob("*.md"))
# The Toolbox's name and version, as version.txt holds them: "EDA Helper 0.1.0".
VERSION = (ROOT / "eda_helper" / "version.txt").read_text(encoding="utf-8").strip()
MOST_CHARACTERS = 9000
# The eight Copilot files v1-28 Q113 names: 00 to 03 are ticket 50's, 04 to 07 ticket 51's.
PLANNED = ("00-start-here.md", "01-studies-and-runs.md", "02-writing-a-run-file.md",
           "03-a-cleaning-script.md", "04-answering-proposals.md", "05-reading-a-report.md",
           "06-the-causal-graph.md", "07-fixing-a-refusal.md")
# The four files 0.2 adds (0.2-43 Q1): 08 is ticket 41's, 09 and 11 ticket 43's, 10 ticket 46's.
ADDED_IN_0_2 = ("08-choosing-models.md", "09-graphs-and-notes.md",
                "10-a-run-s-models-afterwards.md", "11-describe-and-comparing-runs.md")
STUDIES_AND_RUNS = COPILOT / "01-studies-and-runs.md"
RUN_FILE = COPILOT / "02-writing-a-run-file.md"
CLEANING_SCRIPT = COPILOT / "03-a-cleaning-script.md"
# The file whose text is an effects run's, where causal words may sit inside "If the drawn
# graph is right" (ticket 51's file 06).
EFFECTS_FILE = "06-the-causal-graph.md"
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


def test_the_folder_holds_files_00_to_03_and_each_file_is_one_of_the_planned() -> None:
    names = [path.name for path in FILES]
    assert names[:4] == list(PLANNED[:4])
    assert set(names) <= {*PLANNED, *ADDED_IN_0_2}


def test_start_here_names_each_of_the_eight_files() -> None:
    text = text_of(COPILOT / "00-start-here.md")
    for name in PLANNED[1:]:
        assert name in text, name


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
    found = banned_phrases_in(text_of(path), is_effects=path.name == EFFECTS_FILE,
                              inside_conditional=False)
    assert found == []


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


def test_writing_a_run_file_names_only_the_run_file_s_keys() -> None:
    named = DOTTED_NAME.findall(text_of(RUN_FILE))
    assert named
    for section, key in named:
        if section in SECTIONS:
            assert key in SECTION_KEYS.get(section, ()), f"{section}.{key}"


def test_each_json_block_is_sections_the_run_file_check_takes() -> None:
    blocks = blocks_of(RUN_FILE, "json")
    assert len(blocks) >= 2
    for code in blocks:
        sections = json.loads(code)
        assert set(sections) <= set(SECTIONS)
        workflow = sections.get("workflow", "explore")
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
    assert ("**Primary**: about a hypothesis declared before the run saw its results, or the "
            "Confirmation part's check of one.") in text
    # Its example of a Primary claim names the hypothesis it is about.
    assert "It is a Primary claim: the run's Objective declared a hypothesis on items" in text


def test_writing_a_run_file_shows_the_confidence_level_and_a_hypothesis_s_direction() -> None:
    text = text_of(RUN_FILE)
    assert "`objective.confidence`" in text
    assert '"direction"' in text
    for value in ("two-sided", "greater", "less"):
        assert f'"{value}"' in text, value
