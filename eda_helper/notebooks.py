"""The Workflow notebooks, written from code: `new_run` writes each run's notebook into the
run's folder from its Workflow's own definition (`workflows.py`), so no notebook file ships in
the Toolbox and nothing can drift.

A notebook is the plain JSON Jupyter reads (nbformat 4), its cells not yet run. Its code cells
call only the eleven public names, but for one line in the first cell that lets Python find the
Toolbox two folders up from the run's folder: `open_study`, `open_run`, which prints how far
the run got, `apply_edit` for an edit saved from the Dashboard; then `go`, `accept_all`
and `decide`, and for prepare `to_csv`. Its text cells are written to
`docs/agents/instruction-rules.md`: the words it uses, defined where first used; steps, each
with its goal, its action and when it is done; if/then rules quoting what the Toolbox prints;
what the run writes; and a self-check to close. A placeholder in angle brackets, such as
`<proposal id>`, is what the person writes in.
"""

from __future__ import annotations

import json
import re

from .forecasting import TOP_LEVELS
from .steps_prepare import WHY_NO_TRANSFORM
from .wording import count_of
from .workflows import REPORT_TITLE, UNUSUAL_ROWS_AND_DRIFT_NOTE, WORKFLOWS, Workflow

# The edit the Dashboard saves, as the first cell applies it once moved into the run's folder.
EDIT_FILE = "run.edit.json"
# What the person writes in, in the cells of step 5 (decide) and of prepare's step 6 (to_csv).
PROPOSAL_ID = "<proposal id>"
ANSWER = "<answer>"
REASON = "<why, in your own words>"
CLEAN_DATASET = "<clean dataset>"
# What the Toolbox prints that the if/then rules quote, each printed on a prepare run of the
# example Study; and the rest they quote, which a test finds in the Toolbox's own text.
RUN_IS_DONE = "The run is done"
RUN_WAITS = "the run waits here for your Decision"
QUOTED_PRINTS = ("Opened the run", "Applied.", RUN_IS_DONE, RUN_WAITS, "Left for you",
                 "Decided", "No Proposal waits for a Decision now", "Wrote the Clean dataset")
OTHER_QUOTED = ("has changed since the Dashboard opened it", "Not accepted",
                "The Run plan was rejected", "changes nothing in the Run file",
                "Wrote the Derived set")

