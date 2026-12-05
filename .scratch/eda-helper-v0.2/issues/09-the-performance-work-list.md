# The performance work list

Type: grilling
Status: open
Release: 0.2
Blocked by: 02, 08

## Question

Which hot spots does 0.2 fix, in what order, and which paths get a scaling test? From 08's profile and 02's row loops, settle each fix's approach (vectorize, a numpy array for a list, a chunked or sampled pass), the scaling tests' paths and the 2.5× limit's exact form, and where the tests run (CI time).

## Comments

- 2026-12-05, from v1 build ticket 64 (explore's memory at forty columns): the memory test grew
  only the rows, at 14 columns, so a cost that multiplied by the number of Predictors stayed
  hidden until 08's profile at 40. `docs/agents/standards.md` now has "Memory at size": a loop
  over a count (Predictors, Targets, models, Segments, Periods) gets a test that its peak stays
  nearly flat as the count grows. Settle here whether each scaling test times the hot path
  along that count too, not only along the rows.
