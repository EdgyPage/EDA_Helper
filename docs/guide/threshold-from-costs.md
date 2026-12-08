# The decision threshold from costs

Level: Green Belt
Kind: Method
Runs as: `error_costs.decisions_from_costs`
Source checked: yes

## What it is

A cutoff for turning a model's chance of yes into a yes/no decision. At or above the cutoff,
the decision is yes. The Toolbox tries the cutoffs where the decisions change, between the
1st and 99th percentiles of the chances on Validation, the part of the Split used to compare
choices. At each cutoff it gives each row the cost for its actual class and its decision.
It chooses the cutoff with the lowest mean cost per row, taking the lower cutoff if several tie.

## When the Toolbox runs or proposes it

This method is for a yes/no Target with costs in `objective.costs`. Give costs by Target,
then by actual class, then by decided class. Put `units` beside the Target names. For a
Target called `late`, this example gives the cost of preparing for a late order that
arrives on time as $50. It reads the cost of missing a late order from `order_value`.

`"costs": {"late": {"no": {"no": 0, "yes": 50}, "yes": {"no": "order_value", "yes": 0}}, "units": "$"}`

A missing cell costs zero and produces a warning. Enter a gain as a negative cost.

## What it assumes, and how the Toolbox checks

The threshold needs the model to pass its calibration check on Validation. Calibration
checks whether the model's chances agree with the observed frequencies. If the check
fails or is unavailable, the Toolbox gives a warning and leaves the threshold unavailable.
See The calibration curve for what the calibration intercept of 0 and slope of 1 mean.
The costs need to reflect what each outcome means to the business.

## Its effect size, and how to read it

The Toolbox gives an interval for the threshold by choosing it again in each resample, using
the original Validation search range. Each draw keeps the rows of a Unit together, such as the
line items of one order. A Unit can be drawn more than once. The Toolbox gives a separate
interval for cost with the original threshold held fixed. The numbers in parentheses beside
the cost give the limits of that interval. On Confirmation, the part of the Split set aside
for a separate check, it applies the Validation threshold and compares its cost with the cost
at the most-likely-class cutoff of 0.5.

## What it can't tell you

The threshold and cost may change when the mix of rows or the costs change. The Validation
cost was used to choose the threshold, so the separate Confirmation check helps show how
well that choice carries to new rows.

## Sources

- scikit-learn's user guide, “Tuning the decision threshold for class prediction”,
  scikit-learn.org/stable/modules/classification_threshold.html, discusses choosing a cutoff
  for the decision metric and using separate data to tune the cutoff of a fitted classifier.
- Charles Elkan, CSE 250B lecture notes, October 2, 2006,
  cseweb.ucsd.edu/~elkan/250Bfall2006/oct2.html, describes computing profit after each
  possible cutoff on sorted Validation scores.
