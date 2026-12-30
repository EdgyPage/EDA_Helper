# 05: Harder tables, and what makes one fair

Research for ticket 46, 2026-12-30. Each claim is marked: **[read]** the page's own text, whole; **[part]** the
parts named in Sources, some through a summary of the text; **[abstract]** the abstract only; **[inferred]** my reasoning.

## In short

1. **A form is lost to a simpler one, not to noise alone.** So each table is judged by its nearest simpler form, on the rows it draws.
2. **Parity is the pure case of a hidden effect.** No column shows it, and a search that takes one step at a time has nothing to start from.
3. **A hard table is one where a method falls below another that can do it.** A low score alone may only be noise.
4. **Congestion gives forms worth nesting:** load over what is left of it, and output that rises, flattens and then falls as pickers fill the aisles.
5. **Idle columns belong in every set.** Every symbolic regression method tried in one study let some in.

## Benchmarks built from known formulas

- **Friedman's first function** is a sine of a product, a square, and two lines, with five or more idle columns beside them (1) [read].
  His second is the root of a sum of squares holding a product and an inverse (2) [read]. Both put a transform round a combination.
  *Build:* the root of a product, a bend in a sum, and two to six effects at once.
- **SRBench** holds 130 problems with a known form, at noise of 0, 0.001, 0.01 and 0.1 of the signal. The best method found 53% of the exact
  forms with no noise. Above 0.01, four others did better than it (3) [part]. Our tables have far more noise than that.
  *Build:* score the curve and the structure, not the exact formula.
- **The Feynman set** has 100 equations (4) [abstract]. A later study lists its faults: values drawn from ranges nobody would
  see, forms that can't be told apart over a narrow range, about a quarter of the problems duplicates, and no idle columns (5) [part].
  With 1 to 3 idle columns added, none of its methods left them all out (5) [part].
  *Build:* columns with a warehouse's names and scales, no near duplicates, 20 and 100 idle columns, and a check of each form on its own drawn rows.

## Effects no column shows by itself

- **GAMETES** makes genetic models that are *pure* (no column has an effect alone) and *strict* (no smaller group of the columns has
  one either). Its authors call them the worst case for finding a relation (6) [part].
- **Greedy trees** fail on the parity of two columns: every column looks equally useless, so the tree can grow very deep before it learns
  anything, though a tree of depth 2 is the answer. The same authors prove failures where some columns choose *which* other column
  counts (7) [part].
  *Build:* two and three flags that turn a slope; two numbers, each above or below its middle, that do; and two flags that
  together choose the driver. The tests hold that each is pure and strict.

## Searching for the table that breaks a method

- **DIGEN** made 40 tables by letting pairs of methods duel. A search changed the formula until one method did well and the other badly,
  and kept a varied set (8) [part]. It began from hundreds of thousands of formulas.
- **Instance spaces** place each dataset as a point, and show where the easy and hard ones lie. The authors look at whether a popular
  collection is varied enough (9) [abstract, cut short on the page].
- **Adaptive stress testing** looks for the *most likely* failure of a system seen only from outside, and a second form
  looks for failures one system has and another doesn't (10) [abstract].
- *Build:* a recipe that takes any search as a function. It looks for the largest gap between the search and the true form fitted on the same
  rows, only among tables that stay fair. Settings change one at a time, so a failure has a cause. Then the worst are drawn again on new seeds,
  since the worst of many tries is partly luck [inferred].

## Queues and congestion

- **Waiting** in a queue with several servers is governed by one over what is left of capacity, near full use, and has no exact general formula (11) [part].
  *Build:* a queue whose load is orders over staff, and one whose load has back orders in it too.
- **Pickers in narrow aisles** block each other. In a queueing model, throughput always rose by less than the number of pickers. In
  one example with fast movers kept together, the loss was about 16% with 5 pickers and 75% with 33, output was level from 21 to 25, and fell after that.
  The degree of congestion went with pickers per picking place (12) [part].
  *Build:* output as pickers times what crowding leaves, with crowding read from pickers over aisles. It turns down in the middle of the data.
- A paper on pick density and blocking in narrow aisles couldn't be opened, so nothing here rests on it.

## When a relation can't be told from a simpler one

- **There is a line past which no method can learn the true form.** It is well placed by comparing the true form with the simplest rival: what the rival
  misses, against the noise, for the number of rows, and what the extra constants cost. More rows move the line. Near it, predictions are at their worst (13) [part].
