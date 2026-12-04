# Segments

Type: task
Status: resolved
Blocked by: 10, 11

## What to build

`eda_helper/segments.py`:

- **Naive Segments:** each Grouping column × time, every group shown with its rows, Units and
  periods;
- **Supervised Segments**, always built: a shallow tree on the Validation part's errors, plus an
  exhaustive scan of single columns and pairs in pandas;
- **Clusters on the Predictors**, as description only, never to find failures;
- **A Segment's error measures**, the one function for them: rows and Units, median absolute
  error, 90th-percentile error, the share missing by more than the overall 90th percentile,
  signed median residual as bias, skill against the Segment's own median; for a yes/no Target,
  AUC and calibration; each with an interval resampling whole Units; never a mean alone;
- ranked only where the Segment has at least 100 Validation rows and 5 Units; smaller ones use
  the overall model, and say so; Benjamini–Hochberg across Segments; a winner's-curse caution on
  the worst-looking one;
- the best model per rankable Segment and overall, chosen on the Validation part.

## Files

- `eda_helper/segments.py`
- `tests/toolbox/test_segments.py`
- `docs/guide/` entries for the tree-on-errors scan and the error measures (the Leads Idea is
  ticket 25's)

## Implements

v1-24 (honest scoring; metrics that don't wash out; naive, tree-on-errors and scan; clusters as
description; BH and Unit-resampled intervals; winner's curse); v1-25 Q74 (kinds), Q75 (best per
Segment and overall; floors), Q76 (one row per Segment, intervals resampling Units); v1-26
(floors of 100 rows and 5 Units); v1-31 Q126 (Grouping column).

## Done when

- Tests hold, on synthetic data with a planted poorly-predicted site: the scan and the tree find
  it on the Validation part; measures match hand-computed values; a Segment under the floors is
  not ranked; clusters are never used to rank failures.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The guide entries are what a
  user sees: the beginner reader reads them.

## Answer

Done, 2026-12-04, with `tdd`: each slice red, then green (the measures; naive Segments and the
table; the scan and the tree; clusters; the best model; then each review finding that changed
behaviour got its failing test first). 42 tests in `tests/toolbox/test_segments.py`, on
Validation rows the file plants: five sites of 600 rows from 30 Units each, where harbour's
misses are five times wider than anywhere else and no column measures why, plus `tiny` (40 rows)
and `few` (300 rows, 3 Units) under the floors.

- **`error_measures_of(actual, predicted, units, seed, *, overall_p90=None, yes_no=False)`**,
  the one function for a Segment's error measures, each `(estimate, low, high)` with its
  interval from `intervals.unit_resampled_interval`. Number Target: `median_error`,
  `p90_error`, `large_miss_share` (beyond the overall 90th-percentile miss), `bias` (median of
  actual less predicted) and `skill` (1 less summed misses over summed distances from the
  Segment's own median, scikit-learn's D² of the absolute error). Yes/no Target: `auc`,
  `calibration` (share of yes less the mean chance) and `large_miss_share`. One Unit gives the
  estimate with no interval; incomplete or out-of-range rows are refused. Shown by hand-worked
  values on ten rows, by scikit-learn's `d2_absolute_error_score` and `roc_auc_score`, and a
  hand-counted AUC of 15/16.
- **Naive Segments** (`naive_segments_of`): each Grouping column's values, and each by span of
  time (a date's calendar month, or a Period column's Periods), every group shown; the table
  gives each its rows, Units and periods.
- **Supervised Segments, always built:** `large_misses_of`, then `tree_segments_of` (a
  regression tree, depth 3, on the 0/1 large-miss mark, leaves of at least max(100, 1% of
  rows), category values ordered by their share of large misses, rules such as
  `site in {harbour} and (staff ≤ 8.5 or missing)`) and `scan_segments_of` (every value and
  every pair of values, numbers in 5 equal-count bins, kept at the floors and above both
  parents, the top 10 by √rows × (share − overall share), pairs counted only where present).
  Both find harbour on the Validation part; the scan also finds a planted Friday × high-staff
  pair.
- **Clusters** (`cluster_segments_of`): MiniBatchKMeans, 5 clusters, on number Predictors
  centred on the median and scaled by the IQR, fitted on a `cache.stated_sample` of at most
  100,000 complete rows (returned for the Report), as description only: never ranked, no
  p-value, never the worst-looking, even when a cluster holds every planted miss.
- **`segment_table_of`**: one row per Segment for one model after the overall row; ranked
  only at 100 Validation rows and 5 Units and never a cluster; one-sided cluster-robust p-value
  for a share of large misses above the overall share, Benjamini-Hochberg across the ranked
  Segments; `worst_looking` on the largest gap, with `winners_curse_sentence`; notes from
  `under_floors_sentence` (each floor missed, "uses the model chosen best overall"),
  `CLUSTER_NOTE` and `FOUND_NOTE`. Sorted: overall, ranked by gap, under the floors, clusters.
  A Segment named as an earlier one is dropped (the scan's "site = harbour" is the naive one).
- **`best_models_of`**: best overall and per ranked Segment from every model's table (number:
  median, then 90th-percentile error; yes/no: AUC, then calibration nearest 0); unranked
  Segments use the overall best. A harbour-aware second model wins at harbour only.
- **Memory:** finding Segments peaks at about 80 to 110 bytes a row from 10,000 to 100,000
  rows (a test holds under 200 at two sizes); two 20,000-value columns are crossed in under
  50 MB. Intervals draw one resample at a time.
- **Guide entries** (each `Source checked: no`, sources freely readable, no scheme in any
  address): `segment-error-measures.md`, `tree-on-errors-and-scan.md`,
  `segment-clusters.md`.

### Readings this ticket took (confirm or correct)

- **Rows and Units are columns of the table, not keys of the measures' dict**, since ticket
  01's stub returns `dict[str, tuple[float, float, float]]`; `overall_p90` and `yes_no` are
  keyword-only additions with defaults, so a caller of the stub's signature still works.
- **One large-miss mark for both kinds of Target:** a yes/no row's miss is |0 or 1 − chance|,
  so the p-value and the scan and tree work the same way; the yes/no gap is overall AUC less
  the Segment's.
- **The gap orders, the p-value tests a simpler thing:** sorting is by the 90th-percentile gap
  (Q76); the p-value is for the share of large misses (research §7.3), a cluster-robust z.
  Where every Unit's share is equal it is 1 at or below the overall share, else NaN and left
  out of Benjamini-Hochberg.
- **The time axis of naive Segments** is the Period column the caller names, or a date's
  calendar month (research §3.1's location × month); explore's step chooses which.
- **The tree's leaf floor** max(100, 1% of rows) (SliceLine's n/100); depth 3; 5 scan bins; top
  10 scan Segments; 5 clusters on at most 100,000 rows: constants at the top of the file.
- **Clusters group rows, not Units**, so one Unit's rows may fall in different clusters.

## Comments

**Code review** (2026-12-04, `review-standards` and `review-spec` on Sonnet, fixed point
`3c1bc36`, the change uncommitted).

Spec, fixed: (1) duplicate names between the scan and the naive Segments broke
`best_models_of`'s lookups and counted twice in BH: the table now keeps the first of each
name, with a test through `best_models_of`; (2) unranked rows sorted among ranked ones: now
overall, ranked, under the floors, clusters, with a test; (3) a pair of high-cardinality
columns allocated a cell per possible pair: pairs are now counted only where present, with a
memory test; (4) zero spread gave p = 0: now NaN above the overall share, with a test; (5)
found Segments' p-values are optimistic: `FOUND_NOTE` says so on each ranked tree or scan
row, and the entries too. Answered: (6) gap against p-value, (7) the time axis, see Readings;
(8) no single "run every finder" function: the glue is ticket 41's step (see below); (9) BH
and the cluster-robust p-value are held by the planted site's ranks rather than a hand-worked
p-value; BH itself is 11's, tested on its source's example.

Standards, fixed: every quantile through `cache.exact_quantiles` (medians too);
`_scan_segment` renamed `_scan_segment_of`; `_unit_codes_of` for the twice-written Unit codes;
comments on the pair codes and the tree walk; the kept-values merge split in two steps;
`best_models_of`'s overwrite now an `if/else`; `CLUSTER_NOTE` moved up with the constants.
Answered: the new module-level names are Toolbox insides that 27, 36 and 41 call, not public
names (the eleven are unchanged); the module docstring's v1 references follow the other
Toolbox files; `_p90_error_of` is the per-resample form of `_p90_miss_of`; "subgroup" is an
ordinary word the guide test allows; "cluster" for the kind, see "For the user".

**Beginner reader** (2026-12-04, Opus, on the three entries, the sentences, names and
refusals). Fixed: rows against Units in clusters (now "rows alike", and a Unit's rows may
split); "uses the overall model" (now "the model chosen best overall"); the gap and the p-value
told apart in the entry and docstring; the standard error's formula now squares and divides by
rows squared; the under-floors sentence names the floor missed; no winner's-curse sentence
with one ranked Segment, and it now says what the Confirmation part scores; rule order in
examples; the scan's closed top bin and "about one fifth"; plain numbers in names (45,700, not
4.57e+04); "order_date = missing"; a tree with no split names its leaf "every row"; "the model
chosen best overall" for the tree's misses; the cluster entry's "ordinary inference" and
refusal; "never a mean alone" scoped to the misses; a yes/no row's miss defined; overclaims
softened ("tends to", skill and calibration movable by a few rows, BH counting only kept
Segments, one model's median with its interval); the tree example's share now differs from
harbour's. Left: the `Level:` labels are the template's, which 25's page explains.

**For other tickets**

- **41 (explore's steps):** the glue is yours. Find Segments on the large misses of the model
  chosen best overall; pass `naive_segments_of(...)` first, then the tree's, the scan's and the
  clusters' Segments, to `segment_table_of` once per model with the same list, then
  `best_models_of`. Name the time column (a Period column, or the date). State the clusters'
  `Sample`. `FOUND_NOTE` and `winners_curse_sentence` promise a Confirmation-part score of the
  found and worst-looking Segments' gaps: score them there once with `segment_table_of`.
- **27 (always-run models):** call `error_measures_of(actual, predicted, units, seed,
  yes_no=...)` for each model's overall Validation scores; rows and Units aren't in its dict.
- **36 (Leads):** every model's table over the same Segments gives "every model shares the
  gap"; persistence can call `segment_table_of` on later rows. A recurring-task row for 36 to
  add (R5): "Which Validation rows are large misses | `segments.large_misses_of` (28)".
- **24 (findings graphs):** the dots are `<measure>`, `<measure>_low`, `<measure>_high`, in the
  table's order, the overall row as the reference line.
- **54 (end to end):** five measures × 2,000 Unit resamples take about 4 s per 20,000
  Validation rows per model, linear in rows, so a run's Segments step grows with models ×
  partitions. `intervals.unit_resampled_interval` (11's file) taking several statistics per
  resample would cut it about fivefold.
- **53:** three new entries start at `Source checked: no`.

**For the user**

- The glossary lists "cluster" under a Segment's _Avoid_ while its definition says a Segment
  is made "by ... a cluster", and calls a Segment "a group of Units" though naive Segments and
  clusters group rows. A line for each (cluster as the name of one kind of Segment; a Segment
  as rows, and through them Units) would settle both. `CONTEXT.md` is not this ticket's file.

- **From build 41 (explore steps, `c89cb95`):**
  `segment_table_of` costs about 0.9 s per Segment per model at 2,000
  resamples (measured: 149 Segments, 120 s a model, on the example's 11,130 Validation rows),
  most of it `np.quantile`'s overhead in each resample of `unit_resampled_interval`, five
  measures a Segment. explore calls it once per compared model (about ten) per view, so a
  Target of three classes takes about an hour. Vectorize the resamples (draw every resample's
  Unit counts at once and weigh), or bound the Segments scored. Also: keep each tree and scan
  Segment's rule as data, so the Confirmation part can re-form a Segment on a measured
  Predictor's range; explore re-forms only category values now (`_reformed`).

- **Done in cleanup sweep 2 (`21b737f`):** `segment_table_of` measures each batch of Unit resamples at once (about 3.4 s against 35 to 61 s, same resamples); tree and scan Segments keep `conditions`, found again by `segments.rows_meeting`.
