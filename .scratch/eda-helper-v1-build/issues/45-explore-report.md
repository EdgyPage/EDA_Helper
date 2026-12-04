# explore's Report

Type: task
Status: resolved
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

## Answer

Done, 2026-12-04, with `tdd` (the tests were red on the stub, then green). There are 24
tests in `tests/toolbox/test_report_explore.py`, all reading the Report of one explore run of
the example Study, run end to end through ticket 41's steps as a person runs it (`go`,
`accept_all`, `go`), with 41's Targets (order_value, late, priority), hypothesis, Grouping
column and suite names, made once for the module; a few write the Report again from that run's
results, changed as the test says (a Run plan warning, a hostile level).

- **`explore_report(inputs)`** builds the page in ticket 38's shell: the Summary's opening (what
  was read, for which Targets, how many claims answer the Objective), the Run plan with its
  Proposal and a sentence that its warnings' reasons are in the Test ledger, and one section
  per Target with an index of its parts:
  - **What explore read:** the Clean dataset and its parts, the Unit key, the date and its
    years, each Predictor linking its Lineage, prepare's transform pairs, the top levels kept,
    and `table:target-by-part-<t>`.
  - **Distributions** (shown whole, never by a mean): the quantiles table; each category's
    level counts drawn (23's `level_counts_chart`); each measure's fits, the column as read
    beside its transformed partner; the box tables; one control chart per charted column
    (24's `control_chart`, rebuilt from `table:control-chart-<t>[-<col>]`) and each week beyond
    its limits in `wording.unusual_point_sentence`, collapsed.
  - **Predictors ranked by effect size:** 24's `effect_sizes_chart` from each ranked test's
    Artifact, the declared table (Holm) before the rest (Benjamini-Hochberg), and each Predictor
    a collapsed line, "rank. name: effect in units (95% CI); standardized (95% CI)", opening to
    its claim (tests, assumptions, interval); a yes/no Target's share in percentage points
    (26's note); then the tests the Run file's suite names.
  - **Associations** (24's heatmap) and **Collinearity and pruning** (the VIF and condition
    index tables, the pruning Proposal inline with its Decision).
  - **Models:** each view's misses on the Validation part drawn with 24's
    `model_errors_chart`, full and pruned named apart, against the baseline, by the median and
    90th-percentile miss (AUC and calibration for a yes/no or class), never a mean alone; the
    quantile_p90 models said apart; the checks' reasons with column names as `<code>` (35's
    note), each model Proposal inline, open ones flagged; warnings; fit details collapsed.
  - **Segments:** per view, the best overall model's Segment gaps as dots with intervals
    (24's `segment_gaps_chart`), the best model per Segment, and the Segments under the floors
    named as using the overall model (collapsed list).
  - **Leads:** each in ticket 21's sentence, with its Segment's n and Units, the share of the
    gap the columns close (36's note: what 0.5, 1 and below 0 mean) and its data problems.
  - **The Confirmation part:** the count of openings from the runner's record, the scores
    drawn (named as the Confirmation part's), the primary claims, and the re-formed Segments.
- **`method_entries`** come from the suite tables' `guide_entry` (`TESTS`, `STANDARD_TESTS`)
  and the two-way ANOVA's; every ledger method links its guide entry.
- **Number format (the cleanup sweep's note):** a Report writes every number as
  `charts_distributions.number_text` does: four significant figures, a whole number whole with
  commas, one of 1,000 or more rounded to whole, and a true minus sign (U+2212); "no value" for
  NaN. `page.number_text` holds it and `page.data_table` writes each cell with it (it wrote six
  significant figures and a hyphen minus). `tests/toolbox/test_page.py` pins it, and a test
  holds `page.number_text` equal to `charts_distributions.number_text`. One line outside my
  Files changed with it: `tests/toolbox/test_charts_findings.py:764` read the old six-figure
  cell, and now reads `page.number_text(expected)`.
- **Checks:** `report_checks.problems_in_report` passes; 2.4 MB on the example Study (G9:
  under 5 MB); a hostile level is escaped everywhere.
- **Reviews:** Standards and Spec (`review-standards`, `review-spec`, Sonnet); findings and
  answers below. **Beginner reader:** [report](../reports/45-beginner-reader.md).

## Review

**Standards.**
- *`page.number_text` copies `charts_distributions.number_text`; `MINUS` too.* Answered: the
  brief put `page.py`'s format in my Files but not `charts_distributions.py`; a test holds the
  two equal until 23 makes its `number_text` call `page.number_text` (hand-on), and the
  standards table wants a row for it (hand-on).
- *`artifact_id_of` re-implements `steps_explore._id`, and is a new public name.* Fixed in
  part: made private (`_artifact_id_of`), as is `_method_entries`; a test holds it equal to
  `steps_explore._id`. The one copy needs `_id` public in `steps_explore.py`, not mine
  (hand-on to 41).
- *Names `_claim_linked`, `_columns_styled`.* Fixed: `_claim_with_guide_entries`,
  `_with_columns_as_code`.
- *`_artifact` duplicates `report_periods._artifact` and is a Middle Man.* Fixed: removed;
  `links.artifacts.get` is called direct.
- *Data Clumps (`inputs, links, profile`), Primitive Obsession (the profile dict), `shown`.*
  Not done: the profile is step 2's Artifact as its JSON holds it, read as is, as 44 reads
  its profiles; `shown` is every Report's name for the HTML pieces a part builds.
- *Feature Envy in `_control_chart_of`.* Answered: the step's table is what is given; 41 could
  give the chart's data (hand-on).

**Spec.**
- *Shares as points (26's note).* Fixed: a yes/no Target's effect in its units is written and
  drawn in percentage points; a test holds it.
- *Only rule 1's weeks get a sentence.* Answered: `unusual_point_sentence` is about a point
  beyond its limits; the other rules' flags are drawn on the chart and kept in its table.
- *A Lead's miss in the Target's units (41's note, "may").* Not done: the Report doesn't know
  the Target's units, as no Artifact names them (hand-on).
- *The data-problems line untested.* Fixed: the Leads test reads each block's line.
- *G9 "reported".* Answered: a test holds the size; the shell warns past 10 MiB.
- *A ranked row with no claim dropped silently.* Answered: the test holds every ranked row's
  line against the ranking table, in order.
- *Direct indexing of `table:segments-...`/`table:best-models-...` raises where absent.*
  Answered: step 7 writes both for every view with Leads; a missing one is 41's bug to surface.
- *The first baseline row used.* Answered: the baseline reads no Predictor, so its full and
  pruned rows are one model.
- *The Summary's opening, `EXPLORE_CSS`, rows dropped per part.* Kept: the shell's `opening`
  and `rows_dropped` are for these.

**Readings this ticket took (confirm or correct).**
- **What can't be drawn from the step Artifacts is shown as a table, saying so:** the step
  Artifacts hold summaries, not rows, so a measure's histogram and Q–Q plot, its box plots and
  a yes/no model's calibration curve aren't drawn (see 41 below). The level counts are
  repeated into codes for `level_counts_chart`, as 44 does.
- **A claim with no guide entry gets its method's:** 41's named tests' and Confirmation
  scores' claims name none, so the Report gives each its test's entry
  (`two-way-anova`, `one-proportion`) or `skill-against-baseline` and
  `unit-resampled-interval`, else the checks fail them (hand-on to 41).
- **A ranked row finds its test's Artifact by its data, not its id:** the grid's test ids
  write the columns as file names (`suite_tests._artifact_id`).
- **A Segment, model term or tree split isn't listed whole in the data names:** each is
  written from columns and levels, which are; listing all 300 made the banned-word check run
  for many minutes on this page.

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

- **From build 41 (explore steps, `c89cb95`):**
  the Artifacts to read, by id: `profile:explore-<t>`,
  `table:target-by-part-<t>`, `table:quantiles-<t>`, `table:levels-<t>`,
  `table:fits-<t>-<column>`, `table:box-<t>-<predictor>`, `table:control-chart-<t>[-<column>]`
  (one row a week, each run rule's flag a column, for `unusual_point_sentence`),
  `table:tests-ranked-<t>[-declared]`, `table:associations-<t>`, `test:named-...`,
  `table:collinearity-<t>`, `table:condition-indices-<t>`, `profile:models-<t>`,
  `table:model-scores-<t>`, `table:model-rows-<t>`, `table:pooled-levels-<t>`,
  `table:model-checks-<t>`, `table:model-warnings-<t>`, `table:coefficients-<t>-<model>`,
  `table:tree-<t>-<model>`, `table:combination-candidates-<t>`, `table:calibration-<t>-<curve>`,
  `table:elastic-net-intervals-<t>-<model>`, `table:segments-<t>[-<class>]-<model>`,
  `table:best-models-<t>[-<class>]`, `table:leads-<t>[-<class>]` (in step 7, or in step 8 with
  three years), `table:confirmation-scores-<t>`, `table:confirmation-calibration-<t>-<curve>`,
  `table:segments-confirmation-<t>[-<class>]`. A Lead's miss is written "41.2 in order_value's
  units": the Report, knowing the Target's units, may write them.

**For other tickets.**
- **41 (explore steps):** emit graph data: histogram bins and Q–Q points per measure, box
  whiskers per level, and the calibration curve's bins, so the Report draws the distributions
  whole; make `_id` public, so the Report stops copying it; give the named tests' and
  Confirmation scores' claims their guide entries; a control chart's data the chart takes,
  so `_control_chart_of` needn't rebuild it from the table; and the Confirmation re-scoring
  of the worst-looking Segment the text promises (late's table holds only "overall").
- **23 (distribution graphs):** make `charts_distributions.number_text` call
  `page.number_text` (one function, one minus sign); let `level_counts_chart` take counts.
- **24 (findings graphs):** let `model_errors_chart` and `segment_gaps_chart` take the part
  scored, so the Report needn't rewrite "on the Validation part"; `effect_sizes_chart` says
  "Measures in the Target's own units (priority's units)" for an ordered Target with none.
- **26 (test grid):** a claim's sentence writes a share as 0.139 where the Report's ranked
  line writes 13.94 percentage points, and three significant figures and a hyphen minus where
  the claim's Effect line writes four and a true minus.
- **36 (Leads):** `segments.FOUND_NOTE` says "these same Validation rows" in a Confirmation
  table; "items > 3.5 and items > 4.5" is a redundant rule.
- **Standards (`docs/agents/standards.md`):** a row for "write a number on a page":
  `page.number_text`.
- **The user:** a Target's units aren't known to any Artifact; a Lead's miss reads "41.2 in
  order_value's units". Should the Run file name each Target's units?

- **From build 48 (notebooks, `9235781`):**
  once `explore_report` lands, drop `explore_with_a_stub_report`'s
  stub Report in `tests/toolbox/test_workflow_notebooks.py` (keep the fewer resamples).

- **From build 52 (README tutorial, `fb9e992`):**
  after a second opening each Primary claim still reads "On the
  Confirmation part, opened once"; the Summary's "13 answer the Objective (the declared
  hypotheses ...)" with one hypothesis calls Confirmation scores answers; a site claim leans
  on Welch's ANOVA (p = 7.3e-22) where Kruskal-Wallis gives p = 0.17.

- **Done in the fix wave (`8e0054e`):** Report-drawn graphs written into the Data packet (`ReportPage`, `report.add_figure`); Confirmation openings counted from the runner's record; declared hypotheses and Confirmation scores counted apart; Welch's and the rank test's disagreement on the ranked line; the notebooks test's stub Report dropped.
