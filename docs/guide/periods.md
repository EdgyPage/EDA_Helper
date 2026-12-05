# Periods: spans of time found in the data

Level: Black Belt
Kind: Idea
Runs as: an Idea
Source checked: yes

## What it is

A Period is a span of weeks whose Predictors are distributed differently from the weeks beside
it, such as the weeks after a staffing change or after a new carrier started. A Period need not
follow a season or recur, and data may have none. Periods are optional: by default a whole
dataset is one Period, and no run needs Periods. There are three ways to have them, or not:

- **Found in the data**, by the periods Workflow, which tests each boundary it proposes against
  shuffled weeks and held-out time. Once tested and accepted, a Period it finds can be used like
  any other Predictor, so a later explore or effects run can compare the Target across Periods.
- **Named by you**, as a column in your data, such as `period` holding "before" and "after",
  given to a run as a Predictor.
- **Left out**: a run with none takes the whole dataset as one Period.

## When the Toolbox runs or proposes it

The periods Workflow, on a dated Clean dataset, along the date column the Run file's
`columns.period_columns` names. Its steps:

- it measures each Predictor's distribution week by week (weeks start on Monday) and how
  differently every two weeks are distributed, all Predictors together;
- it searches for the best boundaries for each number of Periods from 1 to 8, each at least 3
  weeks long, and proposes how many from where the cost curve bends (the cost is the total
  distance between the weeks inside each Period, which more Periods always lower), with a
  runner-up;
- it tests the Periods found on held-out time, and by shuffling blocks of weeks and searching
  again, to see whether the data with no Periods would show boundaries as clear;
- with at least two full years, it looks for Periods that recur each year, with boundaries
  within 2 weeks of each other in both;
- your Decision accepts the Periods, and they are written as a `period` column in a Derived set,
  naming each row's Period from its date. A row dated outside the weeks searched is named
  "outside", and explore warns of it; a recurring Period names any date.

The Report opens on a timeline of the Periods, then each Predictor's quantile bands per Period,
the week-by-week distance map, the tests, and each Target's distribution per Period.

## What it assumes, and how the Toolbox checks

- **Found from the Predictors alone.** No Target is read while the Periods are found, so a
  Period stays honest when the Target is later compared across it.
- **Weeks are the grain.** A week cut by the data's first or last date is dropped, and named;
  days are used only when the Run file asks.
- **The search always finds something.** Boundaries come out even of data with no Periods,
  which is why the held-out and shuffled tests decide whether they are more than chance. A
  recurring Period seen in only two years is "seen in both years, not tested on a held-out
  year", exploratory only, never a primary finding.

## Its effect size, and how to read it

The distance between Periods, beside each Predictor's quantiles in each: "From the week of 3 June
to the week of 26 August (13 weeks), orders a day ran at a median of 1,900 (25th to 75th
percentile 1,750 to 2,050), against 1,400 in the weeks before." The tests give how often
shuffled data showed boundaries as clear as these.

## What it can't tell you

Why the Predictors changed. A Period says when, not what made it change: the staffing story is
yours to tell, from what you know of those weeks.

## Going further

The search is exact: dynamic programming finds the best boundaries for each count of Periods,
not one boundary at a time, and the distance between weeks is the Wasserstein distance, summed
across Predictors (each has its entry). The count is read from the bend in the cost curve,
since the usual information criteria assume independent rows, which weeks of one business are
not; a modified BIC's choice (a score that charges each extra Period, as AIC charges each
parameter) is marked beside it, and a clustering of neighbouring weeks
cross-checks the boundaries.

## Sources

- Truong, C., Oudre, L., & Vayatis, N. (2020). Selective review of offline change point
  detection methods. Signal Processing, 167. Freely readable at arxiv.org/abs/1801.00718.
  Finding boundaries in a sequence by an exact search over a cost, by dynamic programming
  (section 5.1.1), and the modified BIC (section 6.3).
- Wikipedia, "Change detection", en.wikipedia.org/wiki/Change_detection: finding the times
  when a sequence's distribution changes, and testing whether a change occurred.
- Wikipedia, "Seasonality", en.wikipedia.org/wiki/Seasonality: regular, repeating patterns tied
  to the time of year in business data, which a recurring Period may follow.
