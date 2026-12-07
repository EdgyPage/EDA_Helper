"""Measure drift across years and compare Training with Validation and Confirmation."""

# The number of bins made from the Training quantiles for a number Predictor.
DRIFT_BINS = 10
# The population stability index bounds for the moderate and large readings.
STABILITY_INDEX_BOUNDS = (0.10, 0.25)
# The most rows used to fit the model that distinguishes the two parts.
ADVERSARIAL_ROWS = 200_000
# An area under the curve above this prompts a list of distinguishing Predictors.
ADVERSARIAL_AUC = 0.70
# The most Predictors named when the model distinguishes the two parts.
ADVERSARIAL_PREDICTORS = 5
