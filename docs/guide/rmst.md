# Restricted mean time to the event

Level: Beyond
Kind: Method
Runs as: `survival.restricted_mean_of`, `survival.restricted_mean_difference_of`
Source checked: no

## What it is

The mean number of days a Unit goes without the event up to a horizon: 365 days, the last
horizon, unless the Run file gives another. It is the area under the Kaplan-Meier curve up to
that horizon. Unlike the plain mean time to the event, it can be read while some Units are
still waiting at the data's end (censored), since it never looks past the horizon.

## When the Toolbox runs or proposes it

explore gives it for a Target of kind time to event, for each level of a category Predictor
drawn as a Kaplan-Meier curve, and the difference between two levels with its interval.

## What it assumes, and how the Toolbox checks

- The data rules of the Kaplan-Meier curve: one row per Unit, late entry, a zero or negative
  time left out, and censoring that has nothing to do with the event.
- Units followed up to the horizon: where every Unit of a group left the data before day
  365, the curve stops early and the area past it is read as the curve's last share.
- No proportional hazards needed: it stays readable where the curves cross and the hazard ratio
  doesn't hold.

## Its effect size, and how to read it

The difference in days, with its interval: "within the first year, south's customers stayed 77
days fewer than north's before churning (95% interval 69 to 85 days)". A difference of 0 means
the two groups' curves enclose the same area up to the horizon.

## What it can't tell you

Anything past the horizon. Nor why the groups differ: the Units in one group may differ from
another's in ways the Predictor doesn't name.

## Going further

The area is a sum of rectangles, one for each step of the curve. Its variance adds, for each day
an event was seen, the square of the area from that day to the horizon times d divided by
n times (n less d) (Greenwood's terms), so a late event, with little area left after it, weighs
little.
The difference of two groups adds their variances, the groups being independent, and its
interval and p-value read the difference over its standard error on the normal curve.

## Sources

- Royston, P. and Parmar, M. K. B. (2013), BMC Medical Research Methodology 13, article 152:
  the restricted mean as an alternative to the hazard ratio, and why it holds without
  proportional hazards.
- Klein, J. P. and Moeschberger, M. L. (2003), Survival Analysis, 2nd ed., section 4.5: the
  restricted mean and its variance.
