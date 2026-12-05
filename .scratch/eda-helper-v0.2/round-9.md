# Round 9: the guided search

Questions for ticket 25 (0.3), and for ticket 49 (0.2), asked by the user mid-round. Each has a recommendation. Answer "all else as you said" to take
every recommendation you don't name. Once these are answered, every 0.3 decision is made and its
build map can be cut.

"Don't refuse ever" holds: a screen warns and never refuses.

## 25 - A guided search (0.3)

Facts:
- **The shape** (01, Q31): stages in a fixed order through transforms, interactions, selection
  or representation, augmentation and models; each stage chosen on Validation with a cheap
  stand-in model, then frozen, so the fits add rather than multiply; successive halving on the
  shortlist; a budget the Run summary's cost model turns into fits per stage, shown in the Run
  plan as a Search plan; the overnight sweep is the same search with a bigger budget.
- **23 settled the variants and the Run file:**
  - the variants: class weights and a prior shift for rare classes; Predictor lists (full,
    pruned, elastic net's, the Markov blanket); reductions (cluster means, PCA or FAMD, PLS or
    LDA's projection); target encoding at 50 levels; 28's missing-value fills; no row selection
    unless named;
  - `suite.search` is "default" (at most 12 variants per model per Target), "off" or
    "overnight", and `suite.pin` fixes a model's variant;
  - the chosen variant is confirmed once on Confirmation beside the plain fit.
- **26 settled the interactions:** a top 10, from 0 to 50, widened to 25 overnight.
- **27's rote features:** some on by default, some proposed.
- **11's settings:** a vetted range per model setting.
- **07's time estimate:** a range from the Study's last 3 runs' seconds per unit, or "can't
  estimate yet" on a first run, with each step's share of the work shown instead.
- **v1 already resumes a run** from each step's Checkpoint, matched by fingerprint.
- **scikit-learn's halving search:** it is still experimental (it needs an `enable_halving_search_cv`
  import) and scores by cross-validation, not by the Split's Validation part.

❓ **Q1 - One search, or two:** 23's variant search and this guided search overlap.

➡️ One. The guided search is the engine behind `suite.search`:
- "off" is the plain fit;
- "default" is the guided search at the default budget (Q4);
- "overnight" is the same search at the overnight budget.

`suite.pin` still fixes a model's choices, and that model skips every stage. 23's cap of 12
variants per model becomes the default budget's job.

❓ **Q2 - The stages, in order, and what each may try:**

➡️ Each stage reads the columns the one before it chose, so the costliest choice (the models)
comes last:
1. **Missing values:** 28's fill choices.
2. **Rote features:** 27's proposed features, on or off as a block per column type.
3. **Interactions:** none, the top 10, or the top 25 (26).
4. **Predictors:** full, pruned, elastic net's or the Markov blanket, each with or without its
   reduction (23 and 24), and target encoding at 50 levels or at 10.
5. **Class balance**, for a class Target whose smallest class is under 20%: none, balanced
   weights with a prior shift, or the sample that keeps every rare-class row (22 and 23);
   SMOTE only when named.
6. **Models and settings:** every model the run may fit, each over its settings' vetted
   ranges (11), by successive halving (Q4).

❓ **Q3 - The stand-in models, and when a stage is checked again:**

➡️ Two stand-ins, since the choices that help a straight-line model and a tree differ:
- **straight-line models** (the GLMs, the SVMs, kNN, naive Bayes, LDA and QDA, networks): the
  Target type's explanatory model (OLS, Logit, multinomial Logit, ordered Logit or Poisson);
- **trees** (trees, forests, boosting): histogram gradient boosting with fixed settings (100
  trees, depth 6).

Each stage is scored on a 50,000-row Training sample against the full Validation part, with
an interval. Each stand-in picks its family's choice, and the two families may differ.
Afterwards, the 3 best models check the runner-up of stages 3 and 4 once with themselves, since
those choices depend most on the model. That is 2 fits each, and the change is kept only if
its interval leaves out 0.

❓ **Q4 - Successive halving:**

