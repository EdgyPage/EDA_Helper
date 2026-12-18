# The build's sweep and the change notes

Type: task
Status: open
Blocked by: 05, 06, 07, 08, 09, 10, 14, 15, 16, 17

## What to build

The check that the build kept what the prototypes won.

- Make the baseline again at the build's commit with `tools/review_output.py study`.
- Run one sweep of 81 readers on it with this map's three task sets (find, judge, stress),
  as 12's round 2 did, and commit its scorecard to `.scratch/report-readability-build/reports/`.
- Compare it to 12's round 2: each view against the design D40 chose for it. A view that
  scores below its prototype is a finding for the user, not a reason to reopen D40.
- `CHANGES.md` says what a reader of a Report now sees, within 0.4.0 (D39).

## Files

- CHANGES.md
- .scratch/report-readability-build/reports/
- tools/report_tasks/ (only a task whose key the build's honest numbers changed, with why)

## Implements

D36 to D43 ([the decision log](../../report-readability/decisions.md), ADR 0003).

## Done when

- The scorecard is committed and compared, and the comparison is in the Answer.
- The beginner reader reads `CHANGES.md`'s entry; its report is linked here.
- The Definition of done.

## Comments
