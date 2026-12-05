# The Search plan, the budget and the Run summary

Type: task
Status: open
Blocked by: 04, 17, 23, 30, 34, G3

Blocked by 30 for `run_plan.py` and 34 for `run_summary.py`.

## What to build

D25 Q5 (the user's "warn, don't block"), D23 Q21 and D01 Q29: the budget guides the search and
never stops or skips work.

- **The budget** (Q5): `suite.budget` in G3's form becomes operations through 0.2's seconds per
  operation (v02b-18), split over the stages by their stated costs (04); with none, "default"
  spends about what a cap of 12 variants per model per Target would have; "overnight" is 8
  hours. The split is a function in `search.py`.
- **A first run** with no seconds per operation reads the budget as fits (60 for "default",
  600 for "overnight"), and the Search plan says so.
- **The Search plan** in the Run plan, before anything runs: each stage's options and fits and
  its estimated minutes; the number of variants and the extra time (D23 Q21). The Run plan's
  estimate also fills 0.3's sizes: interaction pairs, learning-curve fits, permutation
  importance, the Bayesian network's Nodes.
- **Past the budget** (Q5): a warning in the run's output and the Report, and the search goes
  on to the end; time already spent counts on resume (Q6).
- **The Run summary** (D01 Q29): each search stage and rung a piece, and what the search cost
  beside what it bought.

## Files

- `eda_helper/run_plan.py`, `eda_helper/run_summary.py`, `eda_helper/search.py` (the budget's
  split), `eda_helper/report.py` (the Run summary's section)
- `tests/toolbox/test_run_plan.py`, `test_run_summary.py`, `test_search.py`, `test_report.py`
- `docs/guide/search-budget.md` (new)

## Implements

D25 Q5, Q6; D23 Q21; D01 Q29; G3.

## Done when

- A planted budget splits by stated cost; a first run's Search plan reads fits and says so.
- A planted slow stage warns past the budget and the search finishes.
- The Run summary holds a piece per stage and rung, and still names no computer.
- The Search plan, warning and guide entry: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **The user's gap answers** (2026-12-05, the map's "Gaps" section) overrule this ticket's text where they differ: `suite.budget` in minutes only, spent as an allowance of operations by stated cost, with relative costs shown and no clock estimates (G3); no "overnight" word or `suite.search` value for it, so its additions join the search as the allowance covers them (G4); no new glossary word for D34's costs (G6); the default budget keeps explore within 30 minutes (G15).
