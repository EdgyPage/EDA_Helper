"""Make date and number Predictors from the rote feature catalog."""

# The parts of a date offered as Predictors. The hour needs a time.
DATE_PARTS = ("month", "quarter", "week of year", "weekend", "hour")
# The lower and upper Training quantiles used to clip a number Predictor.
CLIPPING_QUANTILES = (0.01, 0.99)
