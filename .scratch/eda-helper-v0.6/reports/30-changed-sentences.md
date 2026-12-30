# What the words say now: 0.5 beside 0.6

For the user. Each sentence that a person reads and that 0.6 changed, as 0.5 wrote it and as it stands today. Names
and numbers inside the sentences are examples, "..." marks words left out, and both wordings were checked against
the code of each version. A sentence that 0.6 added, with no earlier form, is in the list at the end. Which numbers
moved is in `CHANGES.md`.

Contents: [the ten that matter most](#the-ten-changes-that-matter-most),
[the overview and findings](#the-overview-and-findings), [explore](#explore), [effects](#effects),
[experiment](#experiment), [describe](#describe), [forecast](#forecast), [periods](#periods), [prepare](#prepare),
[the Run plan](#the-run-plan-and-the-run-summary), [the Dashboard](#the-dashboard-and-the-run-file),
[warnings and refusals](#warnings-and-refusals), [the guide](#the-statistics-guide),
[the packet and the README](#the-packet-and-the-readme), [new in 0.6](#new-in-06-with-no-earlier-form).

## The ten changes that matter most

1. **A Target that looks hard to predict is searched anyway.** The Report used to say that the search stopped. It
   now says that the evidence was weak, and shows what the search found. A quick check can miss a real relation,
   and a stop hid it.
2. **A model earns its place by its average miss.** For a number, 0.5 compared the median miss with the baseline's.
   The median can't see a model that helps on fewer than half of the rows, such as the few very late orders.
3. **A yes/no model can rank well and still give poor chances.** The Report now says so beside the winner. Use such
   a model to decide which orders to look at first, and don't read its 80% as 8 in 10.
4. **The share "still without the event" is lower, or blank.** 0.5 left out the events of the day itself, so a Cox
   model's share was too high, and past the last day anyone was followed it repeated the last share. Now that place
   is blank.
5. **The second look at a category compares the same two levels.** In effects, 0.5 could set north against south
   beside east against south, then call the two "not consistent". On an older run, check which two levels each
   sentence names.
6. **Where the data disagree with your graph, the Report asks a question.** 0.5 told you to read the estimate as a
   check of the graph and stopped there. It now asks what may be missing, and says which estimate to use until you
   answer.
7. **describe says how strong a pair is.** 0.5 called its first pairs "strong enough to lead", though some were
   weak. Each now says strong, weak, or not shown to be strong, by one stated rule.
8. **A forecast says how little it may rest on.** It gives the weeks behind its interval, and says that finding no
   pattern doesn't show there is none. 0.5 said "no sign of a pattern", which claimed too much.
9. **An experiment with the wrong group sizes no longer says "Since channel was assigned at random".** Its
   sentences now say that the difference may not be channel's doing. The numbers are the same.
10. **The Run plan no longer says "Every check passed".** It says that its checks found no problem, lists when each
    Predictor became known, and asks that question of a column that predicts too well. No score can answer it for
    you.

## The overview and findings

- **An estimate checked on the rows set aside, where the two agree**
  - 0.5: "Held up on the rows set aside for checking: −1.885 percentage points (95% interval ...)."
  - Now: "Consistent on the rows set aside for checking: −1.885 percentage points (95% interval ...). It differs by
    −0.957 percentage points (95% interval ...), an interval that holds 0. A wide interval holds 0 easily, so this
    doesn't show that the two are the same."
  - Note: Decide's heading and line say "Consistent" too. A Report that 0.5 wrote and that you share again says it
    without the difference, which 0.5 didn't save.
- **The same, where they don't**
  - 0.5: "Did not hold up on the rows set aside for checking: 48.22 (95% interval 43.30 to 53.14)."
  - Now: "Different on the rows set aside for checking: 48.22 (95% interval 43.30 to 53.14), smaller by 7 (95%
    interval 1 to 13)."
  - Note: Or "larger by", or "of the other sign and apart by". A Lead's line gives the overall miss there
    beside its own.
- **A model first in few of the resamples**
  - 0.5: "gradient_boosting (searched 1) ranks first by the leaderboard in 16.4% of the Unit resamples on the
    Confirmation part, under the 50.0% that suite.winner_min_first_share asks for."
  - Now: "Several models are about equally good here: gradient_boosting (searched 1), the one picked, came first by
    the leaderboard in only 16.4% of the Unit resamples on the Confirmation part, so this doesn't show that it is the
    best. The Run file's suite.winner_min_first_share asks for 50.0%."
  - Note: It opens "Other models did as well or better here" where another model came first on Confirmation.
- **An open Proposal**
  - 0.5: "1 Proposal still open, each waiting for a Decision: graph_search:found-graph. See Decisions so far."
  - Now: "1 Proposal still open, for a later run: graph_search:found-graph. See Decisions so far. The results here
    stand without it."
- **The level of the intervals, where explore made prediction intervals**
  - 0.5: "Every interval here is a 95% interval. Hypothesis tests are judged at 5%."
  - Now: The same, then: "A prediction interval is of another kind: it was set to hold 90.0% of the actual values."
- **Prior exposure, where a run lists itself**
  - 0.5: "Run run-explore-order-value-1, dataset clean-orders-1, Target order_value — possible"
  - Now: "Run run-explore-order-value-1 itself, whose Report was written before this one, dataset clean-orders-1,
    Target order_value — possible"
- **A model the search dropped, for a number Target**
  - 0.5: "This run dropped ols: its best fit, ols (full), wasn't shown to beat the baseline, which reads no
    Predictor. Its gain on Validation was 0.42 (95% interval -0.1 to 0.9), and a model stays only where the whole
    interval is above 0."
  - Now: "This run dropped ols: its best fit, ols (full), wasn't shown to beat the baseline, which reads no
    Predictor. Its gain in mean absolute miss (the mean absolute error) on Validation was +0.42 (95% interval -0.1
    to +0.9), and a model stays only where the whole interval is above 0."
  - Note: It names the measure: AUC for a yes/no Target, log loss for several classes.
- **The worst-looking Segment**
  - 0.5: "... expect its gap to look smaller on new data. Its gap scored on the Confirmation part, which no search
    saw, is the fairer size."
  - Now: "... expect its gap to look smaller on new data. With at least 100 rows and 5 Units of it on the
    Confirmation part, its gap scored there, which no search saw, is the fairer size."
  - Note: Below that, the Confirmation part gives no score to read.
- **The strongest pairs, above the list (describe)**
  - 0.5: "Each is exploratory: found by looking at every pair, it says two columns are associated, not that one
    sets the other."
  - Now: "A pair is called strong only where all of its interval is 0.5 or more from 0, and weak where all of it is
    within 0.3 of 0. Each is exploratory: found by looking at every pair, it says two columns are associated, not
    that one sets the other."
- **An effect under a graph the data contradict**
  - 0.5: "The data contradict causal-graph-1, so this estimate rests on a graph the data disagree with: read it as
    a check of the graph."
  - Now: "The data contradict causal-graph-1, so this estimate rests on a graph the data disagree with. No question
    is open about it: use it, and say beside it that the data contradict its graph."
  - Note: Where a question is open, the question stands here in its place, with which estimate to use until you
    answer.

## Explore

- **What explore left out, its opening**
  - 0.5: "The search works in rounds that only remove."
  - Now: "The search can start with a check, the Target gate, which only warns. Each round after it only removes."
- **The Target gate, where it passes**
  - 0.5: "The search goes ahead for revenue. The better of two simple models showed predictive evidence on these
    rows, a gain of 12.1 over the baseline's score. ... The search goes ahead where p is at most 0.05."
  - Now: "The Target gate found evidence that something predicts revenue. The search runs whatever it finds. The
    better of two simple models gained 12.1 over the baseline's score. ... The check passes where p is at most
    0.05."
- **The Target gate, where the evidence is weak**
  - 0.5: "The search stopped for priority. The Target gate found no clear predictive evidence on these rows. ...
    The Target still gets its plain fits and any model `suite.pin` names. ... To search anyway, set `rounds` to
    `off` in the Run file's `suite`."
  - Now: "The evidence that anything predicts priority was weak, and the search ran anyway. Two simple models did
    not show clear predictive evidence on these rows. ... It can also be right, and nothing here predicts priority.
    So read any model the search found with more care, and check its score on Confirmation."
  - Note: 0.5's third form, where a plain fit overruled the check, is gone with the stop.
- **The same, under What explore left out**
  - 0.5: "Before the search, the Target gate gave p = 0.21, so the search stopped before any list was tried. The
    plain fits are still made and scored."
  - Now: "Before the search, the Target gate gave p = 0.21, weak evidence that anything predicts this Target, and
    the search ran anyway."
- **Each model against the baseline, the caption**
  - 0.5: "The gain is the baseline's Validation loss less the model's best fit's, paired on the same rows. ... A
    model stays only where the whole interval is above 0."
  - Now: "The gain is how much better the model's best fit is than the baseline on Validation, paired on the same
    rows. It is measured in mean absolute miss (the scores table's mean absolute error). A model stays only where
    the whole interval is above 0."
  - Note: A column with each interval's level is new too.
- **How the rounds changed the result**
  - 0.5: "... so the chosen model can differ from version 0.4's. Set suite.rounds to "off" in the Run file for the
    search without its rounds."
  - Now: "... so the chosen model can differ from version 0.4's. Version 0.6 changed what beating it means for a
    number Target. The whole interval of a model's gain must still be above 0, but the gain is now in the mean
    absolute miss, where 0.5 read the median miss. So the chosen model can differ from 0.5's too."
  - Note: A yes/no Target and one of several classes have a sentence of their own.
- **The interaction screen, its caption**
  - 0.5: "Every pair screened on Training and the tree rules eligible for testing. The rank comes from the Training
    screen. An empty rank marks a candidate that did not qualify."
  - Now: "Every pair screened on Training and the tree rules found there. The rank comes from the Training screen,
    and Validation tests up to 10 candidates, in rank order. ... A fast_score of 0 means the screen found no
    pattern for that pair beyond each Predictor on its own; the pair is still ranked, after those with a higher
    score."
  - Note: No pair is ruled out any more for having no relation of its own.
- **A model's Predictors, beside a column whose log prepare made**
  - 0.5: "no transform was offered for it"
  - Now: "its transform is a column of its own, distance_km_log, which this model reads too"
  - Note: The old words stay where they are true: no transform was offered.
- **A time to event, the calibration's last sentence**
  - 0.5: "A prediction inside the band is as near as these Units can show."
  - Now: "Where a band is given, these Units don't show a prediction inside it to be wrong."
- **The Cox model's card**
  - 0.5: "... is the reference Unit's share there (Breslow's estimate, in the last table) raised to e to the power
    of its log hazard ratio ..."
  - Now: "... is the reference Unit's share there (in the last table) raised to e to the power of its log hazard
    ratio ..."
  - Note: The share is now worked out another way (Efron's). Where one is blank, the card says why.
- **A model's software, on its card**
  - 0.5: "Fitted with The Toolbox 0.5.0, Python 3.13.1, numpy 2.1.3, ..."
  - Now: "Fitted with this software, whose names the Run summary's Software list explains: (one name and version to
    a line)"
- **Top terms, their caption**
  - 0.5: "A word held by fewer than 20 rows of 5 Units is never shown."
  - Now: "share_ratio is how many times as large a share of the level's words the word is as of the other levels'
    words, from the plain counts: endless where they don't hold it. log_odds, the log-odds ratio, is pulled toward
    0, no difference, so that a chance difference counts for less; for how many times, read share_ratio. ... A word
    held by fewer than ..."
  - Note: The shown ratio could read 1.5 where the counts say 4.
- **The F-test of two spreads, where a group holds one value**
  - 0.5: "A group holds one value, so its spread is 0 and no ratio can be taken."
  - Now: "north holds one value repeated, a spread of 0, so no ratio can be taken."

- **The search's winner beside the best plain fit, on Confirmation**
  - 0.5: "... scored 0.4845 higher in median error than the best plain fit, gradient_boosting (pruned) (95% interval
    −1.316 to 0.4517, from the paired difference on the same Unit resamples)."
  - Now: "... scored 0.4845 higher in median error than the best plain fit, gradient_boosting (pruned) (95% interval from
    1.316 higher to 0.4517 lower, by the paired difference on the same Unit resamples)."
  - Note: 0.5 gave the size without its sign beside an interval with one, so the number looked outside its own interval.
- **Prediction coverage in each Segment, the fold's line**
  - 0.5: "Prediction set coverage in each Segment: 4 of 36 rows carry a warning, open to read"
  - Now: "Prediction set coverage in each Segment: 6 of 54 rows carry a warning (site = harbour and site = west), open
    to read"
  - Note: It names them only where they are three or fewer.

- **A Lead that interaction features explain**
  - 0.5: "Lead for site = north. This Segment's larger misses mostly go away when the model includes the interaction
    features for staff and site. ... a decrease of 7 minutes (95% paired Unit interval 4 to 9 minutes)."
  - Now: "Lead for site = north. This Segment's misses were smaller when the model included the interaction features
    for staff and site. ... a decrease of 7 minutes (95% paired Unit interval 4 to 9 minutes). It was picked from 31
    Segments, so expect less of a decrease on new rows."
  - Note: Where the interval's low end is under a tenth of the decrease: "That interval nearly reaches 0, so there may
    be almost no decrease."

## Effects

- **The overview's opening**
  - 0.5: "Passing the checks leaves open whether the graph is right and complete."
  - Now: "A graph that passes its checks can still be wrong or incomplete." Or, where no check was possible: "The data
    had nothing to check causal-graph-1 against, so nothing here shows whether it is right and complete."
- **An estimate that differs on Confirmation**
  - 0.5: "It is not consistent with the earlier estimate on the Confirmation part: the two differ by ..."
  - Now: "It is not consistent with the earlier estimate on the Confirmation part: it is smaller there, and the two
    differ by ..."
- **How an effect is worked out: Units that share a row**
  - 0.5: "Where a Node has no Unit key, every Unit on one day shares that day's values, so the standard errors are
    clustered by day: the Units of one day count together, and the interval rests on the number of days, not of
    Units."
  - Now: "Units can share one row of a Node's dataset: where the Node has no Unit key, or the Run file's links join
    its dataset by other key columns, such as site and day. ... The Units of one day, or of one row, count
    together, and the interval rests on the number of days or rows, not of Units."
- **Checked again on Confirmation, a category**
  - 0.5: "Estimated again on the Confirmation part, over the same step of site as before (...)"
  - Now: "Estimated again on the Confirmation part, comparing the same two levels of site as before (...)"
  - Note: In 0.5 they could be two other levels, whatever the sentence said.
- **The same, its caption**
  - 0.5: "Each moves the exposure between the same two values as its earlier estimate did."
  - Now: "Each moves the exposure between the same two values as its earlier estimate did, or, for a category
    exposure, compares the same two levels, and says so where the Confirmation part lacks one of them."
- **Under the name of a contradicted graph**
  - 0.5: "The data contradict causal-graph-1, so each estimate under it rests on a graph the data disagree with:
    read it as a check of the graph."
  - Now: "The data contradict causal-graph-1, so each estimate under it rests on a graph the data disagree with.
    Where a question about an estimate is open, the Effect estimation page says beside it which one to use until
    you answer. Where none is, use the estimate, and say beside it that the data contradict its graph."
- **Events that came too late**
  - 0.5: "60 picking events that came after their Unit's outcome are left out."
  - Now: "60 picking events that came at their Unit's outcome or after it are left out."
  - Note: An event at the very time of the outcome no longer counts. The table's column was "events left out for
    ending after the outcome" and is now "events left out for coming too late".
- **A Node read by day, a row after the outcome**
  - 0.5: "A staffing row stamped after a Unit's outcome isn't read for that Unit, since the outcome was already
    settled by then: 12 of the 900 Units took an earlier row of the same day."
  - Now: "12 of the 900 Units took an earlier staffing row of the same day. A staffing row known only at a Unit's
    outcome or after it isn't read for that Unit."
- **A day whose order isn't known**
  - 0.5: "There are only dates in shift_date, with no time of day, so the order within the day isn't known: 40
    Units took a staffing row from the day of the outcome, and that row may have come after it. Attach times of
    day."
  - Now: "There are only dates in staffing's shift_date, with no time of day, so the order within the day isn't
    known: 40 of the 900 Units have a value from staffing that rests on a row of the day of the outcome, and the
    date alone doesn't show that the row was known before it. If it wasn't, staffing may have followed the outcome
    rather than led to it, and an estimate that uses staffing may be wrong in size or direction."
  - Note: It is now said for every Node, not only for one read by day.
- **Few days behind an estimate**
  - 0.5: "Only 12 days stand behind this estimate, under the 30 that standard errors clustered by day need, so its
    interval may be too narrow."
  - Now: The same, or "Only 12 shared rows of clean-sites-1 stand behind this estimate, under the 30 that standard
    errors clustered by shared row need ..." where a link joins the data.

## Experiment

- **A finding, where the groups' sizes don't fit the plan**
  - 0.5: "Since channel was assigned at random, moving channel from phone to store, with priority at Low, changed
    order_value by 31.29 ..."
  - Now: "The groups' sizes don't look like the planned assignment, so this may not be channel's doing: from
    channel phone to store, with priority at Low, order_value differs by 31.29 ..."
  - Note: Where the sizes fit, 0.5's sentence stands.

## Describe

- **Stronger pairs left out of the first findings**
  - 0.5: "Among the pairs strong enough to lead, that is ..."
  - Now: "Among the pairs ranked high enough to lead, that is ..."
  - Note: Leading the list never meant strong.

Each pair's own sentence on its strength, and the one on a perfect pair, are new (see the end). Top terms' caption
changed as in explore.

## Forecast

- **Seasonal naive kept, no pattern shown**
  - 0.5: "The weeks show no sign of a pattern to carry forward beyond their level (Ljung-Box and known inputs, p =
    0.365), so seasonal naive (the same week a year before), the reference, is kept: another method is kept only
    where its MAE is lower on weeks with a pattern."
  - Now: "The test for a pattern to carry forward beyond the weeks' level didn't show one (p = 0.365, by
    Ljung-Box's test of whether the weeks follow one another and, where they cover two years, a test of the year's
    shape). That doesn't show that there is none, but seasonal naive (the same week a year before), the reference,
    is kept: another method is kept only where its MAE is lower and the test shows a pattern."
- **Above the Confirmation page's graph**
  - 0.5: "MASE divides this MAE by seasonal naive's MAE over all the weeks before Confirmation, so seasonal naive's
    own MASE on the Validation weeks need not be 1."
  - Now: The same, then: "The graph below is of the Validation weeks, where the methods were compared, so it doesn't
    show the MAE above. On the Confirmation weeks only the method kept, seasonal naive, was scored."
- **A first week ahead, on the overview**
  - 0.5: "... of the 13 Confirmation weeks held back to check seasonal naive, 8 fell inside its 80% interval."
  - Now: The same, then: "With only 13 weeks, that can't show whether the interval holds its share."
- **The first week ahead**
  - 0.5: "In the week of 2026-03-02, orders is expected between 410 and 520 (80% interval)."
  - Now: "In the week of 2026-03-02, orders is expected between 410 and 520 (80% interval). The interval rests on 4
    Validation weeks, so it can be far off."
  - Note: The last words stand only under 20 weeks.

## Periods

- **A Lead**
  - 0.5: "... every model misses by more ... (the group's error and the error overall)"
  - Now: The same, then: By the model shown, 28.3% of its rows are missed by more than that overall error (95%
    interval 22.1% to 34.5%), against 10.0% of all rows. The largest of the models' adjusted p-values for that is
    0.012.
- **A control chart's caption**
  - 0.5: "... so weeks that differ from one another would fall outside them"
  - Now: "... so weeks that differ from one another can fall outside them"
  - Note: On the Study we tried, most columns had almost no week outside.

## Prepare

- **Grouping by a column of many levels**
  - 0.5: "As a Grouping column each level makes one Segment, analysed apart from the rest. This is a Decision of
    its own: top_levels:supplier decides how models use the column."
  - Now: "As a Grouping column each level makes one Segment, analysed apart from the rest, and the Split tries to
    balance its three parts by supplier. Grouping by supplier is a Decision of its own: top_levels:supplier decides
    how models use the column."
- **The mark on rows the Split left out**
  - 0.5: "Whether no model is fitted or scored on the row, though it keeps its part: a buffer row beside a held-out
    span, or a row whose Unit sits in another part."
  - Now: "So that models skip each row that could carry what is in one part of the Split into another: a buffer row
    beside a held-out span, or a row whose Unit sits in another part. True marks such a row, which keeps its part."
- **What step 4 proposes**
  - 0.5: "Propose which values mean missing, a "was missing" column beside a column with gaps, columns to drop, and
    which columns are constant or identifiers"
  - Now: "Propose a "was missing" column beside a column with gaps, columns to drop, an identifier as the Unit key,
    and a column of many levels as a Grouping column, with the levels models keep"
  - Note: Which values mean missing is step 3's, and always was.

## The Run plan and the Run summary

- **How long the run should take**
  - 0.5: "For the 3 of this run's 9 steps it can count, the Run plan estimates under a minute on the reference
    machine."
  - Now: "Of the run's time, this counts 3 of 9 steps; the model steps aren't estimated yet, and they take most of the
    time. For the 3 of this run's 9 steps it can count, the Run plan estimates under a minute on the reference
    machine."
- **The same, once it has run**
  - 0.5: "The Run plan estimated under a minute on the reference machine."
  - Now: "The Run plan counted 3 of 9 steps, and not the model steps, which take most of the time. For those it
    estimated under a minute on the reference machine."
- **The last line of the plan**
  - 0.5: "Every check passed."
  - Now: "The checks of each column's role found no problem."
  - Note: It then lists what is known of when each Predictor became known, and which leakage checks ran.
- **A column that predicts too well**
  - 0.5: "revenue_echo predicts revenue almost alone, which is more often a leak than a real signal."
  - Now: "revenue_echo predicts revenue almost alone. That can be a real signal, or a value recorded with revenue
    or after it, and the score can't tell which."
  - Note: Nothing we measured supported "more often".
- **The search's budget**
  - 0.5: "The search's budget is 20 minutes."
  - Now: "The search's budget is 20 minutes for each Target. The search reads it as 60 fits, in every run and on
    every computer."
- **What the budget buys after a finished run**
  - 0.5: "At the seconds per operation of this Workflow's latest finished run in the Study, it allows about 4
    billion operations."
  - Now: "At the speed measured in this Workflow's latest finished run in the Study, ... (the work's rough time,
    beside the minutes asked for over all the Targets)"
- **The number of settings halving tries**
  - 0.5: "Halving tries as many settings of the models as the budget leaves after the stages, at least each model's
    default."
  - Now: "Halving tries as many settings of the models as the budget leaves after the stages, at least each model's
    default, so the plan can make more fits than a small budget's."
- **Every model pinned**
  - 0.5: "Every model is pinned, so no stage compares Predictor lists: the predictors row is the work of the
    screens whose lists the pins name."
  - Now: "Every model is pinned, so nothing is searched: each is fitted with the choices that suite.pin gives it. A
    different suite.budget wouldn't change it."
- **The Target gate, in the plan**
  - 0.5: "Where they don't, and no plain fit is shown to beat the baseline either, the search stops for that Target
    and the fits planned here for its search aren't made."
  - Now: "Where they don't, the Report says that the evidence was weak, and the search runs anyway."
- **The Run summary, on a sitting**
  - 0.5: "... a run that stopped and carried on later keeps each sitting's lines ..."
  - Now: "... a run cut short and carried on later keeps each sitting's lines ..."

## The Dashboard and the Run file

- **The help on `spread_by`**
  - 0.5: "A column to compare the Target's spread across, group by group, such as site. Leave it empty for none."
  - Now: "A column that groups rows into periods, such as a week, a batch or a shift. An effects or experiment run reads
    each level's spread across them. Leave it empty for none."
- **Rounds of the search**
  - 0.5: "How much the guided search rules out, in rounds that only remove. "gate" compares two simple models with
    a baseline before each Target's search, and skips the search where neither they nor a plain fit shows clear
    evidence. It can miss a weak relation."
  - Now: "How much the guided search checks and rules out. "gate" only checks. It compares two simple models with a
    baseline before each Target's search. Where neither shows clear evidence, the Report warns that it was weak,
    and the search runs anyway."
- **Weights used to fit**
  - 0.5: "Choose "stratum" to give the rows in each group defined by the Split their original share of influence in
    the fit. Choose None to fit without those weights."
  - Now: "Leave this at None. "stratum" is meant to give the rows in each group defined by the Split their original
    share of influence, but no fit reads it yet, and the Run plan warns where it is set."
  - Note: It did nothing in 0.5 either.
- **A Node's events**
  - 0.5: "Where the Run file names an outcome time, only events before the Unit's outcome count."
  - Now: "Only events known before the Unit's outcome count: its time is the outcome time column that the Run file
    names, else the date that prepare split the Target's dataset on."
- **How long a Node's events took**
  - 0.5: "Where an outcome time is also named, every column of this Node leaves out an event that started before
    the outcome and ended after it."
  - Now: "Every column of this Node then leaves out an event that hadn't ended before the outcome, even one that
    started before it."
- **The notebook, on `suite.rounds`**
  - 0.5: "`"gate"` first checks whether two simple models show evidence of predicting each Target, and skips the
    search where neither they nor a plain fit do."
  - Now: "`"gate"` only checks whether two simple models show evidence of predicting each Target."

## Warnings and refusals

- **No dataset holds the Target and its Predictors**
  - 0.5: "No Clean dataset named in the Run file holds revenue and every Predictor offered for it (region, weight).
    Check their names against the Clean dataset's columns, or name the Clean dataset that holds them in
    inputs.clean_datasets."
  - Now: "No Clean dataset named in the Run file holds revenue. Check the Target's name against the Clean dataset's
    columns, or name the Clean dataset that holds it in inputs.clean_datasets."
  - Note: Predictors may now sit in other datasets, so only the Target's is refused here.
- **A date recorded after the outcome**
  - 0.5: "Remove billing_date from revenue's Predictors, or check its dates in prepare."
  - Now: The same for a column's own dates. For a time you named in columns.known_times: Remove review_score from
    revenue's Predictors, or correct billing_date if it isn't when review_score was known.
- **A Node with no key and no time**
  - 0.5: "staffing has no Unit key and no time column, so it can't be joined to Units: name the column that holds
    its day."
  - Now: "staffing has no Unit key and no time column, so it can't be joined to Units: name the column that holds
    its day, or its key columns in the Run file's links.datasets."
- **A saved model opened with other library versions**
  - 0.5: "Use the library versions in the original Run summary, or start a new Explore run."
  - Now: "Install the library versions run-explore-1/packet/requirements.txt lists, or start a new Explore run."
  - Note: The refusal of a comparison between two runs changed in the same way.
- **Interactions that can't be made again on a Model card's data**
  - 0.5: "1 of the 3 interactions the search fitted could not be fitted again: on these columns, each makes a
    category or is missing on a row the models read."
  - Now: "1 of the 3 interactions the search fitted could not be fitted again. (The reason, for each by name.)"
- **A saved combination that makes no column**
  - 0.5: "Interaction load_staff_product no longer meets its Training conditions."
  - Now: "The interaction load_staff_product was skipped. It no longer meets its Training conditions."
- **An experiment with centre points**
  - 0.5: "A p-value must be between 0 and 1, and nan isn't, so ... (after the fit, with no word on the centre
    points)"
  - Now: "clean-runs-1 has 10 runs with every Factor at a third level at once (temperature 165.0, pressure 3.0), as
    centre points are. This version of EDA Helper can't fit them: no run has one Factor alone at that level, so the
    rows can't say which Factor made a difference there. To go on, leave those runs out with a Cleaning script ..."

