# Ticket 10's reader stops

Type: task
Status: resolved
Blocked by: 10

## What to build

Read ticket 10's Answer and its beginner reader's report (`../reports/10-beginner-reader.md`)
first. The user's decisions, 2026-12-17:

- **Each Workflow keeps its own Confirmation question** ("Yes, each Workflow keeps its own
  question as you suggested"). Through `report_topics.Contribution.question`, as Forecast's and
  Periods' other Topics already do:
  - Explore, the Topic's own question in `report_topics.TOPICS`: "How did the selected results
    score on rows set aside for checking?"
  - Effects: "How did the estimates compare on rows set aside for checking?"
  - Forecast: "How accurately did the selected method predict unseen weeks?" (its question
    before ticket 10)
  - `docs/main-readme.md`, `docs/adr/0002-report-topics.md` and any Copilot file that quotes
    one of them follow.
- **An old run with only `report.html` refuses and says to start a new run** ("Start a new
  run"): "This run's Report predates selective sharing, so it can't be exported. Start a new
  run to publish a Report you can export Topics from." (`rules.json`'s `only_report_html`), so
  it no longer sends the reader to `run.rebuild_report()`, which leads back to the same refusal.

Maintainer fixes from the reader's stops:

- `cannot_verify` (stop 2): the `except` in `report_share.export_topics` (about line 295) wraps
  only the verification. A failure writing or renaming into the destination refuses with its
  own sentence that names the destination, not "the published Report could not be verified".
  The fault is named in words a person can act on, not a raw exception string such as
  `'topics'`.
- `export_topics` and `[]` (stop 3): `run_file.py:131` and `docs/main-readme.md:820` say plainly
  that an empty `report.topics` publishes no Topic pages, and that an empty
  `report.export_topics` is refused.
- `DECLARED` (stop 5, `report_shared_topics.py:115`): say which test the label refers to, in the
  glossary's terms (CONTEXT.md: the Confirmation part's checks make a declared hypothesis
  primary), so it doesn't read as the definitive test when the separate test is elsewhere.
- `none_completed` (stop 6): name a next step, as every other `report_share` refusal does.
- `graph_training_only` (stop 7): say what "full Explore" means (an Explore run that is not
  EDA-only).
- `graphical_models.py:274` (stop 8): the docstring says the caller passes the Training rows'
  arrays, without "alone".
- The label line (stop 9): a reader who jumps to a later finding can tell what its label means.
  Keep it offline and keep the page's size bounded.
- `top_terms`: its text no longer names a Confirmation source or an `m_tc` cost that no longer
  holds after 10 removed `top_terms_of`'s Confirmation arm.

## Files

- `eda_helper/workflows.py`, `report_topics.py`, `rules.json`, `report_share.py`, `run_file.py`,
  `report_shared_topics.py`, `graphical_models.py`, `text_features.py`, the regenerated
  `dashboard.html` and `guide.html`
- `docs/main-readme.md`, `docs/adr/0002-report-topics.md`, `docs/guide/` entries that name
  `top_terms`' cost or source, and `copilot/*.md` and `tools/copilot_tasks/*.toml` only where
  they quote a changed sentence
- the tests of each

## Done when

- Each item made, or answered in the Answer with a reason.
- The beginner reader has read the changed sentences; report linked here.
- Copilot files stay at most 9,000 characters.

## Answer

Every item is made. Explore's, Effects' and Forecast's Confirmation questions are their own again, quoted in the README and ADR 0002. An old run with only `report.html` refuses with `only_report_html` ("Start a new run"). A write or rename into the destination refuses with `cannot_write`, naming it; a Report fault is named in words (`fault_unreadable`, `fault_missing_entry`, `fault_wrong_kind`). The module help and README say an empty `report.topics` publishes no Topic pages and an empty `report.export_topics` is refused. `DECLARED` points to the Confirmation Topic's check. `none_completed` names a next step. `graph_training_only` names `analysis.explore` at "full", not EDA-only. Stop 8's docstring already read "Pass only the Training rows' number arrays", without "alone": no change. A later finding's label carries its meaning as hover text (offline, no size growth). `top_terms` names no Confirmation source or `m_tc` cost. Beginner reader: [`../reports/11-beginner-reader.md`](../reports/11-beginner-reader.md).

## Comments

- Tests phase: `test_report_topics.py` (each Workflow's Confirmation question through `Contribution.question`/`TOPICS`, and the ADR's per-Workflow tables and README quoting it), `test_report_share.py` (`export_topics`: `only_report_html`'s new sentence, `none_completed` naming a next step, a damaged record named without a raw `'notes'`, a destination that can't be written or renamed into refused with its own sentence naming it), `test_report_shared_topics.py` (`LABEL_MEANINGS[DECLARED]` names Confirmation; a later finding's status line links to its label's meaning or carries it as a `title`), `test_run_file.py` (the module help on empty `topics`/`export_topics`; `refuse_beyond_training` names `analysis.explore` or EDA-only), `tests/repo/test_readme.py` (the same wording in the README), `test_text_features.py` (rules.json's `top_terms` cost and `m_tc` size), `tests/repo/test_guide_and_glossary_wording.py` (the top-terms guide entry claims no Confirmation check; replaces Q25's pass-rule test, which ticket 10's removal of the check made wrong). Stop 8 (`graphical_models` docstring) already reads "Pass only the Training rows' number arrays", without "alone": no test added.
- Implement phase: Effects' and Forecast's Confirmation questions through `Contribution.question`, Explore's in `TOPICS` (ADR tables and README follow); rules.json's new `only_report_html` and `none_completed` (next step: check `report.topics`, then `run.go()`), and a new `cannot_write` sentence naming the destination; `report_share._verified_export` turns a Report fault into words (a missing record key, a wrong-kind entry, an unreadable file) while any write or rename into the destination refuses with `cannot_write`; `DECLARED` now points to the Confirmation Topic for its check; a later finding's label carries its meaning as a `title` (hover text) rather than an in-page link, since a later finding may sit on another page; `graph_training_only` names `analysis.explore` at "full", not "eda" (EDA-only); `top_terms`' cost loses `m_tc` (size removed) and its source and guide entry name no Confirmation check (the entry now calls each list Exploratory). Regenerated `guide.html` and `dashboard.html`.
- Review fixes: the export's fault phrases moved into rules.json's `report_share` sentences (`fault_unreadable`, `fault_missing_entry`, `fault_wrong_kind`), so every refusal word is in one file; `_verified_export` returns from its `try` and refuses once below the handlers; the write-or-read test is a named `_is_destination_fault`. `_body`'s label and its HTML now have their own names (`label`, `label_html`).
- Declined (Standards 2, breadth): `candidate.parent` is the `TemporaryDirectory` made for this export alone, not the destination's parent, so a source Report beside the destination is never mistaken for the destination; the predicate's docstring now says so.
- Declined (Standards 4, second `_status` call): `shared_sections` needs the label to pick the first finding to explain and `_body` needs it to draw; passing it in would widen `_body` for one cheap pure lookup.
- Declined (Standards 5): `test_report_topics.py`'s `test_each_workflow_asks_its_own_confirmation_question` and `test_each_confirmation_question_is_quoted_in_its_workflow_s_own_words` hold all three questions across `TOPICS`, `Contribution.question`, the ADR tables and the README, so a drift fails a test. Standards 6: the README is the user's copy of `run_file`'s docstring sentence by design.
- Spec: the Answer and the beginner reader's report are the finish phase's; Stop 9's hover text was the chosen offline, no-size way (the first finding of each label still prints its meaning in full); `text_features.py` needed no change.
- Wording phase: beginner reader's report, [`../reports/11-beginner-reader.md`](../reports/11-beginner-reader.md). Fixed: stop 1 (`DECLARED` says why it can be primary and when a Confirmation check exists), stop 3 (top-terms names which rows and how: a later batch, in a new run), stop 5 (the fault phrases name `publication.json` and quote the entry key). Regenerated `guide.html`. Left for the user: stops 2, 4 and 7 (their sentences are pinned word for word by the tests phase's tests), 6 (a visible hover cue is a page change), 8 (where Training is chosen), stop 1's "what this finding is", stop 5's ValueError passthrough, and the two claims-more notes.
