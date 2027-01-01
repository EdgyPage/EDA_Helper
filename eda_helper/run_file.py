"""The one reader and writer of a run's Run file, `run.json`, and of the edit the
Dashboard saves, `run.edit.json`: its sections, the check that says every reason a Run
file isn't valid, its hash, and how a step's Proposals replace those it made before.

**The format.** A Run file is JSON: indented by two spaces, its sections and each section's
keys in one fixed order, and a `notes` field wherever a person would write a comment.
Python's standard library and plain JavaScript both read and write it with nothing added.
Its text is exactly what JavaScript's `JSON.stringify(run_file, null, 2)` writes, and a
newline, so the Dashboard computes the same hash from the same content.

**The sections**, in their order. Every input is a list, even of one.

- `workflow`: "prepare", "explore", "effects", "periods" or "describe".
- `objective`: the `question` in one sentence; the `targets`, each with the `predictors` offered
  for it and, if you name them, its `units`, such as "dollars", which explore's and effects'
  Reports write beside the Target's numbers (left out, explore writes "in revenue's units" and
  effects the bare number); the declared `hypotheses`, each a `claim` about one Target and the
  Predictors it names, written before the run sees its results, with its `direction`:
  "two-sided" (either way, the default), "greater" or "less", the way it says the Predictor
  moves the Target; the `confidence` level every interval and test of the run is judged at,
  0.95 (from 0.8 to 0.999 it runs as written with no warning; outside them, with a
  warning); and `costs` for decisions about class Targets in explore. Costs are given by
  Target, actual class and then decided class, with the business `units` beside the Target
  names. A cell is a number or a column name for a cost that varies by row. For a Target
  named "late", a cost of 400 under actual "yes" and decided "no" means it costs 400 to
  miss a late order. Enter a gain as a negative cost. A missing cell costs 0 and warns.
  A describe run needs no Target.
- `inputs`: what the run reads, each Study item by its exact version, such as
  "clean-orders-3", never "latest": `clean_datasets`, `raw_data_sources` (file names in
  `raw/`), `batch_folders` (the Batch folders, subfolders of `raw/`, each read as one
  batch), `derived_sets` and `causal_graphs`.
- `links`, how other Clean datasets are read for each Target row. effects reads the datasets
  attached to its Causal graphs' Nodes by it: one not listed is linked by its Node's Unit key
  or, with none, read by day. explore reads it where no one Clean dataset holds a Target and
  every Predictor offered for it. Offer such a Predictor by its own name, such as "oven_temp".
  The run reads it onto the Target's rows as a column named for its dataset and link, such as
  "bakes_oven_temp_last_by_order_id", or "sites_crew_by_site" from a dataset with no times. In
  `objective`, use its own name, and in every other section that long name. `links` holds the
  `cutoff_column`, a time earlier than the outcome, null for the outcome time: only rows known
  strictly before it are read. A Target row missing either time reads nothing (effects leaves
  its Unit out). Where the cutoff is later than the outcome, the outcome's time is used
  instead. And `datasets`, one item for each dataset not read by the defaults:
  - `dataset`: the Clean dataset, by its exact version;
  - `keys`: the key columns it shares with the Target's dataset, null for the Unit key;
  - `known_at`: the column that says when each row was known. With null, it is the dataset's
    end time where a Causal graph in `inputs.causal_graphs` names one (the later of the two
    dates of a Node that has the hours between them), else the date that prepare split the
    dataset on, else its first date column. In place of either of these two, effects takes
    the first date a Node attaches on the rows where that is later. The run warns where
    another of its dates is later on some rows. Where a row and the outcome
    share a day and one of them has only a date, with no hour, the row is read and the run
    warns;
  - `fixed`: for a dataset with no times, true to say its values never change, such as a
    product's weight, so it can be read. With false, the run goes on without its columns and
    warns. For a dataset that has times, it matters only where there is no outcome time to
    read its rows before: with true they are read, and with false the run refuses.
- `columns`: the `grouping_columns`; the `period_columns`; and `kinds`, the kind each
  column was tagged with in the Dashboard (category, number or date), a hint only, since
  prepare's Proposals make the final call; and `fills`, how each column's missing values are
  filled for a model, such as {"price": "median"}: "mean", "median", "mode" or
  "missing_level", worked out on the Training part only, never in a prepare run.
  `features` holds Explore requests. For example, `{"date_pairs": [["ordered", "shipped"]],
  "holidays": "holidays.csv", "lags": ["order_value"]}` asks for days from order to shipment,
  holiday flags from a CSV of dates in the Study's `holidays/` folder, and previous order
  values and rolling summaries per Unit. Lags need a Unit key and date.
  `known_times` says when a Predictor's values were known, for explore and effects. Each item
  has the `column` and either `known_at`, a date column of the Target's dataset, or
  `before_outcome`, true to say that it was known before the outcome, which nothing checks.
  `known_at` is compared with the outcome's date, the column that
  `effects.outcome_time_column` names, in an explore run too. A column whose date is later
  is refused. Where that key is null or names no date column of the dataset, nothing is
  compared, and the column is listed as not shown to be before the outcome. A column that
  isn't named here is listed as not known, but for two: a date Predictor whose own dates are
  later than the outcome's (explore warns of it and effects refuses it), and a column read
  from another dataset, whose time comes from `links`.
- `split`, how the Split's three parts are made (Training, Validation, Confirmation):
  - `method`: "auto" picks one of the next three from the data: "forward_cycles" (whole
    years in time order, with 3 years or more), "blocked_season" (whole weeks held out
    within each month) or "units_within_segments" (whole Units shuffled within each
    Segment, with no date); "stratified_random" draws single rows within strata, only for
    data with no Unit key and no date; "column" uses the person's own column;
  - `shares`: each part's share of the rows, [0.6, 0.2, 0.2];
  - `date_column`: the date the time methods cut on; `cycle`: the seasonal cycle, "year";
    `min_cycles_forward`: the years "auto" needs before it splits forward, 3;
  - `block`: the span of time never cut between parts, "week" (or "day", "month");
    `buffer_days`: the days left out of the Training part beside each held-out block, null
    for the usual 2 (7 before each cut forward in time); `held_out_run`: how many blocks
    in a row are held out together, 1;
  - `unit_key`: the Unit key column; `hold_out_units`: true to keep the Validation and
    Confirmation parts' Units out of the Training part too, to score new Units;
  - `strata`: the columns each part keeps the mix of, null for the Grouping columns;
    `cluster_strata`: null, or `{"k": ..., "predictors": [...]}` to add k groups found from
    those Predictors as one more; `min_stratum_blocks`: below this many blocks, a stratum
    is merged into "other", 5;
  - `floors`: the fewest rows and Units each Segment keeps in the Validation and
    Confirmation parts, 100 and 5, or null; `seed`: the random seed, null for one the
    Toolbox picks and records;
  - `rebalance`: the rule, written beforehand, for drawing again: at most `max_draws` draws
    (20), until every floor is met (`floors_met`), every standardized mean difference is at
    most `max_abs_smd` (0.1) and every stratum's share is within `max_share_gap` (0.01);
    null for one draw;
  - `partition_column` and `partition_map`, for method "column" only: the column, and which
    of its values go to "training", "validation" and "confirmation".
- `suite`: `add` names methods to run beyond the defaults; it only adds, never skips. `only`
  narrows the models explore fits: null for every model it fits by default, "best" for the
  best of each family in the latest finished run of the same Workflow, or a list of model
  names. `settings` holds, by model, the settings the Toolbox lets a Run file change, such
  as {"gradient_boosting": {"iterations": 300}}, and beside the models `sample_rows`, the
  shared upper limit on Training rows for sampled fits (200,000 by default). Quantile fits
  also have a 50,000-row limit. For example, `{"gradient_boosting": {"iterations": 300},
  "sample_rows": 100000}` sets both. A model, setting or value outside the shared rule data
  is refused. A value outside its recommended range runs with a warning.
  `leaderboard` is how many models a Report's leaderboard shows, 10 (from 5 to 50 with no
  warning). `search` is "default" to ask for a guided search that tries and scores model
  choices on the Validation part. "off" asks for only the plain fit, using the Run file
  and accepted Proposals. `rounds` is how much the search checks and rules out;
  successive halving's own rounds are the halving rounds. "gate" only checks: the Report warns
  where two simple models show only weak evidence of predicting a Target, and the search runs
  anyway. "one", the default, also drops each model not shown to beat
  the baseline. "shrink" also takes the Predictors no kept model was shown to need out of
  the lists and searches again, up to 3 cycles. "off" does none of these. `pin`
  fixes choices by model, such as `{"logit": {"predictors": "pruned"}}`. A pinned model
  skips the search and uses the plain fit's choices for anything omitted. The allowed stages
  and their choices are in `rules.json`, under `run_file.allowed_values.pin`, and those of
  one model alone, such as kNN's `"reduced"` Predictors, under `pin_by_model`. The stage
  `preparation` is `"as_is"`, each number column as it is, which a model that scales then
  scales by its mean and spread, or, for the models named there, `"straightened"`, each
  skewed one put through a power first. The stage `zero_flags` is `"off"`, or `"on"` for a flag
  that says where it is zero, beside each number column with at least 20 zeros and 20 other
  values in the Training part. `median_flags` takes the same two choices, `"on"` for a flag
  that says where a number is above its Training median, beside each number column with at
  least 20 Training rows above it and 20 others. `flags_together` takes them too, `"on"` for
  one category of two or three flags that count only together. A
  `budget` like "90 minutes" sets an allowance that the search spends on work. The amount
  sets no clock deadline. Use null for the default. `fit_weights` is null for
  a fit without the Split's weights, or "stratum" to give each group defined by the Split
  its original share of influence in the fit. No fit reads it yet, and the Run plan warns of it.
  `interactions` keeps 10 by default, with 0 to turn them off and a memory
  warning above 25. `interaction_models`, 3 by default, is how many of the compared
  models (the leaderboard's, less the baseline, the Bayesian network and the 90th
  percentile's quantile regression) are also fitted with those interactions, those scoring
  best on Validation without them first, with a warning outside 1 to 10; a number at or
  past the count of compared models fits every one. `coverage` is the share
  of future outcomes a prediction interval aims to cover, 0.9 by default, with a warning
  outside 0.8 to 0.99. `routing` says whether parts of the rows get a search of their own. The
  name of a category column, such as "site", asks for one search on every row, whose models
  read that column, and one on the rows of each of its categories with enough of them, whose
  models don't. "off" makes the one search on every row. "auto", the default, does the same
  for now: it is kept for a search that finds such parts by itself.
- `combinations`: new Predictors, each a `name`, an `operation` ("ratio" or "difference" of
  two columns in order, or "product" or "sum" of two or more) and its `columns`. Explore
  also accepts requests for combinations fitted on Training rows. Order the number before
  the category for "slope by level" (a separate slope per level) and "deviation from group"
  (subtract the level's Training mean). "combined" joins categories in the listed order.
  An accepted "centered product" keeps its Training centers in `parameters`; a "fitted
  tree rule" keeps the branches and any fitted category labels there. A product, slope or
  deviation made from skewed columns that were straightened first keeps their powers there,
  under `straightened`, such as `{"price": {"transform": "box_cox", "lambda": 0}}`.
- `effects`: the `outcome_time_column`, the time each Unit's outcome is recorded at, null for
  the date that prepare split the Target's dataset on (check that it is the outcome's);
  `follow_up_days`, how many days after a Unit starts its outcome is counted, null for no
  limit; `keyless_lag_days`, the days between a Unit passing a Node with no Unit key and
  the day whose value it takes, 0; `search_time_limit_minutes` for the graph search, 10;
  and `what_if`, a list of scenarios to estimate in Effects. Each gives a `node` and the
  `value` to imagine for every Unit, such as `[{"node": "staffing", "value": 12}]`.
- `periods`: the `grain`, "week" (weeks starting Monday) or "day".
- `cleaning_scripts`: the Cleaning scripts the run uses, by their file names in the Study's
  `cleaning/` folder: the Raw data source and the script's number, such as "orders-1.py".
  One per Raw data source.
- `quality_rules`, prepare's only: each data quality rule, a `rule` comparing columns or
  numbers, such as "end_date >= start_date" or "0 <= discount <= 1", and `if_failing`:
  "leave_out" to leave a failing row out with a count, or "refuse" to stop the run.
- `graphs`: the Graph requests. A request from the Graph menu draws from what the run read: its
  `kind` from the Graph menu, its columns `y`, `x` and `group` (null where it takes none) or
  a run `table` such as "table:model-scores", and the `parts` it draws, "training",
  "validation" or both, never the Confirmation part. A `model_curve` draws on Validation,
  with the Target in `y`, the Predictor in `x` and `model` naming a fitted model for that
  Target. More than 50 requests warns.
  Changing a request reruns no step.
- `compare_with`: the folder name of an earlier run to compare this run's Report with, or
  null. No step reads it either.
- `analysis`: leave `explore` at "full" or choose "eda" to stop before feature engineering
  and predictive modeling. Leave `describe` at "training" or choose "whole_population"
  to include held-out rows in Describe. Set `compare_preparation` to true to compare Raw
  and Clean data where Preparation history permits.
- `report`: select Topic keys independently for generation (`topics`) and export
  (`export_topics`). Each defaults to null for all applicable Topics. An empty
  `topics` list publishes no Topic pages. An empty `export_topics` list is refused:
  name at least one Topic to export. Set
  `preferred_page_mib` and `warning_page_mib` in positive whole MiB per page, and
  `memory_share` to the fraction of available working memory the Report may use.
  `reader_notes`, true unless you set it to false, puts a Notes button on each page: what a
  reader writes there stays in their browser and in the file they save. These choices leave
  the analysis unchanged.
- `proposals`: written by the Toolbox, never by hand: each Proposal's `id`, `step`,
  `columns`, `change`, `evidence`, `artifact_ids`, its `refuse` and `warn` checks, and
  `no_longer_made` (true when a later pass of its step no longer made it, so it is kept, as
  its Decision still stands).
- `decisions`: the person's, keyed by Proposal id. Each holds the `answer` ("accept",
  "reject", or "change" with the value to use in `new_value`), the `reason`, the `date`,
  `made_in_bulk` (true when `accept_all` wrote it) and `stale` (true when its Proposal has
  since changed, so it is asked again). `run.decide` writes one: an answer that is neither
  "accept" nor "reject" is written as "change" with that value.

**Keys added later.** A Run file written before a key was added (`LATER_KEYS`) reads as one
that holds it at its default, and is written with it. **Warnings.** `warnings_in_run_file`
says what a valid Run file runs with but should be checked: a value outside the range it runs
best in, a model named twice, a graph asked for twice, too many Graph requests.

**The edit.** `run.edit.json` holds `base_hash`, the hash of the Run file the Dashboard
opened, and `run_file`, the whole proposed Run file, and may hold `causal_graphs`, the Causal
graphs drawn in a run's take-away Dashboard, each the values of its file. `read_edit` refuses
one whose base no longer matches, naming the run, `causal_graphs_of_edit` reads its graphs,
and `changes_between` says what it changes, section by section.
`write_run_file` never overwrites a Run file: the old one is kept in the run's `history/`
folder, which holds the Run file's earlier versions (a Predictor's steps are its Lineage,
kept elsewhere).
"""

from __future__ import annotations

import copy
import dataclasses
import datetime
import hashlib
import json
import math
import re
import shutil
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from .paths import RUN_PREFIX
from .records import Decision, Proposal
from .refusals import refuse
from .report_topics import TOPICS
from .rules import RULES, sentence_of
from .text import number_text
from .wording import joined_as_list

# The Run file's rule data, from the shared rule data (`rules.py`), which the Dashboard's
# check reads too: its sections and keys in their fixed order, the values each option may
# take, its limits and patterns, the examples its sentences give, and its check's sentences.
RUN_FILE_RULES = RULES["run_file"]
KEYS = RUN_FILE_RULES["keys"]
ALLOWED_VALUES = RUN_FILE_RULES["allowed_values"]

# Each section, in its fixed order.
SECTIONS = tuple(RUN_FILE_RULES["sections"])
# The keys of each section that is an object, in their fixed order; `starting_run_file`
# writes them in this order, and the check holds every Run file to them.
SECTION_KEYS = {section: tuple(keys)
                for section, keys in RUN_FILE_RULES["section_keys"].items()}
