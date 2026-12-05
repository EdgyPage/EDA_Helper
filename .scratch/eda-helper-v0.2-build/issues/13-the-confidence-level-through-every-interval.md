# The confidence level through every interval and test

Type: task
Status: open
Blocked by: 05, 06, 10, 11, D49

## What to build

D49's level, read from `objective.confidence` (ticket 11), carried into every interval and
test, so an interval and its test never disagree (D49 Q9 to Q11, round 9's recommendations,
all taken by the user).

- **One place**: `intervals.confidence_of(run_file)`; every interval function takes the level
  as an argument, and the hard-coded `0.025`, `0.975`, `effect_sizes.Z_975`,
  `suite_models.CONFIDENCE`, `effects_models.INTERVAL_LEVEL` and
  `suite_tests.DISAGREEMENT_LEVEL` go (D49 Q9).
- **What follows the level** (D49 Q10): every interval, Unit-resampled and bootstrap ones
  included; the p-value a claim is judged against (1 minus the level); Holm's and
  Benjamini-Hochberg's levels; the Confirmation part's checks. Conformal coverage (0.3), the
  sample sizes, seeds and the Split are left alone.
- **Resamples follow the level** (D49 Q11): enough that each end of an interval rests on at
  least 25 resamples: 2,000 up to 97.5%, 5,000 at 99%, 25,000 at 99.9%; the count is a size the
  stated costs (ticket 12) fill in, so the Run plan's estimate counts it.
- **The steps pass it**: each Workflow's steps read the level once and pass it down.
- The "95%" in these files' docstrings and sentences is written from the level (ticket 20 does
  the Reports, charts, guide and Copilot files).

## Files

- `eda_helper/intervals.py`, `effect_sizes.py`, `effects_models.py`, `suite_models.py`,
  `suite_tests.py`, `streamed_fits.py`, `associations.py`, `graph_data.py`,
  `suite_transforms.py`, `segments.py`, `period_tests.py`, `leads.py`, `graph.py`,
  `run_plan.py`, `records.py` (docstrings)
- `eda_helper/steps_prepare.py`, `steps_explore.py`, `steps_periods.py`, `steps_effects.py`
- each changed file's tests

## Implements

D49 Q9, Q10, Q11 (round 9).

## Done when

- At 0.95 every Report on the example is unchanged.
- At 0.90 and 0.99 every interval is the library's or the worked value's at that level, and
  "its interval leaves out 0" and "p below 1 minus the level" agree on every claim.
- The resample count at 0.99 is 5,000: a scaling test holds a Unit-resampled interval's time
  along the resample count (doubling it at most 2.5 times as long), and its memory peak flat as
  the count grows ("Memory at size": resamples drawn in batches).
- Docstrings and sentences changed: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

**From 09** (2026-12-05): `tests/repo/test_one_way.py` and `test_row_loops.py` count two breaks
in `suite_tests.py` left for this ticket, in their shrink-only `LEFT_FOR_THEIR_TICKETS`: the
`f"test:..."` id at about line 1234 (build it with `artifacts.artifact_id_of`) and the
`.itertuples()` at about line 1429 (make it whole-column). Fix both and remove their entries.
