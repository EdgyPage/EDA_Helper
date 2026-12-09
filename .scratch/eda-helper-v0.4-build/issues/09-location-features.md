# Location features

Type: task
Status: open
Blocked by: 02

## What to build

D41 Q23 to Q25's methods, in `locations.py`, and the Types form's proposal:

- the Types form proposes latitude or longitude by name and range; values past 90 or 180
  fail; (0, 0) proposed as a missing marker (`column_types.py`);
- the haversine distance between two named locations, one numpy pass;
- with a `sites.csv` in the Study: the nearest site and its distance by `BallTree`, O(n log m),
  and with a radius the count of sites within it;
- a 50 km grid cell as a category; location clusters by `KMeans` on unit-sphere points, k up
  to 20, fitted on Training, when named;
- the honesty check: where over half of Validation's rows sit within 1 km of a Training row,
  the warning and its suggestion (the Split's `column` method with the grid cell);
- the inputs of the two views for 18: hexbin cells with fewer than 10 rows left blank, and a
  binned Target against distance; no raw coordinate leaves the module.

## Files

- eda_helper/locations.py
- eda_helper/column_types.py
- eda_helper/paths.py (the sites file)
- tests/toolbox/test_locations.py (new), tests/toolbox/test_column_types.py
- docs/guide/: haversine-distance, nearest-site (new)

## Implements

D41 Q23 to Q25.

## Done when

- Distances match known city pairs; the nearest-site search matches brute force.
- The 1 km check warns on a random Split of clustered points and not on a cell-held-out one.
- Scaling along rows (250,000 to 500,000) and along its count, each at most 2.5 times as long; memory flat as the count doubles.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

