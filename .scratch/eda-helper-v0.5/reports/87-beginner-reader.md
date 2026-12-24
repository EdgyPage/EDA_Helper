# Beginner reader: ticket 87, the Copilot files for 0.5

**Scope.** The diff changes no docstring, printout, refusal, Report sentence or Statistics guide entry, so I did not read the cheat sheet, run a Workflow or read a Report. I read files 00, 01, 02, 05, 06, 08, 16, 17, 19, 20, 26 and 27 whole. In 15, 18 and 24 I read only the changed lines. I looked at Toolbox code only to check what a file's words refer to. Paths are under `<worktree>/copilot/`. I never needed `CONTEXT.md`.

## Stops

### 26-what-explore-left-out.md

1. **Lines 61-62 (R3) against line 76 (R7). Stuck.**
   - "the whole interval must be above 0", then "Above 0 is worse; an interval holding 0 means it wasn't shown worse."
   - I expected one direction in one file. R3's interval is a gain (higher is better). R7's is a loss minus the best loss (higher is worse). Neither rule warns that the sign flips. I had to go back to "Loss: lower is better" and work it out.
2. **Lines 78-80 (R8), "copy the row's last cell into `suite.pin`". Reread.**
   - R7, just above, ends "Quote the row's last cell", which is a verdict ("not shown worse on these rows"). R8's last cell is a pin, from another table (`table:smallest-lists`).
   - R8 doesn't name its table or the column ("to have the smallest list, in suite.pin"). There is no worked pattern showing such a cell.
3. **Line 65 (R4), `"knn": {}`. Reread.**
   - A pin was defined as "a choice fixed for one model", and this one fixes no choice. "which skips its search" gives the effect, but not that the model then takes the plain fit's choices. File 20's R2 says that.
4. **Lines 21-23, "It works in rounds, which only take things out". Reread.**
   - The values of `suite.rounds` aren't here, yet R2 and R3 use `"off"` and `"gate"`. I had to open file 20 to learn there are four values and which is the default.
5. **Line 95, "41 did at least as well (p = 0.420)", of 99. A moment.**
   - 41/99 is 0.414. I guessed the usual (41+1)/(99+1).

### 20-the-guided-search.md

6. **Lines 60-66 (R5), the value `"one"`. Reread.**
   - One what? The Terms say that rounds take out "Targets, models, then Predictors", which is three things, while `"one"` takes out two and `"shrink"` adds "up to 3 cycles". "Round", "cycle" and the value "one" are never tied together. I guessed "one search".
7. **Lines 67-70 (R6), "the whole paired interval for how much lower its loss (its miss) is must be above 0". Reread, twice.**
   - Lower is better, but the number must be above 0. It would read at once as "its loss must be shown lower: the interval for the drop is wholly above 0".
   - "Paired" isn't explained.
8. **Lines 86-87, `"relief"`: "those that differ more between two similar rows when their Target values differ than when they agree". Reread, three times.**
   - "Their" could be the Predictors or the rows. I still couldn't say when I would pin it. An example would help.
9. **Lines 90-91, `"blanket"`: "the Markov blanket the Run plan found ... Only a pin reads it." A moment.**
   - The definition is clear. I wondered why the run finds a list that the search never tries.

### 19-a-model-card.md

10. **Line 18, "The Predictor set is `"full"`, all offered, or `"pruned"`, those kept after pruning." Reread.**
    - File 20 now names nine lists. A card for a model the search chose may name another list, or `"reduced"` for kNN. I couldn't tell whether a Predictor set and a Predictor list are the same thing. This line looks left behind by 0.5.
11. **Lines 64-67 (R5). Stuck.**
    - "To measure more, raise `suite.leaderboard`", then "measured only for models shown to beat the baseline ... unless `suite.rounds` is `"gate"` or `"off"`."
    - These are two conditions, and the second can defeat the first: a model not shown to beat the baseline gets no importance however long the leaderboard is. The rule doesn't say to check which reason the card gives. W3 passes on only the first remedy.
12. **Lines 79-81 (R8), "each calibration fold's iterations" and "kernel columns". Reread.**
    - Neither is defined. I know cross-validation folds, but not what is calibrated here.
13. **Lines 75-77 (R7), relative contrast. A moment.**
    - The Report's own sentence has an anchor ("at 1, the farthest row is twice as far as the nearest"). The file leaves it out, and that is the part that makes the number readable.
14. **Line 110 (W3), "ranks below the top 10 slots". A moment.** I guessed that a slot is a leaderboard row.

