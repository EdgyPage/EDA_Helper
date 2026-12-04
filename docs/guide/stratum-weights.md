# Stratum weights in the Split

Level: Black Belt
Kind: Method
Runs as: `split.split_of`
Source checked: no

## What it is

A weight on each row of the Split that puts each stratum back at its real share when a part's
rows are added up. The Split gives each held-out part at least 100 rows and 5 Units of every
stratum (each group the Run file's strata, or its Grouping columns, make) that has enough, so a small site is judged on
enough rows to say something. That gives small strata more than their share of a held-out part.
A model's overall score on that part would then lean toward the small strata; weighted by the
stratum weights, it estimates the score on the real mix of rows.

## When the Toolbox runs or proposes it

Whenever the Split is made, in prepare: every kept row gets its weight, and a row left out (a
buffer day, or a Unit held in another part) gets 0. The weights are kept with the Split, for
an overall score on a part to be weighted by; a score for one stratum alone needs no weight.

## What it assumes, and how the Toolbox checks

That the rows of a stratum in a part stand for that stratum's rows in the whole data, which the
Split's match checks (the standardized mean difference, the KS statistic and the energy
distance) are there to show. A stratum too small for the floors keeps its share and is marked
too small to judge, so its weight stays near 1.

## Its effect size, and how to read it

None of its own: it changes how a part's score is added up, not any one row's error. Read it
from the coverage table: "harbour: 2.0% of all rows, 6.0% of the Validation part, weight 0.33
there". A weight well below 1 marks a stratum the floors raised; one above 1, a stratum the part
holds less of than the whole.

## What it can't tell you

How well the model does in a small stratum: the weight shrinks that stratum's say in the overall
score on purpose. Read each stratum's own score for that, from its own rows.

## Going further

A row's weight is its stratum's share of all kept rows divided by its stratum's share of the
row's part, so the weighted shares of each part equal the whole data's. This is the weighting of
stratified sampling (Cochran), the same as post-stratification in a survey: sample some groups
more heavily so each is measured well, then weight back to estimate the whole.

## Sources

- Cochran, W. G. (1977). Sampling Techniques, 3rd ed. Wiley, chapter 5. Stratified sampling and
  its weights.
- Penn State STAT 506, "Stratified Sampling", online.stat.psu.edu/stat506/lesson/6, freely
  readable: estimating a whole from strata sampled at different rates.
- Wikipedia, "Stratified sampling", en.wikipedia.org/wiki/Stratified_sampling: strata, their
  shares, and weighting back to the whole.
