# The Run file's 0.2 sections and the `describe` Workflow's steps

Type: task
Status: open
Blocked by: 03, 04, 07, D49, G5, G6, G8

## What to build

Every key 0.2 adds to the Run file, with its shape and check, written once so the tickets that
use them read the Run file and never change it (Notes: who edits `run_file.py`).

- **The keys**, each in `run_file.py`'s fixed order, in `rules.json`'s field lists, in
  `starting_run_file` with its default, and with a field in the Dashboard's panel (the
  Dashboard's tests hold every key to a field):
  - `workflow`: "describe" joins the four (D46 Q1);
  - `suite.only`: a list of model names, or "best" (D10); an unknown name stops the check,
    naming the models; a model that fits no Target, or one `suite.add` also names, is a warning
    (reading R5);
  - `suite.settings`: an object of models, each an object of settings (D11 Q9); its shape only
    here, since the vetted list joins with the Model library's rows (ticket 32 adds those
    checks);
  - `suite.leaderboard`: the top of the leaderboard a Report shows, 10, from 5 to 50 (round 9's
    Q8, D10's Comments); outside that range a warning;
  - `columns.fills`: an object of columns, each "mean", "median", "mode" or "missing_level"
    (D28 Q14 and its Comments), in an Analysis Run file only;
  - `graphs`: a list of Graph requests (D15 Q12), each `kind`, `y`, `x`, `group`, `parts` and
    `table`; the Confirmation part in `parts` is refused; in the Workflows G8 names;
  - `compare_with`: a run's name or null (D44 Q18);
  - the data quality rules as G5 settles them (prepare only);
  - `objective.confidence`, 0.95, any number from 0.80 to 0.999 running and outside it a
    warning, and a hypothesis's optional `direction`, "two-sided" (the default), "greater" or
    "less" (D49 Q9, Q13);
  - any key G6 adds.
- **Which step reads which key** (`workflows.py`): `suite.only`, `suite.settings`,
  `suite.leaderboard` and `columns.fills` only for explore's models step and after (D10, D11
  Q9, D28 Q14); `graphs` and `compare_with` by no step's fingerprint, only the Report (D15
  Q13, D44); the Workflows list the sections their Reports read beside their steps' (D16 Q5);
  `objective.confidence` by every step that judges.
- **The `describe` Workflow's steps** (D46 Q1, Q2): its steps named in order in `workflows.py`
  (distributions, missingness, associations, collinearity, row groups, weekly charts, the
  Confirmation check, the Report), each a stub in `steps_describe.py` that tickets 31 and 34
  fill without renaming; a `describe` Run file needs no Target.

## Files

- `eda_helper/run_file.py`, `eda_helper/rules.json`, `eda_helper/workflows.py`,
  `eda_helper/steps_describe.py`, `eda_helper/notebooks.py` (the `describe` notebook's text)
- `eda_helper/dashboard.py`, `eda_helper/dashboard.html` (regenerated)
- `tests/toolbox/test_run_file.py`, `test_workflows.py`, `test_dashboard.py`,
  `test_workflow_notebooks.py`

## Implements

D10 (`suite.only`); D11 Q9 (`suite.settings`' form and fingerprint); round 9's Q8 and D10's
Comments (`suite.leaderboard`); D28 Q14 and Comments (`columns.fills`); D15 Q12, Q13 and D16's
Comments (`graphs`); D44 Q18 (`compare_with`); D30 Q17 with G5 (the rules); D49 Q9, Q13
(`objective.confidence`, `direction`); D46 Q1 (`describe`); D16 Q5 (the Report's sections).

## Done when

- Each key's check refuses an unknown name or a wrong type and warns where reading R5 says,
  each message naming what is allowed; a v1 Run file still reads, every new key at its default.
- The Dashboard edits every new key, its committed page is what `dashboard.py` builds, and the
  parity tests pass.
- A `describe` run starts, and its notebook is written from its Workflow's definition.
- The refusals, warnings and the Dashboard's new fields are what a user sees: the beginner
  reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments
