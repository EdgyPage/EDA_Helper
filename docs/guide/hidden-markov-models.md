# Hidden Markov models

Level: Black Belt
Kind: Method
Runs as: `suite_models: hidden_markov_models`
Source checked: yes

## What it is

A hidden Markov model uses the order of observations to estimate states you cannot
observe directly. For example, the order of delays might help distinguish ordinary
operation from a backlog.

## When the Toolbox runs or proposes it

The Toolbox leaves these models out because fitting hidden states requires other
statistical software. If `suite.add` or `suite.only` names `hidden_markov_models`, the
run warns and continues. The periods Workflow finds changes in observed data over time.

## What it assumes, and how the Toolbox checks

In a standard model, the current state is enough to describe the chances of the next
state. The Toolbox performs no fit or checks for this row.

## Its effect size, and how to read it

The Toolbox gives this row no scores or intervals. A fitted hidden Markov model can give
the estimated chances of moving from one state to another.

## What it can't tell you

The observations alone do not establish which business process each estimated state
represents.

## Going further

Each hidden state has a distribution for its observations, such as a distribution for
the measured delay. Related states can produce overlapping values, so the order of
observations helps estimate the sequence of states.

## Sources

- Wikipedia, "Hidden Markov model", en.wikipedia.org/wiki/Hidden_Markov_model: hidden
  states, their observations and state transitions.
