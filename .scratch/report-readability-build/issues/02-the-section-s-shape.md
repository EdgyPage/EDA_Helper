# A section's shape: Headline, How we know, one note, one graph

Type: task
Status: resolved
Blocked by: 01

## What to build

Every section has the same shape (D03, D05, D06, D41).

- `report_pages.Section` gains a Headline (from `report_claims`, or a plain label when the
  section has no single finding) and its essential graph: the graph that shows the number its
  Headline states, its interval drawn where it has one (D41). The rest stay behind Citation
  chips.
- `page.article` writes each section as its Headline, its finding, its graph, then How we
  know folded: method, provenance and caveats, the provenance in small monospace.
- An empty Analyst note shows once a page, as one control, not a box a section.
- D14's criteria 2 to 5 join the shared check.

## Files

- eda_helper/report_pages.py
- eda_helper/page.py (`article`, `figure`, `collapsed`, the CSS)
- tests/toolbox/report_checks.py
- tests for each

## Implements

D03, D05, D06, D41; D14 criteria 2 to 5 ([the decision log](../../report-readability/decisions.md), ADR 0003).

## Done when

- Each criterion's check passes on a planted page and fails on one that breaks it.
- Pages stay within ADR 0002's size budget: the build's end-to-end Reports' page sizes are
  compared to dev's before the change, and the comparison goes in the Comments.
- The Definition of done.

## Comments

- 2026-12-17, maintainer, from 01's beginner reader (stop 6): a Headline's pointer names a
  table or a Data packet file, never the section it opens, which would point to itself.
- 2026-12-17, tests phase: `test_page.py` (the new "A section's shape" block, the figure tests)
  pins `page.ArticleSection` (anchor, label, headline, finding, graph, how_we_know, provenance)
  through `page.article`: the Headline or plain label opens the section, the rail names it by
  its label, then finding, graph, How we know closed with the provenance last in a
  `.provenance` element, small monospace in `BASE_CSS`; `page.figure` folds its method and
  source line into its own closed How we know. `test_report_pages.py` pins `Section`'s
  `headline` (a `NumberClaim`, its pointer never a section), `graph`, `how_we_know`,
  `provenance`, `note_id` and `note` through `render_topic`: one `note-slot` control a page
  naming notes.md and that page's empty note ids, a written note as `analyst-note` in its
  section, and exact page sizes in the full shape; and D14 criteria 2 to 5 as
  `report_checks.sections_without_headline_in`, `topic_page_without_figure_in` (a
  `nothing-to-draw` mark passes), `unfolded_how_we_know_in` and `extra_note_controls_in`.
- 2026-12-17, tests phase, routine: `test_report.py`'s per-section placeholder tests now
  expect one control a page (D05), and its CSS test no longer asks a dashed box. For the
  builder: `report_history.py` and `report_gallery.py` put note slots into bodies and
  `report_overview.py` calls `article` with tuples (callers to update); tests reading a
  figure's source in its caption (`test_chart_contract.py`, `test_report_effects.py`,
  `test_report_explore.py`) will need their expectations moved; criteria 2, 4 and 5 can join
  `problems_in_report` now, criterion 3 waits for 07 to 10.
- 2026-12-17, implement phase: `page.ArticleSection` (with `html()`) is `article`'s one input
  and `page.how_we_know` the one writer of How we know (a `collapsed` "How we know", its
  provenance a `<p class="provenance">`, 12px monospace in `BASE_CSS`); `figure` folds its
  method (`figure-method`) and source line into its own, after its data table. `Section`
  gains `headline`, `graph`, `how_we_know`, `provenance`, `note_id` and `note`, refuses a
  Headline pointing at a section, and writes a written note last in its section via
  `notes.note_html`; `render_topic` writes one `note-slot` control after each page's article
  (`report_pages.note_control`, its bytes counted exactly in the page split). Choices left
  open: the control sits after the article and lists each empty note's `## id` heading.
  `report_checks` gains the four criteria; 2, 4 and 5 join `problems_in_report` per page.
- 2026-12-17, implement phase, routine: callers moved from tuples to `ArticleSection`
  (`report_overview.py`, `report_publish.py`, `report_share.py`, `tools/build_guide.py`,
  `tools/ci_history.py`, `tools/review_output.py`, `tests/repo/test_review_output.py`), and
  `report_history.py` and `report_gallery.py` now pass `note_id` and `note` to `Section`
  instead of note slots in bodies; figure source expectations moved from `figure-source` to
  `provenance` (`test_chart_contract.py`, `test_report_effects.py`, `test_report_explore.py`);
  `eda_helper/dashboard.html` and `eda_helper/guide.html` regenerated for the new CSS.
