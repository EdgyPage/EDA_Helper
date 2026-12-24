# 82: A plain fit that beats the baseline overrules the Target gate

Type: task
Status: open
Blocked by: 80

## What to build

The user, 2026-12-23 ([D39](../decisions.md#d39---five-faults-found-while-planning-06-are-mended-in-05)).
The Target gate judges by a linear fit and the 25 nearest rows. A relation held only by two Predictors
together, among many that say nothing, can defeat both, and the search then stops for a Target that
explore's own plain fits already predict.

**Refuse only where the gate fails and no plain fit is shown to beat the baseline.** "Shown" is round 3's
rule: the paired Validation interval of the fit's gain over the baseline lies wholly above 0.

- Reuse `_judged_models_of`'s comparison. Make no new fit. At `rounds: gate` that function skips the
  comparison, so the gate needs it whatever the level.
- `rounds: off` still makes no check at all. A pinned model is treated as it is now.
- The gate's record keeps its two tests and p-values as they are, and gains which plain fit overruled it,
  with the gain and interval. The Report says so in place of saying that the search stopped.
- kNN's own check (54) shares the shuffle test and doesn't change.
- A **result change** ([D07](../decisions.md#d07---a-speed-up-should-move-no-number)): a Target the gate
  stopped can now be searched.

## What was measured

On the Toolbox's `target_gate_of` at `8b59d26`, a number Target driven only by a pair, 38 noise columns, a
third as many Validation rows as Training, boosting as the plain fit, fresh seeds:

| Target | Training rows | Gate keeps | Boosting beats the baseline | Refused though it does |
|---|---|---|---|---|
| A pair only | 1,200 | 7/30 | 20/30 | 14/30 |
| A pair only | 3,000 | 9/20 | 20/20 | 11/20 |
| Pure noise | 1,200 | 1/30 | 0/30 | 0/30 |

A wider run with other seeds agreed, and at 12,000 Training rows the gate kept all 80 samples. It is part 1
of `01-automl-best-practice.md` under `.scratch/eda-helper-v0.6/research/`, on branch `plan/v0.6`. This
narrows [27](27-verifying-the-noise-funnel.md)'s finding that the gate never refused a Target a default
model could predict: its Targets had main effects, or a pair among 2 noise columns.

**Not measured:** explore's own plain fits. There are more of them than the probe's one to three, and each
is another chance to pass on noise.

## Files

- The module that holds `_with_search`, `_target_gate_of` and `_judged_models_of` once 80 has split
  `steps_explore_models.py`; `eda_helper/target_gate.py`; the Report's writer of the gate's record.
- `tests/toolbox/test_target_gate.py` and `test_steps_explore_search.py`.
- `CONTEXT.md`'s Target gate entry, `docs/guide/target-gate.md` and the rebuilt guide, `CHANGES.md`.

## Done when

- Tests: a planted pair among noise is searched where a plain fit beats the baseline; pure noise is still
  refused; `off`, `gate` and a pinned model each behave as above; no fit is added (count them).
- **False passes are measured, not assumed.** On at least 100 small noise Targets with explore's default
  plain fits, state how often the gate or a plain fit lets noise through, with its interval. If its
  low end is above 0.05, correct for the number of plain fits compared, and measure again.
- The byte check's differences are each a Target the gate had stopped, or the record's new fields.
- The beginner reader has read the gate's wording, and its report is linked here.

`CHANGES.md` line:

- **A model that already predicts keeps the search going.** Explore no longer skips the search for a Target
  when one of its plain models is shown to beat the baseline, even if the first check finds no signal.

## Comments

- 2026-12-23, maintainer. The user said to build 82 to 86 in 0.5. 72 made the gate test twice with a Unit
  key, on a bounded sample: this rule comes after both tests fail. The plain fits it compares read
  every Training row their own caps allow, not the gate's sample; say so in the evidence.

- 2026-12-24, maintainer. 80 has landed: `_with_search` is in `steps_explore_search.py`,
  `_target_gate_of` in `steps_explore_search_gate.py`, `_judged_models_of` in
  `steps_explore_search_rounds.py`. Built beside 84, which owns `units.py` and effects.
