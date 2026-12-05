# Explore's memory at forty columns, and periods' Report size

Type: task
Status: open
Blocked by: 62

## What to build

0.2's profiling (ticket 08, `research/08-profiling-at-size`, file
`.scratch/eda-helper-v0.2/research/08-profiling-at-size.md`) ran every Workflow on 1,000,899
rows by 40 columns. v1 promises about 1 GB working and 2 GB at peak, and two things break it:

- **explore's memory.** `predictors_against_targets` peaks at 2,308 MiB on its own (2,721 MiB
  for the whole process); `models`, `segments_and_leads` and `confirmation` each reach
  1,142 MiB. `suite_tests.py` (about line 1127) builds every Pair before testing any and keeps
  them all, and each Pair carries its own copy of the Unit key (903 MiB of it for the
  million-level `order_id`). Build each Pair as it is tested and let it go after, sharing one
  Unit key array (codes, not strings) across Pairs; find why the next three steps hold
  1,142 MiB and bring each under 1 GB. The findings file names each step's largest holders.
- **periods' Report at 6.88 MB**, over the 5 MB a Report may weigh. Find what grows with the
  rows or columns and bound it, as explore's Report is bounded.

Profile with the findings file's method (its "How it was measured" section) on the same widened
Study, made by the repo's own generator, before and after.

## Files

- `eda_helper/suite_tests.py`, `eda_helper/steps_explore.py`, and whatever holds memory in
  `models`, `segments_and_leads` and `confirmation`
- `eda_helper/report_periods.py` and what it draws
- `tests/toolbox/test_memory_budget.py`: widen its Study to 40 columns so the test would have
  caught this, keeping CI's time in bounds (it runs only on CI's Linux jobs today)

## Implements

v1's memory promise (CLAUDE.md, "about 1 GB of RAM (2 GB at peak)") and the 5 MB Report bound,
against 0.2 ticket 08's measurements.

## Done when

- At 1,000,000 rows by 40 columns, every step of every Workflow peaks under 1 GB by
  `tracemalloc`, and each whole run under 2 GB; periods' Report is under 5 MB. Numbers before and
  after are in the Answer.
- The widened memory test holds it.
- `.venv/Scripts/python -m pytest -n 2` passes.
- The `code-review` skill has run with this ticket as its spec, its findings fixed or answered.
- Nothing that ships names a ticket or "the work computer" (ticket 63's rule).

## Comments
