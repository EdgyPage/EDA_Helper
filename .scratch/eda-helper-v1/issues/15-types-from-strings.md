# Types inferred from strings

Type: grilling
Status: open
Blocked by: -

## Question

HITL. Every Raw data value is a string. Which column types does the Toolbox know (numeric, integer, ordinal, categorical, boolean, date, timestamp, identifier, free text)? How does it propose each from the strings, and how does the user decide? How is an ordinal's order known (proposed from the values, or written by the user)? What does it do with values that fail to parse, mixed formats, high-cardinality categoricals, identifiers, and constant columns? What does the Report show for each?

## Comments

2026-12-03, the user (round of Q32–Q42): (Q35) missing values usually arrive as NULL or empty quotes. The first preprocessing step is unpredictable, so design for one-off cleaning scripts: small per-Study Python files, written from a template, that run on Raw data before type inference, each recorded in the Lineage.
