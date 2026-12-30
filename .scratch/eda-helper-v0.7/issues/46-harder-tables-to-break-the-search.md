# 46 · Harder tables, made to break the search

Type: research
Status: open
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
