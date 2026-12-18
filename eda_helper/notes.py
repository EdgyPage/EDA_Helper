"""Analyst notes: the text a person writes beside a part of a Report, read from and written to
the run's own file of notes.

The file, NOTES_FILE in the run's folder, is a markdown file the person edits in Jupyter's
text editor or any other: one `## <id>` heading per Report section, the note under it, which the
Report shows as typed, its markdown not rendered. The first `go()` that writes a Report writes
the file and, on each later run, adds a heading for each section the Report gained, at the
file's end, never changing a character of what is there. A heading may also name a Graph
request by its id, such as `## graph:box-delivery_days-by-site`, which the person adds; the
note under it shows under that graph. A graph the Report draws on its own takes no note of its
own. A heading whose section or request is no longer in the Report stays, with its note, and
the Report doesn't show it. Each page of the Report lists its sections with no note yet in one
control, each by its label beside its heading.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from . import page

NOTES_FILE = "notes.md"
# What starts a heading line: a note's own `###` heading is part of its text.
HEADING = "## "
NOTE_LABEL = f"Analyst note from {NOTES_FILE}. These are the analyst's own words."
# The words of a page's one control for its sections with no Analyst note yet, so an empty note
# shows once a page rather than as a box in each section: its opening and closing, around one
# line a section, so its size is theirs plus each line's.
_NOTE_CONTROL_START = (
    '<div class="note-slot"><p class="note-label">Analyst notes not written yet</p>'
    f"<p>To add a note, open {NOTES_FILE} in this run's folder and write it on the lines under "
    "its section's heading. Copy the heading exactly as it is listed below, ## and all: it is "
    f"the section's id in {NOTES_FILE}, not its label on this page. Every heading is in "
    f"{NOTES_FILE} already except a requested graph's, ## graph: and its id, which you add at "
    "the end of the file. A graph the Report draws on its own takes no note of its own. The "
    "next run.go() shows each note in its section. This page's sections with no note yet, each "
    "by its label, then its heading:</p><ul>")
_NOTE_CONTROL_END = "</ul></div>"
_NOTE_CONTROL_BYTES = len(f"{_NOTE_CONTROL_START}{_NOTE_CONTROL_END}".encode())


@dataclass(frozen=True, kw_only=True)
class NoteSection:
    """A section's stable identity, independent of its display heading and page."""

    topic: str
    section: str

    def note_id(self) -> str:
        """The section's id in NOTES_FILE: its Topic's key, then its own, which is local to
        the Topic."""
        return f"{self.topic}.{self.section}"


def note_html(note: str) -> str:
    """The person's `note`, shown as typed: its text escaped, its markdown not rendered."""
    return (f'<div class="analyst-note"><p class="note-label">{page.escaped_text(NOTE_LABEL)}'
            f'</p><p class="note-text">{page.escaped_text(note)}</p></div>')


@dataclass(frozen=True, kw_only=True)
class EmptyNote:
    """A section of a page that takes an Analyst note and has none yet: its `label`, as the page
    shows it, and its `note_id`, its heading's id in NOTES_FILE."""

    label: str
    note_id: str

    def item(self) -> str:
        """Its line in the page's note control: its label, then its heading in NOTES_FILE."""
        heading = page.escaped_text(f"{HEADING}{self.note_id}")
        return f"<li>{page.escaped_text(self.label)}: <code>{heading}</code></li>"


def note_control(empty_notes: list[EmptyNote]) -> str:
    """A page's one control for its sections with no Analyst note yet, `empty_notes`: it says
    how to write a note in NOTES_FILE and lists each section by its label beside the exact
    heading to write; nothing where every section's note is written."""
    if not empty_notes:
        return ""
    items = "".join(empty_note.item() for empty_note in empty_notes)
    return f"{_NOTE_CONTROL_START}{items}{_NOTE_CONTROL_END}"


def note_control_growth(empty_note: EmptyNote | None, empty_notes: list[EmptyNote]) -> int:
    """What `empty_note` adds, in UTF-8 bytes, to the note control of a page whose empty notes
    so far are `empty_notes`: its line, and the control's own words where it is the page's
    first; nothing where it is None, a section whose note is written or that takes none."""
    if empty_note is None:
        return 0
    words = 0 if empty_notes else _NOTE_CONTROL_BYTES
    return len(empty_note.item().encode()) + words


def add_note_headings(path: Path, section_ids: list[str]) -> None:
    """Add to the notes file at `path` a heading, with an empty line under it, for each of
    `section_ids` it has none for, in their order; written the first time, appended after.
    The file's text is never changed, its line endings included. A file that holds every
    heading already is left as it is, and with no ids and no file, no file is written."""
    text = _text_of(path)
    held = {heading for heading, _ in _notes_in(text)}
    added = [section_id for section_id in dict.fromkeys(section_ids) if section_id not in held]
    if not added:
        return
    newline = "\r\n" if "\r\n" in text else "\n"
    # A last line with no line ending gets one, so the first heading starts a line.
    ending = ""
    if text and not text.endswith(("\n", "\r")):
        ending = newline
    headings = "".join(f"{HEADING}{section_id}{newline}{newline}" for section_id in added)
    with path.open("a", encoding="utf-8", newline="") as notes_file:
        notes_file.write(ending + headings)


def read_notes(path: Path) -> dict[str, str]:
    """Each note in the notes file at `path`, by the id its heading names, as the person wrote
    it but for the blank lines around it; a heading with nothing under it holds no note, and
    with no file there are no notes. Text before the first heading is no note. A heading
    written twice holds both its notes, a blank line between."""
    found: dict[str, str] = {}
    for heading, lines in _notes_in(_text_of(path)):
        note = "\n".join(_without_blank_ends(lines))
        if note == "":
            continue
        found[heading] = f"{found[heading]}\n\n{note}" if heading in found else note
    return found


def _text_of(path: Path) -> str:
    """The notes file at `path` as written, its line endings kept and an editor's byte order
    mark dropped; empty where there is no file."""
    if not path.is_file():
        return ""
    with path.open(encoding="utf-8-sig", newline="") as notes_file:
        return notes_file.read()


def _notes_in(text: str) -> list[tuple[str, list[str]]]:
    """Each heading's id in the notes `text`, with the lines under it up to the next heading;
    the lines before the first heading belong to none."""
    blocks: list[tuple[str, list[str]]] = []
    for line in text.splitlines():
        if line.startswith(HEADING):
            blocks.append((line[len(HEADING):].strip(), []))
        elif blocks:
            blocks[-1][1].append(line)
    return blocks


def _without_blank_ends(lines: list[str]) -> list[str]:
    """`lines` without the blank lines at their start and end."""
    non_blank = [number for number, line in enumerate(lines) if line.strip()]
    if not non_blank:
        return []
    return lines[non_blank[0]:non_blank[-1] + 1]
