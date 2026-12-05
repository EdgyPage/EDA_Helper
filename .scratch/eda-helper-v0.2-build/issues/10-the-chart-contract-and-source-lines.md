# The Chart contract and a Source line on every fixed graph

Type: task
Status: resolved
Blocked by: 03, 04, 05, 07, 08

## What to build

- **`Chart` as a record** (D04 Q4): `Chart` becomes a record in the one spelling, with the
  fields a chart can't be built without: a title, both axis titles with units, a legend where
  it shows two series or more, and a Source line.
- **`report.add_figure` refuses** a Chart whose Source line is empty, or which has two series
  or more and no legend (a bug in the code, so `ValueError`).
- **Every fixed graph of the four Workflows** (D14, D01 Q15) gets its automatic title, "Y by
  X" or "Y by X, by G"; axis titles with units, from each Target's `units` (v1b-56); a legend
  at two series or more; and its Source line, built with `records`' Source line (ticket 03),
  under the graph and in the standalone SVG's `<desc>`.
- **The test** (`tests/toolbox/test_chart_contract.py`): it builds every fixed graph of the
  four Workflows' Reports and checks each SVG has a `<title>`, both axis titles, a `<desc>`
  equal to its Source line, and a legend at two series or more. Ticket 33 extends it to the
  Graph menu's kinds.
- `page.data_table` gains what ticket 07's Comments ask for, if anything.

## Files

- `eda_helper/charts_distributions.py`, `charts_findings.py`, `suite_control_charts.py`,
  `artifacts.py` (the SVG's `<desc>`), `report.py` (`add_figure`), `page.py` (only for 07's
  note)
