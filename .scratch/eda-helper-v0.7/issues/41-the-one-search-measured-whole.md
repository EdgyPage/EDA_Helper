# 41: The one search, measured whole

Type: research
Status: open
Blocked by: 32

## Question

**Three searches, by which models each may use** ([D52](../decisions.md#d52---three-searches-by-which-models-each-may-use)): readable, black-box, then both, each free to find its own Segments. Settle:

- **What the black-box search asks its residuals of.** A tree bends and splits by itself, so its own misses may call for fewer Segments than a line's. Growing with a small boosted model costs more than growing with a line: say how much.
- **What the third search starts from:** the two before it, or all rows again. It should never come out worse than the better of them, beyond noise.
- **What is shared,** and what three searches cost beside one, in fits.
- **One limit for the three:** at most 5% of tables with nothing planted find something in any of them.
- Whether 32's rule holds for black-box models, which overfit Training more.

03, 04 and 28 were each measured alone. Do they still hold as one search that calls itself, and in what order should it try things?

It touches no product code, so it runs on `research/v07-41-one-search` before 0.6 is done.

- **Put together** [the one search](../map.md#the-one-search) from 03's `shapes.py`, 04's `segments.py` and 28's `rule.py`, with 32's rule for replacing. Nothing new is invented where one of them has an answer.
- **The order of moves.** Terms first and then splits, splits first, or whichever the residuals favour each round. A break that differs by store looks like several breaks when stores are pooled, and a split looks needed where a bend was missed.
- **Rounds.** After a move is taken, are the residuals read again, and for how many rounds? Codex's loop caught 94.0 with up to four and 89.1 with one, on 360 Studies of its own.
- **What a child starts from:** its parent's terms refitted, nothing, or both as rivals.
- **One budget for false finds.** Each step was held to 5% alone. A search that asks many times at many branches must hold 5% over the whole table.
- **Grow and prune:** how deep, and what growing below a split that didn't pay costs.
- **One Segment reached two ways,** a store's weekends or the weekend's store, is one branch. Count how often it saves work.

## Rivals

On the same tables: the three procedures run once each in a row without recursion, 04 alone, Codex's residual loop, the strongest naive grid (D34), and a plain model on every column. The last also on the public tables of Codex's
study 51, where it beat Codex's guided search in 19 of 20 repeats. Our search has never been run on real data.

## Tables

01's generator, fresh seeds. Add what no single ticket needed: a ratio that breaks inside one kind of store, slopes that reverse by store, a bend at a different place in each store, a weekend that matters in one kind of store, and nothing planted.

## Done when

- The order, the rounds, the start, the depth and the budget are each written down with their figures, and rules were committed before the main run.
- It matches the strongest grid (D34) with less search (D35), and finds something in at most 5% of tables with nothing planted, counted over the whole search. A miss goes to the user with its figures.
- **If the recursion adds nothing over the three in a row, say so.** Then 40 and 14 are built the simpler way.
- The procedure is written as steps that 40, 10 and 14 can build from.

## Comments

- 2026-12-29, from 32, **the rule to start from** ([D55](../decisions.md#d55---when-one-model-replaces-another)): any gain on Validation inside the search, 1 standard error at the end, every gate on Training kept, a split judged once with all under it.
  - *Count the false finds again.* 32's search had no rounds, one fixed order and a ratio at the first branch only. There 1.2% of empty tables were served a find and 2.2% took one anywhere.
  - *Try 0.5 for the set, with 1 for the held-back slopes,* on the same runs. In 32 it was ahead by 0.45 where a yes isn't rare, and unconfirmed.
  - *Set a floor on the number of yeses.* With 24 in Training no search beat the one model, and with 100 it did.
  - *Read the tables with a yes in 2% apart.* In 32 they alone carried the end rule over its mark.
  - *4 rows a Unit:* something was taken anywhere in 3.5% of empty tables, with an upper end of 5.6. Watch it.
- 2026-12-29, from the user, **a performance log** ([D56](../decisions.md#d56---a-performance-log-and-how-much-signal-a-model-recovered)). The run writes one row for each model fitted, set and rival, on Training, Validation and fresh rows.
  - *A number:* MAE, RMSE, R², median and 90th percentile miss, bias. *Yes/no:* AUC, log loss, Brier, calibration intercept and slope, and at 0.5 accuracy, balanced accuracy, sensitivity, specificity, precision and F1. A measure that can't be computed is empty with its reason.
  - *Signal recovered* on fresh rows, as "caught" is. Never clipped at 0, and undefined where nothing is planted.
  - *The two estimates for a user's data* (45), computed without the truth and set beside it: share of the best found, and share of a ceiling read from repeated rows, on some tables that have them. Say how far off each is, and which way.
  - The rows of the log stay outside git with the raw results. Its summary by search, kind of Target, size and plan is in `research/41-tables`.
  - Targets of several classes aren't in this run, since 03, 04 and 28 don't serve them. 45 tests them.
