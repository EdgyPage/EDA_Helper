# The shallow tree

Level: Black Belt
Kind: Method
Runs as: `suite_models: shallow_tree`
Source checked: no

## What it is

A decision tree of at most three levels of splits, so it reads as a handful of rules, such as
"site in {harbour, quay} and staff ≤ 8.5: predicts 41 minutes". Each split sends rows left or
right on one Predictor, chosen to make the two sides as different in the Target as it can.

## When the Toolbox runs or proposes it

explore always fits it for every Target, on the full and the pruned lists of Predictors (the
pruned list is what is left once the collinearity step has dropped Predictors that repeat each
other; see the entry on VIF pruning), on a seeded sample of at most 200,000 Training rows,
stated with the fit. Each leaf holds at least 100 rows and 1% of the rows. The Report shows its
rules, and lists each pair of columns it splits on one directly below the other as a candidate
combination Predictor: a pair that may matter together. explore proposes no combination itself;
the person may name one in the Run file for prepare to make.

## What it assumes, and how the Toolbox checks

Nothing about the data's shape. A category's levels are put in order of the Target's mean among
their rows before the tree reads them (for a Target of several classes, by the share of its most
common class), so a split sends a set of levels one way; this finds the best such split of a
category for a number or yes/no Target in one pass.

## Its effect size, and how to read it

Each leaf's prediction and rows: the median miss and skill against the baseline on the
Validation part say how much its few rules capture.

## What it can't tell you

Whether a split is the only one that would do: a slightly different sample can split on another
Predictor that carries the same information. A candidate pair is a lead to look at, not a
finding.

## Going further

The tree is scikit-learn's CART: each split makes the squared misses (a number or count Target)
or the Gini impurity (yes/no and classes) of its two sides as small as it can.

## Sources

- Wikipedia, "Decision tree learning": trees, splits and impurity.
- Hastie, Tibshirani and Friedman, "The Elements of Statistical Learning", section 9.2.4, a free
  book from its authors: ordering a category's levels by the Target's mean to split it.
