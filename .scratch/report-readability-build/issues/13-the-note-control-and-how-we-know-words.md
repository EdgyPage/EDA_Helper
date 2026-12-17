# 02's leftovers: the note control and How we know's words

Type: task
Status: open
Blocked by: 02

## What to build

02's beginner reader ([its report](../reports/02-beginner-reader.md)) found what 02's shape left
a reader stuck on. Each is the maintainer's call within D05, D37 and the glossary:

- **The note control** (stops 1 and 2). Each empty note is listed by its section's visible
  label beside the exact `## id` to write in notes.md, so a reader never has to decode
  `order_5f_value`. The control says plainly that the heading to write is that `## id`, and
  gives a graph's id where a graph's note is asked for. It stays one control a page (D05),
  after the page's content.
- **One name for the Source line** (stops 4 and 5). The glossary says to avoid "provenance":
  `page`'s `provenance` field, parameter and CSS class become `source_line`, and CONTEXT's How
  we know says "the Source line". One name for a section's label and one for its finding
  across `Section` and `ArticleSection`; one name and one escaping contract for the method in
  `how_we_know_html` and `figure` (stop 7).
- **The refusal** (stop 6) states its rule: a Headline points at a table or a Data packet
  file, not at a section.
- **The method lines** (stop 8) are sentences with their closing period, and name a run rule
  in words ("Western Electric rule 1, a point beyond the limits"), not by its id.
- **How we know at two scales** (stop 9): a figure keeps its own fold beside its graph, and the
  glossary's How we know says so: the fold of a section's method, and of each figure's.
- **Stale words** (stop 3): `run.Run.go`'s docstring, `report.py`'s "Analyst notes with their
  placeholders", CONTEXT's Source line ("the line under every graph", now folded), and
  `copilot/09-graphs-and-notes.md`'s two places that read a graph's id from its Source line.
- **Dead code** 02 left: `notes.attach_page_notes` and `note_html`'s placeholder branch have no
  caller. Remove them, and move the note control's words from `report_pages.py` into
  `notes.py`, which owns notes.
- The docstring rereads, stops 10 to 12: fix the three sentences.

Stop 13 (a Headline in an `h2` that says "See the table" with no link) and a Headline with no
how-sure line are 06's: see its Comments.

## Files

- eda_helper/notes.py
- eda_helper/report_pages.py (the note control only)
- eda_helper/page.py
- eda_helper/charts_findings.py (the run rule's words) and eda_helper/report_explore_control_charts.py if it writes them
- eda_helper/run.py, eda_helper/report.py (docstrings)
- CONTEXT.md (Source line, How we know)
- copilot/09-graphs-and-notes.md
- tests for each

## Implements

D05, D37; the glossary ([the decision log](../../report-readability/decisions.md), ADR 0003).

## Done when

- The note control lists each empty note by its visible label and its exact `## id`.
- No name, class or doc calls the Source line "provenance".
- `tools/copilot_eval.py`'s check passes on Copilot file 09.
- The beginner reader reads the control and the method lines; its report is linked here.
- The Definition of done.

## Comments
