# The decision cost curve

Level: Green Belt
Kind: Method
Runs as: `error_costs.decisions_from_costs`, `charts_models.cost_curve_chart`
Source checked: yes

## What it is

A graph of the mean cost per row on Validation for a range of yes/no decision thresholds.
Read the cutoff on the model's chance of yes along the bottom and the cost along the side.
Lower means cheaper. The graph marks the threshold chosen from costs and the usual cutoff
of 0.5.

## When the Toolbox runs or proposes it

The method that chooses a threshold from costs supplies the curve after the model passes
the Validation calibration check. It plots the cutoffs at the 1st through 99th percentiles
of the Validation chances and adds the two marked cutoffs.

## What it assumes, and how the Toolbox checks

Each point applies its cutoff to the same Validation rows and costs. The band shows the
cost interval at each displayed threshold. It draws whole Units with replacement, using
the same draws across the curve.

## Its effect size, and how to read it

Compare the costs at the two marks to see the estimated difference in cost per row on
Validation. Points at the same height show similar costs at those cutoffs.

## What it can't tell you

The band gives a separate interval for each displayed threshold. Read each as uncertainty
in the cost at that cutoff. Use the separate Confirmation result to assess how the chosen
rule fares on other rows.

## Sources

- scikit-learn's user guide, “Tuning the decision threshold for class prediction”,
  scikit-learn.org/stable/modules/classification_threshold.html, explains how a cutoff
  affects the estimated cost of a decision rule.
