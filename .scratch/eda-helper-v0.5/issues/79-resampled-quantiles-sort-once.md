# 79: A resampled quantile sorts its values once

Type: task
Status: open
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
