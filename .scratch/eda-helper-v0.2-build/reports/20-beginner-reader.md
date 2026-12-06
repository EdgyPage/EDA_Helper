Beginner-reader report: ticket 20 (the confidence level in words), worktree <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b20, diff against e877db0.

What I read: the changed docstrings in wording.py, report.py, report_*.py and charts_*.py; the new guide entry docs/guide/confidence-level.md; the word diff of the 36 reworded guide entries; copilot/05 and copilot/06. I also ran the ticket's whole effects run at 0.99 into my scratchpad with pytest (`test_report_effects::test_a_run_at_99_writes_its_level_and_never_95`, `--basetemp`) and read the report.html it wrote. That test fails, as the ticket says it would. `level_words` is not public (`__all__` holds only five names), so it adds nothing to the cheat sheet. The ticket changes no Workflow notebook text.

## Stops

1. **Report, effects run at 0.99** (the sentence comes from wording.py `found_edge_sentence`, called with no `level=` at eda_helper/steps_effects.py:1053). The Summary says "Every interval here is a 99% interval; a claim is judged at 1%." A few sections later the page says: "Found in the data: staffing may affect deliveries, or something unmeasured affects both (strength 0.8338, 95% CI 0.7639 to 0.8843, …). Measured again on the Validation part, the strength 0.7511 (99% interval 0.6534 to 0.8241)".
   - Expected: one level, as the Summary had just promised.
   - Confused: was the search run at 95% on purpose and only the check at 99%? The page gives no answer.
   - Held me: stuck.

2. **Same Report, same cause** (`unsupported_edge_sentence`, steps_effects.py:1034). The page says "Not supported by the data: the drawn edge from staffing to orders. Its strength, 0.1593 (95% interval 0 to 0.3387)". The Test ledger row under "Estimate (99% CI)" shows "0.1593 (0 to 0.3387)".
   - Confused: the same numbers carry two levels. I could not tell which label is true without reading code.
   - Held me: stuck.

3. **eda_helper/report.py:775**, the Summary's "a claim is judged at 1%."
   - Expected: α / significance level, the words I know. "Judged" is not in CONTEXT.md (that look-up counts as a stop).
   - Confused: in the effects Report nothing I could see is labelled as passing or failing at 1%. The graph check is judged against a strength threshold, "consistent" is judged by an interval holding 0, and p-values are shown with no verdict. So I couldn't tell which claims are judged, or what happens to one that misses.
   - Held me: reread, then stuck.

4. **docs/guide/confidence-level.md:19 and :29-31.** Line 19: "From 0.8 to 0.999 it runs as written; outside them it runs with a warning." Lines 29-31: "(12 or 13 at 99.9%, the highest level a Run file takes)".
   - Confused: if a level outside the range runs with a warning, 99.9% is not the highest a Run file takes. run_file.py accepts any value between 0 and 1.
   - Held me: reread twice.

5. **docs/guide/confidence-level.md:30**: "so each end of a percentile interval rests on at least 25 resamples (12 or 13 at 99.9% …)".
   - Confused: "at least 25" is broken in the same breath. Nothing says why 25 matters. The docstring of `intervals.resamples_of` ("25 at each end up to 99.8%") is clearer.
   - Held me: a reread.

6. **docs/guide/confidence-level.md:4-6**: "Kind: Method", "Runs as: `intervals.confidence_of`, `intervals.resamples_of`", "Source checked: no".
   - Confused: a level isn't a method. The two functions are ones I can't call. "Source checked: no" made me wonder whether to trust the entry at all.
   - Held me: a moment.

7. **docs/guide/confidence-level.md:13-14**: "every claim is judged at 1 minus it, so at 95% a claim is judged at 5%".
   - Expected: "α = 0.05". The entry never says alpha or significance level.
   - Held me: a reread.

8. **docs/guide/binned-partial-correlation.md:57**: "from Fisher's z: about z / sqrt(n - k - 3) (z is 1.96 at 95%)".
   - Confused: two different z's in one line, Fisher's z and the normal critical value.
   - Held me: a reread.

9. **docs/guide/box-cox.md:60-61** (the same wording is in residual-box-cox.md:49 and yeo-johnson.md:55): "every λ whose log-likelihood is within half chi-squared's point at the run's confidence level on 1 degree of freedom of the best (1.92 at 95%)".
   - Confused: the clauses nest so deeply I had to rebuild the sentence. box-cox.md:69, in Sources, still says "half chi-squared's 95% point".
   - Held me: a reread, close to stuck.

10. **docs/guide/total-effect-model.md:137-145.** Line 137 now says each standard error is read "at the run's confidence level (… 1.96 at 95% …)". Line 141, a few lines on, still says "The difference's interval then reaches 1.96 of those standard errors either side", and line 145 says "far more often than 1 time in 20".
    - Confused: at 99%, is the difference interval made at 1.96 or at 2.576? My 0.99 Report labels it "99% CI".
    - Held me: stuck.

