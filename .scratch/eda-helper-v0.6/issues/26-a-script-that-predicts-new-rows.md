# 26: A script that predicts new rows

Type: task
Status: open
Blocked by: 23, 24, 44

## What to build

[D04](../decisions.md#d04---what-a-replay-shows) and [12](12-the-replay-script-s-shape.md).

- One self-contained script a model: it reads new Raw data, cleans it, makes the features from what was learned on
  Training, loads the weights and writes the predictions with their intervals. It never fits.
- Lags and group aggregates take earlier rows from the Study's Raw data, with a warning if its hash differs. If the
  file is gone it reads the Clean dataset (D22). Without either those values are missing, and the script says which rows that touches.
- A level or a missing value Training never held is treated as the Toolbox treats it, and counted in the output.
- Other data and other versions are warnings (D21).

## Files

24's modules and functions, 23's module, tests, the guide, `CHANGES.md`.

## Done when

- Tests: given the Confirmation rows as if new, it gives the published predictions; a new level, a missing column and
  an empty file each give a clear message.
- It covers every model 25 does.

## Comments

- 2026-12-25, maintainer. A script is two files, a short one to read and its functions beside it:
  [D30](../decisions.md#d30---a-replay-script-is-two-files).
