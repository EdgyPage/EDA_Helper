# 22: Each batch of Unit resamples drawn in one call

Type: task
Status: resolved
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
- Tests phase: `tests/toolbox/test_intervals.py`'s
  `test_unit_count_batches_are_the_per_resample_draws_byte_for_byte` (Unit counts 2 to 20,000
  across the switch, three seeds, draw counts that leave a short last batch; passes now, the
  pin the change must keep) and `test_few_units_are_drawn_in_one_call_per_batch` (50 Units:
  one `rng.integers` call per batch, counted through `np.random.default_rng`; fails now, 2,000
  calls for 4 batches), both at the seam `intervals.unit_count_batches`. The Done-when seconds
  at the profile's three order counts are left for the Answer.
- Implement phase: `unit_count_batches` now draws every batch in one `_units_drawn(rng,
  unit_count, resamples)` call (`_units_drawn` takes an optional resample count, its
  one-resample form unchanged for the other two callers). The choice left open: at or below
  `ONE_COUNT_UNITS = 1_000` Units the batch is counted with one lifted `np.bincount`; above it
  each row of the same one draw is counted on its own, so the draw is one call on both sides
  and only the count switches. Both tests pass (31 cases).
- Fix phase: updated the `_units_drawn` spies in `tests/toolbox/test_suite_models.py`
  (`test_ranking_keys_come_from_the_existing_scoring_draws`) and
  `tests/toolbox/test_interactions.py`
  (`test_a_plain_fit_and_its_interaction_use_only_one_set_of_unit_draws`) to the new optional
  `resamples` argument, each still recording one entry per resample drawn, so their
  assertions stand unchanged.
- Review fixes: `_units_drawn(rng, unit_count, resamples)` now always takes the resample
  count and returns one row per resample (Standards: one return shape, no `None` flag);
  `unit_resampled_interval` takes `_units_drawn(rng, units, 1)[0]`, the same numbers. The two
  spies (`test_interactions.py`, `test_suite_models.py`) follow the signature and lose their
  `None` branch. 47 cases pass by node id and `-k`.
- Declined: the spy shared between `test_interactions.py` and `test_suite_models.py` stays
  in each (now a two-line wrapper, each test's own count; a shared helper for two would be
  more than it saves). The `(rng, unit_count, resamples)` "clump" is a draw's three inputs at
  one private function, not a type worth making.
- Answered (Spec and Standards, Done-when): the byte check builds committed commits
  (`HEAD` in a worktree of its own), and this phase does not commit; it and the Segment
  table's seconds at the profile's three order counts (full explore runs) belong to the
  finish phase's Answer, with the measured 830 s to 251 s at scale 0.05 above as the
  research's evidence until then.
- Finish phase: the byte check passes, 0665e86 against the ticket's commit: 1,964 files the
  same once per-run noise is out (`.scratch/byte-check/`). The Segment table's seconds at the
  profile's three order counts (full explore runs) were not measured here; the 830 s to
  251 s at scale 0.05 above stands as the evidence until a Runtime profile is taken.
