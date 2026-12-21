# 18: Picks by the paired interval (S3) and a cap set by noise (S5)

Research for [18](../issues/18-verifying-picks-by-interval-and-a-noise-cap.md), on
`research/18-picks-by-interval` from dev `759a23e`, with 14's harness
(`research/verification/`, taken from `research/14-verification-harness`). Nothing in
`eda_helper/`, `tests/`, `tools/` or `docs/` changed. The scripts are `research/18/`:

- `measure.py` fits every candidate of a space once, on every Training row, and scores it on
  Validation, Confirmation and 10,000 truth rows that no model reads. It also stores each
  candidate's paired Validation difference from the best, with the runner-up check's
  interval. Its 800 samples are in `research/18/measures/`.
- `rules.py` holds the pick rules. Every rule re-reads those scores and fits nothing.
- `judge.py` tunes on seeds 0-9 and judges on seeds 10-19, the method of 15 and 16. It
  prints every table below and appends the trials to the harness's record under ticket "18".

Each rate is a Wilson 95% interval. Each mean has a seed-resampled 95% interval. The runs
were single-threaded on a shared machine, so they are judged by picks and counts, not seconds.

## In plain words

The search makes three kinds of pick. It picks a Predictor list (and the other stage options)
for its stand-in models. It picks each model's settings at the end of the halving. Then the
leaderboard ranks the models. Today every pick takes the smallest Validation loss, even when
the difference is inside the noise. The question was whether a more cautious rule picks as
well and more steadily: keep the simpler option unless the data shows the other is better.
That is S3. The second question was whether the halving should try fewer candidates when the
data are too noisy to tell them apart. That is S5.

- **S3 works for the stages' picks, in one form.** "Keep the plain fit's option (every
  Predictor) unless the paired Validation interval shows another option is better" picks
  within one Confirmation standard error of today's pick in 98.7% of decisions. It costs no
  true performance on the truth rows. It picks the same option across seeds far more often.
  It is the rule the runner-up check, ticket 27's model round and ticket 30's reduction
  already use. **Verified**, as task ticket 60. It changes results, and it changes D26's
  "the best by Validation is kept", so the user decides first.
- **S3 fails for each model's settings.** No version reaches D23's 95%: the best reaches
  94.9% on the judging seeds and 91.1% on the tuning seeds. Its picks are truly a little
  worse, by 0.06 standard errors on average. On settings, the smallest loss is the better
  rule. **Rejected.**
- **"The smallest Predictor list within one standard error of the best" fails as a pick.**
  The coordinator asked for this measurement. It holds on Confirmation in 94.9% of
  decisions, which misses 95%, and it is truly worse by 0.08 standard errors on average. It
  depends on the model. For OLS the smaller list holds in 100% and is truly a little
  better. For gradient boosting it holds in only 89.8% and is truly worse by 0.20 standard
  errors. So the smallest competitive list is worth showing beside each model's best. It
  should not replace the best.
- **S5 is rejected.** The √(2 ln N) argument overstates how much the best of N candidates
  flatters itself here, by four to five times. The search's candidates share their
  Validation rows, so their errors move together. A cap set by the formula is 1 or 2
  candidates a model at 2,000 to 5,000 rows, which misses the best in 17% to 37% of
  decisions. At 20,000 rows it is 34 to 46, which cuts nothing. A fixed cap of 4 a model
  passes on the default plan, but it needs 24 at three times the budget. It depends on the
  order of the draws, not on noise.

## D23, rule by rule (judging seeds 10-19)

D23's test: the pick's Confirmation loss is at most the reference pick's plus one
Confirmation standard error, in at least 95% of decisions. The reference is today's rule on
the same candidates. Under 25,000 Training rows, today's halving picks exactly what the
reference search picks (16, 360 of 360). "Gap" is the pick's population loss less the
reference pick's, in the reference pick's Validation standard errors. Below 0 the rule's pick
is truly better. "Agreement" is the chance that two seeds of one cell (a scenario, a row
count and a decision) pick the same candidate. Its gain is the rule's agreement less today's,
pooled over cells.

| Decision | Rule | Decisions | Within one SE | Gap (SE) | Truly worse by > 1 SE | Agreement gain | Verdict |
|---|---|---|---|---|---|---|---|
| A stage's option (the predictors stage), from the plain fit's list | **S3d** | 314 | **0.987** (0.968 to 0.995) | -0.002 (-0.027 to 0.019) | 0.0% | **+0.26** (0.19 to 0.26) | **passes** |
| the same | S3se | 314 | 0.987 (0.968 to 0.995) | 0.000 (-0.020 to 0.019) | 0.0% | +0.22 (0.16 to 0.23) | passes, less steady |
| A stage's option, the fewest Predictors first | S3se | 314 | 0.949 (0.919 to 0.968) | +0.082 (0.044 to 0.124) | 5.1% | +0.07 (0.02 to 0.10) | misses |
| the same | S3d | 314 | 0.901 (0.863 to 0.930) | +0.148 (0.096 to 0.201) | 8.6% | +0.11 | misses |
| A model's settings (the halving's end) | S3se | 570 | 0.949 (0.928 to 0.964) | +0.059 (0.024 to 0.095) | 3.0% | +0.21 (0.16 to 0.22) | misses (tuning 0.911) |
| the same | S3d | 570 | 0.919 (0.894 to 0.939) | +0.130 (0.091 to 0.173) | 4.6% | +0.32 | misses |
| the same | S3p | 570 | 0.891 (0.863 to 0.914) | +0.163 (0.121 to 0.207) | 6.0% | +0.35 | misses |
| Across models (as the leaderboard would) | S3d | 220 | 0.991 (0.967 to 0.998) | +0.039 (0.004 to 0.093) | 0.5% | +0.24 (0.18 to 0.24) | passes, not the search's pick |

