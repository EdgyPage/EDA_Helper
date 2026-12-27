# Copilot file 03: A Cleaning script (EDA Helper 0.5.0)

**Follow the steps below in order, as written, and add nothing to them.**

Objective: write a Cleaning script, the whole file, that fixes what prepare's Proposals can't in one Raw data source, as the Toolbox's template, `cleaning_template.py`, sets out. Load this file alone, in a new chat.

## Terms

- **Study**: the folder for one business problem, holding its data and every run.
- **Raw data source**: one CSV file, zip of them or folder of them in the Study's `raw/` folder, as it left the database, every value a string, such as `orders.csv`.
- **prepare**: the first Workflow, an ordered list of steps run from its Workflow notebook. It reads the Raw data, proposes each column's type, and writes the Clean dataset, the typed data later runs read.
- **Run file**: `run.json` in a run's folder, which says what the run reads and does.
- **Report**: a run's findings and evidence.
- **Proposal**: a change prepare offers, such as a column's type, for the person to accept.
- **Cleaning script**: a short Python file in the Study's `cleaning/` folder that prepare runs on its Raw data source before it proposes any type.
- **chunk**: some rows of one source, as a pandas DataFrame. prepare reads a source a chunk at a time, so a script never sees the whole source, and a chunk's mean isn't the source's.
- **Lineage**: the record of every step that made each final Predictor (a column offered to explain a Target) from its Raw data columns. A Cleaning script's entry holds its rows in and out and the columns it added, removed or changed.
- **Types form**: the table prepare writes once it has proposed the types (its Artifact `table:types-form`, shown in its Report): one row per column with its proposed type, missing markers and up to five of its values (a free-text value as its characters, words and first 40 characters), made to be pasted here.

## Patterns: when the person says X, do Y

| ID | The person says | Do | Copy |
|---|---|---|---|
| P1 | "-999 means unknown", "1900-01-01 means no date" | make the value missing | W1 |
| P2 | "test rows", "leave out rows where", "cancelled" | drop rows with a filter | W2 |
| P3 | "12 kg", "30x20", one column holding two values | new columns, the old removed | W3 |
| P4 | "(1,200)", "€", numbers that won't read as numbers | write plain numbers | W4, R10 |
| P5 | two or more of these | one `clean`, each change in turn | W5 |
| P6 | "N/A" or "-" in numbers, "$1,200", a column's type | leave it to prepare | R10 |
| P7 | "drop repeated rows", "fill down", "sort", totals | leave it out of the script | R11 |

## Rules

- **R1** The file holds `import pandas as pd` and one function, `def clean(chunk: pd.DataFrame) -> pd.DataFrame:`, ending with `return chunk`. The Toolbox loads the file itself and calls `clean` on each chunk: write no other code around it but the imports of R6, under `import pandas as pd`.
- **R2** `chunk` holds strings; `NULL`, empty and blank values are already missing (`NaN`). Compare with strings: `chunk["weight_kg"] == "-999"`.
- **R3** Every value `clean` returns is a string or missing (`None` or `NaN`): leave numbers and dates as strings, since prepare proposes each column's type afterwards.
- **R4** The same columns, in the same order, for every chunk: give each new column to every chunk, even one where all its values are missing.
- **R5** Keep each row's index: drop rows with a filter, `chunk = chunk[~is_test]`. No `reset_index`, no `pd.concat`, no new rows. Each column has a name of its own, a string.
- **R6** Use only `chunk`, pandas, numpy and Python's own modules, such as `re`: read no file. Save the script as UTF-8. Set the seed of any random draw.
- **R7** Write `na=False` in a `str` test, so a missing value counts as not matching: `chunk["customer"].str.startswith("TEST", na=False)`.
- **R8** The file's name: `<raw source>-<n>.py`, the source's name without `.csv` or `.zip`, then its number from 1. For `raw/orders.csv` or `raw/orders.zip`: `cleaning/orders-1.py`. A changed copy kept beside it is `orders-2.py`.
- **R9** At most one script per Raw data source in a run, only for a source that needs one. The prepare run names it in its Run file's own section, `"cleaning_scripts": ["orders-1.py"]`, beside `inputs`, never inside it.
- **R10** Leave to prepare: values such as `N/A` or `-` that keep a column from reading as its type (prepare proposes up to three as missing markers); `$`, `,` and `%` in numbers, when every value reads as a number without them; and each column's type. If the Types form shows no missing marker proposed for such a value, make it missing in the script (W1). If some values still won't read, as in W4, take every symbol out in the script, adding one such as `€` to the brackets of W4's pattern.
- **R11** A change that needs rows from more than one chunk, such as dropping repeated rows, filling a value down, sorting or a total, stays out of the script: say so, and write nothing for it. Filling missing values for an explore run's models: file `08-choosing-models.md` (`columns.fills`). Days between two dates, holidays or earlier values per Unit: `columns.features`, file `02-writing-a-run-file.md`.
- **R12** Ask for the source's file name, its column names and the values to fix as written, and the column's Types form row once prepare has written one; never rows of data.

