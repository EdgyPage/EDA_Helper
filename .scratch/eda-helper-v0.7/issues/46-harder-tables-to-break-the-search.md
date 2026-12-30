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
