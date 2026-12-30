# Notes handed to 0.7

What 0.6 found and left for the next version. Nothing here is decided or built. Add to it as 0.6 closes.

## The transform funnel

The user, 2026-12-25: "I think tightening up our transform funnel may be better served by another version". Today a skewed
column's transform is prepare's Proposal alone, chosen without the Target, and no stage of the search tries one. 0.6's
[42](../eda-helper-v0.6/issues/42-models-pick-their-scaling.md) adds scaling and normalizing for the models that need it, and
stops there. For 0.7, one funnel from a raw column to the forms worth trying, each judged on Validation:

- **Logs.** Checked 2026-12-25 on `dev` at `c4cbeaf`, on six made shapes at 500, 5,000 and 50,000 rows:
  - A power that is a log in all but name does become the log. Where no standard power lies inside the interval, the nearest
    is proposed, so powers of about -0.5 to 0.25 give the log.
  - That can go too far: at a best power of 0.22, the log turned a skew of 2.6 into -1.3, which is itself past the limit of
    1 that calls for a transform, and it was still proposed. The power 0.22 itself, or a square root, may serve better.
  - A column with one zero or negative value never gets a log. It gets Yeo-Johnson at its exact power (-0.14 on counts with
    zeros), and never `log(1 + x)`, on purpose, since the added 1 depends on the column's units. A small number on the
    column's own scale in the zero's place (0.6's D28) would allow a real log.
- **Ratios.** The user, 2026-12-25, agreed to move all of it here from 0.6's
  [43](../eda-helper-v0.6/issues/43-the-search-on-data-shaped-like-real-data.md), which holds every table. 0.6 makes the first
  column over the second alone, and none where either holds a zero or a negative value in Training.
  - **Ready to build: a guard, and both ways round.** On 192 planted Studies it kept 20% of the planted pairs in place of
    2%, and added 0.14 points of the baseline's loss to the best model.
  - **The guard's floor is the user's idea, by standard deviations.** Of the column below the line, take the logs of its
    sizes other than 0 in Training. The floor is `exp(median - 2 x s)`, `s` being 1.4826 times the median distance of the
    logs from their median, or their plain standard deviation where that is 0. A size nearer 0 is raised to it, keeping its
    sign. On 351 Studies of nine kinds of column it gained 2.23 points, against 1.57 for the lowest 1%, and its worst
    Study was 0.00. It is weaker on a column of few values, half of them the smallest. The 2 was picked on the same runs:
    check it on fresh ones.
  - **The share, `a / (a + b)`, is the best single form:** +0.45 points over 0.5's ratio (0.23 to 0.72). The ratio
    straightened after it is made: +0.32 (0.16 to 0.48). The log ratio: +0.18 (-0.01 to 0.42). The percentile ratio:
    +0.09 (-0.12 to 0.35), so leave it out.
  - **The larger loss is before the form:** the planted form given untested is worth 1.89 points more than all the forms
    together. 50 of 192 planted pairs never reach the ten places, and the proof on Validation drops most of the rest.
  - Products of columns straightened first, and interactions for Targets of several classes, which get no test at all.
- **Order:** a transform before a product or a ratio is another feature than one after it. Nothing compares the two.

## Left out of 0.6 on purpose

- A time-to-event Target in effects, by a Cox model with the drawn graph's adjustment set.
- Making an experiment's design, where today the Toolbox reads one the person made.
- Reading events as rows, or in sequence, in place of one row a Unit.

## What the last readings of 0.6 left

From 0.6's [30](../eda-helper-v0.6/issues/30-the-guides-and-copilot-files-for-0.6.md): the
[beginner reader's walk](../eda-helper-v0.6/reports/30-beginner-reader.md), by its stop numbers, and the
[persona sweep](../eda-helper-v0.6/reports/30-persona-sweep.md). The rest of the reader's stops were mended in 0.6.

- **Stop 22:** the Split's warning repeats its floors for each supplier. One line with the lowest, then a table.
- **Stop 23:** the README's step 19 holds two stops in two bullets. A list of what to do, with the reasons after it.
- **Stop 24:** the Run plan's Proposal is one long paragraph. "12 of the 12 listed are not known" reads as a fault.
- **Stop 27:** each model's life lists its parameters as raw JSON, above nothing a reader needs. Fold them.
- **Stop 33:** say on the page which numbers a Replay script leaves out, in place of only in the script.
- **Stop 34:** a model has three names: on the page, its identifier, and its weights files' (with a space).

Choices for the user on what a Report shows, from the sweep:

- **The overview's top:** the warnings on the chosen models, the claims checked and the scripts sit in a fold above the
  findings. Put each warning with its finding, and give the fold a link.
- **Links inside a page:** several headings can't be linked to, and three of explore's tables share one id. Many asked.
- **The question about a missing arrow:** say which way it would run, from the two Nodes' times. Three asked.
- **Forecast's overview:** the warning that STL was left out is the same under every site. Say it once.
- **Page length:** Model selection, Process performance, Segments and Confirmation. Behind 9 of round 10's 15 misses.
- **0.5's list still stands:** each whole site's scores under a Segment graph, each site's late share in describe, a group's
  planned rows in the experiment, the penalty of describe's adjusted graph, and the E-value on the rows set aside.

**The best level across explore's Segments.** 0.4 built it (`segments_best_level.py`) and its tests pass, but no step of
explore calls it, so no Report has ever shown it. Either wire it, which adds a comparison to each Grouping column's
Segments, or take it out. The guide no longer says that explore runs it.

## Leads that may only reflect a row's size

The user, 2026-12-25, on 0.6's [39](../eda-helper-v0.6/issues/39-v1s-release-findings.md): "Go in .7 notes".

On the example at a tenth of its orders, 3 of `order_value`'s 4 Leads are orders of 4 or more items. Bigger orders are worth
more and are missed by more, which may be all those Leads show, yet each says "No column checked explains the gap". The
idea: compare a Segment's misses with those of other rows predicted about as large. Where that closes at least half the
gap, the Lead says so and is listed last. It changes the Leads table. The half is a guess, to be measured.

## The order of a Unit's rows

From 0.6's [33](../eda-helper-v0.6/issues/33-what-a-units-history-adds.md), measured on 300 made Studies with
[18](../eda-helper-v0.6/issues/18-summaries-compete-with-the-last-value.md), which hold the tables. A strong candidate.

- **What it gains:** first-to-last change or slope, largest step, the last two categories as one, and how many rows in a row
  hold the last value, each as a list of its own beside 0.6's five summaries: +7.33 points (5.77 to 9.10) where the order
  matters. The longest gain is the run of one value (+14.94), the least the largest step (+3.51).
- **Why it waits:** where no order was planted the mean was -0.10, but its interval reaches -0.61, past the limit of -0.5
  set beforehand. One yes/no Study did it: 42 points of log loss, with its AUC from 0.755 to 0.712.
- **Try first:** fresh Studies, more of them yes/no, and the harm judged by AUC there too, as D25 has models judged. Then
  whether the extra lists take fits that the settings need, which was read from the code and not tested.
- **Not found by it:** an order from earlier in a history, such as "store, then web" at any time.
- **Also open from 18:** a Family takes one summary at most, so two that matter together were never tried; and summaries
  always added gained 1.47 points more, but did harm where none mattered.

## Scaling that 0.6 measured and left

From 0.6's [42](../eda-helper-v0.6/issues/42-models-pick-their-scaling.md), which holds every table. Gains are on the best model a
search picks, in points of the baseline's loss.

- **Robust scaling** (median and interquartile range): -0.01 (-0.36 to 0.38). It helps kNN by itself (+3.29 with extreme
  values) and the kernel SVM by itself (+4.27), but a tree beat kNN in 160 of 209 planted Studies. Try it for those two.
- **Splines, clipped copies and group means from straightened columns:** -0.83 (-2.98 to 0.64), resting on two poor yes/no
  Studies. Not shown either way.
- **Each model's own choice of the rote features:** nothing gained, by either rule.
- **A rule that finds more curves without harm.** Normalized by the smallest loss gained +0.53, but cost 0.16 on ordinary
  lines. The rule built found a curve in 9 of 48 Studies.
- Not measured: Poisson, Gamma, robust regression, LDA, QDA, naive Bayes, Targets of several classes, missing values.

## Row weights that no fit reads

Found by 0.6's [25](../eda-helper-v0.6/issues/25-every-model-and-feature-replays.md), true since 0.3: `suite.fit_weights: "stratum"` passes every
check and nothing in explore reads it, and `suite.pin`'s class balances `balanced` and `rare_class_sample` fall back to the plain
fit with a warning. `augmentation.training_fit_of` can make the weights, but no model's fit takes them.

- 0.6 warns of the first and says so of all three in the guide and the Copilot files. 0.7 makes them work or takes them out.
- To make them work, every model's fit, its scores, its saved weights and its Replay script must read a weight for each row.

## Effects of a category exposure

Found by 0.6's [34](../eda-helper-v0.6/issues/34-effects-and-experiments-replay.md), which mended the worst of it: until 0.6 Confirmation picked its own
two levels and compared them with the two published. Three things are left, each of which changes published numbers.

- **Standard errors:** the change from the earlier estimate reads each one off an interval made for several comparisons, as if
  it were made for one. In made Studies 0.5% to 6.5% of re-checks read "not consistent" where 5% should.
- **Clustering:** Dunnett's comparison takes every Unit as independent, so where Units share values, such as a day's staffing, the
  interval can be too narrow. 0.6 says so and doesn't mend it.
- **Within Segments:** each Segment picks its own two levels, so two Segments' figures can be of different pairs. Compare one pair
  across the Segments, and test whether it differs.

## Experiments with centre points, axial settings and blocks

Found by 0.6's [34](../eda-helper-v0.6/issues/34-effects-and-experiments-replay.md). 0.6 refuses these before any fit and says what to do; it fits none.

- **Centre points:** a run midway on every Factor puts each one's middle level in one combination alone, so two columns of the model are
  the same. To fit them: code the Factors -1, 0 and 1, add one column for the centre as the check for a curve, put the repeats at
  the centre in the pure error, and keep the centre out of group sizes, level comparisons and the main effects graph. About 20
  places in 6 files.
- **Central composite designs:** the same fault with axial settings. Until 0.6 a number Target went on and published effects that
  its rows can't settle. They need a response surface: squares and products of coded Factors.
- **A block:** the Run file has no key for one.
- **Several levels with combinations not run:** a yes/no Target stops on a singular matrix, and a number effect that needs a missing
  combination is still given, with only the empty-cell warning.

## Choosing ARIMA's differencing

0.6's [46](../eda-helper-v0.6/issues/46-faults-the-source-check-found.md) chooses d by KPSS's test and then p and q by AIC, as the source asks, so the units no longer
change the model. On 60 made series of each kind the misses changed by chance alone, but on the example's West series they went from
442 to 601, and South's from 928 to 1,013. Try choosing among a few d by the held-out weeks themselves, which are comparable across
d, and measure it on series of many lengths. A new row with no date also has no history in a predicting script (26).

## The speeds, on an idle computer (0.6's 38)

The shipped `eda_helper/rates.json` is 21 December's, from before 0.5's search was finished. Measure the Runtime profile as
`docs/runtime-growth.md` says, once 0.7's steps are settled, with nothing else running (other sessions and Codex too), and refresh the rates
from it. Ask the user for the time first. Check the load before, during and after, and throw the run away if anything else ran.

## `predict` in the Toolbox takes fewer models than the scripts do

Found at 0.6's end: `run.model(...).predict(...)` refuses a model that reads a mean over a group, which is nearly every one once those features
are accepted, and can't open a model that the search found, which is what explore picks. The predicting script does both. Either teach
`predict` the same, or have it run the script's own functions.

## What 0.6's last Copilot sweep left

Mend these with new dev tasks when a Copilot file is edited anyway, since any edit asks for the held-out sweep again.

- Files 13, 16 and 37 have no list of the words to leave out (T1307, T1610, T3702), and 10's R15 gives an example number that a reply took for the Report's (T1008).
- Routing: R23's "how sure" against R6 (T0506); R33's "estimates differ" and two graphs (T0605); R18, R19 and R24 on a censored Unit's word (T1702); R12 and R19 on a
  word on a Model card (T1706); R27 for 31 and 33 (T3304); R26's "a dropped model" against 37 (T3704).
- The scorer: a denial at some distance (T0520), "in 0.6" with no "version" before it (T1310), a banned word of the pasted text's own (T3504), 95% for 0.95 (T2906).

## What two finished Reports got wrong

Three readers went through 0.6.0's explore and describe Reports page by page: [what they found](../eda-helper-v0.6/reports/41-what-the-reading-found.md), with what the
maintainer checked. Take first what a person would act on: the weekly charts' limits across missing weeks, the moving ranges never flagged, calibration bands of tied
chances, "improved" with no interval, a 0 for a coefficient that couldn't be estimated, and "left out" said of a column the chosen model reads.
