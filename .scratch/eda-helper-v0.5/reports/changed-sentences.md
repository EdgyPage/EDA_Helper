# Changed sentences, for the user's review

Every sentence that 0.5's tickets [66](../issues/66-the-beginner-readers-stops.md),
[77](../issues/77-the-readers-stops-outside-the-search.md),
[90](../issues/90-what-effects-cannot-count.md) and
[89](../issues/89-the-personas-read-0.5-s-reports.md) changed because a reader stopped at it:
201 rows (99 from 66, 37 from 77, 34 from 90, 31 from 89).

## The changes that alter what a reader would conclude

Read these first. The rest, by page, are below.

1. **An experiment's effect is one level's, not every level's** (89). "Moving priority from Low to High
   changed order_value by 102.4" now says "with channel at phone". The number is unchanged. It was
   never a mean over the channels.
2. **An effect whose interval holds 0** (90). "Changes scrap by 0.01" is now "shows no clear change in
   scrap: the estimate is 0.01".
3. **One level against the best** (90). It is called higher only where its interval leaves out 0.
4. **A count nobody can give** (90). A Unit whose event has no time was counted as never there. Its count
   is now missing, and the Report says how many Units that leaves out.
5. **A column that stands in for one not measured** (90). "The comparison is still fair" is gone. The text
   says which routes stay closed.
6. **An effect that rests on few Units** (77). Where nearly every Unit is alike in having been to
   a Node or not, the claim now says that the estimate rests on the few that differ.
7. **Left out, not ruled out** (66). "What explore ruled out" is "What explore left out", and "the
   Predictors no model needs" are those "no kept model was shown to need".
8. **A Predictor's own part in a gain** (66, 89). Where two lists differ in several Predictors, a row says
   "not isolated" and gives no number of its own.
9. **Interaction-only** (66). No relation was found for the Predictor alone, "which doesn't mean there is
   none".
10. **Passing the check before the search** (66). A plain fit can beat the baseline by chance, and about 1
    Target in 20 with no relation passes, more where rows follow each other in time.
11. **Drift as the reason for a stop** (66). Setting rounds to "off" doesn't answer it. The guide now says
    to look at both over time.
12. **k-nearest neighbours refused** (66). It predicted these rows worse than the baseline. That doesn't
    show it can't work.
13. **A better Predictor list** (66). It "was 0.5738 lower on these rows". The interval doesn't allow for
    how many lists were tried, so the check is the score on Confirmation.
14. **A list chosen for a Family** (66). Its two fits can be of two models, so the difference isn't the
    list's alone.
15. **The smallest list** (66, 89). It is never the pick. A shorter one did worse on new rows than one
    standard error allows about 1 time in 4 for gradient boosting and 1 in 3 for k-nearest neighbours.
16. **Models marked tied** (66, 77). Their intervals overlap the winner's. That doesn't show the models are
    equally good.
17. **A plain fit whose score ties the search's** (77). It was "just as good a choice". Now the rows don't
    show which is better, and the guide gives the size of the possible loss.
18. **A fit that stopped early** (66, 77). Its scores can still be compared. Its coefficients are less
    settled.
19. **Robust regression apart from OLS** (66, 89). A coefficient outside OLS's interval is a sign that some
    rows pull the line. It doesn't say which of the two is right, and a smaller gap can be chance.
20. **A small p from the shuffle test** (77). It isn't the chance that the relation is noise.
21. **A forest or a kernel SVM that beats a straight line** (77). It is a reason to look for bends and
    doesn't show them.
22. **The strongest pairs** (89). The page now names each stronger pair that its Headline and graph leave
    out, and why.
23. **Rows missing a Predictor** (89). Their mean order_value was "1.744 lower (−15.21 to 17.69)" than the
    other rows'. It is now "1.744 lower (from 17.69 lower to 15.21 higher)", so it shows that the
    difference could go either way.

## Every change, by page

A row's ticket is the one that changed the sentence. Within a page the rows run from 66 to 77, 90 and 89,
so where two rows hold one sentence, the lower one is as it reads now. A stop gives the reader's ticket,
then the stop's number in that reader's report. For 89 it can instead be what a reader missed in round 8
of [the persona sweep](89-persona-sweep.md). A bold opening says where the sentence shows.

Left out of 66's rows are 5 changes of a word that alter no meaning. They are "What the search's rounds
ruled out" (now "left out") in the record's title, "how much that list lowers the loss" ("how much lower
its loss is"), "(every Predictor)" said once in a comparison and not twice, "recorded fit count"
("recorded count of scores") beside the search's graph, and "a baseline that reads no Predictor" ("the
baseline (which reads no Predictor)") in `CHANGES.md`. The other tickets made no such count.

### Explore, Model selection: the check before the search

| Ticket | Before | After | Stop |
|---|---|---|---|
| 66 | Two simple models beat nothing: "was shown to beat the baseline, and that overrules them. Its gain ...", the chance caveat last | "... and that overrules them. A plain fit can also beat the baseline by chance, so this doesn't prove a relation. Its gain ..." | 82, claims |
| 66 | Pass without a Unit key: "About 1 Target in 20 with no relation to its Predictors passes this check by chance." | "..., and more often where the rows follow each other in time." | 72, 6 |
| 66 | "The sample keeps each Unit's rows together, so a Unit too large for it is left out." | "The sample keeps each Unit's rows together, so it leaves out 1 Unit with more rows than it can hold." With none left out, only that rows are kept together | 72, 5 |
| 66 | kNN's refusal, about 12 sentences, opening "a row's nearest Training rows did not show clear predictive evidence on these rows" | "The search refused k-nearest neighbours for value. It predicted the Validation rows worse than the baseline. It read the 25 nearest Training rows by the 24 columns of its full list. ...", 130 words for a number Target with no Unit key, with why the Brier score and not AUC, "About 1 Target in 20 with no relation to its Predictors passes this check by chance, and more often where the rows follow each other in time; that isn't the chance that this refusal misses a weak relation.", and what a pin gives up | 54, 1 2 4 5 8 |
| 66 | Heading "The search's path" over a stopped Target | "The check before the search" | 51, 8 |
| 66 | kNN's refusal: "Its median absolute error (the median miss) (lower is better) was 0.6671, against the baseline's ..." and "74 did as well" | "Its median absolute error (the median miss) was 0.6671, against the baseline's ... (lower is better)" and "74 did at least as well" | 66, 14 |

