# The test registry

Type: task
Status: open
Blocked by: -

## What to build

From [T06](../../testing/issues/06-the-test-architecture.md) and
[T07](../../testing/issues/07-walks-and-shared-fixtures.md).

`tools/test_registry.py`, the one place the test facts live, reusing
`tools/toolbox_registry.py`'s import parser rather than a second one:

- **The walks**: each one `walked_runs.copied_build` builds, by name, with its Workflow, its size
  (`small` or `full`), its kind (`walk`, `variant` or `planted`) and, for a variant or planted
  Study, its reason. Register today's twelve as they are; 05 to 08 reshape them.
- **Each walk's `sources` from its import closure**: the test modules its builder imports,
  directly or through others, replacing `explore_walks.py`'s hand-kept `SOURCES` and
  `BLANKET_SOURCES` (research 02 found `test_run_plan.py` missing from one).
- **`copied_build` refuses a name the registry doesn't hold**, saying where to register it.
- **The mapping from non-Python Toolbox files to their tests** (`dashboard.html`, `guide.html`,
  `rules.json` and the rest research 03 lists), for `near` to read in 02.
- **The level rules** 02's `near`, `standard` and `full` read, as T06 states them.
- **The contract lists** 09's parametrized tests read ([T08](../../testing/issues/08-which-tests-go.md)):
  the chart modules, the Workflows' Reports, the methods with guide entries, the Copilot files,
  the Workflows' steps, the releases' Copilot indexes, each checked against what it covers.

This ticket writes the whole registry, so the stage-2 tickets that read it never change it
at once; 05, 07 and 06 change only their walks' rows, in that order, and 08 adds the guard.

## Files

- `tools/test_registry.py` (new)
- `tests/toolbox/walked_runs.py`, `tests/toolbox/explore_walks.py`
- `tests/repo/test_test_registry.py` (new): every `copied_build` name is registered; each walk's
  sources are its import closure; every non-Python Toolbox file is mapped; each contract list covers what it names.
- `tests/repo/test_toolbox_registry.py`, only if the shared parser's interface moves

## Done when

- The registry holds every walk and every non-Python Toolbox file, and its repo test passes.
- A walk built under an unregistered name is refused, with a test.
- Every walk's fingerprint reads its import closure; the walks rebuild once and every test
  reading them passes.
- The `code-review` skill has run with this ticket as its spec.
