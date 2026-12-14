# The test architecture

Type: grilling
Status: open
Blocked by: 01, 03, 04

## Question

The shape of the rebuilt tests: what each level (`near`, `standard`, `full`) runs and how
`tools/run_tests.py` picks it; how the growth rule is held (the walk registry, the small shared
fixtures, the repo test that counts walks); what each CI configuration runs; how the shards are
balanced; and which of `tools/ci_shards.py`, `tools/test_map.py` and `tests/file_seconds.json`
stay, change or go.
