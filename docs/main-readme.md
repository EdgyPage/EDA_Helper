# EDA Helper

This is <!-- VERSION -->.

EDA Helper is a folder of Python for exploring tables of business data on a computer with no
network and about 1 GB of memory. You put data in; it proposes each change with its evidence,
changes nothing until you decide, and writes a page in which every claim links to the file that
backs it.

This page sets the folder up on your computer, then walks you through a first look at
made-up data the folder makes for you, from the data as it left a database to a page of
findings you can read and check. **Follow the steps in order, as written.** Each step gives its
goal, the action to take, what you get, and when it is done, with the step to go to next.

Three kinds of step meet on this page. This page's own steps are headed Step 1 to Step 23.
Each run's notebook has steps of its own, which this page calls "the notebook's step 3", and
"the notebook's step 3 cell" is the code cell under its step 3. And a run prints the steps of
its **Workflow**, the ordered list of steps it follows to one end goal, as it works through
them, such as `Step 3 of 8`.

## What this download holds

- `eda_helper/`: the **Toolbox**, the one folder of Python you paste onto your computer and
  import. Paste it whole; it is never installed.
- `eda_helper/guide.html`: the **Statistics guide**, one page that opens in a browser with no
  network and explains each test, transform and model the Toolbox runs, for a reader at Six
  Sigma Green Belt level, saying more the further an idea lies past that level.
- `copilot/`: the **Copilot files**, instruction files you load into Microsoft Copilot on your
  computer so it can help you run the Toolbox. Start with `copilot/00-start-here.md`.
- `CHANGES.md`: what changed in each version, newest first.
- `LICENSE`: the license, MIT No Attribution.
- `requirements.txt`: the libraries the Toolbox needs beyond Python's standard library, each at
  the oldest version it is tested on.
- `.github/workflows/nightly.yml`: the settings for the tests GitHub runs on the Toolbox each
  night. You don't copy it to your computer.

## Setting it up on your computer

### Step 1. Paste the folder

Goal: the Toolbox sits in a folder of your own on your computer.

Action: make a folder for this work, called `<work folder>` on this page, and copy
`eda_helper/` whole into it.

You get: `<work folder>/eda_helper/`, with `eda_helper/version.txt` among its files.

Done when the first line of `eda_helper/version.txt` names the same version as the top of this
page; go to step 2.

- If the version differs, you pasted another version's folder: delete it, and paste the one
  from this download.

### Step 2. Start your own notebook beside it

Goal: a notebook of your own, in the folder that holds `eda_helper/`, that imports the Toolbox
before anything else.

Action: in Jupyter, start a new notebook in `<work folder>`, save it as `first-steps.ipynb`,
and make this its first cell. Run it with Shift+Enter.

```python
# In first-steps.ipynb
import eda_helper as eh
```

You get: nothing printed. The import sets how many threads numpy starts, which keeps its memory
low, so it comes before numpy, pandas or any other library.

Done when the cell finishes with no error and no warning; go to step 3.

- If Python says there is no module named `eda_helper`, the notebook runs in another folder:
  start it from `<work folder>`, the folder that holds `eda_helper/`, and run the cell again.
- If it warns that numpy was already imported, something loaded numpy first: restart the
  kernel, and run `import eda_helper as eh` as the first cell.

### Step 3. Check the five libraries

Goal: the libraries the Toolbox imports are new enough.

Action: in `first-steps.ipynb`, run this cell.

```python
# In first-steps.ipynb
import numpy, pandas, scipy, sklearn, statsmodels
print("numpy", numpy.__version__)
print("pandas", pandas.__version__)
print("scipy", scipy.__version__)
print("statsmodels", statsmodels.__version__)
print("scikit-learn", sklearn.__version__)
```

You get: five lines, each a library and its version.

Done when you have checked each version against the line for that library in
`requirements.txt`; go to step 4. Only these five count: the other lines of
`requirements.txt` name libraries these five need in turn, which pip installs with them.

- If a version is the same as `requirements.txt` gives, or newer, that library is ready.
- If a version is older, or the import fails, ask whoever looks after your computer for that version
  or newer: the Toolbox is tested at the version `requirements.txt` gives and at the
  newest release, and not below.

## How the folders sit

- Your own notebooks, such as `first-steps.ipynb`, sit in `<work folder>`, beside
  `eda_helper/`.
- Each **Study**, the folder for one business problem, sits in `<work folder>` too. A Study
  holds its data and a folder for each run you make in it.
- Each run's own notebook sits in its run's folder, two folders below `<work folder>`, and
  finds the Toolbox two folders up. That is why each Study sits beside `eda_helper/`.

Once you have followed this page, `<work folder>` holds:

```text
<work folder>/
    eda_helper/                     the Toolbox, pasted whole (step 1)
    first-steps.ipynb               your own notebook (step 2)
    practice/                       the example Study (step 4)
        raw/                        orders.zip, staffing-1.csv, staffing-2.csv
        cleaning/                   cleaning_template.py
        dashboard.html              the page that edits a run (step 15)
        overview.html               every run in the Study, and what each read
        typed-columns-orders-.../   the Toolbox's own copy of the typed columns (step 11)
        run-prepare-orders-1/       the prepare run (steps 5 to 13)
        clean-orders-1/             the data it wrote, typed and cleaned (step 11)
        run-explore-order-value-1/  the explore run (steps 14 to 21)
```

The name of `typed-columns-orders-...` ends in digits and letters of its own. Leave the folder
there: a prepare run you go on with reads the typed columns from it.

## A first Study: the example

### Step 4. Make the example Study

Goal: a Study of made-up data to learn on, beside `eda_helper/`.

Action: in `first-steps.ipynb`, run this cell.

```python
# In first-steps.ipynb
study = eh.example_study("practice")
```

You get: the folder `practice/`, beside `eda_helper/`, holding:

- `raw/`: the example's **Raw data**, data as it leaves a database, every value a string, in
  CSV files or zips of them. `orders.zip` holds about 50,000 orders over 2024 and 2025 from
  six sites, one row per order, with the columns `order_id`, `order_date`, `billing_date`,
  `site`, `channel`, `priority`, `supplier`, `items`, `distance_km`, `travel_minutes`,
  `fuel_cost`, `order_value`, `late` and `currency`. `staffing-1.csv` and `staffing-2.csv`
  hold the staff each order's site had on the order's day, one row per order, each row naming
  its order by `order_id`.
- `cleaning/`: `cleaning_template.py`, the template for a **Cleaning script**, a short Python
  file you write only when your own Raw data needs a fix the Toolbox can't offer, such as its
  own mark for a missing value.
