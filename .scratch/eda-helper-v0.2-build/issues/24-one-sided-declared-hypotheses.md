# One-sided tests for declared hypotheses

Type: task
Status: open
Blocked by: 15, 16, 20, 52, D49

## What to build

D49 Q13 and Q14 (round 9's recommendations, taken by the user), on the `direction` ticket 11
added to a declared hypothesis.

- **Which tests** (D49 Q13): declared hypotheses only; every exploratory test stays two-sided.
  `direction` "greater" or "less" runs on every test with a one-sided form: t-tests and
  Welch's, proportions, Mann-Whitney, the correlation tests and a single coefficient. A test
  with no one-sided form (ANOVA, chi-square, Kruskal-Wallis, a Predictor of many levels) warns
  that the hypothesis is tested two-sided and says why.
- **How it is shown** (D49 Q14): a one-sided interval at the run's level ("order_value is at
  least $9.50 higher at the south site (95% lower bound, one-sided as declared; n = 1,200)");
  its one-sided p-value judged at 1 minus the level, inside Holm's adjustment with the other
  declared hypotheses; an estimate going the other way said plainly ("the difference went the
  other way from the one declared: $4 lower"), never "not detected" alone; the Test ledger's row
  names the direction.
- **Guide**: one entry for one- and two-sided tests; `copilot/02-writing-a-run-file.md` shows
  `objective.confidence` and `direction` (still under 9,000 characters).

## Files

- `eda_helper/suite_tests.py`, `effect_sizes.py`, `streamed_fits.py` (a single coefficient),
  `steps_explore.py`, `report_explore.py`, `report.py` (the Test ledger's direction)
- `docs/guide/one-and-two-sided-tests.md` (new)
- `copilot/02-writing-a-run-file.md`
- each changed file's tests

## Implements

D49 Q13, Q14 (round 9).

## Done when

- Each one-sided form matches SciPy's or statsmodels' `alternative=` result on a worked case.
- On the example with a declared hypothesis per direction, the claims, the warning and the
  "other way" sentence show, and the Report passes `report_checks`.
- The claims, warnings, ledger, guide entry and Copilot lines: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments
