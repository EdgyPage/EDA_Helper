# 15: A model beats the baseline by its average miss, and the Target gate warns

Type: task
Status: resolved
Blocked by: -

## What to build

[D14](../decisions.md#d14---the-baseline-is-the-targets-own-shares) and
[D15](../decisions.md#d15---what-the-search-may-refuse).

- Round 3 (`steps_explore_search_rounds._judged_models_of`) judges a model's gain over the baseline by the mean
  absolute miss, or log loss for classes. The Leaderboard's ranking measure doesn't change.
- The baseline doesn't change: Training's shares, or its median.
- The Target gate keeps its two checks and p-values and stops nothing. The Report says that the evidence was weak and
  that the search ran anyway. 0.5's overrule by a plain fit then has nothing to do, so remove it.
- `rounds` keeps its settings; `gate` and `off` say what each still does.
- A **result change**.

**Measure first.** 0.5's 82 found that plain fits let 35 of 420 small noise Targets through (400 Training rows)
before it corrected for the number compared. 06's 100 noise Studies let none through, at 1,200 Training
rows. Count false finds at 82's size, searched fits included, before anything else is built. Correct for the
number of models compared if the interval's low end is above 0.05.

## Files

`steps_explore_search_rounds.py`, `steps_explore_search_gate.py`, `steps_explore_search.py`, `target_gate.py`,
`report_explore_pruning.py`, `run_file.py`, `run_plan.py`, `notebooks.py`, `dashboard.py`, their tests,
`docs/guide/target-gate.md`, `guided-search.md`, `CONTEXT.md`, `CHANGES.md`.

## Done when

- The false finds are in this ticket, by Target type, with their intervals and the rule that follows.
- Tests: a Target held only by a pair is searched and its model kept; pure noise picks the baseline; a Target with
  heavy-tailed misses behaves the same.
- What the wider search costs on a Target that holds nothing is measured on the example Study.
- The byte check's differences are explained, and the beginner reader has read the change.

## Comments

- 2026-12-24, measure first. **The rule that follows: no correction for the number of models compared, for any
  Target type.** Nothing in the Toolbox was changed. *Corrected 2026-12-25: this stands for number and several-class
  Targets, and for yes/no only while log loss is the measure. The next entry recommends AUC with a correction for
  yes/no, which needs the user's yes, as it changes D14.*

  **What was run.** 1,890 synthetic Studies at `ecea56e1`, one Target each, one row a Unit, 8 Predictors (5
  numbers, 2 categories, a yes/no), default Run file: read, test grid, pruning, then the models step with its
  interactions and whole search. Replaced in memory: the Target gate stops nothing, and round 3's gain is the mean
  absolute miss or log loss, with the same whole-Unit resamples, seed and level. Each model's best fit is still
  chosen by today's ranking measure. In five Studies, the published Leaderboard and the ruled-out record were read
  and agreed with the rule. A run compared 4 models for a number Target and 3 for the others (3 to 8 fits). A
  false find is a Leaderboard led by a model, on any class's board for several classes. The correction (as in 82,
  each interval at 1 - 0.05 / models compared) was read from the same fits.

  Targets that hold nothing (95% Wilson intervals):

  | Target | Training, Validation rows | Model picked, no correction | Plain, searched | Corrected by models |
  |---|---|---|---|---|
  | Number | 400, 400 | 3/300, 1.0% (0.3 to 2.9) | 2, 1 | 0/300 (0.0 to 1.3) |
  | Yes/no | 400, 400 | 0/300, 0.0% (0.0 to 1.3) | 0, 0 | 0/300 (0.0 to 1.3) |
  | Three classes | 400, 400 | 0/300, 0.0% (0.0 to 1.3) | 0, 0 | 0/300 (0.0 to 1.3) |
  | Number | 1,200, 400 | 1/120, 0.8% (0.1 to 4.6) | 0, 1 | 0/120 (0.0 to 3.1) |
  | Yes/no | 1,200, 400 | 1/120, 0.8% (0.1 to 4.6) | 0, 1 | 0/120 (0.0 to 3.1) |
  | Three classes | 1,200, 400 | 0/120, 0.0% (0.0 to 3.1) | 0, 0 | 0/120 (0.0 to 3.1) |
  | Number | 400, 133 | 1/90, 1.1% (0.2 to 6.0) | 0, 1 | 0/90 (0.0 to 4.1) |
  | Yes/no | 400, 133 | 6/90, 6.7% (3.1 to 13.8) | 2, 4 | 1/90, 1.1% (0.2 to 6.0) |
  | Three classes | 400, 133 | 0/90, 0.0% (0.0 to 4.1) | 0, 0 | 0/90 (0.0 to 4.1) |

  Every low end is below 5%, so the ticket's rule asks for no correction. At 82's size each type's whole interval
  is below 5%. A third of a number Target's Studies each had normal, heavy-tailed and skewed noise: 2, 0 and 1 of
  100 at 400, 400. The gate had refused 1,455 of the 1,530, so it is not what keeps the count low.

  **Why it is lower than 82's 35 of 420.** The measure. On the same fits, today's measure would keep a model in
  38 of 300 yes/no Targets at 82's size (AUC, 12.7%) and 5 of 300 number Targets (median miss). A fit of noise
  pays for it in log loss or mean miss, while its AUC falls either side of 0.5.

  **What a correction would cost**, 30 planted Studies a cell: three main effects sharing 5% of the variance, or a
  pair alone holding 20% (for classes, of the number that was cut into them). Model picked, without and with it:

  | Target | Main effects, 400 | Main effects, 1,200 | Pair, 400 | Pair, 1,200 |
  |---|---|---|---|---|
  | Number | 22, 19 | 23, 21 | 22, 22 | 27, 23 |
  | Yes/no | 5, 3 | 14, 7 | 22, 21 | 23, 23 |
  | Three classes | 2, 0 | 10, 6 | 5, 3 | 15, 9 |

  It would lose 33 of 190 real models: 20 of 76 with main effects (26%, 18 to 37) and 13 of 114 with a pair (11%, 7
  to 19). Without the gate, a model was picked in 120 of the 243 planted Studies it refused.

  **For the build:**
  - **Rounding can keep a model that says nothing.** In 539 of the 1,530 noise Studies a searched fit gave the
    baseline's own answer. Its gain was then about 4e-17 with an interval "above 0" in one trial Study, so I counted a
    gain within 1e-9 on every row as 0. Today's code has the fault: in 10 three-class Studies (9 of them noise) it
    kept a model, and all 10 were such ties. The table assumes this guard. Build it, with a test.
  - **The new measure finds fewer weak yes/no Targets.** With main effects, AUC kept a model in 28 of 30 Studies at
    both sizes; log loss kept 5 at 400 and 14 at 1,200. Part of AUC's count is its false finds. D14 chose
    log loss, so this is a cost to state, not a reason to change it here.
  - **Several classes: the fit picked may not be the one judged.** Round 3 judges a model's best fit by log loss, and
    each class's board ranks by AUC. In 12 of 32 picks a board was led by another fit of the kept model, and
    three such fits did far worse than the baseline on Confirmation in log loss. Today's code does the same.

  **What weakens this.**
  - Yes/no at 133 Validation rows, about what the default Split leaves beside 400 Training rows, is unsettled: 3.1%
    to 13.8% holds 5%. The rule as written still says no correction. I added this size as a check before the full
    run, and more Studies there would settle it. *Settled in the next entry: 12 of 390, 3.1% (1.8 to 5.3).*
  - Not run: rows that share Units, more or wider Predictors, models added by `suite.add` (more chances to pass),
    `rounds: shrink`, a rare class, or 0.6's other changes to which pairs reach the search.
  - The planted cells have 30 Studies each, so read the totals rather than one cell.

- 2026-12-25, yes/no Targets: which rule for round 3. **Recommended: judge a yes/no Target by AUC, with each interval
  corrected for every fit compared, as today's code corrects a plain fit that overrules the gate. This changes
  D14, which says log loss for classes, so it is the user's to decide.** Until then rule A is what D14 asks for.
  Number and several-class Targets keep the first entry's rule.

  **What was run.** 1,110 yes/no Studies made as in the first entry, half split 50/50 and half 70/30, each rule read
  from the same fits, with the tie guard in all. 630 repeat the first entry's seeds, and rule A gave the same models,
  picks and gains in every one. The rules, each at 5% in total:
  - **A**: the log loss gain's 95% paired interval is above 0. Not corrected.
  - **B**: the AUC gain's interval is above 0, at 1 - 0.05 / fits compared. This is what
    `_gate_after_plain_fits` (`steps_explore_search_rounds.py`) does through `_judged_models_of`. It counts every
    fit handed to it, not every model, so here the plain and searched fits: 3 to 6 a Study.
  - **B, by model**: the same, counting each model once (3 a Study), so a looser interval.
  - **C**: A or B by model, half the 5% to each: log loss at 97.5%, or AUC at 1 - 0.025 / models.

  Studies with a model picked (95% Wilson intervals):

  | Cell (Training, Validation rows) | A | B | B, by model | C |
  |---|---|---|---|---|
  | Noise 400, 400 | 0/300, 0.0% (0.0 to 1.3) | 8/300, 2.7% (1.4 to 5.2) | 14/300, 4.7% (2.8 to 7.7) | 7/300, 2.3% (1.1 to 4.7) |
  | Noise 1,200, 400 | 1/120, 0.8% (0.1 to 4.6) | 6/120, 5.0% (2.3 to 10.5) | 6/120, 5.0% (2.3 to 10.5) | 5/120, 4.2% (1.8 to 9.4) |
  | Noise 400, 133 | 12/390, 3.1% (1.8 to 5.3) | 15/390, 3.8% (2.3 to 6.2) | 29/390, 7.4% (5.2 to 10.5) | 13/390, 3.3% (2.0 to 5.6) |
  | **All noise** | 13/810, 1.6% (0.9 to 2.7) | 29/810, 3.6% (2.5 to 5.1) | 49/810, 6.0% (4.6 to 7.9) | 25/810, 3.1% (2.1 to 4.5) |
  | Main effects 400, 400 | 8/60, 13.3% (6.9 to 24.2) | 43/60, 71.7% (59.2 to 81.5) | 46/60, 76.7% (64.6 to 85.6) | 42/60, 70.0% (57.5 to 80.1) |
  | Main effects 1,200, 400 | 29/60, 48.3% (36.2 to 60.7) | 50/60, 83.3% (72.0 to 90.7) | 53/60, 88.3% (77.8 to 94.2) | 50/60, 83.3% (72.0 to 90.7) |
  | Main effects 400, 133 | 5/60, 8.3% (3.6 to 18.1) | 10/60, 16.7% (9.3 to 28.0) | 15/60, 25.0% (15.8 to 37.2) | 8/60, 13.3% (6.9 to 24.2) |
  | Pair 400, 400 | 46/60, 76.7% (64.6 to 85.6) | 58/60, 96.7% (88.6 to 99.1) | 58/60, 96.7% (88.6 to 99.1) | 58/60, 96.7% (88.6 to 99.1) |
  | Pair 1,200, 400 | 49/60, 81.7% (70.1 to 89.4) | 59/60, 98.3% (91.1 to 99.7) | 59/60, 98.3% (91.1 to 99.7) | 59/60, 98.3% (91.1 to 99.7) |
  | **All planted** | 137/300, 45.7% (40.1 to 51.3) | 220/300, 73.3% (68.1 to 78.0) | 231/300, 77.0% (71.9 to 81.4) | 217/300, 72.3% (67.0 to 77.1) |

  So of 300 planted Studies A misses 163, B 80, B by model 69 and C 83. AUC with no correction misses 44, but picks
  a model in 115 of 810 noise Studies (14.2%, 12.0 to 16.8).

  **A model can rank well and still give poor chances.** Picks with a worse log loss than the baseline on the 400
  Confirmation rows, and in brackets those clearly worse (a 95% interval wholly below 0):

  | | A | B | B, by model | C |
  |---|---|---|---|---|
  | Planted | 10/137, 7.3% (4.0 to 12.9) [0] | 47/220, 21.4% (16.5 to 27.2) [10] | 54/231, 23.4% (18.4 to 29.2) [14] | 46/217, 21.2% (16.3 to 27.1) [10] |
  | Noise | 11/13 [3] | 26/29 [13] | 43/49 [22] | 22/25 [12] |

  Counting every kept model, not only the pick, B kept 103 worse of 518 on planted Studies (25 clearly), and A 14 of
  281 (1 clearly). Under B, 29 of the 47 worse picks were boosting. The published pick was the judged
  fit in every Study under every rule, as for yes/no both are chosen by AUC.

  **Why B.**
  - B by model fails this ticket's own test at 400 and 133 rows: its low end, 5.2%, is above 5%.
  - B and C can't be told apart here: they differ in 5 planted and 6 noise Studies. No model C kept
    was missed by AUC corrected by model, so its log loss half showed nothing of its own. B needs one interval, on the
    measure the board ranks by, and its code exists.
  - A has the fewest false finds and the best chances, but misses twice as many real Targets.

  **What B costs.** False finds go from 1.6% to 3.6%, and about 1 real pick in 5 gives chances no better than the
  baseline's. So if B is built, **the Report should say when the picked model's log loss isn't better than the
  baseline's on Validation**: its ranking can be used and its chances can't. That sign was there for 8 of B's 10
  clearly worse planted picks, and for 12 of its 13 clearly worse noise picks. Of its 20 planted picks with the sign,
  19 were worse on Confirmation too.

  **What weakens this.**
  - B's intervals reach past 5% in each noise cell (5.2%, 10.5%, 6.2%), and over all noise (5.1%). The low ends don't.
  - B is shown both ways, as the request said "models" and today's code counts fits. The recommendation was
    chosen from the same runs that measure it.
  - 400 Confirmation rows are few, so "worse" includes some chance; "clearly worse" is the safer count.
  - A correction by fits grows stricter as more fits are compared. Only the default 3 models were run. The limits
    in the first entry (shared Units, more Predictors, `suite.add`, `shrink`, a rare class) still hold.

- 2026-12-25, maintainer: what to build, from the two measurements above.
  - **Number Targets:** mean absolute miss, no correction. **Several classes:** log loss, no correction.
  - **Yes/no Targets:** provisionally rule B: AUC, as round 3 reads it today, with the interval corrected for every fit
    compared. D14 says log loss, so the user is asked, and this ticket doesn't merge before they answer. Keep the
    measure and its correction for each Target type in one place, so rule A is a change of one line there and in the
    sentences that name the measure.
  - **The tie guard:** a fit that gives the baseline's own answer has a gain of 0 and never beats it. A test for each type.
  - **Several classes:** the published pick must be a fit that was judged to beat the baseline. Today each class's board
    ranks by AUC and can publish another one.
  - **Chances:** where the picked yes/no model's Validation log loss isn't better than the baseline's, the Report says
    that it ranks rows better than chance, but that its chances are no better than the Target's own shares, so rank
    by them and don't read them as probabilities.
  - The gate's overrule goes, and with it what only it uses. Its correction moves to round 3 for yes/no Targets.

- 2026-12-25, tests phase. Run on today's code, the new tests fail for the missing behaviour, except those that hold what
  must stay: the measures of classes, no correction for number and several-class Targets, and no warning on good
  chances. A throwaway patch (not in the tree) passed those on round 3's measures, correction and ties, and on the pair
  and noise Targets. The class pick, the chances warning and the words were not tried against any code.
  - **Round 3** (`tests/toolbox/test_steps_explore_search.py`, "Round 3's measure for each Target type", through
    `_judged_models_of(rows, fits, level)` with planted predictions): the measure of each Target type, row weights, the
    correction for every fit on yes/no Targets alone, and the tie guard for each type. A tie is told on a Target of any
    scale (1e-12 and 1e9), so a fixed 1e-9 isn't enough.
  - **The models step** (same file, through `searched`): a Target that fails the gate is searched as at `off`; a pair's
    model is kept and noise picks the baseline, on normal and heavy-tailed misses and yes/no; each class's pick is the
    judged fit. The pair is one only a searched fit finds (OLS or logit with one interaction), since today a plain
    boosting fit overrules the gate. **The samples were chosen**: with the patch, the search found the normal-miss pair
    in 5 of 15 seeds (2 to 16), so a search that runs still often misses a pair among 20 noise columns (ticket 14's
    subject). The tests of a stop and of the overrule are gone, and kNN's tests no longer plant a passed gate.
  - **Words**: `test_target_gate.py`, `test_report_explore.py` (the warning, and a yes/no pick's poor chances),
    `test_run_summary.py`, `test_run_plan.py`, `test_dashboard.py`, `test_workflow_notebooks.py` and
    `tests/repo/test_guide_and_glossary_wording.py`. Fixed phrases: "weak", "the search ran anyway", "ranks rows better
    than chance", "own shares", "probabilities".
  - `run_summary.py` isn't in Files but reads `stopped_searches_text`, which says that a search stopped: its caller
    changes with it.
- 2026-12-25, implement phase. Built as the maintainer's entry says. **Rule A or B is one line**, `JUDGED_BY_AUC` in
  `steps_explore_search_rounds.py`: empty, yes/no Targets are judged by log loss with no correction, and the record's
  new `measure` carries the name to the Report (its own sentences for yes/no, `guided-search.md` and `CHANGES.md`
  would still change). Choices left open:
  - A fit ties where every row's loss is within 1e-9 of the baseline's largest one, plus rounding at the Target's scale.
  - For several classes each other fit of a kept model is judged too, and has no rank where it isn't shown better. So a
    class can lead with a fit the ruled-out table doesn't name, but never with one not shown to beat the baseline.
  - The poor-chances warning is in "What explore left out", the only Report module in Files, and not beside the
    leaderboard.
  - Outside Files: `run_summary.py` (the renamed `weak_evidence_text`, and "a run cut short" for "a run that stopped"
    in its caption, which a new test needs), `dashboard.html` and `guide.html` regenerated, and the scaling test's
    planted `predictions_of` now reaches every module that reads it.
  - Not done in this phase: the cost of searching a Target that holds nothing on the example Study, the byte check and
    the reader.
- 2026-12-25, fix phase: `test_kept_fits.py`'s scaling test of later steps reading twice the fits failed once at 2.57x
  (bound 2.5x). Nothing was changed for it: the ticket touches none of the reading code it times. Run alone five times
  each, alternating, on a computer whose timings were noisy, this tree gave 1.87x to 2.44x (5 passes) and the base
  commit `b7f84805` 1.98x to 2.53x (4 passes, 1 failure), so the failure is timing noise the base has too.
- 2026-12-25, review fixes phase.
  - **Fixed.** Round 3's gain comes from `intervals.estimates_with_unit_intervals_of`. `TargetGate.refused` is now
    `failed`, which holds for a Target that only warns and for kNN's own check. `_judged_fit` is gone: `_why_not_shown`
    gives a fit's reason, so no `best` names a fit that isn't. Outside Files, for that rename:
    `steps_explore_search_neighbours.py` and `test_run_summary.py`.
  - **The cost of searching a Target that holds nothing.** The example Study at a tenth of its orders (about 2,000
    Training and 960 Validation rows), `order_value` and `late` each shuffled across orders, explore at its default
    search, one run of each tree on a computer that wasn't checked to be idle. Both Targets fail the gate (p 0.08 and
    0.43). `b7f84805` searched neither; this tree ran one cycle for each and dropped every model.

    | Models step, seconds (first, second sitting) | `b7f84805` | This tree |
    |---|---|---|
    | `late` | 29, 42 | 85, 102 |
    | `order_value` | 168, 148 | 153, 153 |
    | Whole explore run | 455 | 564 |

    So the search cost `late` about 2.4 to 2.9 times its models step, and `order_value` no more than the runs' own
    noise. The full-size Study wasn't run.
  - **Declined: a table of rules for each Target type.** `JUDGED_BY_AUC` is the one place for the measure and its
    correction, and the maintainer's entry leaves the sentences that name the measure to change beside it.
  - **Declined: a separate `confidence` in `_judged_models_of`.** `_loss_of` and `_why_not_shown` read the level from
    `rows`, so a second one could disagree with it.
  - **Not this phase's.** The byte check needs the commit, the beginner reader runs next, and the user's answer on AUC
    for yes/no Targets (D14) still blocks the merge.
  - **Left undone, outside Files:** `copilot/16`, `17`, `20` and `26` still say that the Target gate stops a search, and
    ticket 30 needs a Comment that says so.
  - **The cost of judging one more fit of a several-class Target**, on planted predictions of three classes at the
    default resamples, best of 3: 0.17, 0.32 and 0.64 seconds at 5,000, 10,000 and 20,000 Validation rows, so it
    grows with the rows. Each kept model adds one such comparison for each of its other fits.
- 2026-12-25, wording phase: the beginner reader's report is
  [reports/15-beginner-reader.md](../reports/15-beginner-reader.md) (its absolute path written as `<user folder>`, as
  git holds none).
  - **Fixed, wording only.** Stop 2 (the two names of the mean miss, and the median here against the mean there), 3
    and 4 (the baseline's AUC is 0.5), 6 (whose shares, what a probability would mean, what log loss is), 7 (which part
    of the Report has the warning), 9 (judged by the mean, and an interval that allows for every fit), 10 (predicts
    the same as the baseline), 11 (what "there" and "this measure" are) and 12 (right about what). The guide page is
    regenerated.
  - **For the user, as each changes what a sentence claims or where it stands:** stop 1 (kNN's own check at `gate`),
    3 (why only yes/no is corrected), 5 (the level, and "higher" with one fit), 7 (the warning's place, and none at
    `gate` or `off`), 8 ("so the search went ahead"), 9 (several classes in the Report's change note), 11 ("beats"
    against "is shown to beat"), 13, 14, and the five sentences the reader says claim too much. For 14, a baseline
    pick doesn't always mean that no model was shown to beat it: a number Target's models are judged by the mean miss
    and ranked by the median.
- 2026-12-25, finish phase.
  - **The user said yes** to judging yes/no Targets by AUC, each interval corrected for every fit compared (D25). It is
    no longer provisional, and nothing the user must answer blocks the merge. `JUDGED_BY_AUC`, the way back to rule A,
    is gone.
  - **The poor-chances warning** now comes with the chosen model's other warnings (`_winner_warnings_of`), so it stands
    under the leaderboard on Model selection and in the Report's opening. It is also on the chosen model's Model card,
    and still in "What explore left out". At `gate`, `off` and with no search the scores are there anyway, so it is
    given, without the claim that the model ranks rows better than chance, which no interval tested there.
  - **Each interval's level** is saved with the gain (`gain_level` in `profile:ruled-out`) and shown in the table, since
    a yes/no Target's differs from the run's. The Artifact's caption had named the run's level for every Target.
  - **Outside Files, as the maintainer's hand:** `report_explore_leaderboards.py` and `report_explore_cards.py` (the
    warning), `docs/guide/checking-the-winner.md` (it lists the chosen model's warnings), and `guide.html` and
    `dashboard.html` regenerated. Two older tests that looked for "The search goes ahead for" now look for the new
    words (stop 8).
  - **The reader's stops and claims, before and after** (stops 4, 6, 10 and 12 were done in the wording phase):

    | Stop | Before | After |
    |---|---|---|
    | 1, Report | "the Target gate alone, which warns and leaves nothing out" | "the Target gate alone, which only warns and drops no model, though k-nearest neighbours still has no rank where its own check finds no evidence" |
    | 1, guide | "the Target gate alone, which rules nothing out" | "the Target gate alone, which drops no model. kNN still has no rank where its own check finds no evidence" |
    | 2, Report | "It is measured in mean absolute miss." | "It is measured in mean absolute miss (the scores table's mean absolute error)." A dropped model's reason, `CHANGES.md` and the Target gate entry tie the two names as well |
    | 3, guide | Only that each fit compared is one more chance | "A fit of noise moves its predictions away from the baseline's for no reason. That usually makes the mean absolute miss or the log loss worse, so noise rarely passes on those. AUC reads only the order of the rows, so noise passes on it more often.", with this ticket's counts |
    | 5, Report | "the intervals have a higher level than the run's, to allow for all of them" | "with one fit the interval has the run's level, and with more, a higher one", beside a column "interval level" |
    | 5, guide | "with 4 fits compared in a run at 95%, each has a 98.75% interval" | "with 5 fits compared in a run at 95%, each has a 99% interval ... With one fit, the interval stays at 95%" (the Report would round 98.75%) |
    | 7, guide | "the Report says so in "What explore left out"" | "the Report warns beside the leaderboard, on the model's Model card and in "What explore left out"", and what it says at `gate` and `off` |
    | 8, Report | "so the search went ahead" | "evidence that something predicts this Target. The search runs whatever the gate finds." |
    | 8, gate | "The search goes ahead for value. The better of two simple models showed predictive evidence on these rows, a gain of" | "The Target gate found evidence that something predicts value. The search runs whatever it finds. The better of two simple models gained" |
    | 9, Report | One change note for every Target: "a model of a number Target must have a smaller mean absolute miss", then "now judged by the mean absolute miss" | A note for each Target type, several classes too, each saying that the whole interval must be above 0 |
    | 11, Report | "each other fit has a rank only where it beats the baseline by log loss too" | "any other fit of that model has a rank only where it too is shown to beat the baseline by log loss" |
    | 11, guide | "must beat the baseline by log loss" | "must be shown to beat the baseline by log loss" |
    | 13, Report, guide | "The search works in rounds that only remove" | "The search can start with a check, the Target gate, which only warns. Each round after it only removes." |
    | 13, Run file, Dashboard, notebook | "how much the search rules out" (the first two: "in rounds that only remove") | "how much the search checks and rules out", and `gate` "only checks" |
    | 14, guide | Nothing on a baseline pick | "Where the chosen model is the baseline, no kept model ranked above it. For a number Target that doesn't always mean that none was kept. Models are kept by the mean absolute miss (the mean absolute error), but ranked by the median miss" |
    | Claim 1 | "ranks rows better than chance, but the chances it predicts are no better than" | "ranks rows better than chance on Validation, but the chances it predicts scored no better there than" |
    | Claim 2 | The same sentence, a near tie and a large loss reading alike | The two log losses end the warning everywhere it stands, and the guide says that they tell a near tie from a large gap |
    | Claim 3 | "Each model it ranks was still shown to beat the baseline on Validation" | "each model it ranks was shown to beat the baseline on Validation ... A model can still pass that by luck, so read the chosen model's score on Confirmation" |
    | Claim 4 | "the settings help predict the Target" | "the settings show evidence of predicting the Target" |
    | Claim 5 | "A Target that nothing predicts takes as long to search as any other" | "is now searched too, so a run can take longer. On a small example with two such Targets, fitting and searching the models took about 2 to 3 times as long for one, and no longer for the other" |

  - **For ticket 30**, the Copilot lines this ticket makes stale (`copilot/` is untouched):
    - `00-start-here.md:76`, `05-reading-a-report.md:66` and `24-when-two-index-lines-fit.md:98`: route "the search
      stopped", which no 0.6 Report says. Weak evidence and the poor-chances warning need a route.
    - `16-a-model-warning.md:53-56` (R11): "The search stopped for", and `rounds` at `"off"` "to search it anyway".
    - `17-what-a-word-means.md:52-54`: the Target gate's "its search stops".
    - `20-the-guided-search.md:21` (rounds take out "Targets"), `:37` (P4's "search it anyway"), `:61-62` (R5's `"gate"`
      "stops the search") and `:120-128` (W3, "the search stopped for returned").
    - `26-what-explore-left-out.md:22-23` (rounds "only take things out", yet the first checks), `:47` (P1), `:57-62`
      (R1, R2) and `:98-107` (W1, which quotes a sentence that is gone). R3 (`:63-66`) is still true but doesn't name the
      measure, the level or `gain_level`, and nothing covers the poor-chances warning.
  - **Tests.** `tools/run_tests.py near b7f84805` passed but for one: the guided search entry held "average", a word the
    guide bans. It now says "mean absolute miss", and the guide's own tests pass. Not run: the byte check, which compares
    commits, and the beginner reader again on the new words.
- 2026-12-25, maintainer. The [byte check](../../byte-check/ecea56e1-6233427c.md) finds 103 of 2,986 files different.
  `priority`, whose search the gate used to stop, is now searched, with a searched boosting fit and its card. `late` and
  `order_value` keep their models and scores and gain the measure they are judged by. The rest is wording in the
  Dashboards, notebooks and the library page.
