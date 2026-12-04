# effects' steps

Type: task
Status: resolved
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

## Answer

Done, 2026-12-04, with `tdd`: the tests were red on the stub, then green. There are 23 tests in
`tests/toolbox/test_steps_effects.py`. They run through `run.go` and the Run plan's Decision, on
a synthetic three-Node Study:
- keyless `staffing`: a day and a staff count;
- `orders`: items and site;
- `deliveries`: delivery_days and late, with 5% of orders never dispatched.

The data has 6,000 Units, with planted slopes of +0.5 a day for items and −0.3 a day for staff.
It is read under the true graph and under a wrong graph that leaves out staffing → deliveries.

- **graphs_and_units** reads each graph by version and refuses a dataset the Run file doesn't
  list. It stacks a Node's several datasets, which must share columns and Unit key, and builds
  one row per Unit with `units.unit_table_of`. Columns are named as the graph's. It keeps the
  record `record:graphs-read`: the copies of the graphs, the datasets, the effects options, the
  drop-out share and the warnings. It also returns the Lineage of each graph column.
- **graph_checks** tests each graph's implied independences on the Validation part, using
  `wording`'s fixed sentences, plus one `check:<version>` summary each. It returns one ledger
  entry per tested pair, and the Calendar-Node Proposals from `graph.calendar_node_proposals`.
- **graph_search** runs the tiered PC-stable search on Training within the time limit and
  measures each link again on Validation. It proposes the result as the next `causal-graph-N`,
  with one "Found in the data" sentence per new link and one sentence per drawn edge the data
  don't support. A search that runs out of time says the deepest round it finished.
- **adjustment_sets** gives one row per graph and exposure. **node_effects** runs
  `node_effects_of` on the Training and Validation parts, under the drawn graphs only, for
  every Unit and each Segment of the Run plan's Grouping and Period columns. For each estimate
  it returns a claim and a ledger entry from `NodeEffect`. The caption names any graph that the
  check found the data contradict.
- **robustness** gives the E-values and robustness values in one table.
- **confirmation** estimates every effect again on the Confirmation part, beside the earlier
  estimate and both contrasts. Under a searched graph, this is the only estimate.
- **Shown by:** the true graph is not contradicted and the wrong one is. The search proposes
  causal-graph-3 with both links. The planted values fall inside the intervals, and the two
  graphs' estimates sit side by side. The search stops after its first round when time runs
  out. Memory stays under 200 MiB a step. The banned-wording check passes over every text.
- **Reviews:** Standards and Spec, on Sonnet (findings and answers in Comments). The beginner
  reader's report is [here](../reports/43-beginner-reader.md).
