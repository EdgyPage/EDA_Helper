# Beginner reader: ticket 62

**What I read:**
- the user-facing text in the diff, and the guide entries on permutation importance, guided search and the Leaderboard
- `copilot/19-a-model-card.md`
- the explore Report from the tests' small synthetic example, with 13 `order_value` fits and `suite.leaderboard` at 10

**What I did not read:** the cheat sheet, every other docstring, and a notebook. The brief was this change only.

**Rendered or source only:** I saw the "isn't in a slot" sentence on a rendered card. The dropped-model, `shrink` and Predictor record sentences I read in the source, because the small example doesn't reach them.

Paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-62/`.

## Stops

**1. Stuck. `eda_helper/steps_explore_models.py:3413`, shown through `eda_helper/report_explore_cards.py:489`**

For a model dropped at `shrink` after an earlier cycle measured it, the card reads:
> "... It has no importance intervals and no Segment tables. An earlier cycle measured its importance to decide which Predictors to remove, and its card leaves that out. Permutation importance was not measured for this card. The run did not save this fit for prediction."

- I expected one answer to "was it measured?". I got "has none", "was measured", then "was not measured".
- "Its card" is odd when I am reading that card.
- "Cycle" isn't explained on the card.
- Suggestion: for this case, end with "so this card shows no importance table" in place of the fixed "was not measured" sentence.

**2. Stuck. `eda_helper/steps_explore_models.py:641`, on the OLS (full) card**
> "This fit isn't in a slot the Report shows on any leaderboard of order_value (suite.leaderboard is 10), and nothing else in the Report needs its importance. Permutation importance was not measured for this card."

- "Slot" isn't explained here. I had to go to the Leaderboard to learn it means a rank.
- The first clause can be false. Under the top 10, the Report also prints "Each family's best, wherever it ranks" (`report_explore_leaderboards.py:495`), with slot numbers. In the example that table shows the baseline at slot 13. A real family's best at slot 11 or lower would be on the page while its card says it isn't in a slot the Report shows.
- "Nothing else in the Report needs its importance" made me ask what else could need it. Nothing on the card says.
- The card doesn't say how to get the importance. Only `CHANGES.md` does.
- Suggestion: "This fit ranks below the top 10 on every leaderboard of order_value, so its permutation importance was not measured. To measure it, raise suite.leaderboard and run explore again."

**3. Stuck. `docs/guide/permutation-importance.md:18-21`** (not changed by the ticket, now untrue)
> "For a scored fit the method reads a seeded sample of up to 20,000 complete Validation rows and measures each Predictor five times."

- The card list links here, so I came to learn why OLS has no table. The entry says every scored fit is measured, and gives missing chances as the only reason for having none.
- The ticket's Comments leave this for others. For a reader, it contradicts the new card sentence.

**4. Stuck. `copilot/19-a-model-card.md:49-52`** (not changed, now untrue)
> "If it has `importances`, read their score from `measure` ... If the card has `refusal`, importance was not measured: give that reason."

- The OLS card's JSON has `importances` with only `table` and `not_measured`. It has no `measure`, and no card has `refusal` any more.
- Following this rule, Copilot would look for a missing key and never give the reason. The Comments note only the `refusal` half.

**5. Reread. `eda_helper/report_explore_pruning.py:266-268`** (not changed, can now be untrue)
> "see ... Model card, with each model's permutation importance, and each other ranked model's card"

- With `suite.rounds` at "gate", this sends me to every ranked model's card. Those below the shown slots now hold no importance.

**6. Reread. `CHANGES.md:68-71`**
> "for the models in the Leaderboard slots the Report shows (`suite.leaderboard`, 10 unless you change it), on any class's Leaderboard, and for each kept model's best fit, which the search and the record of every Predictor read."

- I took "read" as an adjective ("every Predictor read") before seeing it is the verb.
- "Kept" means kept by the search's rounds, which isn't said here.
- Suggestion: split it into two sentences, one for each group of models.

**7. Reread. `CHANGES.md:72`**
> "To measure more fits, raise `suite.leaderboard`."

- I took this as a free switch. The Leaderboard text says the best of each family in the top slots is also scored on Confirmation, so raising it can change which models are checked there. One clause would warn me.

**8. Reread. `CHANGES.md:73-78`**
> "One result can change: for a Target of several classes, the model checked on the Confirmation part is chosen on all classes together, so it can be outside every class's shown slots. Its misses are then grouped by its first Predictors in the order it was fitted, not by its most important ones."

- I couldn't tell which table or graph this is. "Its misses are grouped" names nothing I can find in a Report.
- "In the order it was fitted" sounds like the order of models, not of Predictors.
- Suggestion: name the Report part, and say "the first Predictors in the model's own order".

**9. Reread. `CHANGES.md:52-53` beside `:68`**
> "Importance intervals are computed only for models shown to beat the baseline."

- The newer entry says the shown slots and each kept model's best fit. With `suite.rounds` "off" or "gate", no model is dropped for failing to beat the baseline, so the older line isn't true there. I couldn't tell which one to believe.

**10. Reread. `eda_helper/steps_explore_models.py:3418`, above the importance table**
> "It reads Predictors the search removed from every list, so fits on the shorter lists are ranked in its place."

- On a card that keeps its table, this follows "A positive value means shuffling made the score worse." "It" then has nothing to point to, and the sentence reads like an importance finding.
- "The run did not save this fit for prediction" comes only after the table. I would put both sentences together, before the importance paragraph, starting "This fit reads ...".

**11. Reread. `eda_helper/predictor_record.py:418-420`**
> "{model} read it, but how far it relied on it for {covered} was not measured."

- The three uses of "it" switch between the Predictor and the model.
- The sibling sentence ends "was not measured with an interval". The difference (no measurement, or a measurement with no interval) is real, but too quiet to notice.
- Suggestion: "{model} reads this Predictor, but its importance was not measured for {covered}" and "... was measured, but without an interval".

**12. A moment. The Model card list, `eda_helper/report_explore_cards.py:64`**
> "A negative permutation importance means shuffling gave a better score."

- The list links every card and explains how to read importance, but doesn't say that only some cards have it. I opened OLS first and found none.
- Suggestion: one sentence here saying which cards have a table.

**13. A moment. `eda_helper/model_cards.py:204-207`**
> "A `refusal` says why this fit was refused or ruled out, so the run doesn't save it. `not_measured` says why a saved fit's permutation importance was left out."

- Clear after one pass. It doesn't say what happens if I pass both; the code uses `refusal`.

**14. A moment. The baseline card's JSON against its Report text**
- The Report says "Permutation importance has no Predictors to shuffle in this model."
- The JSON's `not_measured` says "This fit isn't in a slot the Report shows ...". The Report's reason is the real one.

## Sentences that claim more than their numbers show

In the changed text:
- "This fit isn't in a slot the Report shows on any leaderboard of order_value" is false for a family's best that ranks below the top slots (stop 2).
- "Permutation importance was not measured for this card." is misleading where an earlier cycle measured it (stop 1).

In the guide entry this Report uses:
- "The model leans on delivery distance." This is stated flatly from one interval. The interval is given just before it, so it is mild.

I found no causal claim and no "significant" without a size in the changed text.

## The three costliest stops

1. The `shrink` card that says importance was measured and was not measured (stop 1).
2. The "isn't in a slot the Report shows" sentence: an unexplained word, sometimes false, and no way forward (stop 2).
3. The Permutation importance guide entry, which still says every scored fit is measured (stop 3). The stale Copilot rule (stop 4) is close behind.
