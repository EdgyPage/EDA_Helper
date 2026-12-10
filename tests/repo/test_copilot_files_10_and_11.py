"""What 0.3 adds to the Copilot files for a run's models afterwards and for describe and
comparing runs, `copilot/10-a-run-s-models-afterwards.md` and
`copilot/11-describe-and-comparing-runs.md` (0.3 build ticket 46, G16).

The checks every Copilot file keeps (its header's version, at most 9,000 characters, the
instruction rules' shape, ids given once, no banned wording, notebook cells calling only
public names, dev and held-out tasks) run over the whole folder in `test_copilot_files.py`,
and every task's good answer passes in `test_copilot_eval.py`. This file pins what 0.3 adds to
the two files:

- 10 teaches the prediction table's new columns by the names `predict` writes: the
  prediction interval (`prediction_interval_low`, `prediction_interval_high`), worded as a
  prediction interval, `prediction_set`, `decision` from the stated costs, and the
  `uncertain_because` reason for a level that gets the pooled interval or set.
- 11 teaches describe's Gaussian graphical model, unusual rows and drift by the Artifacts the
  Report cites; the paired difference on the Validation rows, with its caveat that both runs
  chose on them; and the Report's sentence when the runs can't be compared row by row.
- Neither names a planning record, and each task set gains 2 to 4 tasks on what the file now
  teaches, held-out ones among them.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

import copilot_eval
from eda_helper import comparing
from eda_helper.predictions import FittedModel
from eda_helper.steps_describe import GGM_ID
from eda_helper.steps_explore import PSI_PARTS_ID, PSI_YEARS_ID, UNUSUAL_ROWS_ID

ROOT = Path(__file__).resolve().parents[2]
MODELS_AFTERWARDS = ROOT / "copilot" / "10-a-run-s-models-afterwards.md"
DESCRIBE_AND_COMPARING = ROOT / "copilot" / "11-describe-and-comparing-runs.md"
# What a shipped file never names: a planning record, its tickets, gaps or questions.
PLANNING_RECORD = re.compile(r"\.scratch|\bticket\b|\bG\d+\b|\bD\d\d\b|\bQ\d+\b|"
                             r"\bv0\d?b-\d+|build map", re.IGNORECASE)
# The prediction table's columns 0.3 adds, as `Fitted.predict` writes them.
INTERVAL_COLUMNS = ("prediction_interval_low", "prediction_interval_high")
NEW_COLUMNS = (*INTERVAL_COLUMNS, "prediction_set", "decision", "uncertain_because")
# describe's parts 0.3 adds, by the Artifact ids its Report cites: any one will do.
DESCRIBE_PARTS = {
    "the Gaussian graphical model": (GGM_ID,),
    "unusual rows": (UNUSUAL_ROWS_ID,),
    "drift": (PSI_PARTS_ID, PSI_YEARS_ID),
}
# The opening of the Report's sentence when the two runs read different Clean datasets or
# split their rows differently, so no paired difference can be made.
NOT_PAIRED = "can't be compared row by row"
# The task counts 0.2 left, before 0.3 adds 2 to 4 to each file.
TASKS_BEFORE_0_3 = {MODELS_AFTERWARDS.stem: 6, DESCRIBE_AND_COMPARING.stem: 6}


def text_of(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def passages_of(path: Path) -> list[str]:
    """A file's paragraphs, bullets and table rows, each with its wrapped lines joined."""
    pieces = re.split(r"\n\s*\n|\n(?=- |\d+\. |\| )", text_of(path))
    return [" ".join(piece.split()) for piece in pieces]


def passages_naming(path: Path, name: str) -> list[str]:
    return [passage for passage in passages_of(path) if name in passage]


def tasks_of(stem: str) -> list[copilot_eval.Task]:
    task_file = ROOT / copilot_eval.TASKS / f"{stem}.toml"
    return copilot_eval.tasks_from_text(task_file.read_text(encoding="utf-8"), task_file.name)


def tasks_added(stem: str) -> list[copilot_eval.Task]:
    """The tasks after the ones 0.2 left, by the number ending each id."""
    return [task for task in tasks_of(stem) if int(task.id[-2:]) > TASKS_BEFORE_0_3[stem]]


def shown_text(task: copilot_eval.Task) -> str:
    """What a task shows Copilot: its request and any Report text."""
    return f"{task.prompt}\n{task.report}"


