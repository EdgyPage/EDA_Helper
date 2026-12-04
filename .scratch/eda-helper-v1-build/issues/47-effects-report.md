# effects' Report

Type: task
Status: resolved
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

## Answer

Done, 2026-12-04. `effects_report` builds the page in ticket 38's shell from ticket 43's
results and Artifacts only. The Summary opens on each Causal graph (`causal_graph_chart`, each
Node's box "Target: number" under that graph) beside `wording.graph_conditional_sentence` and
each graph's check sentence with its chip; then the Run plan; the Units (drop-out share, each
edge whose times run against it); the graph checks (how a pair is judged, each pair, the
Calendar Node Proposals); the graph the data suggest (depth, `wording`'s found edges, links
inside a Node undirected, unsupported drawn edges, the proposed graph drawn); how each
estimate is made (OLS, Logit, HC3, HC0 and day clustering glossed; entries linked; the
adjustment sets); one section per Target, reached the end among them (`effects_chart` on the
every-Unit rows side by side, each claim under its graph, a contradicted graph said so under
its heading, each estimate not made and why, Segments and the Confirmation part by graph);
and the E-values and robustness values. A step reason holding causal words outside the
conditional points to its table instead (`_reason_text`). 23 tests, end to end through 43's
steps over its Study plus a third graph with an unmeasured Node; the Report is about 500 KB.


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

- **Build 47's readings (2026-12-04):**
  - Tests: 23 in `tests/toolbox/test_report_effects.py`, run against the committed tree (the
    working tree's uncommitted `effects_models.py`, another ticket's, broke 43's steps
    mid-edit); `tests/repo` passes but for other tickets' files (`report_explore.py`,
    `report_periods.py`, `tests/toolbox/test_graph.py`).
  - Rendered and looked at: the Summary's three graphs, the search section, the estimates
    section and the delivery_days section read as intended.
  - Outside `## Files`: this ticket and `reports/47-beginner-reader.md`.
- **Review (Standards and Spec, `review-standards` and `review-spec`, Sonnet):** no must-fix.
  - Standards: `links_kept`/`held` renamed `search_links`/`fixed_phrase`; `_shown_proposal`
    and `_with_reasons_shown` renamed `_proposal_for_page` and `_adjustment_sets_for_page`;
    `links_of(inputs, [])` commented; test docstring reflowed, fixture given one. Answered:
    the private `steps_effects._id_name_of` stays, since `artifacts.id_name_of` isn't
    committed yet (another ticket's working tree): hand-on 40. The test's reach into
    `report_checks._blocks_of`/`_own_text_of` stays: no public check of "causal words outside
    the conditional" exists, and the test helper is test code.
  - Spec: edges against time now a sentence per edge with Units against it (or that none
    is), tested; the late section's percentage points tested; the in-body entry links tested.
    Answered: the last Node is `graphs[0]`'s, since 43's steps refuse graphs that end at
    different Nodes (`steps_effects._target_node_of`); the searched graph's Nodes are the
    drawn graphs' measured Nodes, so `nodes[name]` can't miss.
- **Beginner reader (Opus):** [reports/47-beginner-reader.md](../reports/47-beginner-reader.md).
  Fixed here: claims under a "Under <graph>" heading in Segments and the Confirmation part; a
  contradicted graph said so under its heading; the check's threshold rule; "the data support
  every drawn edge" reworded. The rest are hand-ons below.

### For other tickets

- **14 (graph rules):** `graph.py`'s note "could hide part of the how items affects the
  Target" drops "the"; the Calendar Node Proposal's "would count" should be "could count";
  graph-1's precision set (items, site for staff) has no note saying why, as graph-3's has.
- **15 (check and search):** the not-supported sentence calls the strength "correlation r"
  and gives no part; "as the drawn graph says" after a strength below threshold overclaims;
  the search's and Calendar Proposals' `artifact_ids` are empty and their change keys are
  "cause"/"effect" (47 shows them as "a → b" citing the step's evidence).
- **21 (wording):** "It leaves 1 pair of Nodes unjoined, and for none of them" reads oddly.
- **30 (Node effects):** a day-clustered model of a keyed exposure is worded "Units passing
  on days" (`is_keyless=day_column is not None`); "−0.0 percentage points"; flip
  `SENSITIVITY_FORMULAS_CHECKED` with its test, since 53 checked both formulas.
- **31 (Run plan):** an effects run's plan says "2 sections for 2 Targets" (the Report has
  reached the end too) and its table's columns and caption are explore's.
- **37 (runner):** Report-drawn Charts (`graph:<version>`, `graph:effects-<Target>`,
  `graph:proposed-<version>`) name Data packet files the runner never writes, since it writes
  only step Artifacts.
- **38 (Report shell):** `proposal_html` writes "for  (change:" when `columns` is empty;
  "4 Proposals still open, waiting for its Decision" (grammar, and it counts Proposals no step
  waits on); the Primary/Exploratory sentence should say no hypothesis was declared; the
  Summary's claims don't name their graph.
- **40 (prepare steps):** once `artifacts.id_name_of` is committed, 47 should import it in
  place of `steps_effects._id_name_of`.
- **43 (effects steps):** each claim's text should name its graph; reached the end's rows and
  claims cite `table:node-effects-<first Target>`; the Confirmation part gives no verdict;
  "None of the 1 pair of Nodes".
- **54 (end to end):** rebuild `guide.html` (total-effect-model, e-value, robustness-value
  missing; the test builds the page afresh); the OLS, Logit and Benjamini-Hochberg entries'
  "When" cover only explore.

### For the user

- Whether the Report should carry an effects-specific verdict per Confirmation estimate (43)
  and word no-path estimates as checks (30/43): both change what a claim says.
