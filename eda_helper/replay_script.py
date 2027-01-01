"""Build a Replay script from its recipe: two Python files that make a model and its scores
again without EDA Helper, and compare them with what the run published. The script is the one to
read, `make_again` with its numbered steps. The functions file beside it, which
`functions_module_of` names, holds what those steps call and what the run published.

`write_script` reads one recipe, a JSON file `replay_recipe` writes, and nothing else of the
Study, so the same recipe gives the same bytes on any computer. Both files can be built again
later, with no run:

    from pathlib import Path
    from eda_helper import replay_script
    replay_script.write_script(Path("order_value-shallow_tree-full.json"))

A recipe holds `version`; `model`, its name; `steps`, in order, each a `function`, its
`parameters` and, where this model's reason isn't every model's, a `note` that opens the step's
comment, with `of_linked` true where it reads or makes columns of another dataset than the
Target's; `published`, each score as its `part`, `class` (only where it is one class's),
`measure` and `value`; `raw_statistics`, the counts and sums behind a model's, by part, {} from
an older log; and `versions`, the software the run used. The recipe of a run's
estimates, of effects or of experiment, holds `about` too: what the script `makes`, what it is
`given`, what each of its `parts` is and what it leaves out (`not_covered`). Its numbers'
`class` says what each is about. One of a run of forecast, periods or describe has in `about`
the folder its tables are written to (`tables_folder`) too. `STEPS` says how each step is
written: the names it reads and gives, and why it is there. A new kind of step is one more
function in `replay_functions` and one more entry here.

The functions file holds the text of each step's function and of all that function reads, in
turn: the constants, functions and classes of any Toolbox module, letter for letter, and the
imports.
"""

from __future__ import annotations

import ast
import hashlib
import inspect
import json
import re
import symtable
import sys
import textwrap
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace
from functools import cache
from itertools import groupby
from pathlib import Path

from . import replay_describe as describe
from . import replay_effects as effects
from . import replay_experiment as experiment
from . import replay_forecast as forecast
from . import replay_functions as functions
from . import replay_periods as periods
from . import replay_tables
from .encodings import TARGET_ENCODING_LEVELS
from .missing_data import MISSING_LEVEL_FILL
from .reduction import NEIGHBOUR_COLUMNS_AS_IS
from .refusals import Refused, refuse
from .suite_models import MOST_LEVELS, RARE_LEVEL_ROWS
from .suite_transforms import COMBINED_LEVELS
from .text_features import PRIVACY_ROWS, PRIVACY_UNITS, TERM_FLOOR_ROWS, TERM_FLOOR_UNITS
from .wording import count_of, joined_as_list

# The recipe's shape, raised by one when a script built from an older recipe would differ.
RECIPE_VERSION = 4
# How far a score may be from the published one, as a share of it, and still match.
TOLERANCE = 1e-6
# The Data packet's file of each row's place in the Raw data and part of the Split, which a
# script reads, and how the name of a Report's folder starts, which a script looks for.
ROWS_FILE = "rows.csv"
# How the names of that file's columns start that mark the rows a Target's models read, the
# Target's name after it.
MODELS_READ = "models_read:"
# How its column of a Target's Units starts, where prepare kept a row's copies as one Unit.
SPLIT_UNIT = "split_unit:"
# How its column starts that numbers the category search each row is of, for a Target whose rows
# were split by a category.
BRANCH_BY = "branch:"
# The same for a run of describe that read a capability.
SPLIT_UNITS = "split_units"
REPORT_PREFIX = "report-"
# The packages pip installs by another name than they are imported by.
_PACKAGE_NAMES = {"sklearn": "scikit-learn"}
# What a step reads or gives that another dataset has its own of.
_LINKED_NAMES = re.compile(r"\b(?:columns|split)\b")
# The widest line of a script.
LINE_WIDTH = 96
# The longest name of a functions file, so that the script's import of it fits on a line.
_LONGEST_MODULE = LINE_WIDTH - len("from  import (")
# A model's name of plain words, each parted from the next by one `_` or `-`.
_PLAIN_NAME = re.compile(r"[A-Za-z][A-Za-z0-9]*(?:[_-][A-Za-z0-9]+)*")


@dataclass(frozen=True, kw_only=True)
class _Step:
    """How a script writes one step: the call of the function `function`, given the names in
    `reads` before its parameters, its answer named `gives` ("" for a step that adds to
    `columns`), under a comment that says `why`. `cases` are the sentences that hold for some
    scripts alone, by the parameter that decides, each for any value of it but None and an
    empty list, or by the value where they differ. `{rows}` in one is the value, a count of
    rows."""

    function: Callable[..., object]
    reads: str
    gives: str
    why: str
    cases: dict[str, str | dict[object, str]] = field(default_factory=dict)

    def comment_on(self, calls: list[dict[str, object]]) -> str:
        """Why the step is there, with each of its `cases` that one of the `calls`, each a
        call's parameters, is."""
        return " ".join(self.sentences_on(calls))

    def sentences_on(self, calls: list[dict[str, object]]) -> list[str]:
        """What `comment_on` joins: why, then each case."""
        said = [self.why]
        for name, case in self.cases.items():
            for parameters in calls:
                value = parameters.get(name)
                if isinstance(case, dict):
                    said.append(case.get(value, ""))
                elif value not in (None, [], {}):
                    said.append(case)
                    if "{rows}" in case:
                        said[-1] = case.replace("{rows}", count_of(value, "row"))
        return [sentence for sentence in dict.fromkeys(said) if sentence]


# What the comment on a fit says of its rows and of the columns a line reads.
_SAMPLED = "Past `sample_rows` Training rows, it is fitted on that many, drawn at random."
_MOST_ROWS = "It is fitted on at most `most_rows` Training rows, drawn at random."
_REPEATS_LEFT_OUT = ("If the run made Predictors (`made_predictors` lists them), a column of "
                     "theirs that only repeats a mix of the others is left out.")
_PREDICT = "Predict the Validation and Confirmation rows, which the fit never read."
_SCORE = ("Score the predictions. A score's `_low` and `_high` are the ends of its interval: "
          "how far it moves when the rows scored are drawn again at random, a whole Unit at a "
          "time. The model isn't fitted again, so an interval doesn't show what other Training "
          "rows would change. The same `seed` gives the same random draws as the run's.")
_SCORE_PARTS = f"{_SCORE} `parts` are the parts of the Split the run scored this model on."
_WORKING_BYTES = "`working_bytes` is about how much memory it works in at a time."


def _fit(function: Callable[..., object], why: str) -> _Step:
    """The step that fits a model on the Training rows."""
    return _Step(function=function, reads="rows", gives="model",
                 why=f"Fit the model on the Training rows: {why}")


def _prediction(function: Callable[..., object], why: str = _PREDICT) -> _Step:
    """The step that predicts from the fitted model."""
    return _Step(function=function, reads="model, rows", gives="predictions", why=why)


def _columns_step(function: Callable[..., object], why: str, reads: str = "columns",
                  cases: dict[str, str | dict[object, str]] | None = None) -> _Step:
    """The step that adds to `columns` what explore made."""
    return _Step(function=function, reads=reads, gives="", why=why, cases=cases or {})


# What the comment on a pair says where a skewed number in it is straightened.
_STRAIGHTENED = {"straightened": (
    "`straightened` names each skewed number that goes through a power first, such as a log, "
    "which draws in its long tail. It gives the power the Run file set, or None where the "
    "power is the one that fits the number's Training values best.")}
# What the comment on a number's feature says where its missing values are read filled, on a
# rule, and on a column joined from categories that is a mean of the Target.
_READ_FILLED = {"fill": (
    "It is made before the step that fills the column, so that what it learns comes only from "
    "numbers that were there. A missing number is read here as the column's Training mean, "
    "median or mode, as `fill` says, and is still missing in the column itself.")}
_RULE = ("Add whether the row meets a rule of one or two conditions. Each is one side of a "
         "question on a column. The left side of one is a number at or below `threshold`, or a "
         "level among `left_codes`. Where `missing_left` is True, a missing value is on it "
         "too, and so is a level not among `known_codes`, those the rule was found on. "
         "`left` says whether the row must be on that side.")
# How a number's missing values are filled, as the comment on that step says.
_NUMBER_FILLED = ("A missing number becomes the column's mean, median or mode, as `how` says, "
                  "learned from its own values on the Training rows that hold a Target and a "
                  "Unit. A new column that ends in `_was_missing` marks the numbers filled.")
