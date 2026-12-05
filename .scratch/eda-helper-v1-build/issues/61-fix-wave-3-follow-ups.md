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
- **README step 11** (ticket 56's Answer): after `accept_all` the walk prints `Skipped, since
  each carries a warning or a refusal, and left open for your Decision: 1 Proposal.` and the
  Split's line; the README adds `run.decide("split", "accept", reason="...")` before the next
  `go`, saying why in plain words.
- **A Target's `units` in effects** (ticket 56's hand-on): the effects Report writes a Target's
  `units` where it gives an estimate in the Target's units, as explore now does. (Periods are
  left as they are: the user keeps Periods work to the minimum.)
- **`copilot/05-reading-a-report.md`** (ticket 56's hand-on): it words "primary" the old way;
  match the glossary (only declared hypotheses, and the Confirmation part's checks of them).
  A Copilot evaluation round is due before any export.
- **README steps 19 to 21 after Q8** (ticket 59's Comments): step 19 now stops three times,
  step 21 and the explore self-check change, and `MODELS_LEFT_OPEN` in `test_readme.py` no
  longer holds; the exact changes are in ticket 59.
- **`test_report_explore`'s "Open: waiting for its Decision"** (ticket 59's hand-on): after Q8
  the model Proposals are answered at the step 6 stop; update the test (and the Report's
  wording if it still promises open model Proposals).
- **"cluster" for a Segment in `segments.py`** (ticket 59's note): say Segment, as the glossary
  does; "cluster" stays only in its statistical sense.
- **`steps_explore.py`'s unused `WEEK_ROWS` switch** (ticket 59): remove it.

## Files

- `docs/main-readme.md`, `tests/toolbox/test_readme.py`
- `eda_helper/report_prepare.py`, `eda_helper/report_explore.py`, `eda_helper/segments.py`,
  `eda_helper/steps_explore.py`, `eda_helper/report_effects.py`, `eda_helper/steps_effects.py`,
  `eda_helper/effects_models.py`, `eda_helper/graph.py` (wording only), and their tests
- `copilot/05-reading-a-report.md`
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
