# effects' steps

Type: task
Status: open
Blocked by: 14, 15, 17, 30, 31, 37

## What to build

The step functions ticket 01 stubbed in `eda_helper/steps_effects.py`, in ticket 09's order,
without renaming or adding steps. No Decision but the Run plan: the drawn graph is the Decision.

1. the Run plan ◆ (ticket 31);
2. read the list of Causal graphs, each by explicit version (a copy of each kept in the run's
   record), and their datasets, built into one row per Unit (ticket 17);
3. check each graph: time order per edge, Unit keys, coverage, and its implied independences
   (tickets 14, 15), always;
4. the graph search within the Run file's time limit (ticket 15), proposed as a new graph
   version;
5. each Node's adjustment set (ticket 14), or why it can't be estimated;
6. one total-effect model per Node and exposure (ticket 30), per graph and per named Segment;
7. robustness: E-values and robustness values (ticket 30);
8. confirm on the Confirmation part (under an accepted searched graph, only the Confirmation part
   is read);
the Report step is ticket 47's.

## Files

- `eda_helper/steps_effects.py`
- `tests/toolbox/test_steps_effects.py`

## Implements

v1-23 Q44 (effects' steps; no Decision step); v1-21 Q68-Q73, Q79, Q108-Q110; v1-22; v1-27;
v1-19 Q60 (the run's record keeps a copy of the graph it read); v1-25 Q78.

## Done when

- Tests hold, through the runner on synthetic three-Node data from a known graph with a keyless
  Node: the check passes the true graph and contradicts a wrong one; the search proposes a new
  version; effects match the generating values within their intervals; two graphs give effects
  side by side; the search stops at its time limit and says how deep it got.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. Claim wording is what a user
  sees: the beginner reader reads it.

## Comments

- **From build 17 (Units across Nodes, `ee96cba`):** `units.py` takes one events table per Node (`NodeEvents`). Where a Node has several datasets, join them before calling it, or extend `NodeEvents`. The step returns change records; the runner turns them into Lineage entries with `lineage.lineage_entry_of`.

- **From build 21 (wording, `6eb6189`):** `graph_data.py` writes its own "not supported by the data" and "not contradicted" sentences; use `wording`'s fixed sentences instead. `graph.py`'s refusals use "cause" and "the effect of" outside the conditional; keep them out of a Report's checked text or reword them.

- **From build 31 (the Run plan, `af03a56`):** call `run_plan_result(inputs, "effects")` as the first step, and list each Node's Clean dataset in `inputs.clean_datasets`, or the plan stays shape-only.

- **From build 30 (Node effects, `d59d315`):**
  name the Unit table's columns as the graph's are; pass `day_columns`,
  `dropped_out_share` (the share of Units not reaching the end) and `segments` (boolean masks,
  one per Unit row); build the ledger's entries from `NodeEffect`.
