# Copilot file 02: Writing a Run file (EDA Helper 0.6.0)

**Follow the steps below in order, as written, and add nothing to them.**

Objective: write changed Run file sections as one JSON object. Load it alone in a new chat.

## Terms

- **Run file**: `run.json` in the run folder. Includes `quality_rules`, `links`, `graphs`, `compare_with`, `experiment` and `forecast`.
- **Study**: one business problem's folder; `raw/` holds each **Raw data source**.
- **Workflow**: `"prepare"` (Raw data to a **Clean dataset**, such as `"clean-orders-1"`), then `"explore"`, `"effects"`, `"periods"` or `"describe"`, on it.
- **Target**: a column a run explains. **Predictor**: a column offered to explain it.
- **Time-to-event Target**: how long each Unit waits for an event (censored if waiting).
- **Declared hypothesis**: a claim about a Target written before the run.
- **Grouping column**: a category whose values are analysed apart.
- **Split**: the three parts prepare divides the rows into. **Unit**: one thing followed.
- **Derived set**: versioned columns aligned row for row with a Clean dataset.
- **Topic**: one Report question answered on one or more pages.

## Patterns: when the person says X, write Y

| ID | The person says | Section | Copy |
|---|---|---|---|
| P1 | "make X the Target", "my hypothesis" | `objective` | W1 |
| P2 | "by site", "tag X as a category" | `columns` | W1, R3 |
| P3 | "it reads", "dates are in", "my Cleaning script" | `inputs`, `split`, `cleaning_scripts` | W2, R9 |
| P4 | "Periods along", "day by day" | `objective`, `inputs`, `columns`, `periods` | R14 |
| P5 | "X divided by Y", "the sum of" | `combinations` | R9 |
| P6 | "a seed", "keep each order together" | `split` | R9 |
| P7 | "also run naive_bayes", "a control chart of" | `suite` | R11 |
| P8 | "my Causal graph", "what if" | `inputs`, `effects` | R12, W3 |
| P9 | "missing a late order costs" | `objective` | W1, R16 |
| P10 | "days between", "holidays", "comments", "store locations" | `columns` | W1, R17, R19 |
| P11 | "time until", "days to churn" | `objective` | W1, R18 |
| P12 | "lower is better", "a change that matters", "spread by week" | `objective` | W1, R3, R10 |
| P13 | "capability", "spec limits" | `suite` | W1, R11 |
| P14 | "EDA only", "whole population", "Topics", "page size" | `analysis`, `report` | R20, R21 |
| P15 | "in another dataset", "link by" | `links` | file `31-linking-datasets.md` |
| P16 | "known before the outcome" | `columns` | file `32-when-a-value-was-known.md` |

## Rules

