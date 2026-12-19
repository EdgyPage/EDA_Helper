# 03: Explore's models step says nothing for hours

Status: out-of-scope
Type: task

## What prompted it

In the full prototype build of 2026-12-19 (`Prototype/full-build-2026-12-19/`, git-ignored),
Explore's models step ran 131.5 minutes in its first sitting and 205.9 in its second, six
Targets each. Through both, the run printed nothing and recorded nothing: the only sign of
progress was a Target's folder under the run's `models/` appearing when that Target finished,
about 39 minutes apart.

## Why, as read from the code

- `run._run_step` prints a step's title, then each piece's "done in N s" with its peak memory,
  and writes the piece's line to `run-record.json` once the piece ends.
- The models step is one piece, "all", since its Decision gathers every Target's Proposals
  (`_pieces_of`: a Decision step makes one piece of everything).
- Inside it, `run._fit_and_write_models` fits and writes one Target at a time but prints
  nothing, and the guided search prints nothing either.
- The piece's Checkpoint is written only when the piece ends, so a run stopped hours in starts
  the step again; only the search's fits, kept in `SearchCheckpoints`, are read back.

## The task

Decide, with the user, what a person sees while the models step runs. Options to weigh, not
decided:

- a printed line as each Target's suite ends ("order_value: 14 models fitted in 39 min"), and
  as each search stage ends;
- one piece per Target, each with its own Run summary line and Checkpoint, with the Decision
  gathered after the last, so a stopped run keeps the Targets it finished;
- an estimate of the step's time before it starts, from the Run plan's stated costs.

What a person sees is the user's decision; the second option changes the Run summary's
lines. Per the 0.5 notes, this waits for the version that takes up performance, unless the
user takes the printed line sooner.

## Comments

- 2026-12-19, the maintainer: moved to the 0.5 map, `.scratch/eda-helper-v0.5/map.md`, as its ticket 03 (Progress lines) and 04 (a stopped run keeps its fits). Not resolved here.
