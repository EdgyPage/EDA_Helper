# The walk rule enforced

Type: task
Status: open
Blocked by: 06, 07, 09, 14

## What to build

From [T06](../../testing/issues/06-the-test-architecture.md).

The registry's guard, once the walks are reshaped: at most one `small` and one `full` walk per
Workflow; every `variant` and `planted` row carries a reason; a new row of either kind is the
user's to approve, which the repo test's message says. The growth rule as the testing map's
Notes state it is written into the registry's docstring, the one place a builder adding a walk
reads.

## Files

- `tools/test_registry.py`, `tests/repo/test_test_registry.py`

## Done when

- The guard fails on a second full walk for one Workflow and on a reasonless variant, each with a
  test, and passes on the registry as it stands.
- The `code-review` skill has run with this ticket as its spec.
