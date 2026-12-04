# The control charts table

Type: task
Status: resolved
Blocked by: 01

## What to build

`eda_helper/suite_control_charts.py`, an ADR 0001 table, a row per chart: I-MR, X̄-R and X̄-S
over subgroups at the Period grain (X̄-R to subgroups of about 10, X̄-S above), p and np, c and
u, written in numpy from NIST's formulas, the chart constants computed in code with their
source cited. Limits come from the data in hand only. Western Electric rule 1 always; the other
run rules optional, by name in the Run file. A point beyond its limits is "unusual against this
process's own spread", never a defect; there are no spec limits.

## Files

- `eda_helper/suite_control_charts.py`
- `tests/toolbox/test_suite_control_charts.py`
- `docs/guide/` one entry per row, and for the run rules

## Implements

v1-06 (control charts must be written in numpy from NIST with a cited constants table; X̄-R
to ~10, X̄-S above); v1-17 Accept B (limits from the data in hand; rule 1 always, others
optional; constants computed in code) and Q86 (the charts, at the Period grain, for every
Target with a date and a Predictor when named; the wording); the v1 map's Out of scope (no spec
limits).

## Done when

- Tests hold each chart's limits against NIST's worked examples and the constants against the
  published table; rule 1 flags a planted point; no word "defect" or "out of spec" appears.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The guide entries are what a
  user sees: the beginner reader reads them.

## Answer

Done, 2026-12-03, with `tdd` (46 tests, red first, then green).

- **The table** (`eda_helper/suite_control_charts.py`): `CHARTS`, a row per chart (`i_mr`,
  `xbar_r`, `xbar_s`, `p`, `np`, `c`, `u`), each `ChartRow` with its name, function, Target
  types, Predictor types (`date`, `timestamp`), tier (`always`, per Q86) and guide entry; and
  `RUN_RULES`, the four Western Electric rules, rule 1 `always` and rules 2 to 4 `named`, read
  from the Run file's `suite.add` by name (`western_electric_2` and so on). Every chart function
  has one shape, `(values, subgroups, rules) -> ControlChart`: each row's value, each row's
  subgroup label (such as its week's first day; labels sort in time order, rows in any order)
  and the rule names beyond rule 1. A `ControlChart` holds one or two `ChartPanel`s (points,
  centre, lower and upper limits per subgroup, and the points each rule flags), the sizes, rows
  left out for missing values, and notes (fewer than 25 subgroups: provisional limits; a mean
  count under 5 for c and u). `charts_for(column_type, values, subgroups)` picks the charts:
  I-MR with one value per subgroup, X-bar and R up to 10 (`LARGEST_RANGE_SUBGROUP`), X-bar and
  S above; for an integer column with no negative value also c (one size) or u; for a boolean,
  np (one size) or p. `UNUSUAL` holds the decided wording.
- **Formulas:** NIST's, written in sigma so each subgroup takes its own limits when sizes vary
  (sigma = mean of R/d2(n) or s/c4(n), limits 3 sigma/sqrt(n); range and S panels at d2 sigma
  plus or minus 3 d3 sigma, c4 sigma plus or minus 3 sigma sqrt(1 - c4^2)); with one size they
  are NIST's A2, D3, D4 and s-bar/c4 forms exactly. Limits from the data in hand only; a lower
  limit below 0 is set at 0. No spec limits anywhere.
- **Constants computed in code:** `c4` in closed form (lgamma); `d2` and `d3` by numerical
  integration of the range of n normal values (`scipy.integrate.quad`, `dblquad`, at the
  floor), cached per size, about 0.3 s each on first use.
- **Shown by tests:** A2, D3, D4 within 0.0006 of NIST 6.3.2.1's table for n = 2 to 10;
  c4 against Wikipedia's table (to 1e-9: its printed c4(7) is 4e-10 off the exact
  (15/16) sqrt(pi/3)); d2(2) = 2/sqrt(pi). I-MR reproduces NIST 6.3.2.2's flow-rate example
  (50.81, 45.82 to 55.80, MR UCL 3.267 MR-bar); c reproduces NIST 6.3.3.1's wafers (16, 4 to 28;
  rule 1 flags wafer 24 only, wafer 3 sits on the limit); p and np follow NIST 6.3.3.2's formulas
  on its 30-wafer data (it prints no limits); u, X-bar and R, X-bar and S against the formulas
  with NIST's constants. Rule 1 flags a planted one-week shift; rules 2, 3 and 4 flag planted
  patterns, and only when named. Refusals: unknown rule, np/c with mixed sizes, I-MR with a
  subgroup of several rows, X-bar and R above 10, no spread, one subgroup, non-0/1 for p and np,
  non-counts for c and u, rows with no subgroup. No "defect", "out of spec", "out of control" or
  "nonconform" in the module or its guide entries.
