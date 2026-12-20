# 16: Verifying S1, one halving rung when the rungs coincide

Type: research
Status: open
Blocked by: 14

## The question

Below 25,000 Training rows, `halving._nested_samples` gives every rung the same rows, so
rungs 2 and 3 refit the same candidates on the same data ([the report](../research/model-cost-and-search-stopping.md), §5, S1). Does
picking the survivors from rung 1, or reusing its scores, pick exactly what today's halving
picks, with about 31% fewer fits?

- On every scenario of 14 under 25k Training rows, every seed: today's halving against S1,
  the picks compared one for one and the fits counted.
- Where the rows cross 25k, whether S1 stays off.
- Whether reusing rung 1's scores is exact (the same fit gives the same score) on every model
  of the suite, or a model's fit varies between calls.

## Files

Research: no Toolbox file changes. Scripts on `research/16-one-rung`, from 14's branch;
findings in `.scratch/eda-helper-v0.5/research/16-one-rung.md` and this ticket's Answer
come to dev.

## Done when

D23's S1 criterion is met or missed. Since S1 moves no number where it holds, a verified S1's
task ticket is a pure speed-up held by the byte check, for 05's list, not 06's.

## Comments

- From 14 (`research/14-verification-harness.md`): below 25k Training rows, explore's loss
  cache already makes rungs 2 and 3 free (35 scores asked, 24 fits on scenario (a) at 20k), so
  S1 saves no fits or seconds today, only the budget's charge and the search's path count.
  Measure that, and whether the cache holds for every model, before judging S1 by fits.
