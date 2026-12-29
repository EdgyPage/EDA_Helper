# Copilot file 33: Reading links and Nodes (EDA Helper 0.5.0)

**Follow the steps below in order, as written, and add nothing to them.** Explain only the pasted Report, in its words and numbers.

Objective: explain what an explore run's Report says of the columns it read from other datasets, whether a link looks right, and what each dataset adds to the prediction. Load this file in a new chat. To write or change a link, load `31-linking-datasets.md`. For a dataset an effects run links, load `27-an-effects-report-s-events-and-units.md` with `06-the-causal-graph.md`.

## Terms

- **Artifact**: a file the run wrote, with an id such as `record:links-clean-orders-1`; the Report cites it.
- **Clean dataset**: a prepare run's typed data, such as `clean-orders-1`.
- **Target**: a column explore explains. **Predictor**: a column offered to explain it.
- **Key**: the columns two datasets share, by which a link matches their rows.
- **Cutoff**: the time a row must be known before: the outcome's, or an earlier one the Run file names.
- **Derived set**: the columns the run read onto the Target's rows, saved as a dataset such as `links-orders-1`.
- **Node**: here, one dataset, as one stage of a process.
- **Training part**, **Validation part**: the rows models are fitted on, and those they are judged on. **Confirmation part**: rows set aside for a last check.
- **Cleaning script**: a short Python file that mends Raw data before a prepare run reads it.

## Patterns: when the person says X, do Y

| ID | The person says | Do |
|---|---|---|
| P1 | "where does this column come from", a long column name | R1 |
| P2 | "why are values missing", "no match", "only after the cutoff" | W1, R2 |
| P3 | "many rows share one", "the intervals may be too narrow" | R3 |
| P4 | "is the link right", "with the keys shuffled" | W2, R4, R5 |
| P5 | "Check this link before you use its columns" | W3, R6 |
| P6 | "only dates", the order within the day | R7 |
| P7 | "is later than its", a later date | R8 |
| P8 | mean, lowest, highest, count, time since the last | R9 |
| P9 | "What each Node adds in turn", a gain, "which dataset helps" | W4, R10 to R12 |

## Rules for the columns read

- **R1** A name such as `bakes_oven_temp_last_by_order_id` says it: `oven_temp`, from the bakes, the last value known, linked by `order_id`. `sites_crew_by_site` comes from a dataset with no times.
- **R2** Quote how many rows read nothing, by the Report's reason: no key, no match, a match only after the cutoff, or only matches with no time. Those rows keep their place, with the value missing. Many with no match can mean that the keys are written differently: compare the two spellings.
- **R3** Where many rows read one row of the other dataset, the data hold only as many separate values as there are rows there. Say how many, and that an interval on such a column may be too narrow and its p-value too small.

## Rules for the evidence on a link

- **R4** **Finding a match doesn't show that a key is right.** Say it with every answer about a link. Give the share of matched pairs known before the cutoff beside the same share with the keys shuffled, the mean of 19 shuffles. It counts pairs, not rows.
- **R5** Then quote the Report's own reading:
  - "more than in any of the 19 shuffles": the times run the right way for this key, more than chance gives. It still doesn't show that the key is right;
  - "no more than in at least one": the match could be chance;
  - "less than in any": more rows come after the cutoff than chance puts there. Check the key, and the column read as when each row was known;
  - "Some kinds of its rows were known in time far more often than others", or "even a right key might do little better": the two shares can't tell.
  A dataset with no times has no such shares.
- **R6** Four marks can follow "Check this link before you use its columns". For each, the person checks at the source, and mends it in a Cleaning script, never in the Run file, then runs prepare and explore again:
  - keys "written two ways": make them alike, only where they name the same thing;
  - keys "used again for something else": give each thing a key of its own;
  - "rows of two processes": write each to a dataset of its own;
  - no better than shuffled keys: put the right key in, or correct the column that says when a row was known.
