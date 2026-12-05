# A guided search

Type: grilling
Status: resolved
Release: 0.3
Blocked by: 07, 23, 26, 27

## Question

How does the guided search run? The shape is settled in [The 0.2 themes](01-the-0.2-themes.md)
(Q31): stages in a fixed order, each chosen on Validation with a cheap stand-in model and then
frozen; successive halving on the shortlist; a budget turned into fits per stage by the Run
summary's cost model; a Search plan in the Run plan. Settle the stages' order and what each may
try (from 23, 24, 26 and 27), the stand-in model per Target type and when a stage's choice is
checked again with the real models, the halving schedule's rows and keep-share, the budget's Run
file form ("an hour", "overnight", or fits), how a stopped search resumes from its checkpoints,
how the Report shows the path the search took (each stage's options, scores and choice, with the
winner's curse sentence), and how the result is confirmed once on the Confirmation part beside
the plain fit.

## Answer

Resolved 2026-12-05 by grilling, round 9's Q1 to Q8 (`round-9.md`). The user answered Q5 and Q8 in
their own words and said "all else as you said", so every other recommendation is the decision.
"Don't refuse ever" holds: a screen warns and never refuses.

- **Q1, one search:** the guided search is the engine behind `suite.search`. "off" is the plain
  fit; "default" is the guided search at the default budget; "overnight" is the same search at
  the overnight budget. `suite.pin` still fixes a model's choices, and that model skips every
  stage. 23's cap of 12 variants per model becomes the default budget's job.
- **Q2, the stages, in order:** each stage reads the columns the one before it chose.
  1. Missing values: 28's fill choices.
  2. Rote features: 27's proposed features, on or off as a block per column type.
  3. Interactions: none, the top 10, or the top 25 (26).
  4. Predictors: full, pruned, elastic net's or the Markov blanket, each with or without its
     reduction (23 and 24), and target encoding at 50 levels or at 10.
  5. Class balance, for a class Target whose smallest class is under 20%: none, balanced weights
     with a prior shift, or the sample that keeps every rare-class row (22 and 23); SMOTE only
     when named.
  6. Models and settings: every model the run may fit, each over its settings' vetted ranges
     (11), by successive halving (Q4).
- **Q3, the stand-in models:** two. Straight-line models (the GLMs, the SVMs, kNN, naive Bayes,
  LDA and QDA, networks) use the Target type's explanatory model (OLS, Logit, multinomial Logit,
  ordered Logit or Poisson); trees (trees, forests, boosting) use histogram gradient boosting
  with fixed settings (100 trees, depth 6). Each stage is scored on a 50,000-row Training sample
  against the full Validation part, with an interval; each stand-in picks its family's choice,
  and the two families may differ. Afterwards the 3 best models check the runner-up of stages 3
  and 4 once with themselves (2 fits each); the change is kept only if its interval leaves out 0.
- **Q4, successive halving, as changed by Q5's answer:** the Toolbox's own, not scikit-learn's,
  scored on Validation. Every candidate (a model at one point of its settings' range) is fitted
  on 25,000 Training rows; the best third go on to 75,000 rows, and the best third of those to
  200,000 (the cap); each rung is scored on a 50,000-row Validation sample, and the last rung on
  the full part. A candidate whose fit at 200,000 rows would take more than the budget has left
  is fitted, with a warning naming it; it is not dropped.
- **Q5, the budget (the user's answer):** "warn, don't block. Let it run and maintain
  checkpoints." `suite.budget` is a time ("45 minutes", "2 hours") or "overnight" (8 hours); with
  none, "default" spends about what 23's 12-variant cap would have. The budget guides the Search
  plan and never stops or skips work: it becomes units through 07's seconds per unit, split over
  the stages by their stated costs, and the Run plan shows the Search plan before anything runs
  (each stage's options and fits, and its estimated minutes). A first run, with no seconds per
  unit, reads the budget as fits (60 for "default", 600 for "overnight"), and the Search plan
  says so. Running past the budget warns, in the run's output and the Report, and the search goes
  on to the end, every stage and rung a Checkpoint, so the person can stop it at any point and
  resume.
- **Q6, stopping and resuming:** each stage's options, scores and choice are a Checkpoint,
  matched by fingerprint as v1's steps are. A stopped search resumes at the first unfinished
  stage, and inside the halving at the unfinished rung, keeping every fit already made. A changed
  Run file entry starts again from the first stage it feeds. Time already spent counts against
  the budget.
- **Q7, the Report's path:** a section, "The search's path": one table per stage (the options
  tried, each stand-in's Validation score with its interval, and the choice, with "(frozen)"
  after it); the halving (how many candidates entered each rung and how many went on); a fixed
  graph of the best Validation score so far against the fits spent; and the winner's curse
  sentence: "Choosing the best of 48 candidates on the Validation part flatters its score there;
  the Confirmation part's score, checked once, is the fair one." The Model card records every
  stage's choice, so the winner can be fitted again.
- **Q8, the leaderboard (the user's answer):** "make sure there is care to show the top x
  winners, maybe top %, or top 5 or 10. I don't want a scenario where I lose visibility on a
  whole family of models that win slots 2-10 but slot 1 is a random overtuned different family of
  model by coincidence." So:
  - **The leaderboard:** the Report shows the top 10 candidates (`suite.leaderboard: 10`, from 5
    to 50), each with its Validation score and interval, its family and its stage choices, and
    every candidate in a Data packet table.
  - **Each family's best:** beside it, the best candidate of each model family.
  - **Ties:** every candidate whose interval overlaps the winner's is marked "tied with the
    winner", and where they are, the Report says "the top 6 are within each other's intervals;
    the Validation part can't rank them".
  - **A lone winner:** where the winner's family holds no other slot in the top 10 and another
    family holds most of them, the Report says it plainly: "gradient boosting holds slots 2 to 9;
    the winner, a kNN, is the only one of its family in the top 10, and may be tuned to these
    rows."
  - **Confirmation:** scored once for the winner, the best of each other family in the top 10,
    and the plain fit, all labelled "Checked on Confirmation" (62), on the same Unit resamples,
    so differences have paired intervals and a family that wins on Confirmation is seen. Where
    the winner's gain over the plain fit has an interval that includes 0, the Report says "the
    search's gain wasn't confirmed: the plain fit does about as well on the Confirmation part".
    All stay in the Data packet. The winner stays the one chosen on Validation: choosing again on
    Confirmation would spend it.
- **The rule beyond the search** (the user, same day, accepting it): the leaderboard rule applies
  wherever a run chooses a model, not only here. See ticket 10's comment.

Every 0.3 decision is now made; 0.3's build map can be cut.
