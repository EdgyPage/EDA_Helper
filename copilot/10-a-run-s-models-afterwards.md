# Copilot file 10: A run's models afterwards (EDA Helper 0.1.0)

**Follow the steps in order, as written, and add nothing to them.** Load this file alone to
reopen a fit, predict on new data or read a Model card.

## Terms

- **Study** is the folder for one business problem. A **run** is one execution of a
  Workflow, the steps it takes.
- **Report** is `report.html`, the page a run writes. Its **Data packet** (`packet/`) holds
  the Artifacts, or result files, it cites.
- **Target** is the column a model predicts; a **Predictor**, a column offered to explain it.
  The **Predictor set** is `"full"`, all offered, or `"pruned"`, those kept after pruning.
  The **Leaderboard** ranks one Target's models on Validation, the rows used to compare fits.
- **Model card** is the written record of one fit. A Predictor's **Lineage** records the steps
  that made it from Raw data.
- **Raw data** is data as it leaves the database, CSV files or zips. A **Batch folder**
  groups Raw data files. A **Cleaning script** cleans Raw data before typing.
- **Training** is the rows used to fit the model. A **Unit key** identifies a Unit, such as
  an order. A **Grouping column** splits results by its levels (values), such as `depot`.

## Patterns

| ID | If the person asks for | Then use |
|---|---|---|
| P1 | a notebook cell to reopen a model or show its card | R1 to R4, W2 |
| P2 | predictions from a file, folder or DataFrame | R1 to R3 and R5 to R8, W1 |
| P3 | an explanation of a Model card | R9 to R11, W3 |
| P4 | help with a refusal while opening a model or predicting | R3, R5 and R6 |
| P5 | an explanation of a prediction table | R7, R8, R12 to R15, W3 |

## Reopen the fit

- **R1** If the notebook has `run`, keep it. With only `study`, call `study.open_run(name)`
  with the run folder's name. With neither, `import eda_helper as eh`, call
  `eh.open_study(folder)` with the Study's path, then open the run.
- **R2** Assign `fitted = run.model(target, model, predictors="full")`. If the Leaderboard reads
  `ols (full)`, pass `"ols"` and use the default `"full"`. If it reads `ols (pruned)`, pass
  `"ols"` and `predictors="pruned"`. If several fits match, ask which one.
  If the fit was never saved, choose from the refusal's list or fit it in a new explore run.
- **R3** **Open saved models only from runs you trust.** A saved model can run code when
  loaded and can hold Training values. Keep `models/` out of anything you share. If the file
  passes its hash check but the installed libraries cannot open it, `run.model` refits from
  the original data, settings and seed, and prints which it did. If the file or hash is
  missing or mismatched, restore a trusted copy or fit in a new explore run.
- **R4** For a short card summary, show `print(fitted)`. For the full record or named
  fields, use the `fitted.card` dict, or the card's Report section or its JSON under
  `packet/model-card/`. The card has no data rows.

## Predict on new rows

- **R5** Call `fitted.predict(path)` with the local path to a Raw data file or Batch folder.
  For a DataFrame, first write it with `frame.to_csv("new_shipments.csv", index=False)`,
  then pass that path. With Cleaning scripts and several original sources, name a single
  file for its source; in a Batch folder, keep the original filenames.
- **R6** Supply the needed columns in the original Raw data format, with the Unit key column
  if the run used one. The Toolbox replays Cleaning, types, transforms, pooled levels and
  fills in chunks. Restore an original script or supply a column as a refusal directs.
- **R7** `predict` returns the path to `<run>/predictions/<model>-<date>.csv` and prints the
  row count and counts by reason; a row can have several. The same model on the same day
  reuses that file, even for another Target or Predictor set: copy the CSV before
  predicting again.
- **R8** Read `row` as the original row number from one; Cleaning can leave gaps. Read
  `unit_key` if the run used one. Read `prediction` for a number Target or
  `chance_<class>` for each class, such as `chance_yes` and `chance_no` for yes or no.
  Read `uncertain_because` as an input flag or why a prediction is blank; empty means no
  flag. An out-of-range value can still get a prediction. A reason can name the fill used.
  The Report's scores measure how well the model did.
