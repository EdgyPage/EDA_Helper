# 53 · The moves the search lacks

Type: research
Status: open
Blocked by: 46

Design decisions · [D34](../decisions.md#d34---judged-against-a-naive-grid-search-not-against-a-fixed-number), [D60](../decisions.md#d60---at-least-as-good-as-codexs-on-the-same-data), [D63](../decisions.md#d63---where-the-search-breaks)

## Question

[46](46-harder-tables-to-break-the-search.md) found that half of the search's failures were never proposed: no move makes the column. Offered ready made, parity goes from about 0 to 99 and products from 85 to 98. Which moves mend that, and what does each cost in false finds and in fits?

It touches no product code. 07, 08, 14 and 15 wait for it.

## Measure

Each alone, then together, in 41's search with 51's columns:

- **Products, sums and differences of two columns,** beside ratios, by 28's cheap ranking. Today's Toolbox has them, and the search measured here left them out.
- **More than one of these a branch,** as long as the residuals ask for it. 41 found that up to four ratios gave +0.1 on 01's plans, which hold one. 46's hold more.
- **Flags that only count together:** two or three yes/no columns, or numbers cut at their median, scored against the residuals as one category or as a sign. Few are fitted. A small, capped search, and not every crossing: say how many it looks at as columns grow.
- **A sum or a difference that bends,** where neither column shows it.
- **A rival without the column the model leans on most,** kept beside it, for a column that fails after it was learned from. On Validation it mends a failure that has begun. Where nothing has failed yet it can only say what the forecast rests on: measure how well it says that.
- **32's right answers turned down at the end** of 46: what turned each down, and whether one bar did most of it.

**What holds each back is false finds.** At most 5% of tables with nothing planted, over the whole search, with lines counted and apart: 46 had 1.5% and 6.8%. Try 51's lead of 1.28 standard errors for the proof of the whole model.

## Tables

- 46's open plans on new seeds, 01's plans, near copies as in 51, and tables with nothing planted, with many flags among them.
- 51's seven real tables, once and at the end: no worse than 51's rule there.
- Codex's own tables: at least its loop's figure on each plan (D60).

Sealed plans stay sealed.

## Done when

- The rules were committed before the main run, on seeds of its own.
- Each move is taken or left with its figures: what it mends, what it costs where it isn't needed, and its fits as columns grow.
- With the moves taken, the search at least matches the strongest naive grid on 46's part, and 51's search on 01's plans and the real tables.
- The moves are written as steps for 07, 08, 14 and 15.
- What still can't be found goes to the user in plain words, with what the Report should say.

## Limits

At most 10,000 rows. Two processes, at the lowest priority, through `tools/side_by_side.py`.

## Comments
- 2026-12-30, by [D64](../decisions.md#d64---every-failure-is-logged-against-the-answer-key): add this ticket's tables to [the failure log](../failures/README.md), before and after the new moves, and say by plan which failures are mended and which are new.
