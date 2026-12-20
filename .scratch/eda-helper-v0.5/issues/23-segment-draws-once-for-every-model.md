# 23: Each Segment's resamples drawn once for every model compared

Type: task
Status: open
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
