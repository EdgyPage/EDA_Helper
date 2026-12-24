# 29: Where the data and the graph disagree, effects asks

Type: task
Status: open
Blocked by: 28

## What to build

[D03](../decisions.md#d03---the-graph-is-a-guideline-and-timestamps-are-true) and
[D18](../decisions.md#d18---effects-tests-every-pair-the-timing-allows-and-leads-with-the-users-graph).

- Build 04's table "When the data contradicts the graph". The graph's estimate stays first. Beside it, the one that also
  holds the column in question, where the timing allows it, and one plain question.
- A modifier with no path to the Target, a relation with no arrow, and times that run against an arrow are each reported
  this way.
- Don't adjust for a column only because the data relates it: that can create bias. The Report says so.
- "Not contradicted" says what was looked for: straight-line links, and pairs where 28 tested them.
- Nothing edits the graph, or proposes an edit.

## Files

`steps_effects.py`, `graph_data.py`, `report_effects_checks.py`, `report_effects_read.py`, tests, the guide, `CHANGES.md`.

## Done when

- Tests: each row of the table on a planted case; a graph that fits its data asks nothing.
- The beginner reader can say which estimate to use while a question is open.

## Comments
