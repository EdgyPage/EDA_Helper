# Copilot file 08: Choosing models (EDA Helper 0.6.0)

**Follow the steps below in order, as written, and add nothing to them.**

Objective: write the Run file's (`run.json`) `suite` and `columns.fills` for an explore run, and read the leaderboard and the search's path. Load it in a new chat.

## Terms

- **explore run**: a run of the `"explore"` Workflow, which fits models to explain each **Target**, a column, from its **Predictors**, the columns offered. A **time-to-event** Target: how long each **Unit**, one thing followed, waits for an event (censored if still waiting).
- **Model library**: every model the Toolbox can fit, on a Statistics guide page. A model's **family** is its kind, such as linear models or forests.
- **Tier**: when a model runs. **always run**: for each Target whose type it takes. **proposed**: once a **Decision** accepts the **Proposal** that offers it. **run when named**: only where `suite` names it. **out**: never.
- **Search**: explore's tries of each model's choices (file 20's stages), scored on the **Validation part**.
- **Leaderboard**: every model explore compared for a Target, best first.
- **Fill**: how a model fills a Predictor's missing values, worked out on the **Training part**, the rows models are fitted on.

## The Model library page

Each row gives a model's name, use, Target types, tier, family, stated cost (how its fitting time grows with the data) and settings, each with its default and range.

- Always run: `baseline`, `ols`, `logit`, `multinomial_logit`, `ordered_logit`, `poisson`, `gradient_boosting` (`iterations`, `leaves`, `learning_rate`, `min_leaf_rows`), `shallow_tree` (`depth`), `quantile_median`, `quantile_p90`, `cox` (a time-to-event Target). For a time-to-event Target, the defaults fit only the Kaplan-Meier baseline and `cox`, on each list of Predictors.
- Proposed: `gamma_regression`, `log_ols`, `negative_binomial_regression`, `robust_regression`, `elastic_net` (`l1_ratio`, `rows`), `random_forest` (`trees`, `leaves`, `rows_per_tree`).
- Run when named: `naive_bayes`, `lda`, `qda`, `knn` (`neighbours`, `rows`), `linear_svm` (`C`), `linear_svr` (`C`, `epsilon`), `approximate_kernel_svm` (`components`, `rows`, `gamma`).
- Out: `kernel_svm`, `uncapped_random_forest`, `hierarchical_clustering`, `deep_learning`.

## Patterns: when the person says X, write Y

| ID | The person says | Follow |
|---|---|---|
| P1 | "fit only", "fewer models", "only cox" | W1, R1, R2 |
| P2 | "also fit", a run-when-named model or technique | W2, R3, R8, R9 |
| P3 | a number of trees, iterations, neighbours | W1, R4, R5 |
| P4 | "the best of each family", "refit the winners", "show N models" | W3, R6 |
| P5 | "search for longer", "no search", "keep this choice" | R7 |
| P6 | "fill", "blanks", "missing values" | W2, R10 |
| P7 | interactions, weights, interval coverage | R11 |
| P8 | a warning or refusal | R12 |
| P9 | the leaderboard, the search's path, Harrell's C, "is the Cox model any good" | R13 |
| P10 | the Run plan's models, or its count of fits | R1, R14 |

## Rules for models and settings

- **R1** `suite.only` is `null` (the defaults: each always-run model, each proposed model a Decision accepts, and each in `suite.add`), `"best"`, or a list of names, which fits only those (W1). The baseline is always fitted.
- **R2** Name no model that is out.
- **R3** To add a model: if `suite.only` is `null`, write it in `suite.add`; if a list, add it there.
- **R4** `suite.settings` holds, by model, only the settings the page lists for it: `{"random_forest": {"trees": 300}}`, and beside the models `sample_rows`, the most Training rows a sampled model reads (200,000).
- **R5** Give settings only to a model this run fits, by R1 and R3.
- **R6** `"best"` fits, for each Target, the baseline and the best of each family in the latest finished explore run's top slots. `suite.leaderboard` is how many models a leaderboard lists: 10, 5 to 50 read well.

## Rules for the search

- **R7** `suite.search`, `suite.rounds`, `suite.budget` and `suite.pin`: load `20-the-guided-search.md` too.
- **R8** These in `suite.add` go back further than A3's: a chart, distributions; `"mahalanobis"`, unusual rows and drift; a test, predictors against targets.
- **R9** These run only when `suite.add` names them: `"smote"`, `"smote_nc"` and `"random_oversampling"` (a rare class's rows), `"mahalanobis"` (flags unusual rows), `"without_unusual_rows"`, `"without_years:2019,2020"`, `"learning_curve:logit"`.

## Rules for other settings

- **R10** `columns.fills` names, by column, `"mean"`, `"median"` or `"mode"` for a number, or `"missing_level"` for a category.
- **R11** `suite.interactions` keeps 10 interactions (0: none; over 25 warns), fit by the best `suite.interaction_models` models, 3 (1 to 10). A pair is tried even if neither column alone relates to the Target. `suite.fit_weights`: leave it `null`: no fit reads it yet. `suite.coverage`: the share of outcomes an interval aims at, 0.9 (0.8 to 0.99).

## Rules for reading

- **R12** A warning or refusal about `suite` or `columns.fills`: load `16-a-model-warning.md` in a new chat.
- **R13** `table:leaderboard-<Target>` is the Leaderboard. The Report's "The search's path" shows `table:search-stages-<Target>` (each stage's options scored for two stand-in models, the one kept marked "(frozen)"), the halving rounds (refits on larger samples, not `suite.rounds`), and `table:search-path-<Target>`, the best Validation score so far by scores asked for. A family's searched models share one Predictor list. Weak evidence for a Target, a model with no rank: file 26; models by size: 39. The best of many candidates can flatter its Validation score; the Confirmation part's is fairer. A time-to-event Target's models rank by Harrell's C, the share of Unit pairs whose event order a model gets right: 0.5 is chance, the Kaplan-Meier baseline's by design; an interval reaching 0.5 doesn't show the Predictors order Units. Any other model score: file 18.
- **R14** Cite a pasted Run plan's id in brackets: (table:run-plan). Its count of model fits is what the plan expects: the search can make more or fewer. Give the reasons pasted with it.

## Always

- **A1** Copy each section you change whole, every key in `run.json` kept unless asked: `suite` holds `add`, `only`, `settings`, `leaderboard`, `search`, `rounds`, `pin`, `budget` and `notes`; `columns` holds `grouping_columns`, `period_columns`, `kinds`, `fills` and `notes`.
- **A2** Never write `workflow`, `proposals` or `decisions`.
- **A3** Say where explore goes on from. After a change to `suite.only`, `add`, `search`, `rounds`, `budget`, `interaction_models` or `fit_weights`, it makes the Run plan again, then goes on from its models step (R8's: from theirs). After any other `suite` key or `columns.fills`, it goes on from there.

## Worked patterns

### W1: two models, one with settings

Person: "fit only OLS and the shallow tree, four levels deep."

```json
{"suite": {"add": [], "only": ["ols", "shallow_tree"],
           "settings": {"shallow_tree": {"depth": 4}}, "leaderboard": 10, "notes": ""}}
```

### W2: naive Bayes, SMOTE, and two fills

Person: "keep the defaults and add naive Bayes and SMOTE; fill weight with the mean and keep a missing site as its own level."

```json
{"columns": {"grouping_columns": [], "period_columns": [], "kinds": [],
             "fills": {"weight_kg": "mean", "site": "missing_level"}, "notes": ""},
 "suite": {"add": ["naive_bayes", "smote"], "only": null, "settings": {},
           "leaderboard": 10, "notes": ""}}
```

### W3: the best of each family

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

1. **What changes**: one or two sentences.
2. **The Run file**: one ```json block, last, holding only the sections that change.
3. **Next**: "Run `run.go()`", with A3's rerun.

If nothing is to change, reply in plain sentences, no block, with each pasted Artifact id in brackets.

## Self-check

- **C1** Each model named is on the Model library page, not out.
- **C2** Each setting but `sample_rows` is one the page lists for its fitted model.
- **C3** No model is in both `suite.add` and a `suite.only` list.
- **C4** Each fill suits its column's kind.
- **C5** Each number is the person's, `run.json`'s or the Report's.
- **C6** Each pasted Artifact id is in the reply.
