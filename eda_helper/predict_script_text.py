"""The two files of a script that predicts new rows, built from its recipe alone, as
`replay_script` builds a Replay script's: the script to read, `predict` with its numbered steps,
and the functions file beside it. `STEPS` says how each step is written, and
`write_predict_script` writes the two."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, replace
from itertools import groupby
from pathlib import Path

from . import predict_functions as functions
from . import predict_linked, predict_notes, replay_functions
from .model_weights import FORM_CODE
from .refusals import refuse
from .replay_script import STEPS as REPLAY_STEPS
from .replay_script import (_LONGEST_MODULE, _call_lines_of, _columns_step,
                            _comment_lines_of, _copied_for, _definitions_text_of,
                            _docstring_of, _flat_literal_of, _import_text_of, _imports_in,
                            _imports_text_of, _literal_of, _packages_of, _Step,
                            functions_module_of)
from .wording import joined_as_list

# The recipe's shape, raised by one when a script built from an older recipe would differ.
RECIPE_VERSION = 2
# What follows a model's name in its script's name.
SCRIPT_ENDING = "-predict"
# The steps that read the Study's own rows, by the parameters that name the columns they read.
READS_EARLIER = {"add_history_with_earlier": ("source", "unit", "date"),
                 "add_group_summaries_with_earlier": ("source", "group"),
                 "leave_own_unit_out": ("categories", "unit", "target")}
# The longest a value may be, in letters, and still be written in the script's own steps. A
# longer one is in the functions file, under `SAVED`.
_LONGEST_IN_A_STEP = 70
# --- How each step is written -----------------------------------------------------------------

STEPS = {step.function.__name__: step for step in (
    _Step(function=functions.load_weights, reads="folders", gives="weights",
          why="Open the model's weights, the numbers it predicts from. The run fitted the "
              "model, and nothing here fits it again."),
    _Step(function=functions.read_new_rows, reads="new_rows, folders, unusual",
          gives="columns, kept",
          why="Read the columns the model needs from the new file, and clean them as the run "
              "cleaned its own. A value that can't be read as its type is missing. `kept` says "
              "which rows the Cleaning script left in, all of them where there is none.",
          cases={"told_later": "`told_later` are the times a new row may not have yet. The "
                               "step that adds another dataset's columns says what it does "
                               "then."}),
    _Step(function=functions.read_earlier_rows, reads="folders", gives="earlier",
          why="Read the Study's own rows, since a Predictor says what a row's customer, "
              "machine or other group held in them. They come from the Raw data, or from the "
              "Clean dataset where that isn't found. With neither, that Predictor is missing."),
    _Step(function=predict_linked.read_linked_dataset, reads="folders, linked_files",
          gives="linked",
          why="Read the rows of another dataset, `dataset`, which the run linked to these: "
              "those of the file you give, cleaned as the run cleaned its own, and the "
              "Study's. A row that both have counts once. With no file, they are the Study's "
              "alone. With neither, what the model reads of it is missing.",
          cases={"fixed_by": "Its values never change, so a row of your file takes the place "
                             "of the Study's of the same key.",
                 "left_out": "`left_out` says which rows prepare left out of it: copies of a "
                             "row, a key given again (`repeated`), or a rule not kept "
                             "(`failing`). The same are left out of your file.",
                 "others": "`others` are the columns that this alone reads."}),
    _columns_step(predict_linked.add_linked_rows,
                "Add to each new row what the other dataset says of it, by the names the run "
                "gave, from its rows with the same `keys`. A row that gets nothing is marked "
                "`outside_training`.", "columns, linked, unusual, linked_files", {
                    "known_at": "Only rows known before the cutoff are read. `known_at` says "
                                "when a row of the other dataset was known, and the cutoff is "
                                "the new row's `outcome_time`, or its `earlier_cutoff` where "
                                "that is given and earlier. A new row with no `outcome_time` "
                                "yet reads every row known before its `earlier_cutoff`, or "
                                "with none, every row known by now or by AS_OF.",
                    "earlier_cutoff": "As in the run, a row with an `outcome_time` but no "
                                      "`earlier_cutoff` reads nothing.",
                    "only_dates": "A row dated the cutoff's own day is read too, where either "
                                  "has no hour, since the order can't be told. `only_dates` "
                                  "says which of these times had no hour in the run.",
                    "summaries": "`last_values` are read from the last of those rows, and "
                                 "`summaries` sum up all of them."}),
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
              "value gets no prediction. A number outside Training's (`ranges`) is noted. That "
              "looks at one column at a time, so it misses an unusual mix. The rows with a "
              "date later than Training's last are only counted."),
    _Step(function=functions.predict_rows, reads="weights, rows", gives="predictions",
          why="Predict each row from the weights."),
    _Step(function=functions.note_no_share, reads="rows, unusual", gives="",
          why="Say of each row that it has no share at `days`: no Training Unit was followed "
              "that long, so the run can't say how many are left by then."),
    _Step(function=functions.add_intervals, reads="predictions, rows, groups, unusual",
          gives="",
          why="Add the interval of each prediction, wide enough to hold the share `level` of "
              "the Validation rows. New rows can fall outside theirs more often. It was only "
              "checked on rows like Training's: don't trust one where `outside_training` is "
              "yes.",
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

{functions_import}

# The file to read, and the file to write. Each is looked for in the folder you run this in.
NEW_ROWS = "new_rows.csv"
PREDICTIONS = "predictions.csv"
{linked_names}

def predict(new_rows: Path, folders: dict[str, Path], unusual: list{linked_parameter}
            ) -> dict[str, np.ndarray]:
    """Predict each row of the file `new_rows`, and add to `unusual` what was unusual."""
{steps}
    return predictions


if __name__ == "__main__":
    {start}
'''

# What the script of a model that reads other datasets has more, by the script's own fields.
_NO_LINKED = {"linked_names": "", "linked_parameter": "",
              "start": "predict_file(predict, __file__, NEW_ROWS, PREDICTIONS, RUN)"}
_LINKED = {
    "linked_names": """
