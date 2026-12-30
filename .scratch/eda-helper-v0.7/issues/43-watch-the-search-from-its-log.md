# 43: Watch the search from its log

Type: task
Status: open
Blocked by: 14, 15, 30

[D54](../decisions.md#d54---the-search-and-its-models-can-be-seen).

## What to build

A page in explore's Report that shows how each search went, drawn from the Data packet's `run-log.csv` and nothing else.

- **The search as a tree of branches,** one for each of the three searches (D52). Each branch shows its rule in plain words, its rows, the model that serves it by number, and its score. Splits that were tried and taken away are there, marked, with why.
- **Step through it.** Move forward and back through the search in the order it ran. At each step: what the residuals showed, the moves offered with their cheap scores, which were fitted, what was taken, and why the rest weren't.
- **Progress.** The best Validation score so far against fits made, with Training beside it so that overfitting shows, for the three searches on one graph. It takes the place of today's search path graph.
- **From a branch to its model,** by number, to 44's view of it, its life in the log, and its script.
- A run that stopped part way shows the steps it finished, and says where it stopped.
- It adds nothing to the log. What it needs and can't find is a gap in 30, and is mended there.

**Today:** `search_path_chart` draws the best Validation score by scores asked for, and "How this run decided" shows the log as a table with each model's life. Neither shows branches, or what was offered and refused.

**To read first:** Codex's `search_progress` patch, on `research/v07-transfer` under `.scratch/eda-helper-v0.7/research/joint-search/explore-logging.patch`, for Training and Validation from the same fit, and its `tree_template.html` and `decision_view.html` for ideas. The page is written new.

## Files

A new Report page's module, `charts_models.py`, `report_explore_leaderboards.py`, `report_explore.py`, `page.py`, tests, the guide, `CONTEXT.md`, `CHANGES.md`.

## Done when

- **The user has marked up a prototype first** (`docs/agents/prototypes.md`), with at least two ways to draw the tree, before the page is built.
- Every branch, move and decision in the log is on the page once, and the page says nothing the log doesn't.
- Tests: no split, a nested split, a pruned split, 300 stores, a run stopped part way, only one of the three searches run, and an older packet, which says what it can't show.
- It loads nothing from outside its file, works from the keyboard, and stays readable and quick at the largest log 05 measures.
- The beginner reader can say why one split was kept and another taken away, from the page alone.

## Comments

- 2026-12-30, by [D59](../decisions.md#d59---a-ranked-top-five-from-each-search): where each of a search's top five was found is marked on its tree and its path.
- 2026-12-30, from [30's reader](../reports/30-beginner-reader.md): the halving's rows don't say which round of it they are in; `path_to` raises a bare KeyError and `steps_at` gives an empty list for a mistyped branch; and after a run is changed, an out-of-date fit's reason can name an identifier that is now a newer fit's, so a former winner reads as if it lost. Mend them with the page.