OBJECTIVE_KEYS = SECTION_KEYS["objective"]
INPUTS_KEYS = SECTION_KEYS["inputs"]
# The inputs themselves, without the section's notes.
INPUT_KEYS = tuple(KEYS["input"])
LINKS_KEYS = SECTION_KEYS["links"]
LINK_KEYS = tuple(KEYS["link"])
COLUMNS_KEYS = SECTION_KEYS["columns"]
SPLIT_KEYS = SECTION_KEYS["split"]
SUITE_KEYS = SECTION_KEYS["suite"]
WINNER_SHARES = ("winner_min_first_share", "winner_max_lead_share", "winner_small_bin_share")
WINNER_COUNTS = ("winner_min_distinct",)
EFFECTS_KEYS = SECTION_KEYS["effects"]
PERIODS_KEYS = SECTION_KEYS["periods"]
EXPERIMENT_KEYS = SECTION_KEYS["experiment"]
FORECAST_KEYS = SECTION_KEYS["forecast"]
# The keys of each object inside a section, in their fixed order.
TARGET_KEYS = tuple(KEYS["target"])
# The keys of a Target that may be left out: its units, which way is better, the smallest
# difference that matters and the column its spread is compared by, where the person names
# none.
OPTIONAL_TARGET_KEYS = tuple(KEYS["optional_target"])
# A time-to-event Target's two shapes, read by the keys it holds: its start and end dates
# (with an optional censor date), or its duration and whether the event happened.
START_END_KEYS = tuple(KEYS["start_end"])
DURATION_EVENT_KEYS = tuple(KEYS["duration_event"])
HYPOTHESIS_KEYS = tuple(KEYS["hypothesis"])
GRAPH_REQUEST_KEYS = tuple(KEYS["graph_request"])
FEATURE_KEYS = tuple(KEYS["features"])
WHAT_IF_KEYS = tuple(KEYS["what_if"])
# A location's name and its latitude and longitude columns.
LOCATION_KEYS = tuple(KEYS["location"])
FORECAST_MEASURE_KEYS = tuple(KEYS["forecast_measure"])
QUALITY_RULE_KEYS = tuple(KEYS["quality_rule"])
KIND_KEYS = tuple(KEYS["kind"])
KNOWN_TIME_KEYS = tuple(KEYS["known_time"])
COMBINATION_KEYS = tuple(KEYS["combination"])
INTERACTION_PARAMETER_KEYS = tuple(KEYS["interaction_parameters"])
INTERACTION_CONDITION_KEYS = tuple(KEYS["interaction_condition"])
INTERACTION_POWER_KEYS = tuple(KEYS["interaction_power"])
# The transforms that can straighten a skewed number column before a combination reads it.
POWER_TRANSFORMS = ("box_cox", "yeo_johnson")
CENTERED_PRODUCT = "centered product"
COMBINED = "combined"
FITTED_TREE_RULE = "fitted tree rule"
FLOORS_KEYS = tuple(KEYS["floors"])
REBALANCE_KEYS = tuple(KEYS["rebalance"])
CLUSTER_STRATA_KEYS = tuple(KEYS["cluster_strata"])
# The three parts of a Split, as `partition_map` names them.
PARTS = tuple(KEYS["parts"])
# A Proposal's and a Decision's keys are their records' fields.
PROPOSAL_KEYS = tuple(field.name for field in dataclasses.fields(Proposal))
DECISION_KEYS = tuple(field.name for field in dataclasses.fields(Decision)
                      if field.name != "proposal_id")

# The values each option of a fixed few may take.
WORKFLOWS = tuple(ALLOWED_VALUES["workflows"])
RUN_PLAN_ID = "run-plan"
SPLIT_METHODS = tuple(ALLOWED_VALUES["split_methods"])
TIME_SPLIT_METHODS = tuple(ALLOWED_VALUES["time_split_methods"])
CYCLES = tuple(ALLOWED_VALUES["cycles"])
BLOCKS = tuple(ALLOWED_VALUES["blocks"])
KINDS = tuple(ALLOWED_VALUES["kinds"])
OPERATIONS = tuple(ALLOWED_VALUES["operations"])
TRAINING_OPERATIONS = tuple(ALLOWED_VALUES["training_operations"])
NAMED_TECHNIQUES = tuple(ALLOWED_VALUES["named_techniques"])
RUN_RULE_NAMES = tuple(ALLOWED_VALUES["run_rules"])
SUITE_ADD_ARGUMENTS = ALLOWED_VALUES["suite_add_arguments"]
STANDARD_TEST_NAMES = tuple(name for name, form in SUITE_ADD_ARGUMENTS.items()
                            if "number" in form)
MODEL_GRAPH_KIND = ALLOWED_VALUES["model_graph_kind"]
MODEL_PREDICTOR_SETS = tuple(ALLOWED_VALUES["model_predictor_sets"])
# The operations that take exactly two columns, in order: the first divided by, or less,
# the second.
TWO_COLUMN_OPERATIONS = tuple(ALLOWED_VALUES["two_column_operations"])
GRAINS = tuple(ALLOWED_VALUES["grains"])
# Which way of a Target is better, and how a forecast totals each measure over a week.
BETTER = tuple(ALLOWED_VALUES["better"])
FORECAST_HOW = tuple(ALLOWED_VALUES["forecast_how"])
ANSWERS = tuple(ALLOWED_VALUES["answers"])
# Which way a declared hypothesis says its Predictor moves its Target, "two-sided" for either.
DIRECTIONS = tuple(ALLOWED_VALUES["directions"])
# How a column's missing values are filled for a model: the mean, the median or the mode of a
# number, or missing as its own level of a category.
FILLS = tuple(ALLOWED_VALUES["fills"])
# The most times explore's search fits its Predictor lists where `suite.rounds` is
# "shrink", the first time counted.
SHRINK_CYCLES = 3
# The parts of the Split a Graph request may draw, and those it never draws: the Confirmation
# part is opened only to confirm.
GRAPH_PARTS = tuple(ALLOWED_VALUES["graph_parts"])
PARTS_NO_GRAPH_DRAWS = tuple(part for part in PARTS if part not in GRAPH_PARTS)
# What a run does with a data quality rule's failing rows: leave them out, or refuse.
IF_FAILING = tuple(ALLOWED_VALUES["if_failing"])
# Every model `suite.only` may name: the models table's (`suite_models.MODELS`, which a
# test holds alike).
MODELS = tuple(ALLOWED_VALUES["models"])
# What a Graph request's table begins with: it names a table of the run's Data packet.
TABLE_PREFIX = "table:"

# The largest whole number JavaScript holds exactly; a larger one would change in the Dashboard.
LARGEST_WHOLE_NUMBER = RUN_FILE_RULES["largest_whole_number"]
EXPONENTIAL_INTEGER_FROM = RUN_FILE_RULES["exponential_integer_from"]
# How far three shares may add up away from 1, for the rounding of decimals.
SHARES_TOLERANCE = RUN_FILE_RULES["shares_tolerance"]
# The least whole number each whole-number option takes, by the label the check names it by.
LEAST = RUN_FILE_RULES["least"]
# The example each list's sentence gives, by the list's label.
EXAMPLES = RUN_FILE_RULES["examples"]
REPORT_BOUNDS = RUN_FILE_RULES["report_bounds"]
# The range each option runs best in, by its label, as [lowest, highest]: outside it, a
# warning, and the run uses the value as written.
RANGES = RUN_FILE_RULES["ranges"]
# The most Graph requests a Report draws; past it, a warning, and the rest are listed.
MOST_GRAPHS = RUN_FILE_RULES["most_graphs"]
# The most levels of a column the best-level comparison keeps; past it, the rest fold into one.
MOST_KEPT_LEVELS = RUN_FILE_RULES["most_kept_levels"]
# The keys a Run file gained after its first release, each with its default: a Run file
# written before them is read with each at its default. By where each sits: whole sections,
# keys of a section, and a declared hypothesis's keys.
LATER_KEYS = RUN_FILE_RULES["later_keys"]
# The Workflows that read each key only some read, by its label: in a Run file of another
# Workflow, it stays at its default.
READ_IN = RUN_FILE_RULES["read_in"]

# An exact version of a Study item, by its kind in `inputs`: its pattern, and an example.
VERSION_NAMES = {key: (re.compile(pattern), example)
                 for key, (pattern, example) in RUN_FILE_RULES["version_names"].items()}
# A Cleaning script's file name, `<raw source>-<n>.py`.
CLEANING_SCRIPT_NAME = re.compile(RUN_FILE_RULES["cleaning_script_name"])
# A day, written as 2026-12-03.
DATE_PATTERN = re.compile(RUN_FILE_RULES["date_pattern"])
BUDGET_PATTERN = re.compile(RUN_FILE_RULES["budget_pattern"])
YEARS_PATTERN = re.compile(RUN_FILE_RULES["years_pattern"])
HOLIDAY_FILE_PATTERN = re.compile(RUN_FILE_RULES["holiday_file_pattern"])
HISTORY_FOLDER = "history"


def _analysis_choice(content: dict[str, object], workflow: str) -> object:
    """The Run file's `analysis` choice for `workflow`; None where `content` is another
    Workflow's Run file or holds no `analysis`. A step's view of a Run file names no Workflow,
    so it reads the choice of its own."""
    if "analysis" not in content or content.get("workflow") not in (None, workflow):
        return None
    return content["analysis"].get(workflow)


def eda_only(content: dict[str, object]) -> bool:
    """Whether this Explore run stops after observed-data analysis."""
    return _analysis_choice(content, "explore") == "eda"


def fits_models(content: dict[str, object]) -> bool:
    """Whether this run fits models: a full Explore run, or a step's view of one that reads
    no `analysis`."""
    return content.get("workflow", "explore") == "explore" and not eda_only(content)


def whole_population(content: dict[str, object]) -> bool:
    """Whether this Describe run reads the whole eligible population, every part of the Split,
    rather than its eligible Training rows."""
    return _analysis_choice(content, "describe") == "whole_population"


def training_only(content: dict[str, object]) -> bool:
    """Whether this run reads eligible Training rows alone: an EDA-only Explore run, or a
    Describe run on Training."""
    return eda_only(content) or _analysis_choice(content, "describe") == "training"


def refuse_beyond_training(content: dict[str, object], kind: str, parts: list[str]) -> None:
    """Refuse a Graph request a run on eligible Training rows alone can't draw: a model
    curve, or a graph of Validation."""
    if training_only(content) and (kind == MODEL_GRAPH_KIND or "validation" in parts):
        refuse(_sentence("graph_training_only"))


def one_clean_dataset(content: dict[str, object]) -> str:
    """The name of the one Clean dataset an experiment or forecast run reads; refused unless
    its Run file names exactly one."""
    named = content["inputs"]["clean_datasets"]
    if len(named) != 1:
        refuse(_sentence("one_clean_dataset", workflow=content["workflow"], count=len(named)))
    return str(named[0])


def population_text(whole: bool) -> str:
    """The rows a run reads, in words: the whole eligible population where `whole`, else its
    eligible Training rows."""
    return "whole eligible population" if whole else "eligible Training rows"


# A run's folder in its Study, with its Workflow name, run name and version.
RUN_FOLDER_PATTERN = re.compile(f"{RUN_PREFIX}-({'|'.join(WORKFLOWS)})-(.+)-([1-9][0-9]*)")


@dataclass(frozen=True, kw_only=True)
class RunFolder:
    """A run's folder in a Study, `run-<workflow>-<name>-<version>`, and what its name says."""

    folder_name: str
    workflow: str
    name: str
    version: int


def runs_of(study_folder: Path) -> list[RunFolder]:
    """Each run's folder in the Study, in order of Workflow, name and version."""
    runs = []
    for path in study_folder.iterdir():
        found = RUN_FOLDER_PATTERN.fullmatch(path.name)
        if path.is_dir() and found is not None:
            runs.append(RunFolder(folder_name=path.name, workflow=found.group(1),
                                  name=found.group(2), version=int(found.group(3))))
    return sorted(runs, key=lambda run: (run.workflow, run.name, run.version))


def starting_run_file(workflow: str) -> dict[str, object]:
    """A new run's Run file for `workflow`, every section in order at its default: nothing
    named yet, the Split `auto`, the graph search's time limit 10 minutes, weekly Periods,
    and each key a Run file gained later at its default (`LATER_KEYS`), such as the
    confidence level 0.95."""
    if workflow not in WORKFLOWS:
        refuse(f'"{workflow}" isn\'t a Workflow; use {_quoted_list(WORKFLOWS, "or")}.')
    return _in_fixed_order({
        "workflow": workflow,
        "objective": {"question": "", "targets": [], "hypotheses": [], "notes": ""},
        "inputs": {"clean_datasets": [], "raw_data_sources": [], "batch_folders": [],
                   "derived_sets": [], "causal_graphs": [], "notes": ""},
        "columns": {"grouping_columns": [], "period_columns": [], "kinds": [], "notes": ""},
        "split": {
            "method": "auto", "shares": [0.6, 0.2, 0.2], "date_column": None,
            "cycle": "year", "min_cycles_forward": 3, "block": "week", "buffer_days": None,
            "held_out_run": 1, "unit_key": None, "hold_out_units": False, "strata": None,
            "cluster_strata": None, "min_stratum_blocks": 5,
            "floors": {"rows": 100, "units": 5}, "seed": None,
            "rebalance": {"max_draws": 20, "floors_met": True, "max_abs_smd": 0.1,
                          "max_share_gap": 0.01},
            "partition_column": None, "partition_map": None, "notes": ""},
        "suite": {"add": [], "notes": ""},
        "combinations": [],
        "effects": {"outcome_time_column": None, "follow_up_days": None,
                    "keyless_lag_days": 0, "search_time_limit_minutes": 10, "notes": ""},
        "periods": {"grain": "week", "notes": ""},
        "cleaning_scripts": [],
        "proposals": [],
        "decisions": {},
    })


def _with_later_keys(run_file: dict[str, object]) -> dict[str, object]:
    """A copy of `run_file` holding each key a Run file gained later (`LATER_KEYS`), at its
    default where it has none, so a Run file written before them reads as one that names
    each at its default. The check handles sections and items of the wrong shape."""
    filled = copy.deepcopy(run_file)
    for section, default in LATER_KEYS["sections"].items():
        filled.setdefault(section, copy.deepcopy(default))
    for section, defaults in LATER_KEYS["section_keys"].items():
        if isinstance(filled.get(section), dict):
            for key, default in defaults.items():
                filled[section].setdefault(key, copy.deepcopy(default))
    for section, keys in (("suite", ("interactions", "interaction_models")),
                          ("report", ("preferred_page_mib", "warning_page_mib"))):
        settings = filled.get(section)
        if not isinstance(settings, dict):
            continue
        for key in keys:
            count = settings[key]
            if (isinstance(count, float) and count.is_integer()
                    and abs(count) <= LARGEST_WHOLE_NUMBER):
                settings[key] = int(count)
    objective = filled.get("objective")
    if isinstance(objective, dict):
        _fill_item_defaults(objective.get("hypotheses"), LATER_KEYS["hypothesis"])
    _fill_item_defaults(filled.get("graphs"), LATER_KEYS["graph_request"])
    _fill_item_defaults(filled.get("proposals"), LATER_KEYS["proposal"])
    return filled


def _fill_item_defaults(items: object, defaults: dict[str, object]) -> None:
    """Fill the later keys of each object in a list in place."""
    if isinstance(items, list):
        for item in items:
            if isinstance(item, dict):
                for key, default in defaults.items():
                    item.setdefault(key, default)


def _later_default(label: str) -> object:
    """The default of the later key `label` names, such as "graphs" or "columns.fills"."""
    section, _, key = label.partition(".")
    if key == "":
        return LATER_KEYS["sections"][section]
    return LATER_KEYS["section_keys"][section][key]


# --- The models' tiers and vetted settings ------------------------------------------------

