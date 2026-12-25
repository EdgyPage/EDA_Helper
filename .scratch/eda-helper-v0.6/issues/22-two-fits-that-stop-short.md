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
- 2026-12-25, maintainer's fixes. These replace the review fixes' times and memory for the solver.
  - Growth with Predictors, mended. The simplex steps grew with the terms (about 300 at 20 Predictors, 1,500 at 80), and
    each step's work grew too. The solver now starts with an interior point method (Frisch-Newton, with Mehrotra's
    correction), whose steps hardly grow, then finishes with the same simplex steps, usually none. The answer and both tie
    rules are the same. The random parts of the rows, and the sort of the nearest 500, are gone.
  - One fit on 50,000 rows, in seconds, the faster of two, on Windows. Each cell is the median, then the 90th percentile.
    "0.5" is statsmodels, called as 0.5 called it; "Before" is this ticket's simplex alone. All ran on the same made data.

    | Target | Predictors | 0.5 | Before | Now | Steps now |
    | --- | --- | --- | --- | --- | --- |
    | exponential | 20 | 2.80, 3.24 | 1.28, 0.95 | 0.46, 0.40 | 17, 17 |
    | exponential | 40 | 7.02, 4.68 | 4.07, 4.37 | 0.87, 0.82 | 17, 17 |
    | exponential | 80 | 10.54, 22.97 | 17.25, 15.25 | 1.68, 1.86 | 17, 19 |
    | long tail | 20 | 2.05, 7.12 | 1.05, 0.89 | 0.81, 0.81 | 31, 35 |
    | long tail | 40 | 7.33, 10.94 | 4.11, 4.02 | 1.02, 0.93 | 32, 25 |
    | long tail | 80 | 17.50, 18.50 | 17.37, 13.45 | 1.64, 1.82 | 26, 27 |
    | tied | 20 | 0.61, 22.86 | 0.97, 1.14 | 0.50, 0.48 | 23, 25 |
    | tied | 40 | 1.03, 25.05 | 4.80, 4.11 | 0.98, 1.02 | 34, 30 |
    | tied | 80 | 2.92, 34.11 | 16.20, 14.73 | 1.71, 1.62 | 32, 24 |
    | mostly 0 | 20 | 1.15, 5.06 | 1.88, 1.25 | 0.62, 0.49 | 32, 30 |
    | mostly 0 | 40 | 2.65, 24.15 | 5.57, 3.85 | 1.14, 0.94 | 40, 30 |
    | mostly 0 | 80 | 4.83, 28.41 | 18.94, 12.73 | 3.29, 2.25 | 53, 25 |

  - So the simplex alone was slower than 0.5 on some medians at 40 and 80 Predictors, up to 5.5 times. The solver now is
    faster than 0.5 in every case measured.
  - Peak memory of one fit by `tracemalloc` at 20, 40 and 80 Predictors: 17, 32 and 62 MB. It was 38, 61 and 107 MB before,
    and 17, 33 and 63 MB with statsmodels. The interval fits' whole path peaks at 49 MiB at 40 Predictors and 77 MiB at 80.
    Their estimate still counts five arrays, so no interval reads other rows than it did after the review fixes.
  - `quantile_path_at` with few Predictors, fastest of three: 250,000 rows by 4 Predictors 0.45 s, 500,000 by 4 0.49 s,
    250,000 by 8 0.53 s. At 4 Predictors that is slower than the simplex alone (0.24 and 0.26 s), and faster than 0.5
    (1.17 and 1.22 s).
  - Two scaling tests hold the growth. A step costs at most the rows times the terms squared, so doubling the terms takes at
    most 4 times as long if the steps don't grow: `test_a_wide_quantile_fit_at_most_4_times_as_long_doubling_its_predictors`
    (40 to 80; measured at 2.0 to 2.5 times) and `test_a_quantile_fit_s_steps_hardly_grow_with_its_predictors` (20 to 80; 16
    to 18 steps at the median, 21 to 22 at the 90th percentile; bound 1.5 times).
  - Found on the way and fixed: one very far outlier hid the other rows' misses as rounding, so the simplex alone went round
    in a circle to its limit. Each row's rounding is now judged by its own numbers, and a repeated line stops the fit as
    "by its solver". `test_how_far_an_outlier_lies_does_not_change_a_quantile_fit` fails on the solver before this.
  - About 42,000 random small fits (repeated, near-repeated, coarse and very skewed Predictors; tied, constant, exactly
    linear and outlying Targets) all converged, on the same line in another row order, with the old simplex's loss to
    rounding. The old simplex reached its limit on some. The script was a scratch one.
  - Reader stops 1 and 8, and the four sentences said to claim too much, fixed:

    | Where | Before | After |
    | --- | --- | --- |
    | Guide, stop 1 and claim 1 | The Toolbox solves the fit exactly: when it converges, no other line has a smaller loss (see Going further). | A fit converges when more steps would barely change it. Here that means that, to within rounding, no other line has a smaller loss on the rows the fit read, at most 50,000 (see Going further). |
    | Guide, stop 1 | The solver can stop early at its iteration limit, or where rounding error keeps it from finding its next line. | The solver can stop early at its iteration limit, or where rounding error keeps it from finding a better line or leads it back to one it has left. |
    | Guide, claim 2 | So the order of the rows never changes the answer. | So, for a fit that converged, the order of those rows changes the answer by no more than rounding. |
    | Guide, Going further | The solver, a form of the simplex method, goes from one such line to a better one, a row at a time, until none is better. | The solver works in two stages. The first, an interior point method, gets close to the best line in a few dozen steps, each a weighted least squares fit. The second, a form of the simplex method, starts from a line through the rows nearest that one. It goes from one such line to a better one, a row at a time, until none is better. |
    | `CHANGES.md`, claim 3 | The Toolbox now solves it exactly. | When the fit converges, no other line now fits the rows it read (at most 50,000) better, to within rounding. [...] A fit can still stop early, and its Model card then says so. |
    | `CHANGES.md`, claim 4 | Their width can now differ from row to row. | Where that fit now converges, their width can differ from row to row. |
    | `CHANGES.md`, stop 8 | Text that uses few words could give a component | Rows that hold only a few different texts could give a component |

  - The Model card's shared sentence is unchanged. Spec (a)1 still waits for the separate Linux run.
  - Outside Files: `eda_helper/guide.html` was regenerated.
  - `tools/run_tests.py near eb7e0da6` on Windows had two failures. The guide's hash was stale, from an edit after its
    build: rebuilt, and its test passes. `test_exposure_scales[rows]`, which this ticket doesn't touch, measured 2.59 times
    on the busy machine: run alone, it passes. The quantile, solver and interval tests passed with `--full`.
- 2026-12-25, maintainer. The [byte check](../../byte-check/eb7e0da6-32a3cdfa.md) finds 97 of 2,962 files different.
  `order_value` is skewed, so its prediction intervals moved: field by field, its 38 Model cards differ in `conformal`
  alone, and the baseline's Confirmation coverage goes from 89.1% to 88.9% against 90% promised. No model picked and
  no score on a leaderboard changed. A periods run's median fit moved in the 8th digit, and one site's
  90th-percentile miss from 307.9 to 312.8.
