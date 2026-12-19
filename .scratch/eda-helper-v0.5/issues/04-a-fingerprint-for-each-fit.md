# 04: A fingerprint for each fit in explore's models step

Type: task
Status: open
Blocked by: 01, 02, 03

## What to build

[D13](../decisions.md#d13---each-fit-is-kept-under-its-own-fingerprint). Folds in
`.scratch/explore-performance/issues/02-models-refit-after-its-decision.md` and the restart
half of `03-a-silent-models-step.md`.

- **Why it refits today.** `run.step_fingerprints_of` makes the models step's fingerprint
  from the Run file sections it reads, its Decisions among them, so an accepted feature
  changes it; the step's piece Checkpoint and its search's (`SearchCheckpoints`, kept under
  that fingerprint) are not read again. `reuse_on_rejection` keeps the fingerprint only when
  the optional model Proposals are rejected.
- **The change.** Keep each fit (the plain fits and the search's) under a fingerprint of its
  own design: the Target, the list of Predictors with each column's data version, the model,
  its settings, the Split's rows and the seed. The pass after the Decision reads back every fit
  whose design is unchanged and fits only the new ones. A run stopped mid-step reads back each
  fit it finished, which makes `CONTEXT.md`'s Checkpoint entry true ("a long step resumes
  after its last saved Target or model").
- **What it must not change.** Every fit read back is the one a fresh fit would make: the
  byte check holds it. What the first pass proposes from is unchanged.
- **Memory.** Fits kept for reading back live on disk, as the search's do, not in memory.
- The step stays one piece; 03's lines say what was read back and what was fitted.

## Done when

- A small explore walk that accepts its models Decision fits, in its second pass, only the
  lists of Predictors the Decision changed: a test counts the fits.
- A walk stopped mid-step and carried on fits nothing it had finished.
- The byte check passes against this ticket's base.
- The Runtime profile (02's mode) is measured again and committed; the Answer gives explore's
  time against 02's baseline.

## Comments
