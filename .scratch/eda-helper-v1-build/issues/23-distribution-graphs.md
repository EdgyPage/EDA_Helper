# Graphs of distributions

Type: task
Status: resolved
Blocked by: 08

## What to build

`eda_helper/charts_distributions.py`: SVG drawn in Python, so a Report reads with scripts off,
for the graphs of a distribution, each with its CSS piece for `page.py` and its accessible name
(`role="img"`, `aria-labelledby`, a data table in `<details>`), native tooltips on bars and
dots, and the data behind it returned for its Data packet CSV:

- histograms on fixed edges summed across chunks (Freedman–Diaconis, capped at 100 bins), bars
  from zero;
- an all-rows hexbin drawn as one `<path>` per colour, with about 2,000 seeded sampled points
  over it labelled "n of N";
- quantile bands (p5 to p95 with the median), with n;
- box plots per level of a category, top levels plus "Other";
- the Q–Q plot;
- the raw view beside the transformed one, only for a transformed Predictor;
- the association heatmap, shaded by size, each cell labelled with its measure and the sign in
  its text.

## Files

- `eda_helper/charts_distributions.py`
- `tests/toolbox/test_charts_distributions.py`

## Implements

v1-11 (own SVG; fixed-edge histograms, hexbins as one path per colour, quantile bands, ~2,000
sampled points labelled n of N, top-k plus "Other"; accessibility); v1-18 Accept B (SVG drawn in
Python; ~2,000 points over an all-rows hexbin; FD capped at 100; raw and transformed views only
for transformed Predictors) and its build note (the association grid shaded by size, sign in
text); v1-13 Accept B and Q52 (bars and areas from zero; lie factor within 0.95-1.05); v1-08
(captions state bin width, sampling and n); v1-17 Q25 comment and Q82 (box plots, fits before and
after).

## Done when

- Tests hold, for each kind: drawn bar heights against the data give a lie factor within
  0.95-1.05; bars start at zero; the hexbin is one path per colour; the sample label states n and
  N; every text from data is escaped; no `style=`; no colour outside the tokens.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. Captions and accessible names
  are what a user sees: the beginner reader reads them.

## Answer

