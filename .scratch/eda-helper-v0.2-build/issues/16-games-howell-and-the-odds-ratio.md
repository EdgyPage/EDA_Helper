# Games-Howell's critical values and the odds ratio's interval

Type: task
Status: resolved
Blocked by: 13

## What to build

- **Games-Howell** (D09 Q3): each pair's p-value from `studentized_range.sf` evaluated once
  for all pairs as an array, its degrees of freedom rounded to a whole number and computed once
  per distinct value; past 1,000 degrees of freedom the infinite-df value (under 0.1% apart).
  Today `studentized_range.ppf` runs once per pair of levels, about 1,770 s at size (research
  08).
- **The odds ratio's interval** (D09 Q4): exact only when the table is small (any cell under
  10), else Woolf's log interval. The Report says which interval each claim uses; the guide
  entry says why.

## Files

- `eda_helper/suite_tests.py`, `eda_helper/effect_sizes.py`, `eda_helper/report_explore.py`
- `docs/guide/games-howell.md`, `docs/guide/odds-ratio.md`
- `tests/toolbox/test_suite_tests.py`, `test_effect_sizes.py`, `test_report_explore.py`

## Implements

D09 Q3, Q4, Q7.

## Done when

- Every Games-Howell p-value matches today's code to the third decimal, held by a test against
  a frozen copy of today's values.
- Woolf's interval is used only with every cell at 10 or more, and matches a worked value.
- Scaling tests (D09 Q7): Games-Howell doubling the rows and doubling the levels; the odds
  ratio doubling the rows; each at most 2.5 times as long.
- The Report's interval sentence and the two guide entries changed: the beginner reader reads
  them.
- The Definition of done; nothing that ships names a planning record.

## Comments

**Built** (2026-12-05). `suite_tests.games_howell_table` works every pair out at once: means,
spreads and Welch's degrees of freedom as arrays over `np.triu_indices` (the same pair order
`itertools.combinations` gave), every p-value in one `studentized_range.sf` call, and the
critical values in `_critical_values_of`, one `studentized_range.ppf` call over the distinct
whole numbers of degrees of freedom. `effect_sizes.odds_ratio` gives the sample odds ratio with
Woolf's log interval (SciPy's `contingency.odds_ratio(kind="sample")`, whose interval is
exactly Woolf's) when every cell of the two-by-two table holds 10 rows or more
(`FEWEST_ROWS_FOR_WOOLF`), else the conditional estimate with its exact interval, as before.
Each interval's `interval_method` says which and why, in the counts a reader can picture
("Woolf's log interval, since each group has 10 or more yes and 10 or more no"; "exact
conditional interval, since a group has under 10 yes or under 10 no"); a claim's effects
sentence writes the odds ratio's
interval with it, the only effect whose interval comes in two kinds, and a yes/no Target's
ranking section says how the interval is chosen and links the odds-ratio entry
(`report_explore.ODDS_INTERVAL_SENTENCE`). `effect_sizes.ODDS_RATIO` names the measure where
`suite_tests` reads it.

**Where the build departs from Q3's words, measured** (for the user to confirm or correct).
Q3 gives one rule, "past 1,000 degrees of freedom the infinite-df value (under 0.1% apart)",
and also "every p-value matches today's to the third decimal". Measured on SciPy 1.14.1, the
two can't both hold at 1,000:

- A p-value at 1,000 degrees of freedom against infinite ones moves by up to 0.0015 at 10
  levels, 0.0041 at 60, 0.0066 at 200; the frozen test's case of 10 levels at 1,100 to 1,900
  degrees of freedom moves by 0.0012. So p-values switch to infinite degrees of freedom past
  10,000 (`P_VALUE_INFINITE_DF`), where the move is under 0.0005 up to 100 levels; below it
  each p-value is at its pair's exact degrees of freedom, as today (identical numbers).
  Rounding the p-value's degrees of freedom was not done either: at under 10 degrees of
  freedom it moves a p-value by up to 0.02.
- The critical value switches at 1,000 as Q3 says (`CRITICAL_VALUE_INFINITE_DF`); it is
  0.09% to 0.56% apart there (2 to 200 levels, 90% to 99%), not under 0.1%, which the guide
  entry and the constant's comment say ("under 0.6%").
- "Rounded to a whole number" is built as rounded down, so the interval is never narrower than
  at the pair's own degrees of freedom; at very small degrees of freedom rounding to the nearest
  narrows it by up to 11% (2.6 to 3), and rounding down widens it by up to 22% (2.4 to 2).
- Cost: the p-values cost one quick call per pair past 10,000 degrees of freedom (about 0.1 ms)
  and about 25 ms per pair below it; research 08's at-size groups (26 and 40 levels on about
  600,000 Training rows) sit mostly past 10,000. The levels scaling test doubles 5 levels to
  10 (10 to 45 pairs): the pairs grow as the square of the levels, so past about 10 levels at
  250,000 rows the per-pair calls, not the rows, set the time (10 to 20 levels take 3 times
  as long, 6 ms to 18 ms), still a fraction of a second at 100 levels.

