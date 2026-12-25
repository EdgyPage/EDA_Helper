# 01: Explore's search beside AutoML's best practice

Research for [01](../issues/01-automl-best-practice.md), read at dev `8b59d26`. Each claim is marked:
**[code]** read in this repo, **[source]** stated by the numbered source at the end, **[0.5]**
measured by 0.5's research, **[probe]** measured here on small planted data (the last section holds
the scripts), **[inferred]** my reasoning. No explore build was run.

## In short

**What is sound.** Confirmation chooses nothing. The plain fits always stay in the running. Random
draws with successive halving, reading Units whole, pairing comparisons on the same rows, and measuring
every list rather than trusting one screen all match or exceed what the large systems do.

**What is missing, ranked by what I would change first.**

1. **The Target gate can stop a search that would have worked.** It judges by a linear fit and nearest
   neighbours, and an interaction hidden among many columns defeats both. On such planted Targets it
   refused 16 to 30 of 40, and in 15 to 23 of those 40 an ordinary plain fit clearly beat the baseline.
   Explore has already made that plain fit. Let it overrule a refusal: no new fit.
2. **Pairs without a main effect are never candidates.** FAST, the method the screen is named for,
   ranks every pair. The main-effect rule is the Toolbox's addition. Tickets 02 and 09 settle how.
3. **Choose on a steadier measure.** For a number Target the search chooses by the median miss, which
   is noisy. Choosing by the mean absolute miss picked truly better lists *by the median miss itself* in
   every planted case where lists differed. It costs no fit, and works best together with 4.
4. **Ask for less proof to use an option than to claim it is better.** "Shown better" is the right
   test for a sentence in the Report. For a prediction it is stricter than any of the five systems, and
   theory puts its worst case at six times that of taking the lower loss. 0.5's ticket 81 decides on
   real lists; it should gain two arms (below).
5. **Settle close calls with folds of Training.** One Validation part is the weakest part of the
   design for small data. Refit only the contested options on 3 folds, whole Units together.
6. **Boosting's own early stopping splits Units.** Above 10,000 rows scikit-learn holds out a random
   10% of rows, so one Unit's rows sit on both sides. It breaks the repo's own rule; its size is unmeasured.
7. **Families with no stand-in never see the screens' lists**, and the random forest is only proposed.

**What not to copy.** Stacking, a blend as the pick, warm starts learned from other people's data,
nested cross-validation, reshuffled splits, and a final refit on Validation rows. Each buys accuracy
by giving up explanation, replay, memory or honesty about which rows were read.

## The search as built [code]

| Step | What happens | Where |
|---|---|---|
| Parts | 60/20/20 by default, whole Units, by time where there are dates | `split.py`, `run_file.py` |
| Plain fits | Each default model on `full` and `pruned`, before any search | `steps_explore_models._models_of` |
| Interactions | Every pair scored; kept only if one side has a main effect. Top 10 tested on Validation | `interactions._screened_pairs_of` |
| Target gate | Linear fit and 25 nearest rows against 99 shuffles. Refused: only pinned models are searched | `target_gate.py`, `_with_search` |
| Stages | Two stand-ins choose rote features, interactions, the list, class balance, in that order | `search._choose_stages` |
| Family lists | A Family leaves `full` only if the paired interval lies wholly above 0 | `search._family_stage_result` |
| Halving | Random settings, default first, at most 25k/75k/200k rows, a third kept | `halving.py` |
| Runner-up | The best 3 models try the other interactions choice, paired | `search._with_runner_up_checks` |
| Round 3 | A model stays if its paired gain over the baseline lies above 0 | `_judged_models_of` |
| The pick | The smallest Validation loss of every ranked fit | `segments.leaderboard_of` |
| Confirmation | The winner, each other Family's best in the top slots and the best plain fit, scored once | `steps_explore_confirmation.py` |

Three facts matter below.

- **The proof rule has a gap.** Plain fits on `pruned` stay ranked whatever the Family's rule decides, so
  the final pick takes them by the smallest loss. In 56's byte check the pick moved to
  `gradient_boosting (pruned)`, a list the Family had not adopted. The rule in effect guards against the
  screens' lists only.
- **Proof differs by choice.** Lists, runner-up interactions and round 3 need the interval. Stages other
  than lists, settings and the final pick take the smallest loss.
- **The budget counts fits, not time.** `_candidates_bought` passes no seconds per operation.

## Compared with the five systems

