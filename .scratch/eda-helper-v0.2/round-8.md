# Round 8: finding interactions, and a claim's test and p-value

Questions for tickets 26 and 47, both 0.3. Each has a recommendation. Answer "all else as you
said" to take every recommendation you don't name. Ticket 25, the guided search, waits for 26
and comes in the next round.

"Don't refuse ever" holds: a screen warns and never refuses.

## 26 - Finding interactions (0.3)

Facts:
- The 0.2 themes (01, Q32) settled the shape: screen, then make only the winners, with FAST on
  binned Predictors, heredity, tree-found pairs and RuleFit rules; the top ten pairs by default,
  widened by budget; each made into a product, ratio or within-group feature, tested once on
  Validation, and recorded in Lineage and on the Model card.
- v1's shallow tree (depth 3) already lists the pairs it splits on one below the other
  (`suite_models.py`, `split_pairs`), and explore shows them as "combination candidates"
  (`steps_explore._combination_artifacts`), marked where the Run file already combines them.
- The Run file's `combinations` already makes new Predictors: "ratio" or "difference" of two
  columns, "product" or "sum" of two or more (`run_file.py:55`).
- `two_way_anova:<first>:<second>:interaction` tests a named pair of categories
  (`suite_tests.py`).
- Ticket 27 already makes a row's deviation from its group's mean over a Grouping column.
- 23's search makes Predictor-list variants (full, pruned, elastic net's, and the Markov
  blanket from 21), each kept only if it beats the plain fit on Validation, at most 12 per model.
- scikit-learn has no RuleFit; it can be built from gradient boosting's own trees and an L1 fit.

❓ **Q1 - The screen: FAST, its bins and its cost:**

➡️ FAST (Lou, Caruana, Gehrke and Hooker 2013) on a 200,000-row Training sample:
- **Bins:** each Predictor in at most 16 bins: number columns at their quantiles, categories as
  their 15 most common levels and one for the rest, a missing value as its own bin.
- **What is scored:** what the Predictors' main effects leave of the Target (each Predictor's
  bin means, fitted together by a few rounds of backfitting); for a yes/no Target, the 0/1
  Target less its fitted chance.
- **The score:** for each pair, how much a 2-by-2 split of the pair's grid (one cut on each
  Predictor) reduces what is left, found from one 16-by-16 table of sums per pair.
- **Cost:** one pass over the sample per pair, O(sample × pairs), and a small table each: at 40
  Predictors, 780 pairs, about a minute. The Run plan states it (06's stated cost).

❓ **Q2 - Heredity:**
- (a) strong: both Predictors must have a main effect;
- (b) weak: at least one must;
- (c) none.

➡️ (b). Every pair is screened (it's cheap), but a pair becomes a candidate only when at least
one of its two Predictors has a main effect whose interval leaves out 0 in the grid. (a) misses
the common case of a factor that matters only in one group; (c) lets noise pairs through at a
million rows.

❓ **Q3 - Tree-found pairs and RuleFit rules:**

➡️ Three sources feed one list of candidates:
- **FAST's pairs**, as Q1 and Q2 say;
- **tree pairs:** v1's shallow tree's split pairs, plus gradient boosting's: each pair of
  Predictors split one below the other in its trees, weighted by the gain of the lower split,
  read from the model already fitted;
- **RuleFit rules:** the paths of at most 2 conditions in the gradient boosting fit already
  made (no new trees), each a 0/1 rule ("items over 6 and site is north"), fitted by an L1
  model on the 200,000-row sample; its 10 strongest rules join.

A pair found by more than one source is listed once, with each source named.

❓ **Q4 - How many candidates, and the setting:**

➡️ Each Target's candidates are ranked by FAST score (a tree pair or rule without one goes
last, by its own weight), and the top 10 are made. `suite.interactions: 10`, from 0 (off) to 50,
with 11's memory warning past 25. `suite.search: "overnight"` widens it to 25. The Report lists
every candidate screened, with its score and sources, in a Data packet table.

❓ **Q5 - Which feature each pair becomes:**

➡️ By the two columns' types:
- **number × number:** the product, each column first less its Training median, so the main
  effects stay readable; also the ratio, only when both are above 0 on every Training row.
- **number × category (or yes/no):** the number's slope in each level (the number times each
  level's 0/1 column, the 9 most common levels and one for the rest), and the row's deviation
  from its level's Training mean (27's group aggregate).
