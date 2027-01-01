# How far the models miss in each Segment

Level: Black Belt
Kind: Method
Runs as: `segments.error_measures_of`, `segments.segment_table_of`, `segments.best_models_of`
Source checked: yes

## What it is

A model that does well overall can still miss badly for one site, one month or one kind of
Unit. These measures say how far a model misses inside one Segment, on the Validation part
(rows no model was fitted on), so Segments can be set side by side. A row's miss is how far
the prediction lies from what happened. For a number Target there are five measures:

- **median error**: the median of the rows' misses, in the Target's units. Half the rows are
  missed by less, half by more.
- **90th-percentile error**: the miss that 9 rows in 10 stay under. It shows the tail, the big
  misses, which the median hides.
- **share of large misses**: the share of the Segment's rows missed by more than the
  90th-percentile miss over every Validation row. A model that misses alike everywhere gives
  each Segment about 10%; 30% means this Segment holds three times its share of the big
  misses.
- **bias**: the median of actual less predicted. Above 0, the model predicts too low here;
  below 0, too high.
- **skill**: how much better the model does here than the Segment's own median would, with no
  Predictors at all: 1 less the model's summed misses over the summed distances of the actual
  values from that median. 0 says the Predictors add nothing here beyond knowing the Segment;
  below 0, the model does worse than that median.

For a yes/no Target the model gives each row a chance of a yes, and a row's miss is how far
that chance lies from what happened: 1 less the chance for a yes, the chance itself for a no.
There are three measures: **AUC**, the share of pairs of one yes and one no where the yes was
given the higher chance (0.5 is a coin toss, 1 is every pair in order); **calibration**, the
share of yes less the mean chance the model gave, so above 0 the model gives too low a chance
here; and the share of large misses, as above. A fourth column, `large_miss_excess`, is that share
less the share the model's own chances expect, which is the share there would be if those chances
were right. Near 0, there are about as many large misses as right chances would give, however many
that is: a Segment with 22% large misses and an excess of 0.0005 shows no sign of wrong chances. An
excess of 0.08 is 8 percentage points more than they expect.

Each comes with an interval at the run's confidence level that resamples whole Units (see the
guide's entry on the interval that resamples whole Units), since rows of one Unit, such as one
customer's orders, move together. In the models' overall scores, over every row of a part, each
measure is weighted by the Split's stratum weights (`split_stratum_weight`), so it estimates the mix
of strata in all the data even where the Split drew a small stratum into the part beyond its share
of all the data; in the Segment table every row counts once, so each Segment is read against an
overall row counted the same way.

## When the Toolbox runs or proposes it

Explore makes Segment tables for the top five models on each Validation Leaderboard,
or all ranked models when there are fewer. Each class has its own ranking. The tables
cover the naive Segments of each Grouping column (and of each by calendar month), the
Segments the tree and scan find where the large misses gather, and the clusters.
The graph draws each Segment as a dot with an interval. The ranked Segments come first,
sorted by their gap. For a number Target the gap shows how much the Segment's
90th-percentile error exceeds the overall one. For a yes/no Target it shows how far
the Segment's AUC falls below the overall AUC.

Explore makes a Segment for each level of a selected column from a Period set saved by a
periods run, such as `Period 1` or `outside` for rows without an assigned Period.

A Segment is ranked only with at least 100 Validation rows from at least 5 Units. A smaller one
is still shown, after the ranked ones, with its rows and Units, and the Report names the floor
it falls under and says it uses the model chosen best overall. A cluster is never ranked: it
describes rows alike in their Predictors, isn't used to find where models miss, and also uses
the model chosen best overall.

The Segment comparison uses unweighted Validation scores from the models with tables.
It picks a winner overall and in each ranked Segment.
For a number Target the smallest median error wins, with the smallest 90th-percentile error
breaking ties. For a yes/no Target the largest AUC wins, with calibration nearest 0 breaking
ties. The chosen models are scored once on the Confirmation part.

## What it assumes, and how the Toolbox checks

That the Validation part is like the data the model will meet; the Split's own checks compare
the parts. That Units are independent of each other, though rows within one aren't; the
interval needs at least 2 Units, and with 1 the Report gives the estimate with no interval.
The rows must be complete: the Toolbox refuses a missing actual or predicted value, and for a
yes/no Target an actual value other than 0 or 1, or a chance outside 0 to 1.