# The table's tiers: run for every Target its type allows; proposed when a check
# finds the data calls for it, and fitted once a Decision accepts the Proposal; run only when
# the Run file's `suite` names it (`suite` only adds, never leaves one out); and out,
# never run, a row only so the Statistics guide says why.
ALWAYS_RUN = "always run"
PROPOSED = "proposed"
RUN_WHEN_NAMED = "run when named"
OUT = "out"
TIERS = (ALWAYS_RUN, PROPOSED, RUN_WHEN_NAMED, OUT)
# The Model library's rows as the shared rule data holds them (`rules.json`'s models section):
# each row's name, title, what it is for, Target types, tier, family, vetted settings, the
# reason an out row is out and its guide entry. `suite_models.MODELS` joins each to its code.
MODEL_DATA: list[dict[str, object]] = RULES["models"]["rows"]


@dataclass(frozen=True, kw_only=True)
class ModelSetting:
    """One vetted setting of a model: its `name`, as the Run file's `suite.settings` names it,
    its `default`, and the least (`low`) and most (`high`) it runs best at. A setting whose
    range the data sets, such as the linear SVR's epsilon, which runs up to the Target's
    standard deviation, has no `low` or `high`: `range_from_data` says its range in words.
    `shown` is how a sentence names a value of it, "{value}" standing for the value ("{value}
    iterations"), `shown_one` how it names a value of 1 where that differs, `trades` what a
    larger or smaller value trades, in a clause, and `outside_range` what the run does with a
    value outside the range."""

    name: str
    default: int | float | str
    low: int | float | None = None
    high: int | float | None = None
    range_from_data: str | None = None
    shown: str = "{value}"
    shown_one: str | None = None
    trades: str = ""
    outside_range: str = "The run uses it as written."

    @property
    def takes_whole_number(self) -> bool:
        """Whether it takes only a whole number: its default and its range are whole."""
        return all(isinstance(bound, int) and not isinstance(bound, bool)
                   for bound in (self.default, self.low, self.high))

    def shown_as(self, value: int | float | str) -> str:
        """`value` of this setting as a sentence names it: "300 iterations"."""
        shown = self.shown
        if value == 1 and self.shown_one is not None:
            shown = self.shown_one
        return shown.format(value=_value_text(value))

    @property
    def default_text(self) -> str:
        """The default as a page writes it: a number as `number_text` writes it, text in
        quotes, as the Run file names it."""
        return _value_text(self.default)

    @property
    def range_text(self) -> str:
        """The range as a page writes it: "0.01 to 100", or the words of a range the data
        sets."""
        if self.range_from_data is not None:
            return self.range_from_data
        return f"{number_text(self.low)} to {number_text(self.high)}"


def _value_text(value: int | float | str) -> str:
    """A setting's value as a page writes it: a number as `number_text` writes it, text in
    quotes, as the Run file names it."""
    if isinstance(value, str):
        return f'"{value}"'
    return number_text(value)


# The words of the C both linear SVM rows share: how a sentence names it, and what it trades.
SVM_C_WORDS = ("C {value}",
               "a larger C weighs each miss more against small coefficients and follows the "
               "Training rows more closely; a smaller one keeps the coefficients small and the "
               "fit steadier")
# How a sentence names each vetted setting's value, and what a larger or smaller value
# trades, by the row's name, then by the setting's: the words the Report's lines, the Run
# file's warnings and the Statistics guide's entries say.
SETTING_WORDS: dict[str, dict[str, tuple[str, str]]] = {
    "gradient_boosting": {
        "iterations": ("{value} iterations",
                       "more trees follow the Training rows more closely and take longer, in "
                       "step with their number; fewer can stop before the trees find the "
                       "data's shape"),
        "leaves": ("{value} leaves a tree",
                   "more leaves let each tree find finer interactions of Predictors, at more "
                   "memory and a closer fit to the Training rows; fewer make each tree "
                   "coarser"),
        "learning_rate": ("learning rate {value}",
                          "a larger rate lets each tree count for more, so fewer trees get as "
                          "far but the fit can overshoot the best one; a smaller one needs "
                          "more iterations to get as far"),
        "min_leaf_rows": ("at least {value} rows a leaf",
                          "fewer rows let a leaf follow a handful of rows, noise among them; "
                          "more keep each leaf steady but can miss a small group"),
    },
    "shallow_tree": {
        "depth": ("depth {value}",
                  "a deeper tree finds more rules, but they read less easily and follow the "
                  "Training rows more closely; a shallower one gives fewer, broader rules"),
    },
    "elastic_net": {
        "l1_ratio": ("l1_ratio {value}",
                     "nearer 1 it sets more coefficients to 0 and keeps only one of two "
                     "Predictors that repeat each other; nearer 0 it shrinks every "
                     "coefficient and keeps them all"),
        "rows": ("{value} rows",
                 "more rows give steadier coefficients, at memory that grows with them, since "
                 "each strength tried holds a prediction of every row; fewer leave the "
                 "coefficients less steady"),
    },
    "random_forest": {
        "trees": ("{value} trees",
                  "more trees give steadier predictions, at memory and time that grow with "
                  "them, since every tree is held whole; fewer leave the trees' mean noisier"),
        "leaves": ("{value} leaves a tree",
                   "more leaves let each tree follow finer detail, at more memory for every "
                   "tree; fewer make each tree coarser"),
        "rows_per_tree": ("{value} rows a tree",
                          "more rows give each tree more to learn from, at more time; fewer "
                          "make each tree rougher and the trees more unlike each other"),
    },
    "knn": {
        "neighbours": ("{value} neighbours",
                       "more neighbours smooth each prediction over a wider crowd and miss "
                       "local detail; fewer follow the nearest few rows, noise among them"),
        "rows": ("{value} rows kept",
                 "more rows kept give each row nearer neighbours, but every prediction "
                 "searches them all, at more memory and time; fewer save both"),
    },
    "linear_svm": {
        "C": SVM_C_WORDS,
    },
    "linear_svr": {
        "C": SVM_C_WORDS,
        "epsilon": ("epsilon {value}",
                    "a wider epsilon ignores more misses, so fewer rows shape the line; a "
                    "narrower one lets every small miss count"),
    },
    "approximate_kernel_svm": {
        "components": ("{value} kernel columns",
                       "more columns follow finer bends, at memory and time that grow with "
                       "them; fewer give a coarser kernel"),
        "rows": ("{value} rows",
                 "more rows give the kernel columns more to learn from, at memory that grows "
                 "with the rows times the columns; fewer save memory but leave the fit less "
                 "steady"),
        "gamma": ("gamma {value}",
                  "a larger gamma makes likeness fall faster with distance and follows the "
                  "Training rows more closely; a smaller one gives a smoother fit"),
    },
}


# The further words of the settings that need them, by the row's name, then by the setting's,
# as the ModelSetting fields they fill.
FURTHER_SETTING_WORDS: dict[str, dict[str, dict[str, str]]] = {
    "approximate_kernel_svm": {
        "components": {"shown_one": "{value} kernel column",
                       "outside_range": sentence_of("run_file", "kernel_column_warning")},
    },
}


def _settings_of(data: dict[str, object]) -> dict[str, ModelSetting]:
    """The vetted settings of one row of the shared rule data, by name: each setting's default
    and its range, fixed (`range`) or set by the data (`range_from_data`), with its words
    (SETTING_WORDS and FURTHER_SETTING_WORDS), read into a ModelSetting."""
    settings = {}
    further = FURTHER_SETTING_WORDS.get(data["name"], {})
    for name, held in data.get("settings", {}).items():
        low, high = held.get("range", (None, None))
        shown, trades = SETTING_WORDS[data["name"]][name]
        settings[name] = ModelSetting(name=name, default=held["default"], low=low, high=high,
                                      range_from_data=held.get("range_from_data"),
                                      shown=shown, trades=trades, **further.get(name, {}))
    return settings


# Each row's vetted settings, by the row's name, then by the setting's.
SETTINGS: dict[str, dict[str, ModelSetting]] = {
    data["name"]: _settings_of(data) for data in MODEL_DATA}
# The shared limit for sampled fits, beside the models in the Run file's `suite.settings`.
# A fit can use fewer rows. The default comes from the stated costs.
SAMPLE_ROWS_SETTING = ModelSetting(
    name="sample_rows", default=RULES["costs"]["sizes"]["sample_rows"]["default"],
    low=50_000, high=500_000,
    shown="{value} rows in the stated sample",
    trades="a larger sample can steady a fit and takes more memory and time. Quantile fits use "
           f'at most {number_text(RULES["costs"]["sizes"]["quantile_rows"]["default"])} '
           "Training rows")

# --- Reading, writing and the hash --------------------------------------------------------

def read_run_file(path: Path) -> dict[str, object]:
    """The Run file at `path`, by section name, in the fixed order; refused, with every
    reason, if it isn't valid."""
    run_file = _json_read(path)
    check_run_file(run_file, path.name)
    # Checked, so from here `run_file` is a dict[str, object] holding every section.
    return _in_fixed_order(run_file)


def write_run_file(run_file: dict[str, object], path: Path) -> None:
    """Write `run_file` to `path`, indented, its sections and their keys in the fixed order.

    An invalid Run file is refused, with every reason, before anything is written. A Run
    file already at `path` is never overwritten: unless the new text is the same, it is kept
    first in the run's `history/` folder, as `run-1.json`, then `run-2.json` and on.
    """
    check_run_file(run_file, "The Run file to write")
    text = _run_file_text(run_file)
    if path.exists():
        if path.read_bytes() == text.encode("utf-8"):
            return
        _keep_in_history(path)
    path.write_text(text, encoding="utf-8", newline="\n")


def hash_of(run_file: dict[str, object]) -> str:
    """The hash of a Run file's content, which an edit carries so it is refused if the
    Run file changed since the edit began: the SHA-256 of its text as `write_run_file`
    writes it, in hex. The Dashboard computes the same from the same content, whatever order
    its sections came in."""
    check_run_file(run_file, "The Run file to hash")
    return hashlib.sha256(_run_file_text(run_file).encode("utf-8")).hexdigest()


def hash_of_file(path: Path) -> str | None:
    """The SHA-256 hash of a file's bytes, read a block at a time, so a large .npz is never
    held whole, or None when it is gone."""
    if not path.exists():
        return None
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def target_units_of(objective: dict[str, object]) -> dict[str, str]:
    """The units the Objective names for each Target that names them, such as
    {"order_value": "dollars"}; a Target that names none is left out."""
    return {target_name(entry["target"]): str(entry["units"]) for entry in objective["targets"]
            if "units" in entry}


def is_time_to_event(target: object) -> bool:
    """Whether a Target's `target` is a time-to-event Target, an object of its columns, not
    one column's name."""
    return isinstance(target, dict)


def smallest_difference_of(objective: dict[str, object], target: str) -> float | None:
    """The smallest difference in `target` the Objective says matters, or None where it
    states none."""
    for entry in objective["targets"]:
        if target_name(entry["target"]) == target and "smallest_difference" in entry:
            return float(entry["smallest_difference"])
    return None


def better_of(objective: dict[str, object], target: str) -> str | None:
    """Which way is better for `target`, as the Objective says ("higher" or "lower"), or None
    where it names neither."""
    for entry in objective["targets"]:
        if target_name(entry["target"]) == target and entry.get("better") in ("higher",
                                                                              "lower"):
            return str(entry["better"])
    return None


def spread_by_of(objective: dict[str, object], target: str) -> str | None:
    """The column of periods that each level's spread of `target` is read across, as the
    Objective names it, or None where it names none."""
    for entry in objective["targets"]:
        if target_name(entry["target"]) == target:
            return entry.get("spread_by")
    return None


def target_name(target: str | dict[str, str]) -> str:
    """A valid Target's name, as the Run plan and the Report name it: its column, or a
    time-to-event Target's two columns, such as "signup_date to churn_date" or "days_open
    until churned"."""
    if not is_time_to_event(target):
        return target
    if "start" in target:
        return f"{target['start']} to {target['end']}"
    return f"{target['duration']} until {target['event']}"


def read_edit(edit_path: Path, run_path: Path) -> dict[str, object]:
    """The proposed Run file in the edit at `edit_path`, such as `run.edit.json`, for the
    Run file at `run_path`, in the fixed order.

    Refused if the Run file has changed since the Dashboard opened it (the edit's base hash
    no longer matches), so no change is lost, naming the run its folder holds; if the proposed
    Run file isn't valid, with every reason; or if it changes the run's Workflow or the
    Proposals, which the Toolbox writes.
    """
    edit = _edit_of(edit_path)
    current = read_run_file(run_path)
    if edit["base_hash"] != hash_of(current):
        run_name = run_path.parent.name
        refuse(f"{run_path.name} has changed since the Dashboard opened it, so applying "
               f"{edit_path.name} to {run_name} could undo that change. Make the edit "
               f"again from {run_name}'s {run_path.name} as it is now: open it in the "
               "Dashboard, or open the run's own Dashboard in its folder, which the run "
               "writes again each time the Toolbox changes its Run file.")
    check_run_file(edit["run_file"], f"The Run file in {edit_path.name}")
    # Each later key filled before the comparison, as an older page may leave them out.
    proposed = _in_fixed_order(edit["run_file"])
    if proposed["workflow"] != current["workflow"]:
        refuse(f'{edit_path.name} changes workflow from "{current["workflow"]}" to '
               f'"{proposed["workflow"]}", but a run keeps its Workflow. To run another '
               f"Workflow, start a new run with the Study's new_run.")
    if proposed["proposals"] != current["proposals"]:
        refuse(f"{edit_path.name} changes proposals, which only the Toolbox writes. Answer a "
               f"Proposal in decisions instead.")
    return proposed


def causal_graphs_of_edit(edit_path: Path) -> list[dict[str, object]]:
    """The Causal graphs the edit at `edit_path` holds, in the order drawn, each the values of
    its file with no version, which the Study gives it; none where the edit holds none. Their
    shape is graph.py's to check."""
    return _edit_of(edit_path).get("causal_graphs", [])


def _edit_of(edit_path: Path) -> dict[str, object]:
    """The edit at `edit_path`: refused unless it holds `base_hash` and `run_file`, and
    perhaps `causal_graphs`, a list of objects, and nothing else."""
    edit = _json_read(edit_path)
    if not (isinstance(edit, dict) and {"base_hash", "run_file"} <= set(edit)
            <= {"base_hash", "run_file", "causal_graphs"}):
        refuse(f"{edit_path.name} isn't an edit the Dashboard saved: an edit holds exactly "
               f'"base_hash" and "run_file", and may hold "causal_graphs". Save the edit '
               "from the Dashboard again.")
    graphs = edit.get("causal_graphs", [])
    if not (isinstance(graphs, list) and all(isinstance(each, dict) for each in graphs)):
        refuse(f'{edit_path.name} holds "causal_graphs" that isn\'t a list of Causal graphs. '
               "Save the edit from the Dashboard again.")
    return edit


def changes_between(old: dict[str, object], new: dict[str, object]) -> dict[str, list[str]]:
    """What changes from the Run file `old` to `new`, by section, in the fixed order: for a
    section that is an object, one line per key that changes, such as
    'seed: was null, now 7'; for a list, one line with the whole list before and after. A
    section that doesn't change isn't listed. A key either lacks, as one written before the
    key was, counts as at its default."""
    old = _with_later_keys(old)
    new = _with_later_keys(new)
    changes = {}
    for section in SECTIONS:
        before = old[section]
        after = new[section]
        if before == after:
            continue
        if isinstance(before, dict) and isinstance(after, dict):
            keys = [*before, *[key for key in after if key not in before]]
            changes[section] = [f"{key}: was {_json_or_nothing(before, key)}, now "
                                f"{_json_or_nothing(after, key)}"
                                for key in keys if before.get(key) != after.get(key)]
        else:
            changes[section] = [f"was {_json_of(before)}, now {_json_of(after)}"]
    return changes


def replace_step_proposals(run_file: dict[str, object], step: str,
                           made: list[Proposal]) -> list[Proposal]:
    """Put `made`, the Proposals the step `step` made in this pass, in `run_file` in place of
    those it made before, and return the step's Proposals as they now stand: those it made,
    then those it kept.

    A Decision whose Proposal, made again, now proposes a different change is marked stale,
    so it is asked again. New evidence that leaves the change as it was leaves the Decision
    as it was; a stale Decision stays stale until it is made again. A Proposal made before
    that this pass no longer makes is kept where its Decision stands (it has one, not
    stale): with its evidence from the pass that made it, marked `no_longer_made`, since
    what the Decision accepted, such as a model or a combination, goes on being used. Any
    other is dropped. `made` are the records the step returned; `run_file`'s `proposals` are
    the same, as JSON objects."""
    decisions = run_file["decisions"]
    before = {entry["id"]: entry for entry in run_file["proposals"]}
    for proposal in made:
        if proposal.id in decisions and proposal.id in before and (
                _json_round_trip(proposal.change)
                != _json_round_trip(before[proposal.id]["change"])):
            decisions[proposal.id]["stale"] = True
    kept = retained_proposals(run_file, step, made)
    others = [entry for entry in run_file["proposals"] if entry["step"] != step]
    standing = [*made, *kept]
    run_file["proposals"] = others + [dataclasses.asdict(proposal) for proposal in standing]
    return standing


