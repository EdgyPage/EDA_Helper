# 32 · When does one model replace another

Type: research
Status: resolved
Blocked by: 04, 28

Design decisions · [D39](../decisions.md#d39---q4), [D40](../decisions.md#d40---q5)

## What to measure

On fresh assignments compare the existing ranking with mean squared error for numeric outcomes and Brier loss for Boolean probabilities. Include all-feature plain linear or logistic fits, the best current shared model, conditional transforms, partially pooled slopes and hard routing with the same eligible source information and fitting budget. Test local comparisons and full sets. Derive a practical improvement threshold relative to the incumbent, measure stability across internal resamples and test an override. Fix the protocol before the main run.

**Two findings pull apart, and this ticket settles them.** D39 prefers the simpler model where the gain is unsure. 04 found that a strict bar on Validation loses
1.3 points at 5,000 rows and 10.1 at 1,200, and spares under 1 false split in 100. Measure a strict bar, a loose one and a bar that depends on the rows, on the same tables,
and put the price of each in points caught and in false finds.

**The lean, by the user** ([D50](../decisions.md#d50---round-1-of-2026-12-29-and-what-moves-to-08)): towards the gain inside the search, and towards the simpler choice when the finished set meets the one-model rival. This ticket sets the numbers, and says what each lean costs.

**One rule for the whole search.** It is asked at every branch, of a term, a curve, a ratio and a split alike, and again of the whole set.

## Scope

It touches no product code, so it runs on a research branch before 0.6 is done. Its scripts start from 04's and 28's. Uses D32, D34 and D35. Preserve older rankings until the comparison supports a change. Hand the tested default and override semantics to 15 and 36.

## Done when

Report paired uncertainty, support, fit counts, Training gaps, complexity, sensitivity to units, split order and irrelevant predictors. Include rare outcomes, ties, no split and overlapping fitting samples. Respect Units and time. Measure false alarms, missed relationships and power. Keep Confirmation frozen. Report missed bars honestly. Do not tune the margin on public benchmarks or apply D34’s grid margin to individual replacements.

## Answer

**Inside the search, a challenger replaces the model now serving when it loses less on Validation at all. At the end, a rival replaces the simpler one only when its gain is over 1 standard error.** The same reading serves a term, curve, ratio and split alike:

1. The search's own test on Training must first ask for the challenger (03's, 04's and 28's gates and charges, as they are). Validation alone is not a gate.
2. Take the gain on the Validation rows the comparison is about, in log likelihood: squared error for a number, log loss for a yes/no Target. Sum it by Unit for its standard error.
3. **Inside: gain above 0. At the end: gain above 1 standard error,** for the held-back slopes against the one model, and for the set against both. A tie keeps the model in place.
4. A split is judged once, with all that is under it. Its children aren't each asked again.
5. No practical margin is needed on top. An override is a larger number of standard errors, or a percent of the loss.

**Something was found in 25 of 2,000 tables with nothing planted, 1.2% (0.8 to 1.8). Met.** It caught 81.5, against 49.4 for the plain reference and 70.0 for the one model.

**What each lean costs,** in points caught:

| | 1,200 rows | 5,000 rows | Finds in 100 tables with nothing planted |
|---|---|---|---|
| Inside: any gain, less a bar of 1.645 | **+4.6 (3.4 to 5.9)** | **+1.6 (0.8 to 2.6)** | 1.2 against 0.7 |
| End, the set must win by 1 standard error, less by anything | +0.6 (-0.7 to 2.1) | -0.1 (-0.4 to 0.1) | 1.2 against 2.4 |
| the same without a yes in 2% | **-1.3 (-2.1 to -0.6)** | -0.1 (-0.3 to 0.0) | |

So the lean to the gain inside is cheap and worth much. The lean to the simpler choice at the end costs about a point in small tables, nothing in large ones, and pays where a yes is rare.

**One miss.** The end rule passes its mark over all tables, but only thanks to tables with a yes in 2%. On the other 750 it is behind any gain by 0.4 (-0.8 to 0.0), so a match isn't shown there. And with 24 yeses in Training (2% of 1,200) no search beat the one model.

## Comments

- 2026-12-29, measuring, **the rules, the tables and the judging, written before the main run.** The Toolbox is not changed. The scripts are in `32-scripts` (on branch `research/v07-32-replacement`): `replacing.py`
  holds the rules, `search.py` the search that asks them, `main.py` the run and `summary.py` the tables. `shapes.py`, `segments.py`, `tables.py`, `evidence.py`, `ratios.py`, `order.py`, `made.py` and `rule.py` are 03's, 04's, 28's and 02's.
  Changed in them: names that `search.py` reads, 04's own advice that a store with under 8 rows isn't placed, and a second deal of Training and Validation. Development used seeds that start with 32. No table of seed 3232 has been made.

  **The search the question is asked in.** The simplest one that has every kind of comparison. Not 41's: no rounds, and the order is fixed.
  1. 03's shapes on the raw columns. Each shape is a challenger to the line it replaces, the clearest first.
  2. 28's gate and list. Its one ratio, with 03's shapes searched again beside it, is a challenger to step 1.
  3. 04's splits grown on Training. From the leaves up, each split is a challenger to its part's own one model.
  4. 03's shapes in each part left, each a challenger as in step 1.
  5. The end: the set against the one-model rivals, which are the model of steps 1 and 2, and 04's model whose slopes vary by category, held back. The plain reference, every column as a line, competes too.
  - *A term* is measured beside the search: four columns are kept back, and the one Training likes best is offered where a gate at 3% opens. One of them holds a line with 0.5% of the variance in tables made from 01's plans.

  **The evidence** on the rows the comparison is about: twice the log likelihood gained on Training and on Validation (for a number, squared error over the error variance), Validation's standard error by Unit, and the constants added, places counted. A tie keeps the incumbent.

  **The rules inside the search,** each run through the whole search on the same tables: *all* (Training alone decides); *any* gain on Validation; over *0.5*, *1* and *1.645* (*strict*) standard errors; *rows*, a bar that
  rises with Validation's Units, 1.645 times their number over 5,000; and *together 2* and *together ln*, Training's gain less 2 or ln(rows) a constant, and Validation's, above 0 together.

  **The rules at the end,** all read from the same search: over 0, 0.5, 1, 1.645 and 2.5 standard errors; over 0.5, 1 and 2% of the incumbent's loss, which is the practical margin; 1 standard error and 0.5% both. Each by log likelihood, and also
  by squared error or Brier loss, and by today's ranking (median error, or AUC). The one model stands unless a rival clears the bar. The set must clear it against both one-model rivals.

  **What is expected to win, fixed now: any gain inside the search, and over 1 standard error at the end.** From development (980 tables): inside, *strict* lost 3.7 to 3.8 points to *any*, and *all* 1.4 to 1.7.
  At the end any gain found something in 26 of 320 tables with nothing planted, 24 of them the held-back slopes and not a split. 1 standard error found something in 3 and cost no points. 0.5 for the set with 1 for the held-back slopes did as well (83.3 against 82.9 caught, 4 finds) and is shown beside it.
  Today's ranking lost 3.9 points and found something in 72. All of it is in [development.md](../research/32-tables/development.md).

  **The tables,** seeds that start with 3232, 4,368 in all, 1,200 and 5,000 Training rows, Validation a third of that, 4,000 fresh rows. Targets: a number, and a yes in 50%, 10% and 2%.
  - *Planted:* 25 plans, 5 tables a plan, type and size (1,000): 6 curves and breaks, 3 ratios, 11 with rows that need several models, 2 where held-back slopes should win, 3 with lines only. A signal of 20%.
  - *Nothing planted:* 250 a type and size (2,000), 60 more with 4 rows a Unit (480), 30 more with 5 more columns (120).
  - *Eight of the plans again:* a signal of 5% (192), 4 rows a Unit (192), 5 columns the Target doesn't follow (96), and Training and Validation dealt three ways (288).

  **How it is judged.** Percent caught on fresh rows, paired by table, 95% bootstrap interval. As in D34, a rule *matches* another where the interval of the difference is wholly above -0.5, and *exceeds* it where it is wholly above 0.
  1. *Honesty.* The strategy that serves in the end holds a shape, a ratio, a split or slopes that vary in at most 5% of tables with nothing planted: **met** where the whole Wilson interval is, over the 2,000. Each type and size is shown. Anything taken anywhere in the search, even if dropped at the end, is shown beside it. The term's own finds are shown apart.
  2. *Inside:* any gain exceeds *strict*, and at least matches each other rule.
  3. *At the end:* 1 standard error at least matches any gain, with fewer false finds.
  4. *The price of each lean* is given either way, by size and type, in points and in finds a hundred tables.
  5. The search under the rule exceeds the plain reference and the one model, over all planted tables.
  - A miss is reported as a miss. If another rule does better than the one fixed here, that is said, and it is a lead until fresh tables confirm it.
  - Shown and not judged: each comparison alone, a child against the model that serves its parent, stability over the three deals, agreement of the standard error with a bootstrap of Units, the gap from Training to Validation, sizes, support and fits.

  **What it can't decide:** a single plan has 5 tables a type and size, a lead only. Not measured: boosting and other models that can't be read, rows split by time, missing values, Targets of several classes, real data, and the order of the moves, which is 41's.

- 2026-12-29, **the results.** The Toolbox is unchanged. The main run took 4,368 Studies in three hours at two Idle processes. None failed, and no rule, table or mark changed after it was written (`bb452063`). Tables: [judged.md](../research/32-tables/judged.md) holds every
  figure below by size and type, [main.md](../research/32-tables/main.md) every rule, and [check.md](../research/32-tables/check.md) a second calculation from the raw results with none of the same code. It gives the same means and counts, and intervals within 0.1. 24 Studies run again were identical in every value.

  **1. The marks.**

  | Mark | Result | |
  |---|---|---|
  | Something found in at most 5% of tables with nothing planted | 25/2,000, 1.2% (0.8 to 1.8). No type and size above 2.0% (upper end 4.6) | **met** |
  | Any gain inside exceeds 1.645 | +3.1 (2.4 to 3.9) | **met** |
  | and at least matches the others | all +1.2, 0.5 errors +0.5, 1 error +1.3: exceeds. Together 2 +0.1 (-0.2 to 0.4), together ln +0.4 (-0.05 to 0.9), rows +0.05 (-0.1 to 0.2): matches | **met** |
  | 1 standard error at the end at least matches any gain, with fewer finds | +1.3 (0.2 to 2.7), 25 finds against 150 | **met over all tables, not without a yes in 2%** |
  | Exceeds the plain reference and the one model | +32.1 (30.2 to 34.0), +11.4 (10.0 to 12.8) | **met over all tables, not at 1,200 rows with a yes in 2%** (one model: -1.6, -5.3 to 1.6) |

  Most tables are ties: every median is 0. Against 1.645 inside, 154 tables were better by over half a point and 53 worse.

  **2. Inside the search: any gain, less a bar of 1.645,** 125 tables each:

  | | Number | A yes in 50% | 10% | 2% |
  |---|---|---|---|---|
  | 1,200 rows | +5.0 (3.1 to 7.2) | +5.8 (3.1 to 8.5) | +5.0 (2.8 to 7.7) | +2.5 (0.2 to 5.6) |
  | 5,000 rows | 0.0 (-0.6 to 0.6) | +0.5 (-0.2 to 1.3) | +1.0 (-0.3 to 2.4) | +5.1 (2.2 to 8.2) |

  - So the bar matters where evidence is thin: few rows, or few yeses. This agrees with what 04 found.
  - **Validation can't be dropped.** Letting Training decide alone took something in 14.0% of tables with nothing planted (12.5 to 15.5) and lost 1.2 points. Any gain took something anywhere in 2.2% (1.6 to 2.9), 1.645 in 0.1%.
  - **A bar that depends on the rows** gained nothing (+0.05 for the fixed rule), so the simpler one stands.
  - **Adding Training's gain to Validation's,** less 2 a constant, did better at 1,200 rows (0.5, 0.0 to 1.0) and worse at 5,000 (0.7, 0.3 to 1.1), and took something in 6.8% of tables with nothing planted. Not taken.
  - *Each comparison alone:* any gain keeps 85 to 92% of what is truly better, for every kind of move, and turns away 69 to 90% of the ratios, curves and splits that are worse. For a term it is weaker: it kept 19 of 36 worse ones.

  **3. At the end.** By the search with any gain inside:

  | The bar for the set, and for held-back slopes | Caught | Found, nothing planted |
  |---|---|---|
  | 0 and 0 | 80.2 | 150, 7.5%: **over the limit** |
  | 0 and 1 | 81.2 | 47, 2.4% |
  | 0.5 and 1 | 81.7 | 26, 1.3% |
  | **1 and 1, the fixed rule** | **81.5** | **25, 1.2%** |
  | 1.645 and 1.645 | 80.4 | 9, 0.4% |
  | Today's ranking (AUC, or the median error) | 77.0 | 457, 22.9% |

  - **The false finds are the held-back slopes and not the splits:** 167 of the tables with nothing planted were served by them under any gain, 12 by a split. So their bar matters more than the set's.
  - **A lead: 0.5 for the set and 1 for the held-back slopes.** It is ahead of the fixed rule by 0.2 over all (-0.1 to 0.5, not decided) and by 0.45 without a yes in 2% (0.1 to 0.8), with one more find. It was shown beside the rule and not fixed as the winner, so it needs fresh tables.
  - 1.645 at the end costs 1.0 (0.5 to 1.6).
  - **A practical margin** adds nothing: 1 standard error and 0.5% together caught the same 81.5. By itself, 1% did nearly as well (-0.3, -0.7 to 0.1) and 2% worse (-0.6, -1.1 to -0.2). A percent of the loss also means something else at each signal and share of a yes.
  - **The loss.** For a number, squared error is the rule. For yes/no Targets log loss is ahead of Brier by 0.5 (-0.1 to 1.1), and shown so with a yes in 10% (+1.0, 0.5 to 1.7). Today's ranking loses 4.5 points (3.1 to 6.1) against the rule and finds something in over a fifth of empty tables. **It shouldn't choose the set.** It can still be reported.

  **4. A child isn't asked again.** Giving each child that loses by itself back to the one model cost 1.9 points at 1,200 rows (0.8 to 3.2) and 0.2 at 5,000 (0.0 to 0.5). Its few Validation rows say less than the whole split's. This compares a child with the one model, in tables where the set served.

  **5. Other tables.**
  - *4 rows a Unit,* nothing planted: 10 of 480, 2.1% (1.1 to 3.8). Taken anywhere 3.5%, whose upper end, 5.6, is over the limit.
  - *5 more columns that don't matter:* 1 of 120 found. Against 1.645 inside +2.6 at 1,200 rows (-1.0 to 6.6) and +0.5 at 5,000 (0.0 to 1.2).
  - *A signal of 5%:* any gain inside is ahead of 1.645 by 2.7 and 3.8. At 1,200 rows the rule caught only 26.5.
  - *A term,* gate at 3%, taken by any gain: 12 of 2,000. With it, something is found in 37, 1.8% (1.3 to 2.5), or taken anywhere in 68, 3.4% (2.7 to 4.3).

  **6. Stability, support and size.**
  - Training and Validation dealt three ways: the same strategy in 71 of 96 tables, 74%. With no bar at the end 61%. With 1.645 inside 67%, and its points swing more (4.0 against 2.4).
  - A bootstrap of Units says the same as the standard error in 98.8% of 3,345 comparisons, 1 error being 84% of resamples. So the formula is enough.
  - The set served in 232 of 1,000 planted tables, with 2.0 to 2.9 parts and 8 to 12 constants against the one model's 3 to 8. Its smallest part held a median of 182 to 1,628 rows. Its loss on Validation is 0.3 to 3.7% above Training's, but for a yes in 2% at 1,200 rows, 68%, on 2 tables.
  - All eight rules together took about 300 fits a planted table and 86 an empty one. The rule adds no fits.

  **7. What weakens this.**
  - The search here is the parts in one fixed order, with no rounds, and 28's ratio at the first branch only. 41's search asks more often, so its count of false finds must be taken again.
  - The pooled gain at the end rests on few tables: at 1,200 rows with a yes in 2% the held-back slopes explode, and the bar stops them. A floor on the number of yeses would do the same more directly. *Not measured.*
  - The plans are 01's and 04's, and the rules were chosen on them, though on other seeds. A single plan has 40 tables.
  - Not measured: boosting and other models that can't be read, a Split by time, missing values, classes, real data, the order of splits, and rivals with the same fitting budget. The user's override was tried only as other bars.

  **8. What the next tickets should know.**
  - **41:** use any gain inside and 1 standard error at the end. Keep each gate on Training, since without Validation 14% of empty tables take something, and Validation alone wasn't tried. The budget left: 1.2% of empty tables served a find, 2.2% took one anywhere, 3.4% with a term. Try 0.5 for the set beside 1: the evidence kept
    for each table lets both be read from one run. Don't ask children again. Add a floor of yeses, and start with 24 in Training being too few and 100 enough (5,000 rows at 2%, +12.8 over the one model).
  - **13 and 14:** prune by any gain, from the outermost splits back. This is 04's step 6 as it was.
  - **15:** the one model stands first. Held-back slopes replace it over 1 standard error, and the set replaces both over 1. This answers 04's advice to ask more of the held-back model. Choose by log likelihood and not by today's ranking.
  - **07:** the chosen ratio, with the shapes searched again beside it, replaces the shapes alone on any gain.
  - **31:** keep each comparison's gain, standard error, Units, constants and Training gain. Every rule here is read from those.
  - **36:** an override is a number of standard errors or a percent of the loss, recorded with the set. Cost wasn't measured.

  **For the user:** nothing is blocked. One thing to know: leaning to the simpler choice at the end costs about 1.3 points in tables of 1,200 rows (where a yes isn't rare), and next to nothing at 5,000.
