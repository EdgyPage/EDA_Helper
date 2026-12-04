# The calibration curve

Level: Black Belt
Kind: Method
Runs as: `suite_models.calibration_curve_of`
Source checked: yes

## What it is

A check of whether a model's chances can be read as they stand. The Validation rows are sorted
by the chance of a yes the model gave them and cut into 10 bins of about equal rows. In each
bin, the mean chance the model gave is set beside the share of rows that were yes. A model whose
chances mean what they say has the two close in every bin: of the rows given about 30%, about
30% were yes.

## When the Toolbox runs or proposes it

explore draws one for every model that gives chances (a yes/no Target, and each class of a
Target of several classes against the rest), on the Validation part, beside its AUC and its
calibration measure.

## What it assumes, and how the Toolbox checks

Enough rows in each bin for its share to settle: with a few hundred Validation rows, each bin's
share moves by several points by chance alone. The Report's chart shows each bin's rows and its
share's 95% Wilson score interval, which treats the rows as independent, so it may be narrower
than an interval resampling whole Units. In the calibration table, each bin's two shares are
weighted by the Split's stratum weights (`split_stratum_weight`), so they estimate the mix of
strata in all the data even where the Split drew a small stratum into the Validation part beyond
its share of all the data. The bins still hold about equal rows, and the Report's calibration
chart counts each row once, unweighted.

## Its effect size, and how to read it

The gap between the two shares in each bin: "the bin of rows given 61% to 68% (310 rows) were
yes 48% of the time", so the model gives too high a chance there. A model can rank rows well (a
high AUC) and still give chances that run high or low throughout.

## What it can't tell you

Why the chances are off; and anything about rows with chances the Validation part holds few of.

## Going further

This is a reliability diagram with equal-count bins. A single number, the calibration measure in
the Segment measures, is the overall share of yes less the mean chance.

## Sources

- Wikipedia, "Calibration (statistics)", en.wikipedia.org/wiki/Calibration_(statistics): lead
  and section "In probability prediction and forecasting", a forecaster is well calibrated when
  of the events given 30%, about 30% happen; and section "In classification", a classifier can
  separate the classes well and still be poorly calibrated.
- scikit-learn's user guide, "Probability calibration" (section 1.16.1, "Calibration curves"),
  scikit-learn.org/stable/modules/calibration.html: calibration curves, also called reliability
  diagrams, plot each bin's fraction of positives against its mean predicted chance.
- scikit-learn's API reference, "sklearn.calibration.calibration_curve",
  scikit-learn.org/stable/modules/generated/sklearn.calibration.calibration_curve.html: its
  `quantile` strategy, bins with the same number of rows.
- Wikipedia, "Binomial proportion confidence interval",
  en.wikipedia.org/wiki/Binomial_proportion_confidence_interval: section "Wilson score
  interval", closer to its stated coverage than the normal-approximation interval, and usable
  with small samples and shares near 0 or 1.
