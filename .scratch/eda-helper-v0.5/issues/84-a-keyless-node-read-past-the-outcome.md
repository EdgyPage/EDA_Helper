# 84: A Node with no Unit key is never read past the outcome

Type: task
Status: resolved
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
- 2026-12-24, tests phase. `tests/toolbox/test_units.py`'s section "A keyless Node is read no later than the
  outcome" (nine tests, one of them the scaling test
  `test_reading_a_keyless_node_up_to_each_outcome_scales_with_the_rows`: `scaling.ROWS`, as many crew rows as
  Units, `check_time_scales`, and a peak of at most 512 bytes for each row more) tests one seam,
  `units.unit_table_of`. Two pass before the change, as guards: no outcome time gives today's table, and a
  Node with no row after an outcome gives no new warning. The counts pinned are the Units that take an
  earlier row than their day's last, and those whose day has none to take.
- From the tests phase, not pinned: a missing value because the whole day is after the outcome shouldn't also
  be said as "staffing had no staff on the day". An outcome time that holds only dates has the same unknown
  order within its day, which What to build doesn't settle. `steps_effects._days_of`, outside Files, says its
  per-day rows are "as each Unit takes it", which this makes untrue for a Unit cut at its outcome.
- 2026-12-24, implement phase. `units._keyless_places_of` finds each Unit's row by binary search in the
  Node's sorted times, once for its day's end and once for its outcome. Choices left open: outcome times that
  are only dates are treated as date-only rows are (read as now, with the warning), since cutting at midnight
  would drop every row of the outcome's day; a Unit with no outcome is read up to its follow-up days' end,
  where the Run file gives them; and a Unit whose day is wholly after its outcome is no longer also said to
  have had "no staff". Not built: 83's wording, asked for as a commit of its own; and
  `steps_effects._days_of`'s docstring, outside Files. `CHANGES.md` says "Unit key", not the ticket's "Unit
  id", as 83's line does. Regenerated: `eda_helper/guide.html`.
- 2026-12-24, fix phase. The later-row warning said "can't have caused the outcome", which the banned-word
  check refuses; it now says "since the outcome was already settled by then".
- 2026-12-24, review-fix phase.
  - Standards 2, 3 and the Data clump: `units._keyless_rows_of` returns a `_KeylessRows` of places, masks and
    counts, named for what they hold; `_keyless_outcome_text` words them. The date columns are two `if`s; a
    name both Nodes share is dropped where the sentence is written.
  - Standards 1, declined here: `clean_dataset.py` is outside Files. Rows for the one-function table:
    | Whether a column's times are all whole days | `units._holds_only_dates` (v0.5 84); `clean_dataset._date_values_of` still tests this for itself |
  - Standards 4, the Duplicated Code smell and Spec 2, left for the maintainer: What to build names only
    `units._add_keyless_columns`. `steps_effects._days_of`'s per-day rows feed the graph check and the search,
    one row per day with no Unit, so no one outcome can cut a day. Its docstring's "as each Unit takes it" is
    untrue for a Unit cut at its outcome and should go.
  - Spec 1, 83's wording, is built, **to be committed on its own**: the changes to `effects_models.py`,
    `steps_effects.py`, `test_effects_models.py` and `test_steps_effects.py`, and in `units.py` and
    `test_units.py` those naming `has_unmatched_units` or `without_end_text`, the one place it is worded. With
    no key written two ways, both sentences read as before. Tests outside Files, for this: one each in
    `test_effects_models.py` and `test_steps_effects.py`.
  - Spec 3, the byte check and the beginner reader, are the finish phase's.
  - Spec (b): a Unit with no outcome is still cut at its follow-up days' end, the module's one rule for other
    Nodes' events. `CHANGES.md` and the guide entry now say so. The byte check's list should allow for it.
    Regenerated: `eda_helper/guide.html`.
- 2026-12-24, wording phase. The beginner reader's report is
  [reports/84-beginner-reader.md](../reports/84-beginner-reader.md), saved verbatim but for its one absolute
  path, written with `<user folder>`. Fixed: the dates-only warning says whose column holds only dates (part of
  2); the later-row warning says "after the end of the Unit's 30 follow-up days" (part of 3) and counts out of
  all the Units (part of 4); the two unmatched-Unit sentences, which read as before with no key written two ways
  (5 but for the end's name, and 6; **for 83's wording commit**: `effects_models.py` and `steps_effects.py`); the
  guide's bullet says which day, when it applies and what is counted (8, 9); `CHANGES.md` says "whichever comes
  first" (part of 10). Regenerated: `eda_helper/guide.html`. Left for the user, as they change what a sentence
  claims: 1, 7, 11, the rest of 2, 3, 4 and 10, and both over-claiming sentences.
- 2026-12-24, finish phase. 83's wording is its own commit, 267742f; this ticket's is 181b308. The
  [byte check](../../byte-check/2d6a147-181b308.md) finds 1 of 2,962 files that differs: the effects run's
  library, whose total-effect entry has the guide's new bullet. No number moved, but the check can't show this
  ticket's result change: in its staffing walk every Node is keyed by `order_id`, so no Node is keyless. The
  tests in `test_units.py` are what show it.
- For the user: whether this result change moves the Toolbox version, and the beginner reader's stops left above.
