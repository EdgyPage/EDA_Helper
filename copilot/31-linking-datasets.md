# Copilot file 31: Linking datasets (EDA Helper 0.5.0)

**Follow the steps below in order, as written, and add nothing to them.**

Objective: write a Run file's `links`, so that an explore or effects run reads a column from another Clean dataset by the right key and the right time, and settle the run's refusals and warnings about it. Load this file in a new chat. To read what the Report says of a link, load `33-reading-links-and-nodes.md`; for any other Run file section, `02-writing-a-run-file.md`.

## Terms

- **Run file**: `run.json` in a run's folder; copy a section from it whole.
- **Clean dataset**: a prepare run's typed data, named by its version, such as `clean-orders-1`.
- **Target**: a column a run explains. **Predictor**: a column offered to explain it.
- **Unit**: one thing followed, such as an order. **Unit key**: the column that names it.
- **Link**: how the rows of another dataset are matched to the Target's: the key columns they share, and when each row was known.
- **Known at**: the time a row's values were there to read, which can be later than when they happened.
- **Outcome time**: when the Target's value was recorded. **Cutoff**: the time a row must be known before, the outcome time or an earlier one.
- **Node**: one quantity of a Causal graph, the person's drawing that an effects run reads, with its columns.

## Patterns: when the person says X, write Y

| ID | The person says | Follow |
|---|---|---|
| P1 | "the Predictor is in another dataset", "use the oven readings too" | W1, R1, R2 |
| P2 | "link it by site and day", "the key is" | W1, R3, R4 |
| P3 | "it is posted a day later", "known at" | W2, R6 |
| P4 | "only what we knew when the order came in", a cutoff | W2, R7 |
| P5 | "it never changes", "has no times" | W1, R8 |
| P6 | "only dates", "the same day", "the order within the day" | R9 |
| P7 | "is my link right" | R5 |
| P8 | a refusal or warning about `links` or a linked dataset | R11 |

## Rules

- **R1** Leave `links` as it is where one Clean dataset holds the Target and every Predictor.
- **R2** For explore, name every dataset in `inputs.clean_datasets`, and offer the Predictor in `objective` by its own name, such as `oven_temp`. The run reads it onto the Target's rows, in a column with a long name that says where it came from, such as `bakes_oven_temp_last_by_order_id`: use that name in every other section, such as `columns.fills`. effects reads the datasets attached to its graph's Nodes.
- **R3** A dataset is linked by the Unit key unless `links.datasets` lists it. In effects, a Node with no Unit key is read by day. List a dataset only where it has other keys (R4), its own known-at column (R6), or no times and values that never change (R8). Each item is `{"dataset", "keys", "known_at", "fixed", "notes"}`, the dataset by its exact version.
- **R4** `keys` lists the columns the two datasets share, such as `["site", "day"]`, or is `null` for the Unit key. Each has the same name in both datasets. A row matches only where every key is the same, written the same way: `A-17` never matches `A17`. Mend a name or a spelling in a Cleaning script (file `03-a-cleaning-script.md`), never in `links`.
- **R5** A link is right where its key names the same thing in both datasets, is never used again for something else, and its known-at column says when the values were there to read. **A match doesn't show it**: two datasets both numbered from 1 match in full. Ask the person who keeps the data; then read what the Report checked (file 33).
- **R6** `known_at` names the column that says when each row's values were known, such as `posted_at`, not when the thing happened. With `null`, the run takes the dataset's end time where a Causal graph it reads names one, else the date that prepare split the dataset on, else its first date column. In effects, the first date a Node attaches is used in place of either of those two on the rows where it is later. A date with no hour is known at the end of its day. A row with no such time is never read.
- **R7** Only rows known before the cutoff are read; one known at that very time isn't. The cutoff is the outcome time: the column `effects.outcome_time_column` names, in explore too, else the date that prepare split the Target's dataset on, which the person checks. `links.cutoff_column` names an earlier time, such as when the prediction is needed. A row missing either time reads nothing, and effects leaves its Unit out. Where the cutoff is later than the outcome, the outcome time is used.
- **R8** `fixed` is `true` only where the person says that the values never change, such as a product's weight. With `false`, a dataset with no times is left out: the run goes on without its columns and warns. For a dataset that has times, `fixed` matters only where there is no outcome time: `true` reads its rows all the same, and `false` is refused. Never set it only to end a warning.
- **R9** Where a row and the cutoff share a day and either has only a date, their order isn't known. The run reads the row and warns, with how many rows rest on it. If the row was written after the outcome, the scores or the estimate can mislead. To be surer, name a column that holds times of day, as `known_at` or as the outcome time. Where an earlier day's value is what matters, link by a column that holds that day. A row of a later day is never read.
- **R10** The run reads the last row known before the cutoff. Where there are several, explore's search also tries their mean, lowest, highest, count and time since the last. Nothing is written for these: file `20-the-guided-search.md` names each list.
- **R11** By the message:
  - "No Clean dataset named in the Run file holds the Predictor": spell it as its Clean dataset does, or name its dataset in `inputs.clean_datasets`.
  - "is a column of" two datasets: keep the one meant in `inputs.clean_datasets`, or rename a column in a Cleaning script.
  - "has no such column" for a key: name keys both hold (R4).
  - "nothing says when each outcome": name the outcome's own time in `effects.outcome_time_column`, or `fixed` as R8 says.
  - "has no times": R8. "only dates": R9.
  - "is later than its", on some rows: ask which column says when the values were known, and name it as `known_at`.
