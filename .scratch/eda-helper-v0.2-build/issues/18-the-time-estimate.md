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
- From ticket 14 (maintainer, 2026-12-05): the Run summary can't yet count the work of most
  steps. The runner reads only the sizes it can find for itself (`run_summary.sizes_of`): the
  Clean dataset's rows (`n`, and `n_tr`, `n_v`, `n_c`, `n_tv` from the Split's part column),
  its columns `c`, the Targets, the Predictors `p`, the measures among them `p_m`, the
  Grouping columns `g` and the Causal graphs. A step whose cost reads any other size shows its
  big O with that size named "not known", and its `operations` is NaN (empty in the CSV).
  Those other sizes are each `<model>_fits`, the test grid's pairs by kind, `q`, `k`, `K`, the
  Segments, the weeks, the searches and the Units. A `_fits` size is never taken at its
  default of 0. So only the steps that read nothing but the runner's sizes are counted, such
  as reading a Clean dataset or the Run plan. The fix, agreed with the coordinator, who will
  place it in the map: each step reports its own sizes through a new `StepResult` field
  (records.py) that every `steps_*.py` fills, and the runner passes those to
  `run_summary.run_summary_row_of` beside the ones it reads. This ticket's
  seconds-per-operation needs it: a step with no count has no rate. `run_summary.py`'s
  `_not_known_sizes` relies on `costs.py` carrying NaN through every term (a NaN size makes
  its terms and the step's count NaN); `test_run_summary.py` holds that.
