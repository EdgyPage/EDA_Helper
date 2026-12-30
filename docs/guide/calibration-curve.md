# The calibration curve

Level: Black Belt
Kind: Method
Runs as: `suite_models.calibration_curve_of`, `augmentation.validation_calibration_of`
Source checked: yes

## What it is

A check of whether a model's chances can be read as they stand. The Validation rows are sorted by
the chance of a yes the model gave them and cut into 10 bins of about equal rows. Rows given the
same chance always share a bin, so a model that gives few different chances has fewer bins: the
baseline, which gives every row one chance, has one. In each bin, the mean chance the model gave is
set beside the share of rows that were yes. A model whose chances mean what they say has the two
close in every bin: of the rows given about 30%, about 30% were yes.

## When the Toolbox runs or proposes it

explore makes one for every model that gives chances (a yes/no Target, and each class of a
Target of several classes against the rest), on the Validation part, beside its AUC and its
calibration measure. The Report shows it as a table, one row per bin, in each model's collapsed
"How this was computed" details.

For a fit with a calibration repair, the Toolbox returns a curve before the repair and one
after it. Both use the same real Validation rows.

## What it assumes, and how the Toolbox checks

Enough rows in each bin for its share to settle: with a few hundred Validation rows, each bin's
share moves by several points by chance alone. The table shows each bin's rows but no interval, so
read a small bin with care. Each bin's two shares are weighted by the Split's stratum weights
(`split_stratum_weight`), so they estimate the mix of strata in all the data even where the Split
drew a small stratum into the Validation part beyond its share of all the data. The bins themselves
count rows unweighted.

The check for repaired chances also fits the actual class on the log odds of the repaired
chances. It estimates an intercept and slope, with intervals that resample whole Units.
An intercept of 0 is the reference for zero offset on the log-odds scale. A slope of 1
is the reference for predictions with the right spread on that scale.

If both intervals include their reference values, the estimates are compatible with
the references and the check passes. Wide intervals can include both values even
when individual bins show gaps. If both intervals can
be estimated and either misses its reference value, the check warns of a mismatch.
If Validation has fewer than two Units, the fit cannot estimate the intercept and
slope, or a Unit resample cannot estimate them, the check gives a warning explaining
why it could not be made. Both curves and their real Validation row count are still
available.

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
