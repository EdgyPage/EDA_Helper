# Round 9: the guided search

Questions for ticket 25 (0.3). Each has a recommendation. Answer "all else as you said" to take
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

## Graduating from the fog

- **The 0.3 build map:** every 0.3 decision is made once these are answered, so 0.3's build map
  can be cut as 0.2's was.
