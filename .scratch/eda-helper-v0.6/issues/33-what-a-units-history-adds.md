# 33: What the order of a Unit's events adds

Type: task
Status: resolved
Blocked by: 18, 25, 26

## What to build

Added 2026-12-24 by [D23](../decisions.md#d23---the-topics-left-open-join-06).

18 offers a dataset's last value, mean, lowest, highest, count and time since the last. None says in what order things
happened.

**Measure before building.** On synthetic Studies with the answer planted in the order (a trend, a jump, one event
before another, a run of the same value), and on Studies with none, compare 18's columns alone with 18's and these:

- the change from the first value to the last, the slope over time, the largest step between two events;
- for categories, the last two values as one column, and how many events in a row hold the last value.

Each is read before the cutoff, by 16's rule, and competes as an option judged on Validation. Build the ones whose gain
shows in an interval, and that cost nothing where nothing is planted. Where none does, write that down and build none.

One row per Unit stays the shape models read. Reading events as rows, or a sequence model, isn't part of this: it would
need a library the user hasn't approved.

## Files

16's module, `steps_explore_search_lists.py`, `steps_explore_search_families.py`, 24's templates for the new columns,
`report_explore_pruning.py`, tests, the guide, `CHANGES.md`.

## Done when

- The measurement and its rule are here, with counts and intervals.
- If built: tests that none reads past the cutoff, and that a dataset with one row a key offers none; each kind has a
  Replay script part, or 25's test fails; the cost in time and memory is bounded by a scaling test.

## Comments

- 2026-12-25, maintainer. Measure on 43's generator (D28).
- 2026-12-25, the measuring, on the same 300 Studies as [18's](18-summaries-compete-with-the-last-value.md), which says
  how they were made and holds the rule written before the run. Nothing in the Toolbox was changed. **In short: the
  order's columns gain a lot where the order matters, but miss the rule's harm test by a little, because of one Study.
  Build none in 0.6; they are a strong candidate for 0.7.**

  Each of the five (change from first to last, slope, largest step, the last two categories as one, how many in a row
  hold the last value) is a list of its own beside the last value, and competes with 18's five lists by the same
  paired rule. Gains are in points of the baseline's loss.

  | Planted | Studies | 18's lists, over the last value | 18's and these, over the last value | These over 18's |
  |---|---|---|---|---|
  | Any order | 96 | +2.79 (+1.95 to +3.74) | +10.12 (+8.46 to +11.96) | +7.33 (+5.77 to +9.10) |
  | First-to-last change, or slope | 24 | +1.80 (+0.92 to +2.75) | +8.86 (+6.29 to +11.61) | +7.06 (+4.72 to +9.65) |
  | One category after another | 24 | +0.37 (-0.04 to +0.91) | +4.16 (+1.98 to +6.62) | +3.79 (+1.49 to +6.37) |
  | Largest step | 24 | +8.18 (+6.35 to +9.95) | +11.69 (+9.19 to +14.19) | +3.51 (+2.07 to +5.19) |
  | How many in a row | 24 | +0.82 (-0.01 to +2.41) | +15.76 (+11.98 to +20.55) | +14.94 (+11.44 to +19.72) |
  | **Harm:** nothing, or only the last value | 108 | -0.11 (-0.31 to +0.02) | -0.08 (-0.31 to +0.10) | +0.03 (-0.11 to +0.17) |
  | **Harm:** no order planted, 18's truths too | 204 | +4.39 (+3.48 to +5.33) | +4.29 (+3.33 to +5.28) | -0.10 (-0.61 to +0.24) |

  Cost over 18's lists: 11 more columns here (31 against 20), 43.7 different fits against 37.9, and 8.4 seconds of
  fitting against 6.5.

  **What follows from the rule.** The gain passes. The harm test asks for an interval above -0.5 where no order is
  planted, and it reaches -0.61, so it fails. One yes/no Study with the count planted lost 42 points of log loss
  against 18's lists, its AUC falling from 0.755 to 0.712 (0.605 with the last value alone). On number Targets
  alone the harm is +0.03 (-0.25 to +0.30), and in AUC times 100 on yes/no ones +0.06 (-0.07 to +0.18), so the harm
  rests on that one Study. I haven't loosened the rule after seeing that.

  **For 0.7's notes.** Take all five up again: each was the list most often taken where its own truth was planted,
  so nothing here says which to drop. The run of the last value adds most and 18's summaries aren't shown to find
  it. The largest step adds least, since the highest value finds most of it.

  **Doubts.** An order that happened earlier in a history isn't found: where "store, then web" at any time mattered,
  these gained 0.80 against 18's 0.82; the gain above is all from the last two. Half of the trend Studies plant the
  slope's percentile, not its raw value. The lists can't be taken together, and no Study plants two truths. The rest of
  18's doubts hold here too.

- 2026-12-25, maintainer. **Nothing is built in 0.6.** The order columns gain 7.33 points beside 18's lists where order is
  planted, but miss the harm rule written before the run, by one Study. The rule stands. They are in
  [0.7's notes](../../eda-helper-v0.7/handoff-notes.md), as a strong candidate.
