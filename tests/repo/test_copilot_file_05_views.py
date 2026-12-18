"""Copilot file 05, `copilot/05-reading-a-report.md`, teaches the Report views
(report-readability build ticket 11, D42).

A Report page is read in Brief, Decide or Evidence, switched in place from the page's view
bar; every Principal finding and Headline says where its detail is (D37's pointer); and a
link names the view it opens in. File 05 teaches all three, in the page's own words. If it
outgrows the editing limit it is split, never cut: the views may be taught in a file 05 names
to load beside it, so the teaching is read across 05 and the files it names, and 05 itself
still names each view and still routes where it did.

The checks every Copilot file keeps (its header's version, at most 9,000 characters, the
instruction rules' shape, no banned wording) run over the whole folder in
`test_copilot_files.py`, and every task's good answer passes in `test_copilot_eval.py`. This
file pins what the views add, and that the tasks ask for it, in dev and in held-out.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

import copilot_eval
from eda_helper.page import VIEW_SHOWS, VIEWS

ROOT = Path(__file__).resolve().parents[2]
COPILOT = ROOT / copilot_eval.COPILOT
TASKS = ROOT / copilot_eval.TASKS
READING_A_REPORT = COPILOT / "05-reading-a-report.md"
# A Copilot file named in another: by its file name, or as "file NN".
NAMED_FILE = re.compile(r"\b(\d\d)-[a-z0-9-]+\.md\b|\bfile (\d\d)\b")
# The files file 05 routes to before the views were added; a split keeps every route.
ROUTES = ("06", "08", "09", "15", "18")
# What the page shows: the view bar's label, the line under a finding in Decide, the opening
# of a pointer's sentence, and the address a link to a view carries.
VIEW_BAR = "View:"
WHERE_TO_LOOK = "Where to look"
POINTER = "See the"
VIEW_LINK = "?view="
VIEW_NAMES = tuple(view.title() for view in VIEWS)


def text_of(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def numbers_named(text: str) -> set[str]:
    return {by_name or by_number for by_name, by_number in NAMED_FILE.findall(text)}


def family_paths() -> list[Path]:
    """File 05 and each Copilot file it names, which a split's new file is among."""
    named = sorted(numbers_named(text_of(READING_A_REPORT)) - {"05"})
    return [READING_A_REPORT, *(path for number in named
                                for path in sorted(COPILOT.glob(f"{number}-*.md")))]


def teaching_text() -> str:
    return "\n".join(text_of(path) for path in family_paths())


def family_tasks() -> list[copilot_eval.Task]:
    tasks = []
    for path in family_paths():
        task_file = TASKS / f"{path.stem}.toml"
        if task_file.is_file():
            tasks += copilot_eval.tasks_from_text(text_of(task_file), task_file.name)
    return tasks


def explanations_where(found) -> list[copilot_eval.Task]:
    """The Report explanation tasks of file 05's family whose prompt or Report `found`
    accepts."""
    return [task for task in family_tasks() if task.kind == "report_explanation"
            and found(f"{task.prompt}\n{task.report}")]


def splits_of(tasks: list[copilot_eval.Task]) -> set[str]:
    return {task.split for task in tasks}


def names_a_view(text: str) -> bool:
    return any(re.search(rf"\b{name}\b", text) for name in VIEW_NAMES)


# What file 05 teaches.

@pytest.mark.parametrize("name", VIEW_NAMES)
def test_file_05_names_each_report_view(name: str) -> None:
    assert re.search(rf"\b{name}\b", text_of(READING_A_REPORT)), name


def test_file_05_uses_the_glossary_s_word_report_view() -> None:
    assert "Report view" in text_of(READING_A_REPORT)


@pytest.mark.parametrize("view", VIEWS)
def test_each_view_is_taught_by_what_the_page_says_it_shows(view: str) -> None:
    assert VIEW_SHOWS[view].lower() in teaching_text().lower(), view


def test_switching_views_is_taught_from_the_view_bar() -> None:
    text = teaching_text()
    assert VIEW_BAR in text
    assert "switch" in text.lower()


def test_every_view_is_taught_to_hold_the_same_principal_findings() -> None:
    assert "Principal finding" in teaching_text()


def test_the_pointer_to_a_finding_s_detail_is_taught() -> None:
    text = teaching_text()
    assert WHERE_TO_LOOK in text
    assert POINTER in text
    assert "Data packet" in text


def test_a_link_keeping_its_view_is_taught() -> None:
    text = teaching_text()
    assert VIEW_LINK in text
    assert re.search(rf"link[^.]*\{VIEW_LINK}|\{VIEW_LINK}[^.]*link", text), VIEW_LINK


@pytest.mark.parametrize("number", ROUTES)
def test_file_05_still_routes_where_it_did(number: str) -> None:
    assert number in numbers_named(text_of(READING_A_REPORT)), number


# Their tasks.

def test_tasks_explain_a_report_read_in_a_named_view() -> None:
    assert splits_of(explanations_where(names_a_view)) == {"dev", "held_out"}


def test_tasks_explain_a_finding_s_pointer_to_its_detail() -> None:
    found = explanations_where(lambda text: WHERE_TO_LOOK in text or POINTER in text)
    assert splits_of(found) == {"dev", "held_out"}


def test_a_task_asks_about_a_link_to_a_view() -> None:
    assert explanations_where(lambda text: VIEW_LINK in text)


# Build ticket 16 (11's leftovers): file 05, at the editing limit, split to make room.

# A Rule's line, by its id, to the next Rule or the end of its list.
RULE = r"^- \*\*{rule}\*\*(.*?)(?=^- \*\*|^\s*$|\Z)"
# A worked pattern: its heading and what follows, to the next heading.
WORKED = re.compile(r"^### W\d+:(.*?)(?=^#|\Z)", re.MULTILINE | re.DOTALL)


def rule_text(rule: str) -> str:
    found = re.search(RULE.format(rule=rule), teaching_text(), re.MULTILINE | re.DOTALL)
    assert found is not None, rule
    return " ".join(found.group(1).split())


def test_file_05_names_a_file_it_splits_into_beside_its_old_routes() -> None:
    added = numbers_named(text_of(READING_A_REPORT)) - {"05", *ROUTES}
    assert added, "File 05 names no file beside its old routes to load with it."


def test_r6_quotes_a_detectable_difference_only_where_the_report_gives_one() -> None:
    """T0502 failed on "it gives no detectable difference": R6 told the reply to quote one
    whether or not the Report gives it."""
    text = rule_text("R6")
    assert "detectable difference" in text, text
    assert re.search(r"\b(?:only )?(?:where|if|when) the Report (?:gives|states|shows)\b[^.]*"
                     r"detectable difference|detectable difference[^.]*\b(?:only )?"
                     r"(?:where|if|when) the Report (?:gives|states|shows)", text), text


def test_a_worked_pattern_answers_from_a_named_view() -> None:
    """11's Standards 2: a worked answer to a question about a Report view."""
    worked = WORKED.findall(teaching_text())
    assert any(names_a_view(text) for text in worked), [text[:60] for text in worked]
