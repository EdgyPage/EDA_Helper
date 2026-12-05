# Augmentation and selection as standard practice

Type: grilling
Status: resolved
Release: 0.3
Blocked by: 10, 22, 24

## Question

How do augmentation and selection become standard practice, kept only where they make a model
better, without spending the Report's honesty? From 22's findings, settle which techniques the
Toolbox tries by default and for which models and Targets; that they touch the Training part
only; how a variant is chosen on the Validation part (with the winner's curse sentence v1 already
gives), and how the chosen one is confirmed once on the Confirmation part beside the plain fit;
how calibration is checked and repaired after resampling; that every test, interval and n in the
Report counts real rows only; the search's cost and its cap in the Run summary; how the Run file
turns a technique on, off or pins it; and how a Model card records the augmentation and selection
a model was fitted with. Fitting with weights, from the fog, is settled here.

Settled in 01 (Q27 to Q29): the six guardrails, held by tests; selection covers Predictors, the
augmentation technique and its settings, and Training rows (scored always on the whole Validation
and Confirmation parts); justified defaults with a cap, widened in the Run file up to a full
overnight sweep that the Run plan estimates and checkpoints resume. Left here: the defaults
themselves and their justifications, the cap, the sweep's levels and their Run file form, the row
selection rules (which outliers, which years) and their Report wording; and, from 24 (Q30), the
dimensionality reduction suite as a third kind of variant: which techniques run by default,
how components are chosen, and how a component model's loadings show on its Model card.

## Answer

Resolved 2026-12-05 by grilling (round 3, `.scratch/eda-helper-v0.2/round-3.md`): the user took every recommendation ("all else good").

### Q20 - The default variants, and the one target-encoding threshold

By default, each kept only if it beats the plain fit on Validation:
- **class Targets whose smallest class is under 20%:** balanced class weights, then a prior
  shift. Where the 200,000-row cap binds, a sample that keeps every rare-class row.
- **Predictor lists:** full, pruned and elastic net's (the Markov blanket joins with ticket 21).
- **reduction:**
  - cluster means at a VIF over 10, for every model;
  - PCA or FAMD at 90% of variance for kNN, naive Bayes, the linear SVM, LDA and QDA;
  - the same for the GLMs only at a VIF over 10 or past 100 terms;
  - PLS for a number Target, or LDA's projection for three classes or more.
- **target encoding:** one threshold, 50 levels as ticket 27 set it, for every model. In the
  search, kNN, naive Bayes and the linear SVM also try it from 10 levels.
- **missing values (ticket 28):** each fill choice is a variant under the same rules and cap.
- **rows:** no row selection by default. Leaving out outliers or years runs only when named.

### Q21 - The cap and the Run file form

`suite.search` is `"default"` (at most 12 variants per model per Target), `"off"` (the plain
fit only), or `"overnight"` (every technique, the named and out-by-default ones included, with
no cap). `suite.pin: {"logit": {"weights": "balanced", "predictors": "pruned", "reduction":
"none"}}` fixes a model's variant and skips its search. The Run plan shows the number of
variants and the extra time (from 07) before anything runs. The Report names how many variants
were tried, with v1's winner's curse sentence.

### Q22 - Calibration, confirmation, and fitting with weights

- **calibration:**
  - after class weights, the closed-form prior shift on the logit scale;
  - after any other resampling, a sigmoid (Platt) fitted on the Training part's out-of-fold
    predictions, never on Validation;
  - checked on Validation, with the calibration chart showing both curves.
- **confirmation:** the chosen variant is confirmed once on the Confirmation part, beside the
  plain fit. Coefficients the Report reads come from the plain fit.
- **real rows only:** every n, test and interval counts real rows only.
- **fitting with weights (from the fog):** fitting with the Split's stratum weights runs only
  when named, as `suite.fit_weights: "stratum"`. The scores are already weighted (01, Q22).
- **the Model card:** records the weights, the Predictor list, the components' loadings and any
  rows left out.
