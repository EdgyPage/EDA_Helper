# Types inferred from strings

Type: task
Status: open
Blocked by: 01

## What to build

`eda_helper/column_types.py`: the Toolbox's own string pass that proposes each column's type,
taking chunks of strings (as ticket 02 yields them, but tested on chunks it makes itself) and
holding only counts, a capped set of distinct values and examples, never the column.

- Nine types: numeric (float64), integer, boolean, date, timestamp, categorical, ordinal,
  identifier, free text; a constant column flagged whatever its type.
- Currency and percentages: stripping `$`, `,` and `%` proposed when every value fits.
- A value such as `N/A` or `-` that alone keeps a column from parsing is proposed as that
  column's missing marker.
- A type proposed when at least 99% of non-missing values parse; every failure listed with its
  count and up to 10 examples. Nothing dropped silently.
- Dates: each format found with its count; a day-or-month ambiguity always left to the user's
  Decision; timestamps kept as written unless time zones are mixed, which is asked.
- Ordinals: order proposed from the values where they show it (a numeric prefix,
  Low/Medium/High, S/M/L, Likert words), otherwise left for the user to write; never
  alphabetical.
- High-cardinality categoricals (over 50 levels): proposed as Grouping column candidates, and
  top levels plus "other" proposed for models.
- Identifiers (nearly unique per row, or named `...id`): kept out of the Predictors and
  offered as a Unit key.

Each proposal is a `records.Proposal` with a stable id (`type:<column>`, `missing:<column>`)
and an evidence summary, and the profile it read (counts, failures, formats, distinct counts,
top levels) is returned as data for prepare's column cards and the Types form.

## Files

- `eda_helper/column_types.py`
- `tests/toolbox/test_column_types.py`

## Implements

v1-15 Q53-Q56 (all of it); v1-07 (types inferred in the Toolbox's own string pass, since
pandas' per-chunk inference mixes types and changes across versions); v1-28 Q112 (the profile
feeds the Types form); v1-31 Q129 (identifier detection reused by the Run plan's checks).

## Done when

- Tests on synthetic string chunks hold every rule above, one test per rule, including a
  column whose type changes across chunks, a 98.9% column that gets no proposal, a
  day-or-month-ambiguous date column, and a mixed time-zone timestamp column.
- Memory: a test holds that the profile's size doesn't grow with the row count past the caps.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. Proposal evidence wording
  is what a user sees: the beginner reader reads it.
