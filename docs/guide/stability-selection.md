# Stability selection

Level: Beyond
Kind: Method
Runs as: `screens.stability`
Source checked: yes

## What it is

A way to choose Predictors by asking which ones keep being chosen. A lasso, a straight-line
regression with a penalty that sets weak coefficients to exactly 0, picks a short list of
Predictors, but a slightly different set of rows can give a different list. Stability selection
runs it on many random halves of the rows and keeps the Predictors that most halves agree on.

## When the Toolbox runs or proposes it

`screens.stability` reads every Predictor of one Target on its Training rows, or on a stated,
seeded sample of 50,000 of them where there are more. No Workflow runs it yet.

It splits the rows into two random halves, 25 times, so there are 50 halves. On each half it fits
a lasso at 12 strengths of that penalty, from strong (few Predictors chosen) to weak: a regression
for a number Target, a logistic regression for yes/no. A Target with three or more classes gets
one yes/no fit per class, that class against the rest, and a Predictor counts as chosen when any
of them chooses it. A category counts as chosen when any of its levels is. A Predictor is kept
where at least 75% of the halves chose it at one strength, among the strengths that choose few
Predictors (see the next part).

## What it assumes, and how the Toolbox checks

- **Few Predictors are chosen each time.** Choosing nearly everything would make everything look
  stable. So only strengths that choose few Predictors on average count (see "Going further").
- **Straight-line relations.** Each Predictor is put on one scale first. A curve that rises and
  falls evenly, or a Predictor that matters only together with another, is usually missed.
- **Noise Predictors are alike.** The limit on noise kept holds where every unrelated Predictor is
  as likely as any other to be chosen. Real columns only come near that, and the Toolbox doesn't
  check it, so read the limit as a guide.
- **Rows of one Unit belong together.** Where the rows have a Unit key, each Unit goes whole into
  one half.
- **Each fit settles.** A fit that hasn't settled after 1,000 steps counts as it stands, and the
  screen's result says how many fits hadn't settled (`unconverged_fits`).

## Its effect size, and how to read it

The selection share is the share of halves that chose the Predictor, at the strength where that
share is largest. For example, "Machine: selection share 0.92" means 46 of the 50 halves chose
machine. It says how repeatable the choice is, not how large the relation is.

## What it can't tell you

- A p-value, or the chance that a kept Predictor is real.
- That a Predictor left out doesn't matter. Two Predictors that repeat each other can split the
  halves between them, so that neither reaches 75%. The screen keeps short lists on purpose.
- By how much, or why, the Target moves with a kept Predictor.

## Going further

Call the number of Predictors m, the share needed to keep one t, and the mean number chosen on a
half q. Meinshausen and Bühlmann showed that the mean number of noise Predictors kept is at most
q² / ((2t - 1) m). The Toolbox sets t = 0.75, so 2t - 1 is 0.5, and wants a mean of at most 1
noise Predictor kept. So q² is at most 0.5 m, and q at most the square root of m / 2. With 32
Predictors, a strength counts only when it chooses a mean of 4 or fewer. The Toolbox checks q at
each strength separately rather than over all of them together, so the limit is again a guide.

Both halves of each split are used. Shah and Samworth showed that the limit holds for such pairs
of halves too, however many pairs are drawn.

## Sources

- Meinshausen, N., & Bühlmann, P. (2010). Stability selection. Journal of the Royal Statistical
  Society B, 72(4), 417-473. Freely readable at arxiv.org/abs/0809.2932. Choosing on random
  halves, and Theorem 1: the limit on the mean number of noise columns kept, with the assumptions
  it needs.
- Shah, R. D., & Samworth, R. J. (2013). Variable selection with error control: another look at
  stability selection. Journal of the Royal Statistical Society B, 75(1), 55-80. Freely readable
  at arxiv.org/abs/1105.5578. Pairs of halves that share no row, and that the limit holds for any
  number of pairs. The 12 strengths, the 25 pairs and the 50,000 rows are Toolbox choices.