# The file of each other dataset's newer rows, looked for there too. Where one of these names
# isn't there, the Study's rows of that dataset are read. If you change a name, that file must
# be there, or nothing is predicted.
LINKED_ROWS = {files}
# Whether to read the Study's rows with those of a file, or the file's alone.
ADD_STUDY_ROWS = True
# A new row with no outcome time yet reads the rows known by now. To predict as things stood at
# an earlier time, write it here, such as "2025-03-04 17:30", or "2025-03-04" for the end of
# that day. Then no new row reads anything known later.
AS_OF = ""
""",
    "linked_parameter": ",\n            linked_files: LinkedFiles",
    "start": "predict_with_linked(predict, __file__, NEW_ROWS, PREDICTIONS, RUN, LINKED_ROWS,\n"
             "                        ADD_STUDY_ROWS, AS_OF)"}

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
    linked = linked_datasets_of(content["steps"])
    called: list[Callable[..., object]] = [
        predict_linked.predict_with_linked if linked else functions.predict_file]
    fields = _NO_LINKED
    if linked:
        called.append(predict_linked.LinkedFiles)
        files = {dataset: predict_linked.linked_file_of(dataset) for dataset in linked}
        fields = _LINKED | {"linked_names": _LINKED["linked_names"].replace(
            "{files}", _literal_of(files, 0, len("LINKED_ROWS = ")))}
    for step in content["steps"]:
        called.append(written_as(step["function"]).function)
        if "by" in step["parameters"]:
            called.append(_way_of_predicting(step["parameters"]["by"]))
    copied = _copied_for(called)
    name = recipe.stem
    module = predict_module_of(name.removesuffix(SCRIPT_ENDING))
    packages = _packages_of(_imports_in(copied))
    run = {"model": content["model"], "versions": content["versions"], "packages": packages}
    names = sorted({function.__name__ for function in called})
    texts = (
        _SCRIPT.format(opening=_opening_of(content, name, module, packages),
                       functions_import=_import_text_of(module, ["RUN", "SAVED", *names]),
                       steps=lines, **fields),
        _FUNCTIONS.format(
            opening=_docstring_of(
                f"Keep this file beside {name}.py, which calls the functions in it.",
                "You can skip it: the script has every step in order. This file holds how each "
                "step is done, and what the run learned."),
            imports=_imports_text_of(_imports_in(copied)), run=_literal_of(run, 0),
            saved=_literal_of(saved, 0),
            definitions=_definitions_text_of(copied, (
                replay_functions.__name__, functions.__name__, predict_linked.__name__,
                predict_notes.__name__))))
    paths = recipe.with_suffix(".py"), recipe.with_name(f"{module}.py")
    for path, text in zip(paths, texts, strict=True):
        path.write_text(text, encoding="utf-8", newline="\n")
    return paths


def predict_module_of(model: str) -> str:
    """The name Python imports the functions file of the predicting script of `model` by, such
    as `order_value__ols__full_predict_functions`: the Replay script's, and what it is for."""
    module = f"{functions_module_of(model).removesuffix('_functions')}_predict_functions"
    # A longer name ends in a hash, as one of a Replay script's does.
    return (module if len(module) <= _LONGEST_MODULE
            else functions_module_of(f"{model}{SCRIPT_ENDING}"))


