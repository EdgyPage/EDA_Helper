# 22: Quantile fits reach their answer, and noise is no component

Type: task
Status: resolved
Blocked by: -

## What to build

What [D19](../decisions.md#d19---another-environment-is-a-warning-and-close-enough-is-good-enough-there) keeps of D10.
Both are faults on any computer, found by [07](../research/07-can-every-model-replay.md).

- **Quantile regression** stops short of its answer, at a place the last digit sets: up to 9% of a prediction between
  two processors. Solve it exactly, with a stated rule for ties. It moves the median and 90th-percentile models and
  the prediction intervals of every skewed Target.
- **A TF-IDF component with no spread** is rounding noise, published as a Predictor. Leave out one under a billionth of
  the first's. Check the kernel SVM's columns and kNN's components for the same.
- A **result change**, each named in `CHANGES.md`.

## Files

`suite_models.py`, `streamed_fits.py`, `text_features.py`, `conformal.py`, `reduction.py`, their tests and guide entries,
`CHANGES.md`.

## Done when

- Tests: the exact fit's loss is never above today's, on tied and skewed data; text with few words gives no noise
  component.
- Time and peak memory at the scaling tests' sizes, beside today's.

## Comments

- 2026-12-24, from 0.5's closing handoff. A prediction interval's quantile fit used all 100,000 of its solver's steps
  and didn't converge, on 1,285 rows on Linux with the newest libraries, where the others took under 300. The Toolbox
  then gives the plainer interval and says so. The exact fit should settle this one too: test it on Linux.
- 2026-12-25, tests phase. `test_suite_models.py`, through `model_rows_of`, a row's `fit` and `predictions_of`: a
  quantile fit reaches the linear program's least loss (within 1e-12) and never more than statsmodels', on skewed, tied
  and mostly-zero Targets; it is the same in any row order and any unit; a tie takes the same end at every level (either
  end passes). `test_conformal.py`, through `quantile_ends_of`: both ends converge on their least loss on 1,285 rows.
  `test_text_features.py`, through `fit_tfidf`: 2, 5 or 12 fixed notes give that many components.
  - The two older tests that matched statsmodels' coefficients to 1e-6 now ask for the least loss: the exact fit differs
    from them by up to 0.3%.
  - The two `tied` row-order cases pass today; they are guards. The rest fail for the missing behaviour. A throwaway
    exact solve in scratch passed every quantile test here.
  - The 100,000-step failure on Linux wasn't reproduced on Windows, so only CI's Linux jobs test it.
  - `test_a_solver_s_own_early_stop_is_not_put_down_to_the_limit[quantile_median-numeric]` patches `QuantReg.fit`. If the
    exact fit no longer calls it, the implementer moves that patch to the new solver.
  - Checked for the same noise. The kernel SVM's columns: on designs of few distinct rows, plain numbers and outliers, the
    smallest spread was at least 0.09 of the largest. kNN's components stop at 90% of the variance, so each kept one holds
    at least a tenth of the variance divided by the column count. Neither needs a change, so neither got a test.
  - Today's cost, `quantile_path_at` on Windows, once each: 250,000 rows by 4 Predictors 1.17 s, 500,000 by 4 1.22 s,
    250,000 by 8 2.41 s; the process peaked at 213, 226 and 227 MB, 8 to 14 MB above its size before. HiGHS's own memory
    doesn't show in `tracemalloc`, so read the process's peak for the exact fit.
- 2026-12-25, implement phase. `suite_models.least_loss_line_of` solves a quantile fit by its own simplex method, with
  statsmodels' standard errors worked out at the exact line. A tie goes to the line whose predictions sum to the most.
  Not SciPy's HiGHS: on 50,000 rows by 40 terms it added 216 to 322 MB (this adds about 64), took up to 21 s (this about
  5, statsmodels 1.5 to 11), and its simplex stopped 1e-11 above the least loss. 600 random small fits matched the linear
  program's least loss to 1e-9 in any row order.
  - `quantile_path_at` now, on Windows, once each: 250,000 rows by 4 Predictors 0.69 s, 500,000 by 4 0.69 s, 250,000 by 8
    1.64 s, adding 22, 19 and 58 MB to the process's peak (243, 255 and 286 MB). Both `quantile_path` scaling tests pass.
  - Where the middle half of the misses is all 0 (a mostly-zero Target), the standard errors' kernel width comes from the
    Target's spread, since statsmodels' rule gives 0 there.
  - The interval fits' memory estimate no longer counts statsmodels' step history, so a wide design can read more rows.
    The refusal's test halves its byte limit for it.
  - The kernel SVM's columns and kNN's components needed no change, so `reduction.py` and `streamed_fits.py` have none.
  - Outside Files: `test_steps_explore_quantiles.py` counts calls of the new solver, and now expects both interval ends
    fitted once. It wasn't run here, since it walks the full example. In `test_suite_models.py`, the patches of
    `QuantReg.fit` moved to the new solver. `eda_helper/guide.html` was regenerated.