### Explore, Model selection: the search's path

| Ticket | Before | After | Stop |
|---|---|---|---|
| 66 | "... unless another list is shown better: the paired Validation interval for how much that list lowers the loss ... must lie wholly above 0." | The same, then "Where no such interval can be made, the search takes the list with the smallest loss." The page adds that it is a 95% interval for the difference, not either list's own | 60, 2 3 |
| 66 | "it lowers the Validation loss (the median miss) by 0.5738, from 60.29 to 59.71, and the paired Validation interval ..." | "Its Validation loss (the median miss) was 0.5738 lower on these rows, 59.71 against 60.29. The paired Validation interval for that difference is from ... to ..."; "shown better ... on these Validation rows" | 54, 56, 60, 73 claims; 73, 3 |
| 66 | "from above 0 but below 0.001 to 5.5" | "from 0.0004 to 5.5" | 73, 4 |
| 66 | A Family's reason, whose two fits can be of two models: "it lowers the Validation loss" | "These are fits of two different models, and robust_regression on the pruned list scored lower on these rows, so the difference isn't the list's alone." | 56, 4 |
| 66 | "even when the difference was within the noise" | "even when the interval for the difference held 0, so the full list could score as well" | 60, 9 |
| 66 | The no-interval fact said twice | Once, in the choice's reason | 60, 11 |
| 66 | full "same list as: mutual_information", where that list held only rote features | full doesn't name it. "For ols, the mutual_information list held only rote features, which its earlier choice turned off, so nothing was left there to try." | 73, 1 |
| 66 | "score the same but hold different Predictors." | "..., so on these rows those they don't share didn't change its score." | 73, 9 |
| 66 | A long list: the first 20 names "and more" | The same, "; it leaves out measure_23, measure_24" | 73, 8 |
| 66 | "so the score on Confirmation is the check." | "so the check is the score on Confirmation, in the Report's Confirmation section. The paired interval doesn't allow for how many lists were tried." | 73, 10 and claims |
| 66 | Stability selection's note: "... before they converged: 115", "or that it kept nothing" always | "Of stability selection's 600 fits, 115 reached their limit ...", and what it kept or that it kept nothing, whichever happened | 73, 11 |
| 66 | "Fits spent" as the graph's axis, title and text | "Scores asked for". The Data packet's column keeps its name, fits_spent, which its caption explains | 64, 7 |
| 66 | "with up to 25,000 Training rows, later rounds use the same Training rows ..." | "This Target has 9,000 Training rows, no more than the 25,000 the first round can read, so later rounds use the same Training rows. The budget counts no fit where a round only reads a score again." With more rows, it says that instead | 64, 1 |
| 66 | "That is at most 26,843,545 rows times components (the kernel columns the fit makes)." | "For this Target a fit that reads 50,000 rows can have up to 536 kernel columns and a fit that reads 200,000 rows can have up to 134 kernel columns (the components setting). ... The number of kernel columns allowed falls as the Target has more classes. The plain fit has no such limit." | 36, 1 2 5 |
| 66 | "even its smallest fit would need more than 1 GB of memory. The limit does not apply to its plain fit." | "even its smallest fit is estimated to need more than 1 GB of memory. Its plain fit has no such limit, so it is still made." | 36, 4 and claims |
| 66 | "Successive halving then tried settings for each model" | "... for each model the search didn't leave out" | 36, 4 |
| 66 | After the list rule: "It is a 95% interval for the difference between the two lists" | "The paired interval is a 95% interval for the difference between the two lists" | 66, 5 |
| 66 | "The limit falls as the Target has more classes." | "The number of kernel columns allowed falls as the Target has more classes." | 66, 16 |
| 89 | **Search's path, lists that tie.** "the lists full and relief score the same but hold different Predictors, so on these rows those they don't share didn't change its score." | "the lists full and relief score the same, to the digits shown, though they hold different Predictors. That compares whole lists. It doesn't show that a Predictor only one of them holds has no use, since others can stand in for it." | 66, claim |

### Explore, Model selection: the leaderboard and the smallest lists

| Ticket | Before | After | Stop |
|---|---|---|---|
| 66 | "The top 6 are within each other's intervals" | "In the top 6, each model's interval overlaps the winner's" | 26, 77 |
| 66 | Tied models not all at the top: "The winner and the 3 models marked tied with it are within its interval" | "The intervals of the 3 models marked tied with the winner overlap the winner's" | 26, 77 |
| 66 | Nothing on the model named as best with fewer Predictors being of another kind | "which can be a different kind and score better or worse" | 55, 4 |
| 66 | Headers "best with fewer" and "median_error with fewer" | "best model with fewer Predictors" and "median error of that model with fewer Predictors" | 55, 4 |
| 66 | "a Predictor the model gave no weight still counts" | "A Predictor whose coefficient is 0 still counts, since the fit reads its column." | 55 |
| 66 | Nothing on a plain fit whose list the search didn't keep | "A plain fit competes on its own score, whichever Predictor list the search kept, so a list the search didn't keep can still rank first here." | 60, 1 |
| 66 | A refusal once for each fit it covers | Once: "knn (full) and knn (pruned) have no rank." and the reason | 54, 1 |
| 66 | Smallest lists, table and caption: no cutoff, no pin; "on rows the search hasn't seen, it is too often worse" | Columns "best loss plus one standard error" and "to have the smallest list, in suite.pin"; "in trials on made-up data, some models' smallest lists did worse on new rows than one standard error allows" | 55, 2 5 and claims |
| 66 | Size groups: "worse" | "shown worse on these rows" | 55, claims |
| 66 | Smallest lists: "The last column names those choices too, to copy into the Run file's suite.pin." | The same, then "There, "features" is the choice on rote features and "fills" the one on missing values. A cell that names only "predictors" is complete: a pin takes the plain fit's choice for anything it leaves out." | 66, 3 |
| 66 | Smallest lists: nothing on the best list and the kept one | "The best list is the one with the smallest loss here, which need not be the list the search kept." | 66, 8 |
| 66 | "The last pair of size columns name the best ranked model" | "The two columns on a model with fewer Predictors name the best ranked model" | 66, 10 |
| 89 | **Smallest lists.** "in trials on made-up data, some models' smallest lists did worse on new rows than one standard error allows." | "it is never the pick. ... In trials on 160 made-up samples, gradient boosting's smallest list was shorter than its best one in 55, and in 14 of those it did worse on new rows than one standard error allows. For k-nearest neighbours that was 11 of 31. A model not named here isn't shown to be safer." | 66, claim |
| 89 | **Selection warnings, overview and Model selection.** "gradient_boosting (searched 1) ranks first by the leaderboard in 47.0% ..." | "For order_value, gradient_boosting (searched 1) ranks first by the leaderboard in 47.0% of the Unit resamples on the Confirmation part, under the 50.0% that suite.winner_min_first_share asks for." | round 8: with two Targets won by one model's name, which one is meant |
| 89 | **A model of one prediction.** "gives only 1 distinct predictions" | "gives only 1 distinct prediction" | round 8: grammar |
| 89 | **Smallest lists.** Nothing on shorter lists | "It need not be the shortest list tried: a shorter one whose loss is more than one standard error above the best list's is passed over." The link to what explore left out names the table to look for | round 8: see the task above |

