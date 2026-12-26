"""The script that predicts new rows from a saved model without the Toolbox, one for each model
whose weights an explore run saved (`write_predict_scripts`), in the Data packet's `predict`
folder. Like a Replay script it is two files: the script to read, `predict` with its numbered
steps, and a functions file beside it. It never fits a model: it opens the weights, and what the
steps before them learned from the Training rows is written in its two files.

A script is made in two parts:

- the **recipe**, a JSON file of the steps in order. Its steps are the Replay script's of the
  same model (`replay_recipe`), each that learns something from the Training rows put in place
  of by one that is given what it learned (`_LEARNED`). To know that, the steps of the Replay
  script are run once more on the Clean dataset (`_TrainingRows`);
- the two files, which `write_predict_script` builds from the recipe alone, as `replay_script`
  builds its own. `STEPS` says how each step is written.

A recipe holds no row of the data. It can hold a category's levels, and the mean Target at each.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from itertools import groupby
from pathlib import Path

import numpy as np
import pandas as pd

from . import predict_functions as functions
from . import replay_functions
from .artifacts import artifact_id_of, json_number_of
from .cache import exact_quantiles
from .clean_dataset import CleanOrigin
from .features import CLIPPING_QUANTILES, _SPLINE_KNOT_COUNT
from .locations import fit_location_clusters
from .missing_data import MISSING_LEVEL, MISSING_LEVEL_FILL, _fill_value_of, indicator_name
from .model_cards import target_signal
from .model_weights import FORM_CODE
from .page import escaped_text, link_html, packet_href
from .paths import PACKET_FOLDER
from .records import LogRow
from .refusals import Refused, refuse
from .replay_recipe import (README_FILE, REPLAY_FOLDER, ReplayedModel, _data_steps_of,
                            _MOST_NAMED, _replayed_models_in, _step,
                            reason_without_script_of)
from .report import ReportLinks
from .replay_script import STEPS as REPLAY_STEPS
from .replay_script import (_call_lines_of, _columns_step, _comment_lines_of, _copied_for,
                            _definitions_text_of, _docstring_of, _flat_literal_of,
                            _import_text_of, _imports_in, _imports_text_of, _literal_of,
                            _packages_of, _Step, functions_module_of)
from .steps_explore import MODELS_PROFILE
from .suite_models import (CHANCE_TYPES, NUMBER_TYPES, _cox_category_of,
                           _pooled_predictors_of)
from .suite_transforms import (numbers_of, ranked_training_levels_of, training_centers_of)
from .text_features import fit_bag_of_words, fit_tfidf
from .wording import count_of, joined_as_list

# The recipe's shape, raised by one when a script built from an older recipe would differ.
RECIPE_VERSION = 1
# In the Data packet, the folder of the scripts, and what follows a model's name in a script's.
PREDICT_FOLDER = "predict"
SCRIPT_ENDING = "-predict"
# The paragraph on a model's scripts, marked so that a shared copy can leave it out.
_SCRIPTS_MARK = "data-scripts"
_SCRIPTS_PARAGRAPH = re.compile(rf"<p {_SCRIPTS_MARK}>.*?</p>", re.DOTALL)
# The longest a value may be, in letters, and still be written in the script's own steps. A
# longer one is in the functions file, under `SAVED`.
_LONGEST_IN_A_STEP = 70
# The rows of the models step's record of the two lines an interval is measured from: those
# every model of a Target shares, and those of its Bayesian network.
INTERVAL_ENDS, NETWORK_INTERVAL_ENDS = "quantile_ends", "network_quantile_ends"

# --- How each step is written -----------------------------------------------------------------

STEPS = {step.function.__name__: step for step in (
    _Step(function=functions.load_weights, reads="folders", gives="weights",
          why="Open the model's weights, the numbers it predicts from. The run fitted the "
              "model, and nothing here fits it again."),
    _Step(function=functions.read_new_rows, reads="new_rows, folders, unusual",
          gives="columns, kept",
          why="Read the columns the model needs from the new file, and clean them as the run "
              "cleaned its own: each value is read as a number, a date or a level, and one "
              "that can't be is missing. `kept` says which rows the Cleaning script left in, "
              "all of them where there is none."),
    _Step(function=functions.read_earlier_rows, reads="folders", gives="earlier",
          why="Read the Study's own rows, since a Predictor says what a row's customer, "
              "machine or other group held in them. They come from the Raw data, or from the "
              "Clean dataset where that isn't found. With neither, that Predictor is missing."),
    _Step(function=functions.group_labels_of, reads="columns", gives="groups",
          why="Note each row's level of the categories with interval widths of their own."),
    _columns_step(functions.add_history_with_earlier,
                "Add what the same Unit's earlier rows held, in the Study and in the new file: "
                "its last value, and the mean and count over the 7 and 28 days before. No row "
                "reads its own value.", "columns, earlier, unusual", {
                    "cuts": "As in the run, none reads a value from before a date in `cuts` "
                            "that it is past."}),
    _columns_step(functions.add_group_summaries_with_earlier,
                "Add how the number compares with the row's group in the Study's Training "
                "rows: the group's mean, how far the row is from it, and where the row ranks "
                "in it.", "columns, earlier, unusual"),
    _columns_step(functions.add_level_values,
                "Add the number the run gave each level on Training rows: how many of them "
                "held it, or their mean Target. `otherwise` is for a level none of them held."),
    _columns_step(functions.leave_own_unit_out,
                "That mean Target counts the Training rows of the row's own Unit, such as its "
                "customer, where the Unit has some. Take them out of it, as the run did for "
                "its own rows.", "columns, earlier, unusual"),
    _columns_step(functions.add_clipped_at,
                "Add the number without its extremes. The limits are the run's."),
    _columns_step(functions.add_bins_cut_at,
                "Add which range each number falls in. The run chose where to cut."),
    _columns_step(functions.add_splines_through,
                "Add columns that let a straight line bend: each is a smooth bump over part of "
                "the number's range. The run chose where they join."),
    _columns_step(functions.add_words_held,
                "Add whether the text holds each of the words the run chose."),
    _columns_step(functions.add_word_mixes,
                "Add a few mixes of the text's words (TF-IDF components), which the run "
                "learned from its Training rows."),
    _columns_step(functions.add_nearest_cluster,
                "Add which of the run's groups of near places the row's is in."),
    _columns_step(functions.add_nearest_site_if_placed,
                REPLAY_STEPS["add_nearest_site"].why),
    _columns_step(functions.add_sites_within_if_placed,
                REPLAY_STEPS["add_sites_within"].why),
    _columns_step(functions.note_new_levels,
                "Note each row with a level that no Training row held. The steps below read it "
                "as the run would have.", "columns, unusual"),
    _columns_step(functions.fill_with,
                "Fill missing numbers with the run's own fill. A new column that ends in "
                "`_was_missing` marks them, for the model may read that too.",
                "columns, unusual",
                {"mark": {False: "Where `mark` is False, a step above made that column "
                                 "already."}}),
    _columns_step(functions.fill_with_level,
                "Read a category's missing values as a level of their own."),
    _columns_step(functions.add_product_about,
                "Add the product of two numbers, each with its middle value on Training rows "
                "taken from it, so that what one does can depend on the other."),
    _columns_step(functions.add_slopes_at_levels,
                "Add the number once for each level, so a line can give each its own slope."),
    _columns_step(functions.add_deviation_from_mean,
                "Add how far the number is from the Training mean of its level."),
    _columns_step(functions.add_joined_levels,
                "Add the categories joined into one, by the levels the run kept."),
    _columns_step(functions.add_joined_means,
                "Add the mean Target of the Training rows that held the same levels of the "
                "categories. `otherwise` is for levels none of them held together."),
    _columns_step(functions.add_rule_by_levels,
                "Add whether the row meets a rule of one or two conditions, which the run "
                "found or was given."),
    _Step(function=functions.rows_as_read, reads="columns, kept, unusual", gives="rows",
          why="Read each category's levels as the model does: a rare or new level as the one "
              "the run pooled its rare levels into, where it has one. A row that still lacks a "
              "value gets no prediction, and the last column says why. A number below or above "
              "every Training row's (`ranges`) is noted: the model never saw one like it."),
    _Step(function=functions.predict_rows, reads="weights, rows", gives="predictions",
          why="Predict each row from the weights."),
    _Step(function=functions.add_intervals, reads="predictions, rows, groups, unusual",
          gives="",
          why="Add the interval of each prediction. The run chose the half width that held "
              "the share of the Validation rows it was asked for.",
          cases={"ends": "The Target is skewed, so it is measured from two straight lines "
                         "(`ends`), one for its low values and one for its high ones, and not "
                         "from the prediction."}),
    _Step(function=functions.tell_no_interval, reads="predictions", gives="",
          why="Say that these predictions have no interval. The Report's other models of the "
              "Target may have one."),
)}

_SCRIPT = '''{opening}

from pathlib import Path

import numpy as np
import pandas as pd

{functions_import}

# The file to read, and the file to write. Each is looked for in the folder you run this in.
NEW_ROWS = "new_rows.csv"
PREDICTIONS = "predictions.csv"


def predict(new_rows: Path, folders: dict[str, Path], unusual: dict[str, pd.Series]
            ) -> dict[str, np.ndarray]:
    """Predict each row of the file `new_rows`, and add to `unusual` what was unusual."""
{steps}
    return predictions


if __name__ == "__main__":
    predict_file(predict, __file__, NEW_ROWS, PREDICTIONS, RUN)
'''

_FUNCTIONS = '''{opening}

from __future__ import annotations

{imports}

# The model, the software the run used, and which of it is compared with yours.
RUN = {run}
# What the run learned or was given that is too long for the script's steps.
SAVED = {saved}

{definitions}
'''


@dataclass(frozen=True, kw_only=True)
class _Code:
    """A step's value that is written as the code `text`, not as a value."""

    text: str

    def __repr__(self) -> str:
        """The code itself, as `replay_script` writes any value."""
        return self.text


