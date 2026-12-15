# EDA Helper testing build: the test system rebuilt, ticket by ticket

Label: wayfinder:map

Charted 2026-12-13 from the testing decision map (`.scratch/testing/map.md`), whose nine tickets
are resolved. Every ticket here traces to one of its Answers (`T06` is ticket 06 of
`.scratch/testing/issues/`); a decision a builder would otherwise make is asked of the user,
not made here.

## Destination

The rebuilt test system on dev: every push gets a complete verdict in about 15 minutes of wall
time (the 30-minute job limit a backstop), a new feature adds tests to one shard's time rather
than to every job's or every walk's, and the tests run through `tools/run_tests.py`'s three
levels, named in AGENTS.md and the build workflow. The memory test runs nightly. No ticket
changes `eda_helper/`: the tests change, the Toolbox doesn't, except where a ticket finds a
Toolbox bug, which it reports to the user.

## Notes

**Read first, every ticket.** `AGENTS.md`, `docs/agents/standards.md`, the testing decision
map's Notes, and the `## Answer` and `## Comments` of each T ticket the ticket cites. The
research findings live on the `research/01-configurations`, `research/02-sharing-walks` and
`research/03-plugins-and-selection` branches (`git show <branch>:<file>`).

**The CI lock is lifted for this map only** (the user, 2026-12-13): `.github/`,
`tools/ci_shards.py`, the hooks, AGENTS.md and `.claude/workflows/phased-build.js` are open to
it. A new third-party action is pinned to a commit, as the two already there are.

**No test is lost.** A test moves, merges into a parametrized one or reads a shared walk; it goes
only as [T08](../testing/issues/08-which-tests-go.md) lists (three exact duplicates). Every
promise a moved test held is held after, at the same assertion. A ticket that finds a test it
cannot move without weakening stops and asks the user.

**CI stays green while it changes.** Until 03, `tests/conftest.py`'s `--shard I/K` and
`.github/workflows/dev.yml` keep the interface they have; each ticket's tests pass on all four
configurations. The walk cache (03) lands after the walks are registered (01), so a cached walk
is never one the registry doesn't know.

**Checks, while the old ones are rebuilt.** Until 02 lands, run the files near the change and
`tests/repo` with `.venv/Scripts/python -m pytest`; from 02 on, `tools/run_tests.py near`, and
`standard` before the ticket's merge. Tickets marked `full` also run the walks their change
reaches. The `code-review` skill runs on every ticket; the beginner reader on 06, the one ticket
a user reads.

**Who owns which file.** Each ticket's `## Files` lists every file it creates or changes. Two
tickets of one stage never list the same file; a later ticket changes a file an earlier one
changed only when it is blocked by it, directly or through a chain.
- `tools/test_registry.py`: 01 writes it whole (walks, mappings, level rules, contract lists);
  05, 07 and 06 change their walks' rows, in that order; 08 adds the walk rule's guard.
- `tests/file_seconds.json`: 02 only; after it, an unmeasured file counts as the median and 03
  refreshes the seconds from CI's logs (`run_tests.py measure`).
- `tests/toolbox/explore_walks.py` and `tests/toolbox/test_end_to_end.py`: 01, then 05, 07, 06,
  in that order; 14 splits `test_end_to_end.py` last.
- `tests/conftest.py`: 02, 13, 03, 14, 11, in that order.
- `.github/workflows/`: 03 only.
- `tools/run_tests.py`: 02, 13, 15, in that order.
- `AGENTS.md` and `.claude/workflows/phased-build.js`: 11 only.

## Stages: which tickets can run at the same time

A ticket starts when everything it is blocked by is resolved; a stage is the earliest it can run.

- **Stage 1**: 01 the test registry; 10 one hook dispatcher.
- **Stage 2**: 02 `tools/run_tests.py`; 09 copied checks as one test each.
- **Stage 3**: 05 one full walk per Workflow (after 02, so the old shard test never sees a measured
  file go); 13 per-model tests across shards.
