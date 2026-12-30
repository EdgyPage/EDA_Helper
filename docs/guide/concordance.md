# Harrell's C and calibration at each horizon

Level: Black Belt
Kind: Method
Runs as: `survival.concordance_of`, `survival.harrell_c`, `survival.calibration_of`
Source checked: yes

## What it is

Two checks of a model that predicts time to an event. Harrell's C asks whether it puts the Units in
the right order: of every pair of Units where one had the event and the other is known to have
lasted longer, the share in which the model gave the Unit that had the event the higher risk. 1
orders every pair, 0.5 is a coin's toss. It plays the part an AUC (the area under the ROC curve) plays for a yes/no Target:
how well a model ranks the rows, whatever its numbers.

Calibration at each horizon asks whether its numbers can be read as they stand: at 30, 90 and 365
days, the mean share without the event the model predicted is set beside the Kaplan-Meier share
seen, with its interval. Past the last day any of the scored Units was followed, there is no
share seen to set beside it.

## When the Toolbox runs or proposes it

explore scores a time-to-event model with both on the Validation part, with Kaplan-Meier over
every Training Unit as the baseline a model must beat.

## What it assumes, and how the Toolbox checks

- The data rules of the Kaplan-Meier curve: one row per Unit, late entry, a zero or negative
  time left out, and censoring that has nothing to do with the event.
- A pair counts only when the shorter time ended in the event: a Unit still waiting can't be
  said to outlast or fall short of another past the day it was last seen. Two Units with the
  same risk count half.
- Where one Unit had the event on the day another was last seen without it, they are a pair:
  the second is known to have lasted longer. Two events on one day are no pair.
- An event is compared only with Units being followed that day. A Unit that entered on
  day 40 is no pair with one whose event came on day 40 or before.
- Units that move together: the interval resamples whole Units, so rows of one Unit stay
  together.

## Its effect size, and how to read it

C with its interval: "C = 0.68 (95% interval 0.66 to 0.70) on 4,000 Validation customers". A
calibration row reads: "at 90 days, the model predicted 71% without churn and 66% were without
churn (64 to 68)", so it runs high there.

## What it can't tell you

C says nothing of whether the predicted numbers are right, only their order; calibration says
nothing of the order. Neither says why a Unit is at risk. Scored on the rows a model was chosen
on, both can look better than the model is.

## Going further

Counting pair by pair takes time that grows with the square of the rows. The Toolbox counts by ranks
instead: sorted by time, then events before Units last seen that day, then risk, the pairs a Unit
wins are the later rows with a lower risk, which a merge of halves counts for every row at once, in
time that grows as n log n. The pairs with Units that hadn't yet entered are counted the same way
and taken off. Each resample of the interval counts each row as many times as its Unit was drawn,
and the interval runs between the resamples' percentiles.

## Sources

- Therneau, T. and Atkinson, E., "Concordance", a vignette of R's survival package,
  cran.r-project.org/web/packages/survival/vignettes/concordance.pdf, sections 1 and 2. The share
  of pairs in the right order, a tied risk counting half, its match with Harrell's C and with the
  AUC, which pairs of censored Units can be compared, and counting in n log n time.
- The reference manual of R's survival package, "concordance",
  cran.r-project.org/web/packages/survival/survival.pdf. That each event is compared with the
  Units still followed that day.
- Cameron, A. C. and Miller, D. L. (2015), "A Practitioner's Guide to Cluster-Robust Inference",
  Journal of Human Resources 50(2), 317-372. Freely readable at
  cameron.econ.ucdavis.edu/research/Cameron_Miller_JHR_2015_February.pdf, section II.F.
  Resampling whole clusters, here Units.
- SciPy's documentation of `scipy.stats.bootstrap`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html. The percentile
  interval.
