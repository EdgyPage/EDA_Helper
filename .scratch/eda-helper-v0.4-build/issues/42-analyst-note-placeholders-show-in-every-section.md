# Analyst note placeholders show in every section

Type: task
Status: open
Blocked by: 41

## What to build

The user, 2026-12-11: "Make analyst comment blocks obvious with placeholder text." They are
about to read an example Report to give feedback on it and want to see at a glance where their
own words go.

Today each Report section's "Your note" slot (`report.py`'s `_note_slot_html`, class
`note-slot`) shows only when the page is opened at `report.html#notes`, by a `:target` rule;
otherwise a section with no note shows nothing of where a note goes.

- **On screen, every section with no Analyst note shows an obvious placeholder block** where its
  note would go: the same place and box as a written note (`analyst-note`'s dashed edge), muted
  and labelled as a placeholder so no reader takes it for a finding, with placeholder text that
  says what to write and where, for example: "Analyst note: add your explanation of this
  section here. Write it in notes.md, in this run's folder, under `## <section id>`; the next
  run.go() shows it here." Keep naming the section's id and the file, as the slot does now.
- **A section with a note shows the note** (as now) and no placeholder.
- **Printing leaves the placeholders out** (`@media print`), so a printed or PDF Report shows
  only the notes the analyst wrote. Written notes still print.
- `report.html#notes` keeps working as a link (the Dashboard and the README may point at it),
  but the page needs no `:target` rule to show the placeholders; one way to show them, not two.
- The Graph request notes (`## graph:<id>` under a requested graph) get the same placeholder
  where the Report shows a requested graph with no note, if the Report already gives such a
  graph a note's place; don't add a new place.
- Every Report kind that uses `report.py`'s page (explore, effects, periods, describe,
  experiment, forecast, prepare's if it has sections) gets this through the one shared helper.

## Files

- `eda_helper/report.py`: `_note_slot_html`, the CSS for `.note-slot`/`.analyst-note`, the
  `#notes` wrapper.
- `tests/toolbox/test_report.py`: `test_each_section_has_a_your_note_slot_naming_its_id` and the
  tests beside it that hold the `:target` rule, changed to the new behaviour.
- `docs/main-readme.md` and the Statistics guide only where they describe the slot showing at
  `#notes` only; the Copilot files only where they say so (grep `#notes` and "Your note").
- `CHANGES.md`: one line under the version's notes.

## Done when

- Tests, written first, show: a section with no note has a visible placeholder naming its id
  and `notes.md`; a section with a note shows the note and no placeholder; the print rule hides
  placeholders and not notes; no `:target` rule is needed.
- The tests near the change pass.
- The code review has run with this ticket as its spec.
- The beginner reader has read a Report with placeholders and its report is linked here (a
  Report's wording changes).
