# 06: Elastic net's intervals refused on the Validation part

Type: task
Status: resolved
Blocked by: -

## What happened

A smoke run of 0.5 ticket 02's every-model profile, at 1,479 Raw orders, stopped in explore's
models step. Elastic net's intervals refit its kept terms by least squares on the Validation
part (`suite_models.elastic_net_inference_of`), and that refit refused: "The term
'channel=(missing)' is a combination of the terms before it (or never varies)...". A term
elastic net kept on the Training part can be constant or a combination on the smaller
Validation part. The refusal left the step, so the whole run stopped, where any other failed
fit sets that one model aside with a warning.

## The task

When elastic net's intervals can't be fitted on the Validation part (a kept term that is a
combination there, or no term kept), the intervals table is left out and the refusal's reason
joins the Target's models' warnings table, so the rest of the step and the run go on. Elastic
net is a proposed model, so a default run's results don't change. A fast test holds it.

## Answer

- `steps_explore_models._fit_tables_and_warnings_of` (was `_fit_tables_of`) catches the
  refit's refusal. It leaves the intervals table out and returns a warning, which
  `_model_details_of` adds to the models' warnings table. The warning reads: "<model>'s
  intervals table for <Target> was left out. On the Validation part, smaller than the Training
  part, a term it kept never varies or repeats the other terms (or it kept none), so the
  least-squares refit there can't be made. The model, its scores and its place on the
  Leaderboard are unaffected, so nothing needs to change."
- Test: `test_elastic_net_s_intervals_refused_on_validation_become_a_warning` failed, then
  passed.

## Comments

- Standards review: no hard violation; taken: the function's name says it returns warnings
  too, and the test's local no longer shadows `warnings`. Spec review: met; taken: the warning
  is now true when elastic net kept no term. The merge into the warnings table has no test of
  its own.
- Beginner reader ([report](../reports/06-beginner-reader.md)): the first wording passed on
  the refit's advice to leave a Predictor out, which is wrong here; rewritten as it suggested.