**Seams tested (tdd).** `games_howell_table`: a frozen copy of the p-values the pair-by-pair
code gave, on five cases of evenly spread normal quantiles (the same on every library version)
from under 10 to over 40,000 degrees of freedom, held to 0.0005; each pair against the
studentized range worked by hand at the rule's degrees of freedom; SciPy 1.16's
`tukey_hsd(equal_var=False)` (newest only) holds the p-values to 1e-6 and the interval's width
to 0.1%, never narrower. `odds_ratio`: Woolf's interval worked by hand on 56 and 14 against 48
and 32 (2.6667, 1.2762 to 5.5720); 9 rows in a cell exact, 10 Woolf's, each SciPy's of that
kind; both at 0.90 and 0.99. The claim names its odds ratio's interval (300 rows Woolf's, 30
exact) and no other; explore's Report says how a yes/no Target's interval is chosen, and
doesn't for a number Target (the example has no two-level Predictor for `late`, so its own
claims carry no odds ratio). Scaling (slow): Games-Howell 250,000 to 500,000 rows and 5 to 10
levels, the odds ratio 250,000 to 500,000 rows, each at most 2.5 times as long. No memory test:
nothing loops over pairs or levels holding rows.

**For the next guide build.** `docs/guide/games-howell.md` (its "Going further" says how
the critical value and p-value are worked out) and `docs/guide/odds-ratio.md` (rewritten
around the two intervals) changed; `eda_helper/guide.html` is not regenerated here, as the
map's Notes give that to 26, 33 and 47 (the coordinator, 2026-12-05).

**For drift.** The stated cost in `eda_helper/rules.json` just before `table_tests` counts
"Games–Howell twice over every pair of levels, each pair's studentized range counted as one
operation": it is still an upper bound (one p-value per pair, critical values once per distinct
degrees of freedom), so left as it is.

**Code review** (2026-12-05, `review-standards` and `review-spec` on Sonnet, against
`6cbe49e`). Standards: no hard violations; fixed the two plain-expression calls in
`odds_ratio` (the four counts named, an `if`/`else` setting each branch once) and split the
odds-ratio entry's dense "Going further"; the rule's wording in three places (the interval
names, the Report sentence, the docstring) is left, each for its own reader, all from
`FEWEST_ROWS_FOR_WOOLF`. Spec: (a) the p-value not rounded nor worked once per distinct value,
the 10,000 cut-off, and the 0.56% gap are the departures above, for the user; the 5-to-10
levels test is answered under Cost above (pairs grow as the square of the levels, so no
doubling of levels holds 2.5 times once the per-pair calls dominate); the beginner reader is
now linked below. (b) The ranking's sentence and link are how "the Report says which interval
each claim uses" reads to someone before they open a claim; kept. (c) Welch's degrees of
freedom are at least 1 (each group has at least 2 rows), so rounding down never reaches 0; no
reader or test matched the old "exact conditional interval" string beyond the three test
files changed here.

**Beginner reader** (2026-12-05): [reports/16-beginner-reader.md](../reports/16-beginner-reader.md).
Fixed: the smallest-count rule said in yes and no counts, "conditional" in plain words, the
estimate changing with the interval, the odds ratio against the ratio of shares, the bootstrap
rule named with what it does, the claim's reason without "a cell of its table", why exact isn't
always used, the docstring's value, Games-Howell's two cut-offs rewritten (why two, which way
each moves an interval, what past 100 and 200 levels), and five overclaims ("close, and closer
as the counts grow"; "at least its stated confidence, by being wider"; 10 as the Toolbox's own
rule of thumb; "within 0.0005", not "the same to the third decimal"; "slightly short of its
stated confidence"). Left: the claim's direction words ("weekend yes less no") come from the
grid's comparison line, not changed here; the reader read "yes" as both the Predictor's level
and the Target's value. For whoever next words the grid's yes/no comparisons.

**For CHANGES.md.** An odds ratio's interval is Woolf's log interval when each group has 10 or
more yes and 10 or more no, else the exact interval as before, and its claim says which.
Games-Howell works out every pair of levels at once, minutes faster at size; its p-values stay
within 0.0005 of before, and its intervals' critical values are read at whole degrees of
freedom (rounded down), and at infinite ones past 1,000 (under 0.6% narrower).
