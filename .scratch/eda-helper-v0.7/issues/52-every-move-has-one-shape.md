# 52 · Every move has one shape

Type: task
Status: open
Blocked by: 40

**The refactor's second half** ([D47](../decisions.md#d47---rebuilt-in-the-toolboxs-own-style-with-the-refactor-first)). 40 gives the branch and the one place where a fit begins. The design is in [40's Comments](40-one-search-any-rows-can-run.md#comments), seams 2 to 4.

## What to build

- **One interface for every move:** what it offers a branch and why, its cheap score, the fit it asks for, the branch it leaves, and its Replay step.
- Today's stages go behind it, one a commit: missing values, rote features, interactions, Predictor lists, class balance and straightening. `search.run_search` takes 24 arguments, 12 of them functions or groups of them, one or more for each stage. It is left with the branch, the moves and the record.
- **The search knows no move by name,** and no step of explore.
- **One record** of offers, fits, choices and reasons, in order. `setup["search"]`, the path, the stages' table and the Run log are read from it.
- Halving, the runner-up check, kNN's own lists and the Family's list aren't moves. They stay as steps of the search.
- What 41's search needs has a place and isn't built: a second start from the parent's model, growing and then pruning, and a fit on the same rows and columns made once.
- Take out what this makes needless, and give the lines before and after.

## Files

`search.py`, `search_comparisons.py`, `steps_explore_search*.py`, `steps_explore_interactions.py`, `steps_explore_features.py`, `steps_explore_run_log_search.py`, a new module for moves, `tools/toolbox_registry.py`, tests.

## Done when

- **Nothing a user sees has changed:** the byte check passes on all seven Workflows against the commit before.
- A test adds a made-up move without touching the search, and the search offers, fits, logs and replays it.
- A resumed run finds every fit that a run before it saved.
- The scaling tests of the search pass. Fits and memory are no more than before.

## Comments

- 2026-12-30, by [D60](../decisions.md#d60---at-least-as-good-as-codexs-on-the-same-data): anything hard-coded in Codex's code that is noticed on the way goes in [the running document](../reports/codex-hard-coded-things.md), with its file and line and what it changes.
