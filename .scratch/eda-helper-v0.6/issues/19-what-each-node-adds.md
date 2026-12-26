# 19: The Report shows what each Node adds in turn

Type: task
Status: resolved
Blocked by: 17

## What to build

[D16](../decisions.md#d16---models-read-every-nodes-raw-columns). The user pictures each Node's result feeding the next.

- For each Target that reads several Nodes, fit the chosen model's kind and settings on the first Node's columns, then
  the first two, and so on, and show each one's Validation score and gain over the step before, with paired intervals.
- The order is the graph's, else time's. The Report says that a Node's gain depends on its place in the order, and
  that this is prediction, not cause.
- It chooses nothing. The full model is the one already fitted. The added fits are one fewer than the Nodes, counted
  in the Run plan.

## Files

`steps_explore_models.py` or a new step module, `report_explore_models.py`, `charts_models.py`, tests, a guide entry,
`CHANGES.md`.

## Done when

- Tests: the last step equals the published score; a Node of noise isn't shown to add anything.
- The beginner reader can say what the figure does and doesn't claim.

## Comments

- 2026-12-25, maintainer. 31 is being built beside this one and owns `run_plan.py`'s Search plan (how the budget is
  read and shown). Here, add only the line that counts the added fits. Put the step in a module of its own, since 18
  will change the Report's explore pages.
