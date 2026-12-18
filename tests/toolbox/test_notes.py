"""Analyst notes, `eda_helper/notes.py`: the run's `notes.md`, one `## <section id>` heading
per Report section, which `go()` writes the first time and adds new sections' headings to,
never changing the person's text; and the notes read back from it, by id.

Each test writes a `notes.md` in `tmp_path`, as `go()` and a person in a text editor would.
"""

from __future__ import annotations

import inspect
from pathlib import Path

from eda_helper import notes

SECTIONS = ["summary", "targets", "target-minutes", "test-ledger"]
# A note as a person writes one: two paragraphs, a list, a line of its own markdown heading
# below the section's, and spacing of their own.
PERSONS_NOTE = ("The north site moved to a new depot in March.\n\n"
                 "- Ask Dana about the  March figures.\n"
                 "### Not a section\n"
                 "    indented, as I typed it")


def notes_file(tmp_path: Path) -> Path:
    return tmp_path / notes.NOTES_FILE


def headings_of(text: str) -> list[str]:
    """The section ids `text`'s `## ` headings name, in order."""
    return [line[3:].strip() for line in text.splitlines() if line.startswith("## ")]


def with_note(text: str, section_id: str, note: str) -> str:
    """`text` with `note` written under its heading for `section_id`, as a person would."""
    heading = f"## {section_id}\n"
    assert heading in text
    return text.replace(heading, f"{heading}{note}\n", 1)


def test_the_file_is_named_notes_md() -> None:
    assert notes.NOTES_FILE == "notes.md"


def test_the_first_time_it_writes_one_heading_per_section_with_an_empty_line_under_each(
        tmp_path: Path) -> None:
    path = notes_file(tmp_path)
    notes.add_note_headings(path, SECTIONS)
    text = path.read_text(encoding="utf-8")
    assert headings_of(text) == SECTIONS
    lines = text.splitlines()
    for section_id in SECTIONS:
        under = lines.index(f"## {section_id}") + 1
        assert under < len(lines) and lines[under] == ""
    assert notes.read_notes(path) == {}


def test_a_note_written_under_a_heading_is_read_back_by_its_id(tmp_path: Path) -> None:
    path = notes_file(tmp_path)
    notes.add_note_headings(path, SECTIONS)
    text = with_note(path.read_text(encoding="utf-8"), "targets", PERSONS_NOTE)
    path.write_text(with_note(text, "test-ledger", "One line."), encoding="utf-8")
    assert notes.read_notes(path) == {"targets": PERSONS_NOTE, "test-ledger": "One line."}


def test_a_later_run_adds_new_sections_headings_and_never_changes_the_person_s_text(
        tmp_path: Path) -> None:
    path = notes_file(tmp_path)
    notes.add_note_headings(path, SECTIONS)
    written = with_note(path.read_text(encoding="utf-8"), "summary", PERSONS_NOTE)
    path.write_text(written, encoding="utf-8", newline="\n")
    notes.add_note_headings(path, [*SECTIONS[:2], "graphs-you-asked-for", *SECTIONS[2:]])
    text = path.read_text(encoding="utf-8")
    assert f"## summary\n{PERSONS_NOTE}\n" in text
    assert headings_of(text).count("graphs-you-asked-for") == 1
    assert sorted(headings_of(text)) == sorted([*SECTIONS, "graphs-you-asked-for"])
    assert notes.read_notes(path) == {"summary": PERSONS_NOTE}


def test_the_same_sections_again_leave_the_file_as_it_was(tmp_path: Path) -> None:
    path = notes_file(tmp_path)
    notes.add_note_headings(path, SECTIONS)
    written = with_note(path.read_text(encoding="utf-8"), "targets", PERSONS_NOTE)
    path.write_bytes(written.encode("utf-8"))
    notes.add_note_headings(path, SECTIONS)
    assert path.read_bytes() == written.encode("utf-8")


def test_a_heading_for_a_section_no_longer_in_the_report_stays_with_its_note(
        tmp_path: Path) -> None:
    path = notes_file(tmp_path)
    notes.add_note_headings(path, SECTIONS)
    text = with_note(path.read_text(encoding="utf-8"), "target-minutes",
                     "Minutes are wall time.")
    path.write_text(text, encoding="utf-8")
    notes.add_note_headings(path, ["summary", "test-ledger"])
    assert "## target-minutes\nMinutes are wall time.\n" in path.read_text(encoding="utf-8")
    assert notes.read_notes(path) == {"target-minutes": "Minutes are wall time."}


def test_a_note_under_a_graph_request_s_id_is_read_by_that_id(tmp_path: Path) -> None:
    path = notes_file(tmp_path)
    path.write_text("## summary\n\n## graph:box-minutes-by-site\nThe east box is one week.\n",
                    encoding="utf-8")
    assert notes.read_notes(path) == {"graph:box-minutes-by-site": "The east box is one week."}


def test_a_note_s_own_blank_lines_around_it_are_left_out_and_its_heading_s_spaces_too(
        tmp_path: Path) -> None:
    path = notes_file(tmp_path)
    path.write_text("## summary   \n\n\nFirst line.\n\nSecond line.\n\n\n## targets\n\n",
                    encoding="utf-8")
    assert notes.read_notes(path) == {"summary": "First line.\n\nSecond line."}


def test_no_file_yet_reads_as_no_notes(tmp_path: Path) -> None:
    assert notes.read_notes(notes_file(tmp_path)) == {}


def test_a_file_edited_on_windows_reads_the_same(tmp_path: Path) -> None:
    path = notes_file(tmp_path)
    path.write_bytes(b"## summary\r\nWritten in Notepad.\r\n\r\n## targets\r\n\r\n")
    assert notes.read_notes(path) == {"summary": "Written in Notepad."}


def test_notes_holds_no_page_slots_that_nothing_calls() -> None:
    """02 left one note control a page: the slot each section had, and the placeholder that
    filled an empty one, have no caller, so they are gone. A note shows only once written."""
    assert not hasattr(notes, "attach_page_notes")
    assert set(inspect.signature(notes.note_html).parameters) <= {"note_id", "note"}
