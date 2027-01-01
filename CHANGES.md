# Changes

What changed in each version of the EDA Helper Toolbox, in plain words. The newest version
comes first. The version is the one `eda_helper/version.txt` names.

## 0.7.0

### Weekly charts

- **The limits of describe's and explore's weekly control charts can change, and so can the weeks
  they flag.** These charts leave out the weeks the Split put in Validation or Confirmation. In 0.6
  they still took the distance from one week to the next across those gaps, which usually made the
  limits too wide. Now that distance, the moving range, is taken only between weeks next to
  each other, and no run rule reads across a gap. In the example Study, `order_value` has 31 of its
  62 weeks outside the limits, where 0.6 showed 23: narrower limits flag more weeks. So many
  flagged weeks mean that weeks differ by more than neighbouring weeks usually do, not that each
  one has a fault. Periods' charts do the same where the data holds no row for a week. Where gaps
  leave a chart fewer than 8 moving ranges, it has no limits, and says so.
- **A moving range outside its limits is now flagged,** in the table (the new column
  `moving range western_electric_1`), on the graph and in words.
- **The page says which weeks a chart holds,** why the others are missing, and shows each gap.
- **A count of days since a first date has no weekly chart.** It rises with the calendar, whatever
  the process does.
- **Describe says how many rows it read,** what it left out, and that capability wasn't measured
  where you gave no specification limits.

### The Causal graph says which columns a Target may use

- **An explore run that names a Causal graph now reads only what the graph allows.** Each Target's
  models read the columns of its own Node and of every Node upstream of it. In 0.6, the graph set only
  the order of the Nodes and a linked dataset's end time, so such a run can now give different models
  from 0.6's. A column of a Node downstream, or to the side, is left out of the tests and the models,
  and no feature or Segment is made from it, even where you name it as a Grouping column.
- **The Run plan and the Report name each column left out, and why.** They warn of a column that no
  Node lists where the graph can't say which Node it belongs to. The Report also says which Nodes
  the chosen model reads, and which are shown to help it. For a time-to-event Target it says which
  Nodes the model reads, but not which help.
- **With no graph named, nothing changes.**

### Every model explore tries has a number

- **Each fit takes a number as it begins,** from 1 across the run's Targets: the models of the
  leaderboard, each fit the search compares, and those that only help, such as a learning curve's.
  One that fails has a number too, with its reason. A run that stops and goes on gives the numbers
  one sitting would have. After a Decision it keeps them and takes the next ones. Fits that are part
  of another result, such as the two ends of a prediction interval, have none.
- **The Data packet's new `model-register.csv` lists them all by number:** each one's full name in
  plain words, its Target, model, settings, Predictors and rows, its scores, whether the run kept
  it, which gives it a Model card, and what decided that. Its `hash` is the same in two
  runs that made the same fit with the same version. The file is made from the run log, which has a
  new kind of row, `model_tried`, for each.
- **Files are named by the number.** A model's saved file, weights and scripts were named
  `ols-full.pkl` and `order_value-ols-full.py`, and are now `model-7.pkl` and `model-7.py`. The
  Model card, the leaderboard and the page "How this run decided" show the number beside the full
  name.
- **The run log holds the whole search, step by step.** New rows say which rows, columns and models
  each search had, and why a model was left out; each option it offered, couldn't fit, scored or
  took, and why; and the set of fits that is each Target's answer. `run_log.search_of` reads them
  in the order the search ran. A log from before 0.7 still opens, and says what it can't tell.
- **The register helps you look for overfitting, and says what is out of date.** Each fit the search scored has its
  loss on Training beside its loss on Validation. `stands` is false for a fit that
  the run's models no longer use since you changed the run. A fit that checks a new feature names
  the feature.
- **The run log holds the counts and sums behind each score,** in the new row `statistics_kept`: for
  every fit, on each part it was scored on, how many rows counted and why others didn't, the table
  of actual by predicted classes or the summed errors, raw and weighted, and each measure or why it
  has none. The set of fits that serves the rows has its own. `run_log.statistics_of` reads them. No
  published score or interval changes. The baseline now has a Training and a Validation loss in the
  register too.
- **The Data packet holds the predictions of each model that has a Model card,** row by row, for
  Validation in `packet/table/kept-predictions-<target>.csv` and for Confirmation in
  `packet/table/confirmation-kept-predictions-<target>.csv`. `run_log.kept_predictions_of` reads
  both. The column `fit-8` is the model in the files named `model-8`.
  They hold rows of your data, so keep them local.
- **A Replay script works out those counts and sums again,** and names each that differs.
- **The Data packet's new `performance-log.csv` sets every model side by side,** on Training, Validation
  and Confirmation: its measures, how far it beats the baseline and the all-rows model (the one the run
  settled on from every row), and why any empty cell is empty. The Report shows it for each Target as a table to filter and sort.
- **It estimates how much of the signal each model recovered.** No model can predict the noise in a
  Target, so a low score may be nearly all there is to find. The share of the best gain any model found
  reads too high, so it is given as "at most". Where enough rows repeat the same Predictor values,
  the share of the estimated ceiling is given too, as a range. Where either can't be told, the log
  says so. Neither changes a score or chooses a model.
- **The older names still work.** `run.model()` takes the model and its Predictors as before,
  not the number, and `run.build_scripts()` takes a number or the identifier. A run from
  before 0.7 keeps its names, and its models and scripts still open.

### Explore chooses transforms, and prepare no longer proposes them

- **Prepare proposes no power transform.** It still shows each number column's shape: its skew, and
  the log or other power that would straighten it. Linear models ask for normal errors, not normal
  Predictors, so whether a transform helps is for explore to measure. In 0.6, accepting every
  Proposal added a column such as `order_value_log`; now a new prepare run doesn't have it. To add one
  yourself, write its Decision in the Run file, as the Statistics guide's "Skew and the Q–Q
  correlation" shows. Clean datasets you have, and Run files that accepted a transform, work as before.
- **Explore can read a flag that says where a number is zero.** Zero is often a case of its own, such as
  no orders at all. Where a number column has at least 20 zeros, the search tries a flag beside it, such
  as `orders_is_zero`, and keeps it only where Validation shows it better. `suite.pin` names the
  choice `zero_flags`, `"off"` or `"on"`. The Replay script makes the flag again.
- **Explore can read a flag that says where a number is above its median,** such as
  `orders_above_median`, beside the number itself. The median is the Training rows', and a value equal
  to it counts as not above it. `suite.pin` names the choice `median_flags`.
- **Explore looks for flags that count only together:** two or three yes/no columns, or a number cut in
  two with another, that say little alone. It offers the clearest set as one more category, with a level
  for each way they meet. `suite.pin` names the choice `flags_together`. Both new choices are `"off"` or
  `"on"`, kept only where Validation shows them better, and the scripts make them again.
- **A power is fitted on every Training row,** where 0.6 read a sample of 200,000. A column no power
  can be fitted to stays as it is and the run log says why, where 0.6 stopped the run. The Replay
  script of an earlier run still fits its powers on 0.6's sample.
- **Explore doesn't straighten a column you offer beside its own transform.**

### The Run plan says what a search for each category would cost

- **An explore plan with a Grouping column has a new table,
  `table:run-plan-category-searches`.** For each Target and Grouping column it gives the number of
  searches (one for each category and one on all rows), how many times the work of the one search
  on all rows they take together, and their expected time once a run has finished in the Study.
- **It counts the categories a run would search:** those with enough rows, as below.

### A search for each category you name

- **`suite.routing` names a category column, such as `"site"`,** and explore then makes one search
  on every row, whose models read that column, and one on the rows of each of its categories. The
  Dashboard has a field for it. `"off"` makes the one search on every row. `"auto"`, the default, does the
  same for now. The run log names the column, or says that `"auto"` acts as `"off"`. With `"off"` it
  adds nothing.
- **A category needs enough rows:** at least 400 Training rows and one Validation row that hold the
  Target. For a yes/no Target, at least 40 of those Training rows and one of those Validation rows
  must have its rarer outcome. The run log names each category without a search, says why, and says
  that the all-rows model, the one the search on every row ends with, serves it. That model reads
  the column too, so a row whose category no Training row holds gets no prediction, and the log
  says so. Rows where the column is missing count as a category of their own.
- **Each category's leading model has a number, a Model card and a Replay script,** and every fit its
  search tried is in `model-register.csv`, with its rule, such as `site is north`. Its files are in a
  folder of its own, such as `models/order_value/branch-2`.
- **The new table `table:category-searches-<Target>` puts each category's model beside the all-rows
  model,** with both losses on the same Validation rows, whichever wins. The run doesn't choose
  between them yet: the all-rows model is still the one it picks, checks on Confirmation and
  reads in Segments. A category's model has no script that predicts new rows.
- **A column that can't be split by is refused in the Run plan,** by name, with why: one that isn't in the
  Target's Clean dataset, one of numbers or dates, the Target, the Unit key, or one the Causal graph
  leaves out.

### Explore raises fewer false alarms

- **Bins are proposed only where they clearly help.** In 0.6, any improvement on Validation was
  enough, and nearly every dataset with no pattern in it had bins proposed. Now the whole interval
  of the improvement must be above 0, as it must for a spline.
- **Both checks allow for how many number Predictors were tried.** Each interval is wider the more
  there are, so that luck proposes bins in at most 5% of runs on data with no pattern, and splines
  the same. A weak curve can be missed where it wasn't before.
- **For a number Target, they compare the mean absolute error, no longer the median one.** The
  median misses most of the curves that the mean finds.
- **The Proposal gives the improvement with its interval,** and a new table,
  `table:feature-checks-<Target>`, lists every check, those that proposed nothing or couldn't run too.
- **A number that repeats a category, as a store's size repeats the store, no longer silences
  these checks.** The other numbers are checked without it, and a warning names it. Where nothing
  can be checked, a warning says why.
- **A Lead on a yes/no Target now needs chances that are wrong.** A chance near a half is missed by
  more than one near 0 or 1 even when it is right, and that alone made Leads. The test now takes
  off the large misses that the model's own chances expect, in the new column
  `large_miss_excess`.
- **A Segment's adjusted p-value counts every group the scan scored,** for every kind of Target, so
  it can be larger than in 0.6, and a few Leads can go. The new column `groups_counted` says how
  many it counted.

### Explore's pages say only what is so

No model's fit, score, rank or pick changes: what the pages say of them does.

- **Calibration:** rows with the same predicted chance now share one band. Before, they were
  parted by their order in the data, so the baseline showed ten bands that meant nothing. It now
  has one.
- **A coefficient that couldn't be estimated is blank,** and its table says why. It was shown as 0.
- **"Already combined"** is said of a pair only where the Run file combines it for that Target.
- **A pruned column** is left out of the pruned list alone, and the page on how the run decided says
  that the model picked can still read it.
- **The worst-looking Segment** is the same one on the Segments page and on Confirmation: the
  Leaderboard winner's. Both pages name it and that model.
- **"Few rows" is now "wide interval"** beside a Segment, since that is what the mark measures. The
  column is still called `few_rows`.
- **A model tried with interactions and not kept** is named, with why, and the table of each
  model's smallest list says that fits with interactions aren't in it.
- **Predicted against actual** says that a number Target's dots are the centres of cells, and how
  wide each model's cells are. The table has a new column, `cell_width`.
- **Rounding is 0:** the baseline's skill against itself, and how far a model relied on a Predictor
  it never uses, or whose coefficient is 0.
- **The graph of partial correlations fits a number column or its own transform,** such as its log,
  never both, and says which. Its other links can be stronger than before, since none is split
  between the two.
- **Smaller mends:** a small loss is written with its digits, not "above −0.001"; the eligible
  rows are those the Split kept; a fill is named only where a value was missing; the condition
  indices' caption gives both tests; and the baseline is no longer listed as a model picked.

## 0.6.0

