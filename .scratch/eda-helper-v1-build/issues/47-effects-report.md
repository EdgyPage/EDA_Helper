# effects' Report

Type: task
Status: open
Blocked by: 24, 38, 43

## What to build

The Report function ticket 01 stubbed in `eda_helper/report_effects.py`, in ticket 38's shell,
opening on the Causal graph drawn as the Dashboard lays it out, each Node with its findings
(ticket 24): each Node's effect under each graph side by side, in business units, every sentence
inside "If the drawn graph is right and complete, …"; each graph's check of its implied
independences as effect sizes, a passing graph "not contradicted"; the searched graph as a
proposed version, found edges worded "may affect, or a shared hidden cause", links inside a Node
undirected, how deep the search got, and each drawn edge the data doesn't support; effects that
can't be estimated and why; the share of Units that dropped out; edges whose timestamps run
against them; E-values and robustness values; per named Segment effects with BH.

## Files

- `eda_helper/report_effects.py`
- `tests/toolbox/test_report_effects.py`

## Implements

v1-19 Q60 (the Report draws the same layout with each Node's findings); v1-21 Q68, Q70, Q72,
Q79, Q108-Q110; v1-22 (wording and sensitivity); v1-27 (what a found edge claims; "not supported
by the data"); v1-25 Q78; v1-18 (the Article).

## Done when

- Tests hold, on a Report from ticket 43's steps: `report_checks.py` passes, with causal verbs
  allowed only inside the conditional; the graph opens the page; two graphs' effects sit side by
  side.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The Report is what a user
  sees: the beginner reader reads it.

## Comments

- **From build 21 (wording, `6eb6189`):** use `wording`'s fixed sentences for "not supported", "not contradicted" and the found edge; the found-edge sentence reads "or something unmeasured affects both" (v1-27), since "cause" is banned in every form.

- **From build 24 (findings graphs, `391f3ff`):**
  `causal_graph_chart(graph, findings, id)` opens the page;
  `findings` are short lines you write per Node (26 characters show, whole in the tooltip):
  keep each a number "under causal-graph-N", and put the "If the drawn graph is right and
  complete" sentence beside the figure, since a box can't hold the clause. `effects_chart`
  sets each Node's effect under each graph side by side.

- **From build 38 (the Report shell, `fef9fa3`):** build `method_entries` from the suite tables' `guide_entry`; a method missing from it shows unlinked and fails the checks. 46's timeline and 47's graph go in `report_page(opening=...)`. Pass each graph module's `CSS` whole; the shell writes each piece once.

- **From build 30 (Node effects, `d59d315`):**
  give `effects_chart` `effects_table_of(effects)` filtered to
  `segment == effects_models.EVERY_UNIT`; link the entries total-effect-model, e-value,
  robustness-value, adjustment-sets, if-the-drawn-graph-is-right, percentile-contrast and
  benjamini-hochberg.

- **From build 43 (effects steps, `94a0a35`):**
  - Artifact ids: `record:graphs-read`, `table:graph-checks`, `check:<version>`,
    `record:graph-search`, `table:graph-search-links`, `table:adjustment-sets`,
    `table:node-effects-<Target>`, `table:robustness` and `table:confirmation-<Target>`.
  - Lineage entries have `decision_id` None.
  - `why_not_estimated` can carry `graph.py`'s "cause" wording, so keep it out of the checked
    text.
  - Gloss "HC0", "HC3", "OLS", "Logit" and "clustered".
