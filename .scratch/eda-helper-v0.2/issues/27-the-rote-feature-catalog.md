# The rote feature catalog

Type: grilling
Status: resolved
Release: 0.3
Blocked by: 06

## Question

Which basic features should each column type get without anyone coding them by hand (Q34)?
v1 has Box-Cox and Yeo-Johnson, day of week, days since the first date, named combinations,
currency and percentage stripping, and rare levels pooled. Settle the catalog by type, each entry
with its guide entry, its leakage rule and its default (on, proposed by a check, or named):
dates and timestamps (month, quarter, week of year, weekend, hour, the time between two date
columns, a holiday table the person supplies, since nothing comes from a network); numbers
(missing indicators, clipping, quantile bins, splines); categories (one-hot, frequency encoding,
target encoding inside folds, missing as its own level); ordered categories (codes, threshold
indicators); identifiers and text-like columns (length, prefix); group aggregates over a Grouping
column (the group's mean, a row's deviation from it, its rank within the group, the group's
count); and lags and rolling windows per Unit over time, with the leakage rules time demands.
And how a person, having confirmed each column's type on the Types form, sees what each type will
get before a run.

## Answer

Resolved 2026-12-05 by grilling: the user took every recommendation ("all else as you said"), with one addition to Q1, in their words: "give options for data replacement eg mean, median, mode for numbers and NA/missing for string categories".

- **When each feature is used (Q1):** cheap, safe features are on by default: date parts,
  missing indicators, missing as its own level, frequency encoding, a group's count. Costly or
  leak-prone features are proposed by a check, or used only when named: target encoding,
  splines, lags and rolling windows.
- **Filling missing values (Q1, the user's addition):** a person may choose how a column's
  missing values are filled: the mean, the median or the mode for a number, and missing as its
  own level (`NA`) for a category. Each fill is fitted on Training rows only, sits beside a
  missing indicator, and is counted as filled, never as observed. Ticket 28 settles the
  defaults, iterative imputation, and keeping a fill only where it beats dropping rows.
- **Dates (Q2):** month, quarter, week of year, weekend and hour (when the column has times) are
  on. Days between two date columns are added for the pairs the person names. Holidays come
  from a holiday table the person puts in the Study, since nothing comes from a network.
- **Numbers (Q3):** a missing indicator above 1% missing, as v1 does; clipping at the 1st and
  99th percentiles, proposed when outliers are flagged; quantile bins, proposed for the linear
  models; splines, proposed when a linearity check fails.
- **Categories (Q4):** one-hot encoding up to 50 levels, rare levels pooled as v1 does;
  frequency encoding always; above 50 levels, target encoding computed inside folds grouped by
  Unit (as ticket 24 decided); missing as its own level. Ordered categories get integer codes,
  and threshold indicators by proposal.
- **Identifiers and text-like columns (Q5):** length and prefix, by proposal only. An
  identifier itself is never a Predictor.
- **Group aggregates over a Grouping column (Q6):** the group's mean, a row's deviation from
  it, its rank within the group and the group's count, proposed when a Grouping column is set,
  computed from Training rows only.
- **Lags and rolling windows (Q7):** only when the Run file names a Unit key and a date, and
  only on request: the previous value plus 7- and 28-day windows, from strictly earlier rows,
  never across a Split cut from the future.
- **Seeing it before a run (Q8):** the Types form gains a "will get" column listing each
  column's features, and the Run plan counts them before anything runs.

Each entry gets its own Statistics guide entry and states its leakage rule in the build.
