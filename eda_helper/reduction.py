"""Reduce a model's Predictors while keeping the information used by the fit."""

# A variance inflation factor above this makes cluster means eligible.
CLUSTER_VIF = 10
# The share of variance retained by principal component and mixed-data reductions.
RETAINED_VARIANCE_SHARE = 0.90
# The term count above which a generalized linear model also tries reduction.
GLM_REDUCTION_TERMS = 100
