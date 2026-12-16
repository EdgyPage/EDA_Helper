# The oversized modules split

Type: task
Status: open
Blocked by: 08

## What to build

Split along existing section dividers, as `report_explore_*` already is, after 01 and 02 have
shrunk them. Measure each first; split only what is still past its siblings' size.

- `report_prepare.py` (1018): cards (about 481-650), distributions (650-797), the Types form,
  transforms and Split (797-975).
- `report_effects.py` (985): "Each Target" (603-975).
- `report_periods.py` (831): the Target searches and week-by-week sections (400-795).
- `report_explore_models.py` (966): leaderboards and the search path; learning curves and cost;
  settings (`_ChangedSetting` to `_name_linked_to_setting`) and interactions; winner warnings.

Register each new file in `tools/toolbox_registry.py` (FILES and LAYERS).

## Files

- the four modules and their new siblings; `tools/toolbox_registry.py`; their tests' imports

## Done when

- No Report module past the largest `report_explore_*` sibling without a reason in the Answer.
- Reports unchanged: the touched Workflows' walks pass.

## Answer

## Comments
