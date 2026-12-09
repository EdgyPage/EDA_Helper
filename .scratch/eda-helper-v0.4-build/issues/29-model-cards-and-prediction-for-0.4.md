# Model cards and prediction for 0.4

Type: task
Status: open
Blocked by: 14, 24, 26

## What to build

`cox`'s Model card, and prediction with a 0.4 model: the text and location features
replayed on new rows from what Training fitted, and a time-to-event prediction table (the
share without the event at each horizon).

## Files

- eda_helper/model_cards.py
- eda_helper/predictions.py
- tests for each

## Implements

D39 Q18; D40 Q21; D41 Q24.

## Done when

- A saved 0.4 model predicts new rows identically to its run.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

