"""The scripts that predict new rows from a run's saved models without the Toolbox, one for each
model whose weights an explore run saved (`write_predict_scripts`), in the Data packet's
`predict` folder, and what the packet's README, the Report and its Model cards say of them.

Like a Replay script each is two files: the script to read, and a functions file beside it. It
never fits a model: it opens the weights, and what the steps before them learned from the
Training rows is written in its two files. These modules make one:

- `predict_recipe`, the recipe, a JSON file of the steps in order;
- `predict_learned`, what each step learned from the Training rows, for the recipe;
- `predict_script_text`, the two files, from the recipe alone (`write_predict_script`);
- `predict_functions`, `predict_linked` and `predict_notes`, the functions those files copy.
"""

from __future__ import annotations

import json
import re
from dataclasses import replace
from pathlib import Path

from . import predict_functions as functions
from . import replay_functions
from .artifacts import artifact_id_of
from .clean_dataset import CleanOrigin
from .model_cards import model_id_of
from .page import escaped_text, link_html, packet_href
from .paths import PACKET_FOLDER
from .predict_learned import TrainingRows
from .predict_linked import WITHOUT_STUDY_ROWS
from .predict_recipe import SavedModel, is_measured_from_lines, predict_recipe_of
from .predict_script_text import SCRIPT_ENDING, write_predict_script
from .records import LogRow
from .refusals import Refused
from .replay_recipe import (README_FILE, REPLAY_FOLDER, ReplayedModel, _data_steps_of,
                            _MOST_NAMED, _replayed_models_in, reason_without_script_of)
from .report import ReportLinks
from .segments import BEST_MODELS_PREFIX
from .steps_explore import MODELS_PROFILE
from .steps_explore_model_intervals import NETWORK_ENDS, SHARED_ENDS
from .wording import count_of, joined_as_list

# In the Data packet, the folder of the scripts.
PREDICT_FOLDER = "predict"
# The paragraph on a model's scripts, marked so that a shared copy can leave it out.
_SCRIPTS_MARK = "data-scripts"
_SCRIPTS_PARAGRAPH = re.compile(rf"<p {_SCRIPTS_MARK}>.*?</p>", re.DOTALL)

# --- Writing the scripts of a run -------------------------------------------------------------


def _saved_model_of(model: ReplayedModel, models: dict[str, ReplayedModel],
                    card: dict[str, object], setup: dict[str, object],
                    origins: dict[str, CleanOrigin]) -> SavedModel:
    """What the recipe of `model` is made from. Where its interval is measured from two lines,
    it takes the Predictors of those too, whose rows of the log the other `models` of its Target
    hold. `origins` holds what prepare saved with each Clean dataset, by name."""
    origin = origins[model.dataset]
    key = NETWORK_ENDS if model.is_network else SHARED_ENDS
    ends = setup.get(key)
    if not is_measured_from_lines(card) or ends is None or "predictors" not in ends:
        return SavedModel(model=model, card=card, ends=None, origin=origin, origins=origins)
    logged = {part: dict(getattr(model, part)) for part in (
        "columns", "features", "fills", "interactions", "levels_kept", "links", "linked_used",
        "linked_columns")}
    for other in models.values():
        if other.target == model.target and not other.is_network:
            for part, own in logged.items():
                logged[part] = getattr(other, part) | own
    predictors = list(dict.fromkeys([*model.predictors(), *ends["predictors"]]))
    model = replace(model, fitted=model.fitted | {"predictors": predictors}, **logged)
    return SavedModel(model=model, card=card, ends=ends, origin=origin, origins=origins)


