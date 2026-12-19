# 02: A time-to-event Target whose event is a yes/no column stops Explore

Status: resolved
Type: task

## What prompted it

The full prototype build of 2026-12-19 gave Explore a time-to-event Target of the duration
form, `{"duration": "travel_minutes", "event": "late"}`, on the example Study's Clean orders.
Explore's first step, `clean_dataset_and_objective`, stopped with pandas' "Cannot setitem on
a Categorical with a new category (0)", from `survival.durations_of`.

A Clean dataset opens a boolean column as a category of True and False, missing values
included. `durations_of` filled a missing event with 0, which that category can't hold. Every
test of the duration form read a column of ones and zeros, so none caught it.

## The task

`survival.durations_of` reads a yes/no event column as a Clean dataset opens it: True where
the event was seen, False where not, and a missing event censored, as a missing value in a
column of ones and zeros already is. A test holds it. Nothing a person reads changes: the
change note's time-to-event line already says the Target runs, so `CHANGES.md` is untouched.

## Answer

Fixed test-first: `test_a_yes_no_event_as_a_clean_dataset_opens_it_counts_each_row_and_censors_a_gap`
in `tests/toolbox/test_survival.py`. `durations_of` marks each missing event censored, then
reads the rest as true or false, so no fill is needed and none is outside the category.

## Comments

### Code review (Standards and Spec, on Sonnet)

- Standards: no hard violations. The masked assignment paired `notna()` with `dropna()`;
  taken: the mask is now named once (`present`) and used on both sides, the column named
  `reported`.
- Spec: no blocking findings; every input the old fill read (ones and zeros with gaps, an
  integer column, an object column, pandas' nullable boolean) reads the same. One gap: the
  test builds the category by hand rather than opening a Clean dataset. Answered: the example
  Study's Clean orders open `late` as exactly that category (checked with
  `open_clean_dataset`), and the full prototype build's explore run reads it end to end.