STEPS = {step.function.__name__: step for step in (
    _Step(function=functions.read_split, reads="packet / ROWS_FILE", gives="split",
          why="Read which part of the Split each row is in. The model was fitted on the "
              "Training rows, compared with others on the Validation rows, and, for some "
              "models only, checked on the Confirmation rows. A row marked as left out is too "
              "close to another part: by its date, or since its Unit (what a row is about, "
              "such as one customer) has rows in another part too. The run compared its "
              "models on the same rows, so the file also marks the rows this model read "
              "(`read_by`), and those read by the baseline it is measured against "
              "(`baseline_read_by`)."),
    _Step(function=functions.keep_branch_rows, reads="packet / ROWS_FILE, split", gives="",
          why="Keep the rows of one category alone. This model is of that category's own "
              "search, which read no other row: every step below learns from its Training "
              "rows, and the scores are on its Validation rows. The file's column `branch_by` "
              "gives the number of the search each row belongs to, and `branch` is this "
              "one's number."),
    _Step(function=functions.load_cleaning_scripts, reads="packet, split, differences",
          gives="",
          why="Load each Cleaning script, the Study's own code that changed the Raw data "
              "before prepare read it. The next step runs it, a block of rows at a time as "
              "prepare did. It is the copy in the Data packet, and `sha256` is the hash of the "
              "one prepare ran."),
    _Step(function=functions.read_columns, reads="study, split, differences", gives="columns",
          why="Read the columns this script needs, and clean them as the run did: each value "
              "is read as a number, a date or a level, and one that can't be is missing. Where "
              "a Raw data file or a Cleaning script isn't found or can't be used, the run's "
              "Clean dataset of that data, `clean_dataset`, is read instead."),
    _Step(function=functions.read_linked_rows, reads="packet / ROWS_FILE",
          gives="linked_split",
          why="Read which Raw data rows prepare kept of another dataset, `clean_dataset`, "
              "which the run linked to the Target's. The next steps read and clean the "
              "columns this script needs of it, as its own prepare run did."),
    _columns_step(
        functions.add_linked_columns,
        "Add to each row what the other dataset says of it, from its rows with the same "
        "`keys`.",
        "columns, linked", {
            "known_at": "Only rows known before the cutoff are read. `known_at` says when a "
                        "row of the other dataset was known, and the cutoff is the "
                        "`outcome_time` of the row it is added to, or its `earlier_cutoff` "
                        "where that is given and earlier.",
            "rows_on_a_date": "Rows dated the cutoff's own day are read too, where either has "
                              "no hour, since the order can't be told: in the run, {rows} "
                              "read one.",
            "rows_that_read": "`rows_that_read` is how many rows read at least one in the run, "
                              "which this step checks.",
            "last_values": "`last_values` gives each column of the other dataset whose last "
                           "value is added, then the name of the column added.",
            "levels_kept": "`levels_kept` are a category's most common levels, as chosen in "
                           "prepare. Every other level is read as one, `other`.",
            "summaries": "`summaries` names each column added that sums up all of those "
                         "rows: the mean, lowest or highest of a column, their count, or the "
                         "time since the last."}),
    _columns_step(
        functions.add_was_missing,
        "Add prepare's yes/no column of whether the value is missing, since a value nobody "
        "wrote down can say something itself."),
    _columns_step(
        functions.add_box_cox,
        "Add the number by a Box–Cox transform, which draws in its long tail so that it pulls "
        "less on a straight line. A `power`, which the log calls `lambda`, of 0 is its log, "
        "0.5 its square root and -1 is 1 over it, which turns its order round. Any other is "
        "(x^power - 1) / power."),
    _columns_step(
        functions.add_yeo_johnson,
        "Add the number by a Yeo–Johnson transform, which does what Box–Cox does for a number "
        "with zeros or negatives. The log calls the `power` `lambda`."),
    _columns_step(
        functions.add_days_since,
        "Add the days since the first date, so the model can follow a slow drift."),
    _columns_step(
        functions.add_combination,
        "Add the combination of several numbers that prepare's Run file named. A difference is "
        "the first less the second, and a ratio the first over the second."),
    _columns_step(
        functions.keep_top_levels,
        "Keep the category's most common levels, as chosen in prepare, and read every other "
        "level as one, `other`. The steps above used every level."),
    _columns_step(
        functions.note_targets_and_units,
        "Note each row's Target and its Unit, which later steps read.", "columns, split", {
            "unit": "`unit` is the Study's Unit key.",
            "split_unit": "`split_unit` is the column whose rows the Split kept together in "
                          "one part. It is often the Unit key too, and is what \"other "
                          "Units\" means below."}),
    _Step(function=functions.add_day_of_week, reads="columns", gives="",
          why="Add the day of the week, so the model can tell a Monday from a Friday."),
    _Step(function=functions.add_date_part, reads="columns", gives="",
          why="Add parts of the date, so the model can follow the seasons and the week."),
    _Step(function=functions.add_level_counts, reads="columns, split", gives="",
          why="Add how many Training rows hold the row's level, with missing as a level of its "
              "own. It is counted on Training rows alone, so nothing of the rows the model is "
              "scored on reaches it."),
    _columns_step(
        functions.add_days_between,
        "Add the days between two dates, so the model can read a wait or a lead time."),
    _columns_step(
        functions.add_holiday_mark,
        "Add whether the date is a holiday. `dates` are those of the Study's holiday file."),
    _columns_step(
        functions.add_missing_mark,
        "Add whether the number is missing, as 1 or 0, since a value nobody wrote down can say "
        "something itself."),
    _columns_step(
        functions.add_zero_flag,
        "Add whether the number is zero, as 1 or 0, beside the number itself, since zero can "
        "be a case of its own, such as no order at all."),
    _columns_step(
        functions.add_flag_above,
        "Add whether the number is above a cut, as 1 or 0, beside the number itself. The run "
        "took its median on Training rows as the cut, given here in full. A value equal to it "
        "counts as not above it."),
    _columns_step(
        functions.add_flags_together,
        "Add one category with a level for each way a few columns meet, which count only "
        "together. The run found them, and the cut of each number among them, on Training "
        "rows, so they are given here. A value equal to a cut counts as not above it."),
    _columns_step(
        functions.add_group_count,
        "Add how many Training rows the row's group has. It is missing where the group is.",
        "columns, split"),
    _columns_step(
        functions.add_clipped,
        "Add the number without its extremes, so a few very low or high values pull the "
        "model less. The limits are learned on Training rows alone.",
        "columns, split", _READ_FILLED),
    _columns_step(
        functions.add_splines,
        "Add columns that let a straight line bend: each is a smooth bump over part of the "
        "number's range. Where they join is learned on Training rows alone.",
        "columns, split", _READ_FILLED),
    _columns_step(
        functions.add_group_summaries,
        "Add how the number compares with the row's group: the group's mean, how far the row "
        "is from it, and where the row ranks in it. All three are learned on Training rows "
        "alone.", "columns, split", _READ_FILLED),
    _columns_step(
        functions.add_target_means,
        "Add the mean Target at each level, for a category with too many levels for a column "
        "each. It is the mean over the Training rows of other Units, so no row's own Target is "
        "in what it reads. For a Target of classes, `classes` gives the place of each class "
        "whose share is added. None there means the mean of the Target itself.",
        "columns, split"),
    _columns_step(
        functions.add_history,
        "Add what the same Unit's earlier rows held: its last value, and the mean and count "
        "over the 7 and 28 days before. No row reads its own value.", "columns, split", {
            "cuts": "None reads a value from before a date in `cuts` that it is past, where a "
                    "part of the Split begins."}),
    _columns_step(
        functions.add_text_length,
        "Add how many characters the code has."),
    _columns_step(
        functions.add_prefix,
        "Add the code's first `length` characters, as a category."),
    _columns_step(
        functions.add_text_part,
        "Add what can be counted of the text without reading its words."),
    _columns_step(
        functions.add_bag_of_words,
        "Add whether the text holds each of its commonest words. A word needs at least "
        f"{TERM_FLOOR_ROWS} Training rows of {TERM_FLOOR_UNITS} Units, and at most "
        "`most_terms` are taken, those in the most rows first. One that nearly repeats what "
        "the words before it say is then dropped, so fewer can be left. A run of digits, an "
        "email and a web address each count as one word, whatever they are.",
        "columns, split"),
    _columns_step(
        functions.add_text_components,
        "Add a few mixes of the text's words, which say what kinds of words come together "
        "(TF-IDF, then its main components). They are learned on Training rows alone, from the "
        f"words that at least {PRIVACY_ROWS} of those rows, of {PRIVACY_UNITS} Units, hold.",
        "columns, split"),
    _columns_step(
        functions.add_distance_between, "Add how far apart the row's two places are."),
    _columns_step(
        functions.add_nearest_site,
        "Add the nearest of the Study's sites and how far it is. `sites` gives each one's "
        "name, latitude and longitude."),
    _columns_step(
        functions.add_sites_within,
        "Add how many of the Study's sites are near, within `radius_km` kilometers."),
    _columns_step(
        functions.add_grid_cell,
        "Add which square of a grid the place is in, each about 50 km wide, so the model can "
        "treat an area alike."),
    _columns_step(
        functions.add_place_cluster,
        "Add which group of near places the row's is in. The groups are found on Training "
        "rows alone.", "columns, split"),
    _columns_step(
        functions.fill_missing,
        "Fill missing values, as the run did for all its models, so that they read the same "
        "rows. From here on, the column holds its filled values.",
        "columns, split", {
            "how": {**dict.fromkeys(("mean", "median", "mode"), _NUMBER_FILLED),
                    MISSING_LEVEL_FILL: "A category's missing values become a level of their "
                                        "own."},
            "mark": {False: "Where `mark` is False, a step above made that column already."}}),
    _columns_step(
        functions.add_ratio,
        "Add one number divided by another, which no straight line of the two gives."),
    _columns_step(
        functions.add_centered_product,
        "Add the product of two numbers, so that what one does can depend on the other. "
        "Each number first has a middle value taken from it. `centers` gives the values the "
        "Run file set, or None where each is the number's median on Training rows.",
        "columns, split", _STRAIGHTENED),
    _columns_step(
        functions.add_slopes_by_level,
        "Add the number once for each level, so a line can give each level its own slope.",
        "columns, split", _STRAIGHTENED),
    _columns_step(
        functions.add_deviation_from_group,
        "Add how far the number is from the mean of its level, learned on Training rows.",
        "columns, split", _STRAIGHTENED),
    _columns_step(
        functions.add_combined,
        "Add the categories joined into one. Each of the levels that Training rows most often "
        f"hold together, up to {COMBINED_LEVELS}, is a level of it, and any others are one "
        "more. So those can each have an effect of their own.", "columns, split"),
    _columns_step(
        functions.add_combined_means,
        "Add the mean Target of the rows that hold the same levels of the categories. The "
        f"levels meet in more than {TARGET_ENCODING_LEVELS} ways on Training rows, too many "
        "for a level each. It is the mean over the Training rows of other Units by `unit`, so "
        "no row's own Target is in what it reads. Where no other Unit holds the same levels, "
        "it is the mean over all of them.", "columns, split"),
    _columns_step(
        functions.add_rule, _RULE),
    _columns_step(
        functions.add_rule_on_pooled_levels,
        f"{_RULE} The tree read its categories with their rare levels pooled into one.",
        "columns, split"),
    _Step(function=functions.add_ordered_codes, reads="columns", gives="",
          why="Add each ordered level's place as a number, so the model can read its order."),
    _Step(function=functions.add_threshold, reads="columns", gives="",
          why="Add whether an ordered category is at a level or above it. The run chose the "
              "level on Training rows."),
    _Step(function=functions.add_quantile_bins, reads="columns, split", gives="",
          why="Add which range each number falls in, so the model can treat a whole range "
              "alike. The ranges are cut on Training rows alone.", cases=_READ_FILLED),
    _Step(function=functions.prepare_rows, reads="columns, split", gives="rows",
          why="Keep the rows the run's model read, and turn each category into numbers. Its "
              "rare levels are pooled into one, since a few rows say little about a level: one "
              f"is kept with at least {RARE_LEVEL_ROWS} Training rows, up to the "
              f"{MOST_LEVELS} largest. The columns in `unpooled` are ranges the run cut "
              "itself, so they keep every level. The run numbers the levels another way once "
              "it has made any Predictor, so `features` says whether the run had, even "
              "where this model reads none of them."),
    _Step(function=functions.straighten_columns, reads="rows", gives="rows",
          why="Straighten the skewed number columns, as the run's search chose for this model: "
              "each goes through a power, such as a log, which draws in its long tail. The "
              "power is learned on Training rows alone. Where it is a Box-Cox one, any value "
              "below the smallest Training value is raised to that first. The scaling that "
              "some models do comes after it, inside the fit."),
    _Step(function=functions.balance_classes, reads="rows", gives="rows",
          why="Balance the classes of the Training rows: rows of the rarer classes are added, "
              "until the fit reads as many of each class as of the largest. No added row is "
              f"ever scored or counted. {_WORKING_BYTES}",
          cases={"method": {"random_oversampling": "Each added row is a copy of one drawn at "
                                                   "random.",
                            **dict.fromkeys(("smote", "smote_nc"),
                                            "Each added row is made up from rows of its class "
                                            "near each other (SMOTE).")}}),
    _Step(function=functions.follow_units, reads="columns, split", gives="rows",
          why="Work out how many days each row was followed, and whether the event was seen by "
              "then. A row with no event yet still counts: it is known to have waited that "
              "long. Only Training and Validation rows are read, and one row for each Unit."),
    _Step(function=functions.fit_constant, reads="rows", gives="model",
          why="Work out the baseline's one answer from the Training rows. It reads no "
              "Predictor. The run measures its other models against it."),
    _Step(function=functions.predict_constant, reads="model, rows", gives="predictions",
          why="Give every Validation and Confirmation row that answer."),
    _fit(functions.fit_least_squares,
         f"the straight line with the least sum of squared misses. {_REPEATS_LEFT_OUT}"),
    _fit(functions.fit_least_squares_of_log,
         "the straight line of the Target's log with the least sum of squared misses, for a "
         f"Target whose misses grow with its size. {_REPEATS_LEFT_OUT}"),
    _fit(functions.fit_generalized_line,
         "a straight line. For a yes/no Target (`family` \"Logit\") it is of the log-odds, "
         "the log of the chance of yes over the chance of no, so a chance stays between 0 "
         "and 1. For a count or an amount it is of the log of the expected value, so that "
         "stays above 0. "
         f"{_REPEATS_LEFT_OUT}"),
    _fit(functions.fit_huber_line,
         "a straight line that a few rows with large misses pull less than they pull least "
         f"squares. {_SAMPLED} {_REPEATS_LEFT_OUT}"),
    _fit(functions.fit_quantile_line,
         "the straight line that a share `quantile` of the rows lie at or below. "
         f"{_SAMPLED} {_REPEATS_LEFT_OUT}"),
    _prediction(functions.predict_on_line),
    _fit(functions.fit_line_per_class,
         "a straight line for each class but the first, which together give each class's "
         f"chance. {_SAMPLED} {_REPEATS_LEFT_OUT}"),
    _prediction(functions.predict_line_per_class),
    _fit(functions.fit_ordered_line,
         "one straight line, and the points on it where one level gives way to the next. "
         f"{_SAMPLED} {_REPEATS_LEFT_OUT}"),
    _prediction(functions.predict_ordered_line),
    _fit(functions.fit_by_elastic_net,
         "a straight line whose coefficients are held small, and the weakest set to 0. "
         f"`l1_ratio` is how much of that is by setting to 0. {_MOST_ROWS}"),
    _fit(functions.fit_by_linear_svr,
         f"a straight line that ignores misses smaller than `epsilon`. {_SAMPLED}"),
    _fit(functions.fit_by_linear_svm,
         f"the line that parts one class from the rest with the widest gap. {_SAMPLED}"),
    _fit(functions.fit_by_naive_bayes,
         "a bell curve of each column in each class. A row's chance of a class is how well it "
         "fits that class's curves, taken one column at a time."),
    _fit(functions.fit_by_lda,
         "a bell curve over all the columns for each class, each of the same spread. "
         f"{_SAMPLED}"),
    _fit(functions.fit_by_qda,
         "a bell curve over all the columns for each class, each of its own spread. "
         f"{_SAMPLED}"),
    _prediction(functions.predict_from_design),
    _fit(functions.fit_by_kernel_svm,
         "a straight line of how near a row is to each of `columns` Training rows, so it can "
         f"bend. {_MOST_ROWS}"),
    _prediction(functions.predict_from_kernel),
    _fit(functions.fit_by_nearest_rows,
         "it keeps them, and answers for a new row with its `neighbours` nearest. It keeps at "
         f"most `most_rows`, drawn at random. {_WORKING_BYTES}"),
    _fit(functions.fit_by_nearest_rows_on_components,
         "it keeps them, and answers for a new row with its `neighbours` nearest. The "
         "more columns a distance adds up, the less it can tell near rows from far ones. So "
         "past "
         f"{NEIGHBOUR_COLUMNS_AS_IS} columns, with one for each number and for each level of a "
         "category but its first, distances are measured on a few mixes of them. It keeps at "
         f"most `most_rows`, drawn at random. {_WORKING_BYTES}"),
    _prediction(functions.predict_from_nearest_rows),
    _prediction(functions.predict_from_components),
    _fit(functions.fit_by_one_tree,
         "a tree of a few questions, such as whether a number is above 50. Each row ends in "
         "one leaf, whose average is its prediction. `depth` is the most questions in a row. A "
         "leaf holds at least `leaf_rows` rows, and at least `leaf_share` of the rows fitted. "
         f"{_SAMPLED}"),
    _fit(functions.fit_by_boosting,
         f"many small trees, each fitted to what the ones before it still miss. {_SAMPLED}"),
    _fit(functions.fit_by_forest,
         "many trees, each on its own rows drawn at random, whose answers are averaged. "
         f"{_SAMPLED}"),
    _prediction(functions.predict_from_trees),
    _fit(functions.fit_hazards,
         "Cox's model, which says how many times as fast the event comes for each 1 more of a "
         "number, or for a category's level against its first."),
    _prediction(functions.predict_risk,
                "Work out each row's risk, higher where the event is expected sooner."),
    _Step(function=functions.predict_same_risk, reads="rows", gives="predictions",
          why="Give every row the same risk. This is the baseline: it reads no Predictor, so "
              "it can't say whose event comes first."),
    _Step(function=functions.compare_raw_statistics,
          reads="rows, predictions, RAW_STATISTICS, differences", gives="",
          why="Count the rows predicted right and wrong, or add up the errors, and compare "
              "them with what the run counted. The scores below are made of these."),
    _Step(function=functions.score_number_target, reads="rows, predictions", gives="scores",
          why=_SCORE_PARTS),
    _Step(function=functions.score_classes, reads="rows, predictions", gives="scores",
          why=_SCORE_PARTS),
    _Step(function=functions.score_follow_up, reads="rows, predictions", gives="scores",
          why=_SCORE),
)}
# The steps of a run's estimates, of effects and then of experiment.
STEPS |= {step.function.__name__: step for step in (
    _Step(function=functions.read_dataset_rows, reads="packet / ROWS_FILE", gives="split",
          why="Read which Raw data rows prepare kept of `clean_dataset`, and each one's part "
              "of the Split."),
    _Step(function=functions.read_clean_rows, reads="study", gives="split",
          why="Read each row's part of the Split from the Clean dataset itself, since the run "
              "doesn't say which Raw data rows it came from."),
    _Step(function=functions.read_clean_columns, reads="study, split, differences",
          gives="columns", why="Read the columns this script needs from the Clean dataset."),
    _Step(function=effects.list_nodes, reads="", gives="nodes",
          why="List the Nodes the graphs draw, in time order, the Target's last, and the "
              "arrows between them. The arrows are used here for one thing only: a Node with "
              "no Unit key is read on the day the Unit was at the Node its arrow points into."),
    _Step(function=effects.add_node, reads="nodes, columns, split", gives="",
          why="Add these rows to the Node they measure. `time` says when each happened, and "
              "`known_at` when it was known, which can be the same column. A setting that is "
              "empty or None doesn't apply to this Node.",
          cases={"keys": "`keys` are the columns that match its rows to the Target's, as the "
                         "Run file links them.",
                 "never_changes": {True: "The Run file says that these values never change."}}),
    _Step(function=effects.add_target_node, reads="nodes, columns, split", gives="",
          why="Add these rows to the last Node, which holds the outcome."),
    _Step(function=effects.build_units, reads="nodes", gives="units, made",
          why="Build one row for each Unit. It takes from each Node the Unit's last value that "
              "was known before its cutoff, or on the cutoff's own day where either time has "
              "no hour. The cutoff is the time of its outcome, or an earlier one the Run file "
              "names. `made` will hold what is worked out from them.",
          cases={"follow_up_days": "An outcome counts only within `follow_up_days` days of the "
                                   "Unit's first row at any Node, and a Unit that started too "
                                   "late to be followed that long is left out.",
                 "days_earlier": "A Node with no Unit key is read `days_earlier` days before "
                                 "the day the arrows give.",
                 "segment_columns": "Each level of `segment_columns` is a Segment."}),
    _Step(function=effects.estimate_effects, reads="units, made", gives="",
          why="Estimate the effect with the columns in `held_fixed` held fixed, or none where "
              "it is empty. The second estimate, `minimal_estimate` in the result, holds fixed "
              "only `fewest_held_fixed`, the fewest the graph allows."),
    _Step(function=effects.adjust_effects, reads="made", gives="",
          why="Adjust the p-values of the estimates above for how many there are "
              "(Benjamini-Hochberg)."),
    _Step(function=effects.try_dependence, reads="units, made", gives="",
          why="Test whether the effect depends on another column, `modifier`: estimate it in "
              "each of the column's groups, and test whether any two differ. The run "
              "log gives no reason for each column in `held_fixed`.",
          cases={"groups": "On the Confirmation part, compare the two groups found before."}),
    _Step(function=effects.adjust_dependences, reads="made", gives="",
          why="Adjust those tests' p-values for how many there are, in the same way. Work out "
              "how large a difference each test would find at least 80% of the time."),
    _Step(function=effects.estimate_with_columns, reads="units, made", gives="",
          why="Make the second estimate beside each question that the data raise about a "
              "graph: the same step of the exposure, with the columns in question held "
              "fixed too."),
    _Step(function=effects.numbers_of_effects, reads="made", gives="numbers",
          why="Gather each number under its name in the run log, and work out how far each "
              "estimate on the Confirmation part is from the earlier one."),
    _Step(function=experiment.build_design, reads="columns", gives="design, fits, numbers",
          why="Read the design: each Factor's levels and the rows that ran each combination of "
              "them. The Run file says that the Factors were assigned at random, so every row "
              "is read, whatever part of the Split it is in."),
    _Step(function=experiment.check_group_sizes, reads="columns, design, numbers", gives="",
          why="Check whether the groups' sizes are as planned (a chi-square test). With no "
              "`planned_shares`, the plan is equal shares. A p-value of 0 is one too small for "
              "Python to hold."),
    _Step(function=experiment.check_balance, reads="columns, numbers", gives="",
          why="Check whether the groups were alike before treatment: each group's mean less "
              "the first's, in standard deviations."),
    _Step(function=experiment.fit_design, reads="packet, columns, design, fits, numbers",
          gives="",
          why="Fit one model of the Target, with each Factor and, where there are several, "
              "each pair of them: least squares for a number, or a Logit for yes or no, whose "
              "effects are in percentage points. A Factor's effect is one of its levels less "
              "its first. In it, another Factor of more than two levels is at its first level, "
              "and one of two levels is at the average of the two. `lower` and `upper` are the "
              "ends of an effect's interval. For a number, the ANOVA table, where there is "
              "one, is printed beside the published one.",
          cases={"three_way": "It fits the interactions of three Factors in `three_way` too.",
                 "randomized_by": "The Run file says that `randomized_by` is what was "
                                  "assigned at random, so where rows share one, the standard "
                                  "errors are clustered by it."}),
    _Step(function=experiment.add_tests_of_terms, reads="design, fits, numbers", gives="",
          why="Test each term once. The p-values of the terms a hypothesis named beforehand "
              "(`declared`) are adjusted by Holm, and the others of a Target by "
              "Benjamini-Hochberg."),
    _Step(function=experiment.compare_levels, reads="columns, design, fits, numbers", gives="",
          why="Compare each Factor's levels with the best one, or with the one with the most "
              "rows where the Run file doesn't say which way is `better`. The level compared "
              "with is the one whose difference and interval are all 0. Each difference is "
              "between plain means of the rows, over every level of the other Factors, so it "
              "can differ from the effect above. For yes or no it is a share of 1, so 0.139 is "
              "13.9 percentage points."),
    _Step(function=experiment.numbers_by_part, reads="numbers", gives="numbers",
          why="Name the rows the numbers are of: every row."),
)}
# The steps of forecast, periods and describe.
STEPS |= {step.function.__name__: step for step in (
    _Step(function=replay_tables.start_results, reads="", gives="numbers, tables",
          why="Start with no number and no table. The steps below add each one they make."),
    _Step(function=replay_tables.write_tables, reads="packet, numbers, tables", gives="numbers",
          why="Write the tables beside this script. They are then compared with the Data "
              "packet's, cell by cell."),
    _Step(function=forecast.start_forecasts, reads="", gives="weekly, kept, numbers, tables",
          why="Start with no weekly series, no method, no number and no table. The steps below "
              "add each one they make."),
    _Step(function=forecast.add_newer_rows, reads="columns, split", gives="",
          why="If you named a CSV file of newer rows, read it and clean it in the same way. "
              "Its rows are kept apart until the last forecast below."),
    _Step(function=forecast.build_weekly_series, reads="columns, split, weekly, tables",
          gives="",
          why="Total the measure week by week, Monday to Sunday. The last `horizon` weeks are "
              "the Confirmation part, the `horizon` before them the Validation part, and the "
              "rest the Training part.",
          cases={"grouping": "Each level of `grouping` has a series. Where it has more than 8, "
                             "the 7 with the most rows do, and the rest are read together."}),
    _Step(function=forecast.forecast_series, reads="weekly, kept, numbers, tables", gives="",
          why="Fit the method the run kept, in the `shape` it chose, and score it: on the "
              "Validation weeks from each week in turn, then once on the Confirmation weeks. "
              "Then fit it to every week and forecast on. How far it missed on the Validation "
              "weeks gives the width of the 80% and 95% intervals. For ETS, `shape` is its "
              "trend, None for none, and whether that is damped. For ARIMA it is the "
              "orders p, d and q, and it reads each week less the Training weeks' mean, over "
              "their standard deviation. `fourier_pairs` is how many sine and "
              "cosine pairs follow the year."),
    _Step(function=forecast.forecast_from_newer_weeks,
          reads="packet, columns, split, weekly, kept", gives="",
          why="If you named a file of newer rows, forecast on from them: add the weeks after "
              "the run's last one, and fit each method to them all. If the run ended midweek, "
              "its last week is made again from the Study's rows and the newer ones. A week "
              "that isn't whole is left out, and named."),
    _Step(function=periods.start_searches, reads="", gives="searched, numbers, tables",
          why="Start with no search, no number and no table. The steps below add each one they "
              "make."),
    _Step(function=periods.build_time_table, reads="columns, searched", gives="",
          why="Read how each Predictor is distributed in each week, or each day where `grain` "
              "is day. A week cut short by the first or last date is left out.",
          cases={"segment": "Only the rows of the group `segment` are read."}),
    _Step(function=periods.measure_timeline, reads="searched, numbers, tables", gives="",
          why="Read the Periods that begin at `first_steps`, as the run's search put them, and "
              "work out how clear they are (`share_removed`: how much nearer the weeks are to "
              "those of their own Period than to all weeks, as a share). Where the run kept "
              "them, measure how each Predictor changes from one Period to the next. The same "
              "data found the Periods, so those changes are likely too large.",
          cases={"kept": {False: "`kept=False` means that the run didn't keep the Periods that "
                                 "begin there, and took the rows as one Period."}}),
    _Step(function=periods.find_recurring, reads="searched, numbers, tables", gives="",
          why="Find the Periods that recur each year. With three full years or more, they are "
              "found on every year but the last and tested on that one. With two, they are "
              "found on both and never tested."),
    _Step(function=periods.group_days, reads="searched, numbers", gives="",
          why="Group the days of the week on the earlier half of the weeks, and test the "
              "groups on the later half."),
    _Step(function=periods.find_leads, reads="columns, split, numbers, tables", gives="",
          why="Find the Leads: fit each of the `models` on the Training rows, and look on the "
              "Validation rows for the groups that every one of them misses by more than "
              "overall, and by more than chance alone often brings. `gap_closed_by_columns` is "
              "the share of the gap between the two that the Predictors explain. Below 0, they "
              "explain none of it. A Lead says where to ask people, and is no finding."),
    _Step(function=describe.keep_rows_described, reads="columns, split", gives="rows",
          why="Keep only the rows the run described: those of `parts`, without any that the "
              "Split left out."),
    _Step(function=describe.describe_distributions, reads="columns, numbers, tables", gives="",
          why="Distributions: each measure's quantiles, the distributions fitted to it, and "
              "each category's levels. The distribution kept is the one of those tried with "
              "the lowest AIC, which can still fit badly. A measure of whole numbers can keep "
              "two, since the AIC of a continuous distribution and that of one for counts "
              "can't be compared, so the best of each kind is kept."),
    _Step(function=describe.count_missing, reads="columns, rows, tables", gives="",
          why="Missing values: how many each column has, and which go missing together."),
    _Step(function=describe.measure_pairs, reads="columns, rows, numbers, tables", gives="",
          why="Pairs: how strongly each two columns go together, strongest first. The "
              "intervals are made on at most `most_rows` rows. `headlines` are the pairs the "
              "Report leads with."),
    _Step(function=describe.measure_overlap, reads="columns, tables", gives="",
          why="Overlap: how much of each column the others together already say (its VIF), and "
              "the clusters of columns that overlap."),
    _Step(function=describe.group_rows, reads="columns, numbers, tables", gives="",
          why="Groups of rows: put the rows alike in their measures together (k-means), and "
              "compare each group with the other rows."),
    _Step(function=describe.compare_parts_and_years, reads="columns, split, rows, tables",
          gives="",
          why="Drift: compare each column in the Validation and Confirmation parts with "
              "Training, by the population stability index (PSI).",
          cases={"date": "Compare each later year of `date` with the first too."}),
    _Step(function=describe.chart_by_week, reads="columns, numbers, tables", gives="",
          why="Weekly charts: chart each column's mean week by week, with limits from how far "
              "it moves from one week to the next."),
    _Step(function=describe.measure_capability,
          reads="columns, split, rows, numbers, tables", gives="",
          why="Capability: compare the measure with its spec limits, `lower` and `upper`."),
)}
# The functions whose docstrings say what each score is, as a functions file points to them.
_SCORE_FUNCTIONS = (functions.number_scores_of, functions.follow_up_scores_of,
                    functions.class_scores_of, functions.every_class_scores_of)
