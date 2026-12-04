# Condition indices

Level: Beyond
Kind: Method
Runs as: `collinearity.condition_indices`
Source checked: yes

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
intercept counted as one, hold over half their variance on it: the rule SAS's guide gives after
Belsley, Kuh and Welsch, with 30 the cutoff many authors use (Belsley, Kuh and Welsch take an
index around 10 as where weak dependencies may start to matter). "Index 41, with weight_kg 0.98
and weight_lb 0.97": the two weights nearly cancel, and a model can hardly tell their effects
apart. A near-dependency of the intercept and one Predictor means that Predictor barely varies
around its mean.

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

- SAS/STAT 14.1 User's Guide, the REG procedure, "Collinearity Diagnostics",
  support.sas.com/documentation/cdl/en/statug/68162/HTML/default/statug_reg_details24.htm. The
  scaling of X'X to 1s on the diagonal with the intercept kept in, the eigenvalues as the
  squares of X's singular values, the condition indices, the variance shares, the rule of a high
  index with shares over about 0.5 for two or more variables, and Belsley, Kuh and Welsch's
  (1980) index of around 10 for weak dependencies.
- Wicklin, R. (2020). Collinearity in regression: the COLLIN option in PROC REG. The DO Loop,
  SAS blogs, blogs.sas.com/content/iml/2020/01/23/collinearity-regression-collin-option.html.
  The cutoff of 30 many authors use, and the intercept counted among the variables.
- Wikipedia, "Multicollinearity", en.wikipedia.org/wiki/Multicollinearity. That overlap makes a
  model's estimates less precise, with larger standard errors, and the condition number as the
  largest singular value over the smallest.
