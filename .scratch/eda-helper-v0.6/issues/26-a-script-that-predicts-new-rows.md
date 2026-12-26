# 26: A script that predicts new rows

Type: task
Status: open
Blocked by: 23, 24, 44 (joined columns wait for 25)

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

- 2026-12-26, maintainer. **Built beside 25's last part (2c),** which adds what comes from other datasets to the same modules
  (`replay_recipe.py`, `replay_script.py`, `replay_functions.py`).
  - Put what is new here in a module of its own, with small, named calls into those three, and move nothing in them. 42 is about to merge:
    a model may read its skewed columns through a power, and a pair may be made from straightened columns.
  - Cover every model, feature, fill, interaction, prepared column and Cleaning script that dev's Replay scripts cover today. A model
    that reads a joined column or a summary gets no predicting script yet, and the Report says so. The maintainer adds those once 2c is in.
- The script is read by a person who wants predictions for a new file: `predict` first, short, with the file to read and the file
  to write at the top. It is two files, like a Replay script (D30), and shares its functions file where the two need the same code.
- It never fits. What was learned on Training (bins, means, fills, powers, knots) has to be there without the Training rows:
  take it from the weights file and the recipe, and say in the Comments what each was missing. A test runs it in an empty folder
  that holds only the script's two files, the weights and the new rows, with the Study's data out of reach, for a model that has no lag and
  no group aggregate.
- "Don't demand compliance" (D21) and D33 hold: a new level, a missing value, an extra or a missing column, another version and other data
  are warnings with counts wherever a prediction can still be made. A missing column the model needs is treated as missing
  values, and the output says so for every row; only where nothing at all can be read does it stop.
- The output keeps the new file's own rows and order, with the prediction, its interval or the chance of each class, and one column that
  says what was unusual about the row.
- 23's record of the software, 44's log and 45's page: a model's life and card name its predicting script beside its Replay script.
- The published Report's packet is the one the scripts go in. The run's working packet may hold cards from an earlier pass with no script:
  say if that matters here.