- **R1** Copy only changed sections from `run.json`, with every key in order.
- **R2** Never write `workflow`, `proposals` or `decisions` (file `04-answering-proposals.md`).
- **R3** Target: `{"target", "predictors", "notes"}`, plus, if named, `units`, `better` (`"higher"` or `"lower"`), `smallest_difference` and `spread_by` (a column). Hypothesis: `{"target", "predictors", "claim", "direction", "notes"}`. Kind: `{"column", "kind"}` with `"category"`, `"number"` or `"date"`.
- **R4** Inputs are lists, even `["orders.zip"]`. Use `""` for empty `notes`.
- **R5** List each Target once with a Predictor other than itself.
- **R6** A hypothesis names one Target and only Predictors offered for it; its `claim` is one sentence in the person's words; its `"direction"` is `"greater"` or `"less"` only if they say up or down, else `"two-sided"`. Change `objective.confidence` only if asked.
- **R7** Use exact versions, such as `"clean-orders-3"`, and Raw data file names.
- **R8** prepare reads `inputs.raw_data_sources`. explore reads `inputs.clean_datasets` and `inputs.derived_sets`. effects reads Clean datasets and `inputs.causal_graphs`.
- **R9** `split`, `combinations`: file `14-a-split-and-combinations.md`.
- **R10** `smallest_difference` uses Target units. For yes/no use the share of yes: `0.05` is 5 percentage points. `spread_by`, a column, groups rows into periods, such as a batch or a shift. For yes/no read spread only across groups.
- **R11** `suite.add` adds to explore's defaults: a model such as `"naive_bayes"`, `"control_chart:<column>"`, or `"capability:<column>:<LSL>:<USL>:<target>"` (lower and upper spec limits, then an optional target; empty for a one-sided limit: `"capability:fill_time::9"`). Models: file `08-choosing-models.md`.
- **R12** `effects`: `outcome_time_column` (when each Unit's outcome is recorded) and `follow_up_days`, each or `null`; `keyless_lag_days` (0 or more); `search_time_limit_minutes`; `effects.what_if`, each graph `node` with the `value` set for every Unit (W3); `notes`. Graphs: file `06-the-causal-graph.md`.
- **R13** `cleaning_scripts` (not in `inputs`) lists names in `cleaning/`, as `"orders-1.py"` for `orders.csv`, one per Raw data source at most.
- **R14** periods: file `22-a-periods-run-file.md`.
- **R15** Ask for `run.json` and column names; never rows of data.
- **R16** `objective.costs`, for a class Target: by Target, actual class, then decided class, a number or column name, with `"units"`. A gain is a negative cost.
- **R17** `columns.features`, explore, only those asked for: `"date_pairs"`, days between two dates; `"holidays"`, a CSV of dates in `holidays/`; `"lags"`, earlier values per Unit; `"terms"`, how many per text column; `"word_pairs"` and `"tfidf"`, text columns; `"radius_km"`, `sites.csv`'s sites within it; `"location_clusters": {"store": 6}` by name.
- **R18** A time-to-event Target's `"target"`: `{"start", "end"}`, two date columns, an empty end censored at `"censor_date"` (`"2026-06-30"`), else the latest date; or `{"duration", "event"}`, days and 1/0.
- **R19** `columns.locations`, explore: each location's `"name"`, `"lat"` and `"lon"` columns.
- **R20** `analysis.explore`: `"full"` by default or `"eda"` (Training only, no models). `analysis.describe`: `"training"` unless asked for `"whole_population"`. `analysis.compare_preparation`: `true` to compare Raw and Clean data.
- **R21** Set `report.topics` (generate), `report.export_topics` (export) and analysis independently. Use unique keys in `eda_helper/report_topics.py` like `["eda"]`, `null` for all applicable or `[]` for none. Whole MiB, 1 <= `report.preferred_page_mib` <= `report.warning_page_mib`. 0 < `report.memory_share` <= 1. `report.reader_notes`: file 25.

## Always

- **A1** Write only Run file sections; never Toolbox code.
- **A2** Never compute or invent a number: each is the person's or `run.json`'s.

## Worked patterns

### W1: explore

```json
{"objective": {"question": "What goes with late orders?", "targets": [{"target": "late", "predictors": ["site", "distance_km"], "better": "lower", "smallest_difference": 0.05, "spread_by": "week", "notes": ""},
      {"target": {"start": "ordered", "end": "delivered", "censor_date": "2026-06-30"}, "predictors": ["site"], "notes": ""},
      {"target": {"duration": "days_open", "event": "churned"}, "predictors": ["plan"], "notes": ""}], "hypotheses": [{"target": "late", "predictors": ["distance_km"], "claim": "Longer trips are late more often.", "direction": "greater", "notes": ""}], "costs": {"late": {"yes": {"no": 400}, "no": {"yes": 25}}, "units": "dollars"}, "notes": ""}, "columns": {"grouping_columns": ["site"], "period_columns": [], "kinds": [], "features": {"terms": 80, "radius_km": 5}, "locations": [{"name": "store", "lat": "store_lat", "lon": "store_lon"}], "notes": ""}, "suite": {"add": ["capability:fill_time:2:9:5"], "only": null, "settings": {}, "leaderboard": 10, "notes": ""}}
```

### W2: prepare

```json
{"inputs": {"clean_datasets": [], "raw_data_sources": ["orders.zip"], "batch_folders": [], "derived_sets": [], "causal_graphs": [], "notes": ""}, "cleaning_scripts": ["orders-1.py"]}
```

### W3: effects

```json
{"effects": {"outcome_time_column": null, "follow_up_days": null, "keyless_lag_days": 0, "search_time_limit_minutes": 10, "what_if": [{"node": "staffing", "value": 12}], "notes": ""}}
```

## Steps

1. **Read** the pasted `run.json`, or ask (R15). Done when you have it; go to 2.
2. **Find** each part's Patterns row. Done when each has one; go to 3.
3. **Write** each section whole (R1), as its row shows. Done when all are in; go to 4.
4. **Check** each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply** as Output says. Done when sent.

## Output

1. **Sections**: one ```json block, the changed sections whole.
2. **Notes**: what changed; replace each section in `run.json` or the Dashboard (file `01-studies-and-runs.md`). After a new model or search, `run.go()` makes the Run plan again, then goes on from the models step.

## Self-check

- **C1** Each section holds exactly its keys (R1, R3).
- **C2** No `workflow`, `proposals` or `decisions`; every input is a list.
- **C3** Each Target has a Predictor; each hypothesis names a Target and its Predictors.
- **C4** Each Study item is an exact version.
- **C5** Each number is the person's or `run.json`'s.
