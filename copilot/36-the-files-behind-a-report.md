# Copilot file 36: The files behind a Report (EDA Helper 0.6.0)

**Follow the steps below in order, as written, and add nothing to them.**

Objective: say which file of a run holds what, follow a file of the Data packet back to the Raw data, say which rows a model read and which software the run used, and say what a model's weights files are for. Load this file in a new chat. For the run log, load `28-the-run-log.md`; for the scripts in `replay` and `predict`, `34-a-replay-script.md` and `35-a-predicting-script.md`.

## Terms

- **Data packet**: the folder `packet` inside the Report's folder (`report-` and letters), with the data behind each result.
- **Artifact**: a file there with an id: `packet/table/types-form.csv` is `table:types-form`.
- **Raw data**: the data as it left the database, in the Study's `raw/` folder. **Clean dataset**: the typed data prepare made of it.
- **Hash**: a fingerprint of a file that changes if one byte does. The same hash means the same file.
- **Split**: the parts prepare divides the rows into: Training, Validation and Confirmation.
- **Weights**: the numbers a fitted model predicts from. A row's own weight, how much it counts in a score, is something else.
- **Model card**: the record of one fitted model.
- **Cleaning script**: a short Python file that mends Raw data before prepare reads its types.

## The files

| File | What it holds |
|---|---|
| `packet/README.md` | how to read the log and run each script, and why any script is missing |
| `packet/trace.json` | each packet file's hash and the step that made it, back to the Raw data's hashes |
| `packet/rows.csv` | a row for each row of the data: where it came from, its part, and which models read it |
| `packet/cleaning/` | each Cleaning script as prepare ran it; with several Clean datasets, a folder for each |
| `packet/versions.json`, `packet/requirements.txt` | the software the run used |
| `packet/run-log.csv`, `packet/run-log-actions.csv` | the decisions, and what each kind of row means |
| `packet/replay/`, `packet/predict/` | the scripts that check a model or predict with it |
| `models/`, beside the packet's folder in the run | each saved model, `.pkl`, and its weights, `.npz` and `.json` |

## Patterns: when the person says X, do Y

| ID | The person says | Do |
|---|---|---|
| P1 | "where did this table come from", `trace.json` | W1, R1, R2 |
| P2 | "is this the same Raw data file", a hash | R3 |
| P3 | "which rows did the model read", `rows.csv`, `models_read:` | W2, R4, R5 |
| P4 | "which versions did it use", "install the same ones" | R6, R7 |
| P5 | "open the model without EDA Helper", `.npz`, weights | R8, R9 |
| P6 | "can I share this" | R10 |
| P7 | "these files aren't there" | R11 |
| P8 | a warning that a Raw data file changed while prepare ran | R13 |
| P9 | a Model card's `weight_files`, `weights`, `versions` | R6, R14 |

## Rules

- **R1** In `trace.json`, `files` names the step that made each file (`report` for one written with the Report); `steps` gives, under `given`, what each step was given; `raw_data` holds each Raw data file's size and hash.
- **R2** To follow a file back, look it up in `files`, then its step in `steps`, and so on until a Raw data file. `given` can list more than the step used: say "was given", never "used".
- **R3** Compare a file's hash with the saved one. The same: it is the file the run read or wrote. Another: at least one byte differs, which doesn't say what changed.
- **R4** In `rows.csv`, `source` is the Raw data file and `row` its number there, from 0 at the first row under the header; in a folder or zip of CSV files it runs on from file to file, in name order. `part` is the row's part of the Split, `left_out` whether the Split left it out, and `weight` how much it counts in a score. A run on several Clean datasets adds `clean_dataset`.
- **R5** `models_read:<Target>` is True where the Target's models were fitted on the row or scored on it. False means that the Split left the row out, or the row lacks a value the models need. A Bayesian network can read other rows, so it has a column of its own.
- **R6** `versions.json` names EDA Helper, Python, each library, and the matrix library, its processor code, its threads and the system. "not known" there changes no result. If the run took several sittings, both files hold the versions of the last that ran a step: for a model fitted earlier, go by `versions` on its Model card.
- **R7** `requirements.txt` pins the five libraries EDA Helper imports, in the form `pip` installs. Another version can change the last digits of a result.
- **R8** The `.pkl` needs EDA Helper, and opening one can run code: open it only from a run you trust. The `.npz` and `.json` beside it are the model's weights. numpy opens the `.npz` with `allow_pickle=False`, which runs no code.
- **R9** For new rows, use the predicting script (file 35): it prepares the rows too. Only where a person needs bare numpy code, `predicting_code_of` in `eda_helper/model_weights.py` returns it as text, and an example is at the top of that file. It takes rows already prepared as the Model card lists, and gives no interval and applies no decision rule.
- **R10** `trace.json` and `rows.csv` hold no value of the data. An explore run's `kept-predictions` tables hold each row's actual value: leave them out. Other tables, graphs and the run log can hold levels and numbers of it: read them before sharing. Keep `models/` out of anything shared: weights can hold Training values, such as the rows k-nearest neighbours keeps. Delete the `__pycache__` folder Python makes beside a script: it can hold the name of the folder it ran in.
- **R11** Data prepared before EDA Helper 0.6 has no hashes or row numbers. Run prepare again, then explore on what it exports.
- **R12** Quote only pasted values; never compute one, a hash among them. Name each Artifact by its id as well as its path, where the id was pasted. Ask for the entry or the header, never rows of data.
- **R13** "changed while this prepare run was under way": the Clean dataset may mix two versions of that file, and nothing was repaired. Start a new prepare run, leave `raw/` as it is until that run is done, and use the Clean dataset it exports.
- **R14** On a Model card, `weight_files` gives the hash of the `.npz` and of the `.json`, by file name, as `sha256` is the `.pkl`'s. `weights` is something else: `column` is the rows' weight column, and `class_balance` how the classes were balanced.

## Worked patterns

### W1: follow a file back

Pasted, for table:types-form: "files: table/types-form.csv, made by type_proposals. steps: type_proposals, given raw/orders.zip."

Reply: `table/types-form.csv` (table:types-form) was made by the step `type_proposals`, which was given `raw/orders.zip`. `raw_data` in the same file holds that zip's hash, so you can check that yours is the one the run read.

### W2: a row the models didn't read

Pasted: "source raw/orders.zip, row 41, part training, left_out False, models_read:late False".

Reply: The Split kept this row, so the models of late passed it over for the other reason: it lacks a value they need. Its place is row 41 of raw/orders.zip, counted from 0 under the header.

## Steps

1. **Read** the question and what was pasted, or ask (R12). Done when you have it; go to 2.
2. **Find** its Patterns row. Done when it has one; go to 3.
3. **Write** the answer by its row. Done when written; go to 4.
4. **Check** each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply** as Output says. Done when sent.

## Output

1. **Answer**: two to six plain sentences, naming each file by its path, one with the pasted Artifact id in brackets.
2. **Next**: the file to open, or the Copilot file to load, if any.

## Self-check

- **C1** Each file named is in The files.
- **C2** Nothing in `given` is said to have been used.
- **C3** No advice shares `models/`, or opens a `.pkl` from a run that isn't trusted.
- **C4** The reply names each pasted Artifact id, a Model card's too, such as `model-card:late-logit-full`.
