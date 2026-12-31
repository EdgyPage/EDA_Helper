# What was changed in the search, and what each change did

One row a version, on ticket 46's open plans made with the first seed 5646, one table a plan, 25 planted. Kept whether
or not the change helped. "At the bar" is 95% or more of what the fitted answer key catches.

| Version | What changed | 1,200 rows, a yes in 50%: mean caught (possible 99.0) | At the bar |
|---|---|---|---|
| 1 | The first search run on these tables: a line in every Predictor to start, offers ranked by score | 82.6 | 11 of 25 |
| 2 | A charge for each join in a made column (twice the log of nine times the number Predictors); a term dropped only if Training also says it is idle; no cells cut by the column asked about | 86.6 | 13 of 25 |
| 3 | One currency, a step's chance over the offers *scanned* at its depth, in place of the join charge; a place must explain 6 more than a line; a yes/no Target's short list fitted; cells ask only whether slopes differ | 84.0 | 7 of 25 |

**What version 3 showed.** Counting the offers scanned at a depth undercounts: a guided search scans a small part of the
deep columns, but it chose them by the data, so it has in effect searched them all. Deep columns with junk added
("staff_hours plus defects over order_volume plus staff_absent plus sensor_010") beat the true ratio by a few units.

| 4 | A made column competes with the whole menu at its depth (nine times the number Predictors for each join), scanned or not; two columns on one scale may be taken apart; Validation must show half of what Training promised | 78.9 | 13 of 25 |
| 5 | Validation must show a quarter, not a half; a yes/no Target's forms chosen by fit; each term looked at again among the columns that read what it reads | 88.3 | 17 of 25 |

**What version 4 showed.** The simple columns now win (rates, products of one and two steps, the failing meter and the
moved columns all at 97 or more, and both lookalikes exactly right). But asking Validation for half of what Training
promised threw out three right answers whose Validation rows were unlucky, each to 0: one family's four tables share
their rows, so it is one unlucky draw seen three times.

**What version 5 showed.** At 5,000 rows and a number Target it catches 98.9 of 99.7, 23 of 25 at the bar. Still under
at 1,200 rows with a yes in 50%: four and six effects at once (66.5 and 48.8 of what can be), parity of two numbers
(0: Validation showed 1.0 where 55 was promised), a break moved by a shift (83.3) and by a rate (81.3), a product
three steps deep (81.3), the gap of two close columns (82.6), and two meanings of a missing value (94.2).

| 6 | The Segment test as a map (matrix products of signs; a number alone cut at every row by running sums), a moved cut counted as 100 places | stopped at 12 of 27 tables; as version 5 on those | |
| 7 | Every set of every size by one transform where the table is narrow; a set's cuts put at any row; no fixed limit on how many columns part the rows | 88.3 | 17 of 25 |
| 8 | A chance read from draws of signs where an offer is near the gate; sets searched best first; a column that mixes Predictors taken apart into pieces before it is tried; a step Training is sure of beyond luck is kept unless Validation gains nothing or falls 4 standard errors short of the promise | running | |

**What version 7 showed.** Table by table the same as version 5 at 1,200 rows, as expected: none of 46's open plans
needs more than three columns at once. At 5,000 rows with a number it catches 99.2 of 99.7, 24 of 25 at the bar:
parity of two numbers went from 93.8% to the bar once its cuts were put at any row. Parity of two numbers at 1,200 rows
stays at 0: the right Segment is found, with a chance of 1 in 10 to the power 33 on Training, and Validation shows 8.9
where 63 was promised, with a standard error of 16.5. The answer key's own model gains 12.5 there, error 16.1.

**Two screens the user asked for, each from one column and the Target alone** (`screen.py`).
- *How far a column's squared residual goes with its square* says that a column's slope differs between rows, without
  saying which. For a number Target it finds the column of all three parity plans (8 to 9 at 1,200 rows, 19 to 22 at
  5,000, where 3.1 is 1 chance in 1,000) and flags no other column. For a yes/no Target it sees nothing (-2.5 to 1.6)
  and flags wrong columns: a yes or a no has no spread of its own, and where two slopes cancel the chance of a yes is
  the same at every value of the column, so no test of the column and the Target alone can see it. It is also set off
  by a bend the model doesn't hold yet.
- *How far a column's values go with the Target's rank* flags every planted column of the plans whose effects hold
  for every row (5 to 26, where 2 is 1 chance in 20) and none of the others (at most 2.9), and sees nothing in parity
  (-1.9 to 0.9). It says which columns count, not where a relation changes.

Ticket 53's search, on its own seeds and so not paired with these: 87.1 of 96.5 at 1,200 rows with a yes in 50% (18
of 50 at the bar), and 97.7 of 99.5 at 5,000 rows with a number (22 of 25).

## Version 9, and the confirming run

| Version | What changed | Tuning tables, 1,200 rows: recovered as 46 and 53 score it | |
|---|---|---|---|
| 9 | Every gate by Unit; a place, a Segment and a joined column each pass a gate of their own beside the simpler thing; kept unless Validation's loss rises; every line together as one step; draws wherever a simple offer misses its count. No number picked by results (`constants.md`) | a number 94.1 of 98.7; a yes in 50% 88.0 of 98.0; a yes in 10% 76.4 of 95.6. 53's search without its rival on the same tables: 89.7, 85.9, 70.2 | Empty tables: something found in 4 of 600 of noise alone, something beyond a line in 10 of 599 with two plain lines |

**The confirming run** (seeds 5656, code frozen at `7d6a8357`, marks at `287183a7`; section 13 of the report). On tables no
version had seen, two a plan, beside 53's search with its rival:

- 46's plans, 390 tables: this less 53's **+0.8 (-2.3 to +3.7)**, not shown to match. At 1,200 rows +0.5, +1.0, -2.3 and +14.4
  (none shown); at 5,000 rows +1.0 and +1.8 (exceeds), +1.9 (matches) and **-8.9 with a yes in 2% (worse)**.
- Ticket 01's plans, 138 tables: **-8.1 (-11.9 to -4.6), worse.**
- Real tables: over 53's loss by more than 1% on five of seven; Wisconsin +50%.
- False finds: 7 of 600 and 7 of 600 at 1,200 rows; 2 and 7 of 200 at 5,000.

**What the run showed about the versions above.** The leads they report were of one table a plan on the tables the search was
being changed on. What held on unseen tables: the false finds, products and rates. What didn't: parity (53's flags do better),
anything with a yes in 2%, and everything outside 46's plans.
