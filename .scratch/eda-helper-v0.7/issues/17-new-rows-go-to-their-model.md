# 17: New rows go to their model

Type: task
Status: open
Blocked by: 15, 31

Design decisions · [D37](../decisions.md#d37---q2), [D38](../decisions.md#d38---q3), [D41](../decisions.md#d41---q6), [D43](../decisions.md#d43---q8)

## What to build

**Predict new rows and reconstruct the path.** Extend the existing prediction script. Reuse the frozen rules and Training constants. Preserve input order, Set ID, branch, fit number, human-readable rule and warning per row. Allow routing off, a specific eligible fit and optional paired all-row predictions. Return the complete eligible path on demand. A missing required scoring input or invalid transform refuses that row and records why. Never silently move it to another equation.

The script that predicts new rows, from 0.6's ticket 26, does the routing ([D16](../decisions.md#d16---where-new-data-goes-in-and-the-words)).

- It reads new data, makes the features by what Training taught, asks the router for each row's model, loads it and predicts.
- Each output row names its set, decision branch, serving model, rule in plain words and any warning. A refused row records why it has no prediction.
- `routing="off"` sends every row to the all-rows model. Another setting picks the readable, black-box or both-kinds set ([D51](../decisions.md#d51---round-2-how-far-upstream-which-models-are-readable-and-what-serves)), and each row says which set served it.
- It closes with how many rows went to each model, and how many had no Segment of their own.
- **`run.model(...).predict(...)` does the same.** Today it refuses a model that reads a mean over a group, and can't open a model the search found, where the script does both (0.6's last note). One path through the script's own functions, and not a second one.

## Files

`predict_script.py`, `predict_recipe.py`, `predict_learned.py`, `predict_script_text.py`, `predict_functions.py`, `predict_linked.py`, `predict_notes.py`, `predictions.py`, `replay_functions.py`, tests, the guide, `CHANGES.md`.

## Done when

- Match predictions and decisions for unlabeled Confirmation inputs and one-row batches. Test shuffled rows, ≤ and >, missing routing field versus missing scoring field, extrapolation, invalid logs, a rejected child and an unseen level. Refuse ineligible forced fits. Alternative requests leave the original result unchanged. No new fit or training labels are needed.
- Tests: Confirmation's rows, given as new, get the published predictions; an unseen store; a missing routing column; `"off"`.
- It runs in a Python without the Toolbox.

## Comments

- 2026-12-30, by [D59](../decisions.md#d59---a-ranked-top-five-from-each-search): the script can be asked for any answer in the three top-five lists by its number. The weights of all are saved: give what they add to a run's folder.