The rules (`rules.py`). Each starts from today's best, the smallest Validation loss:

- **S3d**: keep the simplest option unless the paired interval of its loss less the best's
  lies wholly above 0. That is the runner-up check's rule.
- **S3p**: the simplest of every option whose paired interval against the best holds 0.
- **S3se**: the simplest of every option within one standard error of the best's Validation
  loss.

"Simplest" means two things here. For settings it is the model's default first, then the
smaller stated cost. For the predictors stage it is either the plain fit's list first
("from the plain fit's list") or the fewest Predictors first.

The variants were chosen on seeds 0-9 (`judge.py`'s first table):

- **Stage:** S3d from the plain fit's list passes on the tuning seeds at 0.991 (0.973 to
  0.997), with the largest agreement gain (+0.30).
- **Settings:** no variant passes on the tuning seeds. S3se comes closest at 0.911 (0.884 to
  0.931).
- **Across models:** S3d passes on the tuning seeds at 0.977.

**S3's fits.** S3 makes no fit either way. It re-reads scores the search already has, so its
fits equal today's. D23's "with fewer fits" can't apply to it.

### Where each rule moves the pick

- **The stages, S3d from the plain fit's list.** It changes the pick in 27% of decisions.
  The judging-seed rate is at least 0.97 in every scenario: (a) 0.983, (b) 1.00 (elastic
  net keeps all 12, so nothing changes), (c) 0.974, (d) 0.967, and `e_clear` and `e_tie`
  1.00. By stand-in it is OLS 0.987, with a gap of +0.06, and gradient boosting 0.987, with
  a gap of -0.06.
- **The settings.** S3 misses mostly on (b), where all 12 columns matter. There it lands at
  0.85 for every variant, worst gap 3.4 SE. On (a), (c) and (d) S3se reaches 0.975. On `e_tie`, the planted tie,
  every variant holds at 0.967. For S3se, agreement rises in 41 of 57 cells and falls in 7.
- **`e_clear`'s clear winner, kNN at 5 neighbours.** Today and S3se pick it in 60 of 60
  samples. S3d and S3p pick it in 59 of 60: at 2,000 rows, one seed's paired interval held
  0, so they kept the default 25 neighbours, 4.6 SE worse in truth.

### The smallest competitive Predictor list within one model

The coordinator's added measurement: for each model, pick the smallest list within one
standard error of the best, and see how often that pick holds on Confirmation against the
best-scoring list. Ticket 27 measures the lists themselves (its screens). This measures only
the pick rule, on the lists explore offers today: every Predictor, the VIF-pruned list, and
elastic net's list. Each was fitted by the predictors stage's two stand-ins.

| Stand-in | Holds on Confirmation (judging) | Gap (SE) | Changed |
|---|---|---|---|
| OLS | 157/157 = 1.00 (0.98 to 1.00) | -0.03 (truly a little better) | 38% |
| Gradient boosting | 141/157 = 0.898 (0.84 to 0.94) | +0.195 | 25% |
| Both | 0.949 (0.919 to 0.968) | +0.082 (0.044 to 0.124) | 32% |

On (a), OLS on the 3 VIF-kept columns is as good as on all 40, so the rule picks the
3-column list in 30 of 30 samples. Gradient boosting on those 3 columns loses the curvature
the other 37 carry, and Validation can't always see it at 2,000 rows. The best list depends
on the model. That supports keeping a list for each model, as AutoGluon's model-specific
acceptance does. It also supports reading models by Predictor count (D26). But "smallest
within one SE" is not safe as the pick. Report the smallest competitive list beside each
model's best, with its paired interval. Pick the best.

## S5: the cap set by noise

S5, as the report states it, plans at most N candidates a model, where √(2 ln N) Validation
standard errors (the expected selection gain of the best of N tied candidates) reaches the
smallest improvement worth reporting, δ. So N = exp(δ² / 2 SE²). Here each group was capped
at its first N candidates in the plan's order, default first, and the pick was judged against
the full group's.

**The selection gain measured.** This is the pick's population loss less its Validation loss,
beyond its default's, in the default's standard errors. "Plan" is the default budget, 23 or
24 candidates over four models. "3x" is three times the budget, 66 candidates.