## The Statistics guide

These are the changes of meaning. The entries whose words only got tighter, or gained a source, are named at the
end of this part.

- **Comparison with the best level, where it runs**
  - 0.5: effects, experiment, and "in an explore run, across a Target's Segments".
  - Now: effects and experiment. No explore run ever made it.
  - Note: The entry also says which Report shows a level's spread, and that `spread_by` is what an effects run needs to
    show one.
- **Comparison with the best level, its overall test**
  - 0.5: "... the chi-square test for a yes/no Target"
  - Now: A one-way ANOVA in an effects run, for a yes/no Target too, as its Report said.
- **Successive halving, what the budget is**
  - 0.5: "The search plan uses measured work to turn the time Budget into an estimated allowance of operations."
  - Now: "The Budget's minutes are read as a count of fits, 60 for 20 minutes, the same on every computer ..."
- **E-value and robustness value, which estimates have one**
  - 0.5: "with every estimate"
  - Now: "with each estimate ... whose exposure is a number or yes/no, not a category"
- **Concordance, the baseline**
  - 0.5: "Kaplan-Meier over every row"
  - Now: "Kaplan-Meier over every Training Unit"
- **Top terms, which rows**
  - 0.5: "The terms are found on Training alone."
  - Now: That is explore's. "describe finds them on the rows its run reads ..."
