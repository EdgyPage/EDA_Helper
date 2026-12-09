# Model cards for 0.3, and one loader for every layer

Type: task
Status: open
Blocked by: 31, 32, 38, G21 (beside 39, the user, 2026-12-08: the cards record 38's search)

Blocked by 32 for `run.py` and 39 for `steps_explore.py` and `report_explore.py`.

## What to build

What a 0.3 model was fitted with, written so it can be fitted again and used on new data.

- **Each Model card records** (D23 Q22, D25 Q7, D26 Q6, D34 Q22, D21 Q6): the weights; the
  Predictor list; the components' loadings; any rows left out; each interaction feature; each
  rote feature and encoding with its fitted values; every stage's choice, so the winner can be
  fitted again; the threshold or cost rule; the conformal quantiles per level; a Bayesian
  network's Node formulas.
- **One replay**: a model's design rebuilt from Clean dataset columns by its card, in
  `model_cards.py` (L2), which both `predict` (44) and the paired difference (45) read.
- **The loader** moves as G21 settles (recommended: from `predictions.py` to `model_cards.py`,
  its offline policy entry re-sited with the user's OK).
- **`run.model`'s exact refit** fits the recorded choices, never a new search.

## Files

- `eda_helper/model_cards.py`, `eda_helper/predictions.py` (the loader moved out),
  `eda_helper/run.py` (only if the loader's call moves), `eda_helper/steps_explore.py`,
  `eda_helper/report_explore.py`
- `tools/offline_policy.py`, `tests/repo/test_offline_policy.py`
- `tests/toolbox/test_model_cards.py`, `test_predictions.py`, `test_run.py`,
  `test_steps_explore.py`, `test_report_explore.py`

## Implements

D23 Q22; D25 Q7; D26 Q6; D34 Q22; D21 Q6; D20 Q16 (the exact refit, as 0.2 built it); G21.

## Done when

- On the example at "default", each card's refit gives the same predictions as its pickle.
- A card carries no data row.
- The offline policy's tests pass with the entry where G21 puts it.
- The cards' new wording: the beginner reader reads it.
- The Definition of done; nothing that ships names a planning record.

## Comments
