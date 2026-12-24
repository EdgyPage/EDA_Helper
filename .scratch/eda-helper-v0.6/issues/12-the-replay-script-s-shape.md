# 12: What a Replay script looks like

Type: prototype
Label: wayfinder:prototype
Status: resolved
Blocked by: 07

## Question

Make rough Replay scripts for three models: a simple one, one with the Toolbox's own fitting, and one
with the hardest features. The user reacts to them. How long may one be, how is it laid out, what does
it print, what do the retraining and predicting scripts share, and how does new data that needs
reference rows get predicted?

## Comments

- 2026-12-23. The user read 07's shallow tree script, `study_tree.py` on
  `research/v06-07-can-every-model-replay` at `19f0835`: "I like this draft so far. If the code runs and
  rebuilds the relevant model under the conditions then it should be good. We'll iterate later."
  - So the bar is that it runs and rebuilds its model under the run's recorded conditions (D08, D09,
    D11). The first build starts from this draft's shape: one self-contained file, in eight steps.
  - Kept for the later round, as the maintainer's suggestions: print published and reproduced scores side
    by side, plainer lines, and the helpers after the steps or in a second file.
  - Still open here: the script that predicts new rows, and new data that needs reference rows.

## Answer

Resolved 2026-12-24. The user accepted the draft's shape and left its layout to a later round.

- One self-contained file a model, in the draft's eight steps, and one that predicts new rows.
- New rows that need earlier ones, for lags and group aggregates, take them from the Study's Raw data, with a
  warning if its hash differs. If the file is gone it reads the Clean dataset (D22). Without either
  they are missing, and the script says so.
- Different data, versions or numbers are warnings: the script reports and never refuses (D21). Built in 24 to 26.
