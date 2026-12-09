"""Process capability: how a measure sits within its specification limits, by Cpk and Ppk
for a near-normal measure and by the percentile method for any other."""

# The percentile method needs at least this many values to read its tail percentiles.
PERCENTILE_METHOD_VALUES = 10_000
# A normal Q-Q plot's correlation (how straight its points lie) at or above this takes the
# measure as near enough normal for Cpk and Ppk.
QQ_CORRELATION_FLOOR = 0.99
# The capability index a process is commonly held to.
CAPABILITY_BENCHMARK = 1.33
