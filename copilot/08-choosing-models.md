# Copilot file 08: Choosing models (EDA Helper 0.5.0)

**Follow the steps below in order, as written, and add nothing to them.**

Objective: write the Run file's (`run.json`) `suite` and `columns.fills` for an explore
run, and read the leaderboard and the search's path. Load this file alone, in a new chat.

## Terms

- **explore run**: a run of the `"explore"` Workflow, which fits models to explain each
  **Target**, a column, from its **Predictors**, the columns offered. A **time-to-event**
  Target: how long each **Unit**, one thing followed, waits for an event (censored if still waiting).
- **Model library**: every model the Toolbox can fit, on a Statistics guide page. A model's
  **family** is its kind, such as linear models or forests.
- **Tier**: when a model runs. **always run**: for each Target whose type it takes.
  **proposed**: once a **Decision** accepts the **Proposal** that offers it. **run when
  named**: only where `suite` names it. **out**: never.
- **Search**: explore's tries of each model's choices (file 20's stages), scored on the
  **Validation part**.
- **Leaderboard**: every model explore compared for a Target, best first.
- **Fill**: how a model fills a Predictor's missing values, worked out on the
  **Training part**, the rows models are fitted on.
- **Warning**: the run goes on as written. **Refusal**: the run stops.

## The Model library page

Each row of the page gives a model's name, what it does, the Target types it takes, its
tier, its family, its stated cost (how its fitting time grows with the data) and its
settings, each with its default and range.

- Always run: `baseline`, `ols`, `logit`, `multinomial_logit`, `ordered_logit`, `poisson`,
  `gradient_boosting` (`iterations`, `leaves`, `learning_rate`, `min_leaf_rows`),
  `shallow_tree` (`depth`), `quantile_median`, `quantile_p90`, `cox` (a time-to-event
  Target). For a time-to-event Target, the defaults fit only the Kaplan-Meier baseline and
  `cox`, on each list of Predictors.
- Proposed: `gamma_regression`, `log_ols`, `negative_binomial_regression`,
  `robust_regression`, `elastic_net` (`l1_ratio`, `rows`), `random_forest` (`trees`,
  `leaves`, `rows_per_tree`).
- Run when named: `naive_bayes`, `lda`, `qda`, `knn` (`neighbours`, `rows`), `linear_svm`
  (`C`), `linear_svr` (`C`, `epsilon`), `approximate_kernel_svm` (`components`, `rows`,
  `gamma`).
- Out: `kernel_svm`, `uncapped_random_forest`, `hierarchical_clustering`, `deep_learning`.

## Patterns: when the person says X, write Y

| ID | The person says | Follow |
|---|---|---|
| P1 | "fit only", "fewer models", "only cox" | W1, R1, R2 |
| P2 | "also fit", a run-when-named model or technique | W2, R3, R9 |
| P3 | a number of trees, iterations, neighbours | W1, R4, R5 |
| P4 | "the best of each family", "refit the winners", "show N models" | W3, R6 |
| P5 | "search for longer", "no search", "keep this choice" | R7, R8 |
| P6 | "fill", "blanks", "missing values" | W2, R10 |
| P7 | interactions, weights, interval coverage | R11 |
| P8 | a warning or refusal | R12 |
| P9 | the leaderboard, the search's path, Harrell's C, "is the Cox model any good" | R13 |

## Rules for models and settings

- **R1** `suite.only` is `null` (the defaults: each always-run model, each proposed model a
  Decision accepts, and each in `suite.add`), `"best"`, or a list of names, which fits only
  those (W1). The baseline is always fitted.
- **R2** Name no model that is out.
- **R3** To add a model: if `suite.only` is `null`, write it in `suite.add`; if a
  list, add it there.
- **R4** `suite.settings` holds, by model, only the settings the page lists for it:
  `{"random_forest": {"trees": 300}}`, and beside the models `sample_rows`, the most
  Training rows a sampled model reads (200,000).
- **R5** Give settings only to a model this run fits, by R1 and R3.
- **R6** `"best"` fits, for each Target, the baseline and the best of each family in the
  latest finished explore run's top slots. `suite.leaderboard` is how many models a
  leaderboard lists: 10, 5 to 50 read well.

## Rules for the search

- **R7** `suite.search`, `suite.budget` and `suite.pin`, the Guided search's keys: file
  `20-the-guided-search.md`, loaded beside this one.
- **R8** A pinned model or a pin stage's choices, such as `fills` or `predictors`: file 20.
- **R9** These run only when `suite.add` names them: `"smote"`, `"smote_nc"` and
  `"random_oversampling"` (a rare class's rows), `"mahalanobis"` (flags unusual
  rows), `"without_unusual_rows"`, `"without_years:2019,2020"`, `"learning_curve:logit"`.

## Rules for fills and other settings

- **R10** `columns.fills` names, by column, `"mean"`, `"median"` or `"mode"` for a number,
  or `"missing_level"` for a category.
- **R11** `suite.interactions` keeps 10 interactions (0: none; over 25 warns), fit by
  the best `suite.interaction_models` models, 3 (1 to 10). `suite.fit_weights`: `null`, or
  `"stratum"` to give each stratum its original share of the fit. `suite.coverage`: the
  share of outcomes an interval aims at, 0.9 (0.8 to 0.99).

## Rules for warnings, refusals and reading

- **R12** A warning or refusal about `suite` or `columns.fills`: file
  `16-a-model-warning.md` fixes it; load it in a new chat in place of this one.
- **R13** `table:leaderboard-<Target>` is the Leaderboard. The Report's
  "The search's path" shows `table:search-stages-<Target>` (each stage's options scored
  for two stand-in models, the one kept marked "(frozen)"), the halving's rounds, and
  `table:search-path-<Target>`, the best Validation score so far by fits spent. The best
  of many candidates flatters its Validation score; the Confirmation part's is the fair one.
  A time-to-event Target's models rank by Harrell's C, the share of Unit pairs whose event
  order a model gets right: 0.5 is chance, the Kaplan-Meier baseline's by
  design; an interval reaching 0.5 doesn't show the Predictors order Units. Any other
  model score: file `18-a-report-s-model-and-data-parts.md`.

## Always

- **A1** Copy each section you change whole, every key in `run.json` kept unless asked:
  `suite` holds `add`, `only`, `settings`, `leaderboard`, `search`, `pin`, `budget` and
  `notes`; `columns` holds `grouping_columns`, `period_columns`, `kinds`, `fills` and
  `notes`, with any others `run.json` shows.
- **A2** Never write `workflow`, `proposals` or `decisions`: the Toolbox and the person do.
- **A3** Say where explore reruns from. `suite.only`, `add`, `search`, `rounds`, `budget`,
  `interaction_models`: the Run plan, then its models step on (in `add`, a chart:
  distributions; `"mahalanobis"`: unusual rows and drift; a test: predictors against
  targets). Other `suite` keys, `columns.fills`: its models step.

## Worked patterns

### W1: fit only two models, one with settings

Person: "fit only OLS and the shallow tree, four levels deep."

```json
{"suite": {"add": [], "only": ["ols", "shallow_tree"],
           "settings": {"shallow_tree": {"depth": 4}}, "leaderboard": 10, "notes": ""}}
```

### W2: naive Bayes, SMOTE, and two fills

Person: "keep the defaults and add naive Bayes and SMOTE; fill weight with the mean and keep
a missing site as its own level."

```json
{"columns": {"grouping_columns": [], "period_columns": [], "kinds": [],
             "fills": {"weight_kg": "mean", "site": "missing_level"}, "notes": ""},
 "suite": {"add": ["naive_bayes", "smote"], "only": null, "settings": {},
           "leaderboard": 10, "notes": ""}}
```

### W3: the best of each family, a longer leaderboard

Person: "refit the winners of my last explore run; list 15 models."

```json
{"suite": {"add": [], "only": "best", "settings": {}, "leaderboard": 15, "notes": ""}}
```

Keep `objective.targets` as that run had them (R6).

## Steps

1. **Read** the request and any warning or refusal. Done when you know them; go to 2.
2. **Find** each part's Patterns row. Done when each has one; go to 3.
3. **Answer** each part by its row. Done when all are; go to 4.
4. **Check** each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply** as Output says. Done when sent.

## Output

1. **What changes**: one or two sentences, saying what a warning meant.
2. **The Run file**: one ```json block, last, holding only the sections that change.
3. **Next**: "Run `run.go()`", with A3's rerun.

For P9 alone, reply in plain sentences, citing each `table:` id you read, with no block.

## Self-check

- **C1** Each model named is on the Model library page, not out.
- **C2** Each setting but `sample_rows` is one the page lists for its fitted model.
- **C3** No model is in both `suite.add` and a `suite.only` list.
- **C4** Each fill suits its column's kind; each budget is in minutes.
- **C5** Each number is the person's, `run.json`'s or the Report's; a ```json block comes
  last.
