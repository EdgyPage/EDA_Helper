### Reading stops

- `docs/guide/lags-and-rolling-windows.md:22` “only eligible rows strictly earlier than the current row.” **Stuck.** I could tell which timestamps qualify, but had to inspect `eda_helper/group_features.py:154–173` to see that `eligible_rows` controls which rows supply history. A row excluded from history can still receive features.
- `docs/guide/group-aggregates.md:23` “keeps information from Validation and Confirmation out of the reference values.” **Reread.** I wanted an explicit statement that those rows still receive results. Their own numeric values determine their deviation and rank against the Training reference.
- `docs/guide/group-aggregates.md:34` “half of each equal Training value.” **Reread.** The 0.67 example has no ties. With Training values 10, 20, 20, and 30, a value of 20 ranks at 0.50. A value below all four ranks at 0 and one above all four ranks at 1.
- `docs/guide/lags-and-rolling-windows.md:25` “missing values for the lag and both rolling calculations.” **Reread.** I had to connect this with line 30 to distinguish a missing count from zero. A missing Unit or date gives a missing count. With a valid Unit and date, zero means the window contains no eligible observed readings.
- `eda_helper/group_features.py:143` “same Unit and forward Split part.” **Moment.** I checked the guide to learn that a row exactly at a cut starts the new part and cannot use pre-cut history. The guide explains the inclusive lower window boundary and the tied-timestamp lag rule clearly, including the missing lag when the latest timestamp has no usable reading.

### Overclaims

- `docs/guide/group-aggregates.md:17` “In explore, a Grouping column enables the count by default.” `docs/guide/lags-and-rolling-windows.md:16` “In explore, request lags and rolling windows.” Both describe present Workflow behavior. The ticket provides standalone functions and synthetic tests. The Workflow caller and a resulting Report are pending. I found no statistical overclaims in the examples.

### Three most costly stops

1. Which rows can supply lag history.
2. Whether Validation and Confirmation rows receive group features.
3. What half-weight ties mean on the 0–1 scale.
