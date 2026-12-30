# 42: The Causal graph says which columns a Target may use

Type: task
Status: open
Blocked by: 40, 52

[D48](../decisions.md#d48---guided-search-is-the-graph-search-and-the-causal-graph-is-its-input).

## What to build

**In the one search:** the columns a branch may read. The user's rule: a column measured at a Node can predict that Node's own Targets, and the Targets of Nodes downstream of it. Nothing else.

- With a Causal graph named in the Run file, each Target's Predictors are those of its own Node and of the Nodes upstream of it. A column of a downstream Node, or of a Node to the side, is left out and named with why.
- **All the way upstream** ([D51](../decisions.md#d51---round-2-how-far-upstream-which-models-are-readable-and-what-serves)): with dispatch, transit and delivery, delivery may read dispatch's columns too.
- **A column the graph's file doesn't list.** A Node lists the columns that measure it one by one, so one can be missed, as when it was added after the graph was drawn. It takes the Node of its dataset where that dataset is attached to
  one Node alone. Where its dataset measures several Nodes, it is used if it is in the Target's own dataset, with a warning that names it. Where its dataset is on no Node, it is left out and named.
- **A made column** goes where the columns it was made from may go: a ratio needs both, and a "weekend" follows its date.
- The same list holds everywhere: the plain model, ratios across Nodes, flags, breaks, curves, Segment rules, and every kind of model. A ratio needs both its columns allowed.
- 0.6's rule on time stays beside it: a value is read only where it was known before the outcome. The graph says which columns, and the time says which rows.
- With no graph, everything is as it is today.
- The Report shows which Nodes a Target's model reads, and which of them helped.

**Today** (read at `bd418ef8`): `leakage.child_of_target_findings` refuses a column only where the Target's Node points straight into the column's Node. A Node two steps downstream, or one to the side, isn't refused.
`links.py` reads other datasets by key and time, and uses the graph for a dataset's end time and for the order in which Nodes are added.

**Codex's part:** `freight_graph.py` holds to this rule for one graph, written in the code. Its notes say that it doesn't accept arbitrary graphs. The rule is taken, and the code is new. Its forecasts of a step that hasn't happened yet
are 34's.

## Files

`leakage.py`, `graph.py`, `run_plan.py`, `links.py`, 40's module for a branch, the Report's explore pages, `rules.json`, tests, the guide, `CONTEXT.md`, `CHANGES.md`.

## Done when

- Tests: own Node, parent, grandparent, child, grandchild, a Node to the side, a common cause, a column on two Nodes, each kind of unlisted column above, a made column, two graphs that disagree, and no graph.
- Planted: a downstream column that gives the answer away is never offered to any move, and an upstream one that matters is found.
- With no graph the byte check passes.
- The beginner reader has read the new sentences.

## Comments

- 2026-12-30, maintainer, before the tests phase, **what 40 and 52 left ready.** `branch.Branch.columns` is the limit, and what reads columns already asks it (`may_read`, `readable_of`): fills, rote features, interactions, Predictor lists, dates, groups, lags, summaries and combinations. So this ticket decides the names, in one place, and hands them over when the models step makes its Branch.
  - A column made from others is read where all its sources may be: check that each maker of a column says what it was made from.
  - The pruning step, the test grid and the Run plan come before the search and read the Target's Predictors too. They must have the same names, or a page will show a column that the search never had.
  - `leakage.child_of_target_findings` stays the refusal where a person names such a column by hand. Where nothing was named, the column is left out and listed.