def retained_proposals(run_file: dict[str, object], step: str,
                       made: list[Proposal]) -> list[Proposal]:
    """Decided Proposals that keep their original evidence when the step runs again."""
    made_ids = {proposal.id for proposal in made}
    return [Proposal(**{**entry, "no_longer_made": True})
            for entry in run_file["proposals"]
            if _kept_though_not_made(entry, step, made_ids, run_file["decisions"])]


def _kept_though_not_made(entry: dict[str, object], step: str, made_ids: set[str],
                          decisions: dict[str, dict[str, object]]) -> bool:
    """Whether the Run file's Proposal `entry` stays though the step `step`, run again, didn't
    make it: the step made it before, didn't make it again (`made_ids`), and its Decision
    stands: it has one, and it isn't stale. A stale Decision waits for an answer no step would
    ask again, so its Proposal goes."""
    proposal_id = entry["id"]
    return (entry["step"] == step and proposal_id not in made_ids
            and proposal_id in decisions and not decisions[proposal_id]["stale"])


def _json_round_trip(value: object) -> object:
    """`value` as it reads back from JSON, so a tuple compares equal to its list."""
    return json.loads(json.dumps(value))


def _json_or_nothing(entry: dict[str, object], key: str) -> str:
    """`entry`'s value under `key` as JSON writes it, or "nothing" where it has none."""
    if key not in entry:
        return "nothing"
    return _json_of(entry[key])


def _json_read(path: Path) -> object:
    """The JSON in the file at `path`; refused if there is no file there, or it isn't JSON."""
    if not path.is_file():
        refuse(f"There is no file at {path}.")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        refuse(f"{path.name} isn't JSON: {error.msg} at line {error.lineno}, column "
               f"{error.colno}. Fix it there, or open it in the Dashboard again.")


def _keep_in_history(path: Path) -> None:
    """Copy the Run file at `path` into the run's `history/` folder, under the next number
    there, such as `run-3.json`, so it is never overwritten."""
    history = path.parent / HISTORY_FOLDER
    history.mkdir(exist_ok=True)
    kept = re.compile(rf"{re.escape(path.stem)}-([0-9]+)\.json")
    last = 0
    for old in history.iterdir():
        matched = kept.fullmatch(old.name)
        if matched is not None:
            last = max(last, int(matched.group(1)))
    shutil.copyfile(path, history / f"{path.stem}-{last + 1}.json")


def _in_fixed_order(run_file: dict[str, object]) -> dict[str, object]:
    """A valid `run_file` with its sections, and the keys of every object in them, in the
    fixed order, each key it gained later at its default where it has none. A Proposal's
    `change`, a Decision's `new_value`, and the columns of `columns.fills` and the models of
    `suite.settings` are the Toolbox's or the person's own, kept in the order given."""
    run_file = _with_later_keys(run_file)
    ordered = {}
    for section in SECTIONS:
        value = run_file[section]
        if section in SECTION_KEYS:
            value = _keys_in_order(value, SECTION_KEYS[section])
        ordered[section] = value
    objective = ordered["objective"]
    objective["targets"] = [_ordered_target(target) for target in objective["targets"]]
    objective["hypotheses"] = [_keys_in_order(hypothesis, HYPOTHESIS_KEYS)
                               for hypothesis in objective["hypotheses"]]
    ordered["links"]["datasets"] = [_keys_in_order(link, LINK_KEYS)
                                    for link in ordered["links"]["datasets"]]
    ordered["columns"]["kinds"] = [_keys_in_order(kind, KIND_KEYS)
                                   for kind in ordered["columns"]["kinds"]]
    columns = ordered["columns"]
    columns["features"] = _keys_in_order(columns["features"], FEATURE_KEYS)
    columns["locations"] = [_keys_in_order(location, LOCATION_KEYS)
                            for location in columns["locations"]]
    columns["known_times"] = [_keys_in_order(known, KNOWN_TIME_KEYS)
                              for known in columns["known_times"]]
    forecast = ordered["forecast"]
    forecast["measures"] = [_keys_in_order(measure, FORECAST_MEASURE_KEYS)
                            for measure in forecast["measures"]]
    ordered["effects"]["what_if"] = [_keys_in_order(item, WHAT_IF_KEYS)
                                     for item in ordered["effects"]["what_if"]]
    stages = tuple(ALLOWED_VALUES["pin"])
    ordered["suite"]["pin"] = {model: _keys_in_order(choices, stages)
                               for model, choices in ordered["suite"]["pin"].items()}
    ordered["combinations"] = [_ordered_combination(combination)
                               for combination in ordered["combinations"]]
    ordered["quality_rules"] = [_keys_in_order(rule, QUALITY_RULE_KEYS)
                                for rule in ordered["quality_rules"]]
    ordered["graphs"] = [_keys_in_order(request, GRAPH_REQUEST_KEYS)
                         for request in ordered["graphs"]]
    split = ordered["split"]
    split_objects = {"cluster_strata": CLUSTER_STRATA_KEYS, "floors": FLOORS_KEYS,
                     "rebalance": REBALANCE_KEYS, "partition_map": PARTS}
    for key, keys in split_objects.items():
        if split[key] is not None:
            split[key] = _keys_in_order(split[key], keys)
    ordered["proposals"] = [_keys_in_order(proposal, PROPOSAL_KEYS)
                            for proposal in ordered["proposals"]]
    ordered["decisions"] = {proposal_id: _keys_in_order(decision, DECISION_KEYS)
                            for proposal_id, decision in ordered["decisions"].items()}
    return ordered


def _ordered_target(target: dict[str, object]) -> dict[str, object]:
    """A Target with its keys in order, and a time-to-event Target's columns in its shape's."""
    ordered = _keys_in_order(target, TARGET_KEYS)
    if is_time_to_event(ordered["target"]):
        ordered["target"] = _keys_in_order(ordered["target"],
                                           (*START_END_KEYS, *DURATION_EVENT_KEYS))
    return ordered


def _ordered_combination(combination: dict[str, object]) -> dict[str, object]:
    """Keep fitted parameters in the same order in each Run file and hash."""
    ordered = _keys_in_order(combination, COMBINATION_KEYS)
    if "parameters" in ordered:
        parameters = _keys_in_order(ordered["parameters"], INTERACTION_PARAMETER_KEYS)
        if "conditions" in parameters:
            parameters["conditions"] = [_keys_in_order(item, INTERACTION_CONDITION_KEYS)
                                       for item in parameters["conditions"]]
        if "straightened" in parameters:
            powers = _keys_in_order(parameters["straightened"], tuple(ordered["columns"]))
            parameters["straightened"] = {name: _keys_in_order(power, INTERACTION_POWER_KEYS)
                                          for name, power in powers.items()}
        ordered["parameters"] = parameters
    return ordered


def _run_file_text(run_file: dict[str, object]) -> str:
    """A valid `run_file`'s text, as `write_run_file` writes it and `hash_of` hashes it."""
    return _json_text(_in_fixed_order(run_file)) + "\n"


def _keys_in_order(entry: dict[str, object], keys: tuple[str, ...]) -> dict[str, object]:
    """A copy of `entry`, an object holding `keys` (an optional one may be left out), with its
    keys in that order."""
    return {key: entry[key] for key in keys if key in entry}


def _json_text(value: object, indent: str = "") -> str:
    """`value` as JSON, exactly as JavaScript's `JSON.stringify(value, null, 2)` writes it,
    with `indent` before each line but the first."""
    inner = indent + "  "
    if isinstance(value, dict) and value:
        items = [f"{inner}{json.dumps(key, ensure_ascii=False)}: {_json_text(item, inner)}"
                 for key, item in value.items()]
        joined = ",\n".join(items)
        return f"{{\n{joined}\n{indent}}}"
    if isinstance(value, list) and value:
        items = [f"{inner}{_json_text(item, inner)}" for item in value]
        joined = ",\n".join(items)
        return f"[\n{joined}\n{indent}]"
    if isinstance(value, float):
        return _number_text(value)
    return json.dumps(value, ensure_ascii=False)


def _number_text(number: float) -> str:
    """`number`, a finite float, as JavaScript writes it (ECMAScript's Number::toString):
    the fewest digits that read back as the same number, as Python's `repr` finds them, laid
    out as JavaScript lays them out, so `2.0` is "2" and `1e-05` is "0.00001"."""
    if number == 0:
        return "0"
    sign, digit_tuple, exponent = Decimal(repr(number)).as_tuple()
    digits = "".join(str(digit) for digit in digit_tuple).rstrip("0")
    exponent += len(digit_tuple) - len(digits)
    # The number is 0.<digits> times 10 to the power `point`.
    point = exponent + len(digits)
    if len(digits) <= point <= 21:
        text = f"{digits}{'0' * (point - len(digits))}"
    elif 0 < point <= 21:
        text = f"{digits[:point]}.{digits[point:]}"
    elif -6 < point <= 0:
        text = f"0.{'0' * -point}{digits}"
    else:
        mantissa = digits[0]
        if len(digits) > 1:
            mantissa = f"{digits[0]}.{digits[1:]}"
        text = f"{mantissa}e{point - 1:+d}"
    if sign:
        return f"-{text}"
    return text


# --- The check ----------------------------------------------------------------------------

def problems_in_run_file(run_file: object) -> list[str]:
    """Every reason `run_file` isn't a valid Run file, each a plain sentence that starts with
    the section it is about and says what to write instead; none when it is valid. Each
    sentence is the shared rule data's, which the Dashboard's check says too, but for those of
    the models' settings (`_settings_problems`), which are written here and which its check
    doesn't hold yet.

    It checks the shape and the values a Run file may hold, not whether a run is ready: a new
    run's Run file, with no Target named yet, is valid. A key a Run file gained later
    (`LATER_KEYS`) may be left out, and is read at its default.
    """
    if not isinstance(run_file, dict):
        return [_sentence("not_a_run_file", value=_json_of(run_file))]
    run_file = _with_later_keys(run_file)
    problems = [_sentence("section_missing", section=section) for section in SECTIONS
                if section not in run_file]
    sections = _quoted_list(SECTIONS, "and")
    problems += [_sentence("not_a_section", key=key, sections=sections)
                 for key in run_file if key not in SECTIONS]
    section_problems = {
        "workflow": _workflow_problems, "objective": _objective_problems,
        "inputs": _inputs_problems, "links": _links_problems, "columns": _columns_problems,
        "split": _split_problems, "suite": _suite_problems,
        "combinations": _combinations_problems, "effects": _effects_problems,
        "periods": _periods_problems,
        "experiment": _experiment_problems, "forecast": _forecast_problems,
        "cleaning_scripts": _cleaning_scripts_problems,
        "quality_rules": _quality_rules_problems, "graphs": _graphs_problems,
        "compare_with": _compare_with_problems, "analysis": _analysis_problems,
        "report": _report_problems, "proposals": _proposals_problems,
        "decisions": _decisions_problems,
    }
    for section, problems_of_section in section_problems.items():
        if section in run_file:
            problems += problems_of_section(run_file[section])
            problems += _read_in_problems(run_file, section)
    return problems


def combination_needs_training(item: dict[str, object]) -> bool:
    """Whether a named Run-file combination needs Explore's Training rows."""
    parameters = item.get("parameters", {})
    return (item["operation"] in TRAINING_OPERATIONS
            or parameters.get("positive_training") is True)


def warnings_in_run_file(run_file: object) -> list[str]:
    """Every warning about a valid Run file, each a plain sentence that starts with what it is
    about: a value outside the range the run works best in (the
    confidence level, the leaderboard's rows, a model's setting); a model both `suite.only` and
    `suite.add` name; a setting for a model the run doesn't fit; a graph asked for twice;
    more Graph requests than a Report draws. The Dashboard's check says the same. A Run file
    with problems has none: `problems_in_run_file` says what to fix first."""
    if problems_in_run_file(run_file):
        return []
    run_file = _with_later_keys(run_file)
    confidence = run_file["objective"]["confidence"]
    warnings = _outside_range_warnings("objective.confidence", confidence,
                                       "confidence_outside")
    suite = run_file["suite"]
    warnings += _outside_range_warnings("suite.leaderboard", suite["leaderboard"],
                                        "leaderboard_outside")
    for key in (*WINNER_SHARES, *WINNER_COUNTS):
        warnings += _outside_range_warnings(f"suite.{key}", suite[key],
                                            "winner_threshold_outside")
    if isinstance(suite["only"], list):
        fitted = models_fitted_by(suite["add"], suite["only"])
        warnings += [_sentence("only_and_add", name=name) for name in suite["only"]
                     if name in suite["add"] and name in fitted]
    warnings += _settings_warnings(suite)
    warnings += _search_warnings(suite)
    warnings += _costs_warnings(run_file["objective"]["costs"])
    warnings += [_sentence("capability_limits", name=_json_of(name))
                 for name in suite["add"] if _limits_crossed(name)]
    warnings += _targets_warnings(run_file["objective"]["targets"])
    warnings += _columns_warnings(run_file["columns"])
    warnings += _experiment_warnings(run_file["experiment"])
    warnings += _outside_range_warnings("forecast.horizon", run_file["forecast"]["horizon"],
                                        "setting_outside")
    if run_file["workflow"] == "prepare":
        warnings += [_sentence("training_combination", name=item["name"],
                               operation=item["operation"]) for item in run_file["combinations"]
                     if combination_needs_training(item)]
    return warnings + _graphs_warnings(run_file["graphs"])


def _limits_crossed(name: str) -> bool:
    """Whether `name` is a capability request with its lower limit above its upper."""
    if not name.startswith("capability:"):
        return False
    lower, upper, _ = capability_limits(name)
    return lower is not None and upper is not None and lower > upper


def _targets_warnings(targets: list[dict[str, object]]) -> list[str]:
    """Warn about a smallest difference that matters of 0 or less."""
    return [_sentence("smallest_difference_at_most_zero",
                      label=f"objective.targets item {number}",
                      value=_json_of(target["smallest_difference"]))
            for number, target in enumerate(targets, start=1)
            if "smallest_difference" in target and target["smallest_difference"] <= 0]


def _columns_warnings(columns: dict[str, object]) -> list[str]:
    """Warn about a location named twice, more levels kept than a comparison keeps, and text
    and location settings outside their ranges or naming no location."""
    names = [location["name"] for location in columns["locations"]]
    warnings = [_sentence("location_twice", name=name) for name in _repeated(names)]
    warnings += [_sentence("keep_levels_most", column=column, count=len(levels),
                           most=MOST_KEPT_LEVELS)
                 for column, levels in columns["keep_levels"].items()
                 if len(levels) > MOST_KEPT_LEVELS]
    features = columns["features"]
    if "terms" in features:
        warnings += _outside_range_warnings("columns.features.terms", features["terms"],
                                            "setting_outside")
    if "radius_km" in features and features["radius_km"] <= 0:
        warnings.append(_sentence("radius_at_most_zero", value=_json_of(features["radius_km"])))
    label = "columns.features.location_clusters"
    for name, count in features.get("location_clusters", {}).items():
        if name not in names:
            warnings.append(_sentence("clusters_location", name=name))
        low, high = RANGES[label]
        if not low <= count <= high:
            warnings.append(_sentence("setting_outside", label=f"{label}.{name}",
                                      value=_json_of(count), low=low, high=high))
    return warnings


def _experiment_warnings(experiment: dict[str, object]) -> list[str]:
    """Warn about planned shares that don't add to 1."""
    shares = experiment["planned_shares"]
    if shares is None:
        return []
    total = 0
    for share in shares.values():
        total += share  # added in order, as the Dashboard adds them
    if abs(total - 1) <= SHARES_TOLERANCE:
        return []
    return [_sentence("planned_shares_sum")]


