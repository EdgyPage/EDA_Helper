"""Find and describe unusual rows on the Training part."""

# The number of trees fitted by the isolation forest.
ISOLATION_TREES = 100
# The most Training rows sampled for each isolation tree.
ISOLATION_TREE_ROWS = 256
# The share of the most unusual Training rows flagged by default.
UNUSUAL_ROW_SHARE = 0.01
# The most Training rows used to fit the robust covariance.
ROBUST_COVARIANCE_ROWS = 200_000
