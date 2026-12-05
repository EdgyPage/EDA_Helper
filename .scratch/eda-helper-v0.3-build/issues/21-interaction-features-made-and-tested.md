# Interaction features made and tested

Type: task
Status: open
Blocked by: 03, 13, G19

## What to build

D26 Q5 and Q6's methods: each candidate pair made into a feature by its columns' types and
tested once on Validation, with one way to make a combination.

- **Which feature each pair becomes** (Q5):
  - number by number: the product, each column first less its Training median; also the ratio,
    only when both are above 0 on every Training row;
  - number by category (or yes/no): the number's slope in each level (the number times each
    level's 0/1 column, the 9 most common levels and one for the rest), and the row's deviation
    from its level's Training mean (09's group aggregate);
  - category by category: the combined category ("north | weekend"), its 15 most common
    combinations and one for the rest, target-encoded past 50 levels (08);
  - a rule: its 0/1 column. Dates enter only through 07's columns.
- **The test** (Q6): each made feature joins the explanatory model beside its two main effects,
  fitted on Training; its gain is the change in the Validation score, with a Unit-resampled
  interval on the same resamples as the plain fit (a paired interval); the candidates are one
  Benjamini-Hochberg family; a feature is kept when its gain's interval leaves out 0 after the
  adjustment; each test is a Test ledger row.
- **One way to make a combination** (Q6, G19): `suite_transforms` makes the operations "slope
  by level", "deviation from group" and "combined" beside v1's, fitted on Training rows after
  the Split, so a rerun makes a kept feature the same way.

## Files

- `eda_helper/interactions.py`, `eda_helper/suite_transforms.py`
- `tests/toolbox/test_interactions.py`, `tests/toolbox/test_suite_transforms.py`
- `docs/guide/interaction-features.md` (new), `docs/guide/combination-predictors.md` (the new
  operations)

## Implements

D26 Q5, Q6; G19.

## Done when

- A planted slope that differs by level is kept; a planted null pair is not, after the
  adjustment.
- The ratio is never made for a column with a Training value at or below 0.
- The paired interval uses the plain fit's resamples (a test counts the resampling calls).
- Scaling along candidates and along rows; memory flat as candidates double.
- The guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments
