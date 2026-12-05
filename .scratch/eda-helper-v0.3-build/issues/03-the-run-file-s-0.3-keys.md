# The Run file's 0.3 keys

Type: task
Status: open
Blocked by: v02b-47, G2, G3, G4, G13, G14, G18, G19

## What to build

Every key 0.3 adds to the Run file, with its shape and check, written once so the tickets that
use them read the Run file and never change it (reading R6).

- **The keys**, each in `run_file.py`'s fixed order, in `rules.json`'s field lists, in
  `starting_run_file` with its default, and with a field in the Dashboard's panel:
  - `suite.search`: "off", "default" (the default) or "overnight" (D23 Q21, D25 Q1, G4);
  - `suite.pin`: models, each with the stage choices G3 settles; an unknown model or choice is
    refused, naming what is allowed (D23 Q21, D25 Q1);
  - `suite.budget`: G3's form, null for the default (D25 Q5);
  - `suite.fit_weights`: null or "stratum" (D23 Q22);
  - `suite.interactions`: 10, from 0 (off) to 50, past 25 a memory warning (D26 Q4);
  - `suite.coverage`: 0.9, any number from 0.8 to 0.99 running, outside it a warning (D33
    Q17);
  - what runs only when named, in G2's form (`suite.add` names and the feature requests);
  - `objective.costs`: per Target, D34 Q19's matrix in business units, actual class by decided
    class, correct decisions 0 by default and a gain negative, with `units` and a cost column
    as G14 settles; a missing cell is 0 with a warning; a wrong type stops the check;
  - `effects.what_if`: a list of `{"node": ..., "value": ...}` (D21 Q7);
  - `combinations`: the operations "slope by level", "deviation from group" and "combined"
    (D26 Q6), with the warning G19 gives a prepare Run file;
  - `graphs`: the model curve's request form (G18).
- **An out row named** in `suite.only` or `suite.add`: a warning with its reason, read from the
  row's tier in `rules.json`, never a refusal (D21 Q8, reading R8).
- **Which step reads which key** (`workflows.py`): the `suite` keys above and
  `objective.costs` by explore's models step and after; `effects.what_if` by effects' Node
  effects step; a change reruns from the first step that reads it (D25 Q6).
- **The steps G13 adds**, named in `workflows.py`, each a stub in `steps_explore.py` and
  `steps_describe.py` that 34 and 33 fill without renaming; the notebooks' step lists follow.
- A 0.2 Run file still reads, every new key at its default.

## Files

- `eda_helper/run_file.py`, `eda_helper/rules.json` (its Run file section),
  `eda_helper/workflows.py`, `eda_helper/notebooks.py`
- `eda_helper/steps_explore.py`, `eda_helper/steps_describe.py` (the new steps' stubs only)
- `eda_helper/dashboard.py`, `eda_helper/dashboard.html` (regenerated)
- `tests/toolbox/test_run_file.py`, `test_workflows.py`, `test_workflow_notebooks.py`,
  `test_dashboard.py`, `test_steps_explore.py`, `test_steps_describe.py`

## Implements

D23 Q21, Q22; D25 Q1, Q5, Q6; D26 Q4, Q6; D33 Q17; D34 Q19; D21 Q7, Q8; D31 and D46 Q2 with
G13; G2, G3, G4, G14, G18, G19.

## Done when

- Each key's check refuses an unknown name or a wrong type and warns where reading R8 says,
  each message naming what is allowed.
- A 0.2 Run file reads, every new key at its default.
- The Dashboard edits every new key, its committed page is what `dashboard.py` builds, and the
  parity tests pass.
- The new steps start and stop as stubs; their notebooks are written from their Workflows'
  definitions.
- The refusals, warnings and the Dashboard's new fields are what a user sees: the beginner
  reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **The user's gap answers** (2026-12-05, the map's "Gaps" section) overrule this ticket's text where they differ: `suite.budget` in minutes only, spent as an allowance of operations by stated cost, with relative costs shown and no clock estimates (G3); no "overnight" word or `suite.search` value for it, so its additions join the search as the allowance covers them (G4); no new glossary word for D34's costs (G6); the default budget keeps explore within 30 minutes (G15).
