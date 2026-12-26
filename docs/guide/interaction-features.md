# Interaction Feature

Level: Green Belt
Kind: Method
Runs as: `interactions.test_interactions_of`
Source checked: yes

## What it is

An interaction term gives a model a way to describe how two Predictors work together.
For example, larger orders might add more packing time at the north site than at the
south site. The test compares two fits, both using Training rows. The plain fit includes
the two Predictors on their own. The other fit also includes the interaction.

## When the Toolbox runs or proposes it

The interaction checker tests candidates from the Training screen on Validation.
Neither Predictor needs to relate to the Target on its own. For example, more staff might
shorten packing on busy days and lengthen it on quiet days, so that staff shows little
relation to packing time over all days.

For two numbers, a centered product might be
`(items − median_items) × (weight − median_weight)`. Both medians come from Training
and are also used on Validation. The checker tries a ratio when both numbers are present
and above zero on every eligible Training row. It divides the first column by the second.
A zero denominator on Validation gives a missing ratio.
A number and a category give slopes by level and deviation from the level's Training mean.
Where a number is skewed (a skew beyond 1 or -1), the product, the slopes and the deviation come
twice: from the column as it is, and from the column straightened first by a power such as a log,
fitted on Training rows (see "Box–Cox" and "Yeo–Johnson"). The checker tests both forms, and the
Proposal of the straightened one gives each power, how the raw one did, and whether to accept one
or both. A ratio is made from the columns as they are.
Two categories give a combined level, such as `north | weekend`. A tree rule such as
`items ≤ 6 and site = north` gives 1 when a row follows both branches and 0 otherwise.
For a missing value, the rule follows the branch learned by the tree for that value.
Dates enter through their derived Predictors.

See the "Combination Predictors" entry for how Training levels are
pooled, and how a combined category with more than 50 Training levels uses target encoding.

Explore fits the interactions you accepted (from the Proposals described under "What it
assumes, and how the Toolbox checks") only for the compared models that score best on
Validation without them. The compared models are the leaderboard's models other than the
baseline, the Bayesian network and quantile regression at the 90th percentile. A class
Target with more than two levels gets no interaction fits. The Run file's
`suite.interaction_models` sets how many models are fitted: 3 by default, with a warning
outside 1 to 10. A number at or past the count of compared models fits every one. An
interaction fit stays on the leaderboard only when it outranks the same model without
interactions on Validation, by any margin. The leaderboard and the Report name the models
that were not tried with interactions.

The guided search is a second route. It can use any interaction that passes its Validation
test, including one you haven't answered yet, unless you rejected it. If a missing value was
filled for the models, the interaction reads the filled value too. Its Validation test reads
only complete rows, as the next section says. When the search's models can't be fitted with an
interaction that passed, the Report names it, says why and says what you can do. For example, a
ratio has no value on a Validation row where its denominator is zero.

## What it assumes, and how the Toolbox checks

The test fits a straight-line model for a number Target, a Poisson model for a count
Target, or a logistic model for a yes/no Target. Within each candidate's comparison,
both fits use the same complete Training rows and score the same complete Validation
rows. A complete row has the Target, the original Predictors and each column made for
the candidate. Row counts can differ across candidates. When the interaction adds no
separate term to the Training fit, its estimated gain is zero. For example, a deviation
can repeat information the number and its category already supply together.

The interval resamples whole Validation Units. Each draw uses the same Units, with the
same repeats, for both scores. When the Split gives rows stratum weights, the original
score and every resample use those weights. Rows with zero weight are outside the scored
rows. The test compares the gain with zero in those draws and uses the Benjamini–Hochberg
adjustment to account for the number of candidate tests. At 95% confidence, the checker
returns a Proposal when the paired interval lies entirely above zero and the adjusted
p-value meets the 0.05 cutoff. More draws allow smaller p-values to be measured. If the
draw allowance gives too little resolution, a positive interval can still leave the
adjusted result unresolved at the cutoff. The Test ledger records the comparisons. The
candidate table reports draw limits and comparisons with an unavailable estimate.

## Its effect size, and how to read it

For number and count Targets, the gain is the plain fit's mean absolute miss minus the
interaction fit's mean absolute miss, in the Target's units. For a yes/no Target it is the reduction
in mean log loss, which is smaller when the model assigns higher chances to what happened.
For example, “Adding separate slopes for the two sites reduced the mean absolute miss by
1.4 minutes (95% paired interval 0.8 to 2.0 minutes, 420 Validation rows).”

## What it can't tell you

The screen and the Validation tests are exploratory. A Validation gain can vary in a new
set of Units. The gain measures improvement in predictions. Judge a model that adds
several interactions by its own score.

## Going further

The "FAST interaction screen" entry describes how Training
candidates are ranked. Use a later Confirmation score to assess a chosen predictor set.

## Sources

- The "FAST interaction screen" entry for candidate discovery.
- The "Benjamini-Hochberg adjustment" entry for adjustment across the candidate tests.