- **R7** "There are only dates in ..." means that some rows were read from the cutoff's own day, where the order isn't known. The run reads them, and the row isn't shown to be known first. Give the count of Training rows. If those rows were written after the outcome, the scores can look better than on new rows. The way out is a column with times of day, or a link by an earlier day (file 31).
- **R8** A warning that one date is later than the date read by default means that a value could be read before it was known. Ask which column says when the values were known; name it as `known_at` (file 31).
- **R9** The summaries sum up every row known before the cutoff. Only the search of the models reads them, each kind as a Predictor list. Where no model takes a list, that doesn't show that it is useless, only that the data didn't show that it helps.

## Rules for what each Node adds

- **R10** The chosen model is fitted again on the first Node's columns, then on the first two Nodes', and so on, each scored on the same Validation rows. A gain is how much better the score gets than at the step before: above 0 is better, whichever way the score runs. Quote it with its interval. "Not shown to add" means that the interval holds 0, not that the dataset is useless.
- **R11** A gain depends on its place in the order. Say what set the order, the person's Causal graph or the times the values were known, and that where two Nodes tell the same thing, the first may get the gain. Where a Node changes no prediction, the model's settings can be why.
- **R12** A gain is about prediction. It never says that changing anything at a Node would change the Target. These rows also chose the model, so the gain may be smaller on new rows. No table comes for a time to event, a chosen baseline (the model that reads no Predictor) or a Validation part of a single Unit.
- **R13** Quote only the pasted numbers, each with its Artifact id; never compute one, not even a difference or a remainder. Ask for the Report's sentences and ids; never rows of data.

## Worked patterns

### W1: rows that read nothing

Report: "Of the 900 rows of clean-orders-1, 7 had no key, 11 had no match and 13 had a match only after the cutoff. [record:links-clean-orders-1]"

Reply: Of 900 orders, 7 had no key, 11 no match, and 13 a match only after the cutoff (record:links-clean-orders-1). They stay in, with the value missing. For the 11, check how the two datasets write the key.

### W2: the shares

Report: "the matching row was known before the cutoff in 85.2%. The share is 51.4% with the keys shuffled [...] The share as linked is more than in any of the 19 shuffles. [record:links-clean-orders-1]"

Reply: In 85.2% of the matched pairs, the row was known before the cutoff, against 51.4% with the keys shuffled, more than in any of the 19 shuffles (record:links-clean-orders-1). So the times run the right way. That doesn't show that the key is right: ask whoever keeps the data whether it names the same thing in both.

### W3: a mark

Report: "Keys of `order_id` may be written two ways, such as A-17 in the Target's dataset and a17 in clean-bakes-1."

Reply: The two datasets may write one key two ways, A-17 and a17, and such rows are never matched. If they are the same orders, make them alike in a Cleaning script, then run prepare and explore again.

### W4: what a Node adds

Report: "clean-bakes-1 is not shown to add to the prediction: its gain is −0.05 (95% interval −0.64 to 1.18), and that interval holds 0. [table:node-gains-value]"

Reply: Added after the Nodes before it, clean-bakes-1 isn't shown to improve the prediction: its gain is −0.05 (95% interval −0.64 to 1.18), which holds 0 (table:node-gains-value). In another place in the order it could look different.

## Steps

1. **Read** what was pasted; if none, ask (R13). Done when you have it; go to 2.
2. **Find** each part's Patterns row. Done when each has one; go to 3.
3. **Write** each part by its row. Done when each is answered; go to 4.
4. **Check** each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply** as Output says. Done when sent.

## Output

1. **Explanation**: two to six plain sentences, each number with its Artifact id; no block.
2. **Next**: what to check or change, and the file that writes it.

## Self-check

- **C1** Every number is in the pasted text, with its Artifact id.
- **C2** No match, share or gain is said to show that a key is right.
- **C3** No gain is read as what a change would do.
