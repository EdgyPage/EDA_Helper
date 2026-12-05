# The models' full scorecard

Type: task
Status: open
Blocked by: 61

## What to build

From the user's answer to Q18 (2026-12-05): "score across confusion matrix and other relevant
measure of correctness for categorial outcomes and show confidence intervals with
distributions, errors, etc for numerical prediction models". The rest of Q18 was taken as
recommended: a model's score is not a primary finding.

- **Not primary** (`steps_explore.py`, `report_explore.py`, `report.py`): a chosen model's
  score on the Confirmation part is a claim marked "Checked on Confirmation", an exploratory
  finding with its own label, never primary. Only declared hypotheses and the Confirmation
  part's checks of them are primary, as the glossary says. Fix the docstrings that say the
  scores are primary (`steps_explore.py`'s module docstring, `_confirmation_scores_result`,
  `_confirmation_claim`) and the Report's sentence "Each chosen model's score there, a primary
  claim".
- **A Target of classes** (yes/no, or several classes), scored on Validation and on
  Confirmation:
  - **a confusion matrix** per model: counts of each actual class against each predicted class,
    with each row's share, the predicted class being the most likely one (a chance of 0.5 or
    more for a yes/no Target), the caption saying so; choosing a threshold from costs is 0.3's
    ticket 34;
  - **accuracy, balanced accuracy, and per class precision, recall and F1**, beside v1's AUC,
    calibration and Brier skill, plus **log loss**;
  - each measure with its 95% interval resampling whole Units, as every v1 score is.
- **A number Target**, scored on Validation and on Confirmation:
  - beside v1's median error, 90th-percentile error, bias and skill: **mean absolute error,
    root mean squared error and R²** (the share of the Target's variance explained), each with
    its 95% interval resampling whole Units;
  - **the distribution of the errors** per chosen model: a histogram of actual less predicted
    (drawn with v1's histogram chart and its Freedman-Diaconis bins) and a table of its 5th,
    25th, 50th, 75th and 95th percentiles, so a reader sees the spread and skew a single number
    hides.
- **Cost at size:** compute every measure of a model from one set of resamples
  (`intervals.unit_resampled_intervals_of` already measures a batch at once), not one resampling
  per measure. A scaling test holds the scoring step's time to at most twice what it is before
  this ticket at 250,000 rows.
- **Guide entries** (`docs/guide/`, regenerated into `eda_helper/guide.html`): one each for the
  confusion matrix, accuracy and balanced accuracy, precision, recall and F1, log loss, mean
  absolute error and root mean squared error (saying why the Report also leads with medians,
  linking `why-no-mean-for-skewed-data`), R², and the error distribution.
- **Copilot:** `copilot/05-reading-a-report.md` reads the new measures and the "Checked on
  Confirmation" label; keep it under 9,000 characters.

## Files

- `eda_helper/suite_models.py`, `eda_helper/segments.py` (if the measures join
  `error_measures_of`), `eda_helper/steps_explore.py`, `eda_helper/report_explore.py`,
  `eda_helper/report.py`, `eda_helper/records.py` (only if the label needs a field), and their
  tests
- `docs/guide/` (new entries), `eda_helper/guide.html` (regenerated)
- `copilot/05-reading-a-report.md`
- `CONTEXT.md`, only if "Checked on Confirmation" needs an entry

## Implements

The user's answer to Q18 of the 0.2 round (2026-12-05), raised by build 56.

## Done when

- Explore's Report shows the confusion matrices and the new measures with intervals for a Target
  of classes, and the new measures and error distributions for a number Target, on the example.
- No model score is marked primary.
- `.venv/Scripts/python -m pytest -n 2` passes, the scaling bound included.
- The `code-review` skill has run with this ticket as its spec, its findings fixed or answered.
- The beginner reader has read what changed, its report linked here.

## Comments