- **Comparing two runs, which models get a line**
  - Now, added: "The 90th-percentile quantile regression and the Bayesian network get no line."
- **Target gate, what a weak answer does**
  - 0.5: "If it doesn't, the search stops for that Target, unless a plain fit (below) is shown to beat the baseline
    on these rows."
  - Now: "If it doesn't, the Report warns that the evidence was weak, and the search runs anyway."
- **Target gate, what the evidence means**
  - 0.5: "Within a machine, the settings help predict the Target, so the search goes ahead."
  - Now: "Within a machine, the settings show evidence of predicting the Target, so the check passes."
- **The interaction screen (FAST)**
  - 0.5: "The candidate table shows which pairs are eligible to go forward under weak heredity."
  - Now: "Every pair can be ranked, even if neither Predictor relates to the Target on its own. The highest-ranked
    candidates then go on to Validation, up to a limit."
  - Note: The entry on weak heredity is gone.
- **Class weights**
  - 0.5: "The search can try balanced weights for a yes/no or category Target when its smallest class is under 20%
    of Training rows."
  - Now: "No run fits a model with balanced weights yet. ... The run then warns you and keeps the plain fit's
    choice."
  - Note: 0.5's entry was wrong. The entry on the rare-class sample changed in the same way.
- **The search budget**
  - 0.5: "After a run of this Workflow has finished in the Study, the plan uses its measured speed instead: seconds
    per operation ..."
  - Now: "Each Target's search has the whole budget, so two Targets can take twice as long as one. The Search plan,
    shown before the run, counts the fits it expects in the same way, whatever has run before."