def write_predict_script(recipe: Path) -> tuple[Path, Path]:
    """Write the script of the recipe at the path `recipe` beside it, under its name with
    `.py`, and the script's functions file. Return the paths of the two, in that order. A recipe
    version or a step this Toolbox doesn't know is refused by name, and nothing is written."""
    content = json.loads(recipe.read_text(encoding="utf-8"))
    _refuse_unknown(content)
    saved: dict[str, object] = {}
    lines = _steps_text_of(content["steps"], saved)
    called = [functions.predict_file]
    for step in content["steps"]:
        called.append(_written_as(step["function"]).function)
        if "by" in step["parameters"]:
            called.append(_way_of_predicting(step["parameters"]["by"]))
    copied = _copied_for(called)
    name = recipe.stem
    module = functions_module_of(name)
    packages = _packages_of(_imports_in(copied))
    run = {"model": content["model"], "versions": content["versions"], "packages": packages}
    names = sorted({function.__name__ for function in called})
    texts = (
        _SCRIPT.format(opening=_opening_of(content["model"], name, module, packages),
                       functions_import=_import_text_of(module, ["RUN", "SAVED", *names]),
                       steps=lines),
        _FUNCTIONS.format(
            opening=_docstring_of(
                f"Keep this file beside {name}.py, which calls the functions in it.",
                "You can skip it: the script has every step in order. This file holds how each "
                "step is done, and what the run learned."),
            imports=_imports_text_of(_imports_in(copied)), run=_literal_of(run, 0),
            saved=_literal_of(saved, 0),
            definitions=_definitions_text_of(copied, (replay_functions.__name__,
                                                      functions.__name__))))
    paths = recipe.with_suffix(".py"), recipe.with_name(f"{module}.py")
    for path, text in zip(paths, texts, strict=True):
        path.write_text(text, encoding="utf-8", newline="\n")
    return paths


def _opening_of(model: str, name: str, module: str, packages: list[str]) -> str:
    """The docstring that opens the script `name` of `model`."""
    return _docstring_of(
        "Predict new rows with one saved model:\n" + model,
        f"It needs {joined_as_list(['Python', *packages])}, and no EDA Helper. Keep it beside "
        f"{module}.py, which holds the functions it calls. It finds the model's weights in the "
        "run's folder. To run it elsewhere, copy the two weights files too, which that file "
        "names under `files`. If a step reads the Study's own rows, keep it in its Data packet "
        "instead, and if you moved the packet, name the Study's folder last.",
        "Give the new rows as a CSV file with the same column names as the Raw data. Set "
        "NEW_ROWS and PREDICTIONS below, open a terminal in the folder of the new file, and "
        "run this script, or name the two files after it:",
        f"    python {name}.py new_rows.csv predictions.csv",
        "The file it writes has your rows in order, each with its prediction and what was "
        "unusual about it, such as a level the model never saw. The screen counts these too.")


def _refuse_unknown(recipe: dict[str, object]) -> None:
    """Refuse a `recipe` of another version, or with a step no script can have."""
    version = recipe.get("version")
    if version != RECIPE_VERSION:
        refuse(f"This recipe is version {version}, and this Toolbox builds a script that "
               f"predicts from version {RECIPE_VERSION} alone. Build it with the version of "
               "EDA Helper that wrote the recipe, or run explore again.")
    for step in recipe["steps"]:
        if step["function"] not in STEPS and step["function"] not in REPLAY_STEPS:
            refuse(f"This recipe has the step {step['function']!r}, which this Toolbox can't "
                   "write in a script. Build it with the version of EDA Helper that wrote the "
                   "recipe, or run explore again.")


def _written_as(function: str) -> _Step:
    """How the step that calls `function` is written: this module's way, or the Replay script's
    for a step that is the same in both."""
    return STEPS[function] if function in STEPS else REPLAY_STEPS[function]


def _way_of_predicting(name: str) -> Callable[..., object]:
    """The function of the weights' own code that has the name `name`."""
    ways = {code[-1].__name__: code[-1] for code in FORM_CODE.values()}
    if name not in ways:
        refuse(f"This Toolbox has no way of predicting called {name!r}. Build the script with "
               "the version of EDA Helper that wrote the recipe, or run explore again.")
    return ways[name]