# The words a notebook uses, each defined as `CONTEXT.md` defines it, in an order where each
# definition uses only words defined before it. A notebook lists those its text uses.
WORDS = {
    "Toolbox": "the folder of Python pasted onto this computer, `eda_helper/`, which this "
               "notebook imports as `eh`.",
    "Study": "the folder for one business problem, `{study}`, one folder up from this run's "
             "folder. It holds your data and a folder for each run.",
    "Workflow": "an ordered list of steps that takes its start materials to one end goal. "
                "There are seven: prepare, explore, effects, periods, **describe**, "
                "**experiment** and **forecast**. This run's is {workflow}.",
    "Workflow notebook": "this notebook, which the Study's `new_run` wrote into this run's "
                         "folder. You run the run from it.",
    "Raw data": "your data as it left the database, every value a string, in CSV files or "
                "zips of them, in the Study's `raw/` folder. Each file, zip or folder of CSV "
                "files there is one Raw data source.",
    "Proposal": "a change the Toolbox offers, with the evidence for it, such as a column's "
                "type, a column to drop or a new column made from a date.",
    "Decision": "your answer to a Proposal: accept it, change it to another value, or reject "
                "it, with your reason. **Nothing changes your data until a Decision accepts "
                "or changes a Proposal.**",
    "Cleaning script": "a short Python file you write from the template in the Study's "
                       "`cleaning/` folder, `cleaning_template.py`, to fix what no Proposal "
                       "can in one Raw data source, such as its own mark for a missing value. "
                       "The template's steps say how to write and name one.",
    "Clean dataset": "the typed, cleaned data a prepare run writes into the Study, "
                     "`clean-<name>-<n>/`, with the record of every Decision that made it. "
                     "Every other Workflow reads one.",
    "Split": "the three parts a Clean dataset is divided into: the Training part, which "
             "models are fitted on; the Validation part, which they are judged on; and the "
             "Confirmation part, opened once, to confirm.",
    "Target": "a column a run explains or predicts. Each Target is analysed on its own.",
    "Predictor": "a column offered to explain a Target.",
    "Objective": "the question a run answers, with its Targets and the Predictors offered "
                 "for each.",
    "Run file": "`run.json` in this run's folder: the one file that holds everything about "
                "this run, from the data it reads to your Decisions.",
    "Declared hypothesis": "a claim about a Target that you write in the Run file before the "
                           "run sees its results. Only these can be primary findings; "
                           "everything else a run finds is exploratory.",
    "Factor": "a column the experiment set at random, such as which pick list each picker "
              "was given, so its groups are expected to differ only by chance in everything "
              "else.",
    "Dashboard": "`dashboard.html` in the Study's folder: a page you open in a browser to "
                 "edit a Run file and answer Proposals. It saves your edit as a file, "
                 f"`{EDIT_FILE}`, for this notebook to apply; it runs nothing itself.",
    "Unit": "one thing followed through the data, such as an order or a shipment.",
    "Unit key": "the column that names the same Unit in every dataset that tracks it, such "
                "as `order_id`.",
    "Segment": "a group of Units analysed apart from the rest.",
    "Grouping column": "a category column the Run file names, such as `site`, each of whose "
                       "values makes one Segment: all the orders of one site, say.",
    "Lead": "a Segment to investigate outside the Toolbox. A shared gap means every model "
            "with a Segment table misses by measurably more there than overall. In explore "
            "these are the first five models in each Validation ranking, or all if fewer. "
            "A shared gap needs at least two models. Explore can also flag an interaction "
            "Lead without a shared gap. Adding interactions reduces one model's median miss "
            "there and closes at least half its gap with the overall median miss.",
    "Period": "a span of time whose Predictors are distributed differently from the spans "
              "beside it.",
    "Derived set": "columns a run made from a Clean dataset, row for row, such as a Period "
                   "column, kept in the Study for later runs to read beside it.",
    "Causal graph": "a drawing, made in the Dashboard, of which business quantities you "
                    "believe affect which, with the Clean datasets that measure them, kept "
                    "in the Study's folder as `causal-graph-<n>.json`.",
    "Node": "one business quantity in a Causal graph, such as staff on shift.",
    "Run plan": "the list of what this run will make, by Target, Grouping column and "
                "Period, with a check of each column's use, for your Decision before any of "
                "it runs.",
    "Checkpoint": "what a step saves of its work in this run's folder, so a run that stops "
                  "carries on after the last step it finished.",
    "Artifact": "a file the run writes that holds one result: a table, a graph or a test's "
                "result.",
    "Report": "the findings the run writes once every step is done. Each claim cites "
              "the Artifact behind it.",
    "Data packet": "the folder that holds every Artifact the Report cites.",
    "Topic": "a part of the Report that answers one question and includes its evidence.",
}
# The other names a word's definition explains: the word is listed wherever one is used.
ALSO_NAMED = {"Split": ("Training part", "Validation part", "Confirmation part")}

# What each Workflow's Run file needs before its first `run.go()`, each with its examples.
QUESTION = ('- `objective.question`: the question this run answers, in your words, such as '
            '`"{question}"`.')
GROUPING = ('- `columns.grouping_columns`: each Grouping column, such as `["site"]`; `[]` '
            "for none.")