def _search_warnings(suite: dict[str, object]) -> list[str]:
    """Warn about the search's ranges, its memory and named models that are out."""
    interactions = suite["interactions"]
    warnings = _outside_range_warnings("suite.interactions", interactions,
                                       "suite_interactions_outside")
    warnings += _outside_range_warnings("suite.interaction_models",
                                        suite["interaction_models"],
                                        "suite_interactions_outside")
    warnings += _outside_range_warnings("suite.coverage", suite["coverage"],
                                        "suite_coverage_outside")
    most = RUN_FILE_RULES["interaction_memory_threshold"]
    if interactions > most:
        warnings.append(_sentence("interactions_memory", value=interactions, most=most))
    return warnings + out_model_warnings(suite)


def out_model_warnings(suite: dict[str, object]) -> list[str]:
    """The Run file's warnings for models named and skipped because they are out."""
    warnings = []
    for key in ("only", "add"):
        named = suite.get(key)
        if isinstance(named, list):
            warnings += [_sentence("out_model", key=key, name=row["name"],
                                   reason=row["out_reason"]) for row in MODEL_DATA
                         if row["tier"] == OUT and row["name"] in named]
    return warnings


def _costs_warnings(costs: dict[str, object]) -> list[str]:
    """Warn about unstated costs, showing at most a few cells for each Target."""
    warnings = []
    for target, matrix in costs.items():
        if target == "units":
            continue
        classes = dict.fromkeys(matrix)
        for row in matrix.values():
            classes.update(dict.fromkeys(row))
        count = len(classes) ** 2 - sum(map(len, matrix.values()))
        if count == 0:
            continue
        label = f"objective.costs.{target}"
        most = RUN_FILE_RULES["most_cost_examples"]
        examples = _missing_cost_examples(matrix, classes, most)
        if count <= most:
            warnings.extend(_sentence("costs_missing", label=f"{label}.{cell}")
                            for cell in examples)
        else:
            warnings.append(_sentence("costs_missing_summary", label=label, count=count,
                                      examples=joined_as_list(examples, "and")))
    return warnings


def _missing_cost_examples(matrix: dict[str, dict[str, object]], classes: dict[str, None],
                           most: int) -> list[str]:
    """The first missing cells in order, skipping full rows and stopping at the limit."""
    examples = []
    for actual in classes:
        row = matrix.get(actual, {})
        if len(row) == len(classes):
            continue
        for decided in classes:
            if decided not in row:
                examples.append(f"{actual}.{decided}")
                if len(examples) == most:
                    return examples
    return examples


def _outside_range_warnings(label: str, value: float, name: str) -> list[str]:
    """The warning `name` when `value`, the option `label`, is outside its range (`RANGES`)."""
    low, high = RANGES[label]
    if low <= value <= high:
        return []
    return [_sentence(name, label=label, value=_json_of(value), low=_json_of(low),
                      high=_json_of(high))]


def _graphs_warnings(graphs: list[dict[str, object]]) -> list[str]:
    """A warning for each Graph request that asks for the same graph as an earlier one (its
    parts in any order), and one when there are more than a Report draws."""
    warnings = []
    first_asked = {}
    for number, request in enumerate(graphs, start=1):
        model = graph_model_parts(request["model"])
        parts = sorted(request["parts"])
        if model is not None and "validation" in parts:
            parts = ["validation"]
        asked = json.dumps([request["kind"], request["y"], request["x"], request["group"],
                            parts, request["table"], model])
        if asked in first_asked:
            warnings.append(_sentence("graph_twice", first=first_asked[asked], second=number))
        else:
            first_asked[asked] = number
    if len(graphs) > MOST_GRAPHS:
        warnings.append(_sentence("past_most_graphs", count=len(graphs), most=MOST_GRAPHS))
    return warnings


def _read_in_problems(run_file: dict[str, object], section: str) -> list[str]:
    """Why a key of `section` that only some Workflows read (`READ_IN`) isn't at its default
    in a Run file of another Workflow."""
    workflow = run_file["workflow"]
    if workflow not in WORKFLOWS:
        return []
    problems = []
    for label, workflows in READ_IN.items():
        held_in, _, key = label.partition(".")
        if held_in != section or workflow in workflows:
            continue
        default = _later_default(label)
        value = run_file[section]
        if key != "" and isinstance(value, dict):
            value = value[key]
        elif key != "":
            value = default  # the section isn't an object, and the check has said why
        if value != default:
            problems.append(_sentence("only_in", label=label, workflow=workflow,
                                      workflows=_quoted_list(workflows, "and"),
                                      empty=_json_of(default)))
    return problems


def check_run_file(run_file: object, source: str) -> None:
    """Refuse `run_file`, from `source` (such as "run.json"), with every reason it isn't a
    valid Run file."""
    problems = problems_in_run_file(run_file)
    if problems:
        reasons = "\n".join(f"- {problem}" for problem in problems)
        refuse(f"{source} isn't a valid Run file. Fix each of these in it, then do again "
               f"what you did:\n{reasons}")


def _sentence(name: str, /, **values: object) -> str:
    """The check's sentence `name`, from the shared rule data, filled from `values`."""
    return sentence_of("run_file", name, **values)


def _workflow_problems(workflow: object) -> list[str]:
    """Why `workflow` isn't one of the Workflows."""
    return _one_of_problems("workflow", workflow, WORKFLOWS)


def _objective_problems(objective: object) -> list[str]:
    """Why `objective` isn't an Objective: the question, the Targets each with the
    Predictors offered for it, and declared hypotheses about those Targets."""
    problems = _object_problems("objective", objective, OBJECTIVE_KEYS)
    if problems:
        return problems
    if not isinstance(objective["question"], str):
        problems.append(_sentence("question", value=_json_of(objective["question"])))
    confidence = objective["confidence"]
    if not (_is_json_number(confidence) and 0 < confidence < 1):
        problems.append(_sentence("confidence", value=_json_of(confidence)))
    problems += _items_problems("objective.targets", objective["targets"],
                                EXAMPLES["objective.targets"])
    problems += _items_problems("objective.hypotheses", objective["hypotheses"],
                                EXAMPLES["objective.hypotheses"])
    if problems:
        return problems
    offered = {}
    for number, target in enumerate(objective["targets"], start=1):
        problems += _target_problems(f"objective.targets item {number}", target)
        if isinstance(target, dict) and _is_text(target.get("target")):
            offered.setdefault(target["target"], target.get("predictors"))
    names = _values_under("target", objective["targets"])
    problems += [_sentence("target_listed_twice", name=name) for name in _repeated(names)]
    for number, hypothesis in enumerate(objective["hypotheses"], start=1):
        problems += _hypothesis_problems(f"objective.hypotheses item {number}", hypothesis,
                                         offered)
    return problems + _costs_problems(objective["costs"], list(offered))


def _target_problems(label: str, target: object) -> list[str]:
    """Why `target` isn't one Target with the Predictors offered for it."""
    problems = _object_problems(label, target, TARGET_KEYS, optional=OPTIONAL_TARGET_KEYS)
    if problems:
        return problems
    if is_time_to_event(target["target"]):
        problems = _time_to_event_problems(label, target["target"])
    elif not _is_text(target["target"]):
        return [_sentence("target_column", label=label, value=_json_of(target["target"]))]
    if "units" in target and not _is_text(target["units"]):
        return [_sentence("units", label=label, value=_json_of(target["units"]))]
    problems += _target_option_problems(label, target)
    if problems:
        return problems
    problems = _names_problems(f"{label}.predictors", target["predictors"],
                               EXAMPLES["objective.targets.predictors"])
    if not problems and not target["predictors"]:
        problems.append(_sentence("no_predictor", label=label, target=target["target"]))
    if not problems and target["target"] in target["predictors"]:
        problems.append(_sentence("predictor_of_itself", label=label, target=target["target"]))
    return problems


def _target_option_problems(label: str, target: dict[str, object]) -> list[str]:
    """Why a Target's optional `better`, `smallest_difference` or `spread_by` is of the
    wrong type."""
    problems = []
    if "better" in target:
        problems += _one_of_problems(f"{label}.better", target["better"], BETTER)
    if "smallest_difference" in target:
        problems += _number_problems(f"{label}.smallest_difference",
                                     target["smallest_difference"])
    if "spread_by" in target:
        problems += _column_name_problems(f"{label}.spread_by", target["spread_by"])
    return problems


def _time_to_event_problems(label: str, target: dict[str, object]) -> list[str]:
    """Why a Target's `target` object isn't a time-to-event Target of either shape: its start
    and end date columns, with an optional censor date, or its duration and event columns."""
    shape = DURATION_EVENT_KEYS
    if "start" in target:
        shape = START_END_KEYS
    columns = [key for key in shape if key != "censor_date"]
    if (set(target) - {"censor_date"} != set(columns)
            or set(target) - set(shape)
            or not all(_is_text(target[key]) for key in columns)):
        return [_sentence("time_to_event", label=label, value=_json_of(target))]
    if "censor_date" in target and not _is_date(target["censor_date"]):
        return [_sentence("censor_date", label=label, value=_json_of(target["censor_date"]))]
    return []


def _costs_problems(costs: object, targets: list[str]) -> list[str]:
    """Why the costs aren't class-by-class matrices of the named Targets."""
    if not isinstance(costs, dict):
        return [_sentence("costs_row", label="objective.costs", value=_json_of(costs))]
    problems = []
    for target, matrix in costs.items():
        label = f"objective.costs.{target}"
        if target == "units":
            if "units" in targets:
                problems.append(_sentence("costs_reserved"))
            if not _is_text(matrix):
                problems.append(_sentence("costs_units", label=label, value=_json_of(matrix)))
        elif target not in targets:
            names = _quoted_list(targets, "and") if targets else "none"
            problems.append(_sentence("costs_target", name=_json_of(target), targets=names))
        else:
            problems += _cost_matrix_problems(label, matrix)
    return problems


def _cost_matrix_problems(label: str, matrix: object) -> list[str]:
    """Why an entry isn't a matrix of numbers and column names."""
    if not isinstance(matrix, dict):
        return [_sentence("costs_row", label=label, value=_json_of(matrix))]
    problems = []
    for actual, row in matrix.items():
        row_label = f"{label}.{actual}"
        if not isinstance(row, dict):
            problems.append(_sentence("costs_row", label=row_label, value=_json_of(row)))
            continue
        for decided, value in row.items():
            if not (_is_round_trip_number(value) or _is_text(value)):
                problems.append(_sentence("costs_cell", label=f"{row_label}.{decided}",
                                          value=_json_of(value)))
    return problems


def _hypothesis_problems(label: str, hypothesis: object,
                         offered: dict[str, object]) -> list[str]:
    """Why `hypothesis` isn't a declared hypothesis about one of the Objective's Targets,
    naming only Predictors offered for that Target (`offered`, by Target)."""
    problems = _object_problems(label, hypothesis, HYPOTHESIS_KEYS)
    if problems:
        return problems
    if not _is_text(hypothesis["claim"]):
        problems.append(_sentence("claim", label=label))
    problems += _one_of_problems(f"{label}.direction", hypothesis["direction"], DIRECTIONS)
    problems += _names_problems(f"{label}.predictors", hypothesis["predictors"],
                                EXAMPLES["objective.hypotheses.predictors"])
    target = hypothesis["target"]
    if not isinstance(target, str) or target not in offered:
        return [*problems, _sentence("hypothesis_target", label=label, value=_json_of(target))]
    if problems or not isinstance(offered[target], list):
        return problems
    return [_sentence("predictor_not_offered", label=label, name=name, target=target)
            for name in hypothesis["predictors"] if name not in offered[target]]


def _inputs_problems(inputs: object) -> list[str]:
    """Why `inputs` doesn't name what the run reads, each Study item by its exact version."""
    problems = _object_problems("inputs", inputs, INPUTS_KEYS)
    if problems:
        return problems
    for key in INPUT_KEYS:
        problems += _names_problems(f"inputs.{key}", inputs[key], EXAMPLES["inputs"])
    if problems:
        return problems
    for key, (pattern, example) in VERSION_NAMES.items():
        problems += [_sentence("not_an_exact_version", key=key, name=name, example=example)
                     for name in inputs[key] if not pattern.fullmatch(name)]
    return problems


def _links_problems(links: object) -> list[str]:
    """Why `links` doesn't name a cutoff column or null, and how each dataset is linked, each
    dataset once and by its exact version."""
    problems = _object_problems("links", links, LINKS_KEYS)
    if problems:
        return problems
    problems += _name_or_null_problems("links.cutoff_column", links["cutoff_column"])
    label = "links.datasets"
    listed = _items_problems(label, links["datasets"], EXAMPLES[label])
    if listed:
        return problems + listed
    for number, link in enumerate(links["datasets"], start=1):
        problems += _link_problems(f"{label} item {number}", link)
    named = _values_under("dataset", links["datasets"])
    return problems + [_sentence("listed_twice", label=label, name=name)
                       for name in _repeated(named)]


def _link_problems(label: str, link: object) -> list[str]:
    """Why `link`, the item `label` of `links.datasets`, doesn't say how one Clean dataset is
    linked to the Target's."""
    problems = _object_problems(label, link, LINK_KEYS)
    if problems:
        return problems
    pattern, example = VERSION_NAMES["clean_datasets"]
    dataset = link["dataset"]
    if not (_is_text(dataset) and pattern.fullmatch(dataset)):
        problems.append(_sentence("link_dataset", label=f"{label}.dataset", example=example,
                                  value=_json_of(dataset)))
    if link["keys"] == []:
        problems.append(_sentence("link_no_keys", label=f"{label}.keys"))
    elif link["keys"] is not None:
        problems += _names_problems(f"{label}.keys", link["keys"],
                                    EXAMPLES["links.datasets.keys"])
    problems += _name_or_null_problems(f"{label}.known_at", link["known_at"])
    if not isinstance(link["fixed"], bool):
        problems.append(_sentence("true_or_false", label=f"{label}.fixed",
                                  value=_json_of(link["fixed"])))
    return problems


def _columns_problems(columns: object) -> list[str]:
    """Why `columns` doesn't name the Grouping columns, the Period columns and each column's
    kind, by column name alone."""
    problems = _object_problems("columns", columns, COLUMNS_KEYS)
    if problems:
        return problems
    problems += _names_problems("columns.grouping_columns", columns["grouping_columns"],
                                EXAMPLES["columns.grouping_columns"])
    problems += _names_problems("columns.period_columns", columns["period_columns"],
                                EXAMPLES["columns.period_columns"])
    problems += _items_problems("columns.kinds", columns["kinds"], EXAMPLES["columns.kinds"])
    if problems:
        return problems
    for number, kind in enumerate(columns["kinds"], start=1):
        label = f"columns.kinds item {number}"
        found = _object_problems(label, kind, KIND_KEYS)
        if not found and not _is_text(kind["column"]):
            found.append(_sentence("kind_column", label=label, value=_json_of(kind["column"])))
        if not found:
            found += _one_of_problems(f"{label}.kind", kind["kind"], KINDS)
        problems += found
    tagged = _values_under("column", columns["kinds"])
    problems += [_sentence("tagged_twice", name=name) for name in _repeated(tagged)]
    problems += _fills_problems(columns["fills"])
    problems += _features_problems(columns["features"])
    problems += _locations_problems(columns["locations"])
    problems += _keep_levels_problems(columns["keep_levels"])
    return problems + _known_times_problems(columns["known_times"])


def _known_times_problems(known_times: object) -> list[str]:
    """Why `known_times` doesn't say, once for each column it names, when its values were
    known: by a date column, or before the outcome."""
    label = "columns.known_times"
    problems = _items_problems(label, known_times, EXAMPLES[label])
    if problems:
        return problems
    for number, known in enumerate(known_times, start=1):
        problems += _known_time_problems(f"{label} item {number}", known)
    return problems + [_sentence("listed_twice", label=label, name=name)
                       for name in _repeated(_values_under("column", known_times))]