### Explore, Model selection: what explore left out

| Ticket | Before | After | Stop |
|---|---|---|---|
| 66 | Heading "What explore ruled out" | "What explore left out" | 53, claims |
| 66 | Each shared Predictor's row: "using the list with this Predictor instead of the list without it made the Validation score worse by 0.6211 ... so its own part was not isolated." | Row: "Its own part was not isolated in ols, for the whole Target: ..." before any number. Once above the table: "In cycle 1, ols's gain on the grid list over the full list was ... (paired 95% interval ...), and the two lists differ in 44 Predictors." | 53, 1 |
| 66 | "Whether it tells anything about the Target is uncertain." | "It wasn't shown to relate to the Target on its own. It isn't classed as noise either, since a model's result speaks against that.", "It isn't classed as interaction-only, since whether it also relates to the Target on its own is uncertain." or "Too little was measured to class it as noise." | 76, 1 |
| 66 | "a fitted model relied on it: ols"; "adding it alone improved the Validation score of ols" | Each with its size and interval | 76, claims |
| 66 | Nothing on a gain beside a model that didn't lean on the Predictor | "That gain and a model's reliance can differ: the gain compares two fits, one without it, while reliance shuffles it in one fit, which can lean on other Predictors instead." | 76, 2 |
| 66 | Noise: nothing on a gain it shares | "A list with it scored better than a list without it. That gain doesn't count here, since the two lists differed in other Predictors too and any of them could have made it." | 76, 3 |
| 66 | "any fitted model's importance" unavailable | "..., since no model was kept to measure" | 53, 7 |
| 66 | "interaction-only, related to the Target only together with the partner" | "a relation to the Target was shown together with the partner named beside it and none was found alone, which doesn't mean there is none" | 53, claims |
| 66 | "The gain is the baseline's Validation loss less the model's best fit's" | The same, and "The loss is the median miss." | 53, 4 |
| 66 | "a plain fit, gradient_boosting (full), was shown to beat the baseline" | The same, with its gain and interval, and "A plain fit can beat it by chance too, so that alone doesn't show a relation" | 82, claims |
| 66 | Contribution always linked the search's path | Where no two lists were compared: "the search compared no two Predictor lists by a paired interval" | 53, 14 |
| 66 | Above the Predictor record: "... so the table says "not isolated" for each of those Predictors." | The same, then "Where a row repeats one of these comparisons, it puts the list that holds the row's Predictor first, so the gain's sign there can be the opposite." | 66, 1 |
| 66 | A stopped Target, what explore left out: "The search's path gives its scores." | "The check before the search gives its scores." | 66, 4 |
| 66 | "It isn't classed as noise, since a model's result speaks against that." | "It wasn't shown to relate to the Target on its own. It isn't classed as noise either, since a model's result speaks against that." | 66, 7 |
| 89 | **Predictor record, contribution.** "Its own part was not isolated in ols, for the whole Target: the list with this Predictor and the list without it also differed in 5 other Predictors. Using the first left open whether the Validation score improved: the gain was −0.5738 (95% interval −6.074 to 1.991).", once for each comparison | "Its own part was not isolated: each comparison of two lists that added or removed it changed other Predictors too (cycle 1, ols: relief over full)." The numbers are above the table alone | 66, 1 |
| 89 | **Above the record.** "It belongs to the whole change of list, so the table says "not isolated" for each of those Predictors. Where a row repeats one of these comparisons, it puts the list that holds the row's Predictor first, so the gain's sign there can be the opposite." | "It belongs to the whole change of list, not to any one Predictor, so a row that rests on these comparisons names them and says "not isolated", without a number." | 66, 1 |
| 89 | **Record, why: a check is missing.** "Too little was measured to class it as noise. Some evidence was unavailable: the result of the test grid." | "No check that ran showed a relation. It isn't classed as noise, since that needs every check. Some evidence was unavailable: the result of the test grid (this column was made after the test grid ran)." | 66, 6 |
| 89 | **Record, association.** "the result of the test grid was unavailable" | The same, then the reason: "(this column was made after the test grid ran)", "(it gave no p-value for this Predictor)" or "(this run has none for this Target)" | 66, 6 |
| 89 | **Record, why: a shared fall.** "That model leaned on at least one of the Predictors shuffled together, and it may be this one." | "That suggests the model leaned on at least one of the Predictors shuffled together, which may be this one." | 66, claim |
| 89 | **Predictor record.** "relief over full", "since that needs every check", "this run has none for this Target" | "relief compared with full", "Calling it noise needs every check to have run, and one or more didn't", "this run didn't make it for this Target" | beginner reader: M8 to M10 |

### Explore: the Model cards

