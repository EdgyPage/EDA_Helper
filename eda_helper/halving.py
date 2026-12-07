"""Compare model settings on successively larger Training samples."""

# The Training row limits for the successive halving rungs.
RUNG_TRAINING_ROWS = (25_000, 75_000, 200_000)
# The share of candidates kept for the next rung.
RUNG_ADVANCE_SHARE = 1 / 3
# The most Validation rows scored at a rung before the final full-part score.
RUNG_VALIDATION_ROWS = 50_000
