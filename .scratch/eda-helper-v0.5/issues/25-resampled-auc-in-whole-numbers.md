# 25: The resampled AUC counted in whole numbers

Type: task
Status: open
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