| Ticket | Before | After | Stop |
|---|---|---|---|
| 66 | "so read this model's scores and any coefficients with care." | What a solver is and why it can stop early, then "Its scores measure the model as it was fitted, so you can compare them with the other models'. Its coefficients, if it has any, are less settled: compare them with those of a model that converged ..." | 65, 1 2 |
| 66 | The refusal and "The run did not save this fit" near the card's end | Both first on the card. kNN's links the Target gate and shuffle test entries | 54, 3 6; 62, 10 |
| 66 | "An earlier cycle measured its importance ... Permutation importance was not measured for this card." | "... The search dropped it after that, so this card shows no importance table." | 62, 1 |
| 66 | The list of cards: nothing on who has a table | "Only some cards have an importance table; the others say why they have none." | 62, 12 |
| 66 | The baseline's JSON: "This fit ranks below the top 10 slots ..." | "This model reads no Predictor, so permutation importance has no Predictor to shuffle." | 62, 14 |
| 66 | "so here every Predictor means every one but those", for a Family's choice | "so it reads none of them. The comparison can have used a plain fit, which has the rote features on, so it is weaker evidence for this model." | 56, 5 |
| 66 | Nothing on whether this model took the list | "This model reads its Family's list." | 60, 7 |
| 89 | **A dropped model's card, and its leaderboard reason.** "The search dropped knn: its best fit, ..." | "This run dropped knn: its best fit, ...", true where the search stopped too | 66, 2 |
| 89 | **kNN's card.** Links to Target gate and The shuffle test on every kNN fit not saved | Those links only where kNN's own check refused it. The card's JSON marks that with `refused_by_neighbour_check` | 66, 2 |

### Explore: Confirmation

| Ticket | Before | After | Stop |
|---|---|---|---|
| 77 | Caption: "shares no complete Confirmation rows with the other models, so its Confirmation score is unavailable", even where no one needs the score | Only where the score was needed. Otherwise: "...with these models, so it is set aside and doesn't limit the rows they are scored on.", and the Leads' check is still described | 75, 7 |
| 77 | Nothing | "The 440 also leave out 40 rows meeting those conditions that the Bayesian network can't predict, whether or not this table lists the network." | 75, 8 |
| 77 | Caption: the Training and Validation row counts, and "The rest were left out." | "Every model is scored on the same 440 of 480 Confirmation rows: those the Split didn't leave out, with value and the Unit key present and every Predictor on any of the models' Predictor lists present." | 75, 9 |
| 77 | Caption: "The models checked from the Validation part (...): each leaderboard's winner and ...", one long sentence | "This table scores, on the Confirmation part, the models picked on the Validation part, beside the baseline. The models picked are ...: each leaderboard's winner, the best of each other kind of model (family) in its top slots, the best plain fit where a guided search ran, and the best model of each Segment. The 95% intervals resample whole Units, the same resamples for every model (seed ...)." | 75, 10 |
| 77 | Caption, on `compared_for_first`: "the best of each other family" | "the best of each other kind of model (family)", the words its first list uses | 77, 15 |
| 89 | **Coverage by Segment, the fold's line.** "Prediction set coverage in each Segment: open to read" | "Prediction set coverage in each Segment: 4 of 36 rows carry a warning, open to read" | round 8: that anything inside warns |
| 89 | **Coverage in each Segment.** "4 of 36 rows carry a warning", undecided rows counted among them | "4 of 36 rows carry a warning and 3 are undecided", where any is | beginner reader: S2 |

### Explore: Segments

| Ticket | Before | After | Stop |
|---|---|---|---|
| 66 | A refused Segment score: "some actual or predicted values here are missing. Leave out the rows ..." | "Error measures need an actual and a predicted value on every row. Here a predicted value is missing on 2 of 3 rows." | 28, 1 to 3 |
| 89 | **Under a Segment graph.** "The graph's linked CSV gives the scores, intervals and full notes for every Segment." | "This table shows the overall row alone. Every Segment's scores, intervals and full notes are in packet/graph/<file>.csv, one row for each Segment." | round 8: see the tasks above |
| 89 | **Under a Segment graph.** "This table shows the overall row alone. Every Segment's scores, intervals and full notes are in ..., one row for each Segment." | "This table shows only the row for all the rows together. The scores, intervals and full notes of every Segment drawn above are in ..., one row for each." | beginner reader: M5 |

### Explore: Patterns and relationships

| Ticket | Before | After | Stop |
|---|---|---|---|
| 89 | **Rows missing a Predictor.** "1.744 lower (−15.21 to 17.69)" | "1.744 lower (from 17.69 lower to 15.21 higher)", where the interval reaches both ways | round 8: it looked at odds with "−17.69 to 15.21" for the same test |

### The Run plan, the Run summary and How this run ran

| Ticket | Before | After | Stop |
|---|---|---|---|
| 66 | "For the work counted in the Run plan, ..." and "The other 6 steps need sizes known only during the run." | "For the 3 of this run's 9 steps it can count, ..." and "In all, this counts 3 of 9 steps; the model steps aren't estimated yet, since they need sizes known only during the run." | 08, 1 (D30) |
| 66 | "The plan counts no fit for a round of halving that uses the same rows as an earlier round." | "Halving goes in rounds, each keeping the best candidates of the one before. Here rounds 2 and 3 use the same rows as round 1, so the plan counts no fit there." | 64, 4 |
| 66 | "The Predictors no screen kept and no surviving model needs"; the Dashboard, notebook and Run file: "the Predictors no model needs" | "... that no kept model was shown to need" | 53, claims |
| 66 | Run summary's caption: the list rule in full, and each stopped Target's evidence | "The search compared Predictor lists: Model selection in the Report gives its rule ..." and "The search stopped for revenue and scrap. The Target gate found no clear predictive evidence on these rows. Model selection in the Report gives that evidence ..." | 60, 10; 51, 10 |
| 66 | "so the parts' times don't add to the step's" | "In a forecast, k and n count across its measures, so one measure can have a single part. The piece's time already counts its parts' times, so adding them to it counts them twice." | 11, 4 |
| 66 | Nothing on why a piece ran again | "A later sitting runs a piece again where something it reads has changed, such as a Decision or a Run file key." | 11, 3 |
| 90 | **Run plan evidence.** a sentence a graph on "the groups of reworked", then "often because the exposure may change the column. For a graph you drew, the Report gives each reason." | a sentence for each reason, said once: "Where an exposure may change a column, the run won't estimate within that column's Segments: temperature within reworked or grade, under causal-graph-1 and causal-graph-5." | 86: 3, 11; 90: 5 |
| 90 | **Run plan evidence, a searched graph.** listed only some columns | "Under causal-graph-4, which the graph search found, the run estimates over every Unit only, and within no Segment." | 86: 4 |
| 90 | **Run plan table caption.** "estimates within every group, however small, of a column the graphs allow ... It is 0 for a column they allow for none" | "once for each Segment, however small, of a column that a graph you drew allows ... It is 0 for a column that no graph you drew allows" | 86: 5 |
| 90 | **Run plan groups table caption.** "An effects run estimates within every group, however small" | "An effects run estimates within a group however small it is", since a graph may rule a group's column out | 86: 5 |

