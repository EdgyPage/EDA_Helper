# Changed sentences, for the user's review

Every sentence 0.5's tickets [77](../issues/77-the-readers-stops-outside-the-search.md) and
[66](../issues/66-the-beginner-readers-stops.md) changed for a beginner reader's stop. A stop is
the reader's ticket, then the stop's number in its report. 90's rows join when it lands.

Left out of 66's tables: 5 changes of a word that alter no meaning, read from its diff. They are
"What the search's rounds ruled out" (now "left out") in the record's title, "how much that list
lowers the loss" ("how much lower its loss is"), "(every Predictor)" said once in a comparison
and not twice, "recorded fit count" ("recorded count of scores") beside the search's graph, and
"a baseline that reads no Predictor" ("the baseline (which reads no Predictor)") in `CHANGES.md`.
77's tables were made without such a count.

## Ticket 66

### The Model selection page: the check before the search

| Before | After | Stop |
|---|---|---|
| Two simple models beat nothing: "was shown to beat the baseline, and that overrules them. Its gain ...", the chance caveat last | "... and that overrules them. A plain fit can also beat the baseline by chance, so this doesn't prove a relation. Its gain ..." | 82, claims |
| Pass without a Unit key: "About 1 Target in 20 with no relation to its Predictors passes this check by chance." | "..., and more often where the rows follow each other in time." | 72, 6 |
| "The sample keeps each Unit's rows together, so a Unit too large for it is left out." | "The sample keeps each Unit's rows together, so it leaves out 1 Unit with more rows than it can hold." With none left out, only that rows are kept together | 72, 5 |
| kNN's refusal, about 12 sentences, opening "a row's nearest Training rows did not show clear predictive evidence on these rows" | "The search refused k-nearest neighbours for value. It predicted the Validation rows worse than the baseline. It read the 25 nearest Training rows by the 24 columns of its full list. ...", 130 words for a number Target with no Unit key, with why the Brier score and not AUC, "About 1 Target in 20 with no relation to its Predictors passes this check by chance, and more often where the rows follow each other in time; that isn't the chance that this refusal misses a weak relation.", and what a pin gives up | 54, 1 2 4 5 8 |
| Heading "The search's path" over a stopped Target | "The check before the search" | 51, 8 |

### The Model selection page: the search's path

| Before | After | Stop |
|---|---|---|
| "... unless another list is shown better: the paired Validation interval for how much that list lowers the loss ... must lie wholly above 0." | The same, then "Where no such interval can be made, the search takes the list with the smallest loss." The page adds that it is a 95% interval for the difference, not either list's own | 60, 2 3 |
| "it lowers the Validation loss (the median miss) by 0.5738, from 60.29 to 59.71, and the paired Validation interval ..." | "Its Validation loss (the median miss) was 0.5738 lower on these rows, 59.71 against 60.29. The paired Validation interval for that difference is from ... to ..."; "shown better ... on these Validation rows" | 54, 56, 60, 73 claims; 73, 3 |
| "from above 0 but below 0.001 to 5.5" | "from 0.0004 to 5.5" | 73, 4 |
| A Family's reason, whose two fits can be of two models: "it lowers the Validation loss" | "These are fits of two different models, and robust_regression on the pruned list scored lower on these rows, so the difference isn't the list's alone." | 56, 4 |
| "even when the difference was within the noise" | "even when the interval for the difference held 0, so the full list could score as well" | 60, 9 |
| The no-interval fact said twice | Once, in the choice's reason | 60, 11 |
| full "same list as: mutual_information", where that list held only rote features | full doesn't name it. "For ols, the mutual_information list held only rote features, which its earlier choice turned off, so nothing was left there to try." | 73, 1 |
| "score the same but hold different Predictors." | "..., so on these rows those they don't share didn't change its score." | 73, 9 |
| A long list: the first 20 names "and more" | The same, "; it leaves out measure_23, measure_24" | 73, 8 |
| "so the score on Confirmation is the check." | "so the check is the score on Confirmation, in the Report's Confirmation section. The paired interval doesn't allow for how many lists were tried." | 73, 10 and claims |
| Stability selection's note: "... before they converged: 115", "or that it kept nothing" always | "Of stability selection's 600 fits, 115 reached their limit ...", and what it kept or that it kept nothing, whichever happened | 73, 11 |
| "Fits spent" as the graph's axis, title and text | "Scores asked for". The Data packet's column keeps its name, fits_spent, which its caption explains | 64, 7 |
| "with up to 25,000 Training rows, later rounds use the same Training rows ..." | "This Target has 9,000 Training rows, no more than the 25,000 the first round can read, so later rounds use the same Training rows. The budget counts no fit where a round only reads a score again." With more rows, it says that instead | 64, 1 |
| "That is at most 26,843,545 rows times components (the kernel columns the fit makes)." | "For this Target a fit that reads 50,000 rows can have up to 536 kernel columns and a fit that reads 200,000 rows can have up to 134 kernel columns (the components setting). ... The number of kernel columns allowed falls as the Target has more classes. The plain fit has no such limit." | 36, 1 2 5 |
| "even its smallest fit would need more than 1 GB of memory. The limit does not apply to its plain fit." | "even its smallest fit is estimated to need more than 1 GB of memory. Its plain fit has no such limit, so it is still made." | 36, 4 and claims |
| "Successive halving then tried settings for each model" | "... for each model the search didn't leave out" | 36, 4 |

