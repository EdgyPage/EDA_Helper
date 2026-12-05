# The undirected graph and calibration's two curves

Type: task
Status: open
Blocked by: 06

Blocked by 06 for `test_chart_contract.py` only.

## What to build

Two changes to `charts_findings.py`, each meeting the Chart contract and the palette.

- **The Gaussian graphical model's drawing** (D21 Q8): the Causal graph's layout code, with
  undirected edges only, each edge's width showing its partial correlation, edges under 0.02
  hidden, from 02's record. Its caption says an edge means "related once every other number
  column is adjusted for", never a direction or a cause.
- **The calibration chart with both curves** (D23 Q22, D01 Q27): before and after the repair,
  for a model whose chances were reweighted or resampled; one curve as today otherwise.

## Files

- `eda_helper/charts_findings.py`
- `tests/toolbox/test_charts_findings.py`, `tests/toolbox/test_chart_contract.py`

## Implements

D21 Q8 (the drawing); D23 Q22 and D01 Q27 (both curves).

## Done when

- Both graphs pass the contract check and the colour and `style=` test; the undirected graph
  is checked as a diagram, as the Causal graph is.
- No edge under 0.02 is drawn; a planted pair of curves shows both with a legend.
- The captions: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments
