# 25: The resampled AUC counted in whole numbers

Type: task
Status: resolved
Blocked by: 23

## What to build

From [05's findings](../research/05-profiling.md). A pure speed-up: every output stays the
same, held by the byte check ([D08](../decisions.md#d08---the-byte-check-is-the-gate)).

- **Why it costs.** A yes/no Target's AUC on Unit resamples
  (`segments._resampled_yes_no_measures_of`) is the costliest statistic per resample and
  row: 143 to 175 ns per resample-row against 30 to 41 for a resampled median
  (`research/05/auc_variant.py`). It is read for every yes/no Segment row and every
  permutation-importance interval of a yes/no Target, where the importance reads only the
  AUC but `understanding._Validation.score_for` builds every yes/no measure
  (`error_statistics_of`: calibration and the large-miss share too) on each batch. At 2,504
  orders the late Target's importance took 23 to 30 s a fit against 2 to 14 for the other
  Targets' (`research/05/probe_importance.py`), nearly all of it intervals.
- **The change.** Unweighted (no Split weights), every count in the AUC is a whole number and
  every tied half-pair a half, so any order of summing gives the same float: count in
  `int32`/`int64`, skip `np.add.reduceat` when no two chances tie, and sum twice the pairs in
  whole numbers before halving. `research/05/auc_variant.py` gives the same bytes on ties,
  Units of several rows and 562 to 10,000 rows, 1.3 to 1.8 times quicker. The weighted form
  stays as it is.
- The importance's AUC reads the AUC alone, not the other yes/no measures it throws away.

## Files

- `eda_helper/segments.py` (`_resampled_yes_no_measures_of`, `error_statistics_of`),
  `eda_helper/understanding.py` (`_Validation.score_for`).
- `tests/toolbox/test_segments.py`, `test_understanding.py`: the AUCs equal today's, byte for
  byte, with and without ties, one and several rows per Unit, and a resample with no yes or
  no rows.
- This ticket.

## Done when

- The byte check passes against the ticket's base.

## Comments

- Shares `segments.py` with 23 and `understanding.py` with 26; it goes after 23, and 26
  after it.
- Tests phase: `test_segments.py`'s `test_the_resampled_auc_counted_in_whole_numbers_gives_the_float_sum_s_bytes` (562/2,504/10,000 rows, 1 and 4 rows per Unit, with and without ties), `test_a_resample_with_no_yes_or_no_rows_has_no_auc` and `test_the_weighted_resampled_auc_keeps_its_float_sums` hold a new public seam `segments.resampled_auc_of(actual, predicted, units, weights=None)` (a function of a batch's Unit counts giving each resample's AUC) and `error_statistics_of`'s `"auc"` to today's float-summed bytes (`_float_summed_aucs`, a frozen copy of the base's sum); `test_understanding.py`'s `test_the_importance_s_auc_reads_the_auc_alone` holds `_Validation.score_for` for `"auc"` to that function's bytes without calling `error_statistics_of`.
- Implement phase: `segments.resampled_auc_of` (checks rows as `error_statistics_of` does) wraps a private `_resampled_aucs_of`, which `_resampled_yes_no_measures_of` now uses too. Unweighted, it counts in `int64` (the counts cast once), skips `np.add.reduceat` when no two chances tie, sums twice the in-order pairs as whole numbers and halves once; the weighted path keeps today's float sums. `understanding._Validation.score_for("auc")` returns `resampled_auc_of` directly, so `understanding` no longer imports `error_statistics_of`. The byte check is the finish phase's.
- Review fixes: Standards 1 and 2 fixed: `_resampled_aucs_of` has one body for both paths, the weighted one counting in `float64` and taking the no-tie shortcut too, with twice the pairs summed and halved once (exact in floats, so the weighted bytes hold, as `test_the_weighted_resampled_auc_keeps_its_float_sums` checks); the weights' `None` is tested once per call. Standards 3 and Spec (b) answered: the public `segments.resampled_auc_of` is the seam the tests phase named in these Comments. Standards 4 answered: `error_measures_of` reaches its rows through `error_statistics_of`, and both it and `resampled_auc_of` call `_check_rows` the same way (`resampled_auc_of` with `yes_no=True`). Standards' table question fixed: the row below waits for the release check, as the table's rule for a running build says. Spec (a): the byte check stays the finish phase's.
- Finish: the byte check passes against the base, 0117ba5 against fb19e48 (the implementation before this line was added): 1964 files the same once per-run noise is out ([result](../../byte-check/0117ba5-fb19e48.md)).

Rows for the one-function table:

| A yes/no Segment's AUC alone on a batch of Unit resamples, for a caller that reads no other measure | `segments.resampled_auc_of` (0.5's 25) |
