# The confirming run: what is run and what counts, written before any of it is run

The planning session, for the user, 2026-12-31: building waits on "a statistically compelling, non-hand tuned answer". This
says what would show one, before the tables are made. The code is frozen at the commit that holds this file with its
last line filled in. No table below has been made by any version of the search: 46's plans from the first seed **5656**,
and the made tables from table **2,000** on.

## What is run

1. **Nothing planted,** 1,200 rows, 600 tables of noise alone: 75 for each of a number, a yes in 50%, in 10% and in 2%,
   with one row a Unit and with four. And 600 more where two Predictors count as plain lines, the same way.
   200 more of each at 5,000 rows, a number and a yes in 50%, one row a Unit.
2. **Ticket 46's open plans,** all eight cells (1,200 and 5,000 rows; a number, a yes in 50%, in 10%, in 2%), two tables a
   plan: 432 tables. On each: this search, ticket 53's search as taken (with its rival, read in place from its branch),
   and the fitted truth. Scored as 46 and 53 score: 100 less the squared miss of the true mean on fresh rows, as a
   share of how far the truth spreads ("recovered"). The six cells 46 found too hard for the fitted truth itself are run,
   shown apart and left out of the marks, as 46 and 53 left them out.
3. **Ticket 01's 23 plans and the seven real tables,** once, as 53 ran them, beside 53's search.
4. **Cost,** as the rows double (1,250 to 10,000, 8 number Predictors) and as the number Predictors double (8 to 32, 2,500
   rows): CPU of one search of a table with nothing planted and of one with a ratio planted.

## What counts

1. **False finds.** In noise alone, *anything* found, a line counted, in at most 5% of the 600: the whole 95% interval
   (Clopper and Pearson's). The same for something *beyond a line* in the 600 with two plain lines. By kind of Target
   and by rows a Unit they are shown, and a cell over 5% by its own count is named.
2. **Beside 53's search,** paired by table over the planted tables of the marks. *Exceeds:* the whole 95% interval of the
   mean difference (bootstrap by table) above 0. *Matches:* above -0.5. Over all, and by cell.
3. **The user's bar.** How many planted tables reach 95% of what the fitted truth recovers. Every table under it gets one
   cause: *menu* (a search shown the signal without its noise can't write it), *path* or *choice* (it can be written, and
   the rows could tell: see noise), *fit* (the planted terms themselves fall short), or *noise*.
   **Noise is said by a rule that reads no choice of this search's:** the Target is drawn afresh 200 times on the same
   rows from the truth's own mean and noise; each time the answer key and the model that was found are both fitted
   on Training and set side by side on Validation. A table is noise where the answer key is told from the found model, by
   2 standard errors, in fewer than half of the draws.
4. **Lookalikes:** nothing beyond a line but what the plan holds (a level for each store).
5. **01's plans and the real tables:** no worse than 53's search. On 01's, the paired difference *matches*. On each
   real table, a mean loss at most 1% above 53's.
6. **Cost:** shown, with how it grows.

## What I expect, and what would be a "no"

- False finds: 1 to 3% of noise tables, and 2 to 5% beyond a line where two lines are planted. The interval for the second
  may cross 5%. **Over 5% by the whole interval is a no.**
- Beside 53's: *exceeds* over all, by 3 to 7 points; *matches* at 5,000 rows; unclear with a yes in 2%.
- The bar: about 9 tables in 10 at 5,000 rows with a number, about 6 in 10 at 1,200 rows with a yes in 50%, few with a yes
  in 2%. Most tables under it at 1,200 rows will be noise by the rule above. **If more than 1 table in 10 at 5,000 rows
  with a number is under the bar for a cause that isn't noise, the search isn't what the user asked for there.**
- With a yes in 2% at 1,200 rows I expect the answer to be that no search can do it: the fitted truth will seldom be told
  from a line.
- 01's plans: unknown. I have run none of them. **Worse than 53's there by the whole interval is a no,** whatever the rest
  says, since those are the plainer tables.
- Cost: more than 53's search, by 2 to 5 times, rising with the square of the number Predictors.

Frozen at commit: `7d6a8357` for every file the search reads, and this file as it is committed next. The halving and doubling of
the constants (`constants.md`) runs beside the confirming run and changes nothing in the code: a constant the answer turns out to
depend on is reported, not retuned.


## What came (added after the run; nothing above was changed)

Section 13 of `../06-dynamic-programming-search.md` has every mark. In short: false finds **met**; beside 53's search
**missed** (not shown to match over all, worse with a yes in 2% at 5,000 rows); the bar reached on 201 of 390 tables,
with 156 of the 189 under it noise by the rule above; lookalikes right in 31 of 32; ticket 01's plans **worse**, which
this file had named as a "no"; real tables **missed** on five of seven. One line of the search was mended after the
freeze, for a crash that changed no table already run (`8072adc7`). Two readings were added after the run began, each
with its rule committed before it was run and neither in the marks: `line.py` and `../06-scripts/chooser.py`.
