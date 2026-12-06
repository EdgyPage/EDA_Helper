"""Analyst notes: the text a person writes beside a part of a Report, read from and written to
the run's own file of notes.

The file, NOTES_FILE in the run's folder, is a markdown file the person edits in Jupyter's
text editor or any other: one `## <id>` heading per Report section, the note under it, which the
Report shows as typed, its markdown not rendered. The first `go()` that writes a Report writes
the file and, on each later run, adds a heading for each section the Report gained, at the
file's end, never changing a character of what is there. A heading may also name a Graph
request by its id, such as `## graph:box-delivery_days-by-site`, which the person adds; the
note under it shows under that graph. A heading whose section or request is no longer in the
Report stays, with its note, and the Report doesn't show it.
"""

from __future__ import annotations

from pathlib import Path

NOTES_FILE = "notes.md"
# What starts a heading line: a note's own `###` heading is part of its text.
HEADING = "## "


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