- **Box–Cox, in prepare**
  - 0.5: "explore shows both columns and uses what the Decision kept."
  - Now: "explore reads the columns you offer as Predictors in the Objective. ... Offering both is seldom useful:
    they say nearly the same thing ..."
- **Leakage audit**
  - 0.5: "... explore, which records no outcome time, can't see when a column was written."
  - Now: "**A column with no warning isn't shown to be safe.** It means only that the checks that ran found
    nothing. Where the Run plan lists a column as not known, nobody has said when it was written."
- **Harrell's C**
  - 0.5: "... of every pair of Units where the one with the shorter time had the event, the share in which the
    model gave that Unit the higher risk."
  - Now: "... of every pair of Units where one had the event and the other is known to have lasted longer, the
    share in which the model gave the Unit that had the event the higher risk."
- **Cox**
  - 0.5: "The reference Unit's share is e to the power of minus its cumulative hazard by that day, from Breslow's
    estimate, made once b is fitted ..."
  - Now: "... The model takes a day's events as if they came one after another, each leaving fewer Units for the
    next (Efron's way) ..."
- **Ljung-Box, the p-value**
  - 0.5: "A small p-value says the weeks hold a pattern a forecast can carry forward; a large one says no such
    pattern was shown."
  - Now: "A small p-value is evidence of a pattern a forecast can carry forward, though about 5 in 100 series with
    none get one under 5% by chance. A large one says no such pattern was shown."
- **Ljung-Box, how far back it looks**
  - 0.5: "It reads lags up to a year (52 weeks), or up to one less than half the weeks where there are fewer."
  - Now: "It reads a fifth as many lags as there are weeks, and never more than 52, a year."
- **ARIMA**
  - 0.5: "It searches the orders p and q up to 2 and d up to 1 and keeps the fit with the lowest AIC ..."
  - Now: "A test first chooses d, how many times to difference the weeks (read each as its change from the week
    before): 0 or 1 ... It then searches the orders p and q up to 2 at that d and keeps the fit with the lowest AIC
    ..."
