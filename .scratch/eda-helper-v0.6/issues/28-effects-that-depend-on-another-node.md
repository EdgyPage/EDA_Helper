# 28: Effects tests whether an effect depends on another Node

Type: task
Status: resolved
Blocked by: -

## What to build

[D18](../decisions.md#d18---effects-tests-every-pair-the-timing-allows-and-leads-with-the-users-graph). The design and its
evidence are [04's](../research/04-effects-that-depend-on-another-node.md).

- For each exposure, test every allowed modifier in one model that holds what the graph says to hold, with each
  number column's own effect free to bend. Test the change in effect steadily and by thirds of the modifier.
- **Allowed:** settled before the exposure, by 04's table. Never a column the exposure may change. Where the later
  column was offered as the modifier, swap the two.
- Every pair tried counts, in a family of its own for each Target, corrected by Benjamini-Hochberg. The Report gives the
  number tried and what could be detected.
- Finds are estimated again on Confirmation, and that figure leads.
- **Said:** the difference between groups' effects, with its interval. **Never said:** that changing the modifier would
  change the effect, or that no find means no dependence.
- Modifiers that go together are listed as one find.

## Files

`effects_models.py`, `steps_effects.py`, `graph.py` for what is allowed, `report_effects_targets.py`, tests, a guide
entry, `CONTEXT.md`, `CHANGES.md`.

## Done when

- Tests: a planted dependence is found and none is claimed on additive data; a column the exposure affects is refused.
- On 100 or more synthetic Studies with none planted, false claims are counted with their interval.
- Its cost by pairs tried is bounded by a scaling test. The beginner reader has read the change.

## Comments

- **Tests phase.** The seam is one new function, `effects_models.effect_dependences_of(table, graphs, *, targets,
  day_columns, node_times, level)`, which gives an `EffectDependence` for each pair (`node_times`: a column per Node with a
  time, a row per Unit): `tests/toolbox/test_effect_dependence.py`, with the 120 Studies' false claims (slow) and the scaling
  tests by pairs tried (20 to 40), by rows and of peak memory. The steps' tables (`DEPENDENCE_ID` in node_effects,
  `DEPENDENCE_CONFIRMATION_ID` in confirmation): `test_steps_effects_dependence.py`. The Report's words and
  `DEPENDENCE_ENTRY`, the guide entry's key: four tests in `test_report_effects.py`.
- **Tests phase, checked beforehand.** A throwaway version of 04's test (spline and 10 bins, HC3, steady and thirds
  together) found each planted dependence it was run on and claimed one in 6 of the 120 Studies. The day clusters,
  yes/no Target, three-level modifier and look-alike cases weren't run through it.
- **Tests phase, a limit of the method.** If the exposure follows both the modifier and another column, a dependence on
  the first leaves the second a look-alike. The synthetic orders avoid that, so no test covers it.
- **Outside Files.** Three tests that counted every claim or ledger entry of node_effects now count the effects' own, by
  Artifact id: in `test_steps_effects.py`, `test_steps_effects_segments.py` and `test_report_effects.py`.
- **Implement phase.** Built `effect_dependences_of` and `dependences_again_of` (Confirmation) on `ols_fit` and `glm_fit`,
  with `graph.adjustment_set_with` for what is held. False claims: 5 of 120 Studies (interval 0.018 to 0.094). Growth: 2.06
  times as the pairs double, 1.96 times as the rows do. Choices left open by the ticket: a yes/no Target is tested in
  percentage points, the scale the claim uses, not log-odds (9 of 120 null Studies claimed one); up to 1% of Units may run
  against the needed order (`units.SHARE_AGAINST_WARNED`); a category exposure isn't tested, and says so; groups need 30
  Units; modifiers whose groups correlate at 0.5 or more are one find; claims are made in `confirmation` only.
