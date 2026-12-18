# 15's leftovers outside the Report files: two refactors and the reader's stops

Type: task
Status: claimed
Blocked by: 15

## What to build

15's build and its three beginner-reader passes
([first](../reports/15-beginner-reader-first.md), [second and third](../reports/15-beginner-reader.md))
left these in files no other ticket owns. Each is the maintainer's call:

- **One horizontal-bars helper**: `method_scores_chart`, `_pareto_bar` and the copy in
  `charts_distributions.py` draw the same bar row; make one helper and call it from each.
- **One designs reader of a term**: a term's Factors and an alias line's terms are read in
  three places (`report_experiment._is_interaction`, `report_experiment._alias_line_names`,
  `steps_experiment._factors_named`), and `entry.note` holds two meanings. Make one reader
  in `designs.py` and call it from each.
- **The reader's stops in these files**: the forecast graph's title and axis
  (`charts_time.py`); the ahead line's wording (`forecasting.py`); "CI" in `effects_models.py`
  (D21: one name for an interval); `report_prepare.py`'s module docstring; the Statistics
  guide entries the readers name (`docs/guide/`, then `tools/build_guide.py`).

## Files

- eda_helper/charts_distributions.py, charts_models.py, charts_experiment.py, charts_time.py
- eda_helper/designs.py, report_experiment.py, steps_experiment.py (the term reader only)
- eda_helper/forecasting.py, effects_models.py (the words only), report_prepare.py (the
  docstring only)
- docs/guide/, eda_helper/guide.html (regenerated)
- tests for each

## Done when

- The bar row is drawn by one helper; a test reads that each chart calls it.
- A term's Factors are read in one place; the three callers' tests pass unchanged.
- No page says "CI"; each named reader stop is fixed or answered in Comments.

## Comments
