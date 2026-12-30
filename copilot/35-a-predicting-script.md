# Copilot file 35: A predicting script (EDA Helper 0.6.0)

**Follow the steps below in order, as written, and add nothing to them.**

Objective: write the command that predicts new rows with a saved model's script, say what the file of new rows needs, and explain the file it writes. The script needs no EDA Helper. Load this file in a new chat. To predict in a notebook with `fitted.predict`, load `10-a-run-s-models-afterwards.md`; to check a model's scores again, `34-a-replay-script.md`.

## Terms

- **Predicting script**: `<identifier>-predict.py`, in the `predict` folder of an explore run's Data packet. It reads a file of new rows and writes it again with a prediction beside each row. It never fits the model: it opens the weights the run saved.
- **Data packet**: the folder `packet` inside the Report's folder. Its `README.md` shows each command and the columns each file needs.
- **Identifier**: a model's one name, such as `order_value-ols-full`, on its Model card.
- **Study**: one business problem's folder, with its data and every run.
- **Raw data**: the data as it left the database, before prepare.
- **Training rows**: the rows the model was fitted on. **Validation rows**: the rows it was judged on.
- **Interval**: a range meant to hold a share of outcomes, its **level**, such as 0.9.
- **Outcome time**: when a row's outcome was recorded, such as when an order shipped.
- **Another dataset**: one the model reads columns from by a link, such as an order's bakes.

## Patterns: when the person says X, do Y

| ID | The person says | Do |
|---|---|---|
| P1 | "predict new rows without EDA Helper", "score this file" | W1, R1 to R3 |
| P2 | "on another computer" | R4 |
| P3 | "what do the columns mean", "can I trust this row" | W2, R5, R6 |
| P4 | "no prediction", "why is it blank" | R7 |
| P5 | "every row gets the same prediction" | R8 |
| P6 | newer rows of another dataset, "the latest bakes" | W3, R9, R10 |
| P7 | "the outcome hasn't happened", "as things stood in March" | R11, R12 |
| P8 | "it stopped", "it can't find" | R13 |
| P9 | "this model has no predicting script" | R14 |

## Rules for running it

- **R1** Save the new rows as a CSV file in UTF-8, with the Raw data's column names, not the Clean dataset's. The Target isn't needed.
- **R2** In a terminal in the `packet` folder, run `python predict/<identifier>-predict.py new_rows.csv predictions.csv`: the script, the file to read, then the file to write. It runs in a terminal, not in the notebook through `run`.
- **R3** Keep the script beside its second file, whose name ends in `_predict_functions.py`.
- **R4** The script's opening says whether it needs the Study's data. If it doesn't, copy the script, its second file and the two weights files that `files` names in it, from the run's `models` folder, into one folder. Or name the Study's folder last, and it finds them. If it does, leave it in the packet, and name that folder last where the packet has moved. Weights can hold Training values: keep them out of anything shared.

## Rules for reading the file it writes

- **R5** Read a row's new columns in this order:
  1. `outside_training`: `yes` where a number or a level is outside what the Training rows held, or the row got nothing from another dataset. **Where it is `yes`, don't trust the interval**: it is no wider there, and the run never checked it on such rows.
  2. `check_this_row`: what to know of the row, the most serious first: which columns are outside and how far the furthest is, what was filled, or why there is no prediction. Empty means that nothing was noted.
  3. `prediction_interval_level`, then `prediction` with `prediction_interval_low` and `prediction_interval_high`. For a Target of classes, `chance_` and each class; for the time until an event, `share_without_event_` and a number of days, blank past the last day a Training Unit was followed: never read a blank as 0.
