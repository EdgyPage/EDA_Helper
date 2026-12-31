# 56 · Running sums, so a child's fit reads no row

Type: research
Status: open
Blocked by: 53

Design decisions · [D35](../decisions.md#d35---search-cost-is-judged-by-how-it-scales), [D65](../decisions.md#d65---patterns-and-segments-are-looked-for-on-every-training-row), [D66](../decisions.md#d66---each-level-reads-only-its-own-rows-and-must-prove-more)

## Question

A held-back line needs only the sums X'X, X'y, y'y and n of its rows, and they add up over rows. Can the search fit a
child as its parent less its sibling, score every place of a split from running sums, run its folds as subtractions and read
Validation's loss from Validation's sums, with the same answers and far fewer passes over the rows?

It touches no product code. It saves work and changes no answer, so 14 doesn't wait for it.

## Measure

in 53's search as taken:

- *The same answers.* With the sums and without, the served model is identical on 250 of 46's and 01's tables, a number and a yes/no.
- *Where digits are lost:* a part of 1%, 0.1% and 0.01% of its parent, columns centred once and not. Give the share below which a part
  is fitted on its own rows.
- *A yes/no Target:* splits ranked by one and by two Newton steps from the parent's fit, beside full fits: how often the same split is
  taken, with a yes in 50%, 10% and 2%. The fit that is kept still runs until it converges.
- *03's shapes and 51's steps:* which of their columns can stand in the sums, and what a new made column costs.
- *Cost by scaling:* passes over the rows and CPU as rows double and as columns double, beside today's. Memory at the most open
  branches a run made.
- *A lead, measured apart:* every choice inside the search judged on rows left out of Training, from the folds' sums, with Validation
  read only when the tree is cut back. Percent caught and false finds beside "any gain on Validation". It changes a rule of the map, so
  it goes to the user with its figures and isn't taken here.

## Tables

46's open plans and 01's, on new seeds, and tables with nothing planted. Sealed plans stay sealed.

## Done when



- The rules were committed before the main run, on seeds of its own.
- Sums are taken or left for each of: a child, a place, a fold, Validation's loss, a yes/no ranking, with its figures.
- What is taken is written as steps for 14, with the share of rows below which a part is fitted directly.

## Limits

At most 10,000 rows, but for the scaling, which doubles from 25,000 to 100,000. Two processes at Idle priority.

## Comments

- 2026-12-31, maintainer: from [research 06](../research/06-dynamic-programming-search.md#4-caching), by [D76](../decisions.md#d76---the-search-is-built-from-53s). Folds (59) make it worth more: a fold's sums are the whole's less its own.
