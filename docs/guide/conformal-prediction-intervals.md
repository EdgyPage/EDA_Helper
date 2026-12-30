# Conformal prediction intervals

Level: Green Belt
Kind: Method
Runs as: `conformal.calibrate_intervals`, `conformal.quantile_ends_of`, `conformal.coverage_by_segment`
Source checked: yes

## What it is

A prediction interval gives a range for the outcome of one new row. With 90% coverage,
about nine in ten new outcomes should fall inside their own intervals.
For a number Target, the Toolbox uses the model's misses on Validation, the part held
out of Training, to decide how wide the intervals should be.

## When the Toolbox runs or proposes it

The method calibrates on Validation and checks the resulting coverage on Confirmation,
a separate part of the Split. The Run file's `suite.coverage` sets the target share, with a
default of 0.9 and a recommended range of 0.8 to 0.99. The Objective's confidence level
sets the uncertainty interval around measured coverage.

When the Training Target is skewed, the Toolbox fits two quantile regressions on the
seeded Training sample of at most 50,000 rows. At 90% coverage, these fits estimate the
5th and 95th percentiles for a row's Predictor values. The Toolbox adjusts both ends using
Validation. This method is called conformalized quantile regression (CQR). Models of the
same Target can share the two Training fits. The fits still give each row its own
interval based on that row's Predictor values. A Bayesian network has two fits of its own, on
the columns its Causal graph gives it, and its interval is adjusted and measured from those.
Where the two fits don't converge, the Report says so, and each interval is the model's own
prediction plus or minus one half width, from its absolute misses on Validation.
Wide designs can use a smaller Training sample to fit within memory. If the sample would
hold fewer rows than the fit needs, use a shorter Predictor list.

## What it assumes, and how the Toolbox checks

The coverage target applies when new outcomes and Validation outcomes behave alike for the
model. Confirmation tests how often the intervals cover the actual outcomes, overall and
for the reported groups of rows, called Segments. A Unit keeps related rows together.
For example, if a shipment has several package rows, the Toolbox resamples shipments
with all their package rows. When Units have repeated rows, the Toolbox reports the
measured coverage alone if there are fewer than 10 distinct Units or the resampled
interval collapses to a single value. An uncertainty interval is needed to assess a
coverage warning. With one row per Unit, the Toolbox uses an exact binomial interval.

The Toolbox warns when the upper end of a Segment's uncertainty interval falls short of
the coverage target. When the Split separates time blocks, the warning also says the data
may have drifted.

## Its effect size, and how to read it

A delivery prediction of 30 minutes with an interval from 22 to 38 minutes puts eight
minutes on each side. An interval from CQR could run from 27 to 46 minutes when late
deliveries can miss by more than early deliveries. Read the width beside the measured
coverage on Confirmation. For example, 88.7% covered with a confidence interval from
88.3% to 89.1% falls below a 90% coverage target.

## What it can't tell you

How likely any one order is to arrive within its interval, or why coverage in a particular
Segment fell short. A wide interval can achieve high coverage while giving little precision
for a decision.

## Going further

Mondrian calibration uses a separate cutoff for each value of a Grouping column, called
a level, with at least 500 Validation rows. For example, night is a level of the shift
column. A level with fewer rows, or one absent from Validation, uses the pooled cutoff
calculated from all usable Validation rows together. The Toolbox records that reason.
Confirmation measures coverage separately for each reported Segment. When several
Grouping columns apply, the Toolbox uses the largest applicable cutoff. The result
includes every outcome covered by any of the row's applicable cutoffs.

For an ordinary interval, the Validation score is the absolute miss. For CQR, the score
is the larger of the lower prediction minus the outcome and the outcome minus the upper
prediction. A cutoff below zero can narrow the fitted range. For example, applying a
cutoff of −2 minutes to fitted ends of 27 and 29 minutes moves those ends to 29 and 27.
With the lower end above the upper end, that row has an empty interval.

With n Validation scores, the Toolbox rounds (n + 1) times the coverage up to find the
cutoff's position in the sorted scores. If that position exceeds n, the interval is
unbounded.

## Sources

- Romano, Y., Patterson, E., and Candès, E. J. (2019). Conformalized Quantile Regression.
  NeurIPS 32, arxiv.org/abs/1905.03222. Section 3 describes the two fits and signed score.
- Angelopoulos, A. N., and Bates, S. (2023). Conformal Prediction: A Gentle Introduction.
  Foundations and Trends in Machine Learning, 16(4), 494–591, arxiv.org/abs/2107.07511.
  Sections 1 and 4.1 describe split calibration and coverage by group.
