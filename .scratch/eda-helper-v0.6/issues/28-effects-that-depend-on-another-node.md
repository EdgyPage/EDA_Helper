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
- **2026-12-24, finish phase, the reader's stops left open.** `report.py`, `intervals.py` and the effects Report files were
  opened for it by the maintainer's word.
  - R2: `report._adjustment_group` counts each pairs table and each table of finds made again as a family of its own. Tests
    read the count from the page and match it with the ledger's own adjusted p-values.
  - R1: a find is a `Finding`, as the estimates are, right after the average effect it splits and within the overview's 5.
    It gives the Training and Validation figure, then what the rows set aside gave, as every finding does, with the
    limitation that a picked find looks too large. The average effect points to the find on the overview and on both pages.
    The line on few findings no longer shows in the reader's run, which now has 3.
  - R7: a find takes the average effects' own rule (`verdict_of`: the interval of the change from the earlier figure holds
    0) and words. The rule applies because both figures compare the same two groups over the same step on different Units.
    Its table gains `change_from_earlier`, `change_low`, `change_high` and `verdict`.
  - R5: naming the columns held fixed inside the claim broke `test_modifiers_that_go_together_are_listed_as_one_find`, so
    the claim says "the columns the graph calls for" and the Report names them in the line under it.
  - `_detectable_difference_of` is gone: `intervals.detectable_difference_of` takes `days`. `standard_error_of`, now public
    there, also replaces `effects_models._standard_error_from`.
  - The size test on the Report modules asked for a split: `report_effects_dependences.py` holds the words on dependences,
    `report_effects_findings.py` what leads the Report, and four small readers of a table's cells moved to
    `report_effects_read.py`. Outside Files: their two rows in `tools/toolbox_registry.py`, and three references in
    `test_report_effects.py` to `_dependences_html` and `PAIRS_SHOWN` at their new place.
  - Tests: `near ecea56e1` ran through once with 2 failures, both `test_standard.py`'s style rules on this phase's lines (a
    comprehension with two loops, two lines a character too long). Both were fixed, and that file, the registry's and the
    dependence tests of `test_report_effects.py` then passed; `near` wasn't run whole again. The beginner reader hasn't read
    the new wording.
  - Left, a limit: `detectable` is for a test of the two groups alone. The pair's own test asks about every group at once,
    so with 4 pairs it would find that difference about 64% of the time for a number modifier (3 directions) and 80% for a
    two-level one. The Report and the guide now say which test the 80% is of; the figure itself is unchanged.
  - Left, not this ticket's: `few_findings_text` ("Only 2 of this run's results came with both a number and its interval")
    is every Workflow's line. It still shows on an effects run with 1 or 2 findings, though its tables hold more figures
    with intervals (pairs without a find, named Segments).

  | Stop | Before | After |
  |---|---|---|
  | R1, average effect | (nothing) | This is one figure for every Unit. On the Training and Validation parts, the change was found to differ by grade: see "Where an effect depends on another column", on the Effect estimation page. |
  | R1, overview | (nothing) | ... the change in scrap with temperature (Node "oven") from −0.6704 to 0.6578, its 25th to 75th percentile, with grade = B minus with grade = A (1.321 minus −0.068), on the Training and Validation parts: higher, at 1.388 (95% interval 1.303 to 1.474). Held up on the rows set aside for checking: 1.372 (95% interval 1.194 to 1.551). |
  | R2 | over 5 tests; over 2 tests | over 1 test; over 1 test |
  | R3 | In the pair with the least precise estimate, a difference between two groups smaller than 0.3166 could have been missed, so not finding one doesn't mean there is none. | The least precise estimate was for temperature by moisture. There, a test of only the two groups compared would find a true difference of 0.3166 (in scrap's own units) 80% of the time. One smaller than 0.3166 could have been missed more often, so not finding one doesn't mean there is none. |
  | R3, table caption | A true difference smaller than the one in the column detectable could have been missed. | A test of those two groups alone would find a true difference of the size in the column detectable 80% of the time, and a smaller one less often. |
  | R4 | (the pairs without a find weren't named) | No dependence was found for temperature by moisture, temperature by speed and wrap by temperature. |
  | R4, not tried | (Under causal-graph-1.) | (Under causal-graph-1.) The other way round, wrap by temperature, was tried. |
  | R5 | on the Confirmation part, moving temperature from −0.6704 to 0.6578, its 25th to 75th percentile in the earlier estimate, with its adjustment set held fixed, changes scrap by 1.11 with grade = B and by −0.26 with grade = A, a difference of 1.37 (...) | on the Confirmation part, scrap changes by 1.11 with grade = B and by −0.26 with grade = A, a difference of 1.37 (...), as temperature goes from −0.6704 to 0.6578, its 25th to 75th percentile on the Training and Validation parts, with the columns the graph calls for held fixed. Under it: Held fixed for temperature by grade: grade and moisture. |
  | R7 | (no verdict) | It is consistent with the earlier estimate on the Confirmation part: the two differ by −0.02 (95% interval −0.21 to 0.18), within what chance alone gives with this many Units in each part. |
  | F4 | Does grade act on scrap itself, or go with something not drawn? | The same, then: For the first, draw an arrow from "supplier" to "inspection" in the next version of the graph. For the second, add what it goes with as a Node, even one that can't be measured. |
  | G5, Report | (nothing) | A find can be a look-alike. Where an exposure goes with two columns and its effect depends on one of them, the other can be found too. |
  | G5, guide | among the assumptions | under "What it can't tell you" |
  | Over-claim 1 | This says that the change differs between these groups. It doesn't say that changing grade would change it | This doesn't say that changing grade would change these figures |
  | Over-claim 5 | Of the 4 pairs tried on scrap, 1 showed a dependence | If the drawn graph is right and complete, 1 of the 4 pairs tried on scrap showed a dependence (its size is in the claim below) |
  | Over-claim 6, guide | Two groups' effects differ with about twice the standard error of the one figure for every Unit | For two groups of about the same size and spread, the difference between their effects has about twice the standard error of the one figure for every Unit ... Where one group is much smaller, it takes more. |
- **2026-12-25, the maintainer's answers to the finish phase's open points.** The overview's order of figures and the "Only N
  of this run's results" line stay as they are. The detectable difference is worked out anew, which replaces the limit and
  the R3 wording above.
  - `detectable` is now read from the pair's own test: the difference its joint test, judged at 5% over the number of pairs
    (the strictest level Benjamini-Hochberg sets), finds at least 80% of the time. `intervals.detectable_difference_of`
    takes `directions` and reads the noncentral chi-square, or the F by day. The other groups are taken where the test sees
    them least: about halfway between the two, with the effect the same all through each group. The guide says so.
  - Simulation, `test_the_detectable_difference_is_found_80_percent_of_the_time` (slow): 400 Studies of 2,000 orders for each
    modifier, 3 pairs tried in each, with the stated difference planted. Found by grade (two levels) in
    326, 0.815 (95% interval 0.774 to 0.850); by moisture (a number, by thirds) in 325, 0.812 (0.771 to 0.848). On the old
    figure the moisture case failed, its interval's upper end at 0.683.
  - Tests at 1cc99ea7: `standard` whole passed, with 3 skips for what this machine can't do or wasn't asked to. With
    `--full -n 0`, all passed at the first run: `test_effect_dependence.py`'s slow tests (false claims 5 of 120, 0.042,
    interval 0.018 to 0.094; growth 2.11 times as the pairs double and 1.97 as the rows do, bound 2.5; peak memory flat),
    `test_effects_models.py`'s scaling test (1.57 times), `test_steps_effects.py::test_memory_stays_flat_as_the_rows_grow`
    and `test_end_to_end_effects.py`. `test_memory_budget.py` can't run on Windows, so it is CI's.

  | Where | Before | After |
  |---|---|---|
  | Report | The least precise estimate was for temperature by moisture. There, a test of only the two groups compared would find a true difference of 0.3166 (in scrap's own units) 80% of the time. One smaller than 0.3166 could have been missed more often, ... | The pair that needs the largest difference to be found is temperature by moisture. A true difference of 0.3652 (in scrap's own units) between the two groups compared would be found at least 80% of the time. One smaller than 0.3652 could have been missed more often, so not finding one doesn't mean there is none. |
  | Table caption | A test of those two groups alone would find a true difference of the size in the column detectable 80% of the time, and a smaller one less often. | The column detectable is the true difference between those two groups that the pair's test would find at least 80% of the time, and a smaller one could be missed more often. |
  | Guide | The pair's own test asks about every group at once, so ... it can find a difference of that size less than 80% of the time. | With three groups or more, the figure assumes the pattern hardest to find: the other groups' effects lie about halfway between the two, and the effect is the same all through each group. |

- 2026-12-25, maintainer. The [byte check](../../byte-check/ecea56e1-b7bb2133.md) finds 7 of 2,966 files different, all of
  the effects run and each from the new tables and their section. No published number moved.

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
| Whether an estimate made again agrees with the earlier one | `effects_models.verdict_of` (0.6's 28) |
| The standard error behind an interval, normal or clustered by day | `intervals.standard_error_of` (0.6's 28) |
