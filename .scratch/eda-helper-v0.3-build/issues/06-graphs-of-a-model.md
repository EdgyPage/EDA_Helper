# Graphs of a model

Type: task
Status: open
Blocked by: 01, 02

## What to build

Four fixed graphs in `charts_models.py`, each drawn from 02's record, meeting the Chart
contract (a title, axis titles with units, a legend at two series, a Source line under the
graph and in its `<desc>`) and the palette (no new colour, no `style=`).

- **The model curve** (D32 Q14): the model's average prediction over 20 points from the
  Predictor's 5th to 95th percentile, with 50 faint ICE lines behind it. Its caption says it
  shows the model, not the world, and that Predictors which move together make the curve less
  trustworthy.
- **The learning curve** (D32 Q15): the Validation score at each Training size, with its
  interval.
- **The cost curve** (D34 Q22): expected cost per row against the threshold, the chosen
  threshold and 0.5 marked, the interval as a band.
- **The search's path** (D25 Q7): the best Validation score so far against the fits spent.
- Each joins `test_chart_contract.py`'s fixed graphs.

## Files

- `eda_helper/charts_models.py`
- `tests/toolbox/test_charts_models.py` (new), `tests/toolbox/test_chart_contract.py`

## Implements

D32 Q14, Q15; D34 Q22; D25 Q7; D01 Q15 (a Source line on every graph).

## Done when

- Each graph passes the contract check, and the colour and `style=` test.
- The model curve's time is flat in the rows (it draws a fixed 2,000-row sample's lines).
- The captions are what a user reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments
