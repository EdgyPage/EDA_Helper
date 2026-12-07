# Data quality rules and duplicate rows

Level: Green Belt
Kind: Method
Runs as: `data_quality.read_rule`, `data_quality.rule_failures`, `data_quality.duplicate_rows`,
`data_quality.repeated_keys`
Source checked: yes

## What it is

A data quality rule is a check you write about your data's values, such as "every stay ends on
or after the day it starts" or "a discount lies between 0 and 1", which the Toolbox checks on
every row. It answers: which rows break what I know must hold? Beside the rules, the same step
finds the exact duplicate rows, each a copy of an earlier row in every column, and the rows
that repeat a Unit key, such as a second row for one order where each order should have one.

## When the Toolbox runs or proposes it

prepare runs it at its data quality step, once each column's type is decided and before the
transforms and the Split. You write each rule in the Run file's `quality_rules`, with
`if_failing` saying what to do with a row that fails it:

- `"leave_out"` leaves each failing row out of the Clean dataset, and the Report counts them;
- `"refuse"` stops the run, naming the rule and its failing rows, so you can correct them with
  a Cleaning script or change the rule.

A rule compares a column with a number or with another column by `<`, `<=`, `>`, `>=`, `==` or
`!=`, such as `end_date >= start_date`; chains two comparisons, such as `0 <= discount <= 1`;
and joins comparisons with `and`, such as `items > 0 and 0 <= discount <= 1`. Nothing else is
read: a rule is never run as Python, so a sum, a function or a word such as `or` is refused,
naming the rule and what a rule may hold. A column is compared with a number only where it
holds numbers, and a date only with another date column.

Duplicate rows are a Proposal, `duplicate_rows`, with their count: accepted, each copy is left
out and the first row kept; rejected, every copy is kept. Where a column was accepted as the Unit
key, the rows that repeat it, not counting duplicate rows, are a Proposal of their own,
`repeated_unit_key:<column>`, which warns, so `run.accept_all()` leaves it for you: accepted,
only each Unit's first row is kept; rejected, every row is kept.

## What it assumes, and how the Toolbox checks

That each rule's columns are in the data, as their types were decided; a rule naming a column
the data lacks, or one that holds neither numbers nor dates, stops the run, naming the rule and
the column. A row
missing a value a comparison reads doesn't fail it: missing values are counted on each column's
card, not by the rules. Two rows are duplicates only when every column matches, a missing value
matching a missing one; rows that differ in any column, even by a space in a text value, are
not.

## Its effect size, and how to read it

It gives counts, not an effect size: each rule's failing rows, the duplicate rows, the rows
repeating each Unit key, and the rows left out of the Clean dataset, such as "travel_minutes > 0:
12 failing rows, left out; 3 duplicate rows found; 50,170 of 50,185 rows kept". The Report's
Data quality section shows each, and the Rows dropped table of its "What the run read, dropped
and decided" section counts the rows left out.

## What it can't tell you

Why a row fails a rule, or whether the rule itself is right: a failing row may be an error in
the data or a case the rule didn't foresee. Leaving rows out changes what the later analysis
reads, so a rule that fails on many rows is worth a look before its rows are left out. A
repeated Unit key may be two lines of one order, kept on purpose, rather than a mistake.

## Sources

- pandas' documentation, "pandas.DataFrame.duplicated",
  pandas.pydata.org/docs/reference/api/pandas.DataFrame.duplicated.html: a row is marked as a
  duplicate where every column matches an earlier row, its first row not marked: the
  definition the Toolbox follows, though it reads one column at a time, as the next source
  says, rather than calling this.
- pandas' documentation, "pandas.factorize",
  pandas.pydata.org/docs/reference/api/pandas.factorize.html: each value as an integer code, a
  missing value as -1, which the Toolbox keeps apart from every value as it folds the codes,
  column by column, into one code per row.
