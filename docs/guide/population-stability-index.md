# Population stability index

Level: Black Belt
Kind: Method
Runs as: `drift.psi_between_parts`, `drift.psi_between_years`
Source checked: yes

## What it is

The population stability index, or PSI, compares the shares of rows in each bin for one
Predictor. It measures how much that Predictor's distribution differs between two groups.

## When the Toolbox runs or proposes it

For a Split, the reference is Training. The Toolbox compares it with Validation and with
Confirmation separately, using Predictor values alone. For a year comparison, the earliest
year with a date is the reference. Each later year is compared with it. Use the periods
Workflow to look for possible shift boundaries within a year.

## What it assumes, and how the Toolbox checks

Both groups use the same bins. For numbers, the Toolbox cuts at the reference's deciles,
the values at each tenth of its distribution, with repeated cuts combined. If the reference
has one measured value, that value gets its own bin, apart from other measured values.
Categories use their levels. Missing values have their own bin. If a bin has rows in one
group only, the other group's share is zero and the logarithm has no finite result. The
numeric PSI cell is blank and the reading is large. If one group has no rows at all, its
numeric PSI cell is blank and the reading is unavailable. The table gives the reason.

## Its effect size, and how to read it

The index has no units and is zero when all bin shares match. Read a value below 0.10 as
stable, 0.10 through 0.25 as moderate, and above 0.25 as large. These thresholds describe a
shift.

For example, suppose half the deliveries went to each of two sites in Training, compared
with 60% and 40% in Validation. The PSI is about 0.04, a stable reading at those thresholds.

## What it can't tell you

This measure compares one Predictor at a time. It can miss a shift in combinations of
Predictors, even when each distribution on its own looks stable. A newly occupied bin can
reflect a few rows, so check the counts before interpreting an unbounded value.

## Going further

For each bin occupied in both groups, multiply the difference in its two shares by the
natural logarithm of their ratio. Sum the results. Bins empty in both groups contribute zero.

## Sources

- Yurdakul, B., and Naranjo, J. (2020). Statistical properties of the population stability
  index. Journal of Risk Model Validation 14(4), 89–100, DOI 10.21314/JRMV.2020.227.
  Sections 1 and 2 give the index, the cutoffs and their limits.
