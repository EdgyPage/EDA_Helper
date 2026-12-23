# Elastic net

Level: Beyond
Kind: Method
Runs as: `suite_models: elastic_net`, `suite_models.many_predictors_check_of`, `suite_models.elastic_net_inference_of`
Source checked: yes

## What it is

A straight-line regression that shrinks every coefficient towards 0 and sets the weakest to
exactly 0, so out of a long list of Predictors it keeps a shorter one. How hard it shrinks is
chosen by how well each strength predicts rows it wasn't fitted on. It answers "which few
Predictors carry most of what the long list says?", not "how big is each one's coefficient".

## When the Toolbox runs or proposes it

explore proposes it for a decimal-number Target whose full list of Predictors has 20 terms or more
(a category counts one term for each level after the first). It is a Proposal citing the model
checks' table; once a Decision accepts it, it is fitted beside OLS on the full and pruned lists,
and the Validation part scores both. It is fitted on its own stated, seeded sample of at most
50,000 Training rows, its strength chosen on five folds of that sample, each Unit's rows kept in
one fold (with no Unit key, or fewer than five Units, five blocks of rows in their order).

Its settings, which the Run file's `suite.settings` may change under `"elastic_net"`, are
`l1_ratio` 0.5 (from 0.05 to 1), the share of its penalty that sets coefficients to 0: nearer 1 it
keeps fewer Predictors, only one of two that repeat each other, and nearer 0 it shrinks every
coefficient and keeps them all; and `rows` 50,000 (from 10,000 to 200,000), the most Training rows
it reads: more give steadier coefficients, at memory that grows with them, since each strength
tried holds a prediction of every row. A value outside its range runs as written, with a warning;
the Report names each setting changed.

## What it assumes, and how the Toolbox checks

- A straight-line relation, as OLS's.
- Predictors put on one scale first: each term is scaled to the same spread, so none is shrunk
  more for its units. The coefficients shown are turned back into business units.
- The Target picked which terms it kept, so intervals worked out on the same rows would be too
  narrow (see "Why the Toolbox never picks Predictors by stepwise p-values"). Its coefficients
  come with no standard errors or intervals. For intervals the Toolbox tries OLS on the kept
  terms on the Validation part, which played no part in picking them. If no term was kept or
  OLS cannot fit those terms, the Toolbox gives a warning and leaves out the intervals.
  The fitted elastic net and its scores stay the same.
- That its fits converge, which means more steps would barely change them. The Model card says when
  one reached its limit of steps first. The fits on the five folds choose the penalty's strength, which
  is how hard to shrink: if one of those stopped early, another strength might have been chosen. If it
  was the final fit,
  its scores still measure the model as it was fitted, but the terms it kept and their coefficients
  could have changed.

## Its effect size, and how to read it

Use the coefficient table to see which terms elastic net kept. The penalty pulls
coefficients towards zero. When available, the intervals come from fitting OLS on
those terms using the Validation rows. For example, the OLS estimate for x1 might
be $1.95 with a 95% interval of $1.60 to $2.30 on 20,000 Validation rows.

## What it can't tell you

That a term it left out doesn't matter: of two Predictors that repeat each other it may keep
either. Why the Target moves, as for any coefficient.

## Going further

Elastic net minimizes the squared misses (summed, over twice the rows) plus a penalty: λ times a
mix of the sum of the absolute coefficients (the lasso's part, which sets some to 0) and half
the sum of their squares (ridge's part, which keeps a group of related terms together where the
lasso alone would keep one of them). The Toolbox gives each part half; λ is the
one of a hundred strengths that predicts the left-out folds best. Picking terms with the Target
and then testing them on the same rows can overstate the evidence for them. Fitting OLS on
separate Validation rows avoids reusing the rows that selected the terms.

## Sources

- Wikipedia, "Elastic net regularization", en.wikipedia.org/wiki/Elastic_net_regularization:
  lead and section "Specification", the penalty as the lasso's and ridge's together, and the
  lasso's habit of keeping one of a group of related terms, which the ridge part mends.
- Wikipedia, "Lasso (statistics)", en.wikipedia.org/wiki/Lasso_(statistics): sections
  "Geometric interpretation", the lasso sets coefficients to exactly 0, and "Least squares",
  terms scaled first so the fit doesn't depend on their units.
- Wikipedia, "Stepwise regression", en.wikipedia.org/wiki/Stepwise_regression: section
  "Criticism", tests on the same data that picked the terms are biased, and the remedy of
  checking the model on separate data.
- scikit-learn's API reference, "sklearn.linear_model.ElasticNetCV",
  scikit-learn.org/stable/modules/generated/sklearn.linear_model.ElasticNetCV.html: the
  objective (squared misses over twice the rows, plus λ times `l1_ratio` of the absolute sum
  and half of 1 less `l1_ratio` of the squares), its 100 strengths, its folds, and λ chosen by
  cross-validation.
