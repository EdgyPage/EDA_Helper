# Process capability

Type: task
Status: open
Blocked by: 02

## What to build

D35 Q2 and Q3's methods, in `capability.py`, for a measure and its stated limits:

- the observed share outside spec in percent and parts per million, with a Unit-resampled
  interval, leading;
- Pp and Ppk from the overall standard deviation; Cp and Cpk from the pooled within-week
  standard deviation over `c4` (the control charts' subgroups), and with no date only Pp and
  Ppk with the line saying why;
- each index's interval from resampling whole weeks using each week's count, sum and sum of
  squares; Z.bench; no 1.5-shift sigma level;
- the percentile method for a measure the normal doesn't fit: data percentiles at 10,000
  values or more, else the best family by AIC among v1's fits; normal-based indices beside
  them only at a Q-Q correlation of 0.99 or more;
- one-sided specs and an optional target value;
- the wording: each index with its interval, 1.33 as "a benchmark many customers ask for",
  never "capable"; the shift warning where the I-MR chart flags weeks.

## Files

- eda_helper/capability.py
- tests/toolbox/test_capability.py (new)
- docs/guide/process-capability.md (new)

## Implements

D35 Q1 to Q3.

## Done when

- On synthetic normal data with known limits, the indices and the share outside spec match their formulas; on skewed data the percentile method is used and the normal indices are left out.
- Week resampling is linear in weeks, not rows.
- Scaling along rows (250,000 to 500,000) and along its count, each at most 2.5 times as long; memory flat as the count doubles.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

