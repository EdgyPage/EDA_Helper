# The shuffle test

Level: Black Belt
Kind: Method
Runs as: `shuffle_test.run`
Source checked: no

## What it is

A test of whether a Target is related to anything at all, or to one Predictor, that needs no
distribution assumed. The Toolbox measures the relation on the real rows, then shuffles the
Target against the rows (or the Predictor against the Target) many times and measures it again
on each shuffled copy. Shuffling breaks any real link, so the copies show what the measure gives
on noise alone. If the real rows beat nearly every copy, the relation is unlikely to be noise.

## When the Toolbox runs or proposes it

Every shuffle test the Toolbox makes is this one method, and the Report section that uses it
says what was shuffled. Its sentence there gives what was shuffled, the number of copies, the
run's seed (so the copies repeat exactly), p, and how rarely the test keeps noise: "in 95 of 100
runs on data with no relation, this test would not keep it".

## What it assumes, and how the Toolbox checks

That with no relation, every shuffle of the rows is as likely as the real order: the rows are
exchangeable. Rows of one Unit (one batch, one customer) tend to resemble each other, so they are
not independent; where the rows have a Unit key the Toolbox shuffles whole Units, each Unit taking
another Unit's Target together, from a Unit with as many rows. A Unit that no other Unit matches in
size keeps its own Target, so where no two Units share a size nothing moves and p is 1. When a
Predictor is shuffled, its one-hot columns, or a cluster of Predictors so closely correlated that
they are read together, are shuffled as one block. Rows that depend on their neighbours in time are
not exchangeable; Periods use the block permutation test instead.

## Its effect size, and how to read it

The test gives p, not an effect: the share of copies that did at least as well as the real
rows, counting the real rows as one more copy. p = (1 + copies at least as good) / (copies + 1),
ties counted as at least as good. The Toolbox draws 99 copies by default, so the smallest p is
0.01. For example, "A shuffle test shuffled Yield's Training rows 99 times from seed 41: p = 0.010,
kept at 0.05" means no copy did as well as the real rows. The size of the relation is read from the
measure itself, in its own section.

## What it can't tell you

How large or important the relation is, or why it is there. A kept relation is beyond noise
on these rows; one not kept may still be real but too small for these rows to show.

## Going further

The test is exact at any number of copies. With no relation the real rows are just one more shuffle,
equally likely to fall anywhere in the order of the copies, so the chance that p is at most alpha is
at most alpha, whether 19 copies are drawn or 9,999. More copies don't make it more honest; they
make p finer and the decision less often a near miss. The floor, 1 / (copies + 1), limits what a
screen can keep. A screen of k Predictors is decided as one family with the Benjamini-Hochberg
adjustment (see that entry): a Predictor is kept where its adjusted p, not its own p, is at most
alpha. For any to be kept the smallest p has to sit at or below alpha / k, so a screen draws at
least k / alpha - 1 copies (999 for 50 Predictors at 0.05).

The copies are drawn from the run's seed and the name of what was shuffled, so a run repeats
exactly. The Toolbox never refits a model for each copy: the work that doesn't change when the rows
are shuffled is done once and reused for every copy. Where Predictors would give the same
scores on noise (for mutual information, Predictors cut into the same number of equal-count
bins), they share one set of copies.

## Sources

- Phipson, B., & Smyth, G. K. (2010). Permutation p-values should never be zero: calculating exact
  p-values when permutations are randomly drawn. Statistical Applications in Genetics and Molecular
  Biology, 9(1). Freely readable at arxiv.org/abs/1603.05766. The (b + 1) / (m + 1) form of the
  p-value, b the copies at least as good and m the copies drawn, valid at any number of shuffles
  drawn at random (sections 5 and 6.2).
- Wikipedia, "Permutation test", en.wikipedia.org/wiki/Permutation_test: the p-value as the share of
  rearrangements at least as extreme as the one observed, counting the data as one of them
  ("Method"), and the reliance on exchangeable values when nothing is there ("Limitations").
- Benjamini, Y., & Hochberg, Y. (1995). Controlling the false discovery rate: a practical and
  powerful approach to multiple testing. Journal of the Royal Statistical Society B, 57(1), 289-300.
  The adjustment a screen's p-values are decided by.