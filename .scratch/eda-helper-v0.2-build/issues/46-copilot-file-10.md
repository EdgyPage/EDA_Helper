# Copilot file 10, a run's models afterwards

Type: task
Status: resolved
Blocked by: 44

## What to build

D43 Q1 and Q3: `copilot/10-a-run-s-models-afterwards.md`, under 9,000 characters, written to
`docs/agents/instruction-rules.md`, teaching `run.model(...)`, `predict(path)`, `card`, the
prediction table's columns, and reading a Model card. Its 6 tasks first (3 `held_out`, 3 `dev`),
kind `notebook_code`, with one `report_explanation` task for the Model card.

## Files

- `copilot/10-a-run-s-models-afterwards.md` (new)
- `tools/copilot_tasks/10-a-run-s-models-afterwards.toml` (new)

## Implements

D43 Q1 (file 10), Q3 (its six tasks); D18 Q8, D20 as taught.

## Done when

- The Copilot files' checks pass; a proxy round scores the six tasks with and without the file,
  the scores in the Comments.
- The file: the beginner reader reads it.
- The Definition of done.

## Comments

- The [beginner reader](../reports/46-beginner-reader.md) checked the standalone guide.
  The guide now assigns the model handle before using it and explains `chosen_by_only`
  and the log-OLS smearing factor where they first appear.

- The six synthetic cases were written before file 10, from
  [D43 Q1 and Q3](../../eda-helper-v0.2/issues/43-the-copilot-files-for-0.2.md#answer).
  T1001–T1003 are dev; T1004–T1006 are held out. T1006 reads and cites a Model card.
  The notebook cases cover loading both Predictor sets, reopening a run, predicting from a
  Raw data file and a Batch folder, and reading full and summary cards.
- The guide follows [D18 Q8](../../eda-helper-v0.2/issues/18-public-names-in-0.2.md#q8---what-counts-as-new)
  and [D20 Q16–Q19](../../eda-helper-v0.2/issues/20-using-a-run-s-models-afterwards.md#answer).
  The implementation sources are `Run.model` in `eda_helper/run.py`,
  `FittedModel.predict` and `FittedModel.card` in `eda_helper/predictions.py`, and
  `model_card_of` in `eda_helper/model_cards.py`. File 10 teaches the prediction columns
  the current API writes. The intervals on the Model card describe coefficients.
- Three supporting files outside the initial file list were needed for the evaluation.
  The first test run with the six cases rejected `.predict` and found the missing task
  count. `tools/copilot_eval.py` checks that `predict` is called directly on the result of
  `run.model` or on a variable assigned that result in the notebook cells. It checks the
  method's signature and includes the fitted model's public names in the export evaluation
  stamp, including whether `card` is a property.
  `tests/repo/test_copilot_eval.py` covers the method call and stamp.
  `docs/copilot-eval.md` records the six added cases and the actual total of 89: the prior
  59, 24 across the four new files, and six additions across existing files from ticket 45.
  No cases were removed for this ticket.
- The user approved GPT-6 Luna as the proxy. With file 10, all six tasks passed (three
  development and three held-out). Without the file, none passed. Both rounds asked all
  six tasks afresh. The explanation scorer checks the cited Artifact ids, numbers and
  wording. The Spec and reader reviews check the substance of the example explanation.
- The separate GPT-6 Luna v1 held-out baseline at `c227831` passed 22 of 31 in arm C
  and 28 of 31 in arm R, all answered afresh. The v1 file 02 replies omitted the required
  JSON fences. Keep the measured counts for the like-for-like release comparison.
- The evaluation, Copilot files and planning-reference suites passed after the code reviews
  (257 tests). The Copilot files and planning-reference suites passed again after the reader's
  wording fixes (210 tests). File 10 is 8,951 characters with Windows line endings.
- The dev run found that the README and Workflow notebook checks still called the
  evaluator with three arguments. The receiver information now defaults to an empty set
  for those callers. The Copilot evaluator and both callers' checks passed together
  (53 tests). The dev suite then passed (5,305 passed and one skipped).

### For CHANGES.md

- Copilot file 10 shows how to reopen a fitted model, predict on new Raw data and read
  the prediction CSV and Model card.