- `dashboard.html`, the **Dashboard**: a page you open in a browser to edit what a run reads
  and does (step 15). It runs nothing itself.
- `overview.html`: a page listing every run of the Study and what each read.

Nothing in it is real. It is made to show what the Toolbox finds: a skewed money column,
missing values, dates that read either way round, columns that say nearly the same thing, and
a site where something the data doesn't hold makes order values vary more.

Done when `practice/raw/` holds `orders.zip`, `staffing-1.csv` and `staffing-2.csv`; go to
step 5.

- If it refuses because `practice` isn't empty or is a Study already, a `practice/` folder is
  there from before: give `eh.example_study` another name, such as `"practice-2"`, and write
  that name wherever this page writes `practice`.

## prepare: from Raw data to typed columns

There are seven Workflows: prepare, explore, effects, periods, **describe**, which explores
data with nothing to predict, **experiment**, which measures a planned experiment, and
**forecast**, which forecasts week by week. This page walks through prepare and explore, and says
a little of the other five after the steps.

prepare reads Raw data and, column by column, makes a **Proposal**: a change the Toolbox offers,
with the evidence for it, such as a column's type or a column to drop. Your **Decision** is your answer to it: accept it,
change it to another value, or reject it, with your reason. **Nothing changes your data until a
Decision accepts or changes a Proposal.** Once each has a Decision, prepare writes a
**Clean dataset**: the typed, cleaned data, with the record of every Decision that made it.
Every other Workflow reads one.

### Step 5. Start a prepare run

Goal: a run of the prepare Workflow, with its own folder in the Study.

Action: in `first-steps.ipynb`, run this cell. `"orders"` is a name of your own for the run.

```python
# In first-steps.ipynb
run = study.new_run("prepare", "orders")
```

You get: `Started the run run-prepare-orders-1`, and the folder
`practice/run-prepare-orders-1/`, holding:

- `run.json`, the run's **Run file**: the one file that holds everything about the run, from
  the data it reads to your Decisions;
- `run-prepare-orders-1.ipynb`, its **Workflow notebook**: the Jupyter notebook you run it
  from, whose text says, step by step, what to write and which cell to run.

Done when the folder holds both; go to step 6.

- If you run the cell again, it starts a second run, `run-prepare-orders-2`, beside the first,
  which stays as it was: carry on with the first, and leave the second unused.
- If you come back another day, open the run by its folder's name,
  `study.open_run("run-prepare-orders-1")`, which prints how far it got. Its Workflow notebook
  does the same in its step 2 cell.

### Step 6. Name the Raw data in the Run file

Goal: the Run file names the Raw data the run reads, and its column of dates.

The **Split** is the three parts a Clean dataset is divided into before any model is fitted:
the Training part, which models are fitted on; the Validation part, which they are judged on;
and the Confirmation part, reserved for independent checks. It is never drawn at plain
random: with a date column, it keeps whole weeks together, so a model is never judged on the
days beside those it was fitted on.

Action: open `practice/run-prepare-orders-1/run.json` in a text editor. Write these values in
place of the ones there, leave every other key as it is, and save the file.

```json
{
  "inputs": {"raw_data_sources": ["orders.zip"]},
  "split": {"date_column": "order_date", "seed": 2024},
  "decisions": {"transform:distance_km": {"answer": "change", "reason": "Read distance on a log scale.", "date": "2026-12-30", "new_value": 0, "made_in_bulk": false, "stale": false}}
}
```

- `inputs.raw_data_sources` names each Raw data source in the Study's `raw/` folder.
- `split.date_column` names the column of dates the Split keeps in time order.
- `split.seed` fixes the Split's draw, so your numbers match this page. With your own data,
  leave it `null`: the Toolbox then picks a seed, and records it.
- `decisions` asks for a column that prepare doesn't propose: the log of `distance_km`, a new
  column named `distance_km_log`. The 0 is the power that means a log. Keep `answer`,
  `made_in_bulk` and `stale` as they are written here. Your own data needs no such line: explore
  tries the log of a skewed column itself.

You get: `run.json` saved with these values. Nothing runs yet.

Done when `run.json` is saved; go to step 7.

- If your own Raw data comes as two files with the same columns, name both, and prepare stacks
  them into one Clean dataset: `["orders-2024.csv", "orders-2025.csv"]`.
- If you would rather edit in the Dashboard, step 15 shows how; prepare needs only these
  values, so a text editor is quicker here.

### Step 7. Open the run from its Workflow notebook

Goal: the Workflow notebook opens its run, and says how far the run got.

Action: in Jupyter, open `practice/run-prepare-orders-1/run-prepare-orders-1.ipynb`. Its text
cells come first: the words it uses, the Workflow's steps, and the notebook's own steps,
headed Step 1, Step 2 and so on. The notebook's step 1 is what you did in this page's step 6.
Run the notebook's step 2 cell, which reads:

```python
# In run-prepare-orders-1.ipynb, its step 2 cell
import sys

# Let Python find the Toolbox, eda_helper/, two folders up from this notebook.
# The Study is opened by its path from here; Python keeps working from this
# notebook's folder.
sys.path.insert(0, "../..")
import eda_helper as eh

study = eh.open_study("../../practice")
run = study.open_run("run-prepare-orders-1")
# run.apply_edit("run.edit.json")
```

Jupyter runs the cell in the run's folder. Its `sys.path.insert(0, "../..")` line tells Python
to look for the Toolbox two folders up from there: in `<work folder>`, where `eda_helper/`
sits. It doesn't move the notebook: `eh.open_study("../../practice")` then opens the Study by
its path from the run's folder, two folders up and into `practice`.

You get: `Opened the run run-prepare-orders-1.`, then
`None of this run's 8 steps is done yet`, and the list of the 8.

Done when it prints that; go to step 8.

- If Python says there is no module named `eda_helper`, the Study isn't in the folder that
  holds `eda_helper/`: move the Study's folder into `<work folder>`, or write the path of the
  folder that holds `eda_helper/` in place of `"../.."`, and run the cell again.

### Step 8. Run the Workflow to its first stop

Goal: prepare reads the Raw data and makes its first Proposals.

Action: run the notebook's step 3 cell.

```python
# In run-prepare-orders-1.ipynb, its step 3 cell
run.go()
```