def write_predict_scripts(packet: Path, run_folder: Path, rows: list[LogRow],
                          data_by_id: dict[str, object], origins: list[CleanOrigin]
                          ) -> tuple[dict[str, list[str]], str]:
    """Write to `packet` the script that predicts new rows, with its recipe, for each model the
    run log's `rows` hold whose weights the run in `run_folder` saved, and the part of the
    packet's README on them. `data_by_id` holds each Artifact's data, and `origins` what prepare
    saved with each Clean dataset. Return the files in the packet that make each model again or
    predict with it, and the Report's paragraph on these scripts."""
    cards = {data["model_id"]: data for key, data in data_by_id.items()
             if key.startswith("model-card:") and "model_id" in data}
    by_dataset = {origin.folder.name: origin for origin in origins}
    models = _replayed_models_in(rows)
    reasons, scripts, without_interval = {}, {}, {}
    trainings: dict[str, TrainingRows] = {}
    target = None
    for name, model in sorted(models.items(), key=lambda item: (item[1].target, item[0])):
        if model.target != target:
            # Only one Target's rows are held at a time.
            target, trainings = model.target, {}
        reason = _reason_of_the_run(model, cards.get(name), by_dataset)
        if reason is not None:
            reasons[name] = reason
            continue
        setup = data_by_id.get(artifact_id_of(MODELS_PROFILE, target), {})
        saved = _saved_model_of(model, models, cards[name], setup, by_dataset)
        try:
            training = _training_rows_of(saved, packet, trainings)
            recipe = predict_recipe_of(saved, training, run_folder)
        except (ValueError, OSError, Refused) as error:
            reasons[name] = ("what it learned couldn't be read again from its Clean dataset or "
                             f"weights: {str(error).removesuffix('.')}")
        else:
            scripts[name] = _write_recipe(packet, name, recipe)
            if saved.why_no_interval() is not None:
                without_interval[name] = saved.why_no_interval()
    examples = _examples_of(models, scripts, data_by_id)
    if models:
        with (packet / README_FILE).open("a", encoding="utf-8", newline="\n") as readme:
            linked = {scripts[name]: list(models[name].links_read()) for name in scripts
                      if models[name].links_read()}
            readme.write(_readme_of(list(scripts.values()), examples, reasons,
                                    without_interval, linked))
    return (_files_of_each(packet, list(models), scripts),
            _predict_html(examples, len(scripts), reasons, without_interval))


def _files_of_each(packet: Path, names: list[str], scripts: dict[str, str]
                   ) -> dict[str, list[str]]:
    """The path in `packet` of the Replay script and of the predicting script (`scripts`) of
    each model of `names` that has one."""
    files: dict[str, list[str]] = {name: [] for name in names}
    for name, listed in files.items():
        if (packet / REPLAY_FOLDER / f"{name}.py").is_file():
            listed.append(f"{REPLAY_FOLDER}/{name}.py")
        if name in scripts:
            listed.append(scripts[name])
    return files


def _reason_of_the_run(model: ReplayedModel, card: dict[str, object] | None,
                       origins: dict[str, CleanOrigin]) -> str | None:
    """Why this run leaves no script that predicts with `model`, or None where it can."""
    if card is None or "weight_files" not in card:
        if model.follow_up and model.row == "baseline":
            return ("it is only the yardstick for the other models of a time until an event: "
                    "it gives every row the same risk")
        return "the run didn't save it, so there are no weights to predict from"
    if not model.dataset_used["sources"]:
        return ("its data was prepared before EDA Helper 0.6 and doesn't say which Raw data "
                "rows it came from")
    for dataset in (model.dataset, *model.links_read()):
        if dataset not in origins:
            return f"its Clean dataset {dataset} isn't in the Study any more"
    # It makes the same columns as a Replay script, so it waits for the same.
    return reason_without_script_of(model)


def _training_rows_of(saved: SavedModel, packet: Path, trainings: dict[str, TrainingRows]
                      ) -> TrainingRows:
    """The Training rows of `saved`, from `trainings` where a model before it read the same."""
    (given,) = [step["parameters"] for step in _data_steps_of(saved.model)
                if step["function"] == "read_split"]
    key = json.dumps(given, ensure_ascii=False)
    if key not in trainings:
        trainings[key] = TrainingRows(
            folder=saved.origin.folder,
            split=replay_functions.read_split(packet / functions.ROWS_FILE, **given))
    return trainings[key]


def _write_recipe(packet: Path, name: str, recipe: dict[str, object]) -> str:
    """Write the `recipe` of the model `name` to `packet`, and its two files. Return the path of
    its script in the packet."""
    folder = packet / PREDICT_FOLDER
    folder.mkdir(exist_ok=True)
    path = folder / f"{name}{SCRIPT_ENDING}.json"
    path.write_text(json.dumps(recipe, ensure_ascii=False, indent=1, allow_nan=False),
                    encoding="utf-8", newline="\n")
    script, _ = write_predict_script(path)
    return f"{PREDICT_FOLDER}/{script.name}"


