# The Graph menu

Type: task
Status: resolved
Blocked by: 10, 26, 29

## What to build

D13 and D01 Q11:

- **The menu** in `rules.json` (so the Dashboard reads it, ticket 40): each kind and the column
  types it takes: histogram (one number), box (category by number), bar (a category's level
  counts), weekly line (date by number), binned scatter or hexbin (number by number; never raw
  points at size), a heatmap for two categories, Q-Q, calibration and the effects dot plot
  (from their run tables); an optional group of up to 8 levels, beyond that the top 7 plus
  "other"; and the Graph request id rule's data (D15 Q13, D16 Q6 and Comments), which ticket 36
  reads and the Dashboard computes from.
- **`graph_menu.py`**: the fit check, refusing a kind that doesn't fit, naming the kinds that
  do (reading R5); each kind drawn by the chart functions, from columns or from a run table; the
  kinds not drawn today (the weekly line and the two-category heatmap, as the Comments find)
  added to the chart modules.
- **The chart contract** (D04 Q4): ticket 10's test extended to build every kind of the menu.
- **The guide page** (D18 Q10): a generated "Graph menu" page, built by `tools/build_guide.py`
  from the menu, held to it by the sources test; guide entries for any new kind.

## Files

- `eda_helper/graph_menu.py`, `eda_helper/rules.json` (its menu section),
  `eda_helper/charts_distributions.py`, `eda_helper/charts_findings.py`
- `tools/build_guide.py`, `tests/repo/test_build_guide.py`, `eda_helper/guide.html`
  (regenerated)
- `docs/guide/` (new entries for new kinds)
- `tests/toolbox/test_graph_menu.py` (new), `test_chart_contract.py`,
  `test_charts_distributions.py`, `test_charts_findings.py`

## Implements

D13; D01 Q11; D04 Q4 (every kind of the Graph menu); D18 Q10 (the guide page); D16 Q6 (the
id rule as shared data).

## Done when

- Every kind draws from synthetic columns or a run table and passes the chart contract.
- A misfit is refused naming the kinds that fit; a group of 12 levels draws the top 7 plus
  "other".
- Scaling: each kind drawn from columns doubling the rows (250,000 to 500,000) at most 2.5
  times as long.
