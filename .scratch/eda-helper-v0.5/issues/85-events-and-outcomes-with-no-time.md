# 85: Events and outcomes with no time don't pass the outcome check unseen

Type: task
Status: open
Blocked by: 84

## What to build

The user, 2026-12-23 ([D39](../decisions.md#d39---five-faults-found-while-planning-06-are-mended-in-05)).
`units._counted_events` leaves out an event whose end is after its Unit's outcome. A comparison with a missing
time is false, so an event with no time always counts, and so does every event of a Unit whose outcome has
no time. Nothing says so.

Where the Run file names an outcome time:

- **An event with no time is left out**, since it can't be shown to come before the outcome. Count it apart
  from the events left out for coming after, in the Nodes' table, and warn.
- **A Unit with a Target row and no outcome time is left out of the estimates**, as a Unit that isn't
  followed is, with its own count and warning. It isn't the same as a Unit that never reached the Target's
  Node: that one has no outcome to come after, and all its events still count.
- **A keyed Node with no time column at all** can't be checked. Keep its events and warn, once a Node.

Where no outcome time is named, nothing changes. A **result change**
([D07](../decisions.md#d07---a-speed-up-should-move-no-number)) only for data with such gaps.

## What was measured

Read in `_counted_events` and run on `unit_table_of` at `8b59d26`: both cases were counted with no warning. It
is in `03-joining-nodes.md` under `.scratch/eda-helper-v0.6/research/`, on branch `plan/v0.6`.

## Files

- `eda_helper/units.py`, `eda_helper/report_effects.py` for the counts, `tests/toolbox/test_units.py`,
  `docs/guide/total-effect-model.md`, `CHANGES.md`.

## Done when

- Tests: each of the three cases, with its count and warning; a Unit that never reached the end keeps its
  events; follow-up days still work beside a missing time; a duration with one missing end; no outcome time
  gives today's table exactly.
- The byte check is the same on the example Study, or each difference is one of these cases.
- The beginner reader has read the counts and warnings, and its report is linked here.

`CHANGES.md` line:

- **Effects leaves out what it can't place in time.** Where you name an outcome time, an event with no time,
  and a Unit whose outcome has none, are left out and counted. Before, they were used without a word.

## Comments

- 2026-12-24, maintainer. 84 has landed: a keyless Node's row is cut at the Unit's outcome or the end
  of its follow-up days. A Unit whose outcome has no time takes no keyless value either. Built beside
  82, which owns the Target gate and the search.