You get: each of the Workflow's steps as it starts, from `Step 1 of 8`, then
`Step 3 of 8: Propose each column's type`, then `the run waits here for your Decision` and 15
Proposals: a type for each of the 14 columns, and `missing:late`, that `N/A` means missing in
`late`. Each shows its id, such as `type:order_date`, the change it proposes, and its
evidence: how many values read as that type, and which didn't. The notebook's list of the
Workflow's steps marks with ◆ each step that waits like this, until every Proposal it makes
has a Decision.

Done when it prints `the run waits here for your Decision`; read the Proposals, then go to
step 9.

- If the cell stops with `Refused` and a message, the message says what to change: change it in
  `run.json` (step 6), run the notebook's step 2 cell, then run this cell again.

### Step 9. Accept the Proposals that need no reason

Goal: a first pass: each Proposal that carries no warning is accepted at once.

Action: run the notebook's step 4 cell.

```python
# In run-prepare-orders-1.ipynb, its step 4 cell
run.accept_all()
```

You get: `Proposals accepted in bulk: 14`, each marked so in the Run file, and under
`Left for you` one Proposal, `type:billing_date`. It carries a warning, so its Decision needs
your reason: every billing date reads both day first and month first, such as 01/02/2024, and
only you can know which is right. The warning ends with the two changes to choose from:
`{"type": "date", "format": "%d/%m/%Y"}` for day first, or
`{"type": "date", "format": "%m/%d/%Y"}` for month first.

Done when it prints that; go to step 10.

- If it lists nothing under `Left for you`, go to step 11.
- If you would rather decide each Proposal yourself, skip this cell and decide each as step 10
  does.

### Step 10. Change a Proposal by hand

Goal: `billing_date` is read day first, with your reason kept in the Run file and shown on the
run's page of findings.

Action: the notebook's step 5 cell reads
`run.decide("<proposal id>", "<answer>", reason="<why, in your own words>")`. Write the
Proposal's id in place of `<proposal id>` and your reason in place of
`<why, in your own words>`, inside their quotes. Write your answer in place of `"<answer>"`,
its quotes included: `"accept"`, `"reject"`, or, as here, the value to use instead of the one
proposed, the day-first change the warning gives. Then run the cell.

```python
# In run-prepare-orders-1.ipynb, its step 5 cell, filled in
run.decide("type:billing_date", {"type": "date", "format": "%d/%m/%Y"}, reason="Billing is on the first of each month, so 01/02/2024 is 1 February.")
```

Two more examples of a Decision, which this run doesn't need:

- `run.decide("drop:currency", "reject", reason="Kept to show the one currency.")` rejects a
  Proposal: the column is kept as it was.
- `run.decide("type:priority", ["Low", "Medium", "High", "Urgent"], reason="Urgent is the highest level.")`
  changes an ordered column's levels.

You get: `Decided type:billing_date: change.` and `No Proposal waits for a Decision now`.

Done when it prints that; go to step 11.

- If it says a Proposal still waits, decide it the same way, by its id, and run the cell again.
- If the cell stops with `Refused`, the message says what to write instead: a Proposal that
  carries a warning needs a reason.

### Step 11. Run the Workflow to its end

Goal: prepare's other steps run, the Split has your Decision, and prepare writes the Clean
dataset.

Action: do these in order.

1. Run the notebook's step 3 cell again.
2. At the first and the second stop, run the notebook's step 4 cell, then its step 3 cell again.
3. At the third stop, `Step 7 of 8`, run the step 4 cell. It leaves the Split for you.
4. Accept the Split, with your reason, in the notebook's step 5 cell, as below.
5. Run the step 3 cell once more.

```python
# In run-prepare-orders-1.ipynb, its step 3 cell, run again at each stop after its step 4 cell
run.go()
```

```python
# In run-prepare-orders-1.ipynb, its step 5 cell, filled in
run.decide("split", "accept", reason="Six small suppliers fall a few rows short of the 100-row floor in one part; close enough for a first look.")
```

```python
# In run-prepare-orders-1.ipynb, its step 3 cell
run.go()
```

You get: three more stops.

- `Step 4 of 8`: a "was missing" column beside `distance_km` and `late`, each with at least 1%
  of its rows missing; `currency` to drop, since it never changes; `supplier` as a column
  to group by, and which suppliers the models keep apart; and `order_id` as the **Unit key**. A
  **Unit** is one thing the data follows, here an order; its Unit key is the identifier that
  names the same Unit in every dataset that tracks it.
- `Step 6 of 8`: new columns, each beside its raw one: `distance_km_log`, the log you asked for
  in `run.json`. The stop doesn't list that one, since your line there has already decided it.
  Prepare proposes no other log, since whether one helps is for a model's score to say, and
  explore finds out. Each date also gets its day of the week, such as `order_date_day_of_week`,
  and its days since the first date, such as `order_date_days_since_first`.
- `Step 7 of 8`: the Split, which states how many rows each part holds. The step 4 cell prints
  `Proposals accepted in bulk: 0` and
  `Skipped, since each carries a warning or a refusal, and left open for your Decision: 1 Proposal.`,
  then `split` under `Left for you`, with its warning. The step 5 cell prints
  `Decided split: accept.`

Then the step 3 cell prints `Wrote the Clean dataset clean-orders-1` and `The run is done`,
with the path of the run's page of findings.

Done when the notebook's step 3 cell prints `The run is done`; go to step 12.

- If the step 4 cell lists another Proposal under `Left for you`, decide it as step 10 does,
  then run the notebook's step 3 cell again.
- If you judge the Split not close enough, change `split.floors` in `run.json` instead of
  accepting it, such as to `{"rows": 70, "units": 5}`, then run the notebook's step 2 cell and
  the step 3 cell again: the Split is drawn again, and the stop shows it.

Why the Split waits for you:

- Its warning is one long sentence. What it says is that 6 suppliers fall short of 100 rows in the
  Validation or Confirmation part, the lowest with 74 rows and the highest with 99.
- The 100 is the Run file's `split.floors`: the rows of each supplier that every part should
  hold. The Split tries to balance its parts by `supplier`, since you accepted
  `grouping:supplier` at the first stop.
- Only you can say whether that is close enough. Here it is: a few small suppliers are a few
  rows short.

Why some steps run again: a step's **Checkpoint** is what it saves of its work, so that a run
carries on after the last step it finished. Steps 1 to 3 each print
`done before, kept from its Checkpoint`. A step runs again when something it reads has changed.
Steps 4 to 7 read your Decisions, so those done so far run again after each stop, in a few
seconds.

### Step 12. Write the Clean dataset as a CSV file

Goal: the Clean dataset as one CSV file, for a tool outside the Toolbox.

