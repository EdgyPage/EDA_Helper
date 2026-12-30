# 46 · Harder tables, made to break the search

Type: research
Status: resolved
Blocked by: -

Design decisions · [D34](../decisions.md#d34---judged-against-a-naive-grid-search-not-against-a-fixed-number), [D57](../decisions.md#d57---harder-tables-and-some-kept-sealed)

## Question

On which tables does the one search fail, and is each failure the search's or the data's? 01's set was drawn before anyone had a search, and 03, 04, 28 and 32 were all chosen on it. A search can do well there by having learned it.

It touches no product code. The reading and the generator need nothing first. The scoring waits for 41's search.

## 1. Read first

A short cited report, papers before articles, in `research/05-harder-tables.md`:

- benchmarks built from known formulas: Friedman's three functions, and the symbolic regression sets (the Feynman equations, SRBench);
- effects that no column shows by itself: parity, and the epistasis generators made for genetics;
- how others search for the table that breaks a method, instead of listing tables by hand;
- queues and congestion (waiting time near full use), since a warehouse that backs up is what 0.7 is for;
- when a relation can't be told from a simpler one at a given number of rows and amount of noise.

## 2. What there is to start from

**Ours,** `tests/toolbox/adversarial_studies.py`: chains of one to three transforms, but always of one column. One to three breaks, four kinds of ratio, up to three kinds of store, one split inside another, and a ratio that bends in one kind of store.

**Codex's,** on `research/v07-transfer`, read and written again in our style (D47):

| Table | Where | What it adds |
|---|---|---|
| layered | `joint-search/loop/assignments.py` | A ratio's bend in half the stores and a line in the others, plus a bend in the load, plus a flag |
| hidden, moving, mask, units, drift, proxy, weak | the same | A slope that turns at the weekend in some stores, a bend at another place in each kind, missing values that mean something, repeated rows a Unit, a column that drifts and a new store, a near copy of a column, a weak second effect |
| parity, rare, order, meter, depth | `joint-search/loop/stress.py` | The five that look for a breaking point, below |
| switch, double, sparse, decoy, offgrid | `guided-search-research/research/wave_data.py` | Flags that switch the driver, one inside another, on 2% of rows, a decoy that turns after Validation, and a wave no transform of ours draws |
| opposed slopes by carrier | `freight_cases.py` | An effect that reverses by carrier, in steps that depend on each other |

**Where Codex's own search broke** (`joint-search/loop/stress-results.md`):

- *Parity:* two or three flags together decide the slope's direction and none does alone. It caught about 0, and 98.5 once the flags were given as one category.
- *A small group with its own driver:* at 1.5% of rows it caught 96.4 over all, while the group itself was predicted worse than by its average in 14 of 16 tables.
- *Column order:* the same table with its columns moved caught 82.6 instead of 96.4.
- *Six effects at once:* it caught 64.3 with four moves allowed, and 98.4 with eight.
- *A meter that fails* after it was learned from. Nothing in the earlier rows warns of it.

## 3. Make the harder ones

**Nested transforms** are the main gap. Ours chain steps on one column, and Codex's deepest is a ratio, then a bend, inside one kind of store. Neither puts a transform round a combination. Add, one, two and three levels deep:

- *round two columns:* the log of a ratio, then what is past a break; a queue whose load is volume over staff; the root of a product;
- *round a sum:* a bend in a weighted sum of two columns, that neither shows by itself;
- *a break that moves with another column:* the load tips over sooner when staff is short;
- *inside a Segment inside a Segment,* with another chain in each;
- *several at once:* two to six such effects in one table.

**Then the rest:** parity and small groups, a drifting column, a proxy that fails, missing values that mean something, columns that go together closely, errors with a long tail, a relation reversed by store, 20 to 100 Predictors that don't matter, and columns in another order. For number, yes/no (50%, 10%, 2%) and, where it can, three classes.

**A few must have nothing in them but look as if they do:** a break faked by an average over few rows, a curve faked by errors that spread, a Segment faked by store levels.

**Then search for the worst.** Change the size of the signal, the place of the break, the correlation and the share of rows by a set recipe, and keep the tables where the search falls furthest below what could be done.

## What makes a table fair

- **It can be done.** The true form, fitted on Training alone, catches at least 80% on fresh rows. A table where even that fails has too much noise or too few rows, and is reported as such and not as a miss.
- **It is what it says.** No simpler form in our dictionary comes within 0.98 of its true curve. Otherwise the search may rightly pick the simpler one.
- **Its truth is readable** as 01's is: the shape, breaks, Segments and curve, so that finding the right relation is scored beside predicting well.
- One condition changes at a time within a family, on the same draws, so that a failure has a cause.

## Sealed tables

Half of the families are **open:** anyone may tune on them. The other half are **sealed:** their plans are committed, but no search is run on them until 19. They are what tells a search that got better from one that learned the tables.

## Done when

- The report is written, and the generator and its tests are in the repo. Each plan passes the fairness checks, with the figures here.
- 41's search, frozen, Codex's loop and a strong naive grid (D34) run on the open tables, with the rules written before. The performance log ([45](45-a-performance-log-of-every-model.md)) holds every model.
- **Each failure has a place:** never proposed, proposed and not picked, picked and pruned, or right at first and failed later. Each names the ticket that should mend it, or says it can't be mended and what the Report should say then.
- At most 5% of the tables with nothing in them find something.
- What the search can't do goes to the user in plain words.

## Limits

At most 10,000 rows a table. Two processes, at the lowest priority, through `tools/side_by_side.py`.

## Comments

- 2026-12-30, building, **the rules, written before the check on seeds that start with 4646.** The reading is in
  [05](../research/05-harder-tables.md). The generator is `tests/toolbox/hard_studies.py`, beside 01's, with its forms in `nested_forms.py` and its
  checks in `hard_checks.py`. 01's file isn't touched, and `test_adversarial_tables_stay.py` pins one table of each of its 37 plans. Development used
  seeds that start with 46. No table of seed 4646 has been made.

  **What is checked.** 55 plans in 22 families, at 20% signal, with 1,200 and 5,000 Training rows, Validation and Confirmation 30% of that each, and 2,000 fresh rows. Targets: a number,
  a yes in 50%, 10% and 2%, and three classes. Errors that aren't normal are for a number alone. Ten tables a plan, on the same draws for every Target.

  1. **It can be done.** The true form's constants (each break, weight and slope) are fitted on Training alone. It is told which columns, steps and Segments
     there are. Classes are fitted by an ordered probit, which is how they were made. *Passes* where the median table catches at least 80%. The share of tables that do, and
     the lowest, are shown beside it. A cell that fails is reported as **too hard**, and a search isn't blamed for it.
  2. **It is what it says.** *Passes* where the median of the closest rival's correlation is at most 0.98, for each size. Rivals are fitted to the true curve with no errors and judged on fresh rows.
     - *Each relation by itself,* on the rows it holds for: itself with any one step left out, a tempting column in its place, and **the dictionary:** the log, root, square, inverse, and a bend or jump
       at every 5th percentile, of a column, and of a pair's ratio either way round, product, sum or difference. Up to two steps, and always fewer than the planted relation has. Lines in all its columns stand beside each rival.
     - *The whole:* without one of its relations, without its Segments, without its store levels.
     - A small group is judged on its own rows. Over all rows, leaving it out draws nearly the same curve, and that is the point of it.
     - Why each relation by itself: with six, a small change to one moves the whole curve by almost nothing.
  3. **A lookalike looks it, and isn't.** On 100 more tables a size, an ordinary test at 0.05, as a naive reader would run it.
     - *A bend by averages, a Segment by store levels:* a curve, or groups of stores with their own line, is "found" in at least half, and in no more than about 1 in 20 once the number of days, or the store levels, are in.
     - *A curve by errors that spread:* "found" in more than 1 in 20, the whole interval above it.
     - *Nothing:* the best single column, after counting the columns, in about 1 in 20 of plain tables. With 4 rows a Unit read as if they were separate, in more, the whole interval above it.

  **Open and sealed.** Families are paired by kind (nested, hidden, nothing) and by what makes them hard. One coin a pair, from seed 46, seals one. It was thrown before any search was run on any of them, and is in the code.
  A sealed plan is made only with `open_sealed=True`. The fairness check uses that. It fits the true form and rivals to the true curve, and no search or general model.

  | Kind | What makes it hard | Open | Sealed |
  |---|---|---|---|
  | Nested | one relation | rate | queue |
  | | a turning relation | product | crowding |
  | | a hidden break | moving break | sum |
  | | several relations | several at once | kinds inside kinds |
  | Hidden | no sign at the start | parity | small group |
  | | a category explains it | missing | reversed slopes |
  | | later rows differ | failing meter | drift |
  | | noise in the way | close columns | long tails |
  | | columns in the way | column order | idle columns |
  | Nothing | a false shape | a bend faked | a curve faked |
  | | a false find | a Segment faked | nothing |

  **Repaired in development,** each because a simpler form drew nearly the same curve: the log of a ratio alone is two logs added; the root of a product alone is within 0.985 of lines and a ratio; a bend in a ratio at its
  60th percentile is within 0.984 of the ratio; crowding was too gentle. Breaks went later, or the step was put round something it changes. Nothing was dropped.

  **Expected to fail,** from development: about ten cells with 1,200 rows and a yes in 2%, which is 24 yeses.

- 2026-12-30, building, **the fairness results.** Seeds that start with 4646, 526 jobs, none failed, one process. No plan, rule or figure of a table changed after the rules were written (`b9611d1f`).
  Afterwards only the words of a truth got clearer brackets, and every plan's table came out identical. The tables are in [46-tables](../research/46-tables/).

  **1. It can be done, in 487 of 496 cells.** Median percent caught by the fitted true form, the middle plan of each cell:

  | Training rows | Number | Yes in 50% | Yes in 10% | Yes in 2% | Three classes |
  |---|---|---|---|---|---|
  | 1,200 | 98.9 | 98.1 | 97.2 | 91.3 | 98.0 |
  | 5,000 | 99.8 | 99.5 | 99.4 | 98.0 | 99.5 |

  At 5,000 rows every plan passes for every Target. The lowest is "several at once, 6" with a yes in 2%, 88.
  **Too hard: nine cells, all 1,200 rows with a yes in 2%,** 24 yeses. A miss there says nothing about a search:

  | Plan | Median caught | Plan | Median caught |
  |---|---|---|---|
  | several at once, 6 | 41 | crowding, 2 deep | 76 |
  | parity, two numbers | 44 | a Segment faked, by store levels | 77 |
  | drift, and a new store | 57 | several at once, 4 | 79 |
  | missing, two meanings | 69 | moving break, by a rate | 74 |
  | kinds inside kinds, 3 deep | 74 | | |

  **Inside the small group the true form often fails too,** though it passes over all rows. Median caught on the group's own fresh rows, a number Target and then a yes in 10%:
  10%: 97 and 89 at 1,200 rows, 98 and 98 at 5,000. 3%: 86 and 51, then 93 and 86. 1.5%: 48 and -13, then 84 and 66. With a yes in 2%, only the group of 10% at 5,000 rows can be learned (89).
  So score a search inside the group only where these are at least 80.

  **2. It is what it says: every plan passes, at both sizes.** The closest are the root of a bend in a log ratio (0.978) and the working meter (0.976). In one table of 1,040 a rival came past 0.98.
  A rule of thumb from the report says 0.98 is about as close as 1,200 rows can tell apart, so on "rate" and "kinds inside kinds, 3 deep" the simpler shape is a fair find there. Judge those by percent caught.

  **3. Lookalikes look it, and aren't.** 100 tables each, 1,200 and then 5,000 rows, the share with the thing "found" at 0.05:

  | | Found by a naive test | Once what explains it is in |
  |---|---|---|
  | A bend, by averages | 100%, 100% | 6%, 8% (4 to 15) |
  | A curve, by errors that spread | 60%, 63% (53 to 72) | |
  | A Segment, by store levels | 100%, 100% | 6%, 3% |
  | Nothing, plain, columns counted | 3%, 4% | |
  | Nothing, 100 idle columns, counted | 3%, 6% | |
  | Nothing, 4 rows a Unit read as separate, counted | 34%, 31% (from 23 up) | |

  **4. The hunt for the worst table works on stand-ins:** a plain regression and a tree of depth 4, six open plans, 1,200 rows ([hunt.csv](../research/46-tables/hunt.csv)). It takes any search as a function of the Training and Validation rows.
  On "parity, two flags" the regression fell 112 points short and the tree 138. For the tree, the hunt's own figure was up to 47 points above the one on new seeds, so read only the second.
  One of its 12 hunts ended on settings that weren't fair on new seeds, and was left out. It hasn't been tried with the real search.

- 2026-12-30, **left for this ticket, once 41's search is frozen.** Status stays open.
  1. Write the scoring rules first: percent caught less the grid's, the shape, breaks and Segments, and where each failure happened.
  2. Run 41's search, Codex's loop and the strong naive grid on `open_plans()`, at 5,000 rows for every Target, then at 1,200 without the nine cells above. Use new seeds: 46 and 4646 are spent.
  3. Run `worst_tables(search, plans=..., seeds=..., new_seeds=...)` on the open plans that have something planted.
  4. False finds: "a bend faked", "a Segment faked", and 01's "nothing". The sealed half holds this set's own empty tables, so the 5% on those waits for 19.
  5. Leave the sealed families until 19.

  **What weakens this.**
  - The true form is told its columns, steps and Segments. A search has to find them, so 80% is what could be done and not what is likely.
  - Pairs were matched by judgement and not by a measured difficulty. The two halves came out alike for the true form (98% and 99% of cells pass). Whether they are for a search isn't known.
  - The person tuning can read the sealed plans in the code. The lock stops an accident, not a determined reader.
  - 0.98 is judged against our dictionary. A richer one could hold something closer.
  - A wave that no transform draws, one of Codex's tables, was left out: ticket 03 has measured one.
- 2026-12-30, maintainer, **checked.** Counted again from the raw results by separate code: 487 of 496 cells reach 80, the same nine don't, and the closest simpler form is 0.978. Three open plans written out by hand from their words (a moving break by a rate, one by staff, and parity of three flags) draw the generator's truth exactly. A separate
  fit of the first catches 99.0 at 1,200 rows, where the table here says 99.2. A sealed plan refuses to be drawn. The scripts stay on `research/v07-46-harder-tables`.
- 2026-12-30, maintainer: 41's search with 51's columns is the search to score, frozen as it stands on `research/v07-51-close-columns`. Its rules are written before the run, on seeds of its own (46 and 4646 are spent).

- 2026-12-30, scoring, **the protocol, written before the main run.** The Toolbox isn't changed. The scripts are in `46-scripts` (on branch `research/v07-46-scoring`): `hard.py` reads the open tables, `scored.py` one table with the search and its rivals, `trail.py` watches the search, `moved.py` moves its numbers,
  `hunting.py` hands it to `worst_tables`, `main46.py` the runs, `summary46.py` the tables, `check46.py` a second calculation. The rest are 51's and 41's, copied and unchanged. Watched and unwatched, the search served the same model with the same loss on 4 of 4 tables.
  Development used seeds that start with 4698 and 4699. No table of seed 4647 has been made. **No sealed plan is opened:** every table comes from `open_plans()`, or is 01's "nothing".

  **The search** is 51's "proven first" with its rules at the end: 1 standard error on the rows Training left out, 0.5 for the set, 1 for the ridge and the varying slopes, any gain over the average on Validation.
  *It can't read a missing value.* So on "missing" every method gets the same table, with a gap filled by Training's median and a yes/no column that says it was one. *It can't serve three classes.* They aren't scored.

  **Tables,** seeds that start with 4647, at the usual settings (20% signal), 2,000 fresh rows:
  - *Planted:* 25 plans, 9 families, a number and a yes in 50%, 10% and 2%, 5,000 and 1,200 Training rows, 3 each, without the cells marked too hard. A family's plans and all kinds of Target share one draw of columns and errors.
  - *Nothing planted:* 01's "nothing", 400 (100 a kind of Target, a sixth with 5,000 rows).
  - *Lookalikes:* "a bend faked" and "a Segment faked", 30 a kind of Target at 1,200 rows and 8 at 5,000. A line is true in both, so only a shape, ratio, split or varying slope is a false find.
  - No open plan has a small group, so there is none to score inside.

  **Rivals,** on the same rows and columns: the *fitted true form* (what could be caught), *Codex's loop* as written, and with its break places at 20, 40, 60, 80 and 90, and 55 for a ratio; a small boosting; a ridge. *The strong naive grid* takes over 100 seconds a table, so it runs on one table a plan, 5,000 rows, a number or a yes in 50% by turns.

  **A failure** is a table where the search catches over 10 points less than the fitted true form, and that form catches at least 80 there. Its place, the first that holds:
  1. *Right at first, failed later:* on the Training or the Validation rows it is short by at most a quarter of what it is short on fresh rows.
  2. *Picked and pruned:* something it had built (the one model with or without its ratio, the varying slopes, the whole tree, the pruned set, the ridge) catches at least half of what is missing.
  3. By the columns of each planted relation and of the Segments, read from the record. *Proposed:* both columns in a ratio on the short list, or a split tried on one because the slope of the other changes along it; for one column, a shape or a split. *Picked:* in the tree it grew. The table goes where most of the lost relations stopped, the earliest first:
     *never proposed*, or *proposed, not picked*, or *picked and pruned*.
  4. *Kept, drawn roughly:* a fifth place, needed in development. Every relation's columns are served, in a form too far from the true one. A split on one column of a product counts as proposing it, though no product is offered.

  **Then,** on tables of the same seed:
  - *A relation offered ready made:* for plans that need a column no move makes (a product, a sum, a difference, flags as one category), the search again with that column, or without the failing meter. 5,000 rows, a number and a yes in 50%, 3 each. It says whether a missing move is the whole cause.
  - *The worst tables:* `worst_tables`, 22 plans, 1,200 rows, a number or a yes in 50% by turns, 2 seeds to hunt and 4 new ones. Three plans are left out, since development caught next to nothing there already.
  - *Our own fixed numbers,* each alone, halved and doubled: places (12, 48), Units in a stretch and in a part, the trigger (10%, 40%), the charge (1, 4), columns tried for a split (3, 12), powers (4, 15), yeses (20, 80). Where the rule is the larger of two numbers, both move. 63 planted tables (13 with 5,000 rows, and a few with a yes in 2%) and 39 with nothing. 51's bars of 1.5 and 1 aren't in that list and aren't moved.

  **Marks.** Percent caught on fresh rows, paired by table, 95% bootstrap interval, all tables of one draw resampled together. *Matches:* wholly above -0.5. *Exceeds:* wholly above 0.
  1. It exceeds Codex's loop, as written and moved.
  2. It at least matches the strongest of the four grids on their part.
  3. It exceeds the boosting and the ridge.
  4. It catches at least 80 on average in each of the 9 families, at 5,000 rows with a number or a yes in 50%.
  5. Something is found in at most 5% of the 400 with nothing planted, the whole Wilson interval, and the same in each lookalike. With a line counted, shown apart.
  6. No fixed number, moved either way, gives a better search (interval wholly above 0).
  - Everything is given apart for a number and a yes in 50%, 10% and 2%, and by size. A miss is a miss. A better rule seen afterwards is a lead.

  **What is expected,** from 70 development tables: about 67 caught of a possible 97, 78 at 5,000 rows and 50 at 1,200, and about 25 points more than Codex's loop. Marks 1, 3 and 5 met. Mark 2 met or not shown. **Mark 4 missed** on parity and the failing meter. Three flags or two numbers together catch about 0: *never proposed*. A meter that dies at Validation leaves about 20: *right at first, failed later*.
  Products, sums and differences are stood in for by splits, 5 to 20 short. "Missing" and "column order" hold. Codex loses less than on its own tables when its places move, since these breaks weren't planted where it looks. Of our own numbers, the charge and the trigger are expected to matter most.

  **Limits.** The main run stops at 2.5 hours, the rest at 1.5, in a mixed order, so what is cut is cut evenly. A single plan has 3 tables a cell.

- 2026-12-30, scoring, **the results.** The Toolbox is unchanged, and no sealed plan was opened. 1,259 tables in 2 hours 5 minutes at two Idle processes, none failed. No rule, table or mark changed after the protocol (`57b5424b`).
  Tables: [scoring](../research/46-tables/scoring/), with `families.md`, `scored.md` (every rival by size and Target), `places.md`, `false-finds.md`, `worst.md`, `numbers.md`, `offered.md`, `performance.md` (the log summed up), `cost.md` and `after.md` (read afterwards).

  **In short.** The search catches 70 of a possible 97, against 45 for Codex's loop, 36 for a boosting and 36 for a ridge. With 5,000 rows and a number it's 86 for all plans together, and the middle table is at 96. It breaks where a relation joins columns in a way no move of ours makes, and on a column that stops working.

  **1. The marks.**

  | Mark | Result | |
  |---|---|---|
  | 1. Exceeds Codex's loop, as written and moved | +25.2 (21.2 to 29.4), +24.8 (20.6 to 29.0) on 585 | **met** |
  | 2. At least matches the strongest grid | -0.1 (-4.5 to +3.6) on 25 | **missed** |
  | 3. Exceeds the boosting and the ridge | +33.6 (29.1 to 38.3), +34.1 (30.7 to 37.5) | **met** |
  | 4. At least 80 in each family, 5,000 rows, a number or a yes in 50% | 7 of 9. Parity 48.9, failing meter 66.6 | **missed** |
  | 5. Something found in at most 5% with nothing planted | 6/400, 1.5% (0.7 to 3.2) | **met** |
  | The same, a bend faked and a Segment faked | 4/152, 2.6% (1.0 to 6.6), and 4/122, 3.3% (1.3 to 8.1) | **missed** by the interval |
  | 6. No number of ours, moved, gives a better search | a longer stretch: +0.3 (+0.0002 to +1.1) | **missed** by the letter, on one table |

  With a line counted, something is found in 27 of 400 empty tables, **6.8% (4.7 to 9.6)**. 51 had 4.3%.

  **2. By family,** all sizes and Targets, percent caught:

  | Family | Could be | Ours | Codex's | Its places moved | Boosting | Ridge | Failures |
  |---|---|---|---|---|---|---|---|
  | missing | 97.5 | 90.6 | 59.3 | 59.5 | 49.3 | 52.8 | 8 of 45 |
  | column order | 98.9 | 89.0 | 55.3 | 55.9 | 55.1 | 45.7 | 20 of 48 |
  | close columns | 98.5 | 86.1 | 71.3 | 72.6 | 44.0 | 63.0 | 14 of 48 |
  | moving break | 97.1 | 85.2 | 69.1 | 69.4 | 55.5 | 57.5 | 31 of 68 |
  | product | 98.5 | 78.3 | 60.9 | 61.0 | 59.2 | 52.8 | 54 of 72 |
  | rate | 97.4 | 77.9 | 43.6 | 43.4 | 33.0 | 29.3 | 32 of 70 |
  | several at once | 95.2 | 69.0 | 58.2 | 58.3 | 56.7 | 46.9 | 53 of 64 |
  | parity | 96.2 | 41.1 | -1.2 | -0.9 | -7.5 | -1.3 | 59 of 89 |
  | failing meter | 98.8 | 41.1 | 19.5 | 21.1 | 11.2 | 7.8 | 48 of 72 |

  - **Rows matter most.** At 5,000 rows a number fails in 16 of 75 tables, a yes in 2% in 51 of 73. At 1,200 rows it's 46 of 75, and 42 of 55.
  - Moving the columns changed nothing: "useful first" and "useful last" agree in every cell.
  - The grid ties because of one table, two numbers in parity (94.8 against -2.2). Without it ours is ahead of the same grid by 3.9 (0.9 to 8.0). That was read afterwards.

  **3. Where it breaks.** 319 failures in 576 fair tables: never proposed 158, kept but drawn roughly 72, proposed and not picked 33, picked and pruned 32, right at first and failed later 24.

  | What fails | Place | Mended by |
  |---|---|---|
  | **Three flags together, or two numbers together:** about 0 caught, 41 of 41 fair tables | never proposed: 36. A split is asked for on one column, or on one and one yes/no column | 14, a look two steps ahead; 08's median flags make two numbers into two flags, which are found |
  | **A product, a sum or a difference** (product, the gap, rate 3 deep, both joined moving breaks): 100 of 164 | drawn roughly 50, never proposed 27. Splits and ratios stand in for it | 07, by a move that joins two columns in more ways than a ratio |
  | **A second ratio in one table** (several at once): 53 of 64 | never proposed 42. One ratio a branch, so 1 of 42 answers with four or six effects had two | 07. 41 found no gain from more ratios, but none of its tables had two |
  | **A break that moves with a shift:** 16 of 23 | the Segments never proposed, 10 | 14 |
  | **Under 40 yeses:** 42 of 55 | never proposed 40. No ratio or split is asked for | can't be mended: say "too few yeses to look for more than lines" |
  | **A near copy that dies at Validation:** 20 of 24 | never proposed 11, failed later 6 | 15: search again without a column whose worth is gone on Validation |
  | **The same, dying on new rows:** 20 of 24 | right at first, failed later 18 | can't be mended. See below |
  | A right answer turned down at the end | picked and pruned, 32 over all plans | 15. It is the price of few false finds |
  | A missing value | the search can't read one, so we filled them | 06 |

  **A missing move is the whole cause.** With the column offered ready made, 5,000 rows, a number and a yes in 50%, 6 tables a plan:

  | Offered | From | To |
  |---|---|---|
  | three flags as one category; two numbers' median flags as one | -0.6; -1.0 | 99.1; 99.0 |
  | the product (1, 2 and 3 deep) | 85.0, 88.2, 83.0 | 98.3, 99.5, 98.3 |
  | the sum in a rate; busy share and rate added | 89.8; 90.7 | 96.6; 99.3 |
  | the difference; busy share less staff | 94.7; 95.2 | 98.4; 98.7 |
  | the table without its failing meter (from Validation; on fresh rows) | 58.0; 46.2 | 98.1; 98.1 |
  | the product, with four or six effects | 86.8; 85.1 | 89.9; 87.9, since the other ratio is still missing |

  **The meter.** When it died at Validation the search served the average in 9 of 24 tables (caught 0), a model that reads the meter in 10 (29), and one without it in 5 (94). So the check at the end noticed and had nothing to put in its place. *What a Report should say:* which one column the forecast leans on most, what it would catch without it, and that a forecast can't be trusted once that column changes.

  **4. The worst tables.** The hunt stopped at its time with 17 of 22 plans. Missing: product 1 deep, the break that moves with a shift, and several at once. All had 1,200 rows, and all but two of the 15 found had 10% signal. Four new seeds each, fair on all:

  | Plan | Turned to | Could be | Ours |
  |---|---|---|---|
  | a meter that fails on fresh rows, a number | breaks 30 points later, columns at 0.95 | 98.8 | -67.7 |
  | busy share less staff, a yes in 50% | breaks 30 points later, columns at 0.8 | 94.5 | -1.6 |
  | product, 3 deep, a yes in 50% | breaks 20 points later, columns at 0.5 | 90.3 | 5.4 |
  | the gap of two close columns, a number | breaks 30 points later | 97.5 | 18.4 |
  | flags that choose the driver, a yes in 50% | | 97.2 | 42.4 |

  Late breaks, a weak signal and few rows together are what break it. "Rate, 3 deep" and "failing meter, never" had no setting that stayed fair.

  **5. Our own fixed numbers,** each moved alone, 63 planted tables:

  | Number | Lower | Higher |
  |---|---|---|
  | places (12, 48) | +0.3 (-0.1 to 1.1) | +1.8 (-0.2 to 5.3) |
  | Units in a stretch (half, twice) | +0.3 (-0.1 to 1.1) | +0.3 (0.0 to 1.1) |
  | Units in a part (half, twice) | 0.0 | +0.8 (-2.2 to 4.5) |
  | the trigger (10%, 40%) | 0.0 | +1.5 (0.0 to 5.0) |
  | the charge (1, 4) | +0.1 (-0.8 to 1.5) | **-2.3 (-6.2 to 0.4)** |
  | columns tried for a split (3, 12) | 0.0 | 0.0 |
  | powers (4, 15) | -0.4 (-1.3 to 0.0) | 0.0 |
  | yeses (20, 80) | 0.0 | **-1.7 (-5.2 to 0.0)** |

  - **None was fitted to our tables** as far as this can tell: no move costs much, and most answers don't change at all (at most 10 of 63).
  - The gains of 0.8 to 1.8 are one table: two numbers in parity, where the trigger stood at 0.997 of its limit and any nudge opened it (-3 to 93). Without it they are +0.2, -0.8 and 0.0. That is luck at a limit and not a better number. Nothing was found in the 39 empty tables at any setting, too few to clear a looser trigger.
  - A higher charge or more yeses lose real Segments. *Codex's break places,* moved the same way, cost it nothing here (+0.4, -0.1 to +1.0), and up to 8 points on its own tables with breaks.

  **6. Checks.** `check46.py` shares no code with the summary and gives the same means, counts and failures, with intervals within 0.5. 20 tables drawn at random and run again were identical in every score. The unmoved search in the numbers' run gave the main run's answer on 63 of 63.

  **7. What weakens this.**
  - A plan has 3 tables a cell, and a family's tables share their columns and errors. The grid's part is 25 tables.
  - "Kept, drawn roughly" is a fifth place, and a place by columns is generous: a split on one column of a product counts as proposing it. 10 points is our line for a failure.
  - The hunt is 17 of 22 plans, one kind of Target each. The numbers' tables have few with a yes in 2%, so the count of yeses is hardly tested downward.
  - *The offered columns ran after the 1.5 hours,* for 12 minutes, because the hunt had used them up. They are in no mark.
  - 51's bars of 1.5 and 1 weren't moved. Three classes weren't scored, since the search can't serve them. The filled gaps are ours and not the search's.

  **For the user, in plain words.**
  1. If something only happens when three things coincide, the search finds nothing. That it never looked for such a thing should be said beside it.
  2. If what matters is a product, a sum or a difference of two columns, it finds a rough stand-in. Adding the column by hand mends it.
  3. If a forecast leans on one sensor and the sensor dies, the forecast is worse than a guess, and nothing in the older rows can warn of it.
  4. With fewer than 40 yeses, it looks only for simple lines.
- 2026-12-30, maintainer, **checked, and closed.** Computed again from the raw results by separate code: 70.0 caught of 97.4, 44.7 by Codex's loop, +25.2 over it, each family's figures, 319 failures in 576 fair tables, 6 and 27 finds of 400 with nothing planted, and 4 of 152 and 4 of 122 lookalikes. No script opens a sealed plan. [53](53-the-moves-the-search-lacks.md) measures the moves that are missing.
