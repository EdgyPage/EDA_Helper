# Copilot file 02: Writing a Run file (EDA Helper 0.1.0)

**Follow the steps below in order, as written, and add nothing to them.**

Objective: write the Run file sections a request changes, in one JSON object.
Load it alone in a new chat.

## Terms

- **Run file**: `run.json` in a run's folder, seventeen sections in this order: `workflow`,
  `objective`, `inputs`, `columns`, `split`, `suite`, `combinations`, `effects`, `periods`,
  `experiment`, `forecast`, `cleaning_scripts`, `quality_rules`, `graphs`, `compare_with`,
  `proposals`, `decisions`.
- **Study**: one business problem's folder; `raw/` holds each **Raw data source**.
- **Workflow**: `"prepare"` (Raw data to a **Clean dataset**, such as `"clean-orders-1"`),
  then `"explore"`, `"effects"`, `"periods"` or `"describe"`, each reading one.
- **Target**: a column a run explains. **Predictor**: a column offered to explain it.
- **Time-to-event Target**: how long each Unit waits for an event (censored if waiting).
- **Declared hypothesis**: a claim about a Target written before the run.
- **Grouping column**: a category whose values are analysed apart.
- **Split**: the three parts prepare divides the rows into. **Unit**: one thing followed.
- **Period**: a span of time unlike those beside it. **Derived set**: a column a run made.

## Patterns: when the person says X, write Y

| ID | The person says | Copy |
|---|---|---|
| P1 | "make X the Target", "my hypothesis" | W1 |
| P2 | "by site", "tag X as a category" | W1, R3 |
| P3 | "it reads", "my Cleaning script" | W2 |
| P4 | "Periods along", "day by day" | R14 |
| P5 | "X divided by Y", "the sum of" | R10 |
| P6 | "a seed", "keep each order together" | R9 |
| P7 | "also run naive_bayes", "a control chart of" | R11 |
| P8 | "my Causal graph", "what if" | R12, W3 |
| P9 | "missing a late order costs" | W1, R16 |
| P10 | "days between", "holidays", "comments", "store locations" | W1, R17, R19 |
| P11 | "time until", "days to churn" | W1, R18 |
| P12 | "lower is better", "a change that matters", "spread by week" | W1, R3 |
| P13 | "capability", "spec limits" | W1, R11 |

## Rules

- **R1** Copy only changed sections from `run.json`, with every key in order.
- **R2** Never write `workflow`, `proposals` or `decisions` (file `04-answering-proposals.md`).
- **R3** Use only these keys. Target: `{"target", "predictors", "notes"}`, plus, if named,
  `units`, `better` (`"higher"` or `"lower"`), `smallest_difference` (in its units) and
  `spread_by` (a column to read its spread across). Hypothesis: `{"target",
  "predictors", "claim", "direction", "notes"}`. Kind: `{"column", "kind"}` with
  `"category"`, `"number"` or `"date"`.
- **R4** Inputs are lists, even `["orders.zip"]`. Use `""` for empty `notes`.
- **R5** Each Target is listed once, with at least one Predictor, never itself.
- **R6** A hypothesis names one Target and only Predictors offered for it; its `claim` is
  one sentence in the person's words; its `"direction"` is `"greater"` or `"less"` only if
  they say up or down, else `"two-sided"`. Change `objective.confidence` only if asked.
- **R7** Use exact versions, such as `"clean-orders-3"`, and Raw data file names.
- **R8** prepare: `inputs.raw_data_sources`, `split`, `columns`, `combinations`,
  `cleaning_scripts`. explore: `objective`, `inputs.clean_datasets`, `inputs.derived_sets`,
  `columns`, `suite`, `combinations`. effects: `objective`, `inputs.causal_graphs`,
  `inputs.clean_datasets`, `columns`, `effects`. periods: `objective`,
  `inputs.clean_datasets`, `columns.period_columns`, `periods`.
- **R9** `split`, in prepare: copy it whole, changing only what is asked: `date_column`,
  the date kept in order; `unit_key`, each Unit's column, its rows kept in one part;
  `seed`, a whole number or `null`; `method`, `"auto"` unless one is named: ask it.
- **R10** `combinations` lists `{"name", "operation", "columns", "notes"}`. prepare:
  `"ratio"` and `"difference"` (first over, or minus, second) take two columns, `"sum"`
  and `"product"` two or more. explore: `"slope by level"` and `"deviation from group"` take a
  number then a category; `"combined"`, categories.
- **R11** `suite.add` adds to explore's defaults: a model such as `"naive_bayes"`,
  `"control_chart:<column>"`, or `"capability:<column>:<LSL>:<USL>:<target>"` (lower and
  upper spec limits, then an optional target; empty for a one-sided limit:
  `"capability:fill_time::9"`). Models: file `08-choosing-models.md`.
