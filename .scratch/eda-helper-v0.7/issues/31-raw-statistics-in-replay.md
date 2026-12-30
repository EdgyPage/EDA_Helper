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
