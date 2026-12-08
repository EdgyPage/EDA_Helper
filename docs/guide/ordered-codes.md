# Ordered category codes

Level: Green Belt
Kind: Method
Runs as: `encodings.ordered_codes_of`
Source checked: yes

## What it is

An ordered category code is the position of a level in the confirmed order, starting at zero.
For low, medium and urgent, the codes are 0, 1 and 2.

## When the Toolbox runs or proposes it

The planned category catalog uses these codes for ordered category Predictors after the Split
in Explore's models step.

## What it assumes, and how the Toolbox checks

The column has a confirmed order. The Toolbox uses that order in every part of the Split and
reads no Targets to choose it. The separate code `-1` marks a missing value.

## Its effect size, and how to read it

The number tells you the position of a level. Moving up one level moves the code by one.

## What it can't tell you

Equal steps between codes do not show that the real differences between levels are equal.

## Sources

- pandas' documentation, “Categorical data”,
  pandas.pydata.org/pandas-docs/version/2.2/user_guide/categorical.html, describes the
  declared category order, integer codes and the missing-value code.
