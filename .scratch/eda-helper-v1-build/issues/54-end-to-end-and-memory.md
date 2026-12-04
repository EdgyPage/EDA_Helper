# End to end, and the memory budget

Type: task
Status: open
Blocked by: 22, 44, 45, 46, 47

## What to build

- End-to-end tests over `eh.example_study()`: prepare to a Clean dataset with `accept_all`, then
  explore, periods and effects (as far as gap G4's data allows), each Report passing
  `report_checks.py`; a run stopped mid-step and resumed gives the same Report; a Dashboard edit
  applied with `apply_edit` changes the next `go()` as expected.
- The memory budget: a slow test, marked so CI runs it, on a synthetic table of a million rows
  that holds each Workflow's peak memory under 2 GB and its steady use near 1 GB, in a fresh
  process; each Report's per-step time and memory listing checked present.
- Rebuild `eda_helper/guide.html` from every entry the build added (R2), and the size of each
  example Report recorded (with gap G9's number, if the user gives one, held by the test).

## Files

- `tests/toolbox/test_end_to_end.py`, `tests/toolbox/test_memory_budget.py`
- `eda_helper/guide.html` (regenerated)

## Implements

v1-17 Q80 (every method fits in about 1 GB in use, 2 GB at peak); v1-30 Q123 (each Report lists
every step's run time and memory peak); v1-14 Q97 (resume); v1-19 Q58; v1-18 comment (Reports a
modest size); v1-29 Q117; the v1 map's standing preferences (memory first; checkpoints).

## Done when

- The end-to-end and memory tests pass locally and in CI at the floor and newest pins; any step
  over budget is reported back to its ticket's file as a fix, not loosened here.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`.

## Comments

- **From build 28 (Segments, `b70409c`):** five measures × 2,000 Unit resamples take about 4 s per 20,000 Validation rows per model, linear in rows, so the Segments step grows with models × partitions. `intervals.unit_resampled_interval` taking several statistics per resample would cut it about fivefold: measure it here.

- **From build 27 (always-run models, `fbe8a6a`):**
  about 7 s and 45 MB to fit a million-row number Target's six models. Validation
  scoring is ticket 28's cost: about 4 s per 20,000 rows per model.

- **From build 38 (the Report shell, `fef9fa3`):** hold G9's 5 MB budget for the example Study's Reports; the shell only warns over 10 MiB.

- **From build 26 (the test grid, `6f7b1d7`):**
  19 new entries; rebuild `guide.html`.

- **From build 26 (the test grid, `6f7b1d7`):**
  at 20,000 rows a Target over three Predictors takes about 11 s, most of it
  bootstrap intervals (Kruskal-Wallis's epsilon squared about 3.5 s, Mood's median's V about
  1.4 s, Games-Howell about 1.3 s through the studentized range).

- **From build 35 (proposed and named models, `0281743`):**
  the proposed tier peaks at 61 MB at a million rows (the test takes about
  13 s); the forest takes about 7 s on 200,000 rows. The named rows have no million-row figure
  yet: kNN's prediction and the SVM's 3-fold calibration are the ones to measure.

- **From build 43 (effects steps, `94a0a35`):**
  the keyless staffing has a row per site per day. Either key it by
  site or keep one row a day, so an effects run can read it.

- **From build 42 (periods steps, `95910ab`):**
  periods on the example with site as Grouping column takes
  about 4 minutes, most in the Leads' segment tables (Unit-resampled intervals for six models).

- **From build 47 (effects Report, `84de1ae`):**
  rebuild `guide.html` (total-effect-model, e-value, robustness-value
  missing; the test builds the page afresh); the OLS, Logit and Benjamini-Hochberg entries'
  "When" cover only explore.
