# The models' full scorecard

Type: task
Status: resolved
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

- **Seams tested** (tests first, each measure's expected value from scikit-learn, never
  recomputed the code's way): `intervals.estimates_with_unit_intervals_of` (its estimates and
  that every interval comes from one set of resamples); `suite_models.validation_scores_of`
  and `confirmation_scores_of` (MAE, RMSE and R², their intervals against
  `estimate_with_unit_interval_of`, the error percentiles and bins; yes/no and several-class
  accuracy, balanced accuracy, precision, recall, F1, log loss and the confusion matrix; both
  weighted); explore's models and Confirmation steps (`steps_explore`: the confusion and
  error Artifacts on both parts, their captions, the Confirmation claims checked, never
  primary); the Report (`report`: the badge and the Summary's sentence; `report_explore`: the
  Summary's count, the medians leading, the confusion matrices, the number measures and
  histograms, the badge); `Claim`'s fields (`records`); the guide's own checks
  (`test_build_guide`) and Copilot's (`test_copilot_files`).

- **Cost at size.** Every measure of a model is now one function of a batch of Unit
  resamples' counts, so one set of 2,000 resamples measures them all: the Segment measures
  through `segments.error_statistics_of`, the rest as ratios of per-Unit sums. The scoring
  step (`validation_scores_of`, fastest of three, 250,000 rows): a number Target's six models
  47.1 s before, 31.7 s after; a yes/no Target's four models 25.7 s before, 13.2 s after. The
  scaling test holds each to at most twice its time before, times `SHARED_RUNNER_ROOM` (3) on
  CI, as `test_graph_data` does.

- **The suite.** Before (at `cb8c7fa` with this ticket's first edits in): 2,949 passed, 6
  skipped, 1 failed, a ruff line too long from an edit made while the suite ran, fixed at
  once. A first run after it: 2,981 passed, 6 skipped, 1 failed, the README's glossary
  test, since step 20's new sentence used "Checked on Confirmation" unbolded once the term
  joined `CONTEXT.md`; it is bolded now. Final: 2,982 passed, 6 skipped.

- **The code review** (`code-review`, fixed point `cb8c7fa`, `review-standards` and
  `review-spec` on Sonnet).
  - *Standards.*
    - Fixed: "Checked on Confirmation" had no glossary entry; `CONTEXT.md` now defines it,
      with a flagged ambiguity (a chosen model's Confirmation score read as primary).
    - Fixed: mysterious names: `said` is `predicted_classes`, `said_here` `predicted_as`,
      `actual_here` `actually`, the callable `errors` `error_measures`, `_flat`
      `_measure_columns_of`.
    - Fixed: `report_explore`'s tuple parameters (`part`, `models`, `whose`) are plain
      arguments; the ids' prefix follows from the part's name (`_id_prefix_of`), and the
      matrices collapse on the Validation part.
    - Fixed: `_scores_of` built `ModelScores` with placeholders, then filled it; it now
      gathers each piece and builds it once.
    - Answered: `confusion_matrix_of` and `error_distribution_of` are each called from one
      place, so they get no row in the standards' table; the three new shared functions do.
    - Answered: `Claim` keeps two booleans: one kind field would change the public `Claim`,
      which every step builds; the docstring says `primary` stays False beside the new one.
    - Answered: "confusion matrix" and "predicted class" are statistics terms the guide
      explains, not domain words for `CONTEXT.md`.
  - *Spec.*
    - Fixed: `precision-recall-f1.md` now says the interval is left empty when some resample
      calls no row the class, though the estimate is given.
    - Answered: `mae-and-rmse.md` points to `why-no-mean-for-skewed-data` in text ("see the
      entry on ..."), as every guide entry refers to another; the Report links its slug
      (`NUMBER_SCORE_ENTRIES`).
    - Answered: the confusion matrices count rows unweighted while the scores are weighted;
      the caption says so where weights exist.
    - Answered: Copilot file 05's trim moved the effects pointer to R9 and step 1, both of
      which name file `06-the-causal-graph.md`.
    - Answered: "(62)" stands only in `docs/agents/standards.md`, which is dev-only.

- **The beginner reader** ([report](../reports/62-beginner-reader.md), on Opus).
  - Fixed: the classes' opening said log loss is read from the predicted class; it now says
    log loss is read from the chances themselves, and the scores lead with AUC and
    calibration, not "the spread of misses".
  - Fixed: "the fair one" (the guide) against "exploratory" (the Report): the Report's
    Confirmation sentence and the Summary's badge sentence now say both, a fair score, since
    no choosing saw those rows, but exploratory, since the run chose the model itself.
  - Fixed: the Summary's count reads "Of its N claims: P primary, on a declared hypothesis;
    C checked on the Confirmation part, ...; and E exploratory."
  - Fixed: the number opening's R² sentence is split; "such as a model's score" is "a chosen
    model's score" in `CONTEXT.md`, the Summary and `Claim`'s docstring.
  - Fixed: the confusion caption and `confusion-matrix.md` say "line of the table" for the
    table's rows, and "Choosing it from what each kind of miss costs isn't done yet: that
    comes in a later version of the Toolbox" for the cost-based cutoff.
  - Fixed: "The two part" (differ most), "less the mean" (minus, in the entry and the
    docstring), "the mean too" (the mean it compares against), "misses large values low"
    (predicts the large values too low); `intervals`' and `records`' docstrings.
  - Fixed: Copilot file 05's Raw data gloss is back (still 9,000 characters with Windows line
    breaks).
  - Answered: the badge keeps "Checked on Confirmation", the user's own label in this ticket;
    the Summary says what it means wherever one shows.
  - Answered: "something to confirm on the Confirmation part or in a later run's Objective"
    is older wording about exploratory claims in general, not this ticket's; left.
  - Answered: "linked here after the graph's own files" is how every drawn figure's caption
    in the Report says it.
  - Answered: `suite_models.skill_against_baseline_of` was an internal helper, not under
    `eh.`, and 0.1.0 hasn't shipped, so `CHANGES.md` is unchanged.

- **Left for the user:** Copilot file 05 changed, so a Copilot evaluation round
  (`tools/copilot_eval.py`) is due before the next export.

## Answer

Built as asked.

- **Not primary:** a chosen model's Confirmation score is a claim with
  `checked_on_confirmation=True` and `primary=False`, badged "Checked on Confirmation"; the
  Summary counts it apart and says what it means; the docstrings and the Report's sentence
  say exploratory; `CONTEXT.md` defines it.
- **Classes:** each model's confusion matrix (counts and line shares, the most likely class,
  0.5 for yes/no, the caption saying so and that a cost-based cutoff comes later), collapsed
  for every model on the Validation part and open for the chosen ones on the Confirmation
  part; accuracy, balanced accuracy, per-class precision, recall and F1, and log loss beside
  AUC, calibration and Brier skill.
- **Numbers:** MAE, RMSE and R² beside the medians, which lead; each model's error
  percentiles (5th to 95th) and, for each chosen model, a histogram on the Freedman–Diaconis
  bins, on both parts.
- **Every measure** has its 95% interval resampling whole Units, all from one set of
  resamples, weighted by the stratum weights; scoring at 250,000 rows went from 47.1 s to
  31.7 s (number) and 25.7 s to 13.2 s (yes/no).
- **Seven guide entries**, `guide.html` rebuilt (137 entries); Copilot file 05 reads the
  measures and the label at 9,000 characters.
