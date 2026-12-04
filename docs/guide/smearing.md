# Smearing

Level: Beyond
Kind: Method
Runs as: `suite_transforms.smeared_means`
Source checked: no

## What it is

A correction that turns a model of a Target's log back into predicted means on the Target's own
scale. Undoing the log with exp alone gives a value nearer the median, below the mean, since a
long right tail pulls the mean up. Duan's smearing estimate multiplies each exp by one factor,
the mean of the exps of the model's residuals, and so gets the mean back.

## When the Toolbox runs or proposes it

explore's proposed log-OLS model uses it whenever it reports a mean on the Target's own scale,
such as predicted revenue in dollars. It reads the model's residuals on the rows it was fitted
on.

## What it assumes, and how the Toolbox checks

Nothing about the residuals' shape: that is why it is used over the bell-curve correction, which
multiplies by exp(half the residuals' variance) and is right only when the residuals follow a
bell curve. It does lean on their spread being the same along the model; where it widens, the
correction is off, and a Gamma model (a model for a positive, right-skewed Target that predicts
its mean directly, without a log) is better there; explore proposes it beside log-OLS.

## Its effect size, and how to read it

None of its own: it is how a prediction is stated. "Predicted revenue at the south site is $412 a
day (smeared from the log model)"; without smearing it would read lower, near the median.

## What it can't tell you

Anything about a single row: it corrects means, and a row's own value can lie far from its
predicted mean.

## Going further

For a model of `log(value)` with residuals e₁ … eₙ, the predicted mean is
`exp(prediction) × (1 / n) Σ exp(eᵢ)`. A test checks it recovers the true mean on data whose
errors are far from a bell curve, where exp alone falls well short.

## Sources

- Wikipedia, "Smearing retransformation": Duan's estimate and what it assumes.