RUN_FILE_LINES = {
    "prepare": [
        '- `inputs.raw_data_sources`: each Raw data source in the Study\'s `raw/` folder, by '
        'its name. One source: `["orders.zip"]`. Two with the same columns, stacked into one '
        'Clean dataset: `["orders-2024.csv", "orders-2025.csv"]`.',
        '- `split.date_column`: the column of dates the Split keeps in time order, such as '
        '`"order_date"`; `null` when the data has no dates.',
        '- `cleaning_scripts`: the Cleaning script of each Raw data source that needs one, '
        'from the Study\'s `cleaning/` folder, such as `["orders-1.py"]`; `[]` when none '
        "does.",
    ],
    "explore": [
        QUESTION.format(question="What goes with late orders?"),
        '- `objective.targets`: each Target with the Predictors offered for it. One Target: '
        '`[{"target": "late", "predictors": ["site", "items"], "notes": ""}]`. A second is '
        'another entry, such as `{"target": "order_value", "predictors": ["site", '
        '"channel"], "notes": ""}`.',
        '- `inputs.clean_datasets`: the Clean dataset a prepare run wrote, such as '
        '`["clean-orders-1"]`.',
        GROUPING,
        '- `objective.hypotheses`: each Declared hypothesis, such as `[{"target": "late", '
        '"predictors": ["distance_km"], "claim": "Longer trips are late more often.", '
        '"notes": ""}]`; `[]` for none.',
        '- `suite.search`: `"default"` asks for a search that tries and scores model choices '
        'on the Validation part. `"off"` asks for only the plain fit, using the Run file '
        'and accepted Proposals. Give `suite.budget` in minutes, such as `"90 minutes"`, '
        'or use `null` for the default. The search spends this allowance on work to try. '
        'The amount sets no clock deadline.',
        '- `suite.rounds`: how much the search checks and rules out. `"gate"` only '
        'checks whether two simple models show evidence of predicting each Target. Where they '
        'don\'t, the Report warns that the evidence was weak, and the search runs anyway. '
        '`"one"`, the default, also drops each model not shown to beat the baseline. '
        '`"shrink"` also takes the Predictors no kept model was shown to need '
        'out of the lists and searches again. `"off"` does none of these. '
        'Successive halving\'s halving rounds are separate.',
        '- `objective.costs`: give the costs of decisions for a class Target, by actual '
        'class and then by decided class. Example: `{"units": "$", "late": {"yes": '
        '{"no": 400}, "no": {"yes": 50}}}`. Deciding no when an order is actually late '
        'costs $400. Enter a gain as a negative cost. A missing cell costs 0.',
    ],
    "effects": [
        QUESTION.format(question="How much do items and staff change delivery days?"),
        '- `objective.targets`: the Target, a column of the last Node, the one each Causal '
        'graph ends at, with the Predictors offered for it, such as `[{"target": '
        '"delivery_days", "predictors": ["items", "staff"], "notes": ""}]`.',
        '- `inputs.causal_graphs`: each Causal graph to compare, by its version, such as '
        '`["causal-graph-1"]`, or two side by side: `["causal-graph-1", "causal-graph-2"]`. '
        "Draw each in the Dashboard's Causal graph panel: place its Nodes left to right in "
        "time order, attach each Node's Clean dataset and columns, and its Unit key where "
        "the dataset has one, and save it. Your browser "
        "saves `causal-graph-<n>.json` in its downloads folder: move it into the Study's "
        "folder.",
        '- `inputs.clean_datasets`: every Clean dataset the graphs attach to their Nodes, '
        'such as `["clean-orders-1", "clean-staffing-1"]`.',
        '- `effects.what_if`: request an Effects estimate for a scenario, such as '
        '`[{"node": "staffing", "value": 12}]` to imagine staffing at 12 for every Unit. '
        'The Clean dataset stays as it is. Leave it as `[]` for no questions.',
        GROUPING,
    ],
    "periods": [
        QUESTION.format(question="Which spans of the year do orders come in differently?"),
        '- `objective.targets`: each Target with the Predictors offered for it, such as '
        '`[{"target": "order_value", "predictors": ["channel", "items"], "notes": ""}]`. '
        "The Periods are found in the Predictors, then tested on each Target.",
        '- `inputs.clean_datasets`: a dated Clean dataset, such as `["clean-orders-1"]`.',
        '- `columns.period_columns`: the date column the Periods are found along, such as '
        '`["order_date"]`.',
        '- `periods.grain`: `"week"` to measure week by week, or `"day"` for day by day.',
    ],
    "describe": [
        QUESTION.format(question="What does the orders data hold?"),
        '- `inputs.clean_datasets`: the Clean dataset to describe, such as '
        '`["clean-orders-1"]`. A describe run needs no Target: leave `objective.targets` as '
        "`[]`.",
        GROUPING,
        '- `columns.period_columns`: a date column to chart each column week by week along, '
        'such as `["order_date"]`; `[]` for none.',
    ],
    "experiment": [
        QUESTION.format(question="Does the new pick list shorten picking time?"),
        '- `objective.targets`: each Target the experiment measures, with its Factors as the '
        'Predictors offered for it, such as `[{"target": "pick_minutes", "predictors": '
        '["pick_list", "cart_type"], "notes": ""}]`.',
        '- `objective.hypotheses`: at least one Declared hypothesis, or the run stops before '
        'it reads any effects. Each names a Target and, as its `predictors`, one Factor, or '
        'two or three Factors for their interaction, such as `[{"target": "pick_minutes", '
        '"predictors": ["pick_list"], "claim": "The new pick list shortens picking time.", '
        '"direction": "two-sided", "notes": ""}]`; `direction` is `"two-sided"`, '
        '`"greater"` or `"less"`.',
        '- `inputs.clean_datasets`: the Clean dataset of the experiment, such as '
        '`["clean-trial-1"]`.',
        '- `experiment.factors`: each Factor, a column the experiment set at random, such as '
        '`["pick_list", "cart_type"]`.',
    ],
    "forecast": [
        QUESTION.format(question="How many orders will each site take in the next quarter?"),
        '- `inputs.clean_datasets`: a dated Clean dataset, such as `["clean-orders-1"]`.',
        '- `forecast.date`: the date column the weeks are counted along, such as '
        '`"order_date"`.',
        '- `forecast.measures`: each measure to forecast and how a week totals it, `"sum"`, '
        '`"mean"` or `"count"`, such as `[{"measure": "order_value", "how": "sum"}]`.',
        '- `forecast.group`: an optional Grouping column, such as `"site"`, for one forecast '
        f'of each of its values; past {TOP_LEVELS + 1} values, of its {TOP_LEVELS} with the '
        'most rows and one of the rest together as "Other", named with how many values it '
        'holds. `null` for one forecast of all the rows.',
        '- `forecast.horizon`: how many weeks ahead to forecast, such as `13`.',
    ],
}

