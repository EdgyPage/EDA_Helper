# 31 · Reconstruct raw and paired statistics in Replay

Type: task
Status: open
Blocked by: 05, 30

Design decisions · [D38](../decisions.md#d38---q3), [D40](../decisions.md#d40---q5), [D42](../decisions.md#d42---q7)

## What to build

Publish evidence for every fit, set, population, route and policy at each stage reached. Follow D42 for the full metric list. Retain class coding, threshold equality, actual-by-predicted counts, continuous predictions, residuals, sufficient totals, costs, masks, weights, Unit membership and interval inputs or a deterministic way to regenerate them. Preserve raw counts separately from weighted results. Compare each serving step with the all-row model and relevant ancestor on the same eligible rows. Avoid materializing every fit-by-row combination.

## Scope

Extend the score publisher, suite class conventions and Replay calculations. Preserve existing measures and intervals. Score by the thresholds and error costs 0.6 has; new policies are 36's, in 0.8. Let 18 verify standalone scripts.

## Done when

Use an independent calculation for rates, losses, paired changes and intervals. Reconcile the four paired outcomes and every exclusive partition. Include no positives, no predicted positives, class zero as positive, no variance, missing labels or predictions, a single Unit, repeated Units, ties, weights and unavailable interval coverage. Report reasons and denominators. A losing fit has no scores beyond its actual stages. No accuracy claim on unlabeled rows.

## Comments
- 2026-12-30, maintainer, before the tests phase, **what is ready.** The register names every fit with its scores (05), the log has each fit's Training and Validation loss and the set that serves (30), and `comparison_rows_of` gives the rows two models are both judged on (12). Read [D42](../decisions.md#d42---q7) in full before the tests.
  - *Sets, populations and routes:* today each Target has one branch and one set. Write for a tree of them, and test it on a made record, as 30 did.
  - *Size:* say how many KB a run's raw statistics add. No table has a row for each fit and each row: hold predictions once for the fits the run keeps, and give the way to make the rest again.
  - *Files*, since the ticket names none: the module that publishes scores, `suite_models.py`'s class conventions, `replay_recipe.py`, `replay_functions.py`, `run_log/actions.py`, tests, the guide, `CHANGES.md`. A new module where the arithmetic is its own.
  - Published scores and intervals stay as they are to the last digit.
  - *Built beside this one:* 06 and 13. Keep edits in `replay_recipe.py` small and in your own functions.
