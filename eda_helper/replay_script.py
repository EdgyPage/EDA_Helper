"""Build a Replay script from its recipe: one Python file that makes a model and its scores
again without EDA Helper, and compares them with what the run published.

`write_script` reads one recipe, a JSON file `replay_recipe` writes, and nothing else of the
Study, so the same recipe gives the same bytes on any computer. A script can be built again
later, with no run:

    from pathlib import Path
    from eda_helper import replay_script
    replay_script.write_script(Path("order_value-shallow_tree-full.json"))

A recipe holds `version`; `model`, its name; `steps`, in order, each a `function` and its
`parameters`; `published`, each score as its `part`, `measure` and `value`; and `versions`, the
software the run used. `STEPS` says how each step is written: the names it reads and gives, why
it is there, and which functions of `replay_functions` the script then needs. A new kind of
step is one more function there and one more entry here.
"""

from __future__ import annotations

import inspect
import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from . import replay_functions as functions
from .refusals import refuse
from .wording import joined_as_list

# The recipe's shape, raised by one when a script built from an older recipe would differ.
RECIPE_VERSION = 1
# How far a score may be from the published one, as a share of it, and still match.
TOLERANCE = 1e-6
# The Data packet's file of each row's place in the Raw data and part of the Split, which a
# script reads, and how the name of a Report's folder starts, which a script looks for.
ROWS_FILE = "rows.csv"
REPORT_PREFIX = "report-"
# The packages pip installs by another name than they are imported by.
_PACKAGE_NAMES = {"sklearn": "scikit-learn"}
# The widest line of a script.
LINE_WIDTH = 96


@dataclass(frozen=True, kw_only=True)
class _Step:
    """How a script writes one step: the call of the function `function`, given the names in
    `reads` before its parameters, its answer named `gives` ("" for a step that adds to
    `columns`), under a comment that says `why`. `needs` lists the other functions it calls,
    and `imports` the lines the script then imports with, each of a library."""

    function: Callable[..., object]
    reads: str
    gives: str
    why: str
    needs: tuple[Callable[..., object], ...] = ()
    imports: tuple[str, ...] = ()


