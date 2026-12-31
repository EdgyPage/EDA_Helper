# Copilot file 20: The Guided search (EDA Helper 0.6.0)

**Follow the steps below in order, as written, and add nothing to them.** Write only the `suite` keys the request names.

Objective: write an explore run's Guided search in the Run file's `suite` (whether it runs, its rounds, its budget and its pins), and say which Predictor list it took. Load this file in a new chat; to choose models, load file 08 beside it. What a search left out: file 26.

## Terms

- **Run file**: `run.json` in a run's folder: what the run reads and does, in sections such as `objective`, `columns` and `suite`.
- **explore run**: a run of the `"explore"` Workflow, which fits models to explain each **Target**, a column, from its **Predictors**, the columns offered.
- **Guided search**: explore's tries of ways to prepare and fit each model, one **Stage** (one choice, such as how to fill blanks) at a time, its options scored by a **Stand-in model** on the **Validation part**, the rows models are judged on. Its **Budget** is the minutes of work it plans for.
- **Rounds**: the search's steps that only take things out: models, then Predictors. A **cycle** is one pass of the whole search.
- **Target gate**: the check before a Target's search, for any sign that it can be predicted. It stops nothing.
- **Baseline**: the model that reads no Predictor.
- **Family**: a kind of model, such as linear models or forests.
- **Plain fit**: a fit with the run's own settings, no search.
- **Pin**: a Stage's choice fixed for one model, so the search leaves it.
- **Confirmation part**: rows set aside, for a final check.

## Patterns: when the person says X, write Y

| ID | The person says | Follow |
|---|---|---|
| P1 | "search for longer", "a quicker run", "no search", a budget | W1, W2, R1 |
| P2 | "keep this choice", "always use the pruned Predictors for logit" | W1, R2, R8, R9 |
| P3 | the search's path, a Stage the Report froze | R3 |
| P4 | "rank every model", "a shorter list", rounds | W3, R5 |
| P5 | "why this list", "shown better", a Family's list | R6 |

## Rules

- **R1** `suite.search` is `"default"`, the search, or `"off"`, the plain fit only. `suite.budget` is minutes of work, as in W1, or `null` for the default; the search plans its tries to fit it, and past it the run warns and finishes. More tries: a larger budget; a quicker run: a smaller one or `"off"`.
- **R2** `suite.pin` fixes, by model, the choices the search would make (W1); a pinned model skips the search, taking the plain fit's choice for each it omits and the settings `suite.settings` gives it. Stages and choices: `fills` (`"none"`, `"mean"`, `"median"`, `"mode"`, `"missing_level"`, `"iterative"`); `features`, `zero_flags` (`"off"`, `"on"`); `interactions` (0, 10, 25); `predictors` (`"full"`, `"pruned"`, `"elastic_net"`, `"grid"`, `"mutual_information"`, `"relief"`, `"stability"`, `"mean"`, `"lowest"`, `"highest"`, `"count"`, `"time_since_last"`, `"blanket"`, and for `knn` alone `"reduced"`), each defined under Predictor lists; `reduction` (`"none"`, `"cluster_means"`, `"pca"`, `"famd"`, `"pls"`, `"lda"`); `encoding` (`"none"`, 50, 10); `weights` (`"none"`, `"random_oversampling"`, `"smote"`, `"smote_nc"`; no run fits `"balanced"` or `"rare_class_sample"`); `preparation` (`"as_is"`, and for the models R9 names `"straightened"`).
- **R3** Reading the search's path in a Report: file 08's R13, or file 18 for the rest.
- **R4** Copy `suite` whole, every key in `run.json` kept unless asked; a budget is in minutes, such as `"60 minutes"`.
- **R5** `suite.rounds` sets how much the search takes out:
  - `"off"`: nothing. It searches every Target, with no check first, and ranks every model.
  - `"gate"`: the Target gate alone. It only warns of a Target with no sign of being predictable, and ranks every model.
  - `"one"`, the default, is one cycle: the gate, then drops each model not shown to beat the baseline.
  - `"shrink"`: as `"one"`, then takes out the Predictors no kept model was shown to need and searches again, up to 3 cycles, so up to 3 times the fits.