# What each column that a script adds to the new rows says, for the README's table.
_COLUMNS_ADDED = {
    "`prediction`": "The predicted number, with every digit. Round it to what your Target is "
                    "measured in.",
    "`prediction_interval_low`, `prediction_interval_high`": "The two ends of its interval.",
    f"`{functions.LEVEL_COLUMN}`": "The interval's level. At 0.9, it was made wide enough to "
                                   "hold 90% of the Validation rows' actual values.",
    "`chance_` and a class": "For a Target of classes, in place of those four: the chance of "
                             "the class, from 0 to 1.",
    "`share_without_event_` and a number of days": "For the time until an event, in place of "
                                                   "those four: the share of rows like this "
                                                   "one still without the event by then.",
    f"`{functions.OUTSIDE_COLUMN}`": "`yes` where a number or a level the model reads "
                                     "is outside what the Training rows held, else `no`. A "
                                     "date later than Training's last isn't marked, only "
                                     "counted on the screen.",
    f"`{functions.CHECK_COLUMN}`": "What to know about the row, the most serious first, such "
                                   "as why it has no prediction. Empty where there is nothing."}
_README = """
## Predict new rows with a saved model

A script in the `predict` folder reads a file of new rows and writes it again with a prediction
beside each row. It never fits the model: it opens the weights the run saved, and reads the new
rows as the run read its own. It doesn't need EDA Helper.

1. Save the new rows as a CSV file in UTF-8, with the column names of the Raw data. The Target
   isn't needed.
2. Open a terminal in this folder and run the script of the model you want, which its Model card
   in the Report names. After the script, name the file to read, then the file to write.
   {examples}

{commands}

3. Read what it prints, then open the file it wrote. It has your rows in their order, then these
   columns:

| Column | What it says |
|---|---|
{columns}

**How far to trust it.** Filter on `outside_training` first. The run only checked an interval on
rows like Training's, so don't trust one where that says `yes`: it is no wider there. The check
looks at one column at a time, so it misses an unusual mix of ordinary values. On ordinary new
rows too, values can fall outside the interval more often than the Validation rows' did.

**What stops a prediction.** A new level, a missing value or column, or another version is
counted on the screen, and the script carries on. That can end with no row predicted, and the
first line it prints counts the rows that were. A row gets no prediction where it lacks
something the model needs, which the run had no fill for, or has a level the model has no way
to read. Where a Predictor comes from a Unit's earlier rows, such as a customer's orders in the
7 days before, a row with none in that time can have no prediction either.

**Where to run it.** Each script's opening says whether it needs the Study's data. One that
doesn't can run on another computer: copy the script, the file beside it whose name ends in
`_predict_functions.py`, and the two weights files from the run's `models` folder into one
folder. The `_predict_functions.py` file names the two under `files`. One that does reads the
Study's own rows, so leave it in this packet. Where the packet isn't in the Study any more, name
the Study's folder last:

       python predict/<script>.py new_rows.csv predictions.csv <the Study's folder>

Without the Study's rows those values are missing, and it says so.
"""
_README_LINKED = """
## Predictions that read other datasets

Some scripts also read rows of other datasets, matched to each new row by its keys, and known
before its cutoff, as the run did. The keys are the columns the two share, such as a customer's
number. The cutoff is the time the row's outcome was recorded, or an earlier one the Run file
names. These are the scripts:

{columns}

With no more than the new rows, a script reads the Study's rows of each. If you have newer ones,
save them as a CSV file with the column names of that dataset's Raw data, and add it to the
command after the dataset's name and `=`, one for each dataset:

       {command}

- The rows of a file are read with the Study's. A row of the file that is the same as one of the
  Study's in every column the model reads is taken as that row, and counts once. To read a file
  without the Study's rows of its dataset, add `{argument}`. A dataset you give no file for is
  still read from the Study.
- Where a dataset has no row for a new row, the values it would give are missing there, and
  `check_this_row` names the dataset. A Predictor with no fill leaves the row with no
  prediction.

"""
_README_NO_INTERVAL = """
## Predictions with no interval

To have an interval, predict with another model of the same Target that has one. If none
does, the median error on the model's card is a rough guide: half of the Validation rows were
predicted nearer than that.

"""
_README_WITHOUT = """
## Models with no script that predicts

"""


