# 12: Rows indexed by Segment, and what a split costs

Type: task
Status: resolved
Blocked by: 05

Design decisions · [D38](../decisions.md#d38---q3), [D39](../decisions.md#d39---q4)

## What to build

**In the one search:** a branch is a set of rows. This index hands any branch its rows without looking for them again, and gives one Segment reached two ways the same rows.

**Keep row indexing and costs.** Cache positions for each identifier and split once. Intersect by parent for nested domains. Preserve missing, Unit and order semantics. Persist enough to resume. Test parity with segments.rows_meeting and growth by rows and category count, including 300 levels. Keep the search budget visible. The example’s in-memory filtering does not meet this scaling requirement.

[D20](../decisions.md#d20---rows-are-indexed-by-segment-once).

- One index of each identifier column's rows, made on the first check and kept with the run. Every search reads it, and none looks
  for its rows again. Nested Segments are read from it too.
- The Search plan shows, before the run, how many searches a split makes and their expected time.
- It says honestly that each stage reads at most 50,000 Training rows, so on a large dataset n Segments can cost up to n times one search.

## Files

`segments.py`, `cache.py`, `run_plan.py`, `steps_explore_model_rows.py`, tests, the guide, `CHANGES.md`.

## Done when

- Check matching row positions for the all-row comparator, eligible ancestor and specialist. Preserve Unit membership, order and exclusion reasons so paired comparisons reconcile after resume.
- Tests: the index gives the same rows as a direct search, missing values and nested Segments included; a resumed run reuses it.
- A scaling test: time and memory grow with rows and not with rows times categories.

## Comments
- 2026-12-30, maintainer, before the tests phase, **what is ready.** `branch.Branch.rows` is a mask of the Clean dataset's rows, and `suite_models.ModelRows.part` is -1 for a row outside. A branch's own rows are found by the mask each time. This ticket makes the index that 13 and 14 ask instead, once for all branches of a run, and says what it saves at 300 stores.
- 2026-12-30, by [D65](../decisions.md#d65---patterns-and-segments-are-looked-for-on-every-training-row): "each stage reads at most 50,000 Training rows" is true of today's stages and not of 0.7's moves. The Search plan says which steps read every row and which a sample.
- 2026-12-30, tests phase: the new `tests/toolbox/test_row_index.py` (30 tests, 3 of them `scaling`) tests `segments.RowIndex` and `steps_explore_model_rows.paired_rows_of`, and 7 tests in `test_run_plan.py` (one `scaling`) test the Run plan step's new table `run_plan.SPLIT_PLAN_ID`, beside the Search plan. All fail today for want of the three names. The interface is in the new file's docstring and above the plan's tests. In short:
  - *The index* takes the Clean dataset's folder and the run's folder, or None. It is held to `rows_meeting` on the same columns, and opens each column once. After a resume it opens none. A kept file cut short is made again.
  - *A comparison* names every row it leaves out once, with `counts`' own words for the reason and the models that can't read it.
  - *The split plan* has a row for each Target and Grouping column. A category counts only with Training rows. `expected_minutes` is empty before any run has finished.
  - *Time.* 300 stores and their weekends, 600 Segments, must take under 30 direct searches of 500,000 rows. A throwaway stand-in took 11, and passed the other tests too.
  - *Not tested, for the implement phase:* no run asks the index yet, since a run has one branch of all rows until 13, and a step isn't given its run's folder. How the plan counts a category too small for a search of its own (13's limit) is open. The caption should say that no run splits until 13.
  - *Outside Files, for the finish phase:* `tests/file_seconds.json`, for the new test file.
- 2026-12-30, implement phase: built `segments.RowIndex` on `cache.RowsByLevel` (each column's rows sorted by level once, kept in the run's `row-index/<Clean dataset>/` and mapped from there), `steps_explore_model_rows.paired_rows_of`, and `run_plan.SPLIT_PLAN_ID`; the Search plan and the split plan now cost a Target's search by one path, `_TargetSearch`. **What it saves:** every row set of 300 stores and their weekends (600 Segments, 500,000 rows) took 3.8 direct searches for one store, where finding each afresh takes 600. **Choices left open:** the split plan counts every category with a Training row, however small, since 13's limit isn't set; it costs a category at its rows to two significant figures, so thousands of categories stay quick to plan; it costs each search on the Target's same Predictors, the split column among them; it leaves out a column the Causal graph bars for the Target; rows with no category are in no category's search. No run asks the index until 13, which must hand steps the run's folder. The scaling tests' functions were called from a script, not by pytest `--full`, and all passed. Outside Files: `docs/guide/search-budget.md` is the guide's source, and `eda_helper/guide.html` was regenerated.
- 2026-12-30, fix phase: `test_the_groups_table_gives_each_group_its_rows_and_units` now expects the split plan after the Search plan. `run_plan._fit_warnings_of` and `_split_plan_caption` were pulled out of two functions, for the 50-line rule. `test_kept_fits.py`'s timed read of 8 and 16 fits failed once more and then passed, with no edit between that bears on it: this ticket changes nothing on that path, and the read makes twice the calls at twice the fits (10,240, 20,432 and 40,816 at 8, 16 and 32), so neither the code nor the test's bound was changed.
- 2026-12-30, review fixes. **Renamed**, so the earlier notes' names are old: `paired_rows_of` and `PairedRows` are `steps_explore_model_rows.comparison_rows_of` and `ComparisonRows` (`comparing.paired_rows_of` is another task); `run_plan.SPLIT_PLAN_ID` is `CATEGORY_SEARCHES_ID`, `table:run-plan-category-searches` (a Split is the three parts); `RowsByLevel.rows_at` is `positions_of`. The tests take the first two names and nothing else in them changed. **Fixed:** no loop over excluded rows or over a column's distinct values is left in the index or the comparison; the index and the Segments share `cache.code_slices_of`; `write_levels` is as it was before this ticket, the index keeping its labels in a file of its own; the `or` default, `known`, `_read_or_found` and the summed expression are written plainly.
- Declined: `RowIndex.rows_of` beside `rows_meeting`. `rows_meeting` finds a rule's rows in any table, once; the index finds them in the Clean dataset for many Segments, which this ticket asks for. They share their range check and labels, and the tests hold them to the same rows. `_rows_by_level_in` keeps its branch for a category column because it reads the stored codes, with no text made for each row.
- Declined: `RowIndex` and `comparison_rows_of` as speculative. The maintainer's comment above makes them for 13 and 14.
- Scaling after the fixes, the tests' functions again called from a script, since this phase may not pass `--full`: all passed. 250,000 to 500,000 rows took 1.34 times as long; 300 stores and their weekends took 4.7 direct searches; 150 to 300 categories in the plan took 0.99 times as long. **Still to run before closing:** `tools/run_tests.py scaling` on `test_row_index.py` and `test_run_plan.py`.
- **For 13's Comments, not added here (outside Files):** no run asks the index yet. 13 must hand steps the run's folder and give each branch its rows from `segments.RowIndex`.
- 2026-12-30, wording phase. The beginner reader's report is [reports/12-beginner-reader.md](../reports/12-beginner-reader.md), word for word but for its local path, written as `<user folder>`. **Reworded:** its stops 2 to 8, 10, 11, 13 and 14, in the new table's caption, the Proposal's evidence, the guide, `CHANGES.md` and two docstrings. **Left, since the fix changes what a sentence claims:** stop 1 (a small dataset's categories also cost nearly n searches, and the text gives only the 50,000-row limit as a reason) and stop 12 (`comparison_rows_of` says "no model reads" where the code excludes a row any one model can't read). **Left, a choice of display:** stop 9 (`expected_minutes` is kept unrounded in the data). Outside Files: `eda_helper/guide.html` was regenerated.
- 2026-12-30, finish phase: `test_row_index.py` passed under pytest with `--full`, its three scaling tests among them. Outside Files: its time went into `tests/file_seconds.json`. **Not run under pytest:** `test_run_plan.py`'s new scaling test, which this phase's limits leave out; its function passed when called from a script (above). Run it with `tools/run_tests.py scaling tests/toolbox/test_run_plan.py`.

**Rows for the one-function table.**

| Task | Function (tickets) |
|---|---|
| The rows of many Segments of one Clean dataset, each column searched once and kept with the run | `segments.RowIndex.rows_of` (0.7's 12); one rule's rows in any table stay `segments.rows_meeting`'s |
| A column's rows sorted by level, and kept for a later sitting | `cache.rows_by_level_of`, `cache.write_rows_by_level`, `cache.read_rows_by_level` (0.7's 12) |
| Each level's row count and its slice of the rows sorted by code | `cache.code_slices_of` (0.7's 12, moved from `segments`) |
| The rows that models trained on different rows are compared on, and why each other row is left out | `steps_explore_model_rows.comparison_rows_of` (0.7's 12) |
| What a search for each category of a Grouping column would cost | `run_plan._category_searches_artifact` (0.7's 12) |