### The Model selection page: the leaderboard

| Before | After | Stop |
|---|---|---|
| "The top 6 are within each other's intervals" | "In the top 6, each model's interval overlaps the winner's" | 26, 77 |
| Tied models not all at the top: "The winner and the 3 models marked tied with it are within its interval" | "The intervals of the 3 models marked tied with the winner overlap the winner's" | 26, 77 |
| Nothing on the model named as best with fewer Predictors being of another kind | "which can be a different kind and score better or worse" | 55, 4 |
| Headers "best with fewer" and "median_error with fewer" | "best model with fewer Predictors" and "median error of that model with fewer Predictors" | 55, 4 |
| "a Predictor the model gave no weight still counts" | "A Predictor whose coefficient is 0 still counts, since the fit reads its column." | 55 |
| Nothing on a plain fit whose list the search didn't keep | "A plain fit competes on its own score, whichever Predictor list the search kept, so a list the search didn't keep can still rank first here." | 60, 1 |
| A refusal once for each fit it covers | Once: "knn (full) and knn (pruned) have no rank." and the reason | 54, 1 |
| Smallest lists, table and caption: no cutoff, no pin; "on rows the search hasn't seen, it is too often worse" | Columns "best loss plus one standard error" and "to have the smallest list, in suite.pin"; "in trials on made-up data, some models' smallest lists did worse on new rows than one standard error allows" | 55, 2 5 and claims |
| Size groups: "worse" | "shown worse on these rows" | 55, claims |

### The Model selection page: what explore left out

| Before | After | Stop |
|---|---|---|
| Heading "What explore ruled out" | "What explore left out" | 53, claims |
| Each shared Predictor's row: "using the list with this Predictor instead of the list without it made the Validation score worse by 0.6211 ... so its own part was not isolated." | Row: "Its own part was not isolated in ols, for the whole Target: ..." before any number. Once above the table: "In cycle 1, ols's gain on the grid list over the full list was ... (paired 95% interval ...), and the two lists differ in 44 Predictors." | 53, 1 |
| "Whether it tells anything about the Target is uncertain." | "It wasn't shown to relate to the Target on its own. It isn't classed as noise either, since a model's result speaks against that.", "It isn't classed as interaction-only, since whether it also relates to the Target on its own is uncertain." or "Too little was measured to class it as noise." | 76, 1 |
| "a fitted model relied on it: ols"; "adding it alone improved the Validation score of ols" | Each with its size and interval | 76, claims |
| Nothing on a gain beside a model that didn't lean on the Predictor | "That gain and a model's reliance can differ: the gain compares two fits, one without it, while reliance shuffles it in one fit, which can lean on other Predictors instead." | 76, 2 |
| Noise: nothing on a gain it shares | "A list with it scored better than a list without it. That gain doesn't count here, since the two lists differed in other Predictors too and any of them could have made it." | 76, 3 |
| "any fitted model's importance" unavailable | "..., since no model was kept to measure" | 53, 7 |
| "interaction-only, related to the Target only together with the partner" | "a relation to the Target was shown together with the partner named beside it and none was found alone, which doesn't mean there is none" | 53, claims |
| "The gain is the baseline's Validation loss less the model's best fit's" | The same, and "The loss is the median miss." | 53, 4 |
| "a plain fit, gradient_boosting (full), was shown to beat the baseline" | The same, with its gain and interval, and "A plain fit can beat it by chance too, so that alone doesn't show a relation" | 82, claims |
| Contribution always linked the search's path | Where no two lists were compared: "the search compared no two Predictor lists by a paired interval" | 53, 14 |

### The Model cards

| Before | After | Stop |
|---|---|---|
| "so read this model's scores and any coefficients with care." | What a solver is and why it can stop early, then "Its scores measure the model as it was fitted, so you can compare them with the other models'. Its coefficients, if it has any, are less settled: compare them with those of a model that converged ..." | 65, 1 2 |
| The refusal and "The run did not save this fit" near the card's end | Both first on the card. kNN's links the Target gate and shuffle test entries | 54, 3 6; 62, 10 |
| "An earlier cycle measured its importance ... Permutation importance was not measured for this card." | "... The search dropped it after that, so this card shows no importance table." | 62, 1 |
| The list of cards: nothing on who has a table | "Only some cards have an importance table; the others say why they have none." | 62, 12 |
| The baseline's JSON: "This fit ranks below the top 10 slots ..." | "This model reads no Predictor, so permutation importance has no Predictor to shuffle." | 62, 14 |
| "so here every Predictor means every one but those", for a Family's choice | "so it reads none of them. The comparison can have used a plain fit, which has the rote features on, so it is weaker evidence for this model." | 56, 5 |
| Nothing on whether this model took the list | "This model reads its Family's list." | 60, 7 |

### The Run plan, the Run summary and How this run ran

| Before | After | Stop |
|---|---|---|
| "For the work counted in the Run plan, ..." and "The other 6 steps need sizes known only during the run." | "For the 3 of this run's 9 steps it can count, ..." and "In all, this counts 3 of 9 steps; the model steps aren't estimated yet, since they need sizes known only during the run." | 08, 1 (D30) |
| "The plan counts no fit for a round of halving that uses the same rows as an earlier round." | "Halving goes in rounds, each keeping the best candidates of the one before. Here rounds 2 and 3 use the same rows as round 1, so the plan counts no fit there." | 64, 4 |
| "The Predictors no screen kept and no surviving model needs"; the Dashboard, notebook and Run file: "the Predictors no model needs" | "... that no kept model was shown to need" | 53, claims |
| Run summary's caption: the list rule in full, and each stopped Target's evidence | "The search compared Predictor lists: Model selection in the Report gives its rule ..." and "The search stopped for revenue and scrap. The Target gate found no clear predictive evidence on these rows. Model selection in the Report gives that evidence ..." | 60, 10; 51, 10 |
| "so the parts' times don't add to the step's" | "In a forecast, k and n count across its measures, so one measure can have a single part. The piece's time already counts its parts' times, so adding them to it counts them twice." | 11, 4 |
| Nothing on why a piece ran again | "A later sitting runs a piece again where something it reads has changed, such as a Decision or a Run file key." | 11, 3 |

### Other pages

