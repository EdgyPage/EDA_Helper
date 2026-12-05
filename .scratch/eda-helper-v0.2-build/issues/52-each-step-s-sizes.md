# Each step's sizes, so every stated cost is counted

Type: task
Status: open
Blocked by: 14, 15, 17

## What to build

Ticket 14's Run summary fills a step's stated cost (`costs.step_cost_of`) only with the sizes
the runner can read for itself: the rows of each part, the columns, Targets, Predictors,
measures, Grouping columns and graphs. A cost that reads any other size (each model's fits,
the test grid's pairs by kind, `q`, `k`, `K`, Segments, weeks, searches, Units) shows its big O
with the known sizes filled in, says which are "not known", and leaves its operations
uncounted. A size is never taken as 0, so a count never comes out silently low. Ticket 18's
seconds per operation needs every step counted. Found by ticket 14's builder; the maintainer
placed it here (2026-12-05).

- `StepResult` gains one field, the sizes the step met, by the names in `rules.json`'s
  `costs.sizes` (such as `{"q": 40, "lda_fits": 3}`). Every step fills it with what it
  actually ran: its own counts, never the cap's default, where it knows the count.
- Each `steps_*.py` fills the field for each of its steps: prepare, describe, explore,
  effects and periods.
- The Run summary reads the field after the runner's own sizes, so a step's count is read
  before anything inferred. A size still missing stays "not known", as 14 shows it.
- A test holds that each step of each Workflow, run on the example Study, leaves no size its
  stated cost reads "not known".

## Files

- `eda_helper/records.py` (the one field)
- `eda_helper/steps_prepare.py`, `steps_describe.py`, `steps_explore.py`, `steps_effects.py`,
  `steps_periods.py` (filling it)
- `eda_helper/run_summary.py` (reading it)
- `tests/toolbox/test_records.py`, `test_steps_prepare.py`, `test_steps_describe.py`,
  `test_steps_explore.py`, `test_steps_effects.py`, `test_steps_periods.py`,
  `test_run_summary.py`

## Implements

D05 Q11 and D07 Q5 (each piece's stated work, counted), for D07 Q6 and Q7 (the time estimate).

## Done when

- `.venv/Scripts/python -m pytest` passes, then `--full` (it touches every Workflow's run).
- The `code-review` skill has run with this ticket as its spec, its findings fixed or answered.
- Nothing a user sees changes but counts that were "not known"; the beginner reader reads a
  Run summary once.
- Nothing that ships names a ticket or "the work computer".

## Comments