- The guide page and refusal: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments
- Tests phase: `tests/toolbox/test_graph_menu.py` (new) pins `graph_menu`'s seam: `MENU` of `MenuKind` (`name`, `title`, `y`/`x` as "number"/"category"/"date"/None, `group`, `table`) read from `rules.json`'s `graph_menu` section (`kinds`, `most_group_levels`, and `request_id` = `prefix`, `order`, `word_before`, `table_prefix`, held to D15/D16's ids), `kinds_that_fit(y_type, x_type)`, `kinds_drawn_from(table_id)`, `column_type_of(series)`, `MOST_GROUP_LEVELS`, and `graph_chart(request, data, *, drawn_for, seed)` drawing each of the 10 kinds from `open_clean_dataset`-style columns or a run table (calibration `table:calibration`, effects `table:node-effects`; Q-Q draws from a number column, since the fits table holds no Q-Q points), refusing a misfit (`Refused`) naming the kinds that fit, a 12-level group drawn as the top 7 plus "Other", and the slow 250k-to-500k scaling per column kind; `test_charts_distributions.py` pins `two_category_heatmap_chart(y, x, artifact_id, *, drawn_for)` and `test_charts_findings.py` pins `weekly_line_chart(dates, values, artifact_id, *, drawn_for, group=None)`, both on pandas Series; `test_chart_contract.py` builds every menu kind through `graph_menu`; `tests/repo/test_build_guide.py` pins the "Graph menu" page (`GRAPH_MENU_ANCHOR`, `<tr data-kind=...>` rows in `MENU` order, group cell last saying yes/no, "8 levels"/"top 7", `guide_page(..., menu=...)`, `graph_menu.py` in `BUILT_BY`, the committed page held to `MENU`) and guide entries running as the two new chart functions.
- Implement phase: built `rules.json`'s `graph_menu` section (10 kinds with `title`/`purpose`/types/`group`/`table`, `most_group_levels` 8, the `request_id` rule data, and the fit-check refusal sentences, so the Dashboard can say them too), `graph_menu.py` (`MENU`, `kinds_that_fit`, `kinds_drawn_from`, `column_type_of`, `graph_chart` with the fit check), `charts_distributions.two_category_heatmap_chart` (log-step shades as the hexbin's; the hexbin's key is now the shared `_count_key`; `_no_values_chart` made public as `no_values_chart` for `charts_findings`), `charts_findings.weekly_line_chart` and `calibration_curve_chart` (draws a `table:calibration-*` run table; the Wilson interval is now one `_wilson_interval`), the guide's "Graph menu" page and entries `weekly-line.md` and `two-category-heatmap.md`, the guide and Dashboard regenerated. Choices left open: only `weekly_line` takes a group; Q-Q fits a normal to a seeded sample of at most 200,000 values, as the distributions step samples; the effects kind takes its Target from the table's id and its unit from the table's `units`. The two new entries say "Source checked: no" (no first-hand read was possible here), so the export refuses until someone checks them. Outside Files: `tests/toolbox/test_rules.py`'s `READERS` gained `graph_menu.py` (the new section's reader), and `test_build_guide.py`'s export test's patched `FILES` gained `graph_menu.py` (now in `BUILT_BY`).
- Review fixes: the weekly line reads its dates with `period_search.days_of` and its weeks with `mondays_of` (`FIRST_MONDAY` gone); `charts_distributions._groups_of` is now `groups_of(levels, rows, ordered, most=MOST_LEVELS)`, and `graph_menu._capped_group` groups through it with `most=MOST_GROUP_LEVELS - 1` (same rule: past 8 levels, the top 7 and "Other"), the heatmap's two axes through one `_grouped_rows`; `graph_menu` draws each kind through one `DRAWINGS` table of a function per kind, so a new kind is one entry and the three `kind.name` switches and their `ValueError`s are gone; `SECTION` is `MENU_RULES`; the `no_column` sentence's `{source}` is `{read_from}` (Dashboard regenerated); `_weekly_line_svg` takes `title`, `source`, `x_title`, `y_title` by name; `_month_axis`'s `below` has no default, each caller says it. The slow 250k-to-500k scaling tests pass (`--full`).
- Answered: the Wilson interval stays one helper in `charts_findings`, its only user (`suite_tests`' share test uses binomtest's exact interval, not Wilson); moving it to `intervals` is outside Files, left for the maintainer. Weekly-line and heatmap loops step over weeks (8 lines at most) and at most 11 by 11 cells, summary marks the standard lets chart modules loop over, with no row-length array per item, so no count-doubling test is added. `no_values_chart` went public only so `charts_findings` draws its empty graph the same way, as the chart modules already share `legend_marks` and the rest; no user sees it. `weekly_line_chart`'s `ValueError` for more than 8 lines stays: its one caller, `graph_menu`, caps the group first, so only a bug in calling code reaches it. `_codes_and_levels` returns the three values in the order `level_counts_chart` and `box_plot_chart` take them. The heatmap's cell loop and `association_heatmap`'s share a shape but not a scale (count steps against a diverging association scale), so they stay apart. `calibration_curve_chart` rounds rows times share because the run table (`suite_models.calibration_curve_of`) holds no yes counts and its share may be weighted. "Other (k levels)" is the wording every grouped graph already uses.
- **Beginner reader:** [report](../reports/33-beginner-reader.md) (its worktree path written as `<user folder>`). Fixed: `graph_menu.py`'s docstrings say the id's pieces (not "a request's parts"), the group cap as "the `MOST_GROUP_LEVELS - 1` levels with the most rows (the top 7 of 8)", and `graph_chart`'s `data` as a column mapping or, for a `table`, that DataFrame, read as given with no `request.parts`; the refusals start "The {kind} graph", say "leave out its group, {group}" and "The group {group} is", "the columns of the Clean dataset", and `no_kind_fits` points to the guide's Graph menu page (Dashboard regenerated); the heatmap's "Other" sentence names its category, the weekly line's caption says which levels a group's "Other" holds (new `_lines_sentence`, keeping `weekly_line_chart` under 50 lines); "evenly spaced steps on a log scale" in the heatmap's and hexbin's Method and docstrings; the weekly line's docstring drops "straight-line map" and says why `PERIOD_SHADES` caps it; the guide page says what follows a run table's id start, with examples (guide regenerated); the heatmap entry's last sentence works shares out from the table's counts. Left for the user: stops 4 (y/x in a table request), 5 (`table:model-scores` example in `records.py` and `rules.json`'s `graph_table`, outside Files), 6, 15, 16, 18 and the three overclaims.

**Rows for the one-function table.**

| Task | Function (tickets) |
|---|---|
| A category's levels grouped for a graph: the most rows, then "Other (k levels)" | `charts_distributions.groups_of` (23, 33) |
| A graph with nothing to draw, saying so in its frame | `charts_distributions.no_values_chart` (23, 33) |
| The key of a graph shaded by counts | `charts_distributions._count_key` (23, 33) |
| The Wilson score interval of a share of yes | `charts_findings._wilson_interval` (24, 33) |
| Drawing a Graph request of any kind of the menu | `graph_menu.graph_chart` (33) |
