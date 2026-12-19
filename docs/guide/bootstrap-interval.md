# The bootstrap interval

Level: Black Belt
Kind: Method
Runs as: `intervals.bootstrap_interval`
Source checked: yes

## What it is

An interval made by resampling the data itself rather than from a formula. The Toolbox draws a new
sample of the same size from the rows, with replacement, measures the effect size on it, and does
that 2,000 times or more (see "The confidence level"). The interval is the middle of those measures,
as wide a share of them as the run's confidence level: the middle 95%, unless the Objective sets
another level. It needs no formula for the measure's spread, so it works for measures that have
none, such as a difference in medians.

## When the Toolbox runs or proposes it

For every effect size with no analytic interval (the difference in medians, epsilon squared,
Cramer's V for Mood's median), and in place of an analytic interval that leans on the mean being
close to normal (the difference in means, Cohen's d, Hedges' g, omega squared) when a group
has fewer than 30 rows or is too skewed for its size: Cochran's rule asks for more than 25 times the
skew squared in rows, so that a 95% interval for a mean holds the truth at least 94 times in 100.
The Report says beside each interval that it is a bootstrap one, with its count of resamples, its
seed and why. For a share of spread between groups (omega and epsilon squared) and for
Cramér's V (both kinds), it is centred on the estimate, and says so (see "Going further").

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

More than the sample holds: with small groups it tends to be too narrow, since a resample can't
hold values the sample never saw.

## Going further

This is the percentile interval: at 95%, the 2.5th and 97.5th percentiles of the resampled measures
(Efron and Tibshirani 1993, ch. 13). The bias-corrected and accelerated (BCa) interval is more
accurate, but its acceleration is estimated by a jackknife, the measure recomputed once with
each row left out, too slow on large groups. The Toolbox's own software checks hold its
coverage: on skewed (exponential) samples of 40 it holds the true mean about 91 times in 100,
against the 95 it aims at, as percentile intervals do in samples this small.

A percentile interval carries any bias its resamples have. A share of spread between groups
has one: resampling a small group shrinks its spread within and moves its mean (for epsilon
squared, its mean rank), so chance puts more spread between the groups in a resample than in
the sample. With many small
groups the resampled shares can all sit above the sample's, and the plain interval leaves out
its own estimate. For omega and epsilon squared the Toolbox therefore moves the interval
by the resamples' own bias, their mean less the estimate, so it is centred on the estimate,
and keeps it within 0 to 1. Centring takes out only the bias the resampling adds, so it is
made on a measure already corrected for chance. With 60 groups of 12 rows drawn from one
normal, uncorrected epsilon squared reads 0.062 and its centred interval, 0.025 to 0.103,
still leaves out the population's 0. Corrected, it reads 0, with an interval of 0 to 0.045,
and omega squared reads 0, with an interval of 0 to 0.046.

Cramér's V resamples the same way: each resampled table puts chance's association in a
second time. With 120 unrelated levels against 3 over 2,400 rows, V, bias-corrected, is 0.055,
and its plain interval ran from 0.190 to 0.256, wholly above it. Bergsma's correction takes
chance's share out of V squared (see "Cramér's V, bias-corrected"), so that is where the
resampling adds it back. The Toolbox therefore centres V squared's interval on the estimate's
square, keeps it within 0 to 1 and takes its root, as the correlation ratio eta's interval is
the root of omega squared's: 0 to 0.136.

Centred means moved, not made even on both sides. An interval kept within 0 to 1 can't reach
below 0, so an estimate at or near 0 sits at or near its interval's low end, as both examples
here do.

## Sources

- Wikipedia, "Bootstrapping (statistics)",
  en.wikipedia.org/wiki/Bootstrapping_(statistics). The method: resamples of the data's own size
  drawn with replacement, the percentile interval, the block bootstrap for rows that move together
  in time, and resampling whole groups for clustered rows. Its sections "Bias, asymmetry, and
  confidence intervals" and "Methods for bootstrap confidence intervals": a bias in the
  resamples carries into the interval, and the percentile interval suits resamples spread
  evenly about an estimate that is median-unbiased.
- Helwig, N. E. (2017). Bootstrap Confidence Intervals. Course notes, University of Minnesota,
  users.stat.umn.edu/~helwig/notes/bootci-Notes.pdf. The percentile interval, that it tends to be
  too narrow for small samples, and the BCa interval, more accurate, with its acceleration
  estimated by the jackknife.
- Qing, C., & Valliant, R. (2024). Extending Cochran's Sample Size Rule to Stratified Simple
  Random Sampling. Slides, Federal Committee on Statistical Methodology conference,
  www.statspolicy.gov/assets/fcsm/files/docs/2024-conference-docs/H/H1.2_Qing.pdf, slide 5.
  Cochran's rule (Cochran 1977, p. 42): more than 25 times the squared skew in rows, so that a
  nominal 95% interval for a mean covers at least 94 times in 100.
