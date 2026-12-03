# The seams: inputs, steps, outputs, and adding to the suite

Type: grilling
Status: open
Blocked by: 13, 14, 15, 23

## Question

HITL. Using `codebase-design`: where the seams sit between reading data, each step (profile, cast, clean, transform, associate, test, model, find Periods), and writing Artifacts and the Report; how a step makes a Proposal and cites its Artifacts; and the one way a new model, test or transform is added. Weigh this against the standard's "No abstraction to study first": a registry may be right inside the Toolbox even if the user never sees it. Name the public functions a Jupyter user calls.

## Comments

2026-12-03, the user (Q25, Q28): the Workflow is the top seam, as in SQL-Composer (one
`workflows.py` defining each Workflow's steps, start materials and end artifacts, which draws
the overview). Every input is a list, even of one: design for the general case.

2026-12-03, the user: Lineage is carried through every step: no step may change a Predictor without adding to its lineage.

2026-12-03, the user (round of Q32–Q42): (Q38) a Study's data splits are subfolders, processed as batches by downstream Workflows. (Q35) one-off cleaning scripts run before prepare's type inference.
