# 77: The beginner readers' stops outside the search

Type: task
Status: resolved
Blocked by: 74, 75

## What to build

The half of [66](66-the-beginner-readers-stops.md) that no open search ticket touches, split out by
the maintainer on 2026-12-23. 66's text and Comments say what each stop asks and link its report.
This ticket does these, and 66 keeps the rest:

1. **First, as its own behaviour-preserving commit:** one home beside `lineage.decision_in` for
   whether a Proposal is open (a missing or stale Decision leaves it open), used by both Run paths
   and the Report (66's Comment from 12's review).
2. **Effects**, from [74's reader](../reports/74-beginner-reader.md): stops 1, 2, 3, 5, 9 and 14, as
   66's Comment settles them. 3 is a new check on the Dashboard's graph page, with its test.
3. **Confirmation's caption**, from [75's reader](../reports/75-beginner-reader.md): stops 7 to 10.
4. **The Experiment Report's index** lists its checks before its effects. The stops of
   [09](../reports/09-beginner-reader.md), [10](../reports/10-beginner-reader.md) and
   [11](../reports/11-beginner-reader.md) in files this ticket owns.
5. **The shuffle test:** 50's stops 10 to 12 and its five over-claims, the source check 66's Comment
   gives in full, the shuffle inside Units (72's stop 9), and `ShuffleTest.sentence`: delete it if
   nothing calls it, or keep only the wording its callers use. The explanation of ties and rounding
   lives in the guide entry.
6. **Guide entries:** `leaderboard.md`, `random-forest.md`, `confidence-level.md` (61's exception),
   `leads.md`, `segment-error-measures.md`, `tree-on-errors-and-scan.md`, `segment-clusters.md`
   (63), `approximate-kernel-svm.md` (35 and 36), `robust-regression.md`, `ordered-logit.md`,
   `quantile-regression.md` and `elastic-net.md` (65's stops 2 and 4), `intrinsic-dimension.md` and
   `k-nearest-neighbours.md` (30's stops 8 and 10). Rebuild the guide.

A changed sentence never claims more than its evidence, and says less where a shorter one will do.

## Files

- `eda_helper/lineage.py`, `run.py`'s Proposal paths, the Report modules that ask whether a Proposal
  is open, the effects writers, `steps_explore_confirmation.py`'s caption, the Experiment Report's
  index, `shuffle_test.py`, the Dashboard's graph page, and the guide entries above, with their
  tests and generated files.
- Not `steps_explore_models.py`, `search.py`, `report_explore_leaderboards.py`,
  `report_explore_cards.py`, `run_plan.py`, `run_summary.py`, `target_gate.py`, `rules.json` or the
  guide's search and screen entries: other tickets own them. A stop that needs one stays with 66;
  say so in the table.
- `CHANGES.md` where a sentence a user sees changes meaning, and this ticket.

## Done when

- Each stop above is applied or answered here, in one table of every changed sentence, before and
  after, with the stop it answers, for the user's review.
- The byte check of the first commit is the same. After the last, each difference is wording, the
  index's order or the Dashboard's new check.
- The beginner reader has read the result, and its report is linked here.

## Changed sentences

| Stop | Before | After |
|---|---|---|
| 74, 1 | Effect estimation, under Picking only: "A Unit that was never at Picking has no hours there, so it isn't in this estimate." | Under every estimate that moves or holds the duration: "400 Units were never at Picking, or had no visit there the run could use, so they have no hours there and aren't in this estimate, which uses those hours." |
| 74, 1 | `total-effect-model.md`: "so it isn't in that column's estimate." | "so it is left out of that column's estimate and of every estimate that holds the duration fixed, other Nodes' too. The Report's Effect estimation section says how many." |
| 74, 2 | Claim, table and guide: "each further hour at Picking" | "each further hour from first start to last end at Picking" |
| 74, 3 | Dashboard: "Nothing to fix", for a duration without exactly two dates | "An effects run would refuse this graph: " and the run's own refusal, and Save is off. Where the dataset's columns.json isn't read, the page can't know its dates and says nothing. |
| 74, 5 | Overview and Confirmation: the claim alone | The claim with "Whether a Unit had been to Audit is the same for nearly every Unit here (...), so there is little to compare: the estimate rests on those few." |
| 74, 9 | Dashboard: "each Unit's events here, up to its outcome"; "Every column of this Node then leaves out an event that had not ended by the outcome." | "Where the Run file names an outcome time, only events before the Unit's outcome count."; "Where an outcome time is also named, every column of this Node leaves out an event that started before the outcome and ended after it." |
| 74, 9 | Guide: "Only events before the Unit's outcome count." | "Where the Run file names an outcome time (`effects.outcome_time_column`), only events before the Unit's outcome count. Where it names none, every event counts. With an outcome time, an event is judged by its start alone unless the Node names its duration. Naming it leaves out, for every column of that Node, an event that started before the outcome and ended after it, ..." |
| 74, 9 | `CHANGES.md`: "Where the graph names an outcome time" | "Where the Run file names an outcome time", since the graph has no such setting; the entry also says stops 1 and 3's changes |
| 74, 14 | Lineage, events with one time: "ended after its Unit's outcome" | "came after its Unit's outcome". The Nodes table's caption: "left out for coming or ending after" |
| 75, 7 | Caption: "shares no complete Confirmation rows with the other models, so its Confirmation score is unavailable", even where no one needs the score | Only where the score was needed. Otherwise: "...with these models, so it is set aside and doesn't limit the rows they are scored on.", and the Leads' check is still described |
| 75, 8 | Nothing | "The 440 also leave out 40 rows meeting those conditions that the Bayesian network can't predict, whether or not this table lists the network." |
| 75, 9 | Caption: the Training and Validation row counts, and "The rest were left out." | "Every model is scored on the same 440 of 480 Confirmation rows: those the Split didn't leave out, with value and the Unit key present and every Predictor on any of the models' Predictor lists present." |
| 75, 10 | Caption: "The models checked from the Validation part (...): each leaderboard's winner and ...", one long sentence | "This table scores, on the Confirmation part, the models picked on the Validation part, beside the baseline. The models picked are ...: each leaderboard's winner, the best of each other kind of model (family) in its top slots, the best plain fit where a guided search ran, and the best model of each Segment. The 95% intervals resample whole Units, the same resamples for every model (seed ...)." |
| 10, 2 | Index: Experimental design and Design integrity after Effect estimation | Before it. `TOPICS` keeps its one order, so every Report's index moves these two rows |
| 10, 6 | Index: "Another Workflow covers it: the explore or experiment Workflow." | "Another Workflow can cover it: ...", since some cover it only with a setting |
| 10, 9 | "The run's warnings say why." | "The warnings in the run's notebook may say why." |
| 10, 7 | "No what-if scenarios were requested." | "No what-if scenarios were requested. Name one in effects.what_if to cover it." |
| 10, claims | "The design has only one Factor. Name a second Factor in experiment.factors to cover it." | "The design has only one Factor, so there is no interaction to estimate." |
| 50, claims | `shuffle-test.md`: "the relation is unlikely to be noise" | "noise alone would rarely give a relation this strong" |
| 50, claims | The quoted Report sentence, and `ShuffleTest.sentence` | Both gone: nothing called it. "For example, p = 0.01 from 99 copies means no copy did as well as the real rows, which passes at 0.05. That is not a 1% chance that the relation is noise." |
| 66, ties | Ties and rounding explained in the sentence | In the entry: "A copy that ties with the real rows counts as doing as well, so ties can only make p larger. The Toolbox compares the unrounded p with the threshold ..." |
| 72, 9 | The entry had no shuffle inside Units | "The Toolbox can also shuffle the rows inside each Unit, so every Unit keeps its own Target values. ..." |
| 26 | `leaderboard.md`: "any of them could come first on other rows" | "That means only that the intervals overlap: a tied model's score can still lie outside the winner's interval, and overlap doesn't show the models are equally good." |
| 26 | "The plain fit is then just as good a choice, and it is the simpler one to explain." | "These rows then don't show which is better: the search could still have made a gain or a loss, as large as either end of the interval. With an interval from −0.3 to 0.8 minutes, that is a loss of up to 0.3 minutes or a gain of up to 0.8. The plain fit is the simpler one to explain." |
| 26 | `random-forest.md`: "the Target bends, or Predictors work together, in ways a straight line misses"; "the bend is less likely to be a quirk of gradient boosting" | "That is a reason to look for bends, or for Predictors that work together, but the scores alone don't show either."; "the gain doesn't rest on gradient boosting alone" |
| 35 | `approximate-kernel-svm.md`: "A score above the linear SVM's or the linear SVR's says the bends help." | "A lower error is better, and so are a higher AUC and a higher skill. A better score than the linear SVM's or the linear SVR's is a reason to look for bends. It doesn't show that bends are why: ..." |
| 36 | `approximate-kernel-svm.md`: nothing on the search's memory limit | The search leaves out settings estimated to need more than 1 GB, the plain fit has no such limit, and where memory is short: lower `rows` or `components` in `suite.settings`, or pin the model with no choices, `"pin": {"approximate_kernel_svm": {}}`, to keep it out of the search |
| 65, 2 | `robust-regression.md`, `ordered-logit.md`, `quantile-regression.md`: nothing | What converging means, why each solver can stop early, and that the scores still measure the model as it was fitted |
| 65, 4 | `elastic-net.md`: nothing | What the card says of a fold's fit or the final fit that reached its limit, and what could have changed |
| 30, 8 | "scaled design" named before it was described; no reason for 15 | Described, then named. "The Toolbox chose 15 as a cut-off, since reducing a design of few columns made kNN worse on some of the data it was tried on", from 15's research |
| 30, 10 | Nothing on whether a low estimate keeps too few | "The search may then keep too few components and lose something kNN needs. It uses the components only where they are shown better ..." |
| 30, claims | "three components can hold most of what tells one row from another"; "says each column adds something of its own" | "That counts directions and measures no share of the variation, so it doesn't say how much of it three components hold."; "says the rows spread in about as many directions as there are columns" |
| 77, 1 | The duration's refusal, in a run and on the Dashboard: "Attach those two alone, or untick or remove that name, in the next version of the graph." | "Attach those two dates and no other, or untick or remove that name, then save the graph as its next version." |
| 77, 15 | Caption, on `compared_for_first`: "the best of each other family" | "the best of each other kind of model (family)", the words its first list uses |
| 77, 21 | `approximate-kernel-svm.md`: nothing on calibration's direction | "Calibration is better the closer the predicted chances are to the shares that turn out so." |
| 77, 26 | `shuffle-test.md`: "The Target gate uses it" | "The Target gate, the check made before a search for models (see its entry), uses it" |
| 77, 31 | `CHANGES.md`: one Effects item | Two: the second, "Which events and Units those estimates use." |

Answered with no change here:

- Already done before this ticket: 74's stop 4, 75's stops 1 to 6, `confidence-level.md` (61),
  `leads.md`, `segment-error-measures.md`, `tree-on-errors-and-scan.md` and `segment-clusters.md`
  (63), 10's stops 1, 5, 8 and 10, and 50's source check (stop 11 and the Benjamini-Hochberg text).
- 50's stop 10: every Statistics guide entry has that heading, and its first words say the test gives
  p, not an effect. Its stop 12: `shuffle_test.py` isn't a public function, so its docstrings are for
  whoever builds on it.
- 74's stop 2, "with the hours at Picking held fixed": the claim's step now says what the hours are, so
  this shorter name stays.
- Left for 66, in files this ticket doesn't own: 09's stops (`report_shared_topics.py`), 10's stop 4
  and its process performance row (`report_describe.py`, `report_explore.py`), 11's
  (`report_run.py`), 36's half in `successive-halving.md` (a search entry), and the Report's "within each other's intervals" (`report_explore_leaderboards.py`).
  10's stop 3, how many rows of the index link no page, is the index's design, which the user decides.

## Comments

- Tests phase, each seam and its tests, all failing on the missing behaviour: `lineage.is_open(decision)` (`test_lineage.py`); the duration's claim, its count of Units never there, "came after", the few-Units warning on the overview and Confirmation, and `effects.what_if` in the index (`test_effects_models.py`, `test_units.py`, `test_steps_effects.py`, `test_report_effects.py`); the Dashboard's `graph_data()["duration_dates"]`, embedding a new `steps_effects.DURATION_DATES` template with `{name}`, `{duration}` and `{held}`, since `rules.json` isn't this ticket's (`test_dashboard_graph_and_plan.py`, `test_steps_effects.py`); Confirmation's caption (`test_steps_explore.py`); checks before effects in the index (`test_report_experiment.py`); `ShuffleTest.sentence` gone, as nothing calls it, with its two tests (`test_shuffle_test.py`); the guide entries (`test_guide_and_glossary_wording.py`).
- For the implement phase: `PAGE_DURATION_REFUSALS` was written by hand before the page had its check. Run the page's script in Node.js on those four cases, from a scratch folder, and confirm it gives those values. The check belongs beside `graphRefusal`, not in it, since `graph.py` still opens such a graph.
- Read and found already done, so no new test: `confidence-level.md`, `leads.md`, `segment-error-measures.md`, `tree-on-errors-and-scan.md`, `segment-clusters.md`, 74's stop 4, and 75's stops 1 to 6. The table answers them.
- Implement phase: built all six parts; the table above lists each changed sentence. The first commit is `lineage.py`, `report.py`, `report_prepare_cards.py`, `report_results.py`, `report_statements.py`, `run.py` and `test_lineage.py`, which hold nothing else, and its byte check is still to run. Choices: the index's order changed in `TOPICS`, the one order every Report uses; the few-Units warning is read back from the estimate's saved sentences (`effects_models.nearly_alike_warning_in`), so no table gains a column; the Dashboard's check also turns Save off. The page's script, run in Node.js on `PAGE_DURATION_REFUSALS`' four cases, gives those values.
- Implement phase, a tests-phase test's setup changed, no assertion: `test_the_dashboard_words_a_duration_s_dates_as_the_run_s_refusal_does` attached a Clean dataset its Run file didn't list, so the run gave that refusal first. It now lists it.
- Outside Files: `dashboard.html` and `guide.html` regenerated. Not done: `steps_explore_features.py`'s test of an open Proposal (`decision is None or decision["stale"]`) could use `lineage.is_open`; 12's table still names `report_results.is_open`.
- Review-fix phase, fixed: the plural words are an `if`; `every_row` is `rows_before_network`; 36's stop in `approximate-kernel-svm.md`; 10's stops 6 and 9, which are in `report_topics.py`; the Dashboard's test now also holds that drawing the graph calls the check and that it asks for exactly two dates. `guide.html` regenerated.
- Review-fix phase, declined:
  - `steps_explore_features.py`'s own test of an open Proposal: outside Files, and no open ticket owns the file. Left for the maintainer as a commit of its own.
  - `DURATION_DATES` in `rules.json`: that file is another ticket's, and `SEARCHED_GRAPH_NOTES` is embedded the same way.
  - `nearly_alike_warning_in` reading saved prose: the alternative is a new column in the saved effects table for one sentence; the writer and the reader share the one constant.
  - One helper for "present or filled": it would live in `suite_models.py`, outside Files, for a three-word choice.
  - Running the page's script in a test: the user's answer is that no test runs Node.js (`test_dashboard_graph_and_plan.py`'s docstring), and the test the reviewer names holds fixed values from Node.js too. The script hasn't changed since its run there.
- Review-fix phase, Rows for the one-function table:

  | Task | The one function |
  |---|---|
  | Whether a Proposal is open (no Decision, or a stale one) | `lineage.is_open` (0.5's 77; replaces 12's row for `report_results.is_open`) |
  | The few-Units warning in an estimate's saved sentences | `effects_models.nearly_alike_warning_in` (0.5's 77) |
- Wording phase: the beginner reader's report is [reports/77-beginner-reader.md](../reports/77-beginner-reader.md), saved verbatim but for its worktree path, written `<user folder>`. The table above holds each sentence as it now reads.
  - Fixed: stops 1, 3 to 7, 11 to 15, 17, 19 to 23, 25 to 27 and 29 to 31. Stop 14's "plain fit" and "guided search", 23's reason the search caps the components and 31's third date stay as they were.
  - For the user, since each fix would change what a sentence claims: stops 2, 9, 10, 28 and 31's third date, and the reader's three over-claims, two of which quote sentences of `report_explore_leaderboards.py`.
  - Answered, no change: stop 8, the claim's step says what the hours are; stop 16, what decides it differs by Topic and setting; stop 18, every row of the index names its setting this way; stop 24, the Report's half is 66's.
  - A tests-phase expectation changed for stop 1's wording alone: `PAGE_DURATION_REFUSALS`. `guide.html` and `dashboard.html` regenerated.
- Finish phase: the first commit, `be3778f`, holds the refactor alone. Neither byte check has run: `f4266d4` against `be3778f` should be the same, and `be3778f` against the ticket's second commit should differ only in wording, the index's order and the Dashboard's check. The merge records both here.

- 2026-12-23, maintainer, the byte checks. The refactor alone, `f4266d4` against `be3778f`
  ([result](../../byte-check/f4266d4-be3778f.md)): all 3,002 files the same. The rest, `be3778f`
  against `7c6cb9c` ([result](../../byte-check/be3778f-7c6cb9c.md)): 33 files differ, the Report's
  overview, Library, Confirmation and causal structure pages, their `publication.json` files, one
  effects `lineage.json` and the Dashboards. No table of models or scores is among them.
