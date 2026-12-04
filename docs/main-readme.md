# EDA Helper

This is <!-- VERSION -->.

EDA Helper is a folder of Python for exploring tabular business data on a computer with no
network and about 1 GB of memory. You put data in; it proposes each change with its evidence,
changes nothing until you decide, and writes a report in which every claim cites what it rests
on.

**This version is for setting up only.** The folder is here and imports, but none of its
analysis runs yet. After the self-check below, there is nothing more to run in this version:
leave the other names the folder lists until a later version says they work. Later versions
fill them in, and this page then walks you through a first analysis.

## What this download holds

- `eda_helper/`: the **Toolbox**, the one folder of Python you paste onto the work computer and
  import. Paste it whole; it is never installed.
- `eda_helper/guide.html`: the **Statistics guide**'s page, which a later version fills in to
  explain each test, transform and model, for a reader at Six Sigma Green Belt level. In this
  version it holds no entries yet.
- `CHANGES.md`: what changed in each version, newest first.
- `LICENSE`: the license, MIT No Attribution.
- `requirements.txt`: the libraries the Toolbox needs beyond Python's standard library, each at
  the oldest version it is tested on.

The **Copilot files**, instruction files you load into Microsoft Copilot so it can help you run
the Toolbox, are not in this version: a later version adds them in `copilot/`.

## Setting it up on the work computer

1. **Paste the folder.** Goal: the Toolbox sits where your notebooks can import it. Action: copy
   `eda_helper/` whole into the folder your notebooks run in. Check: that folder now holds
   `eda_helper/version.txt`, whose first line names the same version as the top of this page;
   then go to step 2.
   - If the version differs, you pasted another version's folder: delete it, and paste the
     one from this download.
2. **Import it first.** Goal: Python finds the folder, and sets up how numpy uses memory before
   anything else loads it. Action: start a new notebook in that folder, and make this its first
   cell: `import eda_helper as eh`. Check: the cell finishes with no error and no warning; then
   go to step 3.
   - If Python says there is no module named `eda_helper`, the notebook runs in another folder:
     open a notebook from the folder that holds `eda_helper/`, and run the cell again.
   - If it warns that numpy was already imported, something loaded numpy first: restart the
     kernel, and run `import eda_helper as eh` as the first cell.
3. **Check the five libraries.** Goal: the libraries the Toolbox imports are new enough. Action:
   in the same notebook, run this cell:

   ```python
   import numpy, pandas, scipy, sklearn, statsmodels
   for library in (numpy, pandas, scipy, statsmodels, sklearn):
       print(library.__name__, library.__version__)
   ```

   Check: each version it prints against the line for that library in `requirements.txt`
   (scikit-learn prints as `sklearn`); then go to the self-check. Only these five count: the
   other lines of `requirements.txt` are what they need in turn, which pip keeps in step.
   - If a version is the same as `requirements.txt` gives, or newer, that library is ready.
   - If a version is older, or the import fails, ask whoever looks after the workspace for
     that version or newer: the Toolbox is tested at the version `requirements.txt` gives and
     at the newest release, and not below.

## Self-check

- `eda_helper/version.txt`'s first line names the same version as the top of this page.
- `import eda_helper as eh`, as a notebook's first cell, finishes with no error and no warning.
- numpy, pandas, scipy, statsmodels and scikit-learn each print the version `requirements.txt`
  gives for it, or a newer one.
