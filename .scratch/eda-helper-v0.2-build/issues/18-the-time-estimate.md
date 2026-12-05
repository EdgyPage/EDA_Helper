# The time estimate in the Run plan

Type: task
Status: open
Blocked by: 13, 14, 52

## What to build

D07 Q6, Q7 and D01 Q9:

- **Seconds per unit of work, per step name**: the Run plan reads `table:run-summary` from the
  Study's last 3 finished runs of the same Workflow and takes the median seconds per unit for
  each step; a step with no earlier run uses the median over all its Workflow's steps. Nothing
  new is stored.
- **What the Run plan shows**: with no finished run of the Workflow, each step's share of the
  work ("models: 61% of the work") and no minutes; otherwise a range, "about 25 minutes (15 to
  40)", from the lowest and highest seconds per unit; "can't estimate yet" and the shares when
  the high end is more than 3 times the low.
- **After the run**: the Run summary shows the estimate beside the measured time.

## Files

- `eda_helper/run_plan.py`, `eda_helper/run_summary.py`
- `tests/toolbox/test_run_plan.py`, `test_run_summary.py`

## Implements

D07 Q6, Q7; D01 Q9.

## Done when

- On a Study with no runs the Run plan shows shares; after three runs of a Workflow, a range;
  with planted runs whose rates differ more than 3 times, "can't estimate yet".
- The Run summary of the third run shows its estimate beside its measured time.
- The Run plan's and Run summary's sentences: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- From ticket 12 (maintainer, 2026-12-05): `costs.py` counts every iterative method at its
  iteration cap, so each stated cost is an upper bound. Quantile regression's cap makes it
  dominate explore's models step until a run supplies measured passes. Turning operations
  into seconds per step will therefore overestimate, and by about the same factor every
  run, so fit the seconds per operation against the capped counts, or feed back measured
  iteration counts.
