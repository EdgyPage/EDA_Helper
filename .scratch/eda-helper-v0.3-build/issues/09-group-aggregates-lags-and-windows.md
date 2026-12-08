# Group aggregates, lags and rolling windows

Type: task
Status: resolved
Blocked by: 01, 02, G1, G2

## What to build

The catalog's features that read other rows, in `group_features.py`.

- **Group aggregates over a Grouping column** (D27 Q6): the group's mean, a row's deviation
  from it, its rank within the group and the group's count, from Training rows only; proposed
  when a Grouping column is set, the count on by default (D27 Q1). The deviation is the one
  D26 Q5 makes for a number by category interaction (21).
- **Lags and rolling windows** (D27 Q7): only when the Run file names a Unit key and a date,
  and only on request (G2): the previous value plus 7- and 28-day windows per Unit, from
  strictly earlier rows, never across a Split cut from the future.

## Files

- `eda_helper/group_features.py`
- `tests/toolbox/test_group_features.py` (new)
- `docs/guide/`: new entries for group aggregates, and for lags and rolling windows, each
  stating its leakage rule

## Implements

D27 Q1, Q6, Q7; D26 Q5 (the deviation it reuses).

## Done when

- A Validation row's group mean is Training's; a planted later row never enters a window, and
  no window crosses a forward cut.
- Scaling along rows and along Units; memory flat as Units double.
- The guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- The user chose the rolling mean and observed value count for both the 7-day and 28-day
  windows. Group percentile ranks use only the same group's Training values, with ties
  sharing their midrank. Unit history resets at every forward Split cut. The lag and both
  windows ignore same-timestamp and future values. Both windows include values exactly at
  their lower boundary.
- Tests phase covers `group_aggregates` and `lagged_features` on synthetic, row-aligned
  Predictors. The focused run with `--full -n 0 -p no:cacheprovider` reached 15 expected
  failures because both entry points are still absent. The scaling cases time 250,000 to
  500,000 rows at 25,000 Units, then time and trace peak allocations at 25,000 to 50,000
  Units with 250,000 rows fixed. The amended cases check interior tied ranks against their
  group's Training values, exact time boundaries, observed counts and two forward cuts.
  The rank assertions leave the scale and finite-sample convention open. The tests leave
  the lag value open when several observations share the latest strictly earlier timestamp.
- Implementation uses a 0–1 percentile rank: add the count of lower Training values
  to half the count of equal Training values and divide by the number of observed Training
  values in the row's group. A nonmissing group absent from Training has count zero. A missing
  group key gives missing aggregates. Ticket 21 can call
  `group_features.training_group_means_and_deviations` with its numeric column, consecutive
  group codes (missing is -1) and Training mask. That function also serves the proposed group
  aggregates and has no ranking work.
- The lag uses the latest eligible earlier timestamp in the Unit and Split part. When the
  values at that timestamp disagree, or they are all missing, the lag is missing. The rolling
  means and counts use each observed row, including rows that share an earlier timestamp.
  An appended regression exercises conflicts, agreement, an all-missing previous timestamp,
  and duplicate indexes. The frozen tests are a byte-identical prefix.
- Performance baseline at `b1248dc` was a stub with no working path to time. The implementation
  sorts integer group and time keys and searches sorted arrays in at most O(n log n) work,
  with linear segmented reductions for group ranks and timestamp ties. Range sums use
  successive adjacent blocks, with at most O(n log(1 + w)) work for a largest window of w rows.
  Scratch arrays are linear in rows and process one numeric Predictor at a time. The returned
  columns grow with row count times the number of requested Predictors. Input width outside
  the requested columns does not enter the feature calculations.
- One run overlapping other test suites measured 2.54x history row growth against the 2.5x
  bound. The revised implementation compresses dates to ranks so both window widths can search
  the same ordered integer keys. It also drops
  completed ranges from later range-sum passes. The next run measured 2.20x history row
  growth but 2.68x aggregate row growth while suites still overlapped. The rank path now
  looks up counts by group code instead of repeating them for each group. The test bounds
  and frozen assertions stayed as written.
- In the frozen scaling workload, one numeric Predictor was measured with data generation
  outside the measurement. The final focused run passed all 16 cases, with 2.24x row growth
  for aggregates, 2.17x row growth for history, and 0.85x history growth at fixed rows as Unit
  count doubled. A separate timing and allocation run observed the following values for the
  same workload. Its aggregate row-growth measurement was 3.13x, over the 2.5x bound.
  Other suites overlapped the measurements, and aggregate timing varied across runs at
  these sizes. Peak figures are traced allocations for this module job including its
  returned columns.

  | Rows | Units | History seconds | History peak MiB | Aggregate seconds | Aggregate peak MiB |
  | ---: | ---: | ---: | ---: | ---: | ---: |
  | 250,000 | 25,000 | 0.480 | 58.25 | 0.153 | 35.21 |
  | 500,000 | 25,000 | 1.147 | 118.81 | 0.479 | 68.59 |
  | 250,000 | 50,000 | 0.464 | 55.46 | 0.176 | 37.07 |

  Reproduce the checked growth with `pytest tests/toolbox/test_group_features.py --full -n 0
  -p no:cacheprovider -rP` through the repository virtual environment.

