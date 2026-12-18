Beginner-reader report: build ticket 11 (copilot/05 teaches the Report views)

Worktree: <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/rrb11, diff against c4e5354.

What I read:
- The user-facing changes in copilot/05-reading-a-report.md: the "Reading the overview" section, Patterns P8, P10 and P11, Rules R11, R14 and R15, and the Steps.
- The new tasks T0524 to T0526 in tools/copilot_tasks/05-reading-a-report.toml, because their Report text stands for what a Report says.
- The count change in docs/copilot-eval.md, which gave me no stop.

What I checked the text against:
- eda_helper/page.py (VIEW_SHOWS, the view bar, OPENING_VIEW)
- eda_helper/report_overview.py (the Decide line, HOW_SURE_HEADINGS)
- eda_helper/report_claims.py (pointer_text)
- CONTEXT.md
- copilot/18 and copilot/00

The diff changes no docstring, refusal, Report sentence or Statistics guide entry, so I did not run a Workflow. The wording the text teaches matches what the code writes ("View:", "See the ...", "Where to look:", "?view=").

## Stops (line numbers are copilot/05 unless named)

1. **Lines 36-38:** "Each view holds the same Principal findings, each ending in a pointer to its detail: "See the" and a section, table or Data packet file's row, or Decide's "Where to look"."
   - I expected one plain sentence saying where the detail is.
   - It reads as a template. I couldn't tell whether "each ending" means each view or each finding.
   - "or Decide's 'Where to look'" reads as a second, different pointer. The code (report_overview.py:131) shows Decide repeating the same "See the ..." sentence after "Where to look:".
   - Cost: a reread, close to stuck.

2. **Line 70:** "| P11 | a view, a pointer, a `?view=` link | R15 |", with line 105: "**R15** Quote a pointer as where the detail is, never its contents (R4)."
   - I expected the row for "what is the Decide view?" to lead to what a view shows.
   - R15 only covers pointers. No rule or step sends Copilot back to "Reading the overview", where the views are explained. For "a view" and a `?view=` link, Step 3 ("Write each part by its row") has nothing to apply.
   - I also had to look up R4 to see why "(R4)" is there.
   - Cost: stuck.

3. **Line 35:** "Decide shows how sure each finding is."
   - I expected the file to tell me what "how sure" looks like on the page, and how it relates to R3 and R5's badges (Declared hypothesis, Exploratory, Checked on Confirmation).
   - The Report's Decide headings are "Held up / Did not hold up / Measured ... / Not checked on the rows set aside for checking." (report_overview.py:56-61). Those words appear nowhere in file 05.
   - Nothing links "rows set aside for checking" to the Confirmation part in Terms. Nothing says to keep the heading word for word (R8 lists other labels to keep). Nothing says Decide puts the findings that did not hold up first.
   - So there are two sets of certainty words and no bridge between them. P2 ("can I trust it") → R5 asks for "the badge", which a Decide paste may not carry.
   - Cost: stuck.

4. **Lines 103-104:** "**R14** A model's scores, what P10 names, unusual rows and a time-to-event Target's shares: file `18-...`"
   - "what P10 names" made me go back to the table.
   - R14 also names "unusual rows" and "a time-to-event Target's shares", which no Patterns row lists. A person who says "unusual rows" has no row, so Step 2's "Done when each has one" can't be met. This gap was there before the ticket, but the merge makes it visible.
   - Cost: a reread.

5. **Line 69, P10:** "...capability, Cpk, "which site is best", a reading, Kaplan-Meier, censored Units".
   - The merged list is long, and "a reading" is vague: a reading of what?
   - Cost: a moment.

6. **Line 36:** "Principal findings" and "Data packet" are not in file 05's Terms.
   - I looked them up in CONTEXT.md, so this counts as a stop.
   - Principal findings lead the overview. But line 34 says "A page shows one Report view", so I wondered whether Topic pages hold Principal findings too.
   - Cost: a reread and a lookup.

7. **Line 34:** "A page shows one **Report view**, switched from its `View:` bar."
   - I expected to be told which view a page opens in. It is Evidence (page.py OPENING_VIEW), and the file doesn't say so.
   - This matters for a pasted plain link with no `?view=`.
   - Cost: a moment.

8. **Line 38:** "A link keeps its view, as `?view=decide`."
   - "as" means "written as". "keeps" means a copied link opens in the same view. I had to work both out.
   - Cost: a moment.

9. **Lines 31-32:** "...`report.topics` and `report.export_topics`: what was generated and shared."
   - The colon replaced the old "to check". I reread it to pair topics with "generated" and export_topics with "shared".
   - Cost: a reread.

10. **Lines 29-30:** "Each Topic answers one question, on one page or more, linking to evidence and Model cards..."
    - Does "linking" belong to the Topic or to the page?
    - Cost: a moment.

11. **Lines 133-141, Steps:** "Goal:" is labelled, but the action that used to follow "Action:" now has no label.
    - The pattern is uneven.
    - Cost: a moment.

12. **Line 67:** "| P8 | a model's score, ... the leaderboard, the search | R11, R14 |"
    - I had to check which half goes where: scores go to R14 (file 18), ranking and search go to R11 (file 08).
    - Cost: a moment.

13. **copilot/00 line 60, the index row for 05:** it lists no "view", "Brief/Decide/Evidence" or "?view=".
    - A question about a view may not be routed to 05. This file is outside the ticket's Files.
    - Cost: a moment.

14. **W1 against T0524:**
    - W1 (line 111): "a median of 4.2 days, against 3.1 days across all sites"
    - T0524: "4.2 days against 3.1 days at the other sites"
    - The numbers are the same but the comparison group differs. This text is for developers, not the user.
    - Cost: a moment.

## Sentences that claim more than their numbers show

- **T0526 report:** "Fill minutes are longer on the night shift, with a median of 41 minutes against 27 minutes on the day shift (n = 2,304 orders)."
  - It says "longer" with no interval and no how-sure, though a Principal finding needs one number and its interval (CONTEXT.md).
  - Its good_answer repeats it without saying that the Report gives no interval.
- **T0524 good_answer:** "a gap of 1.1 days with a 95% interval from 0.8 to 1.4 days".
  - The Report says only "Estimate: 1.1 days". Calling it the gap between the two medians relabels it, and comes close to R1's "never compute one".
- **Line 35 (and VIEW_SHOWS in the Report itself):** "Decide shows how sure each finding is."
  - What Decide shows is whether a finding held up on one set of rows set aside. "How sure" reads as broader certainty than that one check gives. This is borderline: it is the Report's own wording.

## The three costliest stops

1. **Line 35, Decide's "how sure":** two vocabularies for certainty with no bridge. Decide's headings ("Held up on the rows set aside for checking.") are not linked to R3 and R5's badges or to the Confirmation part, and there is no keep-word-for-word rule.
2. **Line 70, P11 → R15 (line 105):** questions about a view and a `?view=` link go to a rule that only covers pointers. Nothing sends Copilot to "Reading the overview".
3. **Lines 36-38, the pointer sentence:** a template-like sentence whose "or Decide's 'Where to look'" reads as a second pointer, when it is the same pointer repeated.
