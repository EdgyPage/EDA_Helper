Beginner-reader report for ticket 18 (charts of time and place), worktree <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b418, diff against cb53926.

Scope: the diff adds only `eda_helper/charts_time.py` and `eda_helper/charts_place.py`, plus tests. No Workflow notebook or Report calls these charts yet, so there was no Report to read. Instead I drew each chart with the tests' synthetic inputs (`test_survival.grouped_table`, `history_weeks`/`forecast_after`, `places` -> `locations.hexagon_cells`, `distance_bins`) and read the title, caption, method, Source line, axis titles, legend, key and tooltips of each. I then read the Statistics guide entries they lean on: `docs/guide/kaplan-meier.md`, `hexbin.md`, `nearest-site.md` and `rolling-origin.md`. No files were changed.

## Stops

1. eda_helper/charts_place.py:87, `method = f"Hexagons coloured in {len(key)} steps of {key_title}, {spacing}"`. Drawn by rows, this prints "Hexagons coloured in 0 steps of rows in each hexagon, evenly spaced on a log scale". `key` is empty in the rows case (see `_hexagon_steps`), so the count is always 0. I expected 7, the number of shades the key shows. **Stuck**: I couldn't tell whether the chart was broken or "0 steps" meant something.

2. eda_helper/charts_place.py:157, `parts += _count_key(key_left, frame.top, _count_steps(int(cells["rows"].max())), ...`. The rows key reads "rows in each hexagon: 1, 2, 3 to 4, 5 to 7, 8 to 12, 13 to 20, 21 to 33". The caption beside it says "No hexagon of fewer than 10 rows is drawn". Five of the seven shades are for counts that can't appear, and the 8 to 12 shade is only partly possible. **Stuck**: the key and the caption contradict each other, and the darkest shade a reader actually sees is nearly the lightest.

3. eda_helper/charts_place.py:65, `left_out_because=f"a hexagon of under {HEXAGON_FLOOR_ROWS} rows"`. The Source line prints "drawn from 2,042 rows; none left out", but 3,000 rows went into `locations.hexagon_cells`. That function (locations.py:193) already drops hexagons under 10, so the chart never sees those 958 rows and can't count them. I expected "958 left out: in a hexagon of under 10 rows". **Reread, then stuck**: I only found the gap by checking the totals.

4. eda_helper/charts_place.py:146, `parts += x_axis(frame, [], x_title)`. The x axis, "lon, scaled by the cosine of the mean latitude", has no numbers, while the y axis has 51.8, 52, 52.2. I expected longitude ticks. Nothing the reader sees says why they're missing. The reason ("not in degrees and not to be read back as one") is only in the `locations.hexagon_cells` docstring. **A reread**: I also wondered why a cosine is applied at all.

5. docs/guide/hexbin.md:5, "Runs as: `charts_distributions.hexbin_chart`" and :13-15 "Over the hexagons the Toolbox draws about 2,000 of the rows as dots". The place hexbin, `charts_place.hexbin_chart`, has no guide entry of its own. Looking up "hexbin" finds a chart with dots, a log-step key and no row floor. This chart has no dots, a floor of 10 rows, a cosine-scaled axis and a Target-mean colouring in 7 even steps. **A reread**: I had to work out that these are two different charts.

6. eda_helper/charts_time.py:76, `with its band at the run's level`. Which level? I guessed the confidence level from the Run file. The caption renders it as "the 95.0% interval". **A moment**. "95.0%" next to the guide's "95%" also caught my eye.

7. eda_helper/charts_time.py:193-194 and :201, `the value each week ahead is expected near` and the legend label "forecast, expected". "Expected near" is vague: is it a mean, a median, a point forecast? And "forecast, expected" reads like a fragment. **A reread**.

8. eda_helper/charts_time.py:197-198, `its bands are empirical, from how far its forecasts from each Validation week missed`. I couldn't parse "forecasts from each Validation week" until I read docs/guide/rolling-origin.md:13-15 on origins. That guide calls them "intervals" and mentions "the model's own interval ... stands beside it". The chart says "bands" and draws only the empirical one. **Stuck for a while**: I had to read the guide and match "band" to "interval" myself.