Action: the notebook's step 6 cell reads
`eh.to_csv("../<clean dataset>", "<clean dataset>.csv")`. Write the Clean dataset's name,
`clean-orders-1`, in place of both `<clean dataset>`s, keeping the `../` and the `.csv`, and
run it.

```python
# In run-prepare-orders-1.ipynb, its step 6 cell, filled in
eh.to_csv("../clean-orders-1", "clean-orders-1.csv")
```

You get: `clean-orders-1.csv` in the run's folder.

Done when the file is there; go to step 13.

- If you need no CSV file, go to step 13: later runs read the Clean dataset's own folder,
  `practice/clean-orders-1/`, and never the CSV file.
- If the cell stops with `Refused` because the file exists already, write another file name as
  its second argument.

### Step 13. Read what prepare wrote

Goal: you know what prepare read, what it changed, and what each change rests on.

Action: open `practice/run-prepare-orders-1/overview.html` in a browser. The run's
**Report** presents its findings. Each **Topic** answers one question, shown in grey under
its name at the top of its page. The **Report overview** lists them in the "Topic index",
each question in parentheses after its name. The Study's
`practice/overview.html` lists runs instead. Each page has a bar of three **Report views**.
Brief: the findings, with their warnings and where each one's detail is. Decide: how sure
each finding is, the findings grouped by it, each with its number and interval. Evidence:
the whole page, everything, with the tables, graphs and checks behind each finding.

You get: links to completed Topics. Read the warnings first. Follow each claim's
**Citation**, a link to its **Artifact**, the saved table, graph or test result behind it.

- Open "Data quality" for "The Raw data": each source's rows, as read.
- Open "Data preparation" for "Each column".
  Each card shows the column's proposed and decided type, its missing values,
  the values that didn't read, and its Proposals. Cards needing your eye come first.
- The **Types form** ("The Types form"): a short table with one row per column, its type and
  a few example values, made to paste into Copilot in place of rows of data.
- Read "The transforms" there. Open "Population and sampling" for "The Split" and its
  checks.
- Each column's **Lineage**: every step that made it from its Raw data column, each with its
  reason, the Artifact that is its evidence, and the Decision that accepted it.
- Open the **Evidence library**, the reference pages shared across Topics. Read the
  **Run summary** of times and memory and the **Test ledger** ("Test ledger"), the
  list of every test the run made. Under "Methods", find the Statistics guide entries.

Inside the linked `report-…` folder, `packet/` is the run's **Data packet**. It holds
the Artifacts the Report cites and the data behind graphs. For example, open
`packet/table/types-form.csv` in Excel for `table:types-form`. Two files name the software the
run used: `packet/versions.json` lists every version, and `packet/requirements.txt` holds the
library versions in the form `pip` installs.

What else the packet holds is in "The files of a Data packet", after the steps.

Done when you have read each part; go to step 14.

- If the run or its Report warns that a Raw data file changed while the run was under way, start a
  new prepare run: the Clean dataset may mix two versions of the file.
- If a Citation opens nothing, check that the run's overview and its linked `report-…`
  folder are together and that the folder still holds its Data packet.
- If a card says a Proposal is still open, decide it as step 10 does, then run the notebook's
  step 3 cell.

## explore: what goes with order value and lateness

explore reads a Clean dataset and studies each **Target**, a column a run explains or predicts,
on its own, against the **Predictor**s offered for it, each a column offered to explain it. It
writes what relates to each Target, and where its models predict worse than elsewhere.

### Step 14. Start an explore run

Goal: a run of the explore Workflow, with its own folder in the Study.

Action: in `first-steps.ipynb`, run this cell.

```python
# In first-steps.ipynb
run = study.new_run("explore", "order-value")
```

You get: `practice/run-explore-order-value-1/`, holding its `run.json` and its Workflow
notebook, `run-explore-order-value-1.ipynb`.

Done when the folder holds both; go to step 15.

- If Python says `study` isn't defined, the notebook's kernel restarted since step 4: run
  `study = eh.open_study("practice")` after `import eda_helper as eh`, then this cell again.

### Step 15. Write the run's question in the Dashboard

Goal: the Run file names the Clean dataset the run reads, and the question it answers.

The run's **Objective** is the question it answers, with its Targets, the Predictors offered
for each, and any **Declared hypothesis**: a claim about a Target written into the Objective
before the run sees its results. Only a Declared hypothesis can be a primary finding;
everything else the run finds is exploratory. A **Grouping column** is a category column each
of whose values makes one **Segment**, a group of Units analysed apart from the rest: here
`site`, so each site's orders are one Segment. A column may be both: `site` is a Grouping
column and is offered as a Predictor too.

Action: open `practice/dashboard.html`, the Dashboard, in a browser. Under "Open a Run file",
choose `practice/run-explore-order-value-1/run.json`. Then fill in its panels:

- "Objective": in "The question", write the question below. Click "Add a Target"; write
  `order_value` in "Target", and in "Predictors offered" the seven Predictors below, one per
  line. Click "Add a Target" again; write `late`, whether the order arrived late (`yes` or
  `no`), in "Target", and in "Predictors offered" its five Predictors in the block below.
  Click "Add a hypothesis"; write `order_value` in "Target", `priority` in "Predictors it
  names", and the claim below in "Claim". Leave "Direction" at `two-sided`, which tests for a
  difference either way.
- "Inputs": in "Clean datasets", write `clean-orders-1`.
- "Columns": in "Grouping columns", write `site`.

Once saved and applied, the Run file holds these values:

```json
{
  "objective": {
    "question": "What goes with order value and with lateness, and where do models miss?",
    "targets": [
      {"target": "order_value", "predictors": ["site", "channel", "priority", "items", "distance_km", "travel_minutes", "fuel_cost"], "notes": ""},
      {"target": "late", "predictors": ["site", "channel", "priority", "items", "distance_km_log"], "notes": ""}
    ],
    "hypotheses": [{"target": "order_value", "predictors": ["priority"], "claim": "Orders of higher priority are worth more.", "direction": "two-sided", "notes": ""}]
  },
  "inputs": {"clean_datasets": ["clean-orders-1"]},
  "columns": {"grouping_columns": ["site"]}
}
```

Then click "Save run.edit.json". Your browser saves `run.edit.json` in its downloads folder:
move it into `practice/run-explore-order-value-1/`.

You get: `run.edit.json` in the run's folder, beside `run.json`, which is still as it was.

Done when `run.edit.json` is in the run's folder; go to step 16.

- If the browser saved it as `run.edit (1).json`, an earlier one was in downloads: rename it
  `run.edit.json` as you move it.
