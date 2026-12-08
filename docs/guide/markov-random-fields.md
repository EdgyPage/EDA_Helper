# Markov random fields on mixed data

Level: Black Belt
Kind: Method
Runs as: `suite_models: markov_random_fields`
Source checked: yes

## What it is

A Markov random field describes joint patterns using links with no arrows. A link
allows two variables to be related even when the other variables are held fixed.
Mixed data can include a number such as trip cost and a category such as route type.

## When the Toolbox runs or proposes it

The Toolbox leaves general Markov random fields for mixed data out. Fitting them
needs specialized inference that the Toolbox's libraries do not provide. If
`suite.add` or `suite.only` names `markov_random_fields`, the run warns and continues.
For prediction, consider a Bayesian network when you can draw directional relationships
between the quantities.

## What it assumes, and how the Toolbox checks

The model uses the graph to say which variables can still be related after other
variables are held fixed. The Toolbox performs no fit or checks for this row.

## Its effect size, and how to read it

The Toolbox gives this row no scores or intervals.

## What it can't tell you

A link with no arrow cannot tell you which variable would change if you acted on the
other.

## Going further

A Gaussian graphical model is the particular case for variables with a joint normal
distribution. The Toolbox's Gaussian graphical model uses the number columns after
turning their ranks into normal scores.

## Sources

- Wikipedia, "Markov random field", en.wikipedia.org/wiki/Markov_random_field: undirected
  links, conditional independence and the Gaussian case.
