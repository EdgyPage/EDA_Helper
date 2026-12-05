# Graphs of findings

Type: task
Status: resolved
Blocked by: 08

## What to build

`eda_helper/charts_findings.py`: SVG drawn in Python, each kind with its CSS piece, accessible
name and data for its Data packet file, as ticket 23's are:

- dots with intervals (Segment gaps sorted by the 90th-percentile gap; effects side by side
  per graph; effect sizes), never bars;
- the spread of a model's errors (median and 90th percentile), never one averaged score;
- calibration curves for classifiers;
- control charts with their limits and rule-1 points;
- the Periods' timeline strip, and the week-by-week distance heatmap;
- the Causal graph drawn in the Dashboard's layout (Nodes left to right in time order), each
  Node carrying its findings, using `page.py`'s graph CSS;
- the effects chart in business units (the coefficient chart's units question v1-18 left to the
  build).

## Files

- `eda_helper/charts_findings.py`
- `tests/toolbox/test_charts_findings.py`

## Implements

v1-25 Q76 (gaps as dots with intervals, sorted by the 90th-percentile gap, never bars, never a
mean alone); the v1 map's "No washing out by the mean"; v1-17 Accept B (calibration curves),
Q86 (control charts); v1-20 Q67 (timeline strip, distance heatmap); v1-19 Q60 (the Report draws
the same layout with each Node's findings); v1-21 Q68 (each Node's effect under each graph side
by side); v1-18 build note (effects in business units for the coefficient chart).

## Done when

- Tests hold for each kind: interval ends drawn where the data puts them (lie factor within
  0.95-1.05 on positions); no bar marks in the dots kinds; the graph layout keeps time order left
  to right; text escaped; no `style=`; colours only from tokens.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. Captions and accessible names
  are what a user sees: the beginner reader reads them.

## Answer

Done, 2026-12-04, with `tdd`: each kind's tests written and seen red, then its code (dots,
then calibration, control charts, the Periods' two graphs, the Causal graph); each review fix
that changed behaviour was run against the tests again. 42 tests in
`tests/toolbox/test_charts_findings.py`, each on synthetic data it makes (real
`segment_table_of`, `i_mr_chart`, `p_chart`, `time_table` and `timeline_periods` calls).

`eda_helper/charts_findings.py` returns ticket 23's `Chart` (Artifact, method, data table,
CSS pieces) for nine kinds, and imports 23's `FRAME_CSS` and frame helpers rather than copying
them. Its `CSS` holds `FRAME_CSS`, one piece per kind, and the page module's
`CAUSAL_GRAPH_CSS`.

- **Dots with intervals, never bars** (one renderer, `_dots_svg`: a `<g class="dot-row">`
  per row holding its tooltip, its `line.interval` and its `circle.dot`; no `<rect>` at all):
  - `segment_gaps_chart(table, measures, target, artifact_id)`: a Segment table's
    `<measure>`, `<measure>_low` and `<measure>_high` columns side by side, in the table's order
    (ranked by the 90th-percentile gap first, then those not ranked), the overall row as each
    column's dashed reference line, an unranked Segment hollow with its note in the tooltip, one
    Unit drawn with no interval.
  - `model_errors_chart(tables, baseline, target, artifact_id, *, yes_no=False)`: each model's
    overall row, median and 90th-percentile miss side by side (AUC and calibration for yes/no),
    the baseline as reference line: never one mean score.
  - `effects_chart(effects, target, unit, artifact_id)`: each (Node, exposure) a row, each
    Causal graph a column, **all columns on one axis in the Target's units** (the answer to
    v1-18's coefficient-chart question: every effect is the Target's change across the
    exposure's contrast, so terms of different units never share an axis as raw coefficients),
    a dashed line at 0, an effect not estimated shown "no estimate" with its note; the caption
    opens with `wording.graph_conditional_sentence`.
  - `effect_sizes_chart(predictors, effects, unit, artifact_id)`: `effect_sizes.Effect`s
    grouped by measure, those in the Target's units first, each measure a block on its own axis,
    largest first, its line at 0 (1 for an odds ratio).
- `calibration_chart(actual, chances, target, artifact_id)`: per model a square panel, 10 bins
  of about equal rows at the exact quantiles of its chances, each bin's mean chance against its
  share of yes with the Wilson interval (the method says it treats rows as independent), and the
  dashed diagonal.
