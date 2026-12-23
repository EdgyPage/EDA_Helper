# The shuffle test

Level: Black Belt
Kind: Method
Runs as: `shuffle_test.run`
Source checked: yes

## What it is

A test of whether a Target is related to anything at all, or to one Predictor, that needs no
distribution assumed. The Toolbox measures the relation on the real rows, then shuffles the
Target against the rows (or the Predictor against the Target) many times and measures it again
on each shuffled copy. Shuffling breaks any real link, so the copies show what the measure gives
on noise alone. If the real rows beat nearly every copy, noise alone would rarely give a relation
this strong.

## When the Toolbox runs or proposes it

The test reports what was shuffled, the number of copies, the seed, the p-value and
the threshold. For a single test at 0.05, if there is no relation and the shuffles
are valid, the chance of keeping a relation is at most 5%. The actual chance can be
lower. A screen that checks several Predictors also adjusts for the number of tests.

## What it assumes, and how the Toolbox checks

That with no relation, every shuffle of the rows is as likely as the real order: the rows are
exchangeable. Rows of one Unit (one batch, one customer) tend to resemble each other, so they are
not independent; where the rows have a Unit key the Toolbox shuffles whole Units, each Unit taking
another Unit's Target together, from a Unit with as many rows. A Unit that no other Unit matches in
size keeps its own Target, so where no two Units share a size nothing moves and p is 1. The Toolbox
can also shuffle the rows inside each Unit, so every Unit keeps its own Target values. That asks
whether the Predictors go with the Target among the rows of one Unit, and it takes those rows as
exchangeable. The Target gate, the check made before a search for models (see its entry), uses it
where swapping whole Units finds nothing. When a Predictor is shuffled, its one-hot columns, or a
cluster of Predictors so closely correlated that they are read together, are shuffled as one block.
Rows that depend on their neighbours in time are not exchangeable; Periods use the block permutation
test instead.

## Its effect size, and how to read it

The test gives p, not an effect: the share of copies that did at least as well as the real
rows, counting the real rows as one more copy. p = (1 + copies at least as good) / (copies + 1),
ties counted as at least as good. The Toolbox draws 99 copies by default, so the smallest p is
0.01. For example, p = 0.01 from 99 copies means no copy did as well as the real rows, which passes at
0.05. That is not a 1% chance that the relation is noise. The size of the relation is read from the
measure itself, in its own section.

A copy that ties with the real rows counts as doing as well, so ties can only make p larger. The
Toolbox compares the unrounded p with the threshold, so with many more copies than 99 a p shown as
0.050 may lie just above 0.05 and not pass.

## What it can't tell you

How large or important the relation is, or why it is there. A relation can pass by
chance. A real relation can also be too weak for these rows to show.

## Going further

Call the threshold alpha. If the rows or whole Units being exchanged are equally
likely in each allowed order under no relation, the chance that a single p-value is
at most alpha is no greater than alpha. The formula counts ties against the real
rows. If all scores tie, p is 1. Drawing more copies allows finer p-values.

For k Predictors the Benjamini-Hochberg adjustment orders the p-values from
smallest to largest. Find the last position i whose p-value is at most i times
alpha / k. Keep that Predictor and all those before it. If none qualifies, keep
none. Under independent tests this controls the expected share of false discoveries
among the ones kept, counting that share as zero when none are kept.

To allow a single discovery, the lowest possible p-value, 1 / (copies + 1), must
reach alpha / k or below. For 50 Predictors at 0.05 this takes at least 999 copies.
Several Predictors can pass together even when none meets that first threshold.
For example, suppose you test just two Predictors and both have p = 0.04.
At alpha 0.05, both pass because the second meets 0.05, even though the
first exceeds 0.025.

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
