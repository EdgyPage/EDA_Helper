# Beginner reader report for ticket 07

I read the changed public docstrings and all seven Statistics guide entries as a Python-literate Green Belt analyst new to EDA Helper.

## Stops a wording edit can resolve

- `eda_helper/features.py:138` — “the missing indicator’s share.” I expected to pass the observed share of missing rows. The argument sets the threshold, so `0.01` means the indicator is added when more than 1% of Training rows are missing. **Reread.**
- `eda_helper/features.py:139–142` — “in `selected` by column” and “distinct Training Units.” I had to infer the mapping’s shape and look up Unit in `CONTEXT.md:251`. An example such as `selected={"price": ["quantile bins"]}` and a note that several rows for one order count as one Unit within a bin would resolve both stops. **Reread.**
- `docs/guide/holiday-indicator.md:15–16` — “Name a CSV in the Run file’s `columns.features.holidays`.” I could not tell whether to enter a bare filename or a relative path. Showing `{"columns": {"features": {"holidays": "holidays.csv"}}}` alongside the Study-relative file location `holidays/holidays.csv` would resolve it. The `date` header, date format, and use of the saved calendar on replay were clear. **Reread.**
- `docs/guide/number-splines.md:16–18` — “replacing the straight term with a four-knot spline.” I had to work out that the comparison is between a model that uses the original number as a straight-line term and one that uses the spline columns, scored on the same Validation rows. **Reread.**
- `eda_helper/features.py:265` — “one column for each basis term.” I could not infer the return shape. Naming the six columns and saying their weights sum to one would help a Python caller fit a model with an intercept. **Reread.**
- `docs/guide/percentile-clipping.md:15–19` — “more than 1%” and “the 1st and 99th percentiles.” I briefly read the 1% outlier trigger as coming from the clipping limits. Two short statements, one for the outer-fence check and one for the replacement limits, would keep the rules distinct. The example and Training-only rule were clear. **Moment.**

The date-pair syntax, signed date difference, ISO week example, and missing-indicator example were clear.

## Stops that affect a method claim

- `docs/guide/quantile-bins.md:15–24` — “The number of bins is chosen from the data” and “perform about as well as the best.” I expected `fit_features` to pick the count until I saw it requires one. I understood the sequence after reading the map. Training supplies the cut points and Unit counts for each candidate. The later model comparison scores candidates and the original number on the same Validation rows, chooses the fewest bins among candidates treated as tied with the best, and keeps the original when none improves on it. Confirmation and new rows reuse the choice. The guide’s present tense made me expect automatic selection through the feature helper. **Stuck until lookup.**
- `docs/guide/number-splines.md:16` — “The Toolbox proposes a spline when the explanatory model improves on Validation.” The method explanation is readable after the straight-term clarification. The linked proposal helper expects the caller to supply the gain and interval, so a direct caller needs to know which step provides them. **Reread.**

I read no changed guide sentence that asserts a cause or certainty beyond what its worked values show.

## Three costliest stops

1. Separating the Training fit of each bin candidate from the later Validation choice of count.
2. Working out what the spline returns and which two models supply the Validation comparison.
3. Turning the holiday setting into the exact file path and filename I needed.
