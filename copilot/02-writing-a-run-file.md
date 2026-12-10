# Copilot file 02: Writing a Run file (EDA Helper 0.1.0)

**Follow the steps below in order, as written, and add nothing to them.**

Objective: write the Run file sections a request changes, in one JSON object.
Load this file alone, in a new chat.

## Terms

- **Run file**: `run.json` in a run's folder, seventeen sections in this order: `workflow`,
  `objective`, `inputs`, `columns`, `split`, `suite`, `combinations`, `effects`, `periods`,
  `experiment`, `forecast`, `cleaning_scripts`, `quality_rules`, `graphs`, `compare_with`,
  `proposals`, `decisions`.
- **Study**: the folder of one business problem; its `raw/` holds each **Raw data source**.
- **Workflow**: `"prepare"` (Raw data to a **Clean dataset**, such as `"clean-orders-1"`),
  then `"explore"`, `"effects"`, `"periods"` or `"describe"`, each reading one.
- **Target**: a column a run explains. **Predictor**: a column offered to explain it.
- **Declared hypothesis**: a claim about a Target written before the run.
- **Grouping column**: a category column whose values are analysed apart.
- **Split**: the three parts prepare divides the rows into. **Unit**: one thing followed,
  such as an order.
- **Period**: a span of time unlike those beside it. **Derived set**: a column a run made
  and kept, such as a Period column.

## Patterns: when the person says X, write Y

| ID | The person says | Copy |
|---|---|---|
| P1 | "make X the Target", "a second Target", "my hypothesis" | W1 |
| P2 | "by site", "a Grouping column", "tag X as a category" | W1, R3 |
| P3 | "it reads", "dates are in", "my Cleaning script" | W2 |
| P4 | "Periods along", "day by day" | W1, W3 |
| P5 | "X divided by Y", "the sum of" | W4 |
| P6 | "a seed", "keep each order together" | R9 |
| P7 | "also run naive_bayes", "a control chart of" | R11 |
| P8 | "my Causal graph", "follow-up days", "what if" | R12, W5 |
| P9 | "missing a late order costs" | W1, R16 |
| P10 | "days between", "holidays", "the last order's value" | W1, R17 |

## Rules

- **R1** Copy only changed sections from `run.json`, with every key in order.
- **R2** Never write `workflow` or `proposals` (the Toolbox's), or `decisions` (file
  `04-answering-proposals.md`).
- **R3** Use only these keys. Target: `{"target", "predictors", "notes"}`, plus `"units"`
  if named. Hypothesis: `{"target", "predictors", "claim", "direction", "notes"}`.
  Kind: `{"column", "kind"}` with `"category"`, `"number"` or `"date"`.
- **R4** Inputs are lists, even `["orders.zip"]`. Use `""` for empty `notes`.
- **R5** Each Target is listed once, with at least one Predictor, never itself.
- **R6** A hypothesis names one Target and only Predictors offered for it; its `claim` is
  one sentence in the person's words; its `"direction"` is `"greater"` or `"less"` only if
  they say up or down, else `"two-sided"`. Change `objective.confidence` only if asked.
- **R7** Use exact versions, such as `"clean-orders-3"`, and Raw data file names.
- **R8** prepare: `inputs.raw_data_sources`, `split`, `columns`, arithmetic `combinations`,
  `cleaning_scripts`. explore: `objective`, `inputs.clean_datasets`, `inputs.derived_sets`,
  `columns.grouping_columns`, `columns.features`, `suite`, Training `combinations`.
  effects: `objective`, `inputs.causal_graphs`, `inputs.clean_datasets`, `columns`,
  `effects`. periods: `objective`, `inputs.clean_datasets`, `columns.period_columns`,
  `periods.grain`.
- **R9** `split`, in prepare: copy all its keys (W2). `date_column` is the date kept in
  time order; `unit_key` the column naming each Unit, whose rows stay in one part; `seed` a
  whole number, or `null`. If no method is named, leave `"auto"`; if one is, ask its name.
- **R10** `combinations` lists `{"name", "operation", "columns", "notes"}`. In prepare,
  `"ratio"` (first over second) and `"difference"` (first minus second) take two columns;
  `"sum"` and `"product"` two or more. In explore, `"slope by level"` and
  `"deviation from group"` take a number then a category. `"combined"` joins categories
  in order.
- **R11** `suite.add` adds to explore's defaults: a model such as `"naive_bayes"`, or
  `"control_chart:<column>"`. Models and their settings: file `08-choosing-models.md`.
- **R12** `effects` holds `outcome_time_column` (when each Unit's outcome is recorded, or
  `null`), `follow_up_days` (or `null`), `keyless_lag_days` (0 or more),
  `search_time_limit_minutes`, `what_if` and `notes`. `effects.what_if` lists each graph
  `node` with the `value` to set for every Unit (W5). Graphs: file `06-the-causal-graph.md`.