| Before | After | Stop |
|---|---|---|
| Preparation: "The Split left 2 of the retained rows out of fitting and scoring." | "Of the 11 kept, the Split put 2 in no part, so no model is fitted or scored on them." | 09, 1 |
| "The column covered 7 of 10 rows." | "Its values were found for only 7 of 10 Raw Training rows." | 09, 4 |
| "A dash means the profile has no summary for that measure." | "A dash means the measure doesn't apply to that column: means and ranges are for numbers, level shares for categories." | 09, 5 |
| "There is no saved preparation history for this Clean dataset." | The same, and "To save one, run prepare again and use the Clean dataset it makes." | 09, 3 |
| Index, Data stability: "Describe compares Split parts for drift only over the whole population." | "This run read the Training part alone, so it has no other part of the Split to compare for drift." | 10, 4 |
| Index, Process performance: "No weekly charts or capability measurements." | "This run made no weekly control chart and no capability study.", then what to name in suite.add | 10, 7 |
| A refused Segment score: "some actual or predicted values here are missing. Leave out the rows ..." | "Error measures need an actual and a predicted value on every row. Here a predicted value is missing on 2 of 3 rows." | 28, 1 to 3 |
| open_run: "because something it reads (a dataset, a Run file section, ...) ... has changed" | "because the Run file's suite.budget changed since it ran." The older sentence stays where no key changed | 78, 3 |
| Dashboard: nothing where a dataset's columns.json isn't read | "This page hasn't read the columns.json of clean-picks-1, so it can't check that "Picking", which names a duration, has exactly two date columns. ..." | 77, 2 |
| Dashboard: pin, settings and leaderboard say nothing on reruns | "After a change here in a finished explore run, the run goes on from the models step and keeps every step before it." | 78, 7 |

### The Statistics guide

| Before | After | Stop |
|---|---|---|
| Target gate: "unless a plain fit (below) already predicts it" | "is shown to beat the baseline on these rows"; the worked stop and "A stop means" name the plain fits | 82, 3 and claims |
| Target gate: "To leave the check out, set rounds to off." as the answer to drift | Look at both over time and check whether the relation also shows within one Period; "off" doesn't answer the drift | 72, 6 |
| Target gate: "The test is as valid on the sample as on every row"; "The settings matter within each machine"; "a wrong pass costs computing time"; "The plain fits add a little to this" | "makes the same assumptions as on every row"; "Within a machine, the settings help predict the Target"; "spends time on a search and shows you models of a Target with no relation"; "can add to this", and that shared Units weren't measured | 72 and 82, claims |
| Redundant Predictor: "because something else carries it"; "as its near-copy does"; "wherever you put it"; "would be useful" | "beside a near-copy"; "much as"; "alone or beside others"; "could be useful ... The record doesn't test that." | 76, claims |
| Interaction information: "would score almost as high" | "would usually score nearly as high" | 76, claims |
| ReliefF: "Beside 20 noise Predictors it found site at both sizes: here the trouble is too few Predictors" | Three datasets at each size, and why more noise helped: the nearest rows no longer all came from the order's own site | 52, 7 |
| Stability selection: "A few among the hundreds of fits matter little." | "The more there are, the less certain the list is, and how much a few change it wasn't measured." | 52, 9 |
| One-standard-error rule: Black Belt; "too often to choose by it" | Green Belt; on 160 made-up samples, by model, with the logistic model's list holding each time | 55, 11 and claims |
| Robust regression: how far apart the coefficients are | "A gap means that some rows, those with large misses, pull OLS's straight line. It doesn't say which of the two is right. Look at those rows ..." | 77, 28 |
| kNN: "A kNN pinned in the Run file is never left out" | The pin to write, what it gives up, why the Brier score, and that being left out doesn't show kNN can't work | 54, 4 to 6 and 8 |
| Successive halving: nothing on memory | The 1 GB limit, that the plain fit has none, and what to lower or pin where memory is short | 36 |
| Guided search: "no remaining model's importance interval lies above 0 for it"; "the stand-in reads every other Predictor in its place" | "no kept model was shown to need it"; "A list of those alone then has nothing left to try"; a plain fit can still rank first | 53; 73, 1; 60, 1 |
| The search budget: "The fits of the stages are fixed." | "The stages make the same fits whatever the budget, at most the number shown, since lists that come out the same are fitted once." | 73, 6 and claims |
| Leaderboard: "within each other's intervals"; "the plain fit does about as well on the Confirmation part" | The Report's own sentences, as they now read | 26, 77 |

