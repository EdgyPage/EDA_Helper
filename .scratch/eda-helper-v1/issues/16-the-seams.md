# The seams: inputs, steps, outputs, and adding to the suite

Type: grilling
Status: resolved
Blocked by: 13, 14, 15, 23

## Question

HITL. Using `codebase-design`: where the seams sit between reading data, each step (profile, cast, clean, transform, associate, test, model, find Periods), and writing Artifacts and the Report; how a step makes a Proposal and cites its Artifacts; and the one way a new model, test or transform is added. Weigh this against the standard's "No abstraction to study first": a registry may be right inside the Toolbox even if the user never sees it. Name the public functions a Jupyter user calls.

## Comments

2026-12-03, the user (Q25, Q28): the Workflow is the top seam, as in SQL-Composer (one
`workflows.py` defining each Workflow's steps, start materials and end artifacts, which draws
the overview). Every input is a list, even of one: design for the general case.

2026-12-03, the user: Lineage is carried through every step: no step may change a Predictor without adding to its lineage.

2026-12-03, the user (round of Q32–Q42): (Q38) a Study's data splits are subfolders, processed as batches by downstream Workflows. (Q35) one-off cleaning scripts run before prepare's type inference.

2026-12-03, the user (Q101-Q107): accept all.

## Answer

Settled with the user, 2026-12-03 (Q101-Q107), with `codebase-design`.

- **Public names** (Q101), all a notebook calls: `eh.new_study(folder)`,
  `eh.open_study(folder)`, `study.new_run(workflow, name)`, `study.open_run(name)` (prints how
  far the run got), `run.apply_edit(path)`, `run.go()` (runs to the next open Decision or the
  end), `run.decide(proposal_id, answer, reason=...)`, `run.accept_all()`, and `to_csv()` on a
  Clean dataset. Everything else is editing the Run file, in the notebook or the Dashboard;
  each Workflow notebook's cells are exactly these calls.
- **The step seam** (Q102): each step is a plain function that takes what it reads (columns,
  its Run file settings, earlier results) and returns its Proposals, its Artifacts as data,
  and its Lineage entries. It writes nothing. One runner writes everything: Artifacts, the
  Run file, checkpoints with their fingerprints, and the Lineage. Steps are tested on
  synthetic data without disk.
- **The suite** (Q103): one plain table per kind (models, tests, transforms, distributions,
  control charts), each row a method's name, function, the Target and Predictor types it
  applies to, and its tier. Each kind's functions share one shape. Adding a method is one
  function, one row, one Statistics guide entry and one test; no decorators, no base classes.
  ADR 0001 records why.
- **Lineage enforced in code** (Q104): a step changes or adds a Predictor only by returning a
  change record (its Raw data columns, reason, Artifact, Proposal id); the runner refuses a
  new column without one, and a test holds it.
- **Artifacts and Citations** (Q105): one writer; each Artifact a file in the Data packet
  under a stable id (CSV tables, JSON test results, own SVG graphs); a Citation is that id; the
  Report is built only from step results and Artifacts.
- **Lists and batches** (Q106): every Run file input is a list (datasets, Split folders,
  Targets, graphs); the runner loops, checkpointing each item. One run writes one Report, a
  section per Target with an index; its family is the run's Objective.
- **Files** (Q107): one flat `eda_helper/`: `study.py` and `run.py` (public names, runner),
  `workflows.py` (step lists, draws the overview), `read.py`, one steps file per Workflow,
  one file per suite table, `lineage.py`, `artifacts.py`, `page.py`, `dashboard.html`,
  `version.txt`. The exact list becomes `tools/toolbox_registry.py`.
