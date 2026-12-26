# 25: Every model and feature gets a Replay script

Type: task
Status: open
Blocked by: 17, 22, 24

## What to build

[D06](../decisions.md#d06---which-models), [D08](../decisions.md#d08---reproduction-has-no-failure-option).
[07](../research/07-can-every-model-replay.md) replayed all 25 models and 30 feature kinds; its scripts are the worked
examples, on its research branch.

- Each kind of model, feature, fill and join is one more function that a recipe can name ([D26](../decisions.md#d26---a-script-is-built-from-a-recipe-and-checked-here)).
- Every model on a shown Leaderboard or scored on Confirmation gets one, and any other by name.
- Models with the Toolbox's own fitting carry a short copy of that code. A test holds the copy to the original.
- Features, fills, interactions, class balance and columns joined from another Node are written only where the model
  reads them.
- Each one starts from the Clean dataset where a Raw data file is gone (D22), columns joined from another Node included.
- Cox has no Confirmation score: its script says so and checks Validation.
- Expect 400 to 600 lines a script.

## Files

24's modules and functions, tests.

## Done when

- A test replays every model and every feature kind on the example Study, without the Toolbox, and passes.
- A model or feature with no function fails the test, so none can be added without one.
- **Made to break it, since no run checks a script later:** the same on at least 40 synthetic Studies that vary the Target's
  type, missing values, odd column names and levels (quotes, accents, line breaks), dates, constant columns, few rows and
  settings drawn from the search. Every script matches, on Windows and Linux, at both library sets.

## Comments

- 2026-12-25, from 21. This ticket saves the rows that a time-to-event model or a Bayesian network read, which
  21's `rows.csv` doesn't mark: a time to event has no `models_read:` column, and a Bayesian network may read other rows.
- 2026-12-25, from 24. **A timestamp column that mixes times with and without a zone:** pandas gives a time without a zone
  the zone of the row before it, in prepare too. A Replay script reads each different text once, in another order, so
  its times can differ from prepare's. This ticket reads such a column as prepare does, with a test that mixes the two.
- 2026-12-25, from 24. **What gets no script yet,** by `replay_recipe.reason_without_script_of`:
  - Models: every kind but the shallow tree. Of shallow trees, one of a Target that isn't a number, one whose settings
    the search chose, one that reads interactions, and any where missing numbers were filled.
  - Data: Raw data that went through a Cleaning script, and a Clean dataset prepared before 0.6.
  - Columns: free text, and any column prepare changed or made in another way than reading it as its type (a transform,
    days since the first date, a group average, one joined from another Node), or whose levels explore cut to the
    largest. A date's day of the week is made.
  - Features: every kind but those in `_FEATURE_STEPS`: month, quarter, week of year, weekend, frequency encoding,
    ordered codes, threshold indicators and quantile bins; and any of these made from a filled column.

- 2026-12-25, maintainer. A script is two files, a short one to read and its functions beside it:
  [D30](../decisions.md#d30---a-replay-script-is-two-files).
