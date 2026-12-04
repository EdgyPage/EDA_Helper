# Combination Predictors

Level: Green Belt
Kind: Method
Runs as: `suite_transforms: combination`
Source checked: yes

## What it is

A new number column you name in the Run file, made from two or more number columns: a ratio
(revenue per order), a product, a difference (price less cost) or a sum. It puts into one
Predictor something you know the business reads that way.

## When the Toolbox runs or proposes it

Only when the Run file names it, in its `combinations` section: each a `name`, an `operation`
("ratio" or "difference" of two columns, in order; "product" or "sum" of two or more) and its
`columns`. prepare makes a Proposal for each, so its Lineage records it, and the new column sits
beside the columns it is made from, which stay. The Toolbox never makes a combination itself:
explore lists the pairs its shallow tree splits on together as candidates you may name.

## What it assumes, and how the Toolbox checks

That each column named is a number column here; a name that isn't there is refused. A row
missing any of its columns is missing in the new one, and so is a ratio whose second column is
0; the Proposal counts both.

## Its effect size, and how to read it

Read in its own units: "revenue per order is $3.10 higher at the south site (95% interval $2.40
to $3.80, n = 1,200)".

## What it can't tell you

Whether the combination means more than its parts. A ratio of two columns can correlate with
another ratio that shares its denominator even when the columns themselves don't; check the
parts too.

## Going further

A ratio's spread can be wide when its denominator is often small; its skew may then lead to a
transform Proposal of its own, made from the new column alone.

## Sources

- Wikipedia, "Spurious correlation of ratios",
  en.wikipedia.org/wiki/Spurious_correlation_of_ratios: Pearson's finding that ratios sharing a
  denominator correlate even when their parts don't, more so the more the denominator varies.
