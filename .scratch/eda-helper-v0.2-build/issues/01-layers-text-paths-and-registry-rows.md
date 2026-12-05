# Layers, `text`, `paths` and every 0.2 registry row

Type: task
Status: open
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