- **Top terms**
  - 0.5: "Each term has a log-odds ratio with its interval. ... each step of 0.7 doubles the odds."
  - Now: "Each term has two ratios. `share_ratio` says how large the difference is ... `log_odds` is there to
    choose and order the list ..."
- **Total-effect model, which events count**
  - 0.5: "Where the Run file names an outcome time (`effects.outcome_time_column`), only events before the Unit's
    outcome count. Where it names none, every event counts."
  - Now: "Only events known before the Unit's outcome count. Its time is the Run file's
    `effects.outcome_time_column`, else the date that prepare split the Target's dataset on. Check that this date
    is when the outcome was recorded ..."
- **Total-effect model, a dataset with no times**
  - 0.5: "... its events can't be checked: they all count, and the Report warns of it."
  - Now: "A dataset with no times is left out, and the Report warns of it, since its values could have changed
    after the outcome. If they never change, set `fixed` to true for it in the Run file's `links`."
- **Graph check**
  - 0.5: "The drawn graph is not contradicted by the data."
  - Now: "The drawn graph is not contradicted by the data", followed by what was looked for: straight-line links
    only ...
- **Percentile contrast**
  - 0.5: "How much a model says the Target moves when a numeric Predictor goes from its 25th percentile to its 75th
    ..."
  - Now: "The gap in the Target that a model's straight line gives between a numeric Predictor's 25th percentile
    and its 75th ... By itself it describes how the two go together, not what changing the Predictor would do."
