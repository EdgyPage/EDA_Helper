# 45, the paired comparison wired into the runner: beginner reader

The beginner reader's report on `4e5adf8...073059a` (2026-12-10), saved by the maintainer; the
reader is advisory and writes no file. It read the diff, `docs/guide/comparing-runs-paired.md`
and the "Compared with" sections of both Reports `tests/toolbox/test_comparing_runs_paired.py`
writes.

The real paired output, order_value, 972 Validation rows:

> On these 972 Validation rows, the newer run's robust_regression (full) misses by 1.848 less at
> the median than the earlier run's gamma_regression (full) (−2.304 to 6.679). 90th-percentile
> miss, newer less earlier: −31.5 (−42.1 to −25.68). Bias, newer less earlier: 5.458 (2.901 to
> 9.263). Skill against its own median, newer less earlier: 0.03025 (0.004139 to 0.05145). Each
> difference is over the same rows, n = 972.
>
> On these 972 Validation rows, the newer run's baseline (full) misses the same at the median
> (0 to 0). 90th-percentile miss, newer less earlier: 0 (0 to 0). Bias, newer less earlier: 0
> (0 to 0). Skill against its own median, newer less earlier: 0 (0 to 0). Each difference is
> over the same rows, n = 972.

## Stops

1. **The paired numbers don't match the scores table just above them** (stuck). The table gives
   median error 51.67 against 53.17, 1.50 apart, and the paired line says 1.848 less. The p90
   gives −39.9 against −31.5, the bias 4.36 against 5.458; only skill agrees (0.0302 against
   0.03025). Nothing says why. The reader's guess: the scores table weights rows (the Split's
   stratum weights) and `paired_targets_of` passes no weights to `error_statistics_of`.
2. **"misses by 1.848 less ... (−2.304 to 6.679)"** (stuck, then a reread). The interval is
   turned into "less" terms, so it runs from 2.3 more to 6.7 less, while the sentence states a
   direction. The guide's only example never crosses 0.
3. **Why robust_regression is set against gamma_regression, and why ols and shallow_tree aren't
   paired** (stuck). Nothing says the first line compares the model each run chose. Same-named
   "(full)" models in both runs aren't paired, unexplained: the newer run's "full" is another
   Predictor list.
4. **The baseline line, "misses the same at the median (0 to 0)"** (a reread). The same model in
   both runs, zero by construction, reads like a finding; "misses the same" is awkward English.
5. **No units on the differences** (a moment). The guide says the difference is in the Target's
   own units; the Report prints "1.848 less" with no unit, though the Run file gives dollars.
6. **A bare "(a to b)"** where the rest of the section writes "(95.0% interval a to b, n = 972)";
   and the closing "Each difference is over the same rows, n = 972" repeats the opening "On
   these 972 Validation rows" (a moment).
7. **Measure names differ from the scores table** (a reread): "90th-percentile miss", "Skill
   against its own median" against the table's "p90 error", "skill"; MAE, RMSE and r squared go
   unpaired with no reason given.
8. **Which sign is good changes from measure to measure** (a reread): below 0 for misses, above
   0 for skill, closer to 0 for bias; the guide explains it, the Report doesn't.
9. **Two names for one idea**, "can't be compared row by row" and "isn't paired" (a moment).
10. **"isn't paired: one of the runs saved no model of it that can predict its rows again"** (a
    moment): "it" and "its rows" take a moment, and nothing says when a run saves no model.
11. **The guide explains no "isn't paired" case** (stuck when met): time to event, no saved
    model, different rows left out, nor that a Target of classes is paired once per class.
12. **The refusal when a saved model can't be opened** (stuck): it names neither the run nor
    the Predictor list; "the original Run summary" and "start a new Explore run" can point at
    the wrong run; "Explore" is capitalized; a wrapped refusal can say "this run" of the other.
13. **`paired_targets_of`'s docstring** (a reread): one long sentence, four cross-references,
    "the 90th-percentile quantile regression" unnamed elsewhere; `predictions.py`'s module
    docstring doesn't suggest it holds the paired comparison.
14. **`PairedLoader` and `PAIRED_SEED`** are documented only by `#` comments (a moment).
15. **`compared_with_html`'s docstring** (a reread): its "or else ... and" chain.
16. **`PAIRED_SECTION`** carries a callable inside the dict called `run_file` (a moment; follows
    MODEL_CURVE_SECTION, a maintainer-level oddity).

## Sentences that claim more than their numbers show

- "misses by 1.848 less ... (−2.304 to 6.679)": "less" with no hedge while the interval crosses 0.
- "misses the same at the median (0 to 0)": a certainty that is zero by construction.
- Guide line 65, and the `comparing.py` module and `paired_differences_of` docstrings: the
  interval is "narrower" stated as always true; it holds when the misses move together.
- Guide line 67, "What is left is the change the newer run made": causal wording, while the
  newer run changed its Predictors, model set and chosen model at once.
- `CHANGES.md`, "each error measure's difference ... comes with its interval": MAE, RMSE, r
  squared and the large-miss share are not paired.

## The three stops that cost the most

1. Stop 1, the paired estimates disagreeing with the scores above them.
2. Stop 12, the refusal that names neither the run nor the Predictor list.
3. Stops 3 and 4: nothing says the first line is each run's chosen model, and the only
   same-model line left is the always-zero baseline.
