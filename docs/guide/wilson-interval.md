# The Wilson score interval

Level: Black Belt
Kind: Method
Runs as: `charts_findings.calibration_chart`
Source checked: yes

## What it is

An interval for a share, at the run's confidence level, such as the share of orders that were late
among some rows. The interval a Green Belt learns first is the normal-approximation (Wald) interval:
the share plus or minus 1.96 standard errors, where the standard error is the square root of p(1 −
p)/n. With few rows, or a share near 0% or 100%, the Wald interval fails: it can run below 0% or
above 100%, and when every row is yes, or none is, it shrinks to nothing, as though the share were
known exactly. The Wilson interval avoids both: it stays between 0% and 100%, it reaches further
toward 50% than toward 0% or 100%, and it keeps a width when every row is yes or none is.

## When the Toolbox runs or proposes it

The Toolbox's calibration chart, `calibration_chart`, draws each bin of a yes/no Target's rows as
its share of yes, with that share's Wilson interval at the run's confidence level. No Report draws
the chart yet: explore shows each calibration curve as a table, with no interval (the calibration
curve's entry). This entry explains the interval for when a Report shows one.

## What it assumes, and how the Toolbox checks

Rows independent of each other, each with the same chance of yes. Not checked: rows of one Unit,
or of one busy day, may move together, so the interval may be narrower than one that resamples
whole Units (the Unit-resampled interval's entry), and the line under the chart that says how it
was computed says so. The chart counts each row once: unlike the calibration curve's table, it
doesn't weight its shares by the Split's stratum weights.

## Its effect size, and how to read it

The share of yes, with its interval: "Of the 310 rows a model gave a 61% to 68% chance of being
late, 48% were late (95% Wilson interval 43% to 54%)". The model's mean chance there, 64%, lies
above the interval, which suggests its chances run high in that bin; but with 10 bins, each with its
own interval, one bin outside its interval by chance alone is not rare. With 3 late orders of 40,
the share is 7.5%: the Wald interval runs from −0.7% to 15.7%, below zero, while the Wilson interval
runs from 2.6% to 19.9%.

## What it can't tell you

Anything about rows outside the bin, or why the share is what it is. Nor does it allow for rows
that move together.

## Going further

With p̂ the share, n the rows and z = 1.96 for 95%, the interval's centre is
(p̂ + z²/(2n)) / (1 + z²/n) and its half-width is z / (1 + z²/n) × √(p̂(1 − p̂)/n + z²/(4n²)).
The centre is the share pulled toward 50%, the more so the fewer the rows, which is why the
interval is lopsided near 0% or 100%. E. B. Wilson gave it in 1927: the interval holds every
true share p for which the share seen lies within z standard errors of p, with the standard
error worked out at p, √(p(1 − p)/n), rather than at the share seen. Its coverage, how often a
95% interval holds the true share, stays closer to 95% than the Wald interval's, though not
exactly 95%. SciPy works it out by Wilson's method without a continuity correction (a small
widening some versions add).

## Sources

- Wikipedia, "Binomial proportion confidence interval",
  en.wikipedia.org/wiki/Binomial_proportion_confidence_interval. The normal-approximation (Wald)
  interval and how it fails near 0 or 1 and with few rows; the Wilson score interval, its formula,
  its centre pulled toward one half, its coverage, and Wilson (1927).
- SciPy's documentation of `BinomTestResult.proportion_ci`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats._result_classes.BinomTestResult.proportion_ci.html.
  The function the Toolbox calls, with `method="wilson"`, Wilson's method without a continuity
  correction, citing Wilson (1927) and Newcombe (1998).