# What each Workflow writes beyond what every run writes, and what comes after its Report.
WRITES_TOO = {
    "prepare": ["- In the Study: the Clean dataset, `clean-<name>-<n>/`, which every later "
                "run reads. `run.go()` prints its name once it writes it."],
    "explore": [],
    "effects": [],
    "periods": ["- In the Study, once you accept the Period column: a Derived set beside the "
                "Clean dataset, holding it. `run.go()` prints its name after `Wrote the "
                "Derived set`."],
    "describe": [],
    "experiment": [],
    "forecast": [],
}
AFTER_THE_REPORT = {
    "prepare": "To analyse the Clean dataset, start an explore run from the notebook you "
               'made the Study in, such as `study.new_run("explore", "first-explore")`, and '
               "name the Clean dataset in that run's Run file, `inputs.clean_datasets`.",
    "explore": "To ask another question of the same Clean dataset, start a new run from the "
               "notebook you made the Study in, with the Study's `new_run`; this run stays as "
               "it is.",
    "effects": "The graph the data search found is a Proposal, not a graph this run used: to "
               "use it, draw it in the Dashboard, save it as the version its evidence names, "
               "and name it in a later effects run.",
    "periods": "If you accepted the Period column, a later run reads it: name the Derived set "
               "in that run's Run file, `inputs.derived_sets`, and its Period column is then "
               "one of the columns it reads.",
    "describe": "To look further at a pair of columns the Report finds associated, start an "
                "explore run with one of them as its Target, from the notebook you made the "
                "Study in, with the Study's `new_run`.",
    "experiment": "To look further at what the experiment didn't set, start an explore run "
                  "with the same Target, from the notebook you made the Study in, with the "
                  "Study's `new_run`.",
    "forecast": "To forecast again once more weeks are in the data, start a new forecast run "
                "from the notebook you made the Study in, with the Study's `new_run`.",
}


def notebook_text(workflow: str, run_folder_name: str, study_name: str) -> str:
    """The Workflow notebook for one run of `workflow`, whose folder is `run_folder_name`,
    such as "run-prepare-first-look-1", in the Study named `study_name`: the text of an
    `.ipynb` file, the plain JSON Jupyter reads. It names no folder but those two, each from
    the run's folder, so the Study can be moved, though not renamed."""
    cells = _cells_of(WORKFLOWS[workflow], run_folder_name, study_name)
    notebook = {
        "cells": [_cell_json(kind, text) for kind, text in cells],
        "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python",
                                    "name": "python3"},
                     "language_info": {"name": "python"}},
        "nbformat": 4,
        "nbformat_minor": 4,
    }
    # Jupyter's own layout: indented one space, ending in a new line, as Jupyter saves it.
    return f"{json.dumps(notebook, ensure_ascii=False, indent=1)}\n"