- **Implement phase, routine edits outside Files.** `eda_helper/guide.html` rebuilt for the new entry, a line of
  `docs/guide/total-effect-model.md` pointing to it, and `tests/file_seconds.json` measured for the two new test files.
- **Left undone, outside Files.** `report._adjustment_group` counts one family a Target, so where pairs were tested, a
  claim's "after Benjamini-Hochberg over N tests" counts the effects and the pairs together. The adjusted p-values are
  right. It needs `table:effect-dependence-` and `table:dependence-confirmation-` among its per-table prefixes.
- **Fix phase.** Only `node_effects` now carries each Node's times through the Unit table, and without copying the
  events: every step had carried them, which broke `test_memory_stays_flat_as_the_rows_grow` and put time columns in
  `graphs_and_units`'s table. To check: `test_steps_effects.py::test_memory_stays_flat_as_the_rows_grow` with `--full`,
  at its own sizes (4,000 and 16,000 Units).
- **Review fixes.** Fixed: a find made again on Confirmation names the modifiers listed with it (they had vanished from
  the Report), with a test; the Report writes out at most 20 finds and 20 pairs not tried, then cites the table; the
  dependence claims share `_claim_text` and `_claim_units_of` with the effects'; `_Pair` replaces the (node, column)
  tuples; `dependences_in` is now `dependences_found_in`, and four local names say what they hold; the guide says "Units".
- **Review findings declined.** `_Term` stays: a private two-method class of one module that no user meets, and it keeps
  a model of many terms from holding an array for each, which the peak-memory test bounds; whether it wants an ADR is the
  maintainer's, since `docs/adr/` is outside Files. The beginner reader is the workflow's next phase, not this one's.
- **Review findings left, outside Files.** `report._adjustment_group` (above) still prints the effects and the pairs as
  one count: `report.py` needs the two prefixes. `_detectable_difference_of` repeats `intervals.detectable_difference_of`
  but for the t distribution of day clusters: `intervals.py` needs a `days` argument, then the copy goes.
- **Wording phase.** The beginner reader's report is [reports/28-beginner-reader.md](../reports/28-beginner-reader.md),
  saved verbatim but for its two absolute paths. Fixed: R6, R8, F1, F2, F3, G1 to G4, G6, C1 to C4, R3's "hardest to
  read" and G7's 0.5 rule, now in the entry's main part. Left for the user, since each would change what a sentence
  claims or what is shown: R1, R2, R4, R5, R7, F4, G5, the 80% in R3, and its over-claims 1, 5 and 6. C5: internal
  functions here carry no examples. `eda_helper/guide.html` was rebuilt.
- **Fix phase, two scaling tests.** `test_the_check_scales_with_the_rows` (2.53 times) and
  `test_diagram_layout_scales_with_visible_edges_at_fixed_columns` (2.63, then 2.83 on one rerun) went over the 2.5 bound
  while other builds' tests loaded the machine. This ticket changes neither function they time. Run alone, three times each
  in turn with the base commit, both passed: 1.98 to 2.38 and 1.83 to 2.16 here, 2.02 to 2.19 and 1.57 to 2.22 at the
  base. No code or test changed.

### Rows for the one-function table

| Task | The one function |
|---|---|
| Whether each exposure's effect depends on each column settled before it | `effects_models.effect_dependences_of` (0.6's 28) |
| The dependences found, estimated again on other rows | `effects_models.dependences_again_of` (0.6's 28) |
| The pairs tried for a dependence, as a table | `effects_models.dependences_table_of` (0.6's 28) |
| The dependences found, read back from that table | `effects_models.dependences_found_in` (0.6's 28) |
| Whether a graph draws a path from one Node to another | `graph.comes_before` (0.6's 28) |
| Whether a Node reaches the Target's without passing through another Node | `graph.reaches_target_without` (0.6's 28) |
| What a model holds fixed to test an exposure's effect by a modifier | `graph.adjustment_set_with` (0.6's 28) |
