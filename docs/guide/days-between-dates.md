# Days between two dates

Level: Green Belt
Kind: Method
Runs as: `features.apply_feature`
Source checked: yes

## What it is

The signed number of calendar days from the first named date to the second. When a source
column holds times, the Toolbox uses its calendar date for the subtraction.

## When the Toolbox runs or proposes it

Analysis makes this Predictor for each pair listed in the Run file's
`columns.features.date_pairs`, such as `[["ordered", "shipped"]]`. Put the starting date
first.

## What it assumes, and how the Toolbox checks

Both named columns must be dates or timestamps. If either date is missing in a row, its
difference is missing too. Use this Predictor only when both dates will be known at prediction
time. A shipping date recorded after an order cannot help predict the order's outcome at
order time without leaking information.

## Its effect size, and how to read it

The difference is measured in calendar days. From February 28 to March 1 in 2024 the value is
2, because February 29 lies between them. From March 3 back to March 2 the value is -1.

## What it can't tell you

A change of one calendar date can represent a few minutes around midnight. Use a measure
of elapsed time when the hours or minutes matter. The Predictor counts all calendar days,
including weekends and holidays.

## Sources

- Python documentation, `datetime.date` supported operations,
  docs.python.org/3/library/datetime.html#datetime.date. Subtracting one date from another gives a
  signed duration in whole days.