- **category × category:** the combined category ("north | weekend"), its 15 most common
  combinations and one for the rest, target-encoded past 50 levels (27's threshold).
- **a rule:** its 0/1 column.

Dates enter only through the number and category columns 27 already makes of them.

❓ **Q6 - The test on Validation, and how a kept one is recorded:**

➡️ Each made feature joins the explanatory model beside its two main effects, fitted on
Training. Its gain is the change in the Validation score, with a Unit-resampled interval on the
same resamples as the plain fit (a paired interval). The candidates are one Benjamini-Hochberg
family. A feature is kept when its gain's interval leaves out 0 after that adjustment.
- **Kept:** a Proposal, accepted by `accept_all`, that writes the feature into the Run file's
  `combinations`. That section gains the operations "slope by level", "deviation from group"
  and "combined", so a rerun makes it the same way and there is one way to make a combination.
  Lineage gets the step, the screen's rank, the Validation gain with its interval, the
  candidates table as its Artifact, and the Decision.
- **The model suite:** the kept features form one more Predictor-list variant, "with
  interactions", under 23's rules: kept only if it beats the plain fit on Validation, and
  confirmed once on the Confirmation part beside the plain fit.
- **The Model card** lists each interaction feature a model used.

❓ **Q7 - The Report's wording:**

➡️ In business units first, inside the claim's interval and n: "At the north site, each extra
item adds $14 to order_value, against $9 elsewhere (a difference of $5, 95% interval $3 to $7,
on 200,000 Validation rows)." Never "drives" or "causes"; it is exploratory, chosen on
Training's screen and tested once on Validation. A guide entry each for FAST, heredity and
RuleFit, and one for interaction features.

❓ **Q8 - When an interaction is a Segment's story:**

➡️ The Segments step reads the best model with its kept interactions. For each Segment found,
its table gains one column: its median miss without the kept interactions, beside its median
miss with them. Where the gap is larger than its interval, the Report says "this Segment's
larger misses mostly go away once the interaction between site and items is in the model", and
the Segment's Lead points to the interaction.

## 47 - A claim's test and p-value (0.3)

Facts:
- `Claim` (`records.py:180`) has an estimate, interval, n, effect sizes, assumptions and
  `primary`, but no test name and no p-value.
- `LedgerEntry` (`records.py:153`), one row of the Report's Test ledger per test the run made,
  already holds `method`, `p_value`, `adjusted_p_value` and `family` ("declared", by Holm, or
  "exploratory", by Benjamini-Hochberg), and the Test ledger shows both p-values.
- The guide entries for Holm and Benjamini-Hochberg promise a claim sentence that no Report
  writes today: "(95% interval $9.50 to $26.50, n = 1,200; p = 0.004, 0.012 after Holm's
  adjustment over 3 declared hypotheses)" (`docs/guide/holm.md`), and "p = 0.003, 0.04 after
  Benjamini-Hochberg over 40 findings" (`docs/guide/benjamini-hochberg.md`).
- 32 adds permutation importance and 34 the cost at a threshold, each with an interval and no
  test; 36 (0.4) reads each claim's interval and the level it's judged at.

❓ **Q9 - How a claim records its test:**
- (a) `Claim` gains `test`, `p_value`, `adjusted_p_value` and `family`, copied from the test;
- (b) `Claim` gains one field, `ledger_id`, naming its Test ledger row, which already holds
  them.

➡️ (b). The p-values live in one place, the ledger, so a claim and its ledger row can't
disagree. The level a claim is judged at follows from the row's family (5% for exploratory,
Holm's level for declared), which is what 36 reads.

❓ **Q10 - Which claims carry one:**

➡️ Every claim that comes from a hypothesis test: the grid's, the declared hypotheses' and their
Confirmation checks, Segments' found p-values, period tests, and 26's interaction gains. A
measure with only an interval (a model's score, permutation importance, cost at a threshold,
conformal coverage, a capability index) carries none, and neither does effects' graph check,
which judges a strength against its threshold and gives no p-value at size: its interval is the
evidence, and the Report shows no p-value for it.

❓ **Q11 - Where and how the Report shows it:**

➡️ After the interval and n, in the guide entries' form: "(95% interval $9.50 to $26.50, n =
1,200; p = 0.004, 0.012 after Holm's adjustment over 3 declared hypotheses)". An exploratory
claim says "after Benjamini-Hochberg over 140 tests". Below 0.001, "p < 0.001". The size in
business units still leads the sentence, the p-value comes last, and no word judges it
("significant" stays banned). The claim links its Test ledger row.

❓ **Q12 - Source lines (ticket 14):**

➡️ A graph drawn for a claim names the claim's test and its Test ledger row in its Source line
(and the SVG's `<desc>`), with no p-value on the graph itself, so a graph stays about sizes.

❓ **Q13 - The guide's promise until 0.3:** the Holm and Benjamini-Hochberg entries describe a
claim sentence the Report doesn't write yet.
- (a) change both entries now (v1) to say the Test ledger shows the p-value and the adjusted
  one, and give the claim sentence back to them when 47 is built;
- (b) leave them until 0.3.

➡️ (a). A guide entry says what the code does, today. It's a two-sentence fix on dev.

## Graduating from the fog

- **The guided search (25):** unblocked once these are answered; its round follows.
- **The 0.3 build map:** cut once 25 is answered and 47 resolves, as 0.2's was.
