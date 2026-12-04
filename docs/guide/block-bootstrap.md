# The block bootstrap

Level: Beyond
Kind: Method
Runs as: `intervals.block_bootstrap_interval`
Source checked: yes

## What it is

A bootstrap interval for values in time order that move together, such as weekly volumes, where
a busy week is usually followed by another. The plain bootstrap draws rows one at a time and so
forgets that, giving an interval too narrow. The block bootstrap draws runs of neighbouring
values, blocks, and lays them end to end, so the pattern within each block is kept.

## When the Toolbox runs or proposes it

periods uses it for the effect sizes between Periods, each Period's weeks resampled in blocks
within that Period. The block length is chosen from the data and stated in the Report.

## What it assumes, and how the Toolbox checks

That values far enough apart in time are close to independent, and that the series' pattern
doesn't drift within it. The block length comes from the data's autocorrelation, how alike
values a given number of steps apart are: longer when values stay alike for longer, at least 1
and at most a third of the series (or 3 times its square root, if that is shorter). Where
several series are resampled together, all take the longest of their lengths. A series under 10
values is refused, since no block length can be chosen from it.

## Its effect size, and how to read it

"Weekly volume is 28% higher in Period 3 than in Period 2 (95% interval 15% to 41%, block
bootstrap, blocks of 4 weeks, 2,000 resamples, seed 7, n = 30 weeks); found and measured on the
same data, so likely too narrow."

## What it can't tell you

Whether the Periods themselves are real: an interval measured on the same weeks that found the
Periods is optimistic. periods' own tests of the Periods, on a held-out year and by block
permutation, answer that, each in its own entry.

## Going further

The moving-block bootstrap (Kunsch 1989) draws each block's start at random from the starts that
leave it whole. The block length is Politis and White's (2004) rule, with Patton, Politis and
White's (2009) correction: it measures the autocorrelations, finds the lag after which five in a
row are negligible, weighs the lags up to twice that, and sets the length to `(1.5 (G /
g)^2)^(1/3) n^(1/3)`, where g is the weighted sum of autocovariances and G the same sum weighted
by each lag, each lag weighted by Politis and Romano's flat-top weights: 1 up to half the lags
weighed, then falling in a straight line to 0. This is the rule's length for the circular
bootstrap, whose blocks are drawn the same way but may wrap from the series' end to its start.
The Toolbox's own software checks hold it near that formula's value on a long synthetic series
(about 38 for an AR(1) series with coefficient 0.5 and 20,000 values), and hold its coverage:
on such series of 300 values it holds the true mean nearly 9 times in 10 (it aims at 95 in 100,
and blocks can't keep every link across their ends), where the plain bootstrap holds it 3 in 4.

## Sources

- Wikipedia, "Bootstrapping (statistics)", en.wikipedia.org/wiki/Bootstrapping_(statistics),
  section "Block bootstrap": why drawing rows one at a time fails for values that move together,
  and Kunsch's moving-block bootstrap, overlapping blocks drawn at random.
- The `arch` package's documentation, "optimal_block_length",
  bashtage.github.io/arch/bootstrap/generated/arch.bootstrap.optimal_block_length.html: Politis
  and White's (2004) rule with Patton, Politis and White's (2009) correction; the band
  2 √(log10(n) / n) and at least 5 autocorrelations in a row inside it; the flat-top weights,
  min(1, 2 (1 − |x|)); and the length (2 G² n / d)^(1/3), with G the sum weighted by each lag
  and d, for the circular bootstrap, 4/3 times the square of g: the entry's formula.
- The `arch` package's source, bashtage.github.io/arch/_modules/arch/bootstrap/base.html,
  `optimal_block_length`: the lags weighed run to twice the first lag past which the
  autocorrelations are negligible, and the length is at most a third of the series or 3 times
  its square root.
- The `arch` package's documentation, "MovingBlockBootstrap",
  bashtage.github.io/arch/bootstrap/generated/arch.bootstrap.MovingBlockBootstrap.html: blocks of
  one length that don't wrap around, against the circular bootstrap's that do.
- CRAN, the `blocklength` package's reference manual,
  cran.r-project.org/web/packages/blocklength/refman/blocklength.html, `pwsd`: the same rule,
  corrected in 2009, resting on Politis and Romano's (1995) flat-top weights.
