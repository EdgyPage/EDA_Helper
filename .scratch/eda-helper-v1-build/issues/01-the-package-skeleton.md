# The package skeleton, every registry row, and the shared records

Type: task
Status: open
Blocked by: v1-04

Before starting: gaps G1, G2 and G4 in the map's Notes must be answered, since they fix the
last registry rows (the Workflow notebooks, the Cleaning script template) and
`example_study`'s signature. Ticket v1-04 must have landed `tools/toolbox_registry.py`.

## What to build

The flat `eda_helper/` folder with every file v1 will hold, so no later ticket adds a
registry row and parallel tickets never clash on the registry. Each file but the four below is
a stub: a module docstring naming its one job and the build ticket that writes it, and, for a
file whose functions others call, those functions' signatures with type hints, raising
`NotImplementedError` until their ticket lands.

Written in full here:

- `__init__.py`: sets numpy's thread variables (`OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`,
  `MKL_NUM_THREADS` and the like) to 1 before anything imports numpy, and warns, in plain
  words, when numpy was already imported (v1-07, v1-14 Accept B). Brings the four module-level
  public names, `new_study`, `open_study`, `guide` and `example_study`, from their files. The
  other seven public names are methods (`Study.new_run`, `Study.open_run`, `Run.apply_edit`,
  `Run.go`, `Run.decide`, `Run.accept_all`, and `to_csv` on a Clean dataset), stubbed in
  their files with their v1-16 Q101 signatures.
- `records.py`: the plain records every step and writer shares, as dataclasses with no
  methods beyond what a dataclass gives: `Proposal` (stable id such as `type:order_date`,
  step, columns, the change, evidence summary, Artifact ids, and the Run plan's Refuse and Warn
  checks, v1-14 Q96, v1-31 Q129); `Decision` (Proposal id, accept, change or reject, new
  value, reason, date, made in bulk, stale; v1-14 Q96, Q98); `ChangeRecord` (the new or
  changed column, its Raw data columns, reason, Artifact id, Proposal id; v1-16 Q104);
  `LineageEntry` (step, reason, Artifact id, Decision id, or "left as it was"; v1-13);
  `ArtifactData` (stable id, kind: table, test result or graph, title, caption, n, and its
  data; v1-16 Q105); `LedgerEntry` (one test run, shown or not; v1-13 Q49); `Claim` (its
  text, n, estimate and 95% interval, effect in business units then standardized, primary or
  exploratory, Citations, guide entries, each assumption and whether it held, and the reason
  when greyed; v1-13 Q49, Q51, v1-18); `StepInputs` (the columns it reads, its Run file
  sections, earlier steps' results by step name) and `StepResult` (Proposals, Artifacts,
  change records, Lineage entries, ledger entries, Claims; v1-16 Q102). A step is a plain
  function from `StepInputs` to `StepResult` that writes nothing.
- `refusals.py`: `refuse(message) -> NoReturn`, the one way the Toolbox refuses.
- `version.txt`: only if v1-04 or v1-05 hasn't made it; never a new version number.

The registry lists, beside those (R6 gives the names' origin):
`read.py` (02), `column_types.py` (03), `cache.py` and `clean_dataset.py` (04),
`run_file.py` (05), `lineage.py` and `artifacts.py` (06), `checkpoints.py` (07), `page.py`
(08), `workflows.py` (09), `streamed_fits.py` (10), `effect_sizes.py` and `intervals.py`
(11), `split.py` (12), `associations.py` and `collinearity.py` (13), `graph.py` (14),
`graph_data.py` (15), `period_search.py` (16), `units.py` (17), `suite_distributions.py`
(18), `suite_control_charts.py` (19), `suite_transforms.py` (20), `wording.py` (21),
`example.py` (22), `charts_distributions.py` (23), `charts_findings.py` (24), `guide.py` and
`guide.html` (25), `suite_tests.py` (26), `suite_models.py` (27, 35), `segments.py` (28),
`period_tests.py` (29), `effects_models.py` (30), `run_plan.py` (31), `study.py` (32),
`cleaning.py` and the Cleaning script template, as G2 names it (33), `dashboard.py` and
`dashboard.html` (34, 39), `leads.py` (36), `run.py` (37), `report.py` (38),
`steps_prepare.py`, `steps_explore.py`, `steps_periods.py`, `steps_effects.py` (40-43),
`report_prepare.py`, `report_explore.py`, `report_periods.py`, `report_effects.py` (44-47),
and the Workflow notebooks' file or files, as G1 decides (48).

Each `steps_*.py` stub holds one function per step of its Workflow, in the order v1-23 Q44
lists them, with the Run plan first in explore, periods and effects (v1-31 Q130) and the graph
check and search in effects (v1-21 Q79, Q108); each `report_*.py` stub holds the function its
Workflow's Report step calls. Ticket 09 lists exactly these, and tickets 40 to 47 fill them in
without renaming or adding steps, so `workflows.py` is never shared by parallel tickets.

Also: `tests/toolbox/synthetic.py`, small generators the build's tests share (a seasonal
daily table over two years with a Grouping column, a Unit key, skewed and yes/no columns; its
Raw data as strings with `NULL`, empty and `N/A` markers; CSV files and a zip of CSV members
written in chunks), read-only after this ticket. `docs/guide/_template.md`, the seven-part
entry with its level badge and a "source checked: yes or no" line (v1-29 Q118, Q120). And
the "One function per recurring task" table in `docs/agents/standards.md`, seeded with each
recurring task this plan knows and the one function each later ticket writes for it:
refusing (`refusals.refuse`), escaping page text and JSON in a script (`page.py`), writing
an Artifact (`artifacts.py`), adding a Lineage entry (`lineage.py`), reading and writing the
Run file and its hash (`run_file.py`), a step's fingerprint (`checkpoints.py`), streaming
Raw data chunks (`read.py`), opening a cached column, exact quantiles and a seeded stated
sample (`cache.py`), bootstrap, block-bootstrap and Unit-resampled intervals, Holm and
Benjamini–Hochberg (`intervals.py`), banned wording (`wording.py`), the next version name in
a Study (`study.py`), and a Segment's error measures (`segments.py`).

## Files

- `tools/toolbox_registry.py` (rows only; `may_import` stays as v1-04 wrote it)
- `eda_helper/` every file listed above (stubs, and the four written in full)
- `tests/toolbox/synthetic.py`, `tests/toolbox/test_public_names.py`,
  `tests/toolbox/test_records.py`, `tests/toolbox/test_threads.py`,
  `tests/toolbox/test_refusals.py`
- `docs/agents/standards.md` (the recurring-task table only)
- `docs/guide/_template.md`

## Implements

v1-16 Q101 (public names), Q102 (the step seam), Q104 (change records), Q105 (Artifacts),
Q107 (one flat folder; the exact list becomes the registry); v1-29 note and v1-30 Q124 (the
tenth and eleventh public names); v1-07 and v1-14 (threads before numpy); v1-14 Q96, Q98;
v1-13 Q49; v1-31 Q129; v1-29 Q118.

## Done when

- A test holds that `eda_helper`'s public names are exactly the eleven (no new public name
  without a ticket), and that each public stub's signature matches v1-16 Q101.
- A test, in a fresh Python, holds that importing `eda_helper` sets the thread variables
  before numpy loads, and warns when numpy came first.
- The registry tests pass: the folder holds exactly the registered files and imports only what
  each may.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The public stubs'
  docstrings are what a user sees: the beginner reader reads them.
