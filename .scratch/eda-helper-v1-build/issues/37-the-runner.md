# The runner and the Run's public names

Type: task
Status: open
Blocked by: 05, 06, 07, 09, 32

## What to build

`eda_helper/run.py`: the Run and the one runner that writes everything.

- `run.apply_edit(path)`: refuses if the Run file changed since the edit's base hash, shows what
  will change, writes the new Run file and keeps the old one in the run's history (ticket 05's
  reader does the reading).
- `run.go()`: runs the Workflow's steps (ticket 09's list) in order to the next open Decision or
  the end, resuming at the first step without a matching checkpoint; checkpoints after each step,
  Target and model; prints progress per step and per Target; records each step's run time and
  memory peak for the Report.
- `run.decide(proposal_id, answer, reason=...)` and `run.accept_all()`, which writes "accepted
  in bulk" Decisions, never accepts a Proposal carrying a Refuse check (a Run plan's,
  `records.py`), and needs a reason for a Warn.
- The runner calls each step with its `StepInputs`, takes its `StepResult`, and writes the
  Artifacts (ticket 06's writer), the Proposals and stale Decisions into the Run file, the
  Lineage (refusing a new column without a change record), and the checkpoints. Every Run file
  input is a list: it loops over datasets, Split folders, Targets and graphs, checkpointing each
  item. No suite step runs before the Run plan's Decision. It counts each opening of the
  Confirmation part and warns past one. One run writes one Report.

## Files

- `eda_helper/run.py`
- `tests/toolbox/test_run.py`

## Implements

v1-16 Q101 (`apply_edit`, `go`, `decide`, `accept_all`), Q102 (one runner writes everything;
steps write nothing), Q104 (refuse a new column without a change record), Q106 (lists and
batches, a Report per run); v1-19 Q58 (`apply_edit`); v1-14 Q96-Q98 (Proposals, Decisions,
stale, checkpoints, bulk accept); v1-31 Q131 (the gate); v1-13 Q48 (count Confirmation
openings, warn past one); v1-30 Q123 (step time and memory; progress prints).

## Done when

- Tests hold, with stub steps on synthetic data and no Workflow's real steps: `go` stops at a
  Decision and resumes after `decide`; a crash mid-step resumes there; `accept_all` refuses a
  Refuse; a step adding a column without a change record is refused; a second Confirmation
  opening warns; an edit on a changed base is refused.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. Prints, warnings and refusals
  are what a user sees: the beginner reader reads them.