- `control_chart(chart, column, artifact_id)`: a `ControlChart`'s panels one under another,
  the limits and centre as steps per subgroup (a p or u chart's limits move with size), a
  point beyond its limits a diamond (`path.flagged`) worded `UNUSUAL`, a point a named rule
  flags ringed with what the rule looks for, "not from specification limits".
- `period_timeline_chart(table, periods, artifact_id)`: the proposed Periods as blocks on a
  straight-line map of the days (widths to scale), labelled P1, P2... under the strip,
  "Weeks start on Monday" stated, a boundary the cross-check moves marked dashed, months on the
  axis.
- `distance_heatmap_chart(table, periods, artifact_id)`: the distance matrix in 7 even viridis
  steps, one path per shade with each row's runs merged (36 weeks: 25 KB), the Periods'
  boundaries solid and the runner-up's dashed; past 160 steps a cell is the median of a block
  of steps and the method says so; the HTML table is the median distance between each two
  Periods, the CSV every pair.
- `causal_graph_chart(graph, findings, artifact_id)`: Nodes as boxes left to right in the
  graph's order (its time order), the last `target`, a keyless one `keyless`, an unmeasurable
  one saying so; each edge an arc with an arrowhead path (no marker, so no `url()`), over the
  boxes forward in time and under them against it, nested by span; each box shows its first 4
  findings cut to 26 characters, tooltip and table whole.

Tests hold for every kind: dots, interval ends and reference lines on one straight-line map,
interval lengths within a lie factor of 0.95-1.05, Period widths too; no `<rect>` in the dots
kinds; Nodes' boxes in time order; the effects columns on one scale; the hostile string of
`test_page.py` escaped everywhere; no `fill=`, `stroke=` or `style=` and CSS naming only
tokens; `problems_in_page` and `external_references` empty; every title, caption, method,
tooltip and SVG text free of `wording.banned_phrases_in`'s phrases (effects' with
`is_effects=True`). Every kind was rendered in headless Chrome and looked at, as a figure on a
page and as a standalone SVG: narrow panels' tick labels crowded and axis titles ran past the
edge (now thinned and cut), the heatmap's key ran off the right (now two lines), a 5-Node graph
was wider than the column (boxes narrowed; it scales down, `max-width:100%`).

## Comments

- **From build 28 (Segments, `b70409c`):** a Segment table's dots are `<measure>`, `<measure>_low`, `<measure>_high`, in the table's order, with the overall row as the reference line.

- **From build 23 (distribution graphs, `2aa8d98`):** the shared `FRAME_CSS` lives in `charts_distributions.py`; import it from there (this ticket may not edit `page.py`). Follow 23's `Chart` shape.

**Code review** (2026-12-04, `review-standards` and `review-spec` on Sonnet, fixed point
`d640efc`, the change uncommitted).

