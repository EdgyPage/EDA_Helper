# The performance work list

Type: grilling
Status: resolved
Release: 0.2
Blocked by: 02, 08

## Question

Which hot spots does 0.2 fix, in what order, and which paths get a scaling test? From 08's profile and 02's row loops, settle each fix's approach (vectorize, a numpy array for a list, a chunked or sampled pass), the scaling tests' paths and the 2.5× limit's exact form, and where the tests run (CI time).

## Answer

Resolved 2026-12-05 by grilling (round 7, `.scratch/eda-helper-v0.2/round-7.md`, Q1 to Q8): the user answered "all as you said", so every recommendation is the decision.

### Q1 - The time target

A budget per Workflow, measured with 08's method at 1,000,000 rows by 40 columns: explore under
30 minutes at the default 2,000 resamples on this machine, and every other Workflow under 10. It
gives the work a finish line, and the Run plan's estimate (07) can say it.

### Q2 - Quantile regression

Fit each quantile model once and reuse its coefficients in the Segment and Confirmation steps,
which only predict from it. The refits redo the same fit on the same rows, so reusing it changes
no result and saves about two-thirds of the 3,000 s. A smaller sample for quantile fits (50,000
rows rather than 200,000) only if this leaves explore over Q1's budget, and then the Model card
says the sample.

### Q3 - Games-Howell's critical values

Each pair's p-value comes from `studentized_range.sf` evaluated once for all pairs as an array,
its degrees of freedom rounded to a whole number and computed once per distinct value; past 1,000
degrees of freedom the infinite-df value is used (the difference is under 0.1%). Every p-value
matches today's to the third decimal, held by a test against today's code.

### Q4 - The odds ratio's interval

Exact only when the table is small (any cell under 10), else Woolf's log interval. With every
cell at 10 or more the two intervals agree closely, and exact is what small tables need. The
Report says which interval each claim uses, and the guide entry says why.

### Q5 - prepare's row loops

Profile each distinct value once, not each row: the string checks run on a column's levels and
the results are mapped back by the codes. A column of a million rows and 3,000 levels does 3,000
checks. Where a column has nearly as many levels as rows (an id), the checks run on a 200,000-row
sample, as types are proposed from one already, and the Types form says so.

### Q6 - The 91 MB Checkpoint

A Checkpoint keeps its arrays in a NumPy `.npz` file beside its JSON, which keeps only the small
fields. The fingerprint covers both. Loading reads the arrays only when asked.

### Q7 - The scaling tests

Each fixed hot path gets a scaling test of two parts: doubling the rows (250,000 to 500,000)
takes at most 2.5 times as long, and doubling the count it loops over (Predictors, levels or
models) takes at most 2.5 times as long (this settles the question v1 build ticket 64 left in
the Comments). Times carry `SHARED_RUNNER_ROOM` on CI, as today's scaling tests do. A path fixed
without one is a review finding.

### Q8 - Where the tests run, and CI's time

On all four CI jobs, since library versions change speed, with a budget of 30 minutes a job
(today 22 to 38). The memory test's three runs after prepare now run at once, each in its own
copy of the Study; if a job still passes 30 minutes, the scaling tests move to one job.

## Comments

- 2026-12-05, from v1 build ticket 64 (explore's memory at forty columns): the memory test grew
  only the rows, at 14 columns, so a cost that multiplied by the number of Predictors stayed
  hidden until 08's profile at 40. `docs/agents/standards.md` now has "Memory at size": a loop
  over a count (Predictors, Targets, models, Segments, Periods) gets a test that its peak stays
  nearly flat as the count grows. Settle here whether each scaling test times the hot path
  along that count too, not only along the rows.
