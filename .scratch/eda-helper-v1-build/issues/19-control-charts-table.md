# The control charts table

Type: task
Status: open
Blocked by: 01

## What to build

`eda_helper/suite_control_charts.py`, an ADR 0001 table, a row per chart: I-MR, X̄-R and X̄-S
over subgroups at the Period grain (X̄-R to subgroups of about 10, X̄-S above), p and np, c and
u, written in numpy from NIST's formulas, the chart constants computed in code with their
source cited. Limits come from the data in hand only. Western Electric rule 1 always; the other
run rules optional, by name in the Run file. A point beyond its limits is "unusual against this
process's own spread", never a defect; there are no spec limits.

## Files

- `eda_helper/suite_control_charts.py`
- `tests/toolbox/test_suite_control_charts.py`
- `docs/guide/` one entry per row, and for the run rules

## Implements

v1-06 (control charts must be written in numpy from NIST with a cited constants table; X̄-R
to ~10, X̄-S above); v1-17 Accept B (limits from the data in hand; rule 1 always, others
optional; constants computed in code) and Q86 (the charts, at the Period grain, for every
Target with a date and a Predictor when named; the wording); the v1 map's Out of scope (no spec
limits).

## Done when

- Tests hold each chart's limits against NIST's worked examples and the constants against the
  published table; rule 1 flags a planted point; no word "defect" or "out of spec" appears.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The guide entries are what a
  user sees: the beginner reader reads them.