| | Scoring a candidate | Final model | Proof a better option needs | Features |
|---|---|---|---|---|
| **AutoGluon** | Holdout by default, 20% falling to 1% as rows grow, doubled (to at most 20%) when tuning. Better presets use folds: 5 to 10 advised, repeated where data are small [1][2][3] | Weighted ensemble; stacking in the better presets [2] | None: a pruned model replaces its original on any higher score [4]. Within pruning, a relative gain of 1e-6 [5] | Pruning optional, per model [4] |
| **auto-sklearn 1** | Holdout by default, 67/33 [6] | Greedy ensemble of 50 [7] | None: lowest loss, then ensemble weights | Preprocessors, polynomials among them, are searched [7] |
| **auto-sklearn 2** | Chosen for each dataset from holdout or 3, 5 or 10 folds [8] | Ensemble [8] | None | Portfolio of whole pipelines [8] |
| **H2O AutoML** | 5 folds, or a blending holdout chosen by size [9] | Stacked ensembles, all models and best of each family [9] | None for the board. A search stops when gains fall under about 1/sqrt(rows) [9] | Little generation |
| **FLAML** | Folds where rows are under 100,000 and the budget allows, else holdout [10] | Best learner, retrained on all rows; ensemble off by default [10] | None | Not searched |
| **TPOT** | 10 folds in its templates [11] | Best pipeline on the front | None. It warns that it may overfit the folds, and offers a second validation set, off by default [11] | Searched inside the pipeline |

**What the benchmarks say.** AutoGluon's best preset ranks first in AMLB, but among 32 small tasks with
few columns the leading systems differ little. A tuned random forest is a strong baseline that only two
systems beat clearly in every setting [12]. TabArena finds that peak accuracy needs ensembles, and that
one holdout understates models and favours those that already ensemble [13].

## Gap by gap

### 1. The Target gate

I found none in the systems reviewed. It suits a tool where "nothing is there" is a finding, and 0.5
measured its false keeps at the promised rate **[0.5]**. 0.5 also reported that it never refused a
Target a default model could predict (0 of 54). Those sources had main effects, or a pair among
only 2 noise columns. This map is about pairs, so I tested a strong pair alone among more noise.

**[probe]** 40 samples a row; a third as many Validation rows as Training. "Plain fit" is the best of
boosting, a shallow tree and OLS, judged by round 3's rule. Wilson 95% intervals.

| Target | Training rows | Noise columns | Gate keeps | Plain fit beats the baseline | Refused though it does | Kept if either |
|---|---|---|---|---|---|---|
| A pair only | 1,200 | 18 | 24/40 (0.45 to 0.74) | 39/40 | 15 | 39/40 |
| A pair only | 1,200 | 38 | 10/40 (0.14 to 0.40) | 30/40 | 23 | 33/40 |
| A pair only | 3,000 | 38 | 23/40 (0.42 to 0.71) | 40/40 | 17 | 40/40 |
| Pure noise | 1,200 | 18 | 10/200 (0.03 to 0.09) | 0/200 (0.00 to 0.02) | 0 | 10/200 |
| Pure noise | 3,000 | 38 | 5/100 (0.02 to 0.11) | 0/100 (0.00 to 0.04) | 0 | 5/100 |

At 12,000 Training rows the gate kept all 80 samples. The failure is at small data with many columns.

**Proposal.** Refuse only where the gate fails *and* no plain fit beats the baseline by round 3's rule.
Where no model is pinned, the refused branch already computes that comparison and only reports it.

- **Cost:** no fit; one paired interval a plain model, which round 3 makes anyway.
- **Test:** the table above on the real code, with class Targets, Units and the orders' columns added.
  Pass if noise is kept no more often than today, and no Target a plain fit predicts is refused.
- **Limit:** a pair too weak for boosting is still refused (7 of 40 in the second row). The pair test
  from ticket 02 could be a further way to pass.

### 2. Interactions need a main effect to be tried

**[code]** `_screened_pairs_of` scores every pair, then makes candidates only of those where one side's
main-effect interval excludes 0. **[source]** FAST ranks all pairs on the residual of the additive
model, takes the top K, with K set by computing power, and has no such condition [14]. **[inferred]** The
rule was a guard against false finds. The Validation test with its Benjamini-Hochberg adjustment already
does that job, so the rule mostly costs discoveries.

**Proposal.** Drop it as a filter; keep it as a label. Rank by score with the shuffle test ticket 02
chooses, and let the pairs compete at the interactions stage. *Cost:* the scores exist, so none to screen;
the family tested on Validation stays capped. *Test:* ticket 06's planted pairs, with false finds counted.

### 3. The measure the search chooses by

