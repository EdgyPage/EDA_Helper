# Copilot file 02: Writing a Run file (EDA Helper 0.1.0)

**Follow the steps below in order, as written, and add nothing to them.**

Objective: write the Run file sections a request changes, each whole, in one JSON object.
Load this file alone, in a new chat.

## Terms

- **Run file**: `run.json` in a run's folder, fifteen sections in this order: `workflow`,
  `objective`, `inputs`, `columns`, `split`, `suite`, `combinations`, `effects`, `periods`,
  `cleaning_scripts`, `quality_rules`, `graphs`, `compare_with`, `proposals`, `decisions`.
- **Study**: the folder of one business problem; its `raw/` holds each **Raw data source**.
- **Workflow**: `"prepare"` (Raw data to a **Clean dataset**, such as `"clean-orders-1"`),
  then `"explore"`, `"effects"`, `"periods"` or `"describe"`, each reading one.
- **Target**: a column a run explains. **Predictor**: a column offered to explain it.
- **Declared hypothesis**: a claim about a Target written before the run sees its results.
- **Grouping column**: a category column each of whose values is analysed apart.
- **Split**: the three parts prepare divides the rows into. **Unit**: one thing followed,
  such as an order.
- **Period**: a span of time whose Predictors differ from those beside it. **Derived set**:
  a column a run made, such as a Period column, kept for later runs.
- **Cleaning script**: a Python file in `cleaning/` that fixes a source.
- **Dashboard**: the page that edits a Run file and draws a **Causal graph**.

## Patterns: when the person says X, write Y

| ID | The person says | Section | Copy |
|---|---|---|---|
| P1 | "make X the Target", "a second Target", "my hypothesis" | `objective` | W1 |
| P2 | "by site", "a Grouping column", "tag X as a category" | `columns` | W1, R3 |
| P3 | "it reads", "dates are in", "my Cleaning script" | `inputs`, `split`, `cleaning_scripts` | W2 |
| P4 | "Periods along", "day by day" | `objective`, `inputs`, `columns`, `periods` | W3 |
| P5 | "X divided by Y", "the sum of" | `combinations` | W4 |
| P6 | "a seed", "keep each order together" | `split` | R9 |
| P7 | "also run naive_bayes", "a control chart of" | `suite` | R11 |
| P8 | "my Causal graph", "follow-up days" | `inputs`, `effects` | R12 |

## Rules

- **R1** Copy each section you change whole from the person's `run.json`: every key it holds,
  in its order, with your change in place. Leave every other section out of the reply.
- **R2** Never write `workflow` or `proposals`, which the Toolbox writes, or `decisions`
  (file `04-answering-proposals.md`).
- **R3** Each object holds just the keys shown: a Target `{"target", "predictors", "notes"}`,
  and `"units"` if named; a hypothesis `{"target", "predictors", "claim", "direction",
  "notes"}`; a kind `{"column", "kind"}` with `"category"`, `"number"` or `"date"`.
- **R4** Every input is a list, even of one: `["orders.zip"]`. Each `notes` is text, `""`
  for none.
- **R5** Each Target is one entry, listed once, with at least one Predictor, never itself.
- **R6** A hypothesis names one Target and only Predictors offered for it; its `claim` is
  one sentence in the person's words; its `"direction"` is `"greater"` or `"less"` only if
  they say up or down, else `"two-sided"`. Change `objective.confidence` only if asked.
- **R7** Name each Study item by its exact version: `"clean-orders-3"`, `"causal-graph-2"`,
  a Derived set `"periods-weekly-2"`; a Raw data source by its file name, `"orders.zip"`.
- **R8** What each Workflow reads. prepare: `inputs.raw_data_sources`, `split`, `columns`,
  `combinations`, `cleaning_scripts`. explore: `objective`, `inputs.clean_datasets`,
  `inputs.derived_sets`, `columns.grouping_columns`, `suite`. effects: `objective`,
  `inputs.causal_graphs`, `inputs.clean_datasets`, `columns`, `effects`. periods:
  `objective`, `inputs.clean_datasets`, `columns.period_columns`, `periods.grain`.
