# The README builds prepare's and explore's full walks

Type: task
Status: open
Blocked by: 07
Full: yes
User-facing: yes

## What to build

From [T07](../../testing/issues/07-walks-and-shared-fixtures.md).

The full walks of prepare and explore are built by running the README tutorial's blocks, as
`tests/repo/test_readme.py` runs them today, so the tutorial can't drift from what is tested.
Where end to end's explore run differs from the tutorial's (two Targets, a declared hypothesis,
site as the Grouping column), the tutorial in `docs/main-readme.md` is brought in line, in its
own words and to `docs/agents/instruction-rules.md`. `test_readme.py` reads the shared walks and
builds none; its checks of what the README quotes, names and links hold as before.

## Files

- `docs/main-readme.md`, `tests/repo/test_readme.py`
- `tests/toolbox/explore_walks.py`, `tests/toolbox/test_end_to_end.py`
- `tools/test_registry.py`: the two walks' builder

## Done when

- The example Study is walked through prepare and explore at full size once per test session,
  by the tutorial's blocks.
- Every `test_readme.py` and `test_end_to_end.py` test passes.
- The beginner reader has run on the README's changed text, its report linked here.
- The `code-review` skill has run with this ticket as its spec.
