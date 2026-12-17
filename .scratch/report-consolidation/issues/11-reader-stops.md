# Ticket 10's reader stops

Type: task
Status: open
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

## Comments
