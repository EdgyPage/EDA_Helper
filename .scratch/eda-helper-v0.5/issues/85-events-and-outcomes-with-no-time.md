# 85: Events and outcomes with no time don't pass the outcome check unseen

Type: task
Status: resolved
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
- 2026-12-24, tests phase. `tests/toolbox/test_units.py`'s section "Events and outcomes with no time" (nine
  tests) tests one seam, `units.unit_table_of`. The names it pins: the Nodes' table's column "events left out
  for having no time", there only where an event was left out for that, so data with no gaps keeps today's
  table and the byte check; and `UnitTable.units_without_outcome_time`, beside `units_left_out`. An event's
  end is the time checked, as for a late one. One guard passes before the change: a Node with no time column
  keeps its events, and today's one warning already says so.
- From the tests phase, not pinned: an event with an end but no start; a Unit with no outcome whose untimed
  event stands beside follow-up days; a Unit both started too late and with no outcome time, which should be
  counted once. `report_effects.py` reads its counts from the record `steps_effects.graphs_and_units` writes,
  outside Files: a count of its own in the Report needs one key there. Without it the Report still shows the
  warning and the Nodes' table.
- 2026-12-24, implement phase. Built in `units.py`: `_counted_events` gives a mask and two counts, and
  `_Outcomes.kept` says which Units stay. Choices: an event is judged by its end, so one with an end but no
  start counts; under follow-up days a Unit with no outcome has a limit (their end), so its untimed event is
  left out; a Unit both started too late and without an outcome time counts only as started too late; the
  Target's Node's own untimed rows aren't counted as left out, since they give no Predictor. The keyless
  Node's warning now gives its "of the N Units" over the Units kept. `report_effects.py` is unchanged: the
  Report's list of warnings and its Nodes' table already show both counts, and a line of its own needs a key
  in `steps_effects.py`'s record, outside Files. Regenerated `eda_helper/guide.html` for the guide's bullet.
- 2026-12-24, review fixes. Fixed: an `if` for the checked column; `_Outcomes.in_table` and
  `has_untimed_outcome`, `_CountedEvents.events_without_time` and `_has_or_have` for the names flagged; one
  function, `_events_without_time_text`, for the clause the warning and the Lineage share. Added a test of an
  untimed event of a Unit with no outcome under follow-up days.
- Answered, `units_without_outcome_time` read only by tests: kept, since the ticket asks for the Unit's own
  count and the Report's paragraph would read it.
- Answered, no paragraph of its own in the Report for those Units: not built here, since it needs a key in
  `steps_effects.py`'s record, outside Files. Listed for the maintainer; the warning gives the count until then.
- Answered, "all its events still count" under follow-up days: kept as built. Such a Unit has a limit, the
  end of its follow-up, and an untimed event can't be shown to come before it. With no follow-up days they
  all count, as the ticket says.
- Answered, the byte check and the beginner reader's report: still to be done, in the phases after this one.
- 2026-12-24, wording phase. The beginner reader's report is
  [reports/85-beginner-reader.md](../reports/85-beginner-reader.md), saved verbatim but for its one absolute
  path, written `<worktree>`. Fixed: the guide's bullet is now one per case (part of 3); an outcome is said to
  be a row at the Target's Node, in the warning and the guide (part of 4); the warning on an event with no end
  speaks of its end, and the Lineage says "no end time" (part of 6); "the end of its 1 follow-up day" (8), which
  the Lineage of late events shares; `CHANGES.md` says "left out, and the Report says how many" (part of 9).
  Regenerated: `eda_helper/guide.html`. Left for the user, as they change what a sentence claims: 1, 2, 5, 7,
  the rest of 3, 4, 6 and 9, and the three over-claiming sentences.
- 2026-12-24, fix phase. Two timing tests failed once in the workflow's run: the search plan's over its Targets
  (2.86 times, bound 2.5) and `balance_of`'s over its columns (2.80). No code changed: neither job calls any
  function in `units.py`, the only Toolbox module this ticket changes. Their own checks, called directly five
  times each (not through pytest, which needs `--full`), all passed: 1.91 to 2.40 and 1.36 to 2.05 here, 1.94 to
  2.12 and 1.58 to 1.86 at the base. Both peak checks passed too. The likely cause is a busy machine.
- 2026-12-24, finish phase. This ticket's commit is 8fa1004. The
  [byte check](../../byte-check/7772ea9-8fa1004.md) finds 1 of 2,962 files that differs: the effects run's
  library, whose total-effect entry has the guide's new bullets. No number moved. The example Study's run showed
  none of the three cases, so the tests in `test_units.py` are what show the result change.
- For the user: whether this result change moves the Toolbox version, and the beginner reader's stops left above.
