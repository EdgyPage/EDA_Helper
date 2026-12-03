# The Workflows, their Objectives, and the Study

Type: grilling
Status: open
Blocked by: -

## Question

HITL. Settle the four Workflows (prepare, explore, effects, periods) as SQL-Composer settles
its own (`../SQL-Composer/docs/workflows.md`, and its `CONTEXT.md` entry for Workflow): each
one's start materials, end artifacts and ordered steps, and which steps are Decisions. Settle
what an Objective holds (the question, its Targets, hypotheses stated before results) and how
it shapes the Report (primary findings answer it; everything else is exploratory). Settle the
Study folder's layout: its Clean datasets, Causal graph, Objectives, each Run file,
Report and Data packet, and how runs hand results to each other (a Clean dataset to every
Workflow; a Period column and segments to explore and effects); and the generated overview
of which run fed which.

## Comments

2026-12-03, the user (Q26): a Workflow always runs its full list of steps. The Objective
frames and labels the results (primary or exploratory); it never switches a step off. The
file each run is driven by is its **Run file** (Q30).

2026-12-03, the user (round of Q32–Q42): (Q38) the Run file names the cluster columns (location, customer), and the Toolbox proposes high-count categoricals as candidates. Since a Study is its own folder, data splits can be subfolders that downstream Workflows process as batches (SQL-Composer's batch idea). (Q37) Objectives carry hypotheses mostly as the user's notes; the held-back split is kept regardless. (Q35) The Study holds its one-off cleaning scripts.
