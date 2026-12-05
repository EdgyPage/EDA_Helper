# Using a run's models afterwards

Type: grilling
Status: open
Release: 0.2
Blocked by: 06, 10

## Question

How exactly does a person use a run's models after it? The shape is settled in [The 0.2
themes](01-the-0.2-themes.md) (Q23, Q24): a Model card per fitted model, an exact refit, a
pickle saved by the run with a hash check, and predictions on new Raw data that replay the
Cleaning script, types, transforms and pooled levels. Settle: the Model card's form (a table, a
written formula, and a machine-readable copy for the closed-form models); which call refits and
which loads the pickle, and against which public names (with ticket 18); where the pickle lives
in the Study, its hash in the run's record, and the refusal when it won't load; how new rows are
read (the same chunked reading as Raw data) and what the prediction table holds; and how a
narrowed run's models (ticket 10) and a model's settings (ticket 11) show on its card.