def _cell_json(kind: str, text: str) -> dict[str, object]:
    """A cell as Jupyter's JSON holds it, not yet run: "markdown" or "code", its text as a
    list of lines, each but the last ending in its newline."""
    source = text.splitlines(keepends=True)
    if kind == "markdown":
        return {"cell_type": "markdown", "metadata": {}, "source": source}
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
            "source": source}


def _cells_of(workflow: Workflow, run_folder_name: str, study_name: str
              ) -> list[tuple[str, str]]:
    """Every cell of a run's notebook, as (kind, text), in order: the opening and its words,
    then each step with its code, then the self-check."""
    steps = _step_cells(workflow, run_folder_name, study_name)
    workflow_text = _workflow_text(workflow)
    self_check = _self_check_text(workflow)
    body = "\n".join([*(text for _, text in steps), workflow_text, self_check])
    words = _words_text(body, workflow.name, study_name)
    opening = (f"# The {workflow.name} run `{run_folder_name}`\n\n"
               "Follow these steps in order, as written, and add nothing to the code but what "
               "a step says to write in. Run a code cell with Shift+Enter.\n\n"
               f"## The words it uses\n\n{words}")
    return [("markdown", opening), ("markdown", workflow_text), *steps,
            ("markdown", self_check)]


def _words_text(body: str, workflow: str, study_name: str) -> str:
    """The definitions, as a list, of each word in `WORDS` that `body` uses, or that another
    definition listed uses. A definition uses only words before it, so one pass from the
    last word to the first finds them all."""
    used_text = body
    used = []
    for term in reversed(WORDS):
        names = [term, *ALSO_NAMED.get(term, ())]
        pattern = "|".join(re.escape(name) for name in names)
        if re.search(rf"\b(?:{pattern})s?\b", used_text) is not None:
            used.insert(0, term)
            used_text += WORDS[term]
    definitions = [WORDS[term].format(study=study_name, workflow=workflow) for term in used]
    return "\n".join(f"- **{term}**: {definition}"
                     for term, definition in zip(used, definitions, strict=True))


def _workflow_text(workflow: Workflow) -> str:
    """What the Workflow starts from, its steps from its own definition with each Decision
    marked, its end goal, and what the run writes."""
    decisions = sum(step.decision for step in workflow.steps)
    lines = [f"## The {workflow.name} Workflow", "", "It starts from:", ""]
    lines += [f"- {material}." for material in workflow.start_materials]
    steps = len(workflow.steps)
    lines += ["", f"`run.go()` runs its {count_of(steps, 'step')} in order, then writes the "
              "Report, and prints each as it starts, as below. These are the Workflow's "
              "steps; this notebook's own steps, after them, are headed Step 1, Step 2 and "
              f"so on. At a step marked ◆ (here, {count_of(decisions, 'step')}), the run "
              "waits until every Proposal the step makes has your Decision, and only then "
              "runs the next step.", ""]
    for number, step in enumerate(workflow.steps, start=1):
        mark = ""
        if step.decision:
            mark = " ◆"
        lines.append(f"- `Step {number} of {steps}`: {step.title}{mark}")
    lines += [f"- Then: {REPORT_TITLE}", ""]
    if workflow.name == "prepare":
        lines += [WHY_NO_TRANSFORM, ""]
    if workflow.name == "explore":
        lines += [UNUSUAL_ROWS_AND_DRIFT_NOTE, ""]
    lines += [f"Its end goal: {workflow.end_goal}.", "", "## What the run writes", "",
              "- `run.json`, the Run file: each Proposal, and your Decision on it with its "
              "date.",
              "- The Report and its Data packet once every step is done.",
              "- A Checkpoint of each step, so a run that stops carries on where it stopped.",
              "- `history/`: the Run file as it was before each change, so none is lost.",
              *WRITES_TOO[workflow.name]]
    return "\n".join(lines)


