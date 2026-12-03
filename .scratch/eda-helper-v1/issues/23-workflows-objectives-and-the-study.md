# The Workflows, their Objectives, and the Study

Type: grilling
Status: resolved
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

2026-12-03, the user (round Q43-Q60): (Q46) "Some studies may use different versions of
inputs and outputs... a structure that has version control baked in to the names so we can
keep directories as flat as possible ie use causal graph 2". (Q47) "might want to make a whole
new set to accommodate different decision criteria for similarly named periods unless this
is all part of one workflow run already." Accept all else.

2026-12-03, the user (Q61, Q62): the Split's parts are the **Training part**, the
**Validation part** and the **Confirmation part** ("test" already means a statistical test);
a versioned set of columns one run writes for later runs is a **Derived set**.

## Answer

Settled with the user, 2026-12-03 (Q43-Q47).

- **Transforms are proposed in prepare** (Q43), Target-blind, each added as a new column
  beside its raw one, with its Lineage entry. Explore shows both and uses what the Decision
  kept; it proposes no transform of its own.
- **Each Workflow's steps** (Q44), Decisions marked ◆, defined in one place with a generated
  overview, as SQL-Composer's `workflows.py`:
  - prepare: read Raw data as strings and profile it; run the Cleaning scripts; propose
    types ◆; propose missing markers, drops, constant and identifier columns ◆; propose
    transforms ◆; propose the Split ◆ (ticket 13, ticket 26); export the Clean dataset and
    its Report.
  - explore: read the Clean dataset and Objective; each Predictor's whole distribution, fits
    before and after transforms; each Predictor against each Target (tests, effect sizes);
    collinearity, propose VIF pruning ◆; naive and pruned models; Segments and Leads;
    confirm; Report.
  - effects: read the Causal graph and its datasets; check it (time order, Unit keys,
    coverage); each Node's adjustment set; one total-effect model per Node; robustness;
    confirm; Report on the graph. No Decision step: the drawn graph is the Decision.
  - periods: read a dated Clean dataset; week-by-week distribution distances; find
    Periods; test on held-out time; propose a Period column ◆; Report.
- **An Objective** (Q45) is written inside its Run file: the question in one sentence, the
  Targets each with the Predictors offered for it, optional declared hypotheses (the family
  Holm covers), and notes. Each run answers one Objective; the Study's generated overview
  lists them; reusing one means copying a Run file.
- **Versions in names, folders flat** (Q46). Every thing a Study keeps carries its version in
  its name, such as `causal-graph-2.json` or `clean-orders-3/`, and is never changed once
  written: a change writes the next number. A Run file names the exact versions it reads, and
  its record keeps a copy of the graph it used. A sketch, whose exact names ticket 16 fixes:

  ```
  <study>/
    raw/                     Raw data, never written to
    cleaning/                Cleaning scripts
    clean-<dataset>-<n>/     a Clean dataset: one file per column, its record and Lineage
    causal-graph-<n>.json
    <kind>-<name>-<n>/       a set of columns a run made for later runs (Q47)
    run-<workflow>-<slug>-<n>/   run.json, report.html, packet/
    dashboard.html           copied from the Toolbox
    overview.html            generated: every run, its Objective, which run fed which
  ```
- **Handing results on** (Q47). What a run makes and uses itself stays in that run. What
  later runs read (a Period column, Segment columns) is written as its own versioned set
  beside the Clean dataset, row-aligned with it, such as `periods-weekly-2/`: two runs with
  different Decisions make two sets, never one overwritten. Its name in the glossary is
  settled in round 2.
