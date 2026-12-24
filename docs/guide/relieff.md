# ReliefF

Level: Beyond
Kind: Method
Runs as: `screens.relief`
Source checked: yes

## What it is

A way to score Predictors by comparing rows that are nearly alike. Take one order and the ten
orders most like it, and compare it with each of the ten in turn. Some of these pairs had
different packing times and some had the same. A Predictor that differs more in the first kind of
pair than in the second earns a higher score. Because the rows compared are alike in the other
Predictors, ReliefF can notice a Predictor that matters only together with another.

## When the Toolbox runs or proposes it

`screens.relief` scores every Predictor of one Target on its Training rows.

Explore runs it once for each Target its guided search looks at (see "Guided search"). VIF
pruning, with its cutoff of 10 (see "Pruning Predictors by VIF"), then drops kept Predictors
that repeat others. What is left is the `relief` list of the search's predictors stage. You
have nothing to decide here. The pruning Proposals you do decide on come from another step of
explore, and this pruning doesn't change them. The search tries every list on the Validation
rows: `full` (every Predictor), `pruned` (those your pruning Decisions keep), `elastic_net`
(those an elastic net keeps), `grid` (those the one-Predictor tests keep),
`mutual_information`, `relief` and `stability`. It keeps every Predictor unless another list is
shown better there. A Predictor this screen leaves out stays in that full list.

It draws up to 500 Training rows from the run's seed and finds the 10 nearest other Training rows
of each. How far apart two rows are is the sum over the Predictors of how much they differ: a
category counts 0 or 1. A number counts its difference divided by the distance from its 1st to its
99th percentile, and a result above 1 counts as 1.

## What it assumes, and how the Toolbox checks

- **Noise scores near 0, but not exactly 0.** A shuffle test compares each score with those of 999
  shuffled copies of the Target. The nearest rows are found from the Predictors alone, so they
  stay the same for every copy. The p-values are adjusted for judging many Predictors together
  (see "The Benjamini-Hochberg adjustment"), and a Predictor is kept where its adjusted p-value is
  at most 0.05.
- **Rows can be exchanged.** Where the rows have a Unit key, whole Units are shuffled. If a Unit
  has many rows that resemble each other, most nearest rows come from that same Unit, and the
  screen can miss a Predictor that differs only between Units.
- **Nearest rows must differ in the Predictor.** With few Predictors and many rows, the nearest rows
  of an order can all come from its own site. Site then never differs between them, scores 0 and
  isn't kept, however strongly it relates to the Target. In made-up data with a site of four levels
  that strongly moved the Target, in 3 datasets of each size, ReliefF missed site beside 4 noise
  Predictors at 1,000 rows, and beside 8 at 10,000 rows. Beside 20 noise Predictors it found site at
  both sizes. A likely reason is that more Predictors change which rows are nearest: they need not
  all come from the order's own site, so site can differ between them. In these trials the trouble
  came with too few Predictors, not too many. Other data will differ, and the Toolbox doesn't check
  for this. If you know that a category matters and this list lacks it, look at its result in the
  other screens.

## Its effect size, and how to read it

The score runs from -1 to 1 and has no business unit. For example, with a yes/no Target such as
late or not, a score of 0.04 for machine says that, between look-alike rows, machine differed 4
percentage points more often where the Target differed than where it didn't.

For a number Predictor, the score compares sizes of difference, as a share of the distance from
its 1st to its 99th percentile. Say order size has a score of 0.04 and that distance is 50
items. Between look-alike orders, order size then differed by about 2 items more (0.04 times
50) where the Target differed than where it didn't. Where the Target is a number too, such as
packing time, two orders rarely have exactly the same time. So each pair counts partly as
"differed" and partly as "didn't", and more as "differed" the further apart its two times are.

A negative score means the Predictor differed less where the Target differed. Read it as no
sign of a relation, not as a relation in the other direction. Use the score to order
Predictors, and the adjusted p-value to see whether it stands out from the shuffled copies.

## What it can't tell you

- Which Predictor a kept one works together with, or whether it matters alone.
- That a Predictor left out has no relation with the Target. The screen keeps short lists: a weak
  relation is easily hidden, more so among many Predictors that are noise, since they decide which
  rows count as alike.
- Whether two kept Predictors repeat each other. VIF pruning looks for that overlap.

## Going further

The first version, Relief, compared each row with its nearest row of the same class and its
nearest row of the other class. ReliefF uses several neighbours, which steadies the score, and
RReliefF extends the idea to a Target that is a number, where two rows are no longer simply the
same or different. ReliefF is also the usual name for all three, and this entry uses it so. What
the Toolbox runs is RReliefF's form, for every Target: each pair of neighbours gets a weight d
from 0 to 1 for how much its Target differs (for classes, 0 or 1). The score is the Predictor's
mean difference with the pairs weighted by d, less its mean difference with them weighted by 1 -
d. All ten neighbours count the same.

## Sources

- Urbanowicz, R. J., Meeker, M., La Cava, W., Olson, R. S., & Moore, J. H. (2018). Relief-Based
  Feature Selection: Introduction and Review. Journal of Biomedical Informatics, 85, 189-203.
  Freely readable at arxiv.org/abs/1711.08421. Scores from neighbours that notice interactions
  without trying each combination, weaker scores as unrelated columns grow in number, and that a
  score doesn't say which columns work together or whether one matters alone.
- Wikipedia's article on the Relief algorithm, en.wikipedia.org/wiki/Relief_(feature_selection):
  the original algorithm, ReliefF's several neighbours and Manhattan distance, RReliefF for a
  number Target, and that it doesn't tell repeated columns apart. The shuffle test, the 500 rows
  and the percentile scale are Toolbox choices.