Ranking many Segments is screening many findings. The gap orders the Segments; beside it, each
ranked Segment gets a one-sided p-value for a simpler question, whether the big misses gather
here more than chance would put them (a share of large misses above the overall share). For a
yes/no Target, a chance near a half is missed by more even when it is right, so the test first
takes off the share of large misses that the model's own chances expect
(`large_miss_excess`). The p-values are adjusted by Benjamini-Hochberg across the ranked
Segments and every other group the scan scored (see its entry), and `groups_counted` says how
many that is. The groups the tree looked at
and didn't keep aren't counted, so a found Segment's p-value can still be smaller than a fresh
one would be, and its row says so.

## Its effect size, and how to read it

The gap between a Segment and every row, in the Target's units: "At harbour, the 90th-percentile
error is 41 minutes against 14 overall (95% interval 36 to 47, resampling whole Units: 600 rows
from 30 Units)." Then the share of large misses, a separate check: "31% of its rows are large
misses, against 10% overall (p < 0.001 after Benjamini-Hochberg over 40 groups, the 6 ranked site
Segments among them)." A median error of 4 minutes with a bias of +3 says the model predicts too
low here, by about 3 minutes on a typical row. A skill of 0.05 says the Predictors barely help
inside this Segment.

## What it can't tell you

Why the model misses here. A large gap may mean the model is wrong for this Segment, or that
something acts here that no column measures; the Leads step checks which before it calls a Segment
a Lead. The worst-looking Segment of many is partly worst by chance (the winner's curse): expect
its gap to look smaller on new data. With at least 100 rows and 5 Units of it on the Confirmation
part, its gap scored there, which no search saw, is the fairer size. And a gap says nothing about
how a site or its people performed.

## Going further

The median error, the 90th-percentile error and the bias are chosen so a few huge misses can't
decide them. The mean squared error follows the mean (Gneiting 2011), so one Unit's enormous
miss can move a Segment's rank; the median and the 90th percentile of the misses barely move
with it. Skill sums the misses and calibration compares means, so a few rows can move those two;
they are read beside the others, never alone. Skill is scikit-learn's D² of the absolute error,
worked out inside the Segment, so its baseline is the Segment's own median, not the overall
one.

The p-value treats each Unit's rows as moving together. The share of large misses is the Segment's
large misses over its rows, and its standard error is the cluster-robust one ("cluster" there
meaning a Unit) (Cameron and Miller 2015): for each Unit, take its large misses less its rows
times the share, and square it; sum those over the Units, divide by the square of the Segment's
rows, and scale by the number of Units over one fewer; the square root of that is the standard
error. The statistic is the share less the overall share over that standard error, read against
the normal distribution. For a yes/no Target both shares are the excess described above, and an
overall excess below 0 counts as 0. Where every Unit has the same share there is no spread to
read: the p-value is 1 at or below the overall share, and none above it.

## Sources

- scikit-learn's user guide, "Metrics and scoring: quantifying the quality of predictions",
  scikit-learn.org/stable/modules/model_evaluation.html, section "Which scoring function should I
  use?": which measure follows which summary of the data (the squared error the mean, the absolute
  error the median), and the median absolute error.
- scikit-learn's documentation, "d2_absolute_error_score",
  scikit-learn.org/stable/modules/generated/sklearn.metrics.d2_absolute_error_score.html: the D²
  of the absolute error, set against the median of the rows scored.
- Gneiting, T. (2011). Making and evaluating point forecasts. Journal of the American Statistical
  Association. Freely readable at arxiv.org/abs/0912.0902, section 1. A measure of misses must
  match the summary it judges: under the squared error the best forecast is the mean, under the
  absolute error the median.
- Wikipedia, "Receiver operating characteristic",
  en.wikipedia.org/wiki/Receiver_operating_characteristic: the AUC as the chance that a yes is
  given a higher score than a no.
- scikit-learn's user guide, "Probability calibration",
  scikit-learn.org/stable/modules/calibration.html: what it means for a model's chances to be
  calibrated.
- Cameron, A. C., and Miller, D. L. (2015). A practitioner's guide to cluster-robust inference.
  Journal of Human Resources. Freely readable at
  cameron.econ.ucdavis.edu/research/Cameron_Miller_JHR_2015_February.pdf. Rows of one Unit need a
  standard error that treats them together, or it overstates the precision.
- Wikipedia, "Clustered standard errors", en.wikipedia.org/wiki/Clustered_standard_errors: the
  cluster-robust variance, summed over the Units, and its factor of the Units over one fewer
  (with one term, a share, the other factor is 1).
- Wikipedia, "Regression toward the mean", en.wikipedia.org/wiki/Regression_toward_the_mean:
  why the most extreme of many groups tends to look less extreme the next time.
