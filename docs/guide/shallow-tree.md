# The shallow tree

Level: Black Belt
Kind: Method
Runs as: `suite_models: shallow_tree`
Source checked: yes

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

Its one setting, which the Run file's `suite.settings` may change under `"shallow_tree"`, is
`depth` 3 (from 2 to 5), the most levels of splits: a deeper tree finds more rules, but they read
less easily and follow the Training rows more closely; a shallower one gives fewer, broader rules.
A value outside its range runs as written, with a warning; the Report names it when it is changed.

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

- Wikipedia, "Decision tree learning", en.wikipedia.org/wiki/Decision_tree_learning: trees and
  splits, and CART's Gini impurity for classes and variance reduction for a number.
- scikit-learn's user guide, "Decision Trees", scikit-learn.org/stable/modules/tree.html: its trees
  are CART, splitting on the Gini impurity or the squared misses.
- Bacallado, S. and Taylor, J., Stanford STATS 202 notes, "Some details",
  web.stanford.edu/class/stats202/notes/Tree/Some-details.html: ordering a category's levels by the
  Target's mean among their rows, then splitting it as a number, finds the best split.
- Therneau, T. and Atkinson, E., "An Introduction to Recursive Partitioning Using the RPART
  Routines", section 6.2, cran.r-project.org/web/packages/rpart/vignettes/longintro.pdf: the same
  shortcut finds a category's best split for two classes and for a number Target.