def _step_cells(workflow: Workflow, run_folder_name: str, study_name: str
                ) -> list[tuple[str, str]]:
    """Each step of the notebook, as its text cell and, where it runs something, its code
    cell: write the Run file, open the run, run the Workflow, accept in bulk, decide one
    Proposal, for prepare write the Clean dataset as a CSV file, and read the Report."""
    report_step = 6
    if workflow.name == "prepare":
        report_step = 7
    cells = [("markdown", _write_the_run_file_text(workflow.name)),
             ("markdown", _open_text()),
             ("code", _open_code(run_folder_name, study_name)),
             ("markdown", _go_text(workflow.name)),
             ("code", "run.go()"),
             ("markdown", _accept_all_text()),
             ("code", "run.accept_all()"),
             ("markdown", _decide_text(workflow.name)),
             ("code", f'run.decide("{PROPOSAL_ID}", "{ANSWER}", reason="{REASON}")')]
    if workflow.name == "prepare":
        cells += [("markdown", _to_csv_text()),
                  ("code", f'eh.to_csv("../{CLEAN_DATASET}", "{CLEAN_DATASET}.csv")')]
    cells.append(("markdown", _report_text(workflow.name, report_step)))
    return cells


def _write_the_run_file_text(workflow: str) -> str:
    """Step 1: write what the run reads in its Run file, in the Dashboard or a text editor."""
    lines = ["## Step 1. Write the Run file", "",
             "Goal: the Run file names the data this run reads and what it asks of it.", "",
             "Action: write these in `run.json`, in this run's folder, and leave every other "
             "key as it is:", "",
             *RUN_FILE_LINES[workflow], "",
             "- If you use the Dashboard, open `dashboard.html`, in the Study's folder, in a "
             "browser, open this run's `run.json` in it, write them, and save the edit. Your "
             f"browser saves `{EDIT_FILE}` in its downloads folder: move it into this run's "
             "folder.",
             "- If you use a text editor, open `run.json` in it, write them, and save it.",
             "",
             "Done when the Dashboard has saved your edit, or `run.json` is saved; go to "
             "step 2. Later, to change what the run reads or does, change the Run file the "
             "same way, then run step 2 and step 3 again: each step a change touches runs "
             "again, and the steps before it are kept."]
    return "\n".join(lines)


def _open_text() -> str:
    """Step 2: open the Study and the run, apply a Dashboard edit, and see how far it got."""
    lines = ["## Step 2. Open this run", "",
             "Goal: this notebook opens its run, applies the edit you saved from the "
             "Dashboard, if any, and prints how far the run got.", "",
             f"Action: if you moved `{EDIT_FILE}` into this run's folder in step 1, delete "
             "the `# ` at the start of the cell's last line. Then run the cell.", "",
             "Done when it prints `Opened the run`, this run's folder's name, and how many "
             "of its steps are done; go to step 3.", "",
             "- If it prints what the edit changes, then `Applied.`, put the `# ` back at the "
             "start of the last line, so running this cell again doesn't apply the same "
             "edit twice.",
             f"- If it prints `{EDIT_FILE} changes nothing in the Run file`, the edit was "
             "saved with none of your changes in it: open `run.json` in the Dashboard again, "
             "redo the edit, save it, and run the cell again.",
             "- If it says `run.json` has changed since the Dashboard opened it, open "
             "`run.json` in a text editor. If it already holds what you wrote in the "
             "Dashboard, this cell applied the edit before, and it is applied already: put "
             "the `# ` back, and go to step 3.",
             "- If it says `run.json` has changed since the Dashboard opened it, and "
             "`run.json` doesn't hold what you wrote, open `run.json` in the Dashboard again, "
             "redo the edit, save it, and run the cell again.",
             "- If Python says there is no module named `eda_helper`, the Toolbox isn't in "
             'the folder that holds the Study: write the path of the folder that holds '
             '`eda_helper/` in place of `"../.."` in the cell\'s `sys.path` line, and run '
             "the cell again."]
    return "\n".join(lines)


