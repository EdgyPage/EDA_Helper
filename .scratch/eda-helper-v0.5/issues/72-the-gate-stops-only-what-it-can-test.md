# 72: The Target gate stops only what it can test, on a bounded sample

Type: task
Status: resolved
Blocked by: 51, 70

## What to build

Two faults 51's builder found and measured, fixed before anyone exports the gate. A **result
change** ([D07](../decisions.md#d07---a-speed-up-should-move-no-number)) only for Targets with a
Unit key and for more than 25,000 Training rows.

**1. A strong relation inside Units is stopped.** The gate's copies swap whole Units, each Unit's
rows in their order. Where every Unit holds the same Predictor rows, as in a balanced repeated
design, a swap lines each Target value up with an equal row, so the copies keep the relation and
score as well as the real rows. In `interaction_study` the baseline's loss is 10.08 and the
neighbour fit's 0.28, yet p = 0.41 and the search stops. The same happens in part wherever the
useful Predictor varies inside a Unit.

So with a Unit key the gate stops a Target only where two shuffles both fail to show evidence:

- **Units swapped**, as today: does the relation show between Units?
- **Rows shuffled inside each Unit**, every Unit keeping its own values: does it show within them?

Both read the same two fits and the same statistic, with 99 copies each from the run's seed, and
the search goes ahead where either p is at most 0.05. The first to pass settles it, so the second
is drawn only where the first fails or can't run. With one row a Unit there is nothing inside to
shuffle, and today's one test stands. Where only one of the two can run, it decides alone, and
the evidence says so. Where neither can, the search goes ahead, as today.

This errs toward searching: with a Unit key a Target with no relation passes up to about 1 time in
10, and more often where a Unit's rows follow each other in time. A wrong pass costs fits; a
wrong stop hides a lead. Say both rates where the gate's sentences and guide entry give 1 in 20.

**2. No bound on rows.** The neighbour search compares every Validation row with every Training
row. 51 measured 67.6 s at 160,000 Training rows, and projects near 1 GB of memory at 600,000
Training and 200,000 Validation rows. The gate reads the rows the search's first round of
successive halving reads (`halving.round_samples`: up to 25,000 Training rows and 50,000
Validation rows, whole Units kept together), a stated sample said in its evidence. It is still an
exact test on those rows, and up to 25,000 Training rows it is unchanged.

## Files

- `eda_helper/shuffle_test.py`: the within-Unit shuffle, beside `_order_drawer`, so every caller
  can ask for it; `can_reach_alpha` for both kinds.
- `eda_helper/target_gate.py`: the two shuffles, their evidence and sentences.
- `eda_helper/steps_explore_models.py`: `_target_gate_of` and `_target_gate_artifact` only.
- The Report writer of the gate's evidence, if its fields change.
- `tests/toolbox/test_shuffle_test.py`, `test_target_gate.py`, and in
  `test_steps_explore_search.py` only the gate's own tests. The scaling test of the gate.
- `docs/guide/target-gate.md`, the rebuilt guide, 51's line in `CHANGES.md`, and this ticket.

## Done when

- `interaction_study`'s Target passes. Noise Targets with a Unit key pass at most at the stated
  rate, measured on seeded small samples; without a Unit key nothing changes.
- A Target beyond 25,000 Training rows reads the sample and says so; its memory is bounded, by the
  scaling test's small sizes.
- The byte check against this ticket's base lists every difference.
- The beginner reader has read the new wording, and its report is linked here.

## Comments

- 2026-12-23, maintainer. From 51's reader too: say how large the gain was in the passed
  sentence, soften the guide's "A gain of 0.1 is ordinary for shuffled rows", say what
  time-ordered rows do to the test and what to do (set `rounds` to `off`, or read a pass with
  care), and give the example its Units case.
- Built beside the search tickets. Change nothing else in `steps_explore_models.py`.
- 2026-12-23, tests phase. The seams: `within_units=True` on `shuffle_test.run`,
  `shuffled_statistics`, `NullTable` and `can_reach_alpha` (`test_shuffle_test.py`);
  `target_gate_of` and its new fields `p_within`, `at_least_as_good_within` and `why_not_within`,
  both shuffles named by the Target (`test_target_gate.py`, sections "Units" and "The
  sentences"); `_target_gate_of` on `halving.round_samples`' first rows ("The rows the models
  step's check reads", and two scaling tests: `-m scaling -k step_s_check_holds`); and the gate's
  record in the models step (`test_steps_explore_search.py`). `p`, `at_least_as_good` and
  `why_not` stay the first shuffle's. A Target with one value in every Unit has nothing to
  shuffle inside, so that shuffle can't run; it is the only way neither can.
- 2026-12-23, a routine edit outside Files: `test_report_explore.py`'s case of a Target the gate
  can't check now has one Target value a Unit, since two Units alone can be shuffled inside.
- 2026-12-23, implement phase. Built as written. Choices left open: `TargetGate` also holds
  `by_unit` and the rows read and offered (`training_rows`, `validation_rows`,
  `training_offered`, `validation_offered`), and `target_gate_of` takes `offered`, so the
  sentences can name the sample; the record's `n` is the Validation rows read; where swaps can't
  run the chance-pass rate said is 1 in 20, since one shuffle has a try. Rebuilt
  `eda_helper/guide.html`.
- 2026-12-23, fix phase. In `test_steps_explore_search.py`, outside the gate's own tests, two
  tests of the kernel draw now set `rounds` to `off`: in one the gate reads a 600-row first round
  and finds no relation there, and in the other its sample sentence says "memory", which the
  test asserts absent from the path.
- 2026-12-23, review fixes. Fixed: the evidence of a pass now says where only the swap of Units
  could run (a new test holds it); Unit codes come from `unit_codes_of`; the names,
  `_is_by_unit`, the `_Scoring` record, and `training_offered` and `validation_offered` in place
  of the pair `offered`. Open or declined:
  - Open: a pass on the swap alone still says "up to about 1 Target in 10", where 1 in 20 is the
    closer rate. The tests phase's
    `test_with_a_unit_key_a_pass_gives_both_rates_at_which_no_relation_passes` asserts 1 in 10,
    and not 1 in 20, on such a Target (`_relation_between_units_only`), and this phase did not
    change that test. To fix both, give that test Units whose rows differ in Target, and count one
    try in `_chance_pass_sentence` where `why_not_within` is set.
  - Declined: one record for each shuffle's outcome. The flat fields are the seam the tests phase
    set and the gate's saved record.
  - Left to the finish phase: the scaling tests' result, the byte check and the beginner reader.
- 2026-12-23, wording phase: the beginner reader's report is
  [reports/72-beginner-reader.md](../reports/72-beginner-reader.md), saved verbatim but for its
  worktree path, written `<user folder>`. Fixed: the evidence says what each shuffle asks (stop
  2), that the inside shuffle was not made where the swap passed (4), both kinds by name (11) and
  the gain as one over the baseline's score (12); the guide's machines example (3), its sample
  paragraph on Units left out (5, in part), its two models against two kinds of shuffle (7) and
  "never shuffled freely" (8); the `TargetGate` docstring (10); `CHANGES.md` (13). Rebuilt
  `eda_helper/guide.html`. Left, since a fix changes a claim, needs a new count or is outside
  Files: stops 1, 5 (how many Units were left out), 6 and 9, and the four overclaims.
- 2026-12-23, finish phase. The gate's two changed scaling tests pass
  (`test_target_gate.py --full -m scaling -k step_s_check_holds`). The gate's other scaling tests
  were not rerun.
- 2026-12-23, finish phase. The build is `c11c4d7`. The byte check of `dfa7e37` against `c11c4d7`
  ([result](../../byte-check/dfa7e37-c11c4d7.md)) differs in 8 of 3000 files, all in the searched
  explore run: the three Targets' `target-gate` records, each in the run and in its Report's
  packet, and the two Report pages that carry the gate's sentences (`library.html` and
  `model_selection.html`). No model, score or search file differs. The check shows only each
  file's first difference. The other Workflows match.
- 2026-12-23, still open, for the maintainer: the 1 in 10 rate said where only the swap of Units
  could run (review fixes, above), and the reader's stops 1, 5, 6 and 9 and four overclaims.
