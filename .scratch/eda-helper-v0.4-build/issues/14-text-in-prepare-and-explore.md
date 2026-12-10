# Text in prepare and explore

Type: task
Status: resolved
Blocked by: 03, 08

## What to build

D40 wired in:

- the rote feature catalog's text entries (characters, words, empty-or-missing on; the bag of
  words proposed; TF-IDF when named), so the Types form's "will get" column lists them;
- explore stops refusing free text as a Predictor and reads it only through its features;
- the leakage audit names the terms of a too-good text Predictor;
- explore's Report: the top terms for a yes/no Target (R11), under the privacy floor.

## Files

- eda_helper/features.py
- eda_helper/steps_prepare.py
- eda_helper/leakage.py
- explore's features and type-check modules and their Report section (from 01)
- tests for each

## Implements

D40 Q20 to Q22.

## Done when

- A synthetic run with a text Predictor fits its features and shows its top terms; no raw text appears in the Report, the Data packet or the Dashboard.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments


- Tests phase: pins `features.FEATURE_CATALOG` (free text gets exactly characters, words, empty or missing on, bag of words proposed, TF-IDF named, so `length`/`prefix` leave free text to identifiers; each with a `docs/guide` entry) in `test_features.py`; prepare's Types form "will get" for a proposed free-text column in `test_steps_prepare.py`; `leakage.one_column_findings` on a too-good free-text Predictor naming its terms, never a raw value or a term under the privacy floor, in `test_leakage.py`; explore's models step (`steps_explore_models.models` via `_rote_feature_inputs`, given a `text` keyword) fitting the on features and never the raw column, the bag of words Proposal adding term columns once accepted, TF-IDF only when `columns.features.tfidf` names it, and no raw value in its artifacts, Proposals or lineage, in `test_steps_explore.py`; and a synthetic prepare-then-explore run with its real Report, its `late` Target's `text` part showing "damaged" and no raw value or rare term in the run folder or its Dashboard, in the new `test_report_explore_features.py`. Open for the implementer: prepare's Types form still shows up to five raw example values of a free-text column.
- Implement phase: the catalog gives free text `characters`, `words`, `empty or missing` (on), `bag of words` (proposed) and `TF-IDF` (named), all with the `bag-of-words` guide entry, and leaves `length`/`prefix` to identifiers. `_check_types` now returns the free-text Predictors. Step 2 keeps them apart in the profile's `text_predictors`, so only the models step reads them, through `_add_free_text_features` in `steps_explore_features.py`. That function fits the bag and proposes it, adds the parts, adds TF-IDF where `columns.features.tfidf` names it, and adds `table:top-terms` for a yes/no Target. `features.term_cross_products_of`, shared with `leakage`, builds the batched cross products. `leakage` fits a too-good free-text Predictor through a least-squares fit on its bag of words and names its 5 terms most correlated with the Target. The report's Text part is `report_explore_features._text_html`. Choices the ticket left open:
  - A term is kept only where the ones and the terms before it leave at least a tenth of its spread unexplained (VIF under `collinearity.PRUNE_VIF`). Once the bag is accepted, a part the kept terms nearly make is left out. A part that never varies on Training is never added. Without this, the e2e logit failed on near-separation and Segments then refused with one model.
  - TF-IDF replays by fitting again on the same seeded Training sample instead of saving the SVD.
  - Top terms are found on Training only. The models step mustn't open Confirmation, so `confirmation_log_odds` is dropped.
  - Text values are read as `astype(object)`, since `text_features` fails on the Clean dataset's Categorical.
  - Prepare's Types form still shows up to five raw examples of a free-text column (left for the user).
  - Outside Files: `steps_explore_dataset.py` (caller of `_check_types`) and `report_explore.py`'s `_later_part_html`, which now dispatches the `text` part.
  - I wrapped three of the tests phase's lines in `test_steps_explore.py` to fit ruff's 96 characters (no assertion changed), so `tests/repo/test_standard.py` passes. Not done: the `bag-of-words` guide still says every free-text Predictor gets the three parts, but now a part that never varies, or that an accepted bag nearly makes, is left out. The finish phase or the guide's owner should reword it.