- If you would rather use a text editor, write the same values into `run.json` as step 6 does,
  and in step 16 run the notebook's step 2 cell as it is written.

Why these values:

- `late` is offered one distance column, `distance_km_log`, the log of `distance_km` that
  you asked for in step 6. `order_value` is offered `distance_km`, `travel_minutes` and
  `fuel_cost`, which say nearly the same thing. So the run shows one Target whose overlapping
  Predictors it prunes, and one with nothing to prune.
- `priority` has three levels, so its claim is tested with Welch's ANOVA, which tests whether the
  levels' mean order values differ at all and has no one-way form. The Report shows the
  direction by the largest gap between two levels' means: on this run High's mean is above
  Low's by about 96 (95% interval about 86 to 107). That gap is one pair, not the order of all
  three levels: where Medium sits is not tested by it.

### Step 16. Apply the edit

Goal: the Run file holds the edit you saved from the Dashboard.

Action: in Jupyter, open `practice/run-explore-order-value-1/run-explore-order-value-1.ipynb`.
In the notebook's step 2 cell, delete the `# ` at the start of the last line, then run the cell.

```python
# In run-explore-order-value-1.ipynb, its step 2 cell, with the # deleted from its last line
import sys

# Let Python find the Toolbox, eda_helper/, two folders up from this notebook.
# The Study is opened by its path from here; Python keeps working from this
# notebook's folder.
sys.path.insert(0, "../..")
import eda_helper as eh

study = eh.open_study("../../practice")
run = study.open_run("run-explore-order-value-1")
run.apply_edit("run.edit.json")
```

You get: `run.edit.json changes the Run file so:`, each change section by section, then
`Applied.` The Run file as it was is kept in the run's `history/` folder.

Done when it prints `Applied.`; put the `# ` back at the start of the last line, so the same
edit isn't applied twice, and go to step 17.

- If it says `run.json` has changed since the Dashboard opened it, open `run.json` in a text
  editor. If it already holds the values step 15 shows, this cell applied the edit before, and
  it is applied already: put the `# ` back, and go to step 17.
- If it says `run.json` has changed since the Dashboard opened it, and `run.json` doesn't hold
  the values step 15 shows, open `run.json` in the Dashboard again, redo the edit, save and
  move it, and run the cell again.
- If it prints `run.edit.json changes nothing in the Run file`, the edit was saved with none of
  your changes in it: redo the edit as step 15 says, save and move it, and run the cell again.

### Step 17. Run explore to its first stop

Goal: explore says what it will make, for your Decision, before any of it runs.

Action: run the notebook's step 3 cell.

```python
# In run-explore-order-value-1.ipynb, its step 3 cell
run.go()
```

You get: one Proposal, `run-plan`, the run's **Run plan**: the list of what the run will make,
by Target, Grouping column and **Period** (a span of time whose Predictors are distributed
differently from the spans beside it, which the periods Workflow finds), with the checks on
each column's role. It comes after `Step 1 of 9: Propose the Run plan`. It is one long
paragraph, and three of its sentences matter here:

- `The checks of each column's role found no problem.` You can accept it.
- Its estimate, under a minute here, counts 3 of the run's 9 steps. Fitting the models, which
  takes most of the time, isn't among them: step 19 says how long the whole run takes.
- It says that when each Predictor became known is "not known". That is no fault: nobody has said
  yet. Leave it so here. With your own data, name in `columns.known_times` when each was
  known, since a value recorded after the outcome can give the answer away.

Done when it prints `the run waits here for your Decision`; go to step 18.

- If the Run plan warns about a column, such as a category with one level over 95% of its rows,
  accept it with your reason as step 10 does, or change the Run file and run the notebook's step
  2 cell.
- If it refuses a column's role, such as an identifier as a Grouping column, change the Run
  file (step 15), run the notebook's step 2 cell, then this cell again.

### Step 18. Accept the Run plan

Goal: the Run plan has its Decision, so the rest of explore can run.

Action: run the notebook's step 4 cell.

```python
# In run-explore-order-value-1.ipynb, its step 4 cell
run.accept_all()
```

You get: `Proposals accepted in bulk: 1`.

Done when it prints that; go to step 19.

- If it lists the Run plan under `Left for you`, it carries a warning: accept it with your
  reason as step 10 does.

### Step 19. Run explore to its end

Goal: explore tests, models and searches the Clean dataset for each Target.

Action: do these in order.

1. Run the notebook's step 3 cell, and leave it running.
2. When it stops, run the notebook's step 4 cell, then its step 3 cell again.
3. Do the same at the next stop. There are two, at steps 6 and 7.

**It takes over an hour on this example.** On the computer this page was checked on, it took about
75 minutes: 1 minute to the first stop, 26 more to the second, and 48 from there to the end. A
slower computer takes longer. With twice the rows, expect up to about twice the time. While it
works, it prints a line for each model it fits. If you have to stop it, run the step 3 cell again
later: it carries on after the last step it finished.

```python
# In run-explore-order-value-1.ipynb, its step 3 cell, run again at each stop after its step 4 cell
run.go()
```

You get: the Workflow's steps 2 to 9 in turn, each run for `order_value`, then for `late`. The two
stops are:

- `Step 6 of 9: Measure how much the Predictors overlap`, with one Proposal: drop `distance_km`
  and `fuel_cost`, and keep `travel_minutes`.
- `Step 7 of 9: Fit the models`, with 29 Proposals. Each one's name starts with its kind:

  | Kind | What it adds | `order_value` | `late` |
  |---|---|---|---|
  | `feature:` | a new Predictor made from one offered, such as bins of `items` | 8 | 5 |
  | `interaction:` | an **Interaction feature**, a Predictor made from two together, such as `items` with `priority` | 8 | 3 |
  | `model:` | a model beyond those a run always fits | 5 | 0 |

  The step 4 cell prints `Proposals accepted in bulk: 29`. When you run the step 3 cell again,
  step 7 runs again and fits them too.

Only then do steps 8 and 9 run: the Segments, and the chosen models scored once on the
Confirmation part. Then `The run is done`.

Done when the notebook's step 3 cell prints `The run is done`; go to step 20.

- If your count isn't 29, carry on: that is expected, not an error. Each check compares a result
  with a cutoff, and a result near it can fall on the other side with other library versions or on
  another computer. The 29 is what the run made with each library at the version
  `requirements.txt` gives. The numbers in steps 20 and 21 can then differ a little too.
- If you see `model:late:random_forest`, that is one of these: accept it with the others. Step 21
  says how to read it.
- If the notebook's step 4 cell lists a Proposal under `Left for you`, decide it as step 10
  does, then run the notebook's step 3 cell again.