def _open_code(run_folder_name: str, study_name: str) -> str:
    """Step 2's code: find the Toolbox, open the Study and this run, and apply an edit."""
    return ("import sys\n\n"
            "# Let Python find the Toolbox, eda_helper/, two folders up from this notebook.\n"
            "# The Study is opened by its path from here; Python keeps working from this\n"
            "# notebook's folder.\n"
            'sys.path.insert(0, "../..")\n'
            "import eda_helper as eh\n\n"
            f'study = eh.open_study("../../{study_name}")\n'
            f'run = study.open_run("{run_folder_name}")\n'
            f'# run.apply_edit("{EDIT_FILE}")')


def _go_text(workflow: str) -> str:
    """Step 3: run the Workflow until it waits for a Decision or writes the Report."""
    lines = ["## Step 3. Run the Workflow", "",
             "Goal: each step not done yet runs, in order, until the run waits for your "
             "Decisions or writes the Report.", "",
             "Action: run the cell. It prints each step as it goes; a step done before, with "
             "the same inputs, is kept from its Checkpoint.", "",
             "Done when it stops. Read its last lines, then follow the rule that fits:", "",
             f"- If it prints `{RUN_IS_DONE}`, go to step 6.",
             f"- If it prints `{RUN_WAITS}`, read each Proposal it "
             "lists, with its evidence, and go to step 4.",
             "- If `Refused` mentions a historical `report.html`, stop here. Open that "
             "file or use `print(run.rebuild_report())` for a separate copy. Start a new "
             "run to repeat the analysis.",
             "- For any other `Refused` message, follow its instructions on what to "
             "change. If it names the Run file, change it there (step 1) and run step 2; "
             "if it names a Decision, decide it again (step 5). Then run this step again."]
    if workflow != "prepare":
        lines.insert(-1, "- If it prints `The Run plan was rejected`, change the Run file as "
                         "that line says (step 1), run step 2, then run this step again.")
    return "\n".join(lines)


def _accept_all_text() -> str:
    """Step 4: accept, in bulk, every open Proposal that needs no reason."""
    lines = ["## Step 4. Accept the Proposals that need no reason", "",
             "Goal: a first pass. Each open Proposal that carries no warning is accepted, "
             "marked as accepted in bulk in the Run file, and the Report says how many.", "",
             "Action: run the cell. To decide each Proposal yourself instead, go to step 5; "
             "or answer them in the Dashboard, then apply the edit as steps 1 and 2 say.", "",
             "Done when it prints how many it accepted; then:", "",
             "- If it prints `Left for you` or `Not accepted`, go to step 5 for each "
             "Proposal it lists under them.",
             "- If it prints neither, go back to step 3."]
    return "\n".join(lines)


def _decide_text(workflow: str) -> str:
    """Step 5: decide one Proposal, with examples of each kind of answer."""
    examples = [
        '- `run.decide("run-plan", "accept", reason="The plan warns that site has one level '
        'over 95% of rows; I keep it to see that.")` accepts a Proposal that warns.',
        '- `run.decide("run-plan", "reject", reason="late was offered as a Predictor of '
        'itself by mistake.")` rejects it; then change the Run file (step 1), run step 2, '
        "and run step 3 for a new Run plan.",
        "- To change a Proposal, the answer is the value to use instead, in the same shape "
        "as the change step 3 printed after `proposes`."]
    if workflow == "prepare":
        examples = [
            '- `run.decide("type:billing_date", {"type": "date", "format": "%d/%m/%Y"}, '
            'reason="Billing is on the first of each month.")` changes a type, as its warning '
            "asks: these dates are day first.",
            '- `run.decide("type:priority", ["Low", "Medium", "High", "Urgent"], '
            'reason="Urgent is the highest level.")` changes an ordered column\'s levels.',
            '- `run.decide("drop:currency", "reject", reason="Kept to show the one '
            'currency.")` rejects a Proposal: the column is kept as it was.']
    if workflow == "explore":
        examples.append(
            '- For a fitted interaction, use `"accept"` or `"reject"`. Accepting saves the '
            'recipe under `combinations` in the Run file. The next `run.go()` rebuilds those '
            "Predictors in the Models step from that recipe.")
    lines = ["## Step 5. Decide one Proposal", "",
             "Goal: one Proposal gets your Decision, with your reason, kept in the Run file "
             "and shown in the Report.", "",
             f"Action: in the cell, write the Proposal's id in place of `{PROPOSAL_ID}`, your "
             f"answer in place of `{ANSWER}`, and why in place of `{REASON}`; then run it. "
             'The answer is `"accept"`, `"reject"`, or the value to use instead of the one '
             "proposed. For example:", "", *examples, "",
             "Done when it prints `Decided`, the id, and what still waits; then:", "",
             "- If a Proposal still waits for a Decision, write its id and answer in the "
             "cell, and run it again.",
             "- If it prints `No Proposal waits for a Decision now`, go back to step 3.",
             "- If the cell stops with `Refused` and a message, the message says what to "
             "write instead: a Proposal that carries a warning needs your reason, and one "
             "the Toolbox refuses can only be rejected, or proposed again once you change "
             "what it names in the Run file."]
    return "\n".join(lines)


