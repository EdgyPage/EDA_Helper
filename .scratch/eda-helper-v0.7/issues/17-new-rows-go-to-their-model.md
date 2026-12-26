# 17: New rows go to their model

Type: task
Status: open
Blocked by: 15

## What to build

The script that predicts new rows, from 0.6's ticket 26, does the routing ([D16](../decisions.md#d16---where-new-data-goes-in-and-the-words)).

- It reads new data, makes the features by what Training taught, asks the router for each row's model, loads it and predicts.
- Each row of the output names the model's number, its rule in plain words, and any warning.
- `routing="off"` sends every row to the all-rows model.
- It closes with how many rows went to each model, and how many had no Segment of their own.

## Files

0.6's module for that script, `replay_functions.py`, `replay_script.py`, tests, the guide, `CHANGES.md`.

## Done when

- Tests: Confirmation's rows, given as new, get the published predictions; an unseen store; a missing routing column; `"off"`.
- It runs in a Python without the Toolbox.

## Comments
