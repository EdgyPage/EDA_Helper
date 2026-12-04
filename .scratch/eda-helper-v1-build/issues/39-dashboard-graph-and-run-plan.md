# The Dashboard: Causal graph editor and Run plan

Type: task
Status: open
Blocked by: 14, 31, 34

## What to build

In `eda_helper/dashboard.py` (regenerating `dashboard.html`), two panels:

- **The Causal graph editor:** place Nodes left to right in time order; drag one Node to another
  for an edge; refuse a cycle as it is drawn (the same rule as ticket 14's); a side panel
  attaches Clean datasets and their columns to a Node, and names its Unit key, from a list the
  Toolbox writes; mark an unmeasurable Node; save as the Study's next `causal-graph-<n>.json`
  version by download, never overwriting one; load a saved graph back with the file picker.
- **The Run plan:** read a `.csv` file picked or text pasted, its header row and up to 20 rows
  shown as example values; infer no types: show the Types form's types where prepare wrote one,
  otherwise let the user tag each column category, number or date as a provisional hint; keep
  only column names and roles in the Run file, never the snippet's rows; draw the shape-only plan
  from the header, and draw the Run plan Proposal the Toolbox wrote, with its checks and counts.

## Files

- `eda_helper/dashboard.py`, `eda_helper/dashboard.html` (generated)
- `tests/toolbox/test_dashboard_graph_and_plan.py`

## Implements

v1-19 Q60 (a Node, attaching datasets and columns, left-to-right time order, drag for an edge,
cycles refused as drawn, the Toolbox writes the list), and the Causal graph as the Study's
versioned file; v1-21 Q39 comment (unmeasurable Nodes drawable), Q68 (explicit versions, every
version kept); v1-31 Q127 (what the Dashboard reads and keeps), Q128 (the shape-only plan), Q130
(the Dashboard draws the Toolbox's plan).

## Done when

- Tests hold: a graph the editor would save reads back through ticket 14's reader; a cycle is
  refused by the page's rule exactly where ticket 14's refuses; a Run file written after reading
  a snippet holds no snippet rows; the page still passes `page.py`'s checks and equals what
  `dashboard.py` builds.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The page's text is what a user
  sees: the beginner reader reads it.

## Comments

- **From build 31 (the Run plan, `af03a56`):** draw `table:run-plan` with its section names and captions; the Dashboard's own shape-only plan should list the same sections ("by X within Y") and the same checks the Run file alone allows.

- **From build 34 (Dashboard core, `f7ae09a`):** the page alone enforces two v1-31 Q129 rules (a Proposal with a `refuse` sentence can't be accepted; a `warn` needs a reason); the Toolbox enforces them through `run_plan.check_run_plan_decision` for the Run plan. Artifact links need the run's folder typed in, and the file suffix is guessed from the id's prefix. The page computes SHA-256 in its own script (no `crypto.subtle` outside a secure context). Node's printed values are held as goldens in `test_dashboard.py`.
