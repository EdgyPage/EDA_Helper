# Plugins and test selection against the custom code

Type: research
Status: resolved
Blocked by: -
Findings: branch `research/03-plugins-and-selection`, file `.scratch/testing/research/03-plugins-and-selection-against-custom-code.md`

## Question

Which dev-only pytest plugins and features cover what `tools/ci_shards.py` (sharding by
measured seconds, walk groups kept together, its own xdist scheduling) and `tools/test_map.py`
(choosing the tests near a change by coverage and hashes) do: `pytest-split`, xdist's
`--dist loadgroup` and `loadfile`, `pytest-testmon`, and others current today? And does
choosing by a declared mapping plus the import graph miss tests the coverage map catches:
replay the diffs of the 0.3 and 0.4 build tickets through both and count the differences.

## Answer

Replace `tools/test_map.py` with an import-graph selector in `tools/toolbox_registry.py` (which
already parses imports) plus a declared mapping for the Toolbox's non-Python files. Replayed over
the 44 code-changing 0.3 and 0.4 build merges, the graph missed no test file that ran a changed
function: all 165 files the coverage map chose and the graph didn't came from the map following
changed import lines to every user of the bound names, over-selection, not missed dependencies.
The graph picks more files (median 66 against 29.5 of 131), mostly walk readers, so `near` runs
the graph's files without walks and walks run at `full`. Neither selector sees non-Python files
(changed in 15 of 44 tickets), hence the declared mapping. Plugins: xdist's `--dist worksteal`
may replace `ShardScheduling` (try it on one CI run first); `pytest-split` splits by test and
can't keep a walk's readers together, so it serves only the walk-free tests, or a slimmer
`ci_shards.py` reads the registry's declared walks; `pytest-testmon` is not adopted (its shared
data needs a cache parallel jobs can't merge, or a network service).
