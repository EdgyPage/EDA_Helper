# Checking the winning model's lead

Type: grilling
Status: resolved
Release: 0.2
Blocked by: none

## Question

The user asked (2026-12-05) to map each model's predictions onto the data, so that a spurious
winner, or one a runner-up overturns, shows up beside the best model's scores, graphed by default
in the Data packet. Settle what counts as a spurious win, which models are mapped, which graphs,
what the Report says, when it warns, and the release.

## Answer

Resolved 2026-12-05 by grilling: the user answered "All good" to every recommendation.

### Q1 - What counts as a spurious win

All three, since each fails differently and one set of graphs shows them together:
- **a fragile lead:** the winner wins only in a small region (one Segment, a narrow range of
  one Predictor, one stretch of time, a handful of large rows) and is no better elsewhere;
- **an overturned ranking:** the Validation part's winner isn't the Confirmation part's, or
  isn't first in most Unit resamples;
- **predictions that track an artifact:** flat or step-like predictions, or predictions that
  follow an id-like or leaky column rather than the Target.

### Q2 - Which models are mapped

The set the Confirmation part already scores: the winner, each other family's best in the top
10, and the plain fit.

### Q3 - The graphs, drawn by default in the Data packet

For every Target, with the first leading:
1. **Where the lead comes from:** each row's error for the winner minus the runner-up's,
   averaged within bins of each of the top Predictors, each Segment and each period, each bin
   with its interval at the run's confidence level;
2. **How stable the ranking is:** how often each mapped model ranks first across Unit resamples,
   on the Validation part and on the Confirmation part, side by side;
3. **Predicted against actual:** one small panel per mapped model on the Confirmation part (a
   calibration curve for a yes/no Target).

### Q4 - What the Report says

The graphs are in the Data packet. The Report adds one warning sentence when a check fires,
never a stop, such as "The best model's lead over random forest comes mostly from Segment north
(71% of it); elsewhere the two can't be told apart." With no warning it adds nothing.

### Q5 - When a warning fires

Any one of these, each threshold a Run file key:
- the winner ranks first in fewer than half the Unit resamples;
- the Validation part's winner isn't the Confirmation part's;
- more than half the lead comes from one bin holding under a fifth of the rows;
- a model's predictions take fewer than 5 distinct values on a number Target.

### Q6 - Release

0.2, as a build ticket after the leaderboard (0.2 build ticket 48): 0.2 already ranks models and
picks a winner, so the check belongs with the first release that does.