- **R13** `cleaning_scripts` (not in `inputs`) lists names in `cleaning/`, such as
  `"orders-1.py"` for `orders.csv`, one per Raw data source at most.
- **R14** `periods.grain` is `"week"` or `"day"`. Leave `quality_rules` and `graphs` `[]`,
  `compare_with` `null`.
- **R15** Ask for the `run.json`, or its sections, and column names; never rows of data.
- **R16** `objective.costs`, explore, for a class Target: by Target, actual class, then
  decided class, a number or column name, with `"units"` (W1). A gain is a negative cost.
- **R17** `columns.features`, explore, only those asked for (W1): `"date_pairs"`, the
  days between two dates; `"holidays"`, a CSV of dates in `holidays/`; `"lags"`, earlier
  values per Unit.

## Always

- **A1** Write only Run file sections; never Toolbox code.
- **A2** Never compute or invent a number: each is the person's or `run.json`'s.

## Worked patterns

### W1: explore, its objective and columns

```json
{
  "objective": {"question": "What goes with late orders?",
    "targets": [{"target": "late", "predictors": ["site", "distance_km"], "notes": ""}],
    "hypotheses": [{"target": "late", "predictors": ["distance_km"],
      "claim": "Longer trips are late more often.", "direction": "greater", "notes": ""}],
    "costs": {"late": {"yes": {"no": 400}, "no": {"yes": 25}}, "units": "dollars"},
    "notes": ""},
  "columns": {"grouping_columns": ["site"], "period_columns": [], "kinds": [],
    "features": {"date_pairs": [["ordered", "shipped"]], "holidays": "holidays.csv",
    "lags": ["order_value"]}, "notes": ""}
}
```

### W2: prepare, what it reads, its date column and its Cleaning script

```json
{
  "inputs": {"clean_datasets": [], "raw_data_sources": ["orders.zip"], "batch_folders": [],
    "derived_sets": [], "causal_graphs": [], "notes": ""},
  "split": {"method": "auto", "shares": [0.6, 0.2, 0.2], "date_column": "order_date",
    "cycle": "year", "min_cycles_forward": 3, "block": "week", "buffer_days": null,
    "held_out_run": 1, "unit_key": null, "hold_out_units": false, "strata": null,
    "cluster_strata": null, "min_stratum_blocks": 5, "floors": {"rows": 100, "units": 5},
    "seed": null, "rebalance": {"max_draws": 20, "floors_met": true, "max_abs_smd": 0.1,
    "max_share_gap": 0.01}, "partition_column": null, "partition_map": null, "notes": ""},
  "cleaning_scripts": ["orders-1.py"]
}
```

### W3: periods (W1's `objective`, without `costs`)

```json
{
  "inputs": {"clean_datasets": ["clean-sales-1"], "raw_data_sources": [],
    "batch_folders": [], "derived_sets": [], "causal_graphs": [], "notes": ""},
  "columns": {"grouping_columns": [], "period_columns": ["sale_date"], "kinds": [],
    "notes": ""},
  "periods": {"grain": "week", "notes": ""}
}
```

### W4: prepare, a combination

```json
{"combinations": [{"name": "margin_share", "operation": "ratio",
  "columns": ["margin", "revenue"], "notes": ""}]}
```

### W5: effects, a what-if

```json
{"effects": {"outcome_time_column": null, "follow_up_days": null, "keyless_lag_days": 0,
  "search_time_limit_minutes": 10, "what_if": [{"node": "staffing", "value": 12}],
  "notes": ""}}
```

## Steps

1. **Read** the pasted `run.json`, to have the sections. Done when you have it,
   asking by R15 if not; go to 2.
2. **Find** each part's Patterns row, for its section. Done when each has one; go to 3.
3. **Write** each section whole (R1), as its pattern shows. Done when all are in; go to 4.
4. **Check** each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply** as Output says, to send them. Done when sent.

## Output

1. **Sections**: one ```json block: one object of the changed sections, whole;
   no other fenced block.
2. **Notes**: what changed; replace each section in `run.json`, or edit it in the
   Dashboard, then carry the run on (file `01-studies-and-runs.md`).

## Self-check

- **C1** Each section holds exactly its keys, every one (R1, R3).
- **C2** Every input is a list; every `notes` is text.
- **C3** No `workflow`, `proposals` or `decisions` in the reply.
- **C4** Each Target has a Predictor; each hypothesis names a Target and its Predictors.
- **C5** Each Study item is an exact version; each script name ends `-<n>.py`.
- **C6** Each number is the person's or `run.json`'s.