def linked_datasets_of(steps: list[dict[str, object]]) -> list[str]:
    """Each other dataset that a script of `steps` reads, by its name."""
    return [step["parameters"]["dataset"] for step in steps
            if step["function"] == "read_linked_dataset"]


def times_text_of(joins: list[dict[str, object]]) -> str:
    """Which columns each file needs for a model that reads other datasets, by the parameters of
    the steps that `joins` them, and what happens to a row without its time."""
    said = []
    # Those whose values never change come first, so that what is said of times ends the rest.
    for join in sorted(joins, key=lambda each: each["known_at"] is not None):
        when = (f"and its {join['known_at']} says when each row was known"
                if join["known_at"] is not None else "and its values never change")
        said.append(f"{join['dataset']} is matched by {joined_as_list(join['keys'])}, {when}.")
    dated = [join for join in joins if join["known_at"] is not None]
    if dated:
        said.append("A row there with no such time is never read.")
    # The new rows' own times are the same for every dataset.
    outcome_time, earlier = joins[0].get("outcome_time"), joins[0].get("earlier_cutoff")
    if outcome_time is None:
        return " ".join(said)
    if not dated:
        said.append(f"Your rows need no {outcome_time}.")
    elif earlier is None:
        said.append(f"Your rows' {outcome_time} is when the outcome was recorded, and a row "
                    f"reads what was known before it. Leave it empty where there is no outcome "
                    "yet: the row reads what is known by now, or by AS_OF below.")
    else:
        said.append(f"Your rows' {outcome_time} is when the outcome was recorded, and a row "
                    f"reads what was known before the earlier of it and {earlier}. Leave "
                    f"{outcome_time} empty where there is no outcome yet: the row reads what "
                    f"was known before its {earlier}, or with none, what is known by now, or "
                    "by AS_OF below.")
    if earlier is not None:
        said.append(f"A row with a {outcome_time} but no {earlier} reads nothing, as in the "
                    "run.")
    return " ".join(said)


