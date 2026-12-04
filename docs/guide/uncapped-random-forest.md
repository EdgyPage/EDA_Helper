# An uncapped random forest (out of the suite)

Level: Black Belt
Kind: Method
Runs as: `suite_models: uncapped_random_forest`
Source checked: no

## What it is

A random forest (see "The size-capped random forest") whose trees grow until each leaf holds a row
or a few, scikit-learn's default.

## When the Toolbox runs or proposes it

Never: it is out of the suite. Naming it in the Run file's suite is refused, with what to run
instead. A tree grown to single rows has about as many leaves as rows, so a hundred of them at a
million rows hold hundreds of millions of nodes: past 2 GB, the work computer's peak. The
size-capped random forest, proposed where the data bends, or named in the suite, caps each tree at
1,000 leaves and 20,000 rows; gradient boosting always runs.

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
it: a hundred trees of 1,000 leaves are a few megabytes at any number of rows, at the cost of some
fine detail that gradient boosting, beside it, picks up.

## Sources

- Wikipedia, "Random forest": the model and its fully grown trees.
- scikit-learn's documentation, "Ensembles": a forest's size with its default settings.