- **Why the Reports don't say "significant"**
  - 0.5: "At the sizes the Toolbox works at, hundreds of thousands of rows, the first answer is almost always yes:
    a gap of a few cents in order value gives a p-value far below 0.05."
  - Now: "With hundreds of thousands of rows, the first answer is often yes for a gap too small to matter. Take
    300,000 orders whose values have a standard deviation of $200: a gap of $3 between the means of two equal
    halves gives a p-value far below 0.05."
- **The Split**
  - 0.5: "**Every Segment is in every part.**"
  - Now: "**Each large enough stratum is in every part.** ... A Segment cut any other way, such as a site in one
    month, may be missing from a part."
- **Lenth's margin**
  - 0.5: "With few effects (fewer than about eight) the PSE itself is unsure, and the margin wide."
  - Now: "With few effects the PSE itself is unsure and the margin wide: at 95%, the margin is 3.8 times the PSE
    with 7 effects and 2.6 times it with 15."
- **Sample ratio check**
  - 0.5: "The cutoff is strict because with many rows a tiny, harmless gap would otherwise be flagged."
  - Now: "The cutoff is strict so that chance alone seldom flags a sound experiment: about 1 time in 1,000, where a
    cutoff of 0.05 would flag 1 in every 20."
- **Comparison with the best**
  - 0.5: "... but they mark the same levels as tied: Hsu's rule for which levels could be the best."
  - Now: "... With the same number of rows at every level they mark the same levels as tied as Hsu's rule for which
    levels could be the best. With very uneven rows the two can differ on a level near the line ..."
