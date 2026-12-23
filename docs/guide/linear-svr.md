# The linear SVR (support vector regression)

Level: Black Belt
Kind: Method
Runs as: `suite_models: linear_svr`
Source checked: yes

## What it is

A straight-line model of a number Target, as OLS is, fitted the way a support vector machine is:
each miss counts by its size, not by its square, and misses smaller than a set width (epsilon)
count nothing. A row far from the line pulls on it less than it pulls on OLS's line, so the line
leans less towards a few rows that miss by a lot.

## When the Toolbox runs or proposes it

explore runs it only when the Run file's suite names it (`"add": ["linear_svr"]`), for a number
or count Target, beside the always-run models, never in place of one. It is fitted on the stated,
seeded sample of at most 200,000 Training rows (the Run file's `suite.settings` changes it with
`sample_rows`; see the entry on gradient boosting), each design column scaled to the same spread; a
category Predictor is read as one 0/1 column for each level after the first. Its settings are `C`
1 (from 0.01 to 100), how much the misses weigh against keeping the coefficients small, and
`epsilon` 0 (from 0 to the Target's standard deviation), the width of misses that count nothing.

The Run file's `suite.settings` may change them under `"linear_svr"`. A larger C follows the
Training rows more closely, and a smaller one keeps the coefficients small and the fit steadier;
a wider epsilon ignores more misses, so fewer rows shape the line, and a narrower one lets every
small miss count. A C outside its range runs as written, with a warning; the Report names each
setting changed.

## What it assumes, and how the Toolbox checks

- A straight line through the Target, as OLS's: gradient boosting, beside it, shows whether a bent
  one does better.
- A fit stops when it converges, which means more passes over the rows would barely change it.
  The Model card calls these passes iterations. A fit that reaches the limit of 1,000,000 passes
  first gives scikit-learn's warning, shown with the model, and its Model card says it stopped
  without converging.

## Its effect size, and how to read it

No coefficients with intervals. Read its Validation scores beside OLS's, quantile regression's at
the median and gradient boosting's: the mean absolute error and the root mean squared error, and
the skill against the baseline, each with its interval at the run's confidence level, in the
Target's units. For example, a mean absolute error of $12.40 a day (95% interval $11.90 to
$12.90) beside OLS's $12.70 says its line misses a little less on a typical row.

## What it can't tell you

How much a Predictor moves the Target, with an interval: OLS says that, with the same kind of
line. Nor what would happen to the Target were a Predictor changed: the effects Workflow asks
that.

## Going further

With epsilon 0 it minimizes the sum of each row's absolute miss plus a penalty on the size of its
coefficients, weighted by 1 over C: quantile regression at the median, with a penalty on the
coefficients added. OLS instead squares each miss, with no penalty. A larger epsilon leaves a band
around the line. Rows inside the band contribute no loss. The support vectors can lie on its edge
or outside it. scikit-learn's LinearSVR, which the Toolbox runs, works through the rows a pass at
a time, so its time grows with the rows times the design columns for each pass. The approximate
kernel SVM feeds bent columns to the same fit.

## Sources

- Wikipedia, "Support vector machine", en.wikipedia.org/wiki/Support_vector_machine: section
  "Regression", the epsilon-insensitive loss, misses within epsilon of the line costing nothing.
- scikit-learn's API reference, "sklearn.svm.LinearSVR",
  scikit-learn.org/stable/modules/generated/sklearn.svm.LinearSVR.html: C 1 and epsilon 0 by
  default, the epsilon-insensitive (absolute) loss by default, and the penalty on the
  coefficients' size.
- scikit-learn's user guide, "Support Vector Machines" (section 1.4),
  scikit-learn.org/stable/modules/svm.html: "Regression", support vectors and the
  epsilon-insensitive loss, and "Tips on Practical Use", scaling the columns first.
