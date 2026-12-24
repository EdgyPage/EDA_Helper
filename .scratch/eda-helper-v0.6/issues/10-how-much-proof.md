# 10: How much proof an option needs before explore uses it

Type: grilling
Label: wayfinder:grilling
Status: resolved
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

- 2026-12-24, maintainer, from [06](06-planted-interactions-across-nodes.md). Leaning: a pair keeps its proof on
  Validation. A list keeps today's rule: the lower loss passed barely in 06, not in 0.5's 81, and not on new
  seeds. A model beats the baseline by its mean miss or log loss, not the median.
  - The Target gate no longer stops the search by itself: 0.5's 82 rescued 12 of 32 wrongly refused Studies, and
    0 of 184 in 06. Searching anyway found a proven model in all 40 small planted Studies and in none of 40
    noise ones. The cost is a search on Targets that hold nothing.

## Answer

Resolved with the user, 2026-12-24 ([D14](../decisions.md#d14---the-baseline-is-the-targets-own-shares),
[D15](../decisions.md#d15---what-the-search-may-refuse)). It isn't one rule.

- **Lists:** today's rule stays. **Pairs:** proof on Validation stays, with no main effect asked first.
- **Models:** a model beats the baseline, the Target's own shares, by its average miss or log loss.
- **The Target gate:** a warning; the search runs anyway.
- **For the build ticket:** 0.5's 82 found that plain fits let 8.3% of small noise Targets pass (400 Training rows)
  before it corrected for the number compared. Measure false finds at that size first, and correct the same way.
