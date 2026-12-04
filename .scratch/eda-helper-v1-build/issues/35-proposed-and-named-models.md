# Proposed and named models

Type: task
Status: open
Blocked by: 27

## What to build

The rest of the models table in `eda_helper/suite_models.py`, rows and functions of the shape
ticket 27 set:

- **Proposed when the data calls for it**, each a Proposal with its evidence, never a silent
  switch: a Gamma GLM or log-OLS (with smearing, ticket 20's helper) for a skewed positive
  Target, chosen from the residuals (R4); negative binomial for overdispersed counts (the
  overdispersion check written here, since statsmodels ships none); robust regression where
  outliers lead; elastic net where Predictors are many, its inference only behind the Split;
  a size-capped random forest.
- **Run when the Run file's `suite` names them**, on a stated sample where they need one: naive
  Bayes, LDA and QDA, kNN, linear SVM.
- **Out**, as rows marked out so the guide says why: kernel SVM, uncapped forests, hierarchical
  clustering on raw rows, deep learning.

Scored as ticket 27's are.

## Files

- `eda_helper/suite_models.py` (the proposed, named and out rows only)
- `tests/toolbox/test_suite_models_more.py`
- `docs/guide/` one entry per row

## Implements

v1-17 Q80 (the proposed, named and out tiers; adding a model is a function, a row and an
entry), Q87 (`suite` only adds by name), and Accept B (Gamma or log-OLS proposed, never
switched silently; a failed diagnostic proposes an alternative); v1-09 (memory at a million
rows; no overdispersion test in statsmodels); v1-10 (Target-aware selection only behind a
split; smearing).

## Done when

- Tests hold: each proposal fires on synthetic data built to need it and not otherwise; a named
  model runs only when named; out rows can't be run; memory within budget at 1M rows for the
  proposed tier.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The guide entries and Proposal
  wording are what a user sees: the beginner reader reads them.

## Comments

- **From build 27 (always-run models, `fbe8a6a`):**
  add rows to `MODELS` in the same shape (`fit`, `predict`, `alternative`). Ticket 20's
  `residual_box_cox_lambda` and `smeared_means` read `fit.estimator` (a `StreamedFit`). The
  entries `ols-hc3` and `poisson-regression` point to the Gamma, log-OLS and negative binomial
  entries 35 writes.