- Review fixes reuse `intervals.unit_codes_of` on rows with a Unit and date, leaving missing
  Units or dates missing in the returned features. The history code coerces only eligible
  values and stops forming adjacent blocks once no range needs another level. The group
  mean retries only an overflowing Training group, scaling its values by
  a power of two. A window with values that could overflow a sum uses bounded, observed-count
  weighted block means. Ordinary windows sum only their own eligible values, so overflow
  in an irrelevant history block cannot affect their results. Appended regressions
  cover a finite Training mean and deviation near the float64 limit, large values inside a
  rolling window, and large values outside normal windows.
- The first serial review-fix run of the unchanged scaling cases measured 2.18x aggregate row
  growth, 2.12x history row growth, and 0.91x history growth as Unit count doubled. A subsequent
  combined gate measured 2.96x history row growth. Window bounds now shift each distinct
  timestamp once per width and search once for consecutive equal bounds. The final focused
  run passed all 18 cases, with 2.33x aggregate row growth, 2.23x history row growth, and
  0.52x history growth as Unit count doubled. A separate serial replay of the shared timing
  and allocation helpers measured these values for the same generated workloads:

  | Rows | Units | History seconds | History peak MiB | Aggregate seconds | Aggregate peak MiB |
  | ---: | ---: | ---: | ---: | ---: | ---: |
  | 250,000 | 25,000 | 0.142 | 62.31 | 0.052 | 34.88 |
  | 500,000 | 25,000 | 0.298 | 127.16 | 0.107 | 68.49 |
  | 250,000 | 50,000 | 0.114 | 58.80 | 0.050 | 36.16 |

  Independent serial replays after the review fixes measured aggregate row growth at 1.76x
  and 2.06x. The earlier 3.13x measurement remains an over-bound observation.
- Width runs held the input frame at 250,000 rows, 25,000 Units and four numeric columns,
  with all rows eligible and no forward cuts. Each requested Predictor produces five
  float64 columns. The timed run kept input construction outside the measurement. The
  ordinary traced peak includes the returning DataFrame. A second instrumented run reported
  the largest allocation peak between output column allocations, less the result arrays
  already allocated in that interval. The scratch figure includes shared arrays, the
  active Predictor's intermediates and incidental pandas allocations.

  | Requested Predictors | Seconds | Total peak MiB | Returned numeric columns MiB | Scratch peak MiB |
  | ---: | ---: | ---: | ---: | ---: |
  | 1 | 0.130 | 62.31 | 9.54 | 56.59 |
  | 2 | 0.206 | 71.85 | 19.07 | 56.59 |
  | 4 | 0.393 | 90.92 | 38.15 | 56.59 |

  The width measurements include the fixed work of ordering dates and finding history
  bounds. Per-Predictor work and the retained result columns grow with requested width.
  The measured scratch peak stayed flat across these widths.

- The [beginner reader report](../reports/09-beginner-reader.md) prompted wording changes
  in both guide entries. They explain which rows supply or receive history, how Validation
  and Confirmation use their own numeric values against the Training reference, and when
  an observed count is missing or zero. They show a tied rank and state that the Explore
  integration is future work.

- The final Guide and non-timing feature checks passed, with 422 passed and 3 timing cases
  deselected. The ordinary suite passed with 5,515 passed and 1 skipped. The skip requires
  SciPy's Games–Howell implementation, which the installed version predates.
  A serial feature replay overlapping other ordinary suites passed 17 cases and
  exceeded the aggregate row growth bound at 2.71x (0.3200 s to 0.8678 s). History row growth
  was 2.25x and fixed-row history growth as Unit count doubled was 0.89x. The serial retry
  passed all 18 cases with other suites still running. Aggregate and history row growth were
  both 2.30x, and history time at fixed rows grew 0.89x as Unit count doubled. The Unit
  allocation bound passed on both runs.

### Rows for the one-function table

| Task | The one function |
| --- | --- |
| A numeric value's Training group mean and deviation from it | `group_features.training_group_means_and_deviations` |

### For CHANGES.md

- Group counts use Training rows. Group means, deviations and percentile ranks use the same
  group's observed Training values. Requested lags and rolling means and counts use strictly
  earlier eligible rows for the same Unit and start over at each forward Split boundary.