- `eda_helper/steps_prepare.py`, `steps_explore.py`, `steps_periods.py`, `steps_effects.py`,
  `report_prepare.py`, `report_explore.py`, `report_periods.py`, `report_effects.py` (each
  graph's Source line)
- `tests/toolbox/test_chart_contract.py` (new), and the changed files' tests

## Implements

D04 Q4; D14 (title, axes, legend, Source line); D01 Q15.

## Done when

- The chart test passes on every fixed graph, and fails on a planted chart with no Source
  line, no axis title, or two series and no legend.
- Every Report on the example passes `report_checks` and stays under 5 MB.
- The beginner reader reads a rendered Report's graphs, titles and Source lines.
- The Definition of done; nothing that ships names a planning record.

## Comments

**Seams tested (tdd).** `tests/toolbox/test_chart_contract.py` builds 13 fixed graphs of the
four Workflows' Reports, every chart function the Reports call: the histogram (from its bins,
and a date's), level counts from codes and from counts, the association heatmap, the Segment
gaps, model errors, effects, effect sizes, the control chart, the Periods' timeline, the
distance heatmap and the Causal graph. It holds each one's `<title>` first, its `<desc>`
second and equal to its Source line, both axis titles, a "Y by X" title, a legend at two series
or more, and the Source line's run, data, columns, rows and step. Planted charts with no
`<desc>`, no axis title, or two series and no legend fail it, and `report.add_figure` refuses
the first and last (`ValueError`). Each Workflow's Report test runs the same check on every
figure of its example run (`report_contract_problems_in`), the Source line under the graph
held to the `<desc>`. Also: `page.figure` ends its caption with the Source line;
`page.data_table` takes `HtmlCell` cells, row classes and a table class (a wrong count of row
classes is a `ValueError`); a standalone SVG keeps `<title>` and `<desc>` as its first
children, its `<style>` after them; `report.run_name_of` and `report.drawn_from`.

**What changed.**
- `Chart` (already a frozen record) gains `x_title`, `y_title`, `series`, `legend` and
  `source_line`, all required. Every chart function takes a `DrawnFor` (the run, the data it
  read, the step, each Target's units) and builds its Source line with `source_line_of`,
  which calls `records.source_line_text`. The SVG writes it as its `<desc>`; `page.figure`
  writes it under the graph, at the end of its caption, which the Report's CSS
  (`report.REPORT_CSS`) puts on its own line. The rule is in the Report's CSS, not the page
  module's, as the committed Dashboard page is built with the page module's CSS and would go
  out of date.
- Titles in D14's form: "Rows by minutes", "order_value by distance_km", "Median miss and
  90th-percentile miss of minutes by model, on the Validation part", "Change in delivery_days
  by Node's exposure, by Causal graph", "Distance by week, by other week". Each graph has
  both axis titles; one that draws a Target with units in the Objective says them ("minutes,
  in minutes", a control chart's "mean, in minutes"), through `in_units_of`.
- A legend (`legend_marks`): only the distance heatmap draws two series (the proposed Periods'
  boundaries, solid, and the runner-up's, dashed); its old sentence of words is now a legend
  with each line's own mark. Panels side by side, each under its own heading, count as one
  series.
- `report.ReportLinks` gains `run`, `datasets`, `units` and `made_by` (the step that made each
  Artifact), and `report.drawn_from(links, artifact_id)` gives a graph drawn from a step's
  Artifact its `DrawnFor`. Each `report_*` call site passes it.
- The Test ledger is built by `page.data_table` now (`HtmlCell`s with the `n` and `method`
  classes, `ledger-row` / `ledger-row numbers` row classes, the `ledger` table class), which
  07's Comments asked of `data_table`: `report.py` writes no `<table` of its own.

**Choices.**
- Rows left out where a graph can't know: a graph that sums its rows up (the dots, the
  timeline, the distance heatmap, effects) counts the rows it was given and 0 left out; the
  association heatmap counts the pair with the most rows and, left out, the most any pair
  lacked of them; the Causal graph draws no rows (0 and 0), and its data names the graph's
  version after the run's datasets.
- The Causal graph is a diagram: it has one axis title, across ("Node, in time order"), and an
  empty `y_title`, which the `Chart` docstring and the test (`DIAGRAMS`) say. "Both axis
  titles" would put a meaningless title up its side; **the user's call** whether that stands.
- The Report's legend check reads each chart's own `series` (in `add_figure` and the contract
  test over every fixed graph); the Report-level check can't count series from the SVG, so it
  holds the title, `<desc>`, axis titles and the Source line under the graph.

**Left for the user: the run folder's name.** The Report is handed the Run file's sections,
the steps' results and the Study folder, but not its run folder's name, and `run.py` is not in
this ticket's Files. `report.run_name_of` reads it from a `run_folder` section
(`report.RUN_FOLDER_SECTION`) and says "this run" until the runner writes one, so every real
Report's Source lines now read "Source: this run; ...". The fix is one line in
`run._write_report`: add `RUN_FOLDER_SECTION: run_folder.name` to the `sections` it hands the
Report (ticket 14, which owns `run.py` next, or the stage merge). A test pins both readings.

**For ticket 14 (and 09).** The Study overview's table in `run.py` (`<table` with the run
names and their `<br>`) is still hand-built. `page.data_table` can build it now: each cell an
`HtmlCell` for the line breaks. Until then 09's "an HTML `<table` only in `page.py`" test will
find it there.

**For CHANGES.md.** Every graph's title now reads "Y by X" (or "Y by X, by G"); each has both
axis titles, a Target's with its units where the Run file names them; the distance heatmap has
a legend for its two kinds of line; and every graph has a Source line under it, also kept in
its SVG file's description, naming the run, the data, the columns, the rows drawn and left
out, the step that drew it and its Artifact id.

**Rows for the one-function table.**

| Task | Function (tickets) |
|---|---|
| A graph's Source line, from what it is drawn for | `charts_distributions.source_line_of` (03, 10) |
| A column's axis title, with a Target's units | `charts_distributions.axis_title_of` (10) |
| Any axis title in a column's units ("mean, in minutes") | `charts_distributions.in_units_of` (10) |
| An axis title turned up a graph's side | `charts_distributions.side_title` (10) |
| A graph's legend, one mark and its words a line | `charts_distributions.legend_marks` (10) |
| What a graph drawn from a step's Artifact is drawn for | `report.drawn_from` (10) |
| The run's name a Source line gives | `report.run_name_of` (10) |
| A table cell given as HTML, with its class | `page.HtmlCell` (07, 10) |

**Code review** (fixed point ceae489, `review-standards` and `review-spec` on sonnet).
- Standards, fixed:
  - The one-function rows above were missing; they are written now.
  - ", in {units}" was written three times; now one function, `in_units_of`, which
    `axis_title_of`, the control chart and the model errors' histogram call.
  - `report.drawn_for`, which shared its name with the keyword it fills, is now
    `report.drawn_from`.
  - `report.RUN_FOLDER`, too close to `run.RUN_FOLDER_PATTERN`, is now `RUN_FOLDER_SECTION`.
  - The heatmap's two `... if len(matrix) else 0` are now one plain `if`; a missing space is
    fixed.
- Standards, answered:
  - `HtmlCell.html` names what the field holds. `page.py`'s `html` module is used only as
    `html.escape`, and a field can't shadow it.
  - The Test ledger's move to `page.data_table` is what this ticket's last bullet asks
    (07's Comments), and it is named above.
  - The smells are judgement calls, left as they are:
    - x_title, y_title, series and source travel together because they are `Chart`'s own
      fields;
    - `_bands_svg`'s and `_boxes_svg`'s pairs were already pairs;
    - `side_title`'s `length` is passed by four callers.
- Spec, fixed: the run name's fallback is pinned by a test and recorded above, for ticket 14.
- Spec, answered:
  - No per-column class: 07 asked for one only for the ledger's `n` and `method` cells, which
    a cell's class covers.
  - The Study overview stays in `run.py`, outside the Files; it is recorded for 14 and 09.
  - `suite_control_charts.py` and the `steps_*.py` needed no change: the Reports draw every
    graph from the steps' tables, and each step's name reaches the Source line through
    `ReportLinks.made_by`.
  - The legend check on a whole Report: answered under Choices.
  - The Causal graph's one axis title is the user's call.

**Beginner reader** (`beginner-reader` on opus, over example Reports' graphs:
[report](../reports/10-beginner-reader.md)). One finding was fixed here: axis titles cut with
no way to read them whole. Every x axis now cuts its title to its width and gives the whole
title as its tooltip, as the side titles do. The rest is for the user:
- what "rows drawn" and "left out" should count for a graph of summaries (the association
  heatmap's "left out" is the most any pair lacked, which reads as rows past the total; a
  timeline's "left out: 0" sits beside a caption that names a cut week);
- titles repeated across Segments;
- step names in snake_case;
- axis titles that name the Target rather than the measure drawn;
- "Source: this run" in a standalone SVG file.

**Suites.** Report sizes change (a Source line under every figure), so the whole suite ran:
`pytest --full -n 4` after the last code edit, 3517 passed, 1 skipped (the million-row memory
test, which runs only on CI's Linux), in 10 minutes, `tests/repo` included. Each Report test's
own 5 MB bound and `report_checks` pass. The first `--full` run found two things, both fixed:
an explore test's model-errors title pattern for a category Target ("of priority = High by
model"), and the committed Dashboard page going out of date when the Source line's CSS rule
was in the page module's CSS (it is in the Report's now).

## Answer

Done. Every fixed graph of the four Workflows' Reports now has a "Y by X" title, both axis
titles (a Target's with its units; the Causal graph, a diagram, has one), a legend at two
series or more (the distance heatmap's), and a Source line built with `records`' Source line,
in its SVG's `<desc>` and under the graph. `Chart` carries them as required fields, and
`report.add_figure` refuses a chart with no Source line, or two series and no legend.
`tests/toolbox/test_chart_contract.py` holds the contract on 13 fixed graphs and planted
breaks, and each Workflow's Report test holds it on every figure of its example run.
`page.data_table` gained `HtmlCell`, row classes and a table class, and builds the Test
ledger. Left for the user: the run folder's name, which needs one line in `run.py` (ticket
14); whether the Causal graph's one axis title stands; and the beginner reader's advisory
findings on what "rows drawn" and "left out" count for a graph of summaries.