### 27-an-effects-report-s-events-and-units.md

15. **Lines 63-65 (R7), "a Unit takes the last row of its day up to its outcome or the end of its follow-up days". Stuck, then a guess.**
    - Which day is "its day"? File 06 speaks of a Unit passing a Node, but this rule never says so. "Follow-up days" isn't defined, only named as a key. An example with a staffing table and one order would fix it.
16. **Lines 42-45 (R1), "its events that hadn't ended by the outcome are left out of all its estimates, those for the count and for whether any happened too". Reread.**
    - I didn't expect that asking for hours would change the count. The reason isn't given.
17. **Lines 57-62 (R5 and R6). Reread.**
    - An event with no time makes the Unit unknown. An outcome with no time leaves the Unit out, unless the person deletes the row, and then the Unit is followed. Deleting a row to keep a Unit reads backwards until "one that hadn't reached the end" sinks in.
18. **Lines 71-74 (R8), "any other table split the same way has the same fault". A moment.** What fault? The sentence before says "could mislead", and I had to join the two.

### 08-choosing-models.md

19. **Lines 95-96 (R13), "the halving's rounds". Reread.**
    - This file also has `suite.rounds` (lines 74, 108 and 112), so I took them for the same rounds. They aren't: the Dashboard's own help says so ("These aren't the halving rounds"). "Halving" isn't defined here either.
20. **Lines 112-115 (A3). Reread, twice.**
    - The brackets about charts, `"mahalanobis"` and tests sit inside the main rule, and "Other `suite` keys, `columns.fills`: its models step" has no verb. File 16's A3 says the same thing in full sentences and read easily.
21. **Line 6, "Load it alone", against line 75, "file `20-the-guided-search.md`, beside this one". A moment.**

### Others

22. **15-a-lead.md, the added line "Only the models with Segment tables compete for best in a Segment." Reread.**
    - The next sentence is "Its errors come from the Validation Leaderboard winner." "Its" used to follow "A Lead from a shared gap ..."; now it seems to mean the Segment. "Compete for best" is also unexplained.
23. **16-a-model-warning.md, line 120 (W5). A moment.**
    - The block has `search`, `pin` and `budget` but no `rounds`, while A1 says to keep every key. File 20's blocks have it. I wondered whether leaving it out resets it.
24. **18, "`why_scored`, where shown, says why." A moment.** Why what? "Says why each model is scored here" would do.
25. **01-studies-and-runs.md, line 99 (R12), "goes on from the models step, keeping the steps between". A moment.** I guessed that it means the finished steps between the Run plan and the models step.
26. **06-the-causal-graph.md, lines 101-103 (W1 step 5). Reread.**
    - Count, happened and duration are packed into three sentences, with "tick the start and end too and no other date" in the middle.

Files 00, 02, 05, 17 and 24 did not stop me in their changed text. File 17's new entries (Target gate, Predictor screen, Predictor record, Family) read well.

## Sentences that claim more than their numbers show

- 27, W1 reply: "The step is the same for the first visit and later ones." This is how the model is built, but it reads as a finding about Repair visits. "The estimate takes every visit as one equal step" would be true. R1's "one step for every visit, the first and later ones alike" has the same problem, more mildly.
- 27, W2 reply: "Any other table split by recoated has the same fault." This is certain, while the Report says only that speed "may change" recoated.
- 08, R13: "The best of many candidates flatters its Validation score; the Confirmation part's is the fair one." This is stated as always so. File 20's R7 ("is the check") is more careful.
- 19, R8: "fewer columns help the solver converge." A general promise with no number, although the rule does say to quote the card's reason.
- 19, W2 (not changed by this ticket): "the model relies on weight_kg", from one importance with no interval.

26 and 27 are otherwise careful: "which doesn't mean there is none", "A weak relation could still be there" and "wasn't shown worse" all stopped me overreading. I found no "significant" without a size.

## The three costliest stops

1. **26, R3 against R7 (stop 1).** The interval's good direction flips within one file with no warning, so a reader can take a worse model for a better one. File 20's R6 (stop 7) adds a third wording.
2. **19, R5 (stop 11).** Its first remedy, a longer leaderboard, can cost a whole rerun and still measure nothing. W3 teaches only that remedy.
3. **27, R7 (stop 15).** "Its day" and "follow-up days" are undefined, and the rule asks the person to choose a setting (`effects.keyless_lag_days`) on the strength of them.
