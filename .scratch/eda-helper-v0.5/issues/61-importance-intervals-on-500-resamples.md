# 61: Permutation importance's intervals on 500 resamples

Type: task
Status: resolved
Blocked by: 26

## What to build

[D29](../decisions.md#d29---06s-choices-importance-segment-tables-the-budget-convergence).
Permutation importance's intervals (`understanding._importance_of`) draw 500 Unit resamples, not
2,000; the Model card and the importance table state the count. 05: intervals are most of
importance's cost, which is explore's largest. A result change (D07): the intervals' ends move.

## Files

- `eda_helper/understanding.py` (the resample count, one named constant),
  `intervals.py` (the shared Unit resampler), `model_cards.py` and
  `report_explore_cards.py` (the saved count, the importance table caption and Model card).
- `tests/toolbox/test_understanding.py`, `test_intervals.py`, `test_model_cards.py`
  and `test_report_explore.py` as needed to hold the count and its wording.
- `CHANGES.md` (0.5.0): "Permutation importance's intervals use 500 resamples, not 2,000:
  about four times faster; their ends can move slightly."
- This ticket.

## Done when

- The count is one constant, stated where the intervals are read.
- The byte check against the base: every difference is an importance interval's end or the
  stated count, and the ticket lists them.
- The scaling test for importance runs (`tools/run_tests.py scaling`, that test).

## Comments

- Maintainer. Draw 500 at every supported confidence level for permutation importance.
  Keep the suite's smaller resample counts in its short walks and report the actual
  count. Keep every other use of Unit resampling unchanged, including interaction
  draws and learning curves. Reuse the Unit interval functions. Read the count back
  from the Model card when rendering. An older card lacking that field, a refused
  fit and a single Unit cannot be described as having measured 500 draws. Keep their
  evidence honest. The guide's existing wording about resampling whole Units stands.
- Tests. `test_only_importance_uses_500_unit_resamples` counts draws and checks seeds and estimates on 80 rows at 95%, 99% and 99.9% confidence, with learning curves and interaction requests as controls. `test_a_model_card_saves_only_the_importance_resamples_drawn` and `test_the_importance_table_reads_the_saved_unit_resample_count` check the saved evidence and Report on 100 rows, including a 20-draw walk. All five cases failed on the old counts or missing counts.
- Implementation. Both Unit interval functions share one batch calculation. Importance uses the smaller of `IMPORTANCE_RESAMPLES` and the level's draw count, saves zero when there is nothing to resample and shows the saved count on the Model card. Older cards keep their interval wording wherever they have intervals. All five new cases passed.
- Standards. The caption uses `wording.count_of` for the number of Unit resamples drawn per Predictor or group. A blank interval means at least one resample lacked a score change. For AUC the caption explains that both a yes and a no are needed.
- Standards. A new logit test with two Validation Units, one yes and one no, failed on the old caption. It now passes alongside the 20- and 500-draw caption test. Ruff passed on the two changed Python files.
- Standards. Kept `usual`, `measured` and `counted` in the tests-phase snapshot unchanged as directed for this phase. The parameter holds the level's default, and the test unpacks each measured pair as seed and count.
- Spec. The reviewers found no missing behavior or weakened tests. At 95% confidence 500 draws are a quarter of 2,000. `CHANGES.md` gives that work count because no measured elapsed-time ratio supports a fourfold speedup. The five shuffles still run.
- Maintainer. Ticket 66 owns the Statistics guide wording on 500 draws and precision at high confidence. The finish will record the scaling and byte checks, including any changes to “leans on” sentences when interval ends cross zero.
- [Beginner reader’s report](../reports/61-beginner-reader.md). The docstrings point to the importance and interaction resample counts and explain how a customer's rows stay together. The caption explains how a resample can lack an outcome even when Validation has both. `CHANGES.md` explains why a single resample can move either limit at 99.9% confidence and flags a limit near zero.
- Finish. Saved the reader report under `reports/` and the byte check record under `.scratch/byte-check/`.

### Rows for the one-function table

| Task | The one function |
|---|---|
| Measuring several statistics in batches on exactly the chosen number of whole-Unit resamples and returning their percentile intervals | `intervals._unit_intervals_of` (0.5's 61), shared by `intervals.unit_resampled_intervals_of` (a minimum draw count) and `intervals.estimates_with_unit_intervals_of` (estimates and an optional exact draw count) |

## Answer

`695240d` implements D29. Permutation importance draws 500 whole-Unit resamples per
Predictor or group at every supported confidence level. The Model card saves the count
and states it above the table. D07's result change is in the 0.5.0 notes (D30).
Interval limits can move, which can change a "leans on" sentence when a lower limit
crosses zero. Both reviews and the [beginner reader's findings](../reports/61-beginner-reader.md)
are answered above. Ticket 66 covers the Statistics guide.

### Byte check

`.venv/Scripts/python tools/byte_check.py check 058058f` compared all seven Workflows
at the base and at `695240d`.
The [D08 record lists all 45 differences](../../byte-check/058058f-695240d.md)
among 1,930 files. All were in Explore. Both short walks used 20 draws.

- The run and its Report each saved 22 Model cards in their Data packets.
  All 44 JSON files gained `importances.resamples`. The four baselines have empty tables and recorded zero.
  The other 18 cards recorded 20 draws each.
- The Report's `library.html` states that count in 18 importance captions and explains
  that the same Units are used before and after shuffling.

Rebuilding both commits with the byte check's `build` and `compare` steps reproduced
the list. Removing just the added count line in each JSON file and restoring the
18 old captions made the full texts match after the usual per-run noise was removed.
All 480 importance rows across the 22 cards matched, including both interval limits.
No "leans on" sentence changed. The other six Workflows matched throughout.

### Tests and scaling

All five focused cases failed before the change and passed after it. At 95%, 99%
and 99.9% confidence the test counted 500 draws for each of two Predictors and
their group, with the same seeds and score drops. Learning curves kept the level's
2,000, 5,000 and 25,000 draws. Interactions could still request more. Both caption
tests passed, including the missing AUC interval.

Nearby checks had 8,976 passes and six skips. The standard suite had 10,178 passes
and seven skips. The nearby slow tests and Explore end-to-end walks with
`--full --slow-only -m 'not scaling'` had 38 passes and one skip.

The three importance checks below passed. To reproduce them, run
`.venv/Scripts/python -m pytest tests/toolbox/test_understanding.py --full -n 0 -rP`
with `-k "importance_reuse_scales or importance_runtime_grows or importance_peak_memory"`.
They use 40 Units, 40 resamples and a prediction function that reads only the first Predictor.

- `test_importance_reuse_scales_with_rows_and_width` took 1.61× as long from 2,000 to
  4,000 Validation rows with four Predictors and 1.91× from four to eight Predictors
  with 2,000 rows. At 4,000 rows and 16 Predictors, widening a cluster from eight
  to 16 took 1.17× as long. Both peak allocation checks stayed within 1.5×.
- `test_importance_runtime_grows_with_width_and_rows_separately` took 1.50× as long
  doubling the same Predictor count and 1.73× doubling the same row count.
- `test_importance_peak_memory_stays_flat_as_width_doubles` stayed within 1.5× peak
  allocation from 24 to 48 Predictors on 8,000 Validation rows.
