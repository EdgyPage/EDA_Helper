# Beginner reader: ticket 19, what each Node adds in turn

**What I read.** I read the changed text only: `CHANGES.md`, the guide entry `docs/guide/what-each-node-adds.md`, the Run plan sentence, the Report section, the figure and the table. The diff adds no public function, so I skipped the cheat sheet and the public docstrings.

**What I ran.** The Workflow notebook's example wasn't run. I ran the ticket's own planted Study twice and read both Reports:
- `value`, least squares, in time's order
- `late`, a one-split tree, in a graph's order

The runs used 20 resamples (the tests' setting), so read the intervals below as examples of wording only. Their output is in my session scratchpad. I edited nothing in the repo.

**Can I say what the figure claims?** Yes. It shows how much the Validation score improves when each dataset's columns join those above it, in one stated order. It doesn't say what a dataset is worth alone, or that changing anything there would change the Target. The Report's "claims" paragraph did that work.

## Stops

Report wording is cited in `eda_helper/report_explore_node_gains.py` unless another file is named.

1. **Lines 116-118, as printed for `late`:** "clean-orders-1 is not shown to add to the prediction: its gain is 0 (95% interval 0 to 0), and that interval holds 0."
   - Expected: an interval with some width. "0 to 0" looked like a bug, or like proof that the orders add nothing.
   - The cause is the chosen tree, which is set to one split. It spends that split on `oven_temp`, so adding `amount` changes no prediction. I found this only in the tree's splits table further down.
   - The Report doesn't say that the predictions were identical, or that the settings can stop a Node from showing a gain. The guide's settings caveat (lines 37-39) covers only an early Node.
   - Held me: **stuck**.

2. **Lines 56-60:** "A Node here is one dataset."
   - `CONTEXT.md` line 287 says a Node is "One business quantity in a Causal graph". The Report uses "Node" three times before it says that here it means a dataset.
   - In the `value` run no graph was drawn, so I wondered which Nodes were meant. In the graph run the drawn Nodes are "Mixing", "Baking" and "Order", but the list and figure show `clean-mixes-1` and so on.
   - Held me: **stuck** for a while, then a glossary lookup that disagreed.

3. **Line 117, as printed for `value`:** "clean-mixes-1 is not shown to add to the prediction: its gain is −0.04799 (95% interval −0.1871 to 0.1809)".
   - A "gain" below 0 on a "Median miss", where smaller is better. I had to work out that the miss went up, from 8.951 to 8.999.
   - The sentence gives the first Node's score but no later score, so I went to the table to check the direction.
   - Held me: a **reread**.

4. **Lines 89-91:** "The order is the one in which the Nodes' values were known: those that never change, then those typically known the longest before the row's cutoff, then the Target's own dataset."
   - "Cutoff" isn't explained here. I also expected to see the times that set the order, such as 48 hours for the bakes and 6 for the mixes. None are shown, so I can't do the check the guide asks for on lines 40-41: "Check that it is how your process runs".
   - Held me: a **reread**, plus a lookup of "cutoff".

5. **Lines 83-84:** "The order is the one drawn in causal-graph-1, and time's where its arrows give none."
   - "time's" and "give none" need the time-order explanation, which this version of the Report leaves out. I found it only in the guide.
   - Held me: a **reread**.

6. **Line 59:** "The last fit is the chosen model itself, so this chose nothing."
   - "this" could be the fit, the model or the section. "Chose nothing" sat oddly right after "is the model chosen on the Validation part". I think it means these fits had no say in which model won.
   - Held me: a **reread**.

7. **Table caption, `eda_helper/steps_explore_node_gains.py` lines 87-94:** "scored on the Validation part's complete rows by median_error", "paired on the same resamples of whole Units", "order_set_by is the Causal graph that set the order, or time".
   - `median_error` in the table is "Median miss" in the sentences and the figure. "Paired" is explained only in the guide.
   - Held me: a **moment** each.

8. **Table column `columns`:** "bakes_oven_temp_last_by_order_id and bakes_oven_temp_last_by_order_id_quantile_bins".
   - I expected `oven_temp`. I guessed that the second is a feature explore made from the first, and nothing nearby says so.
   - Held me: a **moment**.

9. **Figure caption, `eda_helper/charts_models.py`, `node_gains_chart`:** "The figure's n counts Nodes."
   - The figure says n = 3 and the table under it says n = 300, for the same results. The sentence does explain it, but I first read n = 3 as the sample size behind the intervals.
   - Held me: a **moment**.

10. **Run plan, `eda_helper/run_plan.py`, `_add_node_gains_sentences`:** "The run makes at most 2 more fits for value after its model is chosen, to show what each Node adds in turn."
    - This is the first place I met the idea. "Node" has no meaning given here, and I couldn't tell whether 2 fits is a lot. It is also the last sentence of a long evidence paragraph.
    - Held me: a **moment**.

11. **Guide, lines 27-31:** "The order is that of the first Causal graph the Run file names that has a Node for every dataset the chosen model reads."
    - Two "that" clauses are stacked, and I first attached the second to the Run file.
    - Held me: a **reread**.

12. **Guide, lines 45-51:** "the bakes alone miss an order's value by a median of $7.10. Adding the mixes gives a gain of $0.05".
    - The example helped most of anything I read. It never says that a gain of $1.90 means the miss falls by $1.90, or what the final miss is.
    - Held me: a **moment**.

13. **`CHANGES.md`, lines 81-89:** "A time to event has none, nor does a Target whose chosen model is the baseline".
    - "has none" follows a sentence about fits, so I wasn't sure whether it meant no fits or no table. The guide also names a third case, a single Validation Unit, which is missing here.
    - Held me: a **moment**.

## Sentences that claim more than their numbers show

- **Report, line 120:** "clean-orders-1 adds to the prediction: its gain is 3.591 (95% interval 2.133 to 4.427)."
  - It gives the size and interval, but "adds" is flat. The model was chosen on these same Validation rows. The guide warns of that on lines 60-61; the Report section doesn't. The "worse" sentence on line 122 does say "on these rows".
- **Report, lines 63-64, and guide, lines 54-55:** "where two Nodes tell the same thing, the first gets the gain and the second seems to add little."
  - Stated as a rule, and no number in the section shows whether any two Nodes here overlap. A reader may take it as the reason for a small gain when there are others, such as stop 1.
- **Guide, lines 58-59:** "The interval gives the gains that remain possible."
  - Too certain. A 95% interval doesn't rule out gains outside it, and "0 to 0" would then mean that no gain is possible.
- **Guide, lines 38-39:** "so an early Node may be worth a little more than shown."
  - "A little" has no number behind it, and the settings can hide a later Node's gain too.

I found no causal claim and no "significant". The "doesn't say that changing anything at a Node would change" sentence is clear.

## The three stops that cost the most

1. **"gain is 0 (95% interval 0 to 0)"** (stop 1). It reads as a bug or as proof of no value, when the model's settings left no room for the Node. One sentence for identical predictions, and a wider settings caveat in the guide, would fix it.
2. **"Node" meaning a dataset** (stop 2). It contradicts the glossary, and the Report defines it after using it. Defining it in the first sentence, and in `CONTEXT.md`, would fix it.
3. **A negative "gain" on a miss, with no later scores in words** (stop 3). Giving the score before and after, such as "the median miss goes from 8.951 to 8.999", would fix it.
