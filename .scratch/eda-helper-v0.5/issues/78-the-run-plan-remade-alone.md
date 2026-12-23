# 78: A changed Run plan is made again without the steps after it

Type: task
Status: open
Blocked by: 73

## What to build

A step's fingerprint is made from the one before it, so a key the Run plan reads reruns all of
explore when it changes. 73 had the Run plan read `suite.only` and `suite.add`, so that it counts
the models that will be fitted. A change to either now reruns the test grid, the distributions and
the outlier step, which don't read them. `suite.search`, `rounds`, `budget` and
`interaction_models` already did this. On a large Study those steps are most of the wait.

- A step can name the keys that only its own result reads (for the Run plan: those of `suite`).
  They are in its own fingerprint and not in the one handed to the next step. A later step that
  reads such a key, as the models step does, names it in its own `reads`, as today.
- A change to only such keys makes the Run plan again, and the run then goes on from the first later
  step whose own inputs changed: here the models step. Every step between is read back.
- The Run plan's Decisions still count. A Decision on a `leave_out:` Proposal reaches the steps that
  read it, as today. If a remade Run plan changes a Proposal that a later step read, those steps run
  again. Find every part of the Run plan's result a later step reads, and hold each with a test.
- The Dashboard, the notebook, the overview's "what would run again" and the Copilot files say where
  a run goes on from: the same function answers each.

No number changes: a run gone to its end gives the same results by either path.

## Files

- `eda_helper/workflows.py` (`Step` and explore's Run plan), `run.py`, `checkpoints.py`, the
  Dashboard's and the overview's part that says what runs again, and their generated files.
- `copilot/08-choosing-models.md`, `copilot/16-a-model-warning.md`, `docs/workflows.md`.
- `tests/toolbox/test_run.py`, `test_workflows.py`, `test_checkpoints.py` and the Dashboard's tests.
- `CHANGES.md` and this ticket.

## Done when

- After a finished explore run, a change to `suite.only`, `suite.add`, `suite.budget` or
  `suite.rounds` runs the Run plan and the models step on, and reads back every step between.
- The run's results equal those of a new run with the same Run file, file for file.
- A changed Clean dataset, Predictor list, Split or confidence level reruns what it does today.
- The byte check is the same.
- The beginner reader has read the changed text, and its report is linked here.

## Comments

- 2026-12-23, maintainer. Built beside 53. Leave `steps_explore_models.py`, `run_plan.py` and
  `rules.json` alone. 53 gives `suite.rounds` more values and doesn't change who reads it.