- **R12** `effects`: `outcome_time_column` and `follow_up_days`, each or `null`;
  `keyless_lag_days` (0 or more); `search_time_limit_minutes`; `effects.what_if`, each
  graph `node` with the `value` set for every Unit (W3); `notes`. Graphs: file
  `06-the-causal-graph.md`.
- **R13** `cleaning_scripts` lists names in `cleaning/`, as `"orders-1.py"` for
  `orders.csv`, one per Raw data source at most.
- **R14** periods: `columns.period_columns` names the date; `periods` is
  `{"grain": "week", "notes": ""}` (or `"day"`). Leave `quality_rules` and `graphs` `[]`,
  `compare_with` `null`.
- **R15** Ask for `run.json` and column names; never rows of data.
- **R16** `objective.costs`, for a class Target: by Target, actual class, then decided
  class, a number or column name, with `"units"`. A gain is a negative cost.
- **R17** `columns.features`, explore, only those asked for: `"date_pairs"`, days between
  two dates; `"holidays"`, a CSV of dates in `holidays/`; `"lags"`, earlier values per
  Unit; `"terms"`, how many per text column; `"word_pairs"` and `"tfidf"`, text columns;
  `"radius_km"`, `sites.csv`'s sites within it; `"location_clusters"`, clusters per `name`.
- **R18** A time-to-event Target's `"target"`: `{"start", "end"}`, two date columns, an
  empty end censored at `"censor_date"` (`"2026-06-30"`), else the latest date; or
  `{"duration", "event"}`, days and 1/0.
- **R19** `columns.locations`, explore, lists each location's `"name"`, `"lat"` and `"lon"`
  columns.

## Always

- **A1** Write only Run file sections; never Toolbox code.
- **A2** Never compute or invent a number: each is the person's or `run.json`'s.

## Worked patterns

### W1: explore, its objective, columns and suite

```json
{
  "objective": {"question": "What goes with late orders?",
    "targets": [{"target": "late", "predictors": ["site", "distance_km"], "better": "lower",
      "smallest_difference": 0.05, "spread_by": "week", "notes": ""},
      {"target": {"start": "ordered", "end": "delivered", "censor_date": "2026-06-30"},
      "predictors": ["site"], "notes": ""},
      {"target": {"duration": "days_open", "event": "churned"}, "predictors": ["plan"],
      "notes": ""}],
    "hypotheses": [{"target": "late", "predictors": ["distance_km"],
      "claim": "Longer trips are late more often.", "direction": "greater", "notes": ""}],
    "costs": {"late": {"yes": {"no": 400}, "no": {"yes": 25}}, "units": "dollars"},
    "notes": ""},
  "columns": {"grouping_columns": ["site"], "period_columns": [], "kinds": [],
    "features": {"date_pairs": [["ordered", "shipped"]], "holidays": "holidays.csv",
    "terms": 80, "word_pairs": ["comment"], "tfidf": ["comment"],
    "radius_km": 5, "location_clusters": {"store": 8}},
    "locations": [{"name": "store", "lat": "store_lat", "lon": "store_lon"}], "notes": ""},
  "suite": {"add": ["capability:fill_time:2:9:5"], "only": null, "settings": {},
    "leaderboard": 10, "notes": ""}
}
```

### W2: prepare, what it reads and its Cleaning script

```json
{
  "inputs": {"clean_datasets": [], "raw_data_sources": ["orders.zip"], "batch_folders": [],
    "derived_sets": [], "causal_graphs": [], "notes": ""},
  "cleaning_scripts": ["orders-1.py"]
}
```

### W3: effects, a what-if

```json
{"effects": {"outcome_time_column": null, "follow_up_days": null, "keyless_lag_days": 0,
  "search_time_limit_minutes": 10, "what_if": [{"node": "staffing", "value": 12}],
  "notes": ""}}
```

## Steps

1. **Read** the pasted `run.json`, or ask (R15). Done when you have it; go to 2.
2. **Find** each part's Patterns row. Done when each has one; go to 3.
3. **Write** each section whole (R1), as its row shows. Done when all are in; go to 4.
4. **Check** each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply** as Output says. Done when sent.

## Output

1. **Sections**: one ```json block of the changed sections, whole; no other block.
2. **Notes**: what changed; replace each section in `run.json` or the Dashboard
   (file `01-studies-and-runs.md`).

## Self-check

- **C1** Each section holds exactly its keys (R1, R3).
- **C2** No `workflow`, `proposals` or `decisions`; every input is a list.
- **C3** Each Target has a Predictor; each hypothesis names a Target and its Predictors.
- **C4** Each Study item is an exact version.
- **C5** Each number is the person's or `run.json`'s.
