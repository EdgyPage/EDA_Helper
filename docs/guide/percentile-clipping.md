# Percentile clipping

Level: Green Belt
Kind: Method
Runs as: `features.proposed_number_features`, `features.fit_features`, `features.apply_feature`
Source checked: yes

## What it is

A transformed number Predictor with a lower and an upper limit. Values beyond one of
the limits become that limit. Values inside the limits keep their measured value.

## When the Toolbox runs or proposes it

The Toolbox checks the outer fences, three interquartile ranges below the 25th percentile
and above the 75th percentile. The interquartile range is the distance between those two
percentiles. If more than 1% of observed Training values fall outside the fences, counting
both tails together, the Toolbox suggests clipping.

Clipping replaces values below the 1st Training percentile or above the 99th Training
percentile with the corresponding limit.

## What it assumes, and how the Toolbox checks

The Toolbox works out the outlier fences and clipping limits from Training only. It saves
the clipping limits and uses them again on Validation, Confirmation and new rows. Missing
numbers stay missing.

## Its effect size, and how to read it

The clipped Predictor has the same units as the original. With limits of 1 and 99, the
values -8, 31 and 1,000 become 1, 31 and 99.

## What it can't tell you

The outlier check cannot tell whether an extreme value is a mistake. Extreme values can
carry information. Read the original distribution before deciding whether to clip.

## Sources

- NumPy documentation, `numpy.quantile`,
  numpy.org/doc/stable/reference/generated/numpy.quantile.html. The default method estimates
  percentiles by linear interpolation between ordered values.
- NIST/SEMATECH e-Handbook of Statistical Methods, "Box Plot",
  www.itl.nist.gov/div898/handbook/eda/section3/boxplot.htm. Quartiles and the outer fences
  three interquartile ranges beyond the box. The share used to propose clipping and the
  clipping limits are Toolbox choices.