**[code]** For a number Target every choice reads the median absolute miss, and for a yes/no Target the
AUC. The interaction tests already use the mean absolute miss and log loss. Boosting is fitted on
absolute error. **[source]** Cawley and Talbot: a criterion's low variance matters at least as much as
its lack of bias [15]. In a large reanalysis of tuning runs, log loss led to less overfitting of the
choice than accuracy or AUC [16].

**[probe]** Six fixed Predictor lists, each model choosing among them, 40 samples a row. "Regret" is how
much worse the chosen list truly is than the best one, *by the median miss* on 40,000 fresh rows, in
standard errors of the median miss on Validation. 0 is perfect.

| Planted case, Training rows, model | Median, interval (today) | Median, lowest | Mean, interval | Mean, lowest |
|---|---|---|---|---|
| Normal errors, 1,200, boosting | 0.63 | 0.24 | 0.32 | 0.10 |
| Normal errors, 1,200, OLS | 0.15 | 0.13 | 0.12 | 0.05 |
| Normal errors, 3,000, boosting | 0.77 | 0.27 | 0.12 | 0.07 |
| Normal errors, 3,000, OLS | 0.11 | 0.14 | 0.07 | 0.02 |
| Heavy tails (t, 1.5), 1,200, boosting | 0.54 | 0.19 | 0.33 | 0.09 |
| Heavy tails, 1,200, OLS | 0.47 | 0.13 | 0.17 | 0.05 |
| Skewed (lognormal), 1,200, boosting | 0.81 | 0.24 | 0.61 | 0.19 |
| Skewed, 1,200, OLS | 0.36 | 0.12 | 0.23 | 0.05 |
| Every Predictor matters, 1,200, both | 0.00 | 0.00 | 0.00 | 0.00 |

Under either rule the mean was better in all eight rows where the lists differed. Against today's
column, its gain excludes 0 in every row but one: skewed errors, boosting, with the interval rule.

**Proposal.** Keep ranking and reporting the median miss. Inside the search (stages, lists, settings),
choose by the mean absolute miss, and by log loss for classes. State it on the Model card.

- **Cost:** none in fits; the predictions are the same.
- **Test:** add it as an arm to ticket 81's samples; judge by the reported measure on fresh rows.
- **Risk:** the search and the Leaderboard could disagree, and a reader must be told why. The probe's
  lists were fixed, not screened. The AUC against log loss was not probed.

### 4. How much proof should an option need?

**What theory supports.**

- *For a decision*, compare the two mistakes. Stoye shows that the rule minimizing the worst regret is
  close to simply taking the option that did better, and that a 5% significance rule is much more
  conservative because it guards one kind of mistake over the other [17].
- **[inferred, computed]** For two options with a normal paired difference, the worst expected regret in
  paired standard errors is 0.17 for the lower loss, 0.51 for a gain above 1 SE, and 1.03 for today's rule
  (1.96 SE).
- *Caution earns its place where alternatives are usually worse, or many.* If other lists are worse by
  1 SE on average (spread 1), the best threshold for one alternative is about 1 SE. For six, it is about
  0.5 SE. For equally likely gains and losses it is 0. **[inferred, computed]**
- *A middle level has a pedigree.* AIC's choice between models one term apart equals a test at 0.157, not
  0.05. Heinze and others prefer it to stricter levels in backward elimination [18].
- *For reuse of a holdout*, Blum and Hardt's Ladder publishes a new best only when a paired one-sided test
  passes [19]. That protects the *reported score*. Explore protects it with Confirmation instead.
- The one-standard-error rule picks a simpler model on purpose. A review cited in [16] warns that it can
  badly miscalibrate clinical models on small samples.

**What was measured.** In 18, the interval rule cost nothing on lists that nearly tie (gap -0.002 SE) and
gave much steadier picks. For settings it failed, and across models it was truly worse by 0.04 SE **[0.5]**.
In the probe, lists differed by more, and the interval kept `full` too often: regret 0.63 against 0.24.
These agree. Caution is free on ties and costly when a real gain is too small to prove.

**Recommendation.** Separate two questions the code now answers with one test.

- *Which option predicts?* The lower loss on the steadier measure, with the simpler option on a tie.
- *May the Report say it is better?* Only where the paired interval excludes 0. Otherwise it says "used,
  not shown better", with the difference.

What the interval rule buys is steadiness: the same list from one sample to the next. That is a real
good for explanation, and the choice between them is the user's.

**For ticket 81, before it runs.** (a) Its arms *lowest* and *both* will often be one rule, since a
pick by smallest loss over both lists is the smallest loss. They part only where the settings search
differs. (b) Add an arm at 1 paired SE. (c) Add the mean absolute miss to *paired* and *lowest*.

