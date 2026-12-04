# The package skeleton, every registry row, and the shared records

Type: task
Status: resolved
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

## Answer

Done, 2026-12-03, with `tdd` (each slice red, then green; the thread test's red shown by
disabling the thread loop).

- **The folder:** `tools/toolbox_registry.py` lists all 56 files v1 holds, each with the build
  ticket that writes it; `may_import` is unchanged. Written in full: `__init__.py`,
  `records.py`, `refusals.py`. `version.txt` ("EDA Helper 0.1.0", the user's number) was
  written by the v1-05 session and is committed here with its row. The other 52 are stubs: a
  module docstring naming the file's one job and its ticket, and the signatures others call,
  raising NotImplementedError. G1's notebooks are written by `notebooks.py` (48), so no
  `.ipynb` ships; G2's template is `cleaning_template.py` (33), which `new_study` copies.
  `guide.html` and `dashboard.html` are one-line placeholder pages until 25 and 34 build them.
- **Public names:** `eda_helper.__all__` is the five functions (`new_study`, `open_study`,
  `guide`, `example_study`, and `to_csv(clean_folder, csv_path)` per G3, in
  `clean_dataset.py`); the six methods are `Study.new_run`/`open_run` (`study.py`) and
  `Run.apply_edit`/`go`/`decide`/`accept_all` (`run.py`). `tests/toolbox/test_public_names.py`
  holds exactly eleven, each signature, a docstring on each, and that every registered Python
  file imports and has a docstring.
- **Threads:** `__init__.py` sets six thread variables to 1 (overwriting any set) before it
  imports any of its own files, and warns in plain words when numpy came first.
  `tests/toolbox/test_threads.py` holds both in a fresh Python, through two `ALLOWED` entries
  the user approved in the session. `tests/conftest.py` now imports `eda_helper` first, so the
  suite runs as a notebook does and no later test trips the warning (an error under the
  suite's `filterwarnings = error`) by importing pandas before the Toolbox.
- **The step seam:** `records.py`'s dataclasses, built by keyword, required fields first;
  `tests/toolbox/test_records.py` holds every field by name and order. Each `steps_*.py` holds
  its Workflow's steps in ticket 09's order: prepare `raw_data_profile`, `cleaning_scripts`,
  `type_proposals`, `column_proposals`, `transform_proposals`, `split_proposal`,
  `clean_dataset_export`; explore `run_plan_proposal`, `clean_dataset_and_objective`,
  `distributions`, `predictors_against_targets`, `collinearity_and_pruning`, `models`,
  `segments_and_leads`, `confirmation`; effects `run_plan_proposal`, `graphs_and_units`,
  `graph_checks`, `graph_search`, `adjustment_sets`, `node_effects`, `robustness`,
  `confirmation`; periods `run_plan_proposal`, `dated_clean_dataset`, `weekly_distances`,
  `found_periods`, `held_out_tests`, `period_column_proposal`. Each `report_*.py` holds
  `<workflow>_report(inputs: StepInputs) -> str`, the Report's HTML from the earlier results,
  which the runner writes.
- **Also:** `tests/toolbox/synthetic.py` (and `test_synthetic.py`, added to hold what it
  promises, since it is read-only after this), `docs/guide/_template.md`, and the recurring-task
  table seeded with 22 rows.

### Readings this ticket took (confirm or correct)

- **Records beyond the ticket's list**, since `records.py` is read-only after this and stage 1
  shares it: `CleaningScriptRecord` (G2's Lineage record) and `StepResult.cleaning_scripts`;
  `Sample` and `StepResult.samples` (v1-13 Q49: every Report shows each sample with its size
  and seed; 04 draws them, 10 and 28 use them); `LineageEntry.column`, `raw_columns` and
  `accepted_in_bulk` (v1-14 Q98; build ticket 06 marks entries accepted in bulk); `ArtifactData.svg` (v1-16
  Q105's standalone SVG beside a graph's data); `StepInputs.study_folder`, since prepare's first
  step reads Raw data and explore's second reads a Clean dataset (a step still writes nothing;
  every other step is tested without disk, with no folder).
- **`decide(proposal_id, answer: object, *, reason="")`**: Q101 named the call, not the types.
  A change's value may be a list (an ordinal's order), so `answer` takes "accept", "reject" or
  the new value, and the runner (37) checks it; `reason` is keyword-only, as Q101 wrote it.
- **A Report step returns text**, `str`, not a `StepResult`: a Report is one HTML page, which
  the runner writes, and no record holds one.

### Gaps for the user

- **G1 and the build's order.** G1 has `new_run` (32, stage 2) write each run's notebook, but
  the code that writes it is `notebooks.notebook_text` (48, stage 6), so 32's `new_run` would
  call a stub. Either 32 writes the notebook only once 48 lands (48 then needs `study.py`,
  which it doesn't list), or 48 moves before 32. Not decided here.
- **A text hash recurs** (a Run file's hash, 05; a fingerprint, 07; a Cleaning script's hash,
  33) with no row: each is one `hashlib` line, and the three tickets run in different stages.
  By R5, the first ticket blocked by two of them that meets the repeat adds the row.

## Comments

**Code review** (2026-12-03, `code-review`, fixed point `760e6f2`, the change uncommitted;
`review-standards` and `review-spec` on Sonnet).

Spec axis: nothing missing, nothing wrong. Beyond the ticket, each answered:
- extra records and fields, `StepInputs.study_folder`: see "Readings" above;
- `tests/conftest.py` imports the Toolbox first: kept, see "Threads" above;
- `test_synthetic.py` not in Files: kept, it holds a read-only shared file;
- the guide template's `Kind:` and `Runs as:` lines: kept, G5 has a Methods entry name its row
  or function, and v1-29 Q119 splits Methods from Ideas;
- the table's functions stubbed with signatures: as the ticket asks for files others call.

Standards axis, fixed:
- `decide`'s `answer: str` was untrue for a changed value: now `object`, with examples, and
  the pin in `test_public_names.py` changed with it;
- "feature" (`period_search.py`) and "history" (`Run.apply_edit`), glossary words to avoid:
  reworded;
- `__init__`'s "accepts every open Proposal" contradicted `accept_all`: now "that needs no
  reason";
- the placeholder pages named build tickets to a user: now "isn't built yet";
- the Run plan step and opening a Clean dataset recur with no row: stubbed
  `run_plan.run_plan_result` and `clean_dataset.open_clean_dataset`, with rows;
- step functions `run_plan` and `collinearity` would hide the modules of the same name inside
  their files: renamed `run_plan_proposal` and `collinearity_and_pruning`;
- `CleaningScriptRecord.hash` shadowed a builtin and said not what of: `script_hash`;
- required fields after defaulted ones in `Decision`, `LedgerEntry`, `Claim`: reordered, and a
  test now holds it;
- `banned_phrases_in`'s two bools could be swapped: keyword-only;
- the test's `record: type`, the thread script's reused `name` and unhinted method, and
  `synthetic.py`'s repeated chunk loop: renamed, hinted, shared.

Standards axis, answered and left:
- `confirmation` in two steps files: two different steps (models against effects);
- `lineage.json` and the graph's JSON read and written with no row: each in one file, named by
  its own ticket;
- the text hash: see "Gaps for the user";
- `id` on records shadows a builtin: it is the tracker's word ("stable id"), on an attribute;
- `guide` the function hides the module `eda_helper.guide`: a decided public name; the Toolbox
  imports from `.guide` as usual;
- strings for fixed sets (`answer`, `kind`, `family`, `workflow`): plain types, as "Type
  hints" and "No abstraction to study first" ask;
- ticket numbers repeated in stub docstrings, messages and the table: they go as each ticket
  lands;
- the guide template and the instruction rules: the rules bind a doc a person follows step by
  step at run time; the template is an author's form, read by 25's builder.

**Beginner reader** (2026-12-03, Opus, on the public docstrings):
[report](../reports/01-beginner-reader.md). Fourteen stops; done:
- stop 2 (where the first calls go): the package docstring says to make or open a Study in a
  notebook of your own, then run each run from its Workflow notebook;
- stop 4, costliest (what the Run file holds, where the Target goes): the package docstring
  and `new_run` say it is `run.json`, holding the Objective, Targets and Predictors;
- stops 3, 6, 8 (the Dashboard, the four Workflows, Cleaning scripts): `new_study` and
  `new_run` say what each is, one line each;
- stops 12, 13 ("Run plan", "accept all" promising more): `accept_all` says what it leaves and
  what a Run plan is;
- stop 1 ("Artifact"): glossed in the package docstring's first line; stop 11 ("the value to
  use instead"): two examples in `decide`;
- both overclaims: "honest Report" dropped, and the example Study holds "several problems real
  Raw data often has".
Left for their tickets: stop 7 (does `open_run` take the name or the folder, and two runs of
one name) is 32's; stop 14 (finding a Clean dataset's latest number) is 32's and 52's README;
stops 5, 9, 10 (Causal graph, Data packet, Target, each a moment) are glossary words the README
tutorial (52) introduces.
