# Comparison with the best level

Level: Black Belt
Kind: Method
Runs as: `best_level.comparison_with_best`
Source checked: no

## What it is

When a category column has several levels, such as sites, shifts or suppliers, the Toolbox
compares each level with the best one rather than with an arbitrary first level. The best
level is the one whose result is best in the Target's `better` direction: "higher" for a
yield, "lower" for a late rate. Each level's row then answers one question: could this level
be the best, or is it clearly worse?

Beside the result, the Toolbox reads each level's spread, because a level can give the best
result and still vary widely. The level with the smallest spread is the most consistent level.
Where the best level and the most consistent level are clearly different levels, the Report
points to the pair as worth investigating.

## When the Toolbox runs or proposes it

It runs wherever a category's levels are compared:

- in an effects run, for a category exposure;
- in an experiment run, for each Factor's levels;
- in an explore run, across a Target's Segments.

It reads a number Target (each level's mean) and a yes/no Target (each level's rate). Spread
for a yes/no Target is read only when the Run file names a period column in `spread_by`.

## What it assumes, and how the Toolbox checks

- **A direction for "better".** The comparison needs to know which way is good, from `better`
  in the Objective. With no `better`, the Toolbox warns and goes on: each level is compared
  with the level that has the most rows, and no level is called best.
- **Rows are independent, and the levels share one spread.** The intervals pool the levels'
  spread into one, as a one-way ANOVA does. Where the levels' spreads differ a lot, the
  pooled spread is wider than a steady level's own and narrower than an erratic level's, so
  the intervals come out too wide for the steadier levels and too narrow for the erratic
  ones. The spread readings beside them show where that is the case.
- **At most 8 levels.** The Graph menu draws at most 8 levels, so the 7 levels with the most
  rows are kept and the rest are gathered into "Other", with a warning that names each level
  gathered. The Run file can list the levels to keep. The best and most consistent levels are
  picked among the levels named, never "Other": it mixes levels, so a name there would be
  meaningless, and the warning says so. Where every level ties for best, none is named best.
- **Spread across periods.** For a yes/no Target, the rows' spread is set by the rate itself
  (a yes/no column's standard deviation is the square root of p(1 - p)), so it says nothing
  about consistency. Name any column that groups rows into periods, such as
  a batch, a shift or a date part, in `spread_by`, and the spread is each level's rate across
  those periods. Without one, the Report says spread can't be read and how to name a column.
  A number Target can name one too, which reads spread across periods in place of across rows.

## Its effect size, and how to read it

Each level's difference is its result less the best level's, in the Target's own units, with
an interval at the run's confidence level. For example: "Orders from site B ran 3.3 points
later than orders from site D, the best site (1.5 to 5.1)." A level whose interval reaches 0
is **tied for best**: the data can't tell it apart from the best.

Alongside, one overall test answers "do the levels differ at all?" (one-way ANOVA for a
number Target, the chi-square test for a yes/no Target), and the Report says how many
comparisons it made.

Each level's spread is its standard deviation, with an interval. The adjusted spread is the
spread left after the run's adjustment: the columns the drawn graph says to adjust for in
effects, the Factors and blocks in experiment, and the Target's explanatory model in explore.
A level whose spread interval overlaps the most consistent level's is **tied for most
consistent**.

Each level then gets one of four readings, as Cpk sets shift against Cp's spread:

- **Benchmark**: tied for best and tied for most consistent. It may be the process to copy.
- **Erratic best**: tied for best but not consistent. What its good days have may be worth
  finding.
- **Steady but off target**: consistent but not best. A centering fix may help.
- **Improvement candidate**: neither.

"Off target" here means off the best level's result, not the Target column. "Other" gets a
reading too, but it mixes several levels, so its reading names no one process.

A **mismatch** is flagged only when the best level and the most consistent level are clearly
different: the most consistent level isn't tied for best, and the best level isn't tied for
most consistent. With few rows or periods, the ties are wide, so noise is seldom flagged.

## What it can't tell you

Outside an effects run or a randomized experiment, a level's difference is an association: the
levels may differ in other ways that move the Target too. A level tied for best is not shown
to be as good as the best, only not shown to be worse; more rows may separate them. The
readings describe these rows and periods, not next month's.

## Going further

Picking the best level from the data and then comparing the rest with it is itself a choice
made on the data, which flatters the winner. Hsu's multiple comparisons with the best (MCB)
covers that luck. Each level's interval is its difference from the best level, widened by the
one-sided Dunnett critical value with the best level as the control. That value grows with
the number of levels compared, so the intervals widen as more levels are compared. A level is
tied for best when its result lies within the critical value times its difference's standard
error of the best. The intervals are the difference plus or minus that amount, not Hsu's
constrained intervals, but they mark the same levels as tied: Hsu's rule for which levels
could be the best.

The spread interval is the usual chi-square interval for a standard deviation, on one fewer
degree of freedom than the level's rows, or than its periods when `spread_by` is named.

## Sources

- Hsu, J. C. (1996). *Multiple Comparisons: Theory and Methods*. Chapman and Hall. Supports
  multiple comparisons with the best and its intervals.
- Dunnett, C. W. (1955). A multiple comparison procedure for comparing several treatments
  with a control. *Journal of the American Statistical Association* 50, 1096-1121. Supports
  the one-sided critical value against a control.
- Montgomery, D. C. (2019). *Introduction to Statistical Quality Control*, 8th edition. Wiley.
  Supports the chi-square interval for a standard deviation and reading shift against spread.
