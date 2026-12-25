# The 25th-to-75th-percentile contrast

Level: Black Belt
Kind: Method
Runs as: `effect_sizes.percentile_contrast`
Source checked: yes

## What it is

The gap in the Target that a model's straight line gives between a numeric Predictor's 25th
percentile and its 75th, across the middle half of the values it really takes. By itself it
describes how the two go together, not what changing the Predictor would do. A slope of $1.50 per
staff hour means little until it is set against how far staff hours move; over the middle half of
the data, 10 to 30 hours, it is $30.

## When the Toolbox runs or proposes it

explore gives it for each number Predictor against a number or yes/no Target, from a straight line
through that one Predictor, which adjusts for nothing else. For a yes/no Target it is the change
in the share of yes, in percentage points.

effects gives it for each Node's numeric Predictor. effects fits one model per Node, which
adjusts for what the Causal graph says must be held fixed and reads that Node's Predictor's
slope; this contrast turns the slope into the Target's units, so Predictors in different units
(hours, dollars, days) can be read side by side.

## What it assumes, and how the Toolbox checks

That the model's slope holds across the middle half of the Predictor: a straight line there. Its
interval is the slope's interval times the same spread, so it carries whatever the model
assumed. The 25th and 75th percentiles are the Predictor's exact percentiles.

## Its effect size, and how to read it

explore words it as a gap. "order_value by items: change from items's 25th to its 75th
percentile 171.5 dollars (95% interval 156.9 to 186.1)" says that, on the straight line, orders at
the 75th percentile of items are worth 171.5 dollars more than orders at the 25th. For a yes/no
Target such as late, "change in the share of yes ... 4 percentage points" says that the share of
late orders is 4 points higher at the 75th percentile than at the 25th.

effects words every effect inside "if the drawn graph is right and complete", the drawn graph
being the Causal graph the person drew: "If the drawn graph is right and complete, moving staff
hours from 10 to 30 a day, their 25th to 75th percentile, goes with $30 more revenue a day (95%
interval $20 to $40, n = 500)."

## What it can't tell you

What happens outside the middle half: the other half of the rows lies there, and the contrast
doesn't describe it. In explore, it can't say whether the Predictor changes the Target, since
something else may move both, nor show a curve, such as a share of yes that rises and then falls.
In effects, it says nothing beyond what the drawn graph allows.

## Going further

Standardized coefficients rescale each slope by the Predictor's spread in this sample, so they
reflect how much it varies here as well as how much it matters, and can mislead when compared
across Predictors (Greenland, Schlesselman and Criqui 1986). A contrast between two named values
of each Predictor, in the Target's units, avoids that; the 25th to 75th percentile is the
contrast R's rms package gives by default for a numeric Predictor. The epidemiology literature
calls such a Predictor an exposure.

## Sources

- Wikipedia, "Standardized coefficient", en.wikipedia.org/wiki/Standardized_coefficient,
  "Advantages and disadvantages". That standardizing by the sample's standard deviations can
  mislead, since a coefficient then carries the particularities of the sample, with Greenland,
  Schlesselman and Criqui (1986) among the critics it cites.
- R's rms manual page for `summary.rms`,
  search.r-project.org/CRAN/refmans/rms/html/summary.rms.html. Effects over the inter-quartile
  range, from a numeric Predictor's 25th to its 75th percentile, as the default, with their
  intervals.
