# Plugins and test selection against the custom code

Type: research
Status: open
Blocked by: -

## Question

Which dev-only pytest plugins and features cover what `tools/ci_shards.py` (sharding by
measured seconds, walk groups kept together, its own xdist scheduling) and `tools/test_map.py`
(choosing the tests near a change by coverage and hashes) do: `pytest-split`, xdist's
`--dist loadgroup` and `loadfile`, `pytest-testmon`, and others current today? And does
choosing by a declared mapping plus the import graph miss tests the coverage map catches:
replay the diffs of the 0.3 and 0.4 build tickets through both and count the differences.
