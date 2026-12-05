# The Chart contract and a Source line on every fixed graph

Type: task
Status: open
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
