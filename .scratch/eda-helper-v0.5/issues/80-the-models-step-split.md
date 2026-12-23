# 80: The models step's module, split along its parts

Type: task
Status: open
Blocked by: 55, 56, 62, 79

## What to build

`eda_helper/steps_explore_models.py` holds more than 3,700 lines: the plain fits, the guided search's
rows and stages, kNN's lists and checks, the rounds and the record, importance and curves, the costs'
decision and the Report tables. Six tickets of this build changed it for unrelated reasons.

Split it along those parts into modules that each change for one reason and show little: the step
itself keeps the order of the work and reads like its docstring. Name each module for what it holds.
Delete what the build left unread, and make one of what it left twice (55 to 73's Comments name
some). **No result change**
([D07](../decisions.md#d07---a-speed-up-should-move-no-number)).

## Files

- `eda_helper/steps_explore_models.py` and the new modules, registered in
  `tools/toolbox_registry.py` with their layer and imports.
- The tests that import its private names, moved beside their module's tests.
- `docs/agents/standards.md`'s one-function table, and this ticket.

## Done when

- The byte check is the same, the searched run included. The Runtime profile's operation counts are
  the same.
- No module of the split holds more than about 1,000 lines, none imports the step, and none is a
  pass-through.
- The standard suite passes with no test's assertion changed.

## Comments

- 2026-12-23, maintainer, from 62. "The slots the Report shows" is worked out in the models step and
  in the leaderboard's writer. Give it one home in `segments.py`.
