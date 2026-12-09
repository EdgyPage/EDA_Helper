"""Time to event: Kaplan-Meier curves of how long until an event happens, with the rows not
yet at their event counted as still waiting."""

# The most levels of a category drawn as their own Kaplan-Meier curve.
KAPLAN_MEIER_LEVELS = 8
# The days at which each curve's share still waiting is read.
HORIZON_DAYS = (30, 90, 365)
