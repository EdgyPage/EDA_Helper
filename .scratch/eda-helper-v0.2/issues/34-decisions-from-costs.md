# Decisions from costs

Type: grilling
Status: resolved
Release: 0.3
Blocked by: 20

## Question

How does a yes/no or class model become a decision? Settle the cost of each kind of error as the person states it in the Run file, the threshold chosen on Validation from those costs, the profit or cost curve, how a class Target generalizes it, and how the Report states the decision and its uncertainty.

## Answer

Resolved 2026-12-05 by grilling (round 5, `.scratch/eda-helper-v0.2/round-5.md`, Q19 to Q22): the user answered "all as you said", so every recommendation is the decision.

### Q19 - How costs are written

`objective.costs`, per Target, as a full matrix in business units, actual class by decided class,
with correct decisions 0 by default and a gain written as negative:
`{"late": {"yes": {"no": 400}, "no": {"yes": 50}}, "units": "$"}`.
- A cost per row, read from a column (such as each order's value), is allowed only when named:
  `"cost_column": "order_value"`.
- A missing cell is 0 and gets a warning. A wrong type stops the run.

### Q20 - Choosing the yes/no threshold, and its uncertainty

The threshold that minimizes the expected cost per row on Validation, searched over the
Validation chances' 1st to 99th percentiles. The uncertainty is shown two ways:
- **the threshold's interval:** the minimizing threshold in each of 2,000 Unit resamples;
- **the cost at the threshold:** with its interval.

It is checked once on the Confirmation part, beside the cost at the most likely class (62's
confusion matrix is redrawn at the chosen threshold). It runs only for models whose calibration
passes; a poorly calibrated model gets a warning, and its threshold is shown greyed.

### Q21 - A Target of several classes

No threshold search. Each row is decided by the class with the least expected cost, given the
model's calibrated chances (the cost-weighted rule). The Report shows the cost per row against
62's most-likely class, each with its interval, and the confusion matrix at that rule. Ordered
Targets use the same rule.

### Q22 - The Report's statement and the curve

A fixed graph, the cost curve: expected cost per row against the threshold, with the chosen
threshold and 0.5 marked, and the interval as a band. Its sentence: "At a threshold of 0.23,
chosen on Validation from your costs, the expected cost is $41 per order (36 to 47), against $58
when deciding by the most likely class; checked on Confirmation: $43 (38 to 49)." It is
exploratory, marked "Checked on Confirmation" as 62 labels scores. The threshold also goes on the
Model card, and the prediction table gains a `decision` column.
