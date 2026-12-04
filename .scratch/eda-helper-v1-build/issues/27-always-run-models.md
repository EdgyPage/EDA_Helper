# The always-run models

Type: task
Status: resolved
Blocked by: 10, 11

## What to build

`eda_helper/suite_models.py`, the models table (ADR 0001), its rows and functions of one shape
for the tier run on every Target:

- the baseline: mean or median for a numeric Target, majority class otherwise;
- the explanatory GLM-family model by Target type: OLS with HC3 (numeric), Logit with rare
  levels pooled into "Other" (yes/no), MNLogit up to about six classes (multi-class),
  OrderedModel without a constant (ordinal), Poisson (count), streamed through ticket 10 where it
  can, else on the seeded 200,000-row sample;
- HistGradientBoosting (Poisson loss for counts);
- a shallow readable tree, whose pairs of split columns are reported as combination candidates;
- for a numeric Target, quantile regression at the median and the 90th percentile.

Every model is scored on the Validation part with the Segment measures (median and
90th-percentile error, or AUC and calibration within the Segment, never accuracy alone) and its
skill against the baseline; the chosen models, best overall and best per Segment, are scored
once on the Confirmation part. Full and pruned fits are both shown, never picked by p-value. A
failed diagnostic gives a warning and a proposed alternative, never a silent switch. Missing
values: complete cases with their counts. Rare categories pooled into "Other" with a change
record.

## Files

- `eda_helper/suite_models.py` (the table and the always-run rows)
- `tests/toolbox/test_suite_models.py`
- `docs/guide/` one entry per row

## Implements

v1-17 Q80 (the always tier), Q83 (scored on the Validation part, skill against the baseline,
full and pruned, chosen models confirmed once), Q85 (tree pairs as candidates), and Accept B
(stream or a seeded 200,000-row sample; rare categories pooled with Lineage; calibration curves;
a failed diagnostic warns and proposes; complete cases with counts); v1-09 (the shortlist per
Target type; statsmodels explains, scikit-learn predicts; version traps); v1-25 Q75 (ranking
measures); v1-13 (a model never praised on the data it was chosen on).

## Done when

- Tests hold each model on synthetic data of its Target type against a direct library fit, the
  Validation scores, that the Confirmation part is read once, and that a 1M-row numeric Target
  fits within the memory budget.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The guide entries and warning
  wording are what a user sees: the beginner reader reads them.

## Answer

Done, 2026-12-04. The tests were written first, from the ticket's "Done when", and run on synthetic
data each test plants. The module was then written in one pass, not as one red-to-green slice at
a time. After that, two mutations were each shown red:
- streamed fits reading every part instead of the Training part. The Confirmation test and the
  OLS test catch it.
- a lower rarity floor. The pooling test catches it.

39 tests are in `tests/toolbox/test_suite_models.py`, on floor pins.

- **`eda_helper/suite_models.py`.** `MODELS` holds one `ModelRow` per row: name, title, `fit`,
  `predict`, Target types, tier, guide entry and `alternative`.
  - The always-run rows are `baseline`, `ols`, `logit`, `multinomial_logit`, `ordered_logit`,
    `poisson`, `gradient_boosting`, `shallow_tree`, `quantile_median` and `quantile_p90`.
  - `rows_for(type)` and `model_row(name)` find rows. Every `fit` takes
    `(ModelRows, predictor_set)` and returns a `FittedModel`. Every `predict` takes
    `(fit, rows, positions)`.
  - The work runs as `model_rows_of` → `fitted_models_of` → `validation_scores_of` →
    `confirmation_scores_of`.
- **Rows.** Columns come as `open_clean_dataset` gives them, with `part`.
  - Only complete rows are read: Target, every Predictor of every list, and the Unit key. They
    are counted per part in `ModelRows.counts`, with `complete_rows_sentence`.
  - A category's levels with fewer than 100 complete Training rows, or beyond its 50 largest,
    are pooled into "Other" for the models only. `pooling_lineage_of` gives the Lineage entries.
  - Full and pruned lists are both fitted on the same rows, named `ols (full)`, `ols (pruned)`
    and so on, and never picked by p-value.
- **Fits.**
  - OLS (HC3), Logit (HC0) and Poisson (HC0) stream through every Training row with ticket 10's
    fits, the Target masked outside Training. They match statsmodels to 1e-6 to 1e-8, and the
    planted slopes are recovered.
  - The multinomial Logit (up to 6 classes) and the ordered Logit (no constant, BFGS) are fitted
    on `sample_for_fit`'s ≤200,000-row stated sample. So are quantile regression at 0.5 and 0.9,
    HistGradientBoosting and the depth-3 tree. Each matches a direct library fit of the same
    sample.
  - The tree's levels are in Breiman's order. Its node table and `split_pairs` hold the parent
    and child column pairs, the combination candidates. The planted site × x1 pair is found.