def _steps_text_of(steps: list[dict[str, object]], saved: dict[str, object]) -> str:
    """The body of the script's `predict`: each step as one call, those in a row of one function
    under one number and reason. A value too long for a step is added to `saved`."""
    lines = []
    alike = groupby(steps, key=lambda step: (step["function"], step.get("reads", ""),
                                             step.get("note", "")))
    for number, ((function, reads, note), calls) in enumerate(alike, start=1):
        written = _written_as(function)
        if reads:
            written = replace(written, reads=reads)
        given = [step["parameters"] for step in calls]
        why = f"{note} {written.comment_on(given)}".strip()
        lines += ["", *_comment_lines_of(f"{number}. {why}")]
        for parameters in given:
            lines += _call_lines_of(written, _move_long_values(function, parameters,
                                                                saved))
    return "\n".join(lines[1:])


def _move_long_values(function: str, parameters: dict[str, object], saved: dict[str, object]
                      ) -> dict[str, object]:
    """Move each value too long for a step from the `parameters` of a call of `function` to
    `saved`. Return the parameters with each of those named there."""
    written = {}
    for name, value in parameters.items():
        if name == "by":
            value = _Code(text=value)
        elif len(_flat_literal_of(value)) > _LONGEST_IN_A_STEP:
            about = parameters.get("name", parameters.get("source", ""))
            key = f"{about}: {name}" if about else name
            if saved.get(key, value) != value:
                key = f"{function}: {key}"
            saved[key] = value
            value = _Code(text=f"SAVED[{_flat_literal_of(key)}]")
        written[name] = value
    return written


# --- What each step learned from the Training rows --------------------------------------------


@dataclass(frozen=True, kw_only=True)
class _TrainingRows:
    """The rows one Target's models were fitted on, from its Clean dataset `folder`: `split`, as
    a Replay script reads it, and each cleaned column (`cleaned`), read once. `learned` holds,
    by each step of a Replay script, the steps of a predicting script in its place, so nothing
    is learned twice for a Target's models. `made` holds what a step gave: its columns, and what
    it noted in `split`. These are as long as the data, so only one model's are held at a time
    (`let_go_of_all_but`)."""

    folder: Path
    split: dict[str, object]
    cleaned: dict[str, pd.Series] = field(default_factory=dict)
    learned: dict[str, list[dict[str, object]]] = field(default_factory=dict)
    made: dict[str, tuple[dict[str, pd.Series], dict[str, object]]] = field(
        default_factory=dict)

    def columns_of(self, columns: dict[str, dict[str, object]]) -> dict[str, pd.Series]:
        """The cleaned `columns`, each given with its type."""
        unread = {name: column for name, column in columns.items() if name not in self.cleaned}
        self.cleaned.update(replay_functions.clean_dataset_columns(
            self.folder, unread, len(self.split["row"])))
        return {name: self.cleaned[name] for name in columns}

    def let_go_of_all_but(self, steps: list[dict[str, object]]) -> None:
        """Let go of what every step but `steps`, those of the next model, gave."""
        kept = {_key_of(step) for step in steps}
        for key in [key for key in self.made if key not in kept]:
            del self.made[key]

    def run(self, step: dict[str, object], columns: dict[str, pd.Series],
            split: dict[str, object]) -> list[dict[str, object]]:
        """Run the Replay script's `step` on `columns` and `split`, and return the steps a
        predicting script has in its place."""
        key, function, given = _key_of(step), step["function"], step["parameters"]
        if key not in self.learned:
            self.learned[key] = [step]
            if function in _LEARNED:
                self.learned[key] = _LEARNED[function](columns, split, given)
        if key not in self.made:
            before, noted_before = dict(columns), dict(split)
            written = REPLAY_STEPS[function]
            reads = [split] if written.reads == "columns, split" else []
            written.function(columns, *reads, **given)
            self.made[key] = _changed_in(columns, before), _changed_in(split, noted_before)
        made, noted = self.made[key]
        columns |= made
        split |= noted
        return self.learned[key]


def _key_of(step: dict[str, object]) -> str:
    """A step as text, the same for two models that share it."""
    return json.dumps(step, ensure_ascii=False)


def _changed_in(now: dict[str, object], before: dict[str, object]) -> dict[str, object]:
    """What `now` holds that `before` didn't, or held another of."""
    return {name: value for name, value in now.items()
            if name not in before or before[name] is not value}


def _numbers_by_level(numbers: pd.Series) -> dict[str, float]:
    """The finite `numbers`, by the level each is indexed by."""
    finite = numbers[np.isfinite(numbers.to_numpy(dtype=np.float64))].astype(np.float64)
    finite.index = finite.index.astype(str)
    return finite.to_dict()


def _fill_learned(columns: dict[str, pd.Series], split: dict[str, object], source: str, how: str
                  ) -> float:
    """The Training mean, median or mode of `source`, as `how` says."""
    values = columns[source].to_numpy(dtype=np.float64)
    known = values[split["is_filled_from"] & ~np.isnan(values)]
    if not len(known):
        raise ValueError(f"{source} has no value on any Training row, so its missing values "
                         "can't be filled.")
    return _fill_value_of(known, how)


def _with_fill(columns: dict[str, pd.Series], split: dict[str, object],
               given: dict[str, object]) -> dict[str, object]:
    """The parameter that fills a feature's source, for a step that reads it filled."""
    if given.get("fill") is None:
        return {}
    return {"fill": _fill_learned(columns, split, given["source"], given["fill"])}


def _clipping_learned(columns: dict[str, pd.Series], split: dict[str, object],
                      given: dict[str, object]) -> list[dict[str, object]]:
    """The limits of a number's clipping."""
    low, high = exact_quantiles(replay_functions.training_numbers_of(
        columns, split, given["source"]), list(CLIPPING_QUANTILES))
    return [_step("add_clipped_at", name=given["name"], source=given["source"], low=float(low),
                  high=float(high), **_with_fill(columns, split, given))]


def _bins_learned(columns: dict[str, pd.Series], split: dict[str, object],
                  given: dict[str, object]) -> list[dict[str, object]]:
    """Where a number's ranges are cut."""
    values = replay_functions.training_numbers_of(columns, split, given["source"])
    edges = exact_quantiles(values, np.linspace(0, 1, given["bins"] + 1).tolist())
    return [_step("add_bins_cut_at", name=given["name"], source=given["source"],
                  cuts=[float(edge) for edge in edges[1:-1]],
                  **_with_fill(columns, split, given))]


def _splines_learned(columns: dict[str, pd.Series], split: dict[str, object],
                     given: dict[str, object]) -> list[dict[str, object]]:
    """Where a number's curves join."""
    values = replay_functions.training_numbers_of(columns, split, given["source"])
    knots = exact_quantiles(values, np.linspace(0, 1, _SPLINE_KNOT_COUNT).tolist())
    return [_step("add_splines_through", names=given["names"], source=given["source"],
                  knots=[float(knot) for knot in knots], **_with_fill(columns, split, given))]


