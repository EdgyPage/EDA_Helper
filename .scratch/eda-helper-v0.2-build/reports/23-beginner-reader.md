# Beginner reader for the quantile sample limit

I could tell that both quantile fits use at most 50,000 complete Training rows. Three places interrupted the reading, ranked by cost.

1. **A reread.** “A value outside its range produces a warning” in `gradient-boosting.md:41`. If I enter 30,000, I want to know whether the fit still uses 30,000. The quantile guide says a smaller sample works.
2. **A moment.** “The Run file?s” in `quantile-regression.md:22`. The literal question mark interrupts the sentence.
3. **A moment.** “`quantile_sample` is the smaller sample” in `suite_models.py:264`. On a small Study the two samples can be equal. “The sample the quantile fits share, capped at 50,000 rows” covers both cases.

I found no statistical overclaim in the changed guide text.
