# 44: Look at the models themselves

Type: task
Status: open
Blocked by: 10, 15, 18, 43

[D54](../decisions.md#d54---the-search-and-its-models-can-be-seen).

## What to build

Every model in the final sets can be read and seen, in the Report and from its Replay script alike.

**For a set:** its Segments as a tree or a list of rules, and under each its model. One table lists each Segment's rule, rows, model number, kind and score. All three sets are shown (D52).

**For a readable model:**

- **Written out:** its equation with its fitted numbers, in the columns' own units. A transform, ratio, flag or break is written as a person would work it out, such as "above 92% dock use, add 0.8 for each point more". A shallow tree is written as its questions.
- **Drawn:** the line, curve or breaks of each Predictor against the Target, over the rows it was fitted on, with the takeoff point and the range it was read over. A shallow tree is drawn as a tree.
- What the chosen numbers mean for one row: the parts added up to its prediction. A made-up row is used, so that no real row is shown.

**For a black-box model** the page says plainly that no equation a person could read exists. It shows what can be seen: each Predictor's curve through the model, how much each matters, and for boosting or a forest any one of its trees, picked by number and drawn.
None of these is called the model itself. The readable set's model for the same rows is linked beside it.

**In the Replay script:**

- The script for a set reads as the set does: each Segment's rule as a plain condition, and under it the steps that make its model. Someone who doesn't know the Toolbox can say from the script alone which rows go where.
- When it has made the models again, it prints each one written out, and writes one offline page beside its result that draws them as the Report does. It sets the fitted numbers beside those published, so that a reader sees the same model and not only the same score.
- Drawing needs no new library, and the script still runs in a Python without the Toolbox.

**Today:** a Model card gives one model's formula with its coefficients, or its tree's rules or importances. Nothing shows a set. A Replay script makes a model again and compares its scores, and never shows the model.

## Files

`report_explore_cards.py`, `report_explore_curves.py`, `report_explore_models.py`, `charts_models.py`, `model_cards.py`, `replay_script.py`, `replay_functions.py`, `replay_recipe.py`, tests, the guide, `CHANGES.md`.

## Done when

- **The user has marked up a prototype first,** with one readable, one black-box and one mixed set.
- A prediction worked out by hand from the written equation matches the model's, to the rounding shown, for each kind of term and for each readable kind of model.
- The Report and the script write the same equation and draw the same curve, from the same functions.
- Tests: a chain of transforms, a ratio, three breaks, a categorical Predictor, a yes/no Target on its own scale and as a chance, one Segment and 20, a forest's last tree, and a model on principal components.
- A test fails when a new kind of term or model has no way to be written and drawn.
- The beginner reader works out one prediction by hand from the page, and says from the script which model serves a given row.

## Comments

- 2026-12-30, by [D59](../decisions.md#d59---a-ranked-top-five-from-each-search): "every final model" is every answer in the three top-five lists, up to 15, and not the three winners alone.
