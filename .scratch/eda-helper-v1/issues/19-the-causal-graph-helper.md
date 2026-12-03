# The HTML control dashboard and the Causal graph editor

Type: grilling
Status: resolved
Blocked by: -

## Question

HITL. The Causal graph is the default view and the standard way into a run (the user,
2026-12-03). Settle: what a Node is (a business quantity, and how it relates to columns and
datasets); what attaching a dataset to a Node means; how the user draws and edits the graph in
an offline HTML editor (adding Nodes and edges, loading a saved file back with
`<input type="file">`, saving by download); the config file it exports (format, readable by a
person, structure readable back by Python and by the editor; JSON or TOML, given `tomllib`
reads but doesn't write); what of the run lives in that file versus in code (Preparation
stays in code); and how the Report draws the graph with each Node's findings, read from what
the Toolbox exported (ticket 11: a `file://` page embeds its data). The hard case, a Target
tracked across Nodes, is ticket 21.

## Comments

2026-12-03, the user (Q27): the HTML is a control dashboard for any Workflow, not only a graph
editor: it reads a Run file and exports an edit that the Workflow's notebook reads
and runs. Both the notebook and the dashboard are kept for now, so this ticket settles what
the dashboard edits (the Causal graph, and which other settings) and how its edit reaches the
notebook. The Run file's format is settled with ticket 14.

2026-12-03, the user (Q57-Q60): accept all.

## Answer

Settled with the user, 2026-12-03 (Q57-Q60).

- **The Run file is JSON** (Q57): indented, a fixed key order, a `notes` field wherever a
  comment would go. Python and the browser both read and write it with nothing added.
- **How the Dashboard's edit reaches the notebook** (Q58): the Dashboard opens `run.json`
  with a file picker and downloads `run.edit.json`, the whole proposed Run file plus the hash
  of the version it started from. The notebook's first cell runs `apply_edit(path)`, which
  refuses if the Run file changed since, shows what will change, writes the new Run file and
  keeps the old one in the run's history. Nothing is overwritten silently.
- **What the Dashboard edits** (Q59): everything in a Run file but code: the Objective,
  Targets and Predictor lists, the Causal graph, and the answers to Proposals (accept,
  change or reject, with a reason), each shown with its evidence summary and a link to its
  Artifact (the packet's SVG files open as images on a `file://` page).
- **A Node** (Q60) is a named business quantity with one or more attached Clean datasets,
  each naming the columns that measure it and its Unit key if it has one; the last Node holds
  the Target. The user places Nodes left to right in time order and drags one to another for
  an edge; a cycle is refused as it is drawn; a side panel attaches datasets and columns from
  a list the Toolbox writes. The Report draws the same layout with each Node's findings.
- **One Dashboard page** serves every Workflow, showing the panels the Run file's Workflow
  uses. The Causal graph is the Study's (`causal-graph-<n>.json`, ticket 23); a run's
  record keeps a copy of the one it read.
