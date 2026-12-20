Beginner-reader report, ticket 09 (shared Topic wording), worktree <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-09, diff against d4fedd7.

Scope: nothing a user sees changes in this diff. `impact_html`, `impact_graph`, the history preview and `IMPACT_GRAPH_ID` move unchanged from `eda_helper/report_prepare.py` to `eda_helper/report_shared_topics.py`. The only edit to their code is `page.escaped_text` becoming `escaped_text`, which produces the same output. Neither module is in the public API, so the cheat sheet, the public docstrings, the Workflow notebooks and the Statistics guide don't change. The other changes are internal: the module docstring of report_shared_topics.py and two rows in docs/agents/standards.md. I read the Report sentences the moved code writes, since this ticket now makes them shared wording. I did not run the byte check, because the ticket leaves it to the finish phase.

STOPS
1. eda_helper/report_shared_topics.py (impact_html): "The Clean dataset profile records N Raw rows, N checked after cleaning and N kept after quality checks. The Split left N of the retained rows out of fitting and scoring."
   I expected one word for each population. Instead one sentence says "kept" and the next says "retained", so I had to work out whether they are the same rows. "Out of fitting and scoring" also made me wonder whether this means the Validation or Test part, or rows the Split dropped entirely (the "left out" column). Held me: a reread, and the second half is still a guess.
2. The same Topic appears under two headings: Describe's "Before and after preparation" (report_prepare.preparation_impact, used by Describe) and Explore's "Raw and Clean comparison" (eda_helper/report_explore.py:243). CONTEXT.md:447 defines only "Before and after preparation". Moving one wording into one place makes this mismatch stand out more. A reader who meets "Raw and Clean comparison" in an Explore Report finds no glossary entry for it. Held me: a glossary lookup (one stop). The ticket already leaves this to the user as a decision.
3. eda_helper/report_shared_topics.py (impact_html, no history): "Training comparisons are unavailable. There is no saved preparation history for this Clean dataset."
   Nothing tells me what to do about it: rerun Prepare, or save something. Compare the graph's note, "...so the Raw and the Clean data can't be drawn side by side", which at least says what is missing from the page. Held me: a moment.
4. Same function: "Raw Training comparison unavailable for <column>. The column covered N of N rows." I could not tell whether "covered" means non-missing values or rows the summary reached. Held me: a moment.
5. Same function, table note: "A dash means the profile has no summary for that measure." The word "profile" here, the Clean dataset's preparation history, collides in my head with the Prepare profile step. Held me: a moment.

OVERCLAIMS
None. The moved sentences report counts and shares only. They claim no cause, no certainty and no significance.

THREE COSTLIEST
1. Stop 1: "kept" vs "retained", and what "left out of fitting and scoring" means.
2. Stop 2: the same Topic is called "Before and after preparation" in Describe and "Raw and Clean comparison" in Explore, and the glossary has only the first.
3. Stop 3: the "no saved preparation history" line names no next step.

None of these comes from the diff. All of them were already in the text before this change; moving the wording into one module just puts them in the one place now worth fixing.
