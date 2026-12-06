Beginner reader report on ticket 18, the time estimate. Worktree: <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b18, diff against 933c21b.

To see what a user sees, I ran the tests' own helpers (`write_clean_dataset`, `plant_runs`, `estimate_plan`) from a throwaway script, <scratchpad>/b18/show.py. It printed the Proposal evidence, the estimate table and the Run summary caption in five cases: no earlier run, one run, a range, can't estimate yet, and under a minute. No repo file was touched.

What the user reads after three runs (explore on the test's orders data):
"This run should take about 25 minutes (15 to 40): each step's operations at the middle, the lowest and the highest seconds per operation of this Workflow's last finished runs in the Study, up to 3. A step whose operations can be counted only once it runs is left out."
In that run, only `run_plan_proposal` and `clean_dataset_and_objective` have a count. The other 6 of explore's 8 steps are NaN, including `models`.

## Stops

1. eda_helper/run_plan.py:502, `f"{step}: {number_text(round(100 * share))}% of the work"`. Printed, it reads "the work is run_plan_proposal: 50% of the work; clean_dataset_and_objective: 50% of the work."
   - Expected: the step titles the run prints ("Step 1 of 8: Propose the Run plan"). Instead I got Python function names I've never seen.
   - Also confusing: the Run plan is counted as half the run's work, though it is the step running right now. Why would proposing a plan cost as much as reading the data?
   - Held: stuck. I had to open the code to map the names to steps.

2. eda_helper/run_plan.py:500 and 515, "This run should take about 25 minutes (15 to 40) ... A step whose operations can be counted only once it runs is left out."
   - Expected: a time for the whole run. Only the next sentence hints that some steps are missing, and it doesn't say which or how many. Today that is 6 of 8, including the model fitting, which is surely most of the time.
   - I couldn't tell whether 25 minutes is the run or a small slice of it.
   - Held: stuck.

3. eda_helper/run_plan.py:515-517, "(15 to 40): each step's operations at the middle, the lowest and the highest seconds per operation ... up to 3."
   - "(15 to 40)" reads like a confidence or prediction interval. Only after rereading did I see it is the fastest and slowest rate of at most 3 earlier runs.
   - "up to 3" dangles at the end, and the sentence never says how many runs it actually read.
   - With one earlier run it prints "about 25 minutes (25 to 25)" (I ran it). That looks like a bug or false certainty, not "one run read".
   - Held: a reread, then a guess.

4. eda_helper/run_plan.py:23-31, the module docstring, "The time estimate."
   - It opens with a fragment: "Each step's stated count of operations ... and its share of the work."
   - The next sentence's subject, "each step's seconds per operation at their middle (the median), lowest and highest, and for a step with no earlier rate, the median of those over the Workflow's steps", only reaches its verb "scales its operations into seconds" two lines later.
   - Held: stuck. I read it three times and understood it only from the code.

5. Same docstring, line 23, "stated count of operations", against "rough count of operations" in the evidence and caption.
   - Elsewhere it is "stated cost". Are these three different things? I looked up CONTEXT.md "Operation", which says "a rough count of work from the cost's formula (its big O ...)". Counted as a glossary stop.
   - The Proposal never says what an operation is. Only the Run summary caption does.
   - Held: a lookup.

6. eda_helper/run_plan.py:510-513, can't estimate yet. The Proposal says "The Run plan can't estimate yet how long this run takes", but the estimate table beside it still shows seconds (750 / 300 / 1200 per step).
   - I expected the table to be empty, or the Proposal to point at the table's numbers.
   - "yet" promises an estimate will come. Nothing says what makes it come, or what I should do.
   - Held: a reread.

7. eda_helper/run_plan.py:484-485, the estimate table caption, "a step that took no counted time in them takes the median over the Workflow's steps".
   - "took no counted time" for a step that had seconds but no operations count makes no sense to me. "the median over the Workflow's steps" doesn't say a median of what (the seconds per operation).
   - Held: a reread.

8. eda_helper/run_plan.py:507-509, "so the Run plan has no time per operation to say how long this run takes from."
   - The sentence ends on "from", and I had to rebuild it.
   - "finished run" is never defined for the user. Is a run that stopped and was carried on later finished? The definition, "its Run summary is in its Data packet", is only in `earlier_rates`' docstring (run_summary.py:399).
   - Held: a reread.

9. eda_helper/run_summary.py:355, "as the earlier runs' times per operation were more than 3 times apart."
   - "3 times apart" is not a phrase I know. I had to rebuild it as "the slowest was more than 3 times the fastest".
   - Held: a moment.

10. eda_helper/run_summary.py:360, "the Run plan estimated about 25 minutes (15 to 40) for the steps it could count, which took 20 minutes." This is honest and helpful.
    - But it never names the steps it could count.
    - It sits at the very end of an already 10-sentence caption, so I had to hunt for "beside the measured time".
    - Held: a moment.

11. eda_helper/run_plan.py:89, comment "the last to finish", against run_summary.py:400 "the latest is the one whose first piece started last".
    - These disagree on what "last 3" means. The caption and Proposal only say "last 3 finished runs".
    - Held: a moment.

12. eda_helper/run_summary.py:364, `def estimate_text(estimate) -> str | None`.
    - The docstring returns either a time string, the sentinel string "can't estimate yet" (`CANT_ESTIMATE`), or None. As a caller I would have to compare strings to tell the cases apart.
    - The docstring of `step_operations_of` (run_summary.py:139) says "in its order": whose order? I guessed the Workflow's step order.
    - Held: a moment each.

13. CONTEXT.md:340, "Run plan: The list of what a run will make ... with the checks on each column's role." I looked up the Run plan to see whether timing belongs to it. Neither this entry nor the README's step 17 "You get:" (docs/main-readme.md:598-602) mentions the time estimate or the shares, so the new sentences come as a surprise. Neither file is in the ticket's Files; this may be drift.
    - Held: a lookup.

## Sentences that claim more than their numbers show

- eda_helper/run_plan.py:515, "This run should take about 25 minutes (15 to 40)". It states a time for the whole run, but it covers only the steps it could count (today 2 of explore's 8, leaving out models). The next sentence's qualifier does not undo "This run".
- Same sentence, with one earlier run: "about 25 minutes (25 to 25)". A zero-width range from a single run reads as certainty.
- eda_helper/run_plan.py:512-513, "this Workflow's last finished runs in the Study took more than 3 times as long per operation at their slowest as at their fastest". The test is on per-step lowest and highest rates summed across runs, so no single run need have been 3 times slower than another.
- eda_helper/run_plan.py:504-505, "By each step's rough count of operations at this run's sizes, the work is run_plan_proposal: 50% ...; clean_dataset_and_objective: 50%". The shares sum to 100% over the counted steps only, so it reads as the whole run's work split in two.

## The three costliest stops

1. Stop 2: "This run should take about 25 minutes" covers only the 2 counted steps, and the left-out steps go unnamed and uncounted. I would plan my afternoon on a number that leaves out model fitting.
2. Stop 1: the shares are given by function name ("run_plan_proposal: 50% of the work") instead of step titles, and the Run plan counts as half the work.
3. Stop 3: "(15 to 40)" reads as an interval. "up to 3" never says how many runs were read, and a single run gives "(25 to 25)".
