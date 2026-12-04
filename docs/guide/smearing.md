# Smearing

Level: Beyond
Kind: Method
Runs as: `suite_transforms.smeared_means`
Source checked: yes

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
correction is off. A Gamma model (a model for a positive, right-skewed Target that predicts its
mean directly, without a log) needs no such correction; explore proposes it beside log-OLS.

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

- Wikipedia, "Smearing retransformation", en.wikipedia.org/wiki/Smearing_retransformation: the
  bell-curve correction, exp(half the residuals' variance), and that it rests on a bell curve.
- Wikipedia, "Log-normal distribution", en.wikipedia.org/wiki/Log-normal_distribution: exp of the
  log's mean is the median, below the mean, exp(μ + σ²/2).
- Dagdoug, M. and Haziza, D. (2026). A Debiased Machine Learning Single-Imputation Framework for
  Item Nonresponse in Surveys. arXiv 2611.01485, appendix F.2.2. Freely readable at
  arxiv.org/abs/2611.01485. exp of a fitted log-mean does not recover the mean; Duan's factor is
  the mean of the residuals' exps, and one factor serves only when the residuals' spread does not
  change along the model.
- Mihaylova, B., Briggs, A., O'Hagan, A. and Thompson, S. G. (2011). Review of Statistical Methods
  for Analysing Healthcare Resources and Costs. Health Economics. Freely readable at
  pmc.ncbi.nlm.nih.gov/articles/PMC3470917. Duan's smearing needs no bell curve but a steady
  spread, and a Gamma model is fitted on the Target's own scale, with nothing to transform back.
