# 12: Rows indexed by Segment, and what a split costs

Type: task
Status: open
Blocked by: 05

## What to build

[D20](../decisions.md#d20---rows-are-indexed-by-segment-once).

- One index of each identifier column's rows, made on the first check and kept with the run. Every search reads it, and none looks
  for its rows again. Nested Segments are read from it too.
- The Search plan shows, before the run, how many searches a split makes and their expected time.
- It says honestly that each stage reads at most 50,000 Training rows, so on a large dataset n Segments can cost up to n times one search.

## Files

`segments.py`, `cache.py`, `run_plan.py`, `steps_explore_model_rows.py`, tests, the guide, `CHANGES.md`.

## Done when

- Tests: the index gives the same rows as a direct search, missing values and nested Segments included; a resumed run reuses it.
- A scaling test: time and memory grow with rows and not with rows times categories.

## Comments
