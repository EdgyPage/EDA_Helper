# Copilot file 21: A Clean dataset as a CSV file (EDA Helper 0.4.0)

**Follow the steps below in order, as written, and add nothing to them.**

Objective: write the notebook cell that writes a Clean dataset out as one CSV file, such as
for a colleague. Load this file in a new chat; for a Study or a run, load
`01-studies-and-runs.md` beside it.

## Terms

- **Toolbox**: the folder `eda_helper/`, imported as `import eda_helper as eh`.
- **Study**: one business problem's folder: its data and every run.
- **Raw data**: the data as it left the database, in the Study's `raw/` folder.
- **Clean dataset**: the typed data a prepare run writes, in a folder of the Study named
  `clean-<name>-<n>/`, such as `clean-orders-1/` from `orders.zip`.
- **Split**: the three parts a prepare run divides the rows into: training, validation and
  confirmation.
- **CSV file**: one text file of rows, each value split by commas, that a spreadsheet opens.

## The public name, with its arguments

- `eh.to_csv(clean_folder, csv_path)`: writes a Clean dataset out as one CSV file.

## Patterns: when the person says X, do Y

| ID | The person says | Do | Copy |
|---|---|---|---|
| P1 | "as a CSV file", "for a colleague", "open it in Excel" | `eh.to_csv` | W1 |
| P2 | "into a subfolder", "my Study is in studies/" | `eh.to_csv`, paths as R3 says | W2 |

## Rules

- **R1** The person's own notebook sits in the folder that holds `eda_helper/`, with each
  Study beside it. Its first cell starts `import eda_helper as eh`, before numpy or pandas.
- **R2** `clean_folder` is the Clean dataset's folder in the Study, as `run.go()` printed its
  name after `Wrote the Clean dataset`; `csv_path` is a file that doesn't exist yet,
  written exactly as the person named it: with no folder named, it sits beside the
  notebook (W1).
- **R3** Write each path from the notebook's folder, with forward slashes:
  `"q3-review/clean-shipments-2"`, or `"studies/q3-review/clean-shipments-2"` for a Study in
  a subfolder.
- **R4** The CSV file holds each of the Clean dataset's columns, in order, then a `part`
  column naming each row's part of the Split. Never write it inside the Clean dataset's
  folder, which is never changed.
- **R5** Ask for the Study's name, the Clean dataset's folder and the CSV file's name; never
  for rows of data.

## Always

- **A1** Write only a notebook cell that calls `eh.to_csv`. Never write Toolbox code, never
  import pandas or numpy, and never read the Clean dataset: the Toolbox reads it.
- **A2** Never compute or invent a number. Write only the names and values the person gave.

## Worked patterns

### W1: a Clean dataset out as a CSV file

```python
import eda_helper as eh

eh.to_csv("q3-review/clean-shipments-2", "shipments-for-finance.csv")
```

### W2: a Study in a subfolder, the CSV file beside it

```python
import eda_helper as eh

eh.to_csv("studies/q3-review/clean-shipments-2", "studies/shipments-for-finance.csv")
```

## Steps

1. **Find.** Goal: the pattern. Action: match the request to a Patterns row. Done when it
   has a row; go to step 2.
2. **Copy.** Goal: the cell. Action: copy the worked pattern the row names, with the person's
   Study, Clean dataset and file names. Done when the cell is written; go to step 3.
3. **Check.** Goal: a cell that runs. Action: check each Self-check line, and fix any that
   fails. Done when all hold; go to step 4.
4. **Reply.** Goal: the answer sent. Action: reply as Output says. Done when sent.

## Output

1. **Cell**: one ```python block.
2. **Notes**: a few sentences, outside any fenced block: what the cell does and where the CSV
   file will be.

## Self-check

- **C1** The only Toolbox call is `eh.to_csv(clean_folder, csv_path)`.
- **C2** The cell starts `import eda_helper as eh`.
- **C3** Each path is from the notebook's folder, with forward slashes (R3).
- **C4** `csv_path` is a new file's name the person gave; no number appears that they didn't.
