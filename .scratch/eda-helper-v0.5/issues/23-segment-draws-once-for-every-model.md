# 23: Each Segment's resamples drawn once for every model compared

Type: task
Status: resolved
Blocked by: 22

## What to build

From [05's findings](../research/05-profiling.md). A pure speed-up: every output stays the
same, held by the byte check ([D08](../decisions.md#d08---the-byte-check-is-the-gate)).

- **Why it repeats.** `steps_explore_segments._segments_of` builds one Segment table per
  compared model (`segments.segment_table_of`, every model but the 90th-percentile quantile
  regression, about 28 for a number Target), and each table's row for a Segment draws that
  Segment's Unit resamples again (`_table_row`, `error_measures_of`, seeded by the one
  `SEED`). The draws depend only on the Segment's Units, its rows and the seed, so every
  model's row for a Segment draws the same resamples: at 2,504 orders, 3,782 interval calls
  for order_value drew 38 distinct sets of resamples (`research/05/probe_segments.py`).
- **The change.** Build a view's tables Segment by Segment: draw each Segment's batches once
  and measure every compared model's statistics on each batch before the next, then
  assemble each model's table as today (its rows, gaps, ranks, order and readings). Memory
  holds one batch and one value per model, statistic and resample, as each interval does
  now.
- **What it buys.** With 22's one-call draws, keeping each Segment's draws took the step
  from 251 s to 210 s at 2,504 orders (830 s before 22), every result the same to the byte.
  The share grows with the Unit count, where 22's one-call draws stop helping and the draws
  themselves are the cost: one Segment's 2,000 resamples of 10,000 Units are 20 million
  draws, made once rather than 28 times.

## Files

- `eda_helper/segments.py` (`segment_table_of`, `_table_row`, `error_measures_of`): a form
  that takes several models' predictions for the same Segments.
- `eda_helper/steps_explore_segments.py` (`_segments_of`) and
  `eda_helper/steps_explore_confirmation.py` (`_segments_again`, which builds the same tables
  on the Confirmation part).
- `tests/toolbox/test_segments.py`, `test_steps_explore.py`: the tables equal one model at a
  time, byte for byte.
- This ticket.

## Done when

- The byte check passes against the ticket's base.
- A test counts each Segment's draws: once per view, whatever the models compared.

## Comments

- Shares `segments.py` with 25; 25 waits for this one.
- Tests phase: `tests/toolbox/test_segments.py`'s `test_every_model_s_table_built_together_equals_its_table_built_alone`, `test_a_confirmation_table_built_together_names_its_part_as_one_built_alone` and `test_each_segment_s_resamples_are_drawn_once_whatever_the_models_compared`, and `tests/toolbox/test_steps_explore.py`'s `test_the_segments_step_draws_each_segment_s_resamples_once_for_every_model_compared`, pin the new seam `segments.segment_tables_of(segments, actual, predictions: {model: predicted}, units, periods, *, yes_no, seed, level, smallest_difference=None, part="Validation") -> {model: table}` (in `predictions`' order, each table equal to `segment_table_of`'s, exactly) and that `steps_explore_segments._segments_of` calls it by that name; draws are counted as resamples through `intervals._units_drawn`, so any batching passes.
- Implement phase: `segments.segment_tables_of` builds every model's table Segment by Segment; `_error_measures_by_model_of` merges each model's `error_statistics_of` into one statistics function keyed (model, measure) and hands it to `intervals.estimates_with_unit_intervals_of`, so each Segment's batches are drawn once and every model read from each batch. `segment_table_of` is now its one-model call, and `_finished_table` holds the gaps, ranks, order and readings it did. `_segments_of` and the Confirmation `later_tables` in `_segments_again` call it; `_segments_again`'s one-model `scored` table keeps `segment_table_of`. Open choice: `error_measures_of` stays the one-model public form (with `weights`) its other callers use, and the many-model form stays private to `segments.py`.
- Review fixes: `_finished_table` is now `_segment_table_from_rows`, the inner `every_model_of`/`every` are `statistics_of_every_model`/`by_model_and_measure`, `segment_table_of`'s `"model"` key has a comment, and the step test's positional 8-tuple is a `BuiltTables` dataclass.
- Declined (Standards, test duplication): the step test's draw counter repeats `test_segments.py`'s `resamples_drawn_by`. Its one home would be a helper module under `tests/toolbox/`, which is outside Files, and test modules here don't import each other. Left for the maintainer.
- Declined (Standards, Data Clumps and the (model, measure) tuple): these were in the code before the ticket and stay private to `segments.py`. A value object would be a refactor of its own.
- Answered (Spec, byte check): `tools/byte_check.py` builds commits, so it can run only once this ticket is committed. The finish phase runs `check 98f62a9` and cites the result here.
- Follow-up for the maintainer (Spec): `steps_periods.py` (about line 651) still builds `{model: segments.segment_table_of(...)}` one model at a time, so it draws each Segment's resamples once per model. It is outside this ticket's Files; `segment_tables_of` would serve it.
- Byte check (finish): `tools/byte_check.py check 98f62a9` against this commit: 1 of 1964 files differs once per-run noise is out, `effects/run-effects-staffing-1/overview.html`'s notice "HTML pages total 0.4597 MiB" against "0.4596 MiB". Every page is otherwise equal with the noise out, so the total moves only by the lengths of the seconds and memory the pages hold, the noise `html_bytes` already names; the check's NOISE doesn't yet cover the MiB notice. Left for the maintainer: a "sizes of the noise" pattern for that notice in `tools/byte_check.py`, outside Files.
