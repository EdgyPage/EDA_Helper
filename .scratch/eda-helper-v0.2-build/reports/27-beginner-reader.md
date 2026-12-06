Beginner-reader report for build ticket 27, "Compared with <run>" (the b27 worktree, diff against fd4a272)

What I read: the new docstrings in `eda_helper/comparing.py` and in `eda_helper/report.py` (lines 26-29 and 710-716). I also ran things to see what a user sees, with all output kept in the scratchpad:
- The fast test's two made-up runs, to see the section.
- Each of the four refusals through `run.go()`, using a script that only reads (`<scratchpad>\s27\refusals_demo.py`).
- A fix-and-rerun after a refusal (`<scratchpad>\s27\rerun_demo.py`).
- The slow test, which runs the example twice. Its second run's Report is at `<scratchpad>\pt2\popen-gw0\test_two_runs_of_the_example_g0\study\run-explore-second-1\report.html`. As the ticket says, that test fails on "worse" and "best".

The section uses no new statistical method, so there was no new Statistics guide entry to read. Nothing in the diff touches the cheat sheet or the notebooks: `comparing` is not one of the fourteen names a user calls.

## Stops

1. **The refusal comes only after the whole run.**
   - Where: `comparing.py:114-117`, and `report.py:714-716`, which calls the check while the Report is being written.
   - What I saw: in every refusal case, go() first printed "Step 1 of 2 ... done" and "Step 2 of 2 ... done", and only then "compare_with names run-explore-look-1, which hasn't finished...". No Report was written.
   - What I expected: `refusals.py:3` says "A refusal stops whatever was asked, before anything is written". Yet the Checkpoints and Data packet were already written.
   - What confused me: the message doesn't say whether fixing `compare_with` means rerunning every step. I had to run it to learn that the steps are kept from their Checkpoints and only the Report is written again. On real data that is the difference between seconds and a 30-minute rerun.
   - The Dashboard's intro (`dashboard.py:400`, "An earlier run whose results the Report sets beside this run's.") and `run_file.py:86-87` don't say the earlier run must be finished and of the same Workflow. So the user first hears it at the end of the run.
   - Held me: stuck.

2. **Wrong article in a refusal.**
   - Where: `comparing.py:111-113`, `f"a {earlier_file['workflow']} run, and this is a {workflow} run"`.
   - What it prints: "...a prepare run, and this is a explore run".
   - Held me: a moment.

3. **The "hasn't finished" refusal explains the mechanism.**
   - Where: `comparing.py:115-117`, "which hasn't finished: its Run summary, written with its Report when its run.go() runs to the end, isn't in its Data packet."
   - What I expected: a plain test I can check myself, such as "it has no Report yet".
   - What confused me: I had to look up Run summary and Data packet in CONTEXT.md, which counts as a stop.
   - Held me: a reread.

4. **92 score lines, and nothing says the estimates match.**
   - Where: the example Report's section, built by `comparing.py:171-173` and 209-212.
   - What I saw: "order_value: 92 scores of its models on the Validation part, open to read". The only change between the runs was confidence 0.95 to 0.9, so every estimate is the same and only the intervals moved. I had to scan all 92 lines to find that out.
   - What I expected: a line such as "every estimate is the same in both runs; the intervals differ by level".
   - Held me: stuck, because of the length.

5. **Measure names appear bare, unlike in the run's own Report.**
   - Where: `comparing.py:210`, `measure.replace('_', ' ')`.
   - What I saw: "r2" in the fast test, and in the example "skill", "skill against baseline", "large miss share", "share at or below" and "p90 error".
   - What I expected: the run's own Report says "R²" and "skill against the baseline model ... (0 is no better than the baseline, 1 is no miss at all)".
   - What confused me: here I had to guess the difference between "skill" and "skill against baseline", and what counts as a "large miss". Every model's large miss share is 0.1, which looks fixed by design.
   - Held me: a reread, plus a guess.

6. **An estimate outside its own interval.**
   - Where: the example Report: "baseline (full), skill against baseline: 4.441e−16 (90% interval 0 to 0, n = 11,230) here".
   - What confused me: the estimate lies outside its own interval, and floating-point noise is shown as a score. I couldn't tell whether this was a bug or just zero.
   - Held me: stuck.

7. **What "(full)" means.**
   - Where: model labels such as "baseline (full)" and "ols (full)".
   - How I worked it out: `__init__.py`'s `model(..., predictors="full")` suggested it is the Predictor set.
   - Held me: a moment.

8. **Pairing the two halves of a score line.**
   - Where: `comparing.py:209-212` and 221. Example line: "ols, r2: 0.8125 (90% interval 0.7913 to 0.8337, n = 400) here; 0.7768 (95% interval ...) in run-explore-look-1".
   - What confused me: "here" comes at the end, after two parentheses, so I had to reread to see which half belongs to which run.
   - Held me: a reread.

