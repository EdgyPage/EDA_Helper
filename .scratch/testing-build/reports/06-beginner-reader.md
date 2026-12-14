Beginner reader report on ticket 06's user-facing change. The only user-facing file the diff changes is `docs/main-readme.md`, in the explore tutorial, steps 15 and 19 to 20. All other changed files are tests and tools. I read the changed text along with steps 14 to 21 around it. I did not re-run the full walk. That takes several minutes, and the walk is now built from these very blocks. So two kinds of sentence are unchecked by me: the ones that only describe what step 19 prints, and Report numbers.

File: docs/main-readme.md

## Stops

1. **Line 522.** "Click "Add a hypothesis"; ... the claim below in "Claim". Leave "Direction" at `two-sided`, which tests for a difference either way." The claim on line 537 is "Orders of higher priority are worth more."
   - What I expected: a one-way claim ("worth more") gets a one-way test ("greater"), the way a Green Belt sets up a 1-tailed test.
   - What confused me: the tutorial deliberately picks the opposite and gives no reason. `priority` is a category with several levels, so I also could not tell what "greater" would even mean for it: greater than which level?
   - How long: stuck. I could not work out why `two-sided` is right here, or whether it is right.

2. **Line 520.** "Click "Add a Target" again; write `late` in "Target", and its five Predictors below."
   - What I expected: being told what `late` holds. Up to here the README has only listed it as a raw column name (line 146).
   - What confused me: I don't learn that it is yes/no until line 667. I also had to find "below", which turned out to be the JSON block, and read the predictor list out of it.
   - Why that list: `late` gets `distance_km_log` but not `travel_minutes`, `fuel_cost` or `distance_km`, and nothing says why.
   - How long: a reread, plus a guess.

3. **Lines 657-658.** "`late` is offered none of them, only `distance_km_log`, so nothing is pruned for it."
   - The trouble: `distance_km_log` is the log of `distance_km` (line 399), which is one of "them". So "none of them, only distance_km_log" reads as a contradiction.
   - What it seems to mean: with only one distance column offered, there is nothing for it to overlap with. The sentence doesn't say that.
   - How long: a reread.

4. **Lines 667-669.** "For both Targets, it also proposes new Predictors made from those offered, such as bins of `items` and its mean at each site."
   - "its mean at each site": I had to work out whether "its" is `items` or the Target. If it is the Target's mean per site, that is target encoding. I know that only by name, and I'd worry it leaks the Target into the model.
   - Where it sits: this is in the step 7 "Fit the models" bullet, but new Predictors aren't models. I couldn't tell whether they come at the same stop.
   - Where to read them: step 21 (line 725) sends me to the Models part for "the Proposals from step 19's second stop", and doesn't say where the Predictor Proposals are read.
   - How long: a reread, then a guess.

5. **Line 670.** "The step 4 cell accepts them all".
   - The old text said "all five", which let me check my own screen. Now I don't know how many Proposals to expect, so I can't tell whether my run matches the tutorial.
   - How long: a moment.

6. **Line 651.** "the Workflow's steps 2 to 9, each for `order_value` and then for `late`".
   - Two readings:
     - (a) each step runs for both Targets before the next step starts;
     - (b) all steps run for `order_value`, then all for `late`.
   - The rest of the text ("with two stops on the way", step 6 and step 7) only fits (a) if each stop covers both Targets at once. The text doesn't say whether I get two stops or four.
   - How long: a reread.

7. **Lines 699-701.** "(each effect in the Target's own units first, percentage points for lateness, then standardized ...)"
   - Fine once I guessed that `late` is 0/1 and that an effect is a difference in the late rate. "Lateness" is a word for `late` used nowhere else.
   - How long: a moment.

8. **Line 715 (unchanged, now stale).** "The Data packet holds them all in `packet/table/leads-order_value.csv`".
   - With a second Target, "them all" reads as every Lead, but the file is named for `order_value` only. Does `late` have Leads, and where are they?
   - The same goes for "Several Leads here name the site `harbour`" (line 713): for which Target?
   - How long: a moment.

9. **Lines 723-730 (step 21, unchanged, now stale).**
   - "Goal: you know why each additional model was proposed and how it scored beside OLS." and "each model scored beside OLS".
   - For a yes/no Target I expected logistic regression, not OLS, as the base model. Line 667 also says no extra model is proposed for `late`.
   - So it's unclear whether step 21 covers `late` at all, and what `late`'s base model is.
   - How long: a reread.

## Sentences that claim more than the numbers show

- **Lines 667-668:** "For `late`, a yes/no Target, no check finds a reason for another model."
  - The apposition "a yes/no Target" reads as the reason no model is proposed: being yes/no, not the checks' results on this data.
  - If the cause is the checks, say so. If the cause is the type (for example, the OLS-misses checks don't apply), say that instead.
- **Line 522:** "`two-sided`, which tests for a difference either way", next to a claim worded "worth more".
  - A two-sided result can't confirm "worth more" without the sign and size of the difference, and nothing in the tutorial points to them.
  - This is a mismatch between the claim and its test, not an overstatement in a Report.
- **Statistics guide and Report:** no changed Statistics guide or Report sentence in this diff.

## The three costliest stops

1. Line 522: `two-sided` chosen for a one-way claim about a multi-level category, with no reason given (stuck).
2. Lines 667-669 with line 725: new Predictors (bins, and "its mean at each site") proposed inside the "Fit the models" stop, with no say on what "its" is or where step 21 has me read them. Step 21 still describes only models "beside OLS".
3. Line 520 with lines 657-658: `late` is never introduced before it is used, its Predictor list is unexplained, and "offered none of them, only `distance_km_log`" contradicts itself on first read.
