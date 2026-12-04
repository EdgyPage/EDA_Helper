# Checkpoints

Type: task
Status: open
Blocked by: 01

## What to build

`eda_helper/checkpoints.py`: each step saves what it made in the run folder with a fingerprint
of its inputs (the data versions it read, the Run file sections it reads, the Toolbox
version). Given a Workflow's step list and the saved checkpoints, say which step a run resumes
at: the first whose fingerprint doesn't match, and every step after it. Long steps
checkpoint after each Target and each model, so a stopped run resumes inside them. Save and
load a `records.StepResult` exactly. Report how far a run got, for `open_run` and the
notebook's first cell to print.

## Files

- `eda_helper/checkpoints.py`
- `tests/toolbox/test_checkpoints.py`

## Implements

v1-14 Q97 (fingerprints; skip matching steps, redo the first changed and all after; per-Target
and per-model checkpoints; resume after a crash or at a Decision; print how far it got); the v1
map's standing preference on Checkpoints.

## Done when

- Tests hold: a run stopped mid-step resumes at that step's last Target; changing one Run file
  section redoes the first step that reads it and every step after; changing the Toolbox version
  redoes all; a saved result loads back equal.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The "how far it got" text is
  what a user sees: the beginner reader reads it.
