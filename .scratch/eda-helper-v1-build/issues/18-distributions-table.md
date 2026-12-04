# The distributions table

Type: task
Status: open
Blocked by: 01

## What to build

`eda_helper/suite_distributions.py`, one of ADR 0001's plain tables, a row per distribution
(name, function, the column types it applies to, tier) and its fit functions, all of one shape:
normal, lognormal, gamma, Weibull, exponential (positive), beta (0 to 1), Poisson and negative
binomial (counts). Each fit is judged by its Q–Q points, its AIC rank and the Anderson–Darling
statistic read as a size, never a normality p-value at scale; it runs on a stated, seeded
sample of at most 200,000 rows, before and after each transform. (Brown–Forsythe, which the box
plots show for equal variances, is a test: ticket 26's table holds it.)

## Files

- `eda_helper/suite_distributions.py`
- `tests/toolbox/test_suite_distributions.py`
- `docs/guide/` one entry per row, and for Anderson–Darling read as a size

## Implements

v1-17 Q82 (the distributions, the judges, the sample, before and after each transform) and Accept B (Anderson–Darling is the normality test shown);
v1-10 (skew and Q–Q, not normality p-values, at scale); v1-16 Q103 and ADR 0001 (one table,
one shape; a method is a function, a row, an entry and a test).

## Done when

- Tests hold: each fit recovers a synthetic sample's parameters; the AIC rank picks the
  generating distribution; a row applies only to its column types; the sample is seeded and
  stated; every row has its guide entry file.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The guide entries are what a
  user sees: the beginner reader reads them.
