# 39: Join the finished 0.6 with this plan

Type: task
Status: resolved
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

- 2026-12-30, preparing, on `build/v07-39`, from dev at `c5ef8efd`. The user set the goal: "Monitor the .6 Session and begin the remainder of the .7 map in phased builds as relevant." The merge into dev waits for 0.6 to say that it is closed.
  - *The merge:* one conflict, in the handoff notes, where 0.6 added two notes at the end. Both are kept.
  - *Every file named exists.* The names not found are Codex's, on its branch, or files a ticket makes. 17 named "0.6's module", which became seven, now listed.
  - *What the tickets say of the search still holds.* Its modules changed by 11 lines in `search.py`, 19 in `search_comparisons.py` and nothing in the other `steps_explore_search*` ones.
  - *What 0.6 left* has tickets: `predict` in 17, the speeds in [47](47-the-speeds-on-an-idle-computer.md), and the last readers' findings in [48](48-what-the-last-readers-of-0.6-found.md).
- 2026-12-30, **the baseline again, on 0.6's finished code** (dev at `057bec1e`). 60 of 01's Studies at 5,000 rows and 20% signal, on their own seeds: 48 with a relation planted and 12 with none, 29 number and 31 yes/no Targets. **Nothing moved:** the pick, the percent caught to the last digit, the Proposals,
  the interactions kept and the Leads are the same in all 60. Caught 83.1 over the 48, before and after. A right curve in 11, before and after. So 01's figures stand as 0.6's.
  - Where nothing is planted, 01's `measure.py` divides by a variance of rounding alone, and some figures are absurd (-10^27). They were never in a table's average. A later script should leave "caught" empty there.
- 2026-12-30, **0.6 closed,** by its session's word, at `057bec1e`, with CI passed on all 16 jobs at `c5ef8efd`. Its last notes are merged. The readers' faults have [49](49-weekly-charts-say-which-weeks-they-hold.md) and [50](50-explore-pages-that-say-what-is-so.md), and the Copilot misses are in 20.
  - **For the user:** CI reads dev only when it is pushed, and `AGENTS.md` still names 0.6 as the build in progress.
- 2026-12-30, maintainer, **done.** GitHub's tests passed on dev at 75109417, all 16 jobs, on the oldest and newest libraries.
