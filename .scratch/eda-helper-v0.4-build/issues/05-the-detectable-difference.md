# The detectable difference

Type: task
Status: resolved
Blocked by: 02

## What to build

D36 Q5 and Q6's arithmetic and wording, in `intervals.py` and `wording.py`:

- the detectable difference of any claim from its own interval: half-width x 2.80 / 1.96, in
  the Target's units, at the level the claim is judged at (5% exploratory, Holm's level for
  declared hypotheses);
- with a stated `smallest_difference`: each test's power to find it, and TOST
  (statsmodels' `ttost_ind` for two means; the whole 90% interval inside plus or minus the
  difference for the rest), the only way a Report says the groups are alike;
- `not_detected_sentence` gains both clauses, so the wording lives in one place;
- no observed power.

## Files

- eda_helper/intervals.py
- eda_helper/wording.py
- tests/toolbox/test_intervals.py, tests/toolbox/test_wording.py
- docs/guide/detectable-difference.md (new)

## Implements

D36 Q5, Q6.

## Done when

- On synthetic two-group data, about 80% of simulated draws with the true difference set to the detectable difference find it.
- TOST says "alike" only when the 90% interval sits inside the stated difference.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments


- Tests phase: `tests/toolbox/test_intervals.py` ("The detectable difference", "A stated smallest difference: power and TOST") pins `intervals.detectable_difference_of(half_width, *, level=0.95, judged_at=None)`, `power_to_find(difference, half_width, *, level=0.95, judged_at=None)`, `is_alike(interval, smallest_difference)` (strictly inside) and `means_are_alike(first, second, smallest_difference, *, judged_at=0.05)` (`ttost_ind`, Welch, matching the 90% Welch interval), with the simulated 80% draws at 5% and Holm's 5%/3; `tests/toolbox/test_wording.py` pins `not_detected_sentence(..., *, detectable, smallest_difference=None, power=None, alike=False)`: the detectable clause always ("80.0% of the time", the repo's percent writer), a power clause naming the stated difference, and the alike sentence only with `alike=True`. The existing not-detected callers in test_wording gained `detectable=`. A test checked these tests pass against a scratch reference implementation.
- Implement phase: `intervals.py` gains `detectable_difference_of`, `power_to_find` (two-sided normal power from the interval's standard error), `is_alike`, `means_are_alike` (`ttost_ind`, `usevar="unequal"`, alike when its p-value is below `judged_at`) and a refusal for a stated difference not above 0; `wording.py` holds `DETECTABLE_POWER = 0.80` (the sentence states it; `intervals` imports it, as L2 may import L0) and the three clauses of `not_detected_sentence`. Choices left open: `means_are_alike` keeps the tests' `judged_at=0.05` default rather than reading the run's level; the guide entry `docs/guide/detectable-difference.md` is a Black Belt Method naming the four functions (an Idea would need `test_build_guide`'s seven-ideas list changed), and cites Schuirmann (1987) without its title, which holds a banned word. `eda_helper/guide.html` is not rebuilt (35's job per the map). No caller outside the tests used `not_detected_sentence`.
- Review fixes: Standards 1 fixed: `not_detected_sentence` refuses a stated smallest difference without its power, or the reverse, or `alike` without them ("give both or neither"), so no clause is silently dropped; a parametrized test in `test_wording.py` holds it. Standards 3 fixed: `_standard_error_of(half_width, level)` is the one reader of an interval's standard error, used by `detectable_difference_of` and `power_to_find`.
- Declined, Standards 2 (names): the tests phase pinned `means_are_alike`, `is_alike` and `power_to_find`; `is_alike` keeps the `is_` prefix, `means_are_alike` reads as the predicate it is, and `power_to_find` is the power a stated difference is found with; renaming is the user's call on public names, left for them.
- Declined, Standards 4: Level "Black Belt" is one of `_template.md`'s allowed values.
- Declined, Spec (wiring): ticket 13, the detectable difference in Reports, calls these primitives; Holm's level is the caller's `judged_at`, and the tests cover Holm's 5%/3.
- Declined, Spec (`means_are_alike` at 5%): the ticket names the 90% interval for TOST, which is TOST at 5% whatever the claim's own level; `judged_at` stays the caller's to set.
- Spec (beginner reader report, Status open): the finish phase's work, not this phase's.
- Wording phase: beginner reader report saved at [reports/05-beginner-reader.md](../reports/05-beginner-reader.md) (its worktree path written as `<user folder>`). Fixed: stops 1 (the guide gives Holm's level, 5% / 3 for the smallest of three, and its 0.99 vs 0.86), 2 (the guide says the Report doesn't print the 90% interval), 3 (the guide names the Run file's `smallest_difference` key, ticket 03's), 4, 5, 7 (the Toolbox doesn't flag a lopsided interval), 8 (the example's days), 9, 12 and 13, and the guide's line 18 now says "at 5%". Left for the user: stop 6 and the alike clause (the Report sentence's claims, which the tests phase pinned), the Report sentence naming its Holm level (ticket 13), TOST at 5% whatever the run's level, the U+2212 minus sign, and stops 10, 11 and CONTEXT.md's missing `smallest_difference` entry.