# File 10, a run's models afterwards.

@pytest.mark.parametrize("column", NEW_COLUMNS)
def test_models_afterwards_names_each_new_column_of_the_prediction_table(column: str) -> None:
    assert f"`{column}`" in text_of(MODELS_AFTERWARDS), column


def test_the_toolbox_writes_each_column_the_file_is_held_to() -> None:
    # A guard on this file's own names: predict's documented columns, which file 10 teaches.
    written = FittedModel.predict.__doc__ or ""
    assert all(f"`{column}`" in written for column in NEW_COLUMNS)


def test_models_afterwards_words_the_interval_as_a_prediction_interval() -> None:
    passages = passages_naming(MODELS_AFTERWARDS, INTERVAL_COLUMNS[0])
    assert any("prediction interval" in passage.lower() and "coefficient" in passage.lower()
               for passage in passages), passages


def test_models_afterwards_says_a_decision_comes_from_the_stated_costs() -> None:
    passages = passages_naming(MODELS_AFTERWARDS, "`decision`")
    assert any("cost" in passage.lower() for passage in passages), passages


def test_models_afterwards_explains_the_pooled_interval_reason() -> None:
    passages = passages_naming(MODELS_AFTERWARDS, "`uncertain_because`")
    assert any("pooled" in passage.lower() for passage in passages), passages


def test_models_afterwards_new_tasks_cover_the_interval_or_set_the_decision_and_pooling(
) -> None:
    shown = [shown_text(task) for task in tasks_added(MODELS_AFTERWARDS.stem)]
    assert any(column in text for text in shown
               for column in (*INTERVAL_COLUMNS, "prediction_set")), shown
    assert any("decision" in text for text in shown), shown
    assert any("uncertain_because" in text and "pooled" in text for text in shown), shown


# File 11, describe and comparing runs.

@pytest.mark.parametrize("part", DESCRIBE_PARTS)
def test_describe_and_comparing_teaches_each_part_0_3_adds_to_describe(part: str) -> None:
    text = text_of(DESCRIBE_AND_COMPARING)
    assert any(artifact in text for artifact in DESCRIBE_PARTS[part]), part


def test_describe_and_comparing_teaches_the_paired_difference_on_validation_rows() -> None:
    passages = [passage for passage in passages_of(DESCRIBE_AND_COMPARING)
                if "paired difference" in passage.lower()]
    assert any("Validation" in passage and "flattering" in passage for passage in passages), (
        passages)


def test_the_toolbox_writes_the_sentences_the_file_is_held_to() -> None:
    # A guard on this file's own words: the caveat and the not-paired sentence are the Report's.
    source = Path(comparing.__file__).read_text(encoding="utf-8")
    assert "slightly flattering" in comparing.PAIRED_CAVEAT
    assert NOT_PAIRED in source


def test_describe_and_comparing_gives_the_sentence_when_no_paired_difference_can_be_made(
) -> None:
    passages = passages_naming(DESCRIBE_AND_COMPARING, NOT_PAIRED)
    assert passages
    assert any("Clean dataset" in passage and "Split" in passage for passage in passages), (
        passages)


def test_describe_and_comparing_new_tasks_cover_describe_the_pair_and_no_pair() -> None:
    shown = [shown_text(task) for task in tasks_added(DESCRIBE_AND_COMPARING.stem)]
    artifacts = [artifact for found in DESCRIBE_PARTS.values() for artifact in found]
    assert any(artifact in text for text in shown for artifact in artifacts), shown
    assert any("paired difference" in text.lower() for text in shown), shown
    assert any(NOT_PAIRED in text for text in shown), shown


# Both files.

@pytest.mark.parametrize("path", [MODELS_AFTERWARDS, DESCRIBE_AND_COMPARING],
                         ids=lambda path: path.name)
def test_neither_file_names_a_planning_record(path: Path) -> None:
    assert PLANNING_RECORD.findall(text_of(path)) == []


@pytest.mark.parametrize("path", [MODELS_AFTERWARDS, DESCRIBE_AND_COMPARING],
                         ids=lambda path: path.name)
def test_two_to_four_new_tasks_in_each_file_s_set_some_held_out(path: Path) -> None:
    added = tasks_added(path.stem)
    assert 2 <= len(added) <= 4, [task.id for task in added]
    assert "held_out" in {task.split for task in added}
