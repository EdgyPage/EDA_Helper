# Location features

Type: task
Status: resolved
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


- Tests phase: `tests/toolbox/test_locations.py` (new) pins `locations.py`'s public seam as `haversine_km(lat1, lon1, lat2, lon2)`, `read_sites(study_folder)` with `paths.SITES_FILE`, `nearest_sites(lat, lon, sites, radius_km=None)` (`.site`, `.distance_km`, `.within_radius`), `grid_cells(lat, lon)`, `fit_location_clusters(lat, lon, k, seed=)` with `.assign(lat, lon)`, `place_overlap(train_lat, train_lon, valid_lat, valid_lon)` (`.near_share`, `.warning`), `hexagon_cells(lat, lon, target=None)` and `target_by_distance(distance_km, target)` (DataFrames), plus scaling along rows and sites and flat memory as sites double (slow, scaling); `tests/toolbox/test_column_types.py` adds latitude/longitude proposals by name and range, values past 90/180 failed, and (0, 0) as the "0" missing marker, through `column_profiles` and the Proposals.
- Implement phase: `locations.py` written (haversine in one numpy pass; `read_sites` by `csv.DictReader`, as `pd.read_csv` is the offline policy's reviewed site in `read.py` only, refusing a missing column or a lat/lon out of range; `BallTree` haversine for the nearest site, radius count and the 1 km check; `KMeans` with `n_init=4` on unit-sphere points, capped at 20 and at the distinct places; hexagons 40 across the wider side on two offset lattices; the Target in 10 equal-count distance bins), `paths.SITES_FILE`, and `column_types.py`'s `COORDINATE_TYPES` (name pattern and limit), proposed before the other number types where the name matches and 99% read in range. Choices left open: a grid cell is named `"<band>:<column>"`, columns 50 km wide at the band's equator-side edge; (0, 0) is read per column, so a coordinate value of 0 is the missing marker (a real equator or prime-meridian place reads as missing too). Not done, outside Files: `cache.py` doesn't store a `latitude`/`longitude` type yet (`_check_column_types` refuses it), so accepting the proposal needs 03 or its successor to add both types to the cache's numeric types. Guide entries `haversine-distance` and `nearest-site` written.
- Review fixes (Standards): fixed 1 (`reader.fieldnames` default by an `if`), 2 (`read_sites` takes each limit from `column_types.COORDINATE_TYPES`), 3 (one `_nearest_km` for both ball-tree queries; `_floats`, `_radians_of` for the repeated conversions), 4 (both conditional expressions are `if`s), 5 (`half` is `half_chord_squared`; the hexagon DataFrame is `placed`), 6 (`read_sites`'s docstring says a sites file is a handful of places, read line by line), and `_radians` renamed `_places_in_radians`.
- Review fixes (Standards 7, Spec a): declined here: `cache.py` is outside Files, so storing `latitude`/`longitude` stays a handoff to the ticket that owns `cache.py` (03's successor), left to the maintainer to record there.
- Review fixes (Standards smells): declined `kind: str` through `_markers_of`, the spread `COORDINATE_TYPES` checks and `_coordinate_candidate`'s envy: each check sits where its type reads, as the other number types' do, and a type object for one string would add a layer for no caller.
- Review fixes (Spec a): the beginner-reader report and the code-review answers are the finish phase's; `fit_location_clusters` is the seam the steps call "when named", and the naming lives with the step that wires it (18's views).
- Review fixes (Spec c): fixed the header-only sites file, now a plain refusal before `BallTree`. Kept (0, 0) read per column (a 0 coordinate is the missing marker, so a real equator or prime-meridian place reads as missing): a decision for the user, since a pair check needs both columns' profile at once.
- Review fixes (Spec b): kept the sites refusals, the broad `lat`/`long` name match (gated by 99% in range) and `n_init=4`; all disclosed above.
- Wording: the [beginner reader report](../reports/09-beginner-reader.md) (its worktree path written as `<user folder>`). Fixed: stops 4 (the `COORDINATE_TYPES` comment says each column is read alone, so a 0 in either is the marker and an equator or prime-meridian place reads as missing; `TYPE_WORDS` adds "a 0 read as missing"), 7 (the comment says the 99% gate keeps a name such as `is_long` out), 8 (`grid_cells` names its cells `"<band>:<slice>"`, slices of longitude, in the docstring only), 9 (`hexagon_cells`' x is the scaled longitude, not in degrees), 10 (`fit_location_clusters` says k is cut to the distinct places with no warning), 11 (the formula stands on its own line), stop 1's sites file location (the Study's top folder) and the effect-size example's "fall" (now the two bins' means). Left for the user: stops 1 (the Run-file location and radius keys, which explore wiring in ticket 18 adds), 2 (the `latitude`/`longitude` Proposal `cache.py` refuses), 3 (the warning's "grid cell column", which no setting adds), 5 ("Source checked: no"), 6 (Black Belt or Green Belt for haversine), and the four claims: "says little about new places", "the same as checking every site" at ties, "needs no more" against the 0.5% error, and the binned example's reading.