# The modules of the steps' own functions.
_STEP_MODULES = (functions.__name__, effects.__name__, experiment.__name__, forecast.__name__,
                 periods.__name__, describe.__name__, replay_tables.__name__)
# What every script needs, whatever its steps.
_ALWAYS = (functions.tell, functions.version_differences_of, functions.compared_scores_of,
           functions.score_differences_of, functions.replay_verdict_of, functions.report_result)
# What a script that makes tables again needs too.
_FOR_TABLES = (replay_tables.table_differences_of, replay_tables.verdict_with_tables)
_FOR_NEWER_WEEKS = (forecast.newer_weeks_said,)

_SCRIPT = '''{opening}

from pathlib import Path

{functions_import}


def make_again(study: Path, packet: Path, differences: list[str]
               ) -> dict[str, dict[str, dict[str, float]]]:
    """{does}"""
{steps}
    return {returned}


if __name__ == "__main__":
    run_and_compare(make_again, __file__)
'''

_FUNCTIONS = '''{opening}

from __future__ import annotations

import os

# One thread each, as in the run, set before numpy is imported.
for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[variable] = "1"

{imports}

MODEL = {name}
ROWS_FILE = {rows_file}
# How far a score may be from the published one, as a share of it, and still match.
TOLERANCE = {tolerance}
# The software the run used. Of these, Python and PACKAGES, the packages this file imports, are
# compared with yours.
VERSIONS = {versions}
PACKAGES = {packages}
{about_published}
PUBLISHED = {published}
{raw_statistics}

def run_and_compare(make_again: Callable[[Path, Path, list[str]],
                                         dict[str, dict[str, dict[str, float]]]],
                    script: str) -> None:
    """Make the model again with the `make_again` of the file `script`, and report how it
    compares with the run."""
    if hasattr(sys.stdout, "reconfigure"):
        # A name this screen has no letters for is printed as its code, never an error.
        sys.stdout.reconfigure(errors="backslashreplace")
    print(f"Making {{MODEL}} again.")
    here = Path(script).resolve()
    packet = here.parents[1]
    # The packet is in the run's folder, or in a Report's folder inside it.
    run_folder = packet.parent
    if run_folder.name.startswith({report_prefix}):
        run_folder = run_folder.parent
    study = run_folder.parent
{study_named}
    differences = []
    for sentence in version_differences_of(VERSIONS, PACKAGES):
        tell(differences, sentence)
    if not differences:
        named = ", ".join(["Python", *PACKAGES[:-1]])
        print(f"The versions of {{named}} and {{PACKAGES[-1]}} are the run's own.")
    scores, stopped = {{}}, ""
    try:
        scores = make_again(study, packet, differences)
    except {stops} as error:
        stopped = str(error)
    except OSError as error:
        stopped = f"The file {{error.filename}} couldn't be opened."
    compared = compared_scores_of(PUBLISHED, scores)
    if stopped:
        verdict = f"Not reproduced: {{stopped}}"
        apart = [stopped]
    else:
        apart = score_differences_of(compared, TOLERANCE)
        verdict = replay_verdict_of(differences, apart, len(compared){noun}){tables}
    report_result(here.with_name(f"{{MODEL}}-result.json"), MODEL, compared, verdict,
                  [*differences, *apart]{noun}{newer_weeks})


{definitions}
'''


