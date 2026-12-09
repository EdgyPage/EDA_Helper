"""The best level: which level of a category gives the best Target, the levels tied for best
with it, and the most consistent level."""

# The levels a reading shows: the most rows' levels, the rest gathered as one "Other".
LEVELS_SHOWN = 8
# The levels named; the last place shown is "Other".
LEVELS_KEPT = LEVELS_SHOWN - 1
OTHER_LEVEL = "Other"
