"""What 0.4 adds to the Copilot files' index, `copilot/00-start-here.md` (0.4 build ticket 34,
G7): its pointers to the two new files, 12 (an experiment run) and 13 (a forecast run), and to
what 02, 05 and 08 now teach.

The checks every Copilot file keeps (its header's version, at most 9,000 characters, the
instruction rules' shape, ids given once, no banned wording, dev and held-out tasks) run over
the whole folder in `test_copilot_files.py`; every task's good answer passes in
`test_copilot_eval.py`; what 0.2 and 0.3 gave 00 stays pinned in `test_copilot_files.py` and
`test_copilot_file_00.py`, which also holds this file's `TOPICS` to the Index;
`test_copilot_files.py` holds that no file names a planning record. The simulated
rounds run once, in ticket 35. This file pins what 0.4 adds to file 00:

- The files lists 12 and 13 by their full names, and the Terms name the two new Workflows.
- Its Index gives each new file a line of its own, and sends each thing 0.4 teaches in 02, 05
  and 08 to the file that teaches it.
- Its Rules send an experiment run to 12 and a forecast run to 13, and break the tie 0.4
  makes between writing a capability request (02) and reading capability (05).
- Its task set gains routing tasks to 12, to 13 and to the files 0.4 changed, in dev and in
  held-out.

00's Rules, all but R8 and R9, moved to file 24, and those from R21 on to file 40 with the
list of files. A person loads the two beside 00, so its rules are read from the three together.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

import copilot_eval

ROOT = Path(__file__).resolve().parents[2]
START_HERE = ROOT / "copilot" / "00-start-here.md"
# The Rules 00 split into, R1 to R7 and R10 on, loaded beside 00; R8 and R9 stay in 00.
ROUTING_RULES = (ROOT / "copilot" / "24-when-two-index-lines-fit.md",
                 ROOT / "copilot" / "40-the-files-and-more-rules.md")
# The list of every file, which 00 held before it outgrew its limit.
THE_FILES = ROUTING_RULES[1]
# The files 0.4 adds, by number and full name.
NEW_FILES = {"12": "12-an-experiment-run.md", "13": "13-a-forecast-run.md"}
# The files 0.4 changed (ticket 32), which 00 points to for what they now teach.
CHANGED_IN_0_4 = ("02", "05", "08")
# The Workflow each new file's runs are of, which 00's Terms and Rules name.
NEW_WORKFLOWS = {"12": "experiment", "13": "forecast"}
# What 0.4 teaches in the files it changed, by the words a person would type, and the file
# each is taught in: some Index line that loads that file names it.
TOPICS = {
    "time-to-event": "02",
    "detectable difference": "05", "kaplan-meier": "05",
    "cox": "08",
}
# The tie 0.4 makes between two files, by a word each tie's requests share: a new rule naming
# the word names both files.
TIES = {"capability": ("02", "05")}
# An Index row of file 00: `| P8 | "words", ... | 08 |`, its id, its words and its file.
INDEX_ROW = re.compile(r"^\| (P\d+) \|(.*)\| (\d\d) \|[ \t]*$", re.MULTILINE)
# A rule of file 00, `- **R14** ...`, its number.
RULE_ID = re.compile(r"^- \*\*R(\d+)\*\*", re.MULTILINE)
# The last rule 0.3 gave 00, and the last of 00's tasks before 0.4 (T0016).
LAST_RULE_BEFORE_0_4 = 16
TASKS_BEFORE_0_4 = 16


def text_of(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def rules_text() -> str:
    """00's text and that of its Rules, files 24 and 40, which a person loads beside it."""
    return "\n".join(map(text_of, (START_HERE, *ROUTING_RULES)))


def section_of(text: str, heading: str) -> str:
    """The text under a file's `## heading`, up to the next heading of its level."""
    return text.split(f"\n## {heading}", 1)[1].split("\n## ", 1)[0]


def rule_text(rule_id: str) -> str:
    """The text of the bullet `- **<rule_id>**`, its wrapped lines joined."""
    found = re.search(rf"^- \*\*{rule_id}\*\*(.*?)(?=^- \*\*|^#|\Z)", rules_text(),
                      re.MULTILINE | re.DOTALL)
    assert found, rule_id
    return " ".join(found.group(1).split())


def new_rules() -> list[str]:
    return [rule_text(f"R{number}") for number in RULE_ID.findall(rules_text())
            if int(number) > LAST_RULE_BEFORE_0_4]


def index_rows() -> list[tuple[str, str, str]]:
    return INDEX_ROW.findall(section_of(text_of(START_HERE), "Index"))


def names_file(text: str, number: str) -> bool:
    return re.search(rf"\b{number}\b", text) is not None


def tasks_added() -> list[copilot_eval.Task]:
    task_file = ROOT / copilot_eval.TASKS / "00-start-here.toml"
    tasks = copilot_eval.tasks_from_text(task_file.read_text(encoding="utf-8"), task_file.name)
    return [task for task in tasks if int(task.id[-2:]) > TASKS_BEFORE_0_4]


@pytest.mark.parametrize("number", NEW_FILES)
def test_start_here_s_files_list_each_new_file(number: str) -> None:
    files = section_of(text_of(THE_FILES), "The files")
    assert f"`{NEW_FILES[number]}`" in files, number


@pytest.mark.parametrize("number", NEW_WORKFLOWS)
def test_start_here_s_terms_name_each_new_workflow(number: str) -> None:
    terms = section_of(text_of(START_HERE), "Terms").lower()
    assert NEW_WORKFLOWS[number] in terms, NEW_WORKFLOWS[number]


@pytest.mark.parametrize("number", NEW_FILES)
def test_start_here_s_index_gives_each_new_file_a_line(number: str) -> None:
    loading = [words.lower() for _, words, loads in index_rows() if loads == number]
    assert loading, number
    assert any(NEW_WORKFLOWS[number] in words for words in loading), (number, loading)


@pytest.mark.parametrize("number", NEW_WORKFLOWS)
def test_start_here_has_a_new_rule_sending_each_new_workflow_s_run_to_its_file(
        number: str) -> None:
    word = NEW_WORKFLOWS[number]
    fitting = [rule for rule in new_rules() if word in rule.lower()]
    assert any(names_file(rule, number) for rule in fitting), (word, new_rules())


@pytest.mark.parametrize("word", TIES)
def test_start_here_has_a_new_rule_for_each_tie_0_4_makes(word: str) -> None:
    fitting = [rule for rule in new_rules() if word in rule.lower()]
    assert any(all(names_file(rule, number) for number in TIES[word]) for rule in fitting), (
        word, new_rules())


def test_start_here_s_new_tasks_are_routing_tasks_in_dev_and_held_out() -> None:
    added = tasks_added()
    assert added, "00's task set gains no task"
    assert {task.kind for task in added} == {"routing"}
    assert {task.split for task in added} == {"dev", "held_out"}


@pytest.mark.parametrize("number", NEW_FILES)
def test_start_here_s_new_tasks_route_to_each_new_file(number: str) -> None:
    routes = [task.routes_to for task in tasks_added()]
    assert any(number in route for route in routes), (number, routes)


def test_start_here_s_new_tasks_route_to_a_file_0_4_changed() -> None:
    routes = {number for task in tasks_added() for number in task.routes_to}
    assert routes & set(CHANGED_IN_0_4), routes
