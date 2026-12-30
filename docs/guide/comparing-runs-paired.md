# The paired difference between two runs

Level: Black Belt
Kind: Method
Runs as: `comparing.paired_differences_of`
Source checked: yes

## What it is

When a newer explore run names an earlier one in `compare_with`, its Report sets the two runs'
model scores side by side. When both runs read the same Clean dataset and the same Split, so
each row sits in the same part in both, the Toolbox can say more: how much less or more the
newer run's model misses on the very same Validation rows. Both runs' saved models predict
those rows, each is measured as its scores in the section are (with the same row weights),
and each measure's difference is the newer run's score less the earlier run's: for a number
Target the median error, the p90 error, the bias and the skill; for a yes/no Target the AUC
and the calibration.

The question it answers: on these rows, by how much did the newer run's model change how far
its predictions miss?

## When the Toolbox runs or proposes it

It runs in the "Compared with" section of an explore run's Report, whenever `compare_with`
names an earlier explore run of the same Study that read the same Clean dataset version and
the same Split. For each Target, the first line compares the model each run chose; each line
after it, a model both runs fitted under the same name on the same Predictor list, whatever
its settings. A model of one name on other Predictors reads other columns, so it is another
model and isn't paired. The 90th-percentile quantile regression and the Bayesian network get no
line. A Target of classes is paired once for each class, against the rest.
Only Validation rows are predicted and measured, never a Confirmation row. The rows are
rebuilt from the Clean dataset as the run built them, so a Predictor the run made that reads
every row, such as a lag, reads them as it did when the run fitted its models.

When the two runs read different Clean datasets, or split their rows with different settings,
nothing is refused: the scores stay side by side, and one sentence says why the runs can't be
compared row by row, such as "the runs read clean-orders-3 and clean-orders-4".

On the same rows, a Target or a model can still go unpaired. The Report says which, and why,
in a sentence saying it "isn't compared row by row":

- **A time-to-event Target**: its models predict each Unit's share without the event, and no
  paired measure reads those yet.
- **Nothing to predict with**: one of the runs saved no model of the Target that can predict its rows
  again.
- **Other rows left out**: the two runs' models read different rows, such as where one run
  reads a Predictor that is missing on some rows and the other doesn't.
- **A chosen model that wasn't saved**: a run chose a model it saved in no form that can
  predict the rows again, such as a Bayesian network, whose rows come from its Causal graph.
- **The same predictions**: a model that predicts each row the same in both runs, such as the
  baseline, would show differences of 0, so a sentence says so instead.

## What it assumes, and how the Toolbox checks

- **The same rows.** A paired difference needs both runs to have predicted the same rows. The
  Toolbox checks that the two runs name the same Clean dataset and that every row has the same
  part in both Splits; otherwise it measures none.
- **Units, not rows, are independent.** Rows of one Unit, such as one customer's orders, move
  together. The interval resamples whole Units, as every interval in the Report does, and draws
  more resamples at a higher confidence level.

## Its effect size, and how to read it

The difference is in the Target's own units, and each estimate is the difference of the two
scores the section shows above it. For example: "On these Validation rows (n = 200,000), the
newer run's gradient boosting misses by 0.4 days less at the median (95% interval 0.2 to
0.6)." The interval is at the newer run's confidence level. Where the interval holds 0, the
sentence says the two miss about the same at the median.

The other measures follow, each as "newer less earlier", named as the scores are:

- **p90 error**: the miss that nine rows in ten stay within, in the Target's units. Below 0,
  the newer run's model misses less on its larger misses.
- **bias**: the median of actual less predicted, in the Target's units, above 0 where a model
  predicts too low. Read each run's own bias by its distance from 0; the difference's sign
  says only which way the lean moved.
- **skill**: 1 less the summed misses over the summed distances from the rows' median, so 0
  says a model does no better than that median would. Above 0, the newer run's model misses
  less, set against that median.
- **auc** (yes/no): the share of yes-and-no pairs the chances put in the right order, 0.5 by
  chance and 1 when every pair is in order. Above 0, the newer run's chances put more pairs
  in order.
- **calibration** (yes/no): the share of yes less the mean chance, 0 where the chances match
  how often a yes happens. Read each run's own by its distance from 0, as for the bias.

The large miss share is left out: each run counts the misses past its own p90 error, so the
two shares count against different lines.

The interval is usually narrower than comparing the two runs' own intervals. Each resample
draws the same Units for both runs, so where a row that is hard to predict is hard for both,
that shared part of the miss cancels in the difference. Where the two runs' misses don't move
together, as when their models differ a lot, less cancels and the interval is wider. What is
left describes how the two runs' models differ on these rows, whatever changed between the
runs: their Predictors, their models and the model each chose can all change at once.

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

- Cameron, A. C. and Miller, D. L. (2015), "A Practitioner's Guide to Cluster-Robust Inference",
  Journal of Human Resources 50(2), 317-372. Freely readable at
  cameron.econ.ucdavis.edu/research/Cameron_Miller_JHR_2015_February.pdf, section II.F.
  Resampling whole clusters (here, Units), never single rows, when rows within one are related.
- SciPy's documentation of `scipy.stats.bootstrap`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html. The percentile
  interval, and drawing the same rows for both halves of a pair. The Toolbox uses its own code for
  both.
- Wikipedia, "Paired difference test", en.wikipedia.org/wiki/Paired_difference_test. That the part
  two paired measures share cancels in their difference, so its spread is smaller where the two
  move together, and isn't where they don't.
- NIST/SEMATECH e-Handbook of Statistical Methods, 7.3.1.1 Analysis of paired observations,
  www.itl.nist.gov/div898/handbook/prc/section3/prc311.htm. The paired t-test, worked on each
  pair's difference.