STEPS = {step.function.__name__: step for step in (
    _Step(function=functions.read_split, reads="packet / ROWS_FILE", gives="split",
          why="Read which part of the Split each row is in. The model was fitted on the "
              "Training rows, compared with others on the Validation rows, and checked on the "
              "Confirmation rows. A row marked as left out is in none of them: its date is too "
              "close to another part's, or its Unit (what a row is about, such as one "
              "customer) has rows in another part too.",
          needs=(functions.csv_blocks_of,)),
    _Step(function=functions.read_columns, reads="study, split, differences", gives="columns",
          why="Read the columns this model needs, and clean them as the run did: each value is "
              "read as a number, a date or a level, and one that can't be is missing. Where a "
              "Raw data file isn't found, the run's Clean dataset is read instead.",
          needs=(functions.csv_blocks_of, functions.name_order_of, functions.raw_blocks_of,
                 functions.typed_values_of, functions.starting_codes_of,
                 functions.finished_column_of, functions.cleaned_raw_columns,
                 functions.clean_dataset_columns, functions.raw_differences_of)),
    _Step(function=functions.add_day_of_week, reads="columns", gives="",
          why="Add the day of the week, so the model can tell a Monday from a Friday."),
    _Step(function=functions.add_date_part, reads="columns", gives="",
          why="Add parts of the date, so the model can follow the seasons and the week."),
    _Step(function=functions.add_level_counts, reads="columns, split", gives="",
          why="Add how common each level is. It is counted on Training rows alone, so nothing "
              "of the rows the model is scored on reaches it."),
    _Step(function=functions.add_ordered_codes, reads="columns", gives="",
          why="Add each ordered level's place as a number, so the model can read its order."),
    _Step(function=functions.add_threshold, reads="columns", gives="",
          why="Add whether an ordered category is at a level or above it. The run chose the "
              "level on Training rows."),
    _Step(function=functions.add_quantile_bins, reads="columns, split", gives="",
          why="Add which range each number falls in, so the model can treat a whole range "
              "alike. The ranges are cut on Training rows alone."),
    _Step(function=functions.prepare_rows, reads="columns, split", gives="rows",
          why="Keep the rows that hold every value the run's models of this Target needed, so "
              "all of them were compared on the same rows. A category's rare levels are pooled "
              "into one, since a few rows say little about a level: one is kept with at least "
              "`fewest_rows` Training rows, up to the `most_levels` largest. The columns in "
              "`unpooled` are ranges the run cut itself, so they keep every level. `features` "
              "is whether the run made any Predictor, which changes how the levels are "
              "numbered.",
          needs=(functions.with_missing_level, functions.pooled_codes_of)),
    _Step(function=functions.fit_shallow_tree, reads="rows", gives="model",
          why="Fit the model on the Training rows: a tree of a few questions, such as whether "
              "a number is above 50. Each row ends in one leaf, whose average is its "
              "prediction. `depth` is the most questions in a row. A leaf holds at least "
              "`leaf_rows` rows, and at least `leaf_share` of the rows fitted. Past "
              "`sample_rows` Training rows, the tree is fitted on that many, drawn at random.",
          needs=(functions.tree_table_of,),
          imports=("from sklearn.tree import DecisionTreeRegressor",)),
    _Step(function=functions.predict_shallow_tree, reads="model, rows", gives="predictions",
          why="Predict the Validation and Confirmation rows, which the fit never read.",
          needs=(functions.tree_table_of,)),
    _Step(function=functions.score_number_target, reads="rows, predictions", gives="scores",
          why="Score the predictions on each part, and how far each score could move with "
              "other rows. The same `seed` gives the same random draws as the run's.",
          needs=(functions.quantiles_of, functions.number_scores_of,
                 functions.score_intervals_of)),
)}
# What every script needs, whatever its steps.
_ALWAYS = (functions.tell, functions.version_differences_of, functions.compared_scores_of,
           functions.score_differences_of, functions.verdict_of, functions.report_result)