9. **Step titles with colons of their own.**
   - Where: `comparing.py:244`, `f"{titles[step]}: {...}"`. Example: "Find the Segments, groups of Units the models predict worse than the rest, and the Leads: Segments where every model does, pointing to something the data doesn't measure: 71.2 seconds here, 64.95 seconds in run-explore-first-1".
   - What confused me: the title holds a colon, so I had to hunt for where the times start. The same title also uses "worse", and "Score the best models" uses "best", which are the words the section promises not to use.
   - Held me: a reread.

10. **The Checkpoint sentence.**
    - Where: `comparing.py:246-247`, "A step kept from its Checkpoint counts the seconds of the sitting that ran it."
    - How I worked it out: I looked up Sitting in CONTEXT.md, which counts as a stop. Then I saw it means "not 0 s".
    - Held me: a reread.

11. **Step times change with nothing to explain why.**
    - Where: the example's step-time list, for example "Show each Predictor's whole distribution...: 1.857 seconds here, 3.745 seconds in run-explore-first-1".
    - What confused me: the times halve, right under a Run-file difference that says only "confidence: was 0.95, now 0.9". Nothing says times vary with the machine's load, so I wondered whether the confidence change made it faster.
    - Held me: a moment.

12. **Hard to spot what changed in a long list setting.**
    - Where: `comparing.py:134-137`. The fast test shows "objective" as a bare lowercase key, then "targets: was [{"target": "revenue", "predictors": ["staff"], "notes": ""}], now [{...}, {"target": "late", ...}]".
    - What confused me: I had to reread the JSON to find the one added Target.
    - Held me: a reread.

13. **Whether the runs used the same rows.**
    - Where: `comparing.py:83-86`, "the two runs may have read, split and chosen on different rows".
    - What I expected: to be told whether they did. In the example, n = 11,230 and the estimates match in both runs, which suggests the same rows, but the section doesn't say.
    - Also: the module docstring (`comparing.py:15-17`) lists "split, cleaned and chosen", which is not the same list as the Report's.
    - Held me: a moment.

14. **The two cases where 0 crosses an interval.**
    - Where: the example's bias lines. "gradient_boosting (full), bias: −2.223 (90% interval −3.118 to −0.1449) here; −2.223 (95% interval −3.536 to 0.05718)". quantile_median does the same.
    - What confused me: with the Green Belt habit of checking whether an interval holds 0, these read as a bias that "became significant". Nothing warns that intervals at different levels can't be read that way.
    - Held me: a moment.

15. **No Artifact named behind the numbers.**
    - Where: `__init__.py:1-2` promises "every claim cites the Artifact behind it".
    - What I saw: the section's scores and times name no Artifact id. They are described only as "read from the two runs' Run files and Data packets".
    - Held me: a moment.

16. **Confirmation-part scores are not compared.**
    - Where: `comparing.py:171-173`, "on the Validation part".
    - What confused me: the run's own Report leads with the Confirmation-part scores ("Checked on Confirmation"), but those are not set side by side here. I wondered why.
    - Held me: a moment.

## Sentences that claim more than their numbers show

- **"The two Run files hold the same settings, leaving out the Proposals and the day each Decision was made."** (`comparing.py:132-133`) This is true of the two files, but it reads as "the runs are the same". It says nothing about the data the named Clean dataset held when each run read it. I didn't check whether Clean dataset names change when the data is rebuilt.
- **The "90% interval" and "95% interval" labels.** `comparing.py:60-62` takes them from each run's current Run file (`confidence_of(self.run_file)`), not from the scores table. If the earlier run's Run file was edited after its Report was written, its old intervals get the new level's label. This is from the code; I didn't run it.
- **"A run has finished once its Run summary is in its Data packet, which the runner writes with its Report."** (`comparing.py:21-22`) This is stated as a certainty. A finished run that is reopened and edited may keep its old Run summary and still count as finished. I didn't verify this.
- **"skill against baseline: 4.441e−16 (90% interval 0 to 0 ...)"** This shows a precision the number doesn't have: rounding noise reported as a score.
- **The step-time list.** No sentence claims a cause, but times listed right under the Run-file differences read as caused by them. No sentence says that run time varies on its own.

None of the section's sentences ranks one run over the other, apart from the ranking words inside the step titles in stop 9.

## The three costliest stops

1. **Stop 1:** the refusal comes only after every step has run, contradicts the "before anything is written" rule in `refusals.py:3`, and doesn't say the steps are kept so only the Report reruns (`comparing.py:114-117`, `report.py:714-716`).
2. **Stops 4 and 5 together:** 92 score lines with bare column names ("skill", "skill against baseline", "large miss share", "r2"), and nothing says the estimates are identical in both runs (`comparing.py:171-173`, 209-212).
3. **Stop 6:** "skill against baseline: 4.441e−16 (90% interval 0 to 0)", an estimate outside its own interval with no explanation.
