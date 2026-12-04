# The Study

Type: task
Status: resolved
Blocked by: 04, 05, 07, 08, 22

## What to build

`eda_helper/study.py`: `eh.new_study(folder)`, `eh.open_study(folder)`, `study.new_run(workflow,
name)` and `study.open_run(name)`, which prints how far the run got (ticket 07).

- The Study's folder, flat, every item carrying its version in its name and never changed once
  written: `raw/` (never written to), `cleaning/`, `clean-<dataset>-<n>/`,
  `causal-graph-<n>.json`, Derived sets `<kind>-<name>-<n>/`, `run-<workflow>-<slug>-<n>/`
  (`run.json`, `report.html`, `packet/`), `dashboard.html` copied from the Toolbox, and
  `overview.html`.
- The next version name, the one function for it; a Run file names the exact versions it reads.
- `new_run` writes a valid starting Run file for its Workflow (ticket 05) and returns the Run
  (its methods are ticket 37's).
- `overview.html`, generated through `page.py`: every run, its Objective, and which run fed
  which.
- If gap G2 has `new_study` copy the Cleaning script template into `cleaning/`, that copy.
- The end-to-end test of `eh.example_study()` (ticket 22's function makes a Study through
  `new_study`).

## Order with ticket 48

`new_run` makes the run's folder and Run file; it does not write the run's notebook. Ticket
48, which runs later (it is blocked by 37, which is blocked by this ticket), adds that call
to `new_run` in `study.py` with `notebooks.notebook_text` (G1, and ticket 01's gap on the
build's order; decided 2026-12-03 so no ticket calls a stub).

## Files

- `eda_helper/study.py`
- `tests/toolbox/test_study.py`, `tests/toolbox/test_example_study.py`

## Implements

v1-16 Q101 (the four public names here), Q107 (`study.py`); v1-23 Q45 (the overview lists the
Objectives; reusing one means copying a Run file), Q46 (versions in names, folders flat, the
layout sketch), Q47 (Derived sets beside the Clean dataset); v1-30 Q125 (the overview of every
run and which run fed which); v1-15 Q35 and v1-16 Q38 (the Study holds its Cleaning scripts;
data splits as subfolders processed as batches).

## Done when

- Tests hold: a new Study has the layout; opening one that isn't a Study is refused; versions
  increase and never overwrite; `open_run` prints the progress line; the overview names each run
  and what fed it; `example_study` makes a Study that opens.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The public docstrings, prints
  and refusals are what a user sees: the beginner reader reads them.

## Answer

Done, 2026-12-03, with `tdd` (seven slices, each red then green: the layout; making and
opening refused; the next version name; `new_run`; `open_run` and the fingerprints; the
overview; `example_study` end to end, which passed at once since `new_study` had landed). 31
tests in `tests/toolbox/test_study.py` and `tests/toolbox/test_example_study.py`.

- **`new_study(folder)`** makes `raw/`, `cleaning/` holding a copy of the Toolbox's
  `cleaning_template.py` under the same name (G2), `dashboard.html` copied from the Toolbox, and
  `overview.html`. It refuses a file, a folder that isn't empty, and a Study already there
  (saying to use `open_study`). A Study is a folder holding `raw/` and `cleaning/`.
- **`open_study(folder)`** refuses a folder that isn't a Study, writes the overview again, and
  copies the Toolbox's Dashboard over the Study's when they differ (a reading, below).
- **`next_version_name(study_folder, stem)`**: one past the highest `<stem>-<n>` or
  `<stem>-<n>.json` in the Study, so a version removed by hand is never named again; a
  `.partial` folder and a longer stem (`clean-orders-eu-7` for `clean-orders`) don't count.
- **`new_run(workflow, name)`** refuses an unknown Workflow or a name that isn't lowercase
  words joined by hyphens, or ends in `-<number>`, before writing anything; makes
  `run-<workflow>-<name>-<n>/` at the next version with `run_file.starting_run_file`
  written by `write_run_file`; writes the overview; prints where the Run file is; returns the
  Run. No notebook (ticket 48 adds that call), and its docstring no longer promises one.
- **`open_run(name)`** takes the name given to `new_run`, opening the latest version and
  saying so when there are several, or a run's folder name; refuses a name no run has
  (listing the runs) and one runs of two Workflows share. It prints "Opened the run ..." and
  then `checkpoints.progress_text` with each step's fingerprint now.
- **`step_fingerprints_of(study_folder, run_file)`**, new, the one function for a run's
  fingerprints, which `open_run` calls and the runner (37) must call: each step's
  `fingerprint_of` from the sections it reads (`workflows.py`), the inputs' versions when it
  reads `inputs`, each Cleaning script's name and `lineage.script_hash_of` when it reads
  `cleaning_scripts` (so an edited script redoes the step, as ticket 33 asks), the Toolbox's
  `version.txt`, and the step before it.
- **`write_overview(study_folder)`**, through `page.page`: a table of every run with its
  Workflow, its Objective's question, its Targets, what it reads (Raw data, split folders,
  Cleaning scripts, then each Clean dataset, Derived set and Causal graph with the run that
  made it) and the runs that read what it made ("Read by"). A run whose Run file can't be read
  gets a row saying why. Shown with a hostile Objective: escaped, `page.problems_in_page`
  and `offline_policy.external_references` both empty.

### Readings this ticket took (confirm or correct)

- **Which run made a Study item** is found by the copy of the Run file a Clean dataset keeps
  (`run.json`, ticket 04): the run whose `run.json`, or a file in its `history/`, is the same
  text. A Derived set (`write_derived_set`) and a Causal graph keep no such copy, so the
  overview says "traced to no run" for them, and the "Read by" column can't link through them.
  For ticket 42 (and any ticket that writes a Derived set or a Causal graph): keep a copy of
  the Run file that made it, and the overview traces it with no change here.
- **`open_study` refreshes the Dashboard** from the Toolbox when they differ, beyond the
  ticket's "copied from the Toolbox": a Study made by an older Toolbox would otherwise keep a
  Dashboard that may write edits the newer Run file check refuses. The person's edits live in
  Run files, so nothing is lost. Drop it if unwanted.
- **Run names**: lowercase letters, digits and hyphens, never ending in `-<number>`, so
  `run-explore-look-2-1` can't be mistaken for version 2 of `look`.
- **Data splits as subfolders (v1-16 Q38)**: nothing to build here; they live under `raw/`
  as Raw data does, the Run file names them in `inputs.split_folders`, and the overview lists
  them. Reading each as a batch is the runner's (37).
- **The overview** is written by `new_study`, `open_study`, `new_run` and `open_run`; it says
  the runner writes it too when a run writes something for later runs (see 37 below).

## Comments

**For ticket 37 (the runner):**
- **The Run's folder.** `run.py` was not this ticket's to edit, and `Run` has no constructor,
  so `study._run_in` makes `Run()` and sets `run._folder` (the run's folder; the Study's is
  its parent). Either keep that and read `self._folder` in the Run's methods, or give `Run`
  an `__init__(self, folder: Path)` and change `_run_in` to `Run(run_folder)`, which needs
  `eda_helper/study.py` in 37's Files for that one line.
- **Fingerprints:** call `study.step_fingerprints_of(study_folder, run_file)` for `go()`, so
  `open_run`'s progress and the runner's resuming agree. `run.py` importing `study.py`, which
  imports `run.py`, is a cycle: import it as `from . import study` and call
  `study.step_fingerprints_of` inside the method.
- **The overview:** call `study.write_overview(study_folder)` after a run writes a Clean
  dataset, Derived set or Causal graph, as the page says.
- **Recurring-task rows (R5)**, which this ticket can't add to `docs/agents/standards.md`:
  "A run's step fingerprints | `study.step_fingerprints_of` (32)"; the text hash, carried from
  05 and 07 (`run_file.hash_of`, `checkpoints.fingerprint_of`, `lineage.script_hash_of` are
  three SHA-256 lines); and ticket 04's "A fixed-edge histogram | `cache.histogram_of` (04)" and
  "Reading a column folder's index or a column's entry | `cache.read_column_index`,
  `cache.read_column_entry` (04)", which 04 handed to the next ticket blocked by it (31 or 32).

**For ticket 48:** `new_run`'s docstring no longer says it writes the run's Workflow
notebook, and its printed line says only to edit the Run file and call `run.go()`; say where
the notebook is in both when the notebook call goes in.

**Code review** (2026-12-03, `code-review`, fixed point `9839bb3`, the change uncommitted;
`review-standards` and `review-spec` on Sonnet).

Standards axis, fixed: the run folder as a 4-tuple indexed `run[1]`..`run[3]` is now a small
frozen `RunFolder` dataclass (and the twice-repeated folder-name list went with it);
`_latest_run_named` returned more than its name said, now `_run_to_open`; `RUN_NAME`,
`VERSION_ENDING`, `RUN_FOLDER` are patterns, now `*_PATTERN`; the table row's HTML written
twice is now `_table_row`; `_run_in`'s docstring points here.
Standards axis, answered: "Study item" in docstrings is `run_file.py`'s phrase already (05),
never shown to a user, and not the Unit's "item"; `write_overview` and `step_fingerprints_of`
are module functions other Toolbox files call, not public names (`__all__` and the Study's
methods are unchanged, and `test_public_names.py` holds them); `run_file["inputs"][key]` on a
`dict[str, object]` follows `run_file.py`'s own reading of a checked Run file; the two
Dashboard copies differ (one compares first), so each stays plain.

Spec axis, fixed: nothing wrong was found. Answered: Derived sets and Causal graphs traced to
no run, the Dashboard refresh, the name rule, Q38 and the overview's writers, in the readings
above; `progress_text` takes each step's fingerprint now, as ticket 07 wrote it, and a test
holds that a changed input makes the step run again; it names no open Proposal, so
`open_run`'s docstring now says "the step `run.go()` carries on at" (what the run waits on
for a Decision is 37's and 48's to print).

