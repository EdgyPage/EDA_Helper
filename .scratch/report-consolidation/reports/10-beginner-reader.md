Beginner reader: ticket 10 (08's remainder), worktree .claude/worktrees/rc10, diff against 361c3e6

Scope: I read only the user-facing text this diff changes or adds: the rules.json sentences, report_share refusals, report_shared_topics labels, the Confirmation question in the ADR, README and workflows, and the run_file help, plus the graphical_models, text_features, cache and column_types docstrings. I checked each against the code it describes. I did not run a Workflow. CONTEXT.md lookups: 2 (Declared hypothesis, Checked on Confirmation).

## Stops

1. eda_helper/rules.json:9482 `only_report_html`: "Rebuild it first with run.rebuild_report(), which writes a separate Report from the run's Checkpoints."
   - Expected: after the rebuild, `run.export_topics(...)` works.
   - What I found: `rebuild_report` writes to `<run>/rebuilt-N/` (report_history.rebuild_folder, line 557). `export_topics` reads `<run>/overview.html`, and `report_share.export_topics` refuses whenever `report.html` exists without `overview.html` (report_share.py:283). So a rebuild leaves the run in the same state, and the same refusal comes back.
   - The sentence beside it, rules.json:9481 (`no_sharing_records`), says the opposite: "A rebuild doesn't make it: export_topics reads the original Report." The `run.export_topics` docstring (run.py:254-255) also says "This reads the original publication even after a rebuild."
   - The two refusals send the reader in a loop. Nothing says to point export at the rebuilt folder, or that a new run is the only way out.
   - Cost: stuck.

2. eda_helper/rules.json:9487 `cannot_verify`: "The published Report could not be verified for sharing. The fault found: {error}."
   - `{error}` is a raw Python exception string from `except (OSError, KeyError, TypeError, ValueError)` (report_share.py:295-297). A KeyError would read "The fault found: 'topics'", which I would have to guess at.
   - The same `except` also wraps the temporary-folder write and the rename into the destination. A full disk or a permission error on the destination would be reported as "the published Report could not be verified", and the reader is told to restore the run folder, which is the wrong fix.
   - Cost: a reread, then stuck on what to do.

3. docs/main-readme.md:820 "`report.topics` selects none; `report.export_topics` names at least one Topic." and eda_helper/run_file.py:131 "An empty list of `topics` selects none; `export_topics` names at least one Topic."
   - "names at least one Topic" reads as a description, as if an empty list of export_topics still named one. It is really a requirement: an empty list is refused.
   - In the README, "An empty" ends the line before, so the subject is split, and "`report.topics` selects none" reads as if topics always selects none.
   - I also had to work out what a Report that selects no Topics produces. Nothing says.
   - Cost: a reread.

4. docs/adr/0002-report-topics.md:177 (Forecast) and :134 (Effects), and docs/main-readme.md:733: "Which findings held up on rows set aside for checking?"
   - Forecast's Confirmation section (report_forecast.confirmation, lines 165-176) shows the selected method's MAE and MASE on the Confirmation weeks. It holds no "findings", and its unit is weeks, not rows.
   - Effects' section holds estimates.
   - I expected the question to name what the section answers, as the dropped "How accurately did the selected method predict unseen weeks?" did. The ticket's Answer flags this for the user to confirm.
   - Cost: a moment per Workflow, longer for Forecast.

5. eda_helper/report_shared_topics.py:115 `DECLARED`: "Declared hypothesis: a claim about a Target written in the Objective before the run saw its results. This finding is the run's test of it."
   - The label is given when `claim.primary` is true and the claim is not checked on Confirmation (`_status`, line 126). CONTEXT.md:77 says the Confirmation part's checks are what make a declared hypothesis primary.
   - So I could not tell which test this is: the main one, or a pre-Confirmation one with the real test elsewhere. README:735-736 says "Read the separate test of a Declared hypothesis", which suggests the separate test is somewhere else.
   - Cost: a reread and a glossary lookup.

6. eda_helper/rules.json:9484 `none_completed`: "No Topic in this Report completed, so there is nothing to export."
   - It is clear, but there is no next step: why a Topic doesn't complete, or what to run.
   - Every other report_share refusal names an action.
   - Cost: a moment.

7. eda_helper/rules.json:754 `graph_training_only` (moved, wording unchanged): "Model curves need Validation in full Explore."
   - "full Explore" isn't explained in the refusal. It means an Explore run that is not EDA-only (run_file.py:337).
   - Cost: a moment.

8. eda_helper/graphical_models.py:274: "Supply the Training rows' number arrays alone, in row order."
   - I expected the function to take or check which rows are Training. Now it takes any arrays and trusts the caller.
   - "alone" made me reread: alone as in without other parts, or without the `training` argument?
   - Cost: a moment.

9. eda_helper/report_shared_topics.py:113, 115: the status line reads "<population> · Exploratory", followed by "Exploratory: the run found this ...".
   - The explanation line appears only under the first finding with each label on a page. A reader who jumps to a later finding sees the bare word "Exploratory" or "Declared hypothesis" with no explanation.
   - Cost: a moment.

## Sentences that claim more than their numbers show

- eda_helper/rules.json:7087 (top_terms "source", embedded in dashboard.html): "... each level's log-odds ratio with an informative Dirichlet prior (Monroe, Colaresi and Quinn 2008), checked on a sample of Confirmation rows; own count".
  - This diff removed the Confirmation check from `top_terms_of`, and before it both callers passed an empty one. The sentence claims a confirmatory check that never happens.
  - rules.json:2197 (`m_tc`: "Confirmation rows the top terms are checked on"), the `m_tc` term in the top_terms `big_o` and `time` (from 7037), and the `n_c` entry are stale for the same reason. This drift sits outside the ticket's Files.
- docs/adr/0002-report-topics.md:97, :134, :177 and docs/main-readme.md:733: "Which findings held up ...".
  - "Held up" suggests a pass/fail verdict. The sections give a score or estimate with no stated threshold for holding up, and Forecast's gives an accuracy figure only.
- eda_helper/report_shared_topics.py:115-116: "This finding is the run's test of it."
  - It reads as the definitive test of the declared hypothesis. The glossary implies that is the Confirmation check (stop 5).
- eda_helper/rules.json:9487: "The published Report could not be verified".
  - It asserts a verification failure for errors that may come from writing the destination (stop 2).

## Three most costly stops

1. rules.json:9482 `only_report_html`: telling the reader to rebuild leads back to the same refusal, and contradicts `no_sharing_records` (rules.json:9481) and run.py:254-255.
2. rules.json:9487 `cannot_verify`: the fault is a raw exception text, and write errors on the destination are blamed on the published Report, with the wrong fix.
3. The Confirmation question "Which findings held up on rows set aside for checking?" for Forecast (ADR:177) and Effects (ADR:134): it doesn't name what those sections show (a method's accuracy on weeks, or estimates). This is the open choice in the ticket's Answer.