- **R9** `split`, in prepare: copy all its keys (W2). `date_column` is the date kept in
  time order; `unit_key` the column naming each Unit, whose rows stay in one part; `seed` a
  whole number, or `null`. If no method is named, leave `"auto"`; if one is, ask its name.
- **R10** `combinations` is a list of `{"name", "operation", "columns", "notes"}`:
  `"ratio"` (the first column divided by the second) and `"difference"` (the first less the
  second) take exactly two columns; `"sum"` and `"product"` two or more. Write it in
  prepare, which proposes the column; a later run lists its `name` as a Predictor.
- **R11** `suite.add` adds to explore's defaults: a model such as `"naive_bayes"`, or
  `"control_chart:<column>"`.
- **R12** `effects` holds `outcome_time_column` (when each Unit's outcome is recorded, or
  `null`), `follow_up_days` (or `null`), `keyless_lag_days` (0 or more),
  `search_time_limit_minutes` and `notes`. Drawing a graph: file `06-the-causal-graph.md`.
- **R13** `cleaning_scripts`, never inside `inputs`, lists file names in `cleaning/`, such as
  `"orders-1.py"` for `orders.csv`, at most one per Raw data source.
- **R14** `periods.grain` is `"week"` or `"day"`. Leave `quality_rules` and `graphs` `[]`,
  `compare_with` `null`.
- **R15** Ask for the `run.json`, or its sections, and column names; never rows of data.

## Always

- **A1** Write only Run file sections; never Toolbox code.
- **A2** Never compute or invent a number: each is the person's or `run.json`'s.

## Worked patterns

### W1: explore, a Target, a declared hypothesis, a Grouping column

```json
{
  "objective": {"question": "What goes with late orders?",
    "targets": [{"target": "late", "predictors": ["site", "distance_km"], "notes": ""}],
    "hypotheses": [{"target": "late", "predictors": ["distance_km"],
      "claim": "Longer trips are late more often.", "direction": "greater", "notes": ""}],
    "notes": ""},
  "columns": {"grouping_columns": ["site"], "period_columns": [], "kinds": [], "notes": ""}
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

### W3: periods

```json
{
  "objective": {"question": "When in the year do sales run differently?",
    "targets": [{"target": "units_sold", "predictors": ["region"], "notes": ""}],
    "hypotheses": [], "notes": ""},
  "inputs": {"clean_datasets": ["clean-sales-1"], "raw_data_sources": [],
    "batch_folders": [], "derived_sets": [], "causal_graphs": [], "notes": ""},
  "columns": {"grouping_columns": [], "period_columns": ["sale_date"], "kinds": [],
    "notes": ""},
  "periods": {"grain": "week", "notes": ""}
}
```

### W4: prepare, a combination

```json
{
  "combinations": [{"name": "margin_share", "operation": "ratio",
    "columns": ["margin", "revenue"], "notes": ""}]
}
```

## Steps

1. **Read.** Goal: the person's sections. Action: read the pasted `run.json`; if there is
   none, ask (R15). Done when you have it; go to step 2.
2. **Find.** Goal: the sections. Action: match each part of the request to a Patterns row.
   Done when each part has its section; go to step 3.
3. **Write.** Goal: the new sections. Action: copy each whole (R1), changed as the worked
   pattern shows. Done when each change is in; go to step 4.
4. **Check.** Goal: sections the Toolbox takes. Action: check each Self-check line; fix any
   that fails. Done when all hold; go to step 5.
5. **Reply.** Goal: the answer sent. Action: reply as Output says. Done when sent.

## Output

1. **Sections**: one ```json block holding one object, its keys the sections you changed,
   each whole. Write no other fenced block.
2. **Notes**: what changed, and how to apply it: replace each section in `run.json`, or edit
   it in the Dashboard; then carry the run on (file `01-studies-and-runs.md`).

## Self-check

- **C1** Each section holds exactly its keys, every one (R1, R3).
- **C2** Every input is a list, and every `notes` is text.
- **C3** No `workflow`, `proposals` or `decisions` in the reply.
- **C4** Each Target has a Predictor; each hypothesis names a Target and its Predictors.
- **C5** Each Study item is an exact version; each script name ends `-<n>.py`.
- **C6** No number appears that isn't the person's or `run.json`'s.
