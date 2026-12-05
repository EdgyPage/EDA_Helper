# Finding interactions

Type: grilling
Status: resolved
Release: 0.3
Blocked by: 06, 21

## Question

How are interactions found and made without enumerating every pair? The shape is settled in
[The 0.2 themes](01-the-0.2-themes.md) (Q32). Settle the binning for screening, the FAST score and
its cost at 40 Predictors and a million rows, the heredity rule, how tree-found pairs and RuleFit
rules join the candidates, the top-k default and its widening, which feature each pair becomes
(product, ratio, difference, within-group deviation, a rule's indicator) and by which column
types, how each is tested once on Validation, and its Lineage entry and Report wording. Where a
pair's interaction is a Segment's story instead, say how the two meet.

## Answer

Resolved 2026-12-05 by grilling (round 8, `.scratch/eda-helper-v0.2/round-8.md`, Q1 to Q8): the user answered "all as you said", so every recommendation is the decision. A screen warns and never refuses.

### Q1 - The screen: FAST, its bins and its cost

FAST (Lou, Caruana, Gehrke and Hooker 2013) on a 200,000-row Training sample:
- **Bins:** each Predictor in at most 16 bins: number columns at their quantiles, categories as their 15 most common levels and one for the rest, a missing value as its own bin.
- **What is scored:** what the Predictors' main effects leave of the Target (each Predictor's bin means, fitted together by a few rounds of backfitting); for a yes/no Target, the 0/1 Target less its fitted chance.
- **The score:** for each pair, how much a 2-by-2 split of the pair's grid (one cut on each Predictor) reduces what is left, found from one 16-by-16 table of sums per pair.
- **Cost:** one pass over the sample per pair, O(sample x pairs), and a small table each: at 40 Predictors, 780 pairs, about a minute. The Run plan states it (06's stated cost).

### Q2 - Heredity

Weak (b): at least one of the pair's two Predictors must have a main effect. Every pair is screened (it is cheap), but a pair becomes a candidate only when at least one of its two Predictors has a main effect whose interval leaves out 0 in the grid. Strong heredity misses the common case of a factor that matters only in one group; none lets noise pairs through at a million rows.

### Q3 - Tree-found pairs and RuleFit rules

Three sources feed one list of candidates:
- **FAST's pairs**, as Q1 and Q2 say;
- **tree pairs:** v1's shallow tree's split pairs, plus gradient boosting's: each pair of Predictors split one below the other in its trees, weighted by the gain of the lower split, read from the model already fitted;
- **RuleFit rules:** the paths of at most 2 conditions in the gradient boosting fit already made (no new trees), each a 0/1 rule ("items over 6 and site is north"), fitted by an L1 model on the 200,000-row sample; its 10 strongest rules join.

A pair found by more than one source is listed once, with each source named.

### Q4 - How many candidates, and the setting

Each Target's candidates are ranked by FAST score (a tree pair or rule without one goes last, by its own weight), and the top 10 are made. `suite.interactions: 10`, from 0 (off) to 50, with 11's memory warning past 25. `suite.search: "overnight"` widens it to 25. The Report lists every candidate screened, with its score and sources, in a Data packet table.

### Q5 - Which feature each pair becomes

By the two columns' types:
- **number x number:** the product, each column first less its Training median, so the main effects stay readable; also the ratio, only when both are above 0 on every Training row.
- **number x category (or yes/no):** the number's slope in each level (the number times each level's 0/1 column, the 9 most common levels and one for the rest), and the row's deviation from its level's Training mean (27's group aggregate).
- **category x category:** the combined category ("north | weekend"), its 15 most common combinations and one for the rest, target-encoded past 50 levels (27's threshold).
- **a rule:** its 0/1 column.

Dates enter only through the number and category columns 27 already makes of them.

### Q6 - The test on Validation, and how a kept one is recorded

Each made feature joins the explanatory model beside its two main effects, fitted on Training. Its gain is the change in the Validation score, with a Unit-resampled interval on the same resamples as the plain fit (a paired interval). The candidates are one Benjamini-Hochberg family. A feature is kept when its gain's interval leaves out 0 after that adjustment.
- **Kept:** a Proposal, accepted by `accept_all`, that writes the feature into the Run file's `combinations`. That section gains the operations "slope by level", "deviation from group" and "combined", so a rerun makes it the same way and there is one way to make a combination. Lineage gets the step, the screen's rank, the Validation gain with its interval, the candidates table as its Artifact, and the Decision.
- **The model suite:** the kept features form one more Predictor-list variant, "with interactions", under 23's rules: kept only if it beats the plain fit on Validation, and confirmed once on the Confirmation part beside the plain fit.
- **The Model card** lists each interaction feature a model used.

### Q7 - The Report's wording

In business units first, inside the claim's interval and n: "At the north site, each extra item adds $14 to order_value, against $9 elsewhere (a difference of $5, 95% interval $3 to $7, on 200,000 Validation rows)." Never "drives" or "causes"; it is exploratory, chosen on Training's screen and tested once on Validation. A guide entry each for FAST, heredity and RuleFit, and one for interaction features.

### Q8 - When an interaction is a Segment's story

The Segments step reads the best model with its kept interactions. For each Segment found, its table gains one column: its median miss without the kept interactions, beside its median miss with them. Where the gap is larger than its interval, the Report says "this Segment's larger misses mostly go away once the interaction between site and items is in the model", and the Segment's Lead points to the interaction.

Ticket 25 (the guided search) is unblocked by this answer.
