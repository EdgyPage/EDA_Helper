"""Choose model variants in stages on the Validation part."""

# The most Training rows used to fit a stage's stand-in models.
STAGE_TRAINING_ROWS = 50_000
# The number of trees fitted by the tree stand-in.
STAND_IN_TREES = 100
# The tree stand-in's maximum depth.
STAND_IN_DEPTH = 6
# The number of best models that check the runner-up choices.
RUNNER_UP_CHECK_MODELS = 3
# The fallback allowance in fits for a first run without a seconds-per-operation estimate.
FIRST_RUN_FITS = 60
