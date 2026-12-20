# 13: The Model card pickle that hashes differently each run

Type: task
Status: open
Blocked by: 01

## What to build

[D17](../decisions.md#d17---the-05-notes-drain-into-this-map), from the 0.5 notes: a Model
card's pickle (`priority-ordered_logit-full`) hashes differently on each run, because the
pickled model holds scipy's unseeded global random state. Found by the Report consolidation's
byte check, 2026-12-17.

- Find each model whose saved file holds state that differs between identical runs (ordered
  logit first; check every model the byte check runs).
- Make the saved file the same for the same run: drop or seed the state the model doesn't
  need to predict, without changing a prediction.
- Remove it from 01's known differences.

## Files

- `eda_helper/model_cards.py`, `eda_helper/predictions.py`, and the model module whose
  saved state differs (`eda_helper/suite_models.py` or the module of the model found).
- `tools/byte_check.py`: only to remove the Model card from its known differences.
- `tests/toolbox/test_model_cards.py`, `tests/toolbox/test_predictions.py`, and the model's
  test file; `tests/repo/test_byte_check.py` only if the known list changes.
- This ticket.

## Done when

- Two identical small explore runs save byte-identical model files, every model.
- A loaded model predicts as before: a test compares predictions.
- The byte check passes with no known difference left.

## Comments