**Beginner reader** (2026-12-03, Opus, on the public docstrings, prints, refusals and the
overview's words). Ten stops, two overclaims; done:
- stop 1, costliest ("each Node's effect on a final Target"): now "how much each Node (one
  business quantity, such as staff on shift) changes the Target measured at the graph's last
  Node";
- stop 2 ("here or in the Dashboard"): now "in the Dashboard (open <study>/dashboard.html in
  a browser) or in a text editor. Then call run.go().";
- stop 3 ("Feeds"): the heading is now "Read by";
- stop 4 and the "made by" overclaim: "traced to no run", and the page says how a run is
  traced (a Clean dataset keeps a copy of the Run file that made it);
- stop 5 (a refusal's example name unlike the user's): the example is gone; it lists the runs;
- stop 6 ("Derived set"): glossed on the page, "columns a run made for later runs, such as a
  Period column";
- stop 7 (Targets on a prepare run): "not used by prepare";
- stop 8 (does refreshing the Dashboard lose edits?): `open_study` says edits live in Run
  files;
- stop 9 (the name rule): `"2025-review" is a name, "review-2025" isn't` in the docstring;
- stop 10 (where `run` comes from): `>>> run = study.new_run(...)` and `open_run(...)`;
- the page understating when it is written: it now names the runner's writes too.
Left: the template `new_study` copies is ticket 33's stub, read there.

**Full suite:** at the commit, `tests/repo/test_standard.py` fails only on ticket 31's
`run_plan.py` and `test_run_plan.py` (line length), in progress in this checkout.

- **From build 48 (notebooks, `9235781`):**
  `open_study` could resolve its folder, so `open_study("..")` names
  the Study in the overview and refusals; the notebook could then open `".."` and the Study
  be renamed.

- **Done in the fix wave (`170bc68`):** `open_study` resolves its folder, so `open_study("..")` names the Study.