- **Tests phase.** `tests/toolbox/test_steps_explore_node_gains.py`, through explore's run on a small planted Study (`value` by least squares in time's order; yes/no `late` by a one-split tree in a drawn graph's order), then what it writes: `packet/table/node-gains-<target>.csv`, `packet/graph/node-gains-<target>.svg` and the Report; and the Run plan's Proposal. Every test fails on the missing table, figure, sentence or count, but three cases that guard what must stay: a Target that reads one Node, a plan with one, and an `eda` plan. Choices the tests make:
  - The table has one row a Node, in order: `dataset`, `columns` (those it adds), `model`, `measure` (the leaderboard's leading one), `score`, `score_low`, `score_high`, `gain`, `gain_low`, `gain_high`. A gain above 0 is better, whichever way the measure runs. The first Node's gain is empty.
  - The Target's own dataset is a Node too, last in time's order. A graph's order comes before time's.
  - The Report says that a gain "depends on its place in the order", names what set the order ("known", or the graph's version), says "not shown to add" of a Node whose interval holds 0, and "doesn't say that changing ..." (`wording.py` bans causal words here).
  - The Run plan says "2 more fits" (or "1 more fit"), then the Target and "each Node adds", in one sentence.
- **Open, not tested:** where a fixed dataset with no times stands in time's order; a dataset that several drawn Nodes, or none, name; a first Node none of whose columns the chosen model reads; a Target of several classes, or a time-to-event one. The step loops over Nodes, so the implement phase adds its scaling test, once its function has a name.
- **Found, not this ticket's:** `suite_transforms.residual_box_cox_lambda` can fail on a Target far from 0 for its spread (mean 250, SD 16). Its residual sum of squares seems to cancel to 0 or less at a low power, so the likelihood is infinite and SciPy warns, which stops a test. The planted Study uses a mean of 70 instead.
- **Implement phase.** Built `steps_explore_node_gains.py` (the models step calls it once the model is chosen) and `report_explore_node_gains.py` (its Report part: `report_explore_models.py` would have passed the size bar), with the figure in `charts_models.node_gains_chart` and the guide entry `what-each-node-adds`. A Node is one dataset. Choices the ticket left open:
  - The order is the first named graph's that has a Node for every dataset read (a dataset with several Nodes stands at its last), and time breaks its ties. Else it is time's: fixed datasets first, then by the median hours each value was known before the cutoff, on Training rows, then the Target's own dataset.
  - A column made from several Nodes' columns joins with the last of them. A Node the chosen model reads nothing of isn't a step, and the Report names it, so the Run plan says "at most". If one Node is left, the Report says there is nothing to add in turn.
  - A Target of several classes uses log loss and its ranked model with the smallest one. A time-to-event Target gets no table and no added fit; the guide and `CHANGES.md` say so. **Open:** whether it should have one.
  - A step whose fit or score fails is a row with no score, with why in the caption.
  - Scaling tests, in the ticket's test file: 9 to 18 Nodes sharing 18 columns, on 20,000 rows, took 2.16 times as long (bound 2.5), and the peak stayed flat. A fit's own cost grows with the columns it reads: with one column a Node, so twice the columns too, it was 3.13 times. Reproduce with `pytest --full -n 0 -rP -k "doubling or flat"` on that file.
  - The guide entry says "Source checked: no", so the export refuses it until its source is read first-hand.
- **Edits outside Files, implement phase.** `links.py` (the Nodes' order) and `steps_explore_dataset.py` (saves it in the links' record, which the step and the Report read); `steps_explore_models.py` (calls the step); `run_plan.py` (only the sentence counting the added fits, not the Search plan); `tools/toolbox_registry.py` and the module lists in `test_public_names.py`, `test_search.py` and `test_steps_periods.py` (the new modules); `eda_helper/guide.html` (built again); `tests/file_seconds.json` (the new file's time).
- **Fix phase.** The ticket's test file read its packet tables with `pd.read_csv`, which the offline policy counts as a fetcher; it now uses `test_steps_explore.packet_table`, the csv-module reader, with every assertion as it was. `test_reading_a_link_scales_with_the_rows` and `test_network_fit_work_scales_with_rows_and_nodes` failed once on time (2.98 and 2.52 times, bound 2.5). The ticket changes neither `links.matches_of` nor the network's fit, and with no change made to either both passed 4 runs of 4, three of them with `-n 0` (at most 2.31 and 2.28 times), so nothing was changed for them.
- **Review fixes phase.** Fixed: a graph now sets the order where it has a Node for every dataset the chosen model reads, not every linked one, so `steps_explore_dataset.py` saves each graph's order and time's, the models step takes the first that holds them all, and the table's new `order_set_by` column names what set it, which the Report reads; the guide names each Target that gets no table, and `CHANGES.md` the baseline; text joined with `+`; the names `table` and `nodes`; the table rows below. Declined or left:
  - *"Node" for a dataset (Standards 1).* The ticket and D16 call it a Node, the tests need "each Node adds" in the Run plan, and the Report and guide each say that a Node here is one dataset. The glossary's entry should say so too: `CONTEXT.md` is outside Files, so that is left to the maintainer.
  - *One map of columns to their sources (Standards 4).* `_predictor_counts_of` gives every accepted interaction the sources of them all, which is right for a count and wrong for which Node adds one. One function for both needs the models step's setup to save each interaction's own sources, in `steps_explore_interactions.py` and `steps_explore_model_sizes.py`, outside Files.
  - *Refitting a candidate (Standards 5).* Both already call the one function, `model_cards.fitted_on_list`. What repeats is reading three saved settings, and the replay reads its list by name where this passes one of its own.
  - *Time-to-event Targets (Spec a2).* Still open above, for the maintainer.
  - *The beginner reader (Spec a3).* It runs in a later phase.
- **Wording phase.** The beginner reader's report is [reports/19-beginner-reader.md](../reports/19-beginner-reader.md).
  Fixed: stops 3 and 5 to 13, the Report's part of 2 (a Node is said to be one dataset first) and "cutoff" in 4. Each
  later Node's sentence now gives the score before and after, from the table. **For the user**, since each would change
  what a sentence claims or what the Report shows: stop 1 (say when the predictions are identical, and widen the
  guide's settings caveat), the times that set the order in 4, and the report's four sentences that claim more than
  their numbers show. **For the maintainer:** `CONTEXT.md`'s *Node* entry (stop 2), outside Files.
- **Outside Files, wording phase:** `run_plan.py` (the same sentence) and `guide.html` (built again).
- **2026-12-25, the maintainer's answers, built.** Each sentence changed for a reader:

  | Where | Before | After |
  |---|---|---|
  | Report, a Node that changes no prediction | "is not shown to add to the prediction: its gain is 0 (95% interval 0 to 0), and that interval holds 0" | "changes no prediction: with its columns or without them, the model predicts the same on every Validation row. The likely reason is the model's settings, which can leave it no room to use this Node. A tree of one split, for example, reads one column. So this doesn't say that the Node is of no use." |
  | Report, time's order | only the rule that set it | adds "Here, clean-bakes-1 was typically known 48 hours before the outcome and clean-mixes-1 6 hours before it (each the median over the Training rows that read a value). Check that against how your process runs." It says "the row's cutoff" where the Run file names an earlier one, and names a Node that never changes or that no Training row reads. |
  | Report, a gain above 0 | "adds to the prediction: its gain is ..." | "is shown to add to the prediction on the Validation rows: its gain is ...", and once above the list: "Each gain is what the Validation rows show. Those rows also chose the model, so it may be smaller on new rows." |
  | Report and guide, two Nodes that overlap | "the first gets the gain and the second seems to add little" | "the first may get the gain, and the second may then seem to add little" |
  | Guide, the interval | "The interval gives the gains that remain possible." | "The gains inside the interval fit these rows, and a 95% interval can still miss the true gain." |
  | Guide, the settings | "an early Node may be worth a little more than shown" | "an early Node may be worth more than shown. The settings can hide a later Node's gain too: a tree of one split reads one column, so a Node added after that column may change no prediction." |
  | Guide, its example | ended at the median miss | adds that the orders are shown to add on these Validation rows, which also chose the model |
  | Report, a time-to-event Target's models | nothing | "What each Node adds in turn isn't shown for a time-to-event Target: a gain needs both fits scored on the same resamples, and this version doesn't yet compare two fits that way by Harrell's C." The guide says the same. |
  | `CONTEXT.md`, *Node* | "One business quantity in a Causal graph." | adds "In the Report's section on what each Node adds in turn, a Node stands for one dataset." |

  - The table has a new column, `changes_predictions` (yes or no; empty for the first Node). The predictions are
    compared only where every resample's score is the same, so no other step predicts its rows twice.
  - **A time-to-event Target** keeps no table in 0.6. That closes the point left open above.
- **`residual_box_cox_lambda`, mended here.** The cause was as the tests phase thought: at a low λ a Target far from 0
  for its spread is nearly flat, so its residual sum of squares, a small difference of large sums, was lost to rounding.
  On made Targets of mean 250 and SD 16 it stopped with SciPy's warning in 11 of 180, and gave an end of λ's interval up
  to 3.6 off in others, with no word of it. The Target is now divided by its geometric mean first, which changes no λ.
  `CHANGES.md` and the guide's `residual-box-cox` entry say so.
- **Outside Files, 2026-12-25:** `suite_transforms.py` with its test and guide entry, and `CONTEXT.md` (both asked for);
  `report_explore_models.py` (calls the time-to-event sentence); `steps_explore_dataset.py` (the links' record keeps
  `cutoff_column`, which the Report's step can't read from the Run file); `links.py` (`time_text` is public, and gives 48
  hours as hours, not 2 days); `guide.html` (built again).
- **Tests, 2026-12-25.** `near` had three failures. One was a function body over the size bar, now split. The memory test
  `test_gallery_growth_with_drawn_requests` passed alone twice. **Open:** `test_reading_a_link_scales_with_the_rows`
  (bound 2.5) fails now and then with or without this ticket: alone and in turn, the base e7c63712 gave 2.82, 2.67, 1.57,
  1.97 and 2.19, and this tree 2.24, 2.19, 2.16, 2.16 and 2.61. Five earlier runs of this tree alone gave 2.84, 2.44,
  2.21, 2.55 and 2.50 (three failed). The bound is as it was.
- **Sources to read**, for the entry `what-each-node-adds`, still "Source checked: no": Efron, B., and Tibshirani, R. J.
  (1993), *An Introduction to the Bootstrap*, Chapman & Hall: percentile intervals from resamples, and resampling both
  fits' scores together. <https://doi.org/10.1201/9780429246593>. It is the entry's only source.

### Rows for the one-function table

| Task | The one function |
|---|---|
| How long before its cutoff a linked dataset's value was typically known | `links.typical_lead_of` (0.6's 19) |
| The orders, each Causal graph's and time's, in which the datasets linked to a Target's can be added as Nodes | `links.node_orders_of` (0.6's 19) |
| The order for the datasets one model reads, and what set it | `links.node_order_of` (0.6's 19) |
| The dataset each Predictor offered for a Target is read from | `steps_explore_node_gains.nodes_of_predictors` (0.6's 19) |
| A stretch of seconds in words, in days or in hours up to two days | `links.time_text` (0.6's 19) |

- 2026-12-25, maintainer. The [byte check](../../byte-check/e7c63712-171490b0.md) finds 6 of 3,058 files different: the Box-Cox
  power of a model's residuals moves in its 8th digit, by the mend of `residual_box_cox_lambda`, and the Model selection
  page gains a blank line for each Target. Its warnings are the same. A run on one dataset shows no table here.