### 5. One Validation part

**[source]** Folds, repeated if possible, are preferred to one holdout, most of all on small data
[16]. About 60% of runs in that reanalysis showed no overfitting of the choice; in about 10% the chosen
settings were worse than the default or first tried. FLAML uses folds under 100,000 rows [10].
**[probe]** Adding 3 folds of Training to Validation (the "cross" columns; four times the rows judged):

| Case | Median, interval | the same, with folds | Mean, lowest | the same, with folds |
|---|---|---|---|---|
| Normal, 1,200, boosting | 0.63 | 0.50 | 0.10 | 0.06 |
| Normal, 3,000, boosting | 0.77 | 0.31 | 0.07 | 0.02 |
| Skewed, 1,200, boosting | 0.81 | 0.25 | 0.19 | 0.06 |
| Heavy tails, 1,200, OLS | 0.47 | 0.06 | 0.05 | 0.02 |

**Proposal.** After the Family stage, take each Family whose two best lists the paired interval can't tell
apart. Refit those two on 3 folds of Training and pool the paired differences with Validation's.

- **The data decides when**, not a row count: folds run only where Validation could not answer.
- **Cost:** 3 fits on two thirds of the rows for each option, so about 4 full fits a contested Family. With
  4 Families, 16, beside a budget of 60. Memory: one model at a time, and 8 bytes a Training row an
  option (about 40 MB for 8 options at 600,000 rows).
- **A trap.** The screens read all of Training. Scoring a screen's list on those same rows flatters it,
  the selection bias of Ambroise and McLachlan [20]. So the screens must run again inside each fold. That is
  the real cost, and it argues for doing this only on contested options.
- **Folds must follow the Split:** whole Units; forward in time where the Split is forward. AutoGluon does
  both when told the structure [3].
- **Test:** 81's samples, with screened lists, comparing regret per fit made. Include a pure-noise
  screen list to prove that the trap is closed.

*Not recommended:* folds for every candidate (3 to 5 times the search), or nested folds, whose purpose, an
honest score, Confirmation already serves. Reshuffled holdouts help AUC but rarely log loss [21], and
would end the paired comparison and complicate replay.

### 6. Boosting's early stopping and Units

**[code]** `fit_gradient_boosting` passes no `early_stopping`. **[source]** The default turns on above
10,000 rows and holds out 10% [22]; the installed 1.5.2 draws it with `train_test_split`, by row, with no
groups **[code]**. **[inferred]** Where Units repeat, trees that memorise a Unit look useful on its other
rows, so boosting stops late. In a forward Split the held-out rows are also not later ones. Validation
stays clean, so scores are honest; the fit may be worse than it could be.

**Proposal.** Hold out whole Units, read the best iteration from staged predictions, then refit at that
count on all rows. *Cost:* about one more fit for each boosting fit above 10,000 rows. scikit-learn's
newer `X_val` argument would avoid that [22], but the supported minimum lacks it. *Test:* planted Units with
strong Unit effects at 12,000 and 20,000 rows. Measure the effect first: if it is under a standard error,
record it on the Model card and leave it.

### 7. Which models meet which lists

**[code]** Only the stand-ins (OLS or its kind, and boosting) and kNN are fitted on the screens' lists. Every
other Family chooses between `full` and `pruned`. **[0.5]** Per-model lists were better in 7 of 160 samples
and worse in none, for about double the fits. *Proposal:* fit each other Family's cheapest member once on
each distinct list. *Cost:* Families without a stand-in times lists, about 2 x 5 on a default number Target.
*Test:* an arm of 81.

**[code]** The random forest is only "proposed", so a first run has one flexible Family. A forest is AMLB's
strong baseline [12]. The setting its authors tune, the share of columns tried at each split, is not among
the Toolbox's forest settings, and the regressor's library default tries every column. *Proposal:* measure a
default forest with that setting on 81's samples. *Cost:* one plain fit a list, then its share of the budget.

### 8. Ensembles

**[source]** AutoGluon, both auto-sklearns and H2O end in a blend, and it usually helps [1][7][9][13].
Greedy selection was fast and robust where stacking overfitted the holdout [7]. Its authors still warn that it
overfits small selection sets [23]. **[inferred]** Explore must explain and replay its pick, and a blend
multiplies both. *Optional:* show one line, "a blend of these models would score X on Confirmation". It tells
the reader what a single readable model costs. No fit, only saved predictions. Never the pick.

### 9. The winner's curse