# How the Study's folder is read from what follows the script's name, and the same where a CSV
# file can be named there too.
_STUDY_NAMED = """\
    if len(sys.argv) > 1:
        study = Path(sys.argv[1])"""
_STUDY_AMONG_FILES = """\
    folders = [each for each in sys.argv[1:] if not each.lower().endswith(".csv")]
    if folders:
        study = Path(folders[0])"""
# How the tables a script made again are counted in its verdict.
_TABLES_COMPARED = """
        tables = table_differences_of(here.with_name({folder}), packet / {packet_folder})
        apart += tables
        verdict = verdict_with_tables(verdict, tables)"""
# The counts and sums behind a model's scores, where the run's log has them.
_RAW_STATISTICS = """\
# The counts and sums behind those scores, by part. `raw_totals_of`, below, says what each of
# `raw` and `weighted` is, and the packet's run-log-actions.csv what each of `rows` is, under
# statistics_kept. Of `rows`, only `scored` and `scored_weight` are compared.
RAW_STATISTICS = {raw_statistics}
"""
# The comment above what a run published: a model's scores, and a run's estimates.
_ABOUT_SCORES = """\
# What the run published, by part of the Split, then by class: "" is the whole Target. A score's
# _low and _high are the ends of its interval. The docstring that says what each score is:
# {score_functions}, below."""
_ABOUT_ESTIMATES = """\
# What the run published, by the rows it was worked out on, then by what it is about, then by
# its name in the run log. The packet's run-log-actions.csv says what each name means."""


