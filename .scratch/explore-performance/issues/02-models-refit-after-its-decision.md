# 02: Accepting the models step's Decision fits every model again

Status: out-of-scope
Type: task

## What prompted it

In the full prototype build of 2026-12-19 (`Prototype/full-build-2026-12-19/`, git-ignored),
Explore ran 412.5 minutes. Its Run summary accounts for 279 of them; 131.5 minutes fall in a
gap between `collinearity_and_pruning` ending and `models` starting. That gap is the models
step's first sitting: it ran every Target's suite and guided search, then stopped at its
Decision, which proposed 22 features, 9 interactions and a prune. The walk accepted them all,
and the second sitting fitted every model again with them: 205.9 minutes. In all, the models
step took 337 of Explore's 412 minutes, and its first pass a third of that.

It was known: when performance at size was set aside on 2026-12-10, the models step's
refitting was the failure a 1,000,000-row run would only have measured. This build measures it
at 50,183 rows.

## Why it fits again, as read from the code

- `run.step_fingerprints_of` makes the models step's fingerprint from the Run file sections it
  reads, its Decisions among them. An accepted feature changes the fingerprint, so the step's
  piece Checkpoint and its search's Checkpoints (`SearchCheckpoints`, kept under the
  fingerprint) aren't read again.
- `reuse_on_rejection` keeps the fingerprint only when the optional model Proposals are
  rejected; an acceptance always runs the whole step.
- An accepted feature does change the design, so the new lists of Predictors must be fitted.
  What is fitted twice without need is the rest: lists of Predictors whose columns didn't
  change, and models no accepted Proposal touches.

The Run summary also loses the first sitting: the second sitting's Checkpoint replaces its
line, so `run-summary.csv` and `run-record.json` show one models line of 205.9 minutes, and a
person reading them can't see the first 131.5.

## The task

Decide, with the user, how the models step's two passes should share work. Options to weigh,
not decided:

- a cheaper first pass: propose features from the always-run models, or a stated sample,
  before the full suite runs once on the accepted design;
- keep each fit under a fingerprint of its own design (Target, list of Predictors, model and
  settings), so the second pass fits only what changed;
- keep every sitting's line in the Run summary, so the first pass's time shows.

The first two change what a person waits for, and the first what the Decision is proposed
from: the user's decisions. Per the 0.5 notes, this waits for the version that takes up
performance.

## Comments

- 2026-12-19, the maintainer: moved to the 0.5 map, `.scratch/eda-helper-v0.5/map.md`, as its ticket 04 (a fingerprint for each fit). Not resolved here.
