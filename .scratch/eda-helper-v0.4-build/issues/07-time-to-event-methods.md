# Time to event's methods

Type: task
Status: open
Blocked by: 02

## What to build

D39 Q17 to Q19's methods, in `survival.py`:

- the data rules: one row per Unit; delayed entry for a start before the data's first date,
  with the count; zero or negative durations counted and left out; a missing end censored at
  `censor_date`; under a forward Split, Training's follow-up censored at the cut;
- Kaplan-Meier by group (8 levels at most) with log-log 95% bands, the median time with its
  interval, the share without the event at the horizons;
- the log-rank test; a one-term Cox (statsmodels `PHReg`) for a number Predictor;
- the restricted mean time to the event up to the last horizon and its difference; the hazard
  ratio with its interval;
- Harrell's C by ranks, O(n log n), with a Unit-resampled interval, and calibration at each
  horizon; the proportional-hazards check from Schoenfeld residuals, as a warning;
- the censoring sentence and the share-at-horizon sentence.

## Files

- eda_helper/survival.py
- tests/toolbox/test_survival.py (new)
- docs/guide/: kaplan-meier, log-rank, cox, rmst, concordance (new)

## Implements

D39 Q17 to Q19.

## Done when

- On synthetic exponential lifetimes with known hazards and censoring, the curves, median, hazard ratio and C match theory within their intervals.
- Harrell's C is O(n log n): its scaling test doubles rows.
- Scaling along rows (250,000 to 500,000) and along its count, each at most 2.5 times as long; memory flat as the count doubles.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

