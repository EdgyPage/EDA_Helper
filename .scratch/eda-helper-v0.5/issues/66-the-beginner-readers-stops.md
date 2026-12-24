# 66: The beginner readers' wording stops

Type: task
Status: open
Blocked by: 28

## What to build

[D30](../decisions.md#d30---no-cap-on-run-times-the-version-is-050). Apply the stops the
beginner readers left open, then show the user every changed sentence to review:
[03](../reports/03-beginner-reader.md), [08](../reports/08-beginner-reader.md),
[09](../reports/09-beginner-reader.md), [10](../reports/10-beginner-reader.md),
[11](../reports/11-beginner-reader.md) and 28's (in its ticket). Two are decided:

- A first explore run's estimate says plainly which steps it counts: "this counts 3 of 9
  steps; the model steps aren't estimated yet".
- An Experiment Report's index lists its checks before its effects.

## Files

The writers of the sentences each stop names (`run_summary.py`, `run_plan.py`,
`report_run.py`, the Report index's order, `segments.py`'s refusal), their tests, and this
ticket with a table of each changed sentence, before and after. For 50's remaining stops
include `eda_helper/shuffle_test.py`, `tests/toolbox/test_shuffle_test.py`,
`docs/guide/shuffle-test.md` and the rebuilt guide. Include the `run.model()` docstring
in `eda_helper/run.py` and the guide entries in the Comments below.

## Done when

- Each stop is applied or answered in this ticket; the beginner reader reads the result and its
  report is linked; the user has reviewed the table.

## Comments

- From 35's reader. In `approximate-kernel-svm.md` an advantage over
  the linear SVM or SVR cannot by itself establish that a bend helps.
  State which direction is better for an error and for AUC. Describe the
  remaining uncertainty and include the revised sentences in the review.

- From 12's review. The Run and Report test for an open Proposal in
  several places. A missing or stale Decision leaves it open. Give the
  predicate a single home beside `decision_in` in `lineage.py`, use it
  in both Run paths and in the Report, and update 12's table entry and
  tests to point there. Keep `stands` for checking a specific answer.
  Do this as its own behaviour-preserving refactor before the wording
  changes. Include `lineage.py`, the affected Report modules and their
  imports and registry entries in Files.

- 61 makes importance an exception to `confidence-level.md`'s counts. Say which
  intervals use the usual level-dependent count, state the 500 Unit resamples
  for importance and explain in `permutation-importance.md` that at high confidence
  each end depends on very few draws. At 99.9% it lies between the two most
  extreme draws at each end. Avoid claiming the same precision as the usual
  count. Include this in the review table.

- 26's reader found three existing overstatements. In the Report's tie sentence and
  `leaderboard.md`, intervals overlapping the winner's interval need not contain each
  other's point estimates. A paired difference interval that includes zero can still
  allow an important gain or loss. Also correct `random-forest.md`. Differences in
  predictive scores alone cannot establish a nonlinear effect or interaction.
  Include these writers in Files and the before-and-after review.

- 28's second reader found three guide explanations and the model loader's docstring
  that need the same qualification as the Report. In `successive-halving.md`, distinguish
  an unavailable score, which allows the last usable score to stand, from an explicit
  refusal for missing chances, which drops the candidate's earlier score too. In
  `guided-search.md`, a model may have no eligible candidate. In
  `permutation-importance.md` and `run.model()`, a refused fit has a Model card but
  neither an importance measurement nor a saved model to open.
- 63 changes which models need to share the gap for a Lead. Correct `leads.md` and
  `segment-error-measures.md`, `tree-on-errors-and-scan.md` and `segment-clusters.md`
  in the same rebuild. State the top five ranked models for
  each Target or class, or all ranked models when there are fewer. For a persistence
  check, read the same models on later data. The tree and scan use the best retained
  interaction model if available, which can differ from the Leaderboard winner.
  Explain that the checks leave the cause open. Include these sentences in the review.
- 2026-12-21, maintainer, first-hand source check for 50. [Phipson and Smyth](https://arxiv.org/pdf/1603.05766),
  sections 5 and 6.2, distinguish sampling without replacement from the valid, potentially
  conservative plus-one calculation with replacement. State the bound under exchangeability,
  count ties and avoid promising an exact percentage. The [permutation test article](https://en.wikipedia.org/wiki/Permutation_test),
  Method and Limitations, explains the exchangeability assumption. [Benjamini and Hochberg](https://www.dcscience.net/Benjamini-Hochberg-1995-FDR.pdf),
  p. 293, procedure (1) and Theorem 1, give the step-up rule and its independence condition.
  The smallest BH threshold must be attainable for a lone discovery, but several discoveries
  can pass together even if none meets that first threshold. Correct the guide's claim about
  this, keep the raw test's rate separate from a screen's adjustment, then mark the source
  check complete and regenerate the guide. Include these changes in the user's wording table.
- 2026-12-20, maintainer: 50's open wording joins this ticket: its beginner reader's stops 10 to 12 and the five sentences it said claim too much ([its report](../reports/50-beginner-reader.md)).

- 2026-12-22, maintainer, from 36's reader ([its report](../reports/36-beginner-reader.md)). State
  the search path's memory limit as kernel columns at a row count, and say it falls with more
  classes. Say in both sentences that the plain fit has no such limit. Call the memory figure an
  estimate, and don't say halving tried settings for a model it left out. Give 36's
  `CHANGES.md` line sizes. In `approximate-kernel-svm.md` and `successive-halving.md` say the
  default can be lowered, or the model left out of the search, where memory is short.

- 2026-12-22, maintainer, from 65's reader ([its report](../reports/65-beginner-reader.md)). Say on
  the Model card what to do with a fit that didn't converge and whether its scores are in doubt
  (stop 1). Say why a solver can stop early, on the card and in the robust regression, ordered
  Logit and quantile regression entries (stop 2). Cover convergence in the elastic net's entry
  (stop 4). Soften "A fit now stops when it converges" in `CHANGES.md` and the guide, since some
  fits still may not.

- 2026-12-22, maintainer, from 64's reader ([its report](../reports/64-beginner-reader.md)). Done
  with 64's merge: stops 2 and 3, and "up to about" in `CHANGES.md`. Left here: say in the
  Report which case this Target is in and why (stop 1), name the free rounds in the Search plan's
  caption (stop 4), and rename "Fits spent", which also counts scores read again (stop 7).

- 2026-12-23, maintainer, from 51's reader ([its report](../reports/51-beginner-reader.md)). A
  stopped Target's heading shouldn't be "The search's path" (stop 8), and the Run summary's
  caption names the stopped Targets and points to the evidence (stop 10). 72 does the rest. The
  Copilot files that explain the Run file should know `rounds` (stop 14).

- 2026-12-23, maintainer, from 60's reader ([its report](../reports/60-beginner-reader.md)). Say on
  the leaderboard that plain fits still compete on their own scores, whichever list the stage kept
  (stop 1). Where the Report, cards, Run summary and `CHANGES.md` state the list rule, add its
  exception, that the smallest loss wins where no paired interval can be made (2). Give the
  interval's level (3). A card says whether its own model's list was changed (7); define "the
  noise" (9); shorten the Run summary's caption by moving the rule to Model selection (10); say
  the no-interval message once (11). Soften the five sentences it lists as over-claiming.
- The paired-interval rule stays on the predictors stage alone. 18 measured no other.

- 2026-12-23, maintainer, from 72's reader ([its report](../reports/72-beginner-reader.md)). Say how
  many Units the gate's sample left out (stop 5). Without a Unit key, the pass sentence warns of
  time-ordered rows, and the guide says what to do about drift (6). Soften its four over-claiming
  sentences. The Shuffle test entry describes the shuffle inside Units (9; the glossary is done).

- 2026-12-23, maintainer, from 52's reader ([its report](../reports/52-beginner-reader.md)), what 73
  leaves: the searched Model cards' list-choice paragraph puts this model's own result first and
  the version notes last (stop 10). ReliefF's entry says plainly why more noise Predictors helped
  (7) and gives how many datasets it tried. Stability selection's entry drops "matter little", or
  gives its source (9).

- 2026-12-23, maintainer, from 30's reader ([its report](../reports/30-beginner-reader.md)), what 54 and
  73 leave: the k-nearest neighbours and intrinsic dimension entries explain the scaled design
  before naming it and say where 15 comes from (stop 8), say whether a low estimate keeps too few
  components (10), and drop the entry's two over-claims.

- 2026-12-23, maintainer, from 54's reader ([its report](../reports/54-beginner-reader.md)). kNN's
  refusal: shorten it and say it once a page (stop 1), say which columns it read (2), put it first
  on the card with links to the Target gate and shuffle test entries (3, 6), say what a chance pass
  means for a refusal (4) and what a pin gives up (5), and why it scores a yes/no Target by the
  Brier score where the leaderboard uses AUC (8). Soften its three over-claims.
- From 54's text: every caller of `shuffle_test.py` now exists. If all use `ALPHA`, drop the wording
  of `ShuffleTest.sentence` for other thresholds with its test cases, and move the explanation of
  ties and rounding to `docs/guide/shuffle-test.md`. If nothing calls the sentence, delete it.

- 2026-12-23, maintainer, from 74's reader ([its report](../reports/74-beginner-reader.md)), all in
  effects. The Report and guide say that naming a duration also drops Units never at that Node from
  the other estimates that hold it fixed, with how many (stop 1). The claim says "each further hour
  from first start to last end" (2). The Dashboard's graph page checks that a duration's Node has
  exactly the two date columns the run asks for (3). The warning that few Units differ on
  "happened" shows wherever the claim does, the Overview and Confirmation pages too (5). The guide
  and Dashboard say that only events before the outcome count where the graph names an outcome time
  (9; `CHANGES.md` is done). The Lineage says "came after" for events with one time (14).
- From 75's reader ([its report](../reports/75-beginner-reader.md)): the Confirmation caption says what
  a Bayesian network does to the rows every model is scored on (stops 7 and 8), and its older text
  (9, 10).

- 2026-12-23, maintainer: [77](77-the-readers-stops-outside-the-search.md) takes the stops outside the
  search, and lists which. This ticket keeps the rest, and goes last. Read 77's table first, so no
  stop is done twice, and join both tables for the user's review.

- 2026-12-23, maintainer, from 77 ([its reader](../reports/77-beginner-reader.md)). Left here: 09's
  stops in `report_shared_topics.py`, 10's stop 4 and its process performance row, 11's stops in
  `report_run.py`, 36's half in `successive-halving.md`. The Dashboard says when it hasn't read
  `columns.json`, so it couldn't check a duration's dates (77's stop 2). The total-effect-model entry
  says the few-Units warning covers "happened" alone (9; its category sentence is done).
  `robust-regression.md` says what a gap from OLS's coefficients means: some rows drive the straight
  line, so look at those rows before resting a conclusion on either (28). `CHANGES.md` says the
  Dashboard's check fires on a third date too (31). Reword the three over-claims it lists.
  10's stop 3 stays as the index is designed.

- 2026-12-23, maintainer, from 76's reader ([its report](../reports/76-beginner-reader.md)), once 53
  shows the record. An uncertain row says what is uncertain and why no other class fits (stop 1). A
  row where adding a Predictor helped but no fitted model leaned on it says that the two can differ,
  and why (2). A row says why a shared fall in score rules out noise and a shared gain doesn't (3).
  Give both evidence sentences their sizes, and soften the five guide sentences.

- 2026-12-23, maintainer, from 73's second reader ([its report](../reports/73-beginner-reader.md)). A list
  emptied by leaving out rote features isn't another name for `full`: say it held only those (stop
  1, the costliest). Then the rest of 2 and 6, and 4, 5 and 7 to 11, with its over-claims. A pinned
  model alone reads the Markov blanket; no stage tries it.

- 2026-12-23, maintainer, from 78's reader ([its report](../reports/78-beginner-reader.md)). The
  `open_run` printout names the Run file keys that changed. The Dashboard says where a run goes on
  from after a change to `suite.pin`, `suite.settings` and `suite.leaderboard` too. `CHANGES.md` is
  done.

- 2026-12-23, maintainer, from 53's reader ([its report](../reports/53-beginner-reader.md)). First, the
  record's contribution column (stop 1, the costliest): a comparison many Predictors share is said
  once above the table, naming both lists and the cycle, and the row says "not isolated" before any
  number, so a useful Predictor never reads as harmful. Then the gain names its measure and unit (4),
  a stopped Target's row says why its Predictors are uncertain (7), and no link leads to nothing
  (14). "Predictors no model needs" becomes "Predictors no kept model was shown to need", the
  section's heading claims no more than "left out", and interaction-only gets noise's caution.

- 2026-12-23, maintainer, from 62's reader ([its report](../reports/62-beginner-reader.md)). A model
  dropped at `shrink` ends its importance paragraph with "so this card shows no importance table"
  (stop 1). `CHANGES.md` says that a larger `suite.leaderboard` can change which models are checked on
  Confirmation (7). A ruled-out fit's card keeps its two reasons together before the importance (10).
  The Model card list says that only some cards have an importance table (12). The baseline card's
  JSON gives the Report's reason, that it has no Predictor to shuffle (14). Stops 2 and 9 are done.

- 2026-12-23, maintainer, from 56's reader ([its report](../reports/56-beginner-reader.md)), in the words
  56's rule keeps after it is measured. A Family's reason names both fits when they are two different
  models, and says the second "scored lower on these rows" (stop 4). A card says when a comparison
  was made with rote features on and its model has them off (5). `CHANGES.md` explains Family, gives
  the test and says that picks can move; the line above it drops the runner-up check (14).

- 2026-12-23, maintainer, from 55's reader ([its report](../reports/55-beginner-reader.md)). The size
  columns' headers say what they hold (stop 4) and the missing number is shown (5). The smallest-list
  table gives what to write in `suite.pin` to have that list, since one name can have two counts (2).
  The one-SE entry is Green Belt (11). Soften its four over-claims; `CHANGES.md`'s line is done (8). A
  Predictor whose coefficient is 0 counts, since the fit reads its column: say so beside the count.

- 2026-12-23, maintainer. 66 goes last of the tickets that change the Toolbox, after 82 to 86. The
  Copilot files' content, their testing and the persona sweep (87 to 89) follow it. Correct a Copilot
  line here only where this ticket makes it untrue.

- 2026-12-24, maintainer, from 83's reader ([its report](../reports/83-beginner-reader.md)): give the
  count in place of "some" and settle the doubled total (stop 1), give an example of keys within one
  dataset that would become one (5), "would count as two", and the guide's "share that didn't".
- From 86's reader ([its report](../reports/86-beginner-reader.md)). A column at the exposure's own
  Node: don't call the comparison "still fair" just before saying that it could mislead (stop 1). The
  shared-cause reason names the Nodes (2). The Run plan says each reason once, and promises no
  Segment estimates for a graph the search found (3 to 5). One word, Segment, for one thing (7, 11).
  Soften its over-claims: an exposure whose interval holds 0 isn't said to change the Target.

- 2026-12-24, maintainer, from 84's reader ([its report](../reports/84-beginner-reader.md)). The older
  warning on several rows a day says "or the last one up to its outcome" (stop 1). The dates-only
  warning says what to do: attach times, or set a lag of one day (2). The later-row warning says that
  the first limit applies, and the guide what a missing value does (3, 4). The guide's sentence on
  Units of one day sharing a value allows for the cut (7). Narrow "already settled by then" where the
  follow-up days made the cut. `CHANGES.md` is done (10).

- 2026-12-24, maintainer, from 82's reader ([its report](../reports/82-beginner-reader.md)). The
  `rounds` texts, the Plain fit entry and `CHANGES.md` are done. Left: the guide's account of a stop and
  its worked example mention the plain fits, "already predicts it" becomes "is shown to beat the
  baseline on these rows", and that phrase has its size and its chance caveat beside it in the Report.
  A stopped Target's near misses, the plain fits' gains that didn't pass, are left to 0.6.

- 2026-12-24, maintainer: [90](90-what-effects-cannot-count.md) takes the stops of 83 to 86's readers.
  Leave effects to it. With 82 merged, nothing else that changes the search is open: this ticket now
  builds. Sort the Comments by the file they change before starting, and make one commit an area. The
  modules named in older Comments have moved with 80 (`steps_explore_model_*`,
  `steps_explore_search_*`).
- The review table joins 77's, 90's and this ticket's changed sentences in one file for the user,
  `../reports/changed-sentences.md`: the sentence before, after, where it shows, and the stop. Group it
  by page, and leave out changes of a word that alter no meaning, with their count. 90's rows can be
  added when it lands.