### Every Report: the Topic index and Preparation

| Ticket | Before | After | Stop |
|---|---|---|---|
| 66 | Preparation: "The Split left 2 of the retained rows out of fitting and scoring." | "Of the 11 kept, the Split put 2 in no part, so no model is fitted or scored on them." | 09, 1 |
| 66 | "The column covered 7 of 10 rows." | "Its values were found for only 7 of 10 Raw Training rows." | 09, 4 |
| 66 | "A dash means the profile has no summary for that measure." | "A dash means the measure doesn't apply to that column: means and ranges are for numbers, level shares for categories." | 09, 5 |
| 66 | "There is no saved preparation history for this Clean dataset." | The same, and "To save one, run prepare again and use the Clean dataset it makes." | 09, 3 |
| 66 | Index, Data stability: "Describe compares Split parts for drift only over the whole population." | "This run read the Training part alone, so it has no other part of the Split to compare for drift." | 10, 4 |
| 66 | Index, Process performance: "No weekly charts or capability measurements." | "This run made no weekly control chart and no capability study.", then what to name in suite.add | 10, 7 |
| 77 | Index: Experimental design and Design integrity after Effect estimation | Before it. `TOPICS` keeps its one order, so every Report's index moves these two rows | 10, 2 |
| 77 | Index: "Another Workflow covers it: the explore or experiment Workflow." | "Another Workflow can cover it: ...", since some cover it only with a setting | 10, 6 |
| 77 | "The run's warnings say why." | "The warnings in the run's notebook may say why." | 10, 9 |
| 77 | "No what-if scenarios were requested." | "No what-if scenarios were requested. Name one in effects.what_if to cover it." | 10, 7 |
| 77 | "The design has only one Factor. Name a second Factor in experiment.factors to cover it." | "The design has only one Factor, so there is no interaction to estimate." | 10, claims |

### Describe's Report

| Ticket | Before | After | Stop |
|---|---|---|---|
| 89 | **The strongest pairs.** "The 30 strongest pairs are shown in rank order", over a list opening at 0.999, a Headline of 0.9913 and a graph without the first pair | "... are listed below in rank order", then "The Headline and the graph leave out each pair whose columns go together by how they were made, such as two dates of one row or two columns made from one, since its strength says little new. Here that is ..." | round 8: the Headline looked false: "wrong" in all three of the analyst's views |
| 89 | **Strongest pairs.** "Here that is order_date_days_since_first and billing_date_days_since_first." | "Among the pairs strong enough to lead, that is .... A weaker pair in the list below can be of this kind too." | beginner reader: S3 |

### Effects' Report and its warnings

| Ticket | Before | After | Stop |
|---|---|---|---|
| 77 | Effect estimation, under Picking only: "A Unit that was never at Picking has no hours there, so it isn't in this estimate." | Under every estimate that moves or holds the duration: "400 Units were never at Picking, or had no visit there the run could use, so they have no hours there and aren't in this estimate, which uses those hours." | 74, 1 |
| 77 | Claim, table and guide: "each further hour at Picking" | "each further hour from first start to last end at Picking" | 74, 2 |
| 77 | Overview and Confirmation: the claim alone | The claim with "Whether a Unit had been to Audit is the same for nearly every Unit here (...), so there is little to compare: the estimate rests on those few." | 74, 5 |
| 77 | Lineage, events with one time: "ended after its Unit's outcome" | "came after its Unit's outcome". The Nodes table's caption: "left out for coming or ending after" | 74, 14 |
| 90 | **Units: untimed events warning.** "... no later than its Unit's outcome." | adds "Among all the run's Units, that leaves 2 Units with no value for weight and staffing's staff; 3 Units with no value for pick: count. A Unit's values from staffing are those of the day of its first pick event that counts. An estimate that uses such a column leaves those Units out of its model." | 85: 1; 90: 1, 2, claims |
| 90 | **Lineage of a count, and of "happened".** "0 for a Unit with none"; "no for a Unit with none" | "0 [no] for a Unit never there, or there only after its outcome, and missing for a Unit that had an event there with no time ..." | 85: 1, claims; 90: 8 |
| 90 | **Lineage of a duration.** "A Unit with no event there has no duration" | "A Unit with no event there that counts has no duration" | 85: 1 |
| 90 | **Units: outcome with no time warning.** "7 Units have an outcome with no time ... left out of every estimate." | "7 Units have a row at deliveries, the last Node, with no time in dispatched_at, so nothing shows which events came before the outcome: they are left out of every estimate. If a blank dispatched_at means that the Unit hadn't got there yet, take its row out of that dataset ..." | 85: 4; 90: 6 |
| 90 | **Units: no time column warning.** "couldn't be checked against the outcome or the edges." | adds ": they all count, and some may have come after their Unit's outcome." | 85: 5 |
| 90 | **Nodes' table and caption.** events of Units left out in no column | the columns "events of Units left out", where there are any, and "events that count", where any event doesn't, so that a row adds up, with the sum written out; and what these and a missing end time are | 85: 2, 6; 90: 4 |
| 90 | **Units section.** Units with no outcome time only among the warnings | the warning above moves out of the list into a paragraph of its own, then "The count above doesn't include them." The late starters' sentence says the same of the count | 85: 7; 90: 6 |
| 90 | **Units section, keys written two ways.** "some weren't matched" | "2,851 Units seem to be there under another spelling ... If those are the same Units, the 8,851 counts each of them twice" | 83: 1, claims |
| 90 | **Keys warning.** "so each such Unit counts as two" | "so if they are the same Unit, it would count as two" | 83: claims |
| 90 | **Keys warning, keys of one dataset.** "But 3 different keys at order would then be the same as another key at the same Node" | "But 3 different keys at order, such as "A-01" and "A01", would then no longer be told apart" | 83: 5 |
| 90 | **Caption of what the run read.** "with the share that hadn't reached the last Node and each warning about the data's times" | "with the share that has no outcome at the last Node, the Units left out, and each warning about the data's Unit keys and times" | 83: claims |
| 90 | **Several rows a day warning.** "takes its day's last row (...)" | adds ", or the last one up to its outcome" where an outcome time is checked | 84: 1 |
| 90 | **Dates-only warning.** ends "may have come after it." | adds "Attach times of day. Or set the Run file's effects.keyless_lag_days to 1: each estimate then asks about staffing the day before, not the same day." | 84: 2; 90: 10 |
| 90 | **Later row warning, with follow-up days.** "or after the end of the Unit's 30 follow-up days, isn't read ..., since the outcome was already settled by then" | "or after the end of its 30 follow-up days, whichever comes first, isn't read for that Unit" | 84: 3, claims |
| 90 | **Later row warning.** "so no value from staffing" | adds ": an estimate that uses it leaves them out of its model" | 84: 4; 90: claims |
| 90 | **Every claim whose interval holds 0.** "changes scrap by 0.01" | "shows no clear change in scrap: the estimate is 0.01" | 86: claims |
| 90 | **After an estimate.** nothing on a missing count | "Of the 2,368 Units in the Split parts this estimate reads, 31 Units had a visit to Inspection with no time, so their number of visits before the outcome isn't known. This estimate uses that number, so it leaves them out of its model." For "happened": "so whether they had been there before the outcome isn't known. This estimate uses whether they had". A duration's sentence opens the same way; a second reason opens "Of those 2,368 Units" | 85: 1; 90: 2, 3, claims |
| 90 | **Report, rows dropped.** the Units that hadn't reached the last Node only | a row before it for those left out: "left out of every estimate: 7 Units whose outcome has no time, as the Units section says" | 90: 7 |
| 90 | **A level against the best whose interval holds 0.** "delivery days at site north would be 0.03 higher (...) than at site east" | "delivery days at site north isn't clearly higher or lower than at site east, ...: the estimated difference is 0.03 (...)" | 90: claims |
| 90 | **Why no estimate within a column, a shared cause.** "are each linked to something that leads to reworked" | "temperature is linked to "supplier" and the Target to "humidity", and each of these leads to reworked, so looking within reworked ties the two together, temperature and the Target" | 86 |
| 90 | **A Node standing in for one not measured.** "the comparison is still fair, only less precise" | "that still closes every other route between temperature and the Target (each way the graph links the two, other than temperature's own effect), and the estimate is only less precise" | 86: claims |
| 89 | **How each estimate is made.** "a model of its own, The total-effect model: ..., holding fixed" | "a model of its own (The total-effect model: ...), holding fixed" | round 8: reads as a broken sentence |

