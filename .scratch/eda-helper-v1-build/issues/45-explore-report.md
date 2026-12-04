# explore's Report

Type: task
Status: open
Blocked by: 23, 24, 38, 41

## What to build

The Report function ticket 01 stubbed in `eda_helper/report_explore.py`, in ticket 38's shell, a
section per Target with an index: the claims first; each Predictor's whole distribution, fits
before and after its transform, box plots and control charts (tickets 23, 24); the Predictors
ranked by effect size in business units, each expanding to its test, assumptions and interval;
the association matrix; collinearity and the pruning Decision; every model's error spread on the
Validation part against the baseline, full and pruned; the Segments' gaps as dots with intervals,
the best model per Segment and overall, Segments under the floors named as using the overall
model; Leads in their fixed wording; the Confirmation scores and the count of openings; the
Run plan with its Warn reasons in the ledger.

## Files

- `eda_helper/report_explore.py`
- `tests/toolbox/test_report_explore.py`

## Implements

v1-18 (the Article: Summary, Data, Split and Lineage, each Predictor, Associations, Model, Test
ledger); v1-17 Q81-Q86; v1-25 Q75-Q77; v1-13 Q49-Q52; v1-31 Q131 (Warn reasons in the ledger);
the v1 map ("Distributions shown whole"; "No washing out by the mean").

## Done when

- Tests hold, on a Report from ticket 41's steps: `report_checks.py` passes; no model is ranked
  by a mean alone; Segment gaps are drawn as dots; the Lead's sentence is ticket 21's; a modest
  size is reported (gap G9).
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The Report is what a user
  sees: the beginner reader reads it.

## Comments

- **From build 36 (Leads, `636ab67`):** show `gap_closed_by_columns` beside a Lead and each data problem; the beginner reader wanted the share closed visible, since the sentence states "No column we have explains the gap" without it.

- **From build 24 (findings graphs, `391f3ff`):**
  `segment_gaps_chart(table, ["p90_error", "median_error", ...],
  target, id)` per model; `model_errors_chart(tables, baseline_name, target, id, yes_no=...)`
  with the full and pruned models named apart; `effect_sizes_chart`; `calibration_chart` for a
  yes/no Target; `control_chart` per charted column.

- **From build 38 (the Report shell, `fef9fa3`):** build `method_entries` from the suite tables' `guide_entry`; a method missing from it shows unlinked and fails the checks. 46's timeline and 47's graph go in `report_page(opening=...)`. Pass each graph module's `CSS` whole; the shell writes each piece once.

- **From build 26 (the test grid, `6f7b1d7`):**
  claims' sentences come from `_claim_of`; Artifacts `table:tests-ranked-
  <target>` and `test:<target>-<predictor>-<test>` hold the numbers to format (shares as
  points, units, p-values).

- **From the cleanup sweep (`0280d7a`):** `page.data_table` is now the one table writer, in the charts' format: six significant figures and a hyphen minus, where the Report shell had four and a true minus (U+2212). Settle the Report's number format here, with build 26's note, and make `page.data_table` follow it.

- **From build 35 (proposed and named models, `0281743`):**
  the checks' `reason` sentences are the Proposals' evidence; style the
  column names in them.
