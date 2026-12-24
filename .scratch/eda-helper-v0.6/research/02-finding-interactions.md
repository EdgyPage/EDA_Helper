# 02: Finding interactions no main effect points to

Research for [02](../issues/02-finding-interactions.md), 2026-12-23, against the Toolbox at `8b59d26`.
Scripts and outputs are in `research/02/` on branch `research/v06-02-finding-interactions` and stay there
(they break ruff rules). Each claim is marked **code** (read in the Toolbox),
**measured** (this ticket's runs), **source** (a paper or its authors' own page, linked at the end) or
**inferred**. Rates carry their count and a Wilson 95% interval. Every table is synthetic.

## In short

**Recommendation.** Keep FAST and stop asking for a main effect. Change three things around it:

1. **Drop the main-effect rule.** It hides 25 of 30 planted number pairs that FAST ranks in its top 10
   every time (measured, 50 Predictors). It also doesn't do what it says: for a yes/no Target every
   number passes it, and for a number Target every yes/no column does (a fault, below).
2. **Have FAST read a leaner additive fit**, only of the Predictors shown to have a main effect. At 200
   Predictors its top 10 then held the planted pair in 20 of 20 tables, against 12 of 20 as built.
3. **Add a pair scan as a second source**, with a shuffle test over every pair at once. It sees category
   pairs FAST misses, and gives one honest p-value for "is there any interaction here".

Don't use 0.5's interaction information test to propose pairs. It is honest for what 0.5 uses it for, a
Predictor with no effect of its own. Between two Predictors that each have a plain, separate effect it
reports an interaction in 200 of 200 tables.

**What it costs.** Seconds: FAST ranks every pair in 0.3, 4.4 and 19 s at 50, 200 and 500 Predictors,
and the scan's test takes 2, 15 and 70 s. FAST already scores every pair, so dropping the rule adds no
time. It adds no Validation test either, since the top 10 stays 10.

**What it still misses.**

- **The Validation test is now the narrow gate.** Given the right pair among 10 candidates, the
  Toolbox's own test kept it in 4 of 30 tables where it explains 1% of the variance, and 23 of 30 at 3%
  (2,000 Validation rows). Better finding alone won't put weak pairs in a model. That is ticket 10's.
- Pairs worth about 0.3% of the variance at 5,000 rows, by every method.
- Three-way interactions with no pair inside them, past about 50 Predictors.

## The methods compared

| Method | Sees a pair with no main effect? | Are false finds bounded? | At this map's size | Verdict |
|---|---|---|---|---|
| FAST, the ranking step of GA2M | Yes. It scores all pairs on what the additive fit leaves | No test of its own. The paper lets the later model filter false pairs (source 1) | 19 s at 500 | **Keep, without the rule** |
| Pair scan with shuffled residuals (below) | Yes, any shape its bins can show | Yes, over all pairs, except where misses spread unevenly | 70 s at 500 with 99 copies | **Add** |
| Interaction information, shuffling one Predictor (0.5) | Yes, but weaker for numbers | Only for a Predictor with no effect of its own | About 90 min at 200, 12 h at 500 | Keep for the record only |
| Paths in boosted trees | No: 0 of 280 | No | Free, the fit exists | Keep as a minor source |
| RuleFit | Only through the trees that make its rules | A null by refitting the model on made-up data (source 2) | One lasso | Keep as is |
| Friedman's H | Only what the fitted model learned | The same refits | Many predictions a pair, then refits | Not for search |
| Hierarchical lasso | Weakly: it leans to main effects by design | Not a test | No implementation in the allowed libraries | No |
| All-pairs lasso | Yes | Not a test | 4.6 GiB of products at 500 Predictors by 5,000 rows | No |
| Genetics' screen, then test (BOOST) | Yes, all pairs | Bonferroni over all pairs | Built for three-level columns | Its shape is what the scan borrows |

## Evidence

### Do real interactions obey heredity?

*Strong* heredity says an interaction is real only if both its Predictors have a main effect. *Weak*
asks for one. Mostly they do, but not always:

