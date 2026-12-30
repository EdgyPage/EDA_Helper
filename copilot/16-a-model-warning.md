# Copilot file 16: A model warning (EDA Helper 0.6.0)

**Follow the steps below in order, as written, and add nothing to them.**

Objective: fix the Run file's (`run.json`) `suite` or `columns.fills` for a warning or refusal an explore run gave about its models, settings, fills or search. Load this file in a new chat; to choose models or settings afresh, load `08-choosing-models.md` beside it. A refusal that `run.json` isn't a valid Run file, even one naming a model, is fixed by `07-fixing-a-refusal.md`.

## Terms

- **explore run**: a run of the `"explore"` Workflow, which fits models to explain each **Target**, a column, from its **Predictors**, the columns offered.
- **Run file**: `run.json` in a run's folder; `suite` names its models and their settings, `columns.fills` how missing values are filled.
- **Model library**: every model the Toolbox can fit, on a Statistics guide page, with the settings each takes and their ranges. A model that is **out** never runs; one **run when named** runs only where `suite.add` or `suite.only` names it.
- **Fill**: how a model fills a Predictor's missing values.
- **Warning**: a line opening `Warning:`; the run goes on as written. **Refusal**: a line opening `Refused:`; the run stops.

## Patterns: when the person pastes X, write Y

| ID | The person pastes | Follow |
|---|---|---|
| P1 | `leaves "<model>" out`, `names it` | W3, R2 |
| P2 | `is outside <least> to <most>` | W2, R3 |
| P3 | `both name` | W1, R4 |
| P4 | memory, `past its budget` | W4, W5, R5, R6 |
| P5 | `The Run file fills` | W6, R7 |
| P6 | `"best"` with `no finished explore run`, `no leaderboard` or `other Targets` | W7, R8, R9 |
| P7 | `only weak evidence` for a Target | R11 |
| P8 | `no fit reads it yet` | W8, R12 |
| P9 | `is pinned to`, `keeps the plain fit's choice` | R13 |
| P10 | `has no preparation to choose` | R14 |

## Rules

- **R1** Read the whole warning or refusal; it names the key to change.
- **R2** `leaves "<model>" out` or `names it`: if the person wants the model, name it (in `suite.add` if `suite.only` is `null`, else in the `suite.only` list); if not, drop its settings.
- **R3** `is outside <least> to <most>`: write the most or the least, as asked, or keep it.
- **R4** `both name`: take the model out of `suite.add`.
- **R5** Memory: a lower setting, inside its range.
- **R6** `past its budget`: nothing is wrong, and the search ran to its end. The budget is read as a number of fits, not a clock. To have a shorter run next time, a smaller `suite.budget`, or fewer models in `suite.only`. A larger one, such as `"60 minutes"`, only moves the warning: the search then tries more and takes longer. Write it only where the person wants more tried; otherwise keep it.
- **R7** `The Run file fills`: the fill its column's kind takes: `"mean"`, `"median"` or `"mode"` for a number, `"missing_level"` for a category.
- **R8** `"best"` and `no finished explore run` or `no leaderboard`: `suite.only` as a list of models, or `null`.
- **R9** `"best"` and `other Targets`: `objective.targets` as that run had them, or a list.
- **R10** Ask for the whole message and `run.json`'s `suite`; never rows of data.
- **R11** `only weak evidence` for a Target is no fault to fix: the check before the search found no clear sign that it can be predicted, and the search ran anyway. Reading what it means: file `26-what-explore-left-out.md`. Setting `suite.rounds` to `"off"` only skips the check, for every Target.
- **R12** `no fit reads it yet` is about `suite.fit_weights`: set it to `null` (W8). It changes no result.
- **R13** `is pinned to ... can't fit, so it keeps the plain fit's choice there`: this run's search has no such choice for this model, such as class weights `"balanced"` or a list the data can't make. Take that choice out of the model's `suite.pin`, or name one the search has (file `20-the-guided-search.md`).
- **R14** `has no preparation to choose`: take `preparation` out of that model's pin, or write `"as_is"`. The message names the models that have one; a tree has none (file `37-straightened-columns.md`).
- **R15** Asked only what a message means, answer in plain sentences with no block. Give each Artifact id pasted with it, such as `table:run-plan`, beside what it says.

## Always