- Fix phase (suite timeout): no code cause found. The stall at 93% is `test_steps_explore.py`, which `--dist loadscope` puts on one worker: its `explored` walk takes 372 s at both bffb8b9 and this ticket (372.8 s against 373.4 s), and `explored_full` runs the same ordered Logit fits at the same sizes and times on both, still fitting after 10 minutes on each. The example Study has no free-text column, so `_add_free_text_features` never runs in those walks. The ticket's new explore tests take 9 s in all. Other builds that ran `test_steps_explore.py` at the same time (t13, t36) stalled at 90 to 94% too. Fixing it needs an edit outside Files: mark `explored_full` slow in `tests/conftest.py`'s `SLOW_FIXTURES`, or give the workflow's suite run a longer limit.
- Review-fix phase (Standards):
  - 1, fixed: `_check_types` returns nothing again; `steps_explore_dataset` picks the free-text Predictors itself.
  - 2, fixed: one `features.TEXT_TYPE`; `leakage`, `steps_explore`, `steps_explore_dataset` and `steps_prepare` (its older copy too) import it.
  - 3, fixed in part: one budget, `features.TERM_BATCH_ROWS`, injectable as `batch_rows`; `features.term_batches_of` is the one batched loop, which `term_cross_products_of` and leakage's Validation scoring share; `test_features.py` holds the cross products equal across batch sizes. Declined, the flat-peak scaling test: I wrote one and it fails (8.4 MB at 250,000 rows, 18.9 MB at 500,000), because `text_features.masked_text_of`'s `Series.str` leaves each batch's text in a reference cycle until `gc` runs (6 MB held after ten 25,000-row calls, 6 KB after `gc.collect()`). The fix belongs in `text_features.py`, outside Files, so the test waits for it.
  - 4, fixed: a part left out because it never varies on Training, or because the accepted bag of words nearly makes it, now gets a catalog warning in the Report (`_feature_warning`). Parts are on by default, not Proposals, so there is no Decision for Lineage to record.
  - 5, declined: `docs/guide/bag-of-words.md`, `top-terms.md` and `identifier-length.md` exist, and the `in links.guide_titles` guard is how every Report section links its guide entry (`report_explore_models`, `report_explore_cards`).
  - 6, fixed: the docstrings name `text_features.TERM_FLOOR_*` (leakage, the bag) and `PRIVACY_*` (top terms) and no longer give the figures. The two floors are `text_features`' own: the bag keeps a term at 50 rows of 20 Units, and top terms and TF-IDF show one at 20 rows of 5 Units.
  - Smells, fixed: `_add_free_text_features` names its design columns (`design`, `term_columns`, `part_columns`, `distinct`). Leakage names its parts `with_target`, `design` and `design_target`, with a comment. `_Scored` carries `terms`, so `_too_good_finding_of` takes no default.
  - Smells, declined: the text kinds go to `_replay_rote_feature` (fitted on the context) and `_pointwise_feature_columns` (made from the row) like every other kind. Moving free text into its own module would need a `tools/toolbox_registry.py` entry, which is outside Files. The Data clump was there before this ticket.
- Review-fix phase (Spec):
  - Beginner reader: not run in this phase; the finish phase runs it and links the report.
  - Types form raw examples, VIF pruning of terms and parts, TF-IDF refitting on replay, and leakage naming 5 terms: these are the user's decisions. They are recorded above for them.
  - The `bag-of-words` guide's "every free-text Predictor gets three columns" line, and `tests/conftest.py`'s `SLOW_FIXTURES`, are both outside Files and are left for the maintainer.
  - `steps_prepare.py`: its only change is importing `features.TEXT_TYPE`; `test_steps_prepare.py` passes.
- Wording: the [beginner reader report](../reports/14-beginner-reader.md) (its absolute scratchpad and worktree paths written as `<scratchpad>` and "the ticket's worktree"). Fixed: the bag-of-words Proposal says each dropped word "nearly always comes with words held by more rows, which a model can't tell apart from them"; the two text-part warnings name the columns left out (`comment_empty_or_missing`) and say why in plain words ("never varies on the Training part"; the kept word columns "predict each one nearly exactly (a variance inflation factor of 10 or more)"), through one `_text_part_columns` namer that `_add_text_part` shares; the top-terms caption gives its interval's level; the leakage finding and `_Scored` say "most correlated with ..., either way"; `distinct_columns_of` names `collinearity.PRUNE_VIF` and `term_cross_products_of` says what D'D is. Left for the user: the Artifact title "that set the levels of ... apart" (found on Training only, no Confirmation check, no multiple-comparison control); top-terms.md's Confirmation promise (lines 18-19, 35-36) against explore dropping `confirmation_log_odds`; top-terms.md's row-odds reading (lines 40-43) against the shrunken word-count statistic; the table's "group" showing True/False, not the Target's levels; which kept term stands in for each dropped word; bag-of-words.md's "three columns by default" (line 24), its pruning silence (42-45), its "terms behind it" (54-55), and naming the `columns.features.tfidf` and `word_pairs` keys there and in the Types form; the direction of each leakage term; the Types form's raw examples (already the user's).
- Finish phase: not committed. The suite did not pass (blocked on the `test_steps_explore.py` stall described in the fix notes), and the slow tests near the change did not pass. Waiting on the maintainer for `tests/conftest.py`'s `SLOW_FIXTURES` (or a longer suite limit), `text_features.py`'s batch text held in a reference cycle, and the `bag-of-words` guide's wording.
- Finish (after dev's explore-walk speed fix): committed the build, then merged build/0.4-13 (with dev). `report_explore.py`: the text part's body joins dev's `bodies` dict and `_later_part_html` goes, as dev dropped it. `_rote_feature_inputs` takes dev's `kinds` in place of this ticket's `text`, and the free-text model tests moved with the rote-feature tests dev split into `test_steps_explore_features.py` (outside Files by dev's split). `test_report_explore_features.py` imports the walk helpers from `explore_walks`. Done from the left-undone list: `text_features.masked_text_of` masks value by value instead of through `Series.str`, whose cached accessor held each batch's text in a reference cycle, and the declined flat-peak test is now `test_features.py::test_term_cross_products_keep_a_flat_peak_as_rows_double` (scaling, slow; it passes, and fails on the old masking: 17.5 MiB at 500,000 rows against 10.8 MiB at 250,000). `docs/guide/bag-of-words.md` now covers parts left out with a warning, the bag's pruning and the leakage audit's 5 terms; `guide.html` rebuilt with `tools/build_guide.py`. Nearby tests (`test_features`, `test_leakage`, `test_report_explore_features`, `test_steps_explore`, `test_steps_explore_features`, `test_steps_prepare`, `test_text_features`, `test_report_explore`, `tests/repo`) under `-n auto`: 1884 passed, 2 skipped, 1 failed, the unmeasured `test_report_explore_features.py`. `tools/ci_shards.py measure-log` recorded it in `tests/file_seconds.json` (routine), and `test_ci_shards.py` then passes. Ruff clean. The user's questions above are left open.
