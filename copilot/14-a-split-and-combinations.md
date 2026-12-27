# Copilot file 14: A Split and combinations (EDA Helper 0.5.0)

**Follow the steps below in order, as written, and add nothing to them.**

Objective: write a Run file's `split`, how a prepare run divides the rows, or its `combinations`, new columns made from others, in one JSON object. Load this file in a new chat; for any other Run file section, load `02-writing-a-run-file.md` beside it.

## Terms

- **Run file**: `run.json` in a run's folder, in sections such as `split` and `combinations`; copy a section from it whole.
- **Workflow**: `"prepare"` (Raw data, as the database wrote it, to a **Clean dataset**, such as `"clean-orders-1"`), then `"explore"`, which reads one.
- **Split**: the three parts a prepare run divides the rows into: the **Training part** (models fitted), the **Validation part** (models judged) and the **Confirmation part** (opened once, to confirm).
- **Unit**: one thing followed, such as an order or a customer, named by one column.
- **Combination**: a new column a run makes from columns it has, such as one over another.
- **Target**: a column a run explains. **Predictor**: a column offered to explain it; a combination is offered as one.

## Patterns: when the person says X, write Y

| ID | The person says | Copy |
|---|---|---|
| P1 | "the Split", "dates are in", "keep each customer together" | W1, R2 to R4 |
| P2 | "a seed", "the same Split every time" | W1, R3 |
| P3 | "X divided by Y", "X minus Y", "the sum of", "the product of" | W2, R5, R6 |
| P4 | "slope by", "deviation from its group", "X and Y as one category" | W3, R5, R7 |

## Rules

- **R1** Copy only the sections that change from `run.json`, whole, every key in order.
- **R2** `split` is prepare's alone: copy it whole from `run.json`, changing only what is asked (W1).
- **R3** The keys a person asks for: `date_column`, the date the Split keeps in time order; `unit_key`, the column naming each Unit, whose rows all stay in one part; `seed`, a whole number for the same Split every time, or `null`; `method`, `"auto"` unless one is named: if one is, ask for its name as `run.json` writes it.
- **R4** Keep every other `split` key as `run.json` has it.
- **R5** `combinations` lists `{"name", "operation", "columns", "notes"}`: `name`, the new column's; `columns`, the columns it reads, in order; `notes`, `""` if empty.
- **R6** prepare: `"ratio"` (first over second) and `"difference"` (first minus second) take two number columns; `"sum"` and `"product"` take two or more (W2).
- **R7** explore: `"slope by level"` and `"deviation from group"` take a number then a category; `"combined"` joins two or more categories, in order (W3).
- **R8** Ask for `run.json` and the column names; never rows of data.
- **R9** A combination the run wrote from skewed columns can hold `"parameters"`, with each column's power under `straightened`, such as `{"price": {"transform": "box_cox", "lambda": 0}}`: copy it as it is, and never make one up. Reading it: file `37-straightened-columns.md`.

## Always

- **A1** Write only Run file sections; never Toolbox code.
- **A2** Never compute or invent a number: each is the person's or `run.json`'s.

## Worked patterns

### W1: prepare's Split, dates in order_date, each customer in one part, seed 7

```json
{
  "split": {"method": "auto", "shares": [0.6, 0.2, 0.2], "date_column": "order_date",
    "cycle": "year", "min_cycles_forward": 3, "block": "week", "buffer_days": null,
    "held_out_run": 1, "unit_key": "customer_id", "hold_out_units": false, "strata": null,
    "cluster_strata": null, "min_stratum_blocks": 5, "floors": {"rows": 100, "units": 5},
    "seed": 7, "rebalance": null, "partition_column": null, "partition_map": null,
    "notes": ""}
}
```

### W2: prepare, a ratio and a sum

```json
{
  "combinations": [
    {"name": "margin_share", "operation": "ratio", "columns": ["margin", "revenue"],
     "notes": ""},
    {"name": "total_items", "operation": "sum",
     "columns": ["items_small", "items_medium", "items_large"], "notes": ""}]
}
```

### W3: explore, a slope by level and a combined category

```json
{
  "combinations": [
    {"name": "weight_slope_by_site", "operation": "slope by level",
     "columns": ["weight_kg", "site"], "notes": ""},
    {"name": "site_and_shift", "operation": "combined", "columns": ["site", "shift"],
     "notes": ""}]
}
```

## Steps

1. **Read** the pasted `run.json`, or ask (R8). Done when you have it; go to 2.
2. **Find** each part's Patterns row. Done when each has one; go to 3.
3. **Write** each section whole (R1), as its row shows. Done when all are in; go to 4.
4. **Check** each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply** as Output says. Done when sent.

## Output

1. **Sections**: one ```json block of the changed sections, whole; no other block.
2. **Notes**: what changed; replace each section in `run.json` or the Dashboard (file `01-studies-and-runs.md`).

## Self-check

- **C1** `split` holds every key `run.json` gave it, only the asked ones changed (R2 to R4).
- **C2** Each combination has its four keys, and `parameters` where `run.json` gave it, and an operation its Workflow takes (R5 to R7).
- **C3** Each column named is one the person or `run.json` gave.
- **C4** Each number is the person's or `run.json`'s.
