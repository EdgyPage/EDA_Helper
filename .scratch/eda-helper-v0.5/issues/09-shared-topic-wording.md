# 09: Shared Topic wording

Type: task
Status: resolved
Blocked by: 01

## What to build

[D17](../decisions.md#d17---the-05-notes-drain-into-this-map), from the 0.5 notes' "Report
Topics" item. The shared Topics' renderers (`report_shared_topics.py`) decide their sections,
but each Workflow writes its own text, so one Topic reads differently by Workflow. Move each
shared Topic's wording into its renderer, the Workflows passing only their evidence.

- **First, what the Workflows share.** The notes say moving the text needs the Workflows to
  share the steps they read, Describe's and Explore's preparation comparison for one. List,
  for each Topic two or more Workflows contribute to (`workflows.py`'s `topics`), which
  evidence each passes, and move the wording only where the evidence is the same kind.
- **Diagnostics and Hypothesis testing.** Explore and Experiment both publish them from
  unrelated steps, so they share a name, not evidence. Lay out what each holds; if sharing a
  renderer would change what a Report shows, put that to the user in this ticket before
  building it (what a Report shows is theirs).
- This is a refactor: every Report the same, byte for byte, unless the user decides a change.

## Files

- `eda_helper/report_shared_topics.py`: each shared Topic's wording.
- The `report_*` Workflow modules that contribute to a shared Topic (`report_describe.py`,
  `report_effects.py`, `report_experiment.py`, `report_experiment_checks.py`,
  `report_explore*.py`, `report_forecast.py`, `report_periods*.py`, `report_prepare*.py`),
  which pass evidence instead of sentences. Not `report_library.py`, which 03 owns this
  stage.
- `tests/toolbox/test_report_shared_topics.py` and the Report test files of the modules
  changed.
- `docs/agents/standards.md`: the shared renderers' row.
- This ticket.

## Done when

- Each shared Topic's wording is in one place; a Workflow's renderer passes evidence, not
  sentences.
- The byte check passes, or each changed page is a user decision recorded here.
- `docs/agents/standards.md`'s table of where each thing is built names the shared renderers.

## Comments

- Tests phase: `tests/toolbox/test_report_shared_topics.py`'s `test_the_preparation_comparison_is_worded_once_in_the_shared_module`, `test_the_preparation_comparison_without_its_history_says_why` and `test_the_standard_s_one_function_table_names_the_shared_renderers` pin the seam `report_shared_topics.impact_html`/`impact_graph` (the Raw and Clean comparison Prepare, Describe and Explore read from one saved preparation history, moved from `report_prepare`, defined nowhere else) and the one-function table naming `report_shared_topics.<each shared Topic>` and those two; `test_report_prepare.py`'s two `impact_html` tests now call it there. Same-kind evidence found: only the preparation comparison (Describe's "Before and after preparation" with a graph vs Explore's per-dataset "Raw and Clean comparison" without one: unifying their headings or graph changes a Report, so the user's); drift's wording is already one function (`report_explore_drift.drift_html`, L5, reads L4 step ids, so it can't move to L3 as is); the other shared Topics read unrelated steps.
- Implement phase: moved `impact_html`, `impact_graph`, their history preview (`_history_html`, `_history_cell`, `_HISTORY_ROWS`, `_HISTORY_CHARACTERS`) and `IMPACT_GRAPH_ID` unchanged from `report_prepare` into `report_shared_topics` (its docstring now says where Workflows share evidence the wording is written there once); Prepare, Describe and Explore call it there, so every Report stays byte for byte the same. standards.md's one-function table gains a row for the nine shared Topic renderers and one for the comparison. Left open for the user, as the tests phase said: unifying Describe's "Before and after preparation" and Explore's "Raw and Clean comparison" headings or graph. Corrected the tests phase's no-history assertion to the escaped text the page has always shown (`can&#x27;t`), since changing the output would break the byte-for-byte rule.
- Review fixes: `report_shared_topics.py`'s moved code now calls the module's bare `escaped_text` like the rest of it (Standards smell 1); same output.
- Review fixes, answering Standards smell 2 (move the comparison to its own `report_*` module): declined; the docstring names the purpose and it is the only Raw-and-Clean wording, so a module of its own waits for a second.
- Review fixes, Diagnostics and Hypothesis testing laid out (Spec): Hypothesis tests: Explore's (`report_explore.hypothesis_testing`, section `declared`, "Declared hypotheses") reads the `predictors_against_targets` step's primary claims on eligible Training rows, Holm-limited per Target, with a declared figure per profile; Experiment's (`report_experiment.hypothesis_testing`, section `declared-hypotheses`, "The declared hypotheses") answers the objective's hypotheses once each from `experiment_effects`, with a Pareto of each named Target's saved effects. Model checks: Explore's (`report_explore.diagnostics`) is one "Model checks" section per Target from the `models` step's winner checks and predictions figure; Experiment's (`report_experiment.diagnostics`) is one section per Target with a residual Q-Q plot drawn from the refit design, or a Logit note for a yes/no Target. Different evidence (claims vs effect tables; fitted models vs a refit design), so no renderer is shared; sharing one would change section keys, labels and text, a Report change left to the user, not built here.
- Review fixes, byte check (Spec): the check compares commits (`tools/byte_check.py check d4fedd7` builds HEAD), and this phase does not commit; it is for the finish phase to run on the ticket's commit and cite here. The change is a pure move with no wording edits.
- Wording phase: the beginner reader's report is [reports/09-beginner-reader.md](../reports/09-beginner-reader.md). It finds nothing the diff changed for a user; its five stops are all in Report sentences that predate the move, so fixing any changes Report bytes, which this refactor leaves to the user. Left for the user: (1) "kept" vs "retained" and what "left ... out of fitting and scoring" means in the row-count sentence; (2) "Before and after preparation" vs "Raw and Clean comparison" headings (already the user's); (3) the no-history line names no next step; (4) "covered" in the per-column unavailable line; (5) "profile" in the table's dash note.
- Fix phase: `test_row_loops`'s sweep caught a loop over two columns that dev's 31b19a6 left in `report_explore_cards._cox_coefficients_shown` (a `report_explore*.py` file, so in Files); its terms are now built a column at a time with `cox_term_text_of`'s wording (`[predictor = level]`, the bare name where the level is empty), the same text, and the unused import goes. The wording now lives in two places (model_cards' function and this column form), for the reviewer to judge.
- Finish phase: byte check `tools/byte_check.py check d4fedd7` against the ticket's commit: pass, 1870 files the same once per-run noise is out.
- Merge: the Cox card's column-at-a-time terms came from dev's `8999da4` instead, where
  `model_cards.cox_terms_text_of` is the one source of a term's wording; this branch's copy
  in `report_explore_cards` was dropped, which answers the builders' question on keeping two.
