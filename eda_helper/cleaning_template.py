"""# The Cleaning script template

Follow these steps in order, as written, and add nothing to them.

## The words it uses

- **Study**: the folder for one business problem. It holds `raw/`, `cleaning/` and a folder
  for each run.
- **Raw data**: your data as it left the database, every value a string, in CSV files or zips
  of them, in your Study's `raw/` folder. Each file, zip or folder of CSV files there is one
  Raw data source, such as `orders.csv`.
- **prepare**: the first Workflow, which reads your Raw data, proposes each column's type, and
  makes the Clean dataset every later run reads.
- **Proposal**: a change prepare offers, such as a column's type, for you to accept, change or
  reject.
- **Cleaning script**: a short Python file you write from this template, to fix what prepare's
  Proposals can't in one Raw data source, such as a value of its own that means "missing", or
  test rows to leave out. prepare runs it on its Raw data source before it proposes any
  column's type.
- **Run file**: `run.json` in a run's folder, which says what the run reads and does.
- **Dashboard**: `dashboard.html` in your Study's folder, the page you edit a Run file in.
- **Workflow notebook**: the Jupyter notebook in a run's folder that you run the run from.
- **Report**: the page a run writes once it is done.
- **Lineage**: the record of every change made to each column, back to its Raw data. Each
  Cleaning script is recorded in it with a hash of its text, the rows that went in and came
  out, and the columns it added, removed or changed. The Report shows it.
- **missing marker**: a value, such as `N/A`, that a column uses to mean "missing".
- **chunk**: some of the rows of one Raw data source, as a pandas DataFrame. prepare reads a
  source a chunk at a time, so your script never sees the whole source at once.

## What a Cleaning script must do

- It defines one function, `clean(chunk: pd.DataFrame) -> pd.DataFrame`.
- `chunk` holds strings. `NULL`, empty and blank values are already missing (`NaN`).
- `chunk`'s index numbers each row within its source, from 0.
- `clean` may drop rows, replace values, and add or remove columns.
- It reads only `chunk`, and imports only pandas, numpy and Python's own modules.
- Its file sits in your Study's `cleaning/` folder, named `<raw source>-<n>.py`: the Raw data
  source's name without `.csv` or `.zip`, a hyphen, then the script's number, starting at 1.
  For `raw/orders.csv`, `raw/orders.zip` or a folder `raw/orders`, the first script is
  `orders-1.py`.
- A run uses at most one Cleaning script for each Raw data source.
- **Each script changes its own source only, and every value it returns is a string or
  missing.** prepare proposes each column's type after the Cleaning scripts have run.

## Steps

1. **Copy the template.** Goal: a script of your own, with the template kept as it is.
   Action: in your Study's `cleaning/` folder, copy `cleaning_template.py` to a new file named
   `<raw source>-<n>.py`, such as `orders-1.py`, and leave the doc at its top as it is. Done
   when the new file sits beside the template; go to step 2.
2. **Write the changes.** Goal: `clean` makes each change the source needs, as the If/then
   rules below say. Action: in your new file, replace the line `# Write your changes here.`
   with the lines between `def clean` and `return chunk` of each Example you need, changed to
   your columns. Done when each change the source needs has its lines and `clean` still ends
   with `return chunk`; go to step 3.
3. **Name the script in the Run file.** Goal: your prepare run uses the script. Action: in the
   Dashboard, add the file's name to your prepare run's Cleaning scripts, which the Run file
   keeps as its own section, `"cleaning_scripts": ["orders-1.py"]`, beside `inputs` and not
   inside it. Done when the Dashboard shows the name under Cleaning scripts; go to step 4.
4. **Run prepare.** Goal: the script runs on its whole source. Action: in the prepare run's
   Workflow notebook, run the cell that applies the Dashboard's edit, then `run.go()`. Done
   when `run.go()` has moved past the `cleaning_scripts` step without a refusal; go to the
   Self-check once the run's Report is written. If prepare refuses the script, follow the
   If/then rules.

## If/then rules

- If your Study has no prepare run yet, then start one with `study.new_run("prepare",
  "first-look")` before step 3.
- If a value that means "missing" reads as a real value of its column's type, such as `-999`
  for an unknown weight or `1900-01-01` for an unknown date, then make it missing in the
  script (Example 1): prepare can't tell it from a real value.
- If a value that means "missing" keeps a column from reading as its type, such as `N/A` or
  `-` in a column of numbers, then leave it as it is: prepare proposes up to three such values
  in a column as its missing markers.
- If prepare proposes no missing marker for such a column, then make those values missing in
  the script (Example 1).
- If some rows belong in no analysis, such as test orders, then drop them with a filter
  (Example 2).
- If one column holds two values, such as `12 kg`, then write each into a new column and
  remove the old one (Example 3).
- If a column of numbers holds only `$`, `,` or `%` besides its digits, such as `$1,200`, then
  leave it as it is: prepare proposes taking them out when every value reads as a number
  without them.
- If some values still don't read as numbers without them, or hold other symbols, such as `€`
  or `(1,200)`, then write them as plain numbers in the script, such as `-1200`.
- If a column needs a type, such as numbers or dates, then leave its values as strings:
  prepare proposes each column's type.
- If a change needs rows from more than one chunk, such as dropping repeated rows or filling a
  value down from the row before, then leave it out of the script: a script sees one chunk at
  a time.
- If you change a script, then edit it in place: the next `run.go()` runs it again. If you
  want the old one kept as it is, for another run, then copy it to the next number, such as
  `orders-2.py`, and name that in the Run file.
- If prepare refuses the script for its name, then rename the file (step 1) and its entry in
  the Run file (step 3).
- If prepare refuses the script for what `clean` did or returned, then change the line or the
  rule the refusal names (step 2), and run step 4 again.

## What `clean` returns

- A DataFrame: the chunk it was given, cleaned, ending with `return chunk`.
- Every value a string, or missing (`None` or `NaN`).
- The same columns, in the same order, for every chunk: add each new column to every chunk,
  even a chunk where all its values are missing, such as `chunk["note"] = None`.
- Each column with a name of its own, as a string.
- Each row it keeps with the index it came with: rows dropped with a filter, none added, and
  no `reset_index`.

## Examples

Example 1, a source's own marker for "missing": the order system writes `-999` for an unknown
weight. `mask` makes each value missing where its condition holds.

```python
def clean(chunk: pd.DataFrame) -> pd.DataFrame:
    unknown = chunk["weight_kg"] == "-999"
    chunk["weight_kg"] = chunk["weight_kg"].mask(unknown)
    return chunk
```

Example 2, rows to leave out: customers whose code starts with `TEST` are test orders.
`na=False` keeps the rows whose customer is missing.

```python
def clean(chunk: pd.DataFrame) -> pd.DataFrame:
    is_test = chunk["customer"].str.startswith("TEST", na=False)
    chunk = chunk[~is_test]
    return chunk
```

Example 3, one column holding two values: `weight` holds a number and its unit, such as
`12 kg` or `3 lb`. `str.extract` writes each bracketed part of the pattern into a column of
its own, and leaves both missing where a value doesn't fit the pattern, so every chunk gets
both columns.

```python
def clean(chunk: pd.DataFrame) -> pd.DataFrame:
    parts = chunk["weight"].str.extract(r"^([0-9.]+) ?(kg|lb)$")
    chunk["weight_value"] = parts[0]
    chunk["weight_unit"] = parts[1]
    chunk = chunk.drop(columns=["weight"])
    return chunk
```

## Self-check

1. The file's name is `<raw source>-<n>.py`, and `<raw source>` is the name of a file or
   folder in `raw/`, without `.csv` or `.zip`.
2. The file defines `clean(chunk: pd.DataFrame) -> pd.DataFrame`, which ends with
   `return chunk`.
3. Each value `clean` writes is a string or missing.
4. The file's name is in the Run file's `cleaning_scripts`.
5. The Report's Lineage lists the script, and its rows in and out and its columns added,
   removed and changed are the ones you meant.
"""

import pandas as pd


def clean(chunk: pd.DataFrame) -> pd.DataFrame:
    """Return `chunk`, some rows of one Raw data source, cleaned: every value stays a string
    or missing."""
    # Write your changes here.
    return chunk
