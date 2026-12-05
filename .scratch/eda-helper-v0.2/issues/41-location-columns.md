# Location columns

Type: grilling
Status: resolved
Release: 0.4
Blocked by: 27

## Question

What does the Toolbox do with latitude and longitude? Settle the Types form's location type, the features (distance between two points, distance to the nearest of a set of sites the person supplies, counts within a radius), the map-free views it can draw offline, and how they join the rote feature catalog (27).

## Answer

Resolved 2026-12-05 by grilling (round 6, `.scratch/eda-helper-v0.2/round-6.md`, Q23 to Q25): the user answered "all as you said", so every recommendation is the decision.

### Q23 - The type

Two types, latitude and longitude, paired in the Run file (not one tenth "location" type, and not
a pairing with no type). The Types form proposes latitude or longitude by name (`lat`,
`latitude`, `lon`, `lng`, `long`) and range, stored as float64. Values outside plus or minus 90
or 180 count as failed, and (0, 0) is proposed as a missing marker. The person pairs them in
`columns.locations: [{"name": "store", "lat": "store_lat", "lon": "store_lon"}]`. A paired
coordinate is never a plain number Predictor; it is read only through Q24's features.

### Q24 - The features

**On:** the haversine distance in km between each two named locations (one numpy pass).

**Proposed when a `sites.csv` (name, lat, lon) is in the Study:**
- the distance to the nearest site and which site it is, via `BallTree`, O(n log m);
- with a named radius, the count of sites within it.

**Proposed:** a grid cell of about 50 km as a category, target-encoded past 50 levels (27).

**Only when named:** location clusters, `KMeans` on the 3-D unit-sphere points, k up to 20,
fitted on Training.

**Out:**
- counting the dataset's own rows within a radius (rows x rows at a million, and it leaks later
  rows);
- geocoding, addresses, travel times, and anything else needing a network or a downloaded map.

### Q25 - The views, and staying honest about place

**Views:**
- a hexbin of longitude by latitude, longitude scaled by the cosine of the mean latitude so
  distances look right, coloured by row count or the Target's mean, with no basemap;
- a binned line of the Target against distance to the nearest site.

**Privacy:** hexagons under 10 rows are left blank, so no home or single site shows, and no raw
coordinate goes in the Data packet or the Dashboard.

**Honesty:** where Validation rows sit within 1 km of Training rows for over half of them, the
Report warns that scores may flatter the models on new places. It suggests the Split's `column`
method with the grid cell (Q24) so whole cells are held out.
