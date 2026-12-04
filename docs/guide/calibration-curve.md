# The calibration curve

Level: Black Belt
Kind: Method
Runs as: `suite_models.calibration_curve_of`
Source checked: no

## What it is

A check of whether a model's chances can be read as they stand. The Validation rows are sorted
by the chance of a yes the model gave them and cut into 10 bins of equal rows. In each bin, the
mean chance the model gave is set beside the share of rows that were yes. A model whose chances
mean what they say has the two close in every bin: of the rows given about 30%, about 30% were
yes.

## When the Toolbox runs or proposes it

explore draws one for every model that gives chances (a yes/no Target, and each class of a
Target of several classes against the rest), on the Validation part, beside its AUC and its
calibration measure.

## What it assumes, and how the Toolbox checks

Enough rows in each bin for its share to settle: with a few hundred Validation rows, each bin's
share moves by several points by chance alone. The Report shows each bin's rows.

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

- Wikipedia, "Calibration (statistics)": calibration of probability forecasts.
- scikit-learn's user guide, "Probability calibration": calibration curves with equal-count
  bins.
