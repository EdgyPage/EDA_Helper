# The Graph menu

Type: task
Status: open
Blocked by: 10, 26, 29

## What to build

D13 and D01 Q11:

- **The menu** in `rules.json` (so the Dashboard reads it, ticket 40): each kind and the column
  types it takes: histogram (one number), box (category by number), bar (a category's level
  counts), weekly line (date by number), binned scatter or hexbin (number by number; never raw
  points at size), a heatmap for two categories, Q-Q, calibration and the effects dot plot
  (from their run tables); an optional group of up to 8 levels, beyond that the top 7 plus
  "other"; and the Graph request id rule's data (D15 Q13, D16 Q6 and Comments), which ticket 36
  reads and the Dashboard computes from.
- **`graph_menu.py`**: the fit check, refusing a kind that doesn't fit, naming the kinds that
  do (reading R5); each kind drawn by the chart functions, from columns or from a run table; the
  kinds not drawn today (the weekly line and the two-category heatmap, as the Comments find)
  added to the chart modules.
- **The chart contract** (D04 Q4): ticket 10's test extended to build every kind of the menu.
- **The guide page** (D18 Q10): a generated "Graph menu" page, built by `tools/build_guide.py`
  from the menu, held to it by the sources test; guide entries for any new kind.

## Files

- `eda_helper/graph_menu.py`, `eda_helper/rules.json` (its menu section),
  `eda_helper/charts_distributions.py`, `eda_helper/charts_findings.py`
- `tools/build_guide.py`, `tests/repo/test_build_guide.py`, `eda_helper/guide.html`
  (regenerated)
- `docs/guide/` (new entries for new kinds)
- `tests/toolbox/test_graph_menu.py` (new), `test_chart_contract.py`,
  `test_charts_distributions.py`, `test_charts_findings.py`

## Implements

D13; D01 Q11; D04 Q4 (every kind of the Graph menu); D18 Q10 (the guide page); D16 Q6 (the
id rule as shared data).

## Done when

- Every kind draws from synthetic columns or a run table and passes the chart contract.
- A misfit is refused naming the kinds that fit; a group of 12 levels draws the top 7 plus
  "other".
- Scaling: each kind drawn from columns doubling the rows (250,000 to 500,000) at most 2.5
  times as long.
- The guide page and refusal: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments
