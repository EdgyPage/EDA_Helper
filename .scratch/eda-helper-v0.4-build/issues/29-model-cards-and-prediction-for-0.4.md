# Model cards and prediction for 0.4

Type: task
Status: resolved
Blocked by: 14, 24, 26

## What to build

`cox`'s Model card, and prediction with a 0.4 model: the text and location features
replayed on new rows from what Training fitted, and a time-to-event prediction table (the
share without the event at each horizon).

## Files

- eda_helper/model_cards.py
- eda_helper/predictions.py
- tests for each

## Implements

D39 Q18; D40 Q21; D41 Q24.

## Done when

- A saved 0.4 model predicts new rows identically to its run.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments


- Tests phase: `tests/toolbox/test_predictions_time_text_place.py` (new) tests the seam
  `run.model(target, model, predictors)` -> `predictions.FittedModel` (`.card`, `str()`,
  `.predict(path)`) on three short explore walks. cox: saved and loaded with a card (JSON copy
  in the packet, `sha256`, Predictors in order, `coefficients` each with `interval_low/high`
  and `centre`, `formula`, `first_levels`, `baseline` = `[{"horizon", "share"}]` at 30/90/365),
  a prediction table with `share_without_event_<days>_days`, equal to the card worked by hand
  and, on the Validation rows, to the run's `horizon-calibration` means; a blank share with a
  reason for a missing Predictor; an unreadable file fitted again predicting the same; and
  `predict`'s docstring naming the columns. All fail now: no cox model is saved. Text: a
  shallow tree with bag of words and named TF-IDF replays the Validation rows (fails: "Unknown
  fitted feature 'TF-IDF'" in `pointwise_feature_columns`; Logit's fit is left out on this
  data). Location: OLS with every location feature replays exactly (already passes).
  Outside Files the builder will likely need: saving cox and its card in
  `steps_explore_models.py`, what cox keeps in `suite_models.TimeToEventFit`, the Report's
  cards part (`report_explore_cards.py`) and the now-stale expectation
  `test_steps_explore_time_to_event.py::test_the_report_s_model_cards_part_points_to_the_scores_and_not_to_no_model`;
  and the new file's CI shard time (`tools/ci_shards.py measure-log`).
- Implement phase: TF-IDF now replays on new rows: `model_cards.tfidf_fits_of` fits each
  TF-IDF feature again on the card's Clean dataset's Training rows (seeded, so the same
  components), once per `predict`, and `_prepared_chunk` scores each chunk with it;
  `tfidf_scores_of` now takes the columns, not a `RoteInputs` (its caller in
  `steps_explore_features.py` updated). `predict`'s docstring names
  `share_without_event_<days>_days`. Text, location and the docstring test pass. The other
  9 cox tests stay failing: saving cox needs edits outside Files (`suite_models.py` to keep
  cox's coefficients, intervals, term spec with centres and kept/pooled levels, and baseline
  shares, and to make a saveable fit; `steps_explore_models.py` to emit its card and
  `ModelToWrite`; `report_explore_cards.py` to show the cox card; the stale expectation in
  `test_steps_explore_time_to_event.py`), left for the maintainer.
- Fix phase: wrapped the tests file's one long line (ruff E501); measured the new file's CI
  shard time into `tests/file_seconds.json` (outside Files, routine; measured while the 9 cox
  tests still fail at `run.model`, so measure again once cox is saved). The 9 cox failures
  ("no saved models for signup_date to churn_date") are blocked on the outside-Files edits the
  implement phase listed (`suite_models.py`, `steps_explore_models.py`,
  `report_explore_cards.py`, the stale expectation in `test_steps_explore_time_to_event.py`).
- Review fixes: fixed the Repeated Switch and the names-keyed fit lookup. `model_cards.replay_fits_of(card, run_folder, recipes)` (was `tfidf_fits_of`) pairs each recipe with its refitted TF-IDF fit or `None` and opens the Clean dataset only when a TF-IDF feature needs it; `_Replay.features` holds those pairs, so `_replay_of` has no guard and `_prepared_chunk` no kind switch: `pointwise_feature_columns` takes the optional `fit` and sends TF-IDF and bag of words to one `_word_columns`.
- Declined: Standards 1 (docstring names cox's columns before cox saves): the docstring is the ticket's target and its test is the tests phase's; the ticket stays open and is not merged until cox saves, so the docstring never ships untrue.
- Declined: Standards 2 / Spec (stale shard time): a 59.6 s estimate balances the shards better than none; it is to be measured again when cox saves, as noted above.
- Answered: Standards 3 / Spec (a) (ticket not done, cox card and table, no reader report): agreed, the ticket is open and blocked on the outside-Files cox save listed above; the beginner reader runs once cox's wording exists.
- Declined: Standards Duplicated Code (`tfidf_fits_of` vs `_tfidf_columns`): both already share `tfidf_fit_of`; they differ only in where the design context comes from (the card vs the run's rows).
- Declined: the test-file smells (helper names, private `_folder`/`_fit` reaches, repeated Validation rows): the file is the tests phase's, and no public accessor for a run's folder or a model's fit exists to reach through instead.
- Wording: the [beginner reader report](../reports/29-beginner-reader.md) (its absolute worktree paths written repo-relative, since no tracked file holds a user path). Fixed in `predict`'s docstring: the horizons are fixed, not the run's (stop 3); a share is from 0 to 1 (5); it is counted that many days after each Unit's start, not after today (2); "never rises" for "can only fall". Left for the user: cox's columns documented before cox saves, and the refusal's re-run advice (1, the merge gate); whether a time-to-event table carries `uncertain_because` or any interval (4); which date columns the new Raw file needs (7); how to name a time-to-event Target in `run.model` (8, `run.py`); cox's card in the `card` docstring and `__str__`'s link line (9); the proportional-hazards caveat on the share and `cox.md`'s "at any moment".
- Finish (cox saves): the maintainer accepted the edits outside Files that saving cox needs.
  `suite_models.py`: `TimeToEventFit.saved` is cox's `FittedModel`, its estimator a
  `CoxModel` (`CoxTerms`: kept, pooled and first levels, terms and centres; the coefficients;
  the baseline's share at each horizon), its `coefficients` table each term's with its
  interval at the run's level and centre; `time_to_event_fits_of` takes `level`; the fit's
  risk and shares come from the same `CoxModel` that predicts. `steps_explore_models.py`: the
  time-to-event path writes each cox card (`_cox_cards_of`, via `model_cards.cox_card_of`) and
  its `ModelToWrite`. `report_explore_cards.py`: the cards part shows cox's card (its formula,
  coefficients with centres, baseline shares); 26's "come in a later version" sentence is gone,
  and a run with no cox says so. `CHANGES.md`: the time-to-event bullet says what 29 delivers.
  `test_steps_explore_time_to_event.py`: the cards-part expectation now looks for cox's card
  (renamed `..._shows_cox_s_card_and_not_no_model`), "No model was fitted" still absent.
  `eda_helper/guide.html` regenerated (its sources fingerprint reads `suite_models.py`).
- Deviation from the brief: cox's card is its own (`cox_card_of`) rather than `model_card_of`
  with a `FittedWith`, and an unreadable cox file is built again from the card's numbers
  (`cox_fit_of`) rather than through `design_of`/`refit_of`: those rebuild `ModelRows`, which
  a time-to-event Target's follow-up isn't, and the card's coefficients, centres, levels and
  baseline are the whole fit, so the rebuild predicts exactly; the message says "Built it
  again", not "Fitted". `predictions._Reading` (how a new chunk is read) is now the base of
  `_Replay` and what cox's `_shares_chunk` reads; `_write_predictions` switches once.
- Wording: stop 6 fixed ("Units like the one on this row"); stops 2, 3, 5 and "never rises"
  were fixed earlier. The Report's cox card avoids "at any moment".
- Merged dev (e57fa00) with no conflicts; `guide.html` regenerated, `dashboard.html` and
  `docs/workflows.md` regenerate unchanged. The new file's shard time measured again with
  the cox tests passing (59.0 s, `tools/ci_shards.py measure-log` on a `--durations=0` run).
- Code review not run in this phase: the finisher had no way to start the `review-standards`
  and `review-spec` sub-agents, so the maintainer runs them.
- Code review (Standards and Spec), fixed:
  - Standards 1 (duplicated Unit-key block): `predictions._row_index_of` builds each chunk's
    `row` and `unit_key` and refuses a missing Unit key, for `_predicted_chunk` and cox's table.
  - Standards 2 (names): `_profile_of_unchanged` is `_target_profile_of`; `_shares_chunk` is
    `_shares_table_of`, and `_shares_chunks` is gone (see 10).
  - Standards 3 (conditional expressions): `CoxTerms.design_of` reads with `if` blocks.
  - Standards 4 (Lineage): cox pooled rare levels with no Lineage entry or Artifact. The
    time-to-event path now records them as the other models' path does
    (`_add_cox_pooling_evidence`: `table:pooled-levels` for the Target and cox, and one entry
    per pooled Predictor through `suite_models.pooled_levels_lineage_of`, which
    `pooling_lineage_of` now calls for `ModelRows`), and cox's cards read those entries. Top
    levels needed nothing: both paths read them through `_columns_at` and carry the same
    upstream entries.
  - Standards 5 (docstring): `_time_to_event_models_of`'s paragraph reflowed.
  - Standards 6 (shared card header): `model_cards._card_head_of` writes what every card holds
    first, and `_predictor_json` takes `pooled` and `fill` (`_fill_json` reads a `ModelRows`
    fill), so `model_card_of` and `cox_card_of` both call them.
  - Standards 7 (`_shares_chunk` one pass): `_note_unread_terms` notes the missing numbers and
    unseen levels; `_shares_table_of` prepares, reads top levels, notes, predicts.
  - Standards 8 (`_Replay`): `_Replay` holds `reading: _Reading` rather than inheriting it; five
    reads changed (`replay.reading.raw_types`, `.top_levels`, `_prepared_chunk`,
    `_row_index_of`, `_chunks_within`).
  - Standards 9 (`CoxTerms`): one `suite_models.CoxCategory` per category (`kept`, `pooled`,
    `other`, `first`, and `levels_of`), so `CoxTerms` is `names`, `categories`, `terms`,
    `centres`; `_cox_terms_of` builds the uncentred design through `design_of` rather than
    again by hand. The card's coefficients carry each term's `predictor` and `level`, which
    `cox_fit_of` reads (no "name=level" parse; `_cox_term_of` is gone) and the formula and the
    Report write through `model_cards.cox_term_text_of`. Test:
    `test_a_cox_card_rebuilds_terms_whose_predictor_names_hold_an_equals_sign` ("plan" at
    "b=x" and "plan=b" at "x" share the term text "plan=b=x").
  - Standards 10 (chunk width): `CoxModel.width`; `_write_predictions` passes it to
    `_chunks_within`.
- Spec (rote features): a time-to-event Target can't take rote, text or location features.
  `steps_explore_dataset._profile_of_target` keeps free-text and location Predictors apart from
  `profile["predictors"]`, and `_time_to_event_models_of` never calls `_rote_features_of`, so
  cox reads only its number and category Predictors; there is nothing to replay. Pinned by
  `test_cox_reads_no_free_text_predictor_and_makes_no_rote_feature` (a churn run offering a
  free-text `note`: cox's card lists only region and monthly_spend, holds no `features`, and
  predicts rows that carry the note) and said in `_cox_reading_of`'s docstring. For the user:
  a free-text or location Predictor offered to a time-to-event Target is read by no model, and
  nothing tells the person so.
- Spec (departure from 40's one replay), left as is, for the user to accept: cox's card is
  built by `cox_card_of`, not `model_card_of` with a `FittedWith`, and an unreadable cox file
  is rebuilt by `cox_fit_of`, not `design_of`/`refit_of`. Those rebuild `ModelRows`, and a
  time-to-event Target's follow-up (one row per Unit, its days and event, the Units with every
  number Predictor present) is not `ModelRows`; the card's coefficients, centres, kept levels
  and baseline shares are the whole fit, so the rebuild predicts exactly with no refit.
- Spec (text on new rows): `test_a_text_predictor_s_features_are_replayed_on_rows_the_run_never_read`
  gives the Validation rows comments the run never saw and checks the saved shallow tree's
  table against the run's own design rebuilt on those comments (`model_cards.design_of`).
- Outside Files (routine): `report_explore_cards.py` writes cox's terms from their pairs;
  `steps_explore_models.py` records cox's pooled levels; `eda_helper/guide.html` regenerated
  (`tools/build_guide.py`); the new file's shard time measured again (80.4 s, with the
  free-text churn run added); `test_predictions.py`'s batch test reads
  `_replay_of(...).reading`, since `_Replay` now holds its `_Reading`.
- For the beginner reader (cox's wording, which the reader has not seen; numbers shown as
  `<...>`). The Report's Model card of cox, for the churn example:

  > **Cox proportional hazards (full)**. Data packet: `<card file>.json`
  >
  > Its Predictors, in the model's order: `region`: levels pooled into one for the models:
  > `<levels>`; `monthly_spend`.
  >
  > Fitted on the `<n>` Training Units with every number Predictor present; the run's seed is
  > `<seed>`.
  >
  > Its formula, which rebuilds each prediction by hand: `the log hazard ratio of
  > signup_date to churn_date = <b> × ([region = north] - <centre>) - <b> × (monthly_spend -
  > <centre>)`. The formula gives a Unit's log hazard ratio: how its risk of the event
  > compares with that of a Unit at every term's Training mean (its centre), on a log scale.
  > Its share without the event at a horizon is the baseline's share there raised to e to
  > the power of the log hazard ratio. A term in brackets, such as [region = south], is 1 on
  > that level's rows and 0 on the rest; each category's first level has no term: region =
  > east. (Statistics guide: cox.)
  >
  > Table: term, coefficient, 95% interval low, 95% interval high, centre.
  >
  > The baseline's share without the event at each horizon: table of horizon (days) and
  > baseline's share without the event (30, 90, 365).

  A run with no cox: "This Target's models are scored in the Models part above. Of them, only
  cox has a Model card, and this run fitted no cox." `predict`'s docstring, the time-to-event
  bullet: "for a time-to-event Target, `share_without_event_<days>_days` at each fixed horizon
  (30, 90 and 365 days): the predicted share, from 0 to 1, of Units like the one on this row
  still without the event that many days after their start (not after today), which never
  rises as the horizon grows". The message when the saved file can't be read: "The installed
  libraries couldn't read the saved cox model. Built it again for <Target> from its Model
  card's coefficients, centres, levels and baseline shares, so it predicts exactly as the
  saved fit. The file stayed in place. The Model card's hash is for that saved file." A blank
  share's reasons: "<Predictor> missing"; "level '<x>' of <Predictor> not seen in Training,
  read as '<level>'". New with this review: a Lineage entry on a pooled Predictor, "For the
  cox models only, <n> of <Predictor>'s levels (<levels>) were pooled into one level,
  'Other': each had fewer than 100 complete Training rows or lay beyond its <n> largest. The
  Clean dataset keeps every level."
- Finish: the code-review findings fixed or answered above. Checks: the ticket's set
  (`test_predictions_time_text_place.py`, `test_predictions.py`, `test_model_cards.py`,
  `test_suite_models*.py`, `test_steps_explore_time_to_event.py`, `test_report_explore.py`,
  `test_steps_explore_features.py`, `tests/repo`) 2116 passed; `--full --slow-only` on
  them 26 passed, 1 xfailed. The beginner reader is to be run by the maintainer on the
  excerpt above. The user's six questions above stay open for the user.
- Beginner reader on cox's wording: the [report](../reports/29-cox-card-beginner-reader.md).
  Behaviour first, each with a test in `test_predictions_time_text_place.py`:
  - Stop 5 (unseen level) and stop 6 (missing category), fixed. One rule, the other models'
    (`_category_of`): `predictions._note_unread_terms` now returns the rows cox can't read and
    `_shares_table_of` blanks their shares. A level Training never saw is read as cox's
    pooled level ("read as 'Other'") only where the card pooled levels of that Predictor;
    otherwise its shares are blank with "level 'x' of region not seen in Training" (it was
    given the first level's shares under a false "read as 'Other'"). A missing category is
    read as its missing level, "region missing, filled with (missing)", where Training had
    that level (kept or pooled), as the other models' missing-level fill; otherwise its
    shares are blank with "region missing" (it was given the first level's shares with no
    reason). Tests: `test_a_level_training_never_saw_has_blank_shares_where_cox_pooled_no_level`,
    `test_a_missing_category_cox_never_saw_missing_has_blank_shares_and_a_reason` (churn run)
    and `test_cox_reads_an_unseen_level_as_other_and_a_missing_one_as_its_level_where_it_can`
    (a fit with a pooled 'rare' and missing plans). For the maintainer: the other models read
    a level seen only on Validation or Confirmation (held-only) as the first level and say so;
    cox's run reads one as its `other` (the first level's shares where nothing pooled), and its
    card records no held-only levels, so `predict` blanks such a row where the run scored it.
  - Stop 1, fixed: the card's curve is "the reference Unit's share without the event" (a Unit
    at every centre, Breslow's estimate), said not to be the baseline model's Kaplan-Meier
    curve, in the Report's card, `CoxModel`, `CoxTerms`, `time_to_event_fits_of`,
    `model_cards` (module, `cox_card_of`, its caption, `cox_fit_of`), the rebuild message and
    `cox.md`. The card's JSON key and `CoxModel`'s field stay `baseline` (the tests phase's
    tests read `card["baseline"]`).
  - Stop 2, fixed: a category level's centre is the share of Training Units at that level, so
    the reference Unit is a blend of the Training Units, not a real one ("average" is banned
    guide wording) (Report, `CoxTerms`, `CoxModel`,
    `cox.md`'s "What it is", for "each Predictor's mean").
  - Stop 3, fixed: the Report's coefficients table adds each term's hazard ratio, e^b, with
    its interval, and says above 1 means the event comes sooner; `cox.md` says so too.
  - Stop 4, fixed: "risk" is the log hazard ratio against the reference Unit, as the guide,
    `CoxModel.risk_of` and `concordance.md` already read it; the Report's card no longer says
    "risk of the event" for the hazard.
  - Stop 9, fixed: `report_explore_cards._no_cox_html` says cox's fit failed, quoting the fit's
    own warnings, or that `suite.only` left it out; `cox.md` no longer says cox always runs.
  - Stop 10, fixed: the formula "gives each Unit's log hazard ratio"; the share needs the
    reference Unit's share table too, and the numbers shown are rounded (the JSON copy holds
    them in full).
  - Stop 11, fixed: the rebuild message drops the hash sentence for "The saved file stayed in
    place, unchanged. Nothing needs doing: it is made again each time it is loaded with these
    libraries." (shared by every model's rebuild).
  - Stop 12, fixed: `pooled_levels_lineage_of` names the Predictor ("not among region's <n>
    largest levels") and counts "complete Training Units" for cox (`counted`); the card's
    Predictor list says "levels pooled into one for this model".
  - Stop 13, fixed: `cox.md`'s Going further: the reference Unit's share is e to the minus
    its cumulative hazard (Breslow's estimate), not "the baseline hazard's share".
  - Stop 14, fixed in part: `predict`'s docstring says a time-to-event table has no interval
    and why (the run calibrates none, and checks the shares only on average at each
    horizon). The proportional-hazards caveat is the user's (below).
  - Stop 15, left: "It has no settings to choose" is every settings-free card's wording.
  - Stop 16, fixed: where a coefficient's interval holds 0, one sentence says the data don't
    show whether the term brings the event sooner or later (no shared helper in the
    importance section, so written here); `cox.md` says the same.
  - Overstatements, fixed: `cox.md`'s "as one ratio over the time followed" comes first;
    "orders best" is "scores the highest Harrell's C", in `cox.md` and the Report's sentence
    it quotes (`report_explore_models._harrell_c_sentence`, outside Files); "exactly" dropped
    from the rebuild message and `cox_fit_of`; "rebuilds each prediction by hand" is gone.
  - For the user (not decided here): stop 7, `__str__`'s "Link function: log" for cox (user
    question 5); stop 8, how a time-to-event Target is named in `run.model` (question 4);
    the proportional-hazards caveat on the share (question 6).
  - Outside Files (routine, as the earlier cox edits): `report_explore_cards.py`,
    `report_explore_models.py`, `suite_models.py`, `steps_explore_models.py`, `docs/guide/cox.md`;
    `eda_helper/guide.html` rebuilt with `tools/build_guide.py`.
