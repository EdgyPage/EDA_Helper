# The block bootstrap

Level: Beyond
Kind: Method
Runs as: `intervals.block_bootstrap_interval`
Source checked: no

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
by each lag. The Toolbox's own software checks hold it near that formula's value on a long
synthetic series (about 38 for an AR(1) series with coefficient 0.5 and 20,000 values), and
holds its coverage: on such series of 300 values it holds the true mean nearly 9 times in 10 (it
aims at 95 in 100, and blocks can't keep every link across their ends), where the plain
bootstrap holds it 3 in 4.

## Sources

- Kunsch, H. R. (1989). The jackknife and the bootstrap for general stationary observations.
  Annals of Statistics, 17(3), 1217-1241. The moving-block bootstrap.
- Politis, D. N., & White, H. (2004). Automatic block-length selection for the dependent
  bootstrap. Econometric Reviews, 23(1), 53-70. The block length.
- Patton, A., Politis, D. N., & White, H. (2009). Correction to "Automatic block-length
  selection for the dependent bootstrap". Econometric Reviews, 28(4), 372-375. Its constant.
- Politis, D. N., & Romano, J. P. (1995). Bias-corrected nonparametric spectral estimation.
  Journal of Time Series Analysis, 16(1), 67-103. The flat-top weights.
