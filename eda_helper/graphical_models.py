"""Find Markov blankets and estimate an undirected graph of partial correlations."""

# The most Training rows used for the Gaussian graphical model's fit.
GRAPHICAL_LASSO_ROWS = 200_000
# The number of Unit-grouped folds that choose its penalty.
GRAPHICAL_LASSO_FOLDS = 5
# Edges with an absolute partial correlation below this threshold are hidden.
VISIBLE_PARTIAL_CORRELATION = 0.02
