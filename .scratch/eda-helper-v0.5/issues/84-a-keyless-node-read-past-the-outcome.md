# 84: A Node with no Unit key is never read past the outcome

Type: task
Status: open
Blocked by: 83

## What to build

The user, 2026-12-23 ([D39](../decisions.md#d39---five-faults-found-while-planning-06-are-mended-in-05)).
`units._add_keyless_columns` gives a Unit its day's last row at a Node with no Unit key, such as staffing. It
is never given the outcome times, so a row stamped 23:00 is read for an outcome at 12:00 that day. A value
from after the outcome can't have caused it.

**Where the Run file names an outcome time, a Unit takes the last row of its day stamped at or before its
outcome.** Where that day has none, the value is missing. Count both, in the Lineage and a warning.

- A Unit whose day is wholly after its outcome gets no value.
- A time column that holds only dates can't say whether a row came before a time that same day. Keep
  reading it, as now, and say in the warning that the order within the day isn't known. Treating such a day as
  known only at its end is a wider choice, left to 0.6.
- With no outcome time named, nothing changes.
- The existing warning, that a day has several rows and a Unit may take another site's, stays.
- A **result change** ([D07](../decisions.md#d07---a-speed-up-should-move-no-number)) for a run with a
  keyless Node, timed rows and an outcome time.

## What was measured

Run on `unit_table_of` at `8b59d26`: a crew row stamped 23:00 was used for a 12:00 outcome. The only warning
was about several rows a day. It is in `03-joining-nodes.md` under `.scratch/eda-helper-v0.6/research/`, on
branch `plan/v0.6`.

## Files

- `eda_helper/units.py`, `tests/toolbox/test_units.py`, `docs/guide/total-effect-model.md`, `CHANGES.md`.

## Done when

- Tests: a row after the outcome isn't read and the one before it is; no row before gives a missing value,
  counted; the lag in days still applies first; date-only rows are read as now, with the warning; no
  outcome time gives today's table exactly.
- One pass over the keyless Node's rows and the Units, with no loop by Unit; the scaling tests pass.
- The byte check's differences are each in a value that came from after an outcome, listed here.
- The beginner reader has read the warnings, and its report is linked here.

`CHANGES.md` line:

- **Effects no longer reads shared data from after the outcome.** For data with no Unit id, such as staffing by
  day, a Unit now takes the last row before its outcome. Before, it could take one from later that day.

## Comments

- 2026-12-24, maintainer, from 83. As a commit of its own, `steps_effects._with_reached_note` and the
  dropped-out sentence in `effects_models.py` still say that a Unit "hadn't reached the end" where 83
  finds its key written two ways. Both files are in Files for this: say that those Units weren't
  matched, as 83's sentence does, from one place.
- Built beside 82, which owns the Target gate and the search.
