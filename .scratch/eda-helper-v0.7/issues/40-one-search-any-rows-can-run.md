# 40: One search that any rows can run

Type: task
Status: open
Blocked by: 39, 41

**The refactor, before any new behaviour** ([D47](../decisions.md#d47---rebuilt-in-the-toolboxs-own-style-with-the-refactor-first)).

## What to build

**The branch says which kinds of model it may use** ([D52](../decisions.md#d52---three-searches-by-which-models-each-may-use)): readable, black-box or both. The search is run once for each, by the same function. A fit two of them ask for is made once, and keeps its number.

**The branch says which columns it may read.** 42 fills this from the Causal graph. Every move, every kind of model and every Segment rule asks the branch, and none looks for columns itself.

Today explore's guided search is written for one set of rows: all of Training. It lives in `search.py` and more than 20 `steps_explore_search*` and
`steps_explore_model*` modules, and what a stage reads is worked out in several of them. 07 to 14 would each add to all of them. So first:

- **One function runs the search for one branch.** It takes a branch, meaning its rows, the columns it may read and the model it starts from. It returns the branch with its model and its record. The
  first branch is all rows, and in this ticket the only one.
- **One shape for every move.** A ratio, flag, break, curve or split each says what nominates it, its cheap score, how it is fitted, how it changes the branch, and how Replay makes
  it again. The search knows the shape and none of the moves by name. Moving 0.6's interactions, bins, splines and straightening behind it shows whether the shape is right.
- **One place where a fit begins,** for 05's number and 30's record.
- What the finished search needs and 41 showed: growing and pruning as two passes, rounds, one budget for false finds, and the same Segment reached two ways kept once. Leave the place for each, and build none of it here.
- Take out what this makes needless. Report the lines before and after.

**Codex's code is read for ideas and written again here.** Worth reading: `loop/proposals.py` and `funnel.py` (what is nominated, and what is reused), `tools/model_paths/routing.py` and `equations.py`, `freight_graph.py`
(one recursion used both to predict and to explain). Its search stops where a parent loses. Don't carry that over.

## Files

`search.py`, `search_comparisons.py`, `steps_explore_search*.py`, `steps_explore_models.py`, `steps_explore_model_rows.py`, `steps_explore_features.py`, `steps_explore_interactions.py`, a new module for a branch and its moves,
`tools/toolbox_registry.py`, tests.

## Done when

- **Nothing a user sees has changed:** the byte check passes on all seven Workflows against the commit before.
- A test adds a made-up move without touching the search, and the search offers, fits, logs and replays it.
- A test runs the search on half of the rows as a branch, and gets what a Study of those rows alone gets.
- The scaling tests pass, and fits and memory are no more than before.

## Comments
