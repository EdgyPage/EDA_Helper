# 12: Rows indexed by Segment, and what a split costs

Type: task
Status: open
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
