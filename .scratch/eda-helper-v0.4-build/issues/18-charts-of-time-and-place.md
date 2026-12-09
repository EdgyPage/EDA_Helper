# Charts of time and place

Type: task
Status: resolved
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


- Tests phase: `tests/toolbox/test_charts_time.py` and `tests/toolbox/test_charts_place.py` pin the seam `charts_time.kaplan_meier_chart(durations, curves, column, artifact_id, *, group_column=None, horizons=survival.HORIZON_DAYS, drawn_for)`, `charts_time.forecast_chart(history, forecast, artifact_id, *, drawn_for)`, `charts_place.hexbin_chart(cells, latitude, longitude, artifact_id, *, target=None, drawn_for)` (cells as `locations.hexagon_cells` gives; drops any under `HEXAGON_FLOOR_ROWS`; hexagons are `<polygon class="hexagon">` at one scale both ways, a `colour-key`) and `charts_place.target_by_distance_chart(bins, target, artifact_id, *, drawn_for)` (bins as `locations.target_by_distance`); SVG classes `curve`, `band`, `horizon`, `history`, `forecast`, `band-80`, `band-95`, `binned-line`; each chart held to the contract and palette; all 50 fail on the missing functions.
- Implement phase: wrote `charts_time.kaplan_meier_chart` and `forecast_chart`, and `charts_place.hexbin_chart` and `target_by_distance_chart`, to the seam the tests pin. Choices the ticket left open: each Kaplan-Meier group has its own series colour and its own dash, and its band is a faint fill of the same colour; the x axis runs to the farthest horizon even when no one was followed that long; the forecast's bands are the empirical ones (the columns `coverage` counts), and its axis is labelled with 5 week dates; the hexbin works out the hexagon's width from the two nearest centres (or `locations.SMALLEST_HEXAGON` for one hexagon), because the cells don't carry it; the x axis is labelled with no numbers, because scaled longitude isn't in degrees; a Target's mean is coloured in 7 even steps; rows in hexagons under 10 that are handed in are counted as left out in the Source line. Also split one line in `tests/toolbox/test_charts_time.py` that was over ruff's line length.
- Review fixes (fixed): Unit capitalised where it is the glossary's Unit (`EVERY_UNIT`, the Source line's noun, the caption); a test holds that `KAPLAN_MEIER_CSS` styles every group up to `survival.KAPLAN_MEIER_LEVELS`; the two Kaplan-Meier loops are one; `_step_points` goes through `_points`; the hexbin's single-step shade and the Target-mean key's shades come from `_spread_steps`, as the count key's do; `plot_width`/`plot_height` name the data extents; the hexbin's method string is an f-string with no `+`. Test added in `tests/toolbox/test_charts_time.py`.
- Review fixes (declined): the private `_count_key`, `_count_steps`, `_spread_steps`, `_ticks_of` imports stay, since a public name and table rows mean editing `charts_distributions.py` and `docs/agents/standards.md`, outside Files (`charts_winner.py` imports them the same way); left to the maintainer.
- Review fixes (declined): `history` stays: the ticket and `forecasting.py` use it for a series' past weeks, not Lineage's sense, the tests pin the `history` class, and what the reader sees says "weeks so far".
- Review fixes (declined): `_hexagon_width` stays here, since moving it into `locations.py` is outside Files; the swatch loop for the Target's mean stays beside `_count_key`, whose count-range wording doesn't fit even steps of a mean; the `artifact_id, title, source, axis_titles` group follows `charts_distributions`'s `_*_svg` helpers, so a record for it belongs to every chart module, not to this ticket; `horizons` stays, since the tests pin naming horizons.
- The ticket's Status line is left for the finish phase.
- Wording phase: the beginner reader's report is [reports/18-beginner-reader.md](../reports/18-beginner-reader.md) (its worktree path written as `<user folder>`). Fixed: the hexbin's method line counts the rows key's steps (was 0); the caption says why the longitude axis has no numbers; a tooltip names the Target whose mean it gives, and gives none on the chart by rows; the Target-mean key reads "a to under b" but its last step; "about the same number of rows" in the distance chart; the `hexbin_chart` docstring split into plain sentences; "the run's confidence level"; the forecast is "its single best value for each week ahead", its legend "forecast", its bands "its 80% and 95% intervals", its method "how far it missed when it forecast forward from each Validation week in turn", and the Confirmation weeks "held back from the fit to check it". Left for the user: the rows key's shades under the 10-row floor (stop 2), the Source line's uncounted rows `hexagon_cells` drops (3), a guide entry for the place hexbin (5), "95.0%" (6), the doubled unit (10), the distance column in the distance chart's Source line (13), "No row was left out" beside Units (15), and the forecast caption's unqualified band and coverage claims.
