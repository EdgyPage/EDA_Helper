# 34 · Do timed upstream forecasts improve the downstream model

Type: research
Status: open
Blocked by: 41

Design decisions · [D39](../decisions.md#d39---q4), [D44](../decisions.md#d44---q9)

## What to measure

**In the one search:** a possible move, not yet promised.

**First, the broken assumption.** Codex's graph takes the upstream steps as independent. Where a late dispatch makes a delay likelier it was 8 points worse at 320 rows
and 4 at 1,280, and its own gate didn't catch it ([the review](../research/04-review-of-codex-s-work.md#tried-on-seeds-of-ours)). Make each step's chance depend on the one before it, and find a check that notices when it must.

**Then, as a move of the one search:** may a branch add the forecast of an earlier step as a term, where a model given the same history directly does no better? The graph of
steps comes from the user, never from the search.

Research only. Use declared information cutoffs, identifier joins and units of observation. Fit a direct rival, optional upstream probabilities, a shared model and shrunk versus independent slopes. Score the final outcome at the same cutoff. Exclude actual future states. A shared truck contributes one incident. Test the independence assumption against a true dispatch-to-transit dependency with conditional transition probabilities. Check a common cause, nuisance carriers, a disappearing link and a late label.

## Scope

It touches no product code, and holds up no build ticket. Start from Codex's `freight_graph.py`, which reproduces. Use the shared measurement harness. Keep event availability, Unit joins and information cutoffs visible in the same trace. A monitoring alert or a failed relationship check leaves the original frozen model unchanged.

## Done when

Repeat frozen draws, evaluate real timestamped cohorts if available, separate predictive gains from matched evidence and alerting. Retain prediction, monitoring and independent verification deadlines. Do not infer causality or impose the freight graph on static studies.

## Comments