def functions_module_of(model: str) -> str:
    """The name Python imports the functions file of `model` by, its file's name without `.py`:
    `order_value__shallow_tree__full_functions` for "order_value-shallow_tree-full". Each `-` is
    two underscores, since "x-ordered_logit" and "x_ordered-logit" are two models. A name this
    would leave unclear, too long or not one Python can import ends in a hash of it instead,
    after three underscores, which no other has. So no two models share a file."""
    module = f"{model.replace('-', '__')}_functions"
    if len(module) <= _LONGEST_MODULE and _PLAIN_NAME.fullmatch(model):
        return module
    end = f"___{hashlib.sha256(model.encode('utf-8')).hexdigest()[:16]}_functions"
    words = re.sub(r"[^A-Za-z0-9]+", "_", f"model {model}")
    return words[:_LONGEST_MODULE - len(end)].strip("_") + end


def write_script(recipe: Path) -> tuple[Path, Path]:
    """Write the Replay script of the recipe at the path `recipe` beside it, under its name
    with `.py`, and the script's functions file. Return the paths of the two, in that order. A
    recipe version or a step this Toolbox doesn't know is refused by name, and nothing is
    written."""
    content = json.loads(recipe.read_text(encoding="utf-8"))
    _refuse_unknown(content)
    module = functions_module_of(content["model"])
    paths = recipe.with_suffix(".py"), recipe.with_name(f"{module}.py")
    needed = [*_functions_called_by(content), *_ALWAYS]
    if "tables_folder" in content.get("about", {}):
        needed += _FOR_TABLES
    if content.get("about", {}).get("reads_newer_rows"):
        needed += _FOR_NEWER_WEEKS
    copied = _copied_for(needed)
    texts = _script_text_of(content, module, copied), _functions_text_of(content, copied)
    for path, text in zip(paths, texts, strict=True):
        path.write_text(text, encoding="utf-8", newline="\n")
    return paths


