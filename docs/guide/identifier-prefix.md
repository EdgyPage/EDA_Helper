# Identifier prefix

Level: Green Belt
Kind: Method
Runs as: `encodings.identifier_prefix_of`
Source checked: yes

## What it is

A prefix takes the first few characters of an identifier value. A two-character prefix for
`BB-305` is `BB`. A prefix can keep a shared code, such as a site abbreviation, when the rest
of each identifier varies by row. It is offered for identifiers only: a free-text Predictor
gets its characters, its words and whether it is empty or missing instead (see the bag of
words entry).

## When the Toolbox runs or proposes it

The planned category catalog proposes a prefix as a Predictor in Explore's models step. The
Proposal names how many characters to take. Accept it to include the prefix in the plain fit,
which uses the run's ordinary settings. The guided search can also try a Proposal you have yet
to answer. A rejected Proposal stays out of both the plain fit and the guided search. The
original identifier stays out of the model.

## What it assumes, and how the Toolbox checks

The calculation uses the characters as stored. It keeps a shorter value whole and leaves missing
values missing. It reads no Target or other rows. Check that the prefix is known when the model
is meant to predict.

## Its effect size, and how to read it

The result is a pandas Series of strings. Identifiers with the same prefix get the same
string, which can be used as a category value.

## What it can't tell you

A shared prefix can group rows without explaining what they have in common. Its usefulness
depends on how the identifiers were assigned.

## Sources

- pandas' documentation, `Series.str.slice`,
  pandas.pydata.org/pandas-docs/version/2.2/reference/api/pandas.Series.str.slice.html, describes
  taking a substring from each string.
