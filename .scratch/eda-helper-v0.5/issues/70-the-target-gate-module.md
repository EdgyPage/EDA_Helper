# 70: The Target gate's test, one module

Type: task
Status: open
Blocked by: 50

## What to build

The part of [51](51-the-target-gate.md) that stands alone, split out by the maintainer on
2026-12-22 so it builds beside the search tickets: `eda_helper/target_gate.py`, which takes a
Target's Training and Validation design and values and returns the decision with D34's evidence:
the measure, the baseline's, the linear fit's and the nearest-neighbour fit's Validation scores,
the copies, how many did at least as well, p, the seed, and whether the check could run and why
not. 51's text and Comments state the statistic, the copies and the cases; the research code is
`gate.py` on `research/27-noise-funnel` (read it with `git show`). The module writes the sentences
D34 asks for, so the Report and the Run summary say them one way.
51 then only calls it before the search, adds the Run file's `rounds` and shows the result.

**No result change** ([D07](../decisions.md#d07---a-speed-up-should-move-no-number)): no
Workflow imports the module yet, so every Workflow is byte-equal by construction. The
module is deep: its callers name what they want kept or decided and read a frozen result with
its evidence; the matrices, tables and batches stay inside. Bound its memory by blocks, as
`tests/toolbox/performance.md` asks, and give it a scaling test. Reuse what the Toolbox has
(`shuffle_test`, `intervals.benjamini_hochberg_adjusted`, `collinearity`, `reduction`,
`units`) and no second way to do any of it.

## Files

- A new `eda_helper/target_gate.py`, registered in `tools/toolbox_registry.py`.
- `tests/toolbox/test_target_gate.py`: number, yes/no, many-class, integer, boolean, ordered and
  unordered Targets agree with simple direct calculations; ties count; whole Units move; a noise
  Target is refused and a planted one kept, an interaction-only one by the neighbour fit; the
  check says when it can't run; two fits and no refits; a seeded run repeats; its scaling test.
- The Statistics guide's entry "Target gate" and the rebuilt guide.
- `CONTEXT.md` if a word is new, 51's text (what is left there), and this ticket.

## Done when

- The tests pass and the byte check shows every Workflow byte-equal.
- The beginner reader has read the sentences and the guide entry, and its report is linked here.

## Comments
