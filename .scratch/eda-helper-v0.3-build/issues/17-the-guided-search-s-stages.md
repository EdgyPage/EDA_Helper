# The guided search's stages

Type: task
Status: open
Blocked by: 01, 02, 05

Blocked by 05 for `checkpoints.py`.

## What to build

D25 Q1 to Q3 and Q6: the one engine behind `suite.search`, in `search.py`. It warns and never
refuses.

- **The stages, in order** (Q2), each reading the columns the one before it chose: missing
  values, rote features, interactions, Predictors, class balance, then models and settings,
  which it hands to the halving (23). The caller (38) gives each stage its options, so the
  engine imports no feature module.
- **The stand-ins** (Q3): straight-line models (the GLMs, the SVMs, kNN, naive Bayes, LDA and
  QDA; reading R11) use the Target type's explanatory model (OLS, Logit, multinomial Logit,
  ordered Logit or Poisson); trees (trees, forests, boosting) use histogram gradient boosting
  with 100 trees of depth 6. Each stage is scored on a 50,000-row Training sample against the
  full Validation part, with an interval; each stand-in picks its family's choice, the two may
  differ, and the choice is frozen.
- **The runner-up check** (Q3): afterwards the 3 best models check the runner-up of stages 3
  and 4 once with themselves (2 fits each); a change is kept only if its interval leaves out 0.
- **`suite.pin`** (Q1): a pinned model skips every stage.
- **Checkpoints inside the step** (Q6): each stage's options, scores and choice are a
  Checkpoint, matched by fingerprint as v1's steps are; a stopped search resumes at the first
  unfinished stage, keeping every fit already made; a changed Run file entry starts again from
  the first stage it feeds; the time already spent is kept for the budget (36). The runner is
  unchanged: the step reads its own stage Checkpoints.

## Files

- `eda_helper/search.py`, `eda_helper/checkpoints.py` (Checkpoints inside a step)
- `tests/toolbox/test_search.py` (new), `tests/toolbox/test_checkpoints.py`
- `docs/guide/guided-search.md` (new)

## Implements

D25 Q1, Q2, Q3, Q6; D01 Q31.

## Done when

- On planted stages, each stand-in picks the planted best option, and a later stage reads the
  earlier choice.
- Stopped after stage 3 and resumed, the search gives the same result without refitting stages
  1 to 3; a changed entry restarts at the stage it feeds.
- A pinned model is fitted once, at its pinned choices.
- Scaling along options and along rows; memory flat as options double.
- The guide entry: the beginner reader reads it.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **The user's gap answers** (2026-12-05, the map's "Gaps" section) overrule this ticket's text where they differ: `suite.budget` in minutes only, spent as an allowance of operations by stated cost, with relative costs shown and no clock estimates (G3); no "overnight" word or `suite.search` value for it, so its additions join the search as the allowance covers them (G4); no new glossary word for D34's costs (G6); the default budget keeps explore within 30 minutes (G15).
