# 10: How much proof an option needs before explore uses it

Type: grilling
Label: wayfinder:grilling
Status: open
Blocked by: 01

## Question

Explore keeps the safe option unless another is clearly better on Validation. "Let the data speak" may
ask for less, or for keeping both and letting them compete. Which rule, and is it one rule for lists,
interactions, features and models? Wait for 0.5's ticket 81, on `dev`, which measures it for a Family's
list.

## Comments

- 2026-12-24, maintainer. 0.5's ticket 81 has reported, at `f5ccbe6` on `dev`. For a Family's Predictor
  list, over 240 samples on screened lists, taking the lower loss in place of today's paired rule moved the
  pick's loss by -0.001 standard errors (-0.039 to 0.036). No gain was shown, so 0.5 keeps its rule. Today's
  rule picked the same list in 50% of paired halves, against 36% for the lower loss, and reads 15.6
  Predictors on average against 14.1.
  - **This weakens [01](01-automl-best-practice.md)'s proposal 4** for lists. Its probe used lists written by
    hand, one of them the true one, which 01 said would favour the lower loss.
  - It isn't proof that the rules are equal, and it doesn't cover interactions. 02 found that Validation kept
    the right pair in 4 of 30 tables at 1% of the variance. 06 measures what that costs the pick.
  - 81 didn't try choosing by the mean miss (01's proposal 3), kNN, forests or SVMs.
  - The maintainer's leaning now: keep today's rule for lists, and settle the rule for interactions on
    06's result.
