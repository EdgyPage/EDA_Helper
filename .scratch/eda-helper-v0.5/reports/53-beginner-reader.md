# Beginner reader: ticket 53, the rounds and the record

**What I read:** the diff's docstrings, Dashboard and notebook text, Run plan caption, `CHANGES.md` and the "Guided search" guide entry, plus the entries "Redundant Predictor", "Interaction information" and "Target gate".

**What I rendered:** the Report section "What explore ruled out" from the repo's synthetic test Studies, in three cases:
- `one` with a dropped model (`product_study`)
- `shrink` with 46 Predictors (`near_copies_study`)
- `one` with a Target the gate stopped (`gate_study`)

I did not run the full example-data Workflow or open the rendered Dashboard. The test Studies use few resamples, so I judged the wording and not the widths of their intervals. I read the Run plan and Dashboard text from the source, not from a run. All paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-53/`.

## Stops

### Stuck

**1. The record's "contribution beyond the others" column** (`eda_helper/report_explore_pruning.py:199`; sentences from `eda_helper/predictor_record.py:379-396`)
> "In ols, for the whole Target, using the list with this Predictor instead of the list without it made the Validation score worse by 0.6211 (95% interval 0.2984 to 0.879). The two lists also differed in 43 other Predictors, so its own part was not isolated."

- I expected one answer for each Predictor. The noise rows I read all repeat the same two comparisons, word for word.
- The row for `signal_0`, which the chosen model relies on, says the list with it made the score worse. I first read that as "signal_0 hurts". The correction comes a sentence later.
- `signal_0` and `signal_1` have two sentences that both start "In ols, for the whole Target" with different numbers (0.6211 worse, then −0.004058). Nothing says which lists or which cycle each compares.
- It would help to name the two lists and the cycle, and to say "not isolated" before the number. A comparison shared by many rows could be stated once above the table.

**2. A stopped search that then drops a model** (`report_explore_pruning.py:119` and `:132-135`)
> "...so the search stopped before any list was tried. The search's path gives its scores."
> "The search dropped ols. The leaderboard still shows the score of each, without a rank."

- If the search stopped, I don't see how it dropped a model. I had to work out that `ols (full)` is the plain fit, still made after a stop and still compared with the baseline.
- One sentence would fix it: "The plain fits are still made and compared with the baseline."

### A reread

**3. "Rounds" means several things** (`docs/guide/guided-search.md:22`; `report_explore_pruning.py:92`)
> "The search works in rounds that only remove, and `suite.rounds` says how many it runs"
> "These are the search's rounds, not successive halving's halving rounds."

- "How many" made me expect a number, but the values are `off`, `gate`, `one` and `shrink`. "one" looks like a count of 1, yet it means the gate, a search and a model drop.
- The Dashboard and notebook wording, "how much the search rules out", is clearer. The guide could use it.
- The Report never says what the level it names does. "The Run file's suite.rounds was "one"" needs half a sentence of meaning.
- The Report's disclaimer names "halving rounds" before a new reader has met them.
- "Cycle" is a third word for a repeat. It is explained in the lists table's caption, but the search's path says "fitted its lists 2 times" instead (`report_explore_leaderboards.py:84`).

**4. Dropped at 0.01159** (`report_explore_pruning.py:143`)
> "The gain is the baseline's Validation loss less the model's best fit's, paired on the same rows."

- "Loss" isn't tied to the leaderboard's "median miss". I had to subtract 0.46 from 0.4716 to see they are the same measure. Naming the measure and its unit here would save that.
- The rule that follows ("only where the whole interval is above 0") is clear.

**5. The record's caption** (`eda_helper/steps_explore_models.py:3456`, `:3463`; `report_explore_pruning.py:34`, `:206`)
> "...reads it (in_pick), and for each it leaves out one class (kind) with its evidence. The interaction test used 839 shuffles for each Predictor left out. In each Predictor's interaction test, whole Units traded its values 839 times from seed 41... The largest interaction information value allows is 1.386."

- `in_pick` and `kind` aren't in the table shown, whose columns are "chosen model" and "class". They are the CSV's names, but the caption doesn't say so.
- The Target is named `value`, so "information value allows" misreads. Any Target with an ordinary word for a name will do this.
- 839 is given twice. The four class definitions, which I needed first, come after the shuffle details.

**6. "Noise" beside its own definition** (`report_explore_pruning.py:34`, `:193`)
> "Those it leaves out are classed: 42 noise."
> "noise, no relation was found, which doesn't mean there is none"

- The count is read first and sounds final. The caveat is in the caption of a folded table, so a reader who doesn't open it never sees it.
- In this Study `signal_2` is one of the 42. Its name suggests it was planted as a real signal.

**7. "Uncertain" for every Predictor of a stopped Target** (`report_explore_pruning.py:193`)
> "Those it leaves out are classed: 2 uncertain."
> "Some evidence was unavailable: the result of the test grid and any fitted model's importance."

- I expected "noise", since the gate gave p = 0.830 and 0.810. The row says evidence was missing, but not that importance is missing because no model was kept.
- The reason is two paragraphs up ("no model was kept, so none was measured"). It belongs in the row.

**8. "No screen kept them"** (`report_explore_pruning.py:172`; `eda_helper/run_plan.py:1313`)
> "No screen kept them and no surviving model was shown to need them."

- "Screen" isn't explained or linked in the section. I looked it up in `CONTEXT.md` ("Predictor screen").
- The lists table shows `grid`, `mutual_information`, `relief` and `stability` without saying these are the screens. `elastic_net` sits among them and isn't one. A reader will ask why the 32 Predictors on elastic net's list weren't protected.
- "Surviving model" is also new. The guide says "remaining model" and the evidence links say "kept".

**9. `full` changes meaning** (`docs/guide/guided-search.md:73`; `report_explore_pruning.py:160`)
> Guide: "`full`: every Predictor offered."
> Report: "Here full is every Predictor still in the lists."

- In the table `full` is 46 in cycle 1 and 4 in cycle 2, while `ols (full)` on the leaderboard still means all 46. The Report's caption warns me. The guide doesn't.

**10. The Run plan's caption** (`run_plan.py:1302-1317`)
> "It sets how much the search rules out, and is apart from successive halving's halving rounds."
> "Each cycle plans its fits for the whole suite.budget."

- At `shrink` this adds six or seven sentences to an already long caption. The one that matters most, up to 3 times the fits, is near the end.
- "Plans its fits for the whole suite.budget" took a second read. "A 90-minute budget can become up to three 90-minute allowances" says it plainly.
- "Set suite.rounds to "off" to search without these" leaves "these" pointing at everything above.

### A moment

**11.** `report_explore_pruning.py:132`: "The search dropped ols. The leaderboard still shows the score of each, without a rank." "Of each" is odd for one model.

**12.** `report_explore_pruning.py:121`: "gave p = 0.010 for whole Units swapped". The section doesn't say what the p tests and has no link to "Target gate". The search's path explains it well.

**13.** `report_explore_pruning.py:41`: "so the chosen model can differ from 0.4's". I read 0.4 as a number from the results. "Version 0.4's" would fix it. A first-time user has no 0.4 run to compare with.

**14.** `report_explore_pruning.py:228`: "Contribution beyond the other Predictors: see the search's path." In the `product_study` and `gate_study` runs every row said this contribution was unavailable, so the link leads to nothing about it.

**15.** `CHANGES.md:49`: "models not shown to beat the baseline, which reads no Predictor". I first attached "which" to the models.

**16.** `docs/guide/guided-search.md:34`: "Choose this when a shorter list matters more to you than the time." It doesn't say how much time. The Run plan does (up to 3 times the fits).

## Sentences that claim more than their numbers show

- `report_explore_pruning.py:193`: "Those it leaves out are classed: 42 noise." A label with no caveat beside it (stop 6).
- `CHANGES.md:50`: "Predictors no model needs". The evidence is an interval that wasn't above 0. The Report's "was shown to need them" is right. The same overclaim is in:
  - `eda_helper/dashboard.py:423` onward, "the Predictors no model needs"
  - `eda_helper/notebooks.py:155` onward
  - `eda_helper/run_file.py:81` onward
  - `run_plan.py:1313`, "no surviving model needs"
- `CHANGES.md:48`: "Explore rules things out, and says why." "Rules out" sounds like proof of absence, as does the heading "What explore ruled out". The text below the heading is careful. The heading isn't.
- `report_explore_pruning.py:34`: "interaction-only, related to the Target only together with the partner named beside it". The test shows that no relation was found alone, not that there is none. The noise definition carries that caution and this one doesn't.
- `predictor_record.py:396`: "using the list with this Predictor ... made the Validation score worse by 0.6211". It reads as this Predictor's effect until the next sentence takes it back.

I found no unsupported cause, and no "significant" without a size, in the changed text. "Not shown to beat the baseline" is used consistently and reads well. So does the leaderboard's sentence for a dropped model, which gives the gain, the interval and the rule together.

## The three costliest stops

1. **The "contribution beyond the others" column (stop 1).** It repeats shared comparisons in every row, doesn't name the lists or cycles, and first reads as if a useful Predictor does harm.
2. **"The search stopped", then "The search dropped ols" (stop 2).** The two sentences contradict each other until you know that plain fits are still made.
3. **"Rounds" (stop 3).** The guide says "how many" for a setting whose values aren't counts, and the Report names the level without saying what it does.