9. eda_helper/charts_time.py:196, "On Confirmation, 11 of 13 held-out weeks fell inside the 80% band". "Confirmation" and "held-out" stopped me. I looked up CONTEXT.md, Confirmation part (line 162), which counts as a stop. **A moment**.

10. eda_helper/charts_time.py:181, `in_units_of(f"{measure} each week", measure, drawn_for)`. The y title renders as "orders each week, in orders". **A moment**: the doubled word looked like a mistake. The tests' units map orders to "orders", but a real run with a unit equal to the column name would print the same.

11. eda_helper/charts_place.py:142, `f", mean {number_text(target_mean)}"`. On the chart coloured by rows, each tooltip reads "10 rows, mean 36.95". The mean of what? The tooltip doesn't name the Target. **A moment**.

12. eda_helper/charts_place.py:110, `f"{number_text(start)} to {number_text(end)}"`. The Target-mean key reads "36.95 to 43.54", then "43.54 to 50.12". Which shade gets exactly 43.54? **A moment**.

13. eda_helper/charts_place.py:212, "Each point is the mean spend of one bin of rows, about as many in each". "About as many" as what? It means roughly equal counts per bin. The method line has the same wording at :214, "each holding about as many rows". **A reread**. The Source line ("columns: spend") also doesn't say which column or sites file the distance came from.

14. eda_helper/charts_place.py:53-58, the `hexbin_chart` docstring: "latitude up and longitude, scaled by the cosine of the mean latitude, across, at one scale both ways" and "A hexagon is as wide as the two nearest centres are apart." **A reread** of each. The first only parses once you see that "across" goes with "longitude". The second sounds like a fact about the data, but it's how the drawing sizes its hexagons.

15. eda_helper/charts_time.py:83 vs :102. The Source line and caption count "Units" ("6,000 Units followed"), but the closing sentence says "No row was left out." Are rows and Units the same here? **A moment**: I looked up Unit in CONTEXT.md (line 271), which counts as a stop.

## Sentences that claim more than their numbers show

- eda_helper/charts_time.py:193-195 (forecast caption): "the bands are where each week ahead is expected to fall 80% and 95% of the time." This is stated as fact. rolling-origin.md says it holds only "That the coming weeks behave as the Validation weeks did", and that the coverage measured on Confirmation is itself uncertain.
- eda_helper/charts_time.py:196 (caption): "On Confirmation, 11 of 13 held-out weeks fell inside the 80% band and 13 of 13 inside the 95% band." These are bare counts on 13 weeks that aren't independent of each other. rolling-origin.md:46 says a coverage like this "is itself uncertain by a few weeks either way", and the caption doesn't say so.
- eda_helper/charts_time.py:6-7 (module docstring): "the 80% and 95% bands the weeks ahead are expected to fall in". Same certainty as the caption.
- eda_helper/charts_place.py:62-65 (Source line as drawn): "drawn from 2,042 rows; none left out". This is false whenever `hexagon_cells` dropped small hexagons; 958 of 3,000 rows were dropped on the test data.
- eda_helper/charts_place.py:87 (method line as drawn): "Hexagons coloured in 0 steps". A wrong number in a sentence that is meant to describe the method.
- No causal wording in the new captions. The distance chart's caption is descriptive. nearest-site.md already says the pattern is an association. The chart shows no interval on the bin means, but no sentence claims a size or significance either.

## The three costliest stops

1. Hexbin key against the floor (charts_place.py:157). The rows key offers shades for 1 to 12 rows while the caption says nothing under 10 is drawn. The two contradict each other, and the scale is mostly wasted.
2. "0 steps" in the hexbin method line (charts_place.py:87). It's always 0 when drawn by rows, and I read it as either a bug or a term I didn't know.
3. "none left out" on the hexbin Source line (charts_place.py:65). The 958 rows dropped by `locations.hexagon_cells` are missing from the count, and I only found them by checking totals. A close fourth: the forecast's "bands" against the guide's "intervals" and "forecasts from each Validation week" (charts_time.py:197-198), which needed rolling-origin.md to decode.
