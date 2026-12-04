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
