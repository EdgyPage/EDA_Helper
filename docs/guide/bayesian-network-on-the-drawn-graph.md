# Bayesian network on the drawn graph

Level: Black Belt
Kind: Method
Runs as: `suite_models: bayesian_network`
Source checked: yes

## What it is

A regression for each measured column in a drawn Causal graph. A column reads the columns
of its parent Nodes, the Nodes with arrows pointing into its own Node. For example, if
Traffic points to Trip time and Trip time points to Trip cost, the model for Trip cost
uses Trip time.

## When the Toolbox runs or proposes it

In the Run file's `suite` section, use `"add": ["bayesian_network"]` to add this model
to Explore's usual fits. Use `"only": ["bayesian_network"]` to narrow the model choices.

Explore checks the Study's saved Causal graphs from newest to oldest. It uses the first
graph whose measured columns are all in the Clean dataset for the Target. If no graph
meets that check, or the selected graph has no Node that measures the Target, the run
continues and the Report explains the skip.

A number uses ordinary least squares (OLS), a count uses Poisson regression and yes/no
uses Logit. An unordered or ordered category uses multinomial or ordered Logit on the
stated sample, normally at most 200,000 Training rows. A Node with no measured parents
uses a regression with no Predictors.

To open the saved fit for Trip cost, call `run.model("trip_cost", "bayesian_network")`.
The fit is labelled `full` because it uses all columns of the Target Node's parents.

## What it assumes, and how the Toolbox checks

The drawn arrows choose the Predictors for each regression. For its assumptions, see
the matching guide entry, **OLS with HC3 standard errors**, **Poisson regression**,
**Logit**, **The multinomial Logit** or **The ordered Logit**. Read the fit warnings and
compare the Target's Validation scores with the other models on the same rows.

## Its effect size, and how to read it

Read the Target's coefficients in the units and on the scale of its own regression.
For example, for an OLS fit of Trip cost, a coefficient of 2 dollars per minute says
the model predicts a 2 dollar higher cost for each extra minute of Trip time, given
the other parents.

## What it can't tell you

The Target's prediction comes from its own regression on its measured parents. It
does not use a child Node's values to infer the Target. The fit alone cannot establish
what would happen to the Target if you changed a parent.

## Going further

The stated work adds up the regressions' costs using each one's Training rows and
expanded design. The fit prepares the rows for one regression at a time.

## Sources

- Wikipedia, "Bayesian network", en.wikipedia.org/wiki/Bayesian_network: Nodes with
  directed edges and conditional distributions given their parents.