def _training_levels_of(columns: dict[str, pd.Series], name: str, rows: np.ndarray
                        ) -> pd.Series:
    """The level of the category `name` on each of the `rows`, as text."""
    return pd.Series(functions.level_texts_of(columns[name])[rows], dtype=object)


def _level_counts_learned(columns: dict[str, pd.Series], split: dict[str, object],
                          given: dict[str, object]) -> list[dict[str, object]]:
    """How many Training rows hold each level, missing as one of its own."""
    levels = _training_levels_of(columns, given["source"],
                                 replay_functions.training_rows_of(split))
    return [_step("add_level_values", name=given["name"], source=given["source"],
                  by_level=_numbers_by_level(levels.value_counts()), otherwise=0.0,
                  missing=float(levels.isna().sum()))]


def _group_count_learned(columns: dict[str, pd.Series], split: dict[str, object],
                         given: dict[str, object]) -> list[dict[str, object]]:
    """How many Training rows each group has. A missing group has none."""
    (step,) = _level_counts_learned(columns, split, given)
    step["parameters"]["missing"] = None
    return [step]


def _target_means_learned(columns: dict[str, pd.Series], split: dict[str, object],
                          given: dict[str, object]) -> list[dict[str, object]]:
    """The mean Target at each level, or each class's share of it. A new row's Unit is in no
    Training row, so nothing is left out of it."""
    training = replay_functions.training_rows_of(split) & ~np.isnan(split["target"])
    levels = _training_levels_of(columns, given["source"], training)
    steps = []
    for name, code in zip(given["names"], given["classes"], strict=True):
        signal = pd.Series(np.asarray(target_signal(split["target"], code)[training],
                                      dtype=np.float64))
        overall = json_number_of(signal.mean())
        missing = overall
        if levels.isna().any():
            missing = json_number_of(signal[levels.isna()].mean())
        steps.append(_step("add_level_values", name=name, source=given["source"],
                           by_level=_numbers_by_level(signal.groupby(levels).mean()),
                           otherwise=overall, missing=missing))
    return steps


def _words_learned(columns: dict[str, pd.Series], split: dict[str, object],
                   given: dict[str, object]) -> list[dict[str, object]]:
    """The words a bag of words keeps, by the names of their columns."""
    source = given["source"]
    training = np.flatnonzero(replay_functions.training_rows_of(split))
    bag = fit_bag_of_words(columns[source].astype(object), split["split_units"], training,
                           terms=given["most_terms"], pairs=given["pairs"],
                           stop_words=tuple(given["stop_words"]))
    made = dict(columns)
    replay_functions.add_bag_of_words(made, split, **given)
    words = {f"{source}_term_{word.replace(' ', '_')}": word for word in bag.terms}
    return [_step("add_words_held", source=source,
                  words={name: str(word) for name, word in words.items() if name in made},
                  pairs=given["pairs"], stop_words=given["stop_words"])]


def _word_mixes_learned(columns: dict[str, pd.Series], split: dict[str, object],
                        given: dict[str, object]) -> list[dict[str, object]]:
    """Each word's weight, and its part in each of the text's components."""
    source = given["source"]
    mixes = fit_tfidf(columns[source].astype(object).rename(source), split["split_units"],
                      np.flatnonzero(replay_functions.training_rows_of(split)),
                      stop_words=tuple(given["stop_words"]))
    parts = mixes.loadings["loading"].to_numpy().reshape(len(mixes.components), -1)
    return [_step("add_word_mixes", names=[f"{source}_{name}" for name in mixes.components],
                  source=source, words=[str(word) for word in mixes._terms],
                  word_weights=mixes._weighting.idf_.tolist(), mixes=parts.tolist(),
                  stop_words=given["stop_words"])]


def _clusters_learned(columns: dict[str, pd.Series], split: dict[str, object],
                      given: dict[str, object]) -> list[dict[str, object]]:
    """The centre of each group of near places."""
    places, present = replay_functions.places_of(columns, [given["lat"], given["lon"]])
    training = replay_functions.training_rows_of(split)[present]
    found = fit_location_clusters(*(values[training] for values in places), given["clusters"],
                                  seed=given["seed"])
    return [_step("add_nearest_cluster", name=given["name"], lat=given["lat"], lon=given["lon"],
                  centres=found.centres.tolist())]


def _nearest_site_given(columns: dict[str, pd.Series], split: dict[str, object],
                        given: dict[str, object]) -> list[dict[str, object]]:
    """The nearest site, which learns nothing but can't be read where no new row has a place."""
    return [_step("add_nearest_site_if_placed", **given)]


def _sites_within_given(columns: dict[str, pd.Series], split: dict[str, object],
                        given: dict[str, object]) -> list[dict[str, object]]:
    """The count of near sites, as `_nearest_site_given`."""
    return [_step("add_sites_within_if_placed", **given)]


def _history_given(columns: dict[str, pd.Series], split: dict[str, object],
                   given: dict[str, object]) -> list[dict[str, object]]:
    """A Unit's earlier rows, which the script reads from the Study."""
    return [_step("add_history_with_earlier", **given)]


def _group_summaries_learned(columns: dict[str, pd.Series], split: dict[str, object],
                             given: dict[str, object]) -> list[dict[str, object]]:
    """A group's Training rows, which the script reads from the Study."""
    return [_step("add_group_summaries_with_earlier",
                  **given | _with_fill(columns, split, given))]


def _fill_step_learned(columns: dict[str, pd.Series], split: dict[str, object],
                       given: dict[str, object]) -> list[dict[str, object]]:
    """The value a column's gaps are filled with. A category with none on Training rows has no
    level for them."""
    name, how = given["name"], given["how"]
    if how != MISSING_LEVEL_FILL:
        mark = {} if given.get("mark", True) else {"mark": False}
        return [_step("fill_with", name=name, value=_fill_learned(columns, split, name, how),
                      how=how, **mark)]
    if columns[name].notna().to_numpy()[split["is_filled_from"]].all():
        return []
    return [_step("fill_with_level", name=name, level=MISSING_LEVEL)]


def _product_learned(columns: dict[str, pd.Series], split: dict[str, object],
                     given: dict[str, object]) -> list[dict[str, object]]:
    """The middle value taken from each number: the Run file's, or its Training median over the
    rows that weren't filled."""
    centers = given["centers"]
    if centers is None:
        known = {}
        for number in given["numbers"]:
            known[number] = columns[number]
            if indicator_name(number) in columns:
                known[number] = known[number].mask(columns[indicator_name(number)] == 1)
        centers = training_centers_of(known, tuple(given["numbers"]),
                                      replay_functions.interaction_rows_of(split))
    return [_step("add_product_about", name=given["name"], numbers=given["numbers"],
                  centers=[float(center) for center in centers])]


