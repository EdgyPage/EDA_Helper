# 18: Summaries compete with the last value

Type: task
Status: open
Blocked by: 15, 17

## What to build

[D16](../decisions.md#d16---models-read-every-nodes-raw-columns). For a dataset with several rows a Unit: mean, lowest,
highest, count and time since the last.

**Measure before building.** 06 compared all or none: summaries gained 2.5 to 8.4 points where the Target followed
them and cost 3.3 where it followed the last value. On fresh synthetic Studies of those kinds, 20 or more of each,
compare the last value alone, summaries alone, and the two lists competing on Validation. Write the decision rule
here before the run.

- **If competing helps, or does no harm where the last value matters,** offer summaries as a second list beside it,
  chosen for each model Family by today's paired rule.
- **If not,** build nothing, record the numbers and tell the user.

## Files

16's module, `steps_explore_search_lists.py`, `steps_explore_search_families.py`, `report_explore_pruning.py`, tests,
the guide, `CHANGES.md`.

## Done when

- The measurement and its rule are here, with intervals.
- If built: tests that no summary reads past the cutoff, that a dataset with one row a key offers none, and the cost in
  fits and seconds.

## Comments

- 2026-12-25, maintainer. Measure on 43's generator once it is there: 06's bell-curve columns hid ratios and skewed shapes (D28).
