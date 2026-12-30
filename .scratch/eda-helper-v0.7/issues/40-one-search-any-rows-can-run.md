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
- **One shape for every move is [52](52-every-move-has-one-shape.md)'s,** the second half of this refactor. A ratio, flag, break, curve or split each says what nominates it, its cheap score, how it is fitted, how it changes the branch, and how Replay makes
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
- A test runs the search on half of the rows as a branch, and gets what a Study of those rows alone gets.
- The scaling tests pass, and fits and memory are no more than before.

## Comments

- 2026-12-30, maintainer, **a design to start from,** read from dev at `c5ef8efd`. 41's answer can change it: check it against 41's steps before the tests phase, and write what changed here.

  **What is there already.**
  - *A branch's rows.* `suite_models.ModelRows.part` is -1 for a row no model reads, and every fit, score and interval honours it. `fitting_rows_of` makes such rows for a part of Training. A branch needs the same for Training, Validation and
    Confirmation at once, with its samples drawn again from its own rows. The arrays are shared, so a branch costs one small array.
  - *Where a fit begins.* `suite_models.fit_with_warnings` begins nearly every fit. Called from nine places, the search's own fits by `fitted_on_list`, and some outside the search (the Bayesian network, a question in `understanding.py`). The baseline and time-to-event fits have paths of their own: bring them in or
    say why not.
  - *What a search reads.* `steps_explore_search_fits._SearchRows` holds one Target's rows, lists and choices, and about 15 fields of what the search has found and fitted so far. The first is what a branch is given, and the second is the search's own record. Part them.
  - *The stages.* `search.run_search` takes 24 arguments, 12 of them functions or groups of them, one for each kind of thing it may try. That is the shape to end: a new move adds an argument, a stage and a comparison today.

  **The seams.**
  1. `Branch`: the rule that says which rows, in readable columns ("all rows" for the first), its `ModelRows`, the columns it may read, the kinds of model it may use, and the model it starts from. Frozen. It knows nothing of the search.
  2. `Move`: one deep interface. What it offers a branch and why, its cheap score, the fit it asks for, the branch it leaves, and its Replay step. Missing values, rote features, interactions, lists, class balance and straightening are the first six behind it.
  3. `search_branch(branch, moves, record)`: gives back the branch with its model. It never names a move, and knows of no explore step.
  4. The record: offers, fits, choices and reasons, in order. `setup["search"]`, the path, the stages' table and the Run log are read from it, as they are now, byte for byte.

  **Watch for.**
  - *The order of draws.* Any change to it changes fits, and the byte check fails. Move one stage at a time, and run the check on explore after each.
  - *Checkpoints* are named by fingerprints of what a stage reads. A resumed run must still find them, and a branch's rule joins the fingerprint.
  - *Features made before the search* (`_rote_features_of`, the interactions' screen, the Predictor lists) are learned on all of Training. A branch must learn its own, on its own rows. That is what "a Study of those rows alone gets" tests.
  - *Halving, the runner-up check, kNN's own lists and the Family's list* aren't moves. They choose settings and lists among fits. Leave them as steps of the search.

  **In commits:** the branch and its rows; one place where a fit begins; the record parted from what is read; then the moves, one a commit; then what is left over is taken out.

- 2026-12-30, maintainer, **after 41, and before the tests phase.** 41's search is a tree of branches, so the design above holds. Two changes:
  - *In two tickets.* This one builds the branch, its rows and columns, and one place where a fit begins. [52](52-every-move-has-one-shape.md) builds seams 2 to 4: the moves and the record. Nothing here changes how a stage is called.
  - *The branch says which kinds of model and which columns it may use, and today that is all of them.* The three searches are 15's and 14's to run. Here a test runs a branch limited to one kind of model and to some columns, and gets what a run limited so by the Run file gets.
  - Of "What to build", then: the first two paragraphs as far as the branch, "one function runs the search for one branch", and "one place where a fit begins".

- 2026-12-30, by [D60](../decisions.md#d60---at-least-as-good-as-codexs-on-the-same-data): anything hard-coded in Codex's code that is noticed on the way goes in [the running document](../reports/codex-hard-coded-things.md), with its file and line and what it changes.
