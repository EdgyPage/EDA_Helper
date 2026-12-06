# The `describe` Workflow's steps

Type: task
Status: resolved
Blocked by: 11, 28

## What to build

D46 Q1 to Q3 and Q5: the steps ticket 11 named in `steps_describe.py`, built from the functions
explore's steps call, so nothing is written twice and no public name is added. A step calls
explore's lower functions (`associations`, `collinearity`, `suite_distributions`,
`suite_control_charts`, `segments`, `missing_data`) rather than explore's steps, so
`steps_explore.py` is not changed.

- **What it finds** (D46 Q2): each column's distribution with its fitted family; the
  missingness profile and patterns (ticket 28's functions); the association matrix over every
  pair of columns; collinear clusters and VIFs; groups of rows alike, each described by how it
  differs from the rest (the existing sampled clustering); weekly control charts per column
  when there is a date.
- **Honesty** (D46 Q3): pairs ranked by effect size, never by p-value; the top 30 with
  intervals at the run's level; every finding exploratory, worded as association; the top pairs
  found on Training and measured once on the Confirmation part, marked "Checked on
  Confirmation".
- **Cost** (D46 Q5): estimates on every Training row; intervals only for the top 30 pairs, on a
  200,000-row sample.

## Files

- `eda_helper/steps_describe.py`
- `tests/toolbox/test_steps_describe.py` (new)

## Implements

D46 Q1, Q2, Q3, Q5.

## Done when

- A `describe` run on the example runs every step to its Checkpoints with no Target.
- Scaling: the pairs step doubling the rows, and doubling the number of pairs, each at most 2.5
  times as long; memory flat as pairs double, one pair held at a time.
- Nothing a user sees yet (34 writes the Report); the Definition of done.

## Comments

- Tests phase: `tests/toolbox/test_steps_describe.py` tests the seam `steps_describe`'s step functions, run by the runner on the example Study (`objective.confidence` 0.9, no Target, stub Report capturing each step's result) and called directly. It pins one Clean dataset's Artifacts, all on Training rows: `table:fits-<column>` per measure (an `aic_rank` 1 row, Samples of every Training row) and `table:levels`; `table:missing-patterns` (`missing_patterns` of every column but the part) and `table:missing-by-column`; `table:associations` (every pair of the non-date, non-identifier columns, ordered by |estimate| with no p-value column, intervals at the run's level only on the first 30 distinct pairs, estimates matching scipy on Training rows) with 30 exploratory Claims citing it, worded as association; `table:collinearity` (= `vif_table`), `table:condition-indices`, `table:collinear-clusters` (`cluster`, `column`); `table:row-groups` (`group`, `rows`, `column`, `group median`, `rest median`, one Sample); `table:control-chart-<column>`, none without a date; `table:associations-confirmation` (the same 30 pairs once, on Confirmation rows) with 30 `checked_on_confirmation` Claims and `strongest_pairs = 30`. Also: no Proposals, no public function but the steps, a 200,000-row interval Sample on a synthetic Clean dataset, and the slow rows/pairs scaling and flat-memory tests (these pass on the stub now). Note for the builder: through the runner, `missingness` (reads nothing) and `confirmation` (reads `objective.confidence` only) can't find the Clean dataset, so `workflows.py`'s describe reads need `inputs`, and that file is outside Files.
- Implement phase: `steps_describe.py` builds each step from the lower functions (`fits_of`, `missing_patterns`, `association_matrix`, `vif_table`, `condition_indices`, `pruning_proposals`, `cluster_segments_of`, `i_mr_chart_of_means`), on Training rows opened one column at a time (`_PartColumns`). Pairs: estimates for every pair on every Training row, then the top 30 measured again on a `stated_sample` of 200,000 rows for their intervals, then once on every Confirmation row. Choices the ticket left open: a run must name exactly one Clean dataset (refused otherwise); `missingness` and `confirmation` find it through a `profile:describe` Artifact from `distributions`, since their reads leave out `inputs` (naming `inputs` in their `workflows.py` reads would be cleaner, but that file is outside Files); a transform prepare made is left out of the pairs (paired with its own column, Spearman's rho is 1 and `associations._fisher_z_interval` crashes on `atanh(1)`); missing indicators and categories over `MOST_LEVELS` levels are left out of collinearity (an indicator holds one value on complete rows, so `vif_table` refuses it; supplier's 150 levels set off `condition_indices`' fragmented-frame warning), and `q` is that design's `1 + df`; the clusters are `pruning_proposals`' groups, kept as data and never proposed; the weekly charts follow the first period column that is a date, with no run rules; `columns.grouping_columns` and `columns.fills` are read but not used. For the maintainer: `_fits_artifact` and `_weekly_chart_of`/`_chart_artifact` copy explore's private helpers (only the captions' part names differ), and could move to a shared public home; `association_matrix` makes an interval with every estimate, so the first pass makes intervals it then drops, and an estimate-only path in `associations.py` would keep the top-30 limit in what gets computed too.
- Outside Files: `tests/toolbox/test_workflows.py`: `test_each_describe_step_says_its_job_and_finds_nothing_yet` became `test_each_describe_step_says_its_job`, since the steps now find things.
- Outside Files: `tests/toolbox/test_run.py`: the describe-run test now expects step 1 to refuse a run with no Clean dataset, where it used to expect the stub run to stop at its Report (renamed `..._asks_for_its_clean_dataset`).
- Review fixes, made: `_PartColumns` (a Mapping subclass) and `_Described`'s methods are gone, for plain functions (`_part_rows`, `_column_at`, `_names_of`) over one plain record, `_CleanDataset`, which counts each category's levels once (`_stated_sizes` reads them, no rereads); `_described_of`/`_profiled_of`/`_described_in` are one `_clean_dataset_of`; `_joined` is `_matrices_as_one`; the part's rows come from its Categorical codes, not a string a row; `_levels_artifact` tabulates each category's counts at once, no loop over levels; `missingness` hands `missing_patterns` a byte a row of each column (a Categorical missing where the column is), so it holds no column whole; `row_groups` drops its float64 copy of the whole table and reads each measure's own array; `_pair_claim` takes `checked: bool`, which sets its part and its citation, so `(citation, part)` no longer travel together.
- Review, declined: the fits and chart tabulations copied from explore (`_fits_artifact`, `_weekly_chart_of`, `_chart_artifact`, and `_levels_artifact`/`_quantiles_artifact` too) need one shared function, which means editing `steps_explore.py` (outside Files), so they are left for the maintainer; `report.chart_notes_of` reads a chart's notes back from its table and doesn't build the table.
- Rows for the one-function table: none. `_pair_matrix`, `_pair_claim`, `_strongest_rows` and `_matrices_as_one` are private, used only by this module's pairs steps, and do no task done anywhere else.
- Review, declined: `EXPLORATORY_SENTENCE` is one constant each caption cites, not repeated wording. The one-module-seven-steps smell is the ticket's own Files, as ticket 11 laid out `steps_describe.py`.
- Review, declined: no flat-memory test as the measures grow, for `collinearity` and `row_groups`. `vif_table`, `condition_indices`, `pruning_proposals` and `cluster_segments_of` take every column together, so their memory grows with the columns, as in explore. Each group-and-measure median copies only the values it reads and lets them go. The groups are `CLUSTERS`, a fixed count.
- Review, declined: the first pass makes the intervals it then drops, since `association_matrix` makes one with every estimate. An estimate-only path is `associations.py`'s to add, outside Files. The slow scaling and flat-memory tests pass as it is (`--full`).
- Review, declined: weekly charts follow a date among `columns.period_columns`, not any date. The tests phase pinned that a run with no period columns charts nothing (`test_with_no_date_nothing_is_charted`, on the example, which has a date).
- Review, declined: the one-Clean-dataset refusal stays. A describe run describes one Clean dataset's columns, as the tests pin. With none there is nothing to describe, and with several their Artifact ids would collide.
- Review, declined: `PROFILE` and the earlier-step dependence stay until `workflows.py`'s `missingness` and `confirmation` reads name `inputs`. `columns.grouping_columns` and `columns.fills` are in `workflows.py`'s reads, not in this module, and no step uses them. Both changes belong to `workflows.py`, outside Files.