### CHANGES.md

| Before | After | Stop |
|---|---|---|
| "A fit now stops when it converges" | "More of these fits now run until they converge ... Some may still stop before that." | 65, claims |
| "only where a Study is large enough to meet the limit" | The rows at which a fit with 1,000 kernel columns meets it, by the number of classes | 36, 6 |
| "Explore rules things out"; "Predictors no model needs" | "Explore leaves things out"; "Predictors no kept model was shown to need" | 53, claims |
| "The search changes its Predictor list only on evidence"; "clearly better"; "change less from one run to the next" | The interval's rule, its exception, and no claim on repeated runs | 60, claims |
| "clearly beats its best fit on the full list" | What a Family is, the test, and that picks can move | 56, 14 |
| "kNN is left out where its nearest rows show nothing"; "can move a little" | "show no clear evidence"; "by how much wasn't measured"; the two kinds of shuffle | 54, claims and 14 |
| "To measure more fits, raise suite.leaderboard." | The same, and that it can change which models are checked on Confirmation | 62, 7 |
| The Dashboard "says when the hours lack their start or end date" | Or when the Node holds a third date, and that it can't check before it has read columns.json | 77, 31 and 2 |

### After 66's own reader

Wording only; no claim changed. Stops are those of [66's report](66-beginner-reader.md).

| Before | After | Stop |
|---|---|---|
| Above the Predictor record: "... so the table says "not isolated" for each of those Predictors." | The same, then "Where a row repeats one of these comparisons, it puts the list that holds the row's Predictor first, so the gain's sign there can be the opposite." | 1 |
| Smallest lists: "The last column names those choices too, to copy into the Run file's suite.pin." | The same, then "There, "features" is the choice on rote features and "fills" the one on missing values. A cell that names only "predictors" is complete: a pin takes the plain fit's choice for anything it leaves out." | 3 |
| A stopped Target, what explore left out: "The search's path gives its scores." | "The check before the search gives its scores." | 4 |
| After the list rule: "It is a 95% interval for the difference between the two lists" | "The paired interval is a 95% interval for the difference between the two lists" | 5 |
| "It isn't classed as noise, since a model's result speaks against that." | "It wasn't shown to relate to the Target on its own. It isn't classed as noise either, since a model's result speaks against that." | 7 |
| Smallest lists: nothing on the best list and the kept one | "The best list is the one with the smallest loss here, which need not be the list the search kept." | 8 |
| "The last pair of size columns name the best ranked model" | "The two columns on a model with fewer Predictors name the best ranked model" | 10 |
| `guided-search.md`: "That list serves only the stand-in's later stages." | "The list the search kept serves only the stand-in's later stages." | 12 |
| `guided-search.md`: "A list of those alone then has nothing left to try" | "A list of Predictors made that way alone then has nothing left to try" | 13 |
| kNN's refusal: "Its median absolute error (the median miss) (lower is better) was 0.6671, against the baseline's ..." and "74 did as well" | "Its median absolute error (the median miss) was 0.6671, against the baseline's ... (lower is better)" and "74 did at least as well" | 14 |
| "The limit falls as the Target has more classes." | "The number of kernel columns allowed falls as the Target has more classes." | 16 |
| `CHANGES.md`: "Some still may not." | "Some may still stop before that." | 17 |
| `guided-search.md`: "The Report shows how many components. The Report shows this comparison in a table of its own." | "The Report shows how many components, and shows this comparison in a table of its own." | 18 |

## Ticket 77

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
