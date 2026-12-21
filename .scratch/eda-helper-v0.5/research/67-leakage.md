# 67. What the leakage audit can tell us

Research for [67](../issues/67-verifying-the-leakage-audit.md) and
[29, tract 7](../issues/29-predictor-relevance-design.md), on `research/67-leakage`
from `91da10e`. The experiment changes no Toolbox behavior.

**Keep the Decision and ask when the value first became available.** The same numeric
reading, with the same historical values, triggered a warning in every trial whether it
arrived before prediction or after the outcome. On fresh rows, keeping the early reading
cut mean squared error from 0.591 to 0.014. Relying on the delayed one with a Training-mean
fallback raised it from 0.591 to 1.011. No rule using only those historical values can
tell which case it has. Even Validation sees both columns filled in.

**An unflagged column still needs a timing check.** The audit missed both a weaker late
measurement and a pair that together gave away the whole answer in every trial. For a
three-class Target even an exact copy drew no Proposal. The single-column score does
not run for that Target type.

**Open decision for 29.** Should explore ask for availability at the point of prediction,
including for unflagged columns, and show which checks ran for each Target? I recommend
that distinction and keeping the evidence for every column. I would avoid automatically
removing all flagged Predictors or letting a better score on filled-in historical rows
override a known timing problem. An added class score would need its own verification.
The research supplies no new threshold, removal policy or estimate of how often a warning
means leakage in a real Study.

## What the Run plan checks today

Traced in `eda_helper/run_plan.py` (`run_plan_result`, `_explore_leakage`,
`_leakage_refusals`, `_leave_out_proposal`), `leakage.py` and `graphical_models.py`.

| Check | What reaches it | Evidence and consequence |
|---|---|---|
| Explore, one Predictor on its own | Numeric, integer and yes/no Targets. First named Clean dataset holding the Target, only Predictors it holds. | Fit on Training. Warn for Validation R² strictly above 0.90 against the Training mean, or AUC strictly above 0.95 for yes/no. A score can raise suspicion. It carries no observation time. |
| Explore, identifier | Same Targets. Applies to an identifier that did not already trigger the high-score warning. | Propose leaving it out if the lower end of its whole-Unit interval for squared-error skill is positive. This finding alone has no warning and can be accepted in bulk. |
| Explore, possible child of the Target | Numeric, integer, yes/no, categorical and ordinal Target columns. First dataset holding the Target and all offered Predictors, using eligible measure and category columns with known Split Units. | Search a Markov blanket on Training. Warn when adjusting for a member brings a previously weak link between the Target and another member up to the threshold. Repeated Units need interval evidence. Validation measures selected links. It does not choose the warning. This pattern does not establish direction. |
| Effects, date or timestamp | No Target-type filter in this check. Needs a named outcome time and both date columns in a dataset. | Refuse if any Training date is strictly later than the outcome time. Missing or equal dates give no such evidence. A date value alone need not say when someone could first read it. |
| Effects, drawn Causal graph | No Target-type filter in this check. Needs a named graph and a Node measuring the Target. | Refuse a Predictor measuring a direct child as drawn. The direction comes from the person's graph. A parent's column and a grandchild's column do not trigger this check. A Target on the last Node has no outgoing edge. |

A time-to-event Target normally has two source columns and a composite name. Neither
explore check finds a single Target column under that name. The score check also skips
categorical and ordinal Targets. An EDA-only explore plan, a plan without a named Clean
dataset and a periods plan skip these predictive checks. A later explore step separately
checks dates used for calendar features when an outcome time is available
(`steps_explore_features._blocked_feature_dates`). Raw dates and identifiers can be audited
before the later type check refuses them as direct model Predictors (`steps_explore._check_types`).

Explore groups the findings in `table:run-plan-leakage` and makes one Proposal per
Target and Predictor. Accepting `leave_out:<Target>:<column>` leaves the column out for
that Target. Rejecting keeps it. A high score or possible child requires a reason either
way and prevents bulk acceptance. The experiment exercised the runner's Decision check
and both answers through `steps_explore_dataset._predictors_named`. Effects puts refusals
on the Run plan itself.

