# Copilot file 13: A forecast run (EDA Helper 0.5.0)

**Follow the steps below in order, as written, and add nothing to them.** Find the request in Patterns, follow what it names, then check the Self-check.

Objective: start a forecast run, write its Run file's `forecast` section, fix its refusals and explain its Report. Load this file alone, in a new chat.

## Terms

- **Run file**: `run.json` in a run's folder, which says what the run reads and does, in sections such as `objective`, `inputs` and `forecast`. A **run** is one run of a **Workflow**, here `"forecast"`.
- **Study**: the folder for one business problem, holding its Clean datasets and every run.
- **Clean dataset**: the typed data a prepare run writes, such as `clean-orders-3`.
- **forecast run**: a run of the `"forecast"` Workflow. It turns rows into weekly series, Monday to Sunday, and forecasts each series some weeks ahead.
- **Measure**: a column forecast, and how a week totals its rows: `"sum"` (the week's total, such as revenue), `"mean"` (the week's mean, such as minutes per order) or `"count"` (the week's rows, such as orders).
- **Grouping column**: a column whose values each get their own series, such as a site.
- **Horizon**: how many weeks ahead the run forecasts.
- **Methods**: seasonal naive (the same week a year before, the reference), ETS, ARIMA and STL. Each is scored on held-out weeks by MAE (the mean miss) and MASE (MAE divided by seasonal naive's mean miss over the weeks before Confirmation; compare a method's MASE with seasonal naive's, not with 1).
- **Report**: open `overview.html` in the run folder and follow its Topic links.
- **Topic**: one question the Report answers.
- **Artifact id**: the id the Report gives each table or figure, such as `table:forecast-ahead-revenue-all-rows`.

## Patterns: when the person says X, write Y

| ID | The person says | Write | Copy |
|---|---|---|---|
| P1 | "forecast", "weeks ahead", "next quarter" | `objective`, `inputs`, `forecast` | W1, R1 to R6 |
| P2 | "start a forecast run" in a notebook | Python cells | W2, R7 |
| P3 | a refusal naming `forecast` | the section it names | W3, R8 to R12 |
| P4 | "what does the forecast say", a pasted Report part | two or three sentences | R13 to R15 |
| P5 | "why isn't it the same as last version", "why seasonal naive now" | sentences | R16 |
| P6 | "forecast on from newer weeks" | a command | R17 |

## Rules for the forecast section

- **R1** `forecast.date`: the date column the weeks are counted along, as text, such as `"order_date"`.
- **R2** `forecast.measures`: a list, one item per measure, each `{"measure": "<column>", "how": "<way>"}`, `how` one of `"sum"`, `"mean"` or `"count"`. Money, units or hours in a week: `"sum"`. A rate or time per row: `"mean"`. How many rows (orders, calls, deliveries): `"count"`, naming the row's id column as `measure`: count counts the week's dated rows, and the column only names the series.
- **R3** `forecast.group`: the Grouping column, as text, for one forecast of each of its values, or `null` for one forecast of all the rows. With more than 8 values, the 7 with the most rows get their own series and the rest one `Other (<n> levels)` series.
- **R4** `forecast.horizon`: a whole number of weeks from 4 to 52; 13 is a quarter. Keep 13 when the person names none.
- **R5** `inputs.clean_datasets` names exactly one Clean dataset, a list of one. Every other input is `[]` and `inputs.notes` `""`.
- **R6** Write the person's question in `objective.question`; `objective.targets` and `objective.hypotheses` stay `[]`.

## Rules for the notebook

- **R7** Start the run with `run = study.new_run("forecast", "<name>")`, tell the person to write the sections in its `run.json`, then run it with `run.go()`.

## Rules for a refusal

- **R8** For "names no date column": write `forecast.date` by R1.
- **R9** For "names no measure to forecast": write `forecast.measures` by R2.
- **R10** For "has no column named": write each name exactly as the Clean dataset holds it.
- **R11** For "needs at least <n> weeks" or "needs more than <n> weeks": the run needs 52 weeks plus twice the horizon. Set `forecast.horizon` to (weeks - 52) / 2, rounded down. If that is under 4 (under 60 weeks), set no horizon: tell the person the data needs more history.
- **R12** For "A forecast reads one Clean dataset": write `inputs.clean_datasets` by R5.

## Rules for reading its Report

- **R13** The run holds back the last <horizon> weeks (Confirmation) and the <horizon> weeks before them (Validation); the weeks before Validation are Training. Seasonal naive, ETS, ARIMA and STL are compared by MAE on Validation; another method is kept only where the weeks show a pattern and it beats seasonal naive's MAE. STL is left out unless Training spans 2 years. The kept method is scored once on Confirmation.
- **R14** Say a forecast as what is expected if the weekly pattern continues, never as certain, with its 80% interval as the Report gives it. Where the Report says that the interval can be far off, since it rests on few weeks, say so with the number of weeks.
- **R15** Give only numbers the Report gives, and cite the Artifact id beside each.
- **R16** From version 0.6, the same data can keep another method or give another forecast. The test for a pattern finds one less often where there is none, about 5 times in 100, so seasonal naive can be kept where another method was. ARIMA's test (KPSS) now says whether to forecast the weeks' changes in place of their values, and the units no longer matter. That is what changed: say nothing of forecasts being better for it. A p-value that shows no pattern doesn't show that there is none.
- **R17** In a terminal in the run's `packet` folder: `python replay/forecast.py newer.csv`, a file of the newer rows. Quote its last line whole: it says whether the newer weeks were used, and if not, why. `README.md` there says more.

## Always

- **A1** Never write the `workflow`, `proposals` or `decisions` sections. Copy each section you change whole, with every key it holds.

## Worked patterns

### W1: weekly revenue and orders by site, a quarter ahead

Person: "forecast weekly revenue and order count for each site, next 13 weeks, from clean-orders-3; dates are in order_date."

```json
{
  "objective": {"question": "What revenue and how many orders will each site take next quarter?",
                "targets": [], "hypotheses": [], "confidence": 0.95, "costs": {},
                "notes": ""},
  "inputs": {"clean_datasets": ["clean-orders-3"], "raw_data_sources": [],
             "batch_folders": [], "derived_sets": [], "causal_graphs": [], "notes": ""},
  "forecast": {"date": "order_date",
               "measures": [{"measure": "revenue", "how": "sum"},
                            {"measure": "order_id", "how": "count"}],
               "group": "site", "horizon": 13, "notes": ""}
}
```

### W2: the notebook cells

```python
import eda_helper as eh

study = eh.open_study("studies/orders")
run = study.new_run("forecast", "weekly-revenue")
```

Write the sections into the run's `run.json`, then:

```python
run.go()
```

### W3: a refusal for too few weeks

Person pastes: "A forecast 26 weeks ahead needs at least 104 weeks, a year to fit on before the two held-out parts of 26 weeks; this series has 80." (80 - 52) / 2 = 14:

```json
{
  "forecast": {"date": "order_date",
               "measures": [{"measure": "revenue", "how": "sum"}],
               "group": null, "horizon": 14, "notes": ""}
}
```

## Steps

1. **Read.** Goal: what the person has. Action: read their request, any refusal and any pasted Report part. Done when you know what they ask; go to step 2.
2. **Find.** Goal: a pattern per part. Action: match each part to a Patterns row. Done when each part has a row; go to step 3.
3. **Write.** Goal: the answer. Action: write what the row names, by its rules, copying the worked pattern's shape. Done when each part is written; go to step 4.
4. **Check.** Goal: an answer the Toolbox takes. Action: check each Self-check line, and fix any that fails. Done when all hold; go to step 5.
5. **Reply.** Goal: the answer sent. Action: reply as Output says. Done when sent.

## Output

1. **What changes**: one or two sentences, saying for a refusal what was wrong.
2. **The answer**: for a Run file, one ```json block, last, holding only the sections that change, each whole; for a notebook, the ```python cells; for a Report, the sentences.
3. **Next**: "Run `run.go()`" after a Run file.

## Self-check

- **C1** Each measure has a `how` of `"sum"`, `"mean"` or `"count"`.
- **C2** `forecast.horizon` is a whole number from 4 to 52, and `forecast.group` a column or `null`.
- **C3** `inputs.clean_datasets` names one Clean dataset.
- **C4** A forecast is said as expected, never certain, each number cited by its Artifact id.
- **C5** A Run file reply holds one ```json block, its last fenced block.
