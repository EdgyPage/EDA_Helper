# 30: Offer a reduced Predictor list to kNN

Type: task
Status: resolved
Blocked by: 15, 27, 60, 71

## What to build

[D19](../decisions.md#d19---the-reduction-and-stop-rules-are-verified-before-any-ships),
[D24](../decisions.md#d24---which-rules-now). The reduction procedure that
[15](15-verifying-the-reduction-procedure.md) verified, with its changes
([findings](../research/15-reduction-procedure.md)), for kNN in explore's search. A **result
change** ([D07](../decisions.md#d07---a-speed-up-should-move-no-number)): kNN's
Predictors, scores and pick can move, so it is stated where the result is read and in
`CHANGES.md`, and it opens the version item for 0.5.0 (D01).

Steps 1 to 3 are built by [71](71-the-reduced-neighbour-space.md):
`reduction.fit_neighbour_space` fits the space and holds d, both contrasts, q and k. This ticket
builds step 4, the saved fit's use of the space, and what the card says.

`fit_knn` builds the same design its own way (`_design_of(..., constant=False)`, then
`StandardScaler`). Make `fit_neighbour_space` the one maker of what kNN reads, the full design
included, or say in this ticket why both stay. The space takes row positions in pandas columns,
while `ModelRows` holds level codes. A design past the fit memory limit (over about 1,448
columns) is refused by `fit_neighbour_space`: catch that before the search, so kNN still
has its full list.

On each Target, before kNN is fitted, on the design kNN reads (standardized, one-hot, q
columns), fitted on the Training rows only:

1. **Measure** on a seeded sample of at most 5,000 Training rows: TwoNN's intrinsic
   dimension d (each row's second-nearest over nearest distance, by maximum likelihood) and
   the median relative contrast RC, (D_max - D_min) / D_min over 200 sampled rows.
2. **As is** where q <= 15: kNN reads the design unchanged.
3. **Otherwise reduce:** PCA on the Training rows, keeping k = ceil(d) components, capped
   by the Toolbox's 90% variance count (`RETAINED_VARIANCE_SHARE`). No parallel analysis:
   it over-counts one-hot designs (15: 5 to 13 for a planted 3). RC is measured again on the
   k standardized scores, as kNN reads them.
4. **Compare the lists.** Offer the reduced space alongside the full design and the other
   distinct lists in kNN's search. Apply D28 through 60: keep the full list unless the
   paired Validation interval shows the best alternative is better. Keep the fitted
   transformation with a chosen fit so later steps and predictions use the same space.
   Report d and RC as descriptions. Neither disqualifies a fit. Ticket 54 owns refusal.

Not in this ticket: the report's step 6 (pruning by boosting's importance), which 15
rejected; the report's step 8 (the kernel SVM's `gamma` from the reduced space), which 15
didn't test; or a decision about whether kNN beats chance.

## Files

- `eda_helper/reduction.py`, only where offering `fit_neighbour_space`'s space needs it.
- `eda_helper/steps_explore_models.py` and `eda_helper/search.py`: kNN's reduced list
  and the comparison in step 4.
- `eda_helper/suite_models.py`, only where kNN's fit reads the reduced scores.
- The Model card and Run summary writers that state the result change.
- `tests/toolbox/test_steps_explore_search.py` (71's `test_reduction.py` holds the
  procedure's own tests on planted data). Check that Validation and prediction on new rows reproduce the Training transformation.
- The Statistics guide: entries for the intrinsic dimension (TwoNN) and the relative contrast,
  which 71 added and this ticket first shows a user, and kNN's entry if it names its Predictors.
- `CHANGES.md` (the line below) and this ticket.

## Done when

- The search's tests pass on planted data like 15's scenarios (a) to (d), at a few
  thousand rows.
- The byte check runs against this ticket's base. Every Workflow without kNN in its search
  is byte-equal. Each difference is in kNN's Predictor choices, scores, pick or evidence, and the
  ticket lists them.
- The Model card states kNN's space (as is, or k components of q, with d and RC). The Run
  summary names the change.
- `CHANGES.md` carries the line below. The version item for 0.5.0 is opened for the user.
- The beginner reader has read the new wording, and its report is linked here.

`CHANGES.md` line:

- **kNN reads fewer columns where the data allows.** Before fitting k-nearest neighbours,
  explore measures how many dimensions the rows really span. On wide data, kNN is offered
  that many principal components in place of every column. It keeps them only where its
  Validation score is clearly better. The Model card describes the space used. kNN's
  scores and pick can differ from 0.4's.

## Comments
- 2026-12-20, maintainer: the refusal becomes 27's shuffle test (D25), a Proposal: refuse kNN where its neighbour table doesn't predict the Target better than 95 of 99 seeded shuffles of it. The contrast is reported, no longer a gate. Waits on 27.
- 2026-12-20, maintainer, from D26 and D27: rewritten when 27 reports. The reduced space becomes one of kNN's competing Predictor lists, measured on Validation like the others (with the q <= 15 'as is' list and the full list), not a special path; the refusal is 27's shuffle test. Don't build from this text until then.
- 2026-12-20, maintainer, from 27: the refusal now lives in 54 (on the shuffle-test module, 50). Rewrite this ticket to the reduction alone: kNN's reduced space as one of its competing lists (D26, D28), measured on Validation beside the full list.

- 2026-12-22, maintainer: [71](71-the-reduced-neighbour-space.md) builds steps 1 to 3 (the measures and the fitted space). This ticket keeps the rest.

- 2026-12-23, maintainer. Built beside 52, which owns the predictors stage's options and their
  deduplication for the stand-in models. Keep kNN's own comparison apart from those, in
  functions of its own, and leave the stand-ins' options alone.
- 2026-12-23, tests phase: `tests/toolbox/test_steps_explore_search.py`'s section "kNN's own
  Predictor lists" (12 tests, all failing now) and the "reduced neighbours" study of
  `test_each_card_s_design_and_refit_...` (passes now, a guard once kNN is reduced) test the
  models step (`steps_explore_models.models`) on planted data like 15's (a) to (d). Names they
  pin: the list is called `reduced` in a kNN candidate's `stage_choices["predictors"]` (so on the
  Leaderboard too) and never joins the predictors stage's options; kNN's list is chosen before
  the halving, by kNN's own scores, not a stand-in's; its reason is one entry naming kNN in the
  search profile's `comparisons` ("was shown better" or "was not shown better"), only where
  another list than "full" scores best, and the searched card's `list_choice` holds it, without
  the stand-in sentence. Every kNN card, the plain fit's too, has `neighbour_space`
  (`intrinsic_dimension`, `contrast`, `reduced_contrast`, `design_columns`, `kept_components`,
  the last None and the reduced contrast None as is), equal to `fit_neighbour_space` on the fit's
  Predictors and Training rows at the rows' seed. The page says "k principal components" or "as
  is", "q columns", "intrinsic dimension" and "relative contrast". Past the fit memory limit kNN
  keeps "full" and the search path says "fit memory limit". The guide's entries are
  `intrinsic-dimension` and `relative-contrast`. Left to the builder, untested: a card with the
  search "off", fitting two equal lists once, pinning `reduced`, and the comparison's own
  Checkpoint (the resume test only checks that the candidates come out equal).
- 2026-12-23, implement phase: `reduction.fit_neighbour_space` is now the one maker of what kNN reads, the full design too (`reduce=False`); `ModelRows.reduce_neighbours` asks for the components and `FittedModel.neighbour_space` keeps the space with the fit. kNN's comparison is a stage of its own in `search.run_search` (`knn_predictors`, after the stand-ins' stages, with its own Checkpoints and 60's paired rule), and its runner-up list is the runner-up there, not its stand-in's. Choices made: the space is fitted on the Training rows kNN keeps (its own stated sample, at most its `rows` setting), as its scaling was, not on all Training rows; with class balancing those include the added rows; equal lists are offered once; at 15 columns or fewer `reduced` isn't offered; the comparison's few fits aren't taken off the budget, so no other model's candidates move; `suite.pin` can't name `reduced` (that is `run_file.py`'s list); a kNN fit that 0.4 saved still predicts, for the paired difference between runs. The page's stages table leaves kNN's stage out: its reasons are with the other comparisons. Both new guide entries say "Source checked: no", since their papers weren't read here.
- Outside Files: `eda_helper/report_explore_cards.py` is the Model card's page writer; `eda_helper/guide.html` was regenerated for the new entries; `tests/repo/test_build_guide.py` lets the guide say "intrinsic dimension", since the glossary avoids "dimension" only for a Grouping column.
- 2026-12-23, fix phase: `NEIGHBOUR_LISTS_CHANGE` moved from `search.py` to `reduction.py`, since search may not import a feature module; `run_search`'s fingerprint is now made in `_search_fingerprint`, with the same inputs, to keep its body within 50 lines. `test_raw_comparison_pass_growth` failed beside 7 other workers and passed twice with no other tests beside it (2.27x on the second, bound 2.5x); this ticket changes neither `steps_prepare.py` nor `read.py`, so nothing was edited for it.
- 2026-12-23, review-fix phase, Rows for the one-function table:
  | Fitting the space kNN reads, its full design (`reduce=False`) or its principal components, and putting new rows through it (replaces 71's row) | `reduction.fit_neighbour_space`, `reduction.NeighbourSpace.transform` (0.5's 71 and 30) |
  | Whether a design is too wide to reduce for kNN | `reduction.exceeds_neighbour_memory` (0.5's 30) |
  | Whether stage choices have kNN read its principal components | `search.reads_reduced` (0.5's 30) |
  | The stage that compares a model's Predictor lists | `search.list_stage_of` (0.5's 30) |
  | Whether kNN compared its own Predictor lists in a guided search | `run_summary.neighbour_lists_compared` (0.5's 30) |
- Review-fix phase, fixed: kNN's reasons say "the search took" or "kept", not its internal stage's name, and its skipped-option message likewise (the stand-ins' words are unchanged); `stage_fit_losses` uses an `if`; `search.reads_reduced` replaces two copies; `_choice_stage_of` and `knn_compared_lists` are renamed; `_SearchLines.add_stage` replaces the reach into its list; the card and both guide entries say the measures read the rows kNN keeps, with any that class balancing added; `eda_helper/guide.html` regenerated.
- Review-fix phase, growth: `test_a_reduced_knn_fit_scales_with_the_rows_it_keeps_and_with_its_columns` (`tests/toolbox/test_steps_explore_search.py -k a_reduced_knn_fit_scales --full -n 0 -rP`; a fit on components, then 2,000 predictions): 1.06x for kept rows 50,000 to 100,000 at 20 columns, 2.02x for columns 20 to 40 at 20,000 rows. The space is most of a fit: 0.46 s of 0.48 s at 5,000 rows and 0.54 s of 0.60 s at 20,000 (20 columns, one machine), since the distances among at most 5,000 sampled rows cost the same past that cap. Every kNN fit measures them, the halving's too. Fit time only: memory growth is held by 71's peak check on `fit_neighbour_space`.
- Review-fix phase, kNN's stated cost: `rules.json`'s fit term, O(m_k*q), leaves out the new distance work, O(min(m_k, 5,000)^2*q), and the reduction's O(m_k*q^2). It isn't in Files, so it is left for the maintainer.
- Review-fix phase, declined: `CHANGES.md` keeps "dimensions", since this ticket gives that line word for word and the glossary avoids "dimension" only for a Grouping column. No chooser field on `SearchStageResult`: `records.py` isn't in Files, and `list_stage_of` and `_choice_stage_of` already hold the mapping both ways.
- Review-fix phase, declined: the space stays fitted on the rows kNN keeps, not on all Training rows. They are all in the fit's Training data (no Validation or Confirmation row), they are the rows its distances are taken to, and its scaling was fitted on them before. With class balancing they hold the added rows, as the card now says. This is the builder's choice, for the maintainer to change.
- Review-fix phase, why both makers stay: `fit_neighbour_space` makes every new kNN fit's design. `predict_knn` keeps `_design_of` only to read a fit 0.4 saved, whose own scaler was fitted on that design; without it a paired difference with a 0.4 run would fail. The budget not taking off kNN's list fits keeps other models' candidates as they were, which "Done when" asks of the byte check. The "intrinsic dimension" exemption stays, as the ticket asks for that guide entry.
- Review-fix phase, left for the finish phase: the byte check and the beginner reader's report. The version item is moot if the maintainer agrees: `eda_helper/version.txt` already reads 0.5.0.
- Wording phase: the beginner reader's report is [reports/30-beginner-reader.md](../reports/30-beginner-reader.md) (its absolute path written as `<user folder>`, as git holds none). Fixed: kNN's reason says the Report's stage tables leave its comparison out (2, in part); the searched card gives the reason first, then the rule (4, in part); the card links the PCA entry (6, in part); the card's columns have a sentence of their own, in the guide's words (7); both guide entries say what the scaled design is where they first name it (8, in part); the contrast sentence drops "a row's farthest row" and says it is a median over up to 200 rows (9, in part); the change note names k-nearest neighbours in place of "its" (11); class balancing is said only of a class Target (12); the long line is wrapped (15). `eda_helper/guide.html` regenerated.
- Wording phase, left for the user or maintainer, as each changes a claim or a file outside Files: `guided-search.md` (1) and `principal-component-analysis.md` (6) don't describe kNN's own comparison; "the loss is the Validation score the stage's table shows" (2); "full" with and without rote features (3); "at the predictors stage" and whether the runner-up check changed this model (4); the loss's measure and starting value (5); why 15 (8); what a high contrast is (9); whether a low estimate keeps too few components (10); `CHANGES.md`'s "wide" and "that many" (13); what the fit memory limit is (14); and the six sentences that claim more than their numbers show.
- 2026-12-23, finish phase, the byte check: [93dd6cf against 5d2f4f9](../../byte-check/93dd6cf-5d2f4f9.md), 122 of 2,988 files differ, all in explore's searched run, the one with kNN in a search. The other Workflows and explore's unsearched run are byte-equal. The result file shows each file's first difference only. What differs there:
  - `priority`: `knn (full)`'s scores, calibration, confusion, Segments, Confirmation scores and the Leads read from them (AUC for High 0.5381 to 0.5357 on Validation). No list changed. The likely cause is tied distances: the old and new makers' scaled designs agree to about 3e-14, and on made-up integers and categories alone that rounding changed the chances of 268 of 1,500 rows, with a continuous number none. So kNN's scores can move from 0.4's even where it reads every column. This was not traced on the Study's own rows.
  - `late` and `order_value`: no score or leaderboard table differs. The search path counts kNN's extra fits (the last best score at candidate 14, not 12, and 16, not 12), and the search profiles hold kNN's comparison. For `order_value` the pruned list scored best but wasn't shown better, so kNN kept "full".
  - Every kNN Model card gains `neighbour_space`, and the searched card `list_choice`. The Run summary, run record and pages count and name the new pieces.
- Finish phase: no other test was run here; the workflow's suite passed before this phase. The version item is not opened, since `eda_helper/version.txt` already reads 0.5.0.
