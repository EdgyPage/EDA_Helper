# Copilot file 10: A run's models afterwards (EDA Helper 0.1.0)

**Follow the steps in order, as written, and add nothing to them.** Load this file alone to
reopen a fit, predict on new data or read a Model card.

## Terms

- **Study** is the folder for one business problem, with its data and runs. A **run** is one
  execution of a Workflow, the steps it takes.
- **Report** is `report.html`, the page a run writes. Its **Data packet** (`packet/`) holds
  the Artifacts, or result files, it cites.
- **Target** is the column a model predicts. A **Predictor** is a column offered to explain
  the Target. The **Predictor set** is `"full"` for all Predictors offered or `"pruned"` for
  those the run kept after pruning. The **Leaderboard** is the Report's model comparison for
  one Target, ranked on Validation, the rows used to compare fits.
- **Model card** is the written record of one fit. A Predictor's **Lineage** records the steps
  that made it from Raw data.
- **Raw data** is the data as it leaves the database, in CSV files or zips of them. A
  **Batch folder** groups Raw data files. A **Cleaning script** cleans Raw data before typing.
- **Training** is the part of the run's rows used to fit the model. A **Unit key** identifies
  the same Unit, such as an order or a customer, in each dataset that tracks it.

## Patterns

| ID | If the person asks for | Then use |
|---|---|---|
| P1 | a notebook cell to reopen a model or show its card | R1 to R4, W2 |
| P2 | predictions from a file, folder or DataFrame | R1 to R3 and R5 to R8, W1 |
| P3 | an explanation of a Model card | R9 to R11, W3 |
| P4 | help with a refusal while opening a model or predicting | R3, R5 and R6 |
| P5 | an explanation of a prediction table | R7 and R8, W3 |

## Reopen the fit

- **R1** If the notebook already has `run`, keep using it. If it only has `study`, call
  `study.open_run(name)` with the existing run folder's name. If it has neither, use
  `import eda_helper as eh`, then `eh.open_study(folder)` with the existing Study's path,
  then open the run.
- **R2** Assign `fitted = run.model(target, model, predictors="full")`. If the Leaderboard reads
  `ols (full)`, pass `"ols"` and use the default `"full"`. If it reads `ols (pruned)`, pass
  `"ols"` and `predictors="pruned"`. If several Targets or fits match, ask which one.
  If the run never saved the fit, choose from the refusal's list or fit it in a new explore run.
- **R3** **Open saved models only from runs you trust.** A saved model can run code when
  loaded and some models hold Training values. Keep `models/` out of anything you share.
  If the saved file passes its hash check but the installed libraries cannot open it,
  `run.model` tries refitting from the original data, settings and seed. It prints whether
  it loaded or refitted. If the file or hash is missing or mismatched, restore a trusted
  copy or fit in a new explore run.
- **R4** If the person wants a short card summary, show `print(fitted)`. If they want the
  full record or named fields, use the `fitted.card` dict. To read the card directly, use its
  Report section or its JSON under `packet/model-card/`, such as `delivery_days-ols-full.json`.
  The card has no data rows.

## Predict on new rows

- **R5** Call `fitted.predict(path)` with the local path to a Raw data file or Batch folder.
  If the person has a DataFrame, first write it with
  `frame.to_csv("new_shipments.csv", index=False)`, then pass `"new_shipments.csv"`.
  If the run used Cleaning scripts and multiple original sources, use an original source's
  name for a single file. For a Batch folder, use the original filenames inside it.
- **R6** Supply the needed columns in the original Raw data format. The Toolbox replays
  Cleaning, types, transforms, pooled levels and fills in chunks. Include the original Unit
  key column when the run used one. If prediction asks for an original script, restore it.
  If the refusal says a column cannot be rebuilt, supply it as directed.
- **R7** `predict` returns the path to `<run>/predictions/<model>-<date>.csv` and prints the
  row count and counts by reason. The same model name on the same day uses the same file,
  even for different Targets or Predictor sets. To compare fits, copy the CSV to a new name
  before predicting again.
- **R8** Read `row` as the original row number starting at one. Cleaning can leave gaps.
  Read `unit_key` only if the run used one. Read `prediction` for a number Target or
  `chance_<class>` for each class, such as `chance_yes` and `chance_no` for yes or no.
  Read `uncertain_because` as an input flag or an explanation of a blank prediction.
  If it is empty, no flag applies. An out-of-range value can still get a prediction.
  A reason can name the fill used for a missing value. One row can count under several
  reasons. Use the Report's scores to discuss measured model performance.

## Read the Model card

- **R9** Start with `target`, `model` and `predictor_set`. Read `predictors` in order by
  `name`, `lineage`, `transform`, `pooled` levels combined with others and `fill` for
  missing values, with its indicator if used. Read `settings` beside their defaults,
  then `seed` and `sample`. `sha256` is the saved file's hash.
  `chosen_by_only` records selection through `suite.only` by model names or `"best"`.
  Use the Leaderboard to see how the fit ranked.
- **R10** If the card has a `formula`, use `link` to explain the scale of the equation.
  For example, identity keeps that scale and logit writes the equation in log-odds.
  If `first_levels` maps a Predictor to a level, such as `"depot": "North"`, use that level
  as the comparison for that Predictor's coefficients.
  Read `coefficients` and their intervals on the card's equation scale. A coefficient
  interval describes a coefficient. For log-OLS, exponentiate the fitted log prediction,
  then multiply by the `smearing` correction factor.
- **R11** If the card has `rules`, read the shallow tree's splits as rules the fit follows.
  If it has `importances`, explain each as the increase in loss after shuffling one
  Predictor on the stated Validation sample. The loss is the mean absolute error for a
  number Target or log loss for a class Target. `versions` names the libraries used. Cite the
  `model-card:` Artifact id as given. Use supplied values and describe what the fit did
  without claiming a causal effect.

## Worked examples

### W1. Predict a number Target from a file

The finished notebook already has `run`. The Leaderboard lists `ols (full)` for
`delivery_days`. The new Raw data file is `new_shipments.csv`.

```python
fitted = run.model("delivery_days", "ols")
output = fitted.predict("new_shipments.csv")
print(output)
```

Open the returned CSV. Read `prediction` in days and check `uncertain_because` on any
flagged or blank results.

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

If the card lists North under the first level for depot, use North as the comparison level
for depot coefficients. If a prediction row flags a Predictor as above the Training range,
say which value went past the range and whether the row still has a prediction.

## Steps

1. **Choose the task.** Match the request to Patterns. When the task is known, go to step 2.
2. **Identify the fit.** Read the Target, model name and Predictor set from the request,
   Leaderboard or card. If a name needed for code is missing, ask for it. When the requested
   fit or supplied excerpt is identified, go to step 3.
3. **Write the answer.** Use the pattern's rules and the output contract below. When every
   requested part is written, go to the Self-check.

## Output contract

- For a code request, give runnable notebook cells in ```python blocks, in order. Follow the
  cells with the one result the person should look for, such as the returned path or card field.
- For a reading request, give plain sentences. Name the fit, explain the requested fields
  or flags, and cite the Model card Artifact id when the person supplies it.
- For a refusal, say what the Toolbox could not find or verify and give the recovery step.
- Finish every reply with `Used:` and the pattern and rule ids used.

## Self-check

- **C1** The code uses the names and paths the person supplied, with the correct Predictor set.
- **C2** Any prediction cell passes a path and uses the path returned by `predict`.
- **C3** Any card reading uses only supplied values and cites the given card Artifact id.
- **C4** The reply ends with `Used:` and names only ids this file gives.