def _known_time_problems(label: str, known: object) -> list[str]:
    """Why `known`, the item `label` of `columns.known_times`, doesn't say in one way when one
    column's values were known."""
    problems = _object_problems(label, known, KNOWN_TIME_KEYS)
    if problems:
        return problems
    if not _is_text(known["column"]):
        problems.append(_sentence("kind_column", label=label, value=_json_of(known["column"])))
    problems += _name_or_null_problems(f"{label}.known_at", known["known_at"])
    if not isinstance(known["before_outcome"], bool):
        problems.append(_sentence("true_or_false", label=f"{label}.before_outcome",
                                  value=_json_of(known["before_outcome"])))
    if not problems and (known["known_at"] is not None) == known["before_outcome"]:
        problems.append(_sentence("known_time_once", label=label, column=known["column"]))
    return problems


def _locations_problems(locations: object) -> list[str]:
    """Why `locations` doesn't pair each location's latitude and longitude columns."""
    label = "columns.locations"
    problems = _items_problems(label, locations, EXAMPLES[label])
    if problems:
        return problems
    for number, location in enumerate(locations, start=1):
        item = f"{label} item {number}"
        found = _object_problems(item, location, LOCATION_KEYS)
        if not found:
            if not _is_text(location["name"]):
                found.append(_sentence("location_name", label=item,
                                       value=_json_of(location["name"])))
            for key in ("lat", "lon"):
                found += _column_name_problems(f"{item}.{key}", location[key])
        problems += found
    return problems


def _keep_levels_problems(keep_levels: object) -> list[str]:
    """Why `keep_levels` isn't an object of columns, each with the levels to keep."""
    label = "columns.keep_levels"
    if not isinstance(keep_levels, dict):
        return [_sentence("keep_levels", label=label, value=_json_of(keep_levels))]
    problems = []
    for column, levels in keep_levels.items():
        if not (isinstance(levels, list) and all(map(_is_text, levels))):
            problems.append(_sentence("keep_levels", label=f"{label}.{column}",
                                      value=_json_of(levels)))
    return problems


def _features_problems(features: object) -> list[str]:
    """Why the request doesn't name date pairs, a holiday file or lag columns."""
    label = "columns.features"
    problems = _object_problems(label, features, FEATURE_KEYS, optional=FEATURE_KEYS)
    if problems:
        return problems
    if "date_pairs" in features and not _is_date_pairs(features["date_pairs"]):
        problems.append(_sentence("feature_date_pairs", value=_json_of(features["date_pairs"])))
    if "holidays" in features:
        holidays = features["holidays"]
        if not (_is_text(holidays) and HOLIDAY_FILE_PATTERN.fullmatch(holidays)):
            problems.append(_sentence("holiday_file", value=_json_of(holidays)))
    for key in ("lags", "word_pairs", "tfidf"):
        if key in features:
            path = f"{label}.{key}"
            problems += _names_problems(path, features[key], EXAMPLES[path])
    if "terms" in features:
        path = f"{label}.terms"
        problems += _whole_number_problems(path, features["terms"], LEAST[path])
    if "radius_km" in features:
        problems += _number_problems(f"{label}.radius_km", features["radius_km"])
    if "location_clusters" in features:
        problems += _location_clusters_problems(features["location_clusters"])
    return problems


def _location_clusters_problems(clusters: object) -> list[str]:
    """Why `clusters` isn't an object of locations, each with its number of clusters."""
    label = "columns.features.location_clusters"
    if not isinstance(clusters, dict):
        return [_sentence("location_clusters", value=_json_of(clusters))]
    problems = []
    for name, count in clusters.items():
        problems += _whole_number_problems(f"{label}.{name}", count, LEAST[label])
    return problems


def _is_date_pairs(value: object) -> bool:
    """Whether the value lists pairs of date columns in order."""
    if not isinstance(value, list):
        return False
    return all(isinstance(pair, list) and len(pair) == 2 and all(map(_is_text, pair))
               for pair in value)


def _fills_problems(fills: object) -> list[str]:
    """Why `fills` isn't an object of columns, each with one of the fills."""
    if not isinstance(fills, dict):
        return [_sentence("fills", value=_json_of(fills))]
    problems = []
    for column, fill in fills.items():
        if _is_text(column):
            problems += _one_of_problems(f'columns.fills."{column}"', fill, FILLS)
        else:
            problems.append(_sentence("fill_column", value=_json_of(column)))
    return problems


def _split_problems(split: object) -> list[str]:
    """Why `split` isn't a set of the Split's options."""
    problems = _object_problems("split", split, SPLIT_KEYS)
    if problems:
        return problems
    problems += _one_of_problems("split.method", split["method"], SPLIT_METHODS)
    problems += _one_of_problems("split.cycle", split["cycle"], CYCLES)
    problems += _one_of_problems("split.block", split["block"], BLOCKS)
    problems += _whole_number_problems("split.min_cycles_forward",
                                       split["min_cycles_forward"],
                                       LEAST["split.min_cycles_forward"])
    problems += _whole_number_problems("split.buffer_days", split["buffer_days"],
                                       LEAST["split.buffer_days"], null_allowed=True)
    problems += _whole_number_problems("split.held_out_run", split["held_out_run"],
                                       LEAST["split.held_out_run"])
    problems += _whole_number_problems("split.min_stratum_blocks",
                                       split["min_stratum_blocks"],
                                       LEAST["split.min_stratum_blocks"])
    problems += _whole_number_problems("split.seed", split["seed"], LEAST["split.seed"],
                                       null_allowed=True)
    for key in ("date_column", "unit_key", "partition_column"):
        problems += _name_or_null_problems(f"split.{key}", split[key])
    if not isinstance(split["hold_out_units"], bool):
        problems.append(_sentence("true_or_false", label="split.hold_out_units",
                                  value=_json_of(split["hold_out_units"])))
    if split["strata"] is not None:
        problems += _names_problems("split.strata", split["strata"], EXAMPLES["split.strata"])
    problems += _shares_problems(split["shares"])
    problems += _split_object_problems(split)
    if problems:
        return problems
    return _split_method_problems(split)


def _shares_problems(shares: object) -> list[str]:
    """Why `shares` aren't three shares above 0 adding to 1."""
    is_three_numbers = (isinstance(shares, list) and len(shares) == len(PARTS)
                        and all(_is_json_number(share) and share > 0 for share in shares))
    if is_three_numbers and abs(sum(shares) - 1) <= SHARES_TOLERANCE:
        return []
    return [_sentence("shares", value=_json_of(shares))]


def _split_object_problems(split: dict[str, object]) -> list[str]:
    """Why the Split's `floors`, `rebalance`, `cluster_strata` or `partition_map`, each null
    or an object, isn't what it should be."""
    problems = []
    if split["floors"] is not None:
        problems += _object_problems("split.floors", split["floors"], FLOORS_KEYS)
        if not problems:
            for key in FLOORS_KEYS:
                problems += _whole_number_problems(f"split.floors.{key}", split["floors"][key],
                                                   LEAST["split.floors"])
    if split["rebalance"] is not None:
        problems += _rebalance_problems(split["rebalance"])
    if split["cluster_strata"] is not None:
        problems += _cluster_strata_problems(split["cluster_strata"])
    if split["partition_map"] is not None:
        problems += _partition_map_problems(split["partition_map"])
    return problems


def _rebalance_problems(rebalance: object) -> list[str]:
    """Why `rebalance` isn't the redraw rule written beforehand."""
    problems = _object_problems("split.rebalance", rebalance, REBALANCE_KEYS)
    if problems:
        return problems
    problems += _whole_number_problems("split.rebalance.max_draws", rebalance["max_draws"],
                                       LEAST["split.rebalance.max_draws"])
    if not isinstance(rebalance["floors_met"], bool):
        problems.append(_sentence("true_or_false", label="split.rebalance.floors_met",
                                  value=_json_of(rebalance["floors_met"])))
    for key in ("max_abs_smd", "max_share_gap"):
        if not (_is_json_number(rebalance[key]) and rebalance[key] > 0):
            problems.append(_sentence("number_above_zero", label=f"split.rebalance.{key}",
                                      value=_json_of(rebalance[key])))
    return problems


def _cluster_strata_problems(cluster_strata: object) -> list[str]:
    """Why `cluster_strata` isn't a number of clusters and the Predictors they are found
    from."""
    problems = _object_problems("split.cluster_strata", cluster_strata, CLUSTER_STRATA_KEYS)
    if problems:
        return problems
    problems += _whole_number_problems("split.cluster_strata.k", cluster_strata["k"],
                                       LEAST["split.cluster_strata.k"])
    problems += _names_problems("split.cluster_strata.predictors",
                                cluster_strata["predictors"],
                                EXAMPLES["split.cluster_strata.predictors"])
    if not problems and not cluster_strata["predictors"]:
        problems.append(_sentence("no_cluster_predictor"))
    return problems


def _partition_map_problems(partition_map: object) -> list[str]:
    """Why `partition_map` doesn't send the values of the partition column to the three
    parts, each value to one part."""
    problems = _object_problems("split.partition_map", partition_map, PARTS)
    if problems:
        return problems
    for part in PARTS:
        problems += _names_problems(f"split.partition_map.{part}", partition_map[part],
                                    EXAMPLES["split.partition_map"])
        if not problems and not partition_map[part]:
            problems.append(_sentence("part_without_values", part=part))
    if problems:
        return problems
    every_value = []
    for part in PARTS:
        every_value += partition_map[part]
    return [_sentence("value_in_two_parts", value=value) for value in _repeated(every_value)]


def _split_method_problems(split: dict[str, object]) -> list[str]:
    """Why the Split's method doesn't fit its other options."""
    method = split["method"]
    problems = []
    if method in TIME_SPLIT_METHODS and split["date_column"] is None:
        problems.append(_sentence("needs_date_column", method=method))
    has_unit_key_or_date = split["unit_key"] is not None or split["date_column"] is not None
    if method == "stratified_random" and has_unit_key_or_date:
        problems.append(_sentence("stratified_random"))
    has_partition = split["partition_column"] is not None and split["partition_map"] is not None
    if method == "column" and not has_partition:
        problems.append(_sentence("column_needs_partition"))
    has_any_partition = (split["partition_column"] is not None
                         or split["partition_map"] is not None)
    if method != "column" and has_any_partition:
        problems.append(_sentence("partition_only_for_column", method=method))
    if split["hold_out_units"] and split["unit_key"] is None:
        problems.append(_sentence("hold_out_needs_unit_key"))
    return problems


def _suite_problems(suite: object) -> list[str]:
    """Why `suite` doesn't name the methods it adds, the models it fits only, each model's
    settings and the leaderboard's rows."""
    problems = _object_problems("suite", suite, SUITE_KEYS)
    if problems:
        return problems
    problems = _names_problems("suite.add", suite["add"], EXAMPLES["suite.add"])
    problems += _only_problems(suite["only"])
    problems += _settings_problems(suite["settings"])
    for key in WINNER_SHARES:
        if not _is_json_number(suite[key]):
            problems.append(_sentence("winner_threshold_number", label=f"suite.{key}",
                                      value=_json_of(suite[key])))
    for key in ("leaderboard", *WINNER_COUNTS):
        problems += _whole_number_problems(f"suite.{key}", suite[key], LEAST[f"suite.{key}"])
    return problems + _search_problems(suite)


def _search_problems(suite: dict[str, object]) -> list[str]:
    """Why the settings for the search or the named techniques can't be read."""
    problems = _one_of_problems("suite.search", suite["search"], ALLOWED_VALUES["search"])
    problems += _one_of_problems("suite.rounds", suite["rounds"], ALLOWED_VALUES["rounds"])
    problems += _pin_problems(suite["pin"])
    budget = suite["budget"]
    if budget is not None and not _is_budget(budget):
        problems.append(_sentence("budget_minutes", value=_json_of(budget)))
    if suite["fit_weights"] is not None:
        problems += _one_of_problems("suite.fit_weights", suite["fit_weights"],
                                    ALLOWED_VALUES["fit_weights"])
    for key in ("interactions", "interaction_models"):
        if not _is_whole_number(suite[key]):
            problems.append(_sentence("whole_number_type", label=f"suite.{key}",
                                      value=_json_of(suite[key])))
    if not _is_round_trip_number(suite["coverage"]):
        problems.append(_sentence("number", label="suite.coverage",
                                  value=_json_of(suite["coverage"])))
    if not _is_text(suite["routing"]):
        problems.append(_sentence("routing", value=_json_of(suite["routing"])))
    if isinstance(suite["add"], list):
        for name in suite["add"]:
            if _is_text(name):
                problems += suite_add_name_problems(name)
    return problems


def _is_budget(value: object) -> bool:
    """Whether the budget states a positive finite number of minutes."""
    if not (isinstance(value, str) and BUDGET_PATTERN.fullmatch(value)):
        return False
    minutes = float(value.split()[0])
    return math.isfinite(minutes) and minutes > 0


def _pin_problems(pin: object) -> list[str]:
    """Why the pins don't name models with allowed choices for their stages."""
    choices = ALLOWED_VALUES["pin"]
    stages = tuple(choices)
    if not isinstance(pin, dict):
        return [_sentence("needs_object", label="suite.pin", keys="model names",
                          value=_json_of(pin))]
    problems = []
    for model, settings in pin.items():
        label = f"suite.pin.{model}"
        if model not in MODELS:
            problems.append(_sentence("not_a_model", label=label, name=model,
                                      models=_quoted_list(MODELS, "and")))
            continue
        found = _object_problems(label, settings, stages, optional=stages)
        if not found:
            found += _pin_choice_problems(label, model, settings)
        problems += found
    return problems


def _pin_choice_problems(label: str, model: str, settings: dict[str, object]) -> list[str]:
    """Why `model`'s choice for a named stage is invalid."""
    problems = []
    by_model = ALLOWED_VALUES["pin_by_model"]
    own_choices = by_model.get(model, {})
    for stage, value in settings.items():
        allowed = [*ALLOWED_VALUES["pin"][stage], *own_choices.get(stage, [])]
        if not isinstance(value, bool) and value in allowed:
            continue
        if stage == "preparation" and stage not in own_choices:
            able = [name for name, stages in by_model.items() if stage in stages]
            problems.append(_sentence("pin_preparation", label=f"{label}.{stage}", model=model,
                                      models=_quoted_list(able, "and"), value=_json_of(value)))
        else:
            options = joined_as_list([_json_of(choice) for choice in allowed], "or")
            problems.append(_sentence("pin_choice", label=f"{label}.{stage}", choices=options,
                                      value=_json_of(value)))
    return problems


def suite_add_name_problems(name: str) -> list[str]:
    """Why a name is not a model, run rule, technique or well-formed request."""
    technique, _, argument = name.partition(":")
    if name in (*MODELS, *RUN_RULE_NAMES, *NAMED_TECHNIQUES):
        return []
    if technique in NAMED_TECHNIQUES:
        return [_sentence("named_technique_no_argument", name=_json_of(name),
                          technique=_json_of(technique))]
    if technique == "without_years":
        return ([] if YEARS_PATTERN.fullmatch(argument)
                else [_sentence("named_years", name=_json_of(name))])
    if technique == "learning_curve":
        return ([] if argument in MODELS
                else [_sentence("learning_curve_model", name=_json_of(name),
                                models=_quoted_list(MODELS, "and"))])
    if (technique in SUITE_ADD_ARGUMENTS
            and _takes_suite_arguments(argument.split(":"), SUITE_ADD_ARGUMENTS[technique])):
        return []
    requests = ["without_years:<years>", "learning_curve:<model>"]
    for request, form in SUITE_ADD_ARGUMENTS.items():
        request += "".join(f":<{column}>" for column in form["columns"])
        if "number" in form:
            request += f':<{form["number"]}>'
        request += "".join(f":<{limit}>" for limit in form.get("limits", ()))
        if "optional_number" in form:
            request += f'[:<{form["optional_number"]}>]'
        if "option" in form:
            request += f'[:{form["option"]}]'
        requests.append(request)
    return [_sentence("suite_add_name", name=_json_of(name),
                      models=_quoted_list(MODELS, "or"),
                      run_rules=_quoted_list(RUN_RULE_NAMES, "or"),
                      techniques=_quoted_list(NAMED_TECHNIQUES, "or"),
                      requests=_quoted_list(requests, "or"))]


def _takes_suite_arguments(parts: list[str], form: dict[str, object]) -> bool:
    """Whether the request names its columns and any required number or optional choice."""
    count = len(form["columns"])
    columns, rest = parts[:count], parts[count:]
    if len(columns) != count or not all(_is_text(column) for column in columns):
        return False
    if "number" in form:
        return len(rest) == 1 and _is_number_text(rest[0])
    if "limits" in form:
        limits, rest = rest[:2], rest[2:]
        return (len(limits) == 2 and limits != ["", ""]
                and all(limit == "" or _is_number_text(limit) for limit in limits)
                and len(rest) <= 1 and all(map(_is_number_text, rest)))
    return not rest or ("option" in form and rest == [form["option"]])


