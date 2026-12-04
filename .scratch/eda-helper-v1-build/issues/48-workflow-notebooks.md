# The Workflow notebooks

Type: task
Status: open
Blocked by: 09, 37, 40, 41

Gap G1 (shipped `.ipynb` files or notebooks written by `new_run`) must be answered first; ticket
01 registered its file or files.

## What to build

One Workflow notebook per Workflow, whose code cells are exactly the public calls: the first cell
runs `apply_edit(path)` when there is a Dashboard edit and prints how far the run got; then
`go()`, `decide(...)` or `accept_all()`, and for prepare the route to `to_csv()` that gap G3
decides. Text cells are written to `docs/agents/instruction-rules.md`: steps with a goal, an
action and a transition, explicit if/then rules ("If `go()` stops at a Decision, …"), the
glossary's words defined where first used, and a final self-check. Code a user copies names only
public names imported from `eda_helper`.

## Files

- `eda_helper/notebooks.py` (G1: the code that writes each run's notebook)
- `eda_helper/study.py`: only the call in `new_run` that writes the run's notebook (see
  ticket 32's "Order with ticket 48")
- `tests/toolbox/test_workflow_notebooks.py`

## Implements

v1-16 Q101 (each Workflow notebook's cells are exactly these calls); v1-19 Q58 (the first cell
runs `apply_edit`); v1-14 Q97 (the first cell prints how far it got); the v1 map's "One Run file
per run, two ways to edit it"; the standards' instruction rules and type-hint rules for code a
user copies.

## Done when

- Tests hold: each notebook's code cells call only public names; each runs end to end on
  `example_study()`'s data with `accept_all` (prepare, then explore), in a fresh kernel-free run of
  its cells; the text cells keep the instruction rules' shape (a self-check closes each).
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The notebooks are what a user
  sees: the beginner reader reads them.
