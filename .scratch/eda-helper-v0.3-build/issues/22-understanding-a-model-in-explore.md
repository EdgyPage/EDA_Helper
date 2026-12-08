# Understanding a model in explore

Type: task
Status: resolved
Blocked by: 06, 14, 16, 18, G2

Blocked by 18 for `suite_models.py`.

## What to build

14's methods in explore's models step and Report.

- **Permutation importance** (D32 Q13) for every fitted model, read in its words; 0.2's Model
  card importance (v02b-38) now comes from 14's function, and the old one goes (one way).
- **Model curves** (D32 Q14), drawn by default for each Target's best model and its top 5
  Predictors by importance, with 06's graph.
- **Learning curves** (D32 Q15) for gradient boosting and the explanatory model (5 more fits
  each), other models when named (G2), with 06's graph and the Report's sentence.

## Files

- `eda_helper/steps_explore.py`, `eda_helper/report_explore.py`,
  `eda_helper/suite_models.py` (the old importance removed), `eda_helper/model_cards.py`
  (importance from 14)
- `eda_helper/charts_models.py` and `eda_helper/charts_findings.py` (the fixed curves and
  compact inline tables with full Data packet evidence)
- `eda_helper/understanding.py` (fit a named curve at its Training sizes and retain sampling
  evidence)
- `tests/toolbox/test_steps_explore.py`, `test_report_explore.py`, `test_suite_models.py`,
  `test_model_cards.py`

## Implements

D32 Q13, Q14, Q15.

## Done when

- On the example, every model has its importances, the best model its 5 model curves, and the
  two learning curves their sentences; the Report passes `report_checks`.
- One function computes permutation importance (a test finds no other).
- Scaling along models; memory flat as models double.
- `--full` (run time and Report size). The new sentences: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase covers the public Explore models step, its Report, the Model card JSON and the
  sole importance method; measured work checks fix width, compare 4 and 8 cards at 250,000 rows
  and 250,000 with 500,000 rows at 4 cards, and trace the peak as the model count doubles.
- Spec review corrected the frozen default-curve expectation. The three-Predictor fixture
  also made calendar Predictors and had expected only the two planted positive effects.
  The revised checks draw three curves with the calendar features disabled and five when
  at least five number Predictors qualify, including any with small or nonpositive drops.
- A named curve can fit a model just at the curve's sizes. These fits stay out of the
  competitive suite, so the model choices and Confirmation still follow `suite.only`.
- Row for the one-function table: permutation importance uses
  `understanding.permutation_importances_of`.
- The final Explore models replay on the example took 283 seconds and peaked at 63 MiB
  in Python allocations. File-backed columns were outside that measurement. Its Run
  summary still counts the existing fit work. The Run plan's curve work remains projected
  until 36 wires in model-specific costs.
- Focused `--full` verification passed 551 Toolbox and repo checks, six Explore checks,
  and six isolated scaling checks. At 250,000 rows, one Predictor and 12 resamples, the
  evidence loop took 1.98 times as long when it went from four to eight OLS fits. Live
  traced allocations at return grew from 68,737 to 97,855 bytes as the loop kept twice
  as many cards. Peak minus those live allocations went from 6,087,347 to 6,089,485
  bytes. The separate card timings gave 2.06 times for twice the models and 0.99 times
  for 250,000 to 500,000 rows at four models, using the same 20,000-row Validation cap.
- The final checkpoint-only rebuild passed seven example Report checks, including
  honesty and the chart contract. It was 5,192,180 bytes, below 5 MiB. SHA-256
  `8728e25e71af8db19e5a4f4c51ac928cdd18d1452fbdbee94bba0235d6cb6c5c`.
  All 196 graph files kept their hashes. The narrowed Report rebuild also passed
  honesty, the chart contract and the size check.
- The Report's default model curves are available here. Requesting other model curves
  through the Graph menu belongs to 32. Links to the new Statistics guide entries become
  active after 48 regenerates the bundled guide.
- The [beginner-reader report](../reports/22-beginner-reader.md) led to an exact named
  request example, concrete explanatory models, wording that distinguishes a lone
  available Training size from unsuccessful fits, a note on intermediate Predictor
  values, and signed importance headings with a reading rule for small values and
  intervals that include zero. The named learning-curve request itself schedules the
  required Training fits.
- Independent follow-up review signed off the corrected curve selection, independent named
  diagnostics, Validation provenance and compact chart preview. The memory evidence
  distinguishes retained cards from temporary working allocations.

### For CHANGES.md

- Explore reports Validation permutation importance and its interval for each fitted model.
  It draws model curves for the best model's top eligible Predictors and shows learning
  curves for gradient boosting, the explanatory model, and additional models named for a curve.