def _slopes_learned(columns: dict[str, pd.Series], split: dict[str, object],
                    given: dict[str, object]) -> list[dict[str, object]]:
    """The levels that have a slope of their own, by the names of their columns."""
    made = dict(columns)
    replay_functions.add_slopes_by_level(made, split, **given)
    name, category = given["name"], columns[given["category"]]
    levels = {column: column.removeprefix(f"{name}=") for column in made
              if column.startswith(f"{name}=") and column not in columns}
    codes, count = pd.factorize(category)[0], len(category.cat.categories)
    ranked = ranked_training_levels_of(codes, count,
                                       replay_functions.interaction_rows_of(split))
    return [_step("add_slopes_at_levels", name=name, number=given["number"],
                  category=given["category"], levels=levels, others=len(ranked) > len(levels))]


def _deviation_learned(columns: dict[str, pd.Series], split: dict[str, object],
                       given: dict[str, object]) -> list[dict[str, object]]:
    """The mean of a number at each level."""
    rows = replay_functions.interaction_rows_of(split)
    numbers = pd.Series(numbers_of(columns[given["number"]])[rows])
    levels = _training_levels_of(columns, given["category"], rows)
    return [_step("add_deviation_from_mean", **given,
                  means=_numbers_by_level(numbers.groupby(levels).mean()))]


def _joined_texts_of(columns: dict[str, pd.Series], categories: list[str]) -> pd.DataFrame:
    """Each row's level of each of `categories`, as text."""
    return pd.DataFrame({str(place): functions.level_texts_of(columns[category])
                         for place, category in enumerate(categories)}, dtype=object)


def _joined_levels_learned(columns: dict[str, pd.Series], split: dict[str, object],
                           given: dict[str, object]) -> list[dict[str, object]]:
    """The levels of the categories that make a level of their own together, and its name."""
    made = dict(columns)
    replay_functions.add_combined(made, split, **given)
    joined = made[given["name"]]
    other = str(joined.cat.categories[-1])
    texts = _joined_texts_of(columns, given["categories"])
    texts["value"] = functions.level_texts_of(joined)
    named = texts[texts["value"].notna() & (texts["value"] != other)].drop_duplicates()
    levels = joined.cat.categories[:-1].rename("value")
    in_order = named.set_index("value").reindex(levels).reset_index()
    return [_step("add_joined_levels", name=given["name"], categories=given["categories"],
                  joined=in_order[list(texts)].to_numpy(dtype=object).tolist(), other=other)]


def _joined_means_learned(columns: dict[str, pd.Series], split: dict[str, object],
                          given: dict[str, object]) -> list[dict[str, object]]:
    """The mean Target at the levels Training rows hold together, a row that lacks one of them
    counted as levels of their own."""
    rows = replay_functions.interaction_rows_of(split)
    texts = _joined_texts_of(columns, given["categories"])[rows].reset_index(drop=True)
    target = pd.Series(split["target"][rows])
    overall = missing = float(target.mean())
    lacks_one = texts.isna().any(axis=1)
    if lacks_one.any():
        missing = float(target[lacks_one].mean())
    means = target.groupby([texts[name] for name in texts]).mean().reset_index()
    return [_step("add_joined_means", name=given["name"], categories=given["categories"],
                  joined=means.to_numpy(dtype=object).tolist(), otherwise=overall,
                  missing=missing)]


def _levels_record_of(name: str, levels: list[str], pooled: pd.DataFrame, *, keep_missing: bool
                      ) -> dict[str, object]:
    """How a model reads the levels of `name`, as `levels_as_read` takes it: `levels`, those it
    reads; the one every other is pooled into, where it has one; and those that only held-back
    rows hold, where the run read them as the first."""
    own = pooled[pooled["predictor"] == name]
    record = {"levels": [str(level) for level in levels], "other": None, "as_first": []}
    if own.empty:
        return record
    if keep_missing and levels and not own["training_rows"].any():
        return record | {"as_first": [str(level) for level in own["level"]]}
    return record | {"other": str(levels[-1])}


def _with_missing_as(record: dict[str, object], has_missing: bool) -> dict[str, object]:
    """`record` with what the model reads a missing value as: its level for them, where Training
    rows had any (`has_missing`), or None."""
    missing = None
    if has_missing:
        missing = MISSING_LEVEL if MISSING_LEVEL in record["levels"] else record["other"]
    return record | {"missing": missing}


def _rule_learned(columns: dict[str, pd.Series], split: dict[str, object],
                  given: dict[str, object]) -> list[dict[str, object]]:
    """A rule's categories, whose levels its conditions number in the Clean dataset's order."""
    categories = {}
    for condition in given["conditions"]:
        column = columns[condition["column"]]
        if isinstance(column.dtype, pd.CategoricalDtype):
            record = {"levels": column.cat.categories.astype(str).tolist(), "other": None,
                      "as_first": []}
            categories[condition["column"]] = _with_missing_as(record, has_missing=False)
    if not categories:
        return [_step("add_rule", **given)]
    return [_step("add_rule_by_levels", **given, categories=categories)]


def _pooled_rule_learned(columns: dict[str, pd.Series], split: dict[str, object],
                         given: dict[str, object]) -> list[dict[str, object]]:
    """A rule's categories, as the tree read them once their rare levels were pooled."""
    named = list(dict.fromkeys(condition["column"] for condition in given["conditions"]))
    _, levels, pooled = _pooled_predictors_of(
        columns, named, split["is_read"] & replay_functions.training_rows_of(split),
        frozenset(given["unpooled"]), keep_missing=given["features"])
    categories = {name: _with_missing_as(
                      _levels_record_of(name, levels[name], pooled,
                                        keep_missing=given["features"]), has_missing=False)
                  for name in levels}
    if not categories:
        return [_step("add_rule", name=given["name"], conditions=given["conditions"])]
    return [_step("add_rule_by_levels", name=given["name"], conditions=given["conditions"],
                  categories=categories)]


# What each step of a Replay script that learns from the Training rows learned, as the steps a
# predicting script has in its place. Every other step is the same in both.
_LEARNED: dict[str, Callable[[dict[str, pd.Series], dict[str, object], dict[str, object]],
                             list[dict[str, object]]]] = {
    "add_clipped": _clipping_learned,
    "add_quantile_bins": _bins_learned,
    "add_splines": _splines_learned,
    "add_level_counts": _level_counts_learned,
    "add_group_count": _group_count_learned,
    "add_group_summaries": _group_summaries_learned,
    "add_target_means": _target_means_learned,
    "add_history": _history_given,
    "add_bag_of_words": _words_learned,
    "add_text_components": _word_mixes_learned,
    "add_place_cluster": _clusters_learned,
    "add_nearest_site": _nearest_site_given,
    "add_sites_within": _sites_within_given,
    "fill_missing": _fill_step_learned,
    "add_centered_product": _product_learned,
    "add_slopes_by_level": _slopes_learned,
    "add_deviation_from_group": _deviation_learned,
    "add_combined": _joined_levels_learned,
    "add_combined_means": _joined_means_learned,
    "add_rule": _rule_learned,
    "add_rule_on_pooled_levels": _pooled_rule_learned,
}
# The steps of a Replay script that a predicting one has nothing in place of, and those that
# change a category's levels, before which its new levels are noted.
_TARGET_STEP = "note_targets_and_units"
_LEVELS_READ_FROM = ("keep_top_levels", "fill_missing", "add_ratio", "add_centered_product",
                     "add_slopes_by_level", "add_deviation_from_group", "add_combined",
                     "add_combined_means", "add_rule", "add_rule_on_pooled_levels",
                     "prepare_rows", "follow_units")
