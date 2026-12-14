# The walk rule enforced

Type: task
Status: resolved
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

## Comments

- Tests phase: `tests/repo/test_test_registry.py`'s "The walk rule (08)" block pins the seam `test_registry.walk_rule_breaks(walks) -> sequence of str` (one break per way a dict of `Walk`s breaks the rule, empty on `WALKS` as it stands): a second full or small own walk of one Workflow (one break naming both walks and the Workflow), a variant/planted walk with an empty or blank reason (its break names the walk, says "reason" and that it is the user's to approve), variants with reasons not counting against the one small walk; plus `test_the_registry_s_docstring_states_the_growth_rule` on the module docstring ("once per Workflow", "new walk needs a new Workflow", "small shared fixture", the user's OK).
- Implement phase: `tools/test_registry.py` gains `walk_rule_breaks(walks) -> tuple[str, ...]` (one break per Workflow and size with more than one own `walk`, naming the walks; one per reasonless `variant`/`planted` walk, saying to give it a reason and ask the user, whose to approve it is) and a module-docstring bullet stating the testing map's growth rule. Left open and chosen: breaks are a tuple, reason breaks first, then duplicate-walk breaks in `WALKS` order; the existing `test_each_walk_states_a_reason_exactly_when_it_is_a_variant_or_planted` still also holds reasons on `WALKS` (now partly overlapping the guard; a reviewer may fold it in).
- Review fixes: the older registry test is renamed `test_each_walk_names_a_workflow_and_an_own_walk_states_no_reason` and drops its variant/planted reason half, which `walk_rule_breaks` now holds; `walk_rule_breaks`'s docstring states its break order; `a_walk` says why it borrows the explore builder. Declined: a named constant for the `"walk"` kind, since every `WALKS` row and `KINDS` write the kinds as literal strings and one constant for one of three would be a second way to name them; the `(workflow, size)` key stays a local tuple, as a one-loop grouping needs no type.
