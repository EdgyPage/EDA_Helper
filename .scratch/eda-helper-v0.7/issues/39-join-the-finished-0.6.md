# 39: Join the finished 0.6 with this plan

Type: task
Status: open
Blocked by: -

**The first ticket.** It waits for 0.6 to be finished, for green CI on dev, and for the user's word to merge ([D01](../decisions.md#d01---where-the-planning-ends-provisional), [D45](../decisions.md#d45---one-map)).

## What to build

- Merge `dev` into `plan/v0.7`, then `plan/v0.7` into `dev`. Merge nothing from Codex's branches: they are read, not merged.
- Read what 0.6 left open or changed since `6647edf2`, where 01 and the tickets read the code. Correct each ticket's file list, and each claim about the code that is no longer so.
- Run the tests of the generator and of `side_by_side`. Run a part of 01's baseline again, 60 Studies on its own seeds, and say what moved.
- Say in 30 whether Codex's logging patch, held until now, still applies.

## Files

This folder's tickets, `tests/toolbox/shaped_studies.py`, and whatever the merge touches.

## Done when

- CI passes on dev with the plan in it.
- The baseline's figures are here beside 01's. A figure that moved is explained before 40 starts, since 19 compares with it.
- Every ticket from 05 to 20 names files that exist.

## Comments
