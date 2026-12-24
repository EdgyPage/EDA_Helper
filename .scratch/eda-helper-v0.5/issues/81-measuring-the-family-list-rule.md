# 81: Is the Family's paired rule the right one for its Predictor list?

Type: research
Status: open
Blocked by: 56

## Question

56 has each Family keep its best fit's list only where the paired Validation interval shows it better
than the Family's best on the full list ([D28](../decisions.md#d28---lists-are-picked-by-the-paired-interval),
D31, D35). 27 measured lists a model by raw Validation loss, not this rule. In 56's byte check, one
small Study, the rule dropped two boosting fits that scored better on Validation and on Confirmation
than what replaced them (`order_value`: median miss 46.21 to 48.71 on Confirmation). Is that chance, or
a cost?

## The rules compared

On the same samples, the same fits and the same budget:

- **stand-in**: before 56 (`d920f2a`), a stand-in's paired choice for its group.
- **paired**: 56 as merged.
- **lowest**: a Family takes the list of its best fit by Validation loss, with no interval.
- **both**: a Family keeps its best fit on the full list and its best fit on another list, and both
  compete for rank. A choice of list is then only the pick's.

## How it is judged, fixed before any run

- **Samples:** 27's planted sources (`p_num`, `p_cls`, `p_dup`, `s20`, `s35`) and the example Study at a
  tenth of its orders with redrawn seeds, at 2,000 and 5,000 rows, 20 seeds each. Never more rows
  than the example Study. Tuning seeds and judging seeds are apart; judging seeds are read once.
- **Main measure:** the pick's loss on Confirmation, or on a large fresh draw where the source allows,
  paired between two rules on one sample, in units of that sample's standard error. One number a
  sample; the interval of the mean resamples samples, within each source.
- **Beside it:** how often each rule picks another model; the share of samples a rule is worse and
  better by more than one standard error; every planted Lead kept in the pick's list; how many
  Predictors the pick reads; how often two halves of the seeds pick the same list; fits made.
- **Decision:** keep **paired** unless another rule's mean is shown better (its 95% interval wholly on
  the better side) and it loses no more planted Leads. If more than one is, take the better mean. If
  none is, but **paired** is itself shown worse than **stand-in**, say so and take **both** if it
  isn't shown worse than **stand-in**.

## Done when

- The findings, with every number's sample count and interval, are in
  `../research/81-family-list-rule.md`; the code and trials are on `research/81-family-list-rule`,
  never merged.
- A second agent has checked the findings against the trials and tried to break the conclusion.
- If the decision changes the rule, a task ticket says how.

## Comments
