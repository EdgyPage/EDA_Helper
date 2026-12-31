# Every constant in the search, where it comes from, and what happens when it is halved and doubled

Asked by the planning session for the user, 2026-12-31: a search whose answer isn't tuned by hand. This lists every
number in `06-search/` that isn't worked out from the table at hand. Version 8 had eight more, each picked by looking at
results: they are at the end, with what took their place.

## What is left

| Constant | Value | Where it comes from | What it does |
|---|---|---|---|
| `Rules.level` | 0.05 | **The user's:** something found in at most 5% of tables with nothing in them | A round's chance of a false step, shared evenly between the kinds and depths of step the round has |
| `Rules.charge` | 2 | **A theorem:** a constant that counts for nothing lowers Training's loss by 1 unit of noise on average, so 2 a constant is Akaike's criterion | Weighs one set of terms against another: a joined column against its simpler pieces, how many groups cells go into, whether a term has become idle. It is in no gate |
| `Left.fewest` | 5 | **A convention:** Cochran's least expected count for a chi-square to hold | An offer that is nothing for most rows is scored only where the rows it reads, and the rest, are each expected to hold 5 of the rarer outcome. A yes/no Target only |
| `Rules.fewest` | 40 | **Picked,** and the Toolbox's to set: the fewest rows a part of the rows may have | Which cuts and sets of columns may part the rows at all |
| `forms.PLACES` | every tenth of the rows, 9 places | **Picked:** how finely a scan looks | Where a place and a cut are first tried. What is taken is then moved to any hundredth (a place) or any row (a cut) |
| `scan.FINE` | every hundredth, from the 2nd to the 98th | **Picked:** how finely a place is put | Where a place ends up |
| `columns.ANGLES` | 30, 60, 120 and 150 degrees, then moved by 5 or 10 | **Picked:** how finely a scan looks between two columns | Which weighted sums and differences are first tried |
| Draws of signs | as many as show a chance under the round's share (239 for 12 kinds) | **Derived** from the level | How exactly the chance of the best of many offers is read, where the count of offers asks too much |
| A ridge of one millionth, and the sizes below which a column counts as nothing | | Numerical | Keep a fit from failing on columns that repeat each other |

Not constants, though they look like them: the count a step's chance is taken over (counted from the menu: the offers
of its kind and depth, and for a deeper column the ways a column can be joined once more, which is the number the
menu itself makes); how much a place must explain over a line, a joined column over its parts, and a Segment over the
plain effect of its columns (each is a gate of its own at the round's share); and the rule for Validation (a step is
kept unless its loss rises).

## Halved and doubled

`sensitivity.py`, on ticket 46's open plans at 1,200 rows with a number and a yes in 50% (50 planted tables, seeds 5646) and
120 made tables with nothing in them, half with two plain lines. These are tuning tables: the differences between rows
are what to read. "Caught" is by the loss on fresh rows. The full output is `sens/sens-out.txt`.

| Constant | Halved | As it is | Doubled | Tables of 50 that move by over 3 points | False finds in 60 and 60, halved; doubled |
|---|---|---|---|---|---|
| The level, 5% | 86.4 | 89.9 | 90.0 | 4; 3 | 0 and 0; 1 and 0 |
| The charge, 2 a constant | 89.5 | 89.9 | 89.9 | 3; 1 | 1 and 0; 1 and 0 |
| The fewest rows in a part, 40 | 89.9 | 89.9 | 89.5 | 0; 1 | 0 and 0; 1 and 0 |
| The places a scan tries, 9 | **84.4** (4) | 89.9 | 89.4 (19) | 12; 3 | 0 and 1; 0 and 0 |
| The step a place is moved by, a hundredth | 89.0 | 89.9 | 89.8 | 1; 1 | 0 and 0; 0 and 0 |
| The angles between two columns, 4 | 89.8 (2) | 89.9 | 89.6 (8) | 3; 1 | 0 and 0; 0 and 1 |
| Expected of the rarer outcome, 5 | 89.9 | 89.9 | 89.9 | 0; 0 | 0 and 0; 0 and 0 |
| The same where a yes is 10% or 2% | 62.5 | 63.2 | 61.0 | 7; 19 | 2 and 0; 1 and 1 |

- The mean doesn't hang on the picked numbers, but for how many places a scan tries: 4 are too few, and 19 gain nothing
  for twice the CPU.
- Halving the level costs 3.5, of which 3.4 is one table: a meter that fails on fresh rows only.
- Single tables hang on them more than the mean shows: every setting moves up to 4 of 50 tables by over 3 points, some by
  30 or more, and where a yes is rare the floor on the rarer outcome moves 7 and 19 of 50. Which model is served on one
  table can turn on how finely the search looks.
- False finds stay at 0 to 2 in 60 at every setting.

## What version 8 had, and what took its place

| Was | Picked how | Now |
|---|---|---|
| A place must explain 6 more than a line | From a simulation, rounded by eye | A place passes a gate of its own beside the column's line, with the noise read a Unit at a time, counted over the places and kinds a scan tries |
| A moved cut counts as 100 places | From a simulation, rounded up | The gate is asked about the cut as it was read, at one of the tenths; moving it afterwards to any row is a finer reading of the same choice |
| Nine ways a join, times the number Predictors | Counted by hand from the menu | Counted by the code from the menu |
| Validation must show a quarter of what Training promised | **By results:** a half had thrown out three right answers | Kept unless Validation's loss rises |
| A step Training is sure of at 1 in a million stays unless Validation falls 4 standard errors short | **By results, on one table** | The same rule as every step: kept unless the loss rises |
| Each further try in a round must gain 0.67, 1.15, 1.53 standard errors | Reasoned, never measured | No further bar. Every step tried has passed the round's gate, which is counted over all of them |
| The best 4 columns of a round are joined again, twice | Picked | The best column is joined again for as long as the best offer changes |
| At most 4 tries a round, and 8 offers fitted | Picked | The best step of each kind that passes |
| An offer within 10,000 times the gate is read by draws | Picked, for cost | An offer is read by draws where it would pass if it were the only one asked |
| A column of at most three joins; at most three columns part the rows; at most 16 flags together | Picked, for cost | None: section 11.4 |
