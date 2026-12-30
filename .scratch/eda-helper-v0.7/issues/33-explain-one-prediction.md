# 33 · Inspect and vary one prediction locally

Type: task
Status: open
Blocked by: 20

**Moved to 0.8** ([D50](../decisions.md#d50---round-1-of-2026-12-29-and-what-moves-to-08)). 0.7 is the search, routing, Replay and an honest Report.

Design decisions · [D38](../decisions.md#d38---q3), [D41](../decisions.md#d41---q6), [D43](../decisions.md#d43---q8)

## What to build

From a set and a permitted row, reconstruct every eligible ancestor and specialist on demand. Show inputs at prediction time, domain checks, decision reasons, exact endpoints, units, transformations, learned constants, contributions on the correct link, eligible rejected predictions and the all-row result. State limits for models without an exact additive explanation. Edit one input on a copy, recompute all affected features and routing, and show the original and changed outputs together. Saving a real trace requires an explicit choice.

## Scope

Own the local inspector and the comparison with an edited copy. Reuse the predictor and Replay rather than writing a second evaluator. Ticket 38 owns cross-view navigation and sharing.

## Done when

Reconcile a numeric and a log-odds result with both scripts. Test the 60 to 61 volume crossing, equality, changes that stay in the same branch, missing inputs, unseen levels, an invalid log and an ineligible alternative. Compare per-stage gains only when labels exist. The original row, history and model remain unchanged. A changed forecast carries no causal claim.

## Comments