def _to_csv_text() -> str:
    """prepare's step 6: write the Clean dataset out as one CSV file, if one is needed."""
    lines = ["## Step 6. Write the Clean dataset as a CSV file", "",
             "Goal: the Clean dataset as one CSV file, for a tool outside the Toolbox. Later "
             "runs read the Clean dataset itself, not the file.", "",
             "Action: write the Clean dataset's name, which step 3 printed after `Wrote the "
             f"Clean dataset`, such as `clean-orders-1`, in place of both `{CLEAN_DATASET}`s "
             "in the cell, and run it.", "",
             "Done when the CSV file sits in this run's folder; go to step 7.", "",
             "- If you need no CSV file, go to step 7.",
             "- If the cell stops with `Refused` because the file already exists, write "
             "another file name in place of the second, and run it again."]
    return "\n".join(lines)


def _report_text(workflow: str, report_step: int) -> str:
    """The last step: read the Report, and what may come after it."""
    lines = [f"## Step {report_step}. Read the Report", "",
             "Goal: you know what the run found, and what each finding rests on.", "",
             "Action: in a browser, open the `overview.html` that `run.go()` named in step 3. "
             "It is in this run's folder. Choose a Topic and follow a claim's Artifact link "
             "to see the table or graph behind it.", "",
             "Done when you have read each part; go to the self-check.", "",
             "To note something as you read, choose **Notes** at the bottom right of a page. "
             "A **Reader note** is what a reader writes on a page of the Report. It stays "
             "in your browser and in the file you save with **Save to file**, and never "
             "changes the Report.", "",
             "- To put your words in the Report itself, write an **Analyst note**, which is "
             "text under a section heading in this run's `notes.md`. Then run step 3's cell "
             "again.",
             "- To publish without the Notes button, untick **Reader notes on each page** in "
             "the Dashboard and apply the edit as in steps 1 and 2, or set "
             "`report.reader_notes`, the key `reader_notes` in the "
             "section `report`, to `false` in the Run file. Then run step 3's cell again: it "
             "publishes the Report again without the button, and this change alone runs no "
             "step again.",
             "- To add the button to a Report already published without it, use "
             '`print(run.copy_with_notes("report-with-notes"))`. It makes a copy in a new '
             "folder of that name in this run's folder, and leaves the published Report as it "
             "is. If a folder of that name is there already, write another name.", "",
             f"After it: {AFTER_THE_REPORT[workflow]}"]
    return "\n".join(lines)


def _self_check_text(workflow: Workflow) -> str:
    """The self-check that closes the notebook, each check one you can see."""
    lines = ["## Self-check", "",
             f"- Step 3's last run printed `{RUN_IS_DONE}` and the Report's path.",
             "- In `run.json`, each Proposal in `proposals` has a Decision in `decisions`, "
             "or is still open. A step not marked ◆ "
             "doesn't wait for its Proposals, so the run went on without them.",
             "- Each Decision on a Proposal that carries a warning holds your reason.",
             "- The Report opens in a browser at the path printed in step 3.",
             "- Step 2's cell has the `# ` back at the start of its last line."]
    if workflow.name == "prepare":
        lines.append("- The Study holds the Clean dataset step 3 named after `Wrote the Clean "
                     "dataset`.")
    if workflow.name == "periods":
        lines.append("- If you accepted the Period column, the Study holds the Derived set "
                     "step 3 named after `Wrote the Derived set`.")
    return "\n".join(lines)
