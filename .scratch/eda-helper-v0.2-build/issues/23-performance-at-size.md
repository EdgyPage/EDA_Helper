# Performance at size: the budget and CI

Type: task
Status: open
Blocked by: 15, 16, 17, 18, 19, G9

## What to build

- **The budget** (D09 Q1): measured with research 08's method (`research/08-profiling-at-size`)
  at 1,000,000 rows by 40 columns: explore under 30 minutes at the default 2,000 resamples, and
  every other Workflow under 10, on this machine; each step's time, memory peak and Report size
  recorded in the Comments. If explore is over, D09 Q2's 50,000-row sample for quantile fits,
  and then G9's answer.
- **CI** (D09 Q7, Q8): the scaling tests run on all four CI jobs, with a budget of 30 minutes a
  job; the memory test's three runs after prepare already run at once (reading R9: `1568b94`),
  checked here; if a job still passes 30 minutes, the scaling tests move to one job.

## Files

- `.github/workflows/dev.yml`
- `tests/toolbox/test_memory_budget.py` (only what D09 Q8 still needs)
- `eda_helper/suite_models.py` and `tests/toolbox/test_suite_models.py` (only if D09 Q2's
  sample is taken)

## Implements

D09 Q1, Q2 (the fallback), Q7, Q8.

## Done when

- The measured times are in the Comments, each Workflow within its budget, or G9's answer
  followed.
- All four CI jobs pass within 30 minutes each, their times in the Comments.
- If the quantile sample was taken, the Report says the sample (the Model card follows in 38).
- The Definition of done.

## Comments

- From 13: `tests/toolbox/test_end_to_end.py`'s `associations` RESAMPLES patch is gone, since `associations` no longer holds RESAMPLES; the `intervals.RESAMPLES` patch alone sets every bootstrap's count (`intervals.resamples_of`).
- From 14: `tests/toolbox/test_end_to_end.py`'s `STEP_TIMES_FILE` now reads
  `packet/table/run-summary.csv`, since the Run summary Artifact (`table:run-summary`) replaced
  `table:step-run-times` (agreed with the coordinator). Its `step`, `seconds` and
  `memory_peak_mib` columns are kept, and so are `run-record.json`'s `step_times` key and its
  `memory_peak_mib` field, which `test_memory_budget.py` reads.
