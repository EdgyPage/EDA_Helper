# Skill against the baseline

Level: Black Belt
Kind: Method
Runs as: `suite_models.number_statistics_of`, `suite_models.class_statistics_of`,
`suite_models.validation_scores_of`, `suite_models.confirmation_scores_of`
Source checked: yes

## What it is

How much of the baseline's miss a model takes away, on the same rows. The baseline predicts the
Training part's median, or each class's share, for every row (see its entry). Skill is 1 less
the model's summed misses over the baseline's: 0 means no better than the baseline, 1 means no
miss at all, and below 0 means worse than the baseline. For a number Target a miss is the
distance from the actual value. For chances it is the squared distance from what happened (1 for
a yes, 0 for a no), the Brier score, so the skill is the Brier skill score.

## When the Toolbox runs or proposes it

explore gives it for every model, on the Validation part, beside the Segment measures (see the
entry on how far the models miss in each Segment), and again for the chosen models when they are
scored once on the Confirmation part. For a Target of several classes, each class is scored
against the rest.

## What it assumes, and how the Toolbox checks

That the Validation part is like the data the model will meet. Its interval, at the run's confidence
level, resamples whole Units, since rows of one Unit move together; with one Unit the estimate is
given alone. Each row's misses are weighted by the Split's stratum weight (`split_stratum_weight`),
in the estimate and in every resample, so the skill estimates the mix of strata in all the data even
where the Split drew a small stratum into the part beyond its share of all the data.

## Its effect size, and how to read it

A share of the baseline's miss: "OLS takes away 0.64 of the baseline's miss (95% interval 0.60
to 0.68, 4,100 Validation rows from 380 Units)". Read it beside the median miss in business
units, which says whether what is left is small enough to use.

## What it can't tell you

Whether the model is good enough for the business; a large skill can leave a miss too big to use
when the baseline misses by a great deal. On the Validation part it is the score the best model
was chosen by, so the chosen model's skill there runs high; its score on the Confirmation part
is the fair one.

## Going further

For a number Target, skill = 1 − Σ|yᵢ − ŷᵢ| / Σ|yᵢ − bᵢ|, with b the baseline's prediction; for
chances, 1 − Σ(yᵢ − pᵢ)² / Σ(yᵢ − bᵢ)². Two skills sit side by side in the scores. This one,
`skill_against_baseline`, sets the model against the baseline, the Training part's median, the
same yardstick for every Segment. The Segment measures' `skill` sets it against the Segment's
own median instead (scikit-learn's D² of the absolute error), so it says what the Predictors add
beyond knowing which Segment a row is in. A Report quotes this one when it compares models.

## Sources

- Wikipedia, "Brier score", en.wikipedia.org/wiki/Brier_score: the Brier score, the squared
  distance of a chance from what happened, and the Brier skill score, 1 less the score over a
  reference's, with the reference predicting each class's share.
- Wikipedia, "Forecast skill", en.wikipedia.org/wiki/Forecast_skill: skill as 1 less a forecast's
  error over a reference forecast's; 1 is perfect, 0 no better than the reference, below 0 worse.
- scikit-learn's documentation, "d2_absolute_error_score",
  scikit-learn.org/stable/modules/generated/sklearn.metrics.d2_absolute_error_score.html: the
  absolute-error form, set against the median of the rows scored.
