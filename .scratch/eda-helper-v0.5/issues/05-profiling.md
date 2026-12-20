# 05: Where explore's time goes

Type: research
Status: resolved
Blocked by: 02, 03, 04

## The question

Where does explore's time go once the models step stops fitting twice, and which of it can be
made cheaper without moving a number? Measured with 02's every-model mode at its row counts,
on 04's code, read with 03's lines. Findings on a `research/05-profiling` branch, in
`.scratch/eda-helper-v0.5/research/05-profiling.md`.

- **Permutation importance.** Every fit's Model card gets it
  (`steps_explore_models._model_evidence_of` calls `understanding.permutation_importances_of`
  for each fit): one prediction of up to `IMPORTANCE_ROWS` (20,000) Validation rows, then
  `IMPORTANCE_REPEATS` (5) for each Predictor and collinear cluster. Measure its share of each
  model's prediction time and of the step, by model and Target. kNN is the known worst case:
  `predict_knn` searches all `KNN_ROWS` (20,000) kept rows by brute force for each row
  (sklearn's `algorithm="auto"` already picks brute force at this many columns), 41 minutes
  over 1,795 calls in the full build.
- **`segments_and_leads`.** 62 minutes in the full build, about 6 of them model fits and
  predictions. Find the rest.
- **The rest of the models step** outside fits, predictions and the search: about 93 of its
  206 minutes in the full build were none of those.
- **Pure speed-ups.** For each cost, what would make it cheaper with every output the same
  (caching, not repeating work, vectorizing), and what only a result change could buy.
- **How each grows.** Each cost's growth between the profile's row counts against its stated
  cost (`rules.json`'s big O), the steps whose seconds per million Operations stand out.

## Files

Research: no Toolbox file changes. Probes and measurements go on a `research/05-profiling`
branch; the findings file `.scratch/eda-helper-v0.5/research/05-profiling.md`, the task
tickets it writes and this ticket's Answer come to dev. The every-model profile on 04's code
is measured by the maintainer (`runtime-history/2026-12-20-ea4efa2`); read it when it lands and
don't run a second every-model profile beside it. Measure single steps and models with
targeted probes at the profile's row counts; judge operation counts, calls and growth over
wall-clock time, since other work shares the machine.

## Done when

The findings name each cost over a minute at the default scale with its share, its growth and
its options, sorted into pure speed-ups (each a task ticket this ticket writes) and result
changes (for 06). They propose the runtime target for the full build
([D18](../decisions.md#d18---the-runtime-target-follows-profiling)) for the user to set.

## Comments

- From D24: the exact rank-one kNN distance update for permutation importance (the research
  report's §2, [research/model-cost-and-search-stopping.md](../research/model-cost-and-search-stopping.md))
  is a candidate pure speed-up for this ticket, judged by the byte check.

## Answer

Findings: [research/05-profiling.md](../research/05-profiling.md), probes in `research/05/` on
the `research/05-profiling` branch, measured on 04's code at 2,504 and 5,010 orders (scale
0.05 and 0.1) and placed at the default scale by the full build of 2026-12-19.

- **Explore's time is mostly Unit-resampled intervals.** Permutation importance's intervals
  are about 90% of importance and about half of the models step (the "93 of 206 minutes" that
  was none of fits, predictions or the search); the Segment tables' intervals are 92% of
  `segments_and_leads` (the 56 of its 62 minutes that weren't fits), most of it 40 million
  one-resample Unit draws.
- **kNN** costs 41 minutes of predictions at the default scale, nearly all importance's. The
  exact rank-one distance update is exact only with a fallback to scikit-learn for ambiguous
  rows (97% of rows on a Target of categories) and was slower than scikit-learn's brute force
  at every fit: rejected. Its options and trade-offs are set out for 06.
- **Explore's time outside its steps** was the models step's first pass, which the Run
  summary lost before 03; it is recorded now.
- **Pure speed-ups**, each a task ticket held by the byte check, each probed byte for byte:
  [22](22-unit-draws-in-one-call.md) one-call Unit draws (`segments_and_leads` 3.3×),
  [23](23-segment-draws-once-for-every-model.md) each Segment's draws once for every model
  (4.0× with 22), [24](24-later-steps-read-the-kept-fits.md) the later steps read the kept
  fits (11 minutes), [25](25-resampled-auc-in-whole-numbers.md) the resampled AUC in whole
  numbers (1.3 to 1.8×), [26](26-importance-predicts-each-row-once.md) importance predicts
  each changed row once (60% of rows, about 20 minutes).
- **Result changes for 06**: importance's resamples, one draw per fit, importance for the
  leaderboard's fits only, fewer shuffles, a smaller sample or `KNN_ROWS` for kNN, Segment
  tables for fewer models.
- **04's profile** (`runtime-history/2026-12-20-ea4efa2`) agrees once read by piece lines;
  its report's step table sums 03's inner lines with the piece lines (explore's "other" comes
  out negative), which 08 should not carry into the first run's estimate.
- **Runtime target (D18), proposed for the user**: explore's every-model full build in 2.5
  hours or less, with 06's choices; about 5 hours with the pure speed-ups and 15 to 18's rules
  alone.
