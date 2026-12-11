# Copilot file 22: A periods run's Run file (EDA Helper 0.1.0)

**Follow the steps below in order, as written, and add nothing to them.**

Objective: write the Run file sections of a periods run, which finds spans of time whose
Predictors differ, in one JSON object. Load this file in a new chat; for any other Run file
section, load `02-writing-a-run-file.md` beside it.

## Terms

- **Run file**: `run.json` in a run's folder, in sections such as `objective`, `inputs`,
  `columns` and `periods`; copy a section from it whole.
- **Workflow**: `"prepare"` (Raw data to a **Clean dataset**, such as `"clean-sales-1"`),
  then a run that reads one, such as `"periods"`.
- **Target**: a column a run explains. **Predictor**: a column offered to explain it.
- **Declared hypothesis**: a claim about a Target written before the run sees its results.
- **Period**: a span of time whose Predictors differ from those beside it. A **Period
  column** is a date column a periods run searches along.
- **Grouping column**: a category column each of whose values is analysed apart, such as
  `site`; periods searches each group's rows apart too.
- **Grain**: the step of time the search reads: `"week"` (weeks starting Monday) or `"day"`.

## Patterns: when the person says X, write Y

| ID | The person says | Section | Copy |
|---|---|---|---|
| P1 | "a periods run", "when in the year", "Periods along" | `objective`, `inputs`, `columns`, `periods` | W1, R2 to R5 |
| P2 | "day by day", "week by week" | `periods` | W1, W2, R5 |
| P3 | "for each site", "by region" | `columns` | W2, R4 |
| P4 | "my hypothesis" | `objective` | W2, R3 |

## Rules

- **R1** Copy only the sections that change from `run.json`, whole, every key in order.
- **R2** A periods run writes `objective`, `inputs.clean_datasets`, `columns` and `periods`.
  Leave `quality_rules` and `graphs` `[]`, and `compare_with` `null`.
- **R3** `objective` holds `question`, the person's question in one sentence; `targets`, each
  `{"target", "predictors", "notes"}`, with at least one Predictor, never the Target itself;
  `hypotheses`, each `{"target", "predictors", "claim", "direction", "notes"}`, or `[]`; and
  `notes`. The search reads the Predictors, never the Target.
- **R4** `columns.period_columns` names the date column to search along, as `run.json` or
  the person names it. `columns.grouping_columns` lists any Grouping column whose groups
  are searched apart too; else `[]`.
- **R5** `periods` is `{"grain": "week", "notes": ""}`, or `"day"` if asked.
- **R6** Inputs are lists, even `["clean-sales-1"]`; use the Clean dataset's exact version.
  Use `""` for empty `notes`.
- **R7** Never write `workflow`, `proposals` or `decisions`.
- **R8** Ask for `run.json` and column names; never rows of data.

## Always

- **A1** Write only Run file sections; never Toolbox code.
- **A2** Never compute or invent a number: each is the person's or `run.json`'s.

## Worked patterns

### W1: periods, its own objective, week by week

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

### W2: periods day by day, each site apart, with a declared hypothesis

```json
{
  "objective": {"question": "Do some spans of days bring larger orders?",
    "targets": [{"target": "order_value", "predictors": ["channel", "items"],
      "notes": ""}],
    "hypotheses": [{"target": "order_value", "predictors": ["items"],
      "claim": "Orders hold more items before holidays.", "direction": "two-sided",
      "notes": ""}],
    "notes": ""},
  "columns": {"grouping_columns": ["site"], "period_columns": ["order_date"], "kinds": [],
    "notes": ""},
  "periods": {"grain": "day", "notes": ""}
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
2. **Notes**: what changed; replace each section in `run.json` or the Dashboard
   (file `01-studies-and-runs.md`).

## Self-check

- **C1** Each section holds exactly its keys (R1, R3 to R5).
- **C2** `columns.period_columns` names a date column; `periods.grain` is `"week"` or
  `"day"`.
- **C3** Each Target has a Predictor; each hypothesis names a Target and its Predictors.
- **C4** No `workflow`, `proposals` or `decisions`; every input is a list (R6, R7).
- **C5** Each number is the person's or `run.json`'s.
