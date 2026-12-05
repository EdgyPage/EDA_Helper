# A category exposure's effect per level

Type: grilling
Status: resolved
Release: 0.4
Blocked by: 37

## Question

How does effects give one estimate per level of a category exposure, in place of today's refusal
(whiteboard review Q13)? Graduated from the fog by round 6 (the user, 2026-12-05): ticket 37's
per-level Factor effects (Q10) need the same per-level estimate, so it is built beside 37 and
shared with effects. Settle the estimate per level against a reference level (which level is the
reference, and how the person names another), its interval, the wording inside "If the drawn graph
is right" for effects and the Factor clause for experiments (37's Q12), what happens with many
levels (the Graph menu's 8-level limit), and the one function both Workflows call.

## Comments

## Answer

Resolved 2026-12-05 by grilling in conversation with the user. The first draft compared each level
with the level that has the most rows. The user redirected it: compare against the best, and read
stability beside it, because the best level should also be the steadiest, and a mismatch between
the two is worth investigating.

### The reference: the best level

- Each Target gains `better`, "higher" or "lower", in the Objective: the direction that is good,
  such as "lower" for late_rate.
- Each level is compared with the **best level**, the level whose result is best in that
  direction, using **Hsu's MCB** (multiple comparisons with the best) at the run's confidence
  level (ticket 49). MCB widens each interval to cover the luck in picking the best from the
  data. Each row answers "could this level be the best, or is it clearly worse?". A level whose
  interval reaches 0 is **tied for best**.
- One overall test still answers "do the levels differ at all?", and the Report says how many
  comparisons it made.
- With no `better`, the run warns and goes on, comparing with the level that has the most rows,
  and no level is called best ("don't refuse ever").

### Spread beside it

- **What spread measures** (user, Q1: no time default; it must run on data with no timestamp):
  - for a number Target, each level's standard deviation, read from the rows;
  - for a yes/no Target, the rows' spread is set by the rate itself, so it says nothing. Spread
    is read only when the person names a period column in the Run file: any column that groups
    rows into periods, such as a batch, a shift, a date part or a Period column a periods run
    found. It is then the spread of each level's rate across those periods. With none named, the
    Report says stability can't be read for a rate and how to name a column.
  - The person can name a period column for a number Target too, which reads spread across
    periods in place of across rows. Nothing is prescribed by default: no week, no date column
    needed.
- **Raw and adjusted, both** (user, Q2): the raw spread is each level's own variation. The
  adjusted spread is the variation left after the run's adjustment: the drawn graph's
  adjustment set in effects, the Factors and blocks in experiment, and the Target's explanatory
  model in explore.
- **Most consistent:** the level with the smallest spread, with an interval at the run's
  confidence level. A level whose interval overlaps the smallest's is **tied for most
  consistent**.

### The four readings

Each level gets one shift and spread reading (Six Sigma's shift versus spread, as Cpk against Cp):

| | Consistent (tied for most) | Inconsistent |
|---|---|---|
| **Best (or tied)** | Benchmark: the process to copy | Erratic best: find what its good days have |
| **Not best** | Steady but off target: a centering fix | Improvement candidate |

A **mismatch** is flagged only when the best level and the most consistent level are clearly
different levels, with neither tied with the other (Q3). The Report then points to it as worth
investigating. With few rows or periods, ties keep noise from being flagged.

### Wording

- effects: "If the drawn graph is right, orders from site B ran 3.3 points later than orders
  from site D, the best site (1.5 to 5.1)."
- experiment, inside 37's Factor clause: "Since layout was assigned at random, the old layout
  rather than the compact one, the best, raised late_rate by 1.3 points (0.6 to 2.0)."
- explore's Segments use no causal words: "Segment X's late rate ran 3.3 points above the best
  Segment's (1.5 to 5.1)."

### Where it appears (user, Q4: both)

- effects, for a category exposure, in place of today's refusal;
- experiment, for each Factor's levels;
- explore, across a Target's Segments.

### Many levels

The Graph menu draws at most 8 levels. The 7 levels with the most rows are kept, and the rest are
folded into "Other", with a warning that names what was folded; the Run file can list the levels
to keep. The best level is picked among the levels shown. This was carried from the first draft
under "all else as you said".

### The one function

One function computes the per-level comparison with the best and each level's spread, and
effects, experiment and explore call it; its home and signature are the builder's, at build.