- **Stage 4**: 03 CI: the nightly workflow, the walk cache and the shard guard; 07 variants and
  resume runs on the small example; 15 CI run history, kept and drawn.
- **Stage 5**: 04 the export reads a CI record; 06 the README builds the full walks.
- **Stage 6**: 16 nightly from main, the full walks off the push.
- **Stage 7**: 14 end to end split by Workflow.
- **Stage 8**: 08 the walk rule enforced; 11 AGENTS.md, the build workflow and the first step.
- **Stage 9**: 12 the testing release check.

13 and 14 were added on 2026-12-13, while stage 2 ran (the user: "Add the tickets"), after the
planned shards showed every full walk's readers sharing one shard; 15 the same day, so CI runs
can be "visualized and studied"; 16 on 2026-12-14 ("take CI pressure off of our pushes"),
putting the full-size walks on a nightly run main's schedule starts.

## Dependency graph

- 01 ← -
- 10 ← -
- 02 ← 01
- 09 ← 01, 10
- 05 ← 02
- 13 ← 02, 09
- 03 ← 02, 05, 13
- 07 ← 05
- 04 ← 03
- 06 ← 07
- 16 ← 06
- 14 ← 06, 13, 16
- 15 ← 13
- 08 ← 06, 07, 09, 14
- 11 ← 02, 03, 04, 10, 14, 15, 16
- 12 ← every other ticket

The critical path: 01 → 02 → 05 → 07 → 06 → 16 → 14 → 08 → 12, nine stages.

## Tickets

- [01 The test registry](issues/01-the-test-registry.md)
- [02 tools/run_tests.py: three levels, the shard planner, and the test map retired](issues/02-run-tests.md)
- [03 CI: the nightly workflow, the walk cache and the shard guard](issues/03-ci-nightly-cache-and-shards.md)
- [04 The export reads a CI record](issues/04-the-export-reads-a-ci-record.md)
- [05 One full walk per Workflow](issues/05-one-full-walk-per-workflow.md)
- [06 The README builds prepare's and explore's full walks](issues/06-the-readme-builds-the-full-walks.md)
- [07 Variants and resume runs on the small example](issues/07-variants-and-resume-runs-on-the-small-example.md)
- [08 The walk rule enforced](issues/08-the-walk-rule-enforced.md)
- [09 Copied checks as one test each](issues/09-copied-checks-as-one-test-each.md)
- [10 One hook dispatcher](issues/10-one-hook-dispatcher.md)
- [11 AGENTS.md, the build workflow and a session's first step](issues/11-agents-md-the-build-workflow-and-the-first-step.md)
- [12 The testing release check](issues/12-the-testing-release-check.md)
- [13 Per-model tests across shards](issues/13-per-model-tests-across-shards.md)
- [14 End to end split by Workflow](issues/14-end-to-end-split-by-workflow.md)
- [15 CI run history, kept and drawn](issues/15-ci-run-history.md)
- [16 Nightly from main, the full walks off the push](issues/16-nightly-from-main-full-walks-off-the-push.md)
- [17 Memory flat as rows grow, for every step](issues/17-memory-flat-as-rows-grow-for-every-step.md)
- [18 The scaling tests off CI](issues/18-scaling-tests-off-ci.md)

## Decisions so far

## Not yet specified

- **The worksteal trial** (03, carried by 12): `--dist worksteal` against `ShardScheduling`'s
  slowest-first order, on two CI runs of the same code. Not run: it needs a push of its own.
- **A walk group's queue in `job_minutes`** (from 12): where a group's walk-waiting files fill
  all four workers, the files behind them start only once the walk is built; `job_minutes`
  counts only the slowest file's wait and tests, so it planned the nightly's explore shard at
  17.5 minutes and CI took up to 23.9 (run 49473421809).

## Out of scope

- Raising the Toolbox's own speed or memory use (the testing map's Out of scope).
