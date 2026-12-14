# The test architecture

Type: grilling
Status: resolved
Blocked by: 01, 03, 04

## Question

The shape of the rebuilt tests: what each level (`near`, `standard`, `full`) runs and how
`tools/run_tests.py` picks it; how the growth rule is held (the walk registry, the small shared
fixtures, the repo test that counts walks); what each CI configuration runs; how the shards are
balanced; and which of `tools/ci_shards.py`, `tools/test_map.py` and `tests/file_seconds.json`
stay, change or go.

## Answer

Settled with the user, 2026-12-13, from [the configurations](01-which-tests-differ-across-configurations.md),
[the plugins and selection](03-plugins-and-selection-against-custom-code.md) and
[the inventory](04-test-inventory.md).

- **Three levels, each holding the one before it**, run by `tools/run_tests.py`:
  - `near`: the test files the import graph reaches from the changed modules, the declared
    mapping's tests for changed non-Python files, and the cheap repo checks; no walk.
  - `standard`: everything but the full-size walks, `test_end_to_end`, `test_readme`, the scaling
    tests and the memory test. The small-example walks stay in: they are the growth rule's shared
    fixture.
  - `full`: everything a push's CI runs.
- **A test registry, `tools/test_registry.py`**, holds the test facts: the walks, the mapping from
  non-Python Toolbox files to their tests, the contract lists of [Which tests go](08-which-tests-go.md)
  and the level rules. It reuses `tools/toolbox_registry.py`'s import parser; the Toolbox registry
  stays what ships, the test registry how it is tested.
- **The walk rule**: at most one small and one full-size walk per Workflow; `copied_build` refuses
  a name the registry doesn't hold; each walk's `sources` is its import closure, never a hand-kept
  list. A variant walk is registered only with a stated reason and the user's OK.
- **Shards stay balanced by measured seconds**: `tests/file_seconds.json` is refreshed by
  `run_tests.py measure` from the last green CI run's logs, an unmeasured file counts as the median,
  and the repo test demanding a measurement before a commit goes. Walk readers stay in one shard,
  read from the registry instead of traced from the code.
- **The shard count is fixed in `dev.yml` and guarded**: a repo test plans the shards and fails
  when the slowest job's estimate passes 15 minutes, so the commit that causes it raises the count.
- **Within a job**, xdist's `--dist worksteal` is tried on one CI run; `ShardScheduling` goes if it
  is no slower.
- **Every configuration runs every test**; the 39 library-free files (122 s) aren't split out.
- **`tools/test_map.py` and `.test-map/` go**; `tools/ci_shards.py` becomes `run_tests.py`'s shard
  planner (`plan`, `measure`), one script with an entry for each level.