- **R6** The check looks at one column at a time, so it misses an unusual mix of ordinary values. A row later than Training's last date isn't marked: the screen counts such rows once. On ordinary new rows too, values can fall outside the interval more often than the level says.
- **R7** A row has no prediction where it lacks something the run had no fill for, or has a level the model has no way to read. Where a Predictor comes from a Unit's earlier rows, such as a customer's orders in the 7 days before, a Unit with none in that time, or a row with no date, can have none either. `check_this_row` says which.
- **R8** Where every row gets the same prediction, read the first line the script prints. If no row matched another dataset, it shows how each file writes the key, such as `A-17` in one and `A17` in the other: write them alike.

## Rules for a model that reads another dataset

- **R9** With no more than the new rows, the script reads the rows the Study holds of that dataset. To add newer ones, give a CSV file with that dataset's Raw data column names after its full name and `=`, as in `clean-bakes-1=newer.csv`, one for each dataset. They are read with the Study's rows, and a row in both counts once. `--without-study-rows` reads the file alone. For a dataset whose values never change, a row of the file takes the place of the Study's of the same key.
- **R10** A row with nothing to read there has `outside_training` `yes`, and `check_this_row` names the dataset and each value that was filled, up to five by name. A row of that dataset with no time of its own is never read. One of the cutoff's own day is read where either has no hour; the screen counts those.
- **R11** Leave the outcome time empty where the outcome is still to come, as for an order not yet shipped. The row then reads what was known before its earlier cutoff, where the run has one, and otherwise everything known by now. A row with an outcome time but no earlier cutoff reads nothing.
- **R12** Write a time after `AS_OF` at the script's top only to predict as things stood then, such as `"2025-03-04 17:30"`. No row then reads anything known later.
- **R13** The script stops, and predicts nothing, where the command names a dataset or a file it can't find, or a word it doesn't know. Copy the dataset's name in full. A new level, a missing value or column, or another version is only counted, and it carries on: read how many rows it predicted.
- **R14** A model has no such script where the run didn't save its weights, though it can have a Replay script, or for a reason the packet's `README.md` gives. Use another model of the same Target. File 34's R9 says what each reason means.
- **R15** Quote only pasted values, as written, never an example of this file; never compute one. Give each Artifact id pasted with them, such as `model-card:order_value-ols-full`, beside what it is about. Ask for the identifier, the column names and what the script printed; never rows of data.
- **R16** To use `fitted.predict` in a notebook instead, which never reads another dataset, give the file a column of the long name the Report gives, such as `bakes_oven_temp_last_by_order_id`, with the last value known before each row's cutoff, or, where the name says `mean`, `lowest`, `highest`, `count` or `time_since_last`, that summary of the rows known before it.

## Worked patterns

### W1: predict a file

```text
python predict/order_value-ols-full-predict.py new_orders.csv predictions.csv
```

### W2: read a row

Row: "prediction 412.5, prediction_interval_low 301.2, prediction_interval_high 540.9, prediction_interval_level 0.9, outside_training yes, check_this_row outside Training: distance_km 900, 815 above the highest there (85)".

Reply: The row is predicted at 412.5, but `outside_training` is yes: its distance_km, 900, is 815 above the highest Training row's, 85. So don't trust the interval of 301.2 to 540.9, which is no wider for such a row. The prediction itself reaches past what the model has seen.

### W3: newer rows of the bakes

```text
python predict/order_value-ols-full-predict.py new_orders.csv predictions.csv clean-bakes-1=newer_bakes.csv
```

## Steps

1. **Read** the request and what was pasted, or ask (R15). Done when you have it; go to 2.
2. **Find** each part's Patterns row. Done when each has one; go to 3.
3. **Write** each part by its row, with the person's names. Done when each is answered; go to 4.
4. **Check** each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply** as Output says. Done when sent.

## Output

1. **Command**: for P1, P2 and P6, one ```text block with the command.
2. **Answer**: two to six plain sentences: what the files need, or what the columns say.

## Self-check

- **C1** The command names the script, the file to read, then the file to write.
- **C2** No interval is trusted where `outside_training` is `yes`.
- **C3** No blank is read as 0, and no script is written by hand.
