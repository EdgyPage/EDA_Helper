# 51 · Real, wide data: columns that repeat each other

Type: research
Status: open
Blocked by: 41

Design decisions · [D34](../decisions.md#d34---judged-against-a-naive-grid-search-not-against-a-fixed-number), [D58](../decisions.md#d58---recursion-pays-a-little-and-the-search-fails-on-wide-real-data)

## Question

How does a branch find its own model where columns go together, so that the search is never clearly worse than a plain model held back with a ridge?

[41](41-the-one-search-measured-whole.md) lost to a plain model on both public tables in 20 of 20 repeats. On Wisconsin's 30 columns, which repeat each other, its loss was 0.103 against 0.021, and the one model kept no column in 45 of 50 fits. 03 keeps a line only where its own slope is proven beside
all the others, and where two columns say the same, neither is. Codex's loop starts from a model on every column and adds to it, and had 0.021.

It touches no product code. **10 and 15 wait for it,** since they would build the rule that failed.

## Compare

As the model a branch starts from and adds to:

- 03's rule as it is;
- **a ridge on every column as the floor,** with shapes, breaks, ratios and splits added for what it misses, and kept by 32's rule;
- 03's rule with the ridge as the plain reference at the end (41's lead: Wisconsin fell to 0.0212 and the made tables didn't change);
- groups of columns that go together kept or dropped as one, with one of them named to stand for it.

**What a person reads matters as much.** A ridge on 30 columns is an equation, and a long one. For each, say how many columns the model reads, and whether the search can shorten it at no loss.

**And whether a line needs proof.** 41 served something in 1.3% of tables with nothing planted, and a line or more in about 5.8%. Measure the 5% limit with lines counted, and what holding to it costs.

## Tables

- 01's plans, on fresh seeds: no worse than 41's search there (D34's -0.5).
- 46's open family *close columns*, and 01's plans with each planted column given one, three and ten near copies, at correlations of 0.5, 0.8, 0.95 and 0.99.
- Tables with nothing planted, whose columns go together.
- **Real data that ships with the libraries we have,** nothing downloaded: develop on diabetes and Wisconsin, already seen. Then, once and at the end, `fair`, `randhie` (a sample of 10,000 rows), `anes96`, `star98` and `modechoice` of statsmodels. Name their Targets and columns before any is opened. `modechoice`'s four rows a traveller are one Unit.

## Rivals

The plain model on the same rows, a ridge, today's Toolbox search at its defaults, a boosting, Codex's loop.

## Done when

- The rules were committed before the main run, on seeds of its own.
- On every real table the readable search is no worse than the plain model by over 1% of its loss, or the miss is here with why.
- On made tables it at least matches 41's.
- The rule is written as steps for 10 and 15.
- At most 5% of tables with nothing planted find something, lines counted apart.

## Limits

At most 10,000 rows. Two processes, at the lowest priority, through `tools/side_by_side.py`.

## Comments
