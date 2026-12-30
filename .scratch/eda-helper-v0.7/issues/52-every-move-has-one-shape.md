# 52 · Every move has one shape

Type: task
Status: resolved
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

- 2026-12-30, maintainer, before the tests phase, **how this is built and checked.** 40 is merged: `branch.Branch`, `steps_explore_search.search_branch` and `SearchedBranch`. The phases make no commits, so "one a commit" becomes one stage at a time: move it, then compare the models step's Artifacts, Lineage, Proposals, sizes and
  Run log rows with those at the base commit on 40's two small Studies, before the next. The maintainer runs the byte check on the finished commit. The order of draws and the names of Checkpoints must not move. If a stage can't go behind the interface without changing a result, leave it, and say here why the shape doesn't fit it: that is a finding, and not a failure.
- 2026-12-30, tests phase: `tests/toolbox/test_moves.py` (12 tests) tests one seam, the moves in `steps_explore_search.MOVES` behind `moves.Move`, through `search_branch`, the models step and Replay. It fails today on `eda_helper.moves`, which isn't there.
  - `moves.Move`: `name`, `words` (what it chooses, for the Run log), `plain` (the plain fit's option), `offer(start) -> Offer | None`, `leave(reads, option) -> Reads` and `replay(rows, columns, saved) -> ModelRows`. `Start` has at least `rows` and `columns`, and `Reads` at least `predictors`. `Offer` has `options`, `reason`, `rows`,
    `saved` (the fields it adds to `setup["search"]`, which `replay` is given back) and `scores` (the cheap score of an option, where it has one). A move that says nothing of its fits is tried by the two stand-ins.
  - `MOVES` is read when the search or Replay runs (`steps_explore_search.MOVES`, not a name imported from it), since the made-up move is added there and nowhere else.
  - `SearchedBranch.tried` is the one record. Its `entries` have `kind` ("offer", "fit" or "choice"), `step` (the move's name, or the search's own step, such as "knn_predictors" or "halving"), `model`, `option`, `score` and `reason`. `SearchedBranch.record` stays the saved `setup`.
  - `search.run_search` begins with `branch, moves, record`. What its own steps need (halving, the runner-up check, kNN's and the Families' lists, pins) isn't tested. Its callers in `test_search.py`, `explore_searches.py` and elsewhere are the implement phase's to update.
  - Tried on a throwaway stand-in over today's code: the ten tests of behaviour passed, and the two of the search's shape failed, as they should. `test_a_resumed_search_finds_what_a_run_before_the_moves_saved` holds what today's code saves, so it only guards. Its values are from `.venv`'s versions alone; the minimum and newest ones are CI's to check.
  - If a stage stays outside the interface, `test_every_move_of_the_search_has_the_one_shape` and `test_the_search_names_no_move` change with the finding.
- 2026-12-30, implement phase: built `eda_helper/moves.py` (`Move`, `Start`, `Reads`, `Offer`, `OfferedMove`, and the one `Record`) and `steps_explore_search_moves.py` (the six moves). `steps_explore_search.MOVES` lists them, and the search, the stages' table, the Run log and Replay read it. All six fit the shape. The 12 tests pass.
  - *`search.run_search`* takes six arguments, not 24: `branch`, `moves`, `record`, `steps` (`OwnSteps`: halving, the runner-up check, pins, kNN's and the Families' lists), `saved` (`SavedSearch`) and `budget_minutes`. It returns the candidates; the stages and the path's losses are read from the record.
  - *Checked against `e5be1f98`:* the models step's Artifacts, Lineage, Proposals, sizes and Run log rows, and the fits Replay makes again, are the same on five small runs (a number Target, a yes/no one, "shrink", a pin, search off). They were compared once all six had moved, not after each. `test_search.py`'s four scaling tests pass. Still owed: the byte check, which needs a commit, and the other scaling tests of the search.
  - *Choices.* `leave` starts from the Predictor list (`replaces_list`), since the other moves change it. A `by_model` move (straightening) is tried by each model for itself. Which moves the runner-up check reads is `checks_runner_up`. Missing values offers nothing, as before: the fills are a Proposal. No move of today's gives a cheap `score`. The record also holds the halving's, runner-up's and pins' fits.
  - *`setup["search"]`* gets its reasons from the record, and since the review fixes its candidates, with their lists, settings and losses, too.
  - *For 41, a place and no code:* a start from the parent's model has no field yet, and would be one of `Start`'s, which every move's offer is made from; growing and then pruning is a move's `options_left` and `leave`; a fit made once is `_SearchRows.losses`, which is still one search's.
  - *Lines:* the search's modules go from 4,661 to about 5,110. What is gone from the search and its lists is less than the interface, the record and their docstrings add.
  - *Outside Files:* callers of names that moved from `search` to `moves` (`run_plan.py`, `report_explore_leaderboards.py`, `model_cards.py`, `steps_explore_model_sizes.py`, `steps_explore_run_log.py`), Replay's loop over the moves (`steps_explore_model_replay.py`, which the made-up move needs), two names in `docs/agents/standards.md`, and `tests/file_seconds.json` for the new test file.
- 2026-12-30, fix phase: `test_a_card_says_a_comparison_was_made_with_the_rote_features_its_model_lacks` gives its stand-in for `_SearchRows` an empty `moves.Record`, which `_add_choice_reasons` now reads; its assertions are as they were. `test_logging_the_effects_takes_as_long_again_for_twice_the_nodes` failed once at 2.75x and then passed five runs alone at 2.04x to 2.12x (limit 2.5x), with nothing changed: this ticket changes neither the test nor `steps_effects_run_log.py`, so it reads as timing noise.
- 2026-12-30, review fixes. **Fixed:** the three type aliases of `moves.py` are gone; `Move.kept`, `why` and `compared`, `_SearchRows.reads`, `changes` and the two `said` have names that say what they hold (`kept_option`, `reason_of`, `comparison_of`, `reads_of`, `has_other_reads`, `offer_fields`, `fields`); `HALVING_PART` and `CLASS_BALANCE` are gone for the names in `moves`; the docstrings of `moves` and `search` say which move the search does know. The candidate taken for each model is now in the record (`Record.candidates_taken`, a pinned model's as a "choice" too), and `setup["search"]` is read from there.
  - *The search knows one move by name, the Predictor lists:* kNN's own step and the Families' choose among lists, and write their choice under "predictors". Both are steps of the search by this ticket, so the name stays, and the test exempts it.
  - *The record has a fourth kind, "read":* a Family's choice reads fits made before, which mustn't count as fits spent on the path.
  - **Declined.**
    - `Move.offer` and `Move.leave` keep their names: the ticket's words, and the tests phase's interface.
    - `Offer.scores` stays: the ticket asks for a cheap score, and the tests phase tests it.
    - A move with a fit all its own: it says who is fitted (`by_model`, `for_model`) and on what (`leave`), which is all today's six need. A hook that none uses would be speculative.
    - `run_search`'s `steps`, `saved` and `budget_minutes`: the ticket keeps halving, the runner-up check and the lists' steps in the search, and they, the Checkpoints and the budget need somewhere to come from.
    - `_log_stage`, `leaves_out_rote` and `_comparison_reasons_of` name a move: they are explore's, not the search's, and say what is particular to it. The rule's sentence in `_log_stage` nearly repeats two others, as before this ticket, and joining them would change what a user reads.
    - `Offer.made` stays a dict: a name `Start` lacks fails at once in `replace`, and a second class of the same fields would repeat `Start`.
  - **Left for the maintainer, outside Files:** an ADR for the class hierarchy, and "Move" in `CONTEXT.md`. Drafts:
    - *`docs/adr/0005-search-moves.md`:* "# Give every move of the guided search one shape. Each way the search may change what a model reads is a subclass of `moves.Move`, and `steps_explore_search.MOVES` lists them. Before, each was spread over `run_search`'s 24 arguments, the stages' table, the Run log and Replay, so a new one meant a change in each. A base class was chosen over a record of functions because most moves need only two or three of the answers, and the base gives the rest. One level only: no move is a subclass of another. A person using the Toolbox never meets it."
    - *`CONTEXT.md`, after Branch:* "**Move**: In the guided search, one way to change what a model of a branch reads, such as leaving out the rote features or straightening skewed columns. It offers options, and the search compares them in a stage."
  - Still owed, by the maintainer: the byte check and the search's other scaling tests.

**Rows for the one-function table.**

| Task | Function (tickets) |
|---|---|
| Adding what the search offered, fitted or chose to its record | `moves.Record.add` (0.7's 52) |
| The stages of a search, from its record | `moves.Record.stages` (0.7's 52) |
| The candidate a search took for each model | `moves.Record.candidates_taken` (0.7's 52) |
| What a candidate of the search reads at its choices | `steps_explore_search_fits._SearchRows.reads_of` (0.7's 52) |
- 2026-12-30, maintainer, **the checks still owed, and merged.** *[The byte check](../../byte-check/e5be1f98-2d8ce2d8.md):* all 3,779 files are the same. *The scaling tests* of the search's six test files pass, run alone. The standard tests pass on the merged code. The design record is [0005](../../../docs/adr/0005-search-moves.md), "Move" is in the glossary, and the rows are in the one-function table.
