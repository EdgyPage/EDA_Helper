# 22: Each batch of Unit resamples drawn in one call

Type: task
Status: open
Blocked by: -

## What to build

From [05's findings](../research/05-profiling.md). A pure speed-up: every output stays the
same, held by the byte check ([D08](../decisions.md#d08---the-byte-check-is-the-gate)).

- **Why it costs.** Every Unit-resampled interval (`intervals.unit_resampled_intervals_of`)
  draws its 2,000 resamples one at a time: `intervals.unit_count_batches` calls
  `_units_drawn` (one `rng.integers` call) and `np.bincount` once per resample, about 20 ms of
  Python per interval whatever its Unit count. Explore's Segment tables make an interval for
  every measure of every Segment of every compared model: at 2,504 orders (scale 0.05),
  20,679 Segment rows, 40.5 million `_units_drawn` calls in one sitting. Measured without a
  profiler (`research/05/probe_segments.py`), `segments_and_leads` took 830 s, 251 s with the
  draws made one call per batch: 3.3 times quicker, every result the same to the byte.
- **The change.** `unit_count_batches` draws each batch's Units with one
  `rng.integers(0, units, (resamples, units))` call and counts them with one `np.bincount`
  over the batch (each resample's draws lifted by its row times the Unit count), giving the
  same `int32` batches. The same numbers come out because numpy's PCG64 keeps its spare 32
  bits between calls, so one call of `r * u` draws is the same stream as `r` calls of `u`
  (`research/05/unit_draws.py` checks Unit counts from 2 to 20,000 and three seeds, byte for
  byte).
- **Where one call is slower.** Above about 1,000 Units the one-call count is slower (0.7
  to 0.8 times at 6,000 to 20,000 Units: the large flattened `bincount`). Keep the
  per-resample path there, or count a large batch's rows one resample at a time from the one
  draw; the rule picks by Unit count and must give the same bytes either way.
- `estimate_with_unit_interval_of` and `unit_resampled_interval` draw through `_units_drawn`
  one resample at a time for rows, not counts; leave them unless the same rule applies
  without a change of numbers.

## Files

- `eda_helper/intervals.py` (`unit_count_batches`, `_units_drawn`).
- `tests/toolbox/test_intervals.py`: the batches equal the per-resample draws, byte for byte,
  at Unit counts on both sides of the switch and for several seeds and draw counts.
- This ticket.

## Done when

- The byte check (`tools/byte_check.py check <base>`) passes against the ticket's base: no
  output moves.
- A scaling test, or the ticket's Answer, shows a Segment table's seconds before and after
  at the profile's three order counts.

## Comments

- The seconds above were measured with other work on the machine; the counts and the 3.3
  times are the evidence, not the seconds.