_OPENING = '''"""Make one model and its scores again, and compare them with the run's:
{model}

This file stands alone: it needs {software}, and no EDA Helper.
Open a terminal in this file's folder and run:

    python {model}.py

It finds the Study from its own place in the run's Data packet. If you moved it, or copied the
packet elsewhere, keep the packet's files together and name the Study's folder too:

    python {model}.py "path/to/the study"

It takes as given what the run chose (the Split, how to read each column, the list of
Predictors and every setting), and works out again the cleaned values, the Predictors made from
them, the fit, the predictions and the scores.

It warns about whatever differs from the run (a Raw data file, a version, a score) and carries
on. It ends early only where it has nothing to work from, such as data that isn't where it looks
or a packet without {rows_name}, and then says what is missing. Either way it prints each
published score, beside the one made again where there is one. The last line is the verdict:
"matches", "doesn't match" or "Not reproduced", with what differs or is missing. It writes the
same to a file beside itself:

    {model}-result.json

Read `make_again` first: it is the whole analysis, one step after another. The functions it
calls are below it.
"""

import os

# One thread each, as in the run, set before numpy is imported.
for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[variable] = "1"

import csv
import hashlib
import io
import json
import math
import re
import sys
import zipfile
from collections.abc import Iterator
from importlib import metadata
from itertools import islice
from pathlib import Path
from platform import python_version

import numpy as np
import pandas as pd
{imports}
MODEL = {name}
ROWS_FILE = {rows_file}
# How far a score may be from the published one, as a share of it, and still match.
TOLERANCE = {tolerance}
# The software the run used. Of these, the script compares Python and PACKAGES, the packages it
# imports, with yours.
VERSIONS = {versions}
PACKAGES = {packages}
# What the run published. A score's _low and _high are the ends of its interval,
# and `number_scores_of` below says what each score is.
PUBLISHED = {published}


def make_again(study: Path, packet: Path, differences: list[str]
               ) -> dict[str, dict[str, float]]:
    """Make the model again from the data and return its scores, for each part of the Split."""
{steps}
    return scores


def main() -> None:
    """Make the model again, and report how it compares with the run."""
    if hasattr(sys.stdout, "reconfigure"):
        # A name this screen has no letters for is printed as its code, never an error.
        sys.stdout.reconfigure(errors="backslashreplace")
    print(f"Making {{MODEL}} again.")
    here = Path(__file__).resolve()
    packet = here.parents[1]
    # The packet is in the run's folder, or in a Report's folder inside it.
    run_folder = packet.parent
    if run_folder.name.startswith({report_prefix}):
        run_folder = run_folder.parent
    study = run_folder.parent
    if len(sys.argv) > 1:
        study = Path(sys.argv[1])
    differences = []
    for sentence in version_differences_of(VERSIONS, PACKAGES):
        tell(differences, sentence)
    if not differences:
        print("The versions of {software} are the run's own.")
    scores, stopped = {{}}, ""
    try:
        scores = make_again(study, packet, differences)
    except ValueError as error:
        stopped = str(error)
    except OSError as error:
        stopped = f"The file {{error.filename}} couldn't be opened."
    compared = compared_scores_of(PUBLISHED, scores)
    if stopped:
        verdict = f"Not reproduced: {{stopped}}"
        apart = [stopped]
    else:
        apart = score_differences_of(compared, TOLERANCE)
        verdict = verdict_of(differences, apart, len(compared))
    report_result(here.with_name(f"{{MODEL}}-result.json"), MODEL, compared, verdict,
                  [*differences, *apart])


# --- The functions the steps call -------------------------------------------------------------


{functions}


if __name__ == "__main__":
    main()
'''


def write_script(recipe: Path) -> Path:
    """Write the Replay script of the recipe at the path `recipe` beside it, under its name
    with `.py`, and return the script's path. A recipe version or a step this Toolbox doesn't
    know is refused by name, and nothing is written."""
    content = json.loads(recipe.read_text(encoding="utf-8"))
    script = recipe.with_suffix(".py")
    script.write_text(_script_text_of(content), encoding="utf-8", newline="\n")
    return script


def _script_text_of(recipe: dict[str, object]) -> str:
    """The text of the Replay script of `recipe`."""
    version = recipe.get("version")
    if version != RECIPE_VERSION:
        refuse(f"This recipe is version {version}, and this Toolbox builds a Replay script "
               f"from version {RECIPE_VERSION} alone. Build it with the version of EDA Helper "
               "that wrote the recipe, or run explore again.")
    for step in recipe["steps"]:
        if step["function"] not in STEPS:
            refuse(f"This recipe has the step {step['function']!r}, which this Toolbox can't "
                   "write in a Replay script. Build it with the version of EDA Helper that "
                   "wrote the recipe, or run explore again.")
    used = [STEPS[step["function"]] for step in recipe["steps"]]
    published = {}
    for score in recipe["published"]:
        published.setdefault(score["part"], {})[score["measure"]] = score["value"]
    imports = set()
    for step in used:
        imports.update(step.imports)
    packages = ["numpy", "pandas", *_packages_of(sorted(imports))]
    return _OPENING.format(
        model=recipe["model"], name=_literal_of(recipe["model"], 0),
        imports="".join(f"{line}\n" for line in sorted(imports)),
        software=joined_as_list(["Python", *packages]), packages=_literal_of(packages, 0),
        rows_name=ROWS_FILE, rows_file=_literal_of(ROWS_FILE, 0),
        report_prefix=_literal_of(REPORT_PREFIX, 0),
        tolerance=TOLERANCE,
        versions=_literal_of(recipe["versions"], 0), published=_literal_of(published, 0),
        steps=_steps_text_of(recipe["steps"]), functions=_functions_text_of(used))