Why it proposes these:

- **The drop** goes by the variance inflation factor (VIF): the number of times the overlap
  between Predictors multiplies the variance of each one's estimated effect. `late` is offered
  one distance column, so nothing is dropped for it.
- `model:order_value:gamma_regression` and `model:order_value:log_ols`: the misses of OLS, the
  straight-line model for `order_value`, grow with order value.
- `model:order_value:robust_regression`: a few large misses pull OLS.
- `model:order_value:elastic_net`: the Predictor list has at least 20 terms. A number Predictor is
  one term, and a category one for each level after the first.
- `model:order_value:random_forest`: on Validation, gradient boosting's interval for skill against
  the baseline lies above OLS's. The random forest checks whether another tree model also
  improves on OLS.
- For `late`, gradient boosting's interval overlaps that of Logit, a straight line on the
  log-odds that an order is late. So no more models are proposed for it.

### Step 20. Read explore's Report

Goal: you know what relates to order value and to lateness, how sure each finding is, and
where the models miss.

Action: open `practice/run-explore-order-value-1/overview.html` in a browser.
Read any warnings before using the findings. If an earlier Report exposed held-out
results, check whether they guided your choices. If they did, confirm on fresh data.
If the history is unknown, independence is uncertain.

You get: a "Topic index" of Topics by name. Follow each Topic for both `order_value` and
`late`. If a Topic has no link, read its status. Missing evidence leaves its question
open.

- Open "Data quality" for "The Run plan".
- Open "Patterns and relationships" for "Predictors ranked by effect size" and
  "Collinearity". Read effects in the Target's own units first.
- Open "Feature engineering" for "Features and pruning".
- Open "Model selection" for "Candidate comparison".
  Open "Model evaluation" for "Validation performance".
- **Model checks** is the Topic on whether the model's statistical assumptions hold. Open
  "Model checks"; its one section is called "Model checks" too.
- A **Lead** points to a Segment to investigate. The **Leaderboard** on Validation
  ranks models by how well they predict there. Explore makes Segment
  tables for the top five on each ranking, or all ranked models if fewer.
  A shared gap requires at least two models with tables, each missing by
  measurably more there than overall. A separate check can give a Lead if
  adding interactions measurably reduces one model's median miss there and
  closes at least half the gap with its overall median miss.
  **Segments where models miss** is the Topic that shows the Segments the run found and the
  Leads among them. Open it for "Segments" and "Leads".
- Open "Confirmation" for "The Confirmation part": in the page's Contents, follow
  "order_value — The Confirmation part". The heading there gives the picked model's score, such as
  a median error of 49.66.
  **Checked on Confirmation** tells you which rows the Toolbox used to score
  the model. If the run picked the model after comparing results, treat its
  score as exploratory. Read the separate test of a Declared hypothesis for
  a question you specified in advance.

Read "Leads" closely:

- Each Lead points to something the data may not measure, to follow up outside the Toolbox. None
  says that a model is broken.
- A Lead from the shared gap opens "Lead that didn't pass every check". With two years of data, as
  here, every one of them does: whether a Lead's extra miss persists into later data is tested only
  with three years or more. The Data packet's tables call the same Leads "Partial Lead".
- A Lead from the separate check of interactions opens "Lead for" and the Segment. It carries no
  such mark, and that doesn't make it surer: read how close its interval comes to 0.
- Several of `order_value`'s Leads name the site `harbour`, where the example hides something no
  column holds. The Data packet holds them in `packet/table/leads-order_value.csv`, each with its
  90th-percentile miss there and overall.
- Compare them with `late`'s Leads, in `packet/table/leads-late.csv`. There the miss is only
  a little larger than overall, while at `harbour` it reaches several times the overall miss.
  Both kinds passed the same checks, so read the two misses side by side before you follow
  a Lead up: a small gap is a weaker reason to look.

Done when you have read each part; go to step 21.

- If a method's name is new to you, follow its link to its entry in the Statistics guide.
- If a number puzzles you, open its Citation: the Artifact holds the number with its n.

### Step 21. Read the models you accepted

Goal: you know why each additional model and Predictor was proposed, and how each model
scored beside the straight-line model: OLS for `order_value`, Logit for `late`.

Action: find the Proposals from step 19's second stop. Read "Features and pruning"
for new Predictors and Interaction features and "Model checks" for models.
Compare scores against the straight-line model in "Validation performance".

You get: each Proposal with its evidence and its Decision, `Accepted in bulk`, and each model
scored beside OLS or Logit. The Workflow's step 7 waits for these Decisions, so every model
was chosen before the Confirmation part was opened: it was opened once for each Target, and
no choice was made after seeing its scores.

In "Model checks" for `late`, the check for `random_forest` reads `not proposed`: gradient
boosting's skill against the baseline is 0.079 (95% interval 0.066 to 0.092) and Logit's is 0.062
(0.051 to 0.071), so the two intervals overlap. `packet/table/model-checks-late.csv` holds these
numbers. The run then fits no random forest for `late`.

Done when you have read each model's evidence and scores; go to step 22.

- If you accepted `model:late:random_forest` at step 19, it stays fitted and scored. When step 7 ran
  again with your new Predictors, the two intervals can have come to overlap: the Proposal then
  stays beside the check, with its first evidence and the line
  `The step that made this Proposal ran again`. To take the model back, run
  `run.decide("model:late:random_forest", "reject", reason="...")` with your reason, then the
  notebook's step 3 cell, which runs step 7 again without it.
- If you would rather not fit a proposed model, decide it at the `Step 7 of 9` stop before
  running the step 4 cell, which then accepts the others, such as
  `run.decide("model:order_value:gamma_regression", "reject", reason="OLS and the robust model are enough for this question.")`.
- If you want such a model from the start of a later run, name it in that run's `suite.add`,
  such as `["gamma_regression"]`, before its first `run.go()`.

## After the tutorial

### Step 22. Find the Statistics guide

Goal: you can open the page that explains each method a Report uses.

Action: in `first-steps.ipynb`, run this cell, then open the file it names in a browser.

```python
# In first-steps.ipynb
eh.guide()
```

You get: the path of `eda_helper/guide.html`. Each entry says what the method is, when the
Toolbox runs or proposes it, what it assumes and how the Toolbox checks, how to read its effect
size, and what it can't tell you, with a worked example.

Done when the guide is open; go to step 23.

- If you want one entry, open it from a Report: each method a Report uses links its entry.

### Step 23. Start a Study of your own

Goal: a Study for your own business problem, beside `eda_helper/`.