- **Failures.** A refused fit (`Refused` or `LinAlgError`) gives no model and a warning: "...
  wasn't fitted: <why> Proposed instead: ...". A library warning keeps the model with a warning.
  The other models still run. Tests cover a Logit split by one Predictor and a Target of 8
  classes.
- **Scores.**
  - Validation: `segments.error_measures_of` on every Validation row (build 28's ask), with
    `skill_against_baseline` and Unit-resampled intervals. Number Targets use absolute-miss
    skill; chances use the Brier skill score.
  - Quantile rows add `share_at_or_below` (0.9 held within 0.05).
  - Classes are scored one class against the rest. Chance models get `calibration_curve_of`
    (10 equal-count bins). `ModelScores.predictions` feed 41's Segment tables.
  - Confirmation: `confirmation_scores_of` scores the chosen models (deduplicated) with the
    baseline, once, together, and counts `rows.confirmation_openings`. A test plants 1e9 in the
    Confirmation Target and shows fits and Validation scores unchanged.
- **Memory.** 1,000,000 rows fit in a 45 MB peak against 33 MB at 250,000, about 15 bytes a row.
  The test holds 40 MB plus 25 bytes a row. A million rows fit all six number models in about
  7 s.
- **Guide.** 12 entries, all "Source checked: no", sources freely readable, no scheme:
  - `baseline-model`, `ols-hc3`, `logit`, `multinomial-logit`, `ordered-logit`,
    `poisson-regression`, `gradient-boosting`, `shallow-tree`;
  - `quantile-regression`, for both quantile rows;
  - by function (G5): `skill-against-baseline`, `calibration-curve`, `pooled-rare-levels`.

### Readings this ticket took (confirm or correct)

- **The baseline** is the Training median for numbers and counts, since the misses are absolute
  and the median minimizes them. Otherwise it is each class's share, as a chance. The "majority
  class" is what it would name, but a constant chance scores honestly by AUC (0.5) and
  calibration (≈0).
- **Rare means fewer than 100 complete Training rows** (`RARE_LEVEL_ROWS`), plus a cap at
  `column_types.MANY_LEVELS` (50) levels. HistGradientBoosting refuses a category over 255
  levels, and the Run plan warns past 50. Both are first guesses with no source.
- **Pooling is a rule, not a Proposal.** Its Lineage entry has no Decision.
- **Complete rows over the union of both lists**, so full and pruned are compared on the same
  rows.
- **HC0 for Logit and Poisson**, robust to Poisson's spread being wrong. The overdispersion
  check and the negative binomial are ticket 35's.
- **Gradient boosting is fitted on the absolute error** for a number Target, so it predicts the
  median the misses are measured from. The entry says this gives it a head start over OLS on the
  median miss.
- **Combination candidates** are column pairs split one directly below the other, not any two
  columns the tree uses. This is narrower than Q85's "split on together".
- **Classes are scored one against the rest.** Segments' `best_models_of` handles number and
  yes/no only, so choosing across a Target of several classes is 41's (see below).
- **"Read once"** is enforced by structure: no other function reads part 2, and each call counts
  an opening. A second call is allowed and counted for the Report's warning (v1-13), not
  refused.
- **The 90th-percentile model** gets the same measures as the others, but its median miss isn't
  comparable. 41 should leave it out of `best_models_of`.

## Comments

- **From build 28 (Segments, `b70409c`):** call `segments.error_measures_of(actual, predicted, units, seed, yes_no=...)` for each model's overall Validation scores; rows and Units aren't in its dict.

**Code review** (2026-12-04, `review-standards` and `review-spec` on Sonnet, fixed point
`d640efc`, the change uncommitted).

Standards, fixed:
- `_said` names are now `fit_warnings`, `library_warnings` and `part_counts`;
- `_is_missing` is now `_missing_rows_of`, and `_every_class_in` is now `_class_codes_of`;
- the shadowed `rows` in the calibration curve is now `in_bin`;
- `object` hints became precise unions, with the statsmodels result classes imported;
- `predict_streamed`'s switch on row names is split into `predict_ols`, `predict_logit` and
  `predict_poisson`;
- `ALTERNATIVES` moved into each row as `alternative`, so one row is one place;
- `model_name_of` replaces three f-strings;
- `_every_predictor_of` is now a plain loop.

Standards, answered:
- The module-level names are Toolbox insides that 35 and 41 call, as 28's are, not public names.
  `eda_helper`'s eleven are unchanged.
- `_listed` is kept, matching the four other files' helper (see "For other tickets").
- The `NUMBER_TYPES` checks are kept as plain ifs ("No abstraction to study first").
- The two skill statistics are kept apart, since each is one line.
- The quantile check in `_measures_of` is kept: two rows share it.
- The module's size: one table file, as ADR 0001 has it.
- The Lineage of pooling is the caller's to write (see 41 below).

Spec, answered (see Readings):
- the baseline as chances;
- the thin diagnostics (refusals and library warnings here; 35 owns the overdispersion and
  residual checks);
- the sampled fits' memory: the million-row test fits four sampled models;
- the union of complete rows, now said in `complete_rows_sentence`;
- the level cap and the rarity floor;
- `share_at_or_below`, and gradient boosting's loss;
- entries by function (G5);
- the narrower tree-pair rule;
- read-once: an opening counter was added, with a test.

**Beginner reader** (2026-12-04, Opus, on the 12 entries, the sentences, refusals and
docstrings). Fixed:
- The two skills are told apart in `skill-against-baseline`, its costliest stop.
- "the pruned list" is defined in every entry and points to VIF pruning.
- Each alternative now matches the failure it answers (OLS leverage, a class missing from the
  sample).
- The library warning no longer always says "may not have settled".
- OLS is for decimal Targets and quantile regression for both kinds of number.
- HC0 against HC3 is explained.
- The tree's example says "predicts", not "median".
- The calibration example is one equal-count bin.
- "the explanatory model" is defined in `gradient-boosting`, and "the middle" is now "the
  median".
- The Target-type refusal now reads "one of ...", with plain words.
- `complete_rows_sentence` names the Unit key.
- Overclaims softened: gradient boosting "often the best", "the line is missing something", the
  ordered Logit's "likely reason", "stay right" and "learned nothing useful".

Left:
- v1 references in docstrings, as every Toolbox file has them;
- "Gamma or log model" now points to their entries (35 writes them);
- the Report's own wording of these measures is 45's.

**For other tickets**

- **41 (explore's steps):**
  - Call `model_rows_of(columns, target, type, {"full": [...], "pruned": [...]}, unit_key=...,
    seed=...)`, then `fitted_models_of`. Write `fits.warnings` and `pooling_lineage_of(rows,
    <artifact id of rows.pooled>)`.
  - `validation_scores_of` gives `predictions` and `positions` for `segments.segment_table_of`.
  - Leave `quantile_p90` out of `best_models_of`'s tables.
  - For a Target of several classes, `best_models_of` (28) handles number and yes/no only:
    choose from each class's one-against-the-rest table, or extend it.
  - Pass the chosen names to `confirmation_scores_of` once. State
    `rows.confirmation_openings`, each `fit.sample` (the `Sample` for `StepResult.samples`) and
    `complete_rows_sentence`.
  - Show `tree` and `split_pairs` as combination candidates.
- **35:** add rows to `MODELS` in the same shape (`fit`, `predict`, `alternative`). Ticket 20's
  `residual_box_cox_lambda` and `smeared_means` read `fit.estimator` (a `StreamedFit`). The
  entries `ols-hc3` and `poisson-regression` point to the Gamma, log-OLS and negative binomial
  entries 35 writes.
- **R5 rows for the next ticket that owns two users:**
  - "A statistic with its Unit-resampled interval, the estimate alone with one Unit" is written
    in `suite_models._with_interval` and inline in `segments.error_measures_of`. 36 or 41
    should make it one function.
  - `_listed` now exists in five files (20's note).
- **53:** 12 new entries start at "Source checked: no".
- **54:** about 7 s and 45 MB to fit a million-row number Target's six models. Validation
  scoring is ticket 28's cost: about 4 s per 20,000 rows per model.

**For the user**

- These need confirming: the rarity floor (100 rows) and the 50-level cap; the baseline as a
  constant chance rather than a class; and the tree-pair rule (parent and child only).

- **From build 41 (explore steps, `c89cb95`):**
  `model_rows_of` has no way to leave out rows other than a missing
  Target, so explore blanks the Target on `split_left_out` rows and `complete_rows_sentence`
  counts them as incomplete; a `left_out` argument would say it plainly. Build 40 asked to
  weight by `split_stratum_weight`: no model or score takes weights, so explore doesn't; a
  `weights` argument to `model_rows_of` (and the scores) is needed for it.

- **Done in cleanup sweep 2 (`21b737f`):** `model_rows_of(left_out=, weights=)`, left-out rows counted apart; explore passes `left_out` (`331eb72`); the weights are carried, not yet applied by any fit or score.
