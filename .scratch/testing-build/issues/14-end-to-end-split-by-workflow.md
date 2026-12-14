# End to end split by Workflow

Type: task
Status: open
Blocked by: 06, 13, 16

## What to build

The user, 2026-12-13: "Add the tickets". After [05](05-one-full-walk-per-workflow.md) and
[06](06-the-readme-builds-the-full-walks.md), every full walk's readers share one shard, since
`tests/toolbox/test_end_to_end.py` reads all seven walks, so a push that changes the Toolbox
builds all seven on one job. Split it into one file per Workflow
(`test_end_to_end_<workflow>.py`), each reading only its Workflow's walk and the prepare walk it
builds on, so each full walk's group goes to a shard of its own and the explore group holds only
prepare's walk and explore's. A check that reads across Workflows (effects on both Clean
datasets, a run comparing with another) goes in the file of the Workflow that reads the other,
reading both walks.

Every test keeps its assertion; the split moves tests, it doesn't change them.

## Files

- `tests/toolbox/test_end_to_end.py` (split, then removed), `tests/toolbox/test_end_to_end_*.py` (new)
- `tests/conftest.py`: `SLOW_FILES`
- `tools/test_registry.py`: the full walks' readers, if the registry names them
- `tests/repo/test_readme.py`, only where it imports from `test_end_to_end`

## Done when

- `run_tests.py plan` puts the full walk groups on separate shards, the slowest shard's estimate
  before and after in the Answer.
- The collected count is unchanged.
- The `code-review` skill has run with this ticket as its spec.

## Comments

- Maintainer, 2026-12-14: after 16 moved the full walks off the push, the user kept this ticket
  ("Keep the rule to make CI scale up for later runs"): split by Workflow, each full walk group
  shards on its own in the nightly run, so its time grows by a shard per Workflow, not one job's
  length. The plan's figures in the Answer read the nightly's shards.