Done, 2026-12-04, with `tdd` (the test file written first and seen red on the stub, then
green; each review fix's test changed before its code). 35 tests in
`tests/toolbox/test_charts_distributions.py`, each on synthetic data it makes.

`eda_helper/charts_distributions.py`: each graph is a function returning a `Chart`, the shape
ticket 24 follows: `artifact` (an `ArtifactData` of kind "graph": id, title, caption, n, the
table it draws as a DataFrame for its Data packet CSV, and its SVG), `method` (what
`page.figure` states after n: the bins, the sample, the seed), `data_table` (the escaped HTML
table for the figure's closed section) and `css` (its CSS pieces, for
`artifacts.write_artifact(..., graph_css=chart.css)`). A page takes `CSS`, every piece once.
Shown as `page.figure(chart.artifact, chart.method, packet_files, chart.data_table)`.

- `histogram_chart(values, column, artifact_id)`: `cache.histogram_of`'s fixed edges
  (Freedman–Diaconis, capped at 100, summed a slice at a time), bars from the zero line; the
  method says when the cap, not the rule, set the bins.
- `level_counts_chart(codes, levels, column, artifact_id, *, ordered=False)`: a category's
  rows per level as bars from zero, its 10 levels with the most rows then "Other (k levels)"
  (all levels when the rest is one); an ordinal keeps its order. Ticket 44's "top levels with
  other (ticket 23)".
- `hexbin_chart(x, y, x_column, y_column, artifact_id, seed)`: every row with both values in
  pointy-topped hexagons, regular as drawn, one `<path>` per shade (up to 7, even on a log
  scale, with a key), and about 2,000 rows from `cache.stated_sample` as dots, labelled "Dots: n
  of N rows, drawn at random"; both passes read 10,000 rows at a time, so memory is flat in the
  rows (a test: 1,000,000 rows hold under 1.25 times 250,000's, and under a quarter of the two
  columns).
- `quantile_bands_chart(x, y, ...)`: x cut into 20 bins of about equal rows at its exact
  quantiles; per bin a band from y's 5th to 95th percentile (`cache.exact_quantiles`), its
  median, and its n in the tooltip, table and method.
- `box_plot_chart(values, codes, levels, column, category, artifact_id, *, ordered=False)`:
  horizontal boxes per level (top 10 plus Other), exact quartiles, Tukey's whiskers at 1.5 IQR,
  the single lowest and highest value circled where beyond, the count beyond in the tooltip,
  n on each row.
- `qq_chart(fit, sample, column, artifact_id)`: a `suite_distributions.Fit`'s 100 Q–Q points,
  one scale on both axes, the dashed y = x line, its correlation in the key; the sample's n of N
  and seed (no seed when every row was fitted). Before and after a transform is two calls.
- `raw_and_transformed_chart(raw, transformed, raw_column, transformed_column, transform,
  artifact_id)`: two histograms side by side, each on its own bins and count axis from zero; the
  same column on both sides is a ValueError (only a transformed Predictor, whose transform made
  a new column, has the pair).
- `association_heatmap_chart(matrix, artifact_id)`: `associations.association_matrix`'s table
  as a grid, both sides of the diagonal, shaded by |measure| in 7 viridis steps (light text on
  the darkest three), each cell's text its measure's short name and value with the sign for r,
  rho and point-biserial r (a true minus sign); a NaN pair is greyed with its note; the key says
  what each short name means; drawn at its own width (`width:auto; max-width:100%`).

Every graph is `role="img"`, `aria-labelledby` its figure's caption (`page.caption_id_of`), with
a `<title>` for the standalone file; every bar, box, band and dot has a native tooltip, and each
hexagon shade one. Tests hold, for each kind: lie factor within 0.95-1.05 on bar heights, level
bar widths, band heights and box widths; bars start on the zero line; positions a straight-line
map of their values (dots, Q–Q points, box edges); counts equal `histogram_of`'s and
`exact_quantiles`'; one path per shade; the n-of-N label and seed; the hostile string of
`test_page.py` escaped everywhere; the SVG well-formed XML with no `fill=`, `stroke=` or
`style=`; a page built with `page.page` and `CSS` has no `problems_in_page` and no
`external_references` (the standalone SVG none but its namespace). One example page of every
kind, with a 10-column heatmap and long and hostile names, was rendered with headless Chrome
and looked at, and one standalone SVG opened: the raw view's heading overflowed (now two
lines) and the hexbin's dots hid the dense middle (now smaller and fainter); nothing else
overlapped.

## Comments

**Code review** (2026-12-04, `code-review`, fixed point `8a9d5b6`, the change uncommitted;
`review-standards` and `review-spec` on Sonnet).

Standards axis, fixed: `_box` (a plot's place) clashed with a box plot's box, now `_frame_at`
and `place`; `_box_marks`' row hinted as its ten typed fields, and `_boxes_svg` names them; the
heatmap's short name and its key line are one function each (`_symbol_of`, `_key_line_of`);
the cell's value is worked out once; `int(counts.max())` once; `q_off` renamed `q_rounding`;
`set_axis` in `_hexbin_table` says why (two columns of one name). Answered:
- **"New public names"** (`Chart`, `CSS`, `number_text`, `scale_class_of`): the Toolbox's
  public names are the eleven `eda_helper` exports, untouched; these are module names other
  Toolbox files (38, 44 to 47) call, as `page.figure` is.
- **"`number_text` duplicates `run_file._number_text`; tables duplicate `study._table_row`"**:
  different jobs. run_file's writes a number exactly as JavaScript does, for hashing; study's
  builds its overview's row. No recurring-task row is needed.
- Parallel arrays of hexagons and points, and `shown` as dicts of the matrix's rows: kept
  plain, as "No abstraction to study first" prefers to a record per mark.

Spec axis, fixed: the Freedman–Diaconis cap is now tested (200,000 rows, 100 bars, and the
method says the cap set them); the heatmap's method says its n is the most rows behind a pair,
each pair's own in its tooltip. Answered:
- `level_counts_chart` beyond the list: ticket 44 asks for "top levels with 'other' (ticket
  23)" for each category column, and v1-11 lists top-k plus Other.
