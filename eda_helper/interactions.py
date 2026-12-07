"""Screen Predictor pairs and fit their interaction features."""

# The most Training rows screened for interactions.
SCREEN_ROWS = 200_000
# The most bins per Predictor in the pair screen.
SCREEN_BINS = 16
# The most individual category levels in the screen, before pooling the rest.
SCREEN_LEVELS = 15
# The most conditions in a RuleFit rule.
RULE_CONDITIONS = 2
# The number of strongest RuleFit rules that join the candidates.
STRONGEST_RULES = 10
# The default number of screened candidates made into features.
DEFAULT_INTERACTIONS = 10
# The wider candidate count the guided search may try as its allowance permits.
EXPANDED_INTERACTIONS = 25
# The most interactions a person can request.
MAX_INTERACTIONS = 50
# Making more than this many interaction features warns about memory.
INTERACTION_MEMORY_WARNING = 25
# The most individual levels getting a slope, before pooling the rest.
SLOPE_LEVELS = 9
# The most combinations kept separately for a pair of category Predictors.
COMBINED_LEVELS = 15
