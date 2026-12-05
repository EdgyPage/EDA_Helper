# Power and detectable effect

Type: grilling
Status: resolved
Release: 0.4
Blocked by: -

## Question

How does the Report say whether the data could have found an effect? Settle the power of each test in the grid for a stated effect size, the minimum detectable effect at the data's n, how a Segment's small n is flagged, and the wording that keeps "no difference found" apart from "no difference".

## Answer

Resolved 2026-12-05 by grilling (round 6, `.scratch/eda-helper-v0.2/round-6.md`, Q5 to Q7): the user answered "all as you said", so every recommendation is the decision.

### Q5 - How the smallest detectable difference is worked out

From each claim's own interval: half-width x 2.80 / 1.96, about 1.43 times, which is the
difference found 80% of the time at the 5% level. It works for every interval the grid already
makes, including the Unit-resampled and bootstrap ones, so clustered rows can't overstate it, and
it costs nothing more. It is written in the Target's units. It's figured at the level the claim
is judged at: 5% for exploratory claims, and Holm's level for declared hypotheses. "Observed
power" is out: it only restates the p-value (Hoenig and Heisey 2001). Per-test power from
`statsmodels.stats.power` was not chosen. One guide entry, `detectable-difference`.

### Q6 - A stated smallest difference that matters, and the "not detected" wording

An optional `smallest_difference` per Target in the Objective, in its units, written before the
run like a declared hypothesis.
- **Without it:** every not-detected claim adds "With these rows, a difference of 0.6 days or
  more would have been found 80% of the time; a smaller one could be missed."
- **With it:** each test also gives its power to find that difference. Where the whole 90%
  interval lies inside plus or minus that difference (TOST, statsmodels' `ttost_ind` for two
  means), the claim reads "any difference is smaller than 0.5 days, the smallest you said
  matters." That is the only way a Report says the groups are alike.

`not_detected_sentence` gains both clauses, so the wording lives in one place.

### Q7 - Flagging a Segment's small n

Every Segment row in a table carries its detectable difference beside its estimate. A Segment
whose detectable difference is more than twice the every-row one, or larger than the stated
`smallest_difference`, is marked "few rows: could only detect 2.1 days or more". It is never
hidden, and its not-detected claims say so. The Run plan, before anything runs, shows the
detectable difference for each Target over every row and for its smallest Segment, from
Training's spread. The two `FLOOR_ROWS` fold into one constant while there.

### Round 7's Q9 - A minimum size for "its 95% interval leaves out 0"

(Answered 2026-12-05 in `round-7.md`, "all as you said", about v1 build tickets 62 to 64's
wording.) No fixed minimum in 0.2: each claim leads with its size in business units, and the
ranking is by size, since at a million rows nearly every Pair's interval leaves out 0 however
small the difference. A fixed standardized cutoff (such as 0.1) is not used: it hides differences
that matter in business units. The person's stated `smallest_difference` per Target (Q6 above)
is the minimum, and arrives in 0.4 with this ticket.
