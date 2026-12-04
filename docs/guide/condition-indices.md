# Condition indices

Level: Beyond
Kind: Method
Runs as: `collinearity.condition_indices`
Source checked: no

## What it is

Belsley, Kuh and Welsch's check for near-dependencies among the Predictors: combinations of
them that nearly cancel out, such as a parcel's weight from two scales, one in kilograms and one
in pounds, which differ only by each scale's error. Each condition index measures how close one
combination comes to cancelling out, from 1 (not at all close) up;
beside each, the share of each Predictor's estimated-effect variance that lies on it names the
Predictors the combination involves, which the VIF can't.

## When the Toolbox runs or proposes it

explore's collinearity step gives them beside the VIFs, from the Predictors alone, never a
Target. They always run, and inform the reader; the pruning Proposal reads the VIFs, not these.

## What it assumes, and how the Toolbox checks

Every column of the model, the intercept's too, is first divided by the square root of its sum
of squares, without taking off its mean, so a column's units (dollars, thousandths) don't
matter. statsmodels' own condition number,
in its regression summary, reads unscaled columns, so units alone can make it large; the
Toolbox never uses it as the verdict. A category takes one 0/1 column for each level but the
first, each with its own shares. An exact dependency's index would be endless; the computer's
arithmetic shows it as about 10^8.

## Its effect size, and how to read it

A row is marked a near-dependency when its index is over 30 and two or more coefficients, the
intercept counted as one, hold over half their variance on it (Belsley, Kuh and Welsch's rule).
"Index 41, with weight_kg 0.98 and weight_lb 0.97": the two weights nearly cancel, and a model
can hardly tell their effects apart. A near-dependency of the intercept and one Predictor means
that Predictor barely varies around its mean.

An index over 30 is a much higher bar than a VIF of 10: two Predictors with VIFs of 30 or so can
sit beside no near-dependency at all. The two checks answer different questions. Read the VIFs
for how much each Predictor's interval widens, which the pruning Proposal acts on, and the
condition indices for which Predictors a strong overlap involves.

## What it can't tell you

Whether the overlap matters for a given claim: that depends on the rows and the effect, as with
the VIF. Nor anything about a Target.

## Going further

With X the model's columns each scaled to length 1, its singular values d give the indices
`max(d) / d`. With v the matching singular vectors, Predictor j's share on index k is
`(v_jk² / d_k²) / sum over k of (v_jk² / d_k²)`. The Toolbox gets the same from the scaled
cross-product matrix X'X, built a chunk of rows at a time, whose eigenvalues are d².

## Sources

- SAS/STAT User's Guide, the REG procedure, "Collinearity Diagnostics" (freely readable): the
  scaling with the intercept, the condition indices and the variance shares, after Belsley, Kuh
  and Welsch (1980).
- Wikipedia, "Multicollinearity": what collinearity does and doesn't do to a model's estimates.
