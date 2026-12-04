# The 25th-to-75th-percentile contrast

Level: Black Belt
Kind: Method
Runs as: `effect_sizes.percentile_contrast`
Source checked: no

## What it is

How much a model says the Target moves when a numeric Predictor goes from its 25th percentile to
its 75th, across the middle half of the values it really takes. A slope of $1.50 per staff hour
means little until it is set against how far staff hours move; over the middle half of the data,
10 to 30 hours, it is $30.

## When the Toolbox runs or proposes it

effects gives it for each Node's numeric Predictor. effects fits one model per Node, which
adjusts for what the Causal graph says must be held fixed and reads that Node's Predictor's
slope; this contrast turns the slope into the Target's units, so Predictors in different units
(hours, dollars, days) can be read side by side.

## What it assumes, and how the Toolbox checks

That the model's slope holds across the middle half of the Predictor: a straight line there. Its
interval is the slope's interval times the same spread, so it carries whatever the model
assumed. The 25th and 75th percentiles are the Predictor's exact percentiles.

## Its effect size, and how to read it

effects words every effect inside "if the drawn graph is right and complete", the drawn graph
being the Causal graph the person drew: "If the drawn graph is right and complete, moving staff
hours from 10 to 30 a day, their 25th to 75th percentile, goes with $30 more revenue a day (95%
interval $20 to $40, n = 500)."

## What it can't tell you

What happens outside the middle half, where the model saw few rows; nor anything beyond what the
drawn graph allows.

## Going further

Standardized coefficients rank Predictors by how much they vary in this sample, not by how much
they matter, and so mislead when compared across Predictors (Greenland, Schlesselman and Criqui
1986). A contrast between two named values of each Predictor, in the Target's units, avoids
that. The epidemiology literature calls such a Predictor an exposure.

## Sources

- Greenland, S., Schlesselman, J. J., & Criqui, M. H. (1986). The fallacy of employing
  standardized regression coefficients and correlations as measures of effect. American Journal
  of Epidemiology, 123(2), 203-208. Why a contrast in natural units.