Standards, fixed: the row count and the rows-left-out sentence now use 23's `_rows_text` and
`_left_out_sentence` (the reviewer pointed at `wording.count_of`, but that is ticket 38's
uncommitted work, so this commit can't import it: see "For other tickets"); captions list headings with `wording._joined_as_list`; one
`_as_a_heading` for the two inline capitalisings; the fixture arguments hinted;
`charts_node` renamed `node_named`, the heatmap's `drawn` matrix `pooled`; the titles no longer
read as findings ("How far the model misses ... in each Segment, against overall", "Each
model's chances of ... against how often it happens"). Answered:
- **Importing 23's private helpers** (`_svg_start`, `_text`, `_Frame` and the rest): this ticket
  may not edit `charts_distributions.py` or `page.py`, and copying them would break "One
  function per recurring task"; `suite_transforms` imports `cache._measure_values` the same way.
  See "For other tickets".
- **"subgroup" and "cluster" are in CONTEXT.md's Avoid lists**: "subgroup" is the control
  charts' own word in `suite_control_charts` (ticket 19 defines it as "never a Segment"), and
  "cluster" is a Segment kind's name in `segments` (ticket 28 asked the user about it). Kept
  for one word per thing; see "For the user".
- `"auc" in table.columns` picks the order's words from the table it was given, since a Segment
  table says itself which Target it is for; grain switches, the edge tuple and the layout
  literals kept plain (each read once, beside its use); one module of nine kinds is the
  ticket's one file.

Spec, fixed: the method says the ranked Segments come first by gap, then those not ranked; the
captions say each measure has its own axis (effects share one); an odds ratio of 0 or endless
no longer breaks the order. Answered: the chart keeps the table's order rather than sorting,
as build 28 asked, since `segment_table_of` is the one place the order is decided; the
heatmap's pooling past 160 steps keeps a day-grain run's page modest (v1-20 allows days); the
geometry can't be checked against the Dashboard's, which ticket 39 hasn't drawn yet (see
"For other tickets").

**Beginner reader** (2026-12-04, Opus, on the rendered page of every kind, captions, methods,
tooltips, SVG text and table headers). Eighteen stops; done: the heatmap says "each pair of
weeks" and what its distance is (each Predictor's Wasserstein distance in its own standard
deviations, summed); "Light blocks ... show runs of weeks whose distributions lie close", not
"are alike"; "Periods proposed", not "found"; the runner-up "count is 4 Periods"; the
cross-check named ("a second method, clustering neighbouring weeks"); the control chart says a
ring completes a run rule's pattern; the calibration method warns its intervals may be narrower
than ones resampling whole Units; the effect sizes' method says n is the most rows behind one
effect; the test fixture's Node findings now match its effects table. Left: `kind = naive` and
"uses the model chosen best overall" are build 28's words; "exposure", "contrast" and
"adjustment set" are the glossary's and the guide's (47's Report links the entries); the
figure ids are `page.figure`'s; "odds ratio of which outcome" is the caller's label.

**For other tickets**

- **38 (`report_checks.py`, the shell):** take `charts_distributions.CSS` and this file's `CSS`
  each piece once (`FRAME_CSS` is in both; `list(dict.fromkeys(a + b))`), and no second copy of
  `page.CAUSAL_GRAPH_CSS`, which this `CSS` holds. Dots are `g.dot-row` holding `line.interval`
  and `circle.dot` (hollow: `dot hollow`), with no `<rect>`: "never bars" can be checked from the
  HTML.
- **38 (`wording.count_of`):** once it lands, `charts_findings`' counts of Units, cells and
  weeks (`_units_text` and three f-strings) and 23's `_rows_text` can call it instead.
- **30 (each Node's effect):** `effects_chart` takes one table with a row per graph, Node and
  exposure: `graph`, `node`, `exposure`, `contrast` (such as "from 8 to 14 staff, its 25th to
  75th percentile"), `estimate`, `low`, `high` (the Target's change across the contrast, in its
  units), `n`, and optionally `note` (why one wasn't estimated, the estimate NaN).
- **45 (explore's Report):** `segment_gaps_chart(table, ["p90_error", "median_error", ...],
  target, id)` per model; `model_errors_chart(tables, baseline_name, target, id, yes_no=...)`
  with the full and pruned models named apart; `effect_sizes_chart`; `calibration_chart` for a
  yes/no Target; `control_chart` per charted column.
- **46 (periods' Report):** `period_timeline_chart` first, then `distance_heatmap_chart`.
- **47 (effects' Report):** `causal_graph_chart(graph, findings, id)` opens the page;
  `findings` are short lines you write per Node (26 characters show, whole in the tooltip):
  keep each a number "under causal-graph-N", and put the "If the drawn graph is right and
  complete" sentence beside the figure, since a box can't hold the clause. `effects_chart`
  sets each Node's effect under each graph side by side.
- **39 (Dashboard graph editor):** this draws Nodes as 170 px boxes left to right in the graph's
  order, edges as arcs over them (under them against the order). If the editor lays Nodes out
  otherwise, change one or the other so the Report "draws the same layout".
- **A ticket that may edit `charts_distributions.py` or `page.py`:** the frame helpers this file
  imports by their private names (`_svg_start`, `_text`, `_line`, `_Frame`, `_x_of`, `_y_of`,
  `_x_axis`, `_y_axis`, `_x_grid`, `_nice_range`, `_row_label`, `_cut`, `_label_width`, `_at`,
  `_data_table_of`, `_left_out_sentence`) are shared by two chart files now; make them public
  or move them into `page.py`, as 08's Answer foresaw for shared graph classes.
- **25 / 53 (Statistics guide):** the calibration curve (equal-count bins, Wilson score
  interval) and the Wilson interval itself are methods with no entry; this ticket's Files list
  none.
- **The build map's Decisions line**, for its owner: "[Findings graphs](issues/24-findings-graphs.md):
  nine SVG charts as 23's `Chart`: Segment gaps, model error spread, effects per graph on one
  axis in business units, effect sizes (dots, never bars), calibration, control charts,
  the Periods' timeline and distance heatmap, and the Causal graph left to right with each
  Node's findings."

**For the user**

- CONTEXT.md lists "subgroup" and "cluster" to avoid, yet `suite_control_charts` uses
  "subgroup" as the control charts' word and `segments` names a Segment kind "cluster"; these
  graphs follow the code. A line in the glossary for each (or new words) would settle it.

- Cleanup sweep, commit 0280d7a: `_units_text` and the row count call `wording.count_of`; the frame helpers and `left_out_sentence` are read by their public names; the chart data tables use `page.data_table`.

- **From build 46 (periods Report, `09b0f43`):**
  a weekly quantile-bands chart, so 46 can draw each Predictor's bands
  per Period rather than show them as a collapsed table.

- **From build 45 (explore Report, `fc08295`):**
  let `model_errors_chart` and `segment_gaps_chart` take the part
  scored, so the Report needn't rewrite "on the Validation part"; `effect_sizes_chart` says
  "Measures in the Target's own units (priority's units)" for an ordered Target with none.

- **Done in the fix wave (`600c6f8`):** `model_errors_chart` and `segment_gaps_chart` take `part=`; `effect_sizes_chart` says when every measure is free of units. The weekly quantile-bands chart is a new feature, listed.

- **From end to end and memory:**
  `calibration_chart` counts each row once. Give it the stratum
  weights before a Report draws it, so it agrees with the weighted table.