11. **docs/guide/why-no-significant.md:11 vs :14.** Line 11 reads "interval at the run's confidence level (95% unless the Objective sets another)", and line 14 reads "is what a p-value below 0.05 answers".
    - Confused: the bar was made to follow the level in one line and stays fixed at 0.05 three lines later.
    - Held me: a reread.

12. **docs/guide/bootstrap-interval.md:12-13**: "does that 2,000 times or more (see "The confidence level"); the middle share of those measures that the run's confidence level names, 95% unless the Objective sets another, is the interval."
    - Confused: "the middle share … that the level names" only parses on a second pass.
    - Held me: a reread.

13. **Every reworded entry** (accuracy-and-balanced-accuracy, log-loss, mae-and-rmse, r-squared and others): "Each has an interval at the run's confidence level resampling whole Units".
    - Confused: at first it reads as if the level does the resampling. Only two entries say where the level comes from or give the 95% default, and the rest don't point to the new entry. Every worked example still says "95% interval", which sits oddly beside a 99% Report.
    - Held me: a moment, repeated across many entries.

14. **Report Summary, "Every interval here is a 99% interval".**
    - Confused: the same page's Methods appendix copies guide examples at 95% (for example "95% interval $9.50 to $26.50"), so "every … here" isn't literally true of the page. The narrative also mixes "99% interval" and "99% CI" for the same kind of number.
    - Held me: a moment.

15. **copilot/05-reading-a-report.md:74**: "Write a CI's level only as the Report writes it."
    - Confused: does "only as" mean only where it appears, or in the same form? Does it cover "99% interval", which isn't called a CI? The Summary item at :34-35 doesn't say that the Summary now states the level, and the ticket's "95% unless the Objective sets another" isn't there (left out, the ticket says, for the length limit).
    - Held me: a moment.

16. **eda_helper/report.py:171-173**: `DEFAULT_LEVEL`, with the comment "a prepare run's, whose page names no interval of its own".
    - Confused: steps_prepare.py:273 reads the run's level, and suite_transforms.py:557/568 writes it into the Box–Cox and Yeo–Johnson Proposals ("99% interval"). A prepare Report at 0.99 could therefore show 99% intervals with no Summary level sentence, and any graph on it would be drawn with 0.95 (I read this in the code; I didn't run a prepare run).
    - Held me: a reread.

## Sentences that claim more than their numbers show

- confidence-level.md:11-12: "A 95% interval is made so that 95 samples in 100 give an interval holding the truth and 5 give one that misses it." The coverage is only nominal for bootstrap, Wilson, Fisher-z and clustered intervals. total-effect-model.md itself says one such interval "runs a little too narrow".
- confidence-level.md:13-14: "every claim is judged at 1 minus it". Graph checks are judged by a strength threshold and the consistency check by an interval, so "every" is too much.
- confidence-level.md:38-40 sits under the heading "how the Toolbox checks": "The Run file holds it beside the question and the declared hypotheses, and the Toolbox reads no other." Nothing checks that the level was chosen before the results were seen.
- Report Summary (report.py:775), at 0.99: "Every interval here is a 99% interval". On the page it heads, that is false (stops 1, 2 and 14).
- Report (report_effects.py:702 and steps_effects.py:463), at 0.99: "the two differ by −0.04 days (99% CI −0.17 to 0.10), within what chance alone gives with this many Units in each part". An interval holding 0 doesn't show the gap is chance. A wider 99% interval makes "consistent" easier to reach, so the sentence reads as more certain at a higher level, not less.
- bootstrap-interval.md (unchanged context inside a changed hunk): "so that a 95% interval for a mean holds the truth at least 94 times in 100". This states a rule of thumb as a guarantee.

## The three costliest stops

1. Stops 1 and 2 together: "95% CI" / "95% interval" in the effects Report at 0.99, straight after the Summary promises 99%, and the same numbers labelled 99% in the Test ledger. To fix, steps_effects.py has to pass `level=`; that file is outside the ticket's Files.
2. Stop 3: "a claim is judged at 1%". The word "judged" isn't defined anywhere, and the Report never shows what being judged does to a claim.
3. Stop 10: total-effect-model.md keeps "1.96" and "1 time in 20" right after saying the interval follows the run's level. That leaves the 99% consistency verdicts in the Report unexplained (why-no-significant.md's fixed "0.05", stop 11, is the same kind of slip).

The 0.99 Report I read is at <scratchpad>/pt/popen-gw0/effects-report-990/study/run-effects-delivery-1/report.html (the scratchpad, not the repo). I edited nothing.
