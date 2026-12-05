# Beginner reader: ticket 60

The beginner reader (`.claude/agents/beginner-reader.md`, Opus) read what ticket 60 adds or
changes that a user sees, in the working tree before commit: the four new Statistics guide
entries (`freedman-diaconis-bins`, `tukey-whiskers`, `hexbin`, `wilson-interval`), the reworded
"What it is" and last source line of `periods.md`, and the reworded paragraph of
`period_search.py`'s module docstring. It checked each entry against the code it describes and
reran the Wilson entry's numbers with SciPy (all matched). Advisory only. "Fixed" or "Answered"
after each stop is ticket 60's reply.

## Stops, costliest first

1. **Stuck** (`periods.md`, `period_search.py`): "or you name one yourself, from what you know of
   the business" says nowhere how; and `columns.period_columns`, the one Run file key with
   "period" in its name, is the date the search runs along, not a Period you name. **Fixed:**
   "as a column in your data, such as `period` holding "before" and "after", given to a run as a
   Predictor"; the When section says `columns.period_columns` names the date column; the
   docstring says the same.
2. **Stuck, then a sum on paper** (`freedman-diaconis-bins.md`): "61 bins, each 0.4 km wide …
   reaching 40 km" spans only about 24 km. **Fixed:** 0.65 km wide (and the caption example).
3. **Reread, a contradiction** (`tukey-whiskers.md`): "a value beyond them is marked by itself"
   against "Only the single lowest and highest values beyond are circled". **Fixed:** "What it
   is" says the Toolbox circles only the furthest value on each side, since a large column can
   have thousands there, and its tooltip counts them all.
4. **Reread three times** (`wilson-interval.md`, Going further): "each share's standard error its
   own". **Fixed:** "the interval holds every true share p for which the share seen lies within
   z standard errors of p, with the standard error worked out at p, √(p(1 − p)/n), rather than at
   the share seen".
5. **Reread** (`periods.md`): "proposes a boundary only where the data puts one" against "The
   search always finds something". **Fixed:** "which tests each boundary it proposes against
   shuffled weeks and held-out time".
6. **Reread** (`hexbin.md`): "some times larger than the one before". **Fixed:** each shade
   starts at a fixed multiple of the one before's, with the shades for a fullest hexagon of
   4,000 rows (1, 4, 11, 35, 115, 375, 1,224, as the code gives them); the example's darkest
   shade follows.
7. **Lookup** (`tukey-whiskers.md`): why the Data packet decides what a Report draws. **Fixed:**
   "since a Report draws only from what its Data packet holds, and that holds the five numbers,
   not the rows the whiskers need".
8. **A moment** (`wilson-interval.md`): "the first interval" as a name. **Fixed:** named once,
   "the normal-approximation (Wald) interval", then "the Wald interval".
9. **A moment** (`wilson-interval.md`): "wider on the side with more room". **Fixed:** "it
   reaches further toward 50% than toward 0% or 100%".
10. **A moment** (`wilson-interval.md`): "the chart's method says so". **Fixed:** "the line under
    the chart that says how it was computed says so", naming the Unit-resampled interval's
    entry.
11. **A moment** (`wilson-interval.md`): the continuity correction under "What it assumes".
    **Fixed:** moved to Going further, with a gloss.
12. **A moment** (`freedman-diaconis-bins.md`): which step is "its transform step". **Fixed:**
    "the step that proposes transforms for number columns".
13. **A moment** (`freedman-diaconis-bins.md`): "to judge a fitted distribution" when the entry
    fits none. **Fixed:** "a distribution explore fits to a column … its Q–Q plot (its own
    entry)".
14. **A moment** (`freedman-diaconis-bins.md`): "a large column" read as large values.
    **Fixed:** "a column of many rows".
15. **A moment, three times**: design choices filed under "What it assumes" (100 bins, the log
    shades, 1.5). **Fixed:** each bold lead-in says "the Toolbox's choice"; the template keeps
    the heading.
16. **A moment** (`hexbin.md`): "Nor where in a hexagon its rows lie, or anything from a pattern
    in the dots alone", awkward and too strong. **Fixed:** "read no pattern from the dots alone:
    they are about 2,000 rows drawn at random, so a clump of a few dots may be chance, while the
    hexagons count every row".
17. **A moment** (`tukey-whiskers.md`, `hexbin.md`): "the Report's effect sizes" when no Report
    draws either chart. **Fixed:** "explore's effect sizes", "explore's association measures".
18. **A moment** (`periods.md`'s title, "spans of time found in the data"). **Answered:** kept;
    the user asked for a brief rewording, and the title names what the entry is mostly about,
    the periods Workflow's search.
19. **An aside** (`wilson-interval.md` against the calibration curve's entry): the curve's table
    is weighted by the stratum weights, `calibration_chart` is not. **Fixed:** the Wilson entry
    says the chart counts each row once, unlike the table. (Ticket 54 handed the weights on to
    ticket 24's chart.)

## Sentences that claim more than their numbers show

- `wilson-interval.md`: "so its chances run high in that bin". **Fixed:** "which suggests its
  chances run high in that bin; but with 10 bins, each with its own 95% interval, one bin
  outside its interval by chance alone is not rare".
- `wilson-interval.md`: "The Wilson interval mends both". **Fixed:** "avoids both", and Going
  further says its coverage is closer to 95%, "though not exactly 95%".
- `periods.md`: "proposes a boundary only where the data puts one". **Fixed** (stop 5).
- `periods.md`: "so a Period stays honest" (unchanged text). **Answered:** left; the user asked
  for no more work on Periods than the rewording.

## Found while checking, outside the reader's role

- **The histogram doesn't link its entry.** **Answered:** a hand-on in ticket 60's Comments;
  `report_prepare.py` is outside its Files, and is being changed by another build.
- **`steps_periods.py` line 9 still says "Periods are found, not imposed".** **Answered:** a
  hand-on in ticket 60's Comments; `steps_periods.py` is ticket 59's file.

## Five costliest stops

1. `periods.md` / `period_search.py`: how to name a Period yourself (stuck). Fixed.
2. `freedman-diaconis-bins.md`: 61 bins of 0.4 km can't reach 40 km (stuck). Fixed.
3. `tukey-whiskers.md`: "marked by itself" against "only the single lowest and highest". Fixed.
4. `wilson-interval.md`: "each share's standard error its own". Fixed.
5. `periods.md`: "only where the data puts one" against "the search always finds something".
   Fixed.
