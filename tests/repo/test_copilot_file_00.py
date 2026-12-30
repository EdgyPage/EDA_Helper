"""What 0.3 adds to the Copilot files' index, `copilot/00-start-here.md`, and the pointers in
the files 0.3 leaves alone (0.3 build ticket 47, G16).

The checks every Copilot file keeps (its header's version, at most 9,000 characters, the
instruction rules' shape, ids given once, no banned wording, dev and held-out tasks) run over
the whole folder in `test_copilot_files.py`, every task's good answer passes in
`test_copilot_eval.py`, and that file holds `docs/copilot-eval.md`'s task counts to the repo.
This file pins what 0.3 adds to file 00:

- Its Terms define each word 0.3 added to the glossary.
- Its Index sends each thing 0.3 teaches to the file that teaches it, and its Rules break the
  ties 0.3 makes: a "what if" written in the Run file or read in a Report, a prediction
  interval in a Report or on new rows, drift and unusual rows in an explore run's Report or a
  describe run's.
- Every id it gave keeps its meaning: each Index line loads the file it loaded, and each rule
  still names the files it named.
- Its task set gains 2 to 4 routing tasks to the files 0.3 changed, held-out ones among them.
- Each release's Index sends each thing it teaches to the file that teaches it: one test over
  the releases `tools/test_registry.py` lists, 0.4's topics read from
  `test_copilot_file_00_for_0_4.py`, 0.5's from `test_copilot_files_for_0_5.py` and 0.6's from
  `test_copilot_files_for_0_6.py`.

00's Rules, all but R8 and R9, moved to file 24, and those from R21 on to file 40 with the
list of files. A person loads the two beside 00, so its rules are read from the three together.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

import copilot_eval
import test_registry
from test_copilot_file_00_for_0_4 import TOPICS as TOPICS_IN_0_4
from test_copilot_files_for_0_5 import TOPICS as TOPICS_IN_0_5
from test_copilot_files_for_0_6 import TOPICS as TOPICS_IN_0_6

ROOT = Path(__file__).resolve().parents[2]
COPILOT = ROOT / "copilot"
START_HERE = COPILOT / "00-start-here.md"
# The Rules 00 split into, R1 to R7 and R10 on, loaded beside 00; R8 and R9 stay in 00.
ROUTING_RULES = (COPILOT / "24-when-two-index-lines-fit.md",
                 COPILOT / "40-the-files-and-more-rules.md")
# The files 0.3 changed, which its new routing tasks send a person to.
CHANGED_IN_0_3 = ("02", "05", "06", "08", "10", "11")
# The words 0.3 added to the glossary (CONTEXT.md), which 00's Terms define.
WORDS_ADDED_IN_0_3 = ("Guided search", "Stage", "Stand-in model", "Plain fit", "Variant",
                      "Leaderboard", "Search plan", "Budget", "Markov blanket",
                      "Bayesian network", "Unusual rows", "Drift", "Prediction interval",
                      "Prediction set", "Model curve", "Interaction feature", "Rote feature")
# What 0.3 teaches, by the words a person would type, and the file each is taught in: some
# Index line that loads that file names it.
TOPICS = {
    # The search and its budget moved to file 20, the Guided search, which owns them.
    "search": "20", "budget": "20", "fit_weights": "08",
    "costs": "02", "what_if": "02",
    "learning curve": "05",
    "markov blanket": "06", "what if": "06",
    "prediction interval": "10", "prediction set": "10",
    "paired difference": "11", "drift": "11",
}
# The ties 0.3 makes between two files, by a word each tie's requests share: a rule naming
# the word names both files.
TIES = {"what if": ("02", "06"), "interval": ("05", "10"), "drift": ("05", "11")}
# Each Index line 0.2 left, and the file it loads.
INDEX_IN_0_2 = {f"P{number}": f"{number:02d}" for number in range(1, 12)}
# Each rule 0.2 left, and the files it names.
RULES_IN_0_2 = {"R1": ("07",), "R2": ("03", "04"), "R3": ("03", "02"), "R4": ("02",),
                "R5": ("06", "02"), "R6": ("06", "05"), "R7": ("01", "04"), "R8": (),
                "R10": ("08", "02"), "R11": ("09", "05"), "R12": ("10",), "R13": ("11",)}
# The other ids 00 gave, which it keeps.
OTHER_IDS = ("R9", "A1", "A2", "C1", "C2", "C3", "C4")
# An Index row of file 00: `| P8 | "words", ... | 08 |`, its id, its words and its file.
INDEX_ROW = re.compile(r"^\| (P\d+) \|(.*)\| (\d\d(?:, \d\d)*) \|[ \t]*$", re.MULTILINE)
# A rule of file 00, `- **R14** ...`, its number.
RULE_ID = re.compile(r"^- \*\*R(\d+)\*\*", re.MULTILINE)
# The tasks 0.2 left in 00's set, T0001 to T0013, and the last of 0.3's, T0016.
TASKS_BEFORE_0_3 = 13
TASKS_AFTER_0_3 = 16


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


def index_rows() -> list[tuple[str, str, str]]:
    return INDEX_ROW.findall(section_of(text_of(START_HERE), "Index"))


def names_file(text: str, number: str) -> bool:
    return re.search(rf"\b{number}\b", text) is not None


def tasks_added() -> list[copilot_eval.Task]:
    task_file = ROOT / copilot_eval.TASKS / "00-start-here.toml"
    tasks = copilot_eval.tasks_from_text(task_file.read_text(encoding="utf-8"), task_file.name)
    return [task for task in tasks
            if TASKS_BEFORE_0_3 < int(task.id[-2:]) <= TASKS_AFTER_0_3]


@pytest.mark.parametrize("word", WORDS_ADDED_IN_0_3)
def test_start_here_s_terms_define_each_0_3_word(word: str) -> None:
    glossary = text_of(ROOT / "CONTEXT.md")
    assert f"**{word}**:" in glossary, word
    # 00's Terms point to the glossary, file 17, which defines every word.
    glossary = COPILOT / "17-what-a-word-means.md"
    assert glossary.name in section_of(text_of(START_HERE), "Terms")
    terms = section_of(text_of(glossary), "Terms").lower()
    assert f"**{word.lower()}**" in terms, word


# What each release teaches, by its name in test_registry.COPILOT_INDEXES. A release joins the
# test below by being registered there and its topics named here; a release registered with
# no topics here fails the test's collection.
TOPICS_OF = {"0.3": TOPICS, "0.4": TOPICS_IN_0_4, "0.5": TOPICS_IN_0_5,
             "0.6": TOPICS_IN_0_6}


def topics_in(releases: dict[str, tuple[str, ...]]) -> list[object]:
    """Each topic of each of `releases`, as a case of its release and its words."""
    return [pytest.param(release, topic, id=f"{release}: {topic}")
            for release in releases for topic in TOPICS_OF[release]]


@pytest.mark.parametrize(("release", "topic"), topics_in(test_registry.COPILOT_INDEXES))
def test_start_here_s_index_sends_each_release_s_topic_to_the_file_teaching_it(
        release: str, topic: str) -> None:
    number = TOPICS_OF[release][topic]
    loading = [words.lower() for _, words, loads in index_rows() if loads == number]
    assert any(topic in words for words in loading), (release, topic, number)


@pytest.mark.parametrize("word", TIES)
def test_start_here_has_a_new_rule_for_each_tie_0_3_makes(word: str) -> None:
    new_rules = [rule_text(f"R{number}") for number in RULE_ID.findall(rules_text())
                 if int(number) > 13]
    fitting = [rule for rule in new_rules if word in rule.lower()]
    assert any(all(names_file(rule, number) for number in TIES[word]) for rule in fitting), (
        word, new_rules)


def test_start_here_s_index_lines_each_load_the_file_they_loaded() -> None:
    loads = {row_id: number for row_id, _, number in index_rows()}
    assert {row_id: loads.get(row_id) for row_id in INDEX_IN_0_2} == INDEX_IN_0_2


@pytest.mark.parametrize("rule_id", RULES_IN_0_2)
def test_start_here_s_rules_each_still_name_the_files_they_named(rule_id: str) -> None:
    rule = rule_text(rule_id)
    assert all(names_file(rule, number) for number in RULES_IN_0_2[rule_id]), (rule_id, rule)


@pytest.mark.parametrize("given", OTHER_IDS)
def test_start_here_keeps_its_other_ids(given: str) -> None:
    assert re.search(rf"^- \*\*{given}\*\*", text_of(START_HERE), re.MULTILINE), given


def test_start_here_gains_two_to_four_routing_tasks_to_the_files_0_3_changed() -> None:
    added = tasks_added()
    assert 2 <= len(added) <= 4, [task.id for task in added]
    assert {task.kind for task in added} == {"routing"}
    assert "held_out" in {task.split for task in added}
    routes = {number for task in added for number in task.routes_to}
    assert routes <= set(CHANGED_IN_0_3), routes
    assert len(routes) >= 2, routes
