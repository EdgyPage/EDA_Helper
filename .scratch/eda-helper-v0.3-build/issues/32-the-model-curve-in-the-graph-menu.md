# The model curve in the Graph menu

Type: task
Status: open
Blocked by: 06, 14, 18, G18

Blocked by 18 for `rules.json`.

## What to build

D32 Q14: "model curve" (model by Predictor) joins the Graph menu, so a person can ask for any
model curve beyond the five drawn by default.

- **The menu row** in `rules.json`'s menu section and `graph_menu.py`: the kind, what it takes,
  its sketch, its guide entry (14's).
- **A request** in G18's form, drawn by `go()` with no step rerun, from the run's saved model
  (v02b-42's loader, called by the runner), with 14's curve data and 06's graph.
- A request whose model or Predictor doesn't fit is refused, naming the kinds that fit (D13,
  reading R8).
- The Dashboard's graph panel offers it as G18 settles.

## Files

- `eda_helper/graph_menu.py`, `eda_helper/run.py` (loading the model for a model curve
  request)
- `eda_helper/rules.json` (its menu section), `eda_helper/dashboard.html` (regenerated)
- `tests/toolbox/test_graph_menu.py`, `tests/toolbox/test_run.py`

## Implements

D32 Q14; G18.

## Done when

- A model curve request draws the same curve the models step draws for that model and
  Predictor.
- A misfit request is refused with the kinds that fit.
- The Dashboard's page is what `dashboard.py` builds, and the parity tests pass.
- The menu's new row and the refusal: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

If G18's answer has the Dashboard's panel list the run's models, `eda_helper/dashboard.py` joins
this ticket's Files; 03 is its only other owner, so nothing else moves.