**Sound.** The Report says that choosing flatters the Validation score, and Confirmation scores a short,
fixed set. A bootstrap correction exists that reads saved predictions only [24]. With an untouched part it
adds little, except on small data where Confirmation is noisy too. **[0.5]** The flattery was about 0.4 SE.

### 10. Warm starts, early stopping of the search, feature generation

- *Warm starts.* Portfolios help most when time is short [8][25]. They are learned from hundreds of
  datasets on other libraries' models. The halving already tries each default first. **Leave.** Tuning a
  portfolio on planted data would teach it our own plants.
- *Stopping the search.* A noise-based stop reduced overfitting only slightly in [16], and 18 rejected a
  noise cap **[0.5]**. The fit budget bounds the search well enough. **Leave.**
- *Generated features.* Explore tries them "on" or "off" as a block, which is coarse, though the
  screens then judge each. **Leave**, and let interactions (gap 2) come first.

## Fixed thresholds in the search

"Data?" says whether the Study could set it. **Keep** marks a cost limit, an error rate or a convention.

| Name, file | Value | Decides | Data? |
|---|---|---|---|
| Main-effect condition, `interactions._screened_pairs_of` | interval excludes 0 | Which pairs compete | **Yes:** drop it (gap 2) |
| `DEFAULT_INTERACTIONS`, `EXPANDED_INTERACTIONS`, `interactions.py` | 10, 25 | Pairs offered | **Yes:** keep those the shuffle test passes |
| `STRONGEST_RULES`, `RULE_CONDITIONS`, `interactions.py` | 10, 2 | RuleFit rules | Partly |
| `SCREEN_BINS`, `SCREEN_LEVELS`, `interactions.py` | 16, 15 | Pair table's grain | Keep |
| `suite.interaction_models`, `rules.json` | 3 | Models that try accepted interactions | **Yes:** all, or by paired gain |
| `RUNNER_UP_CHECK_MODELS`, `search.py` | 3 | Models that recheck interactions | **Yes:** every model tied with the best |
| Paired interval above 0, `search._family_stage_result` | 95%, so 2.5% one side | Leaving `full` | **Yes:** gaps 3 to 5 |
| `STAGES`, `search.py` | a fixed order | Which choice is made first | Partly: the runner-up check covers one |
| `STAND_IN_TREES`, `STAND_IN_DEPTH`, `search.py` | 100, 6 | The tree stand-in | Partly: use the plain fit's settings |
| `STAGE_TRAINING_ROWS`, `search.py` | 50,000 | Stage sample | Keep (cost) |
| `FIRST_RUN_FITS`, `DEFAULT_BUDGET_MINUTES`, `search.py` | 60, 20 | How many candidates | Partly: a finished run's rate is not read |
| `RUNG_TRAINING_ROWS`, `halving.py` | 25k, 75k, 200k | Rows a round | Keep (cost); see "not determined" |
| `RUNG_ADVANCE_SHARE`, `halving.py` | 1/3 | Candidates kept, all models pooled | Keep; the halving literature's usual factor |
| `RUNG_VALIDATION_ROWS`, `FIT_MEMORY_LIMIT`, `halving.py` | 50,000, 1 GiB | Cost | Keep |
| Setting ranges and defaults, `rules.json` | each model's | Where settings are drawn | Partly: say when a pick sits at a range's edge |
| `ALPHA`, `DEFAULT_COPIES`, `shuffle_test.py` | 0.05, 99 | Gate, screens, record | Keep (error rate); raise copies near the line |
| `KNN_NEIGHBOURS` in the gate, `suite_models.py` | 25 | What the gate can see | **Yes:** gap 1 |
| `PRUNE_VIF`, `collinearity.py` | 10 | `pruned` and every screen's list | **Yes:** offer each screen's list unpruned too |
| `BINS`, `screens.py` | 10 | Mutual information's grain | Keep |
| `RELIEF_ROWS`, `RELIEF_NEIGHBOURS`, `screens.py` | 500, 10 | ReliefF | Partly: 500 is few with many columns |
| `CHOSEN_SHARE`, `MOST_FALSE_KEEPS`, `HALF_PAIRS`, `screens.py` | 0.75, 1, 25 | Stability selection | Keep (error bound) |
| `NEIGHBOUR_COLUMNS_AS_IS`, `reduction.py` | 15 | When kNN tries components | **Yes:** always offer; Validation decides |
| `RETAINED_VARIANCE_SHARE`, `reduction.py` | 0.90 | Cap on components | Partly |
| `NEAR_COPY`, `predictor_record.py` | 0.8 | Redundant or uncertain | Partly: a label, chooses nothing |
| `RARE_CLASS_SHARE`, `augmentation.py` | 0.20 | Whether class balance is tried | **Yes:** offer it always |
| `RARE_LEVEL_ROWS`, `suite_models.py` | 100 | Pooling levels into "Other" | **Yes:** compare 100 with a lower floor |
| `TREE_LEAF_ROWS`, `TREE_LEAF_SHARE`, `suite_models.py` | 100, 1% | The shallow tree | Keep (readable) |
| `ELASTIC_NET_FOLDS`, `SVM_FOLDS`, `suite_models.py` | 5, 3 | Inner folds | Keep |
| Boosting's early stopping, scikit-learn's | above 10,000 rows, 10%, 10 rounds | Trees grown | **Yes:** gap 6 |
| `_BIN_CANDIDATE_COUNTS`, `steps_explore_features.py` | 2, 3, 4, 6, 8 | Bins proposed | Already measured |
| `MOST_AUC`, `MOST_R_SQUARED`, `leakage.py` | 0.95, 0.9 | Leaving a Predictor out | Out of scope (0.5's D32) |
| `SHRINK_CYCLES`, `run_file.py` | 3 | Cycles at `shrink` | Keep: it also stops by itself |
| `suite.leaderboard`, `rules.json` | 10 | How far down Confirmation checks | Keep |
| `split.shares`, `run_file.py` | 60/20/20 | Rows a part | Keep; gap 5 is the answer to a small Validation |

## The proposals, ranked

| | Change | New fits | How sure |
|---|---|---|---|
| 1 | A plain fit can overrule the gate | 0 | High: the failure was run on the Toolbox's own gate |
| 2 | No main-effect condition on pairs | 0 to screen | High that it departs from FAST; the replacement is 02's |
| 3 | Choose by mean miss, report the median | 0 | Medium: eight planted rows, fixed lists, number Targets |
| 4 | The lower loss chooses, the interval only claims | 0 | Medium: theory and probe agree; 81 not run |
| 5 | Folds for contested lists | about 4 a contested Family, and the screens again | Medium |
| 6 | Early stopping by whole Units | about 1 a boosting fit above 10,000 rows | High on the defect, low on its size |
| 7 | Every Family on every list; a default forest | about 10; 1 a list | Low to medium |
| 8 | A blend shown as a reference line | 0 | Low need |

3 and 4 change the same picks. Measure them together, or the second will be credited with the first's gain.

## What I could not determine

- Whether 3 and 4 hold on screened lists, class Targets, Units or the orders data. The probe's lists were
  written by hand, one of them the true one, which favours any rule that leaves `full` readily.
- Whether halving at 25,000 rows drops settings that would win at 200,000. 0.5 covered one seed past
  25,000. The third kept is pooled over models, so a slow starter can lose its later rounds. Every
  model still gets a final fit on all rows.
- How large the Unit fault in early stopping is.
- How often a real Target has only an interaction. It decides how much gap 1 matters in practice.
- H2O's own paper and Chen and Yang's study of the one-standard-error rule could not be opened, so neither
  is cited. H2O is cited from its documentation.

**Seen in passing.** `docs/guide/guided-search.md` still says the runner-up for Predictors is tried. The
code stopped that in 0.5's ticket 56.

## Sources

Opened and read in the parts cited, on 2026-12-23.

1. Erickson and others (2020), AutoGluon-Tabular. arxiv.org/abs/2003.06505
2. AutoGluon, `TabularPredictor.fit`. auto.gluon.ai/stable/api/autogluon.tabular.TabularPredictor.fit.html
3. AutoGluon source, `core/utils/utils.py`, `default_holdout_frac`; folds and structure from 2. github.com/autogluon/autogluon
4. AutoGluon source, `tabular/trainer/abstract_trainer.py`, `_retain_better_pruned_models`
5. AutoGluon source, `core/utils/feature_selection.py`, `select_features`
6. auto-sklearn source, `estimators.py`, `resampling_strategy`. github.com/automl/auto-sklearn
7. Feurer and others (2015), Efficient and Robust Automated Machine Learning. NeurIPS 28
8. Feurer and others (2022), Auto-Sklearn 2.0. arxiv.org/abs/2007.04074
9. H2O AutoML documentation. docs.h2o.ai/h2o/latest-stable/h2o-docs/automl.html
10. FLAML source, `automl/automl.py` (`_decide_eval_method`) and `config.py`. github.com/microsoft/FLAML; Wang and others (2021), arxiv.org/abs/1911.04706
11. TPOT source and documentation, `tpot_estimator`. epistasislab.github.io/tpot
12. Gijsbers and others, AMLB: an AutoML Benchmark. arxiv.org/abs/2207.12560
13. Erickson and others (2025), TabArena. arxiv.org/abs/2506.16791
14. Lou, Caruana, Gehrke and Hooker (2013), Accurate intelligible models with pairwise interactions. KDD
15. Cawley and Talbot (2010), On over-fitting in model selection. JMLR 11
16. Schneider, Bischl and Feurer (2025), Overtuning in Hyperparameter Optimization. arxiv.org/abs/2506.19540
17. Stoye (2009), Minimax regret treatment choice with finite samples. J. Econometrics 151 (author's preprint)
18. Heinze, Wallisch and Dunkler (2018), Variable selection: a review. PMC5969114
19. Blum and Hardt (2015), The Ladder. arxiv.org/abs/1502.04585
20. Ambroise and McLachlan (2002), Selection bias in gene extraction. PMC124442
21. Nagler and others (2024), Reshuffling resampling splits. arxiv.org/abs/2405.15393
22. scikit-learn, `HistGradientBoostingRegressor`. scikit-learn.org/stable
23. Caruana and others (2004), Ensemble selection from libraries of models. ICML (corrected version)
24. Tsamardinos and others (2017), Bootstrapping the out-of-sample predictions. arxiv.org/abs/1708.07180
25. Salinas and Erickson (2024), TabRepo. arxiv.org/abs/2311.02971

## The probes

Run once on scikit-learn 1.5.2, one thread, at most 16,000 rows and 40 columns apart from the fresh rows
that judge. Nothing was tuned, so every seed judges. The gate is the Toolbox's own `target_gate_of`; the
models are scikit-learn's with the Toolbox's defaults, not explore's own fits.

**The gate.** `python gate2.py <repo>`:

```python
import sys; sys.path.insert(0,sys.argv[1])
import eda_helper, numpy as np
from eda_helper.target_gate import target_gate_of
from sklearn.ensemble import HistGradientBoostingRegressor as H
from sklearn.tree import DecisionTreeRegressor as D
from sklearn.linear_model import LinearRegression as L
def beats(e0,e1,rng):
    i=rng.integers(0,len(e0),(1000,len(e0))); return np.quantile(np.median(e0[i],1)-np.median(e1[i],1),.025)>0
def wil(k,n):
    z=1.96;p=k/n;c=(p+z*z/2/n)/(1+z*z/n);h=z*np.sqrt(p*(1-p)/n+z*z/4/n/n)/(1+z*z/n);return f"{k}/{n} ({c-h:.2f} to {c+h:.2f})"
for kind,n,noise,S in (("pair",1200,18,40),("pair",1200,38,40),("pair",3000,38,40),("noise",1200,18,200),("noise",3000,38,100)):
    g=b=both=either=0
    for s in range(S):
        rng=np.random.default_rng([s,noise,n,7]); m=n//3; X=rng.normal(size=(n+m,noise+2)); e=rng.normal(size=n+m)
        y=e if kind=="noise" else 1.5*np.sign(X[:,0]*X[:,1])*np.minimum(abs(X[:,0]*X[:,1]),2)+e
        k=not target_gate_of("y","numeric",training_design=X[:n],training_values=y[:n],validation_design=X[n:],validation_values=y[n:],seed=41).refused
        e0=abs(y[n:]-np.median(y[:n])); fits=[H(loss="absolute_error",random_state=0),D(max_depth=3,min_samples_leaf=100,random_state=0),L()]
        errs=[abs(y[n:]-f.fit(X[:n],y[:n]).predict(X[n:])) for f in fits]
        best=beats(e0,min(errs,key=np.median),rng)     # round 3's rule on the best plain fit
        g+=k; b+=best; either+=k or best; both+=best and not k
    print(f"{kind} n={n} noise columns={noise}: gate keeps {wil(g,S)}; best plain fit beats baseline {wil(b,S)}; refused by the gate though a plain fit beats the baseline {both}; either keeps {wil(either,S)}",flush=True)
```

The 12,000-row figure came from the same design with 20 samples for each of 2, 8, 18 and 38 noise columns.

**The rules.** `python rules.py <Training rows> 40`. For heavy tails, the errors are
`rng.standard_t(1.5, size=n)`; for skew, `rng.lognormal(0, 1.2, size=n)`; where every Predictor matters,
`y = X @ np.linspace(.1, .4, 21) + rng.normal(size=n)`:

```python
import numpy as np, sys, json
from sklearn.ensemble import HistGradientBoostingRegressor as H
from sklearn.linear_model import LinearRegression as L
def draw(rng,n):
    X=rng.normal(size=(n,21)); X[:,4]=.97*X[:,0]+np.sqrt(1-.97**2)*X[:,4]
    y=.8*X[:,0]+.8*np.sin(2*X[:,1])+.2*X[:,2]+.6*X[:,3]*X[:,5]+rng.normal(size=n); return X,y
lists={"full":list(range(21)),"relevant":[0,1,2,3,5],"main":[0,1,2],"no_weak":[0,1,3,5],"main_dup":[0,1,4],"half":list(range(13))}
names=list(lists); rows=[]
def fit(m,X,y): return (H(loss="absolute_error",random_state=0) if m=="gb" else L()).fit(X,y)
nT,nV=int(sys.argv[1]),int(sys.argv[1])//3
for s in range(int(sys.argv[2])):
    rng=np.random.default_rng([s,nT]); X,y=draw(rng,nT+nV); W,w=draw(rng,40000)
    fold=rng.permutation(nT)%3; B=rng.integers(0,nV,(500,nV)); C=rng.integers(0,nT+nV,(500,nT+nV))
    for m in ("gb","ols"):
        V={};O={};T={}
        for k,c in lists.items():
            f=fit(m,X[:nT][:,c],y[:nT]); V[k]=abs(y[nT:]-f.predict(X[nT:][:,c])); T[k]=np.median(abs(w-f.predict(W[:,c])))
            o=np.empty(nT)
            for q in range(3):
                a=np.flatnonzero(fold!=q); b=np.flatnonzero(fold==q); o[b]=abs(y[b]-fit(m,X[a][:,c],y[a]).predict(X[b][:,c]))
            O[k]=np.r_[o,V[k]]
        se=np.median(V["full"][B],1).std(); r={"m":m,"best":min(T,key=T.get)}
        for tag,E,I in (("val",V,B),("cross",O,C)):
            for stat,F in (("median",lambda a,axis=None:np.median(a,axis)),("mean",lambda a,axis=None:np.mean(a,axis))):
                loss={k:F(E[k]) for k in names}; b=min(names,key=loss.get)
                d=F(E["full"][I],1)-F(E[b][I],1); z=(loss["full"]-loss[b])/(d.std() or 1)
                for rule,ok in (("lowest",True),("1se",z>1),("interval",np.quantile(d,.025)>0)):
                    p=b if ok else "full"; r[f"{tag} {stat} {rule}"]=[(T[p]-min(T.values()))/se,p]
        rows.append(r)
for m in ("gb","ols"):
    R=[r for r in rows if r["m"]==m]; print("\n",m,nT,len(R),"truly best:",{k:sum(r["best"]==k for r in R) for k in names})
    base=np.array([r["val median interval"][0] for r in R])
    for key in [k for k in R[0] if k not in("m","best")]:
        x=np.array([r[key][0] for r in R]); d=x-base; b=np.random.default_rng(0).integers(0,len(R),(2000,len(R)))
        lo,hi=np.quantile(d[b].mean(1),[.025,.975]); print(f"{key:24s} regret {x.mean():.3f}  less today's {d.mean():+.3f} ({lo:+.3f} to {hi:+.3f}) full kept {np.mean([r[key][1]=='full' for r in R]):.2f}")
```

**The thresholds.** `python theory.py`:

```python
import numpy as np
from scipy.stats import norm
from scipy.optimize import minimize_scalar
print("two options: worst expected regret in paired SEs, switch when d > c")
for c in (0,.5,1,1.645,1.96):
    f=lambda d:-d*norm.cdf(c-d)            # other list truly better by d, kept the default
    g=lambda d:-d*norm.cdf(-c-d)           # truly worse by d, switched
    a=-minimize_scalar(f,bounds=(0,8),method="bounded").fun; b=-minimize_scalar(g,bounds=(0,8),method="bounded").fun
    print(c, round(a,3), round(b,3))
rng=np.random.default_rng(1); n=400_000
print("mean regret, SEs; rows prior mean mu, spread tau; K other lists, shared-noise pairs (corr .5)")
for K in (1,3,6):
  for mu,tau in ((0,.5),(0,1),(0,2),(-1,1),(-2,2)):
    t=rng.normal(mu,tau,(n,K)); e=np.sqrt(.5)*rng.normal(size=(n,1))+np.sqrt(.5)*rng.normal(size=(n,K))
    d=t+e; j=d.argmax(1); r=np.arange(n); best=np.maximum(t.max(1),0)
    print(K,mu,tau,[round(float((best-np.where(d[r,j]>c,t[r,j],0)).mean()),3) for c in (0,.5,1,1.645,1.96)])
```
