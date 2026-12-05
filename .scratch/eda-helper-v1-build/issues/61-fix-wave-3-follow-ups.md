# Fix wave 3's follow-ups

Type: task
Status: open
Blocked by: 56, 59

## What to build

- **The README walk** (`docs/main-readme.md`, `tests/toolbox/test_readme.py`): ticket 56's Q3
  (`accept_all` leaves a Proposal that fails its own check open, the Split among them) and
  ticket 59's Q8 (explore's models step waits for its Decisions) change what the walk prints.
  Rewrite README steps 11 and 19 to 21, its explore self-check line and `MODELS_LEFT_OPEN` to
  match, as tickets 56, 57 and 59 describe in their Comments and Answers.
- **The histogram's guide link** (ticket 60's hand-on): `report_prepare.py` links the
  `freedman-diaconis-bins` entry from prepare's histograms; the change and its test are in
  ticket 60's Comments.
- **"Consistent with the earlier estimate"** (the user, 2026-12-05, Q2 of the fix wave's
  decisions): effects' Confirmation verdict says "consistent with the earlier estimate" in place
  of "held up", and a check of the graph says "no measurable change" in place of "same result";
  the total-effect-model guide entry defines it (the 95% interval of the Confirmation estimate
  less the earlier one holds 0).
- **"Clearly away from 0"** (Q3): defined as "its 95% interval leaves out 0" and worded that
  way everywhere it appears (`docs/guide/total-effect-model.md`, `docs/guide/point-biserial.md`,
  and any Report sentence).

## Files

- `docs/main-readme.md`, `tests/toolbox/test_readme.py`
- `eda_helper/report_prepare.py`, `eda_helper/report_effects.py`, `eda_helper/steps_effects.py`,
  `eda_helper/effects_models.py`, `eda_helper/graph.py` (wording only), and their tests
- `docs/guide/total-effect-model.md`, `docs/guide/point-biserial.md`, `eda_helper/guide.html`
  (regenerated)

## Implements

The user's whiteboard review (0.2 ticket 19) and the fix wave's four decisions (2026-12-05,
whiteboard).

## Done when

- The README walk passes in order on the example, with the wave's other changes in.
- `.venv/Scripts/python -m pytest -n 2` passes.
- The `code-review` skill has run with this ticket as its spec, its findings fixed or answered.
- The beginner reader has read what changed, its report linked here.

## Comments