def _is_number_text(text: str) -> bool:
    """Whether `text` spells a finite number, as `suite.add`'s requests write one."""
    try:
        return math.isfinite(float(text))
    except ValueError:
        return False


def capability_limits(name: str) -> tuple[float | None, float | None, float | None]:
    """A valid `capability:<column>:<LSL>:<USL>[:<target>]` request's lower and upper
    specification limits and its target, each None where it names none."""
    _, _, lower, upper, *rest = name.split(":")
    target = rest[0] if rest else ""
    return _number_or_none(lower), _number_or_none(upper), _number_or_none(target)


def _number_or_none(text: str) -> float | None:
    """The number `text` spells, or None where it is empty."""
    if not text:
        return None
    return float(text)


def _only_problems(only: object) -> list[str]:
    """Why `only` isn't null (every model the run fits by default), "best", or a list of
    models, each once."""
    if only is None or only == "best":
        return []
    if not isinstance(only, list):
        return [_sentence("only", value=_json_of(only))]
    problems = _names_problems("suite.only", only, EXAMPLES["suite.only"])
    if problems:
        return problems
    if not only:
        return [_sentence("only_names_none")]
    models = _quoted_list(MODELS, "and")
    return [_sentence("not_a_model", label="suite.only", name=name, models=models)
            for name in only if name not in MODELS]


def _settings_problems(settings: object) -> list[str]:
    """Why `settings` isn't an object of models, each an object of its vetted settings
    (SETTINGS), each of the kind its default is, beside `sample_rows`, a whole number of rows:
    a model or a setting there isn't, or a value of the wrong kind, can't run, so each names
    what is allowed. A value outside its range runs, with a warning
    (`_settings_warnings`)."""
    if not isinstance(settings, dict):
        return [_sentence("settings", value=_json_of(settings))]
    problems = []
    for model, values in settings.items():
        label = f"suite.settings.{model}"
        if model == SAMPLE_ROWS_SETTING.name:
            problems += _setting_kind_problems(label, SAMPLE_ROWS_SETTING, values)
            continue
        if not isinstance(values, dict):
            problems.append(_sentence("model_settings", label=label, value=_json_of(values)))
            continue
        if not SETTINGS.get(model):
            problems.append(_no_settings_problem(label, model))
            continue
        for setting, value in values.items():
            if not (isinstance(value, str | bool) or _is_json_number(value)):
                problems.append(_sentence("setting_value", label=f"{label}.{setting}",
                                          value=_json_of(value)))
            elif setting not in SETTINGS[model]:
                names = _quoted_list(list(SETTINGS[model]), "and")
                problems.append(f'{label}.{setting}: "{setting}" isn\'t a setting of '
                                f'"{model}"; its settings are {names}.')
            else:
                problems += _setting_kind_problems(f"{label}.{setting}",
                                                   SETTINGS[model][setting], value)
    return problems


def _no_settings_problem(label: str, model: str) -> str:
    """Why `model` can't be given settings: it isn't a model, or it has none."""
    with_settings = _quoted_list([name for name, held in SETTINGS.items() if held], "and")
    whose = f'"{model}" isn\'t a model'
    if model in SETTINGS:
        whose = f'"{model}" has no settings to change'
    return (f"{label}: {whose}. The models with settings are {with_settings}; "
            f'"{SAMPLE_ROWS_SETTING.name}", written beside them, sets an upper limit on '
            "Training rows for sampled fits.")


def _setting_kind_problems(label: str, setting: ModelSetting, value: object) -> list[str]:
    """Why `value` isn't of the kind `setting` takes: a whole number, a number, or its
    default's text or a number; never true or false."""
    is_number = _is_json_number(value)
    if setting.takes_whole_number:
        if _is_whole_number(value):
            return []
        kind = "a whole number"
    elif isinstance(setting.default, str):
        if value == setting.default or is_number:
            return []
        kind = f"{setting.default_text} or a number"
    else:
        if is_number:
            return []
        kind = "a number"
    return [f"{label}: needs {kind}, not {_json_of(value)}. Its default is "
            f"{setting.default_text}; its range is {setting.range_text}."]


def models_fitted_by(add: list[str], only: object) -> list[str]:
    """The models a run may fit, from its Run file's `suite.add` (`add`) and `suite.only`
    (`only`), in the models' order in the shared rule data: where `only` lists models, those
    and the models added; where it is null or "best", every always-run and proposed model (a
    proposed one is fitted once its Proposal is accepted) and the models added. Never an out
    model."""
    named = set(add)
    if isinstance(only, list):
        named |= set(only)
    else:
        named |= {str(data["name"]) for data in MODEL_DATA
                  if data["tier"] in (ALWAYS_RUN, PROPOSED)}
    return [str(data["name"]) for data in MODEL_DATA
            if data["name"] in named and data["tier"] != OUT]


def _settings_warnings(suite: dict[str, object]) -> list[str]:
    """A warning for each setting of the valid `suite` outside its range, naming the range
    and what it trades, and for each model it sets that this run doesn't fit."""
    settings = suite["settings"]
    warnings = []
    fitted = models_fitted_by(suite["add"], suite["only"])
    for model, values in settings.items():
        label = f"suite.settings.{model}"
        if model == SAMPLE_ROWS_SETTING.name:
            warnings += _setting_range_warnings(label, SAMPLE_ROWS_SETTING, values)
            continue
        if model not in fitted:
            leaves_out = f'"{model}" runs only where suite.add or suite.only names it'
            if isinstance(suite["only"], list):
                leaves_out = f'suite.only leaves "{model}" out of this run'
            warnings.append(f"{label}: {leaves_out}, so its settings change nothing; name it "
                            "there to fit it, or take its settings out.")
        for setting, value in values.items():
            warnings += _setting_range_warnings(f"{label}.{setting}", SETTINGS[model][setting],
                                                value)
    return warnings


def _setting_range_warnings(label: str, setting: ModelSetting, value: object) -> list[str]:
    """The warning for a value of `setting` outside its fixed range, naming the range and what
    a larger or smaller value trades and what the run does with it; none inside it, for text,
    or for a range the data sets."""
    if setting.low is None or isinstance(value, str) or setting.low <= value <= setting.high:
        return []
    return [f"{label}: {number_text(value)} is outside {setting.range_text}, the range it "
            f"runs best in: {setting.trades}. {setting.outside_range}"]


def _combinations_problems(combinations: object) -> list[str]:
    """Why `combinations` aren't Predictors each made from columns by one operation."""
    problems = _items_problems("combinations", combinations, EXAMPLES["combinations"])
    if problems:
        return problems
    for number, combination in enumerate(combinations, start=1):
        problems += _combination_problems(f"combinations item {number}", combination)
    names = _values_under("name", combinations)
    problems += [_sentence("combination_named_twice", name=name) for name in _repeated(names)]
    return problems


def _combination_problems(label: str, combination: object) -> list[str]:
    """Why `combination` isn't one Predictor made from columns by one operation."""
    problems = _object_problems(label, combination, COMBINATION_KEYS, optional=("parameters",))
    if problems:
        return problems
    if not _is_text(combination["name"]):
        problems.append(_sentence("combination_name", label=label))
    problems += _one_of_problems(f"{label}.operation", combination["operation"], OPERATIONS)
    problems += _names_problems(f"{label}.columns", combination["columns"],
                                EXAMPLES["combinations.columns"])
    if problems:
        return problems
    operation = combination["operation"]
    count = len(combination["columns"])
    if operation in TWO_COLUMN_OPERATIONS and count != 2:
        problems.append(_sentence("two_columns_exactly", label=label, operation=operation,
                                  count=count))
    if operation not in (*TWO_COLUMN_OPERATIONS, FITTED_TREE_RULE) and count < 2:
        problems.append(_sentence("two_columns_or_more", label=label, operation=operation,
                                  count=count))
    problems += _interaction_parameter_problems(label, combination)
    return problems


def _interaction_parameter_problems(label: str, combination: dict[str, object]) -> list[str]:
    """Check the saved fitting decisions for the named operation."""
    operation = combination["operation"]
    parameters = combination.get("parameters", {})
    numbers = _numbers_to_straighten(operation, combination["columns"])
    extra = {CENTERED_PRODUCT: ("centers",), FITTED_TREE_RULE: ("conditions",
             "use_prepared_inputs"), "ratio": ("positive_training",)}.get(operation, ())
    if numbers:
        extra = (*extra, "straightened")
    keys = ("target", "decision_id", *extra)
    problems = _object_problems(f"{label}.parameters", parameters, keys, optional=keys)
    if problems:
        return problems
    for key in ("target", "decision_id"):
        if key in parameters and not _is_text(parameters[key]):
            problems.append(_sentence("interaction_parameter_operation", label=label))
            break
    positive = parameters.get("positive_training", False)
    if not isinstance(positive, bool):
        problems.append(_sentence("interaction_parameter_operation", label=label))
    if operation == CENTERED_PRODUCT:
        centers = parameters.get("centers")
        if not (isinstance(centers, list) and len(centers) == 2
                and all(_is_json_number(center) for center in centers)):
            problems.append(_sentence("interaction_centers", label=label))
    if operation == FITTED_TREE_RULE:
        problems += _fitted_rule_problems(label, combination["columns"], parameters)
    if "straightened" in parameters and not _are_powers(parameters["straightened"], numbers):
        problems.append(_sentence("interaction_straightened", label=label))
    return problems


def _numbers_to_straighten(operation: str, columns: list[str]) -> list[str]:
    """Those of an operation's `columns` that can be straightened before it reads them."""
    if operation == CENTERED_PRODUCT:
        return columns
    if operation in ("slope by level", "deviation from group"):
        # The first column is the number, and the second the category.
        return columns[:1]
    return []


def _are_powers(powers: object, numbers: list[str]) -> bool:
    """Whether `powers` gives one or more of the columns `numbers` a power transform."""
    if not isinstance(powers, dict) or not powers or not set(powers) <= set(numbers):
        return False
    return all(isinstance(power, dict) and set(power) == set(INTERACTION_POWER_KEYS)
               and power["transform"] in POWER_TRANSFORMS and _is_json_number(power["lambda"])
               for power in powers.values())


def _fitted_rule_problems(label: str, names: list[str],
                          parameters: dict[str, object]) -> list[str]:
    """A saved tree rule has one or two valid branches on the named columns."""
    conditions = parameters.get("conditions")
    if not isinstance(conditions, list) or not 1 <= len(conditions) <= 2:
        return [_sentence("interaction_conditions", label=label)]
    if not all(isinstance(item, dict) for item in conditions):
        return [_sentence("interaction_conditions", label=label)]
    columns = [item.get("column") for item in conditions]
    if not all(_is_text(name) for name in columns) or set(names) != set(columns):
        return [_sentence("interaction_conditions", label=label)]
    if (not isinstance(parameters.get("use_prepared_inputs"), bool)
            or not all(_is_rule_branch(item) for item in conditions)):
        return [_sentence("interaction_branch", label=label)]
    return []


def _is_rule_branch(item: dict[str, object]) -> bool:
    """Check the numeric or categorical branch before an Analysis run uses it."""
    if set(item).difference({"category_levels"}) != set(INTERACTION_CONDITION_KEYS[:-1]):
        return False
    if not isinstance(item["left"], bool) or not isinstance(item["missing_left"], bool):
        return False
    threshold = item["threshold"]
    codes, known = item["left_codes"], item["known_codes"]
    if not all(isinstance(series, list) for series in (codes, known)):
        return False
    if not all(type(code) is int and 0 <= code <= LARGEST_WHOLE_NUMBER
               for code in (*codes, *known)):
        return False
    if threshold is not None:
        return _is_json_number(threshold) and not (codes or known or "category_levels" in item)
    valid = bool(known) and set(codes).issubset(known)
    if "category_levels" in item:
        levels = item["category_levels"]
        valid = (valid and isinstance(levels, list)
                 and all(isinstance(level, str) for level in levels)
                 and len(set(levels)) == len(levels) and max(known) < len(levels))
    return valid


def _effects_problems(effects: object) -> list[str]:
    """Why `effects` isn't the effects Workflow's options."""
    problems = _object_problems("effects", effects, EFFECTS_KEYS)
    if problems:
        return problems
    problems += _name_or_null_problems("effects.outcome_time_column",
                                       effects["outcome_time_column"])
    problems += _whole_number_problems("effects.follow_up_days", effects["follow_up_days"],
                                       LEAST["effects.follow_up_days"], null_allowed=True)
    problems += _whole_number_problems("effects.keyless_lag_days", effects["keyless_lag_days"],
                                       LEAST["effects.keyless_lag_days"])
    limit = effects["search_time_limit_minutes"]
    if not (_is_json_number(limit) and limit > 0):
        problems.append(_sentence("search_time_limit", value=_json_of(limit)))
    return problems + _what_if_problems(effects["what_if"])


def _what_if_problems(questions: object) -> list[str]:
    """Why the questions don't give a Node and the value to set it to."""
    label = "effects.what_if"
    problems = _items_problems(label, questions, EXAMPLES[label])
    if problems:
        return problems
    for number, question in enumerate(questions, start=1):
        item = f"{label} item {number}"
        found = _object_problems(item, question, WHAT_IF_KEYS)
        if not found:
            if not _is_text(question["node"]):
                found.append(_sentence("what_if_node", label=item,
                                       value=_json_of(question["node"])))
            if not (_is_round_trip_number(question["value"]) or _is_text(question["value"])):
                found.append(_sentence("what_if_value", label=item,
                                       value=_json_of(question["value"])))
        problems += found
    return problems


def _periods_problems(periods: object) -> list[str]:
    """Why `periods` isn't the periods Workflow's grain."""
    problems = _object_problems("periods", periods, PERIODS_KEYS)
    if problems:
        return problems
    return _one_of_problems("periods.grain", periods["grain"], GRAINS)


def _experiment_problems(experiment: object) -> list[str]:
    """Why `experiment` isn't the experiment Workflow's options: its factors, the planned
    share of each group, the columns to check balance on, the column the groups were drawn
    by, the column saying whether a Unit took its treatment, and the three-way interactions."""
    problems = _object_problems("experiment", experiment, EXPERIMENT_KEYS)
    if problems:
        return problems
    for key in ("factors", "balance_columns"):
        label = f"experiment.{key}"
        problems += _names_problems(label, experiment[key], EXAMPLES[label])
    shares = experiment["planned_shares"]
    if shares is not None and not (isinstance(shares, dict) and all(
            _is_round_trip_number(share) for share in shares.values())):
        problems.append(_sentence("planned_shares", value=_json_of(shares)))
    for key in ("randomized_by", "compliance"):
        problems += _name_or_null_problems(f"experiment.{key}", experiment[key])
    three_way = experiment["three_way"]
    if not (isinstance(three_way, list) and all(
            isinstance(item, list) and len(item) == 3 and all(map(_is_text, item))
            for item in three_way)):
        problems.append(_sentence("three_way", value=_json_of(three_way)))
    return problems


def _forecast_problems(forecast: object) -> list[str]:
    """Why `forecast` isn't the forecast Workflow's options: its date column, each measure
    with how a week totals it, the column to forecast each group of, and the weeks ahead."""
    problems = _object_problems("forecast", forecast, FORECAST_KEYS)
    if problems:
        return problems
    for key in ("date", "group"):
        problems += _name_or_null_problems(f"forecast.{key}", forecast[key])
    label = "forecast.measures"
    found = _items_problems(label, forecast["measures"], EXAMPLES[label])
    if not found:
        for number, measure in enumerate(forecast["measures"], start=1):
            item = f"{label} item {number}"
            checked = _object_problems(item, measure, FORECAST_MEASURE_KEYS)
            if not checked:
                checked += _column_name_problems(f"{item}.measure", measure["measure"])
                checked += _one_of_problems(f"{item}.how", measure["how"], FORECAST_HOW)
            found += checked
    problems += found
    label = "forecast.horizon"
    return problems + _whole_number_problems(label, forecast["horizon"], LEAST[label])