Action: in `first-steps.ipynb`, run this cell, with a short name of your own for the Study.

```python
# In first-steps.ipynb
study = eh.new_study("q3-review")
```

You get: `q3-review/`, beside `practice/`, with an empty `q3-review/raw/` folder, and its own
`cleaning/` folder and Dashboard.

Done when the folder is there; copy your Raw data files into `q3-review/raw/`, then follow
steps 5 to 21 with your own names. That was the last step: go to the self-check, at the end of
this page. The sections before it are for when you need them.

- If a column needs a fix no Proposal offers, such as its own mark for a missing value, write a
  Cleaning script from `q3-review/cleaning/cleaning_template.py`: its text says how to write
  and name one, and to name it in the Run file's `cleaning_scripts`.
- If you want help writing a Run file, a Cleaning script or a Decision, load
  `copilot/00-start-here.md` into a new Copilot chat: it says which other Copilot file to load
  for each task.

## The other Workflows, in brief

Each starts as steps 14 to 16 do, with `study.new_run`, and its Workflow notebook's text says
what to write in its Run file. Each reads a Clean dataset, named in `inputs.clean_datasets`. On the
example's 50,000 orders, the steps of each took under 3 minutes.

- **describe** shows each column's distribution and which columns go together, with nothing to
  predict. Name your category columns in `columns.grouping_columns`, and a date column in
  `columns.period_columns` for a chart of each column week by week; both can stay empty. Start
  one with `study.new_run("describe", "orders")`.
- **experiment** measures how much each **Factor** changes a Target. A Factor is a column that was
  set at random, such as which pick list each picker was given. Name the Factors in
  `experiment.factors`, and write at least one Declared hypothesis: the run stops without one.
  The example holds no experiment, so use this one with data of your own. Start one with
  `study.new_run("experiment", "pick-list-trial")`.
- **forecast** forecasts a weekly total, mean or count some weeks ahead, with intervals. Name the
  date column in `forecast.date`, and in `forecast.measures` what to forecast, such as
  `[{"measure": "order_value", "how": "sum"}]`. `forecast.group`, such as `"site"`, gives one
  forecast for each site, and `forecast.horizon` says how many weeks. Start one with
  `study.new_run("forecast", "site-values")`.
- **periods** finds Periods, spans of time that differ from the spans beside them, such as the
  weeks after a staffing change; your data may have none. It
  reads a dated Clean dataset, named in `inputs.clean_datasets`, along the date column in
  `columns.period_columns`, such as `["order_date"]`. It tests each Period it finds against
  shuffled weeks or on a held-out year. A **Derived set** is a versioned set of columns a run
  made from a Clean dataset, row for row, which later runs read beside it. A periods run
  writes a **Period set**, the Derived set holding its Period column, only when it keeps a
  Period, which the example may not: a Period it keeps, one that passes its test, is proposed
  as a Period column, and
  the Period set is written once you accept it. Start one with
  `study.new_run("periods", "busy-weeks")`.
- **effects** reads a **Causal graph**: a drawing of which business quantities you believe
  affect which, each quantity a **Node**, with the Clean datasets attached to the Nodes they
  measure. It estimates how much each Node, such as staff on shift, changes the Target measured
  at the graph's last Node, and states every estimate as true only "if the drawn graph is
  right". On the example: run prepare on `staffing-1.csv` and `staffing-2.csv`, named together
  in `inputs.raw_data_sources`, which writes `clean-staffing-1`; draw the graph in the
  Dashboard's Causal graph panel, Nodes left to right in time order, each with its Clean
  dataset and its Unit key, `order_id`, so each order takes its own site's staff; your browser
  saves `causal-graph-1.json` in its downloads folder, which you move
  into the Study's folder, `practice/`; then name it in the effects run's
  `inputs.causal_graphs`. Start one with `study.new_run("effects", "staffing")`.

## Predict new rows

An explore run writes a **predicting script** for each model whose weights it saves: a Python file
that predicts new rows with that model and never fits it again. It doesn't need the Toolbox, only
Python and the libraries of step 3.

1. Save the new rows as a CSV file in UTF-8, with the column names of your Raw data, such as
   `new-orders.csv`, in the run's `packet/` folder. The Target's column isn't needed.
2. Open a terminal in that folder, and run the script of the model you want. Each is named by its
   model's number, which the Report shows beside the model's name. This one is for model 7;
   `packet/README.md` gives the command for the models your run picked.

   ```text
   python predict/model-7-predict.py new-orders.csv predictions.csv
   ```

3. Open the file it wrote, here `predictions.csv`. It holds your rows, each with its prediction
   and, for a number, a 90% interval.
4. Filter on `outside_training`. Where it says `yes`, the row holds a value that the Training rows
   didn't, and the interval was never checked on such rows: don't rely on it there.
5. Read `check_this_row`, which says what to know about a row, such as why it has no prediction.

- If you want to predict in the run's notebook with the Toolbox, a model has a command too:
  `run.model("<Target>", "<model>").predict("packet/new-orders.csv")`. It takes fewer models than
  the scripts do: only one whose Predictors the Leaderboard calls full or pruned, and none that
  reads a mean over a group, such as the mean of `items` at each site. It refuses those with
  `This model reads group aggregates`. Nearly every model of the example is one, since step 19
  accepted those means, so use the scripts there.
- If you want to run a script away from its Study, read "Where to run it" in `packet/README.md`
  first: it says which files to take along.

## Check a run's numbers without the Toolbox

A **Replay script** is a Python file that makes a run's numbers again, without the Toolbox, and
compares them with the published ones. The Toolbox writes it and never runs it, so running one is a
check of your own. Every Workflow but prepare writes them, in `packet/replay/`: explore one for each
model, effects one for each Target, and the others one for the run.

1. Open a terminal in the run's `packet/` folder, and run a script, such as this one for
   explore's model 7:

   ```text
   python replay/model-7.py
   ```

2. Read its last line. `matches` alone means that every number it checks is the published one, to
   within rounding. `Not reproduced` means that it couldn't go on, and says what is missing.
   Otherwise the line says what differs.

## See what the run decided, and why

Each Report has a page called **How this run decided**. Open it from the "Topic index". It shows the
**Run log**, one row for each decision the run logs, yours and the Toolbox's:

- First comes the model picked for each Target, then what was left out, each with who decided and
  why. "By the person" covers what your Run file settled too, such as a column you didn't offer.
- Under them is every decision. Filter them by action, Target, model, column or who decided.
- A row marked "choice withdrawn" comes from a step that ran again, as step 7 does here. The later
  rows say what stands now.

