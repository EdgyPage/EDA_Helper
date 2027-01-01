# Combination Predictors

Level: Green Belt
Kind: Method
Runs as: `suite_transforms: combination`, `suite_transforms.training_combination_of`
Source checked: yes

## What it is

A Predictor made from two or more existing columns. A ratio can express revenue per order
and a difference can express price less cost. A combined category can describe a site and
shift together, such as `north | weekend`.

## When the Toolbox runs or proposes it

The Run file's `combinations` section gives each combination a `name`, an `operation` and
its `columns` in order. Prepare makes ratios and differences of two number columns, and
products and sums of two or more. Its Proposal lets you decide whether to add a combination
beside its original columns.

Three combinations learn from Training rows after the Split.
For `"slope by level"` and `"deviation from group"`, list a number column first and a
category or yes/no column second.

- `"slope by level"` makes a number column for each of the nine most common Training
  levels, plus one for any remaining Training levels. For example, a column for the north
  site takes the order size at that site and zero at the other fitted sites. A model can
  then give order size a different slope at each site.
- `"deviation from group"` subtracts the Training mean for that level. If the Training
  mean at the north site is six items, a north order with nine items gives a deviation of
  three.
- `"combined"` joins category or yes/no values in the order listed. Up to 50 distinct
  Training combinations, it keeps the 15 most common separately and pools the rest.
  Above 50 it uses target encoding, which measures the
  combination's Training Target mean outside the row's Unit.

The interaction checker returns Proposals for combinations that pass its Validation
test. See the "Interaction Feature" entry for how it compares the two fits. The replay
function takes an accepted Proposal's saved change and the same Split to rebuild its
columns.

## What it assumes, and how the Toolbox checks

Each source column must be present and have the type the operation needs. A row missing any
of the numbers for an arithmetic combination gives a missing result. A zero denominator
also gives a missing ratio. The Prepare Proposal counts both.

The Training-fitted operations use the same levels and means when applied to a later part
of the Split. A new slope level goes into the pooled column if one was fitted. Otherwise,
its slopes are missing. A deviation is missing when its level has no observed Training mean.
An unfamiliar combination in the pooled category uses Other. For an encoded combination
without outside-Unit support, the fallback is the Training Target mean outside that Unit
across all combinations.

## Its effect size, and how to read it

Read in its own units: "revenue per order is $3.10 higher at the south site (95% interval $2.40
to $3.80, n = 1,200)".

## What it can't tell you

Whether the combination means more than its parts. A ratio of two columns can correlate with
another ratio that shares its denominator even when the columns themselves don't; check the
parts too.

## Going further

A ratio's spread can be wide when its denominator is often small; it can then be skewed.
prepare proposes no transform for that. explore's guided search tries the column as it is and
straightened.

## Sources

- Wikipedia, "Spurious correlation of ratios",
  en.wikipedia.org/wiki/Spurious_correlation_of_ratios: Pearson's finding that ratios sharing a
  denominator correlate even when their parts don't, more so the more the denominator varies.