def _cleaning_scripts_problems(cleaning_scripts: object) -> list[str]:
    """Why `cleaning_scripts` aren't the Cleaning scripts' file names, one per Raw data
    source."""
    problems = _names_problems("cleaning_scripts", cleaning_scripts,
                               EXAMPLES["cleaning_scripts"])
    if problems:
        return problems
    sources = []
    for name in cleaning_scripts:
        matched = CLEANING_SCRIPT_NAME.fullmatch(name)
        if matched is None:
            problems.append(_sentence("not_a_cleaning_script", name=name))
        else:
            sources.append(matched.group(1))
    problems += [_sentence("two_scripts_for_source", source=source)
                 for source in _repeated(sources)]
    return problems


def _quality_rules_problems(quality_rules: object) -> list[str]:
    """Why `quality_rules` aren't a prepare run's data quality rules, each a rule in quotes
    and what to do with a row that fails it. The rule's own grammar is read when it runs."""
    problems = _items_problems("quality_rules", quality_rules, EXAMPLES["quality_rules"])
    if problems:
        return problems
    for number, rule in enumerate(quality_rules, start=1):
        label = f"quality_rules item {number}"
        found = _object_problems(label, rule, QUALITY_RULE_KEYS)
        if not found:
            if not _is_text(rule["rule"]):
                found.append(_sentence("quality_rule", label=label))
            found += _one_of_problems(f"{label}.if_failing", rule["if_failing"], IF_FAILING)
        problems += found
    return problems


def _graphs_problems(graphs: object) -> list[str]:
    """Why `graphs` aren't Graph requests. Which kinds there are, and which columns each
    takes, the Graph menu holds."""
    problems = _items_problems("graphs", graphs, EXAMPLES["graphs"])
    if problems:
        return problems
    for number, request in enumerate(graphs, start=1):
        problems += _graph_request_problems(f"graphs item {number}", request)
    return problems


def graph_model_parts(model: object) -> tuple[str, str] | None:
    """Read a fitted model's Leaderboard name, with a bare name selecting its full fit."""
    if not _is_text(model):
        return None
    row, separator, predictors = model.partition(" (")
    if row not in MODELS:
        return None
    if not separator:
        return row, MODEL_PREDICTOR_SETS[0]
    for name in MODEL_PREDICTOR_SETS:
        if predictors == f"{name})":
            return row, name
    return None


def _graph_request_problems(label: str, request: object) -> list[str]:
    """Why `request` isn't one Graph request: a kind, its columns or a run table, and the
    parts it draws."""
    problems = _object_problems(label, request, GRAPH_REQUEST_KEYS)
    if problems:
        return problems
    if not _is_text(request["kind"]):
        problems.append(_sentence("graph_kind", label=label, value=_json_of(request["kind"])))
    for key in ("y", "x", "group"):
        problems += _name_or_null_problems(f"{label}.{key}", request[key])
    table = request["table"]
    if not (table is None or (_is_text(table) and table.startswith(TABLE_PREFIX))):
        problems.append(_sentence("graph_table", label=label, value=_json_of(table)))
    model = request["model"]
    if request["kind"] == MODEL_GRAPH_KIND:
        has_columns = _is_text(request["y"]) and _is_text(request["x"])
        if (graph_model_parts(model) is None or not has_columns
                or request["group"] is not None or table is not None):
            problems.append(_sentence("graph_model_fields", label=label))
    elif model is not None:
        problems.append(_sentence("graph_model_only", label=label))
    return problems + _graph_parts_problems(label, request["parts"])


def _graph_parts_problems(label: str, parts: object) -> list[str]:
    """Why `parts`, of the Graph request `label` names, aren't the parts of the Split a graph
    draws: Training, Validation or both, never the Confirmation part."""
    problems = _names_problems(f"{label}.parts", parts, EXAMPLES["graphs.parts"])
    if problems:
        return problems
    if not parts:
        return [_sentence("no_part", label=label)]
    if any(part in PARTS_NO_GRAPH_DRAWS for part in parts):
        return [_sentence("confirmation_part", label=label)]
    problems = []
    for part in parts:
        problems += _one_of_problems(f"{label}.parts", part, GRAPH_PARTS)
    return problems


def _compare_with_problems(compare_with: object) -> list[str]:
    """Why `compare_with` isn't an earlier run's folder name, or null."""
    if compare_with is None or _is_text(compare_with):
        return []
    return [_sentence("compare_with", value=_json_of(compare_with))]


def _analysis_problems(analysis: object) -> list[str]:
    """Check how far Explore runs, which rows Describe uses and the comparison switch."""
    problems = _object_problems("analysis", analysis, SECTION_KEYS["analysis"])
    if problems:
        return problems
    for key in ("explore", "describe"):
        allowed = tuple(ALLOWED_VALUES[key])
        problems += _one_of_problems(f"analysis.{key}", analysis[key], allowed)
    compare = analysis["compare_preparation"]
    if not isinstance(compare, bool):
        problems.append(_sentence("true_or_false", label="analysis.compare_preparation",
                                  value=_json_of(compare)))
    return problems


def _report_problems(report: object) -> list[str]:
    """Check generation and export separately, then the page and working memory limits."""
    problems = _object_problems("report", report, SECTION_KEYS["report"])
    if problems:
        return problems
    for key in ("topics", "export_topics"):
        topics = report[key]
        if topics is None:
            continue
        label = f"report.{key}"
        topic_problems = _names_problems(label, topics, EXAMPLES["report.topics"])
        problems += topic_problems
        if not topic_problems:
            for topic in topics:
                problems += _one_of_problems(label, topic, tuple(TOPICS))
    preferred = report["preferred_page_mib"]
    warning = report["warning_page_mib"]
    least = REPORT_BOUNDS["least_page_mib"]
    page_problems = _whole_number_problems("report.preferred_page_mib", preferred, least)
    page_problems += _whole_number_problems("report.warning_page_mib", warning, least)
    problems += page_problems
    if not page_problems and warning < preferred:
        problems.append(_sentence("page_order"))
    share = report["memory_share"]
    above = REPORT_BOUNDS["memory_share_above"]
    most = REPORT_BOUNDS["most_memory_share"]
    if not _is_json_number(share) or not above < share <= most:
        problems.append(_sentence("memory_share", above=above, most=most))
    if not isinstance(report["reader_notes"], bool):
        problems.append(_sentence("true_or_false", label="report.reader_notes",
                                  value=_json_of(report["reader_notes"])))
    return problems


def _proposals_problems(proposals: object) -> list[str]:
    """Why `proposals` aren't the Proposals the Toolbox wrote."""
    problems = _items_problems("proposals", proposals, EXAMPLES["proposals"])
    if problems:
        return problems
    for number, proposal in enumerate(proposals, start=1):
        problems += _proposal_problems(f"proposals item {number}", proposal)
    ids = _values_under("id", proposals)
    problems += [_sentence("proposal_id_twice", proposal_id=proposal_id)
                 for proposal_id in _repeated(ids)]
    return problems


def _proposal_problems(label: str, proposal: object) -> list[str]:
    """Why `proposal` isn't one Proposal, as `records.Proposal` holds it."""
    problems = _object_problems(label, proposal, PROPOSAL_KEYS)
    if problems:
        return problems
    if not isinstance(proposal["no_longer_made"], bool):
        problems.append(_sentence("true_or_false", label=f"{label}.no_longer_made",
                                  value=_json_of(proposal["no_longer_made"])))
    if not _is_proposal_id(proposal["id"]):
        problems.append(_sentence("not_a_proposal_id", label=f"{label}.id",
                                  value=_json_of(proposal["id"])))
    if not _is_text(proposal["step"]):
        problems.append(_sentence("step", label=label))
    for key in ("columns", "artifact_ids", "refuse", "warn"):
        problems += _texts_problems(f"{label}.{key}", proposal[key])
    if not isinstance(proposal["evidence"], str):
        problems.append(_sentence("evidence", label=label))
    if not isinstance(proposal["change"], dict):
        problems.append(_sentence("change", label=label))
    else:
        problems += _json_value_problems(f"{label}.change", proposal["change"])
    return problems


def _decisions_problems(decisions: object) -> list[str]:
    """Why `decisions` aren't the person's Decisions, keyed by Proposal id."""
    if not isinstance(decisions, dict):
        return [_sentence("decisions_object", value=_json_of(decisions))]
    problems = []
    for proposal_id, decision in decisions.items():
        if not _is_proposal_id(proposal_id):
            problems.append(_sentence("not_a_proposal_id", label="decisions",
                                      value=_json_of(proposal_id)))
        problems += _decision_problems(f'decisions."{proposal_id}"', decision)
    return problems


def _decision_problems(label: str, decision: object) -> list[str]:
    """Why `decision` isn't one Decision, as `records.Decision` holds it."""
    problems = _object_problems(label, decision, DECISION_KEYS)
    if problems:
        return problems
    problems += _one_of_problems(f"{label}.answer", decision["answer"], ANSWERS)
    if not isinstance(decision["reason"], str):
        problems.append(_sentence("reason", label=label))
    if not _is_date(decision["date"]):
        problems.append(_sentence("date", label=label, value=_json_of(decision["date"])))
    for key in ("made_in_bulk", "stale"):
        if not isinstance(decision[key], bool):
            problems.append(_sentence("true_or_false", label=f"{label}.{key}",
                                      value=_json_of(decision[key])))
    is_change = decision["answer"] == "change"
    if is_change and decision["new_value"] is None:
        problems.append(_sentence("change_needs_value", label=label))
    if not is_change and decision["new_value"] is not None:
        problems.append(_sentence("value_only_for_change", label=label))
    problems += _json_value_problems(f"{label}.new_value", decision["new_value"])
    return problems


# --- The check's helpers ------------------------------------------------------------------

def _object_problems(label: str, value: object, keys: tuple[str, ...], *,
                     optional: tuple[str, ...] = ()) -> list[str]:
    """Why `value` isn't an object holding exactly `keys`, with text in its `notes`; a key in
    `optional` may be left out."""
    if not isinstance(value, dict):
        return [_sentence("needs_object", label=label, keys=_quoted_list(keys, "and"),
                          value=_json_of(value))]
    problems = []
    missing = [key for key in keys if key not in value and key not in optional]
    if missing:
        problems.append(_sentence("missing", label=label, keys=_quoted_list(missing, "and")))
    unknown = [key for key in value if key not in keys]
    if unknown:
        name = "not_part_of_it"
        if len(unknown) > 1:
            name = "not_parts_of_it"
        problems.append(_sentence(name, label=label, keys=_quoted_list(unknown, "and"),
                                  allowed=_quoted_list(keys, "and")))
    if "notes" in keys and "notes" in value and not isinstance(value["notes"], str):
        problems.append(_sentence("notes", label=label))
    return problems


def _items_problems(label: str, value: object, example: str) -> list[str]:
    """Why `value` isn't a list, even of one, such as `example`."""
    if isinstance(value, list):
        return []
    return [_sentence("needs_list", label=label, example=example, value=_json_of(value))]


def _names_problems(label: str, value: object, example: str) -> list[str]:
    """Why `value` isn't a list of names, each once, such as `example`."""
    problems = _items_problems(label, value, example)
    if problems:
        return problems
    problems = [_sentence("not_a_name", label=label, value=_json_of(item))
                for item in value if not _is_text(item)]
    problems += [_sentence("listed_twice", label=label, name=name) for name in _repeated(value)]
    return problems


def _texts_problems(label: str, value: object) -> list[str]:
    """Why `value` isn't a list of text, which may be empty."""
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return []
    return [_sentence("needs_texts", label=label, value=_json_of(value))]


def _one_of_problems(label: str, value: object, allowed: tuple[str, ...]) -> list[str]:
    """Why `value` isn't one of the `allowed` values."""
    if value in allowed and isinstance(value, str):
        return []
    return [_sentence("not_one_of", label=label, value=_json_of(value),
                      allowed=_quoted_list(allowed, "or"))]


def _whole_number_problems(label: str, value: object, least: int, *,
                           null_allowed: bool = False) -> list[str]:
    """Why `value` isn't a whole number of at least `least` (or null, where allowed)."""
    if value is None and null_allowed:
        return []
    if _is_whole_number(value) and value >= least:
        return []
    name = "whole_number"
    if null_allowed:
        name = "whole_number_or_null"
    return [_sentence(name, label=label, least=least, value=_json_of(value))]


def _name_or_null_problems(label: str, value: object) -> list[str]:
    """Why `value` isn't a column name or null."""
    if value is None or _is_text(value):
        return []
    return [_sentence("name_or_null", label=label, value=_json_of(value))]


def _column_name_problems(label: str, value: object) -> list[str]:
    """Why `value` isn't a column name."""
    if _is_text(value):
        return []
    return [_sentence("column_name", label=label, value=_json_of(value))]


def _number_problems(label: str, value: object) -> list[str]:
    """Why `value` isn't a number."""
    if _is_round_trip_number(value):
        return []
    return [_sentence("number", label=label, value=_json_of(value))]


def _json_value_problems(label: str, value: object) -> list[str]:
    """Why `value` isn't something JSON writes and JavaScript reads back unchanged: text, a
    finite number (a whole one no larger than JavaScript holds exactly), true or false, null,
    or lists and objects of them."""
    if isinstance(value, dict):
        problems = [_sentence("key_not_text", label=label, key=_json_of(key)) for key in value
                    if not isinstance(key, str)]
        for key, item in value.items():
            problems += _json_value_problems(f"{label}.{key}", item)
        return problems
    if isinstance(value, list):
        problems = []
        for item in value:
            problems += _json_value_problems(label, item)
        return problems
    if value is None or isinstance(value, str | bool) or _is_json_number(value):
        return []
    return [_sentence("json_value", label=label, value=_json_of(value))]


def _is_text(value: object) -> bool:
    """Whether `value` is text with something in it."""
    return isinstance(value, str) and value.strip() != ""


def _is_whole_number(value: object) -> bool:
    """Whether `value` is a whole number JavaScript holds exactly (true and false are not)."""
    return (isinstance(value, int) and not isinstance(value, bool)
            and abs(value) <= LARGEST_WHOLE_NUMBER)


def _is_json_number(value: object) -> bool:
    """Whether `value` is a finite float or safe integer (true and false are not)."""
    if isinstance(value, float):
        return math.isfinite(value)
    return _is_whole_number(value)


def _is_round_trip_number(value: object) -> bool:
    """Whether the Dashboard's JSON spelling satisfies the same check when read back."""
    if not _is_json_number(value):
        return False
    if not isinstance(value, float) or not value.is_integer():
        return True
    # An integral float in this gap is written as digits and parsed as an unsafe integer.
    size = abs(value)
    return size <= LARGEST_WHOLE_NUMBER or size >= EXPONENTIAL_INTEGER_FROM


def _is_proposal_id(value: object) -> bool:
    """Whether `value` is a Proposal id: text, never digits alone, which JavaScript would
    move to the front of the `decisions` object and so change the Run file's order."""
    return _is_text(value) and not value.isdigit()


def _is_date(value: object) -> bool:
    """Whether `value` is a day written as 2026-12-03."""
    if not (isinstance(value, str) and DATE_PATTERN.fullmatch(value)):
        return False
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _repeated(values: list[object]) -> list[str]:
    """Each text in `values` that appears more than once, once, in order."""
    seen = set()
    repeated = []
    for value in values:
        if not isinstance(value, str):
            continue
        if value in seen and value not in repeated:
            repeated.append(value)
        seen.add(value)
    return repeated


def _quoted_list(names: tuple[str, ...] | list[str], joining: str) -> str:
    """`names` in quotes, as a list in words (`wording.joined_as_list`) joined by `joining`,
    "and" or "or": "a", "b" and "c"."""
    return joined_as_list([f'"{name}"' for name in names], joining)


def _values_under(key: str, items: list[object]) -> list[object]:
    """The value under `key` of each item that is an object holding it, in order; an item
    that isn't is left out, since the check has already said why."""
    return [item[key] for item in items if isinstance(item, dict) and key in item]


def _json_of(value: object) -> str:
    """`value` as JSON writes it, for a message; a value JSON can't write, as Python shows
    it."""
    if isinstance(value, float) and math.isfinite(value):
        return _number_text(value)
    try:
        return json.dumps(value, ensure_ascii=False)
    except (TypeError, ValueError):
        return repr(value)