- **R6** Each Family has one list, and keeps the full one unless another is shown better on Validation: its loss (its miss) must be lower on the same rows, with the interval for the drop in loss wholly above 0. Where the two can't be compared, it takes the list with the smaller loss. kNN chooses its own. Quote the losses and the interval.
- **R7** The best of several lists looks better than it is on the rows that chose it: say that the score on the Confirmation part is the check.
- **R8** Pin a summary list, such as `"mean"`, only if the person says it matters. If not, the search tries each. If the data can't make it, the model reads `"full"`.
- **R9** `preparation`: `"as_is"` reads number columns as they are (then scaled by mean and spread in a model that scales); `"straightened"` first puts each skewed one through a power, such as a log (file 17). Only `ols`, `logit`, `quantile_median`, `elastic_net`, `linear_svm`, `linear_svr` and `knn` take it, never a tree. If asked, pin it for those; if not, omit it: the search takes it only where R6's interval shows it better, else `"as_is"`.

## Predictor lists

The search tries all but `"blanket"`, leaving out one that is empty or the same as another.

- `"full"`: every Predictor offered.
- `"pruned"`: those left after the pruning Decisions, which take out near-copies.
- `"elastic_net"`: those an elastic net, a linear model that drops weak Predictors, keeps (a number Target only).
- `"grid"`: those a one-Predictor test links to the Target.
- `"mutual_information"`: those that, each alone, tell something about the Target, whatever the shape of the link.
- `"relief"`: those whose values differ more between two similar rows with different Target values than between two with the same one. Example: file 17.
- `"stability"`: those a lasso, a linear model with a penalty, keeps on most random halves of the rows.
- Five add to `"full"` a summary of a linked dataset's rows known before a row's outcome, or an earlier cutoff, where a Training row has several: `"mean"`, the mean of each number column; `"lowest"`, the smallest value of each; `"highest"`, the largest value of each; `"count"`, how many rows there are, 0 for none; `"time_since_last"`, how long before that the last was known.
- `"blanket"`: the Markov blanket the Run plan found: the Predictors that, once known, leave the rest nothing to add. The run finds it for the Report; no model reads it unless a pin names it.
- `"reduced"`: kNN's alone: every Predictor, read through a few principal components (combined scores worked out from the columns), tried where kNN would read over 15 columns (a limit of the search, not a number of the Report: leave it out of an explanation).

## Worked patterns

### W1: a longer search, logit pinned

Person: "search for an hour, but always use the pruned Predictors and median fills for logit."

```json
{"suite": {"add": [], "only": null, "settings": {}, "leaderboard": 10,
  "search": "default", "rounds": "one", "pin": {"logit": {"predictors": "pruned", "fills": "median"}}, "budget": "60 minutes", "notes": ""}}
```

### W2: no search

Person: "skip the search; just fit the plain fits."

```json
{"suite": {"add": [], "only": null, "settings": {}, "leaderboard": 10,
  "search": "off", "rounds": "one", "pin": {}, "budget": null, "notes": ""}}
```

### W3: every model ranked

Person: "the gate warned of returned; rank every model anyway."

```json
{"suite": {"add": [], "only": null, "settings": {}, "leaderboard": 10,
  "search": "default", "rounds": "off", "pin": {}, "budget": null, "notes": ""}}
```

## Steps

1. **Read** the request and its `suite`. Done when you know what changes; go to 2.
2. **Find** each part's Patterns row. Done when each has one; go to 3.
3. **Write** `suite` by the row's rules, in the worked pattern's shape. Done when written; go to 4.
4. **Check** each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply** as Output says. Done when sent.

## Output

1. **What changes**: one or two sentences.
2. **The Run file**: one ```json block, last, holding `suite` whole.
3. **Next**: "Run `run.go()`". After a change to `suite.pin` or `suite.settings`, explore goes on from its models step. After one to `suite.search`, `suite.rounds`, `suite.budget` or `suite.only`, or a model in `suite.add`, it makes the Run plan again, then does the same.

For P3 or P5 alone, reply in plain sentences, with no block. Put the Artifact id the Report gives, such as `table:search-stages-late`, in brackets after each number, and give no number from this file.

## Self-check

- **C1** Each budget is in minutes, or `null`.
- **C2** Each pin names a Stage and one of its choices from R2.
- **C3** An explanation of a Report cites its Artifact id at least once.
- **C4** The ```json block is last, `suite` in it whole.
