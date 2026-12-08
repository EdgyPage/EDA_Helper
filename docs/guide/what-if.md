# What if every Unit had the same setting?

Level: Green Belt
Kind: Method
Runs as: `bayesian_network.what_if_of`
Source checked: yes

## What it is

An estimate of the Target under one setting applied to every Unit, such as every order.
For example, if the drawn graph is right and complete, what would the mean delivery
time be if staffing were set to 12? The answer comes from the fitted Bayesian network
for that graph.

## When the Toolbox runs or proposes it

In Effects, enter `"what_if": [{"node": "staffing", "value": 12}]` in the Run file's
`effects` section. Name the Node that measures the setting you want to change. Each
question is a separate scenario using one setting for all Units.

## What it assumes, and how the Toolbox checks

The estimate assumes the drawn arrows describe how values depend on one another and
that the fitted regressions describe those relationships. The model sets the named
Node to your value. It then draws values for the other Nodes in graph order, using
the simulated parent values in each regression.

The Toolbox checks that the value fits within the values seen on Training. A value
outside that range or a category unseen on Training leaves the answer greyed, with
the reason beside it.

## Its effect size, and how to read it

The Target's mean or rate comes from simulated outcomes. The number of simulated
Units equals the number of eligible Training Units, capped at 10,000. For a category
Target the Report gives a rate for each class. The
interval comes from resampling whole simulated Units. It describes uncertainty
with the same fitted equations and drawn graph.

## What it can't tell you

The answer is for the Units as a group. A different graph or different fitted
equations can give a different answer even with the same setting.

## Sources

- Judea Pearl, “An Introduction to Causal Inference”, 2010, section 3.2.3,
  Corollary 1, pmc.ncbi.nlm.nih.gov/articles/PMC2836213/. The intervention
  replaces the equation for the named setting while the other equations still apply.
