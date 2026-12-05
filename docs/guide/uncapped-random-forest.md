# An uncapped random forest (out of the suite)

Level: Black Belt
Kind: Method
Runs as: `suite_models: uncapped_random_forest`
Source checked: yes

## What it is

A random forest (see "The size-capped random forest") whose trees grow until each leaf holds a row
or a few, scikit-learn's default.

## When the Toolbox runs or proposes it

Never: it is out of the suite. Naming it in the Run file's suite is refused, with what to run
instead. A tree grown to single rows has about as many leaves as rows, so a hundred of them at a
million rows hold over a hundred million nodes: past 2 GB, the peak the Toolbox is built to
stay within. The size-capped random forest, proposed where the data bends, or named in the
suite, caps each tree at 1,000 leaves and 20,000 rows; gradient boosting always runs.

## What it assumes, and how the Toolbox checks

Nothing is checked, since it never runs.

## Its effect size, and how to read it

None: it has no coefficients, and the suite gives it no scores.

## What it can't tell you

Anything in this Toolbox. Its leaves of single rows also fit the Training part's noise, which the
cap's larger leaves smooth.

## Going further

A tree grown until its leaves hold a few rows has about as many leaves as rows, so a forest's size
grows with its trees times the rows. Capping the leaves and the rows each tree is grown on fixes
it: a hundred trees of 1,000 leaves are about 15 megabytes at any number of rows, at the cost of
some fine detail that gradient boosting, beside it, picks up.

## Sources

- Wikipedia, "Random forest", en.wikipedia.org/wiki/Random_forest: the model, the mean of many
  deep trees, each grown on a draw of rows.
- scikit-learn's user guide, "Ensembles", scikit-learn.org/stable/modules/ensemble.html: with the
  default settings the trees are grown fully, and a forest's size grows as its trees times its
  rows (times the log of the rows); `max_leaf_nodes` and the like shrink it.
