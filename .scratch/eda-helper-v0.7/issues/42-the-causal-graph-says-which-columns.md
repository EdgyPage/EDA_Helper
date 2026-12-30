# 42: The Causal graph says which columns a Target may use

Type: task
Status: resolved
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
- 2026-12-30, tests phase: `tests/toolbox/test_graph_columns.py` tests the rule at one seam, `graph.usable_columns_of`, then the models step's search, the Run plan, the Data packet and the Report on a planted Study. It fails today on `graph.GraphColumn`, which isn't there.
  - *The seam.* `usable_columns_of(graphs, *, target, offered) -> UsableColumns`: `names` (in the order offered), `left_out` (why, by name) and `warnings`. `target` and each of `offered` is a `GraphColumn(name, dataset, made_from=())`, whose `made_from` holds the `GraphColumn`s it was made from. The Lineage's `raw_columns` give them in a run.
  - *Two tables of the Data packet:* `table:graph-columns-<target>` (at least `column`, `used` "yes" or "no", and `why`) and `table:graph-nodes-<target>` (at least `node`, `columns` and `helped`, "yes" or "not shown"), with a row for each Node the model reads.
  - *Choices this ticket doesn't state, for the reviewer:* where two graphs disagree, a column needs every graph that places the Target to allow it. A column on two Nodes needs both allowed, as a ratio needs both its columns. A made column follows its sources even where a Node lists it. A Target that no Node lists takes its dataset's one Node. A graph that places the Target nowhere limits nothing, and is warned of. A Target left with no Predictor is refused in the Run plan.
  - *A hand-named column:* explore's Objective always names its Predictors, so there a column is left out and listed, as "What to build" asks. `child_of_target_findings` stays the refusal of effects, whose tests are as they were.
  - *Tried on a throwaway stand-in outside the repo:* the rule's tests, the search's and the two of what later pages read passed. Those of the plan's words, the two tables and the Report failed, since it wrote none. With the names alone and no rule, the tests of the search, the plan, the packet and the Report fail, but for the three with no graph, which only guard.
  - *For the implement phase:* the new file has no time in `tests/file_seconds.json` yet, since it can't be measured until it passes. The byte check with no graph is the maintainer's.
- 2026-12-30, implement phase: the rule is `graph.usable_columns_of`. `run_plan.without_columns_the_graph_bars` applies it once to the Run file's Predictors, for the plan and the dataset step alike, so every later step gets the same names. The profile's `graph_columns` hands the search its `Branch.columns`, and the two tables, the log action `left_out_by_graph` and two Report parts say what was read.
  - *Choices the ticket leaves open.* A column added by a Cleaning script is placed by its own listing: its Lineage names every column the script was given, not those it read. A made Target that no Node lists is at the last of its columns' Nodes. "helped" is the chosen model's permutation importance, with no new fit. A hypothesis that names a left-out column is refused in the plan. A named Grouping or Period column, lag or date pair that the graph leaves out makes no feature, and the plan says so, but a Grouping column still makes its Segments.
  - *A combination of a left-out column* is dropped by the search, as 52 built it, and isn't named in the plan, which doesn't read `combinations`.
  - *The Bayesian network* is still skipped, with a warning, where its graph has a column the Target may not read, so a graph with Nodes after the Target has none. Its learning curve now asks the same branch.
  - *Outside Files:* the dataset, models, Node gains, Model card and run log steps, `steps_explore.py`, `run_log/actions.py` and `report_decided.py`, which save, read or list what the ticket adds; the guide's entry is `docs/guide/what-each-node-adds.md`, with `guide.html` rebuilt. `leakage.py`, `links.py`, `branch.py` and `rules.json` needed no change.
  - `tests/file_seconds.json` has the new test file's time.
- 2026-12-30, review fixes. *Fixed:*
  - A Grouping or Period column the graph leaves out now makes no Segment, no interval of its own and no planned section for that Target, and a left-out date makes no Segment by time. This replaces the implement phase's choice that a Grouping column still makes its Segments. The rows' order in time is still read. (`steps_explore_segments.py` and `steps_explore_model_intervals.py`, outside Files: they make the Segments that the rule names.)
  - The plan's warning of an unlisted column now also names one that wasn't offered but is read: prepare's Split date, a Grouping or Period column, a lag or a date pair.
  - A time-to-event Target has the table and the Report's list of the Nodes its model reads, with `helped` "not measured", since no importance is measured for cox. (`steps_explore_model_time_to_event.py`, outside Files: it makes that Target's tables.)
  - The names, the repeated Node search, the one-use helpers and `_graph_columns_of`, as the Standards review asked.
  - *Declined:*
    - Warning of row summaries: they come from another dataset, and an unlisted column of another dataset on several Nodes is left out, never used with a warning.
    - One walk with `_first_sources_of` or `names_behind`: those follow names within one dataset. `_graph_column_of` has to say which dataset each source is in, and `_first_columns_of` flattens what it built.
    - A Cleaning script's column by its sources: the Lineage lists every column the script was given, so following it would leave out nearly every such column. The guide says that it is placed by its own listing. The maintainer can choose otherwise.
    - Accepting a hypothesis that names a left-out column: no model would read it, so the claim couldn't be tested, and the plan says so before the run.
  - *Still owed:* the byte check with no graph is the maintainer's, and the beginner reader hasn't read the new sentences yet.
- 2026-12-30, wording phase. The beginner reader's report is [reports/42-beginner-reader.md](../reports/42-beginner-reader.md), word for word but for its local paths, written as `<user folder>` and `<scratchpad>`.
  - *Fixed:* stops 2 (but for a number), 3, 4, 8, 11, 12 and 13; of 1, why an unoffered column is read; of 5, "draws it"; of 7, whose choice an unlisted column's Node is, in the caption; of 9, the two sentences. `guide.html` is rebuilt.
  - *Left, small:* the reasons of 5 aren't grouped, since each is one text by column (`UsableColumns.left_out`). The guide's block of 9 stays under its heading, since a guide entry's headings are fixed. The two hops of 7 stay.
  - *For the user, since a fix changes a claim or adds one:* what to ask of prepare's Split date (1), why a Node to the side is left out (6), a size and interval for "shown to help" (2), and every item of "Sentences that claim more than they show".
  - *Outside Files, undone:* stop 10, in `run_file.py`, `run.py` and `copilot/02-writing-a-run-file.md`.

**Rows for the one-function table.**

| Task | Function (tickets) |
|---|---|
| Which columns a Target may use by its Causal graphs, with why not | `graph.usable_columns_of` (0.7's 42) |
| An explore Run file without the Predictors its Causal graphs bar | `run_plan.without_columns_the_graph_bars` (0.7's 42) |
| A column with those it was made from, each with its dataset | `run_plan._graph_column_of` (0.7's 42) |
| The branch of every row, with the columns its Target may read | `steps_explore._branch_of` (0.7's 42) |
| The Grouping and Period columns that may make a Target's Segments | `steps_explore._segment_columns_of` (0.7's 42) |
| The Nodes of a Causal graph a model reads, and which help it | `steps_explore_node_gains.graph_nodes_table_of` (0.7's 42) |

- 2026-12-30, maintainer, **the byte check, and merged.** With no graph named, 18 of 3,779 files differ, and each is the dictionary of the log's actions, which has the new action. A page had an empty line where the list of Nodes would stand, mended in the merge. The guide no longer says that a column "can't" be predicted from one downstream.