## What was flagged

Each cell shows **flags / misses** out of 20 seeds **at each** of 2,000, 5,000 and
20,000 rows. A flag is an actual explore leave-out Proposal on the planted reading.
A miss is an unavailable reading without that Proposal. A dash means that a miss
doesn't apply to an available reading. For three classes the counts cover the blanket
route alone. The unsupported one-column check has no denominator there.

| Reading and availability | Numeric | Yes/no | Three classes |
|---|---:|---:|---:|
| Late copy | 20 / 0 | 20 / 0 | 0 / 20 |
| Late recoding | 20 / 0 | 20 / 0 | 0 / 20 |
| Late measurement near the cutoff | See below | See below | 0 / 20 |
| Weaker late measurement | 0 / 20 | 0 / 20 | 0 / 20 |
| Useful early measurement | 20 / – | 20 / – | 0 / – |
| Same measurement, first available late | 20 / 0 | 20 / 0 | 0 / 20 |
| Independent early noise | 0 / – | 0 / – | 0 / – |
| Late reading revealing the answer only with a partner | 0 / 20 | 0 / 20 | 0 / 20 |
| Late sum of the outcome and an early partner | 20 / 0 | 20 / 0 | 20 / 0 |
| Early sum of the useful measurement and that partner | 20 / – | 20 / – | 20 / – |

For every 20/20 above, the Wilson 95% interval for the proportion is **0.839 to 1**.
For every 0/20 it is **0 to 0.161**. The last two rows were flagged only by the possible-child
check. All other flags came only from the one-column score. No base or partner column
drew a Proposal.

For the near-cutoff late measurement, each count is out of 20 with its Wilson 95% interval.

| Rows | Numeric flags | Numeric misses | Yes/no flags | Yes/no misses |
|---:|---:|---:|---:|---:|
| 2,000 | 9 (0.258–0.658) | 11 (0.342–0.742) | 11 (0.342–0.742) | 9 (0.258–0.658) |
| 5,000 | 15 (0.531–0.888) | 5 (0.112–0.469) | 11 (0.342–0.742) | 9 (0.258–0.658) |
| 20,000 | 18 (0.699–0.972) | 2 (0.028–0.301) | 9 (0.258–0.658) | 11 (0.342–0.742) |

These intervals describe variation over seeds within a scenario and size. Scenarios
share rows by design. The 1,800 runs are not independent observations of one leakage rate.

## What accepting a warning would change

Means over **flagged runs only**, weighting each seed and size combination equally.
Each cell shows **kept / omitted** loss on the same fresh rows. Lower is better. Numeric
loss is mean squared error. Class loss is the Brier score summed across all classes,
including both levels for yes/no. Each cell covers 60 runs except where marked.

| Flagged reading | Numeric | Yes/no | Three classes |
|---|---:|---:|---:|
| Late copy or recoding, each separately | 1.010 / 0.591 | 0.500 / 0.376 | No flags |
| Near-cutoff late measurement | 0.905 / 0.592 (42 runs) | 0.448 / 0.376 (31 runs) | No flags |
| Useful early measurement | 0.014 / 0.591 | 0.038 / 0.376 | No flags |
| Identical delayed measurement | 1.011 / 0.591 | 0.500 / 0.376 | No flags |
| Late sum with partner | 1.997 / 0.591 | 0.869 / 0.376 | 0.841 / 0.559 |
| Early sum with partner | 0.014 / 0.591 | 0.038 / 0.376 | 0.353 / 0.559 |

The direction of each difference held across that cell's runs. For example, at 20,000
rows both versions of the numeric reading had identical historical Validation loss
(0.01447 kept, 0.59464 omitted). On fresh rows keeping it scored 0.01434 when early and
1.01809 when delayed. A missed leak can also look good. At that size the weaker numeric
reading scored 0.30874 against 0.59464 on Validation and 0.69270 against 0.59490 on fresh rows.

