# Beginner reader: ticket 16, Games-Howell's critical values and the odds ratio's interval

Read on the newest Opus (`.claude/agents/beginner-reader.md`) over `git diff 6cbe49e` before the
commit, limited to what the ticket changed that a user sees: `docs/guide/odds-ratio.md`,
`docs/guide/games-howell.md`'s "Going further", `report_explore.ODDS_INTERVAL_SENTENCE`, the
claim's odds-ratio interval (`suite_tests._effects_sentence`), `effect_sizes.odds_ratio`'s
docstring and the comment above `suite_tests.P_VALUE_INFINITE_DF`. Advisory only. Line numbers
are the uncommitted tree's. The reader checked the guide's worked numbers with SciPy: 2.649,
1.209 to 6.040, and 6.408 for the tea-tasting table.

## Stops

1. `odds-ratio.md:22`, "depends on the size of the two-by-two table": read "size" as the total
   n; the rule is about the smallest cell. A moment.
2. `odds-ratio.md:26-27`, "the odds ratio that best fits the table once each row's and column's
   total is taken as fixed": "taken as fixed" means nothing at Green Belt. A reread.
3. Same bullets: the claim names only the interval, but the estimate changes kind too
   (conditional below 10, sample at 10 or more: 2.65 against 2.67 for the same table). A reread.
4. `odds-ratio.md:42-43`, "when yes is common, an odds ratio reads larger than the ratio of the
   two shares": the example's 12% isn't common, yet the gap shows. Condition or emphasis? A
   reread.
5. `odds-ratio.md:35`, "The Toolbox's rule for small or skewed groups": never met on this page.
   A moment.
6. The claim, "weekend yes less no, difference in shares of yes … odds ratio 0.8104": "yes" is
   both the Predictor's level and the Target's value; the odds ratio's direction isn't stated.
   A reread.
7. The claim's "since a cell of its table is under 10 rows": the claim shows no table. A moment.
8. `ODDS_INTERVAL_SENTENCE`, "exact … else Woolf's log interval": read "exact" as "the correct
   one" and wondered why it isn't always used. A moment.
9. `effect_sizes.py:234`, "under `FEWEST_ROWS_FOR_WOOLF` rows": the value isn't given; lines
   238-239, "which agrees closely there and is quick at any size, where the exact interval's
   search grows slow", took a reread.
10. `games-howell.md:52-55`, "Rounding down never narrows an interval. Past 1,000 … under 0.6%
    narrower": the first sentence promises never narrower, the next gives a narrower interval.
    A reread, close to stuck.
11. `games-howell.md:55-57`, "for up to 200 levels" and "for up to 100 levels": why two limits
    and two thresholds (1,000 and 10,000), and what happens past them? Stuck.
12. `games-howell.md:47`, "a numerical integral, and its critical value `q` a search": new words,
    but in Going further. A moment.

## Sentences claiming more than their numbers show

- `odds-ratio.md:31`, "There the two intervals agree closely": the guide's own example (every
  cell 14 or more) has upper ends 5.57 against 6.04, about 8% apart.
- `odds-ratio.md:27-28`, "That interval holds for small groups": stated as a certainty, without
  saying "holds" means it covers at least its level, possibly by being wider.
- `odds-ratio.md:56-57`, "which is why a table with a cell under 10 takes the exact interval":
  the source says only "very small"; the cut-off of 10 isn't sourced.
- `games-howell.md:56-57` and `suite_tests.py:88-89`, "under 0.0005 …: the same p-value to the
  third decimal": a move under 0.0005 can still change the rounded third decimal (0.0124 to
  0.0126).
- `games-howell.md:53-55`: the narrowing at infinite degrees of freedom makes the interval
  slightly short of its level, and the entry doesn't say so.

## Costliest three

1. Stops 10 and 11: "never narrows" beside "0.6% narrower", and the unexplained limits of 100
   and 200 levels.
2. Stops 3 and 6: in the odds-ratio claim the direction is unstated, "yes" means two things, and
   the estimate silently switches between conditional and sample.
3. Stop 4 and the overclaim at `odds-ratio.md:31`: two sentences the guide's own numbers don't
   bear out.

## What the maintainer did

Fixed in this ticket: 1 (the smallest cell, said as each group's count of yes and of no), 2
(the fixed totals said in plain words), 3 (the guide says the estimate changes with the
interval), 4 (the more common yes, the larger the gap), 5 (the rule named with what it does),
7 (the claim's reason says "each group has 10 or more yes and 10 or more no", not "a cell of
its table"), 8 (the Report sentence says why exact isn't always used), 9 (the docstring gives
10 and is reworded), 10 and 11 (Games-Howell's shortcuts rewritten: why two thresholds, which
way each moves an interval, and what happens past 100 and 200 levels), and the five overclaims
("close, and closer as the cells fill"; "at least its stated confidence, by being wider"; the
cut-off of 10 as the Toolbox's own rule; "within 0.0005", not "the same to the third
decimal"; "slightly short of its stated confidence"). Left: 6, the claim's direction words
("weekend yes less no") come from the grid's comparison line, which this ticket didn't change;
noted in the ticket's Comments. 12 stays: it is in Going further.
