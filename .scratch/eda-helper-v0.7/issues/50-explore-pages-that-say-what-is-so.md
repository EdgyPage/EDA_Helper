# 50 · Explore's pages say only what is so

Type: task
Status: resolved
Blocked by: 39

From [the reading of 0.6's finished Reports](../../eda-helper-v0.6/reports/41-what-the-reading-found.md), "Explore's model pages" and "Explore's other pages". It changes how results are said and shown, and no fit, score or choice.

## What to build

**Check each against the code and a run first.** Four were checked by 0.6's maintainer and are marked ✓. One that isn't so is answered here and left.

1. ✓ **Calibration bands of tied chances.** `suite_models.calibration_curve_of` cuts rows into ten equal groups in sorted order, so rows with one chance fall in several bands by their order in the data. Rows with the same chance stay in one band. The baseline then has one. Its Replay copy too.
2. ✓ **A coefficient that couldn't be estimated** is printed as 0. Leave it empty, and say why in the same table.
3. ✓ **"Already combined"** compares columns and ignores the Target. Read the Target too.
4. **"Left out" of a column the chosen model reads.** Accepting a pruning Proposal only makes the pruned list. Say that.
5. **The worst Segment** on the Segments page and on Confirmation can be two different ones. Name which, and why, on both pages.
6. **"Few rows"** marks a Segment with a wide interval. Say what it measures.
7. **Interaction fits tried and dropped** are named, with why. The best list's caption says that fits with interactions aren't in it.
8. **Predicted against actual** shows the centres of cells: say so, with their width.
9. **Reliance "uncertain" on a coefficient of exactly 0,** and the baseline's skill against itself: rounding is 0.
10. "Above -0.001" for a small loss, "eligible" rows that the Split left out and not Prepare's check, a fill said of columns with nothing missing, condition 30 without its second test, the baseline as a picked model, and the slips of grammar and spacing.
11. **A number column beside its own log** in the partial correlations splits each link in two. Fit one of the pair, and say which.

"Improved" with no interval, for bins, is [26](26-alarms-with-nothing-behind-them.md)'s.

## Files

`suite_models.py` (its calibration and coefficients' tables alone), `steps_explore_model_details.py`, `report_explore*.py`, `collinearity.py`, `associations.py`, `wording.py`, `replay_functions.py`, tests, the guide, `CHANGES.md`. **Not** `search*.py` or `steps_explore_search*.py`: they are 40's.

## Done when

- Each numbered item is mended with a test, or answered here with what was found.
- No fit, score, rank or pick changes: `tools/byte_check.py` shows the differences, and each is one of these items.
- The beginner reader has read the changed sentences.

## Comments

- **Tests phase.** One or more tests an item, on made data, through the function that writes each sentence or table; all red
  for want of the behaviour but the guards (chances all different keep ten equal bands; the yes/no and category baselines, whose
  skill is 0 already; a table with every coefficient
  estimated says nothing of blanks). 1, `test_suite_models.py` (`calibration_curve_of`). 2, `test_steps_explore.py`
  (`_fit_tables_and_warnings_of`; the saved table must still rebuild a quantile fit). 3, 5, 11 and most of 10, the same file. 4,
  `test_report_run_log.py`. 6, `test_segments_detectable.py`. 7, `test_steps_explore_features.py` (`interaction_notes_of`) and
  `test_steps_explore.py` (the smallest lists' caption). 8, `test_charts_winner.py`. 9, `test_predictor_record.py` and
  `test_suite_models.py` (skill). The rest of 10, `test_report_explore.py` and `test_suite_models.py`.
- **Found by the tests phase.** 5: the Segments page's caution reads the first model *fitted* (`_segment_artifacts`,
  `next(iter(tables.values()))`), and Confirmation reads the Leaderboard's winner. 11: beside its own log, a column can stop the
  graph being fitted at all. 1: `replay_functions.py` holds no copy of the calibration curve that a search finds; check
  the Replay's other files before answering it.
- **Outside Files, needed:** `segments_detectable.py` and `docs/guide/detectable-difference.md` (6), `report_decided.py` (4),
  `charts_winner.py` (8), `predictor_record.py` (9), `winner_checks.py` or `report_explore_leaderboards.py` (10, "For X, Several"),
  `steps_explore_dataset.py` (11), and `steps_explore_segments.py`, `steps_explore_confirmation.py`,
  `steps_explore_interactions.py`, `steps_explore_model_sizes.py` and `steps_explore_pruning.py` (their sentences).
- **Expectation updated:** `test_segments_detectable.py`'s `MARK`, "few rows: …" to "wide interval: …" (6).
- **Implement phase.** All eleven are mended. Choices the ticket left open: 1, tied rows go to the band their middle row falls in,
  and no Replay file holds a copy (`replay_*.py`, `predict_*.py` and `model_weights.py` searched), so that half has nothing to
  mend. 2, only a coefficient of exactly 0 on a term the fit names as not estimated goes blank, so elastic net's own zeros stay, a
  saved quantile table still rebuilds its fit, and a Model card's table is blank too. 5, both pages name the Leaderboard winner's
  worst, the one Confirmation scores. 6, the column is still named `few_rows`. 9, rounding is judged against the model's
  largest fall. 11, a Target is kept before a Predictor, then the column as read before its transform.
- **Left as it is (10):** where the baseline is itself chosen, for a Segment say, Confirmation still writes its claim, whose skill
  is 0; only the sentence no longer lists it among the models picked.
- **Outside Files, edited:** the ones the tests phase listed; `winner_checks.py` (its two openings are named, for the page to
  lower); `interactions.py` (a Proposal's small loss with its digits, 10); `charts_findings.py` (a calibration curve's bins are of
  *about* equal rows, 1); the guide's calibration curve, detectable difference, quantile regression and Gaussian graphical model
  entries, with `guide.html` regenerated.
- **Review fixes.** A small loss in any claim's estimate or interval keeps its digits (10). A model tried with interactions and
  not kept is given its own reason: outranked, not fitted, or not scored; the models step saves which in the profile's
  `interaction_fits_unranked`, and a run made before this reads as outranked. A Model card names its unestimated terms
  (`unestimated`), so any other 0, such as elastic net's, is shown as 0; a card saved before this shows every 0. The
  duplicated tests, roundings and lower-casings the Standards review named are one function each, and `of_list` is
  `noun_of_list`.
- **Outside Files, edited for the review:** `report_claims.py` (every Workflow's estimates and intervals, 10), `model_cards.py`
  (the card's `unestimated`, 2) and `steps_explore_model_costs.py` (its lower-casing calls `wording.inside_sentence`).
- **Declined:** `refusals.py` keeps its own lower-casing, since `wording.py` imports it and the reverse would be a cycle.
- **Answered:** `CHANGES.md`'s `## 0.7.0` opens this build's section, as 0.6's was opened before its version was raised;
  `version.txt` stays 0.6.0 until the user raises it.
- **Still owed, not run when this was marked resolved:** `tools/byte_check.py` compares commits, so it runs on this commit.
- **Wording phase.** The beginner reader's report is [reports/50-beginner-reader.md](../reports/50-beginner-reader.md) (its
  absolute path written as `<user folder>`). Mended: 1, 2 (what the number is comes first, with its unit), 3 (the card's
  importances were off 0 by 7e-15, so its table reads them through the same rounding), 4 (the class is named too), 5, 6, 8
  (bins), 9, 10 (its columns hold the shares), 11, 12, 13 and 15. 7 is answered by its own sentence.
- **Left, from the reader:** 2, the explanation still repeats on each marked Segment's line, since the tests phase's
  `test_the_mark_says_it_measures_the_interval_s_width_never_few_rows` asks for it on each; 5, where the note stands;
  6, the Warnings text; 8, "n = 1", which counts the table's rows; 14, `copilot/15-a-lead.md`; and the sentences that claim
  too much, which are the user's.
- **Outside Files, edited for the wording:** `report_statements.py` (a Claim's numbers keep a small loss's digits, in every
  Workflow, and a small gain's on the interaction tests; 1), and `test_report_shared_topics.py` (its test).
- **Expectation updated:** `test_charts_distributions.py`'s tiny heatmap effect: its tooltip writes the estimate through
  `estimate_and_interval_texts`, so −0.0008 now keeps its digits there (10).

**Rows for the one-function table.**

| Task | Function (tickets) |
|---|---|
| A noun with the list of Predictors it is of ("pruned models", "models with interactions") | `wording.noun_of_list` (0.7's 50) |
| Words as they read inside a sentence, the first letter small | `wording.inside_sentence` (0.7's 50) |
| A measure that is only rounding, as exactly 0 | `suite_models.zero_where_rounding` (0.7's 50) |
| Permutation importances with rounding as 0 | `suite_models.importances_without_rounding` (0.7's 50) |
| Which 0s of a coefficients table stand for a term that couldn't be estimated | `suite_models.placeholder_zeros_of` (0.7's 50) |
| The Run file's combinations for a Target | `steps_explore_interactions.combinations_for` (0.7's 50) |
| The caption of a calibration curve's table | `steps_explore_model_details.calibration_caption_of` (0.7's 50) |
| Which Segment is the worst-looking, and by which model | `steps_explore_segments._worst_segment_sentence` (0.7's 50) |

- 2026-12-30, maintainer, **[the byte check](../../byte-check/accc2997-df985247.md):** 308 of 3,791 files differ, and each kind is one of the items. No leaderboard differs. The baseline's skill against itself goes from 9e-16 to 0, in its scores, its Replay and the Run log. The rest is calibration's bands, blanks, "wide interval", the number graph, cell widths, and words.