The score comparison is a diagnostic, separate from the Toolbox's audit. Fit least squares
on Training with an intercept, an early base measurement and any named partner. Refit
adding the candidate, using indicator columns for categories. For class outcomes fit the
class indicators, clip negative predictions to zero and normalize to sum to one. For the
joint case supply the known inverse of the planted coding to the diagnostic only. The
audit sees the two originals. The inverse recovers the historical outcome to within
0.000000001. This demonstrates what the pair contains, without assuming a model search
will find the inverse.

On fresh rows the diagnostic cannot read a late term. It substitutes each term's Training
mean, including for the decoded pair, while the omitted fit still has the available
Predictors. Without a fallback the kept fit would lack an input on every such row.
The substitution is an experimental assumption. These losses do not estimate a particular
Toolbox model's deployment error or what another fallback would do.

## Reproduction and cost

In a PowerShell worktree on `research/67-leakage` with the primary checkout's dev venv,
run the following from the worktree root.

```powershell
$root = Split-Path -Parent (git -c core.fsmonitor=false rev-parse --path-format=absolute --git-common-dir)
& (Join-Path $root '.venv/Scripts/python.exe') -m research.67.audit
```

`research/67/audit.py` stays on the research branch. It prints per-size counts, Wilson
intervals, Validation and fresh losses and flagged-only summaries. Python 3.13.16,
NumPy 2.1.3, pandas 2.2.3 and SciPy 1.14.1. No downloads or stored observations.

- The script calls `run_plan._explore_leakage` with synthetic values in memory and a
  temporary Clean dataset for the Split and Unit metadata. Each row is its own Unit.
  For each size, Training and Validation use 75% and 25% of the stated historical rows.
  An additional 500, 1,250 or 5,000 independent fresh rows are scored separately.
  No Confirmation rows are created or read. Seeds 0 through 19 enter
  `default_rng([seed, rows, class_count])`, with class counts 0, 2 and 3.
- Prediction is on day 0, outcome on day 1, early values available on day −1 and
  late values on day 2. With independent standard normals B and E, the true early
  signal is 0.65 B + √(1 − 0.65²) E. B is the available base. The numeric outcome
  adds independent normal noise with standard deviation 0.12. For yes/no, cut the
  signal at 0. For three classes, cut at −0.45 and 0.45. Change the resulting early
  level to a different one with probability 0.02 to obtain the outcome.
- Recode numeric Y as 100 − 2Y, or rotate the class codes. For the two noisy late
  readings add normal noise with standard deviation 0.30 or 0.80, or change the class
  with probability 0.05 or 0.25. Independent early noise is standard normal. The two
  sums use the same independent standard normal partner and zero-based class codes.
  The joint case adds an independent uniform shift to the standard normal CDF of Y
  modulo 1, or to the outcome code modulo the class count. That shift is offered as
  the partner. Neither member alone reveals the outcome.
- Two extra controls at 2,000 rows exercise other checks. `_leakage_refusals` refused
  only a later Training date and the direct child of an intermediate Node. It skipped
  an earlier date, equality, a date later only in Validation, the outcome date itself,
  a parent and a grandchild. A repeated identifier with signal across rows gave skill
  0.437 (whole-Unit 95% interval 0.365–0.501) and a bulk-eligible Proposal. A unique
  identifier gave none. These are checks of the code paths, not rate estimates.

**Work per added Predictor.** For each eligible Target the ordinary single-column
check adds one Training fit and one Validation score. A numeric or date column gets
20 Training quantile bins. Other ordinary columns use level means. The code scans
rows and holds one column's working arrays at a time. Yes/no AUC additionally ranks
Validation predictions. A remaining identifier adds 2,000 Unit resamples at 95%,
and free text uses a Training bag of words and a least-squares fit. The blanket shares
cross-products across eligible columns, then tests marginal and conditional links.
Its extra work depends on the selected set and repeated Units. The date check adds
one column comparison, the drawn graph check uses the graph alone. The research
comparison adds two small fits per scenario and two evaluations of each. Asking about
availability alongside existing findings would require no extra model fits.
