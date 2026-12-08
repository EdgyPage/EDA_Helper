# Energy-based models

Level: Black Belt
Kind: Method
Runs as: `suite_models: energy_based_models`
Source checked: yes

## What it is

An energy-based model gives each possible combination of values a score called its
energy. Lower energy indicates a combination that fits the model better.

## When the Toolbox runs or proposes it

The Toolbox leaves these models out. If `suite.add` or `suite.only` names
`energy_based_models`, the run warns and continues. Training needs sampling and
settings tuned by hand. The Toolbox cannot give comparable likelihood scores or
intervals for these fits.

## What it assumes, and how the Toolbox checks

The choice of energy function decides which patterns the model can learn. The Toolbox
performs no fit or checks for this row.

## Its effect size, and how to read it

The Toolbox gives this row no scores or intervals. The energy assigned to a combination
of values is on the chosen function's scale.

## What it can't tell you

A low energy by itself gives no probability that a combination of values occurs.

## Going further

A probabilistic version assigns each combination a weight `exp(-energy)`. It divides
each weight by the sum of the weights over all possible combinations to get a
probability. Computing that total can be impractical, so some fits approximate it by
sampling combinations from the model.

## Sources

- Wikipedia, "Energy-based model", en.wikipedia.org/wiki/Energy-based_model: energy
  functions, the normalizing total and sampling during training.
