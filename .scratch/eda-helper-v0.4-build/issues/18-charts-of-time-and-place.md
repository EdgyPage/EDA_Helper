# Charts of time and place

Type: task
Status: open
Blocked by: 07, 09, 10 (widened by the user, 2026-12-08)

## What to build

The fixed charts of D39, D38 and D41:

- `charts_time.py`: Kaplan-Meier curves by group with their bands and horizons marked; the
  forecast's history, forecast and 80% and 95% bands, and the coverage on Confirmation;
- `charts_place.py`: the hexbin of longitude by latitude (longitude scaled by the cosine of the
  mean latitude, no basemap, blank under 10 rows), coloured by row count or the Target's mean;
  the binned Target against distance to the nearest site.

## Files

- eda_helper/charts_time.py
- eda_helper/charts_place.py
- tests/toolbox/test_charts_time.py, tests/toolbox/test_charts_place.py (new)
- (the contract test finds this module by itself: 02)

## Implements

D38 Q16; D39 Q19; D41 Q25.

## Done when

- Each chart passes the chart contract; no hexagon under 10 rows is drawn.
- The Definition of done; nothing that ships names a planning record.

## Comments