- **A limit is placed well** where the change is large and many rows lie near it. With a small change and few rows, its intervals can fall short (14) [part].
- **What that means for us** [inferred]. Take a signal of 20% and a rival at correlation 0.98. The rival misses 4% of the signal, so the log likelihood
  the true form gains, twice over, is about 0.01 a row: 12 at 1,200 rows and 50 at 5,000. One more constant costs the log of the rows, 7 and 8.5. **So 0.98
  is about the closest rival 1,200 rows can rule out,** and the ticket's limit is sensible for a number Target.
- **Yes/no Targets hold less.** Cut from the same number, a row tells about 64% as much with half a yes, 34% with a yes in 10% and
  12% with 2% [inferred, from the probit's information near a weak signal]. 1,200 rows with a yes in 2% are worth about 145 with a number, and
  rule out only distant rivals. Expect some tables to be too hard there, and say so.
  *Build:* every plan measured at both sizes and for each share of a yes.

## What the reading changed

| Before | Now |
|---|---|
| Parity of flags | Also of two numbers, and flags that choose the driver |
| Queue on one ratio | Also with a sum above the line, and crowding that turns output down |
| Look for the lowest score | Look for the largest gap below the fitted true form, then draw again |
| A form is unlike shorter chains | A form is unlike anything one operation simpler, lines in its columns included |
| Idle columns in one family | In every table, with 20 and 100 in their own family |

## What weakens this

- Most papers were read in part, by the sections that bear on a table. The proofs were not checked.
- The arithmetic on rows and rivals is a rule of thumb. The fairness check measures it.
- No source gives how often such relations occur in real warehouse records.

## Sources

1. scikit-learn, make_friedman1, after Friedman (1991) and Breiman (1996). scikit-learn.org/stable/modules/generated/sklearn.datasets.make_friedman1.html. Read whole. Friedman's paper itself wasn't opened.
2. scikit-learn, make_friedman2. scikit-learn.org/stable/modules/generated/sklearn.datasets.make_friedman2.html. Read whole.
3. La Cava and others (2021), Contemporary Symbolic Regression Methods and their Relative Performance. arxiv.org/abs/2107.14351. Part: how the problems are made, the definitions, the results with known forms.
4. Udrescu, Tegmark (2020), AI Feynman. arxiv.org/abs/1905.11481. Abstract.
5. Matsubara and others, Rethinking Symbolic Regression Datasets and Benchmarks. arxiv.org/abs/2206.10540. Part: section 3 and the results on idle columns.
6. Urbanowicz and others (2012), GAMETES. BioData Mining 5:16. pmc.ncbi.nlm.nih.gov/articles/PMC3605108. Part, through a summary of the full text.
7. Blanc and others (2021), Decision tree heuristics can fail, even in the smoothed setting. arxiv.org/abs/2107.00819. Part, through a summary of the full text.
8. Orzechowski, Moore (2021), Generative and reproducible benchmarks for comprehensive evaluation of machine learning classifiers. arxiv.org/abs/2107.06475. Part: how the tables were found, and the results.
9. Muñoz and others (2018), Instance spaces for machine learning classification. Machine Learning. Abstract, on the University of Melbourne's page.
10. Lee and others (2020), Adaptive Stress Testing. arxiv.org/abs/1811.02188. Abstract.
11. Larson, Odoni, Urban Operations Research, section 4.8.4. web.mit.edu/course/other/urban_or_book. Part, through a summary; its formulas are images.
12. Huber (2011), Throughput Analysis of Manual Order Picking Systems with Congestion Consideration. publikationen.bibliothek.kit.edu/1000024813. Part: sections 6.2.2, 6.2.3 and 6.2.12.
13. Fajardo-Fontiveros and others (2022), Fundamental limits to learning closed-form mathematical models from data. arxiv.org/abs/2204.02704. Part: the main text without its Methods.
14. Hansen (2000), Sample Splitting and Threshold Estimation. Econometrica 68(3). users.ssc.wisc.edu/~bhansen/papers/ecnmt_00.pdf. Part: the introduction, Theorem 1's reading and the simulations.

Left out because they couldn't be opened: Gue, Meller and Skufca on pick density, and Urbanowicz and others on the difficulty of epistatic models.
