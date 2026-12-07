"""Measure model importance, prediction curves, and gains from more Training rows."""

# The most Validation rows used to measure permutation importance.
IMPORTANCE_ROWS = 20_000
# The number of times each Predictor or collinear cluster is permuted.
IMPORTANCE_REPEATS = 5
# The number of values of a Predictor evaluated in a model curve.
MODEL_CURVE_POINTS = 20
# The Predictor quantiles that bound the values evaluated in a model curve.
MODEL_CURVE_QUANTILES = (0.05, 0.95)
# The most rows on which each point of the model curve is evaluated.
MODEL_CURVE_ROWS = 2_000
# The most individual prediction curves drawn behind the average.
INDIVIDUAL_PREDICTION_LINES = 50
# The number of top Predictors given model curves by default.
MODEL_CURVE_PREDICTORS = 5
# The Training sample sizes used to fit the points on a learning curve.
LEARNING_CURVE_ROWS = (12_500, 25_000, 50_000, 100_000, 200_000)