In this version: [when you upgrade](#when-you-upgrade),
[numbers that were wrong in 0.5](#numbers-that-were-wrong-in-05),
[other numbers that can differ](#other-numbers-that-can-differ), [explore](#explore-in-06),
[effects](#effects-in-06),
[experiment, describe, forecast and periods](#experiment-describe-forecast-and-periods-in-06),
[scripts, weights and new rows](#scripts-weights-and-new-rows),
[the log, the versions and the trace](#the-log-the-versions-and-the-trace), and
[Reports and smaller mends](#reports-and-smaller-mends).

### When you upgrade

- **Every effects estimate can change: check the outcome's date before you run effects again.**
  Where `effects.outcome_time_column` is empty, effects now reads events up to the date that
  prepare split the Target's dataset on. In 0.5 every event counted. Check that this date is when
  the outcome was recorded, or name the right column there.
- **A Run file from 0.5 opens as it is.** Each setting it lacks is read at its default. One more
  setting means something else now: `suite.rounds` at `"gate"`. In 0.5 it skipped the search for a
  Target that nothing seemed to predict. The check now only warns, and the search runs, so a run can
  take longer (see "The Target gate warns and stops nothing" in
  [other numbers that can differ](#other-numbers-that-can-differ)).
- **A dataset with no times, attached to a Causal graph, is now left out of effects,** with a
  warning. If its values never change, list it in the Run file's `links` with `fixed` set to true.
- **For Replay scripts, and to trace rows back to the Raw data, run prepare again,** then the run
  that reads its Clean dataset. A Clean dataset made by 0.5 still works without that, but no model
  fitted on it gets a script that checks it.
- **A Report from 0.5 stays as it is.** To correct a number, start a new run. If you go
  on with a run that 0.5 began, its steps run again from the first. A run made by 0.5 has no run
  log.
- **Three names changed, for code or a notebook that reads them:**
  - `predict`'s last column was `uncertain_because` and is now `check_this_row`. It holds the same.
    Its table also has two new columns, `outside_training` and `prediction_interval_level`.
  - In the effects run's table of each Node's events, the column "events left out for ending after
    the outcome" is now "events left out for coming too late".
  - The Statistics guide's entry on weak heredity is gone, with the rule.

### Numbers that were wrong in 0.5

Find your Workflow here, then read the entry the row links to.

| Workflow | What was wrong | Your run is touched if | Start a new run? |
|---|---|---|---|
| explore, a time to event | [A Cox model's shares without the event ran too high](#the-cox-models-predicted-shares-ran-too-high) | It gives any share from a Cox model | Yes |
| explore, a time to event | [Its hazard ratios were pulled toward 1](#the-cox-models-hazard-ratios-were-pulled-toward-1-where-many-events-share-a-day) | Many Units have the event on the same day | Yes |
| explore, a time to event | [A share was given past the last day anyone was followed](#a-share-was-given-past-the-last-day-anyone-was-followed) | A share at 90 days equals the one at 30, or at 365 the one at 90 | Yes |
| explore, a time to event | [Its models read rows the Split left out](#models-of-a-time-to-event-read-rows-the-split-left-out) | The Clean dataset has a row with `split_left_out` True | Yes |
| explore | [A quantile regression could stop short of its best line](#a-quantile-regression-could-stop-short-of-its-best-line) | It has a median or 90th-percentile model, or an interval for a skewed number | Yes |
| explore | [A Bayesian network's prediction interval had the wrong width](#a-bayesian-networks-prediction-interval-for-a-skewed-target-had-the-wrong-width) | It has such an interval, for a skewed number | Yes, for the intervals alone |
| explore | [A group that holds one value looked certain](#a-group-that-holds-one-value-looked-certain) | It tests a group whose values are all the same | Yes |
| explore | [Robust regression could be missing on one computer](#robust-regression-could-be-there-on-one-computer-and-missing-on-another) | Its Report says that robust regression couldn't be fitted | Yes, if you want that model |
| any with a Run plan: explore, effects, periods | [The Run plan's checks read rows the Split left out](#the-run-plans-checks-read-rows-the-split-left-out) | The Clean dataset has a row with `split_left_out` True | Yes, to read its Run plan |
| effects | [A category was checked again on two other levels](#effects-could-check-a-category-again-on-two-other-levels) | It checks a category exposure, such as `site`, on the Confirmation part | Yes |
| describe | [The Split's weight was read as data](#describe-read-the-splits-weight-as-data) | Its Report names `split_stratum_weight` | Yes |
| describe | [Pairs that go together perfectly were left out of the first findings](#describe-left-out-pairs-that-go-together-perfectly) | Its table of pairs has a Cramér's V of 1 that the first findings don't name | Yes, or read the pair in that table |
| experiment | [Effects were given that the rows can't settle](#an-experiment-on-a-central-composite-design-could-give-effects-that-its-rows-cant-settle) | The design is a central composite one | Yes, after you leave out the runs it names and prepare again |
| forecast | [The test for a pattern found one too often](#a-forecasts-test-for-a-pattern-found-one-too-often) | It kept a method other than seasonal naive | Yes |
| forecast | [ARIMA was chosen by comparing fits that can't be compared](#a-forecasts-arima-was-chosen-by-comparing-fits-that-cant-be-compared) | It has an ARIMA row | No, not for this alone |

Each entry says what was wrong and how to tell whether a result of yours is touched. To correct
one, start a new run with this version on the same Clean dataset, and don't use the old number
until you have. Where something else is needed, the entry says so.

#### The Cox model's predicted shares ran too high

The share of Units still without the event by a day left out the events of that day, or of the last
day before it that had any. It now counts them. Where 80 of 200 Units have the event on day 30 and
no Predictor matters, 0.5 gave a share of 1.00 at 30 days. It is now 0.60, as the Kaplan-Meier
curve's is. The calibration, the Model card and `predict` change with it.

*Touched:* every share of a Cox model. It matters most where many events share a day, as when
times were written in whole weeks or months. On made Studies, a share at 30 days moved from 0.77
to 0.76 where events came on any day, and from 1.00 to 0.76 where they came each 30th day.

#### The Cox model's hazard ratios were pulled toward 1 where many events share a day

The Cox models, in the grid of tests and in the models step, took a day's events all at once
(Breslow's way). They now take them one after another (Efron's way), as they are fitted and in the
shares. On made Studies with a hazard ratio of 1.82, the model's was 1.83 before and after where
times were whole days. Where they were whole weeks it rose from 1.79 to 1.83, and where they were
months of 30 days, from 1.68 to 1.81.

*Touched:* any time-to-event run where many Units have the event on the same day. Count the
events on each day in your data: with one a day, nothing changes.

#### A share was given past the last day anyone was followed

Where a group was followed for fewer than 30, 90 or 365 days, 0.5 repeated the last share, from the
Cox model and the Kaplan-Meier curve alike. The Report, the Model card, the calibration and
`predict` now give no share there, and say why. A Kaplan-Meier curve that has fallen to 0 stays at
0.

*Touched:* any share at a day past the longest time in your data. A sign of one is a share at 90
days equal to the one at 30, or at 365 equal to the one at 90.

#### Models of a time to event read rows the Split left out

The Split leaves out a row that is too close to another part: by its date, or since its Unit has
rows in another part too. The Cox model and its baseline were fitted on such rows and scored on
them, though no other model was. A Unit held out for Validation could so be learned from in
Training, which can make a Validation score too good. The models, and the table of how long until
the event in each Segment, now read only the rows the Split kept. A Unit with several rows is
followed from the first of its rows that was kept. Harrell's C, the calibration, the hazard ratios
and the Segments can differ, for better or worse.

*Touched:* a time-to-event run whose Clean dataset has any row with `split_left_out` True. With
none, nothing changes.

#### Effects could check a category again on two other levels

In 0.4 and 0.5, an estimate for a category, such as `site`, was made again on the Confirmation part
between the reference level and the level furthest from it on those rows. They could be other levels
than before. The run subtracted the two numbers and called the result consistent or not. So north
against south could be set beside east against south, or south against north, which turns the sign
around. It is now the two levels of the earlier estimate, whichever do best there. Where the
Confirmation part has no Unit at one of them, the Report says so and gives no estimate. The Report
also says now that these comparisons take every Unit as independent.

*Touched:* the Confirmation part's estimate, interval, difference and verdict for a category
exposure. In made examples with no direction named as better, 0.5 compared other levels, or the
same two the other way round, in at least half of the checks. Numbers, yes/no columns, and every
estimate on the Training and Validation parts are as they were.

#### Describe read the Split's weight as data

Where prepare took more rows from some groups than their share, the Clean dataset holds each row's
weight in `split_stratum_weight`. Describe measured that column like any other: it had a
distribution, a weekly chart and a VIF, it could be in the pair the Report leads with, and it
changed the overlap of other columns, the groups of rows and the count of columns. In a test of 600
rows, the first pair was `size` and the weight (Pearson r -0.979), and `site` had an infinite VIF.
Without the weight, the first pair is `size` and `site` (0.979), and `site` has a VIF of 23.8.
Describe now leaves out `part`, `split_left_out` and `split_stratum_weight` everywhere. The Run
summary of every run, and a forecast's or an experiment's count of columns, leave them out too.

*Touched:* a describe run whose Clean dataset has the column `split_stratum_weight`. Look for
that name in its Report. The other pairs' own numbers are the same.

#### Describe left out pairs that go together perfectly

Where two categories name the same places, rounding put Cramér's V at 1.0000000000000002, outside
its own interval of 1 to 1, and the Report left the pair out of its first findings. Cramér's V, and
epsilon squared in explore's tests, now stay within 0 to 1 and inside their intervals. The Report
says that such a pair often means that one column is made from the other or says the same thing.

*Touched:* a describe run whose table of pairs has a Cramér's V of 1 that the first findings
don't name.

#### A Bayesian network's prediction interval for a skewed Target had the wrong width

Such an interval is measured from two fitted lines, one low and one high. The run set the width on
the lines of the full list of Predictors, but `predict` added it to lines of the graph's own
columns, so the interval wasn't the one that had been checked. The run now sets the width on the
network's own two lines, for its published intervals and coverage and for `predict`. On 48 made
Studies of 400 to 3,000 rows, with an aim of 90%, the old intervals from `predict` held 94.2% of
fresh rows on average, and the new ones hold 90.1%. They are 6% narrower in the middle Study.

*Touched:* only the intervals of a Bayesian network on a skewed number. Its predictions and
scores are the same.

#### An experiment on a central composite design could give effects that its rows can't settle

In such a design some of one Factor's levels are only run along with another's. The run now stops
before any fit and says which runs to leave out with a Cleaning script. It also stops for centre
points, runs with every Factor midway at once. 0.5 stopped there too, but only after the fit, with
"A p-value must be between 0 and 1".

*Touched:* an experiment run that gave effects on a central composite design. Don't use them.
Leave those runs out, prepare again, and run the experiment on the new Clean dataset.

#### A forecast's test for a pattern found one too often

It is meant to find a pattern in 5% of series that hold none. In 0.5 it found one in 10% to 17% of
made series of 78 to 260 weeks, and now in 4% to 5%. It reads at most a fifth as many lags as there
are weeks, and compares its statistic with that of made noise. Seasonal naive can now be kept where
another method was.

*Touched:* a forecast that kept a method other than seasonal naive. Most at risk is one whose
pattern had a p-value not far under 0.05.

#### A forecast's ARIMA was chosen by comparing fits that can't be compared

So 0.5 differenced every series tried, and the same weeks in dollars or in thousands of dollars
could give different models. A test (KPSS) now says first whether to difference, and the units no
longer matter. That is what changed, and not that forecasts got better. On 60 made series of each of
4 kinds, at 91 and at 156 weeks, the misses on the last 13 weeks were from 5% smaller to 3% larger
by the kind of series, and chance alone could give each of those differences.

*Touched:* the ARIMA row of each forecast's methods, and the forecast itself where ARIMA was
kept. An old forecast isn't shown to be worse, so there is no need to redo it for this alone.

#### The Run plan's checks read rows the Split left out

They are the check for a Predictor that gives its Target away, the difference in a Target's mean
that the data could show, and the counts of Validation rows and Units in each group. Those numbers,
and which Predictors the plan proposes leaving out, can change.

*Touched:* any run whose Clean dataset has a row with `split_left_out` True. In a small
copy of the README's example, the difference that `order_value` could show moved from 21.38 to
21.05. In the README's example itself, 0.6 gives 5.407. Read a new Run plan before you rely on
what the old one said was safe.

#### Robust regression could be there on one computer and missing on another

Where two terms say the same thing, such as the marks of two columns missing on the same rows,
rounding decided whether its standard errors could be worked out. On some processors they couldn't,
and the run left the model out. It is now fitted on every computer: those two terms have no standard
error, and every other term keeps its own.

*Touched:* a run whose Report says that robust regression couldn't be fitted.

#### A quantile regression could stop short of its best line

It stopped at a place that differed between computers by up to 9% of a prediction. When the fit
converges, no other line now fits the rows it read (at most 50,000) better, to within rounding. A
fit can still stop early, and its Model card then says so. Where several lines fit equally well, a
fixed rule picks one; the Statistics guide's entry on quantile regression gives it. When most of a
Target is 0, a coefficient that had no standard error can now have one. The prediction intervals of
every skewed Target come from quantile regressions, so they can change too. A few of them had the
same width at every row, because a fit didn't converge. Where that fit now converges, their width
can differ from row to row. With a long Predictor list, the interval's fits can read more Training
rows than before, since they need less memory, and that can change the interval too.

*Touched:* the median and 90th-percentile models, and the intervals of any skewed number. In a
small copy of the README's example the move was small: coverage went from 89.1% to 88.9%, and no
model picked changed. In the README's example itself, 0.5's fits didn't converge, so each model
had an interval of its own, of one width, and their coverage of order value ran from 88.3% to
89.1%. The fits now converge, so every model shares one interval, whose coverage is 90.8%. The
Report says so there: equal coverage doesn't mean that the models are equally good.

#### A group that holds one value looked certain

Some of explore's tests change their result where every value of a group is the same:

- The Games-Howell follow-up gives no interval and no p-value for two groups that each hold one
  value. Before, the interval could have no width, which read as certainty. The gap itself is
  still given, and the note names the groups.
- Welch's ANOVA gives no p-value where a group holds one value. Before, rounding could give it
  one near 0, for a value such as 0.1. The note names the groups and says to read
  Kruskal-Wallis's test, run beside it. The claim gives that note, and no longer says that the
  two tests part.
- The F-test of two variances, and the test of one standard deviation against a standard, give no
  p-value and no ratio where rounding once gave them. Two levels where every Unit moves by the
  same amount but for rounding aren't tested, as where it is exactly the same.

*Touched:* a test on a group whose values are all the same, such as a site whose every row reads
0.

### Other numbers that can differ

Here a rule changed, or a rare case is now handled right. The chosen model, the interactions kept
and the scores can differ from 0.5's.

- **A model beats the baseline by its average miss.** Explore drops a model that isn't shown to
  beat the baseline, which reads no Predictor. For a number Target, that is now judged by the mean
  absolute miss (the mean absolute error), where 0.5 read the median miss. The leaderboard still
  ranks by the median miss. A yes/no Target is still judged by AUC, but each fit compared is one
  more chance to pass by luck, so its interval now allows for all of them. For a Target of several
  classes, only a fit shown to beat the baseline by log loss can now be a class's chosen model. A
  fit that predicts the same as the baseline for every row never beats it. The chosen model can
  differ from 0.5's.
- **The Target gate warns and stops nothing.** In 0.5, explore skipped a Target's search where two
  simple models and the plain fits found no clear evidence. Now the search runs anyway, and the
  Report says that the evidence was weak. So a Target that 0.5 left with its plain fits can have a
  searched model, and a run can take longer. On a small example with two such Targets, fitting and
  searching the models took about 2 to 3 times as long for one, and no longer for the other. Set
  `suite.search` to `off` for the plain fits alone.
- **More interactions between Predictors are tried.** Explore now tries a pair of Predictors even
  if neither relates to the Target on its own. In 0.5 at least one had to. A pair must still
  improve predictions on Validation. At most 10 candidates are tested by default, a limit the Run
  file's `suite.interactions` sets.
  - The guided search can now also use a pair of two categories, and a pair with filled missing
    values. In 0.5 it left out both kinds, even after a pair passed on Validation. If it can't fit
    a model with a pair that passed, the Report names the pair and says why.
  - Accepting a pair whose missing values were filled no longer drops those rows from the models.
- **Models can straighten a skewed column first.** Order values often have a long tail: many small,
  a few very large. A straight line can fit such a column badly. The guided search now lets seven
  models (OLS, Logit, the median regression, elastic net, the linear SVM and SVR, and kNN) try each
  skewed number column straightened by a power, such as a log, which draws in its long tail. A
  model keeps its columns as they are unless the straightened ones are shown better on Validation.
  The Report shows both scores and the reason, and the Model card gives the column's effect in its
  own units and how to work the power by hand.
  - Fix the choice with `preparation` in `suite.pin`: `"as_is"`, the columns as they are (scaled by
    their mean and spread in a model that scales), or `"straightened"`. A pinned model skips the
    search, so it takes the plain fit's choice for everything else you don't pin.
  - Each such model costs at least one more fit, and none where no number column is skewed.
  - A pair of skewed columns comes in two forms. A product, a slope for each level and a distance
    from the group's mean are also made from the straightened column, and tested beside the raw
    one. The Proposal gives the power, how the raw pair did, and whether to accept one or both.
- **Models that predict every row exactly now tie.** Where a Target is worked out exactly from its
  Predictors, such as a total, several models can miss by nothing but rounding in the last digit.
  In 0.5 that rounding could decide which of them was best. Such a miss now counts as 0 in the
  median and 90th-percentile misses the leaderboard ranks by, and a tie on both goes to the model
  listed first.
- **Harrell's C counts a few more pairs.** It now counts a pair where one Unit had the event on the
  day the other was last seen without it. Where Units entered late, it compares an event only with
  the Units being followed that day. On 4,000 made Units, C moved by 0.0001 or less. It can move
  more where many Units share a day.
- **When explore proposes a log or Gamma model.** Explore reads from a model's misses which power
  of the Target suits it (Box–Cox's λ). For a Target far from 0 for its spread, such as a mean of
  250 with an SD of 16, rounding could give λ's interval a wrong end, or stop it from being worked
  out. It is now right, so for such a Target the Proposals can differ.
- **TF-IDF components.** Rows that hold only a few different texts could give a component that held
  only rounding noise, which models then read as a Predictor. The Toolbox now leaves out any
  component under a billionth of the first component's size, where size is how far a component's
  values lie from 0 overall. A model that read one can change.
- **Effects reads only what was known in time.** It reads its Nodes by the same links and time
  rules as explore (see [explore](#explore-in-06)). Estimates can differ from 0.5's in these cases:
  - An event at the very time of the outcome no longer counts, nor one at the end of the follow-up
    days.
  - Where the outcome has only a date, with no hour, an event with an hour on that day now counts.
    In 0.5 it was left out, unless its dataset was read by day.
  - Where the Run file names no outcome time, the date that prepare split the Target's dataset on
    is used. With no such date, effects refuses a dataset that has times, as explore does, unless
    `links` marks it `fixed`; both then read it whatever its times. `effects.follow_up_days` then
    applies too, where 0.5 ignored it: a Unit that started too late to be followed for all those
    days is left out.
  - Where `links` names an earlier cutoff, a Unit whose outcome has no cutoff time is left out.
  - A Node that attaches no date is read by a date of its dataset, the one prepare split it on
    where there is one. In 0.5 every event counted. Where a Node attaches `picked_at` and prepare
    split its dataset on `posted_at`, each event is read by the later of the two.
  - A dataset with no times is left out with a warning, unless `links` says that its values never
    change.
- **How much memory is free no longer changes what a Cleaning script returns.** The Toolbox reads
  Raw data in chunks, and cut them smaller where less memory was free, so a script that used its
  chunk's mean, say, could give another answer. A source with a Cleaning script is now always cut
  into the same chunks. Those can differ from the chunks 0.5 cut, so such a script may answer
  differently than in 0.5. That mean is still of one chunk's rows, not of the whole source. A
  script that draws random numbers can still differ from run to run, unless it sets its seed. A
  script must be saved as UTF-8, so the run can keep a copy of it.

### Explore in 0.6

- **Explore reads Predictors from several Clean datasets.** In 0.5, explore refused a Target whose
  Predictors weren't all in its own Clean dataset. Now name every dataset in
  `inputs.clean_datasets` and offer the Predictors by their own names. Explore reads each missing
  one onto the Target's rows from the dataset that holds it: the last value known before the row's
  outcome. Where one dataset holds everything, nothing changes.
  - The datasets are linked by the Unit key unless the Run file's `links` names other key columns.
    `links` can also name the column that says when each row was known, and an earlier cutoff.
  - A dataset with no dates is read only once `links` says that its values never change. Until then
    the run goes on without its columns and warns you.
  - Where a row shares its day with the outcome and one of them has only a date, with no hour,
    explore reads the row and the Report warns how many Training rows rest on such a row: if it was
    written after the outcome, the scores can look better than they would on new rows.
  - The Run plan says which Predictors come from which dataset, and its leakage check measures them
    as the run reads them. It warns where a value could be read before it was known, because
    another date in its dataset is later.
  - The columns are saved as a Derived set, such as `links-orders-1`. The Report counts the rows
    that read nothing and why, and shows what each link's evidence says.
- **The search can use more than the last value of a linked dataset.** Where another dataset has
  several rows for one row of the Target's, explore also works out their mean, lowest and highest
  (of each number column), their count, and the time since the last. Each is a new Predictor list,
  beside the last values: `mean`, `lowest`, `highest`, `count` and `time_since_last`. A Family
  takes one where it is shown better than every Predictor together on the Validation rows. Where
  the two can't be compared, it takes the list with the smallest loss and warns, as for every other
  list. The summaries read the same rows that the last value is chosen from, those of the cutoff's
  own day included, with the same warning. The new lists use some of the search's budget. The Run
  plan says how many fits they take, and `suite.pin` can name them.
- **Explore shows what each Node adds in turn.** Where a Target's Predictors are read from several
  datasets, the Report now fits the chosen model again on the first dataset's columns, then on the
  first two's, and so on. A figure and a table give each one's gain in the Validation score over
  the step before, with its interval, and the Report names each that is not shown to add, or that
  changes no prediction, as the model's settings can cause. The order is your graph's where the Run
  file names one with a Node for every dataset the model reads, and otherwise the order in which
  the values were known, with the times that set it. A gain depends on its place in that order, and
  it is about prediction, not what a change would do. It chooses nothing. A Target takes at most
  one more fit for each dataset after the first, which the Run plan counts. Three kinds of Target
  get no such table and no added fit: a time to event, one whose chosen model is the baseline, and
  one with a single Unit in its Validation part.
- **The Run plan asks when each Predictor became known,** in explore and effects. A value recorded
  after the outcome can give the answer away, and no score can tell it from a strong early reading.
  The plan now lists every Predictor by what is known of its time. A column of the Target's own
  dataset is listed as not known until you name it in the Run file's `columns.known_times`, with
  its date column or, on your word alone, as known before the outcome. A column read from another
  dataset is listed by its link. The plan refuses a column whose named date is later than the
  outcome's. Where you name nothing and a date Predictor's own dates are later, explore warns you
  and goes on, and effects refuses it as before. The plan also says which leakage checks ran for
  each Target and which couldn't: a column with no warning isn't shown to be safe. A run that names
  nothing gives the same numbers.
- **A yes/no model can rank well and give poor chances.** The Report now warns where the chosen
  model's predicted chances scored no better on Validation than the Target's own shares among the
  Training rows. The warning is beside the leaderboard and on the Model card, and gives both log
  losses. Use such a model to put rows in order, and don't read its chances as probabilities.
- **Top terms show the plain ratio too,** in explore and describe. Beside the log-odds ratio, which
  is pulled toward no difference, each word now has `share_ratio`: how many times as large a share
  of the level's words it is as of the other levels'. The words and their order don't change.
- **The Search plan counts fits as the search does.** The guided search reads `suite.budget` as a
  number of fits, 60 for the default 20 minutes, for each Target and on every computer. In 0.5 the
  Run plan's Search plan could promise more fits or fewer than that: it shared one budget between
  all the Targets, and after a finished run it turned the minutes into work at that run's speed.
  Now it counts the fits it expects by the search's own rules, and says why the search can make
  more or fewer. After a finished run, it also gives a rough time for that work, read from that one
  run, beside the minutes asked for over all the Targets. Where the two are far apart, it names the
  setting to change. The search's own reading of the budget is the same as before, and the budget
  still never stops it.
- **Some settings do nothing yet, and 0.6 says so.** The Run plan warns where `suite.fit_weights`
  is set, since no fit reads those weights. The guide's entries on balanced class weights and on
  the rare-class sample said that the search can try them. No run fits a model with either, in 0.5
  or now.
- **Explore goes on where you offer a column with gaps and its `_was_missing` column.** Prepare
  proposes `weight_kg_was_missing`, and explore refused a run that offered it beside `weight_kg`,
  since it is always no in the rows that hold a weight. Explore now reads `weight_kg` alone, marks
  the gaps itself where it fills them, and warns of it in the Run plan. This holds for numbers and
  categories, but not for dates, for a time until an event, or for a `_was_missing` column that a
  hypothesis names.

### Effects in 0.6

- **Effects tests whether an effect depends on another column.** Oven temperature may raise scrap
  for one supplier grade only. For each exposure, effects now tests every other column that was
  settled before it, by your graph's arrows, the Nodes' times or the graph's mark that the column
  was recorded before the exposure. The Report gives the difference between two groups' effects
  with its interval, the Confirmation part's figure first, and says whether the two are consistent. It
  names the pairs with no find, how small a difference could have been missed, and why any pair
  wasn't tried. The overview lists each find with the average effect it splits, up to 5 findings in
  all. A find says that the groups differ, not that changing the other column would change
  anything. An effects run takes longer, by one more model for each pair tried.
- **Effects asks where the data and your graph disagree.** Two Nodes can stay related with no arrow
  between them, times can run against an arrow, or an effect can differ by a column with no path to
  the Target. For each, the Report now asks one plain question beside the estimate it bears on.
  Your graph's estimate comes first. Beside it, where the column was settled before the exposure,
  is the estimate that also holds that column fixed. Until you answer, use your graph's estimate
  and give the other beside it, unless the times leave neither usable, which the question then
  says. The Toolbox never changes your graph. For a graph that is "not contradicted", the Report
  now says what was looked for.
- **A Node can be measured by a dataset with other keys.** For one kept by site and day, such as
  staffing, name its keys in `links`, and each Unit reads its own site's row. Effects can't tell
  whether the column you name as when a row was known is the right one, and it takes your word that
  a dataset marked `fixed` never changes.
- **Effects warns for every Node where the order within a day isn't known.** Where an event and the
  outcome share a day and one of them has only a date, the event counts. The Report says how many
  Units rest on such an event, what could be wrong with the estimate, and how to be surer. In 0.5
  it warned only for a dataset read by day.

### Experiment, describe, forecast and periods in 0.6

- **A Target's `spread_by` is read.** Since 0.4 the Run file took this setting, a column of periods
  such as a batch or a shift, and Reports told you to name it, but no run read it. An experiment and
  an effects run now show how far each level's result moves from one period to the next. For a
  yes/no Target this is the only way to see it. If you named it in an earlier run, run
  that again. A run that doesn't name it is unchanged.
- **An experiment whose groups have the wrong sizes no longer claims random assignment.** Where the
  sample ratio check warns, each finding about a Factor opened "Since channel was assigned at
  random" and said that it "changed" the Target. It now opens "The groups' sizes don't look like
  the planned assignment, so this may not be channel's doing", and says by how much the Target
  differs. The numbers are the same.
- **Describe says how strong a pair is.** A pair is called strong only where all of its interval is
  0.5 or more from 0, and weak where all of it is within 0.3 of 0. The Report's first findings can
  hold weak pairs, and now say so.
- **A forecast says how little its interval may rest on.** The sentence on the first week ahead now
  gives the number of Validation weeks behind its interval and, under 20 weeks, says that it can be
  far off. Where the test for a pattern doesn't show one, the Report says that and gives the
  p-value. It said that the weeks showed "no sign of a pattern".
- **The periods grid counts the rows that its Leads are measured on.** The week-by-week table of
  Validation rows counted some that the Split had left out, so a count could be too high. The
  Leads were measured without those rows, and don't change.
- **A Lead in a periods run gives what "measurably more" rests on.** Its sentence now has the share
  of the group's rows that the model misses by a lot, with its interval, the share of all rows, and
  the largest of the models' p-values.
- **Eta's interval no longer hangs** where a number is made from a category with only a little
  noise: past a point where SciPy's own sum grows too long, it is worked out by its normal limit,
  which agrees with it to 8 digits there.

### Scripts, weights and new rows

To predict new rows, use `predict` in a notebook with the Toolbox, for a model on the "full" or
"pruned" Predictors. Use the model's predicting script where there is no Toolbox, for a model the
search found, and for one that `predict` refuses, such as one that reads a mean over a group.

- **A Replay script checks a model without EDA Helper.** An explore run now writes one for every
  kind of model it fits, in the Data packet's `replay` folder. It is two files that belong
  together: the script, which has each step in order and is the one to read, and a file of the
  functions it calls, whose name ends in `_functions.py`. They need only Python, numpy, pandas and
  those of SciPy, scikit-learn and statsmodels that the model uses. The packet's `README.md` says
  how to run it.
  - From the Raw data the script cleans the columns, makes the features, fits the model and scores
    it, then prints each published score beside the one it made and says whether they match. It
    first runs the packet's copy of each Cleaning script that prepare ran, and makes the columns
    that prepare and explore made, such as the log of a number, the filled values and the
    interactions. Where the model reads columns or their summaries from another dataset, it reads
    and cleans that one too, and matches its rows as the run did.
  - What was learned from the Training rows, such as the value a gap is filled with, it learns
    again there. What the run was given or its search found, such as a tree rule's thresholds and
    levels, it takes as given, and the step of a rule says which of the two it was.
  - A changed Raw data file, a changed copy of a Cleaning script or another version is a warning,
    and the script carries on. If a Raw data file or a Cleaning script isn't found or can't be
    used, it says so and starts from the Clean dataset. If that isn't found either, the script says
    "Not reproduced", which folder it looked in and how to name another.
  - A model has none if it needs a column of a Derived set that wasn't read from another dataset by
    a link: the Report and the packet's `README.md` then say why. A model of the time until an
    event has no Confirmation score, so its script checks the Validation score alone.
- **Effects and experiment get Replay scripts too.** An effects run writes one for each Target,
  `effects-` and the Target's name, and an experiment writes one, `experiment.py`. Each builds the
  rows again, from the Raw data where the run says which rows it read and otherwise from the Clean
  dataset, which the script and the Report then say. It makes each estimate it lists where it opens
  again, with its interval and p-value, and says whether they match. Beside that list is what it
  leaves out, such as the graph search and the Bayesian network. An effects script lists what each
  graph says to hold fixed for each exposure, with the reason for each column. The estimates are
  effects only if the graph is right, and the script can't check that. The Report names the script
  beside the estimates.
- **Forecast, periods and describe get a Replay script too,** one for each run: `forecast.py`,
  `periods.py` and `describe.py`. Each makes the numbers of the run log again and the tables behind
  the Report, writes those tables to a folder beside itself, and compares both with the Data
  packet's. `forecast.py` also forecasts on from newer weeks: name a CSV file of the newer rows after
  it, and it says how many weeks came in, warns of a week with no row, in the file or in one series,
  and writes the weeks ahead. If the run ended midweek, it makes that week again from the Study's rows
  and the newer ones. It leaves out a week whose rows don't make it whole, and says so. Its last line
  says whether the newer weeks were used, and if not, why.
  Each script lists what it leaves out, such as the search along the timeline or the unusual rows.
  The run logs of the three now also hold how each column was read and the software versions. Where a
  describe run read a capability, the packet's `rows.csv` numbers each row's Unit in a column named
  `split_units`, which `describe.py` reads.
- **A script predicts new rows without EDA Helper.** An explore run now writes one for every model
  whose weights it saves, in the Data packet's `predict` folder, under the model's name with
  `-predict.py` at the end. Give it a CSV file of new rows with the Raw data's column names. It
  writes your rows again, in their order, with the prediction, its interval and the interval's
  level, or the chance of each class. It never fits the model: it opens the saved weights, and what
  the run learned from the Training rows is written in the script's own files.
  - It says which rows not to trust. `outside_training` is yes where a number or a level is outside
    what the Training rows held. The interval is no wider there, and the run never checked it on
    such rows. `check_this_row` names the columns and how far the furthest is outside, or why a row
    has no prediction, such as a customer with no order in the 7 days before. It looks at one
    column at a time, so it misses an unusual mix of ordinary values. How many rows are later than
    Training's last date is printed once, and marks no row.
  - It carries on where it can. A new level, a missing value or column, and another version are
    counted, though that can end with no row predicted. Where a Predictor comes from a Unit's
    earlier rows, or compares a row with its group, the script reads those rows from the Study, and
    says so where they can't be found.
  - It reads the other datasets its model reads, and matches their rows to the new ones as the run
    did. Give it a file of a dataset's newer rows with `<dataset>=<file>`, and it reads them with
    the Study's, or alone with `--without-study-rows`. With no file it reads the Study's rows, and
    says so. A row with nothing to read there is marked in `outside_training`, and `check_this_row`
    names the dataset and each value that was filled, up to five by name. A new row most often has
    no outcome time yet, such as an order that hasn't shipped. It then reads every row known by
    now, or by the time you write after `AS_OF` at the script's top. A dataset's name or a file in
    the command that it can't find stops it, and nothing is predicted.
- **`predict` says which rows are outside Training too.** Its table has `outside_training`, except
  for a time until an event, and `prediction_interval_level` after an interval. To use `predict`
  with a model that reads a column from another dataset, give the new data a column of the name the
  Report gives it, holding the last value known before each new row's cutoff. The model's
  predicting script reads the other dataset itself.
- **A model's weights open without the Toolbox.** Explore now writes two more files beside each
  saved model in the run's `models/` folder. Together they are the model's weights, the numbers it
  predicts from. The saved model itself, the `.pkl` file, still needs the Toolbox. The `.npz` file
  holds the weights' numbers, which numpy opens with `allow_pickle=False`, so opening it runs no
  code. The `.json` file holds the model's names, settings and category levels. From the two, numpy
  alone can predict what the Toolbox's model predicts: in our tests, numbers agreed within 1 part
  in 1,000,000 and classes exactly. K-nearest neighbours can differ on another computer when it
  reads more than 15 columns, counting a category as one for each level after the first: where
  several rows are equally near, it could pick another of them. The rows you predict must already
  be prepared as the model's were: missing numbers filled, rare levels pooled and Predictors
  transformed, as the Model card lists for each Predictor. To get the code for it, call
  `predicting_code_of` in `eda_helper/model_weights.py`. It returns the code as text, which you can
  save and run where there is no Toolbox. An example is at the top of that file. The code gives no
  interval and applies no decision rule. The two files' hashes are on the Model card, under
  `weight_files`. The files stay out of the Data packet since they can hold Training values, such
  as the rows k-nearest neighbours keeps. Keep the `models/` folder out of anything you share.
- **Where a script can't be written, only that script is missing.** The Report is still written
  with every number in it. This can happen where the run log lacks a value a script needs, or the
  Toolbox can't write one of its steps. The packet's `README.md` lists each missing script, why,
  and what helps. What `run.go()` prints names up to three models for a reason, and up to three
  reasons, then points to that file. The leaderboard marks each model that lacks a script for any
  reason, such as weights the run didn't save, and the mark links to the reason. Each Model card
  names the model's scripts.
- **`run.build_scripts(model)` builds a model's scripts again,** such as after you changed or
  deleted one: `run.build_scripts("late-logit-full")`, with the identifier its Model card gives. It
  reads the recipes in the run's Data packet and nothing else, so it needs neither the Study's data
  nor the model's saved weights. For any other Workflow, give the script's name without
  `.py`.

### The log, the versions and the trace

- **A log of decisions.** Each run now writes `packet/run-log.csv`: one row for each decision it
  logs, with why. A row is yours wherever your answer to a Proposal or your Run file settled it, in
  bulk or not, and the Toolbox's where it chose without asking. It holds each Proposal and your
  Decisions. Each Workflow's log also holds:
  - explore: the search's choices, each model fitted, kept or dropped, and each warning. A model's
    row names the files that hold its weights.
  - prepare: each column's type, what each Cleaning script changed, each column made or left out,
    how many rows were left out for each cause, and how the Split was drawn.
  - effects: each Causal graph read and how it fits the data, what each estimate holds fixed and
    why, each estimate with its model and interval or why there is none, and each test of whether
    an effect depends on another column.
  - experiment: the design, the randomization checks, each Target's model with its effects, each
    term left out and why, each term's test, the interval of each level's spread, and each Factor's
    levels compared, with which aren't shown to be worse than the best.
  - forecast: each weekly series and the weeks held out, each method tried with its score, the one
    kept and why, its score on the held-out weeks, and the first week ahead with how its intervals
    were made.
  - periods: each search, how many Periods it found and where each begins, whether a test kept
    them, each Predictor's change between Periods, and each group that is a Lead or isn't, with
    why.
  - describe: the columns read, the distribution kept for each measure, how the pairs were ranked,
    each pair the Report leads with, each stronger pair it leaves out and why, and what each other
    step read.

  The log holds no row of your data, but it can hold levels of a category, such as the order of an
  ordinal's levels, so read it before you share it. `run-log-actions.csv` beside it says what each
  kind of row means and what its parameters hold, and the packet's `README.md`, which every run now
  writes, says how to read the log. When you change an answer and go on, the log keeps the old row
  and adds a new one that names it. Model cards and the leaderboard's table now give each model's
  `model_id`, the name the log uses.
- **How this run decided, a page in every Report.** It shows the run's log: first the model picked
  for each Target and what was left out, with who decided and why, then the whole log, which you
  can filter by action, Target, model, column and who decided. The page also says what the log
  doesn't hold. The Report of a run with no log says so.
  - Outside explore and prepare, each row says which estimate, test or check it is about, such as
    the levels compared, the Segment, the weekly series or the two Periods.
  - A column left out is listed whether a person dropped it, the Run file never offered it, or a
    choice of the search left it out for some models. A dropped column has the Toolbox's reason
    beside yours, and the rows that each Cleaning script dropped are counted.
  - Under it is each model's life: its settings and its score, then every decision on that model,
    in order, from its first fit to what became of it, each with its reason and a link to its
    evidence. The model picked is given with its score, the next model's and how far apart they
    are. A model's name on a leaderboard, and its identifier on its Model card, open its life.
  - The page lists each other dataset that Predictors were read from, and how its rows were
    matched.
- **There are 42 Copilot files, and `40-the-files-and-more-rules.md` lists them.** New ones teach
  linking datasets (31), when a value was known (32), reading links (33), the Replay and predicting
  scripts (34, 35 and 41), the packet's files (36), how a model's columns are prepared (37), and an
  effect that depends on another column (38). Copy the whole folder again, since many others changed too.
- **Three new Copilot files read the log with you.** `28-the-run-log.md` explains rows of the log
  you paste. `29-what-a-log-holds.md`, loaded with it, says what each kind of run logs and explains
  an effects or an experiment run's rows. `30-more-on-what-a-log-holds.md` does the same for a
  forecast, periods or describe run.
- **Every run saves the versions its last step ran on.** The Data packet now holds them in
  `versions.json`: the Toolbox, Python, each library, the matrix library that does the arithmetic,
  its processor code (which of its versions, each written for a type of processor, it chose for
  yours), its threads and the system. `requirements.txt` beside it pins the five libraries the
  Toolbox imports, so you can install those versions where packages can be downloaded. Another
  version can change the last digits of a result. Where the installed libraries can't open a saved
  model, the refusal names this `requirements.txt`. Every Model card holds the versions its model
  was fitted on. If a run took several sittings, both files hold the versions of the last sitting
  that ran a step, so for a model fitted in an earlier one, go by its Model card. If the
  threadpoolctl package isn't installed, the matrix library, its processor code and its threads
  read "not known", which changes no result. No user name, path or computer name is saved.
- **The Data packet shows which step made each file, and which Raw data that step could have
  read.** Prepare saves the size and SHA-256 hash of each Raw data file. A hash is a fingerprint
  that changes if one byte does, so you can check that a file is the one the run read.
  - `trace.json` gives each file's hash, the step that made it and what that step was given, which
    can be more than it used, back to those hashes.
  - `rows.csv` gives each row's Raw data source, its number there from 0 and its Split part;
    `left_out`, whether the Split left it out; and `weight`, how much it counts in a score. In
    explore, it has a `models_read:` column for each Target: True means the Target's models were
    fitted on the row or scored on it, and False means the Split left the row out, or the row lacks
    a value the models need. A Bayesian network can read other rows than a Target's other models,
    so it has a column of its own, such as `models_read:order_value:bayesian_network`. Where
    prepare kept exact copies of a row and a feature is learned from other Units' rows, such as a
    category's mean Target, it also has the row's Unit as `split_unit:` and the Target's name,
    which the Replay script reads.
  - `cleaning/` holds each Cleaning script as prepare ran it. `trace.json` and `rows.csv` hold no
    value from your data but those Units.
- **Prepare warns when a Raw data file changes while the run is under way.** The run and its Report
  name the file, since the Clean dataset may mix two versions of it: start a new prepare run. That
  run now reads a file you edited under its old name again, where it could reuse the columns an
  earlier run had read.

### Reports and smaller mends

- **"Held up" and "Did not hold up" are gone.** An estimate still far from 0, only smaller on the
  rows set aside, read as a failure. The Report now says "Consistent" or "Different", and for a
  difference whether it is smaller, larger or of the other sign, by how much, with its interval.
  It adds that a wide interval calls almost anything consistent. The rule itself is the same.
- **An overview says what it leaves out.** Where it shows the first 5 of 6 findings, it says so and
  where the rest are, in forecast, effects, experiment and periods. A forecast's names the series
  left out, up to three of them. A time estimate says first which steps it doesn't count. A graph the data had nothing to check isn't said to pass a check.
- **Write notes on a Report as you read it.** Each page of a Report now has a small Notes button.
  Choose it, then select text or pick a heading, graph, table or Model card, and write a Reader
  note. You can edit, delete and list a page's notes, save them to a file, one for each page, and
  open that file on another computer. The notes are kept in your browser and in the file you save.
  The Report's own files never change. Clearing the browser's data deletes any note you haven't
  saved to a file. When the run publishes its Report again your notes still show, and each says if
  the text or part it was on is gone. Where a file you open holds a later wording of a note, the
  note keeps both.
  - A Report you share with `run.export_topics` has the button if the published Report does. For a
    Report already published, `run.copy_with_notes("report-with-notes")` makes a copy that has it,
    in a new folder: in the run's folder, when you call it from the run's notebook. It can't copy a
    run that has only `report.html`, which an earlier version wrote.
  - To publish without it, set `report.reader_notes` to `false` in the Run file, or untick it in
    the Dashboard. It adds about 30 KB to each page.
- **Column names that stopped explore's Report no longer do.** A name with a backslash stopped it,
  and so did two names with no Latin letter, such as "名前" and "π²", since their graphs shared an
  id, the name each is found by. The id of a name with a letter that isn't one of A to Z, such as
  "π" or "ß", now ends in eight digits and letters made from the name. An accented letter, such as
  "é", counts as the one under its accent.
- **The packet no longer keeps the Model card of a model that explore dropped** when it ran the
  models again.
- **Plainer facts in the Reports, the README and the guide.** No number changes.
  - Explore's list of the Predictors each model read said that no transform was offered for a
    column such as `distance_km`, though prepare had made `distance_km_log` from it. Its line now
    names that column and says whether the model reads it too.
  - Where a test of groups' means and a rank test beside it part, the claim now always gives the
    groups' spreads.
  - The caution beside the worst-looking Segment now says how many rows and Units the Confirmation
    part needs for its score there to be the fairer size.
  - The Proposal to group by a column now says that the Split will try to balance its parts by that
    column.
  - The README now says which steps run again after a Decision and how long explore takes, and its
    numbers are those of a run made by its own steps. It has a few lines on each of the other five
    Workflows, and sections on new rows, Replay scripts, the run log and notes.
  - The sentence that sets the search's winner beside the best plain fit on Confirmation now says
    which way each end of its interval goes. The number could look outside its own interval.
  - The folded table of prediction coverage in each Segment now names the Segments that warn, where
    they are three or fewer.
  - An experiment's Report now says how many rows are in no combination of the Factors, since they
    have no value of one.
  - A forecast's Confirmation page now says that its graph is of the Validation weeks.
  - Every entry of the Statistics guide was checked against its sources, and those that claimed too
    much are corrected.

## 0.5.0

- **Reading the Report.** The Run summary explains how each piece counts
  the work inside it. Each sitting shows time spent on recorded steps.
  The estimate identifies whether it uses earlier runs in the Study or the
  reference machine. The first run uses updated rates measured with every
  model on the reference machine. The Statistics guide explains which models contribute
  to a shared Lead, when a fit can have a Model card without a score and
  why an elastic net can have scores without coefficient intervals.
- **The approximate kernel SVM.** For a Target of classes, the Toolbox now limits kernel
  columns to a quarter of the rows in the smallest calibration fit, so the solver can
  converge in fewer iterations. The limit is at least 100, but a sample with fewer rows
  can give only one column per row. Class balancing can add rows before the model
  applies its `rows` setting. If the resulting sample has fewer than about 6,000 rows,
  picks and scores can differ from 0.4's. The Model card shows the sample size and
  says when the column limit applied.
- **The approximate kernel SVM's memory.** The guided search now tries only settings whose fit
  needs at most 1 GB of memory by the Toolbox's estimate, for every kind of Target. 0.4 could
  try 200,000 rows with 1,000 kernel columns, which reached 5.4 GB. By the estimate, a fit with
  1,000 kernel columns meets the limit at about 27,000 rows for a yes/no Target and about 12,000
  for one of eight classes. The estimate counts all the Training rows a fit may read and any
  that class balancing adds. If even the smallest settings need more, the search leaves this
  model out, gives its share of the budget to the other models and still makes its plain fit.
  The Report's search path says what was left out. Picks and scores can differ from 0.4's where
  fits meet the limit, which depends on the rows, the kernel columns and the number of classes.
  A plain fit and a pinned one have no such limit, so they use the settings you give in the Run
  file.
- **Models that fit by iterating.** More of these fits now run until they converge, which means more
  iterations would barely change them. Some may still stop before that. In 0.4 the linear SVR, the
  approximate kernel SVM and quantile regression could stop after 1,000 iterations, before they
  converged. Their limits, and the elastic net's, are now far higher, so these models' coefficients,
  picks and scores can differ from 0.4's and some fits take longer. Prediction intervals for a
  skewed Target can also change. Each runs between the predictions of two quantile regressions, then
  is widened. Where one of those fits stopped at the limit, 0.4 gave rows one shared interval width.
  Now the width can differ from row to row. If a fit still can't converge, its Model card says where
  it stopped. The card says whether the fit reached its limit or its solver stopped it earlier. It
  also says whether that was the final fit or one used to choose a penalty.
- **Explore checks for a predictive signal before searching.** It compares two simple models
  with a baseline and repeats the comparison on shuffled data. With a Unit key it can make two
  separate tests: one swaps whole Units, to find a relation between Units, and one shuffles the
  rows inside each Unit, to find one within them. Either can show the evidence. Past
  25,000 Training rows or 50,000 Validation rows it reads a sample. When the evidence is weak,
  Explore shows the scores and skips the search for that Target. A weak relationship can
  go undetected. Set `rounds` to `off` to search without this check.
- **A plain model can keep the search going.** Explore no longer skips the search for a Target when
  one of its plain models is shown to beat the baseline on Validation, even if the Target gate, the
  check above, finds no signal. This rescues some of the Targets the gate wrongly stops, not all.
  A stop can still be wrong, above all where only a pair of Predictors together moves the Target and
  the rows are few.
- **Explore leaves things out, and says why.** Explore now works in rounds that only remove: a
  Target with no relation found, models not shown to beat the baseline (which reads no
  Predictor), and, at `rounds: shrink`, Predictors no kept model was shown to need. Nothing
  leaves the Report: each Predictor left out of the chosen model is marked noise, redundant
  (with its near-copy), interaction-only (with its partner) or uncertain, with the evidence.
  Importance intervals are computed only for models shown to beat the baseline, unless
  `suite.rounds` is `off` or `gate`.
- **Explore.** Segment tables now cover the top five models on each Validation Leaderboard,
  or all models if fewer than five were compared. Each class has its own ranking. The
  Report names the models with tables. Only those models compete for best in each Segment
  and need to share a gap for a Lead. This can change which models win and which Leads
  appear. A model that reached Confirmation only by winning a Segment may lose that
  check. The full Leaderboard stays in the Data packet.
- **Explore.** With three or more years of history, Confirmation now scores the models chosen
  on Validation and the models with Segment tables, which it uses to check whether each
  Lead's gap shows again. 0.4 scored every model compared on Validation there. On its own,
  scoring fewer models changes no score of a model still scored, no Lead and no claim; the
  change to Segment tables above can. The Confirmation table can be shorter. The
  Confirmation part's coverage, calibration, confusion and error results cover the same
  models as that table, whose new why_scored column says why each is there and whose
  caption says how many models, if any, were compared on Validation only.
- **Explore.** Permutation importance is now measured only where the Report reads it. It is
  measured for the models in the Leaderboard slots the Report shows (`suite.leaderboard`, 10
  unless you change it), on any class's Leaderboard. It is also measured for the best fit of
  each model the search's rounds keep, because the search and the record of every Predictor use
  it. 0.4 measured every fit it scored. Every other Model card says importance wasn't measured,
  and why. To measure more fits, raise `suite.leaderboard`. That can also change which models
  are checked on Confirmation, since the best of each family in those slots is. The importance
  values still measured are the same as without this change. One result can change: for a Target
  of several classes, the model checked on the Confirmation part is chosen on all classes
  together, so it can be outside every class's shown slots. The graph of where the winning model
  leads, in the Data packet, then groups rows by the first Predictors in that model's own list,
  not by its most important ones.
- **Explore.** Each permutation importance interval now uses 500 Unit resamples at every
  confidence level. At 95% confidence this is a quarter of the previous 2,000 resamples.
  The five shuffles and the importance estimates stay the same. The interval limits can
  move. At 99.9% confidence the lower limit falls between the two smallest resampled
  score drops and the upper limit between the two largest. A single resample can move
  either limit, so treat a limit near zero with caution. If the lower limit crosses zero,
  the Model card can change which Predictors it says the model leans on. The card shows
  the count above the importance table.
- **Explore.** Segments and Confirmation now reuse saved models when the
  model inputs and saved files match their records. The Progress line
  counts the fits read back across all models. If the step cannot recover
  a quantile model, it can rebuild it from saved coefficients without
  estimating them again. The step uses Training rows to refit any other
  model it cannot recover.
- **Explore.** The guided search now tries more settings for the same budget when a Target has
  up to 25,000 Training rows. Later rounds of successive halving then read the same Training
  rows, and a score already measured on the same rows needs no new fit. The budget no longer
  pays for those repeats. A third of the candidates (each a model with one choice of settings)
  reach the second round and a ninth the third, so a candidate used to cost about 1.44 fits on
  average and now costs 1. The part of the budget left after the search's stages then buys up to
  about 44% more candidates. With more than 50,000 Validation rows, the last round scores rows
  the earlier ones did not, so it is still paid for: a candidate costs about 1.11 fits and the
  gain is up to about 30%. Picks, scores and the search's path can differ from 0.4's. Above
  25,000 Training rows the budget is spent as before. The Search plan counts its fits the same
  way, and the Report says how the scores the search asked for differ from the fits the budget
  pays for.
- **The search asks for more evidence before it changes the Predictor list.** Explore still
  tries every Predictor list on each model's stand-in. It now keeps every Predictor unless
  another list is shown better on the Validation rows: the whole paired interval for how much
  lower its loss is must be above 0. Where the two can't be compared, it takes the list with the
  smaller loss. Before, it took whichever list scored lower, however small the difference.
- **Models are read beside their size.** The leaderboard groups models by how many
  Predictors they use, and shows, for each model, the shortest list that scores about as
  well as its best on the Validation rows. Nothing is picked differently.
- **Models in a Family share a Predictor list.** A Family is a kind of model, such as the linear
  models or the forests. It leaves the full list only when its best fit on another list is shown
  better than its best fit on the full list, by the same paired interval. So a model's list, its
  scores and which model is chosen can differ from 0.4's.
- **Four more Predictor lists are tried.** Explore's search now also tries the Predictors kept
  by four screens (one-Predictor tests, mutual information, ReliefF and stability selection).
  Each screen limits the noise it keeps by a rule its guide entry states. A list replaces
  every Predictor where it is shown better on the Validation rows. Where the two can't be
  compared, the search takes the lower score and warns. The Report says what each list is,
  how many Predictors it holds and which lists came out the same. The best of several lists
  looks better than it is on the rows that chose it, so Confirmation is the check. The Run
  plan counts the new lists' fits and the screens' work, and `suite.pin` can fix a model to
  a screen's list, or kNN to its `reduced` list. Pinning a model to `blanket` now fits it on
  the Markov blanket the Run plan found. Before, the search warned that it couldn't.
- **The Run plan counts the models you chose.** Explore's Run plan now reads `suite.only` and
  `suite.add`, so its search and memory warnings cover the models the run fits.
- **A change to the models or the search keeps more of a finished run.** After a change to
  `suite.only`, `suite.add`, `suite.search`, `suite.rounds`, `suite.budget` or
  `suite.interaction_models`, explore makes the Run plan again, then goes on from the models
  step. It keeps the distributions, the unusual rows and drift, the tests and the pruning it
  had. A control chart, run rule, capability study, `mahalanobis` or test in `suite.add` goes on
  from the earlier step that runs it. If the new Run plan changes a Proposal you decided on, the
  run waits for your Decision again, then runs the steps that read it. The results are the same
  as a new run's, but for the run's own records of its times and openings. `study.open_run` and
  the Dashboard say where the run goes on from, and `study.open_run` names the Run file keys
  that changed.
- **kNN reads fewer columns where the data allows.** Where k-nearest neighbours would read more
  than 15 columns, explore estimates how many directions the rows spread in. The search then
  also offers kNN about that many principal components in place of the columns, or fewer where
  90% of the variance needs fewer. It uses them only where they are shown better on Validation.
  The Model card describes the space used. kNN's scores can differ from 0.4's on any data, where
  rows tie on distance (by how much wasn't measured), and the list and settings the search picks
  for it can differ.
- **kNN is left out where its nearest rows show no clear evidence.** For each Target it
  searches, explore now checks whether kNN's nearest rows predict Validation better than they do
  on at least 95 of 99 shuffles of the Training Target. With a Unit key there are two kinds of
  shuffle, and either can keep kNN. Where they don't, kNN has no rank, and the leaderboard and
  Model card say why. Setting `suite.rounds` to `off` skips this check too. A kNN you name under
  `suite.pin` is still fitted and ranked.
- **Effects.** A Node with a Unit key can now offer what each Unit's events there give: how many
  there were, whether there were any, and the hours from the first start to the last end, the
  time between events included. Tick them on the Dashboard's Causal graph panel, or name them
  in the graph's file, such as "Inspection: count". If the drawn graph is right and complete,
  the Report then says how much the Target changes with each further visit, with having been
  there, or with each further hour from first start to last end. A run whose graphs name none of
  them gives the same results as before.
- **Which events and Units those estimates use.** Where the Run file names an outcome time, only
  events before the Unit's outcome count. If the Node also names the hours, its events that
  hadn't ended by then are left out of all its estimates, so its other estimates can change too.
  A Unit never at the Node has no hours, so every estimate that uses them leaves it out, and the
  Report says how many. The Dashboard says when the hours lack their start or end date, or when
  the Node holds a third date, once it has read the dataset's `columns.json`. Until then, it
  says that it can't check.
- **An experiment's effect says where it was read.** Where another Factor has more than two levels,
  an effect is the one at that Factor's first level, not a mean over its levels. The Report now
  says so, as in "with channel at phone". The numbers are 0.4's.
- **The Report's index.** Every Report now lists Experimental design and Design integrity
  before the effects, so an Experiment Report shows its checks first.
- **Effects.** A Unit's part of the Split now comes from the same event as its Target value.
  Before, where a Unit had several events at the Target's Node and one had no time, a
  Confirmation outcome could be counted in Training.
- **Effects warns when Unit keys don't match between datasets.** If the same Unit seems to be
  written two ways, such as A-01 and a-1, the Report says so. Before, it said that the Unit hadn't
  reached the last Node.
- **Effects no longer estimates within groups that the drawn graph says the exposure may change.**
  Doing so can show an effect that isn't there. The Report now says why there is no estimate, such as for temperature
  within reworked orders when temperature can lead to rework.
- **Effects stops reading shared data stamped after the outcome.** For data with no Unit key, such
  as staffing by day, a Unit now takes the last row of its day up to its outcome or the end of its
  follow-up days, whichever comes first. Before, it could take one from later that day. A Unit with
  no such row has no value, so an estimate can rest on fewer Units. This needs an outcome time named
  in the Run file and data with times: from dates alone, the Report warns that it can't tell.
- **Effects leaves out events and outcomes with no time.** Where you name an outcome time, an event with
  no time, and a Unit whose outcome has no time, are left out, and the Report says how many. A Unit left
  with an unknown count, or an unknown "happened", has no value there, not 0 or no. So an estimate can rest
  on fewer Units. Before, these events and Units were used without a word. A Node whose dataset has no time
  column at all keeps its events, and the Report warns of it.
- **Effects no longer says "changes" where the interval holds 0.** Where an estimate's interval holds 0, its claim
  now says that it "shows no clear change" in the Target. Before, it said "changes". A level of a category
  is "higher" or "lower" than the best only where its interval leaves out 0. One estimate's interval isn't
  widened for how many estimates the run makes, so among many a few can look clear by chance: the adjusted
  p-value beside it allows for that. A category's levels, compared together, do have wider intervals.
- **The effects Run plan** says which exposures won't be estimated within which Segments, and why, and that
  under a graph the search found, no estimate is made within any Segment.
- **Explore.** A multinomial Logit now gives its chances on a row with very large values,
  so a model 0.4 left out for a missing chance there can now be scored and ranked.
- **Explore.** A model pinned with `suite.pin` now uses the settings `suite.settings` gives
  it. 0.4 fitted a pinned model at its default settings.

## 0.4.0

- **Describe.** Profile a Clean dataset without setting a Target. See distributions, missing
  values, associations, groups of similar rows and weekly charts. Describe measures every
  eligible pair and calculates intervals for the strongest associations.
- **Experiment.** A new Workflow for a designed experiment. Name its Factors in
  `experiment.factors`. If you have them, also name the planned shares, the columns to check
  for balance, the Unit that was randomized, and a compliance column (yes where a row got its
  assignment). Experiment reads every row and cuts no Split. It checks the design first: its
  kind and aliases (effects the design can't tell apart), each group's share against the plan
  and each balance column's standardized mean difference. It then answers each declared
  hypothesis once, with Holm's adjustment, and marks everything else exploratory. Each
  Factor's effect on the Target comes with its interval, and each Factor's levels are
  compared with the best level. Since a Factor was assigned at random, the Report may say it
  changed the Target. Its graphs are the main effects plot, the interaction plot, a Pareto of
  standardized effects, the residuals' checks and, for an unreplicated design, the
  half-normal plot with Lenth's pseudo standard error.
- **Forecast.** A new Workflow that forecasts a measure week by week. Name its date, its
  measures (each summed, averaged or counted per week), an optional Grouping column for one
  series per level, and how many weeks ahead (`forecast.horizon`, 13 by default, with a
  warning outside 4 to 52). Forecast cuts its own Split from the weeks: the last horizon's
  weeks are Confirmation, as many weeks before them Validation, and the rest Training. It
  compares seasonal naive, ETS, SARIMAX and STL (each has a Statistics guide entry) by
  rolling forecasts over Validation, scored by MAE and MASE, and keeps a method only where
  its Validation MAE beats seasonal naive's. The Report shows each series' forecast with its
  80% and 95% bands, the bands' coverage on Confirmation and the methods compared, and says
  when seasonal naive was kept.
- **Notebooks and the Dashboard.** Experiment and Forecast each have a Workflow notebook and
  a Dashboard section, as the other Workflows do.
- **Run files and the Dashboard.** Set the confidence level and a declared hypothesis's
  direction. Edit fills, data quality rules, Graph requests, run comparisons, and which models
  to fit. Set the guided search (`suite.search`), its budget in minutes (`suite.budget`),
  models whose choices are fixed (`suite.pin`), whether fits weigh each Training row by its
  stratum's weight (`suite.fit_weights`: `"stratum"`), how many interaction pairs to test
  (`suite.interactions`), the prediction intervals' coverage (`suite.coverage`), the cost of
  each kind of wrong decision (`objective.costs`), what-if settings for Effects
  (`effects.what_if`), combined Predictors (`combinations`) and model curves among the Graph
  requests. Earlier Run files use defaults for the new fields. Update the renamed model names
  listed below.
- **Run summaries and estimates.** The Run summary shows each step's UTC start and end, observed
  seconds, peak memory, and stated work. The Run plan can estimate time from earlier runs.
  A measured runtime profile can preview a comparable Workflow or sweep as a multiple of a
  baseline and flag when a model reaches a fit sample limit.
- **Prepare.** Check each distinct value once and report when a wide-ranging column was
  checked on a sample of its rows. Set rules for business data, check duplicate rows and
  Unit keys, and see which columns tend to be missing together.
- **Explore data checks.** The Run plan flags Predictors that may leak the answer. The
  missingness checks show how the Target differs where a Predictor is missing. Model fills
  are learned on Training rows, with an indicator for each filled numeric Predictor. An
  indicator that never varies on the Training rows a model reads is left out, and the Report
  warns, naming it.
- **Free text.** Each free-text Predictor gets columns for its characters, its words and
  whether it is empty or missing. A bag of words is proposed: a 0-or-1 column for each common
  term, leaving out terms the other terms nearly predict. TF-IDF runs when named in the Run
  file (`columns.features.tfidf`). For a yes/no Target, Explore shows the terms that set each
  answer's rows apart. When a text column predicts too well, the leakage check names the
  terms behind it. The Report warns of each text column left out because it never varies or
  the bag of words predicts it. Identifier length and prefix are offered for identifiers only.
  The Types form shows each free-text example by its characters, its words and its first 40
  characters, never the whole value.
- **The detectable difference.** Each claim the Report says was not detected gives the
  difference its rows would have found 80% of the time. The Run plan gives, for each number
  or yes/no Target, the shift in its mean the Validation rows would find, on every row and on
  the smallest group of any Grouping column. The Segment table adds each Segment's
  `detectable_difference`, read at the run's confidence level, and marks `few_rows` on a
  Segment whose figure is over twice the overall one or over the Target's
  `smallest_difference`; the Report names each marked Segment and what marked it.
- **Explore models.** The Model library shows the available models and settings, including
  linear and approximate-kernel support vector models. The leaderboard shows the models
  compared, each family's best and the models picked for Confirmation. Model cards describe
  the fitting rows, settings, performance and Predictor importances. Each compared model
  gives a prediction interval for a number Target, or a set of likely classes, set on the
  Validation part; the Confirmation part shows how often they held the outcome, overall and
  by Segment, with a warning where they held it less often than promised. A quantile model
  leaves out a generated feature that repeats the others, as robust regression does, and says
  which it could not estimate separately, so its fit finishes the same way on every computer;
  a fill's indicator that never varies on the quantile fit's sample of Training rows is named
  as such, with that sample's size. The interactions you accept are fitted only for the
  compared models that score best on Validation without them: 3 by default, set by
  `suite.interaction_models`. The Run plan's time estimate names those fits as projected
  work, outside the time it counts. Segments and Confirmation fit interactions again only
  for the models whose fit with interactions beat their fit without them on Validation. The
  Report and the leaderboard name the models tried with interactions and those that were
  not. The interaction screen skips a Validation slope contrast where a level has fewer than
  2 Units whose rows hold more than one Predictor value, and its table says why. Set the
  intervals' coverage with `suite.coverage` (0.9 by default); a Grouping column's levels
  with at least 500 Validation rows get intervals of their own, and smaller levels share the
  pooled ones.
- **The guided search.** Explore searches for each Target's best model by default
  (`suite.search` is `"default"`; `"off"` fits the models without a search). Stage by stage it
  tries fills, standard features for each column's type, interactions, Predictor lists,
  reductions and class balance for each model family, then compares model settings: those that
  score best on a small Training sample go on to larger ones. The budget, 20 minutes unless
  `suite.budget` says otherwise, is a target, not a limit: it guides how much the search tries,
  and a run past it warns and carries on. `suite.pin` fixes a model's choices, and that model
  skips the search. Before anything runs, the Run plan's Search plan shows each stage's options
  and its share of the work. The Report's "The search's path" shows what was tried, the best
  Validation score against the fits spent, and why the winner won.
- **Features.** Explore makes calendar and number Predictors (with holiday flags from a CSV of
  dates in the Study's `holidays/` folder, named by `columns.features.holidays`), category
  frequencies, target encoding (each Unit's rows coded from the other Units' Target values),
  ordered codes, group counts, means and deviations, and lags and rolling means for each Unit.
  Each is fitted on Training rows and saved, so later rows get the same values. Lags and
  windows read only earlier rows and start over at each Split boundary in time order. Some are
  on by default, some proposed by a check and some made only when named: the Types form's "will
  get" column shows which before a run, and the Run plan counts them. Each fitted model's
  feature names link to their settings and Lineage.
- **Interactions.** Explore ranks Predictor pairs on Training, adds pairs and short rules from
  trees already fitted, and tests the top candidates on Validation: each pair's model against
  the model without it on the same rows, with an interval that resamples whole Units
  (`suite.interactions`, 10 by default; 0 turns it off). Each kept interaction is a Proposal;
  accepted, it is written into the Run file's `combinations`.
- **Predictor lists and reductions.** The search can try a Target's Markov blanket, found on
  Training and measured again on Validation, as a Predictor list. A Predictor that may be the
  Target's child (a result of the Target, not a cause of it) warns of leakage and asks a
  Decision to keep or drop it. Reductions are cluster means, principal components (PCA) and
  factor analysis of mixed data (FAMD), and partial least squares (PLS) and linear discriminant
  analysis (LDA) projections fitted in Unit folds, each saved with its loadings to score later
  rows.
- **Class balance and calibration.** For a class Target with a rare class, the search can try
  class weights, a sample capped at the fit's row limit that keeps the rare-class rows,
  oversampling (random, SMOTE or SMOTE-NC) and leaving out Training rows named in `suite.add`
  (`without_unusual_rows`, `without_years:<years>`). Every row oversampling adds is marked, and
  calibration is checked on real rows only. One chart compares Validation calibration with and
  without the class balance choice.
- **Decisions from costs.** State what each kind of wrong decision costs in business units
  (`objective.costs`) for a yes/no, class or ordered Target. Explore chooses the threshold or
  cost-weighted rule on Validation, with intervals on its threshold and expected cost, checks
  it once on Confirmation, and draws the expected cost across thresholds.
- **Understanding a model.** Explore reports each fitted model's Validation permutation
  importance, with its interval, for each Predictor or group of overlapping Predictors. It
  draws model curves (how predictions move with one Predictor) for the best model's top
  Predictors, and learning curves for gradient boosting, the explanatory model and the models
  named with `learning_curve:<model>` in `suite.add`. Request a model curve from a finished
  Explore run in the Graph menu, by Target, Predictor and fitted model.
- **Unusual rows and drift.** Describe and Explore find unusual rows with an isolation forest,
  or a robust Mahalanobis distance when named, and describe how they differ from the rest,
  with their row numbers in the Data packet; no row is deleted. Explore's Segments say whether
  the models miss them more. Drift checks compare each Predictor across Split parts and years,
  and adversarial validation measures how well a model tells the parts apart from Predictors
  alone, naming the Predictors that do.
- **Graphs of related columns.** An undirected graph of number columns, drawn with thicker
  lines for stronger partial correlations, is estimated for each Clean dataset in Explore and
  over Describe's number columns. Effects compares each Target's Markov blanket on Training
  with its Markov blanket in each drawn Causal graph. When `bayesian_network` is named in
  `suite.add`, Explore fits a Bayesian network on the latest drawn Causal graph whose columns
  are all in the Clean dataset, and Effects gives each drawn graph a Bayesian network
  Validation score, a Model card and the Target's estimates for its `effects.what_if` settings.
  The Model library lists energy-based models, hidden Markov models and Markov random fields on
  mixed data as not offered: a Run file that names one skips it and says why.
- **Model settings and names.** In a saved Run file, use `gamma_regression` for `gamma` and
  `negative_binomial_regression` for `negative_binomial`. Valid settings outside the suggested
  range stay in the Run file with a warning. The Model library explains incompatible models
  that will be skipped and suggests settings to lower when a fit may use too much memory.
- **Statistical tests.** An odds ratio uses Woolf's log interval when each group has at least
  ten yes and ten no rows and the exact interval otherwise. The Report names the method.
  Games–Howell evaluates its level pairs together. A tested claim links to its Test ledger row
  and gives, after its effect, interval and row count, its p-value and, where several tests
  were adjusted together, its adjusted p-value.
- **Winner checks and Segments.** Explore can compare models across levels of a named Period
  column. Three packet graphs show how stable the winner is, where its lead comes from and
  what it predicts. The Report can warn when a check finds a fragile lead.
- **Saved models.** Use `run.model(target, model, predictors="full")` to fit a model again from
  a saved run you trust. Its `card` describes the fit. Its `predict(path)` writes a CSV for a
  Raw data file or Batch folder, with input warnings and reasons for blank predictions. Each
  row gets a prediction interval (`prediction_interval_low`, `prediction_interval_high`) for a
  number Target, or a `prediction_set` for a Target of classes, and a `decision` where the run
  stated its costs. The card records everything the model was fitted with, so `run.model` fits
  the recorded choices again, never a new search.
- **Reports and graphs.** Draw graphs from the Graph menu and see the source of each graph.
  Compare runs of the same Workflow, keep Analyst notes, or open the run's take-away
  Dashboard. Reports use consistent number and p-value formatting. Values intended to be
  copied into code or formulas use the keyboard minus sign.
- **Reading a Report.** Every Report page can be read in three Report views, chosen at its
  top, each showing more than the one before. Brief shows the findings with their warnings.
  Decide adds how sure each finding is and the numbers behind it. Evidence shows the whole
  page. A page opens in the view its link names, or else the one you last picked in that
  browser tab, or else Evidence, for the analyst who ran the Workflow. Switching keeps your
  place, and a copied link keeps its view (`?view=decide`). No view hides a Principal finding
  or a warning beside it.
  - Each run's overview gives its Principal findings: the run's three to five main claims,
    each with one number, its interval, how sure it is and where its detail is. How sure is
    read from the rows set aside for checking (the Confirmation part): "Held up" or "Did not
    hold up" where an Explore claim was checked on them, "Measured" where Effects estimated
    on them, and otherwise "Not checked", with the reason. In Decide, the overview groups the
    findings this way, what did not hold up first. With only one or two, a line says why so
    few; with none, as in Prepare, which makes no claims, a line says so.
  - Each section opens with a Headline, its claim in words that claim no more than its
    interval, beside the graph that shows its number; a section with no single claim keeps a
    plain label. The method and sources sit in a folded "How we know" part below it.
  - The Topic index names each Topic by a short name, its question beside it. The overview
    says once that the Data packet folder holds the files behind the tables and graphs, and
    links to it. It also says how many declared tests its Principal findings leave out; the
    Test ledger has a row for each.
  - Every interval is named by its level, such as "95% interval", never "CI". A difference
    keeps its sign, as the tables give it, and names its direction where its interval leaves
    out zero: "lower, at −0.93 percentage points (95% interval −1.60 to −0.25)".
  - The unusual-rows table's caption says how many rows it marked. In Explore's Confirmation
    Topic, the table of chosen models marks, in a `compared_for_first` column, the models
    compared for first place on each part.
- **Periods with more than one Target.** A Periods run now searches for Periods with every
  Target's Predictors, not only the first Target's. Its Principal findings take turns among
  the Targets: for each, the largest change in a Predictor from one Period to the next, for
  its interval's width. They are measured on the same weeks that found the Periods, so each
  says "Not checked".
- **Analyst note placeholders.** Each Report section, and each requested graph, with no note
  shows a placeholder where the note goes, naming the `notes.md` heading to write it under;
  printing leaves them out.
- **Decided Proposals stay.** When a step runs again with the Proposals you accepted and no
  longer makes a Proposal you already answered, the Run file and the Report keep it, with its
  evidence from when it was made and a line saying the step no longer made it. Its Decision
  stands until you change it with `run.decide`. A Proposal whose Decision is stale is still
  dropped, since no step would ask it again.
- **The correlation ratio, corrected for chance.** Describe's and Explore's correlation ratio
  is now "correlation ratio eta, bias-corrected": the square root of omega squared, as
  Cramér's V is already corrected. Uncorrected, a category of many small levels, such as 150
  suppliers, read as linked to every number by chance alone and ranked among the strongest
  pairs, and its interval sat above its own estimate. In the tutorial Study, supplier against
  billing date falls from 0.087 to about 0.02. The measure's name in the associations table
  changed with it, so code that picks rows by "correlation ratio eta" needs the new name.
- **Share intervals centred on their estimates.** Omega and epsilon squared's bootstrap
  intervals, used where a group has under 30 rows or is skewed, are now centred on their
  estimates: resampling many small groups put chance's spread between them in a second time,
  and the plain interval could leave out its own estimate. Their estimates are unchanged;
  only these intervals move, in Explore's test grid and in Describe's and Explore's
  correlation ratio. The Statistics guide's bootstrap interval entry shows a worked example.
  No step reports eta squared any more, so its guide entry is now an Idea, setting out the
  measure the others correct.
- **Epsilon squared and Cramér's V, corrected for chance and centred.** Three measures in
  Explore's test grid and Describe's and Explore's associations read as linked by chance
  alone. Over 150 groups of 20 rows with no real difference, each measure's interval left out
  0 in all 40 seeded tries.
  - Epsilon squared, Kruskal-Wallis' effect size, is now "epsilon squared (Kruskal-Wallis),
    bias-corrected": (H - k + 1) / (n - k), with k groups and n rows, in place of
    H / (n - 1). Uncorrected, it reads about (k - 1) / (n - 1) where groups differ by chance
    alone (0.05 over those 150 groups); corrected, about 0. Every epsilon squared falls, most
    where groups are many and small.
  - Cramér's V for Mood's median test is now "Cramer's V (Mood's median), bias-corrected",
    with Bergsma's correction, as the association matrix's Cramér's V already had. It falls
    the same way: 0.22 over those 150 groups, now about 0.03.
  - Both kinds of Cramér's V centre their bootstrap intervals on their estimates, in V squared,
    where chance's share adds, as eta's interval is the root of omega squared's. Each
    resampled table put chance's association in a second time. With 150 sparse levels against
    3 over 3,000 rows, the association matrix's V of 0.03 had an interval of 0.19 to 0.25; now
    it runs from 0 to about 0.12. On a small, well-filled table (4 levels against 3, 2,000
    rows), the interval now reaches lower: where the columns are truly linked, it left out 0
    in 39 of 40 tries before, and 26 of 40 now.
  - Code that picks rows by the old measure names needs the new ones.
- **Report fixes.**
  - Effects' graph of estimates counts the rows its model left out, not "none".
  - Effects lists each earlier run once under Prior exposure, and shows no empty table of
    graph checks.
  - The VIF captions name both flags, "over 5" and "10 or more".
  - A weekly chart says when its centre line, the mean of the weeks, differs from the mean
    over all rows, as a share for a yes/no column.
  - Describe's missing-patterns caption says it lists at most 10 sets, and how many rows it
    leaves out.
  - Explore's Confirmation coverage tables each have an id.
- **Performance.** Explore reuses the quantile fits during Segments and Confirmation, reuses
  the order of values for rank resampling, and keeps the Models checkpoint when optional
  model and fill Proposals are declined.
- **Copilot files.** The Index points to help with model settings, graphs and notes, opening
  saved models, Describe and comparing runs. The Run file instructions cover confidence
  levels and one-sided hypotheses. The Rules that choose between two Index lines have their
  own file, `24-when-two-index-lines-fit.md`: to ask Copilot which file to load, load it
  with `00-start-here.md`. Carrying a describe run's "Questions worth asking" into an explore
  run has its own file, `23-questions-worth-asking.md`.
- **Time to event in Explore.** A Target of kind time to event runs through Explore: each
  Predictor is tested with the log-rank test and a Cox model, with its hazard ratio and the
  difference in restricted mean time up to 365 days. Each level gets a Kaplan-Meier curve,
  and the Report says how many Units are censored. The `cox` model is fitted beside a
  Kaplan-Meier baseline, scored by Harrell's C with its interval and checked at 30, 90 and 365
  days. `cox` is saved with a Model card: its formula, each coefficient with its interval,
  and the baseline's share without the event at each horizon. `run.model` opens it, and its
  `predict` gives each new row's share without the event at 30, 90 and 365 days.
- **Locations.** A latitude and a longitude column paired in `columns.locations` give
  location features: the distance between locations, the nearest site, the sites within a
  radius, a grid cell and location clusters. No row's raw coordinates are written to a
  Report, a Data packet or the Dashboard. Explore's Report draws where rows fall, and warns
  when over half of Validation's rows sit within 1 km of a Training row, since its score is
  then of places the model has seen.
- **Comparing runs on the same rows.** When `compare_with` names an earlier explore run that
  read the same Clean dataset and the same Split, the "Compared with" section adds the paired
  difference: both runs' saved models predict the same Validation rows, and the median error,
  p90 error, bias and skill (for a yes/no Target, the AUC and calibration) each come as a
  difference, newer less earlier, with its interval from the same resamples of whole Units.
  The large miss share, MAE, RMSE and r squared aren't paired. A time-to-event Target isn't
  paired yet: no paired measure reads its shares without the event.
- **Process capability.** Add `capability:<column>:<LSL>:<USL>` (with an optional target
  after the USL, and either limit left empty for a one-sided spec) to `suite.add`, the list
  that also names models to fit. Describe and Explore then give a capability section beside
  the column's control chart: first the share outside spec in percent and parts per million
  with its interval, then Pp and Ppk, Cp and Cpk from the spread within weeks (each week a
  subgroup), Z.bench, and a histogram with the limits. Where the normal curve doesn't fit the
  measure (its Q-Q correlation is low), the indices are read by the percentile method. Where
  the control chart flags weeks, the section warns that the indices read a process that may
  have moved.
- **Pareto charts.** Describe draws each category column's level counts as a Pareto, largest
  first with a cumulative-share line, and the Graph menu offers `pareto`, by count or by a
  number column's sum.
- **Comparison with the best level.** Explore compares each Target's Segments with the best
  Segment, Effects the levels of a category column whose effect it estimates, and Experiment
  each Factor's levels, by Hsu's comparison with the best at the run's confidence level (the
  Statistics guide's "Comparison with the best level"). Each level is either tied for best
  (it could be the best) or clearly worse, with its spread; where the best level and the most
  consistent one differ, the Report points to the pair. Name `better` on a Target to say
  which direction is best, `spread_by` to name a column of periods, such as a batch, a shift
  or a date part, across which a rate's spread is read, and `columns.keep_levels` to choose,
  for each column, the levels a comparison shows, the rest folded into "Other".
- **Top terms by group.** For each free-text column, Describe shows the terms that set each
  Grouping column's levels apart, found on the Clean dataset's Training part and checked once
  on its Confirmation part.
- **Predicting with text and location features.** A saved model's `predict` rebuilds the text
  and location features on new rows from what Training fitted.

## 0.1.0

The first version. Put a table of business data in, decide each change it proposes, and get
back an interactive HTML page whose every claim links to the file that backs it, on a computer
with no network and about 1 GB of memory.

- **The Toolbox**, `eda_helper/`: one folder of Python you paste beside your notebooks and
  import with `import eda_helper as eh`. It is never installed.
- **Studies and runs.** `eh.new_study` makes a Study, the folder for one business problem, and
  `eh.open_study` opens it again. `study.new_run` starts a run of a Workflow, with its Run file,
  the one file that holds everything about the run, and its own Workflow notebook.
- **Four Workflows**, each an ordered list of steps to one end goal:
  - **prepare** reads Raw data (CSV files or zips of them, every value a string), proposes a
    type, a cleaning and a transform for each column, and writes a Clean dataset. A Cleaning
    script, written from the template in each Study, fixes what a Proposal can't.
  - **explore** studies each Target of a Clean dataset: its distribution, what goes with it,
    which models predict it, and the Segments where every model misses, which it reports as
    Leads.
  - **periods** finds spans of time whose data differ from the spans beside them, tests them,
    and writes a Period column for later runs to read.
  - **effects** reads a Causal graph you draw and estimates how much each Node changes the
    Target, each estimate stated as true only "if the drawn graph is right".
- **Nothing changes until you decide.** Each change is a Proposal with its evidence. You
  accept, change or reject it with `run.decide`, or take every one that needs no reason with
  `run.accept_all`. A run that stops carries on after the last step it finished.
- **Reports and Data packets.** Each run writes `report.html`, which opens in a browser with no
  network. Every claim in it says its n, cites the Artifact behind it, and links the
  Statistics guide entry for its method. Beside it, `packet/`, its Data packet, holds every
  Artifact it cites and the data behind each graph. `eh.to_csv` writes a Clean dataset out as
  one CSV file.
- **The Dashboard**, `dashboard.html` in each Study: an offline page to edit a run's Run file
  and draw a Causal graph. It saves an edit that `run.apply_edit` reads; it runs nothing
  itself.
- **The Statistics guide**, `eda_helper/guide.html` (`eh.guide()` prints where it is): each
  test, transform and model a Report can use, in plain words for a reader at Six Sigma Green
  Belt level, each entry checked against its sources.
- **The Copilot files**, `copilot/`: eight instruction files to load into Microsoft Copilot so
  it can help you start a run, write a Run file or a Cleaning script, answer Proposals, read a
  Report, draw a Causal graph and fix a refusal. Start with `copilot/00-start-here.md`.
- **The example Study**, `eh.example_study("practice")`: about 50,000 made-up orders from six
  sites, with each site's staffing, to learn on.
- **The README** sets the Toolbox up on your computer, then walks a first prepare run and
  explore run on the example Study, step by step.
