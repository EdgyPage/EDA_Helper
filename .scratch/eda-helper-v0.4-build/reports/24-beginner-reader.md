Beginner-reader report for ticket 24 (location in prepare and explore). Worktree: its worktree, diff against 5ac89e7.

I could not see a real Report. The Locations part is not wired in: `report_explore.py` has no `"locations"` key, as the ticket's Comments say, and the end-to-end run refuses. So every Report sentence below is read from the caption and warning code that writes it, not from a rendered page.

## Stops

1. `docs/guide/grid-cell.md:11`: "gives each row the name of the cell its place falls in, such as `947:2813`". I expected a name I could make sense of. The entry never says what the two numbers are; `locations.grid_cells`' docstring calls it "<band>:<slice>". When I checked the example, it turned out to be one no place can have. Bands are 50 km tall from the equator, so about 200 is the most there can be. Running `grid_cells` gives London 114:250, New York 90:179 and Sydney -76:612. So 947 cannot be a band. Stuck. Line 33 repeats the same example ("rows in cell 947:2813 wait 0.6 days longer").

2. `eda_helper/locations.py:180-184`, the Report warning: "give the Split the column method with the grid cell column, so each cell sits in one part." The same advice is in `grid-cell.md:39-40`. I expected something I could act on. But the Split is decided in prepare, on Clean dataset columns. The grid cell column is only made in explore, and only once a Decision accepts its Proposal. The column method also needs a `partition_map` listing every value (`run_file.py:67`), which means listing cell names I have never seen. I could not work out how to follow the advice. Stuck.

3. `docs/guide/hexbin.md:18-19`: "No Report draws it yet; this entry explains it for when a Report shows one." The Locations part now links this entry (`LOCATION_ENTRIES`), so this is no longer true. The entry also describes a different chart: `charts_distributions.hexbin_chart`, with "about 2,000 of the rows as dots" and shades by count. The Locations hexbin is `charts_place.hexbin_chart`: no dots, at least 10 rows per hexagon, and it can be coloured by the Target's mean. From the guide I could not tell which description applies to the chart I would see. Reread, then stuck.

4. `docs/guide/nearest-site.md:19-22` (unchanged): "explore adds each row's nearest site and its distance". The new catalog makes it `default="proposed"`, and the code proposes it with a table. So does it get added or proposed? I compared it with `features.py` to settle it. Reread.

5. `eda_helper/dashboard.py:286-288` (unchanged, but the feature now ships): `{"radius_km": 5 ...}` "counts, for each row, the rows within 5 km of its location". The code and `nearest-site.md` count sites within the radius, not rows. These two contradict each other. Reread.

6. `docs/guide/haversine-distance.md:18-21` (unchanged): it says explore measures "each row's distance to its nearest site, and whether Validation's rows sit within 1 km". It does not mention the distance between two locations, which the catalog now turns on by default (`DISTANCE_BETWEEN`, `default="on"`, guide_entry `haversine-distance`). I expected the entry to describe the feature that links to it. A moment.

7. `docs/guide/location-clusters.md:17-18`: "the Run file's `location_clusters` setting, among the columns' settings". I had to guess where this goes. The code reads `columns.features.location_clusters`, and the Dashboard hint shows it under features. A reread. Line 23 also says "cutting the count you name to fit without a warning". That stopped me a moment: why silent?

8. `docs/guide/grid-cell.md:25-27`: "each band cut into slices of longitude 50 km wide at the band's edge nearest the equator, so a cell is a little narrower on its far edge". I had to picture the geometry. Reread.

9. `docs/guide/grid-cell.md:45-46`: "the Toolbox offers the clusters by name in the Run file". "By name" is unclear: offered under its name, or only when I name it? Elsewhere "named" is a catalog default. A moment.

10. `eda_helper/cache.py:550-551`, the `measure_values` docstring: "for a coordinate 0 or past its limit, is missing". I expected 0 to be a real latitude (the equator) or longitude (Greenwich). Why it counts as missing is not said anywhere a user reads. Reread.

11. `eda_helper/steps_explore_features.py:2290-2297`, the hexagons table caption: "each hexagon's centre (x, the longitude scaled by the cosine of the mean latitude, and y, the latitude), its rows and its mean {target}". Two stops here:
    - The x axis is not in degrees, and nothing says why it is scaled.
    - The caption promises a mean even for a Target of many classes, where `target_means_of` is None and the mean is empty.
    Reread.

12. Same file, the target-by-distance caption: "in 10 bins of their {location}'s distance to the nearest site, each holding about as many rows". "About as many rows" as what? I took it to mean as many as each other (equal-count bins). A moment.

13. Same file, the `test:places` title and caption. The title is "{location}'s place in the rows", which I could not parse. The caption opens with "{location}, read from {lat} and {lon} only through its features." That is a design note, not a finding about my data. A moment each.

14. `eda_helper/steps_explore_features.py`, module docstring: "Each location also gets the inputs of its two views (`test:places`)". `test:places` is the Validation check; the view inputs are the two `table:` ids. The same docstring cites `locations.HEXAGON_FLOOR_ROWS` where I would want the number 10. Reread.

15. `eda_helper/features.py` catalog: the defaults "on", "proposed" and "named" on the five location entries. I needed `CONTEXT.md` to learn that "named" means only when the Run file names it. One `CONTEXT.md` stop. A moment.

## Sentences that claim more than their numbers show

- `locations.py:180-183` (Report warning): "so Validation's score is mostly of places the model has already seen and says little about new places". Over half of rows being within 1 km of some Training row shows nearness, not that the score "says little". No size of the effect on the score is given.
- `grid-cell.md:33`: "rows in cell 947:2813 wait 0.6 days longer than the baseline cell". A coefficient read as a difference, with no interval, and the cell name is impossible.
- `location-clusters.md:31-32`: "rows in cluster 3 wait 0.4 days longer than those in cluster 0". No interval.
- `nearest-site.md:34-35` (unchanged, now linked from the Report): "mean orders a week are 410 within 2 km of a warehouse and 260 beyond 40 km". Two means with no interval or row counts. The entry's own "What it can't tell you" section does go on to say it is an association.

## Three costliest stops

1. The warning's advice to split by the grid cell column (stop 2). I could not see how to act on it, because the column does not exist when the Split is made.
2. The grid cell example `947:2813` (stop 1). The meaning of the name is unexplained and the example is impossible: the most bands is about 200.
3. The hexbin guide entry (stop 3). It says no Report draws a hexbin and describes a different chart from the one the Locations part draws and links to it.

Related drift in unchanged files: `nearest-site.md` says the nearest site is added (it is proposed), `dashboard.py:286` counts rows rather than sites within the radius, and `haversine-distance.md` leaves out the distance between locations.
