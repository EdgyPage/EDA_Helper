# Comparison with the best level

Type: task
Status: resolved
Blocked by: 02

## What to build

D48's one function, in `best_level.py`, that effects, experiment and explore call:

- each level against the best level in the Target's `better` direction by Hsu's MCB at the
  run's confidence level (the critical values from scipy's one-sided Dunnett); a level whose
  interval reaches 0 is tied for best; with no `better`, the level with the most rows, no
  level called best, and a warning;
- one overall test of "do the levels differ at all", and the count of comparisons;
- spread: each level's standard deviation for a number Target; for a rate, the spread across
  the periods of `spread_by`, else the sentence saying stability can't be read and how to
  name a column; raw and adjusted (the adjustment handed in by the caller), the most
  consistent level with its interval, ties;
- the four readings and the mismatch flag (neither level tied with the other);
- 8 levels at most: the 7 with the most rows plus "Other", or the levels the Run file lists,
  with a warning naming what was folded;
- the three sentence shapes (effects, Factor, Segments), each through `wording.py`'s callers,
  not written here.

## Files

- eda_helper/best_level.py
- tests/toolbox/test_best_level.py (new)
- docs/guide/comparison-with-the-best.md (new)

## Implements

D48.

## Done when

- On synthetic levels with a planted best and a planted steadiest, MCB finds the best and ties within noise, and a planted mismatch is flagged only when clear.
- Scaling along rows (250,000 to 500,000) and along its count, each at most 2.5 times as long; memory flat as the count doubles.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase: `tests/toolbox/test_best_level.py` (24 tests, all failing on the missing function) pins the seam `best_level.comparison_with_best(values, levels, *, better, level, adjusted=None, spread_by=None, keep_levels=None) -> BestLevelComparison` (a bool `values` is a rate). The record's fields: `table` (one row per level shown, columns `level`, `rows`, `estimate`, `difference` against the reference, MCB `low`/`high`, `tied_for_best`, `spread`, `spread_low`/`spread_high`, `adjusted_spread`, `tied_for_consistent`, `reading`), `best` (None with no `better`), `reference`, `most_consistent`, `overall_p`, `comparisons`, `mismatch`, `warnings`, `spread_note` ("" when spread is read), `folded`. `adjusted_spread` reads `adjusted`; whether the MCB comparison also reads it is left to the implementer (effects' sentence is an adjusted difference). Scaling: rows 250,000 to 500,000, input levels 500 to 1,000 and `spread_by` periods 500 to 1,000 (each time and flat peak), on a rate Target with `adjusted` and `spread_by`.
- Implement phase: `best_level.comparison_with_best` and `BestLevelComparison` built, with the guide entry `docs/guide/comparison-with-the-best.md`; all 24 tests pass (with `--full`) and `tests/repo` passes. Choices left open: MCB reads the raw `values` (pooled spread, as scipy's `dunnett` does), with the best as Dunnett's control and its one-sided critical value set on both sides of each difference, so a level is tied exactly when Hsu's rule says so; with no `better`, the two-sided Dunnett interval against the reference. A caller wanting an adjusted difference (effects) hands its adjusted Target in as `values`. `most_consistent` reads the raw spread; "Other" is never the best, the reference or the most consistent level; the overall test is one-way ANOVA for a number and chi-square for a rate; the spread interval is the chi-square interval for a standard deviation. Listed `keep_levels` keep their order, capped at 7 when any level is left over, and a listed level the data lacks gets a warning. The Dunnett seed is passed as `rng` and, on scipy before 1.15, `random_state`.
- Rows for the one-function table:

  | Task | The one function |
  | --- | --- |
  | Comparing a category's levels with the best level (Hsu's MCB), with each level's spread and shift and spread reading | `best_level.comparison_with_best` (06) |

- Review fixes: split `comparison_with_best` (helpers `_samples_of`, `_readings`, `_is_mismatch`), renamed `named` to `kept_count` and `shown` to `place_of_row`, `_spreads` takes each level's periods in place of the `shown`/`periods` pair, levels hinted `Hashable`, `tied_for_best` no longer mixes a bool with arrays, `_most_consistent`'s docstring reworded, the Dunnett shim's docstring names the 1.14 minimum, and "the reference level" in docstrings became "the level it is compared with" (CONTEXT.md lists "reference level" under Best level's _Avoid_). "Stability" in the rate's spread note and the guide became "spread"/"consistency", the glossary's words. `_overall_p`, `_spreads` and `_mcb_intervals` are private steps of this one function, so no rows of their own.
- Declined: the Repeated Switch on `better` (each branch is a different job: argmax or argmin, Dunnett's alternative, which side of the MCB interval is open; a sign trick would read worse); `place` as a loop name (it is the level's place among those shown, the word `_levels_shown` defines); `READINGS` is used by `_readings`; `keep_levels` and `adjusted` are exercised by tests and named in the ticket; the `spread`/`low`/`high` triple stays a tuple, being one helper's return read once.
- For the user (Spec): `adjusted_spread` is a point value; `most_consistent` and `tied_for_consistent` read the raw spread. "Other" counts in `comparisons` and can be tied for best, but is never named best, reference or most consistent.
- Wording: the [beginner reader report](../reports/06-beginner-reader.md) (its worktree path left out, since no tracked file holds a user path). Fixed: `level` glossed as the confidence level (such as 0.95, not a level of `levels`); `reference` said to be the best level, or the most rows' level with no `better`; `overall_p` is one overall test, not corrected, and `comparisons` counts "Other"; `adjusted` is the Target with the caller's adjustment taken out, each level's own effect left in; the fold warning gives the true reason when `keep_levels` is set; the missing-level warning says "include"; the rate's spread note and the guide gloss the square root of p(1 - p); the guide's pooled-spread caveat had its direction backwards (now too wide for steadier levels, too narrow for erratic ones); "off target" and "Other"'s reading glossed; "should also be the steadiest", "noise isn't flagged" and Hsu's rule (critical value times the standard error, symmetric intervals marking the same ties) reworded; "adjustment set" glossed. Left for the user: renaming `level` (pinned by the tests); "Other" beating the best yet not tied for best ("Steady but off target"); the Run file keys for the levels to keep and `spread_by`; "explanatory model"; the readings' prescriptions ("The process to copy", "Find what its good days have", "A centering fix"); "Source checked: no".
