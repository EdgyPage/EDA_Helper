# The test registry

Type: task
Status: resolved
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

## Comments

- Tests phase: `tests/repo/test_test_registry.py` pins `tools/test_registry.py`'s public names (`WALKS` of rows with `workflow`, `size`, `kind`, `reason`, `builder` (repo-relative path); `sources_of(name)` as resolved Paths of the builder's test-module import closure; `NON_PYTHON_TESTS`; `LEVELS`, `walks_in(level)`, `LEFT_OUT_OF_STANDARD_FILES`/`_MARKS`; `CHART_MODULES`, `WORKFLOW_REPORTS`, `WORKFLOW_STEPS`, `GUIDE_ENTRIES`, `COPILOT_FILES`, `COPILOT_INDEXES` (release to Copilot file names)) and, through `walked_runs.copied_build(factory, name, build, into)` with no `sources`, its `ValueError` naming the name and `tools/test_registry.py` for an unregistered name and its cache key `name-fingerprint_of(sources_of(name))`; "every name built is registered" reads `ci_shards.walks_read` until 02/03 replace it.
- Implement phase: wrote `tools/test_registry.py` (a frozen `Walk` row per walk with a stated reason for each variant and planted one; `sources_of` walks the builder's imports through `toolbox_registry._imported` (the shared parser, still private: `tools/toolbox_registry.py` is outside Files, so making it public is left to the maintainer), finding each module in the importer's folder, then `tests/`; `NON_PYTHON_TESTS` maps each file to the tests that read it directly, not to every walk reader; `WORKFLOW_REPORTS`/`_STEPS` derive from `eda_helper.workflows.WORKFLOWS`; `GUIDE_ENTRIES` gathers today's per-file lists from test_designs, test_report_forecast, test_survival and test_text_features). `copied_build` lost its `sources` parameter, refuses an unregistered name and keys on `sources_of`; `explore_walks.SOURCES`/`BLANKET_SOURCES` are gone.
- Outside Files (caller updates for `copied_build`'s new signature): `tests/toolbox/test_comparing_runs_paired.py`, `tests/toolbox/test_report_explore_searched.py`; `tests/file_seconds.json` measured for the new test file.
- Review fixes: `unregistered` renamed `unregistered_message` (caller in `walked_runs.py`); the parser's second value named `_statement`; `Walk` refuses a size or kind outside the new `SIZES`/`KINDS`; `LEVELS` now derives from `SIZES_AT`, the one table `walks_in` reads, and an unknown level is refused by name, not a bare `KeyError`; `modules_imported_by` says it is a deliberate second reading of the imports.
- Declined (Standards 1, Spec "private parser"): `toolbox_registry._imported` stays private here, since `tools/toolbox_registry.py` is outside Files; making it public (and `test_toolbox_registry.py` with it) is left to the maintainer.
- Declined (Standards 3, Shotgun Surgery): naming each walk in `WALKS` and at its `copied_build` call is the ticket's design (the registry refuses an unregistered name), held by `test_every_walk_the_tests_build_is_registered`; `TODAY_S_WALKS` is the tests phase's frozen pin, which 05 to 08 update with their rows.
- Declined (Standards 4, test names `TODAY_S_WALKS`/`BUILT_IN_EXPLORE_WALKS`/`..._s_sources_...`): the tests phase's names, left as written; the "today" names say they are the walks before 05 to 08 reshape them, and those tickets rename them.
- Declined (Speculative Generality, Data Clumps): `LEVELS`, the `LEFT_OUT_OF_STANDARD_*` pair and the contract lists are this ticket's asked-for registry, read by 02 and 09, which may not change it; each pair is one level rule or one contract, kept side by side.
- Declined (Spec, thin checks on `GUIDE_ENTRIES`, `COPILOT_INDEXES`, `NON_PYTHON_TESTS`): no machine source holds these facts besides the per-test lists 09 replaces with them (`GUIDE_ENTRIES`, the indexes) and the tests' own reading (`NON_PYTHON_TESTS`); the test holds each to the files it names. `WORKFLOW_REPORTS`/`_STEPS` derive from `WORKFLOWS` so they can't drift, and the test checks each module exists.
- Declined (Spec, `sources_of` not searching `tests/repo`): pytest's pythonpath is `.`, `tools`, `tests`; `tests/repo` is reached only by a module's own folder, which `sources_of` searches first. The test's wider folder list is a looser second check, never a narrower one.
- Spec "walks rebuild once and every reader passes": left to the workflow's run of the files near the change after this phase.
