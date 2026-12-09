Beginner-reader report, ticket 09 (location features). Worktree: <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b409, diff against 8eee406.

What I read: the new docstrings in eda_helper/locations.py, the COORDINATE_TYPES comment and TYPE_WORDS in eda_helper/column_types.py, paths.SITES_FILE, the three refusals and one warning in locations.py, and the two new guide entries, docs/guide/haversine-distance.md and docs/guide/nearest-site.md. No Workflow wires locations yet (ticket 18 will), so there is no Report sentence to read and no notebook to run for this change.

Note to caller: the relayed user request asks for an explanation of the slowdown fix (interaction-effects fits running past the first model). This step is about ticket 09 and does not answer that question.

## Stops

1. docs/guide/nearest-site.md:18-21, "When the Study holds a `sites.csv` file ... and the run names a location, explore adds each row's nearest site and its distance. With a radius named in the Run file, it adds the count of sites within it."
   - Expected: a Run-file key I could look up. eda_helper/run_file.py's docstring lists `features` (date_pairs, holidays, lags) but has no location or radius key, and explore does not call locations.py yet.
   - The haversine-distance.md:19-22 entry says the same ("the Run file names them as a location").
   - Also unclear: where `sites.csv` goes. The code reads it from the Study's top folder (`Path(study_folder) / paths.SITES_FILE`), but holidays live in `holidays/`, so I guessed.
   - Held me: stuck. I could not find how to turn the feature on.

2. column_types.py TYPE_WORDS, "latitudes (latitude: numbers from -90 to 90)", together with cache.py:639-642.
   - The Types form will now propose `latitude` or `longitude` for a column such as `store_lat`.
   - If I accept that Proposal, `cache._check_column_types` refuses it: "'store_lat' has the type 'latitude', which isn't one of ... Change its type Decision". The Toolbox proposes a type that its own cache then refuses.
   - The ticket's Comments call this a handoff to 03's successor, but this change ships the Proposal now.
   - Held me: stuck. I could not get past it.

3. locations.py place_overlap warning, "give the Split the column method with the grid cell column, so each cell sits in one part."
   - Expected: a column named in my data. The grid cell is not a column of the Clean dataset; only `grid_cells()` makes one, and no Run-file key adds it.
   - I found the Split's "column" method in split.py:25 ("your own partition of one column's values"), but I still don't know what to type.
   - Held me: stuck.

4. column_types.py COORDINATE_TYPES comment, "a value of 0 is proposed as a missing marker, as a place written (0, 0) is a place not known."
   - The comment says the pair (0, 0), but the code checks each column alone: any latitude of exactly 0, or any longitude of exactly 0, becomes the marker "0".
   - Real places on the equator or on the Greenwich meridian (for example London data rounded to 0.0) would be read as missing.
   - The TYPE_WORDS line "numbers from -90 to 90" does not say that 0 is left out.
   - Held me: a reread.

5. docs/guide/*.md header "Source checked: no".
   - I had to guess what it means: the citations are not yet checked against the source? Is that a warning to me as a reader?
   - CONTEXT.md does not define it. 200 other guide files say "yes", so this "no" stands out.
   - Held me: a moment.

6. docs/guide/haversine-distance.md:3, "Level: Black Belt".
   - Expected Green Belt, because a distance in km needs nothing past Green Belt to read. Only the formula in "Going further" is past that level.
   - Held me: a moment.

7. column_types.py COORDINATE_TYPES name pattern "long".
   - A column such as `stay_long` or `is_long` would match the longitude pattern. I had to check that the 99%-in-range gate is what protects it.
   - Held me: a moment.

8. locations.py grid_cells docstring, 'a category named "<band>:<column>" ... columns GRID_CELL_KM wide at the band's edge nearest the equator.'
   - "column" here means a slice of longitude, not a DataFrame column. In a Toolbox where "column" always means a data column, that clashes, and it clashes again with "the grid cell column" in the warning.
   - Held me: a reread.

9. locations.py hexagon_cells docstring, "x, the scaled longitude".
   - I had to work out that x is longitude times cos(mean latitude), so it is not in degrees and cannot be read back as a longitude.
   - Held me: a reread.

10. locations.py fit_location_clusters, "k clusters of places (at most MOST_CLUSTERS)".
    - The code also caps k at the number of distinct places, silently. If I ask for 15 clusters, I get fewer and am not told.
    - Held me: a moment.

11. docs/guide/haversine-distance.md "Going further", "`h = sin²((a2 - a1) / 2) + ...`. The formula stays accurate...".
    - The formula and the next sentence run together on one long source line, so I lost my place.
    - Held me: a moment.

## Sentences that claim more than their numbers show

- locations.py place_overlap warning: "so Validation's score is mostly of places the model has already seen and says little about new places." Being within 1 km of a Training row is not the same place, and the share alone does not measure how much the score would change on new places. "Says little" is a certainty the check does not give.
- docs/guide/nearest-site.md "Going further": "The answer is the same as checking every site." This holds for an exact ball-tree query, but ties at equal distance may pick a different site name. The sentence is worded as an absolute.
- docs/guide/haversine-distance.md: "The Toolbox doesn't correct for it, as a distance used as a Predictor or to find the nearest site needs no more." This asserts the 0.5% error never matters to the nearest-site choice. Two sites within 0.5% of the same distance could swap.
- docs/guide/nearest-site.md effect-size example: "orders a week fall from 410 within 2 km of a warehouse to 260 beyond 40 km". This is fine on its own because the next section says it is an association. But "fall" reads as change with distance, not as a difference between bins.

## The three costliest stops

1. Stop 2: the latitude/longitude Proposal is refused by cache.py once accepted, a dead end inside the Toolbox.
2. Stop 1: the guide entries say a Run file names a location and a radius, but no such key exists or is documented, and explore does not run the feature.
3. Stop 3: the 1 km warning tells me to split on "the grid cell column", a column my data does not have and no setting creates.