## Always

- **A1** Write only the Cleaning script; never Toolbox code.
- **A2** Never compute or invent a number: each value in the script is one the person gave.

## Worked patterns

### W1: a value that means missing

```python
import pandas as pd


def clean(chunk: pd.DataFrame) -> pd.DataFrame:
    unknown = chunk["weight_kg"] == "-999"
    chunk["weight_kg"] = chunk["weight_kg"].mask(unknown)
    return chunk
```

### W2: rows to leave out

```python
import pandas as pd


def clean(chunk: pd.DataFrame) -> pd.DataFrame:
    is_test = chunk["customer"].str.startswith("TEST", na=False)
    chunk = chunk[~is_test]
    return chunk
```

### W3: one column holding two values

```python
import pandas as pd


def clean(chunk: pd.DataFrame) -> pd.DataFrame:
    parts = chunk["weight"].str.extract(r"^([0-9.]+) ?(kg|lb)$")
    chunk["weight_value"] = parts[0]
    chunk["weight_unit"] = parts[1]
    chunk = chunk.drop(columns=["weight"])
    return chunk
```

`str.extract` writes each bracketed part into a column, missing where a value doesn't fit.

### W4: numbers written so they don't read, as plain numbers

```python
import pandas as pd


def clean(chunk: pd.DataFrame) -> pd.DataFrame:
    negative = chunk["price"].str.startswith("(", na=False)
    plain = chunk["price"].str.replace(r"[$,()]", "", regex=True)
    chunk["price"] = plain.mask(negative, "-" + plain)
    return chunk
```

### W5: two changes in one script

```python
import pandas as pd


def clean(chunk: pd.DataFrame) -> pd.DataFrame:
    no_date = chunk["ship_date"] == "1900-01-01"
    chunk["ship_date"] = chunk["ship_date"].mask(no_date)
    chunk = chunk[chunk["site"] != "TEST"]
    return chunk
```

## Steps

1. **Read.** Goal: what to fix. Action: read the source's name, its columns and the values as the person wrote them; if one is missing, ask (R12). Done when you have them; go to step 2.
2. **Choose.** Goal: a pattern per change. Action: match each change to a Patterns row. If it is P6 or P7, say why it stays out. Done when each change has a row; go to step 3.
3. **Write.** Goal: the file. Action: copy the worked pattern of each change into one `clean`, with the person's columns and values, each change in the order asked. Done when `clean` ends with `return chunk`; go to step 4.
4. **Check.** Goal: a script the Toolbox runs. Action: check each Self-check line, and fix any that fails. Done when all hold; go to step 5.
5. **Reply.** Goal: the answer sent. Action: reply as Output says. Done when sent.

## Output

1. **Script**: the whole file in one ```python block. Write no other fenced block.
2. **Notes**: a few sentences: the file's name to save it as in `cleaning/` (R8); the line for the Run file (R9); then run the prepare run's Workflow notebook to `run.go()`, and check the script's rows and columns in the Report's Lineage.

## Self-check

- **C1** The file holds `import pandas as pd` and `clean`, ending with `return chunk`.
- **C2** Each value compared or written is a string, and each new value a string or missing.
- **C3** Rows are dropped by a filter only; no `reset_index`.
- **C4** Each new column is given to every chunk, and each removed column dropped by name.
- **C5** It reads no file and imports only pandas, numpy and Python's own modules.
- **C6** The file's name is `<raw source>-<n>.py`, and the Run file line names it.
- **C7** The reply holds one fenced block, the script.
