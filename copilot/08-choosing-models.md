# Copilot file 08: Choosing models (EDA Helper 0.1.0)

**Follow the steps below in order, as written, and add nothing to them.**

Objective: write the Run file's (`run.json`) `suite` and `columns.fills` for an explore
run, fix their warnings, and read the leaderboard and the search's path. Load this file alone, in a new chat.

## Terms

- **explore run**: a run of the `"explore"` Workflow, which fits models to explain each
  **Target**, a column, from its **Predictors**, the columns offered. A **time-to-event**
  Target: how long each **Unit**, one thing followed, waits for an event (censored if still waiting).
- **Model library**: every model the Toolbox can fit, on a Statistics guide page. A model's
  **family** is its kind, such as linear models or forests.
- **Tier**: when a model runs. **always run**: for each Target whose type it takes.
  **proposed**: once a **Decision** accepts the **Proposal** that offers it. **run when
  named**: only where `suite` names it. **out**: never.
- **Search**: explore's tries of each model's choices (R8's stages), scored on the
  **Validation part**.
- **Leaderboard**: every model explore compared for a Target, best first.
- **Fill**: how a model fills a Predictor's missing values, worked out on the
  **Training part**, the rows models are fitted on.
- **Warning**: the run goes on as written. **Refusal**: the run stops.

## The Model library page

- Always run: `baseline`, `ols`, `logit`, `multinomial_logit`, `ordered_logit`, `poisson`,
  `gradient_boosting` (`iterations`, `leaves`, `learning_rate`, `min_leaf_rows`),
  `shallow_tree` (`depth`), `quantile_median`, `quantile_p90`, `cox` (a time-to-event
  Target).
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
| P4 | "the best of each family", "show N models" | R6 |
| P5 | "search for longer", "no search", "keep this choice" | W3, R7, R8 |
| P6 | "fill", "blanks", "missing values" | W2, R10 |
| P7 | interactions, weights, interval coverage | R11 |
| P8 | a warning or refusal | R12 |
| P9 | the leaderboard, the search's path, Harrell's C | R13 |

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

- **R7** `suite.search` is `"default"`, the search, or `"off"`, the plain fit only.
  `suite.budget` is minutes of work, as in W3, or `null` for the default; the search plans
  its tries to fit it, and past it the run warns and finishes. More tries: a larger budget;
  a quicker run: a smaller one or `"off"`.
- **R8** `suite.pin` fixes, by model, the choices the search would make (W3); a pinned
  model skips the search, taking the plain fit's choice for each it omits.
  Stages and choices: `fills` (`"none"`, `"mean"`, `"median"`, `"mode"`,
  `"missing_level"`, `"iterative"`); `features` (`"off"`, `"on"`); `interactions` (0, 10,
  25); `predictors` (`"full"`, `"pruned"`, `"elastic_net"`, `"blanket"`); `reduction`
  (`"none"`, `"cluster_means"`, `"pca"`, `"famd"`, `"pls"`, `"lda"`); `encoding` (`"none"`,
  50, 10); `weights` (`"none"`, `"balanced"`, `"rare_class_sample"`,
  `"random_oversampling"`, `"smote"`, `"smote_nc"`).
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

- **R12** For a warning or refusal holding:
  - `leaves "<model>" out` or `names it`: name it by R3 if wanted, else drop its settings.
  - `is outside <least> to <most>`: write the most or least, as asked, or keep it.
  - `both name`: take the model out of `suite.add`.
  - memory: a lower setting, in range.
  - `past its budget`: a larger `suite.budget`, or keep it.
  - `The Run file fills`: the fill R10 gives its kind.
  - `"best"` and `no finished explore run` or `no leaderboard`: a list or `null`.
  - `"best"` and `other Targets`: `objective.targets` as that run had them, or a list.
- **R13** `table:leaderboard-<Target>` is the Leaderboard. The Report's
  "The search's path" shows `table:search-stages-<Target>` (each stage's options scored
  for two stand-in models, the one kept marked "(frozen)"), the halving's rounds, and
  `table:search-path-<Target>`, the best Validation score so far by fits spent. The best
  of many candidates flatters its Validation score; the Confirmation part's is the fair one.
  A time-to-event Target's models rank by Harrell's C, the share of Unit pairs whose event
  order a model gets right: 0.5 is chance, the Kaplan-Meier baseline's by
  design; an interval reaching 0.5 doesn't show the Predictors order Units.

## Always

- **A1** Copy each section you change whole, every key in `run.json` kept unless asked.
- **A2** Never write `workflow`, `proposals` or `decisions`.
- **A3** Say that a change to `suite` reruns explore from its models step.

## Worked patterns

### W1: fit only two models, one with settings

```json
{"suite": {"add": [], "only": ["ols", "shallow_tree"],
           "settings": {"shallow_tree": {"depth": 4}}, "leaderboard": 10, "notes": ""}}
```

### W2: naive Bayes, SMOTE, and two fills

```json
{"columns": {"grouping_columns": [], "period_columns": [], "kinds": [],
             "fills": {"weight_kg": "mean", "site": "missing_level"}, "notes": ""},
 "suite": {"add": ["naive_bayes", "smote"], "only": null, "settings": {},
           "leaderboard": 10, "notes": ""}}
```

### W3: a longer search, logit pinned

```json
{"suite": {"add": [], "only": null, "settings": {}, "leaderboard": 10,
           "search": "default", "pin": {"logit": {"predictors": "pruned", "fills": "median"}},
           "budget": "60 minutes", "notes": ""}}
```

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