# The steps that read the Study's own rows, by the parameters that name the columns they read.
_READS_EARLIER = {"add_history_with_earlier": ("source", "unit", "date"),
                  "add_group_summaries_with_earlier": ("source", "group"),
                  "leave_own_unit_out": ("categories", "unit", "target")}


def _categories_read(columns: dict[str, pd.Series], split: dict[str, object],
                     given: dict[str, object]
                     ) -> tuple[dict[str, dict[str, object]], np.ndarray]:
    """How the model reads each category among its Predictors, by the parameters of the step
    `prepare_rows`, and which rows it was fitted on."""
    _, _, present = replay_functions.targets_and_units_of(columns, given["target"],
                                                          given["unit"])
    training = present & replay_functions.training_rows_of(split)
    fitted = training & split["is_read"]
    tested = given.get("tested", [])
    read, categories = {}, {}
    for name in given["predictors"]:
        read[name] = columns[name]
        if isinstance(columns[name].dtype, pd.CategoricalDtype):
            read[name] = replay_functions.with_missing_level(columns[name], training)
        fitted = fitted & read[name].notna().to_numpy()
    others = [name for name in given["predictors"] if name not in tested]
    for names, unpooled, keep_missing in ((others, given["unpooled"], given["features"]),
                                          (tested, tested, True)):
        _, levels, pooled = _pooled_predictors_of(read, names, fitted, frozenset(unpooled),
                                                  keep_missing=keep_missing)
        for name in levels:
            record = _levels_record_of(name, levels[name], pooled, keep_missing=keep_missing)
            categories[name] = _with_missing_as(
                record, len(read[name].cat.categories) > len(columns[name].cat.categories))
    return categories, fitted


def _followed_categories_read(columns: dict[str, pd.Series], split: dict[str, object],
                              given: dict[str, object]
                              ) -> tuple[dict[str, dict[str, object]], np.ndarray]:
    """`_categories_read` for a model of the time until an event, by the parameters of the step
    `follow_units`."""
    followed = replay_functions.follow_units(columns, split, **given)
    at = np.flatnonzero(np.isin(split["part"], [0, 1]) & ~split["left_out"])
    fitted = np.zeros(len(split["part"]), dtype=bool)
    fitted[at[followed["part"] == 0]] = True
    categories = {}
    for name in given["predictors"]:
        if given["types"][name] in CHANCE_TYPES:
            read = _cox_category_of(followed["columns"][name], followed["part"] == 0)
            record = {"levels": list(read.kept), "other": None, "as_first": []}
            if read.pooled:
                record |= {"levels": [*read.kept, read.other], "other": read.other}
            categories[name] = _with_missing_as(record,
                                                MISSING_LEVEL in {*read.kept, *read.pooled})
    return categories, fitted


def _ranges_of(columns: dict[str, pd.Series], names: list[str], fitted: np.ndarray
               ) -> dict[str, list[float]]:
    """The lowest and highest value of each of `names`, all numbers, on the `fitted` rows. A
    column of only 0 and 1 has no range to be outside."""
    ranges = {}
    for name in names:
        values = numbers_of(columns[name])[fitted]
        if len(values) and not np.isin(values, (0.0, 1.0)).all():
            ranges[name] = [float(values.min()), float(values.max())]
    return ranges


# --- A model's recipe -------------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class _SavedModel:
    """What a predicting script's recipe is made from: the `model` as the run log has it, with
    the Predictors its interval reads too; its Model `card`; the straight lines its interval is
    measured from (`ends`), or None; and what prepare saved of its Clean dataset (`origin`)."""

    model: ReplayedModel
    card: dict[str, object]
    ends: dict[str, object] | None
    origin: CleanOrigin

    def interval(self) -> dict[str, object]:
        """The width of its interval, pooled and by each category of its own, as `add_intervals`
        takes it; empty for a model with none."""
        if self.why_no_interval() is not None or not _interval_levels_of(self.card):
            return {}
        width: dict[str, object] = {"half_width": None, "by_group": {}}
        for level in _interval_levels_of(self.card):
            name = level["grouping_column"]
            if not name:
                width["half_width"] = level["half_width"]
                continue
            if name not in self.origin.types:
                continue
            group = width["by_group"].setdefault(name, {"levels": {}, "few": []})
            if level["uses_pooled"]:
                group["few"].append(level["level"])
            else:
                group["levels"][level["level"]] = level["half_width"]
        if self.ends is not None:
            width["ends"] = self.ends
        return width

    def why_no_interval(self) -> str | None:
        """Why its predictions of a number have no interval, as the end of a sentence; None
        where they have one, and for classes and a time until an event, which never do."""
        if self.model.follow_up or self.model.target_read["target_type"] not in NUMBER_TYPES:
            return None
        if not _interval_levels_of(self.card):
            return "the run calibrated none for this model"
        if _is_measured_from_lines(self.card) and self.ends is None:
            return ("its skewed Target's interval is measured from two fitted lines, which the "
                    "run doesn't have")
        return None

    def behind(self, names: list[str]) -> list[str]:
        """The columns `names` and each column one of them is made from, in turn. A feature's
        Unit key only says whose rows it was learned from."""
        if self.model.is_network:
            return names
        features = {}
        for name, feature in self.model.features.items():
            settings = {key: value for key, value in feature["settings"].items()
                        if key != "unit"}
            features[name] = feature | {"settings": settings}
        return replace(self.model, features=features,
                       fitted=self.model.fitted | {"predictors": names}).names_behind()

    def columns_behind(self, names: list[str]) -> list[str]:
        """Those of `behind` that the Clean dataset holds, not made by explore."""
        if self.model.is_network:
            return names
        made = {*self.model.features, *self.model.interactions, *self.model.marks_of_fills()}
        return [name for name in self.behind(names) if name not in made]


def _interval_levels_of(card: dict[str, object]) -> list[dict[str, object]]:
    """The half widths of the interval a Model `card` calibrated, pooled and by level; none for
    a card with no interval of a number."""
    conformal = card.get("conformal")
    if not conformal or "half_width" not in conformal["levels"][0]:
        return []
    return conformal["levels"]


def _is_measured_from_lines(card: dict[str, object]) -> bool:
    """Whether the interval of a Model `card` widens a skewed Target's two straight lines."""
    levels = _interval_levels_of(card)
    return bool(levels) and bool(levels[0].get("quantile_ends"))


def _raw_types_of(saved: _SavedModel, names: list[str]) -> dict[str, dict[str, object]]:
    """The type of each Raw data column that the columns `names` are read or made from."""
    types = {}
    for name in names:
        if name not in saved.model.columns and name in saved.origin.types:
            types[name] = saved.origin.types[name]
            continue
        for raw_name in saved.model.raw_columns_of(name):
            types[raw_name] = saved.model.column(raw_name)["type"]
    return types


