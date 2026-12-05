# Charts and models fixes (fix wave 3)

Type: task
Status: open
Blocked by: -

## What to build

From 0.2 ticket 19's Answer (`.scratch/eda-helper-v0.2/issues/19-the-v1-whiteboard-review.md`), which the user decided on 2026-12-05:

- Q8: explore's models step stops for its Decisions (the model Proposals) before Segments and
  the Confirmation part, as other steps with Proposals do, so answering one later never opens
  the Confirmation part a second time.
- Q9: weekly charts plot each week's mean on an I-MR chart, not an X-bar chart whose
  within-week limits are too narrow at hundreds of rows a week. The guide entries say so.
- Q14: no Gamma or log-OLS Proposal when the transform's lambda interval lies within 0.9 to
  1.1.
- Q28 (glossary): a chart caption in `charts_findings.py` says "cluster" for a Segment; say
  Segment ("cluster" is kept only in the statistical sense).

## Files

- `eda_helper/workflows.py`, `suite_control_charts.py`, `charts_findings.py`,
  `steps_periods.py` (charts only), `suite_models.py`, `report_periods.py` if needed
- their guide entries in `docs/guide/` and their tests in `tests/toolbox/`
- If Q8 needs a change in `steps_explore.py` (ticket 56 owns it, for units), keep it to the
  step's Decision handling and say so in the commit.

`eda_helper/guide.html` is generated: whichever ticket changes a guide entry rebuilds it just
before committing and commits it, so the last commit holds every entry.

## Implements

The user's whiteboard review (0.2 ticket 19), and everything `CLAUDE.md` and the v1 map's Notes
hold.

## Done when

- Each decision above holds, with a test written first (the `tdd` skill) wherever behaviour
  changes.
- `.venv/Scripts/python -m pytest -n 2` passes.
- The `code-review` skill has run with this ticket as its spec, and its findings are fixed or
  answered here.
- Anything a user sees that changed has had the beginner reader, its report linked here.

## Comments
