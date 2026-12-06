# Copilot file 08: Choosing models (EDA Helper 0.1.0)

**Follow the steps below in order, as written, and add nothing to them.**

Objective: write the Run file's `suite` and `columns.fills` for an explore run (its models,
their settings, the leaderboard, the fills) and fix their warnings. Load this file alone, in a
new chat.

## Terms

- **Run file**: `run.json` in a run's folder: what the run reads and does, in sections such
  as `objective`, `columns` and `suite`.
- **explore run**: a run of the `"explore"` Workflow (the steps a run takes), which fits
  models to explain each **Target**, a column, from its **Predictors**, the columns offered.
- **Model library**: every model the Toolbox can fit; the Statistics guide's Model library
  page lists it. A model's **family** is its kind, such as linear models or forests.
- **Tier**: when a model runs. **always run**: for each Target whose type it takes.
  **proposed**: once a **Decision** (the person's answer) accepts the **Proposal** (a change
  the Toolbox suggests) that offers it. **run when named**: only where `suite` names it.
  **out**: never.
- **Leaderboard**: every model explore compared for a Target, best first on the
  Validation part.
- **Training part**: the rows models are fitted on. **Fill**: how a Predictor's missing
  values get a value for a model.
- **Warning**: the run goes on as written. **Refusal**: the run stops.

## The Model library page

- Each row: the model's name as `suite` writes it, with its title; what it is for; the
  Target types it takes; its tier; its family; its stated cost; and each setting as
  `name = default (range)`.
- Always run: `baseline`, `ols`, `logit`, `multinomial_logit`, `ordered_logit`, `poisson`,
  `gradient_boosting` (`iterations`, `leaves`, `learning_rate`, `min_leaf_rows`),
  `shallow_tree` (`depth`), `quantile_median`, `quantile_p90`.
- Proposed: `gamma_regression`, `log_ols`, `negative_binomial_regression`,
  `robust_regression`, `elastic_net` (`l1_ratio`, `rows`), `random_forest` (`trees`,
  `leaves`, `rows_per_tree`).
- Run when named: `naive_bayes`, `lda`, `qda`, `knn` (`neighbours`, `rows`), `linear_svm`
  (`C`), `linear_svr` (`C`, `epsilon`), `approximate_kernel_svm` (`components`, `rows`,
  `gamma`).
- Out: `kernel_svm`, `uncapped_random_forest`, `hierarchical_clustering`, `deep_learning`.
- In parentheses, a model's settings, each with its range on the page, such as
  `iterations = 100 (20 to 1,000)`.

## Patterns: when the person says X, write Y

| ID | The person says | Section | Follow |
|---|---|---|---|
| P1 | "fit only", "fewer models", "too slow" | `suite` | W1, R1, R2 |
| P2 | "also fit", a run-when-named model | `suite` | W3, R3 |
| P3 | a number of trees, iterations, neighbours | `suite` | W1, R4, R5 |
| P4 | "the best of each family", "refit the winners" | `suite` | W2, R6 |
| P5 | "show N models on the leaderboard" | `suite` | W2, R7 |
| P6 | "fill", "blanks", "missing values" | `columns` | W3, R8 to R10 |
| P7 | a `suite.settings` warning `suite.only leaves "<model>" out` | `suite` | R11 |
| P8 | a `suite.settings` warning `runs only where suite.add or suite.only names it` | `suite` | R12 |
| P9 | a warning `is outside <least> to <most>` | `suite` | R13 |
| P10 | a warning `suite.only and suite.add both name` | `suite` | R14 |
| P11 | a warning `would hold about <n> MB` | `suite` | R15 |
| P12 | a refusal starting `suite.only is "best"` | `suite` or `objective` | R16 |

## Rules for which models

- **R1** `suite.only` is `null` (the defaults: each always-run model, each proposed model a
  Decision accepts, and each model in `suite.add`), `"best"`, or a list of names, such as
  `["ols", "gradient_boosting"]`, which fits only those. The baseline is always fitted.
- **R2** Name only always run, proposed or run when named models, as the Model library page
  writes them, lower case.
- **R3** To fit one more model: if `suite.only` is `null`, write it in `suite.add`. If
  `suite.only` is a list, add it to that list. Name each model in one of them only.

## Rules for settings and the leaderboard

- **R4** `suite.settings` holds, by model, only the settings the page lists for it:
  `{"random_forest": {"trees": 300}}`, and beside the models `sample_rows`, the most
  Training rows a sampled model reads (200,000). Any other name is refused.