- 2026-12-25, review fixes. This replaces the implement phase's times and memory for the solver.
  - Spec (c)1, fixed: where the summed predictions tie too, the line with the larger first coefficient that differs wins,
    which settles every tie. `test_lines_tied_on_loss_and_summed_predictions_give_one_answer_in_any_row_order` holds the
    reviewer's case and 30 coarse designs at three quantiles. A scratch run of up to 500 more matched the linear program.
  - Spec (b), fixed: `CHANGES.md` now says a long Predictor list's intervals can read more rows, and that a mostly-zero
    Target's coefficients can gain a standard error. The guide says why.
  - Spec (a)1 and (a)2, left open: the Linux case needs CI's Linux jobs, and `test_steps_explore_quantiles.py`'s edit
    still hasn't run. Check both before closing.
  - Standards 1 to 5, fixed, with the names and the nested `np.where`.
  - Standards 6, fixed with two scaling tests, run with `tools/run_tests.py scaling -n 0 -rP`:
    `test_a_wide_quantile_fit_at_most_2_5_times_as_long_doubling_the_rows_it_reads` (40 Predictors, both sizes under the
    50,000-row sample) and `test_cqr_s_fits_stay_within_their_memory_limit` (peak 78 MiB at 40 Predictors on 50,000 rows,
    113 MiB at 80 on a smaller sample, limit 128 MiB).
  - The first of those failed at 2.52 times, since each step sorted every row it crossed. A step now sorts the nearest 500
    first, and all of them only if it needs to; the steps are the same. It then measured 1.8 to 2.4 times, near the bound.
  - `quantile_path_at` now, fastest of three: 250,000 rows by 4 Predictors 0.24 s, 500,000 by 4 0.26 s, 250,000 by 8
    0.50 s. Doubling the Predictors measured 2.1 to 2.4 times.
  - One fit alone on 50,000 rows, once each: 0.75 s at 20 Predictors, 2.65 s at 40, 11.9 s at 80, adding 38, 61 and 107 MB
    by `tracemalloc`. So past 20 Predictors, doubling them takes 3.5 to 4.5 times as long, over the scaling tests' 2.5: the
    steps grow with the terms as well as each step's work. No test holds that.
  - The HiGHS comparison was a scratch run whose script wasn't kept, so take it as the reason for the choice, not as a
    baseline.
  - Smell declined: `_unrelated_columns_of` keeps dropping repeated terms and zeroing empty ones, because
    `_independent_sample_design` drops aliases only among generated terms. A Predictor that repeats another, or a fill's
    indicator that never varies, still reaches the solver.
  - Outside Files: `eda_helper/guide.html` was regenerated.
- 2026-12-25, wording phase. Beginner reader: `.scratch/eda-helper-v0.6/reports/22-beginner-reader.md`, saved verbatim
  but for the user's folder in its one absolute path, since git holds no local path.
  - Stop 1, in part: the guide says plainly how rounding stops the solver. That the Model card, shared by every model,
    means something else by "converges" is left for the user.
  - Stop 2: the second tie rule moved to Going further. How common ties are, and how much they matter, isn't measured.
  - Stops 3, 4, 5, 6, 7, 9 and 10, fixed; the note on a mostly-zero Target's standard errors moved up from Sources.
    Whether those errors are rougher isn't measured, so the entry doesn't say.
  - Stop 8, in part: "size" is explained. "Text that uses few words" is left for the user, with the four sentences the
    reader says claim too much, since each fix changes a claim.
  - Outside Files: `eda_helper/guide.html` was regenerated.
- 2026-12-25, finish phase. The whole suite passed on Windows, which includes `test_steps_explore_quantiles.py`, so Spec
  (a)2 is settled. Spec (a)1 is not: the interval fit that failed on Linux is tested there only when CI runs on the
  pushed merge. Read CI's Linux jobs then, and reopen this ticket if `test_conformal.py` fails.
