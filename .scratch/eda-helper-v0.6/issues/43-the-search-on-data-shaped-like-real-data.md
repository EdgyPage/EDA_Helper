# 43: The search, measured again on data shaped like real data

Type: task
Status: open
Blocked by: -

## What to build

Added 2026-12-25 by [D28](../decisions.md#d28---ratios-and-the-test-data-behind-06).

**What was wrong.** 06's Studies, and those of 14 and 15, drew every number Predictor from one bell curve around 0. A
ratio is made only where every Training value of both columns is above 0 (`interactions._operations_of` and its
`positive_training`), so no ratio was ever tried in them. Skewed columns, counts with zeros, extreme values and columns on very
different scales were never Predictors either; 06 varied the Target's noise alone.

**1. A generator with real shapes,** kept in the repo's tests so that later tickets use it. Its columns are drawn from
different distributions in one Study: long-tailed amounts, counts with zeros, durations, percentages near their ends,
prices on a few values, two-humped mixtures, a column with rare extreme values, and values that go together. The example
Study's own columns are among the shapes. Truths are planted in the forms real processes take: a rate (one amount per
another), a share of a total, a product, a threshold, a pattern in the log, and none.

**2. Forms of a ratio.** For two number columns, compare on it, each made from what Training shows:

- the raw ratio, both ways round (today only the first over the second is made);
- the log of the ratio, which treats twice and half alike and tames a long tail;
- the share of the two, `a / (a + b)`, which stays between 0 and 1 and allows a zero;
- the ratio of the two columns' percentiles, which puts columns from different distributions on one footing;
- the raw ratio scaled or straightened after it is made.

Dividing each column by its own spread first only multiplies the ratio by a constant, so it isn't a form of its own.
Dividing columns centred on 0
isn't tried: the ratio runs off wherever the lower one is near 0.

**A zero below the line** ([D28](../decisions.md#d28---ratios-and-the-test-data-behind-06)): the ratio is still made, with a
number very close to 0 in the zero's place. One guard, in the one function that divides, so no pair is left out for a zero
or a negative value in Training. "Very close" is on the column's own scale: a small part of its smallest size other than
0 in Training, saved with the feature, so new rows and the Replay script divide alike. 0 over 0 is then 0. Such a row's
ratio is very large on purpose. Measure what that does to the models that read size (regressions, kNN, SVMs), beside
trees, and let the log and percentile forms, which tame it, compete.

**3. Measure 0.6's rules again on it,** beside the bell-curve figures: pairs kept with no main effect (14), its false keeps on
at least 40 Studies with nothing planted; models kept or dropped, by Target type (15 and D25), at the sizes 15 used; and
which planted forms explore finds today and which it misses.

**What follows** ([D29](../decisions.md#d29---the-transform-funnel-waits-for-07)). A rule that doesn't hold is brought to the
user with the figures. A form of ratio is built here only if it is a small change that clearly finds more and does no
harm where nothing is planted; the guard for a zero below the line is one if the figures agree. Everything else goes
to [0.7's notes](../../eda-helper-v0.7/handoff-notes.md) with its figures, and this ticket closes.

## Files

A generator module under `tests/toolbox/`, `interactions.py`, `suite_transforms.py`, `rules.json`, `run_file.py`, `dashboard.py`,
the guide's interaction entries, tests, `CONTEXT.md`, `CHANGES.md`.

## Done when

- The measurements are here, with counts and intervals, by shape and by form, and what they change.
- For what is built, tests: a planted rate between two columns of different distributions is found and used by a model; one zero no longer
  hides a pair, and its row gets the guarded ratio, the same on new rows; pure noise keeps no more than 14's bound.
- The added candidates' cost in fits and time is measured. The beginner reader has read the change.

## Comments