➡️ The Toolbox's own, not scikit-learn's, scored on Validation:
- every candidate (a model at one point of its settings' range) is fitted on 25,000 Training
  rows;
- the best third go on to 75,000 rows, and the best third of those to 200,000 (the cap);
- each rung is scored on a 50,000-row Validation sample, and the last rung on the full part.

A candidate whose fit at 200,000 rows would take more than the budget has left is dropped
before it starts, with a warning naming it.

❓ **Q5 - The budget, and its Run file form:**

➡️ `suite.budget`: a time ("45 minutes", "2 hours") or "overnight" (8 hours). With no budget,
"default" spends about what 23's 12-variant cap would have.
- **The Search plan:** the budget becomes units through 07's seconds per unit, split over the
  stages by their stated costs. The Run plan shows the Search plan before anything runs: each
  stage's options and fits, and its estimated minutes.
- **A first run,** with no seconds per unit: the budget is read as fits (60 for "default", 600
  for "overnight"), and the Search plan says so.
- **Running past the budget:** the search stops at the end of the stage it is in, and the
  Report says which stages were cut.

❓ **Q6 - Stopping and resuming:**

➡️ Each stage's options, scores and choice are a Checkpoint, matched by fingerprint as v1's
steps are. A stopped search resumes at the first unfinished stage, and inside the halving, at
the unfinished rung, keeping every fit already made. A changed Run file entry starts again from
the first stage it feeds. Time already spent counts against the budget.

❓ **Q7 - How the Report shows the path:**

➡️ A section, "The search's path":
- **One table per stage:** the options tried, each stand-in's Validation score with its interval,
  and the choice, with "(frozen)" after it.
- **The halving:** how many candidates entered each rung and how many went on.
- **A fixed graph:** the best Validation score so far against the fits spent.
- **The winner's curse sentence:** "Choosing the best of 48 candidates on the Validation part
  flatters its score there; the Confirmation part's score, checked once, is the fair one."

The Model card records every stage's choice, so the winner can be fitted again.

❓ **Q8 - Confirming the result:**

➡️ The search's winner and the plain fit are each scored once on the Confirmation part, on the
same Unit resamples, so their difference has a paired interval. Both carry the label "Checked
on Confirmation" (62). Where the interval of the winner's gain includes 0, the Report says
"the search's gain wasn't confirmed: the plain fit does about as well on the Confirmation part",
and both stay in the Data packet. The winner is kept either way: choosing between them on
Confirmation would spend it.

## 49 - The confidence level, and one-sided tests (0.2)

Asked by the user mid-round, 2026-12-05: the 95% level configurable (to 90%, 99% and the
like), and one-tailed tests beside two-tailed ones. Facts are in the ticket: 95% is hard-coded
across ten Toolbox files (three constants and literal 0.025/0.975 quantiles), every test is
two-sided, and a declared hypothesis has no direction.

❓ **Q9 - Where the level is written, and which values:**

➡️ One setting per run, `objective.confidence: 0.95`, in the Objective because it is part of
what the run sets out to judge, written before the run like a declared hypothesis.
- Any value from 0.80 to 0.999 runs. 0.90, 0.95 and 0.99 are the usual ones. Outside 0.80 to
  0.999 it warns and runs ("don't refuse ever"); a value that isn't a number between 0 and 1
  stops the check.
- In the code, one constant's place: `intervals.confidence_of(run_file)`, and every interval
  function takes the level as an argument, so the hard-coded 0.025, 0.975, `Z_975`,
  `CONFIDENCE` and `INTERVAL_LEVEL` all go.

❓ **Q10 - What follows the level:**

➡️ Everything judged, so an interval and its test never disagree:
- **intervals:** every one, the Unit-resampled and bootstrap ones included, at the level;
- **the p-value a claim is judged against:** 1 minus the level (0.05 at 95%, 0.01 at 99%);
  "its interval leaves out 0" and "p below that" stay the same statement;
- **Holm's and Benjamini-Hochberg's:** at the same level (Holm's family-wise error, and
  Benjamini-Hochberg's false discovery rate, both 1 minus the level);
- **the detectable difference (36, 0.4):** read at the claim's own level;
- **the Confirmation part's checks:** the same level.

Left alone: 33's conformal coverage (`suite.coverage`), which promises how often a new row's
prediction lands inside its interval, a different question; and the sample sizes, seeds and
the Split.

❓ **Q11 - Resamples at a high level:**

➡️ 2,000 resamples leave 10 on each side of a 99% interval, too few for a stable end. The count
follows the level so each end rests on at least 25: 2,000 up to 97.5%, 5,000 at 99%, 25,000 at
99.9%. The Run plan's estimate counts the extra resamples, and the Report states the count.

❓ **Q12 - The wording:**

➡️ Every "95% interval" in a Report is written from the level: "90% interval", "99% interval".
The guide and the Copilot files say "the run's confidence level, 95% unless the Objective sets
another". The Report's opening states the level once, beside the Split: "Every interval here is
a 99% interval; a claim is judged at 1%." `wording.py` gains one function that writes the level,
and the one-function table gains its row.

❓ **Q13 - Which tests may be one-sided:**

➡️ Declared hypotheses only. A direction chosen after seeing the data halves the p-value for
free, so every exploratory test stays two-sided. A declared hypothesis gains an optional
`direction`: "two-sided" (the default), "greater" or "less", naming which way the Predictor
moves the Target ("greater": the first level's mean is higher, or the slope is above 0). It runs
on every test with a one-sided form: t-tests and Welch's, proportions, Mann-Whitney, the
correlation tests and a single coefficient. A test with no one-sided form (ANOVA, chi-square,
Kruskal-Wallis, a Predictor of many levels) warns that the hypothesis is tested two-sided and
says why.

❓ **Q14 - How a one-sided result is shown:**

➡️ With a one-sided interval, at the run's level: "order_value is at least $9.50 higher at the
south site (95% lower bound, one-sided as declared; n = 1,200)". Its p-value is the one-sided
one, judged at 1 minus the level, inside Holm's adjustment with the other declared hypotheses.
If the estimate goes the other way from the declared direction, the claim says so plainly ("the
difference went the other way from the one declared: $4 lower"), never "not detected" alone.
The Test ledger's row names the direction. Guide entries: one for the confidence level, and one
for one- and two-sided tests.

## The user's answers so far (2026-12-05)

- **Q5:** "warn, don't block. Let it run and maintain checkpoints." The budget guides the Search
  plan and never stops or skips work: running past it warns (in the run's output and the
  Report), and the search goes on to the end, every stage and rung a Checkpoint, so the person
  can stop it at any point and resume. The same holds for Q4: a candidate whose fit would pass
  the budget is fitted, with a warning, not dropped.
- **Q8:** "make sure there is care to show the top x winners, maybe top %, or top 5 or 10. I
  don't want a scenario where I lose visibility on a whole family of models that win slots
  2-10 but slot 1 is a random overtuned different family of model by coincidence." So:
  - **The leaderboard:** the Report shows the top 10 candidates (`suite.leaderboard: 10`, from
    5 to 50), each with its Validation score and interval, its family and its stage choices,
    and every candidate in a Data packet table.
  - **Each family's best:** beside it, the best candidate of each model family, so no family
    disappears behind one winner.
  - **Ties:** every candidate whose interval overlaps the winner's is marked "tied with the
    winner", and where they are, the Report says so: "the top 6 are within each other's
    intervals; the Validation part can't rank them".
  - **A lone winner:** where the winner's family holds no other slot in the top 10 and another
    family holds most of them, the Report says it plainly: "gradient boosting holds slots 2 to 9;
    the winner, a kNN, is the only one of its family in the top 10, and may be tuned to these
    rows."
  - **Confirmation:** scored once for the winner, the best of each other family in the top 10,
    and the plain fit, all "Checked on Confirmation", on the same resamples, so a family that
    wins on Confirmation is seen. The winner stays the one chosen on Validation: choosing again
    on Confirmation would spend it.

## Graduating from the fog

- **The 0.3 build map:** every 0.3 decision is made once these are answered, so 0.3's build map
  can be cut as 0.2's was.
