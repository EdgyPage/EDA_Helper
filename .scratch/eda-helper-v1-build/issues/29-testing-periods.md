# Testing Periods

Type: task
Status: open
Blocked by: 11, 16

## What to build

`eda_helper/period_tests.py`, the honest tests that found Periods differ:

- with three or more years, find on some years and test the frozen boundaries on a held-out
  year;
- a block permutation test that re-runs the whole search (ticket 16's) on each permutation;
- recurring Periods: proposed only when the pattern holds on a held-out year; with two years,
  "seen in both years, not tested on a held-out year", always exploratory, never primary;
- day-of-week groups tested on held-out weeks;
- per-Predictor effect sizes between Periods with block-bootstrap intervals (ticket 11), in-sample
  ones labelled optimistic, Benjamini–Hochberg across Predictors;
- each Target's distribution per Period, shown after the Periods were found.

## Files

- `eda_helper/period_tests.py`
- `tests/toolbox/test_period_tests.py`
- `docs/guide/` entries for the held-out-year test and the block permutation test

## Implements

v1-12 (naive tests after detection are invalid; held-out year and a block permutation that
re-runs the search; block-bootstrap intervals, in-sample labelled optimistic, multiplicity
across Predictors); v1-20 Q64 (each Target per Period afterwards), Q65 (recurring needs a
held-out year), Q111 (two years: seen in both, exploratory; day-of-week on held-out weeks).

## Done when

- Tests hold, on synthetic series: planted Periods pass the permutation test and a null series
  doesn't (at its nominal rate over seeds); a two-year recurring Period is labelled as Q111
  says and never primary; the in-sample label appears.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The guide entries and labels
  are what a user sees: the beginner reader reads them.

2026-12-03, from build 11 (`05b4a11`): `intervals.block_length_of` is a recurring task with no
row in the standards' table. By R5, add its row here, as the next ticket blocked by 11 that uses
it. `bootstrap_interval` and `block_bootstrap_interval` take a list of groups.

## Comments

- **From build 16 (finding Periods, `430aa49`):** on data with no Periods the elbow still picks 3 to 5, so "one Period by default" rests on this ticket's permutation test: it must be the gate that falls back to one Period. The entry point to call is in ticket 16's Answer.