def _opening_of(recipe: dict[str, object], name: str, module: str, packages: list[str]) -> str:
    """The docstring that opens the script `name` of `recipe`."""
    linked, on_linked = linked_datasets_of(recipe["steps"]), []
    if linked:
        on_linked = [
            f"The model also reads {joined_as_list(linked)}, whose rows it matches to yours. "
            "If you have newer rows of one than the Study holds, save them as a CSV file with "
            "that Raw data's column names. Name it in LINKED_ROWS below, or at the end of that "
            "command:",
            f"    {linked[0]}=newer.csv",
            "They are read with the Study's rows. A row in both counts once. To read your "
            f"files alone, add {predict_linked.WITHOUT_STUDY_ROWS}. A dataset you give no file "
            "for is read from the Study.",
            times_text_of([step["parameters"] for step in recipe["steps"]
                           if step["function"] == "add_linked_rows"
                           and step["parameters"].get("are_new", True)])]
    return _docstring_of(
        "Predict new rows with one saved model:\n" + recipe["model"],
        f"It needs {joined_as_list(['Python', *packages])}, and no EDA Helper. Keep it beside "
        f"{module}.py, which holds the functions it calls. {_needed_text_of(recipe['steps'])}",
        "Give the new rows as a CSV file with the Raw data's column names. Open a terminal in "
        "its folder, and set NEW_ROWS and PREDICTIONS below or name the two files:",
        f"    python {name}.py new_rows.csv predictions.csv", *on_linked,
        "The file it writes has your rows in order, each with its prediction. Its columns "
        "`outside_training` and `check_this_row` say what was unusual about a row.")


def _needed_text_of(steps: list[dict[str, object]]) -> str:
    """Whether a script of `steps` needs the Study's own data, and where to keep it."""
    weights = ("It finds the model's weights in the run's folder. To run it elsewhere, copy "
               "the two weights files too, which that file names under `files`.")
    made: dict[str, None] = {}
    for step in steps:
        if step["function"] in READS_EARLIER:
            made |= dict.fromkeys(step["parameters"]["names"])
    if made:
        named = list(made)
        if len(named) > predict_notes.MOST_NAMED:
            named = [*named[:predict_notes.MOST_NAMED], "others"]
        return ("It needs the Study's data each time it runs: it works out "
                f"{joined_as_list(named)} from the Study's own rows. So keep it in its Data "
                "packet, where it finds the weights too. If you moved the packet, name the "
                "Study's folder last.")
    linked = linked_datasets_of(steps)
    if linked:
        return (f"It needs the Study's data for the rows of {joined_as_list(linked)} that you "
                "give no file of. So keep it in its Data packet, where it finds the weights "
                "too. If you moved the packet, name the Study's folder last.")
    if any(step["parameters"].get("scripts") for step in steps):
        return ("It never needs the Study's data. It runs a Cleaning script that is in its "
                f"Data packet, so keep it there, or the new rows aren't cleaned. {weights}")
    return f"It never needs the Study's data. {weights}"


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


def written_as(function: str) -> _Step:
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
    lines, linked_said = [], {}
    alike = groupby(steps, key=lambda step: (step["function"], step.get("reads", ""),
                                             step.get("gives", ""), step.get("note", "")))
    for number, ((function, reads, gives, note), calls) in enumerate(alike, start=1):
        written = written_as(function)
        written = replace(written, reads=reads or written.reads, gives=gives or written.gives)
        given = [step["parameters"] for step in calls]
        sentences = [note, *written.sentences_on(given)]
        if "dataset" in given[0]:
            # The same steps come once for each other dataset. Only the first says it all.
            first, said = linked_said.setdefault((function, note), (number, sentences))
            if first != number:
                sentences = [f"The same as step {first}, for {given[0]['dataset']}.",
                             *(each for each in sentences if each not in said)]
        why = " ".join(sentences).strip()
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
            about = parameters.get("name", parameters.get("source",
                                                          parameters.get("dataset", "")))
            key = f"{about}: {name}" if about else name
            if saved.get(key, value) != value:
                key = f"{function}: {key}"
            saved[key] = value
            value = _Code(text=f"SAVED[{_flat_literal_of(key)}]")
        written[name] = value
    return written