| N a model | 2 | 4 | 8 | every one (plan, up to 11) | 3x, up to 32 |
|---|---|---|---|---|---|
| √(2 ln N) | 1.18 | 1.67 | 2.04 | 2.2 | 2.63 |
| Measured, plan, judging seeds | 0.08 | 0.28 | 0.38 | 0.39 | |
| Measured, 3x | 0.09 | 0.42 | 0.52 | | 0.66 |

The formula overstates the search's optimism four to five times. It assumes independent
draws, but the candidates are scored on the same Validation rows and their errors move
together. Today's rule flatters its pick by about 0.4 SE on the default plan.

**A cap set by the formula.** The table gives δ in the Target's units and as a share of the
default's loss, at the median SE of each scenario's model defaults:

| Rows | δ for a cap of 4 | δ for a cap of 8 | Cap at δ = 5% of the loss | Cap at δ = 1% |
|---|---|---|---|---|
| 2,000 | 10% of the loss | 12% to 13% | 1 | 1 |
| 5,000 | 6% | 7.5% to 7.8% | 2 | 1 |
| 20,000 | 3% | 3.7% to 3.8% | 34 to 46 | 1 |

Capped picks against the full group, today's rule, judging seeds (360 decisions on the
plan, 120 on 3x):

| Cap a model | 1 | 2 | 3 | 4 | 8 | 24 |
|---|---|---|---|---|---|---|
| Plan: within one SE | 0.633 | 0.822 | 0.831 | **0.994** (0.980 to 0.998) | 0.994 | 1.00 |
| Plan: fits saved | 87% | 74% | 60% | 47% | 12% | 0% |
| 3x: within one SE | 0.750 | 0.825 | 0.825 | 0.950 (tuning 0.867) | 0.958 (tuning 0.883) | 0.992 (tuning 0.983) |
| 3x: fits saved | 95% | 91% | 86% | 82% | 69% | 20% |

On the tuning seeds the smallest passing cap is 4 on the plan and 24 on 3x. So:

- No cap set by noise passes. Any plausible δ gives 1 or 2 at small rows, which misses the
  best in up to a third of decisions, and no cut at all at 20,000 rows.
- A fixed count is not a rule either. The default plan's first four draws happen to hold its
  winners. Three times the budget draws them in another order, and 4 fails there.
- Capping with S3se in place of today's rule is worse at every cap (plan, cap 4: 0.936).

D23's S5 criterion is missed. Predictive performance first (D26) argues against cutting
measured candidates on this evidence.

## How this meets ticket 27 and D26

- **One rule for "is the other really better".** S3d's rule is the runner-up check's: a
  paired Validation interval wholly above 0. Ticket 27's round 3 drops a model not better
  than the baseline by the same interval, and ticket 30's step 5 keeps kNN's components only
  where it lies above 0. Ticket 60 applies it to the stages' choice, so the search, the
  funnel and the reduction share one test, with the same seed (`steps_explore.SEED`).
- **Where it meets D26.** D26 makes every sound screen an option of the predictors stage,
  "the best by Validation is kept". S3d keeps every option measured, the same as D26, but
  changes how the stage picks among them. A screen's list replaces every Predictor only
  where the paired interval shows it better. The evidence: no loss in truth (gap -0.002 SE),
  98.7% within one SE, and much steadier picks. Today's rule picks a different list from
  seed to seed on data where they tie. The user decides whether D26's clause changes.
- **27's rounds and S3.** The rounds remove. S3 only picks among what is left, so the two
  don't interact beyond sharing the test. A screen whose list never beats every Predictor by
  the interval still runs, is reported and is measured. It is just not chosen.
- **Models read by Predictor count (D26), and the AutoML note.** The coordinator relayed a
  note on AutoML's Predictor selection (competing lists, model-specific acceptance, and the
  smallest competitive set for prediction). The results above bear on it:
  - The best list differs by model: OLS keeps 3 of (a)'s 40 at no cost, and boosting
    can't. So lists chosen per model (AutoGluon's model-specific acceptance) fit the data
    better than one list for all, and the stage's two stand-ins are a coarse proxy for that.
  - "The smallest competitive set" is safe to report, with its paired interval against the
    model's best, in D26's buckets. It is not safe as the pick for flexible models.
  - None of this needs a pivot of 27 or 30. It is a decision for the user, at D26's clause
    and at whether the stages' choices become per model, not per stand-in.

## Limits

- **Only the predictors stage is measured.** The planted scenarios have no gaps, rote
  features, interactions or rare classes, so the other stages' options were not offered.
  Ticket 60 is scoped to the predictors stage, and the rest is a question for the user.
- **Every Target here is a number**, ranked by the median absolute error.
- **The lists are today's three.** Ticket 27's screens will add options. S3d's verdict is
  about the pick rule, not about them.
- **The planted spaces' tie-breaks.** Some candidates fit identically, for example kNN's
  `rows` setting above the Training rows and the tree's depths at 2,000 rows. Both rules
  break those ties by place, so they move no verdict.
