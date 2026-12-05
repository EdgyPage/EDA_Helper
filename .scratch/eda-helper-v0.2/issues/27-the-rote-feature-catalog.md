# The rote feature catalog

Type: grilling
Status: open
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