- **Guide entries** (all Green Belt, "Source checked: no" for ticket 53): `i-mr-chart`,
  `xbar-r-chart`, `xbar-s-chart`, `p-chart`, `np-chart`, `c-chart`, `u-chart`,
  `western-electric-rules`, citing NIST's e-Handbook sections and Wikipedia only.

## Comments

**Code review** (2026-12-03, `code-review`, fixed point `e8ac939`, uncommitted;
`review-standards` and `review-spec` on Sonnet).

Spec axis: formulas, constants and rules checked correct. Answered:
- I-MR at the weekly grain (only one value a week reaches it): see "For the user" below.
- Run file wiring of `suite.add`: the names are here; reading them is 41's and 42's step.
- No rule 4 test: there is one (`test_rule_1_runs_even_when_no_rule_is_named...`).
- X-bar and S against NIST's example: NIST 6.3.2.1 prints none; held to its formulas with the
  published c4.
- `charts_for`, `guide`, the two notes: kept; the ticket's "X-bar and R to ~10, X-bar and S
  above" has to live somewhere, the guide field lets 25's coverage test find each entry, and the
  notes cite NIST's 25 subgroups and mean of 5.
- Rules on the spread panels too: kept; Minitab's tests and NIST's rules apply to any Shewhart
  chart, and the guide says so.
- `predictor_types` holds the date: the time order is what a chart is drawn against.

Standards axis, fixed: `mean_range`/`range_spread`/`unbiasing` renamed `d2_by_subgroup`,
`d3_by_subgroup`, `c4_by_subgroup`; `_check_one_size` takes the other chart's name; `not
spread > 0` written as `math.isnan(spread) or spread <= 0`; the share of yes and its checks in
one `_share_of_yes`. Answered: rule function names kept (each returns positions, named for
what it looks for; the rows carry `western_electric_N`); `np.full(count, ...)` repeated as
plain code; the test holds the literal date types on purpose; Wikipedia as a source keeps
"Source checked: no" for 53.

**Beginner reader** (2026-12-03, Opus, the eight entries). Ten stops; done:
- the u chart example's limit didn't follow its formula (0.33 for 412 orders): now 0.28;
- the I-MR example averaged within a "one value" week: now a weekly figure (overtime hours),
  and it says the 10-week limits are provisional;
- "explore and periods" and "Run file" unexplained: "The explore and periods Workflows", and
  the Run file glossed once in each entry;
- "location panel" and "spread panel": mapped to the named charts in the run rules entry;
- "3 sigma over the square root": written 3 × sigma / √n;
- two charts for an integer Target: the c and u entries say to read them side by side;
- rule 1 now names the Western Electric rules, the entry it points to;
- overclaims: "a small shift" now "a run"; "such as a season" dropped; the p chart's "chance
  alone" now says "if each row were an independent yes or no".
Left: "(never a Segment)" (a glossary word the README introduces); "Source checked: no" in each
header (the template's convention, cleared by 53).

**For the user, or the next ticket** (none blocks this one):
- **"subgroup" in the glossary.** `CONTEXT.md` lists "subgroup" as a word to avoid for
  Segment, while Q86 and this ticket use it for a control chart's subgroups. The module and
  entries say "a subgroup ... never a Segment", but the standards ask for a glossary entry, and
  `CONTEXT.md` is not this ticket's to edit. Proposed: "**Subgroup**: the rows one point of a
  control chart stands for, at the Period grain a week. _Avoid_: Segment (a different thing)".
  "process" in the decided wording is the control-chart sense, not a Workflow.
- **I-MR and large weeks.** Q86 reads "I-MR, X-bar and R and X-bar and S over subgroups at the
  Period grain". Built literally: I-MR takes one value per week, so it appears only for data
  already weekly. With hundreds of rows a week, the X-bar limits (from the spread within weeks)
  are narrow and many weeks may fall outside; the X-bar and S entry says what that means. An
  I-MR chart of each week's mean (between-week spread) would be the usual companion; adding it
  is a decision.
- **A row's week recurs.** `period_search.py` makes weeks starting Monday privately; 41 and 42
  will make the same labels for these charts. By R5, the next ticket that meets it may want a
  row for it.
