# Mutual information

Level: Black Belt
Kind: Method
Runs as: `screens.mutual_information`
Source checked: yes

## What it is

A measure of how much knowing one column tells you about another, whatever shape the relation
takes. A correlation looks for a straight line; mutual information also sees a curve, a relation
that rises and then falls, or a Predictor that changes only how much the Target varies. As a
screen of Predictors, it answers "does this Predictor, read alone, tell us anything about the
Target?"

## When the Toolbox runs or proposes it

`screens.mutual_information` reads every Predictor of one Target on its Training rows.

Explore runs it once for each Target its guided search looks at (see "Guided search"). VIF
pruning, with its cutoff of 10 (see "Pruning Predictors by VIF"), then drops kept Predictors
that repeat others. What is left is the `mutual_information` list of the search's predictors
stage. You have nothing to decide here. The pruning Proposals you do decide on come from
another step of explore, and this pruning doesn't change them. The search tries every list on
the Validation rows: `full` (every Predictor), `pruned` (those your pruning Decisions keep),
`elastic_net` (those an elastic net keeps), `grid` (those the one-Predictor tests keep),
`mutual_information`, `relief` and `stability`. It keeps every Predictor unless another list is
shown better there. A Predictor this screen leaves out stays in that full list.

A number, the Target too, is cut into 10 bins holding equal counts of rows, and a number with 10
distinct values or fewer keeps its own values. A category is read by its levels, its missing
values being one of them. For each Predictor the screen counts the rows in every pair of a
Predictor bin and a Target bin, and scores how far those counts are from what no relation would
give.

## What it assumes, and how the Toolbox checks

- **A score above 0 isn't yet a relation.** The bins never line up perfectly evenly, so noise
  scores a little above 0 as well, and a Predictor with more bins scores more. So the score is
  never read alone: a shuffle test compares it with the scores of 1,999 shuffled copies of the
  Target (see "The shuffle test").
- **Many Predictors are judged together.** The p-values of a Target's Predictors are adjusted for
  that (see "The Benjamini-Hochberg adjustment"), and a Predictor is kept where its adjusted
  p-value is at most 0.05.
- **Rows can be exchanged.** Where the rows have a Unit key, whole Units are shuffled.
- **Equal values on the edge of a bin**, such as many orders of the same size, are dealt at
  random, from the run's seed, to the two bins, so every bin keeps its share of the rows. A
  Predictor where one value fills several bins loses a little of its score to this.

## Its effect size, and how to read it

The score is 0 when the two columns are unrelated and grows as one tells more about the other. It
has no business unit and no direction. For example, "Order size: score 0.21, adjusted p = 0.004"
says that order size tells something about packing time beyond what shuffled copies show, but not
whether larger orders take longer. The largest possible score depends on the Target ("Going
further" gives two examples), so 0.21 isn't large or small by itself. Read the size and direction
from the graph and the test of that pair.

## What it can't tell you

- Which way the Target moves, by how much, or why.
- Whether a Predictor adds anything to the others. Two Predictors that repeat each other can both
  be kept; VIF pruning then looks for that overlap.
- Whether a Predictor matters only together with another. Each is read alone, so a pair is missed
  where neither Predictor alone tells anything about the Target.

## Going further

Mutual information compares the share of rows in each pair of bins, p(x, y), with the share that
no relation would give, p(x) times p(y). It is the sum over the pairs of p(x, y) times log(p(x, y)
/ (p(x) p(y))). The Toolbox uses the natural logarithm, so the unit is the nat.

A yes/no Target that is yes half the time has a largest possible score of log 2, about 0.69: the
Predictor then settles the Target completely. A Target in 10 equal bins has a largest possible
score of log 10, about 2.30. So scores for different Targets aren't on one scale.

With rows shuffled one by one, the copies' scores depend only on how many rows each bin holds.
Predictors with the same bin sizes therefore share one set of copies. Where whole Units move, the
copies also depend on how the bins lie across the Units, so each Predictor has its own set.

## Sources

- Wikipedia, "Mutual information", en.wikipedia.org/wiki/Mutual_information: the definition as the
  joint distribution compared with the product of the two separate ones, 0 exactly when the two
  are unrelated, never below 0, and the nat as its unit with the natural logarithm. The bins, the
  copies and the threshold are Toolbox choices.
