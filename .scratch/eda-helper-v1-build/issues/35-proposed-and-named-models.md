# Proposed and named models

Type: task
Status: resolved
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

## Answer

Done, 2026-12-04. The tests were written first, from "Done when", on synthetic Targets each
test plants (even, skewed, with zeros, Poisson, overdispersed, with outliers, bent, yes/no,
classes). Three mutations were each shown red (9 tests): the skew threshold, the overdispersion
condition and `rows_for`'s tier filter. 55 tests are in `tests/toolbox/test_suite_models_more.py`,
on floor pins.

- **Tiers.** `ModelRow.tier` is one of `TIERS`: `ALWAYS_RUN` (27's ten rows), `PROPOSED`,
  `RUN_WHEN_NAMED` and `OUT`. `rows_for(type, added)` and `fitted_models_of(rows, added)` fit the
  always-run rows plus the `added` names (accepted `add_model` Proposals and `suite.add`): `suite`
  only adds (Q87). A named row the Target's type doesn't take is skipped with a warning; an out
  or unknown name is refused.
- **Proposed rows**, each fitted only once a Decision accepts its Proposal:
  - `gamma` (log link, HC0) and `log_ols` (OLS HC3 on the log, predictions smeared with ticket
    20's `smeared_means`); both refuse a Target with a zero or a negative.
  - `negative_binomial` (NB2, HC0, alpha treated as known, as build 10 decided).
  - `robust_regression`: Huber's weights, statsmodels RLM's fit and H1 standard errors, written
    out (`_huber_fit`) because RLM itself held 515 MB on 200,000 rows.
  - `elastic_net`: scaled, half lasso, strength by five GroupKFold folds by Unit, on its own
    stated 50,000-row sample; no intervals of its own. `elastic_net_inference_of(fit, rows)`
    gives OLS (HC3) on the kept terms over the Validation part (v1-10: behind the Split).
  - `random_forest`: 100 trees, 1,000 leaves, 20,000 rows each.
- **Named rows:** `naive_bayes` (streams every Training row), `lda`, `qda`, `knn` (its own
  20,000-row sample, 64 MB working memory) and `linear_svm` (Platt-calibrated on 3 folds).
- **Out rows:** `kernel_svm`, `uncapped_random_forest`, `hierarchical_clustering` and
  `deep_learning`; `fit` and `predict` refuse with `OUT_REASONS` and the row's alternative.
- **Checks and Proposals.** `model_checks_of(rows, fits, scores)` is the model checks' table
  (`CHECK_COLUMNS`), the Artifact the Proposals cite; `model_proposals_of(checks, artifact_id)`
  gives one `Proposal` per proposed row, id `model:<target>:<row>`, change `{"add_model": row}`,
  its evidence the row's reason. Nothing switches silently (Accept B).
  - Skew (R4): Box–Cox λ from OLS's residuals on the sample; the Gamma model and log-OLS are both
    proposed when λ's 95% interval lies below 1, and the Validation scores choose.
  - Overdispersion (`overdispersion_of`, written here): Cameron and Trivedi's regression around
    Poisson, HC0, over every Training row; proposed when α's interval lies above 0 and the Pearson
    ratio is at least `WIDER_SPREAD` (1.2).
  - Outliers: robust regression against OLS (HC3) on the sample; proposed when the term it moves
    most lands outside OLS's 95% interval.
  - Many Predictors: proposed at `MANY_TERMS` (20) terms or more.
  - Bends: the forest is proposed when gradient boosting's Validation skill interval lies wholly
    above the explanatory model's, for some class.
- **Memory:** the proposed tier fitted on a million rows peaks at 61 MB (test bound 100 MB).
- **16 guide entries**, one per row plus `overdispersion-check`, all "Source checked: no".
- **27's file:** `tests/toolbox/test_suite_models.py` was taken for two lines, since it asserted
  every row is always-run and that `kernel_svm` is no row.

Readings the ticket didn't decide: the five triggers above, with `WIDER_SPREAD` and `MANY_TERMS`
first guesses with no source; the caps and samples; a wrong-type name warned, not refused.

## Comments

- **From build 27 (always-run models, `fbe8a6a`):**
  add rows to `MODELS` in the same shape (`fit`, `predict`, `alternative`). Ticket 20's
  `residual_box_cox_lambda` and `smeared_means` read `fit.estimator` (a `StreamedFit`). The
  entries `ols-hc3` and `poisson-regression` point to the Gamma, log-OLS and negative binomial
  entries 35 writes.

**Code review** (2026-12-04, `review-standards` and `review-spec` on Sonnet, fixed point
`46247e3`, the change uncommitted).

Standards, fixed:
- `_check_row` is now `_checks_table_row` (`check_` names return nothing), and the four
  "couldn't check" rows go through `_unchecked_row`;
- the 95% half-width from a standard error, written three times, is `_half_widths_of`;
- the Target's zero-or-negative test, written twice, is `_has_values_at_or_below_zero`;
- "slice", a glossary word to avoid, is gone: `_slices_of` is `_chunks_of`, and the entries say
  "a few thousand rows at a time";
- `_lowered` is `_title_inside_sentence`; the bend check's NaN handling has a comment.

Standards, answered:
- `reach`, `found`, `middle` and the other local names are kept: each is read beside its
  one-line definition, as 27's are.
- `BaseEstimator` in the hints stands for every scikit-learn model the table fits (eleven
  classes and a pipeline); naming each would not tell a reader more.
- `_folds_of` returns GroupKFold's splits or the int 5, which is what `ElasticNetCV(cv=...)`
  takes; one branch.
- The `NUMBER_TYPES` regressor-or-classifier ifs stay plain ("No abstraction to study first").
- Test helper names (`checks`, `fitted`, `training`) follow 27's test file.

Spec, fixed: the zeros test now asserts the Gamma model's refusal and its alternative too.

Spec, answered:
- Memory for the named rows: they fit on stated samples (20,000 or 200,000 rows); a peak
  figure is 54's (see below).
- The checks are wired by 41 (see below).
- The edit to 27's test file is said above.
- The triggers are readings, in the Answer and For the user.

**Beginner reader** (2026-12-04, Opus; report:
`.scratch/eda-helper-v1-build/reports/35-beginner-reader.md`). Fixed:
- A refusal for zeros now proposes OLS and quantile regression, not the other log model.
- The forest's reason: if it also beats the explanatory model, the bend is less likely to be a
  quirk of gradient boosting.
- The negative binomial's reason names what goes wrong (single counts' spread, so the chances of
  high and low counts) and says "variance", with the variance-to-spread note in the entry.
- Each "so" from a check is now "a sign"; "no sign" replaces "proves none".
- λ below 0 is explained; the outlier reason gives the distance in OLS's standard errors and
  quotes the term.
- A skill below 0 is called worse than the baseline's.
- Elastic net's reason is plainer, and its cross-reference uses the entry's title.
- Reasons point to "Box–Cox from a model's residuals" and "The overdispersion check".
- Small stops fixed: "for each level after the first"; the forest's per-tree rows; how a split
  groups codes; "a class like it"; QDA's "name LDA in the suite"; "or" in the type warning;
  kNN's sample size words and its corrected distance note; the kernel SVM's count; HC0 points to
  `ols-hc3`; the uncapped forest's size; deep learning's claim.

Left: λ's size guard (for the user); bare column names in sentences, as 27's are (the Report's
styling is 45's); "Level: Beyond", the template's level.

**For other tickets**

- **41 (explore's steps):** after `validation_scores_of`, call `model_checks_of(rows, fits,
  scores)`, write the table as an Artifact, and record `model_proposals_of(checks,
  artifact_id)`. Pass accepted `add_model` rows and `suite.add` names as `added` to
  `fitted_models_of`, then score them. For an accepted elastic net, call
  `elastic_net_inference_of(fit, rows)` for its intervals. State each fit's `sample`: elastic
  net's and kNN's are their own smaller Samples.
- **45 (the Report):** the checks' `reason` sentences are the Proposals' evidence; style the
  column names in them.
- **53 (guide sources):** 16 new entries start at "Source checked: no".
- **54 (memory):** the proposed tier peaks at 61 MB at a million rows (the test takes about
  13 s); the forest takes about 7 s on 200,000 rows. The named rows have no million-row figure
  yet: kNN's prediction and the SVM's 3-fold calibration are the ones to measure.
- **R5:** `_listed` gained a `joining` word ("and" or "or"); it is still in five files.

**For the user**

- Confirm the triggers: skew is λ's interval below 1 with no size guard (a λ of 0.96 to 0.99 at
  a million rows proposes too); `WIDER_SPREAD` 1.2 and `MANY_TERMS` 20 are first guesses; the
  forest's trigger (gradient boosting's skill interval above the explanatory model's) is this
  ticket's reading, as is the outlier check's (a robust coefficient outside OLS's interval).

- **From build 41 (explore steps, `c89cb95`):**
  `model_rows_of` has no way to leave out rows other than a missing
  Target, so explore blanks the Target on `split_left_out` rows and `complete_rows_sentence`
  counts them as incomplete; a `left_out` argument would say it plainly. Build 40 asked to
  weight by `split_stratum_weight`: no model or score takes weights, so explore doesn't; a
  `weights` argument to `model_rows_of` (and the scores) is needed for it.

- **Done in cleanup sweep 2 (`21b737f`):** `model_rows_of(left_out=, weights=)`; the weights are carried, not yet applied.