def _recipe_of(saved: _SavedModel, training: _TrainingRows, run_folder: Path
               ) -> dict[str, object]:
    """The recipe of the script that predicts with `saved`, a model of the run in
    `run_folder`."""
    model, interval = saved.model, saved.interval()
    replayed = _data_steps_of(model)
    given = {step["function"]: step["parameters"] for step in replayed}
    scripts = given.get("load_cleaning_scripts", {"scripts": {}})["scripts"]
    groups = list(interval.get("by_group", {}))
    known = [*saved.origin.types]
    for source in saved.origin.sources:
        known += source.get("columns", [])
    weights = [Path(path) for path in model.fitted["weight_files"]]
    (facts,) = [path for path in weights if path.suffix == ".json"]
    form = json.loads((run_folder / facts).read_text(encoding="utf-8"))["form"]
    made = _made_steps_of(saved, training, replayed, scripts)
    units = [step["parameters"]["unit"] for step in made
             if step["function"] == "leave_own_unit_out"]
    names = [*saved.columns_behind(model.predictors()), *units, *groups]
    steps = [
        _step("load_weights", folder=facts.parent.as_posix(), files=saved.card["weight_files"]),
        _step("read_new_rows", columns=_raw_types_of(saved, names),
              known=list(dict.fromkeys(known)), sources=list(given["read_split"]["sources"]),
              scripts=scripts)]
    if groups:
        steps.append(_step("group_labels_of", names=groups))
    steps += [*made, _step("predict_rows", by=FORM_CODE[form][-1].__name__)]
    if interval:
        steps.append(_step("add_intervals", **interval))
        if not groups:
            steps[-1]["reads"] = "predictions, rows, {}, unusual"
    elif saved.why_no_interval() is not None:
        steps.append(_step("tell_no_interval", why=saved.why_no_interval()))
    return {"version": RECIPE_VERSION, "model": model.name, "steps": steps,
            "versions": model.versions}


def _made_steps_of(saved: _SavedModel, training: _TrainingRows,
                   replayed: list[dict[str, object]], scripts: dict[str, dict[str, str]]
                   ) -> list[dict[str, object]]:
    """The steps that make the Predictors of `saved` and read them as the model does, each in
    place of one of the Replay script's (`replayed`), which are run on the `training` rows."""
    training.let_go_of_all_but(replayed)
    given = {step["function"]: step["parameters"] for step in replayed}
    columns = training.columns_of(given["read_columns"]["columns"])
    split = dict(training.split)
    behind = saved.columns_behind(saved.model.predictors())
    earlier = _step("read_earlier_rows", sources=given["read_columns"]["sources"],
                    clean_dataset=saved.model.dataset, columns={}, scripts=scripts,
                    split=given["read_split"])
    steps, every_step, copied = [], [], []
    is_noted = False
    functions_of = [step["function"] for step in replayed]
    for step in replayed[functions_of.index("read_columns") + 1:]:
        function, own = step["function"], step["parameters"]
        if function in _LEVELS_READ_FROM and not is_noted:
            is_noted = True
            steps += _new_levels_step_of(saved.model, columns, split, replayed)
        if function in ("prepare_rows", "follow_units"):
            steps.append(_rows_step_of(step, columns, split))
            break
        its_steps = [*training.run(step, columns, split),
                     *_own_unit_step_of(saved.model, step, split)]
        reads = _earlier_columns_of(its_steps)
        if reads:
            if earlier not in steps:
                steps.append(earlier)
            read_there = earlier["parameters"]["columns"]
            read_there |= _raw_types_of(saved, saved.columns_behind(reads))
            steps += _repeat_on_earlier(every_step, saved.behind(reads), copied)
        every_step += its_steps
        # A column prepare made can be one that no new row needs, such as the Target.
        is_needed = own.get("name", "") in behind or own.get("name") not in saved.model.columns
        if is_needed and function != _TARGET_STEP:
            steps += its_steps
    return steps


def _rows_step_of(step: dict[str, object], columns: dict[str, pd.Series],
                  split: dict[str, object]) -> dict[str, object]:
    """The step that reads the Predictors as the model does, in place of the Replay script's
    `step` that makes the rows it is fitted on."""
    given = step["parameters"]
    if step["function"] == "prepare_rows":
        categories, fitted = _categories_read(columns, split, given)
    else:
        categories, fitted = _followed_categories_read(columns, split, given)
    numbers = [name for name in given["predictors"] if name not in categories]
    return _step("rows_as_read", predictors=given["predictors"], categories=categories,
                 ranges=_ranges_of(columns, numbers, fitted))


def _own_unit_step_of(model: ReplayedModel, step: dict[str, object], split: dict[str, object]
                      ) -> list[dict[str, object]]:
    """The step that takes a row's own Unit out of the mean Target the Replay script's `step`
    makes, where the run held back rows of a Unit that Training rows hold too; else none, since
    a new row's Unit is then as new as theirs were."""
    given = step["parameters"]
    if step["function"] == "add_target_means":
        names, categories, classes = given["names"], [given["source"]], given["classes"]
        unit, units = model.features[names[0]]["settings"].get("unit"), "split_units"
    elif step["function"] == "add_combined_means":
        names, categories, classes = [given["name"]], given["categories"], [None]
        unit, units = model.target_read["unit_key"], "units"
    else:
        return []
    training = replay_functions.training_rows_of(split)
    held_back = split["is_read"] & (split["part"] > 0)
    if (unit is None or model.column(unit)["sources"]
            or not np.isin(split[units][held_back], split[units][training]).any()):
        return []
    return [_step("leave_own_unit_out", names=names, categories=categories, unit=unit,
                  target=model.target, classes=classes)]


def _earlier_columns_of(steps: list[dict[str, object]]) -> list[str]:
    """The columns of the Study's own rows that `steps` read."""
    names: dict[str, None] = {}
    for step in steps:
        if step["function"] in _READS_EARLIER:
            for parameter in _READS_EARLIER[step["function"]]:
                value = step["parameters"][parameter]
                names |= dict.fromkeys(value if isinstance(value, list) else [value])
    return list(names)


def _repeat_on_earlier(steps: list[dict[str, object]], names: list[str],
                       copied: list[dict[str, object]]) -> list[dict[str, object]]:
    """Repeat each of `steps` that makes or changes one of the columns `names` on the Study's
    own rows in place of the new ones, and return the steps that do. Those repeated already are
    in `copied`, which gains the new ones."""
    copies = []
    for step in steps:
        given = step["parameters"]
        if step in copied or not {given.get("name"), *given.get("names", [])} & set(names):
            continue
        copied.append(step)
        reads = _written_as(step["function"]).reads
        reads = reads.replace("columns", 'earlier["columns"]').replace("unusual", "{}")
        copies.append(step | {"reads": reads,
                              "note": "Do the same for the Study's own rows."})
    return copies


