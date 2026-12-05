# Ticket 10, beginner reader: graph titles, axis titles, legends and Source lines

The `beginner-reader` agent (opus) read 17 graphs of example Reports rendered by the Report
tests from synthetic data: 13 of explore's, 4 of periods'. The agent couldn't write files, so
its report is copied here, lightly shortened. The builder's notes follow it.

Two gaps in what it read:
- The prepare Report it was handed was explore's test stub, so it read no prepare graph.
- No Report held a Target histogram, so it read the histogram only as the model errors'.

## Findings, longest stop first

1. **Stuck: cut-off axis titles, nothing giving the whole text.** Some examples: "share of
   yes less mean …", "AUC (1 is perfect, 0.5 …", "largest gap between two levels' shares of
   yes, in p…", "change from the Predictor's 25th to its 75th percen…". Even whole, "share of
   yes less mean chance" needs a reread. Suggested: wrap onto two lines; "observed share of yes
   less mean predicted chance".
2. **Stuck: the association heatmap's Source line counts more rows than the data has.** It reads
   "rows drawn: 40,455, left out: 1,114", which sums past the dataset's 40,455. Suggested:
   "rows: 39,341 to 40,455 by pair (a pair drops rows missing either column)".
3. **Stuck: "left out: 0" against a caption that names rows left out.** The Periods timeline's
   caption names a cut week, but its line says "left out: 0"; the control chart on the same data
   draws 4,398 rows to the timeline's 4,368. A reader takes "left out" to mean left out of the
   dataset, not out of what the step was handed. Suggested: "rows drawn: 4,368 of 4,398; left
   out: 30 (the cut week starting 2025-12-29)".
4. **Reread: graphs with the same title.** "Distance by week, by other week" appears three times
   (every row, then north and south), "Period by week: the 4 proposed" twice. Suggested:
   "..., for site = north", with the Segment in the Source line too.
5. **Reread: "columns" lists things that aren't columns.** The effect sizes line repeats
   Predictors and leaves out the Target ("priority (High less Low), priority, items,
   items, …"). A model-errors histogram names "gradient_boosting (full)'s errors".
6. **Reread: axis titles name the Target, not the measure drawn.** Miss graphs read
   "order_value, in dollars" across. The control chart's "value, in dollars" is a weekly mean,
   and its "subgroup, in time order" has dates for ticks. Suggested: "median miss, in dollars";
   "weekly mean of order_value, in dollars"; "week starting, in time order".
7. **A moment: "Source: this run".** It reads fine under a graph in its Report, but points
   nowhere in a standalone SVG file.
8. **A moment: step names in snake_case** ("drawn by the predictors_against_targets step") are
   in no glossary entry.
9. **A moment: "rows drawn" on a graph of summaries** (model scores' "rows drawn: 11,130", the
   Validation part's rows). Suggested: "rows behind it".
10. **A moment: "Distance by week, by other week"** reads like a grouping. Suggested: "Distance
    between each pair of weeks".
11. **A moment: "Rows by site" three times,** once under each Target, with the same numbers.

What read well: "Rows by site" with axes "site" and "rows"; the model-scores titles; the
heatmap's legend; the "Artifact graph:…" ids, once "Artifact" was read in the glossary.

## The builder's notes

- 1: fixed in ticket 10. Every x axis now cuts its title to the axis's width and gives the
  whole title as its tooltip, as the side titles already did (`charts_distributions.x_axis`,
  tested). The rewording and two-line wrap are left for the user.
- 7: the run's name waits for `run.py` to hand the Report its folder's name, which the ticket
  records for ticket 14.
- 2, 3, 4, 5, 6, 8, 9, 10, 11 are advisory, for the user to decide. 2, 3 and 9 come from one
  choice the ticket's Comments record: what "rows drawn" and "left out" count for a graph that
  doesn't draw rows one by one.