- **A1** Copy each section you change whole, every key in `run.json` kept unless asked.
- **A2** Never write `workflow`, `proposals` or `decisions`.
- **A3** Say where explore reruns from. After a change to `suite.only`, `suite.add`, `suite.search`, `suite.rounds`, `suite.budget`, `suite.interaction_models` or `suite.fit_weights`: the Run plan is made again, then the run goes on from its models step (in `suite.add`, a chart: from its distributions step; `"mahalanobis"`: from its unusual rows and drift step; a test: from its predictors against targets step). After one to `suite.settings`, `suite.pin` or `columns.fills`: from its models step. After one to `objective.targets`: from its first step.

## Worked patterns

### W1: a model in both lists

Warning: `suite.only and suite.add both name "naive_bayes", and it is fitted once; name it in one of them.`

```json
{"suite": {"add": [], "only": ["ols", "naive_bayes"], "settings": {}, "leaderboard": 10,
           "notes": ""}}
```

### W2: a leaderboard outside its range, the most written

Warning: `suite.leaderboard: 80 is outside 5 to 50, where a leaderboard reads well: fewer rows can hide a family of models behind the winner, and more make a long table. The run uses it as written.`

```json
{"suite": {"add": [], "only": null, "settings": {}, "leaderboard": 50, "notes": ""}}
```

### W3: settings for a model the list leaves out, the model wanted

Warning: `suite.settings.knn: suite.only leaves "knn" out of this run, so its settings change nothing; name it there to fit it, or take its settings out.` The person wants knn fitted.

```json
{"suite": {"add": [], "only": ["ols", "knn"], "settings": {"knn": {"neighbours": 15}},
           "leaderboard": 10, "notes": ""}}
```

### W4: a model's memory

Warning: `Random forest would hold about 1,400 MB at this run's sizes, past 1,024 MB: lower suite.settings.trees or suite.settings.rows_per_tree in the Run file to lower it. The run fits it as the Run file sets it.` The person asks to lower it.

```json
{"suite": {"add": [], "only": null, "settings": {"random_forest": {"trees": 150}},
           "leaderboard": 10, "notes": ""}}
```

### W5: past the budget, more tried

Warning: `The search took 41.5 minutes, past its budget of 30 minutes. It still ran every stage to the end.` The person wants the search to try more, and knows that it will take longer.

```json
{"suite": {"add": [], "only": null, "settings": {}, "leaderboard": 10,
           "search": "default", "rounds": "one", "pin": {}, "budget": "45 minutes",
           "notes": ""}}
```

### W6: a fill that doesn't suit its column

Refusal: `Refused: The Run file fills 'site' with its median, and 'site' is a category, while a mean, median or mode fills only a number.`

```json
{"columns": {"grouping_columns": [], "period_columns": [], "kinds": [],
             "fills": {"site": "missing_level"}, "notes": ""}}
```

### W7: "best" with no finished explore run

Refusal: `Refused: suite.only is "best", ... and the Study has no finished explore run yet.`

```json
{"suite": {"add": [], "only": null, "settings": {}, "leaderboard": 10, "notes": ""}}
```

### W8: weights that no fit reads

Warning: `The Run file's suite.fit_weights is "stratum", but no fit reads it yet. Set it to null to go on without this warning.` The rest of `suite` is copied from their `run.json`.

```json
{"suite": {"add": [], "only": null, "settings": {}, "leaderboard": 10, "fit_weights": null, "notes": ""}}
```

## Steps

1. **Read** the warning or refusal and `run.json`'s `suite`, or ask (R10). Done when you have them; go to 2.
2. **Find** its Patterns row. Done when it has one; go to 3.
3. **Write** the fix by its row. Done when it is written; go to 4.
4. **Check** each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply** as Output says. Done when sent.

## Output

1. **What it meant**: one or two sentences on what the warning or refusal said.
2. **The Run file**: one ```json block, last, holding only the sections that change.
3. **Next**: "Run `run.go()`", with A3's rerun.

## Self-check

- **C1** The fix changes the key the message names, and no other.
- **C2** No model is in both `suite.add` and a `suite.only` list.
- **C3** Each setting is inside the range the message gives, or kept as asked.
- **C4** Each number is the person's, `run.json`'s or the message's; the ```json block comes last.
