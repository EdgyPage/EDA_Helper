# The transforms table

Type: task
Status: open
Blocked by: 01

## What to build

`eda_helper/suite_transforms.py`, an ADR 0001 table, a row per transform and its functions, all
of one shape, each returning a new column beside its raw one with a `records.ChangeRecord`:

- Box–Cox: the maximum-likelihood λ and its interval from `scipy.stats.boxcox(x, alpha=)`,
  rounded to the simplest standard value inside the interval (log, square root, none,
  reciprocal);
- Yeo–Johnson with a λ interval (written here), used where a column has zeros or negatives:
  never `log1p` by default;
- the residual-based Box–Cox and the smearing estimate for a logged Target, the helpers ticket
  35's log-OLS model uses (R4);
- the dates' two Predictors: day of week and days since the first date;
- the combination Predictors the user writes in the Run file: ratio, product, difference, sum;
- stripping `$`, `,` and `%` from currency and percentages.

Proposals are Target-blind: a Predictor transform is proposed for non-linearity or leverage
read from the Predictor alone, judged by skew and Q–Q correlation, never a normality p-value.

## Files

- `eda_helper/suite_transforms.py`
- `tests/toolbox/test_suite_transforms.py`
- `docs/guide/` one entry per row

## Implements

v1-10 (when a transform is proposed; λ by ML with its interval rounded to a standard value; the
three helpers to write; no `log1p` default with zeros); v1-17 Accept B (rounded λ; Yeo–Johnson
instead of `log1p`) and Q85 (user-named combinations made in prepare with their Lineage); v1-23
Q43 (transforms proposed in prepare, Target-blind, each a new column beside its raw one); v1-30
Q121 (day of week and days since the first date, nothing more); v1-15 Q53 (currency and
percentages).

## Done when

- Tests hold: λ rounding on samples drawn from log-normal and square-root-normal data; the
  Yeo–Johnson interval's coverage; smearing recovers a mean on the raw scale; the date
  Predictors; every transform returns its change record; nothing reads a Target.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The guide entries are what a
  user sees: the beginner reader reads them.
