# 16: Verifying S1, one halving rung when the rungs coincide

Type: research
Status: resolved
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

## Answer

Verified, and not worth a ticket. [The findings](../research/16-one-rung.md) were measured on
`research/16-one-rung` from 14's harness (`c6075da`), with `research/16/`'s scripts; 860
trials are in the harness's record under ticket "16".

- **D23's S1 criterion is met.** On every scenario of 14 at 2,000, 5,000 and 20,000 rows and
  20 seeds (360 samples, all under 25,000 Training rows), S1, refitting every candidate
  afresh, picks exactly what today's halving picks, overall and for each model, and what the
  reference picks: **360 of 360** (interval 0.99 to 1.00), its scores and predictions equal
  bit for bit. It asks for 32% fewer fits (9,460 to 6,400; 31% to 43% a sample).
- **But the fits are already saved.** Explore's loss cache answers every ask S1 drops: today's
  halving makes the same **6,400 fits** as S1. Explore's own `_halve` confirms it (35 asked,
  24 fits at 2,000 rows; 34 and 23 at 20,000).
- **Every model's repeat fit is exact.** 23 models of the suite, at their default and a
  drawn setting, over number, count, yes/no, class and ordered Targets, fitted twice: **138
  of 138** the same, bit for bit (126 with a fit; the Bayesian network needs a Causal graph).
- **Past 25,000 Training rows S1 is off**, from one row past the cap. Up to 75,000 rounds 2
  and 3 still coincide and the cache makes round 3 free: (a) at 45,000 rows made 31 fits for
  34 asks.
- **What S1 still saves** is bookkeeping: 32% of the stated operations charged, which
  nothing reads (the allowance is local to `run_halving` and the charge stays under 70% of
  it, so its warning can't fire), and no memory. What it would change is the Report's rounds
  table and the search's path, so it is no pure speed-up for 05: no task ticket.

For the user, not S1's: `_halve` still divides the budget's fits by 1.44 for rounds that
cost no fit under 25,000 Training rows, so the search buys about 30% fewer candidates than
its budget pays for. Planning them free would change the picks: a decision for 06's list if
wanted. Seen in passing: multinomial logit on wine predicts missing chances, and the
search's loss refuses on them where it returns None for other unusable scores.

## Comments

- From 14 (`research/14-verification-harness.md`): below 25k Training rows, explore's loss
  cache already makes rungs 2 and 3 free (35 scores asked, 24 fits on scenario (a) at 20k), so
  S1 saves no fits or seconds today, only the budget's charge and the search's path count.
  Measure that, and whether the cache holds for every model, before judging S1 by fits.