def _new_levels_step_of(model: ReplayedModel, columns: dict[str, pd.Series],
                        split: dict[str, object], replayed: list[dict[str, object]]
                        ) -> list[dict[str, object]]:
    """The step that notes a level no Training row held, of each category that `model` reads, or
    that a number learned by level or an interaction of its is made from; none where it reads no
    such category. The ranges of a number, and yes and no, are the same whatever the rows."""
    names = dict.fromkeys(model.predictors())
    for made in model.interactions_read().values():
        names |= dict.fromkeys(made["sources"])
    for step in replayed:
        if step["function"] in ("add_level_counts", "add_group_count", "add_target_means"):
            names[step["parameters"]["source"]] = None
    training = replay_functions.training_rows_of(split)
    seen = {}
    for name in names:
        if (name not in columns or not isinstance(columns[name].dtype, pd.CategoricalDtype)
                or columns[name].cat.categories.dtype.kind == "b"
                or model.features.get(name, {}).get("kind") == "quantile bins"):
            continue
        levels = _training_levels_of(columns, name, training)
        seen[name] = sorted(levels.dropna().unique().tolist())
    return [_step("note_new_levels", seen=seen)] if seen else []


# --- Writing the scripts of a run -------------------------------------------------------------


def _saved_model_of(model: ReplayedModel, models: dict[str, ReplayedModel],
                    card: dict[str, object], setup: dict[str, object], origin: CleanOrigin
                    ) -> _SavedModel:
    """What the recipe of `model` is made from. Where its interval is measured from two lines,
    it takes the Predictors of those too, whose rows of the log the other `models` of its Target
    hold."""
    key = NETWORK_INTERVAL_ENDS if model.is_network else INTERVAL_ENDS
    ends = setup.get(key)
    if not _is_measured_from_lines(card) or ends is None or "predictors" not in ends:
        return _SavedModel(model=model, card=card, ends=None, origin=origin)
    logged = {part: dict(getattr(model, part)) for part in (
        "columns", "features", "fills", "interactions", "levels_kept")}
    for other in models.values():
        if other.target == model.target and not other.is_network:
            for part, own in logged.items():
                logged[part] = getattr(other, part) | own
    predictors = list(dict.fromkeys([*model.predictors(), *ends["predictors"]]))
    model = replace(model, fitted=model.fitted | {"predictors": predictors}, **logged)
    return _SavedModel(model=model, card=card, ends=ends, origin=origin)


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
    trainings: dict[str, _TrainingRows] = {}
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
        saved = _saved_model_of(model, models, cards[name], setup, by_dataset[model.dataset])
        try:
            recipe = _recipe_of(saved, _training_rows_of(saved, packet, trainings), run_folder)
        except (ValueError, OSError, Refused) as error:
            reasons[name] = ("what it learned couldn't be read again from its Clean dataset or "
                             f"weights: {str(error).removesuffix('.')}")
        else:
            scripts[name] = _write_recipe(packet, name, recipe)
            if saved.why_no_interval() is not None:
                without_interval[name] = saved.why_no_interval()
    if models:
        with (packet / README_FILE).open("a", encoding="utf-8", newline="\n") as readme:
            readme.write(_readme_of(list(scripts.values()), reasons, without_interval))
    return (_files_of_each(packet, list(models), scripts),
            _predict_html(list(scripts.values()), reasons, without_interval))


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
    if model.dataset not in origins:
        return f"its Clean dataset {model.dataset} isn't in the Study any more"
    # It makes the same columns as a Replay script, so it waits for the same.
    return reason_without_script_of(model)


def _training_rows_of(saved: _SavedModel, packet: Path, trainings: dict[str, _TrainingRows]
                      ) -> _TrainingRows:
    """The Training rows of `saved`, from `trainings` where a model before it read the same."""
    (given,) = [step["parameters"] for step in _data_steps_of(saved.model)
                if step["function"] == "read_split"]
    key = json.dumps(given, ensure_ascii=False)
    if key not in trainings:
        trainings[key] = _TrainingRows(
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


_README = """
## Predict new rows with a saved model

A script in the `predict` folder reads a file of new rows and writes it again with a prediction
beside each row. It never fits the model: it opens the weights the run saved, and reads the new
rows as the run read its own. It doesn't need EDA Helper.

1. Save the new rows as a CSV file in UTF-8, with the column names of the Raw data. The Target
   isn't needed.
2. Open a terminal in this folder and run the script of the model you want, which its Model card
   in the Report names. After the script, name the file to read, then the file to write. For
   example:

{commands}

3. Open the file it wrote. It has your rows in their order, then `prediction` with the two ends
   of its interval, or `chance_` and each class, or `share_without_event_` and a number of days,
   and last `uncertain_because`: what was unusual about the row.

A new level, a missing value, a column that isn't there or another version is counted on the
screen, and the script carries on. A row that lacks something the model needs, or has a level it
has no way to read, gets no prediction, and its last column says why.

The model's weights are in the run's `models` folder. To predict on another computer, copy the
script, its `_functions.py` file and the two weights files into one folder. The `_functions.py`
file names the two under `files`.

If a Predictor needs the Study's earlier rows, such as a customer's last order, the script needs
this packet and the Study too, so leave it in the packet. Where the packet isn't in the Study
any more, name the Study's folder last:

       python predict/<script>.py new_rows.csv predictions.csv <the Study's folder>

Without them those values are missing, and it says so.
"""
_README_NO_INTERVAL = """
## Predictions with no interval

"""
_README_WITHOUT = """
## Models with no script that predicts

"""


def _readme_of(scripts: list[str], reasons: dict[str, str], without_interval: dict[str, str]
               ) -> str:
    """The README's part on the `scripts` that predict, why the predictions of each model in
    `without_interval` have no interval, and why each model in `reasons` has no script."""
    text = ""
    if scripts:
        text = _README.format(commands="\n".join(
            f"       python {script} new_rows.csv predictions.csv"
            for script in scripts[:_MOST_NAMED]))
    if without_interval:
        text += _README_NO_INTERVAL + "".join(
            f"- `{name}` predicts a number with no interval, because {reason}.\n"
            for name, reason in without_interval.items())
    if reasons:
        text += _README_WITHOUT + "".join(
            f"- `{name}` has no script that predicts new rows, because {reason}.\n"
            for name, reason in reasons.items())
    return text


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


def _predict_html(scripts: list[str], reasons: dict[str, str],
                  without_interval: dict[str, str]) -> str:
    """The Report's paragraph on the `scripts` that predict, on the models in
    `without_interval`, whose predictions have no interval, and on the models with no script,
    whose `reasons` the packet's README gives where they are many."""
    if not scripts and not reasons:
        return ""
    sentences = []
    if scripts:
        sentences.append(
            f"The Data packet's {PREDICT_FOLDER} folder has a script that predicts new rows, "
            f"without EDA Helper, for {len(scripts)} of {len(scripts) + len(reasons)} models, "
            f"such as {scripts[0]}. The packet's {README_FILE} says how to run one.")
    if without_interval:
        sentences.append(f"The predictions of {count_of(len(without_interval), 'model')} have "
                         "no interval, and that file says why.")
    if len(reasons) <= _MOST_NAMED:
        sentences += [f"{name} has none, because {reason}." for name, reason in reasons.items()]
    else:
        sentences.append(f"{len(reasons)} models have none, and that file says why of each.")
    return f"<p>{escaped_text(' '.join(sentences))}</p>"
