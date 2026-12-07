"""Calibrate prediction intervals and sets on the Validation part."""

# The share of future outcomes the prediction interval or set aims to cover by default.
DEFAULT_COVERAGE = 0.90
# The minimum and maximum supported coverage.
COVERAGE_RANGE = (0.80, 0.99)
# The fewest Validation rows for a Grouping column level to get its own quantile.
MIN_LEVEL_VALIDATION_ROWS = 500
