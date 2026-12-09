I read what a user sees in ticket 05's diff against 275ca95, in the worktree at <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b405. The new text is in four places: the `intervals.py` module docstring and its four new public functions (`detectable_difference_of`, `power_to_find`, `is_alike`, `means_are_alike`), two refusals, the extended `wording.not_detected_sentence`, and the new guide entry `docs/guide/detectable-difference.md`. I ran the new functions on the guide's example values and the numbers match: a 0.6 half-width gives a detectable difference of 0.858, shown as 0.9, and the power to find 1.5 is 0.998, shown as 99.8%. The sentence came out exactly as the guide quotes it. None of the new docstrings has a `>>>` example, and neither does any other function in these two modules, so there was no example to read. No Workflow uses these functions yet (ticket 13 wires them in), so no Report shows them.

## Stops

1. **docs/guide/detectable-difference.md:28-30**, "It is figured at the level the claim is judged at: 1 minus the run's confidence level (5% at 95%) for an exploratory finding, and Holm's level for a declared hypothesis, which is stricter".
   - I know Holm only by name. I expected one number, like 5%, but "Holm's level" is never given. Only the ticket's Comments show it is 5%/3, and that it changes with the hypothesis's rank.
   - The Report sentence prints a 95% CI next to a detectable difference figured at Holm's level, and it doesn't say which level the detectable difference used. At 5%/3 the same CI gives 0.99 instead of 0.86, so I couldn't rebuild the number from the CI.
   - Held me: stuck.

2. **docs/guide/detectable-difference.md:56**, "if the 90% interval sits inside -1.5 to 1.5 days".
   - The Report shows a 95% CI, not a 90% one, so I can't check the "alike" verdict from anything the Report prints.
   - Line 78 says TOST is at 5% "whatever" the level. With a 99% run, the Report's CIs are at 99%, the claims are judged at 1%, but alike is decided at 90%. That holds in `means_are_alike(..., judged_at=0.05)` too.
   - I had to work out why two interval levels sit side by side.
   - Held me: stuck.

3. **docs/guide/detectable-difference.md:32**, "only where the Run file states a smallest difference that matters".
   - I went looking for the Run file setting that holds it. Neither `CONTEXT.md` nor any Toolbox file names one; only `intervals.py` and `wording.py` take the argument. A reader can't act on this sentence yet.
   - Counts as a CONTEXT.md stop.
   - Held me: a reread, then stuck.

4. **eda_helper/intervals.py, `detectable_difference_of` docstring**, "that half-width over the level's z is the claim's standard error, times the z of `judged_at` plus the z of 80%".
   - It reads as SE × z(judged_at) + z(0.8) until you check it against the guide's formula on line 70, which has brackets.
   - "the z of `judged_at`" is really the two-sided z, z(1 − judged_at/2).
   - Held me: a reread.

5. **eda_helper/intervals.py, `power_to_find` docstring**, "`judged_at` itself at no difference, and 80% at the detectable difference".
   - It took me a moment to see that this means the power equals alpha when the true difference is 0. It is a check value, not an output.
   - Held me: a reread.

6. **eda_helper/wording.py, `not_detected_sentence` output**, "a difference of {detectable} or more would have been found 80.0% of the time".
   - "or more ... 80.0%" reads as if every larger difference is also found 80% of the time. Larger ones are found more often, so it is "at least 80%".
   - The guide's prose says "80%" while the sentence prints "80.0%".
   - Held me: a moment.

7. **docs/guide/detectable-difference.md:39-42**, the heading "What it assumes, and how the Toolbox checks" and the line "**The interval is close to normal.**".
   - The heading promises a check. None is described for normality, only that the figure "is a guide, not an exact bar" for a lopsided bootstrap interval.
   - I wasn't sure whether the Toolbox flags such intervals or not.
   - Held me: a reread.

8. **eda_helper/intervals.py, `_check_smallest_difference` refusal**, "State it in the Target's units, such as 0.5 for half a day."
   - The example assumes the Target is in days.
   - The refusal also printed the minus sign as U+2212, which crashed my Windows console. It won't crash a Linux notebook, but it surprised me.
   - Held me: a moment.

9. **eda_helper/wording.py, refusal**, "A smallest difference that matters and the power to find it come together, and groups are called alike only against one, so give both or neither."
   - "against one" makes me ask one what (the stated difference). It also doesn't say which argument was missing.
   - Held me: a reread.

10. **docs/guide/detectable-difference.md:7**, "Source checked: no".
    - I couldn't tell whether this warns me off the entry or is an internal note.
    - Held me: a moment.

11. **docs/guide/detectable-difference.md:86**, "Schuirmann, D. J. (1987), on comparing the two one-sided tests procedure with the power approach."
    - Every other source gives a title; this one is paraphrased and I couldn't look it up as written. The reason (the title holds a banned word) is only in the ticket.
    - Held me: a moment.

12. **eda_helper/intervals.py, `is_alike` docstring**, "Whether a difference's 90% `interval` sits wholly inside…".
    - The function can't tell what level the interval it is given was made at. Passing the Report's 95% CI would silently make the test stricter. Nothing tells me where to get a 90% interval.
    - Held me: a moment.

13. **eda_helper/wording.py:25-33**, the module docstring's "Fixed sentences" list.
    - It still describes "not detected" only "with its interval" and doesn't mention the new detectable, power and alike clauses. I checked whether those clauses were optional.
    - Held me: a moment.

## Sentences that claim more than their numbers show

- **eda_helper/wording.py**, the alike clause: "Any difference is smaller than {smallest_difference}, the smallest you said matters."
  - It is stated as a certainty. It is a TOST verdict at 5%, from a 90% interval.
  - Something like "The 90% interval lies within ±1.5 days, so the data show any difference is smaller than…" would match what was tested.
  - The guide repeats it at line 57: "that any difference is smaller than 1.5 days."
- **docs/guide/detectable-difference.md:18**, "checks whether the groups are alike: whether any difference between them is smaller than the one you stated."
  - Same issue: no error rate or interval level is attached.
- **docs/guide/detectable-difference.md:11**, "its rows may simply have been too few to see one."
  - This is fair as a "may". I flag it only because the Report never says whether rows were in fact too few; the detectable difference is the evidence for that.

I found no "significant" without a size and no causal word.

## The three costliest stops

1. Stop 1 (guide line 28): "Holm's level" is never given as a number, and the Report sentence doesn't say which level its detectable difference used.
2. Stop 2 (guide line 56, and line 78): alike is decided on a 90% interval the Report never shows, and fixed at 5% whatever the run's level.
3. Stop 3 (guide line 32): the guide points to a Run file setting for the smallest difference that doesn't exist anywhere yet.
