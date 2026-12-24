# 90: What effects can't count is missing, and its readers' stops

Type: task
Status: open
Blocked by: 83, 84, 85, 86

## What to build

Split from [66](66-the-beginner-readers-stops.md) and from 85's reader by the maintainer on 2026-12-24.

**1. A count nobody can give is missing, not 0.** 85 leaves out an event with no time where the Run file
names an outcome time. A Unit whose only event at a Node has none then reads as a count of 0 and
"happened" no, the same as a Unit never there ([85's reader](../reports/85-beginner-reader.md), stop 1).
In a commit of its own, a **result change** ([D07](../decisions.md#d07---a-speed-up-should-move-no-number))
only for such data:

- `count` is missing for a Unit with any event at the Node left out for having no time.
- `happened` is yes where another of its events counts, and missing where none does.
- `duration` and measured columns read the events that count, as now, and are missing where none does.
- The warning says how many Units this leaves without a value, and the Lineage says the rule. A Unit
  with no event at all at the Node still counts 0 and "no".

**2. The Units left out are accounted for.** `graphs_and_units` records how many Units have no outcome
time, the Report gives them their own sentence beside the Units that hadn't reached the end, and the
Nodes' table or its caption adds up (85's stops 2 and 7).

**3. The readers' stops in effects**, as 66's Comments settle them for 83, 84 and 86, and 85's 3, 4, 5, 6
and 9: why one missing time drops an event while a missing column keeps them all; what a blank outcome
date does; the column's name where only the end is missing; and `CHANGES.md` on fewer Units. Soften the
over-claims those four readers list, "what can't be placed in time is left out" among them.

## Files

- `eda_helper/units.py`, `steps_effects.py`, `effects_models.py`, the effects Report's writers, the Run
  plan's sentences on Segments, `docs/guide/total-effect-model.md` and `adjustment-sets.md`, their tests,
  the rebuilt guide, `CHANGES.md`'s effects lines, and this ticket.
- Not explore, the search, its guide entries or the Dashboard: 66 owns them.

## Done when

- Tests: each row of the rule in 1, with several events, some with no time; no outcome time named gives
  today's table exactly; the counts in the Report add up to the run's Units.
- Every changed sentence is in one table here, before and after, with the stop it answers.
- The byte check is the same on the example Study but for wording and the new record's fields.
- The beginner reader has read the result, and its report is linked here.

## Comments

- 2026-12-24, maintainer. Built beside 66.
