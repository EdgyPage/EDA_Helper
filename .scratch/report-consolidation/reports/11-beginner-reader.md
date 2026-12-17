Beginner reader report: ticket 11 (rc11 worktree, diff against 4db6370)

I read the changed user-facing text: the three Confirmation questions (report_topics.py, workflows.py, ADR 0002, main-readme.md:733), rules.json report_share sentences (only_report_html, none_completed, cannot_verify plus the new fault_* phrases, cannot_write), graph_training_only, LABEL_MEANINGS[DECLARED] and the new hover label (report_shared_topics.py), run_file.py:131 / main-readme.md:820, and docs/guide/top-terms.md.

STOPS

1. eda_helper/report_shared_topics.py:116-117, DECLARED: "Declared hypothesis: a claim about a Target written in the Objective before the run saw its results, so it can be a primary finding. Its check on the Confirmation part, where the run made one, is in the Confirmation Topic."
   I expected the label to tell me what the finding in front of me is. The old text did ("This finding is the run's test of it"). The new text tells me where the other check is but not what this one is: a Training estimate, an exploratory look, or a preliminary test. "Primary" is not explained anywhere I can reach, and CONTEXT.md and the README don't define it in this sense. "can be" leaves me unsure whether this one is. "where the run made one" made me wonder when the run doesn't make one. Held me: reread, then a lookup in CONTEXT.md:77.

2. eda_helper/report_topics.py:41, Explore's Confirmation question: "How did the selected results score on rows set aside for checking?"
   "selected" stopped me. In the same README section (main-readme.md:813-821), "select" means the Topics I choose with report.topics, so I first read it as "the results I selected". It actually means what the run picked, such as the chosen model. "results ... score" also reads oddly, since a model scores and a result doesn't. Declared hypotheses' tests are on this page too, and they aren't "selected". Held me: a reread. Something like "the run's chosen model and strongest findings" would not need one.

3. docs/guide/top-terms.md:57-58: "A list can't tell a real difference from chance either: before acting on a term, check that it repeats on rows the run didn't see."
   I expected to be told how. The Toolbox used to do this check on Confirmation and now doesn't. I don't know which rows "the run didn't see" (Confirmation? new data?) or which tool to use. "Going further" didn't answer it. Held me: stuck. I can't act on the advice.

4. eda_helper/rules.json only_report_html: "This run's Report predates selective sharing, so it can't be exported. Start a new run to publish a Report you can export Topics from."
   "Selective sharing" isn't in CONTEXT.md. It is a phrase from the code (report.py:168), not a named feature I know. The neighbouring no_sharing_records says almost the same thing ("published before selective sharing ... Start a new run"), and I couldn't tell whether the two cases differ for me. I also wondered whether a new run reproduces the same results, which the sentence doesn't say. Held me: a moment.

5. rules.json cannot_verify plus fault_missing_entry, as the composed refusal reads: "The published Report could not be verified for sharing. The fault found: its publication record has no topics entry. Restore the run folder ..."
   "publication record" isn't a glossary word, and no file name is given, so I can't find it. The entry key appears bare ("no topics entry"), and it reads like the English word "topics" rather than a key name. The ValueError path still passes str(error) through raw (report_share.py, `fault = str(error).rstrip(". ")`), so the raw-exception wording ticket 11 meant to remove can still reach me there. Held me: a moment.

6. report_shared_topics.py `_body`, the hover-text label (`<span title="...">`).
   On a later finding, the label "Declared hypothesis" or "Exploratory" looks like plain text. Nothing tells me to hover, and hover text doesn't show on a touch screen or a printout, so I would scroll back to find the first explained one. Held me: a moment.

7. eda_helper/workflows.py:345, Effects' question: "How did the estimates compare on rows set aside for checking?"
   "Compare" with what? I guessed "with the earlier estimate", which report_effects.py:909-911 confirms, but the question doesn't say so. Held me: a moment.

8. rules.json graph_training_only: "... Model curves need Validation, in an Explore run with `analysis.explore` at \"full\", not \"eda\" (EDA-only)."
   Clear now. "Choose Training alone for column graphs" (unchanged) still doesn't say where I choose it. Held me: a moment.

No stop: run_file.py:131 / main-readme.md:820 (empty topics / export_topics), none_completed (it now names a next step), cannot_write, and the ADR tables.

SENTENCES READ AS CLAIMING MORE THAN THE NUMBERS SHOW

- report_shared_topics.py:116, "so it can be a primary finding". This gives the finding a status because it was written down in advance, beside a finding that isn't the primary test. A reader can take the label as raising this result's weight.
- docs/guide/top-terms.md:35-36, "The run found them by looking through the data, so each list is Exploratory". This is fine. But the next paragraph (unchanged, around line 47), "A term is listed only when its whole interval lies above 0", sits beside "Many words are compared at once, so a few reach a list by chance", and I read the listing rule as a significance filter with no correction for many comparisons. That isn't new in this diff, but now that the Confirmation check is gone, nothing guards it.

THREE COSTLIEST STOPS
1. top-terms.md:57-58, "check that it repeats on rows the run didn't see": stuck, no way to act.
2. report_shared_topics.py:116-117, the DECLARED meaning: it no longer says what this finding is, and "primary" is undefined.
3. report_topics.py:41, "How did the selected results score...": "selected" collides with Topic selection in the README.
