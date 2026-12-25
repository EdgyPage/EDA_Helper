# 33: What the order of a Unit's events adds

Type: task
Status: open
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