- **R5** Give settings only to a model this run fits, by R1 and R3.
- **R6** `"best"` reads the latest finished explore run's leaderboards. For each Target, it
  fits the baseline and the best of each family in the top slots, as many as that run's
  `suite.leaderboard`. Keep `objective.targets` as that run had them.
- **R7** `suite.leaderboard` is how many models the leaderboard lists: 10 by default, 5 to
  50 read well (R13).

## Rules for fills

- **R8** `columns.fills` names, by column, `"mean"`, `"median"` or `"mode"` for a number, or
  `"missing_level"` (missing as a level of its own) for a category: `{"price": "median"}`.
- **R9** Each fill is worked out on the Training part only and never changes the data the
  run reads; the model gets a missing indicator beside each filled Predictor. Unfilled, a
  category keeps missing as a level, and rows missing a number are left out.
- **R10** For a refusal starting "The Run file fills": write the fill R8 gives the column's
  kind.

## Rules for warnings and refusals

- **R11** For `suite.only leaves "<model>" out`: if the person wants it fitted, name it by R3
  and keep its settings. If not, take its settings out.
- **R12** For `runs only where suite.add or suite.only names it`: as R11.
- **R13** For `is outside <least> to <most>`: if the person asks for it inside, write a value
  inside it: the most for "as high as it goes", the least for "as low as it goes".
  Or keep it: the run uses it as written.
- **R14** For `suite.only and suite.add both name`: take the model out of `suite.add`.
- **R15** For a memory warning: lower the setting it names, inside its range, or offer fewer
  Predictors. The run fits the model as written either way.
- **R16** For `suite.only is "best"`: if no explore run has finished, or the latest holds no
  leaderboard of a Target, set a list or `null`. If that run read other Targets or
  Predictors, make `objective.targets` match that run's, or set a list or `null`.

## Always

- **A1** Copy each section you change whole, every key kept as it is unless asked: `suite`
  holds `add`, `only`, `settings`, `leaderboard`, `notes`; `columns` holds
  `grouping_columns`, `period_columns`, `kinds`, `fills`, `notes`.
- **A2** Never write `workflow`, `proposals` or `decisions`: the Toolbox and the person do.
- **A3** Tell the person that a change to `suite.only`, `suite.settings` or
  `suite.leaderboard` reruns explore from its models step.

## Worked patterns

### W1: fit only two models, one with settings

Person: "fit only OLS and the shallow tree, four levels deep."

```json
{
  "suite": {"add": [], "only": ["ols", "shallow_tree"],
            "settings": {"shallow_tree": {"depth": 4}}, "leaderboard": 10, "notes": ""}
}
```

### W2: the best of each family, a longer leaderboard

Person: "refit the winners of my last explore run; list 15 models."

```json
{
  "suite": {"add": [], "only": "best", "settings": {}, "leaderboard": 15, "notes": ""}
}
```

### W3: one more model, and two fills

Person: "keep the defaults and add naive Bayes; fill weight with the mean and keep a
missing site as its own level."

```json
{
  "columns": {"grouping_columns": [], "period_columns": [], "kinds": [],
              "fills": {"weight_kg": "mean", "site": "missing_level"}, "notes": ""},
  "suite": {"add": ["naive_bayes"], "only": null, "settings": {}, "leaderboard": 10,
            "notes": ""}
}
```

## Steps

1. **Read** the request, its Run file sections and any warning or refusal. Done when you
   know what changes; go to step 2.
2. **Find** each part's Patterns row. Done when each part has one; go to step 3.
3. **Write** each section the row names, by its rules, in the worked pattern's shape. Done
   when each part is written; go to step 4.
4. **Check** each Self-check line, fixing any that fails. Done when all hold; go to step 5.
5. **Reply** as Output says. Done when sent.

## Output

1. **What changes**: one or two sentences, saying what a warning meant.
2. **The Run file**: one ```json block, last, holding only the sections that change, each
   whole.
3. **Next**: "Run `run.go()`", with A3's rerun.

## Self-check

- **C1** Each model named is on the Model library page, not out.
- **C2** Each setting but `sample_rows` is one the page lists for its fitted model.
- **C3** No model is in both `suite.add` and a `suite.only` list.
- **C4** Each fill suits its column's kind.
- **C5** The reply holds one ```json block, its last fenced block.
