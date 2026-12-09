# The paired difference between two runs

Level: Black Belt
Kind: Method
Runs as: `comparing.paired_differences_of`
Source checked: no

## What it is

When a newer explore run names an earlier one in `compare_with`, its Report sets the two runs'
model scores side by side. When both runs read the same Clean dataset and the same Split, so
each row sits in the same part in both, the Toolbox can say more: how much less or more the
newer run's model misses on the very same Validation rows. Both runs' saved models predict
those rows, and each error measure's difference is the newer run's less the earlier run's:
for a number Target the median miss, the 90th-percentile miss, the bias and the skill against
its own median; for a yes/no Target the AUC and the calibration.

The question it answers: on these rows, by how much did the newer run's model change how far
its predictions miss?

## When the Toolbox runs or proposes it

It runs in the "Compared with" section of an explore run's Report, whenever `compare_with`
names an earlier explore run of the same Study that read the same Clean dataset version and
the same Split. It compares each Target's chosen model in each run, and every model both runs
fitted under the same name on the same Predictor list. It uses the Validation part only: the
Confirmation part is never read.

When the two runs read different Clean datasets, or split their rows with different settings,
nothing is refused: the scores stay side by side, and one sentence says why the runs can't be
compared row by row, such as "the runs read clean-orders-3 and clean-orders-4".

## What it assumes, and how the Toolbox checks

- **The same rows.** A paired difference needs both runs to have predicted the same rows. The
  Toolbox checks that the two runs name the same Clean dataset and that every row has the same
  part in both Splits; otherwise it measures none.
- **Units, not rows, are independent.** Rows of one Unit, such as one customer's orders, move
  together. The interval resamples whole Units, as every interval in the Report does, and draws
  more resamples at a higher confidence level.

## Its effect size, and how to read it

The difference is in the Target's own units. For example: "On these 200,000 Validation rows,
the newer run's gradient boosting misses by 0.4 days less at the median (0.2 to 0.6)." The
interval is at the run's confidence level.

The other measures follow, each as "newer less earlier", in the words the Report uses:

- **90th-percentile miss**: the miss that nine rows in ten stay within. Below 0, the newer
  run's model misses less on its larger misses.
- **Bias**: the median of actual less predicted, above 0 where a model predicts too low. Read
  each run's own bias by its distance from 0; the difference says how far the lean moved.
- **Skill against its own median**: 1 less the summed misses over the summed distances from
  the rows' median, so 0 says a model does no better than that median would. Above 0, the
  newer run's model misses less, set against that median.
- **AUC** (yes/no): the share of yes-and-no pairs the chances put in the right order, 0.5 by
  chance and 1 when every pair is in order.
- **Calibration** (yes/no): the share of yes less the mean chance, 0 where the chances match
  how often a yes happens.

The share of large misses is left out: each run counts the misses past its own
90th-percentile miss, so the two shares count against different lines.

The interval is narrower than comparing the two runs' own intervals. Each resample draws the
same Units for both runs, so a row that is hard to predict is hard for both, and that shared
part of the miss cancels in the difference. What is left is the change the newer run made.

## What it can't tell you

Both runs chose their models on these rows, so each run's own score may be slightly
flattering; the difference describes these rows, not new data. It doesn't say the newer run's
model will miss by less on next month's rows. For that, keep data aside that neither run chose
on and score both models there.

## Going further

Paired comparison is the idea behind a paired t-test: measuring two treatments on the same
units takes out the variation between units, so a smaller change can be seen. Here the units
are the Validation rows' Units, and the interval comes from resampling them (a bootstrap)
rather than from a t-distribution, since a median miss has no simple formula for its spread.

## Sources

- Efron, B. and Tibshirani, R. J. (1993). *An Introduction to the Bootstrap*. Chapman and
  Hall. Supports the percentile bootstrap interval and resampling the same units for both
  quantities of a difference.
- Davison, A. C. and Hinkley, D. V. (1997). *Bootstrap Methods and Their Application*.
  Cambridge University Press. Supports resampling whole clusters (Units) when rows within one
  are related.
