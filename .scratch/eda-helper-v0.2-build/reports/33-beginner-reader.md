# Beginner reader: ticket 33, the Graph menu

Beginner read of ticket 33 (the Graph menu), worktree <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b33, diff against 842d222.

Scope: no Workflow calls `graph_menu` yet (ticket 36 will wire it in), so no Workflow notebook or Report shows a Graph request yet. To see the Report text a user would get, I called `graph_menu.graph_chart` on the synthetic columns and run tables from `tests/toolbox/test_graph_menu.py`. The script was in my scratchpad and ran with `-B`; I wrote nothing to the repo. I read the changed docstrings in graph_menu.py, charts_distributions.py and charts_findings.py, the rules.json `graph_menu` sentences, the generated "Graph menu" page in guide.html, and the two new guide entries.

## Stops

1. eda_helper/graph_menu.py:6, "`request_id`: the prefix, the order of a request's parts, the word before each". In records.py, `GraphRequest.parts` already means the Split's parts (training/validation), and `request_id.order` ends in "part". So I read "a request's parts" as Split parts, then had to work out that it means the pieces of the id. Reread.

2. eda_helper/graph_menu.py:11 (also :71 and :213), "past that the levels with the most rows, one fewer, and the rest together as "Other"". I didn't know what "one fewer" attaches to. Only the guide page's "top 7" made it clear. Reread.

3. eda_helper/graph_menu.py:104, "drawn with its Artifact id: from `data`, the columns it names, by name, as the Clean dataset opens them, or, where it names a `table`, that Data packet table." Six commas in a row. The type `dict[str, pd.Series] | pd.DataFrame` doesn't say which form a table request needs. The docstring also never says whether the caller must cut `data` to `request.parts` first: graph_chart never reads `parts`. Reread.

4. guide.html Graph menu page (tools/build_guide.py:112), "a kind drawn from a run table draws the Data packet table its <code>table</code> names, whose id starts as shown", with the cell "the run table `table:calibration-…`". I couldn't find what fills the "…". Only a test docstring gives `table:calibration-<target>-<model>`. The page also doesn't say whether a table kind takes `y`/`x`. The page's table shows none, but records.py:348 says a table request's "`y` and `x` [are] then that table's columns". Running it, both work: with or without y/x the graph is the same, but the Artifact id changes. Stuck.

5. eda_helper/records.py:348 and eda_helper/rules.json:427, "such as \"table:model-scores\"". This example table is one no menu kind draws. Following the example gives "A calibration graph doesn't draw from table:model-scores. No kind of the Graph menu draws these." Reread, then a lookup.

6. The Artifact id printed for a calibration request: "graph:calibration-calibration-late-ols-actual_share-by-predicted_share". I thought "calibration-calibration" was a bug. The id also carries y/x that the drawing never uses. Reread.

7. rules.json:4379 refusal as printed: "A effects graph doesn't draw from table:calibration-late-ols." The template "A {kind} graph" gives "A effects"; `takes_no_group` and `misfit` share the same "A {kind}" start. I stopped to check whether "effects" was a different word. Moment.

8. rules.json:4381, "No kind of the Graph menu draws these." Printed for y=order_date with no x. I didn't know what "these" means. The refusal doesn't hint that a weekly_line takes the date as `x` with a number as `y`. Moment.

9. rules.json:4382 with graph_menu.py:112: "sitex isn't among the columns read, which are: minutes, ...". At first I read "columns read" as the verb. Moment.

10. rules.json:4383, "A box graph takes no group, so leave out group: channel." The YAML-style "group: channel" in the middle of a sentence. Moment.

11. charts_findings.py:1225-1228, weekly_line_chart: "on a straight-line map of the days" and "at most `PERIOD_SHADES` levels". I didn't know what a "straight-line map" is. A constant named for Periods sets the group cap, so I went looking for a link to Periods. It is really 8 = MOST_GROUP_LEVELS. Reread.

12. charts_distributions.py:1228 (docstring) and :1255 (the Report's Method text), "shaded by its rows in steps even on a log scale" / "Shaded in steps even on a log scale". I parsed "even" as "even so" before reading it as "evenly spaced". Reread.

13. Heatmap caption printed for region by region (charts_distributions.py:1254): "The 10 levels with the most rows are drawn, and the rest are counted together as Other (2 levels). The 10 levels with the most rows are drawn, and the rest are counted together as Other (2 levels)." The sentence names neither category. When both axes are capped it prints twice, word for word; with one capped I had to guess which axis. The guide (two-category-heatmap.md:25-26) promises "the caption says so where it happens". Stuck for a while.

14. Weekly line printout for a 12-level group. The legend shows "Other (5 levels)", but neither the caption nor the Method mentions the cap to 7 plus Other. I had to work out where "Other" came from. Moment.

15. docs/guide/weekly-line.md:9-13, "takes the mean of the measure over each week's rows ... Read it as a run chart of weekly means", and :41, "Mean delivery time at the north site rose from 31 minutes". The guide's own Idea "Why a skewed measure is summed up by its median, not its mean" uses delivery time as its skewed example. Here, delivery time is summed up by its mean, and the entry never says why. Stuck.

16. Calibration printout. The title "Share of yes by chance of a yes" names no Target or model. The Source line says "data: clean-orders-3; columns: actual_share, predicted_share; drawn from 3,000 rows", but those are run-table columns, not Clean dataset columns, and the 3,000 is the sum of the bins. Effects is the same: "data: clean-orders-3; columns: minutes, staff, rain_mm, orders". Reread.

17. docs/guide/two-category-heatmap.md:44, "compare shares within a row, from the table under the graph". The table under the graph holds only `rows` counts, no shares. Moment.

18. docs/guide/weekly-line.md:6 and two-category-heatmap.md:6, "Source checked: no". I wondered whether to trust these entries. Moment. The export refuses until someone checks them.

## Sentences claiming more than their numbers show

- charts_findings.py:830-833 (new calibration_curve_chart caption): "dots below it, that the chances run too high there, and above it, too low." This reads any dot off the diagonal as miscalibration, whatever its interval, though the graph draws one.
- docs/guide/weekly-line.md:40-42: "Mean delivery time at the north site rose from 31 minutes in the week of 6 January to 38 minutes in the week of 24 February". "Rose" is given with no spread or rows behind either week. The next sentence hedges ("a question for a control chart"), but the example sentence comes first.
- docs/guide/two-category-heatmap.md:36: "the harbour site took no phone orders at all." This is a claim about the business from an empty cell, after rows missing either value were dropped. "No rows hold that pair" is what the count shows.
- Unchanged, but printed through the new effects kind: "If the drawn graph is right and complete, each dot is how much minutes would change". It is causal but stated as conditional, so not an overclaim. I note it only because the Graph menu now puts it in user-requested Reports.

## The three costliest stops

1. Table kinds (stops 4, 5, 6). I couldn't tell what fills `table:calibration-…`, whether y/x belong in a table request, or why the documented example `table:model-scores` is refused. I was stuck until I read the tests.
2. The weekly line plots a mean (stop 15). It contradicts the Toolbox's own rule for skewed measures, its guide example uses the textbook skewed measure, and nothing explains the choice.
3. The heatmap's "Other" sentence (stop 13). It names no category and repeats word for word when both axes are capped, which leaves the Report caption ambiguous.
