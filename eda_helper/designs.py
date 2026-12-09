"""Experiment designs: whether the groups an experiment assigned came out as planned (the
sample ratio check) and alike before treatment (balance)."""

# A sample ratio check's p-value below this flags a sample ratio mismatch (SRM): the groups'
# sizes are unlikely under the planned split.
SRM_P_VALUE = 0.001
# A standardized difference before treatment (the gap in means over the pooled standard
# deviation) above this flags the groups as not balanced.
BALANCE_LIMIT = 0.1