- **Designed experiments.** In 263 responses from 134 papers, of the active interactions 65% had both
  main effects active, 30% one and 5% none (standard error 3 points) (source 3, the authors' slides).
  They quote an earlier study of 113 factorial data sets: an interaction was active in 33% of pairs with
  both main effects active, 4.5% with one and 0.48% with none (source 3; the study itself, source 4, is
  closed, and I read only its abstract).
- **Yeast genes.** Of 225 pairs found by a two-step search, 67% had a second member that a one-at-a-time
  scan would have missed (source 5). That search starts from a main effect, and its authors say pairs with
  two small effects remain a challenge, so it can't count them.
- **Type 1 diabetes.** 91 of 789 selected pairs had no significant single effect (source 6, a preprint).

Two cautions (inferred). Experimenters choose factors they expect to matter, so the 5% may be low for
columns gathered for other reasons. And the odds a given pair interacts really are far lower without
main effects, so the rule is sensible as an *order to try things in*, which fits D03. It is wrong as a
wall. There are also many more such pairs: with 5 real main effects among 200 Predictors, 18,915 of the
19,900 pairs have none.

The hierarchical lasso's authors show the same trade. Where the truth has only interactions, the lasso
over all pairs finds more of them; where main effects matter, the hierarchy predicts better (source 7).

### Today's rule doesn't do what it says

**Code.** `_supported_predictors_of` passes a Predictor when any interval from the test grid leaves out
0. The grid includes the F-test of two variances, whose "no difference" value is 1, not 0. So whenever
that test runs, the Predictor passes.

**Measured**, with the Toolbox's own functions on pure noise, 100 tables (`check_rule.py`):

| Target | Noise Predictor | Passes the rule |
|---|---|---|
| number | number | 3/100 = 0.03 (0.01 to 0.09) |
| number | yes/no | **100/100 (0.96 to 1.00)** |
| number | five levels | 6/100 = 0.06 (0.03 to 0.13) |
| yes/no | number | **100/100 (0.96 to 1.00)** |
| yes/no | yes/no | 0/100 (0.00 to 0.04) |
| yes/no | five levels | 0/100 (0.00 to 0.04) |

So the rule bites on numbers and wider categories for a number Target, and on category pairs for a
yes/no one. Dropping the rule removes the fault with it.

### Finding a planted pair

5,000 rows, a pair with no main effect beside five Predictors that have one, 30 tables a cell at 50
Predictors and 20 at 200 (`finding.py`). "Share" is the share of the Target's variance the pair explains.
The first four columns are tables with the pair in the method's top 10.

| Pair, Predictors, share | FAST as built | Scan | Information | Trees | Scan, p <= 0.05 over all pairs | Passes today's rule |
|---|---|---|---|---|---|---|
| number x number, 50, 1% | 30/30 | 30/30 | 21/30 | 0/30 | 28/30 | 5/30 |
| number x number, 50, 0.3% | 19/30 | 15/30 | 3/30 | 0/30 | 4/30 | 3/30 |
| number x yes/no, 50, 1% | 30/30 | 30/30 | 11/30 | 0/30 | 30/30 | 30/30, by the fault |
| number x yes/no, 50, 0.3% | 20/30 | 28/30 | 0/30 | 0/30 | 8/30 | 30/30, by the fault |
| category x category, 50, 1% | 10/30 | 30/30 | not usable | 0/30 | 29/30 | 2/30 |
| category x category, 50, 0.3% | 3/30 | 16/30 | not usable | 0/30 | 2/30 | 7/30 |
| number x number, yes/no Target, 50, 1% | 29/30 | 28/30 | 29/30 | 0/30 | 20/30 | 30/30, by the fault |
| number x number, yes/no Target, 50, 0.3% | 11/30 | 4/30 | 5/30 | 0/30 | 0/30 | 30/30, by the fault |
| number x number, 200, 1% | 12/20 | 20/20 | 12/20 | 0/20 | 17/20 | not run |
| number x number, 200, 0.3% | 1/20 | 5/20 | 0/20 | 0/20 | 0/20 | not run |

Intervals are wide: 30/30 is 0.89 to 1.00, 20/30 is 0.49 to 0.81, 12/20 is 0.39 to 0.78, 0/30 is 0.00 to
0.11. All are in `out_finding_summary.txt`.

- **FAST and the scan complement each other.** FAST tries one cut on each Predictor. That suits a
  number, but a category's levels have no order to cut (code: they take the order of their codes).
- **FAST weakens at 200 Predictors because of its additive fit**, 16 bins for every Predictor, some 3,200
  means from 5,000 rows. With the fit limited to supported Predictors its top 10 went from 12/20 to 20/20
  at 1%, and 1/20 to 6/20 at 0.3% (`followup.py`, asked after seeing the table above, so exploratory). The
  paper reports the same direction: accuracy drops as pairs approach the number of rows (source 1).
- **Raw interaction information can't rank pairs.** It grows with the number of cells. A 6-level category
  pair that says *nothing* made its top 10 in 92/100 tables (0.85 to 0.96), hence "not usable" above.
- **Boosted trees never found it.** A tree splits first where a single Predictor helps. FAST's paper and
  BOOST's make the same point about trees (sources 1, 6). RuleFit's rules come from those trees, so I
  infer the same blindness.
- **Naming the pair helps boosting too.** At a 5% share, boosting explained 0.255 of held-out variance
  alone and 0.283 with the pair's product as a column, better in 10 of 10 tables. At 1% it was 0.255
  against 0.261, better in 9 of 10 (`worth.py`).

### Is the shuffle test honest?

Tables with **no** interaction: 2,000 rows, 20 Predictors, 99 copies, 200 tables a row, p <= 0.05
(`false_finds.py`). The first column is 0.5's test of one Predictor, through the Toolbox's own functions.
The second is the scan's chance of finding *any* pair among 190.

| What the table holds | 0.5's information test | Pair scan |
|---|---|---|
| nothing | 0.03 (0.01 to 0.06) | 0.05 (0.02 to 0.08) |
| nothing, very skewed numbers and Target | 0.04 (0.02 to 0.08) | 0.05 (0.03 to 0.09) |
| nothing, categories of 40 and 60 levels | 0.03 (0.01 to 0.06) | 0.05 (0.02 to 0.08) |
| a noise copy (r 0.7) of a Predictor with an effect | 0.05 (0.02 to 0.08) | 0.02 (0.01 to 0.05) |
| the tested one has an effect, the rest are noise | 0.07 (0.04 to 0.11) | 0.05 (0.03 to 0.09) |
| a weak effect beside a strong one | 0.08 (0.05 to 0.13) | 0.05 (0.02 to 0.08) |
| **both have effects, simply added** | **1.00 (0.98 to 1.00)** | 0.02 (0.01 to 0.05) |
| both, correlated at 0.7 | 0.09 (0.06 to 0.14) | 0.04 (0.02 to 0.08) |
| curved effects, correlated at 0.9 | 0.07 (0.04 to 0.11) | 0.04 (0.02 to 0.07) |
| 60 levels tied to a real one | 0.00 (0.00 to 0.02) | 0.04 (0.02 to 0.07) |
| both have effects, very skewed misses | **1.00 (0.98 to 1.00)** | 0.04 (0.02 to 0.07) |
| both have effects, misses spread wider as one grows | **1.00 (0.98 to 1.00)** | **0.18 (0.13 to 0.23)** |
| yes/no Target, both have effects | **0.87 (0.81 to 0.91)** | 0.03 (0.01 to 0.06) |
| rare yes/no Target, both have effects | 0.03 (0.01 to 0.06) | 0.02 (0.01 to 0.05) |

**Many pairs** don't break either test. In the planted tables above, the scan called some *other* pair real in
10/240 = 0.04 (0.02 to 0.08) at 1,225 pairs and 2/40 = 0.05 (0.01 to 0.17) at 19,900. In 0.5's test
 the best partner is chosen again in every copy, so the search is
part of what is tested (code), and the noise rows hold. **Skew and many levels** don't either.

**Main effects do.** The shuffle breaks the Predictor's link to everything, so it asks "does this
Predictor matter at all?", not "do these two interact?". And the measure isn't zero for two separate
effects: once one is known, less is left unexplained, so the other tells more. Correlation pulls the other
way, which hides the fault at 0.7 and would hide real pairs too (inferred). The literature agrees that no
exact shuffle test of an interaction exists in general once there are main effects (source 8), and that
some interaction statistics in genetics respond to main effects, above all between linked genes (source 9).

**For 0.5 this is narrow.** The record calls a Predictor interaction-only only when it shows no relation of
its own (code), the rows where the test holds. The exposed case is a weak effect the grid misses beside a
strong one: 0.08 (0.05 to 0.13), possibly a little high. Its wording, "together it showed more than the sum
of what each shows alone", is true, but isn't the same as an interaction.

### The pair scan

An additive fit first: means in 16 bins of each supported Predictor, or a logistic fit for a class. Then
each pair is a small table (quarters of a number, a category's 7 commonest levels and the rest), and its
score is how much the residuals vary between cells beyond rows and columns. One matrix product scores every
pair. The null shuffles the residuals over the rows, or draws a class again from its fitted chances, and
keeps the largest score of all pairs, so the count of pairs is inside the test. This is RuleFit's authors'
own null (source 2) with a cheap table in place of a refitted model, and BOOST's shape.

It is approximate, not exact. It failed where one Predictor also changes the *spread* of the misses. That
is common in process data, so its p-value should be called a screen's, with Validation deciding. Ranking
the residuals first didn't cure it (0.12, 0.08 to 0.17) and harmed the skewed case (0.09, 0.06 to 0.14).

### What dropping the rule costs in false finds

At a plain 0.05 with no correction, noise would give about 61 false pairs of 1,225 at 50 Predictors, 995 of
19,900 at 200 and 6,238 of 124,750 at 500 (arithmetic). Nothing here works that way. FAST ranks on Training
alone, and Validation rows, which took no part, test only the 10 that go forward. So Benjamini-Hochberg over
those 10 is the right count whether they came from 1,000 pairs or 100,000.

**Measured** (`false_keeps.py`, no interaction in the data, FAST's top 10 through the Toolbox's Validation
test): with every pair allowed, any false keep in 0/60 tables at 50 Predictors and 0/40 at 200, together
0/100 (0.00 to 0.04). With today's rule, the same.

The real cost is **places**: more noise pairs compete for 10 slots. That is why the finding table matters
more than the false-find one, and why the second change above comes with the first.

## Columns, Targets and higher orders

- **Numbers, categories, yes/no:** both sources take all three (measured). A missing value can be a bin of
  its own, as FAST does now (code). Levels past the commonest are pooled, so a pair that lives in rare
  levels is missed.
- **Targets of several classes:** today no pair is screened at all: FAST stops with a warning, and the
  Validation test needs a number or yes/no Target (code). The scan extends by scoring each class against
  the rest and adding the scores, at about one pass a class (inferred, not built). The Validation test
  would need a several-class form.
- **Rows that share a Unit:** the scan must shuffle whole Units, as `shuffle_test` can (code). Not measured.
- **Three at once:** there are 19,600 triples at 50 Predictors, 1.3 million at 200 and 20.7 million at 500.
  Scoring all of them costs about one pair scan a bin of each Predictor, so it is feasible at 50 and not
  at 500 (inferred). A cheaper step is to try a third Predictor only with pairs already found. That
  is heredity again, and misses a triple with no pair inside it. I would leave triples out of 0.6.

## Where the pairs enter the search

Nothing new is needed after the screen. The path exists (code): the screen runs in the `models` step, its
candidates are tested on Validation, those kept become Proposals, and the search's `interactions` stage
tries 0, 10 or 25 of them beside the other options, before the `predictors` stage.

1. **Training.** Make the lean additive fit once. FAST and the scan each rank every pair, with no rule. The
   scan's p-value over all pairs goes in the screen's table.
2. **The 10 places.** Take them from the two rankings in turn, a pair found by both counted once. Show
   whether each has a main effect as a fact beside it, never as a filter.
3. **Validation.** The present paired test, Benjamini-Hochberg over the tests made. The table says how many
   pairs were scored, so a reader sees that 10 came from 19,900.
4. **The stage.** As now, and the choice is scored once on Confirmation, which chooses nothing.
5. **The record.** An interaction-only finding may point to the same pair, but never adds one after the
   search. That keeps the rule that rounds only shrink.

A caution (inferred): Validation is read at step 3, again at step 4 and again for the final pick, so the
kept pair's gain is somewhat flattering. Confirmation is the honest figure, and the one to report.

## Cost

One thread, 5,000 rows, a machine shared with other work, so upper bounds (`cost.py`).

| | 50 | 200 | 500 |
|---|---|---|---|
| Pairs | 1,225 | 19,900 | 124,750 |
| Lean additive fit | 0.2 s | 0.8 s | 1.9 s |
| FAST, every pair | 0.3 s | 4.4 s | 19 s |
| Pair scan, 99 copies | 2 s | 15 s | 70 s |
| 0.5's information test, for every Predictor | 1 min | 90 min | 12 h |
| Pair scan's table | 4 MiB | 15 MiB | 38 MiB |
| Validation tests | 10 pairs | 10 pairs | 10 pairs |

The last time row is one Predictor timed and multiplied up, for number Predictors. The scan's time grows
with rows and with the square of the Predictors. At 20,000 rows and 500 Predictors expect about 5 minutes
and, built in blocks of rows, well inside 1 GB (inferred). FAST reads up to 200,000 rows today; there the
scan should read a stated sample.

## What I could not determine

- **How often real process data has pairs with no main effect.** The evidence is from experiments and
  genetics.
- **What a pair is worth to the final pick.** I measured finding and keeping, not the whole search's loss on
  Confirmation. Ticket 06 is placed to.
- **How to split the 10 places** between FAST and the scan. Taking turns is a guess.
- **A cure for uneven spread** in the scan's p-value. Dividing each cell by its own spread is the obvious
  try.
- **Power for other shapes:** only products, opposite slopes and random category tables were planted, with
  balanced columns and independent Predictors.
- **Rows that share a Unit**, for either test, and 0.5's false finds past 20 Predictors.

## How the runs were judged

The rules are at the top of `02/methods.py`, set before any judged run: p <= 0.05, a top 10, honest where the
interval reaches 0.05 or lower. Departures from the plan:

- A 5-table trial showed the scan needed a log-odds fit for classes. I added it, then judged on new seeds.
- Several runs took longer than a minute (the two false-find runs 3 and 10 minutes), and short check scripts overlapped a run for a
  moment, so its timings are rough.
- `followup.py` was written after seeing the main results.

Python 3.13, numpy 2.1.3, scipy 1.14.1, scikit-learn 1.5.2.

## Sources

Read in full or in the parts cited, unless noted.

1. Lou, Caruana, Gehrke and Hooker, 2013, GA2M and FAST:
   <https://www.cs.cornell.edu/~yinlou/papers/lou-kdd13.pdf>. Its maintained form, InterpretML, picks a number
   of pairs automatically and its page states no main-effect requirement:
   <https://interpret.ml/docs/python/api/ExplainableBoostingRegressor.html>
2. Friedman and Popescu, 2008, RuleFit and H, sections 8.1 to 8.3: <https://arxiv.org/pdf/0811.1679>
3. Ockuly, Weese, Smucker, Edwards and Chang, a meta-analysis of response surface experiments. The
   authors' slides, not the paper:
   <https://weeseml.github.io/A_Meta_Analysis_of_Response_Surface_Designs.pdf>
4. Li, Sudarsanam and Frey, 2006. Abstract only: <https://doi.org/10.1002/cplx.20123>
5. Brem, Storey, Whittle and Kruglyak, 2005: <https://pmc.ncbi.nlm.nih.gov/articles/PMC1409747/>
6. Wan and others, 2010, BOOST. The preprint: <https://arxiv.org/pdf/1001.5130>
7. Bien, Taylor and Tibshirani, 2013, section 5.1: <https://arxiv.org/pdf/1205.5050>
8. Buzkova, Lumley and Rice, 2011: <https://pmc.ncbi.nlm.nih.gov/articles/PMC2904826/>
9. Ueki and Cordell, 2012: <https://pmc.ncbi.nlm.nih.gov/articles/PMC3320596/>
