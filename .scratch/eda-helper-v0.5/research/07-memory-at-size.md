# 07: Why steps read whole columns, and what it costs

Research for [07](../issues/07-memory-at-size.md), on `research/07-memory-at-size` from `c4b3c71`.
Measured at the scaling tests' sizes only ([D05](../decisions.md#d05---optimize-at-low-row-counts)),
judged by tracemalloc peaks and bytes a row more, never wall-clock (other builds shared the
machine). The probes are in `research/07/` on that branch.

## In short

Every step over the bound has a cause that can be fixed **without moving a number**. No
result change is needed ([D07](../decisions.md#d07---a-speed-up-should-move-no-number)). One
result change is offered as an option, simpler than its pure fix: numbering explore's Units
one way (see "Unit keys" below). The steps grow for three reasons, two of them in the Toolbox
and one in the tests:

1. **A week turned into text for every row.** `suite_control_charts.weekly_chart_of` makes
   each row's Monday a text label (`astype(str)`, a 28-character numpy string, 112 bytes) and
   groups the rows by it with `np.unique`, which sorts and copies the text. This is describe's
   `weekly_charts` (470 bytes a row more) and nearly all of explore's `distributions` (about
   250, at the bound), which charts the Target the same way. Grouping by the Monday's day
   number gives the same chart table: **471 to 79 bytes a row more** at 250,000 to 500,000
   rows (`weekly_chart_probe.py`).
2. **A Unit key read as one text per Unit.** Opening a Unit key through
   `open_clean_dataset` reads its levels file, one text for each Unit (a key such as
   `order_id` has as many levels as rows), decodes it from JSON and builds a pandas Index with
   a hash table over it, about 75 bytes a row in explore and 160 in effects (two keyed
   Nodes), held for the whole step. explore's model rows then number the Units from the
   Categorical's codes alone (`suite_models.model_rows_of`). Numbering them from the stored
   codes gives the same Unit numbers: **129 to 37 bytes a row more**
   (`unit_key_probe.py`). This is the standard's own worst case ("a key of about a million
   distinct strings"). effects goes further: it turns each Node's key into Python objects
   (`astype(object)`), joins the Nodes by the text, and indexes the Unit table by it.
3. **The test's 20 resamples.** explore's test runs with `fewer_resamples()` (20). A batch
   of `intervals.unit_resampled_intervals_of` holds at most `WEIGHT_CELLS` (2^20) resamples
   times rows, so at the Toolbox's 2,000 resamples each batch holds about 2^20 cells whatever
   the rows; at 20 resamples the batch never reaches the cap and is 20 times the rows. The
   Segment tables' resampled error measures then look like 350 bytes a row more; at 2,000
   resamples they are flat (**-12 and 9 bytes a row more**, `resample_batch_probe.py`). This
   is all of `segments_and_leads`' and `confirmation`'s excess for the yes/no Target, and
   none of it happens in a real run. Likewise effects' test never shrinks
   `streamed_fits.CHUNK_VALUES`, so `node_effects`' fit holds its whole design in one chunk at
   16,000 Units, where a large run streams it.

## Each step

Bytes a row more are from the scaling test's runs, its larger size run twice and the smaller
peak kept (`scaling.keep_smaller_peaks`); effects' are per Unit (each order is a Unit there).
"Pure" means every output stays the same, so the byte check holds the fix
([D08](../decisions.md#d08---the-byte-check-is-the-gate)). The allocating lines are
`peak_probe.py`'s, at the larger size, read with `compare_peaks.py`.

| Workflow | Step | Bytes a row more | Holds whole | Cause of the excess | Fix |
| --- | --- | ---: | --- | --- | --- |
| describe | `weekly_charts` | 470 | each charted column and the date, on the selected rows | text weeks: 101 bytes a row for the labels, 3 x 134 in `np.unique`'s sort and inverse (`suite_control_charts.py:244`, `:458`) | pure: weeks as day numbers |
| explore | `distributions` | 246-257 | the Target and Predictors on Training rows (quantiles and fits need every value) | the same text weeks in its control chart, 4 x 49 a row (`steps_explore_control_charts.py:84`) | pure: the same fix |
| explore | `models` | 309-346 | the model columns, `ModelRows`, the search's generated features, the interaction tests' features; a flat 16 MiB resample batch | the Unit key's text (47 decode, 26 Index); the rest is a dozen row-length float arrays of 16-32 bytes each, the generated and interaction features (`model_cards.py:914`, `suite_transforms.py:520`, `steps_explore_interactions.py:428`, `interactions.py:681`) | pure: the key as codes; then re-measure |
| explore | `segments_and_leads` | 204 (number), 351 (yes/no) | `ModelRows` and every model fitted again; one Segment view's predictions | yes/no: the test's 20-resample batch (`segments.py:373-378`); both: the key's text | test: cap the batch; pure: the key as codes |
| explore | `confirmation` | 225 (number), 367 (yes/no) | as `segments_and_leads`, on the Confirmation part | the test's batch (`segments.py:332`, `:373-378`); the key's text | test: cap the batch; pure: the key as codes |
| explore | `run_plan_proposal` | 163 (held) | the columns it counts | the key's text (`run_plan.py:757`) | pure: count Units from codes |
| effects | `graphs_and_units`, `graph_checks`, `graph_search`, `confirmation` | 507 | the Unit table, one row per Unit, rebuilt in each step | the keys' text (92 decode, 33 `get_indexer`, Index), each Node's events with its key as objects (54, `steps_effects.py:1056`), the table built then filtered then renamed (48 + 45 + 50, `units.py:253`) | pure: Unit keys as shared codes, the table built once |
| effects | `node_effects` | 562-579 | the Unit table and one total-effect fit's design | as above, plus the fit's design in one chunk (3 x 49, `streamed_fits.py:618-633`), since the test never shrinks `CHUNK_VALUES` | pure: as above; test: small chunks |
| effects | `run_plan_proposal` | 230 | the columns it counts | the key's text (92 decode, 66 Index, `run_plan.py:757`) | pure: count Units from codes |

Every other step of the three Workflows grows under 165 bytes a row in these runs
(describe's under 150, explore's held steps under 165, effects' `adjustment_sets` and
`robustness` not at all). The numbers in the tests' comments match these but for explore's
`distributions`, which the comment gives as about 460: it measures 246-257 at `c4b3c71`.

### Whether each can stream, sample, or neither

- **Weekly charts.** A chart reads only each week's count, sum and mean, which could be summed
  chunk by chunk through `read.raw_chunks` or the cached column. That is not pure: chunked
  sums add in a different order, so a mean can move in its last bit, which the byte check
  calls a result change (D08). The day-number fix holds the columns whole, as the step does
  today, at 79 bytes a row, well within the bound, and moves nothing. Choose it.
- **Unit keys.** Nothing to stream: the codes are already in the column file, mapped and not
  counted. Reading them in place of the text is pure as long as the Units are numbered as
  today, and explore numbers them two ways. The model rows (`suite_models.model_rows_of`)
  and the test grid's Pairs (`suite_tests._unit_key_numbers_of`) number them by code; the
  interaction tests (`interactions._units_from_key`) and the time-to-event scores
  (`steps_explore_models`, `np.asarray(columns[unit])`) hand the key's text to
  `intervals.unit_codes_of`, which numbers them in sorted text order. A resample draws Unit
  numbers, so each consumer must keep its own order. The pure fix reads the codes and, for
  the text-order consumers, each level's rank in sorted text order, read once from the levels
  file and kept as whole numbers, the text let go before the step's work. **The option for the
  user:** number the Units by code everywhere. It is simpler (no text ranks) but moves the
  interaction tests' and the time-to-event scores' intervals and p-values, so it is a result
  change (D07: `CHANGES.md`, and the version 0.5.0). Ticket 20 builds the pure fix and names
  the option. effects numbers its Units in the order its Nodes first name them, which shared
  codes keep.
- **The effects Unit table.** It is whole by nature: each estimate's model reads every
  Node's columns side by side, one row per Unit, joined across datasets by Unit. It cannot
  stream through `read.raw_chunks`. A stated sample of Units would bound it but moves every
  estimate (a result change, D07), and the codes fix brings it near the bound without one.
- **explore's models.** `ModelRows` shares each numeric Predictor's array with the opened
  column (0 bytes a row for each Predictor more, `model_rows_width_probe.py`), the fits
  already stream (`streamed_fits`), and the sampled fits already read a stated sample. What
  grows beyond the key is one array per generated or interaction feature: whole by nature
  while the step fits on them. No sample is needed.
- **Segments and confirmation.** Their resample batches are already bounded by
  `WEIGHT_CELLS`. Nothing to change in the Toolbox.

### The seed rule

No fix here draws by chunk ([D09](../decisions.md#d09---random-draws-dont-depend-on-chunks)).
Shrinking `WEIGHT_CELLS` in a test changes how many resamples a batch holds, not the draws:
each resample draws its Units in turn from one generator, so the same seed gives the same
resamples in any batch size.

## The memory test

`tests/toolbox/test_memory_budget.py` runs about 7,500 orders by 40 columns. **It cannot bound
these steps, and should not be grown to.** A step that grows 500 bytes a row holds about
3.6 MiB of row-grown memory there, against a 1 GiB step limit and a 2 GiB process limit: its
growth with the rows is invisible at that size, and a run large enough to show it is the
million-row run D05 rules out. What the test does hold is the memory that grows with width,
terms, models and Proposals, which a narrow scaling test can't reach.

Together they bound a million rows by projection: a step's peak there is about its peak in
the memory test plus its bytes a row more times a million. At the bound, 256 bytes a row is
244 MiB more. Today the worst steps project to about 450 MiB (`weekly_charts`) and 550 MiB
(effects' `node_effects`) more, within the 1 GiB but past the standard; after the fixes every
step is held under the bound and the exemption lists go:
`test_steps_explore.py`'s `GROWS_PAST_COLUMN_COPIES`, `test_steps_describe.py`'s
`GROWS_PAST_THE_BOUND`, `test_steps_effects.py`'s `HOLDS_THE_UNIT_TABLE`. The memory test's
docstring names these steps as findings for 0.5; each fix keeps it true.

One gap stays: neither test grows width and rows together. The scaling tests read three
Predictors. `ModelRows` doesn't copy a numeric Predictor, so the models step's width is
mostly its generated features, one row-length array each. A run of 40 columns and 125 terms
would hold more of those than the scaling test's few. The streamed fits bound the design,
but a check that the generated features are made and let go one at a time is for the
profiling work (05), not this ticket.

## The tickets

One task ticket per Workflow with pure fixes, each held by the byte check:

- [19 describe's weekly charts by day number](../issues/19-weekly-charts-by-day-number.md):
  `suite_control_charts.weekly_chart_of`, which also fixes explore's `distributions`.
- [20 explore's Unit key as its codes](../issues/20-explore-unit-keys-as-codes.md): the one
  reader of a Unit key's codes, explore's model rows and both Run plans, the test's capped
  resample batch, and explore's exemption list.
- [21 effects' Unit table by codes](../issues/21-effects-unit-table-by-codes.md): Unit keys as
  shared codes, the table built once, the test's small chunks.

## Reproducing

From the repo's folder on `research/07-memory-at-size`, with the venv's Python:

```sh
sh research/07/probe.sh describe <scratch folder>   # also explore, effects (about 15, 45, 5 minutes)
.venv/Scripts/python research/07/weekly_chart_probe.py
.venv/Scripts/python research/07/unit_key_probe.py <scratch folder>
.venv/Scripts/python research/07/resample_batch_probe.py
.venv/Scripts/python research/07/model_rows_width_probe.py
```

`peak_probe.py` is a pytest plugin. It traces each step's piece 12 frames deep, and a watching
thread takes a snapshot each time the traced memory passes its last one by a twentieth. The
thread is the probe's own; the Toolbox and its tests stay single-threaded
([D06](../decisions.md#d06---no-threading)). The probe slows explore enough that the search
warns it passed its two-minute budget, so `probe.sh` lets that warning through. The plain
scaling tests (`pytest --full -n 0 -rP` on the three tests) gave the bytes a row more above,
and the probe's own peaks agree with them to within a few bytes a row (explore's `models`:
324 under the probe, 309-346 plain).
