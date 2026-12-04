# The test grid

Type: task
Status: open
Blocked by: 11, 13

Gaps G7 (the rank tests' effect size) and G8 (when a rank test is used) must be answered first.

## What to build

`eda_helper/suite_tests.py`, an ADR 0001 table, a row per test, applied over the Target-type by
Predictor-type grid of research v1-06, every Target × Predictor pair, every test written to the
test ledger:

- Welch's t-test and Welch's ANOVA always, never chosen by a pre-test; Games–Howell follow-ups;
  Type II sums of squares for unbalanced data; interactions not tested by default;
- the rank tests (Mann–Whitney, Wilcoxon, Kruskal–Wallis, Mood's median where outliers are
  present) by G8's rule, worded "differences in distribution", never "in medians";
- paired t where the data are paired; chi-square and Fisher's exact; one and two proportions;
  Levene, Brown–Forsythe and F for variances; correlation with its interval; F for two variances
  and chi-square for one written on SciPy's distributions;
- each result: estimate, effect size in business units then standardized, 95% interval, exact
  p, df and n; each assumption checked and whether it held; where it failed, which test ran
  instead ("variances differ, Levene p = …, so Welch's t"); where none hold, the claim greyed
  with its reason;
- per Target, the Predictors ranked by effect size in business units, Benjamini–Hochberg across
  them.

## Files

- `eda_helper/suite_tests.py`
- `tests/toolbox/test_suite_tests.py`
- `docs/guide/` one entry per row

## Implements

v1-06 (the grid, the tests, the functions and what must be written); v1-17 Accept B (Welch
always; rank tests' wording; Anderson–Darling shown, Ryan–Joiner dropped; Games–Howell; Type
II; no interactions by default) and Q81 (every pair, every test in the ledger, ranked by effect
size in business units, BH across them); v1-17 Q82 (Brown–Forsythe for the box plots' equal variances); v1-13 Q49 (what every claim carries), Q51 (a failed
assumption shown, a claim greyed, never dropped).

## Done when

- Tests hold each test against SciPy or statsmodels at the pinned floor and newest; the grid
  picks the right row for each Target and Predictor type; a failed assumption's note names the
  test that ran instead; every run test appears in the ledger entries; ranking is by effect size.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The guide entries and claim
  wording are what a user sees: the beginner reader reads them.