- **Outside Files:** `eda_helper/effects_models.py` (ticket 30's, unmodified before) gets
  `_held_within`. Inside a Segment, a held-fixed column with one value on every row is
  dropped, because the Segment's own column (site) made every Segment's model singular. The
  report file is also outside Files.

## Comments

- **From build 17 (Units across Nodes, `ee96cba`):** `units.py` takes one events table per Node (`NodeEvents`). Where a Node has several datasets, join them before calling it, or extend `NodeEvents`. The step returns change records; the runner turns them into Lineage entries with `lineage.lineage_entry_of`.

- **From build 21 (wording, `6eb6189`):** `graph_data.py` writes its own "not supported by the data" and "not contradicted" sentences; use `wording`'s fixed sentences instead. `graph.py`'s refusals use "cause" and "the effect of" outside the conditional; keep them out of a Report's checked text or reword them.

- **From build 31 (the Run plan, `af03a56`):** call `run_plan_result(inputs, "effects")` as the first step, and list each Node's Clean dataset in `inputs.clean_datasets`, or the plan stays shape-only.

- **From build 30 (Node effects, `d59d315`):**
  name the Unit table's columns as the graph's are; pass `day_columns`,
  `dropped_out_share` (the share of Units not reaching the end) and `segments` (boolean masks,
  one per Unit row); build the ledger's entries from `NodeEffect`.

**Readings this ticket took (confirm or correct).**
- **First-Target rule.** Each step that reads `objective` runs once per Target. The outputs
  shared by every Target (the record, the Unit table's Artifacts and Lineage, the adjustment
  sets, and the "reached the end" estimates) come only from the piece of the Run plan's first
  Target.
- **No per-Predictor Proposals from units.** The drawn graph is the Decision, so units'
  change records become Lineage entries directly: step `graphs_and_units`, with no Decision.
- **Dates order events and are never held fixed.** The first date column of a Node is its time;
  the target Node uses `outcome_time_column`. Models read a copy of each graph without date
  columns.
- **A keyless Node** keeps only its edge into the earliest keyed Node it points into, and takes
  that Node's day. So staff exists only for Units that reached deliveries. Its "reached the
  end" estimates are not made, and a plain sentence says why.
- **A Unit's part** comes from its last event at the Target's Node, otherwise from the latest
  keyed Node it reached.
- **A searched graph** is recognised by its notes, which start "Found by the tiered PC-stable
  search". Its effects are estimated only on the Confirmation part.
- **The example Study is not used.** Its keyless staffing has a row per site per day, so a day
  has several values. The tests build their own three-Node Study.
- **The whiteboard's normal-score fix for strong chains (15) is not applied**; it is the user's
  call.

**Review findings and answers.**
- *Standards.* Fixed:
  - the graphs are now read through `_graphs_of`;
  - `_Read`'s unused fields are dropped;
  - `_nominal_columns_of` is one helper;
  - the dict lookup replaces `[...][0]`;
  - `_earlier_value` takes its missing value;
  - `!= ""`;
  - `built.built` is renamed to `unit_table`;
  - `_held_within` keeps a column that has missing rows, and its claim's held-fixed list says
    what was held.

  Answered:
  - `_id_name_of` duplicates `steps_explore._id_part_of` and `steps_periods._slug`. A shared
    helper means editing others' files: hand-on 40.
  - Units' kinds are matched as strings because `units.py` exports no constants: hand-on 17.
  - The jargon in the captions and docstrings is in the beginner reader's report.
- *Spec.*
  - Fixed: the side-by-side test now compares items' n and held-fixed set under both graphs.
    The searched-graph test asserts no claims and no ledger entries. The caption flags a
    contradicted graph.
  - Answered: the time-limit tests call `graph_search` directly because forcing a stop after
    round 0 needs `graph_data`'s timing patched, and a whole run per limit costs minutes. The
    1e-9-minute limit's path is the same code.
  - Answered: the searched-graph test feeds earlier results by hand. A second run would need
    the Proposal saved as a graph, which no Decision does yet (hand-on 39).
  - Answered: `why_not_estimated` from `graph.py` may say "cause". The wording test covers this
    run's texts, and keeping refusals out of checked text is the Report's job: hand-on 47.
  - Answered: the Calendar-Node Proposals have no Decision step, and the run doesn't wait on
    them (tested). Ticket 15's whiteboard offers them.
  - Answered: Confirmation ledger entries stay "exploratory", with ", Confirmation part" in
    their method, as ticket 30 gives no confirmatory family.

**For other tickets.**
- **47 (effects' Report):**
  - Artifact ids: `record:graphs-read`, `table:graph-checks`, `check:<version>`,
    `record:graph-search`, `table:graph-search-links`, `table:adjustment-sets`,
    `table:node-effects-<Target>`, `table:robustness` and `table:confirmation-<Target>`.
  - Lineage entries have `decision_id` None.
  - `why_not_estimated` can carry `graph.py`'s "cause" wording, so keep it out of the checked
    text.
  - Gloss "HC0", "HC3", "OLS", "Logit" and "clustered".
- **30 (Node effects):**
  - Let `node_effects_of` take an earlier contrast, so the Confirmation compares like with like
    (the beginner reader's #1).
  - Word an estimate under a graph with no path as a check of the graph (#2).
  - Use the per-Unit wording when the exposure's own Node is keyed (#5).
  - Add units to the claim, and simplify the sensitivity sentences (#6, #9).
  - `_held_within` (43) has no test in `test_effects_models.py`; add one there.
- **14 (graph):** fix "part of the how items affects" and "site also measures 'orders'".
- **15/21 (graph data, wording):** the search sentence says "partial correlation r" while
  `graph_checks` says "strength". Use one name.
- **17 (units):** export the change kinds ("last value", "value on the day") as constants.
- **31 (Run plan):** don't mention `test_grid_cells` in an effects run's caption, and name
  "reached the end" as an added Target.
- **39 (Dashboard):** saving the search's Proposal should keep its `notes`, which start "Found
  by the tiered PC-stable search", so a later run knows the graph was searched.
- **40 (steps' shared helpers):** make one id-name helper for `steps_effects`, `steps_explore`
  and `steps_periods`.
- **54 (example Study):** the keyless staffing has a row per site per day. Either key it by
  site or keep one row a day, so an effects run can read it.

**For the user.**
- Should the Confirmation part be called "a fair check" when a keyless Node's days are shared
  with Training and Validation? Its Units are new; its days are not.
- Should the search's strong-chain normal-score fix (whiteboard 15) be applied?

- **From build 47 (effects Report, `84de1ae`):**
  each claim's text should name its graph; reached the end's rows and
  claims cite `table:node-effects-<first Target>`; the Confirmation part gives no verdict;
  "None of the 1 pair of Nodes".

- **Done in the fix wave (`170bc68`):** each claim names its Causal graph; reached the end cites its own tables; the Confirmation part says whether each estimate falls inside the earlier interval; "1 pair of Nodes" reads as one.