### The experiment's Report

| Ticket | Before | After | Stop |
|---|---|---|---|
| 89 | **A Factor's claim and Headline.** "moving priority from Low to High changed order_value by 102.4"; "order_value, priority High less Low" | "moving priority from Low to High, with channel at phone, changed ..."; "order_value, priority High less Low, with channel at phone". Only where another Factor has more than 2 levels | round 8: the number is phone's own difference, not every channel's: checked against the Clean dataset (303.0 less 200.6) |
| 89 | **Effects table, caption.** "... with its interval at the run's confidence level." | The same, then "Where another Factor has more than 2 levels, the effect is read at that Factor's first level." | round 8: the same. `factorial-designs.md` says it too |
| 89 | **Each level against a reference.** Nothing on why 42.03 there is 42.63 in the effects table | "Each difference is between two plain means of the rows, over every level of the other Factors. The table of each term's effect reads its differences from the fit of all the Factors, so the two can differ." | round 8: two numbers for one contrast, called "wrong" |
| 89 | **Two numbers for one Factor.** "The table of each term's effect reads its differences from the fit of all the Factors, so the two can differ." | "In the table of each term's effect, another Factor with more than 2 levels is held at its first level, so a difference there is that level's alone and can differ from the one here." | beginner reader: S1 |
| 89 | **The effects table's caption.** Nothing on a Factor with 2 levels, or on where to see whether the effect differs | "where it has 2, midway between them. The interactions' rows say whether a Factor's effect differs by another's level." | beginner reader: M1, M2 |

### The Dashboard and the notebook

| Ticket | Before | After | Stop |
|---|---|---|---|
| 66 | open_run: "because something it reads (a dataset, a Run file section, ...) ... has changed" | "because the Run file's suite.budget changed since it ran." The older sentence stays where no key changed | 78, 3 |
| 66 | Dashboard: nothing where a dataset's columns.json isn't read | "This page hasn't read the columns.json of clean-picks-1, so it can't check that "Picking", which names a duration, has exactly two date columns. ..." | 77, 2 |
| 66 | Dashboard: pin, settings and leaderboard say nothing on reruns | "After a change here in a finished explore run, the run goes on from the models step and keeps every step before it." | 78, 7 |
| 77 | Dashboard: "Nothing to fix", for a duration without exactly two dates | "An effects run would refuse this graph: " and the run's own refusal, and Save is off. Where the dataset's columns.json isn't read, the page can't know its dates and says nothing. | 74, 3 |
| 77 | Dashboard: "each Unit's events here, up to its outcome"; "Every column of this Node then leaves out an event that had not ended by the outcome." | "Where the Run file names an outcome time, only events before the Unit's outcome count."; "Where an outcome time is also named, every column of this Node leaves out an event that started before the outcome and ended after it." | 74, 9 |
| 77 | The duration's refusal, in a run and on the Dashboard: "Attach those two alone, or untick or remove that name, in the next version of the graph." | "Attach those two dates and no other, or untick or remove that name, then save the graph as its next version." | 77, 1 |

### The Statistics guide

