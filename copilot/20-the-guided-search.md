# Copilot file 20: The Guided search (EDA Helper 0.5.0)

**Follow the steps below in order, as written, and add nothing to them.** Write only the
`suite` keys the request names.

Objective: write an explore run's Guided search in the Run file's `suite`: whether it runs,
its budget and the choices it may not change. Load this file in a new chat; to choose
the models themselves, load `08-choosing-models.md` beside it.

## Terms

- **Run file**: `run.json` in a run's folder: what the run reads and does, in sections such
  as `objective`, `columns` and `suite`.
- **explore run**: a run of the `"explore"` Workflow, which fits models to explain each
  **Target**, a column, from its **Predictors**, the columns offered.
- **Guided search**: explore's tries of ways to prepare and fit each model, one **Stage** (one
  choice, such as how to fill blanks) at a time, its options scored by a **Stand-in model** on
  the **Validation part**, the rows models are judged on. Its **Budget** is the minutes of work
  it plans for.
- **Plain fit**: a fit with the run's own settings, no search.
- **Pin**: a Stage's choice fixed for one model, so the search leaves it.

## Patterns: when the person says X, write Y

| ID | The person says | Follow |
|---|---|---|
| P1 | "search for longer", "a quicker run", "no search", a budget | W1, W2, R1 |
| P2 | "keep this choice", "always use the pruned Predictors for logit" | W1, R2 |
| P3 | the search's path, a Stage the Report froze | R3 |

## Rules

- **R1** `suite.search` is `"default"`, the search, or `"off"`, the plain fit only.
  `suite.budget` is minutes of work, as in W1, or `null` for the default; the search plans
  its tries to fit it, and past it the run warns and finishes. More tries: a larger budget;
  a quicker run: a smaller one or `"off"`.
- **R2** `suite.pin` fixes, by model, the choices the search would make (W1); a pinned
  model skips the search, taking the plain fit's choice for each it omits.
  Stages and choices: `fills` (`"none"`, `"mean"`, `"median"`, `"mode"`,
  `"missing_level"`, `"iterative"`); `features` (`"off"`, `"on"`); `interactions` (0, 10,
  25); `predictors` (`"full"`, `"pruned"`, `"elastic_net"`, `"grid"`,
  `"mutual_information"`, `"relief"`, `"stability"`, `"blanket"`, and for `knn` alone
  `"reduced"`); `reduction` (`"none"`, `"cluster_means"`, `"pca"`, `"famd"`, `"pls"`, `"lda"`); `encoding` (`"none"`, 50, 10); `weights` (`"none"`, `"balanced"`,
  `"rare_class_sample"`, `"random_oversampling"`, `"smote"`, `"smote_nc"`).
  `"blanket"` is the Run plan's Markov blanket, which only a pin reads.
- **R3** Reading the search's path in a Report: file `08-choosing-models.md`'s R13, or
  `18-a-report-s-model-and-data-parts.md` for the rest of the Report.
- **R4** Copy `suite` whole, every key in `run.json` kept unless asked; a budget is in
  minutes, such as `"60 minutes"`.

## Worked patterns

### W1: a longer search, logit pinned

Person: "search for an hour, but always use the pruned Predictors and median fills for logit."

```json
{"suite": {"add": [], "only": null, "settings": {}, "leaderboard": 10,
           "search": "default", "pin": {"logit": {"predictors": "pruned", "fills": "median"}},
           "budget": "60 minutes", "notes": ""}}
```

### W2: no search

Person: "skip the search; just fit the plain fits."

```json
{"suite": {"add": [], "only": null, "settings": {}, "leaderboard": 10,
           "search": "off", "pin": {}, "budget": null, "notes": ""}}
```

## Steps

1. **Read** the request and its `suite`. Done when you know what changes; go to 2.
2. **Find** each part's Patterns row. Done when each has one; go to 3.
3. **Write** `suite` by the row's rules, in the worked pattern's shape. Done when written; go
   to 4.
4. **Check** each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply** as Output says. Done when sent.

## Output

1. **What changes**: one or two sentences.
2. **The Run file**: one ```json block, last, holding `suite` whole.
3. **Next**: "Run `run.go()`"; a change to `suite.pin` or `suite.settings` reruns explore from
   its models step, and one to the budget, `suite.only` or a model in `suite.add` makes the
   Run plan again, then does the same.

## Self-check

- **C1** Each budget is in minutes, or `null`.
- **C2** Each pin names a Stage and one of its choices from R2.
- **C3** The ```json block is the reply's last fenced block, `suite` in it whole.