- 2026-12-17, implement phase, for the maintainer: `notes.attach_page_notes` and
  `note_html`'s placeholder branch have no Toolbox caller now (only `test_notes.py`), and the
  control's wording sits in `report_pages.py`; moving it into `notes.py` and removing the
  dead code is outside this ticket's Files.
- 2026-12-17, fix phase, routine: `test_report_gallery.py`'s saved-curve test now reads each
  note from `Section.note`, since the note no longer sits in the body; `ci-history/report.html`
  regenerated (`ci_history.history_page`) for the new `.provenance` rule in the shared CSS.
- 2026-12-17, review fixes: the Decision ids are gone from `page.py`'s and `report_pages.py`'s
  docstrings and comments, said in plain words; `ArticleSection.html` sets its heading in a
  statement; `page.how_we_know` is now `how_we_know_html`, and `Section.empty_note` is
  `unwritten_note_id`. Routine: `tools/build_guide.py` and `tools/ci_history.py` build their
  `ArticleSection`s directly, with no tuple stage; `eda_helper/guide.html` regenerated (its
  sources fingerprint), `ci-history/report.html` unchanged.
- 2026-12-17, review fixes, page sizes against dev (ADR 0002): each of the six cached example
  walks' runs (the walk cache's `example-<workflow>` builds, one fingerprint) rebuilt with
  `run.rebuild_report()` on dev's Toolbox at 8a7ef19 and on this change: the same 48 pages, no
  page split moved. Total and largest page, before -> after: describe 7 pages, 1318 -> 1319
  KiB, largest 884 -> 885; explore 13, 4196 -> 4196, largest 1800 -> 1800; periods 7, 2193 ->
  2192, largest 1638 -> 1637; effects 7, 318 -> 317, largest 126 -> 126; experiment 8, 762 ->
  763, largest 615 -> 615; forecast 6, 202 -> 200, largest 66 -> 66. Every change within
  +-1.4%: the one note control saves what the figures' How we know adds.
- 2026-12-17, review fixes, declined: `Section.body` keeps its name, since `ArticleSection`'s
  `finding` is `body` with the detail and its link, not the same value, and every Section caller
  names it; `note_id` and `note` stay two fields, the heading a section's note goes under and
  what is written there, two facts a section has apart; the gallery and the Topic pages each
  give a Section its own note (the gallery took its notes and wrote their HTML before too); no
  shared constructor for a finding-only section, since after the fix above each of the three
  Toolbox callers builds one or two sections by name; `_note_bytes` stays, since the page split
  counts every byte a page writes where its sections go, and the tests pin the exact sizes.
- 2026-12-17, review fixes, for the spec: no Toolbox section sets `headline`, `graph`,
  `how_we_know` or `provenance` yet: each Workflow's Headlines and essential graphs, D41's list
  of each section's choice and its check, and D14 criterion 3 in `problems_in_report` are 07 to
  10's (the map's rows and 07's What to build), which this ticket gives the shape. The note
  control's place (after the article) and its list of `## id` headings stay the open choice
  named above, for the beginner reader.
- 2026-12-17, review fixes, for the maintainer: `run.Run.go`'s docstring still says each
  section with no note shows a placeholder box naming its heading; it is one control a page
  now, and `run.py` is outside this ticket's Files.
- 2026-12-17, wording phase: the beginner reader's report is
  [reports/02-beginner-reader.md](../reports/02-beginner-reader.md) (saved verbatim but for its
  scratchpad and worktree paths, written as `<scratchpad>` and "the ticket's build worktree",
  since no tracked file may hold one). Fixed its wording stops: 2 (the note control says the
  list's lines are notes.md ids, not the page's titles, to copy exactly, and how to write a
  graph's line from the bold id its caption opens with), 5 and 12 (`Section`'s docstring, one
  line a field, `note_id` as the id on a `## <note_id>` line, what `detail` and `detail_href`
  do when space is short), 6 (the refusal and docstring say "never at a section", the rule the
  check holds), 7 (`how_we_know_html`'s parameter is `method_html`), 4 in the docstrings
  (`provenance` is called the Source line), 8's closing period (a figure's method line ends
  with one again), 10 (`page.py`'s module docstring lists the article's parts one a line) and
  11 (`ArticleSection`: the rail always names a section by its `label`). Routine:
  `eda_helper/dashboard.html` and `eda_helper/guide.html` regenerated. Left for the user, as
  they change what the page shows or what a sentence claims: 1, 3, 4's names, 8's folded
  limits and `western_electric_1`, 9, 13 and the "claim more than their numbers show" item.