def _readme_of(scripts: list[str], examples: list[str], reasons: dict[str, str],
               without_interval: dict[str, str], linked: dict[str, list[str]]) -> str:
    """The README's part on the `scripts` that predict, with the commands of `examples`, the
    other datasets that each script of `linked` reads, why the predictions of each model in
    `without_interval` have no interval, and why each model in `reasons` has no script."""
    text = ""
    if scripts:
        text = _README.format(
            columns="\n".join(f"| {name} | {what} |" for name, what in _COLUMNS_ADDED.items()),
            examples="For the model the run picked:" if len(examples) == 1
            else "For the models the run picked, one for each Target:",
            commands="\n".join(f"       python {script} new_rows.csv predictions.csv"
                               for script in examples))
    if linked:
        shown = [each for each in examples if each in linked] or list(linked)
        script = shown[0]
        example = f"{linked[script][0]}=newer.csv"
        text += _README_LINKED.format(
            columns="\n".join(f"- `{each}` reads {joined_as_list(names)}."
                              for each, names in linked.items()),
            command=f"python {script} new_rows.csv predictions.csv {example}",
            argument=WITHOUT_STUDY_ROWS)
    if without_interval:
        text += _README_NO_INTERVAL + "".join(
            f"- `{name}` predicts a number with no interval, because {reason}.\n"
            for name, reason in without_interval.items())
    if reasons:
        text += _README_WITHOUT + "".join(
            f"- `{name}` has no script that predicts new rows, because {reason}.\n"
            for name, reason in reasons.items())
    return text


def _examples_of(models: dict[str, ReplayedModel], scripts: dict[str, str],
                 data_by_id: dict[str, object]) -> list[str]:
    """The scripts to show how to run, by their paths: that of the model the run picked for each
    Target or class (`data_by_id` holds each Target's best models), as many as are named one by
    one. A baseline predicts the same for every row, so it is none of them, but where there is
    no other."""
    picked = set()
    for target in {model.target for model in models.values()}:
        start = artifact_id_of(BEST_MODELS_PREFIX, target)
        for key, table in data_by_id.items():
            if key == start or key.startswith(f"{start}-"):
                best = table.loc[table["segment"] == "overall", "best_model"]
                picked |= {model_id_of(target, str(name)) for name in best}
    others = {name: script for name, script in scripts.items()
              if models[name].row != "baseline"}
    chosen = [script for name, script in others.items() if name in picked]
    if chosen:
        return chosen[:_MOST_NAMED]
    return list((others or scripts).values())[:1]


def scripts_html(model: str, links: ReportLinks) -> str:
    """The paragraph on the Data packet's scripts of the model `model`, by its identifier, that
    its card and its life in the run log hold; no text for a model with none."""
    said = {REPLAY_FOLDER: "makes it and its scores again", PREDICT_FOLDER: "predicts new rows"}
    named = []
    for file in links.scripts.get(model, []):
        link = link_html(packet_href(f"{PACKET_FOLDER}/{file}"), file)
        named.append(f"{link} {said[file.partition('/')[0]]}")
    if not named:
        return ""
    return (f"<p {_SCRIPTS_MARK}>Its scripts in the Data packet, which need no EDA Helper: "
            f"{', and '.join(named)}.</p>")


def without_scripts(text: str) -> str:
    """The page `text` with no paragraph on a model's scripts, for a copy of the Report whose
    Data packet holds none."""
    return _SCRIPTS_PARAGRAPH.sub("", text)


def _predict_html(examples: list[str], count: int, reasons: dict[str, str],
                  without_interval: dict[str, str]) -> str:
    """The Report's paragraph on the `count` scripts that predict, with the first of
    `examples`, on the models in
    `without_interval`, whose predictions have no interval, and on the models with no script,
    whose `reasons` the packet's README gives where they are many."""
    if not count and not reasons:
        return ""
    sentences = []
    if count:
        sentences.append(
            f"The Data packet's {PREDICT_FOLDER} folder has a script that predicts new rows, "
            f"without EDA Helper, for {count} of {count + len(reasons)} models, "
            f"such as {examples[0]}. The packet's {README_FILE} says how to run one.")
    if without_interval:
        sentences.append(f"The predictions of {count_of(len(without_interval), 'model')} have "
                         "no interval, and that file says why and what to do.")
    if len(reasons) <= _MOST_NAMED:
        sentences += [f"{name} has none, because {reason}." for name, reason in reasons.items()]
    else:
        sentences.append(f"{len(reasons)} models have none, and that file says why of each.")
    return f"<p>{escaped_text(' '.join(sentences))}</p>"
