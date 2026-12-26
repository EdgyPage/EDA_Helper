# Beginner reader: ticket 45

**What I read:** the text ticket 45 changes, as the task asked, not the whole Toolbox. I ran the worktree's page code on three existing example run logs: explore searched (377 rows), prepare (72) and effects (5).

**Limits:**
- Those logs come from earlier runs, so they lack the new `columns_dropped`.
- I read the page as text, without its artifacts. Evidence showed as ids, not chips, and the "Leaderboard" line that ends each life was absent. I did not see the layout or try the filters.
- The diff changes no Statistics guide entry that I found, only the rebuilt `guide.html`, which I did not read.

Paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-45/`.

**The two "Done when" questions, from the page alone**
- Why was one named model dropped? **Yes.** `priority-gradient_boosting-searched-1` was dropped because its log loss gain was −0.005794 (95% interval −0.01009 to 0.002033), and the whole interval must be above 0.
- Who left one column out? **Yes for a column a person dropped** (prepare: `currency`, by the person, row 39, "Accepted in bulk, with no reason given"). **No for a column the search's list left out** (stop 3).

## Stops

1. **Stuck. A refused model: was it fitted and scored?**
   - `copilot/28-the-run-log.md:71`: "If it is `model_refused`, it was never fitted."
   - `eda_helper/run_log/actions.py:302` (existing text, now shown on the page): "A fit was refused, so it has no score."
   - Rows 355 and 356 of the example say otherwise: "Fitted priority-knn-full, on 14 Predictors", then "Its Brier score was 0.6168, against the baseline's 0.5926".
   - I expected no fit and no score, and found both. R5 would make Copilot say something false about this row. "No score" may mean none on the leaderboard, but it doesn't say that.

2. **Stuck. "Its parameters" in a model's life.**
   - `eda_helper/report_decided.py:335-337` prints each parameter by its code name.
   - Examples: `row: ols`, `kernel_columns: empty`, `search_list: empty`, and a `scores:` list of dozens of entries such as `{"part": "validation", "measure": "p90_error_low", "value": 196.12026189030482}`.
   - I expected a few readable settings. "row" already means a data row and a log row here; this is a third meaning. The page sends me to `run-log-actions.csv` for the meanings.

3. **Stuck. Columns the search's list left out are missing from "What was left out".**
   - `report_decided.py:43`: only `predictor_removed` counts as the search leaving out a column.
   - `order_value-knn-searched-2` was first fitted "on 1 Predictor", `items`. Neither its life nor the "Columns" list says why it doesn't read `distance_km`.
   - The answer is in the `predictor list chosen` rows (69, 83, 253, 281). They name no model or column, so those two filters can't find them.

4. **Stuck. Prepare's page seems to contradict itself.**
   - "What was left out" lists: "currency, proposal accepted, by the person, row 39".
   - The next section says the log "doesn't hold ... which columns and rows were left out" (`actions.py`, `_NOT_LOGGED`, shown by `report_decided.py:149-153`).
   - I guessed it means columns prepare left out without a Proposal. Copilot R10 (`28-the-run-log.md:87-88`) omits this item from its prepare list, so the two texts also differ.

5. **Reread. One model listed twice as left out, in near-identical words.**
   - Row 176: "model dropped ... The search dropped the model gradient_boosting". Row 179: "model unranked ... This run dropped gradient_boosting".
   - I looked for a difference between "dropped" and "unranked" and found none in the reasons.
   - Row 178 is about `priority-gradient_boosting-full`, but its reason gives another fit's numbers.

6. **Reread. Three identical picks for one Target.**
   - Rows 184 to 186 each read "priority-baseline-full, Target priority, model picked ... ranks first on Validation".
   - Only the evidence id tells them apart: `table:leaderboard-priority-Low`, `-Medium`, `-High`. The line never says "for the class Low".

7. **Reread. A changed pruning Proposal under "Columns".**
   - `report_decided.py:207-209` adds "new value [...]". Copilot R6 says that for `prune:` this is "the columns to keep".
   - Under the heading "What was left out", I would read that list as the columns dropped. The page doesn't say which. (Read from the code; no example row has it.)

8. **Reread. An accepted pruning Proposal.**
   - "prune:order_value:distance_km,fuel_cost,travel_minutes, ... proposal accepted" doesn't say which of the three went.
   - New runs name them through `columns_dropped`; a log from before this change still reads this way, and the page doesn't say that it can't tell.

9. **Reread. "on 14 Predictors" against "22 columns".**
   - Row 355: "on 14 Predictors, every one offered". Row 356: "by the 22 columns of its full list".
   - I guessed that categories become several columns each. Neither row says so. (Existing wording, newly side by side in a life.)

10. **Reread. The filter note.**
    - `report_decided.py:231-233`: "one that a later row replaced no longer holds, and names that row. A Proposal about several columns has none in the column filter: find it by its id."
    - "has none" of what? And there is no Proposal filter, so "find it by its id" means scanning 377 rows or the browser's search.

11. **Reread. "leakage checked | toolbox | no".**
    - In the table, "no" reads as "no leakage". It means the check didn't run. The meaning is in the last section, "What each action means", far below.

12. **A moment. Folds with no outcome.**
    - `late-baseline-full` shows its name alone, while others show ": model kept" or ": model picked" (`report_decided.py:321`). I wondered whether something was missing.

13. **A moment. "Model's life".**
    - The heading is "order_value — each model's life". The sentence under it explains it well enough.

14. **A moment. Version.**
    - `report_decided.py:36-37`: "Runs before EDA Helper 0.6 wrote none", while `version.txt` and file 28's title say 0.5.0. This may only be waiting for the version change.

**What worked:** opening on the picks and what was left out, "by the Toolbox" or "by the person" on every line, and "replaced by row 278" inside a life.

## Sentences that claim more than their numbers show

- `copilot/28-the-run-log.md:71`: "If it is `model_refused`, it was never fitted." False for the example's row 356.
- `actions.py:302`: "A fit was refused, so it has no score." The same row gives a score.
- Rows 142 and 308: "late-logit-full ranks first on Validation, the part that chooses the model." Under a heading ending "and why", this gives no score, margin or tie. "First" could be by a hair. (The log's existing reason, now the page's opening lines.)
- Row 357: "that fit's gain over the baseline in log loss is above −0.001 (95% interval −0.003958 to 0.004293)". "Above −0.001" can be read as a gain; it seems to mean a tiny loss. (Existing wording.)

I found no causal claim and no bare "significant" in the text I read. The dropped-model reasons give a size and an interval, and say "wasn't shown to beat", which is fair.

## The three costliest stops

1. **Refused models (stop 1):** the Copilot rule and the action's meaning both contradict the row they explain.
2. **Columns the search's list left out (stop 3):** "What was left out" looks complete but omits them, and the model and column filters can't find the reason.
3. **"Its parameters" (stop 2):** raw code names and long score lists that I couldn't read without another file.
