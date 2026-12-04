# Deep learning (out of the suite)

Level: Black Belt
Kind: Method
Runs as: `suite_models: deep_learning`
Source checked: no

## What it is

Neural networks of many layers, each layer a weighted sum of the one before passed through a bend,
fitted by small steps down the slope of their misses. They are strong on images, sound and text.

## When the Toolbox runs or proposes it

Never: it is out of the suite. Naming it in the Run file's suite is refused, with what to run
instead. It needs software beyond the five the Toolbox may use (numpy, pandas, SciPy, statsmodels
and scikit-learn), many settings tuned by hand (layers, sizes, steps, stopping), and gives no
coefficients to read. On tables of business data, gradient boosting, which always runs, is a
strong model that needs none of that.

## What it assumes, and how the Toolbox checks

Nothing is checked, since it never runs.

## Its effect size, and how to read it

None: it has no coefficients, and the suite gives it no scores.

## What it can't tell you

Anything in this Toolbox. Where it is used elsewhere, how a Predictor moves its predictions takes
other methods to read.

## Going further

On tables of mixed numbers and categories, tree ensembles such as gradient boosting are commonly
used in place of neural networks, needing far less tuning; the suite leaves neural networks out
rather than add software the work computer doesn't have.

## Sources

- Wikipedia, "Deep learning": the method and what it needs.
- Wikipedia, "Gradient boosting": the tree ensemble the suite runs instead.
