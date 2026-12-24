# 82: A plain fit that beats the baseline overrules the Target gate

Type: task
Status: resolved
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

- 2026-12-24, tests phase. Tests in `test_target_gate.py` ("A plain fit that overrules the gate") and
  `test_steps_explore_search.py` ("A plain fit that beats the baseline overrules the Target gate") test
  through `TargetGate`, `stopped_searches_text`, the models step (`searched`) and
  `report_explore.model_selection`. They name the record's new fields: `overruled_by` (the fit's name, ""
  where none), `overruled_gain`, `overruled_low`, `overruled_high`. At `gate` round 3 still drops no model.
  The gain is in the leaderboard's ranking score (AUC for a yes/no Target), not the gate's Brier score, so
  the sentence must say which. Passing already, as guards: no added fit for refused noise, and no check
  where every model is pinned. Left to the build: the false-pass measurement on 100 noise Targets.

- 2026-12-24, implement phase. `_gate_after_plain_fits` (`steps_explore_search_rounds.py`) reuses
  `_judged_models_of` on the plain fits already made, only where the gate fails, at every level but `off`.
  The fit with the largest gain is named. False passes, explore's default plain fits, 8 noise Predictors,
  400 Training and 400 Validation rows, one row a Unit, full resamples. At the run's own 95% intervals the
  gate or a plain fit passed 35 of 420 (8.3%, Wilson 95% interval 6.1% to 11.4%; number 16/210, yes/no
  19/210), its low end above 0.05, so the ticket's correction applies: each interval is now at
  1 - (1 - level) / plain fits compared (Bonferroni; every plain fit counted). Measured again on fresh seeds
  through the built code: 32 of 630 (5.1%, 3.6% to 7.1%; number 6/210, yes/no 16/210, three classes
  10/210), against 29 of 630 (4.6%) for the gate alone. Not measured with shared Units, where the gate
  alone can pass up to about 1 in 10. The pair's power was not measured again at the corrected level.
  Three more record fields than the tests name: `plain_fits` and `plain_fit_level` (a failed gate says how
  many fits it compared, at what level) and `overruled_measure` ("AUC", "log loss", or "" where it is the
  gate's own measure). A refused Target can still show a plain model as kept by round 3, at the run's level.
  Outside Files, left undone: `run_plan.py`'s `_search_rounds_note` and `docs/guide/guided-search.md`'s
  `"gate"` line still say the search stops where the two simple models show nothing.

- 2026-12-24, maintainer, from the 0.6 planning session's runs with explore's own plain fits, which I
  haven't rerun (branch `plan/v0.6`, `06-planted-interactions-across-nodes.md`). Of 40 small planted
  Studies (1,200 Training rows, a pair among 24 Predictors, heavy or skewed noise) the gate wrongly
  refused 32, and this rule let 12 of them go on. Of 40 pure-noise Studies it let through none that the
  gate refused. So the rule rescues some of what the gate wrongly stops, not all. `CHANGES.md`, the guide, the glossary
  and the Report may not suggest that a Target which can be predicted is no longer stopped: say that
  a stop can still be wrong, above all for a pair of Predictors on few rows, and how to search anyway.
  The false-pass measurement in Done when is still this ticket's to make.

- 2026-12-24, review fixes. Fixed: the names (`_overruled_gate_of` is now `_gate_after_plain_fits`), one
  lookup from ranking measure to its meaning, the guide's split paragraph, the ruled-out section's sentence,
  and a refused, sampled Target now says that the plain fits read other rows (one new test). As the
  maintainer's last comment asks, the Report, guide, `CHANGES.md` and glossary say a stop can still be wrong,
  above all for a pair on few rows. The `CHANGES.md` line keeps its two sentences and gains that one.
  - Cost of the comparison: no fit, one paired bootstrap for each plain fit compared, only after a failed
    gate. On nine noise Targets (400 Training and 400 Validation rows, default plain fits, a loaded machine)
    it took 1.4 to 1.6 s for a number Target (4 fits) and 0.6 to 0.7 s for a class Target (3 fits), of 2 to
    6 s for the models step up to there. Larger rows weren't timed.
  - Declined, the comparison made again at round 3 (`one`, `shrink`): round 3 needs the run's own level and,
    after an overruled gate, judges the searched fits too. Sharing the draws would tie the two together to
    save the time above.
  - Declined, grouping the `overruled_*` fields: the record is flat JSON, and the tests name them.
  - Not fixed, outside Files, for the maintainer: `run_plan.py` (`_search_rounds_note`), `dashboard.py` and
    `notebooks.py` (`rounds`), `run_file.py` (`rounds`) and `docs/guide/guided-search.md` (`"gate"`) still say
    the search stops wherever the two simple models show nothing.
  - Still open for the finish phase: the byte check and its version item, and the beginner reader's report.

- 2026-12-24, wording phase. The beginner reader's report is
  [reports/82-beginner-reader.md](../reports/82-beginner-reader.md), verbatim but for its worktree path,
  written with `<user folder>` since git holds no local path. Fixed: the stopped paragraph explains the
  interval's level and "best one" (stop 1); the overruled one says which way a gain runs and that the two
  gains aren't to be compared (4), names the two simple models (5) and gives the sample before the plain
  fits' rows (9); both say what a plain fit is (6); the guide explains "paired" and the level (7); "neither
  simple model" and the pair (8); `CHANGES.md` names the Target gate (10); the docstring (11).
  Left for the user, as they change a claim, a record or a file outside Files: the gains of the plain fits
  that didn't pass (1), the `rounds` texts (2), what a stop means in the guide (3), the glossary's Plain fit
  (6) and the sentences the report says claim too much.

- 2026-12-24, finish phase. The build is 8ec6be2. The [byte check](../../byte-check/2d6a147-8ec6be2.md) finds
  8 of 2,962 files that differ, all in the searched explore run: six copies of the gate's records, which gain
  only the new fields, and the two pages with the stopped paragraph for `priority`, in the new wording. No
  p-value or score moved, and no Target changed from stopped to searched (3 plain fits compared for
  `priority`, none shown to beat the baseline), so the tests, not this check, show the result change. The two
  commits were built apart with the tool's `build` and then `compare`, since `check` outran a 10-minute limit
  on a busy machine.
- For the user: whether this result change moves the Toolbox version, and the beginner reader's stops left above.