def _packages_of(imports: list[str]) -> list[str]:
    """The packages the import lines `imports` read from, once each, by the name pip installs
    them by, which the run's versions are listed under."""
    modules = [line.split()[1].partition(".")[0] for line in imports]
    return list(dict.fromkeys(_PACKAGE_NAMES.get(module, module) for module in modules))


def _functions_text_of(used: list[_Step]) -> str:
    """The text of every function the steps `used` call, once each, in the order
    `replay_functions` has them."""
    wanted = set(_ALWAYS)
    for step in used:
        wanted |= {step.function, *step.needs}
    in_order = sorted(wanted, key=lambda function: function.__code__.co_firstlineno)
    return "\n\n".join(inspect.getsource(function) for function in in_order).rstrip("\n")


def _steps_text_of(steps: list[dict[str, object]]) -> str:
    """The body of the script's `make_again`: each step as one call. Steps in a row that call
    the same function share a number and its reason."""
    lines = []
    number = 0
    before = ""
    for step in steps:
        written = STEPS[step["function"]]
        if step["function"] != before:
            number += 1
            lines += ["", *_comment_lines_of(f"{number}. {written.why}")]
        before = step["function"]
        lines += _call_lines_of(written, step["parameters"])
    return "\n".join(lines[1:])


def _comment_lines_of(text: str) -> list[str]:
    """`text` as a comment inside a function, on lines no wider than a script's."""
    lines = ["    #"]
    for word in text.split(" "):
        if len(lines[-1]) + 1 + len(word) > LINE_WIDTH:
            lines.append("    #")
        lines[-1] += f" {word}"
    return lines


def _call_lines_of(step: _Step, parameters: dict[str, object]) -> list[str]:
    """The call of `step` with `parameters`, on one line where it fits, else one line or more
    for each parameter."""
    name = step.function.__name__
    start = f"    {step.gives} = {name}(" if step.gives else f"    {name}("
    short = step.reads
    for key, value in parameters.items():
        short += f", {key}={_flat_literal_of(value)}"
    if len(start) + len(short) + 1 <= LINE_WIDTH:
        return [f"{start}{short})"]
    lines = [start, f"        {step.reads},"]
    lines += [f"        {key}={_literal_of(value, 8, len(key) + 2)}," for key, value in
              parameters.items()]
    return [*lines, "    )"]


def _flat_literal_of(value: object) -> str:
    """A JSON value as Python writes it, on one line. Text is written as JSON writes it, which
    Python reads the same and no version of Python writes another way."""
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, dict):
        items = ", ".join(f"{_flat_literal_of(key)}: {_flat_literal_of(item)}"
                          for key, item in value.items())
        return f"{{{items}}}"
    if isinstance(value, list):
        return f"[{', '.join(_flat_literal_of(item) for item in value)}]"
    return repr(value)


def _literal_of(value: object, indent: int, taken: int = 0) -> str:
    """`_flat_literal_of` where it fits on a line that starts at `indent` and has `taken`
    letters before it; else a dict with a line for each key, or a list filled line by line."""
    flat = _flat_literal_of(value)
    if indent + taken + len(flat) < LINE_WIDTH or not isinstance(value, (dict, list)):
        return flat
    inside = " " * (indent + 4)
    if isinstance(value, dict):
        items = []
        for key, item in value.items():
            name = _flat_literal_of(key)
            items.append(f"{inside}{name}: {_literal_of(item, indent + 4, len(name) + 2)},")
        return "\n".join(["{", *items, " " * indent + "}"])
    lines = [inside]
    for item in value:
        text = f"{_flat_literal_of(item)},"
        if lines[-1] != inside and len(lines[-1]) + 1 + len(text) > LINE_WIDTH:
            lines.append(inside)
        lines[-1] += text if lines[-1] == inside else f" {text}"
    return "\n".join(["[", *lines, " " * indent + "]"])
