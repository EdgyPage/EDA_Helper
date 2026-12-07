# Quantile bins

Level: Green Belt
Kind: Method
Runs as: `features.proposed_number_features`, `features.fit_features`, `features.apply_feature`
Source checked: yes

## What it is

A way to turn a number into an ordered range. The boundaries are percentiles, so dividing
the Training values into four bins uses the 25th, 50th and 75th percentiles as cut points.

## When the Toolbox runs or proposes it

Linear models can consider a binned Predictor. Pass an explicit `quantile_bins` count
to `fit_features` for each candidate. For example, fit four and eight bins in separate calls.

To choose a count, compare the viable candidates with the original number on the same
Validation rows. Use the fewest bins among candidates whose scores are tied with the best
under the Validation comparison. Keep the original number if no candidate improves on it.

## What it assumes, and how the Toolbox checks

Each candidate uses Training values to find its bin edges. The fit skips a candidate if
edges repeat or a bin has too few distinct Training Units. For example, several rows of one
order count as one Unit within a bin. Use the saved edges on Validation to compare candidates.
Apply the chosen fit to Confirmation and new rows using those same edges.

## Its effect size, and how to read it

For Training values 0 through 100, four bins have cut points 25, 50 and 75. The bins are
numbered 0 to 3. A value exactly on a cut point goes in the higher bin, so 50 goes in
bin 2. A new value below or above the Training range goes in the first or last bin,
respectively. A missing number stays missing.

## What it can't tell you

A bin hides differences between values in the same range. Its cut points give a useful
partition only if the model's scores and your intended use support one.

## Sources

- NumPy documentation, `numpy.quantile`,
  numpy.org/doc/stable/reference/generated/numpy.quantile.html. How percentiles are estimated
  from ordered values. Training Unit checks and the Validation comparison are Toolbox choices.
