# Partial dependence and ICE

Level: Black Belt
Kind: Method
Runs as: `understanding.model_curve_of`
Source checked: yes

## What it is

A model curve shows how predictions change when one Predictor varies. Imagine setting every
sampled order's distance to 10 km and predicting its delivery time with its other values
still in place. Repeat at each distance on the graph. The solid line, called partial
dependence, shows the mean prediction at each distance. Each faint individual conditional
expectation (ICE) line follows one order across those same distances.

## When the Toolbox runs or proposes it

A model curve takes a number Predictor used by the fitted model and a number or yes/no
Target. In explore, the best model for each Target gets curves for up to five Predictors
with the highest permutation importance. Use the Graph menu to ask for another model
and Predictor.

The Toolbox uses 20 evenly spaced values from the Predictor's 5th to 95th percentile among
complete Validation rows. It takes up to 2,000 of those rows for the mean, with up to 50 of
the same rows for the individual lines. For a yes/no Target, each prediction is the chance
of yes.

## What it assumes, and how the Toolbox checks

The graph is easiest to trust where the changed Predictor and the rows' other values make
combinations that occur in the data. When Predictors move together, varying one alone can
produce unfamiliar combinations. For instance, some of the shortest travel times may occur
only on nearby deliveries, yet the curve also combines those times with long distances. Read
the collinearity findings alongside the curve when Predictors overlap.

## Its effect size, and how to read it

Compare two points on the solid line to see how far the mean prediction moves, in the
Target's units or in probability. For example, the model might predict a mean of 2 days
at 10 km and 3 days at 30 km. Compare the shapes of the faint lines to see whether the
predictions move similarly for individual orders.

## What it can't tell you

The curves describe the model. Delivery times in the world may respond differently when
distance changes. Read the faint lines as examples of how individual predictions vary
among the sampled rows.

## Going further

The mean can look flat when predictions rise for some rows and fall for others. Lines
whose slopes differ can point to an interaction the fitted model uses. Check whether those
lines describe combinations that occur in the data before interpreting their shapes.

## Sources

- Goldstein, A., Kapelner, A., Bleich, J., & Pitkin, E. (2015). Peeking Inside the Black Box:
  Visualizing Statistical Learning With Plots of Individual Conditional Expectation.
  Journal of Computational and Graphical Statistics, 24(1), 44–65. Defines ICE and explains
  its relationship to partial dependence.
