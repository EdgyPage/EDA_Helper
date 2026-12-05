# A claim's test and p-value

Type: grilling
Status: open
Release: 0.3
Blocked by: 32, 34

## Question

How does `Claim` record the test that ran and its p-value, as the Holm and Benjamini-Hochberg
guide entries say a claim shows? Graduated from the fog by round 5 (the new measures with
intervals in tickets 32's permutation importance and 34's cost at a threshold, Q13 and Q20) and
round 6 (36's detectable difference reads each claim's interval and the level it is judged at,
Q5), the user's answer of 2026-12-05. Settle the fields `Claim` gains (the test's name, its
statistic and p-value, the level it is judged at), which claims carry them (every grid claim, and
which of the new measures), where a Report shows them (beside the interval, never leading it:
sizes in business units lead), how Holm's and Benjamini-Hochberg's adjusted values are shown, and
the Source-line work it goes with (ticket 14).

To be built beside 32 and 34 in 0.3, and read by 36's detectable difference in 0.4.

## Comments