def _refuse_unknown(recipe: dict[str, object]) -> None:
    """Refuse a `recipe` of another version, or with a step that isn't in `STEPS`."""
    version = recipe.get("version")
    if version != RECIPE_VERSION:
        refuse(f"The recipe is version {version}, and this Toolbox builds a Replay script "
               f"from version {RECIPE_VERSION} alone.")
    for step in recipe["steps"]:
        if step["function"] not in STEPS:
            refuse("The Toolbox can't write one of the script's steps "
                   f"({step['function']}).")


def _functions_called_by(recipe: dict[str, object]) -> list[Callable[..., object]]:
    """The function each step of `recipe` calls."""
    return [STEPS[step["function"]].function for step in recipe["steps"]]


def _script_text_of(recipe: dict[str, object], module: str, copied: list[_Copied]) -> str:
    """The text of the Replay script of `recipe`, which imports from the functions file
    `module`, with everything `copied` into that."""
    model = recipe["model"]
    packages = _packages_of(_imports_in(copied))
    makes = "Make one model and its scores again, and compare them with the run's:"
    also = []
    takes = ["It takes as given what the run chose: the Split, how to read each column, the "
             "list of Predictors and every setting. It works out again the cleaned values, the "
             "Predictors made from them, the fit, the predictions and the scores."]
    does = "Make the model again from the data and return its scores, by part of the Split."
    score = compared = "score"
    if "about" in recipe:
        about = recipe["about"]
        makes = about["makes"]
        score = compared = "number"
        takes = [f"It makes these again:\n{listed(about['covered'])}",
                 f"It doesn't make these again:\n{listed(about['not_covered'])}",
                 about["starts"], about["given"], about["parts"]]
        does = "Make the run's numbers again from the data and return them, by the rows read."
        also = about.get("also", [])
        if "tables_folder" in about:
            compared = "number, and each cell of a table,"
    opening = _docstring_of(
        f"{makes}\n{recipe.get('full_name', model)}",
        f"It needs {joined_as_list(['Python', *packages])}, and no EDA Helper. Keep it beside "
        f"{module}.py, which holds the functions it calls: without that file, Python stops and "
        "names it. Open a terminal in this file's folder and run:",
        f"    python {model}.py",
        "If you moved it, or copied the Data packet elsewhere, keep the packet's files "
        "together and name the Study's folder too:",
        f'    python {model}.py "path/to/the study"',
        *also, *takes,
        f"It prints each published {score} beside the one made again, and writes the same to "
        f"{model}-result.json. Whatever differs from the run, such as a Raw data file or a "
        "version, is a warning, and it carries on. The last line is the verdict, one of three:",
        f'- "matches": every {compared} is within 1 part in {1 / TOLERANCE:,.0f} of the '
        "published one. What else differs from the run, if anything, is named after it.\n"
        '- "doesn\'t match": at least one of them differs by more.\n'
        '- "Not reproduced": it couldn\'t go on, and the line says what is missing.')
    names = {function.__name__ for function in _functions_called_by(recipe)}
    return _SCRIPT.format(
        opening=opening, does=does, returned=STEPS[recipe["steps"][-1]["function"]].gives,
        steps=_steps_text_of(recipe["steps"]),
        functions_import=_import_text_of(module, [
            *(["RAW_STATISTICS"] if recipe.get("raw_statistics") else []), "ROWS_FILE",
            *sorted({*names, "run_and_compare"})]))