| Ticket | Before | After | Stop |
|---|---|---|---|
| 66 | Target gate: "unless a plain fit (below) already predicts it" | "is shown to beat the baseline on these rows"; the worked stop and "A stop means" name the plain fits | 82, 3 and claims |
| 66 | Target gate: "To leave the check out, set rounds to off." as the answer to drift | Look at both over time and check whether the relation also shows within one Period; "off" doesn't answer the drift | 72, 6 |
| 66 | Target gate: "The test is as valid on the sample as on every row"; "The settings matter within each machine"; "a wrong pass costs computing time"; "The plain fits add a little to this" | "makes the same assumptions as on every row"; "Within a machine, the settings help predict the Target"; "spends time on a search and shows you models of a Target with no relation"; "can add to this", and that shared Units weren't measured | 72 and 82, claims |
| 66 | Redundant Predictor: "because something else carries it"; "as its near-copy does"; "wherever you put it"; "would be useful" | "beside a near-copy"; "much as"; "alone or beside others"; "could be useful ... The record doesn't test that." | 76, claims |
| 66 | Interaction information: "would score almost as high" | "would usually score nearly as high" | 76, claims |
| 66 | ReliefF: "Beside 20 noise Predictors it found site at both sizes: here the trouble is too few Predictors" | Three datasets at each size, and why more noise helped: the nearest rows no longer all came from the order's own site | 52, 7 |
| 66 | Stability selection: "A few among the hundreds of fits matter little." | "The more there are, the less certain the list is, and how much a few change it wasn't measured." | 52, 9 |
| 66 | One-standard-error rule: Black Belt; "too often to choose by it" | Green Belt; on 160 made-up samples, by model, with the logistic model's list holding each time | 55, 11 and claims |
| 66 | Robust regression: how far apart the coefficients are | "A gap means that some rows, those with large misses, pull OLS's straight line. It doesn't say which of the two is right. Look at those rows ..." | 77, 28 |
| 66 | kNN: "A kNN pinned in the Run file is never left out" | The pin to write, what it gives up, why the Brier score, and that being left out doesn't show kNN can't work | 54, 4 to 6 and 8 |
| 66 | Successive halving: nothing on memory | The 1 GB limit, that the plain fit has none, and what to lower or pin where memory is short | 36 |
| 66 | Guided search: "no remaining model's importance interval lies above 0 for it"; "the stand-in reads every other Predictor in its place" | "no kept model was shown to need it"; "A list of those alone then has nothing left to try"; a plain fit can still rank first | 53; 73, 1; 60, 1 |
| 66 | The search budget: "The fits of the stages are fixed." | "The stages make the same fits whatever the budget, at most the number shown, since lists that come out the same are fitted once." | 73, 6 and claims |
| 66 | Leaderboard: "within each other's intervals"; "the plain fit does about as well on the Confirmation part" | The Report's own sentences, as they now read | 26, 77 |
| 66 | `guided-search.md`: "That list serves only the stand-in's later stages." | "The list the search kept serves only the stand-in's later stages." | 66, 12 |
| 66 | `guided-search.md`: "A list of those alone then has nothing left to try" | "A list of Predictors made that way alone then has nothing left to try" | 66, 13 |
| 66 | `guided-search.md`: "The Report shows how many components. The Report shows this comparison in a table of its own." | "The Report shows how many components, and shows this comparison in a table of its own." | 66, 18 |
| 77 | `total-effect-model.md`: "so it isn't in that column's estimate." | "so it is left out of that column's estimate and of every estimate that holds the duration fixed, other Nodes' too. The Report's Effect estimation section says how many." | 74, 1 |
| 77 | Guide: "Only events before the Unit's outcome count." | "Where the Run file names an outcome time (`effects.outcome_time_column`), only events before the Unit's outcome count. Where it names none, every event counts. With an outcome time, an event is judged by its start alone unless the Node names its duration. Naming it leaves out, for every column of that Node, an event that started before the outcome and ended after it, ..." | 74, 9 |
| 77 | `shuffle-test.md`: "the relation is unlikely to be noise" | "noise alone would rarely give a relation this strong" | 50, claims |
| 77 | The quoted Report sentence, and `ShuffleTest.sentence` | Both gone: nothing called it. "For example, p = 0.01 from 99 copies means no copy did as well as the real rows, which passes at 0.05. That is not a 1% chance that the relation is noise." | 50, claims |
| 77 | Ties and rounding explained in the sentence | In the entry: "A copy that ties with the real rows counts as doing as well, so ties can only make p larger. The Toolbox compares the unrounded p with the threshold ..." | 66, ties |
| 77 | The entry had no shuffle inside Units | "The Toolbox can also shuffle the rows inside each Unit, so every Unit keeps its own Target values. ..." | 72, 9 |
| 77 | `leaderboard.md`: "any of them could come first on other rows" | "That means only that the intervals overlap: a tied model's score can still lie outside the winner's interval, and overlap doesn't show the models are equally good." | 26 |
| 77 | "The plain fit is then just as good a choice, and it is the simpler one to explain." | "These rows then don't show which is better: the search could still have made a gain or a loss, as large as either end of the interval. With an interval from −0.3 to 0.8 minutes, that is a loss of up to 0.3 minutes or a gain of up to 0.8. The plain fit is the simpler one to explain." | 26 |
| 77 | `random-forest.md`: "the Target bends, or Predictors work together, in ways a straight line misses"; "the bend is less likely to be a quirk of gradient boosting" | "That is a reason to look for bends, or for Predictors that work together, but the scores alone don't show either."; "the gain doesn't rest on gradient boosting alone" | 26 |
| 77 | `approximate-kernel-svm.md`: "A score above the linear SVM's or the linear SVR's says the bends help." | "A lower error is better, and so are a higher AUC and a higher skill. A better score than the linear SVM's or the linear SVR's is a reason to look for bends. It doesn't show that bends are why: ..." | 35 |
| 77 | `approximate-kernel-svm.md`: nothing on the search's memory limit | The search leaves out settings estimated to need more than 1 GB, the plain fit has no such limit, and where memory is short: lower `rows` or `components` in `suite.settings`, or pin the model with no choices, `"pin": {"approximate_kernel_svm": {}}`, to keep it out of the search | 36 |
| 77 | `robust-regression.md`, `ordered-logit.md`, `quantile-regression.md`: nothing | What converging means, why each solver can stop early, and that the scores still measure the model as it was fitted | 65, 2 |
| 77 | `elastic-net.md`: nothing | What the card says of a fold's fit or the final fit that reached its limit, and what could have changed | 65, 4 |
| 77 | "scaled design" named before it was described; no reason for 15 | Described, then named. "The Toolbox chose 15 as a cut-off, since reducing a design of few columns made kNN worse on some of the data it was tried on", from 15's research | 30, 8 |
| 77 | Nothing on whether a low estimate keeps too few | "The search may then keep too few components and lose something kNN needs. It uses the components only where they are shown better ..." | 30, 10 |
| 77 | "three components can hold most of what tells one row from another"; "says each column adds something of its own" | "That counts directions and measures no share of the variation, so it doesn't say how much of it three components hold."; "says the rows spread in about as many directions as there are columns" | 30, claims |
| 77 | `approximate-kernel-svm.md`: nothing on calibration's direction | "Calibration is better the closer the predicted chances are to the shares that turn out so." | 77, 21 |
| 77 | `shuffle-test.md`: "The Target gate uses it" | "The Target gate, the check made before a search for models (see its entry), uses it" | 77, 26 |
| 90 | **Guide, total-effect model: a count, "happened".** a Unit never there only | adds what a visit with no time does to each | 85: 1 |
| 90 | **Guide: events with no time.** "what can't be placed in time is left out" | "an event with no time is left out, since nothing shows that it came before the outcome", with the Units it leaves with no value | 85: 3, claims |
| 90 | **Guide: outcome with no time; no time column.** the rule alone | what to do about a blank date; why a missing column keeps every event | 85: 3, 4 |
| 90 | **Guide: a Node with no Unit key.** "every Unit passing on one day shares its value"; no value | "Units passing on one day share its values, or most do"; its Units leave the estimate; a lag of one day | 84: 2, 4, 7 |
| 90 | **Guide: the share with no Target.** "the share that didn't" | "the share with no outcome there", some of whom may have their key written another way | 83: claims |
| 90 | **Guide: how to read it.** nothing on an interval that holds 0 | what "shows no clear change in" means | 86: claims |
| 90 | **Guide, adjustment sets.** "Looking within one level of a Grouping or Period column"; "within a column's levels" | "Looking within one Segment"; "within the Segments of a column" | 86: 11 |
| 90 | **Guide and CHANGES.md: intervals.** nothing | a level is higher or lower only where its interval leaves out 0; a category's levels, compared together, have wider intervals (the guide), and no other interval is widened for how many estimates the run makes | 90: claims |
| 89 | **`one-se-rule.md`.** "about 1 time in 4 for gradient boosting and 1 in 3 for k-nearest neighbours. The logistic model's (Logit's) held each time." | "about 1 time in 4 for gradient boosting (14 of 55) and 1 in 3 for k-nearest neighbours (11 of 31). The logistic model's (Logit's) was shorter only 10 times. It held in all 10, too few to show that it always would." Counts from 27's research | 66, claim |
| 89 | **`robust-regression.md`, a fit that didn't converge.** "Compare its coefficients with OLS's before you use them: where they differ, some rows pull the straight line, so look at those rows first." | "Compare its coefficients with OLS's before you use them. Where one lies outside OLS's interval, it is a sign that some rows pull the straight line, so look at the rows with large misses first." | 66, claim |
| 89 | **`robust-regression.md`, its effect size.** "A gap means that some rows, those with large misses, pull OLS's straight line. It doesn't say which of the two is right. Look at those rows before you rest a conclusion on either." | "A coefficient outside OLS's interval is a sign that a few rows with large misses, or misses spread more on one side, pull OLS's straight line. A smaller gap can be chance. Neither says which of the two is right. Look at the rows with large misses before you rest a conclusion on either." | 66, claim |
| 89 | **`relieff.md`.** "More noise helped because it changed which rows were nearest: they no longer all came from the order's own site, so site could differ between them. The trouble here is too few Predictors, not too many." | "A likely reason is that more Predictors change which rows are nearest: they need not all come from the order's own site, so site can differ between them. In these trials the trouble came with too few Predictors, not too many." | 66, claim |
| 89 | **one-se-rule, factorial-designs, robust-regression, relieff.** The trials' "depended on the model", "A smaller gap can be chance", "too few Predictors, not too many" with nothing to do | "differed between the models, on few samples each", "A smaller gap isn't taken as a sign of either", "look at its result in the other screens"; where every other Factor has two levels, the effect is read midway between them | beginner reader: M2, M11 to M13 |

