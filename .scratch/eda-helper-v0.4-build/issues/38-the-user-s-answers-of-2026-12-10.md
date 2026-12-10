# The user's answers of 2026-12-10

Type: task
Status: open
Blocked by: none

## What to build

On 2026-12-10 the user answered eight questions that 0.4's 13, 14 and 36 and the CI fixes
of that day left open, taking every recommendation. One of them, the fill indicator, is built
on its own first, because CI's memory job fails until it lands; the rest are this ticket's.

- **A fill indicator that never varies on Training** (done apart, first): an accepted fill's
  `<column>_was_missing` indicator is left out when Training has no missing value in that
  column (or no filled one), with a warning in the Report, the way ticket 14 leaves out a
  text part that never varies. The memory job's wide Study failed on this: ols and logit
  refused on the constant column and the search warned on every option it tried for them.
- **Segment figures at the run's level** (13): each Segment's detectable difference is read at
  the run's level, not a fixed 95%, and a Segment whose detectable difference is larger than
  the Objective's `smallest_difference` is marked. `segments.READINGS`' `columns_of` takes the
  level and `smallest_difference`. The "few rows" rule stays as built.
- **Free-text examples on the Types form** (14): for a free-text column the Types form shows
  each example's length in characters and words and its first 40 characters, not the raw
  value.
- **The Run plan reads `suite.interaction_models`** (36): its time and memory estimate counts
  interaction fits for the best N models only.
- **Segments and Confirmation replay only the kept interaction models** (36): the replay fits
  interactions only for the models the models step fitted with them.
- **Thin slope contrasts** (CI fix of 1eee78f): the interaction screen skips a Validation
  slope contrast where a level has fewer than 2 clusters with more than one Predictor value,
  and its table says why.

- **The beginner reader's stops on the fill indicator**
  (`reports/38-fill-indicator-beginner-reader.md`): the Report warning names "the Training rows
  the models read", as `CHANGES.md` does; the "could not estimate" warning stops calling a fill
  indicator a generated term and names the sample where it was read on one; the guide says
  what a coefficient with blank errors means, and `filling-missing-values.md` lines 44-46 and
  67-68 agree with the new rule.

Kept as they are, by the user's answer: the "few rows" rule and its name; Games-Howell's
p-values from SciPy's `studentized_range.sf`.

## Acceptance criteria

- [ ] Each change above has a test that fails before it.
- [ ] The guide entries, `CHANGES.md` and the Copilot files say what changed where they name
      it.
- [ ] The tests near each change and `tests/repo` pass.

## Comments
- 2026-12-10: first bullet (a fill indicator that never varies on Training) done in b4800bd, merged as bb6686b.
