# 81: Is the Family's paired rule the right one for its Predictor list?

Type: research
Status: resolved
Blocked by: 56
Findings: `research/81-family-list-rule`, [81-family-list-rule.md](../research/81-family-list-rule.md)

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

## Answer

**Keep `paired`, 56's rule as merged, because no other rule's mean is shown better.** Each rule's
pick loss less `paired`'s over 240 samples, in standard errors (below 0 is better than `paired`):

| Rule | Mean difference (95%) | Better / same / worse | Planted Leads lost, of 1,240 |
|---|---|---|---|
| stand-in | -0.002 (-0.006 to +0.000) | 1 / 238 / 1 | 451 |
| paired | - | - | 451 |
| lowest | -0.001 (-0.039 to +0.036) | 38 / 162 / 40 | 445 |
| both | +0.005 (-0.035 to +0.046) | 38 / 159 / 43 | 445 |

No interval is wholly below 0. `paired` isn't shown worse than `stand-in`, so the fallback to `both`
doesn't apply.

**The Toolbox changes nothing,** so no task ticket follows.

**Chance, or a cost?** The byte check's pick did get worse on that Study. Such a change is rare:
`stand-in` and `paired` differed in 2 of 240 samples, one each way, and in none of the example
Study's 80 picks. No average cost was found, but two changes are too few to say what one costs when
it happens.

This doesn't show the rules are equal. `lowest` was better on `p_num` (-0.079, -0.174 to -0.0004, 40
samples), an interval that only just clears 0. It holds for the five default models at 2,000 and
5,000 rows: no kNN, forest or SVM was searched, and tuning on two lists wasn't measured. The
[findings](../research/81-family-list-rule.md) give every number and limit.

## Comments

- Two agents checked the findings against the trials and tried to break the conclusion. Both upheld
  the decision. Two wrong statements and four missing limits are corrected in the findings. No
  judging sample was run again, since the harness wasn't at fault.
