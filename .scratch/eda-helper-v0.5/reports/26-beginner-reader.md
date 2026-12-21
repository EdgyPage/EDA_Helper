# Beginner reader for ticket 26

I read the public help, the explore notebook, the changed docstrings and the relevant guide entries. I rendered the five models’ cards and a leaderboard in memory using 480 synthetic example orders, including a simulated missing chance. I reviewed those Report sections only. The refusal wording is unchanged and clear. The guide changed only in its source fingerprint.

## Stops, most costly first

1. **A reread** at `eda_helper/understanding.py:251` — “Return one prediction per sample row in each shuffle's original order.” I expected the order of the sample rows. “Each shuffle's original order” also sounded like the order of the shuffled values. I had to check which order the scores use.
2. **A reread** at `eda_helper/suite_models.py:1516` — “Boosting also fits number Targets, which have no classes.” I expected to learn when the fit can reuse a prediction. I had to find the seven-class limit and check that it applies to naive Bayes too.
3. **A moment** at `eda_helper/suite_models.py:446–447` — “Alternatives stay here because multinomial Logit's alternative names MOST_CLASSES.” I first read “alternative names” as other names for the model. The warning uses the class limit.

`ModelRow` made the meaning of batch independence clear. I understood why an identical prediction could be reused.

## Claims stronger than the evidence

These are existing sentences outside the wording changed by ticket 26.

- `eda_helper/report_explore_leaderboards.py:331–332` — “The top 2 are within each other's intervals; the Validation part can't rank them.” The intervals overlapped, but 0.4512 was outside the winner's 0.5–0.5 interval. `docs/guide/leaderboard.md:61–62` repeats this as “the top 6 are within each other's intervals”.
- `docs/guide/leaderboard.md:78` — “The plain fit is then just as good a choice, and it is the simpler one to explain.” An interval that includes zero can also include an important gain or loss.
- `docs/guide/random-forest.md:22–23` — “the Target bends, or Predictors work together, in ways a straight line misses.” The score difference suggests looking for those patterns. It does not establish why the models scored differently.
