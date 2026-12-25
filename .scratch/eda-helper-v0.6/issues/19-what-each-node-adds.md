# 19: The Report shows what each Node adds in turn

Type: task
Status: open
Blocked by: 17

## What to build

[D16](../decisions.md#d16---models-read-every-nodes-raw-columns). The user pictures each Node's result feeding the next.

- For each Target that reads several Nodes, fit the chosen model's kind and settings on the first Node's columns, then
  the first two, and so on, and show each one's Validation score and gain over the step before, with paired intervals.
- The order is the graph's, else time's. The Report says that a Node's gain depends on its place in the order, and
  that this is prediction, not cause.
- It chooses nothing. The full model is the one already fitted. The added fits are one fewer than the Nodes, counted
  in the Run plan.

## Files

`steps_explore_models.py` or a new step module, `report_explore_models.py`, `charts_models.py`, tests, a guide entry,
`CHANGES.md`.

## Done when

- Tests: the last step equals the published score; a Node of noise isn't shown to add anything.
- The beginner reader can say what the figure does and doesn't claim.

## Comments

- 2026-12-25, maintainer. 31 is being built beside this one and owns `run_plan.py`'s Search plan (how the budget is
  read and shown). Here, add only the line that counts the added fits. Put the step in a module of its own, since 18
  will change the Report's explore pages.
