# 05: Where explore's time goes

Type: research
Status: open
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
