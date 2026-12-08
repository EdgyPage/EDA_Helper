# Lags and rolling windows

Level: Green Belt
Kind: Method
Runs as: `group_features.lagged_features`
Source checked: yes

## What it is

A lag gives a Predictor's value at the latest eligible earlier timestamp for the same Unit.
The rolling calculations give the mean and the number of observed values, separately for the
preceding 7 days and the preceding 28 days.

## When the Toolbox runs or proposes it

The history function makes lags and rolling windows for requested numeric Predictors when
given a Unit key and a date column. When Explore uses this function, these calculations
will run on request.

## What it assumes, and how the Toolbox checks

The Unit key links each row to its history, and the date column puts the rows in order.
Rows selected as eligible supply history. A row excluded from that selection can still
receive a lag and rolling values. The function uses history strictly earlier than the
current row. The rolling calculations include rows exactly 7 or 28 days earlier in their
respective ranges. History starts over at each boundary of a forward Split. A row exactly
at a boundary starts the new part and can use only history from that part.

If the latest eligible earlier timestamp has several observed values, they must all agree
for the lag to have a value. If those values disagree or all values at that timestamp are
missing, the lag is missing. Each of the two rolling counts includes every observed row in
its time range, including rows that share an earlier timestamp. With a known Unit and date,
a count of zero means that range has no eligible observed readings and its mean is missing.
A missing Unit key or date leaves the lag, both rolling means and both rolling counts
missing.

## Its effect size, and how to read it

Suppose a machine made 12 parts two days ago and 8 parts six days ago, with both readings
after the last boundary of the forward Split. The lag is 12 parts. The 7-day rolling mean is
10 parts and its observed count is 2. The count shows how many readings went into the mean.

## What it can't tell you

A lag can refer to a reading from long ago. The rolling mean describes the observed rows, so
several readings from one day can contribute more to the mean than a single reading on
another day.

## Sources

- Rob J. Hyndman and George Athanasopoulos, Forecasting: Principles and Practice, 3rd edition, section 5.10, otexts.com/fpptr/tscv.html, for the time-order rule.
- pandas documentation, DataFrame.rolling, pandas.pydata.org/docs/reference/api/pandas.DataFrame.rolling.html, for time-based windows that include the lower endpoint and exclude the upper endpoint.
