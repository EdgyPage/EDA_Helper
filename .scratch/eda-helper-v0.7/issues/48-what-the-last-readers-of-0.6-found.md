# 48 · What the last readers of 0.6 found

Type: task
Status: open
Blocked by: 11, 16, 43, 44

From 0.6's 30, by its [beginner reader](../../eda-helper-v0.6/reports/30-beginner-reader.md) and its [persona sweep](../../eda-helper-v0.6/reports/30-persona-sweep.md), as
[the handoff notes](../handoff-notes.md#what-the-last-readings-of-06-left) list them. It comes after the tickets that change the same pages, since some of these pages will be new by then.

## What to build

**Mend, no decision needed:** stops 22, 23, 24, 27, 33 and 34 of the reader. 34, a model's three names, is 05's: check that it is gone. 33 is 44's: check too.

**Ask the user, with a prototype of each** (`docs/agents/prototypes.md`): what tops the overview, links to headings inside a page, what the question about a missing arrow says, Forecast's repeated warning, and the four longest pages.

**The best level across explore's Segments** (`segments_best_level.py`): built in 0.4, tested, and called by no step, so no Report has shown it. Wire it to a Segment graph or take it out. The user decides.

## Files

`report_explore*.py`, `report_overview*.py`, `report_forecast.py`, `run_plan.py`, `segments_best_level.py`, the README template, tests, `CHANGES.md`.

## Done when

- Each stop and choice is mended, or answered here with why not.
- The beginner reader and the persona readers have read the pages again.

## Comments

- 2026-12-30, from the readers of [49](../reports/49-beginner-reader.md) and [50](../reports/50-beginner-reader.md), for the user with the rest: sentences that claim more than their numbers show ("could only detect 60.87 or more", "nearly a weighted sum of others", "their ranks say the same thing", "leans on", a moving range 1% past its limit
  worded as one far past it), and the wide interval explained 93 times on one Segments page, where once above the list would do.
- 2026-12-30, from [42's reader](../reports/42-beginner-reader.md), for the user with the rest: what the page should ask of prepare's Split date, why a Node to the side is left out, a size and an interval beside "shown to help", and its sentences that claim more than they show.
- 2026-12-30, from the readers of [12](../reports/12-beginner-reader.md) and [30](../reports/30-beginner-reader.md), for the user with the rest: whether the category searches' table should say that a small dataset pays nearly n searches too, and round its minutes; "had the smallest Validation loss" on an exact tie; a size and an interval in the reason of a set, and that the pick is only the baseline where it is; and "every row the log holds of it" on "How this run decided", which leaves the search's steps out.
- 2026-12-30, from [06's reader](../reports/06-beginner-reader.md), for the user with the rest: whether `run.decide` should take a transform for a column with no Proposal, so that the Run file needn't be edited; a warning for λ 0 on a column with zeros; "no transform was offered for it"; a reason under the flags' table; the step's title; and "much less skewed" with six other sentences that claim more than they show.
- 2026-12-30, from [31's reader](../reports/31-beginner-reader.md), for the user with the rest: "The scores below are made of these" in every Replay script, and two other sentences that claim more than their numbers show; what `eligible` counts; and a column of weights that are all 1.
- 2026-12-30, from [13's reader](../reports/13-beginner-reader.md), for the user with the rest: a count in the "fewer than 400" sentence; "branch-2" where the category's name would say more; "every one offered" where the named column was held back; the refusal to write a category's predicting script, which doesn't name the all-rows model to use; the Run plan's long caption; a yes/no loss that is the negative of AUC; and near-identical Lineage entries.
