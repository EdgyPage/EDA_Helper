# The bootstrap interval

Level: Black Belt
Kind: Method
Runs as: `intervals.bootstrap_interval`
Source checked: no

## What it is

An interval made by resampling the data itself rather than from a formula. The Toolbox draws a
new sample of the same size from the rows, with replacement, measures the effect size on it, and does
that 2,000 times; the middle 95% of those 2,000 measures is the interval. It needs no formula
for the measure's spread, so it works for measures that have none, such as a difference in
medians.

## When the Toolbox runs or proposes it

For every effect size with no analytic interval (the difference in medians, epsilon squared,
Cramer's V for Mood's median), and in place of an analytic interval that leans on the mean being
close to normal (the difference in means, Cohen's d, Hedges' g, eta and omega squared) when a
group has fewer than 30 rows or is too skewed for its size: Cochran's rule asks for more than 25
times the skew squared in rows. The Report says beside each interval that it is a bootstrap one,
with its 2,000 resamples, its seed and why.

## What it assumes, and how the Toolbox checks

That the rows are independent of each other: each group is resampled within itself, at its own
size. Where rows move together in time, the block bootstrap is used; where rows of one Unit move
together, the Unit-resampled interval. It is seeded, so a run gives the same interval each time.
When the measure can't be computed on some resample, such as a tiny group drawn as one repeated
value, it gives no interval, and the claim is shown greyed with that reason.

## Its effect size, and how to read it

It is an interval, read like any other: "Orders at the south site take a median 0.6 days longer
(95% interval 0.3 to 0.9 days, percentile bootstrap, 2,000 resamples, seed 7, n = 400)."

## What it can't tell you

More than the sample holds: with very small groups it is too narrow, since a resample can't hold
values the sample never saw.

## Going further

This is the percentile interval: the 2.5th and 97.5th percentiles of the resampled measures
(Efron and Tibshirani 1993, ch. 13). The bias-corrected (BCa) interval is better in small
samples, but needs the measure recomputed once per row, too slow on large groups. The Toolbox's
own software checks hold its coverage: on skewed (exponential) samples of 40 it holds the true
mean about 91 times in 100, against the 95 it aims at, as percentile intervals do in samples
this small.

## Sources

- Efron, B., & Tibshirani, R. J. (1993). An Introduction to the Bootstrap. Chapman and Hall, ch.
  6 and 13. The method and the percentile interval.
- Cochran, W. G. (1977). Sampling Techniques, 3rd ed., Wiley, section 2.15. When it is used in
  place of an analytic interval.
