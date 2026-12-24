# 23: Weights open without the Toolbox

Type: task
Status: open
Blocked by: -

## What to build

[D04](../decisions.md#d04---what-a-replay-shows). Today's saved model is a pickle that opens only with `eda_helper`.

- Beside it, each model [D06](../decisions.md#d06---which-models) names is written as plain arrays: `.npz`, opened with
  `allow_pickle=False`, and a small JSON file for names, settings and category levels.
- A short numpy function for each kind of model turns them into predictions. It is written so that 24 and 26 can copy
  its text into a script.
- They stay in the Study, with their hash in the packet: a tree's threshold can be a Training value.

## Files

`predictions.py`, a new module for the arrays and the predicting functions, `tools/toolbox_registry.py`, tests,
`CHANGES.md`.

## Done when

- Tests: for every model explore can fit, predictions from the files alone match the Toolbox's within 1 part in
  1,000,000, and classes exactly, at both library ends CI runs.
- File sizes on the example Study are stated.

## Comments
