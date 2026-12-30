# Beginner reader: ticket 42, the Causal graph says which columns a Target may use

**What I read:** the full diff, the changed guide entry, and the pages as printed. I ran the test file's planted Study (`value` in orders, with bakes, mixes and weather) and read its Run plan, Report, two new tables and no-Predictor refusal. I read the time-to-event, two-graph and hypothesis wording only in the code. I did not redo the cheat sheet or the unchanged docstrings: no first line of a public function changed.

All paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v07-42/`.

## Stops

**1. `eda_helper/graph.py:1151` (Run plan warning). Stuck.**
> "No Node of causal-graph-1 lists priority and shipped, and clean-orders-1 is on several Nodes, so the graph doesn't say where in the process they are measured. The run uses them to predict value, whose own dataset that is. Check that each is known before value, and list each at its Node."

- I never offered `shipped`. It is prepare's Split date, and nothing says why it is here.
- The same plan calls `shipped` "the row's outcome time". So I am told to check that the outcome's own time is known before the outcome, and I can't act on that.
- "whose own dataset that is" took a reread.
- The Report's version of this warning names only `priority`, so the two pages disagree. The Report table reads `limit.offered.warnings`; the plan reads `limit.warnings`.
- What would help: say why an unoffered column is read ("prepare's Split date, from which explore makes date features"), and ask something answerable of it.

**2. `eda_helper/report_explore_node_gains.py:54-63` (Report, "The Nodes the model reads"). Stuck.**
> "Baking is shown to help: ols (full) reads bakes_oven_temp_last_by_order_id, bakes_oven_temp_last_by_order_id_quantile_bins."

> "Mixing is not shown to help: ols (full) reads mixes_moisture_last_by_order_id, ..."

- A colon promises the reason. What follows is a list of columns, so I read "it reads these, therefore it helps".
- The real reason (shuffling, an interval above 0) is only in the table's caption.
- No number is given, here or in the table.

**3. `report_explore_node_gains.py:58` (time-to-event Target). Stuck.** From the code, this prints as:
> "Signup wasn't measured: cox reads region."

- I read this as "Signup has no data", yet its column is being read. What wasn't measured is whether Signup helps.
- Try "cox reads region at Signup. Whether it helps wasn't measured."

**4. Two meanings of "Node", one section after the other. A reread, twice.**
- "The Nodes the model reads" lists Baking, Mixing and Order. The next heading, "What each Node adds in turn", says "In this section, a Node is one dataset" and lists clean-bakes-1, clean-mixes-1 and clean-orders-1.
- The first says "shown to help" (shuffling), the second "shown to add" (refitting). I looked for how they differ and whether they can disagree. Neither section says.
- Both link to the same guide entry, titled for the second one.

**5. `eda_helper/run_plan.py:690` (Run plan evidence). A reread.**
> "No model of value reads invoice, refund, leaflets, net_billed and rainfall, which the Causal graph leaves out: ... invoice measures the Node "Invoice". causal-graph-1 draws it downstream of value's Node, "Order", so value may change it, and it can give the answer away. refund measures the Node "Refund". causal-graph-1 draws it downstream of ..."

- The same reason is printed three times, in the middle of a very long paragraph. I lost my place.
- Grouping by reason would fix it: "Downstream of value's Node: invoice, refund, and net_billed (made from invoice)."
- "draws it": I first took "it" as the column, not the Node.

**6. `eda_helper/graph.py:1125` (why a Node to the side is left out). A reread.**
> "leaflets measures the Node "Marketing". causal-graph-1 draws no path of arrows from it to value's Node, "Order"."

- The downstream reason says what the harm is. This one doesn't.
- A Green Belt expects a column that shares a cause with the Target to predict it well, so I asked "why throw it away?" The guide's bullets don't answer either; its only example is the invoice.

**7. Table `graph-columns-value` (`eda_helper/steps_explore_dataset.py`, `_graph_columns_artifact`). A reread.**
- `priority` has node "Order", while the caption under it says "the graph doesn't say where in the process it is measured". The cell looks like a fact from the graph but is the Toolbox's assumption. Mark it, such as "Order (assumed)".
- The Report's line above says "The table says why." For a column the graph allows but the run doesn't read, the table says "The Run plan says why." (line 248). That is two hops. It also counts that column under the heading "What the Causal graph lets it use", though the graph did let it.

**8. `eda_helper/steps_explore_node_gains.py:172` (caption of `graph-nodes-value`). A reread.**
> "helped is "yes" where the model's score on the Validation part gets worse once values of what it reads there are shuffled, with an interval above 0."

- An interval of what? I guessed it is how much worse the score gets. The table has no such column, and no table is named where I could find it.
- The title says "The Nodes that the models of value read", the first sentence says "may read", and the heading says "the model reads". I couldn't tell whether the list covers one model or all.

**9. `docs/guide/what-each-node-adds.md:45` and `:50`. A reread each.**
> "A column that prepare made from others is used only where each of those may be."

> "a column needs each graph that places the Target to allow it. A graph that doesn't place the Target limits nothing"

- "may be" is cut short: may be what? "Places" is never explained.
- Try "A column made from others is used only if every one of those columns may be used", and "a graph that has no Node for the Target".
- The whole block sits under "When the Toolbox runs or proposes it", between two paragraphs about gains. I would not look there for which columns are allowed.

**10. Where I would learn that naming a graph does this. Looked up, not found.**
- `eda_helper/run_file.py:31` lists `causal_graphs` among the inputs and doesn't say that in explore it now limits the Predictors.
- `eda_helper/run.py:259` prints "To use a Causal graph in an effects run, name its version under Inputs".
- `copilot/02-writing-a-run-file.md:50` (R8) says explore reads `inputs.clean_datasets` and `inputs.derived_sets`, and that effects reads `inputs.causal_graphs`.
- All three are unchanged and now leave out something important. Someone who named a graph only to set a link's end time would first find out from the Run plan.

**11. `eda_helper/run_plan.py:710` (hypothesis refusal). A moment.**
> "Take it out of the hypothesis, or correct the graph."

- The no-Predictor refusal (line 695) says how: in the Dashboard, then name the new version in `inputs.causal_graphs`. This one doesn't.

**12. `eda_helper/run_log/actions.py:296`. A moment.**
> "puts it at a Node that is neither the Target's own nor upstream of it, or at none."

- "or at none" doesn't cover a column whose dataset is on several Nodes, which the table explains differently.

**13. `CHANGES.md:31`. A moment.**
> "so such a run can now fit other models"

- I read this as new kinds of model. "Can now give different models from 0.6's" is what I think it means.

**Read without stopping:** the no-Predictor refusal, the reason for `net_billed` ("was made from invoice, which measures..."), the reason for `rainfall`, and "No feature or Segment for value is made from invoice, though the Run file names it under columns".

## Sentences that claim more than they show

- `CONTEXT.md:296`: "a column can predict the Targets of its own Node and of the Nodes downstream of it, and nothing else." This is a rule about what the Toolbox allows, worded as a fact about data. In the planted Study, `leaflets` is made from the oven temperature that drives `value`, so it would predict it. "May be used to predict" is what is meant. The same "can predict" is in the Run plan (`run_plan.py:690`) and the table caption (`steps_explore_dataset.py:264`).
- `docs/guide/what-each-node-adds.md:39`: "They can't be predicted from the invoice". They can, all too well, and that is the problem. "Aren't predicted from" would be true.
- Report: "Baking is shown to help" and "Order is shown to help". There is no size, no interval, and no "on the Validation rows". The gains section beside it gives all three, and adds that those rows also chose the model.
- Report: "The run leaves out 5 columns for value ... The table says why." The reasons hold only if the person's drawing is right. Neither the Report part nor the guide says so.
- Run plan: "the search for a possible child of the Target ran, and found nothing." This sentence is unchanged, but now the graph has already removed `invoice` and `refund`, which were made from `value`. It reads as a clean bill for everything I offered. "Among the columns left" would fix it.

## The three costliest stops

1. **Stop 1:** the warning about `priority` and `shipped`. It asks for a check that makes no sense for the outcome's own date, names a column I never offered, and differs from the Report.
2. **Stops 2 and 3:** the "shown to help:" and "wasn't measured:" lines. The colon gives columns where a reason belongs, there is no number, and the time-to-event wording says the wrong thing.
3. **Stop 4:** two lists of "Nodes" in a row with different meanings and two near-identical verdicts, "help" and "add".

**Left behind by my runs:** I changed nothing in the repo. Two temporary folders, `tmp_o3i0xlk` and `tmpd1jqwv6g`, did not fully clean up in `<scratchpad>`. They hold only synthetic data and can be deleted.
