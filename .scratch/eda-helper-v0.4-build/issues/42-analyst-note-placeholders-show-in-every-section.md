# Analyst note placeholders show in every section

Type: task
Status: resolved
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

## Comments

- Tests phase: `tests/toolbox/test_report.py` replaces the `:target` slot tests with
  `test_each_section_with_no_note_shows_a_placeholder_naming_its_id_and_notes_md`,
  `test_placeholders_show_on_screen_and_printing_leaves_them_out_not_the_notes`,
  `test_placeholders_need_no_target_rule_and_report_html_notes_still_links` and
  `test_a_requested_graph_with_no_note_shows_a_placeholder_naming_its_id`, at the seam of the
  shell's page (`report.report_page`, its `<style>`): a placeholder keeps the class `note-slot`,
  never `analyst-note`, and says "placeholder", "Analyst note", `notes.md` and its id; the
  screen CSS boxes `.note-slot` with a dashed edge and never hides it, `@media print` hides it
  and not `.analyst-note`; no `:target`. All four fail on the current slot. For the build:
  `copilot/09-graphs-and-notes.md:85` says the slot shows at `report.html#notes`.
- Implement phase: `report._note_html(note_id, note, *, of="section")` is now the one helper for
  a note's place, showing the note or, for none, a `div.note-slot` labelled "Analyst note
  placeholder" naming `## <id>` in `notes.md`; `_note_slot_html` and the `:target` rule are gone,
  `.note-slot` is boxed muted with the note's dashed left edge, and `@media print` hides it.
  Requested graphs pass `of="graph"`. Copilot R13 and `CHANGES.md` updated. Left undone, outside
  Files: `run.py`'s `go` docstring and `tools/copilot_tasks/09-graphs-and-notes.toml:21` still
  say to open `report.html#notes` to see ids (still works, no longer needed).
- Review fixes: Standards (b1) fixed: `_note_html`'s free-string `of` is now
  `noun: Literal["section", "graph"]`. (b2) declined: the name `_note_html` stays, since
  `docs/agents/standards.md`'s one-way table names `report._note_html` for "Showing an Analyst
  note in a Report" and the function still owns exactly that place (note or its placeholder);
  renaming would need that outside edit for no behaviour. (b3) declined: the class `note-slot`
  is what the tests phase's tests hold, and `#notes` still has linkers (`run.py`'s `go`
  docstring, `tools/copilot_tasks/09-graphs-and-notes.toml:21`) and a test holding it still
  links. (b4) holds already: the placeholder's heading uses `NOTE_HEADING`, imported from
  `notes.HEADING`, the runner's own constant. (b5) holds already: a requested graph's
  `artifact_id` carries `graph:`, the same key its note is looked up by. Spec: `docs/main-readme.md`,
  `docs/` and the guide have no `#notes` or "Your note" to change; `.analyst-note` also uses a
  4px dashed left edge, so the placeholder matches its box; the tests phase's four tests are
  unchanged by this phase and pass. Still left, outside Files: the `run.py` `go` docstring and
  the Copilot task toml telling the person to open `report.html#notes` to see ids (now visible
  plainly); the beginner reader's report link is the finish phase's.
- Wording phase: the beginner reader's report is
  [reports/42-beginner-reader.md](../reports/42-beginner-reader.md) (its scratchpad paths
  written as `<scratchpad>`). Fixed: stop 1, a graph's placeholder now says to add its
  `## graph:<id>` heading; stops 2 and 3, the label and text say "this whole section" or "this
  graph", so a section's box under its last graph or guide entry reads as the section's; stop
  5, "Your note on ... goes here: write it in notes.md"; stop 8, `CHANGES.md` names "the
  `notes.md` heading to write it under". For the user: stop 4 (`run.py`'s `go` docstring and
  `tools/copilot_tasks/09-graphs-and-notes.toml:21` still send the person to `#notes`, outside
  Files); stop 6 (the Run summary's id `run-times-and-versions` differs from its heading);
  stop 9 (making the placeholder bolder or `--open-edge`, a look the ticket set as muted);
  stops 2-3's placing (moving a section's box above its nested parts is structure, not wording).
- Finish phase: not committed. The suite never ran on this state of the code: the stale test map's
  `tools/test_map.py update` in the main checkout ran past the workflow's 40-minute limit, so no
  pytest summary exists (the old `suite.txt`, exit 5, is from an earlier run). "The tests near
  the change pass" stays unchecked until the near-change files run on this diff.
- **Finish** (2026-12-11, maintainer): the suite step stalled on the test map's update, so the finish ran the tests near the change by hand: `tests/toolbox/test_report.py`, `tests/toolbox/test_notes.py` and `tests/repo` pass. Two pointers the build left outside its Files are fixed here: `run.py`'s `go` docstring and `tools/copilot_tasks/09-graphs-and-notes.toml`'s good answer no longer send the person to `report.html#notes`; each says the placeholder box names the id. Left for the user from the reader: a bolder placeholder, the box's place above a section's graphs, and `run-times-and-versions` against its heading.
