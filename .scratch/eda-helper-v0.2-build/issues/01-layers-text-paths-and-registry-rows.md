# Layers, `text`, `paths` and every 0.2 registry row

Type: task
Status: resolved
Blocked by: v1b-65

v1's build must be finished and pushed first (the 0.2 map's "When it starts").

## What to build

The layer rule D04 Q2 decided, the two foundation modules it needs, and every Toolbox file
0.2 adds, registered once so no later ticket touches the registry (as v1's 01 did).

- **The layers.** A `LAYERS` table in `tools/toolbox_registry.py`: L0 foundation, L1 storage
  and reading, L2 statistics, L3 pages and graphs, L4 steps, L5 Workflow Reports, L6 running
  and the Study (research 02's role table is the starting read). A module imports its own layer
  or a lower one, never a higher one. Two tests in `tests/repo/test_toolbox_registry.py`: no
  upward import, and no import cycle. No list of known breaks.
- **The fixes that make the tests pass** (D04 Q2): `number_text`, `MINUS` and `tokens_css` move
  from `page` into a new L0 `text.py`, which `page` re-exports; `artifact_of` and
  `CHECK_METHOD` move from `run_plan` into `artifacts`; the Study's folder names and
  `next_version_name` move from `study` into a new L1 `paths.py`, which closes the cycle.
- **`paths.py` in full** (D03 Q10): the one place the Toolbox folder is found (today four ways:
  `study`, `dashboard`, `guide`, `report`) and the fixed file names are written (`run.json`,
  `lineage.json`, `packet`, `version.txt`), every literal elsewhere replaced by its name.
- **Every 0.2 file's row, and a stub for each** (reading R3 gives names and layers): `text.py`,
  `paths.py` (both in full), and stubs of `rules.py`, `rules.json` (an empty object),
  `costs.py`, `run_summary.py`, `notes.py`, `missing_data.py`, `data_quality.py`, `leakage.py`,
  `model_cards.py`, `graph_menu.py`, `comparing.py`, `steps_describe.py`, `report_describe.py`,
  `predictions.py`. A stub is a module docstring naming its one job, and nothing that names a
  ticket (reading R8); the registry's comment beside each row names the build ticket that
  writes it.

## Files

- `tools/toolbox_registry.py`, `tests/repo/test_toolbox_registry.py`
- `eda_helper/text.py`, `eda_helper/paths.py` (new, in full), and the fourteen stubs above
- changed for the moves and the path names: `eda_helper/page.py`, `artifacts.py`,
  `run_plan.py`, `report.py`, `period_search.py`, `effects_models.py`, `suite_tests.py`,
  `study.py`, `run.py`, `steps_prepare.py`, `steps_explore.py`, `steps_periods.py`,
  `steps_effects.py`, `clean_dataset.py`, `report_prepare.py`, `dashboard.py`, `guide.py`,
  `lineage.py`; `eda_helper/dashboard.html` only if what `dashboard.py` builds changes
- `tests/toolbox/test_text.py`, `tests/toolbox/test_paths.py`, and the moved functions' tests

## Implements

D04 Q2 (layers, the cycle and its three fixes); D03 Q10 (one `paths.py`); D01 Q2 (a layer rule
in the registry); D02's findings (the cycle, the eight upward imports, the four ways the folder
is found).

## Done when

- The layer and cycle tests pass on the Toolbox with no exceptions listed, and each fails on a
  planted upward import and a planted cycle.
- The registry tests pass: the folder holds exactly the registered files.
- No Toolbox file but `paths.py` names the Toolbox folder or a fixed file name.
- Nothing a user sees changes (no beginner reader), and no stub names a ticket.
- The Definition of done.

## Comments

**Seams tested (tdd).** `tests/repo/test_toolbox_registry.py`: every Python file of `FILES` is in
exactly one layer; no upward import and no cycle in the repo's Toolbox; and, on planted folders,
an upward import is found (`records` importing `page`), one inside a function too, and a cycle
of three same-layer modules is found with no upward import (`run -> study -> workflows -> run`).
Red first: the repo showed research 02's eight upward imports and one cycle group
(`notebooks -> workflows -> steps_effects -> study -> notebooks`). `tests/toolbox/test_text.py`:
`number_text`'s format, the colour table's rules (moved from `test_page.py`), and that `page`'s
names are the same objects. `tests/toolbox/test_paths.py`: the Toolbox's folder holds its own
files, each fixed name is the one existing Studies hold, `toolbox_version` reads `version.txt`,
`next_version_name` (moved from `test_study.py`), and no other Toolbox file reads `__file__` or
writes a fixed name as a code string (docstrings and sentences left out). `test_artifacts.py`
takes `artifact_of`'s test from `test_run_plan.py`.

**The layers.** Research 02's role table, with the 0.2 files at R3's layers, and one change:
`guide` is L1, not L0, as it now finds its page through `paths` (L1). After the fixes no import
points up and there is no cycle, with no list of known breaks.

**The moves, and where they went past the ticket's words.**
- `text.py` takes `number_text`, `MINUS`, `tokens_css` and, because `tokens_css` writes it, the
  `COLOURS` table; `page` re-exports all four (`page.COLOURS` is the same object). `artifacts`,
  `effects_models` and `suite_tests` import from `text`; pages keep `page.number_text`.
- `artifact_of` and `CHECK_METHOD` are in `artifacts`; `run_plan`, `report`, `period_search`,
  `steps_explore` and `steps_periods` import them from there (no re-export from `run_plan`).
- **The cycle.** D04 Q2 says `paths.py` closes it; research 02 found it doesn't alone: with the
  steps' three `from . import study` gone, `run` <-> `study` remains, since `run` read
  `study.step_fingerprints_of` and `study.write_overview` and `study` imports `Run`. So
  `step_fingerprints_of`, `runs_of`, `RunFolder`, `RUN_FOLDER_PATTERN` and `write_overview` with
  its helpers moved from `study.py` into `run.py` (both in Files); `study` imports them, and
  `run` imports nothing of `study`. `dashboard` reads `run.RUN_FOLDER_PATTERN`.
- **`paths.py`** holds the Toolbox folder, `version.txt`, `guide.html`, `dashboard.html`,
  `cleaning_template.py`, the Study's `raw`, `cleaning`, `overview.html` and run prefix, and
  `run.json`, `lineage.json`, `packet`; `toolbox_version` (moved from `report.py`, so
  `version.txt` has one reader: the runner's fingerprints, prepare's typed-columns name and the
  Report all call it) and `next_version_name`. The four ways the folder was found (`study`,
  `dashboard`, `guide`, `report`) are gone, and so are the literals in `clean_dataset`,
  `report_prepare`, `run_plan`, `steps_explore`, `steps_periods` and the three `PACKET_FOLDER`s.
  `report.html` (`run.REPORT_FILE`), `run-record.json` and `history` are each written in their
  one owning module and stay there.
- **Outside Files, needed by the moves:** `tests/repo/test_copilot_files.py` read the Study's
  names from `study`, now from `paths` (a test of moved names). `report_periods.py` (ticket 49's
  this stage) imports `LINEAGE_FILE` from `lineage`; `lineage` imports it from `paths`, so that
  import still works unchanged. Its next ticket may import it from `paths`.
- **Stubs:** fourteen docstring-only modules and `rules.json` as `{}`; no docstring names a
  ticket; the registry's comment beside each row names its writers.

**For ticket 02 (shared this stage).** The colour test D04 Q1 describes reads "anywhere but
`page.COLOURS`": the table's text is now in `text.py`, re-exported as `page.COLOURS`, so the
test must allow the `COLOURS` table in `text.py`. `standards.md`'s "Colours" lines say "the
module's colour table".

**Rows for the one-function table** (02 renames `page.number_text`, `study.next_version_name`
and `run_plan.artifact_of`): "A run's step fingerprints" is now `run.step_fingerprints_of`; new,
"The Toolbox's version, read from `version.txt`": `paths.toolbox_version`; new, "Each run's
folder in a Study": `run.runs_of`.

**Code review** (fixed point d7d54c5, `review-standards` and `review-spec` on sonnet).
- Standards, fixed: `MINUS` is written as its escape (U+2212) again, not the character,
  which looks like a hyphen; `import_cycles` groups a cycle's modules by a plain reachable set
  (`_reachable_from`) rather than two shortest-way searches per pair.
- Standards, answered: `page` re-exporting `text`'s names is D04 Q2's decision; which route
  callers take is the one-way tickets' (05 to 08). `run.py` holding the overview is the cost of
  closing the cycle in Files' modules; a new module would need a registry row this ticket
  didn't plan, and the docstring says why they are there. The stubs are the ticket's ask.
- Spec, answered: the overview's move to `run.py` is recorded above as a deviation from D04
  Q2's wording. `example.py:121` still writes `Path(folder) / "raw"`; `example.py` is not in
  Files and `raw` isn't one of the ticket's fixed file names, so it is left for the next
  ticket that changes `example.py`.

**Beginner reader:** not run, as the ticket says: no public name, refusal, Report sentence or
notebook text changed; only internal modules' docstrings, which describe the moves.

## Answer

Every Toolbox file sits in one layer of `tools/toolbox_registry.py`'s `LAYERS`, and a test holds
that no import points up and none runs round in a cycle, with no list of known breaks. `text.py`
holds the number and colour writing, `paths.py` every fixed file and folder name and the one
reader of `version.txt`, and the 0.2 files have their registry rows, as docstring-only stubs.
Details in Comments.