- **R12** Ask for each dataset's column names, its keys and what each date means; never rows of data.

## Always

- **A1** Copy each section you change whole. Never write `workflow`, `proposals` or `decisions`.
- **A2** Ask what a date means before you name it. Never guess a key, a known-at column or `fixed`.

## Worked patterns

### W1: a key of two columns, and a dataset that never changes

Person: "explain late by the crew on shift, in clean-staffing-1 by site and day, and the product's weight, in clean-products-1 by sku. Weights never change."

```json
{"objective": {"question": "What goes with late orders?",
    "targets": [{"target": "late", "predictors": ["crew", "weight_kg"], "notes": ""}],
    "hypotheses": [], "confidence": 0.95, "costs": {}, "notes": ""},
  "inputs": {"clean_datasets": ["clean-orders-1", "clean-staffing-1", "clean-products-1"],
    "raw_data_sources": [], "batch_folders": [], "derived_sets": [], "causal_graphs": [], "notes": ""},
  "links": {"cutoff_column": null, "datasets": [
      {"dataset": "clean-staffing-1", "keys": ["site", "day"], "known_at": null, "fixed": false, "notes": ""},
      {"dataset": "clean-products-1", "keys": ["sku"], "known_at": null, "fixed": true, "notes": ""}],
    "notes": ""}}
```

### W2: known later than it happened, and an earlier cutoff

Person: "the lab posts its results in posted_at. Use only what was known when the order was placed, ordered_at."

```json
{"links": {"cutoff_column": "ordered_at", "datasets": [
      {"dataset": "clean-lab-2", "keys": null, "known_at": "posted_at", "fixed": false, "notes": ""}],
    "notes": ""}}
```

## Steps

1. **Read** the request, the pasted `run.json` and column names, or ask (R12). Done when you have them; go to 2.
2. **Find** each part's Patterns row. Done when each has one; go to 3.
3. **Write** each section whole. Done when all are in; go to 4.
4. **Check** each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply** as Output says. Done when sent.

## Output

1. **Sections**: one ```json block, the changed sections whole. For P7 alone, plain sentences.
2. **Notes**: what each link reads, what the person should check (R5), and "Run `run.go()`".

## Self-check

- **C1** Each item of `links.datasets` has its five keys, and its dataset is in `inputs.clean_datasets` or on a Node.
- **C2** `fixed` is `true` only where the person said that the values never change.
- **C3** No reply says that a match shows the key is right.
