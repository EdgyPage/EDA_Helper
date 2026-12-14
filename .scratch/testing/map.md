# EDA Helper testing: scalable, complete tests that grow with features, not with fits

Label: wayfinder:map

Charted 2026-12-13 from the user's request: CI "seeming to get longer the more features we
add"; make it "faster and more efficient"; drop the ad hoc parts ("test mapping through hashes
and other crap"); "minimize redundant full sweep testing and unneeded tests"; tests
"functionally complete without unnecessary length"; "parallelize the testing across the
builds"; and no hack of "making things smaller just to meet a timer", but "better scalable
testing", the hooks and AGENTS.md adjusted, and "more scripts for deterministic and efficient
testing".

At charting, one full sweep was about 8,500 s of test time plus 4,200 s of walks (about 3.5
CPU hours), run whole on each of 4 Python and library configurations across 16 jobs; every one
of dev's last 8 runs reached the 30-minute job limit. The largest costs were the explore
searched walk (1,150 s), `test_end_to_end` (1,082 s), `test_readme` (711 s),
`test_memory_budget` (659 s) and the other explore Report walks (380 to 630 s each).

## Destination

The test system rebuilt and on dev: every push to dev gets a complete verdict in about 15
minutes of wall time (the 30-minute job limit stays as a backstop), and a new feature adds
tests to one shard's time, not to every job's or every walk's. Run by scripts, named in
AGENTS.md and the build workflow, deterministic.

## Notes

- **This map carries execution.** Its decision tickets settle the route; build tickets graduate
  from the fog once they do, and are built inside this map with the phased build.
- **The CI lock is lifted for this effort only** (the user, 2026-12-13): `.github/`,
  `tools/ci_shards.py`, the hooks, AGENTS.md and `.claude/workflows/phased-build.js` are open to
  it. New third-party actions are pinned to a commit, as the two already there are.
- **The growth rule** (the user, 2026-12-13): a walk exists once per Workflow, never per
  feature; a new model, statistic or chart is tested against a small shared fixture running the
  same code paths; a new walk needs a new Workflow; a repo test counts the walks against a
  registry.
- **Speed hacks** (the user): allowed where they are mechanically the same as a full run (the
  same code paths, fewer fits), and only on top of the architecture that keeps growth down;
  never shrinking a test just to meet a timer.
- **Three named levels** run by one script (`tools/run_tests.py`): `near` (the registry's tests
  for what changed), `standard` (no walks, a few minutes), `full` (what CI runs). The test map's
  coverage and hashes are replaced by a declared mapping in `tools/toolbox_registry.py` plus
  the import graph, if research shows it misses nothing that matters.
- **Configurations**: every configuration runs every test that reaches library code (about 99%
  of the seconds, [the evidence](issues/01-which-tests-differ-across-configurations.md)); only
  the 39 library-free files may run on one alone. The savings come from the growth rule.
- **Dev-only plugins** (in `requirements-dev.txt`, never shipped) may replace custom code where
  they cover the need.
- **Hooks**: made faster; the drift gate may check the pushed commit's CI. No tests in commit
  hooks.
- **Removing a test**: an exact duplicate goes on the maintainer's judgement, listed in the
  commit; a test that holds a stated principle or a promise to the user goes only on the
  user's OK, from a proposed list.
- Skills: `grilling` and `domain-modeling` for decisions, `research` for research,
  `codebase-design` for the scripts' seams, `tdd` for the build.

## Decisions so far

- [Sharing walks across CI jobs](issues/02-sharing-walks-across-ci-jobs.md): cache walks across runs with `actions/cache`, keyed so the walk fingerprint decides; nothing to share within a run; saves only on pushes that leave the Toolbox unchanged.
- [The memory and scaling jobs](issues/05-the-memory-and-scaling-jobs.md): memory test nightly and on request in its own 60-minute workflow; scaling tests every push, sharded; the export reads a CI record a `gh` step writes.
- [The test inventory](issues/04-test-inventory.md): `inventory.py` writes `inventory.md`; the full-size explore walks cost most and serve 43 tests, the small ones serve 205; duplicates are mostly copied contracts to parametrize.
- [Plugins and test selection against the custom code](issues/03-plugins-and-selection-against-custom-code.md): an import-graph selector in the registry replaces the test map, missing nothing in 44 replayed tickets; try xdist worksteal; no testmon.
- [Which tests go](issues/08-which-tests-go.md): three exact duplicates go; contracts copied per module become one test over a registry list; a repo test stops copies returning; walk tests left to 07.
- [Which tests can differ across CI's configurations](issues/01-which-tests-differ-across-configurations.md): 124 of 163 files, 99% of the seconds, reach library code and have failed on one configuration alone; the split saves about 1%.
- [The test architecture](issues/06-the-test-architecture.md): `near`/`standard`/`full` by `tools/run_tests.py`; a test registry of walks, mappings and contracts; one small and one full walk per Workflow; a guard at a 15-minute shard estimate; the test map goes.
- [Walks and shared fixtures](issues/07-walks-and-shared-fixtures.md): one full walk per Workflow, built by the README tutorial and end to end, read by all; the variants and resume runs move to the small example; planted Studies are their own kind.
- [Hooks, AGENTS.md and the build workflow](issues/09-hooks-agents-md-and-the-build-workflow.md): one hook dispatcher; CI read by a session's first `gh` step, not a hook; AGENTS.md and the build workflow name the three levels; the Checkpoints retire.

## Not yet specified

None: the build graduated into its own map, [the testing build](../testing-build/map.md)
(charted 2026-12-13), twelve tickets in seven stages.


## Out of scope

- Raising the Toolbox's own speed or memory use: tests change, the Toolbox doesn't.
