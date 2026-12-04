# The Dashboard: Causal graph editor and Run plan

Type: task
Status: resolved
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

## Answer

Done, 2026-12-04, with `tdd`: `tests/toolbox/test_dashboard_graph_and_plan.py` was written
first and seen red (no graph or plan data, no panels), then each part went green. 44 tests.

- **The Causal graph's panel.** Nodes are added at the right-hand end and moved earlier or
  later in a side panel; a drag from one Node to another draws an edge (an edges list and two
  menus do the same from the keyboard). An edge `graph.check_causal_graph` would refuse for
  its edge or loop rules isn't drawn, and the page says why in graph.py's sentence; Node rules
  (data attached, exposures, the Target's Node measured) are checked before saving, which
  waits until the page's port of `check_causal_graph` finds nothing. The side panel attaches a
  Clean dataset's columns, names its Unit key, ticks exposures and the columns recorded before
  them, and unticks "can be measured". Saving downloads `causal-graph-<n>.json`, written as
  `graph.causal_graph_text` writes it (keys in graph.py's order, `unit_key: null`).
- **Versions.** The person chooses every causal-graph file in the Study; the page opens the
  latest, reading it as `read_causal_graph` does with its refusals ported sentence for
  sentence, and saves at the latest number + 1, refusing a lower one. A refused latest file
  still moves the next version past it.
- **The Run plan panel** (for the Workflows `run_plan.WORKFLOWS` lists): a CSV picked (its
  first 1 MiB) or pasted is read with a parser that matches Python's `csv.reader`; its header
  and up to 20 rows show as example values and stay in the page. A row per column gives its
  type from a Clean dataset's columns.json read on the page, or a kind tag, and its role
  boxes, which write only names, roles and tags into the Run file. The plan's shape is
  `run_plan`'s from the Run file alone: the same sections ("by X within Y"), what each makes
  (`MAKES`), the shape caption, and the four checks the Run file alone allows. The run's own
  Run plan Proposal shows with its evidence, refusals and warnings, and its
  `packet/table/run-plan.csv` can be picked to show the counts under the counted caption.
- **One source.** graph.py's keys, version pattern and "again" sentence, the Clean dataset's
  name pattern, kind and part column, and run_plan.py's Workflows, ids, `MAKES`, table columns,
  counts and captions are embedded from their modules; tests hold each to its source.

**How it was shown.** As 34 did, the page's own script was run in Node.js 22 from a
scratchpad harness, and its printed values are the test file's `PAGE_` goldens, each held to
graph.py's or run_plan.py's answer by a test: the drawn graph's file reads back through
`read_causal_graph` and rewrites byte for byte; ten edges drawn one by one are refused
exactly where `check_causal_graph` refuses (a loop, a duplicate, an edge out of the last
Node); 27 malformed files are refused in `read_causal_graph`'s words; five plans equal
`run_plan_result`'s sections and checks; the snippet equals `csv.reader`'s rows, and the Run
file written after it holds none of its values. Beyond the goldens, 3,000 random graphs,
1,500 edge sequences, 1,500 plans, 1,500 mutated files and 1,500 random CSVs gave no
difference from the Python. The page was driven in the Browser pane: Nodes added, edges
dragged, a loop and an edge out of the last Node refused, a columns.json read and attached,
a graph saved and opened again, a run.json opened and a snippet pasted and ticked, with no
console errors.

## Comments

- **From build 31 (the Run plan, `af03a56`):** draw `table:run-plan` with its section names and captions; the Dashboard's own shape-only plan should list the same sections ("by X within Y") and the same checks the Run file alone allows.

- **From build 34 (Dashboard core, `f7ae09a`):** the page alone enforces two v1-31 Q129 rules (a Proposal with a `refuse` sentence can't be accepted; a `warn` needs a reason); the Toolbox enforces them through `run_plan.check_run_plan_decision` for the Run plan. Artifact links need the run's folder typed in, and the file suffix is guessed from the id's prefix. The page computes SHA-256 in its own script (no `crypto.subtle` outside a secure context). Node's printed values are held as goldens in `test_dashboard.py`.

- **From build 24 (findings graphs, `391f3ff`):**
  this draws Nodes as 170 px boxes left to right in the graph's
  order, edges as arcs over them (under them against the order). If the editor lays Nodes out
  otherwise, change one or the other so the Report "draws the same layout".

- **Readings (ticket 39):**
  - "A list the Toolbox writes" is each Clean dataset's `columns.json`: the person names the
    Clean dataset's folder and picks its columns.json; its kind and the Split's part column are
    checked against `clean_dataset`.
  - The Types form (40) isn't built, so "the Types form's types" are a Clean dataset's
    columns.json types where one read holds the column; otherwise a kind tag, written to
    `columns.kinds`. The shape-only plan reads only the tags, as `run_plan` does from the Run
    file alone; prepared types reach the run's own plan.
  - "Never overwriting": a page can't list a folder, so the help asks for every
    causal-graph file, even to start a new graph. Choosing none when the Study holds one still
    offers version 1; the save message then says to move the file in keeping its name.
  - Build 24's note: the boxes' width (170), gap, margin and longest name are the Report's, and
    a test holds them to `charts_findings`; edges arc over (forward) and under (backward) as
    the Report's do, but neighbours are joined straight and the arc heights differ. Four or
    more Nodes scale the drawing down to the panel's width.
  - The Run plan the run made isn't run in Node.js in a test; it was driven in the Browser
    pane only.
- **Review (ticket 39, Standards and Spec, Sonnet).** Fixed: the `NODE_` goldens are now
  `PAGE_` (Node is a Causal graph's word); "editor" (avoided) is gone from names and
  docstrings; lambdas calling `__setitem__` are named functions; `versionRefusal` is called
  once; `loopRefusal` has its comment; `graphChanged` is `redrawGraphAndPanel`;
  `snippet_bytes` sits beside `snippet_rows`, tested; a paste is cut to 1 MiB like a file;
  the save-version test checks graph.py's version pattern; a refused latest file still moves
  the next version past it (found driving the page). Also found driving it: the dragged edge
  ended under the pointer and swallowed the drop, so no edge was drawn; it now lets the
  pointer through (tested). Answered: `run_plan._counted_caption` and the identifier-name
  patterns are read or copied from modules this ticket can't change (see "For other
  tickets"); `keyed`, `placeParts`, `attachParts` and `listedFields` keep their names, each
  with a comment saying what it returns; goldens can't run the script, as the user decided.
- **Beginner reader** (2026-12-04, Opus, on the page's text):
  `.scratch/eda-helper-v1-build/reports/39-beginner-reader.md`. Done: stop 1 (the new Node's
  help says the right-hand end is the Target's place and to move it earlier); stop 2 (the
  lists read "Columns to estimate the influence of" and "Columns recorded before those", with
  help saying the run holds the second fixed); stop 3 (a help line over the table says what a
  Predictor tick does and what a kind tag is; the heading reads "Type, or a kind you tag";
  "No kind tagged"; the message says tags go into the Run file); stop 4 (choose every file
  even to start a new graph); stop 6 ("This is the Run plan the run will make, worked out here
  from the Run file alone"; "Every check the Run file alone can run passed"); and "the prepare
  Workflow", "that the graph or the Run plan uses", "the Run plan's Decision", "The Run plan's
  table" for the raw id, "as a whole number", "The Toolbox would refuse to save this graph",
  "Renamed A to B", the file named in "leaving … as it is", the "(1)" warning on saving, and
  the drawing's help on what each Node says under its name. Left: stop 5 and "categorical"
  and the Target's dataset sentence are run_plan.py's and graph.py's own sentences, which the
  page ports word for word (31's and 14's); "adjustment set" and "Benjamini-Hochberg" are
  `run_plan.MAKES` (31); whether the made plan is stale after an edit is the Proposal's stale
  notice (34).
- **For other tickets (from 39):**
  - **31:** `run_plan._counted_caption(workflow)` is read by `dashboard.run_plan_data`; make it
    public (say `counted_caption`) and the page will read it by that name.
  - **`column_types` (its owner):** the page copies `_has_identifier_name`'s two patterns as
    `dashboard.IDENTIFIER_NAME_PATTERNS`, held by a test over 24 names; exposing them as a
    public constant would make one source.
  - **40 (Types form):** the Run plan panel reads a Clean dataset's columns.json for types; if
    the Dashboard should read the Types form's CSV instead, name its headers and the page can
    read it the same way.
  - **14 / 31:** "Period set" (run_plan's Period-column refusal) isn't in CONTEXT.md.

- Cleanup sweep, commit 0280d7a: `run_plan._counted_caption` is `run_plan.counted_caption`; `dashboard.py` reads it by that name and `dashboard.html` was rebuilt.

- **From build 43 (effects steps, `94a0a35`):**
  saving the search's Proposal should keep its `notes`, which start "Found
  by the tiered PC-stable search", so a later run knows the graph was searched.

- **Done in cleanup sweep 2 (`95f09aa`):** the Dashboard keeps a graph search's notes when its graph is drawn to save.
