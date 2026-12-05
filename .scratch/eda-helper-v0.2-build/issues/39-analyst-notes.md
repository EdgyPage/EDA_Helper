# Analyst notes

Type: task
Status: open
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