- The raw and transformed views' n is the raw column's; each side's heading states its own n
  and the caption each side's rows left out.
- A hexagon has no tooltip of its own: one path per colour (the ticket's rule) carries one
  tooltip per shade, and the data table lists every hexagon's centre and rows.
- Quantile bands state n in the tooltip, the table and the method ("2,985 rows a bin"), not in
  the drawing, where 20 labels would crowd the bins.
- Before and after a transform for the Q–Q plot is two `qq_chart` calls, as `fits_of` is.

**Beginner reader** (2026-12-04, Opus, on the rendered page's titles, captions, methods,
keys, tooltips and table headers). Twelve stops; done: heatmap tooltip gives the estimate as
precisely as its interval (an eta of 0.0154 had read "0.02" beside "0 to 0.01779"); the key says
in words what r, ρ, η, r pb and V measure; the capped histogram's method says the cap set the
bins; the bands' headers and tooltips name their column ("5th percentile of minutes"); the box
plot says only the single lowest and highest values are circled and the count is both sides
together; the Q–Q key reads "How straight the dots lie (correlation, 1 for a straight line)"
and the caption says which way a bend reads; no seed where every row was used; the hexbin's
method drops pixels and its table says a hexagon's values are its centre; "On each side, 300
rows..." where both sides match; "column" for "view"; "2,985 rows a bin"; "1 row"; methods
start with a capital, since the figure writes each after a full stop. Left: "the log" names no
base (the caller's words, ticket 41's); the ticket references in the module docstring, as every
Toolbox module has them; "4 decimals reads as a perfect fit" (the correlation is the
suite's, to four places, and 1.0000 here is the lognormal data's own).

**For later tickets.**
- **24:** take the shape above. `FRAME_CSS` (text, grid, axes, `baseline`, `swatch`,
  `scale-1` to `scale-7`, `on-dark`/`on-light` text) is what a second chart file needs too; the
  page module's Answer says the later ticket moves shared classes into `page.py`, so 24 asks for
  that move or imports `FRAME_CSS` from here. Kind rules are scoped by the root's kind class
  (`.histogram .bar`), so 24's classes don't clash.
- **38 (`report_checks.py`):** bars are `rect.bar` and the zero line `line.baseline`; each bar's
  rows are in its tooltip (`...: 1,234 rows`) and in the figure's data table, in order, so the
  lie factor and "from zero" can be checked from the HTML alone.
- **Statistics guide:** Freedman–Diaconis bins, Tukey's whiskers, the hexbin and the Q–Q plot are
  graph methods with no entry; this ticket's Files list none. If "every method has an entry"
  reaches graphs, ticket 25 or 53 owns them (ticket 18 already asked for a Q–Q entry).

- Cleanup sweep, commit 0280d7a: its `_rows_text` now calls `wording.count_of` (the rows sentence too), and the frame helpers `charts_findings` imported are public (`coordinate_text` is now `px`, `text_mark`, `line_mark`, `cut_text`, `Frame`, `x_of`, `y_of`, `x_axis`, `y_axis`, `x_grid`, `nice_range`, `row_label`, `label_width`, `svg_start`, `left_out_sentence`); `_data_table_of` is `page.data_table`.

- **From build 44 (prepare Report, `6dc2183`):**
  let `level_counts_chart` take counts per level, and the
  rows with no value, rather than a code per row. The Report repeats the profile's counts
  into an int32 array (4 bytes a row: 200 MB at 50 million rows), and rewrites the chart's
  caption with `dataclasses.replace`.

- **From build 45 (explore Report, `fc08295`):**
  make `charts_distributions.number_text` call
  `page.number_text` (one function, one minus sign); let `level_counts_chart` take counts.

- **Done in cleanup sweep 2 (`95f09aa`):** `level_counts_chart_of_counts` takes counts (`level_counts_chart` unchanged); prepare's Report uses it. Build 45's `number_text` fold is not done.

- **Done in the fix wave (`600c6f8`):** `charts_distributions.number_text` deleted: every page number goes through `page.number_text`.
