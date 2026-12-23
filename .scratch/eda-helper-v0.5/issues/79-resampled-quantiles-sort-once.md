# 79: A resampled quantile sorts its values once

Type: task
Status: resolved
Blocked by: 53

## What to build

`intervals.resampled_quantiles_of` sorts the same values again for every batch of resamples, and
takes each value's Unit in that order again. 53 measured comparing a number Target's models at about
2.0 s for 250,000 Validation rows and 7.0 s for 500,000: more than 3 times for twice the rows.
**No result change** ([D07](../decisions.md#d07---a-speed-up-should-move-no-number)).

- Prepare the values once, before the batches: their order, the sorted values and each one's Unit.
  Each batch reads that. Keep one way to ask for a resampled quantile, and change every caller to it.
- Then find what still grows faster than the rows, by counts and by a profile at small sizes
  ([D05](../decisions.md#d05---optimize-at-low-row-counts)). A batch whose resamples by rows outgrow
  the processor's cache is one likely cause: size the batch by bytes, as other blocks here are.
- Look for the same shape beside it, a sort or a grouping made again for each batch or model on the
  same rows, in `intervals.py`, `segments.py` and `conformal.py`, and fix each the same way.

## Files

- `eda_helper/intervals.py`, `segments.py`, `conformal.py` and the callers of
  `resampled_quantiles_of`. In `steps_explore_models.py` and `suite_models.py` change only the call.
- `tests/toolbox/test_intervals.py`, `test_segments.py`, `test_conformal.py` and their scaling tests.
- `tests/toolbox/performance.md` if it names the function, and this ticket.

## Done when

- The quantiles are equal to the base's, bit for bit, weighted and not, with ties and one-row Units.
- The scaling test holds a number Target's paired comparison to its bound for twice the rows, at the
  scaling tests' sizes.
- The byte check is the same. The ticket gives the time before and after at two sizes.

## Comments

- 2026-12-23, maintainer. Built beside 56 and 62, which own the search and importance.
- Tests phase. The seam: `intervals.resampled_quantiles_of(values, unit_codes, probabilities, *,
  row_weights=None)` prepares once and returns a function of a batch's `unit_counts`, giving the
  same list of arrays as before. `test_intervals.py`: `..._prepared_once_are_the_base_s_bit_for_bit`
  (ties, one-row Units, weighted and not), `test_a_batch_of_resampled_quantiles_sorts_nothing`, and
  four earlier tests moved to the new call. `test_segments.py`:
  `..._sorted_and_grouped_once_whatever_the_batches`, `..._sorted_and_grouped_once_for_every_model`
  (`segment_tables_of` sorts the actual values and groups the Units again for each model), and
  `test_a_number_target_s_paired_comparison_scales_as_rows_double` (scaling, 40 resamples,
  `scaling.ROWS`). At the base it took 2.54 s then 11.47 s unweighted (4.51 times), and 4.21 s then
  14.75 s weighted (3.50 times); the bound is 2.5. `conformal.py` gets no test: it groups each
  Segment's rows once, before its batches, and its batches read only sums by Unit.
- Implement phase. `resampled_quantiles_of` sorts once and returns the batch function; its callers
  (`segments.py`, `understanding.py`, `capability.py`) prepare before their batches. Beside it,
  `segments._error_statistics_by_model_of` groups the Units and sorts the actual values once for
  every model, and measures each batch's distance from the actual median once too;
  `error_statistics_of` is its one-model case, so `steps_explore_models.py` and `suite_models.py`
  needed no change. `conformal.py` holds no repeated sort or grouping: no change. A paired
  comparison of a number Target at 40 resamples, before then after: 3.22 s to 1.02 s at 250,000
  rows and 11.98 s to 2.06 s at 500,000; weighted, 4.17 s to 1.74 s and 13.79 s to 3.66 s. The
  scaling test grew 2.11 times unweighted and 2.01 weighted. By profile the gathers, sums and
  sorts each about double with the rows. `WEIGHT_CELLS` stays: batches of 2**17 to 2**21 cells
  gave no steady gain at 62,500, 250,000 or 500,000 rows. On small synthetic rows (ties, one-row
  Units, weighted, yes/no, two models' Segment tables, interaction misses) the base and this give
  equal values. The byte check compares commits, so it is left for after the commit.
- Fix phase. `segments.py`'s two lambdas are named functions and its two-`for` comprehension a
  loop, as `standards.md` asks. In the tests phase's `_sorts_of`, `np.argsort` and `np.unique` are
  named outright instead of read with `getattr`, which the offline policy refuses as dynamic code;
  what it records and what the tests assert are the same.
- Review fixes. Standards 1 held: a Segment's models each kept their ordered misses for the whole
  pass. `_table_rows` now measures them a group at a time, at most `MODEL_ROWS_AT_ONCE` (2**20)
  models times rows, each group on the same seeded resamples drawn again. New tests:
  `..._the_same_whatever_models_are_measured_at_once` (exact, number and yes/no) and
  `test_segment_tables_keep_peak_flat_as_models_double` (scaling, 4 to 8 models).
- Standards 2, measured: one Segment's tables at 40 resamples (traced peak in MiB, one timing).

  | rows, models | base | every model at once | in groups (kept) |
  | --- | --- | --- | --- |
  | 250,000, 4 | 55, 5.4 s | 77, 1.2 s | 77, 1.2 s |
  | 250,000, 8 | 80, 10.8 s | 118, 2.1 s | 77, 2.4 s |
  | 250,000, 16 | 131, 21.3 s | 201, 3.6 s | 77, 5.3 s |
  | 500,000, 4 | 90, 19.3 s | 134, 2.3 s | 93, 3.3 s |
  | 500,000, 8 | 140, 37.3 s | 217, 3.7 s | 93, 6.0 s |

  A paired comparison, always two models, peaks at 53 MiB at 250,000 rows and 86 at 500,000 (base
  33 and 46): about 140 bytes for each row more, the price of sorting once.
- Names: `measures_by_model` is `statistics_by_model`, the chooser `resampled_measures_of`, and the
  tests' `_two_models_misses` is `_two_models_rows`.
- Declined, the shared ending of the number and yes/no functions: it is a few plain lines, and one
  function for both would hand the yes/no measures a spread they never read.
- Declined, Spec 2: a paired comparison sorts the actual values and groups the Units once per
  model, twice in all whatever the batches, and `comparing.py` is outside Files.
- Spec 1 stays open: the byte check compares commits, so it runs after the commit and its result
  is cited here before the ticket closes.
- Spec's dense codes: `capability._groups_of` numbers its groups by `np.unique`'s inverse,
  `unit_codes_of` or `np.arange`, so every code from 0 is present.
- Finish phase. The suite passed, and no edit was made outside Files. Not done here: the byte
  check, which compares commits and so follows this one. That "Done when" line is unproven until
  the maintainer runs it and cites its result here.

The byte check, `d920f2a` against `7c0d818` ([result](../../byte-check/d920f2a-7c0d818.md)): all
2,966 files the same.