### CHANGES.md

| Ticket | Before | After | Stop |
|---|---|---|---|
| 66 | "A fit now stops when it converges" | "More of these fits now run until they converge ... Some may still stop before that." | 65, claims |
| 66 | "only where a Study is large enough to meet the limit" | The rows at which a fit with 1,000 kernel columns meets it, by the number of classes | 36, 6 |
| 66 | "Explore rules things out"; "Predictors no model needs" | "Explore leaves things out"; "Predictors no kept model was shown to need" | 53, claims |
| 66 | "The search changes its Predictor list only on evidence"; "clearly better"; "change less from one run to the next" | The interval's rule, its exception, and no claim on repeated runs | 60, claims |
| 66 | "clearly beats its best fit on the full list" | What a Family is, the test, and that picks can move | 56, 14 |
| 66 | "kNN is left out where its nearest rows show nothing"; "can move a little" | "show no clear evidence"; "by how much wasn't measured"; the two kinds of shuffle | 54, claims and 14 |
| 66 | "To measure more fits, raise suite.leaderboard." | The same, and that it can change which models are checked on Confirmation | 62, 7 |
| 66 | The Dashboard "says when the hours lack their start or end date" | Or when the Node holds a third date, and that it can't check before it has read columns.json | 77, 31 and 2 |
| 66 | `CHANGES.md`: "Some still may not." | "Some may still stop before that." | 66, 17 |
| 77 | `CHANGES.md`: "Where the graph names an outcome time" | "Where the Run file names an outcome time", since the graph has no such setting; the entry also says stops 1 and 3's changes | 74, 9 |
| 77 | `CHANGES.md`: one Effects item | Two: the second, "Which events and Units those estimates use." | 77, 31 |
| 90 | **CHANGES.md.** "within groups the cause can change"; "leaves out what it can't place in time" | "within groups that the drawn graph says the exposure may change"; "leaves out events and outcomes with no time", with fewer Units | 86: claims; 85: 9 |