The same rows are in `packet/run-log.csv`, and `packet/run-log-actions.csv` says what each kind of
row means. For an explore run the file also has what the page leaves out: a row for each model tried
and for each step of the search. It holds no row of your data, but can hold a category's levels: read it before you share it.

## Write notes on a page

- To note something as you read, choose "Notes" at the bottom right of any page of a Report, then
  select text or pick a heading, graph or table. This is a **Reader note**: it stays in your
  browser and never changes the Report. Use "Save to file" to keep it: clearing the browser's data
  deletes notes you haven't saved. Someone else can open that file on their copy of the Report.
- To put your words in the Report itself, write an **Analyst note**: text below an existing heading
  in the run's `notes.md`. Keep the heading intact. Run `run.go()` to publish it, and check that
  your words appear beside the finding.

## Choose what to run, read and share

- For a new run, choose the work in the Run file before step 3 of its notebook.
  Keep `analysis.explore` at `"full"` for models or choose `"eda"` for Training
  relationships alone. Keep `analysis.describe` at `"training"` for future testing.
  Choose `"whole_population"` for a description of all eligible rows only if you
  accept potential exposure of Validation and Confirmation findings.
- To limit pages, find the Topic keys in the Dashboard's Report section.
  Set `report.topics` to the keys you want, such as `["eda"]`. This leaves
  the analysis unchanged. To limit sharing, set `report.export_topics` separately
  to published keys. Each defaults to `null` for all available Topics.
  An empty `report.topics` list publishes no Topic pages. An empty
  `report.export_topics` list is refused: name at least one Topic to export.
  Apply Dashboard edits as in step 16 and check `run.json`.
- To edit elsewhere, take the **Take-away Dashboard**, the run's own Dashboard
  with its inputs embedded, such as `dashboard-run-explore-order-value-1.html`.
  Bring back the saved edit and apply it as in step 16.
- To keep the current publication before revising it, save a **Report snapshot**,
  a named copy with notes and evidence. In the run's notebook, use
  `run.snapshot_report("baseline")` with a fresh name. Open the returned overview.
- To share the published selection, use `run.export_topics("review-copy")` with a
  new destination. Open the returned overview. Check the selected questions,
  warnings, notes and linked evidence for sensitive details before sending the
  **whole folder**. The Data packet alone lacks the pages that explain the results.
- To read an older run in the current layout, use `run.rebuild_report()` and
  open the returned overview. This uses saved results and current notes. If results
  are incompatible, keep reading the original. Snapshots and Topic exports need
  the original published overview and the pages and evidence it points to.
  If the original Report consists of a single HTML file, neither action is
  available, even after a rebuild.

## The files of a Data packet

The Data packet of each run is its `packet/` folder. `packet/README.md` says how to read it.

- `packet/trace.json` gives each packet file's **hash**, a fingerprint that changes if one byte
  does. Compare a file's hash with the saved one to check that it is the file the run read or
  wrote. `files` names the step that made each file (`report` for a file written with the
  Report). Under `steps`, `given` lists what each step was given, which can be more than it used.
  `raw_data` holds each Raw data file's hash, for prepare as it was when the Clean dataset was
  last read from it.
- To follow a file back, look it up in `files`, then look up its step in `steps`, and so on. For
  example, prepare's `table/types-form.csv` was made by `type_proposals`; that step was given
  `raw/orders.zip`; and `raw_data` holds the hash of `raw/orders.zip`.
- `packet/rows.csv` gives each row's Raw data source, its number there and its Split part. The
  number counts from 0 at the first row under the header, and in a folder or zip of CSV files it
  runs on from file to file, in name order.
- `packet/cleaning/` holds each Cleaning script that prepare ran, as it ran.

A Replay script reads more columns of `packet/rows.csv`:

- An explore run's `models_read:order_value` says which rows that Target's models read. True means
  the models were fitted on the row or scored on it. False means the Split left the row out, or
  the row lacks a value the models need. A model fitted from a graph you drew can read other
  rows, so it has a column of its own: `models_read:order_value:bayesian_network`.
- If prepare kept exact copies of a row and a feature is learned from other Units' rows, such as a
  category's mean Target, `split_unit:order_value` numbers each row's Unit, the same for a row
  and its copies.
- A describe run that read a capability numbers each row's Unit too, in `split_units`.
- If a run reads several Clean datasets, `rows.csv` holds the rows of all of them, with a
  `clean_dataset` column that names each row's, and `packet/cleaning/` has a folder for each.

## Only if you were given a runtime profile

You need none to use the Toolbox. A sweep is every Workflow run one after another on the same data.
A runtime profile is a JSON file with the times of an earlier sweep, the baseline, and it lets you
estimate how long another would take. Only whoever prepares the Toolbox release can make one. Copy
it next to the `eda_helper` folder. Check the profile's `settings` for each run before comparing
it with your planned sweep. Give the preview the proposed number of Raw orders and Raw columns.

Run `python -m eda_helper.runtime_growth runtime-profile.json --rows 20000 --columns 40`
in a terminal.

Each Workflow's multiple compares it with the same Workflow at the baseline. The sweep
total compares the Workflows run one after another. The synthetic profile's Prepare row
includes both orders and staffing. A total of 1.5 times the baseline means about half as
much time again on the same environment. Save the profile with the output when sharing an
estimate.

Measured row counts give observed ratios. Between measurements, the preview estimates
growth from the neighboring sizes. Beyond them, the estimate extends the nearest measured
trend. Compare like settings and data shapes. New Predictors, model families, resamples,
data distributions or a change in model sampling can change the trend.

## Self-check

- The first line of `eda_helper/version.txt` names the same version as the top of this page.
- `import eda_helper as eh`, as the first cell of `first-steps.ipynb`, finishes with no error
  and no warning.
- numpy, pandas, scipy, statsmodels and scikit-learn each print the version `requirements.txt`
  gives for it, or a newer one.
- `<work folder>` holds `eda_helper/`, `first-steps.ipynb` and `practice/` side by side.
- `practice/clean-orders-1/` is there, and the notebook's step 3 cell of each run last printed
  `The run is done`.
- In prepare's `run.json`, each Proposal in `proposals` has a Decision in `decisions`, and the
  Decisions on `type:billing_date` and `split` hold your reasons. In explore's, each has one,
  the five model Proposals of step 19 among them.
- Each run's `overview.html` opens in a browser and a Citation opens the evidence
  in the linked Data packet.
- The notebook's step 2 cell of the explore run's Workflow notebook has the `# ` back at the
  start of its last line.
