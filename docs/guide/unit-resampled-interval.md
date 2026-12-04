# The interval that resamples whole Units

Level: Beyond
Kind: Method
Runs as: `intervals.unit_resampled_interval`
Source checked: no

## What it is

A bootstrap interval for rows that come in bunches which move together: the many rows of one
Unit, such as the visits of one customer, or the shifts of one location. Ten thousand rows from
four locations say less than ten thousand rows from ten thousand, because rows of one location
share whatever is going on there. This interval resamples whole Units (or locations), with all
their rows, so its width reflects how many Units there are, not only how many rows.

## When the Toolbox runs or proposes it

explore uses it for how far the models miss in each Segment (the median and 90th-percentile
error, and the bias) and for the gaps between Segments, resampling the Unit key, or the location
when there is no Unit key.

## What it assumes, and how the Toolbox checks

That Units are independent of each other, though rows within a Unit are not. It needs at least 2
Units, and refuses fewer; the Report shows the number of Units beside n, and few Units make a
wide interval.

## Its effect size, and how to read it

"At the north site, the 90th-percentile error is 14 units against 9 overall (95% interval 11 to
18, resampling whole Units: 1,200 rows from 40 Units)."

## What it can't tell you

Anything about Units unlike those in the data: 40 Units from one region say little about
another.

## Going further

The literature calls this the cluster bootstrap (Cameron and Miller 2015, section VI.C),
"cluster" there meaning a Unit or a location: each resample draws as many Units as there are,
with replacement, and takes every row of each Unit drawn, so a Unit drawn twice counts twice.
The Toolbox's own software checks hold its coverage where resampling rows fails: with 30 Units
of 20 rows each, whose Unit shifts are as large as the rows' noise, resampling rows holds the
true mean about half the time, and resampling Units about 9 times in 10.

## Sources

- Cameron, A. C., & Miller, D. L. (2015). A practitioner's guide to cluster-robust inference.
  Journal of Human Resources, 50(2), 317-372. Why rows of one Unit need it, and the method.
- Efron, B., & Tibshirani, R. J. (1993). An Introduction to the Bootstrap. Chapman and Hall, ch.
  13. The percentile interval.
