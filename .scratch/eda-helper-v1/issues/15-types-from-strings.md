# Types inferred from strings

Type: grilling
Status: resolved
Blocked by: -

## Question

HITL. Every Raw data value is a string. Which column types does the Toolbox know (numeric, integer, ordinal, categorical, boolean, date, timestamp, identifier, free text)? How does it propose each from the strings, and how does the user decide? How is an ordinal's order known (proposed from the values, or written by the user)? What does it do with values that fail to parse, mixed formats, high-cardinality categoricals, identifiers, and constant columns? What does the Report show for each?

## Comments

2026-12-03, the user (round of Q32–Q42): (Q35) missing values usually arrive as NULL or empty quotes. The first preprocessing step is unpredictable, so design for one-off cleaning scripts: small per-Study Python files, written from a template, that run on Raw data before type inference, each recorded in the Lineage.

2026-12-03, the user (Q53-Q56): accept all.

## Answer

Settled with the user, 2026-12-03 (Q53-Q56).

- **Types** (Q53): numeric (float64), integer, boolean, date, timestamp, categorical,
  ordinal, identifier, free text; a constant column is flagged whatever its type. Currency
  and percentages arrive as numeric: stripping `$`, `,` and `%` is proposed when every value
  fits. Anything stranger is a Cleaning script's job.
- **Missing markers and parsing** (Q54): `NULL`, empty and whitespace-only are always
  missing. A value such as `N/A` or `-` that alone keeps a column from parsing is proposed as
  that column's missing marker. A type is proposed when at least 99% of non-missing values
  parse; every failure is listed with its count and up to 10 examples. The Decision accepts
  (failures become missing, counted in the Lineage), picks another type, or leaves them to a
  Cleaning script. Nothing is dropped silently.
- **Ordinals** (Q55): order proposed from the values where they show it (a numeric prefix,
  Low/Medium/High, S/M/L, Likert words); otherwise the user writes it in the Run file; never
  alphabetical by default.
- **High-cardinality categoricals** (over 50 levels): proposed as cluster-column candidates
  (Q38), and for models grouped to top levels plus "other", as a Proposal.
- **Identifiers**: proposed when nearly unique per row or named `...id`; kept out of the
  Predictors and offered as a Unit key.
- **Dates**: each format found is shown with its count; a day-or-month ambiguity is always
  the user's Decision; timestamps stay as written unless time zones are mixed, which is
  asked.
- **prepare's Report** (Q56): one card per column, those needing a Decision first: proposed
  against decided type, parse failures with examples, missing by marker, distinct count,
  the whole distribution or top levels with "other", and its Lineage so far.
