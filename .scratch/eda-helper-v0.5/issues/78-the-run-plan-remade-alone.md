# 78: A changed Run plan is made again without the steps after it

Type: task
Status: resolved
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
- 2026-12-23, tests phase. Tests at the seams `Run.go`, `Study.open_run`, `run.step_fingerprints_of`,
  `checkpoints.steps_to_run` and `progress_text`: `test_run.py`'s last section (explore's own step
  rows with stub functions, and one small real run compared file for file with a new run of the same
  Run file), `test_checkpoints.py::test_a_step_kept_between_two_that_run_again_is_done`, and the
  text tests at the end of `test_workflows.py` and `test_dashboard.py`.
  - The tests name one new function, `workflows.rerun_text(workflow_name, key)`: the sentence on
    where a run goes on from after a change to `key`, such as `suite.only`. The overview
    (`docs/workflows.md`) and the Dashboard's fields hold it word for word.
  - The distributions, drift and grid steps do read `suite.add`, for their own techniques
    (`control_chart:`, `mahalanobis`, `one_variance:`). The tests ask that a model's name there goes
    on from the models step, and a technique's from the step that runs it.
  - A changed `leave_out:` Proposal answered the same way on the same day leaves the Decision's text
    as it was, so its fingerprint must take in the Proposal too (test of that name).
  - The later steps read two parts of the Run plan's result: the Markov blanket (models step) and the
    `leave_out:` Decisions. These pass already and guard the change: who reads the plan, that the
    models step names every `suite` key the plan reads, the changed-Proposal and changed-Decision
    reruns, and the reruns after a changed dataset, Predictor list or confidence level.
  - The file-for-file test leaves out each run's own records: the Run summary, the step times, the
    count of Confirmation openings and the time estimate, which reads earlier runs. It passes that
    comparison now, and fails on the steps between not being kept.
- 2026-12-23, implement phase. `Step.own_reads` (the Run plan's `suite` keys) stay out of the
  fingerprint handed on; `Step.added_kinds` narrows `suite.add`, in the fingerprint and in what
  the step is given, to the names a step between runs; a step reading a Decision on the Run plan's
  Proposal takes in the Proposal's `change`. `steps_to_run` lists each step that runs, not all from
  the first. Choices left open: the run rules (`western_electric_<n>`) go on from the distributions
  step, which draws the control charts; only the keys the Run plan counts from carry the
  `rerun_text` sentence on the Dashboard and the overview. Left, outside Files:
  `copilot/20-the-guided-search.md`'s Output step 3 still says the budget, `suite.only` and
  `suite.add` rerun explore from its first step.
- 2026-12-23, fix phase. `test_no_step_can_be_switched_off` lists `Step`'s two new fields: they
  say which changes run a completed step again, and neither can switch a step off.
- 2026-12-23, review-fix phase, Rows for the one-function table (that file isn't in Files):

  | Task | The one function |
  |---|---|
  | What a step sees of the Run file, in its fingerprint and when it runs | `workflows.Step.sections_of` (0.5's 78), which reads through `workflows.run_file_sections` |
  | Say where a finished run goes on from after a change to a Run file key | `workflows.rerun_text` (0.5's 78) |
- Review-fix phase, fixed: A3 in Copilot files 08 and 16 covers every other `suite` key,
  `columns.fills` and a technique in `add` (16 also the budget and the Targets); the overview puts
  the keys with the same answer on one line; the names in `run.py` and `rerun_text`. A new test
  fails when a name `suite.add` takes is in no step's `added_kinds` and isn't the models step's.
- Review-fix phase, declined:
  - `copilot/20-the-guided-search.md`'s Output step 3 is now untrue, and the finding holds. The
    file isn't in Files, so the edit is left to the maintainer, before this ticket closes.
  - `added_kinds` stays beside each step's own parsing: the steps' files aren't in Files, and the
    new test catches a name left out. A constant for `"mahalanobis"` waits for the same reason.
  - The byte check and the beginner reader's report are later phases'.
- 2026-12-23, wording phase. The beginner reader's report is
  [reports/78-beginner-reader.md](../reports/78-beginner-reader.md), saved verbatim but for its
  worktree path, written `<user folder>`.
  - Fixed: stop 1 (`rerun_text` names the step for each kind of `suite.add` name, from
    `ADDED_KIND_WORDS`), 2 (the overview says plainly when the steps between are not kept), 4, 5,
    6, 7 (the sentence says "in a finished explore run"), 8, 10, 12, 13 and 14.
    Copilot file 08's A3 names each step but keeps the short key names: the file is at its
    9,000-character limit.
  - Left, since the fix would change what is claimed or printed: 2 (which changes alter a
    Proposal), 3 (naming what changed), 7 (a rerun sentence for `suite.pin` and
    `suite.leaderboard`) and the two `CHANGES.md` sentences stated without their exceptions.
  - Left, outside Files: 9 (`eda_helper/study.py`), 11 (`copilot/20-the-guided-search.md`) and the
    Checkpoint entry in `CONTEXT.md`.
- 2026-12-23, finish phase. The suite passed. Not done here: the byte check, which compares
  commits and so follows this one, and the edits outside Files listed above
  (`copilot/20-the-guided-search.md` Output step 3 is untrue until it is edited).

- 2026-12-23, maintainer, the byte check. `7289b23` against `edeecb3`
  ([result](../../byte-check/7289b23-edeecb3.md)): 9 of 3,002 files differ, each run's copy of the
  Dashboard, with its new sentence on where a run goes on from. Every Report and Data packet is the
  same.
