# The search's path in the Report

Type: task
Status: open
Blocked by: 06, 36, 38

## What to build

D25 Q7 and D23 Q21: a Report section, "The search's path", so the person sees what was tried
and why the winner won.

- **One table per stage**: the options tried, each stand-in's Validation score with its
  interval, and the choice, with "(frozen)" after it.
- **The halving**: how many candidates entered each rung and how many went on.
- **The graph** of the best Validation score so far against the fits spent (06).
- **The winner's curse sentence**, with the count: "Choosing the best of 48 candidates on the
  Validation part flatters its score there; the Confirmation part's score, checked once, is the
  fair one."
- **Past the budget**: 36's warning, where the run went past it.

## Files

- `eda_helper/report_explore.py`, `eda_helper/steps_explore.py` (the path's Artifacts)
- `tests/toolbox/test_report_explore.py`, `tests/toolbox/test_steps_explore.py`

## Implements

D25 Q7; D23 Q21.

## Done when

- On the example at "default", the section shows each stage, the rungs and the graph, and the
  Report passes `report_checks` under 5 MB.
- The count in the sentence equals the candidates tried.
- `--full` (Report size). The section's sentences: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **The user's gap answers** (2026-12-05, the map's "Gaps" section) overrule this ticket's text where they differ: `suite.budget` in minutes only, spent as an allowance of operations by stated cost, with relative costs shown and no clock estimates (G3); no "overnight" word or `suite.search` value for it, so its additions join the search as the allowance covers them (G4); no new glossary word for D34's costs (G6); the default budget keeps explore within 30 minutes (G15).
