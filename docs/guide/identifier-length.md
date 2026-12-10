# Identifier length

Level: Green Belt
Kind: Method
Runs as: `encodings.identifier_length_of`
Source checked: yes

## What it is

Length counts the characters in an identifier value. For example, `BB-305` has six
characters, including the dash. It is offered for identifiers only: a free-text Predictor gets
its characters, its words and whether it is empty or missing instead (see the bag of words
entry).

## When the Toolbox runs or proposes it

The planned category catalog proposes length as a Predictor in Explore's models step.
Accept the Proposal to include length in the plain fit, which uses the run's ordinary settings.
The guided search can also try a Proposal you have yet to answer. A rejected Proposal stays out
of both the plain fit and the guided search. The original identifier stays out of the model.

## What it assumes, and how the Toolbox checks

The calculation uses the value as stored and leaves missing values missing. It reads no Target
or other rows. Check that the identifier would be available at the time the model is meant to predict.

## Its effect size, and how to read it

Each number is a count of characters. An empty string has length zero.

## What it can't tell you

Equal lengths can describe very different values. Length alone cannot tell you what an
identifier means.

## Sources

- pandas' documentation, `Series.str.len`,
  pandas.pydata.org/pandas-docs/version/2.2/reference/api/pandas.Series.str.len.html, describes
  the character count for a string.
