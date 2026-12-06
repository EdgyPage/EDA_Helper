# Analyst notes

Type: task
Status: resolved
Blocked by: 36

## What to build

D17, D18 Q11 and D01 Q7:

- **`notes.md`** (D17 Q15, D18 Q11): `go()` writes it the first time, one `## <section id>`
  heading per Report section and an empty line under each; later it adds headings for new
  sections and never changes the person's text. Edited in the notebook or any text editor; the
  Dashboard doesn't edit notes in 0.2.
- **In the Report**: each note under its section, styled and labelled as the person's, never
  cited as evidence; a note may attach to a Graph request by its id (ticket 36), and a note under
  an id no longer requested stays in `notes.md` but doesn't show.
- **The editing view without scripts** (D18 Q11): opening `report.html#notes` shows each
  section's id and an empty "Your note" slot, by the CSS `:target` rule; plain `report.html`
  hides them.
- **Travel**: notes are carried in the Data packet; the Report is rebuilt with them without
  running a step (D01 Q7), as ticket 36's rebuild does.

## Files

- `eda_helper/notes.py`, `eda_helper/report.py`, `eda_helper/run.py`
- `tests/toolbox/test_notes.py` (new), `test_report.py`, `test_run.py`

## Implements

D17 Q15; D18 Q11; D01 Q7.

## Done when

- A note written under a section id shows there after `go()` with no step run; the person's text
  survives a later run that adds sections.
- `report.html#notes` shows the slots and plain `report.html` hides them, with scripts off (a
  test reads the CSS rule and the markup).
- No Citation points at a note; the Report passes `report_checks`.
- The note's label, the slots and `notes.md`'s seed: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase: `tests/toolbox/test_notes.py` (new) pins `notes.NOTES_FILE`, `notes.add_note_headings(path, section_ids)` and `notes.read_notes(path) -> {id: text}`; `test_report.py`'s "Analyst notes" tests pin `report_page` given the notes under `inputs.run_file[report.NOTES_SECTION]` (a note in its section or under its Graph request's figure as `.analyst-note` with a `.note-label`, escaped, never a claim or Citation, `report_checks` passing; a `.note-slot` naming each section's id with "Your note", hidden by CSS and shown by a `#notes:target` rule, one `id="notes"`); `test_run.py`'s "Analyst notes" tests pin `go()` writing `notes.md` from the contents rail's ids, the rebuild with no step run, new headings keeping the person's text, a dropped request's note kept but hidden, `packet/notes.md`, and the Report handed `NOTES_SECTION` whatever its Workflow reads.
- Implement phase: `notes.py` appends missing `## <id>` headings at the file's end in its own line endings (never rewriting the person's text; nothing written for no ids) and reads notes verbatim but for blank ends (a repeated heading's notes join); `report.py` takes `NOTES_SECTION = "analyst_notes"`, shows a note as `.analyst-note` (label "Your note, from notes.md: your words, not a result of this run", text escaped, `white-space:pre-wrap`, markdown not rendered) at the end of its section or after its requested graph's figure or link, puts a `.note-slot` in every section (one with a note too), wraps the article in the one `<div id="notes">` the `#notes:target` rule targets, and adds `section_ids_of(text)`, which reads the contents rail `page.article` writes (a reader beside the writer in `page.py` would be tidier, outside Files); `run.py` hands the notes to every Report, then adds headings and copies `notes.md` to `packet/notes.md`. A person's note holding a banned word would fail `report_checks`' wording check in a test; the page doesn't police their words.
- Outside Files (caller's expectation): `tests/toolbox/test_run.py::test_the_report_is_given_the_run_times_and_every_earlier_result` now expects `NOTES_SECTION` after `run_folder`; its stub renamed `given_report` so `report.NOTES_SECTION` is reachable.

**Rows for the one-function table**: new, "Reading a run's Analyst notes from `notes.md`": `notes.read_notes`; new, "Adding a run's missing note headings to `notes.md`": `notes.add_note_headings`; new, "Showing an Analyst note in a Report": `report._note_html`; new, "A Report page's section ids, as its contents rail links them": `report.section_ids_of`.

**Code review** (`review-standards` and `review-spec`).
- Standards, fixed: the rows above; `notes.md` is read one way, `notes._text_of` (line endings kept, a byte order mark dropped), by both `add_note_headings` and `read_notes`; `_notes_in` drops the lines before the first heading itself, so no `None` heading reaches a caller, and its list is `blocks`; `_without_blank_ends`' indexes are `non_blank`; the added line ending is a plain `if`; `test_notes.py`'s `PERSON_S_NOTE` is `PERSONS_NOTE`.
- Standards, answered (for ticket 51, which owns `page.py`): `section_ids_of` and its two patterns belong beside the rail's writer, `page.article`, so a change to the rail's markup changes its reader too; `page.py` is outside these Files and ticket 51's Comments are too, so the maintainer carries the note there. A Report function returning its section ids would avoid reading HTML back, but changes every Workflow's Report return, beyond this ticket.
- Standards, answered: a `notes.sync_notes` is declined: `notes.py` knows the notes file, not the Data packet, and copying into the packet is `run._write_report`'s layout, as each Artifact's write is. `NOTES_SECTION` follows `RUN_FOLDER_SECTION`'s runner-given pattern, as the reviewer says; a third such key would call for a `StepInputs` field.
- Spec, answered: reading the rail back is the coupling noted above; every Report page `page.article` writes has a rail, so a page with none gets no `notes.md` only where it has no section to note. A slot in Methods and the appendix is kept: each is a Report section the person may want to remark on, and the spec says one heading per Report section. The `.notes` import beside `.report` in `run.py` matches the file's unsorted local imports; no lint holds an order. The beginner reader and the Definition of done are later steps of this ticket.

**Beginner reader** (opus): [39-beginner-reader.md](../reports/39-beginner-reader.md). Fixed: the note's label is now "The analyst's note, from notes.md: their words, not a result of this run", so it reads right in a Report that travels (stop 4); `Run.go`'s docstring now says the first Report writes notes.md, to edit it in Jupyter's text editor or any other, that the ids aren't the headings the Report shows and how to add `#notes` to the address to see them, that a note under a heading naming no section doesn't show and nothing says so, the `## graph:<id>` form and where the id is on the Source line, that markdown isn't rendered, and to edit the run folder's notes.md and not the packet's copy (stops 2, 3, 5 to 9); `run.py`'s module docstring says which copy is live (stop 8); `notes.py`'s example id is `graph:box-delivery_days-by-site` and its double negatives are gone (stops 3, 12); `report.py`'s "doesn't show doesn't show" is reworded (stop 11). Left for the user: two kinds of "notes", the Run file's `notes` fields and notes.md (stop 1, `run_file.py`, `notebooks.py`, outside Files); a printout when `go` writes notes.md or finds a heading naming no section (stop 2); slots that may hide after a contents-rail click, since `:target` moves off `#notes` (stop 6); a preamble seeded at the top of notes.md (stop 10); `eda_helper/__init__.py`'s "everything else is an edit to a run's Run file", the Copilot files, docs and CHANGES.md naming notes.md (stop 13, outside Files); a word in `go`'s docstring that the Report shows a note's claims unchecked (the claim risk).
