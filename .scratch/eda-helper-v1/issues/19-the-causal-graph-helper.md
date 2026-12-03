# The HTML control dashboard and the Causal graph editor

Type: grilling
Status: open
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