- **R12** For a number Target, `prediction_interval_low` and `prediction_interval_high` bound
  a prediction interval: across many rows it aims to include the share of outcomes in
  `card["conformal"]["coverage"]`. It bounds one row's outcome, not a coefficient.
- **R13** For a class Target, `prediction_set` lists the classes, joined by "; ", that aim to
  include the coverage share of outcomes. One row's set can miss; it is empty when no class
  made the set or the prediction is blank.
- **R14** `decision` appears only when the run stated the costs of each kind of miss. It
  applies the card's `decision` rule from those costs, so it can differ from the likeliest
  class and from `prediction_set`.
- **R15** When `uncertain_because` says a Grouping column level gets the interval or set
  pooled over all levels' Validation rows, that level had under 500, or none: coverage there
  holds only as far as the level behaves like them.

## Read the Model card

- **R9** Start with `target`, `model` and `predictor_set`. Read `predictors` in order by
  `name`, `lineage`, `transform`, `pooled` levels combined with others and `fill` for
  missing values, with its indicator if used. Read `settings` beside their defaults, then
  `seed` and `sample`. `sha256` is the saved file's hash. `chosen_by_only` records a
  `suite.only` pick by model name or `"best"`.
- **R10** If the card has a `formula`, `link` gives the equation's scale: identity keeps
  it, logit writes it in log-odds. If `first_levels` maps a Predictor to a level, such as
  `"depot": "North"`, that level is the comparison for its coefficients. Read
  `coefficients` and their intervals on the equation's scale. For log-OLS, exponentiate the
  fitted log prediction, then multiply by the `smearing` correction factor.
- **R11** If the card has `rules`, read the shallow tree's splits as rules the fit follows.
  If it has `importances`, explain each as the increase in loss after shuffling one
  Predictor on the stated Validation sample: mean absolute error for a number Target, log
  loss for a class Target. `versions` names the libraries used. Cite the `model-card:`
  Artifact id as given. Use supplied values; describe what the fit did, not a causal effect.

## Worked examples

### W1. Predict a number Target from a file

The finished notebook already has `run`. The Leaderboard lists `ols (full)` for
`delivery_days`. The new Raw data file is `new_shipments.csv`.

```python
fitted = run.model("delivery_days", "ols")
output = fitted.predict("new_shipments.csv")
print(output)
```

Open the returned CSV. Read `prediction` in days, its prediction interval, and
`uncertain_because` on flagged or blank rows.

### W2. Reopen a Study and inspect a pruned fit

```python
import eda_helper as eh

study = eh.open_study("shipments")
run = study.open_run("run-explore-shipment-times-1")
fitted = run.model("late", "logit", predictors="pruned")
print(fitted)
print(fitted.card["predictors"])
```

### W3. Read a card and a flag

If `first_levels` gives depot North, compare its coefficients with North.
If a prediction row flags a Predictor as above the Training range, say
which value went past the range and whether the row still has a prediction.

## Steps

1. **Choose the task.** Match the request to Patterns. When the task is known, go to step 2.
2. **Identify the fit.** Read the Target, model and Predictor set from the request,
   Leaderboard or card; ask for a name code needs. When the fit is identified, go to step 3.
3. **Write the answer.** Use the pattern's rules and the output contract. When every
   requested part is written, go to the Self-check.

## Output contract

- For a code request, give runnable notebook cells in ```python blocks, in order, then the
  one result to look for, such as the returned path or card field.
- For a reading request, give plain sentences: name the fit, explain the fields or flags
  asked about, and cite the Model card Artifact id when supplied.
- For a refusal, say what the Toolbox could not find or verify and give the recovery step.
- Finish every reply with `Used:` and the pattern and rule ids used.

## Self-check

- **C1** The code uses the names and paths the person supplied, with the correct Predictor set.
- **C2** Any prediction cell passes a path and uses the path returned by `predict`.
- **C3** Any card reading uses only supplied values and cites the given card Artifact id.
- **C4** The reply ends with `Used:` and names only ids this file gives.
