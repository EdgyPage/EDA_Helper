# 36 · Separate the selection objective from decision policies

Type: task
Status: open
Blocked by: 20

**Moved to 0.8** ([D50](../decisions.md#d50---round-1-of-2026-12-29-and-what-moves-to-08)). 0.7 is the search, routing, Replay and an honest Report.

Design decisions · [D37](../decisions.md#d37---q2), [D40](../decisions.md#d40---q5), [D42](../decisions.md#d42---q7)

## What to build

Record the chosen objective before comparison. Let the user opt into business cost to rank complete sets. Supplying costs alone leaves the selection objective unchanged. Retain eligible default, cost-derived and user thresholds against the same saved probabilities. Learn cost thresholds on Validation only, with the existing calibration and Unit checks. Save the cost table and units, positive class, candidate and selected thresholds, equality and tie rules, loss, total realized cost, counts and reason for any unavailable policy. Freeze everything before Confirmation.

## Scope

Extend the existing settings, error-cost code, Explore ranking, log and Replay policy calculations. Keep class costs distinct from sample weights. Preserve D08 scope.

## Done when

Use a fixture whose cost winner differs from the default winner. Supplying costs without opting in preserves the default winner. Opting in selects by cost on the same rows. Verify ties, threshold equality, failed calibration, insufficient Units and a rare class. Changing the evaluation policy leaves fitted probabilities intact. A request after freezing creates a separately labeled evaluation. Replay reproduces every eligible matrix and cost.

## Comments
