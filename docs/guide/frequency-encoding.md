# Frequency encoding

Level: Green Belt
Kind: Method
Runs as: `encodings.frequency_encoding_of`
Source checked: yes

## What it is

Frequency encoding gives a row the number of Training rows with the same category value.
If 42 Training orders came from the North site, every North row gets 42.

## When the Toolbox runs or proposes it

The planned category catalog uses frequency encoding by default for category Predictors in
Explore's models step. The encoder counts after the Split. Each part uses the counts from
Training, including the count for missing values.

## What it assumes, and how the Toolbox checks

The count reflects how often the level appears in Training. A level absent from Training gets
zero. Validation and Confirmation rows contribute nothing to the counts.

## Its effect size, and how to read it

The encoded value is a count of rows. A count of 42 means 42 Training rows have that level.

## What it can't tell you

Different levels with the same count get the same number. The count alone says nothing about
their Targets.

## Sources

- Pargent and colleagues (2022), section 2.2, arxiv.org/html/2104.00629, describes using
  Training frequencies to encode categories.
- scikit-learn's documentation, “Common pitfalls and recommended practices”,
  scikit-learn.org/1.5/common_pitfalls.html, explains why transforms are fitted on Training only.
