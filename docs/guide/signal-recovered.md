# Signal recovered

Level: Black Belt
Kind: Method
Runs as: `performance_log.log_of`, `performance_log.ceilings_of`
Source checked: yes

## What it is

How much of the predictable part of a Target a model predicts. The rest of it is noise: two orders
alike in every column the Toolbox reads can still take different times. No model can predict the
noise, so an R² of 0.40 may be nearly all there is to find, or half of it. Signal recovered sets the
model's gain beside the gain there was to make, in place of beside a perfect score.

The truth isn't known on your data, so the Toolbox gives two estimates:

- **Share of the best found:** the model's gain over the baseline, as a percent of the largest gain of
  any model checked on the same rows. A gain is how far the squared misses fall below the baseline's.
- **Share of the ceiling:** the model's gain as a percent of the most there was to gain, once the noise
  is taken away. The noise is read from rows that share every Predictor value and come from different
  Units: whatever makes them differ is in no column.

## When the Toolbox runs or proposes it

explore works both out for each model checked on the Confirmation part, for a number, yes/no or
category Target. They are in the Report's table of every model side by side and in the Data packet's
`performance-log.csv`. Neither changes a score, and neither chooses a model. A time-to-event Target has
none.

## What it assumes, and how the Toolbox checks

- **The best model found is near the best there is.** With under 100 Training rows of a class that can
  be far from true, so the share of the best found then says "can't tell". It says so too where no
  model beats the baseline.
- **The repeated rows stand for the rest.** The share of the ceiling needs at least half the rows to
  repeat the Predictor values of a row of another Unit. Rows of one Unit alone don't count, since they
  can be alike for a reason that no Predictor holds.
- **There was something to gain.** Take the noise away from the baseline's miss, and what is left must
  be shown to be above 0. Where it isn't, the share of the ceiling says "can't tell".

The range given for the share of the ceiling is its interval at the run's confidence level, which
resamples whole Units. Rows are weighted where the Split weights them.

## Its effect size, and how to read it

The Toolbox's makers tried both on tables they drew, where the truth was known.

- **Share of the best found.** Above 0, read it as "at most": "OLS recovered at most 92% of the
  signal". It is an estimate from a sample, so that isn't a sure limit. For a number, or a yes in 10% or more of the rows, it read 1 to 3 points too high with 5,000 rows, and 5
  to 11 with 1,200.
- **Share of the ceiling.** Read it as a range and never as its middle: "between 60% and 120% of the
  ceiling". For a number, or a yes in half the rows, the range was about 60 points wide with 5,000
  rows, and over 100 with 1,200. It can pass 100, since both the gain and the ceiling are estimates.

Below 0, the model is worse than the baseline.

A small model with a high share has found most of what any model found. Look at the gain itself
too: where the best model gains little over the baseline, a share of 100 is little.

## What it can't tell you

Whether the model is good enough for the business: a model can recover all the signal of a Target that
is mostly noise. It can't say what a column you didn't collect would add, since the ceiling is that of
the Predictors offered. If every model missed the same thing, the share of the best found hides it.

## Going further

With M the model's mean squared miss, B the baseline's and N the noise, the share of the ceiling is
100 × (B − M) / (B − N). For chances the squared miss is the Brier score. N is half the mean squared
distance between two rows with the same Predictor values and different Units. For a number, that is
the pure error of a lack-of-fit test. R² has no N in it: it sets M beside the miss of the mean, so it
can't be expected to reach 1 while N is above 0. It differs from the gain over the baseline too, since
a number Target's baseline predicts the Training median.

## Sources

- Wikipedia, "Lack-of-fit sum of squares", en.wikipedia.org/wiki/Lack-of-fit_sum_of_squares: the
  pure error, read from repeated values of the Predictors, apart from what the model misses.
- Wikipedia, "Brier score", en.wikipedia.org/wiki/Brier_score: the squared distance of a chance from
  what happened.