- **Log-rank**
  - 0.5: "With two groups, it is the score test of a Cox model with that one group as its Predictor."
  - Now: "With two groups and no two events on one day, it is the score test of a Cox model with that one group as
    its Predictor."
- **Quantile regression**
  - 0.5: "The solver can stop early where its steps start to repeat in a circle."
  - Now: "Here that means that, to within rounding, no other line has a smaller loss on the rows the fit read, at
    most 50,000 ... The solver can stop early at its iteration limit, or where rounding error keeps it from finding
    a better line ..."
- **Intrinsic dimension**
  - 0.5: "With many true directions and few rows the estimate reads low: 40 independent columns can read as about
    28."
  - Now: "With many true directions the estimate reads low: in the Toolbox's own trials, 40 independent columns
    read as about 25 to 28, on 500 rows and on 5,000 alike."

Also changed, in a word, a figure or an added case: aliasing, Anderson-Darling, bag of words, checking the winner,
detectable difference, ETS, factorial designs, grid cell, guided search, haversine distance, location clusters,
MASE, the Pareto of standardized effects, relative contrast, residual Box–Cox, seasonal naive, Segment error
measures, and why no mean for skewed data. All of the entries now name the sources they were checked against.

## The packet and the README

| What a person reads | 0.5 | Now |
|---|---|---|
| Last column of `predict`'s table | `uncertain_because` | `check_this_row` |
| Column of effects' table of events | events left out for ending after the outcome | events left out for coming too late |
| README, explore's Run plan | `Every check passed.` | `The checks of each column's role found no problem.` |
| README, the example's Proposals | 28, or 29 with newer libraries | 31, or 32 with newer libraries |

- **README, steps done before**
  - 0.5: "A step done before isn't run again: it is read back from its **Checkpoint** ..."
  - Now: "... Steps 1 to 3 aren't run again: each prints `done before, kept from its Checkpoint`. A step does run
    again when something it reads has changed. Steps 4 to 7 read your Decisions, so after each stop those done so
    far run again, in a few seconds."

## New in 0.6, with no earlier form

- **Overview:** each effect found to depend on another column; under the findings, how many of how many they are and where
  the rest are, such as "These are the first 5 of 6 series forecast. order_value at harbour is in "Forecasts"."
- **Effects and experiment, with `spread_by`:** each level's spread across the periods of the column it names. 0.5 took
  the setting and read nothing by it.
- **Explore, Confirmation:** that the models of a skewed Target share one prediction interval, so equal coverage doesn't
  say which is better.
- **Effects:** that the run tried no pair, where the drawn graph gives none.
- **Experiment:** how many rows are in no combination of the Factors, on the design's page and the checks'.
- **Overview, the scripts:** that a match doesn't show that the run's choices were good ones, and which column of the
  predicting script's file marks a row whose interval isn't to be trusted.
- **How this run decided:** the whole page, in every Report.
- **Every page:** the Notes button and its panel.
- **Explore, opening and Predictors:** which dataset each Predictor is read from, what was checked about each link,
  and the rows that read nothing.
- **Explore, models:** what each Node adds in turn; the warning on poor chances; as-is or straightened columns and
  why; the mark on a model with no script; "no share", where nobody was followed that long.
- **Explore, a Model card:** the hand sum for a straightened column, the model's identifier, its weight files and
  its two scripts.
- **Explore, tests:** notes where a group holds one value, for Games-Howell, Welch's ANOVA and one standard
  deviation.
- **Effects:** where an effect depends on another column; the questions about each graph; a category whose level
  the Confirmation part lacks; that a category's comparison takes every Unit as independent.
- **Describe:** how strong each leading pair is, whether its interval reaches 0, and that a perfect pair often
  means one column is made from the other.
- **Run plan:** when each Predictor became known; which leakage checks ran; a warning on `suite.fit_weights`.
- **Prepare:** a warning that a Raw data file changed while the run was under way.
- **Guide:** columns from linked datasets, whether an effect depends on another column, what each Node adds, the
  Replay script, and Reader notes.
- **Packet:** `README.md`, the run log and its dictionary, `trace.json`, `rows.csv`, `versions.json`,
  `requirements.txt`, and the scripts in `replay/` (of every Workflow but prepare) and `predict/`.