def listed(items: Iterable[str]) -> str:
    """`items` as the lines of one list, which reads on to a full stop."""
    return "\n".join(f"- {item}" for item in items).replace("\n", ";\n") + "."


def _functions_text_of(recipe: dict[str, object], copied: list[_Copied]) -> str:
    """The text of the functions file of `recipe`, which holds everything `copied`."""
    published = {}
    # The whole Target's scores come before each class's.
    for score in sorted(recipe["published"], key=lambda score: "class" in score):
        by_class = published.setdefault(score["part"], {})
        by_class.setdefault(score.get("class", ""), {})[score["measure"]] = score["value"]
    imports = _imports_in(copied)
    stops = "ValueError"
    if any(each.name == Refused.__name__ for each in copied):
        stops = f"(ValueError, {Refused.__name__})"
    opening = _docstring_of(
        f"Keep this file beside {recipe['model']}.py, which calls the functions in it.",
        "You can skip it: the script has every step in order. This file holds how each step is "
        "done, what the run published, and the comparison with it.")
    names = {each.name for each in copied}
    says_what = [f"`{function.__name__}`" for function in _SCORE_FUNCTIONS
                 if function.__name__ in names]
    about_published, noun, tables = _ABOUT_ESTIMATES, ', noun="numbers"', ""
    about = recipe.get("about", {})
    if "tables_folder" in about:
        tables = _TABLES_COMPARED.format(
            folder=_literal_of(about["tables_folder"], 0),
            packet_folder=_literal_of(replay_tables.TABLE_FOLDER, 0))
    if "about" not in recipe:
        about_published = _ABOUT_SCORES.format(score_functions=joined_as_list(says_what))
        noun = ""
    reads_newer_rows = about.get("reads_newer_rows", False)
    raw_statistics = ""
    if recipe.get("raw_statistics"):
        raw_statistics = _RAW_STATISTICS.format(
            raw_statistics=_literal_of(recipe["raw_statistics"], 0))
    return _FUNCTIONS.format(
        raw_statistics=raw_statistics,
        newer_weeks=", newer_weeks=newer_weeks_said()" if reads_newer_rows else "",
        about_published=about_published, noun=noun, tables=tables,
        study_named=_STUDY_AMONG_FILES if reads_newer_rows else _STUDY_NAMED,
        opening=opening, name=_literal_of(recipe["model"], 0),
        imports=_imports_text_of(imports), stops=stops,
        packages=_literal_of(_packages_of(imports), 0),
        rows_file=_literal_of(ROWS_FILE, 0), report_prefix=_literal_of(REPORT_PREFIX, 0),
        tolerance=TOLERANCE, versions=_literal_of(recipe["versions"], 0),
        published=_literal_of(published, 0), definitions=_definitions_text_of(copied))


def _docstring_of(*paragraphs: str) -> str:
    """The docstring that opens a file: `paragraphs` with a blank line between them, each line
    of them wrapped to a script's width."""
    wrapped = []
    for position, paragraph in enumerate(paragraphs):
        start = '"""' if position == 0 else ""
        wrapped.append("\n".join(
            textwrap.fill(line, LINE_WIDTH, break_long_words=False, break_on_hyphens=False,
                          subsequent_indent="  " if line.startswith("- ") else "")
            for line in f"{start}{paragraph}".split("\n")))
    return "\n\n".join(wrapped) + '\n"""'


# --- What a script copies ---------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class _Copied:
    """Something a script holds under the name `name`: what the Toolbox's `module` defines by
    `node`, its import, assignment, function or class."""

    name: str
    module: str
    node: ast.stmt


def _name_bound_by(alias: ast.alias) -> str:
    """The name that an import of `alias` gives: `import importlib.util` gives importlib."""
    return alias.asname or alias.name.partition(".")[0]


@cache
def _lines_and_nodes_of(module: str) -> tuple[list[str], dict[str, ast.stmt]]:
    """The lines of the loaded `module`'s file, and what defines each of its names."""
    source = inspect.getsource(sys.modules[module])
    nodes = {}
    for node in ast.parse(source).body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            nodes[node.name] = node
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            nodes |= {_name_bound_by(alias): node for alias in node.names}
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                nodes |= {part.id: node for part in ast.walk(target)
                          if isinstance(part, ast.Name)}
    return source.splitlines(), nodes


@cache
def _definition_of(name: str, module: str) -> _Copied | None:
    """What the name `name` is in `module`, followed to the Toolbox module that defines it or
    to the import of a library; None for a name of Python's own."""
    _, nodes = _lines_and_nodes_of(module)
    node = nodes.get(name)
    if node is None:
        return None
    if isinstance(node, ast.ImportFrom) and node.level:
        if node.module is None:
            refuse(f"A Replay script can't copy code that reads the whole module {name}.")
        (original,) = [alias.name for alias in node.names
                       if _name_bound_by(alias) == name]
        return _definition_of(original, f"{__package__}.{node.module}")
    return _Copied(name=name, module=module, node=node)


@cache
def _names_read_by(text: str) -> tuple[str, ...]:
    """The names the function, class or assignment `text` reads from around it, its hints'
    included, in name order."""
    top = symtable.symtable(text, "copied", "exec")
    names = set()
    waiting = [top]
    while waiting:
        table = waiting.pop()
        waiting += table.get_children()
        names |= {symbol.get_name() for symbol in table.get_symbols()
                  if symbol.is_referenced() and (table is top or symbol.is_global())}
    return tuple(sorted(names))


def _text_of(copied: _Copied) -> str:
    """The text of `copied` as its module has it, with a decorator, and a constant's comment
    above it. A constant worked out from the Toolbox's others is written as its value, but for
    one that is a record, or a hint, of a class the script holds, or that lists functions."""
    lines, nodes = _lines_and_nodes_of(copied.module)
    node = copied.node
    first = min([node.lineno, *(each.lineno for each in getattr(node, "decorator_list", []))])
    text = "\n".join(lines[first - 1:node.end_lineno])
    if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
        return text
    reads = [nodes[name] for name in _names_read_by(text) if name in nodes]
    is_plain = isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
    if not is_plain or any(not isinstance(each, (ast.Import, ast.ImportFrom, ast.ClassDef)) or
                           getattr(each, "level", 0) for each in reads):
        value = vars(sys.modules[copied.module])[copied.name]
        as_value = f"{copied.name} = {_literal_of(value, 0)}"
        if not is_plain or _is_python(as_value):
            text = as_value
    comment = first - 1
    while comment > 0 and lines[comment - 1].startswith("# ") and not lines[
            comment - 1].startswith("# ---"):
        comment -= 1
    return "\n".join([*lines[comment:first - 1], text])


def _is_python(text: str) -> bool:
    """Whether `text` is Python that can be read back, as one that holds a function isn't."""
    try:
        ast.parse(text)
    except SyntaxError:
        return False
    return True


def _copied_for(called: list[Callable[..., object]]) -> list[_Copied]:
    """The functions `called` and everything they read, in turn, once each, in the order their
    modules have them, those of `replay_functions` first. Two different things of one name are
    refused, since a script can hold only one."""
    found = {}
    waiting = [_definition_of(function.__name__, function.__module__) for function in called]
    while waiting:
        copied = waiting.pop()
        if copied is None or found.get(copied.name) == copied:
            continue
        held = found.setdefault(copied.name, copied)
        if isinstance(copied.node, (ast.Import, ast.ImportFrom)):
            if _import_line_of(held) != _import_line_of(copied):
                refuse(f"A Replay script can't import two things as {copied.name}.")
            continue
        if held is not copied:
            refuse(f"A Replay script can't hold {copied.name} from both {held.module} and "
                   f"{copied.module}. Rename one of them.")
        waiting += [_definition_of(name, copied.module)
                    for name in _names_read_by(_text_of(copied))]
    return sorted(found.values(), key=lambda each: (
        each.module not in _STEP_MODULES, each.module, each.node.lineno, each.name))


