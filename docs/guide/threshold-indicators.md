# Threshold indicators for ordered categories

Level: Green Belt
Kind: Method
Runs as: `encodings.threshold_indicator_of`
Source checked: yes

## What it is

A threshold indicator answers a yes-or-no question about an ordered category. At a threshold
of medium, low is no, and medium and urgent are yes.

## When the Toolbox runs or proposes it

The planned category catalog proposes threshold indicators for ordered category Predictors
in Explore's models step. The Proposal names the level where yes begins. Accept it to include
the indicator in the plain fit, which uses the run's ordinary settings. The guided search can
also try a Proposal you have yet to answer. A rejected Proposal stays out of both the plain fit
and the guided search.

## What it assumes, and how the Toolbox checks

The threshold is a level in the confirmed order. Each part of the Split uses the same threshold.
The comparison reads the category value only and leaves missing values missing.

## Its effect size, and how to read it

The indicator tells you which side of the threshold the row falls on. The threshold level
itself counts as yes.

## What it can't tell you

The indicator groups levels together. In the example, it cannot distinguish medium from urgent.

## Sources

- pandas' documentation, “Categorical data”,
  pandas.pydata.org/pandas-docs/version/2.2/user_guide/categorical.html, explains comparisons
  against a level in an ordered category.
