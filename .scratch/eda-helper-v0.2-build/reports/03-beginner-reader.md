# Beginner reader: 0.2 build ticket 03

Run 2026-12-05 by the `beginner-reader` agent (opus) over `git diff 8c3b198 -- eda_helper
CONTEXT.md`: the three new public names' docstrings and refusals, the package docstring, the
progress line, the Source line's text and the new glossary entries. Advisory; what was changed
from it is in ticket 03's Comments.

## Stops

1. `run.py`, `Run.model`: `predictors` read as if it took a list of columns, not "full" or
   "pruned"; an argument `model` in a method `model`; nothing says where the model names
   come from.
2. `predictions.py`, `card`: λ, link function and hash known only by name.
3. `CONTEXT.md`, Operation: "step" already means a Workflow's step; "leading terms, constants
   dropped" is big-O language.
4. The three stubs' refusals say what is wrong but not what to do instead.
5. `__init__.py`: "opens one of its fitted models again": "again" suggests it was opened before.
6. `predictions.py`: "each class's chance" read better as "predicted probability".
7. `run.py`, progress line: a piece under 0.05 s prints "0 s".
8. `records.py`, Source line: "drawn by the step distributions" reads "distributions" as a
   plain word; the trailing id has no label; "left out" doesn't say why.
9. `CONTEXT.md`, Take-away Dashboard: "the one edit it saves": one edit or one file?
10. `CONTEXT.md`, Fill: the missing indicator as an extra Predictor took two reads; say plainly
    that tests and effects models drop rows with a missing value.
11. `CONTEXT.md`, Filled value: "a score's n": which score?
12. `CONTEXT.md`, describe: "groups of rows alike" names no method.
13. `CONTEXT.md`, Data quality rule: "a row missing a value the rule reads doesn't fail it",
    reread.

Sitting, the Workflow, Analysis and Target changes and "Analysis is any of the other four" read
cleanly.

## Claims that say more than the numbers show

- `Run.model`'s "fits the model again, exactly": the refit runs when the library versions
  differ, so it may not reproduce every coefficient.
- `card`'s "so it can be rebuilt by hand" holds only for models with a formula; fine while it
  stays in that clause.

## The costliest three

Operation's definition; `card`'s λ, link function and hash; `model`'s `predictors`.