def _import_line_of(copied: _Copied) -> tuple[str, str]:
    """The module an import reads and what it takes from it, such as ("scipy", "special"), or
    "" for the module itself, with the name it goes by where that differs."""
    (alias,) = [each for each in copied.node.names
                if _name_bound_by(each) == copied.name]
    renamed = f" as {alias.asname}" if alias.asname else ""
    if isinstance(copied.node, ast.Import):
        return f"{alias.name}{renamed}", ""
    return copied.node.module, f"{alias.name}{renamed}"


def _root_of(imported: _Copied) -> str:
    """The package an import reads."""
    return _import_line_of(imported)[0].split()[0].partition(".")[0]


def _imports_text_of(imports: list[_Copied]) -> str:
    """The import lines of a functions file: Python's own modules, then the libraries'. Its
    `run_and_compare` reads the first three whatever the steps do."""
    taken = {("sys", ""), ("pathlib", "Path"), ("collections.abc", "Callable"),
             *(_import_line_of(each) for each in imports)}
    groups = []
    for is_library in (False, True):
        lines, names = [], {}
        for module, name in sorted(taken):
            root = module.split()[0].partition(".")[0]
            if (root not in sys.stdlib_module_names) != is_library:
                continue
            if name:
                names.setdefault(module, []).append(name)
            else:
                lines.append(f"import {module}")
        lines += [_import_text_of(module, listed) for module, listed in names.items()]
        groups.append("\n".join(lines))
    return "\n\n".join(groups)


def _import_text_of(module: str, names: list[str]) -> str:
    """The import of `names` from `module`, with a line for each where one can't hold them."""
    line = f"from {module} import {', '.join(names)}"
    if len(line) <= LINE_WIDTH:
        return line
    return "\n".join([f"from {module} import (", *(f"    {name}," for name in names), ")"])


def _imports_in(copied: list[_Copied]) -> list[_Copied]:
    """The imports among what is `copied`."""
    return [each for each in copied if isinstance(each.node, (ast.Import, ast.ImportFrom))]


def _packages_of(imports: list[_Copied]) -> list[str]:
    """The packages `imports` read from, once each, by the name pip installs them by, which the
    run's versions are listed under."""
    roots = {_root_of(each) for each in imports} - sys.stdlib_module_names
    return [_PACKAGE_NAMES.get(root, root) for root in sorted(roots)]


def _constants_text_of(copied: list[_Copied]) -> tuple[list[str], list[str], set[str]]:
    """The text of each constant among what is `copied`, with the class of any that is a record
    before it; the text of those that list functions, which come after them; and the names of
    the classes so placed."""
    constants = []
    # A constant that is one of a class's records needs the class before it.
    classes = {each.name: each for each in copied if isinstance(each.node, ast.ClassDef)}
    placed = set()
    functions_held = {each.name for each in copied if isinstance(each.node, ast.FunctionDef)}
    lists_of_functions = []
    for each in copied:
        if isinstance(each.node, (ast.Assign, ast.AnnAssign)):
            text = _text_of(each)
            if functions_held & set(_names_read_by(text)):
                lists_of_functions.append(text)
                continue
            for name in _names_read_by(text):
                if name in classes and name not in placed:
                    placed.add(name)
                    constants.append(f"\n\n{_text_of(classes[name])}\n\n")
            constants.append(text)
    return constants, lists_of_functions, placed


def _definitions_text_of(copied: list[_Copied],
                         step_modules: tuple[str, ...] = _STEP_MODULES) -> str:
    """The text of everything `copied` but the imports: the constants, the functions of
    `step_modules`, which the steps call, and the Toolbox's own code that these call."""
    constants, lists_of_functions, placed = _constants_text_of(copied)
    own, borrowed = [], []
    for each in copied:
        if each.name in placed or isinstance(each.node, (ast.Assign, ast.AnnAssign)):
            continue
        if not isinstance(each.node, (ast.Import, ast.ImportFrom)):
            (own if each.module in step_modules else borrowed).append(_text_of(each))
    parts = []
    if constants:
        parts.append(f"{_heading_of('What the functions below read')}\n\n\n"
                     + "\n".join(constants))
    parts.append("\n\n\n".join([_heading_of("The functions the steps call"), *own]))
    if borrowed:
        parts.append("\n\n\n".join([
            _heading_of("Copied letter for letter from EDA Helper, which isn't needed"),
            *borrowed]))
    if lists_of_functions:
        parts.append("\n\n\n".join([_heading_of("Which of those functions are used"),
                                     *lists_of_functions]))
    return "\n\n\n".join(parts)


def _heading_of(title: str) -> str:
    """The line that opens a section of a script."""
    return f"# --- {title} ".ljust(LINE_WIDTH, "-")


def _steps_text_of(steps: list[dict[str, object]]) -> str:
    """The body of the script's `make_again`: each step as one call. Steps in a row that call
    the same function, with the same note, share a number and its reason."""
    lines = []
    alike = groupby(steps, key=lambda step: (step["function"], step.get("note", ""),
                                             step.get("of_linked", False)))
    for number, ((function, note, of_linked), calls) in enumerate(alike, start=1):
        written = STEPS[function]
        if of_linked:
            written = replace(written, reads=_LINKED_NAMES.sub(_linked_name_of, written.reads),
                              gives=_LINKED_NAMES.sub(_linked_name_of, written.gives))
        parameters = [step["parameters"] for step in calls]
        why = written.comment_on(parameters)
        if note:
            # A note that ends in a list has its reason on the next line.
            why = f"{note}{why}" if note.endswith("\n") else f"{note} {why}"
        lines += ["", *_comment_lines_of(f"{number}. {why}")]
        for given in parameters:
            lines += _call_lines_of(written, given)
    return "\n".join(lines[1:])


def _linked_name_of(found: re.Match[str]) -> str:
    """What a step calls another dataset's `columns` or `split`, so that it doesn't take the
    place of the Target's."""
    return {"columns": "linked", "split": "linked_split"}[found[0]]


def _comment_lines_of(text: str) -> list[str]:
    """`text` as a comment inside a function, on lines no wider than a script's, each line of
    it on a line of its own, and the rest of an item of a list set in under it."""
    lines = []
    for line in text.split("\n"):
        lines.append("    #")
        for word in line.split(" ") if line else []:
            if len(lines[-1]) + 1 + len(word) > LINE_WIDTH:
                lines.append("    #  " if line.startswith("- ") else "    #")
            lines[-1] += f" {word}"
    return lines


def _call_lines_of(step: _Step, parameters: dict[str, object]) -> list[str]:
    """The call of `step` with `parameters`, on one line where it fits, else one line or more
    for each parameter."""
    name = step.function.__name__
    start = f"    {step.gives} = {name}(" if step.gives else f"    {name}("
    given = [step.reads] if step.reads else []
    given += [f"{key}={_flat_literal_of(value)}" for key, value in parameters.items()]
    short = ", ".join(given)
    if len(start) + len(short) + 1 <= LINE_WIDTH:
        return [f"{start}{short})"]
    lines = [start]
    if step.reads:
        lines.append(f"        {step.reads},")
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
    letters before it; else a dict with a line for each key, a list filled line by line, or a
    text in brackets, in pieces that Python joins."""
    flat = _flat_literal_of(value)
    if indent + taken + len(flat) < LINE_WIDTH or not isinstance(value, (dict, list, str)):
        return flat
    inside = " " * (indent + 4)
    if isinstance(value, str):
        pieces = []
        for letter in value:
            if pieces and len(inside + _flat_literal_of(pieces[-1] + letter)) <= LINE_WIDTH:
                pieces[-1] += letter
            else:
                pieces.append(letter)
        return "\n".join(["(", *(f"{inside}{_flat_literal_of(piece)}" for piece in pieces),
                          " " * indent + ")"])
    if isinstance(value, dict):
        items = []
        for key, item in value.items():
            name = _literal_of(key, indent + 4, 2)
            before = len(name.rpartition("\n")[2]) + 2
            if "\n" in name:
                before -= indent + 4
            items.append(f"{inside}{name}: {_literal_of(item, indent + 4, before)},")
        return "\n".join(["{", *items, " " * indent + "}"])
    lines = [inside]
    for item in value:
        text = f"{_literal_of(item, indent + 4)},"
        if lines[-1] != inside and len(lines[-1]) + 1 + len(text) > LINE_WIDTH:
            lines.append(inside)
        lines[-1] += text if lines[-1] == inside else f" {text}"
    return "\n".join(["[", *lines, " " * indent + "]"])
