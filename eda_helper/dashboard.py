"""The Dashboard: the one offline page, `dashboard.html`, that edits a run's Run file for
every Workflow and draws the Study's Causal graph. `dashboard_page` builds it from the page
module and its own CSS and script pieces; the page is committed, and `new_study` copies it
into each Study. Rebuild it with `.venv/Scripts/python -m eda_helper.dashboard`; a test holds
the committed page to what this builds.

What the page does, in plain JavaScript with nothing to install and nothing fetched:

- it opens `run.json` with a file picker and refuses one that isn't a valid Run file, since
  no edit of it could be applied;
- it shows a panel for each section the run's Workflow reads (from `workflows.py`) and edits
  everything in it but code: every section but `workflow` and `proposals`, which only the
  Toolbox writes. The Proposals panel answers each Proposal (accept, change or reject, with a
  reason), shown with its evidence and a link to each Artifact in the run's Data packet;
- it checks every edit with the rules of `run_file.problems_in_run_file`, ported sentence for
  sentence, and two rules of a Proposal's own checks: one that refuses can't be accepted, and
  one that warns needs a reason;
- it saves `run.edit.json`: the whole proposed Run file, its keys in the fixed order, and the
  hash of the Run file it opened, computed as `run_file.hash_of` computes it (the SHA-256 of
  `JSON.stringify(run_file, null, 2)` and a newline, byte for byte the text Python hashes);
- it reads a Clean dataset's `columns.json`, the list of its columns and their types the
  Toolbox writes, for the Causal graph's Nodes, the Run plan's types and the Model library's
  Targets;
- **the Model library**, in the suite panel: a switch of three (the defaults with any model
  ticked, only the ticked models, or the best of each family from the latest run), and each
  model's row, ticked to fit it, saying whether it fits each Target, with its settings, each
  with its default, range and what it trades. In the Dashboard a run writes into its folder
  (its take-away), it shows each model's work and memory at the run's sizes, worked out again
  as settings change by the same rule as `costs.py`. It never refuses: it warns of a model
  that fits no Target, a proposed model ticked, a fit past 600 MB or 1 GB, and what the check
  warns of. The models not offered are in a closed list, each with why and what to run
  instead;
- **Graphs you asked for**, in each Workflow whose Report draws Graph requests: a request
  picked from the columns of the Clean datasets read on the page, or, in a run's take-away,
  from a Data packet table a Graph menu kind draws from, by its title; only the kinds that fit
  what is picked are offered, each with a small fixed sketch; a group of many levels draws its
  top levels and the rest as "Other"; it draws Training and Validation, or one of them, never
  Confirmation. Add puts the request in `graphs` and lists it by its Artifact id, the same id
  the run gives it. It never refuses: a request asked for already is kept once, and one past
  the most a Report draws (`run_file.MOST_GRAPHS`) is added, each with a warning; removing
  one says its Analyst note stays in the run folder's `notes.md` but no longer shows;
- **the Run plan** (explore, effects and periods): it reads a CSV snippet, picked or pasted,
  its header and up to 20 rows shown as example values; it infers no types, showing the type
  prepare gave a column in a Clean dataset read above, and otherwise letting the person tag
  it category, number or date as a hint; it writes only column names and their roles into the
  Run file, never a row; it draws the plan's shape from the Run file alone, as
  `run_plan.run_plan_result` plans it with no Clean dataset named (its sections and the checks
  the Run file alone allows, ported sentence for sentence), and the Run plan the run made,
  with its checks and, from `table:run-plan` in the Data packet, its counts;
- **the Causal graph's panel**: Nodes placed left to right in time order, an edge drawn by
  dragging one Node to another, and a loop or any other edge `graph.check_causal_graph`
  refuses refused as it is drawn, in its words; a side panel attaches Clean datasets' columns
  to a Node and names each dataset's Unit key; a Node may be marked as one that can't be
  measured. It opens saved `causal-graph-<n>.json` files with a file picker, refusing what
  `graph.read_causal_graph` refuses, and saves the graph by download as the next version
  after the latest one opened, never over one, its text as `graph.causal_graph_text` writes
  it;
- **a run's take-away Dashboard**, `dashboard-<run>.html` in its folder, which `run.py` writes
  (`run.write_take_away`): this page with the run's inputs embedded as JSON, which it opens as
  if each was picked, for a computer whose browser runs scripts though the Study isn't there.
  It saves a graph into `run.edit.json` instead of by download, for `run.apply_edit` to write
  as the Study's next version. Its hash of the Run file keeps each key in its place: a
  whole-number key, which JavaScript's objects move first, is marked while it is read.

The rule data both sides read, `rules.json` (the Run file's key orders, the values each option
may take, its limits, examples and sentences; a Causal graph's keys and sentences; the Run
plan's sections and sentences), is embedded in the page whole, with the check's patterns,
which sections each Workflow reads and the Run plan's captions, read from the Toolbox's own
modules, so the page and the Python never hold two copies. The logic of each rule is written
twice, here and in Python, and the parity tests hold the two alike. The element builder,
`make` and `svgElement`, comes from the page module.
"""

from __future__ import annotations

import json
from pathlib import Path

from . import artifacts, cache, clean_dataset, column_types, costs, graph_menu, page
from . import report_explore_shared, rules, run_file, run_plan, steps_effects, suite_models
from . import workflows
from .branch import FEWEST_TRAINING_ROWS
from .forecasting import TOP_LEVELS
from .paths import DASHBOARD, PACKET_FOLDER, TOOLBOX_FOLDER
from .records import StepInputs
from .run import TAKE_AWAY_INPUTS_ID

TITLE = "The Dashboard"
PAGE_PATH = TOOLBOX_FOLDER / DASHBOARD
# The sections the Dashboard never edits: a run keeps its Workflow, and only the Toolbox
# writes Proposals (`run_file.read_edit` refuses an edit that changes either).
NOT_EDITED = ("workflow", "proposals")
# The file a Citation of an Artifact opens, by its id's prefix: a graph's SVG, a table's CSV, a
# test result's JSON. The page can't look inside the packet, so for any other prefix it links
# the packet's folder of that name.
ARTIFACT_SUFFIXES = {"graph": ".svg", "table": ".csv", "test": ".json"}
# A new run's Run file, whose split options a box newly ticked starts from.
STARTING_SPLIT = run_file.starting_run_file("prepare")["split"]
# The most rows of a CSV snippet the Run plan panel shows as example values, and the most of a
# file it reads to find them: the start of a large file, never the whole.
SNIPPET_ROWS = 20
SNIPPET_BYTES = 1_048_576
# A Run file with one Target and nothing else named: the Run plan the Toolbox makes of it
# shows the plan table's columns and its caption from the Run file alone.
SHAPE_RUN_FILE = run_file.starting_run_file("explore")
SHAPE_RUN_FILE["objective"]["targets"] = [{"target": "revenue", "predictors": ["staff"],
                                           "notes": ""}]
# A column name that marks an identifier, as `column_types.is_identifier` reads a name: its
# IDENTIFIER_NAME_PATTERNS, each as the script's pattern and its flags, "i" for any case.
IDENTIFIER_NAME_PATTERNS = [[pattern, "i" if in_any_case else ""]
                            for pattern, in_any_case in column_types.IDENTIFIER_NAME_PATTERNS]
# What the Model library panel says that no Run file check says, each filled with a model's
# title: a ticked model that fits none of the run's Targets; a ticked proposed model; and a
# model the Run file named in both suite.add and suite.only.
LIBRARY_SENTENCES = {
    "fits_no_target": "{title} fits none of this run's Targets, so the run will skip it, and "
                      "its Report says why. It stays ticked, and fits once a Target it fits "
                      "is named.",
    "proposed_ticked": "{title} is a proposed model: ticked, the run fits it without waiting "
                       "for a Decision to accept the Proposal that would offer it.",
    "listed_twice": "{title} is named in suite.add as well as ticked here, as the check warns: "
                    "the panel fixes it for you, writing it once, in suite.only, at your next "
                    "tick or switch, and the run fits it the same.",
}

# The "Graphs you asked for" panel: what a Graph request draws from, each with its words; the
# parts of the Split it may draw, each with its words, both by default and never the
# Confirmation part; and what the panel says that no Run file check says: a request asked for
# already, kept once; a request past the most a Report draws, added all the same; a removed
# request's Analyst note; and a group of many levels.
GRAPH_SOURCES = [["columns", "From columns"], ["table", "From a run table"]]
GRAPH_PART_CHOICES = [
    [list(run_file.GRAPH_PARTS),
     " and ".join(part.capitalize() for part in run_file.GRAPH_PARTS)],
    *[[[part], part.capitalize()] for part in run_file.GRAPH_PARTS]]
GRAPH_SENTENCES = {
    "kept_once": "{artifact_id} is asked for already, so the panel keeps it once and adds no "
                 "second copy.",
    "past_most": "Added as Graph request {count}, past the {most} a Report draws: the run "
                 "draws the first {most} and lists the rest by name.",
    "note_stays": "Removed {artifact_id}. Any Analyst note under that id stays in the run "
                  "folder's notes.md, but the Report no longer shows it.",
    "top_and_other": "A group of more than {most} levels draws the {top} levels with the most "
                     "rows, and the rest together as Other.",
}
# Each Graph menu kind's sketch: the outline of its graph, never drawn from data, as the
# path data of one SVG path in a box 40 wide and 28 high, a dot being a mark of no length.
GRAPH_SKETCHES = {
    "histogram": "M2 26H38 M4 26V18H10V26 M10 26V8H16V26 M16 26V4H22V26 M22 26V12H28V26 "
                 "M28 26V20H34V26",
    "box": "M7 9H15V19H7Z M11 3V9 M11 19V25 M7 14H15 M25 6H33V15H25Z M29 2V6 M29 15V21 "
           "M25 10H33",
    "bar": "M4 4H30V9H4Z M4 11.5H22V16.5H4Z M4 19H14V24H4Z",
    "weekly_line": "M3 20L10 14L17 17L24 9L31 12L37 6 M3 24L10 21L17 22L24 18L31 20L37 15",
    "binned_scatter": "M6 18V26 M14 14V22 M22 10V20 M30 6V16 M4 22H8 M12 18H16 M20 15H24 "
                      "M28 11H32",
    "hexbin": "M8 18L10 14.5H14L16 18L14 21.5H10Z M14 14.5L16 11H20L22 14.5L20 18H16Z "
              "M20 11L22 7.5H26L28 11L26 14.5H22Z M20 18L22 14.5H26L28 18L26 21.5H22Z",
    "model_curve": "M4 24Q17 24 25 13T37 6 M4 27Q16 25 24 17T37 11 M4 19Q17 20 25 9T37 3",
    "heatmap": "M6 4H33V25H6Z M6 11H33 M6 18H33 M15 4V25 M24 4V25",
    "qq": "M4 25L36 3 M7 24h0 M11 20h0 M15 17h0 M20 13h0 M25 10h0 M30 7h0 M34 3h0",
    "calibration": "M4 25L36 3 M4 25Q14 24 20 14T36 3",
    "effects": "M18 2V26 M8 6H24 M16 6h0 M12 14H30 M21 14h0 M5 22H17 M11 22h0",
    "pareto": "M4 26V8H11V26 M13 26V14H20V26 M22 26V19H29V26 M31 26V23H37V26 "
              "M7 8L16 4L25 3L34 2",
    "main_effects": "M20 3V26 M3 20L10 10L17 14 M23 8L30 18L37 12",
    "interaction": "M4 22L36 6 M4 8L36 20 M4 22h0 M36 6h0 M4 8h0 M36 20h0",
    "effects_pareto": "M4 4H34V9H4Z M4 11.5H24V16.5H4Z M4 19H12V24H4Z M28 2V26",
    "half_normal": "M4 25L28 12 M7 24h0 M11 22h0 M15 20h0 M19 18h0 M24 15h0 M30 7h0 M35 3h0",
}


def field(key: str, label: str, kind: str, help_text: str = "",
          **more: object) -> dict[str, object]:
    """One thing a panel edits: the Run file's `key`, shown as `label` with `help_text` under
    it, drawn as `kind` says (as the script's FIELD_ELEMENTS names each kind), and `more`,
    such as the fields inside it or a new row's keys."""
    return {"key": key, "label": label, "kind": kind, "help": help_text, **more}


def notes_field() -> dict[str, object]:
    """A section's or a row's `notes`, where a person writes what a comment would say."""
    return field("notes", "Notes", "notes", "Anything worth keeping with this, in your words.")


OBJECTIVE_FIELD = field("objective", "Objective", "object", fields=[
    field("question", "The question", "text", "What this run answers, in one sentence."),
    field("targets", "Targets", "rows",
          "Each Target, and the Predictors offered to explain it. A Target is offered as a "
          "Predictor of another only when you name it there.",
          add_label="Add a Target", remove_label="Remove this Target",
          new={"target": "", "predictors": [], "notes": ""},
          fields=[field("target", "Target", "target",
                        "The Target's column name. A time-to-event Target names two columns "
                        'instead, in braces: {"start": "signup_date", "end": "churn_date"} '
                        'for the dates it starts and ends, with "censor_date": "2026-06-30" '
                        'for the day follow-up stops, or {"duration": "days_open", "event": '
                        '"churned"} for how long until the event and whether it happened.'),
                  field("predictors", "Predictors offered", "names",
                        "One column name per line."),
                  field("units", "Measured in", "text_or_left_out",
                        "The Target's units, such as dollars or minutes, which explore's "
                        "and effects' Reports write beside its numbers. Leave it empty where "
                        "it has none, such as a yes or no."),
                  field("better", "Better is", "text_or_left_out",
                        'Type "higher" or "lower" where one way of the Target is better, '
                        "such as lower for delivery days. Leave it empty where neither is."),
                  field("smallest_difference", "Smallest difference that matters",
                        "number_or_left_out",
                        "The smallest change in the Target worth acting on, in its units, "
                        "such as 250 dollars. Leave it empty where you have none."),
                  field("spread_by", "Compare spread by", "text_or_left_out",
                        "A column that groups rows into periods, such as a week, a batch or a "
                        "shift. An effects or experiment run reads each level's spread across "
                        "them. Leave it empty for none."),
                  notes_field()]),
    field("hypotheses", "Declared hypotheses", "rows",
          "Claims about a Target, written before the run sees its results. Only these can "
          "be primary findings.",
          add_label="Add a hypothesis", remove_label="Remove this hypothesis",
          new={"target": "", "predictors": [], "claim": "", "direction": "two-sided",
               "notes": ""},
          fields=[field("target", "Target", "text", "One of the Targets above."),
                  field("predictors", "Predictors it names", "names",
                        "Each one offered for that Target, one per line."),
                  field("claim", "Claim", "text", "The hypothesis, in one sentence."),
                  field("direction", "Direction", "one_of",
                        '"two-sided", "greater" or "less": the way you expect it to go, '
                        "kept with the hypothesis. The experiment tests each hypothesis for a "
                        "difference either way, whatever its direction.",
                        allowed="directions"),
                  notes_field()]),
    field("confidence", "Confidence level", "number",
          "The level of every interval and test the run reports, such as 0.95, the usual "
          "one; 0.9 and 0.99 are the others in common use."),
    field("costs", "Costs of decisions", "json",
          'Write the business units and one matrix per Target. In {"units": "$", '
          '"late": {"yes": {"no": 400}, "no": {"yes": 50}}}, deciding no when an order '
          'is actually late costs $400. Enter gains as negative costs, such as -25 for a '
          '$25 gain. Use a column name for a cost that varies by row. A missing cell costs 0.',
          workflows=run_file.READ_IN["objective.costs"]),
    notes_field(),
])

INPUTS_FIELD = field("inputs", "Inputs", "object", fields=[
    field("clean_datasets", "Clean datasets", "names",
          "Each by its exact version, such as clean-orders-3. One per line."),
    field("raw_data_sources", "Raw data sources", "names",
          "File names in the Study's raw/ folder, such as orders.zip. One per line."),
    field("batch_folders", "Batch folders", "names",
          "Subfolders of the Study's raw/ folder, each read as one batch. One per line."),
    field("derived_sets", "Derived sets", "names",
          "Sets of columns an earlier run made, each by its exact version, such as "
          "periods-weekly-2. One per line."),
    field("causal_graphs", "Causal graphs", "names",
          "Each by its exact version, such as causal-graph-2. One per line."),
    notes_field(),
])

LINKS_FIELD = field("links", "Links between datasets", "object", fields=[
    field("cutoff_column", "Read only what was known before", "name_or_null",
          "A time column of the Target's dataset, earlier than the outcome, such as "
          "order_date: only rows known before it are read. Leave it empty for the outcome's "
          "own time. A Target row with no time here, or no outcome time, reads nothing. Where "
          "the time here is later than the outcome, the outcome's time is used instead."),
    field("datasets", "Linked datasets", "rows",
          "List a Clean dataset here if any of these is true: it isn't linked by the Unit key, "
          "a column of its own says when each row was known, or it has no times and its values "
          "never change.",
          add_label="Add a linked dataset", remove_label="Remove this linked dataset",
          new={"dataset": "", "keys": None, "known_at": None, "fixed": False, "notes": ""},
          fields=[field("dataset", "Clean dataset", "text",
                        "By its exact version, such as clean-staffing-2."),
                  field("keys", "Key columns", "names_or_null",
                        "The columns that say which of its rows belong to a Target row. They "
                        "have the same names in both datasets, and their values are matched "
                        "exactly as written.",
                        toggle_label="Link by the Unit key (untick to name other columns)",
                        names_label="Columns both datasets share",
                        names_help="One column name per line."),
                  field("known_at", "Known at", "name_or_null",
                        "The column that says when each row's values became known, such as "
                        "posted. Leave it empty to use the dataset's end time where a Causal "
                        "graph the run reads names one, else the date that prepare split the "
                        "dataset on, else its first date column. If the column holds "
                        "dates with no hour, nothing shows whether a row dated the day of the "
                        "outcome came before it: the run reads such a row, and warns you."),
                  field("fixed", "Its values never change", "flag",
                        "Tick this only for a dataset with no times whose values stay the "
                        "same, such as a product's weight. Unticked, the run goes on without "
                        "the columns of a dataset with no times, and warns you. For a dataset "
                        "that has times, this matters only where there is no outcome time to "
                        "read its rows before: ticked, they are read all the same. Otherwise "
                        "only rows known in time are read."),
                  notes_field()]),
    notes_field(),
])

COLUMNS_FIELD = field("columns", "Columns", "object", fields=[
    field("grouping_columns", "Grouping columns", "names",
          "Category columns, each of whose values makes one Segment, such as site. One per "
          "line."),
    field("period_columns", "Period columns", "names",
          "Columns the run groups by Period: a date, or a Period column a periods run made. "
          "One per line."),
    field("kinds", "Column kinds", "rows",
          "The kind you tag a column with. A hint only: prepare's Proposals make the final "
          "call.",
          add_label="Tag a column", remove_label="Remove this tag",
          new={"column": "", "kind": "category"},
          fields=[field("column", "Column", "text", "The column's name."),
                  field("kind", "Kind", "one_of", allowed="kinds")]),
    field("fills", "Fills for missing values", "pairs",
          'How a model fills a column\'s missing values: "mean", "median" or "mode" of a '
          'number, or "missing_level", missing as a level of its own in a category. A column '
          "named nowhere here is filled as the model fills it by default.",
          workflows=run_file.READ_IN["columns.fills"], allowed="fills",
          add_label="Fill a column", remove_label="Remove this fill", new_value="median",
          key_label="Column", value_label="Fill"),
    field("features", "Feature requests", "json",
          'Example: {"date_pairs": [["ordered", "shipped"]], "holidays": "holidays.csv", '
          '"lags": ["order_value"]}. This requests days from order to shipment, holiday '
          'flags from a CSV of holiday dates in the Study\'s holidays folder, and earlier '
          'order values and rolling summaries for each Unit. Lags need a Unit key and a date. '
          'For text: {"terms": 80, "word_pairs": ["comment"], "tfidf": ["comment"]} keeps '
          "80 terms of each text column and adds word pairs and TF-IDF weights for comment. "
          'For locations: {"radius_km": 5, "location_clusters": {"store": 8}} counts, for '
          "each row, the rows within 5 km of its location and groups the store locations "
          "into 8 clusters.",
          workflows=run_file.READ_IN["columns.features"]),
    field("locations", "Locations", "json",
          'Each location\'s latitude and longitude columns, such as [{"name": "store", '
          '"lat": "store_lat", "lon": "store_lon"}].'),
    field("keep_levels", "Levels to keep", "json",
          'The levels of a column the comparison with the best level keeps, such as '
          f'{{"site": ["north", "south"]}}. Up to {run_file.MOST_KEPT_LEVELS}; the rest fold '
          'into "Other".'),
    field("known_times", "When columns were known", "rows",
          "When a Predictor's values became known. The Run plan refuses a column named here "
          "whose date is later than the outcome's. One you don't name is listed as not known, "
          "but for two: a date later than the outcome's, which explore warns of and effects "
          "refuses, and a column read from another dataset, whose time comes from links.",
          workflows=run_file.READ_IN["columns.known_times"],
          add_label="Say when a column was known", remove_label="Remove this column",
          new={"column": "", "known_at": None, "before_outcome": True, "notes": ""},
          fields=[field("column", "Column", "text", "The Predictor's name."),
                  field("known_at", "Known at", "name_or_null",
                        "The date column of the same dataset that says when each row's value "
                        "was known, such as quoted_on. It is compared with the outcome's time, "
                        "which effects.outcome_time_column names. With none named there, "
                        "nothing is compared. Leave it empty if you tick the next box."),
                  field("before_outcome", "Known before the outcome", "flag",
                        "Tick this if you know that every value was recorded before the "
                        "outcome and no date column shows it. Nothing checks this: it rests "
                        "on your word. Untick it if you name a date above."),
                  notes_field()]),
    notes_field(),
])

SPLIT_FIELD = field("split", "The Split", "object", fields=[
    field("method", "Method", "one_of",
          '"auto" picks one of the next three from the data: "forward_cycles" (whole years in '
          'time order, with 3 years or more), "blocked_season" (whole weeks held out within '
          'each month) or "units_within_segments" (whole Units shuffled within each Segment, '
          'when there is no date). "stratified_random" draws single rows, only for data with '
          'no Unit key and no date. "column" uses a column of your own.',
          allowed="split_methods"),
    field("shares", "Shares", "shares",
          "Each part's share of the rows, adding up to 1, such as 0.6, 0.2 and 0.2."),
    field("date_column", "Date column", "name_or_null",
          "The date the time methods cut on. Leave it empty for none."),
    field("cycle", "Seasonal cycle", "one_of", "The cycle the data repeats over.",
          allowed="cycles"),
    field("min_cycles_forward", "Years before splitting forward", "whole",
          'How many years of data "auto" needs before it splits forward in time.'),
    field("block", "Block", "one_of", "The span of time never cut between parts.",
          allowed="blocks"),
    field("buffer_days", "Buffer days", "whole_or_null",
          "Days left out of the Training part beside each held-out block. Leave it empty for "
          "the usual 2 (7 before each cut forward in time)."),
    field("held_out_run", "Blocks held out together", "whole",
          "How many blocks in a row are held out together."),
    field("unit_key", "Unit key", "name_or_null",
          "The column that names each Unit, such as an order number. Leave it empty for "
          "none. Explore also links the Clean datasets it reads by this column. Where it is "
          "empty, explore links them by the Unit key prepare used."),
    field("hold_out_units", "Hold out whole Units", "flag",
          "Keep the Validation and Confirmation parts' Units out of the Training part too, so "
          "the scores are for Units the models never saw. Needs the Unit key."),
    field("strata", "Strata", "names_or_null",
          "The columns each part keeps the same mix of as the whole.",
          toggle_label="Keep the mix of the Grouping columns (untick to name other columns)",
          names_label="Columns each part keeps the mix of",
          names_help="One column name per line."),
    field("cluster_strata", "Groups found from Predictors", "object_or_null",
          "Also keep the mix of k groups of rows found from these Predictors.",
          toggle_label="Add groups found from Predictors",
          new={"k": 2, "predictors": []},
          fields=[field("k", "Number of groups, k", "whole", "2 or more."),
                  field("predictors", "Predictors", "names",
                        "The columns the groups are found from, one per line.")]),
    field("min_stratum_blocks", "Fewest blocks in a stratum", "whole",
          'Below this many blocks, a stratum is merged into "other".'),
    field("floors", "Floors", "object_or_null",
          "The fewest rows and Units each Segment keeps in the Validation and Confirmation "
          "parts, where it has them.",
          toggle_label="Keep floors", new=STARTING_SPLIT["floors"],
          fields=[field("rows", "Rows", "whole"), field("units", "Units", "whole")]),
    field("seed", "Seed", "whole_or_null",
          "The random seed. Leave it empty for one the Toolbox picks and records."),
    field("rebalance", "Drawing again", "object_or_null",
          "The rule, written beforehand, for drawing the Split again until its parts are "
          "alike.",
          toggle_label="Draw again under this rule", new=STARTING_SPLIT["rebalance"],
          fields=[field("max_draws", "Most draws", "whole"),
                  field("floors_met", "Every floor met", "flag"),
                  field("max_abs_smd", "Largest standardized mean difference", "number",
                        "How far apart two parts' means may be, in standard deviations, "
                        "such as 0.1."),
                  field("max_share_gap", "Largest gap in a stratum's share", "number",
                        "How far a stratum's share of a part may be from its share of the "
                        "whole, such as 0.01.")]),
    field("partition_column", "Partition column", "name_or_null",
          'For the method "column" only: the column whose values decide the parts. Leave it '
          "empty otherwise."),
    field("partition_map", "Which values go to which part", "object_or_null",
          'For the method "column" only.',
          toggle_label="Send the partition column's values to the parts",
          new={"training": [], "validation": [], "confirmation": []},
          fields=[field("training", "Training part", "names", "One value per line."),
                  field("validation", "Validation part", "names", "One value per line."),
                  field("confirmation", "Confirmation part", "names",
                        "One value per line.")]),
    notes_field(),
])
# Only prepare makes the Split. explore reads its Unit key alone, to link datasets.
for _split_field in SPLIT_FIELD["fields"]:
    if _split_field["key"] not in ("unit_key", "notes"):
        _split_field["workflows"] = ["prepare"]

INTERACTIONS_MIN, INTERACTIONS_MAX = run_file.RANGES["suite.interactions"]
INTERACTION_MODELS_MIN, INTERACTION_MODELS_MAX = run_file.RANGES["suite.interaction_models"]
COVERAGE_MIN, COVERAGE_MAX = run_file.RANGES["suite.coverage"]
SUITE_DEFAULTS = run_file.LATER_KEYS["section_keys"]["suite"]
INTERACTION_MEMORY_THRESHOLD = run_file.RUN_FILE_RULES["interaction_memory_threshold"]


def _own_pin_choices_text() -> str:
    """The choices a pin takes for one model alone, as the pin's help lists them."""
    texts = []
    for model, stages in run_file.ALLOWED_VALUES["pin_by_model"].items():
        for stage, choices in stages.items():
            texts.append(f"{stage} ({', '.join(map(json.dumps, choices))}) for {model}")
    return "; ".join(texts)


SUITE_MODEL_FIELDS = [
    field("only", "The Model library", "model_library",
          "Which models the models step fits. Tick a model to fit it, and open its settings "
          "from its row. Fitting fewer makes a rerun quicker.",
          choices=[["null", "The defaults: the models the run always fits, each proposed model "
                            "its Decision accepts, and any you tick (written in suite.add)"],
                   ["names", "Only the ticked models (written in suite.only)"],
                   ["best", "The best of each family from the latest run: the best model of "
                            "each family (a kind of model, such as linear models, forests or "
                            "boosted trees) in the latest finished run of this Workflow, with "
                            "the baseline"]]),
    field("settings", "Model settings", "library_settings",
          "A model that doesn't read every Training row fits on a seeded sample of them, "
          "stated with its fit: this sets the most rows that sample holds. Each model's own "
          "settings open from its row in the Model library above."),
    field("leaderboard", "Rows of the leaderboard", "whole",
          "How many models the leaderboard lists, best first: 10 unless you change it, and "
          "5 to 50 read well."),
    field("winner_min_first_share", "Smallest first-place share before a warning", "number",
          run_file.RUN_FILE_RULES["winner_check_help"]["winner_min_first_share"]),
    field("winner_max_lead_share", "Largest share of the lead in a small bin", "number",
          run_file.RUN_FILE_RULES["winner_check_help"]["winner_max_lead_share"]),
    field("winner_small_bin_share", "Share of rows that makes a bin small", "number",
          run_file.RUN_FILE_RULES["winner_check_help"]["winner_small_bin_share"]),
    field("winner_min_distinct", "Fewest different predictions before a warning", "whole",
          run_file.RUN_FILE_RULES["winner_check_help"]["winner_min_distinct"]),
    field("search", "Guided search", "one_of",
          '"default" asks for a search that tries and scores model choices on the Validation '
          'part. "off" asks for only the plain fit, using the Run file and accepted Proposals.',
          allowed="search"),
    field("rounds", "Rounds of the search", "one_of",
          'How much the guided search checks and rules out. "gate" only checks. It compares '
          'two simple models with a baseline before each Target\'s search. Where neither shows '
          'clear evidence, the Report warns that it was weak, and the search runs anyway. '
          '"one" also drops each model not shown to beat the baseline. "shrink" also takes the '
          'Predictors no kept model was shown to need out of the lists and searches again, up '
          'to '
          f'{run_file.SHRINK_CYCLES} cycles, for a shorter list. "off" does none of these. '
          'These aren\'t the halving rounds, in which successive halving fits models again on '
          'larger samples.',
          allowed="rounds"),
    field("pin", "Fixed choices by model", "json",
          'A pinned model skips the search and uses the plain fit\'s choices for anything '
          'omitted. Copy a model name from the Model library. Example: '
          '{"logit": {"weights": "random_oversampling", "predictors": "pruned", '
          '"reduction": "none"}}. '
          'Allowed choices by stage: '
          + '; '.join(f"{stage} ({', '.join(map(json.dumps, choices))})"
                      for stage, choices in run_file.ALLOWED_VALUES["pin"].items())
          + f'. One model alone may also take: {_own_pin_choices_text()}. '
          'The preparation "as_is" reads each number column as it is, which a model that '
          'scales then scales by its mean and spread. "straightened" puts each skewed one '
          'through a power first, such as a log. '
          'zero_flags "on" adds a flag beside each number column with at least 20 zeros and 20 '
          'other values in the Training part, 1 where it is zero. '
          'median_flags "on" adds one beside each number column with at least 20 Training rows '
          'above its median and 20 others, 1 where it is above that median. '
          'flags_together "on" adds one category of two or three flags that count only '
          'together, where the search finds any. '
          'The Predictors "blanket" are the Markov blanket the Run plan found for the Target.'),
    field("budget", "Search budget", "budget",
          'Type 90 minutes and clear the field for the default. The search spends this '
          'allowance on work to try. The amount sets no clock deadline.'),
    field("fit_weights", "Weights used to fit", "one_of",
          'Leave this at None. "stratum" is meant to give the rows in each group defined by '
          'the Split their original share of influence, but no fit reads it yet, and the Run '
          'plan warns where it is set.',
          allowed="fit_weights", nullable=True),
    field("interactions", "Interactions to keep", "whole",
          f'Keep {SUITE_DEFAULTS["interactions"]} by default. Use {INTERACTIONS_MIN} to turn '
          f"them off. The range is {INTERACTIONS_MIN} to {INTERACTIONS_MAX}. A value "
          f"outside that range gives a warning. More than "
          f"{INTERACTION_MEMORY_THRESHOLD} can use more memory."),
    field("interaction_models", "Models fitted with the interactions", "whole",
          f'Fit the interactions for the {SUITE_DEFAULTS["interaction_models"]} compared '
          f"models that score best on Validation without them, by default. The range is "
          f"{INTERACTION_MODELS_MIN} to {INTERACTION_MODELS_MAX}. A value outside that range "
          f"gives a warning. A number at or past the count of compared models fits every "
          f"one."),
    field("coverage", "Prediction interval coverage", "number",
          f'The default, {SUITE_DEFAULTS["coverage"]}, asks the interval to cover '
          f'{SUITE_DEFAULTS["coverage"]:.0%} of future outcomes. Use a number from '
          f"{COVERAGE_MIN} to {COVERAGE_MAX}."),
    field("routing", "A search for each category", "text",
          'Type the name of a category column, such as site, for a search on the rows of each '
          'of its categories, beside the one on every row. A category needs at least '
          f'{FEWEST_TRAINING_ROWS} Training rows that hold the Target. The Run plan says what '
          'the searches cost, for Grouping columns only. "off" makes the one search on every '
          'row, and so does "auto", the default, for now: it doesn\'t yet look for such parts '
          'of the rows by itself.'),
]


# The model options whose help says where a run goes on from after a change: those the Run plan
# counts the fits from, and those a person changes most to try another model.
RERUN_HELP_KEYS = (*workflows.FIT_COUNT_READS, "suite.pin", "suite.settings",
                   "suite.leaderboard")


def _help_with_rerun(option: dict[str, object]) -> str:
    """A model option's help, saying where a run goes on from after a change to it."""
    key = f"suite.{option['key']}"
    if key not in RERUN_HELP_KEYS:
        return option["help"]
    return f"{option['help']} {workflows.rerun_text('explore', key)}"


SUITE_FIELD = field("suite", "The suite", "object", fields=[
    field("add", "Tests, charts and techniques to add", "methods_to_add",
          "Enter one request per line. Use without_years:2019,2020 to request a separate "
          "fit leaving out those years, or learning_curve:logit to request Logit's score "
          f"as Training size grows. A rule such as {run_file.RUN_RULE_NAMES[1]} applies "
          "to the run's control charts. Use capability:fill_time:2:9:5 to request a "
          "capability study of fill_time with lower limit 2, upper limit 9 and nominal "
          "value 5; leave a limit empty, as in capability:fill_time::9, where there is "
          "none. Tick a model below to add it. "
          + workflows.rerun_text("explore", "suite.add"),
          describe_help="Enter one request per line, such as mahalanobis."),
    *[{**option, "help": _help_with_rerun(option), "workflows": ["explore"]}
      for option in SUITE_MODEL_FIELDS],
    notes_field(),
])

COMBINATIONS_FIELD = field(
    "combinations", "Combination Predictors", "rows",
    "Each new Predictor made from columns you name.",
    add_label="Add a combination", remove_label="Remove this combination",
    new={"name": "", "operation": "ratio", "columns": [], "notes": ""},
    fields=[field("name", "Name", "text",
                  "The new Predictor's name, such as revenue_per_order."),
            field("operation", "Operation", "one_of",
                  '"ratio" divides the first column by the second. "difference" subtracts '
                  'the second from the first. "product" multiplies and "sum" adds two or '
                  'more columns. For "slope by level" and "deviation from group", put the '
                  'number column first and the category second. The slope option lets the '
                  'number have a different slope for each category level. The deviation '
                  'option subtracts that level\'s Training mean from each value. "combined" '
                  'joins two or more category columns in the listed order, such as site '
                  'and shift giving north | weekend. Explore saves centered products and '
                  'fitted tree rules with their parameters when you accept them.',
                  allowed="operations"),
            field("columns", "Columns", "names", "One column name per line, in order."),
            notes_field(),
            field("parameters", "Saved parameters", "json",
                  'Explore fills this in when you accept a fitted interaction. Leave it '
                  'empty for an ordinary combination. Enter fitted parameters as a JSON '
                  'object, such as {"centers": [10, 20]} for a centered product.',
                  optional=True)])

EFFECTS_FIELD = field("effects", "The effects Workflow", "object", fields=[
    field("outcome_time_column", "Outcome time column", "name_or_null",
          "The time each Unit's outcome is recorded at. Leave it empty to use the date that "
          "prepare split the Target's dataset on, and check that it is when the outcome was "
          "recorded."),
    field("follow_up_days", "Follow-up days", "whole_or_null",
          "How many days after a Unit starts its outcome is counted. Leave it empty for no "
          "limit."),
    field("keyless_lag_days", "Days of lag at a Node with no Unit key", "whole",
          "The days between a Unit passing such a Node and the day whose value it takes."),
    field("search_time_limit_minutes", "Time limit of the graph search, in minutes",
          "number", "How long the search of the data for a Causal graph may run."),
    field("what_if", "What if questions", "json",
          'Request an Effects estimate for a scenario, such as [{"node": "staffing", '
          '"value": 12}] to estimate the outcome with staffing at 12 for every Unit. '
          'The Clean dataset stays as it is.'),
    notes_field(),
])

# explore reads the outcome's time alone.
for _effects_field in EFFECTS_FIELD["fields"]:
    if _effects_field["key"] not in ("outcome_time_column", "notes"):
        _effects_field["workflows"] = ["effects"]

PERIODS_FIELD = field("periods", "Periods", "object", fields=[
    field("grain", "Grain", "one_of", '"week" (weeks starting Monday) or "day".',
          allowed="grains"),
    notes_field(),
])

EXPERIMENT_FIELD = field("experiment", "The experiment Workflow", "object", fields=[
    field("factors", "Factors", "names",
          "Each Factor: a column the experiment set at random, such as pick_list. One per "
          "line."),
    field("planned_shares", "Planned shares", "json",
          'The share of Units planned for each group, such as {"north": 0.5, "south": 0.5}, '
          "or null where none was planned."),
    field("balance_columns", "Balance columns", "names",
          "Columns measured before the experiment, to check the groups start alike. One per "
          "line."),
    field("randomized_by", "Randomized by", "name_or_null",
          "The column the groups were drawn by, such as site. Leave it empty where each "
          "Unit was assigned on its own."),
    field("compliance", "Took the treatment", "name_or_null",
          "A yes/no column saying whether each Unit took its treatment. Leave it empty for "
          "none."),
    field("three_way", "Three-way interactions", "json",
          'Each set of three Factors to test together, such as [["pick_list", '
          '"cart_type", "route"]]; [] for none.'),
    notes_field(),
])

FORECAST_FIELD = field("forecast", "The forecast Workflow", "object", fields=[
    field("date", "Date column", "name_or_null",
          "The date column the weeks are counted along, such as order_date."),
    field("measures", "Measures", "json",
          'Each measure to forecast and how a week totals it, "sum", "mean" or "count", such '
          'as [{"measure": "revenue", "how": "sum"}].'),
    field("group", "Forecast each group of", "name_or_null",
          "A Grouping column, such as site: one forecast for each of its values; past "
          f"{TOP_LEVELS + 1} values, for its {TOP_LEVELS} with the most rows and one for the "
          'rest together as "Other", named with how many values it holds. Leave it empty '
          "for one forecast of all the rows."),
    field("horizon", "Weeks ahead", "whole", "How many weeks ahead to forecast, such as 13."),
    notes_field(),
])

CLEANING_SCRIPTS_FIELD = field(
    "cleaning_scripts", "Cleaning scripts", "names",
    "By their file names in the Study's cleaning/ folder: the Raw data source and the "
    "script's number, such as orders-1.py. One per Raw data source, one per line.")

QUALITY_RULES_FIELD = field(
    "quality_rules", "Data quality rules", "rows",
    "Each rule every row of the data must meet, comparing columns or numbers, and what the "
    "run does with a row that fails it.",
    add_label="Add a rule", remove_label="Remove this rule",
    new={"rule": "", "if_failing": "leave_out", "notes": ""},
    fields=[field("rule", "Rule", "text",
                  "Such as end_date >= start_date, or 0 <= discount <= 1."),
            field("if_failing", "If a row fails it", "one_of",
                  '"leave_out" leaves the row out of the Clean dataset, counted in the '
                  'Report; "refuse" stops the run, naming the rows.',
                  allowed="if_failing"),
            notes_field()])

GRAPHS_FIELD = field(
    "graphs", "Graphs you asked for", "graph_requests",
    "Pick what a graph draws from, then the kind of graph: only the kinds that fit what you "
    "picked are offered. Add puts it in the Run file this page exports, under an id: the "
    "Report names its graph by that id, and an Analyst note on the graph goes under it.",
    add_label="Add", remove_label="Remove this graph",
    new={"kind": "", "y": None, "x": None, "group": None,
         "parts": list(run_file.GRAPH_PARTS), "table": None, "model": None})

COMPARE_WITH_FIELD = field(
    "compare_with", "Compare with", "name_or_null",
    "The folder name of an earlier run in this Study, such as run-explore-orders-1, for the "
    "Report to show what changed since. Leave it empty to compare with none.")

ANALYSIS_FIELD = field("analysis", "Analysis", "object", fields=[
    field("explore", "Explore scope", "one_of",
          "EDA uses only Training rows in both modes. Choose eda to stop before "
          "feature engineering and predictive modeling.",
          allowed="explore", workflows=run_file.READ_IN["analysis.explore"]),
    field("describe", "Rows to describe", "one_of",
          "Keep training to describe only Training rows. Choosing whole_population includes "
          "held-out rows. If those findings guide your choices, a later check on the same "
          "rows may no longer be independent. Later runs warn about possible exposure even "
          "if you never opened the Report.", allowed="describe",
          workflows=run_file.READ_IN["analysis.describe"]),
    field("compare_preparation", "Compare Raw and Clean data", "flag",
          "Check whether Preparation saved Raw and Clean summaries for this dataset. "
          "Detailed comparisons need comparable Training rows in both summaries."),
])

REPORT_FIELD = field("report", "Report", "object", fields=[
    *[field(key, label, "names_or_null",
            "Untick to enter Topic keys. Leave the list empty to select no Topics.",
            toggle_label="Select all applicable Topics", names_label="Topic keys",
            names_help=f"Enter one key per line. Choose from {', '.join(run_file.TOPICS)}.")
      for key, label in (("topics", "Topics to generate"),
                         ("export_topics", "Topics to export"))],
    field("preferred_page_mib", "Preferred page size in MiB", "whole",
          f"At least {run_file.REPORT_BOUNDS['least_page_mib']} MiB. The Report starts "
          "a new page between sections to stay within this size. A single larger "
          "section stays together."),
    field("warning_page_mib", "Page size warning in MiB", "whole",
          "At least the preferred page size. The Report warns when a page exceeds this size."),
    field("memory_share", "Share of available working memory", "number",
          f"Enter a fraction above {run_file.REPORT_BOUNDS['memory_share_above']} and up to "
          f"{run_file.REPORT_BOUNDS['most_memory_share']}. Use 0.25 for a quarter."),
    field("reader_notes", "Reader notes on each page", "flag",
          "Each page of the Report gets a Notes button, where a reader writes notes. The notes "
          "stay in the reader's browser and in the file they save, and never change the "
          "Report. Untick to leave the button out."),
])

DECISIONS_FIELD = field("decisions", "Decisions", "decisions")

# Each panel, in the Run file's section order: the section it edits, its heading, the
# sentence under the heading, and the field that edits it. `in_workflow` gives the heading and
# the sentence of a Workflow that reads the section for something else.
PANELS: list[dict[str, object]] = [
    {"section": "objective", "title": "Objective",
     "intro": "The question this run answers, its Targets with the Predictors offered for "
              "each, and any hypotheses declared before the run sees its results.",
     "field": OBJECTIVE_FIELD},
    {"section": "inputs", "title": "Inputs",
     "intro": 'What the run reads, each Study item by its exact version, never "latest".',
     "field": INPUTS_FIELD},
    {"section": "links", "title": "Links between datasets",
     "intro": "How the run finds the rows of other Clean datasets that belong to each Target "
              "row and were known before its outcome. A dataset not listed here is linked by "
              "the Unit key and read by its own times. The run goes on without the columns of "
              "one with no times, and warns you, unless you say here that its values never "
              "change.",
     "field": LINKS_FIELD},
    {"section": "columns", "title": "Columns",
     "intro": "Column names and their roles only: never a row of data.",
     "field": COLUMNS_FIELD},
    {"section": "split", "title": "The Split",
     "intro": "How the data is divided into the Training, Validation and Confirmation parts "
              "before any Analysis: models are fitted on the first, judged on the second, "
              "and the third is opened only to confirm. The prepare run that makes the Clean "
              "dataset makes the Split.",
     "field": SPLIT_FIELD},
    {"section": "suite", "title": "The suite",
     "intro": "Which methods the run uses and what to add.",
     "field": SUITE_FIELD},
    {"section": "combinations", "title": "Combination Predictors",
     "intro": "Make new Predictors from columns you name.",
     "field": COMBINATIONS_FIELD},
    {"section": "effects", "title": "The effects Workflow",
     "intro": "How the run follows each Unit to its outcome, and how long the search of the "
              "data for a Causal graph may run.",
     "in_workflow": {"explore": {
         "title": "When the outcome was recorded",
         "intro": "The outcome's time is each row's cutoff for reading other datasets, unless "
                  "the links name an earlier one. The Run plan also compares it with when each "
                  "Predictor was known."}},
     "field": EFFECTS_FIELD},
    {"section": "periods", "title": "Periods",
     "intro": "How finely the run measures time when it looks for Periods.",
     "field": PERIODS_FIELD},
    {"section": "experiment", "title": "The experiment Workflow",
     "intro": "The experiment's Factors, the columns it set at random, and its design: "
              "how its groups were planned and drawn.",
     "field": EXPERIMENT_FIELD},
    {"section": "forecast", "title": "The forecast Workflow",
     "intro": "What to forecast, week by week, and how many weeks ahead.",
     "field": FORECAST_FIELD},
    {"section": "cleaning_scripts", "title": "Cleaning scripts",
     "intro": "The Cleaning scripts the run uses on its Raw data.",
     "field": CLEANING_SCRIPTS_FIELD},
    {"section": "quality_rules", "title": "Data quality rules",
     "intro": "Rules the data must meet, checked on every row before the Clean dataset is "
              "written.",
     "field": QUALITY_RULES_FIELD},
    {"section": "graphs", "title": "Graphs you asked for",
     "intro": "Graphs of your own for the Report to draw. No step reads them, so a change here "
              "writes the Report again and runs nothing else.",
     "field": GRAPHS_FIELD},
    {"section": "compare_with", "title": "Compare with an earlier run",
     "intro": "An earlier run whose results the Report sets beside this run's.",
     "field": COMPARE_WITH_FIELD},
    {"section": "analysis", "title": "Analysis",
     "intro": "Choose the scope of the analysis and whether to compare Raw and Clean data.",
     "field": ANALYSIS_FIELD},
    {"section": "report", "title": "Report",
     "intro": "Choose Topics and size limits without changing the analysis. You can share "
              "only Topics you generate. Selecting a Topic for export does not generate it.",
     "field": REPORT_FIELD},
    {"section": "decisions", "title": "Proposals and Decisions",
     "intro": "Each change the Toolbox proposes, with its evidence. Nothing changes until a "
              "Decision accepts it. Accept it as it is, change it by giving the value to use "
              "instead, or reject it, with your reason. A Proposal left with no Decision "
              "keeps the run waiting at its step.",
     "field": DECISIONS_FIELD},
]

# The page's own CSS, after the page module's: colours only through the tokens.
DASHBOARD_CSS = """\
main{max-width:980px}
header .lead{margin:4px 0 0;color:var(--text-muted)}
.panel{margin:0 0 20px;padding:12px 16px;background:var(--surface);\
border:1px solid var(--rule);border-radius:8px}
.intro{margin:0 0 8px}
.field{margin:12px 0}
.field-label{display:block;font-weight:600}
.field.check .field-label{display:inline;font-weight:600}
.path{margin-left:8px;font-size:12px;font-weight:400;color:var(--text-muted)}
.help{margin:2px 0 4px;font-size:13px;color:var(--text-muted)}
input[type=text],textarea,select{font:inherit;padding:4px 6px;color:var(--text);\
background:var(--surface);border:1px solid var(--axis);border-radius:4px}
input[type=text],textarea{width:100%;max-width:640px}
input.share{width:7em;margin:0 16px 0 4px}
fieldset{margin:12px 0;padding:8px 12px;border:1px solid var(--rule);border-radius:6px}
legend{font-weight:600;padding:0 4px}
.row{margin:8px 0;padding:4px 10px 10px;border-left:3px solid var(--rule)}
.row-name{margin:4px 0 0;font-size:12px;color:var(--text-muted)}
button{font:inherit;margin:6px 0;padding:4px 12px;color:var(--text);cursor:pointer;\
background:var(--surface);border:1px solid var(--axis);border-radius:4px}
button:disabled{cursor:not-allowed;color:var(--text-muted)}
input:focus-visible,select:focus-visible,textarea:focus-visible,button:focus-visible{\
outline:2px solid var(--focus);outline-offset:2px}
.problems li{margin:4px 0;padding-left:6px;border-left:3px solid var(--flagged)}
.warnings li{margin:4px 0;padding-left:6px;border-left:3px solid var(--open-edge)}
.proposal{margin:12px 0;padding:8px 0 4px;border-top:1px solid var(--rule)}
.proposal h3{margin:4px 0}
.proposal code{white-space:pre-wrap}
.check-line{margin:4px 0;padding-left:6px;border-left:3px solid var(--open-edge)}
.stale{font-weight:600}
.answer{margin-right:18px}
.graph-area{display:grid;grid-template-columns:minmax(0,1fr) 320px;gap:16px;\
align-items:start}
#graph-drawing{min-height:160px;background:var(--surface);border:1px solid var(--rule);\
border-radius:6px;touch-action:none}
.node{cursor:pointer} .node.unmeasured rect{fill:var(--page);stroke-dasharray:2 3}
.edge.drag{stroke-dasharray:4 3;pointer-events:none} text.empty-note{fill:var(--text-muted)}
#node-panel{padding:4px 12px 8px;border:1px solid var(--rule);border-radius:6px}
#node-panel h3{margin:6px 0}
.inline-label{margin-right:12px}
.plan-table{margin:8px 0} .plan-table td{vertical-align:top}
.examples{font-size:12px;color:var(--text-muted)}
.sketch{width:40px;height:28px;margin:0 6px;vertical-align:middle;fill:none;\
stroke:var(--text);stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.kind-choice{display:block;margin:4px 0}
@media (max-width:900px){.graph-area{grid-template-columns:minmax(0,1fr)}}"""

# The page's markup: what shows before a Run file is opened. The panels are drawn by the
# script; every text it adds from the Run file is added as text.
BODY = """\
<header><h1>The Dashboard</h1>
<p class="lead">Edit a run's Run file here, then save the edit for the run's Workflow \
notebook to apply. The Dashboard runs nothing itself, and nothing you open here leaves this \
computer.</p></header>
<main>
<noscript><p class="panel">The Dashboard needs scripts to run, so turn JavaScript on \
for this page in your browser.</p></noscript>
<section class="panel" aria-labelledby="open-heading">
<h2 id="open-heading">Open a Run file</h2>
<p class="intro">Choose <code>run.json</code> in the run's folder, such as \
<code>run-explore-orders-1</code>, in this Study's folder. The Dashboard shows the parts of \
the Run file that the run's Workflow uses, and keeps the rest as it was.</p>
<div class="field"><label class="field-label" for="run-file-picker">The Run file</label>
<input type="file" id="run-file-picker" accept=".json,application/json"></div>
<p id="take-away-message" role="status"></p>
<p id="open-message" role="status"></p>
<ul id="open-problems" class="problems"></ul>
<div class="field"><label class="field-label" for="run-folder">The run's folder</label>
<p class="help" id="run-folder-help">The name of the folder run.json is in, such as \
run-explore-orders-1. A browser doesn't tell a page where a file it opened came from, so name \
the folder here to open each Proposal's Artifacts from the run's Data packet.</p>
<input type="text" id="run-folder" aria-describedby="run-folder-help">
<p id="run-folder-message" class="help" role="status"></p></div>
</section>
<section class="panel" aria-labelledby="datasets-heading">
<h2 id="datasets-heading">Clean datasets' columns</h2>
<p class="intro">The Causal graph attaches a Clean dataset's columns to its Nodes, and the Run \
plan shows the type the prepare Workflow gave each column. Both read them from columns.json, \
the list of columns the Toolbox writes in each Clean dataset's folder. For each Clean dataset \
the graph or the Run plan uses, name its folder, then choose the columns.json in it.</p>
<div class="field"><label class="field-label" for="dataset-name">The Clean dataset's \
folder</label>
<p class="help" id="dataset-name-help">Its name in the Study's folder, such as \
clean-orders-3.</p>
<input type="text" id="dataset-name" aria-describedby="dataset-name-help"></div>
<div class="field"><label class="field-label" for="dataset-picker">Its columns.json</label>
<input type="file" id="dataset-picker" accept=".json,application/json"></div>
<p id="dataset-message" role="status"></p>
<ul id="dataset-list"></ul>
</section>
<div id="panels"></div>
<section class="panel" id="plan-panel" aria-labelledby="plan-heading" hidden>
<h2 id="plan-heading">The Run plan</h2>
<p class="intro">What this run will make, by Target, Grouping column and Period, and the \
checks on each column's role. The run makes its Run plan first and waits for your Decision \
on it before anything else runs. Here you can name the columns' roles from a few lines of \
your data, and see the plan's shape before the run starts.</p>
<h3>Your data's columns</h3>
<p class="help">Choose a CSV file of your data, or paste its first lines. The Dashboard reads \
its header row and up to 20 rows, which it shows as example values, and only the start of a \
large file. The rows stay in this page: the Run file keeps only column names and the roles \
you give them here.</p>
<div class="field"><label class="field-label" for="snippet-picker">A CSV file</label>
<input type="file" id="snippet-picker" accept=".csv,text/csv"></div>
<div class="field"><label class="field-label" for="snippet-text">Or its first lines, \
pasted</label>
<textarea id="snippet-text" rows="4"></textarea>
<button type="button" id="read-snippet">Read the pasted lines</button></div>
<p id="snippet-message" role="status"></p>
<div id="snippet-columns"></div>
<h3>The plan's shape, from the Run file alone</h3>
<div id="plan-shape"></div>
<h3>The Run plan the run made</h3>
<div id="plan-made"></div>
</section>
<section class="panel" id="save-panel" aria-labelledby="save-heading" hidden>
<h2 id="save-heading">Save the edit</h2>
<p id="problems-summary" role="status"></p>
<ul id="problems" class="problems"></ul>
<p id="warnings-summary" role="status"></p>
<ul id="warnings" class="warnings"></ul>
<button type="button" id="save-edit" disabled>Save run.edit.json</button>
<p id="save-message" role="status"></p>
<p class="help">Your browser saves run.edit.json where it saves downloads; if one is there \
already, it may name the new one run.edit (1).json. Apply it from the run's Workflow \
notebook with <code>run.apply_edit(path)</code>, given the path to the file you saved, such \
as <code>run.apply_edit("Downloads/run.edit.json")</code> written from your home folder: it \
shows what will change, then writes the new Run file and keeps the old one in the \
run's history/ folder. If run.json has changed since you opened it here, the edit is refused, \
so no change is lost: open run.json here again and redo the edit.</p>
</section>
<section class="panel" aria-labelledby="graph-heading">
<h2 id="graph-heading">The Causal graph</h2>
<p class="intro">The Study's drawing of which business quantities affect which, read by \
effects runs. Each Node is one business quantity, placed left to right in time order; the \
last Node holds the Target. An edge from one Node to another says the first affects the \
second. Every version is kept: a change is saved as the next version, never over one.</p>
<div class="field"><label class="field-label" for="graph-picker">Open saved Causal \
graphs</label>
<p class="help" id="graph-picker-help">Choose every causal-graph-&lt;n&gt;.json in the \
Study's folder, so the Dashboard opens the latest and saves your changes as the next \
version. Choose them even to start a new graph, so it is numbered after them; opening a \
graph changes nothing in it. Choose none only when the Study has no Causal graph yet.</p>
<input type="file" id="graph-picker" accept=".json,application/json" multiple \
aria-describedby="graph-picker-help"></div>
<p id="graph-open-message" role="status"></p>
<ul id="graph-open-problems" class="problems"></ul>
<div class="field"><label class="field-label" for="new-node-name">A new Node's name</label>
<p class="help" id="new-node-help">Such as Staffing. A new Node goes at the right-hand end, \
the latest in time, which is the Target's place: if the Target's Node is drawn already, move \
the new one earlier in its side panel.</p>
<input type="text" id="new-node-name" aria-describedby="new-node-help">
<button type="button" id="add-node">Add the Node</button></div>
<p id="graph-message" role="status"></p>
<div class="graph-area">
<div><p class="help" id="graph-drawing-help">Drag from one Node to another to draw an edge. \
Choose a Node (click it, or press Enter on it) to attach its data in the side panel. A thick \
border marks the Target's Node, a dashed one a Node with no Unit key, a dotted one a Node \
that can't be measured. Under its name, each Node says which, or how many columns it holds; \
the Target's Node says it holds the Target.</p>
<svg id="graph-drawing" class="causal-graph" role="group" \
aria-labelledby="graph-heading graph-drawing-help"></svg></div>
<aside id="node-panel" aria-label="The chosen Node"></aside>
</div>
<fieldset><legend>Edges</legend>
<p class="help">Or draw an edge here, from one Node to another.</p>
<label class="inline-label">From <select id="edge-cause"></select></label>
<label class="inline-label">to <select id="edge-effect"></select></label>
<button type="button" id="add-edge">Draw the edge</button>
<ul id="graph-edges"></ul></fieldset>
<div class="field"><label class="field-label" for="graph-notes">Notes</label>
<p class="help" id="graph-notes-help">Anything worth keeping with this graph, in your \
words. A graph the search found keeps the notes the search wrote, which a later effects run \
knows it by.</p>
<textarea id="graph-notes" rows="2" aria-describedby="graph-notes-help"></textarea></div>
<h3>Save the graph</h3>
<p id="graph-check" role="status"></p>
<div class="field"><label class="field-label" for="graph-version">The version to save \
as</label>
<p class="help" id="graph-version-help">The number n of causal-graph-n: after the latest you \
opened, so no version is written over.</p>
<input type="text" id="graph-version" aria-describedby="graph-version-help"></div>
<button type="button" id="save-graph" disabled>Save the graph</button>
<p id="graph-save-message" role="status"></p>
</section>
</main>"""

# The check: run_file.problems_in_run_file in JavaScript, rule for rule and sentence for
# sentence, so the page names each problem as the Workflow notebook would.
CHECK_SCRIPT = r"""
// The Dashboard's script: plain JavaScript that a browser runs as written, with nothing
// to install and nothing fetched. It opens a Run file the person picks, shows the parts of it
// the run's Workflow uses, checks each edit as the Toolbox's run_file.py does, and saves the
// edit as run.edit.json. It draws the Run plan's shape as run_plan.py would, and the Causal
// graph, checked as graph.py checks it. Text from a file is added to the page as text, never
// as markup.

// What dashboard.py embeds, read from the Toolbox's own Python: the rule data of rules.json
// (the Run file's key orders, the values each option may take, its limits and sentences, a
// Causal graph's keys and sentences, the Run plan's sections and sentences), a Proposal's and
// a Decision's keys, the check's patterns, the panels to draw and the Run plan's captions.
const DATA = JSON.parse(document.getElementById('dashboard-data').textContent);
const RULES = DATA.rules;
const RUN_FILE = RULES.run_file;
const ORDERS = {sections: RUN_FILE.sections, section_keys: RUN_FILE.section_keys,
  ...RUN_FILE.keys, ...DATA.record_keys};
const ALLOWED_VALUES = RUN_FILE.allowed_values;
const LEAST = RUN_FILE.least;
const EXAMPLES = RUN_FILE.examples;
const RANGES = RUN_FILE.ranges;
const LATER_KEYS = RUN_FILE.later_keys;
const READ_IN = RUN_FILE.read_in;
// The parts of the Split no Graph request draws: the Confirmation part, opened only to confirm.
const PARTS_NO_GRAPH_DRAWS = ORDERS.parts.filter(
  part => !ALLOWED_VALUES.graph_parts.includes(part));
const GRAPH_RULES = RULES.graph;
const PLAN_RULES = RULES.run_plan;
const GRAPH = DATA.graph;
const PLAN = DATA.run_plan;
const CLEAN_DATASET = DATA.clean_dataset;
const LIBRARY = DATA.model_library;
const MODEL_ROWS = RULES.models.rows;
const TIERS = LIBRARY.tiers;
// What each tier of a Model library row means, shown in its help.
const TIER_MEANINGS = {
  [TIERS.always_run]: 'fitted by default',
  [TIERS.proposed]:
    'fitted by default only once a Decision accepts the Proposal that offers it',
  [TIERS.run_when_named]: 'fitted only when ticked',
};

// The sentence `name` of the rule data's `section`, filled from `values`.
function sentenceOf(section, name, values = {}) {
  return filledSentence(RULES[section].sentences, name, values, section);
}

// The sentence `name` of `sentences`, which `where` names, its {placeholders} filled from
// `values` and each {{ or }} written as one brace, as Python's str.format fills it: in one
// pass, so a value is never read again as a placeholder.
function filledSentence(sentences, name, values, where) {
  const sentence = sentences[name];
  if (sentence === undefined) {
    throw new Error(`The ${where} sentences hold no sentence "${name}".`);
  }
  return sentence.replace(/\{\{|\}\}|\{(\w+)\}/g, (whole, key) => {
    if (key === undefined) {
      return whole[0];
    }
    if (!hasKey(values, key)) {
      throw new Error(`The sentence "${name}" of ${where} needs the value ${key}.`);
    }
    return String(values[key]);
  });
}

// The Run file check's sentence `name`, filled from `values`.
function checkSentence(name, values = {}) {
  return sentenceOf('run_file', name, values);
}

// --- The check: run_file.problems_in_run_file, rule for rule and sentence for sentence ------

function hasKey(entry, key) {
  return Object.prototype.hasOwnProperty.call(entry, key);
}

function isObject(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

// Whether `value` is text with something in it.
function isText(value) {
  return typeof value === 'string' && value.trim() !== '';
}

// Whether `value` is a whole number that Python reads back as the same whole number.
function isWholeNumber(value) {
  return Number.isInteger(value) && Math.abs(value) <= RUN_FILE.largest_whole_number;
}

// Whether `value` is a number that Python reads back unchanged. A whole number is written in
// digits, so it must be one JavaScript holds exactly; from 1e21 up, JavaScript writes it with
// an exponent, which Python reads as a decimal number.
function isNumber(value) {
  if (typeof value !== 'number' || !Number.isFinite(value)) {
    return false;
  }
  const size = Math.abs(value);
  return !Number.isInteger(value) || size <= RUN_FILE.largest_whole_number
    || size >= RUN_FILE.exponential_integer_from;
}

// Whether `value` is a Proposal id: text, never digits alone, which JavaScript would move to
// the front of the decisions.
function isProposalId(value) {
  return isText(value) && !/^\p{Nd}+$/u.test(value);
}

// Whether `value` is a day written as 2026-12-03.
function isDate(value) {
  if (typeof value !== 'string' || !matchesWhole(RUN_FILE.date_pattern, value)) {
    return false;
  }
  const [year, month, day] = value.split('-').map(Number);
  const isLeapYear = (year % 4 === 0 && year % 100 !== 0) || year % 400 === 0;
  let february = 28;
  if (isLeapYear) {
    february = 29;
  }
  const daysInMonth = [31, february, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  return year >= 1 && month >= 1 && month <= 12 && day >= 1 && day <= daysInMonth[month - 1];
}

// Whether `pattern`, one of the check's patterns as Python writes it, matches all of `text`.
function matchesWhole(pattern, text) {
  return new RegExp('^(?:' + pattern + ')$').test(text);
}

// Each text in `values` that appears more than once, once, in order.
function repeated(values) {
  const seen = new Set();
  const found = [];
  for (const value of values) {
    if (typeof value !== 'string') {
      continue;
    }
    if (seen.has(value) && !found.includes(value)) {
      found.push(value);
    }
    seen.add(value);
  }
  return found;
}

// `names` in quotes, as a list in words joined by `joiner`, "and" or "or".
function listed(names, joiner) {
  return joinedAsList(names.map(name => '"' + name + '"'), joiner);
}

// `items` joined as a sentence lists them, `joining` ("and" or "or") before the last, as
// wording.joined_as_list joins them: "a", "a and b", "a, b and c".
function joinedAsList(items, joining) {
  if (items.length === 1) {
    return items[0];
  }
  return items.slice(0, -1).join(', ') + ' ' + joining + ' ' + items[items.length - 1];
}

// `value` as text.number_text writes it: a whole number with commas (12,345), one of 1,000 or
// more rounded to a whole number with commas, any other to four significant figures, a
// negative with a true minus sign. Describe magnitudes below 0.001 in words.
function numberText(value) {
  if (Number.isNaN(value)) {
    return 'no value';
  }
  if (!Number.isFinite(value)) {
    return 'endless';
  }
  if (Math.abs(value) < 0.001 && value !== 0) {
    return value > 0 ? 'below 0.001' : 'above \u22120.001';
  }
  let text = '';
  if (Math.abs(value) >= 1000 || (value === Math.round(value) && Math.abs(value) < 1e15)) {
    text = roundedAsPython(value).toLocaleString('en-US');
  } else {
    text = fourFigures(value);
    if (Math.abs(Number(text)) >= 1000) {
      text = Number(text).toLocaleString('en-US');
    }
  }
  return text.replace('-', '\u2212');
}

// `value` rounded to a whole number as Python's round() rounds it: a half to the even one.
function roundedAsPython(value) {
  const rounded = Math.round(value);
  if (Math.abs(value % 1) === 0.5 && rounded % 2 !== 0) {
    return rounded - 1;
  }
  return rounded;
}

function roundedTenthAsPython(value) {
  const fraction = Math.abs(value) % 1;
  // toFixed rounds the binary value directly. Exact ties at .25 and .75 round to even.
  if (fraction === 0.25 || fraction === 0.75) {
    return roundedAsPython(10 * value) / 10;
  }
  return Number(value.toFixed(1));
}

// `value`, below 1,000 and not a whole number, to four significant figures as Python's
// "{:.4g}" writes it: trailing zeros after the point left out, and an exponent below 0.0001.
function fourFigures(value) {
  const [mantissa, exponentText] = value.toExponential(3).split('e');
  const exponent = Number(exponentText);
  const trimmed = text => text.replace(/(\.[0-9]*?)0+$/, '$1').replace(/\.$/, '');
  if (exponent < -4) {
    return `${trimmed(mantissa)}e-${String(-exponent).padStart(2, '0')}`;
  }
  return trimmed(value.toFixed(3 - exponent));
}

// The value under `key` of each item that is an object holding it, in order.
function valuesUnder(key, items) {
  return items.filter(item => isObject(item) && hasKey(item, key)).map(item => item[key]);
}

// `value` written as Python's json.dumps writes it, for a sentence.
function jsonOf(value) {
  if (Array.isArray(value)) {
    return '[' + value.map(jsonOf).join(', ') + ']';
  }
  if (isObject(value)) {
    const items = Object.entries(value).map(
      ([key, item]) => JSON.stringify(key) + ': ' + jsonOf(item));
    return '{' + items.join(', ') + '}';
  }
  return JSON.stringify(value);
}

function objectProblems(label, value, keys, optional = []) {
  if (!isObject(value)) {
    return [checkSentence('needs_object',
      {label, keys: listed(keys, 'and'), value: jsonOf(value)})];
  }
  const problems = [];
  const missing = keys.filter(key => !hasKey(value, key) && !optional.includes(key));
  if (missing.length > 0) {
    problems.push(checkSentence('missing', {label, keys: listed(missing, 'and')}));
  }
  const unknown = Object.keys(value).filter(key => !keys.includes(key));
  if (unknown.length > 0) {
    let name = 'not_part_of_it';
    if (unknown.length > 1) {
      name = 'not_parts_of_it';
    }
    problems.push(checkSentence(name,
      {label, keys: listed(unknown, 'and'), allowed: listed(keys, 'and')}));
  }
  if (keys.includes('notes') && hasKey(value, 'notes') && typeof value.notes !== 'string') {
    problems.push(checkSentence('notes', {label}));
  }
  return problems;
}

function itemsProblems(label, value, example) {
  if (Array.isArray(value)) {
    return [];
  }
  return [checkSentence('needs_list', {label, example, value: jsonOf(value)})];
}

function namesProblems(label, value, example) {
  const problems = itemsProblems(label, value, example);
  if (problems.length > 0) {
    return problems;
  }
  const notNames = value.filter(item => !isText(item)).map(
    item => checkSentence('not_a_name', {label, value: jsonOf(item)}));
  const twice = repeated(value).map(name => checkSentence('listed_twice', {label, name}));
  return [...notNames, ...twice];
}

function textsProblems(label, value) {
  if (Array.isArray(value) && value.every(item => typeof item === 'string')) {
    return [];
  }
  return [checkSentence('needs_texts', {label, value: jsonOf(value)})];
}

function oneOfProblems(label, value, allowed) {
  if (typeof value === 'string' && allowed.includes(value)) {
    return [];
  }
  return [checkSentence('not_one_of',
    {label, value: jsonOf(value), allowed: listed(allowed, 'or')})];
}

function wholeNumberProblems(label, value, least, nullAllowed = false) {
  if (value === null && nullAllowed) {
    return [];
  }
  if (isWholeNumber(value) && value >= least) {
    return [];
  }
  let name = 'whole_number';
  if (nullAllowed) {
    name = 'whole_number_or_null';
  }
  return [checkSentence(name, {label, least, value: jsonOf(value)})];
}

function columnNameProblems(label, value) {
  if (isText(value)) {
    return [];
  }
  return [checkSentence('column_name', {label, value: jsonOf(value)})];
}

function numberProblems(label, value) {
  if (isNumber(value)) {
    return [];
  }
  return [checkSentence('number', {label, value: jsonOf(value)})];
}

function nameOrNullProblems(label, value) {
  if (value === null || isText(value)) {
    return [];
  }
  return [checkSentence('name_or_null', {label, value: jsonOf(value)})];
}

function jsonValueProblems(label, value) {
  if (isObject(value)) {
    return Object.entries(value).flatMap(
      ([key, item]) => jsonValueProblems(`${label}.${key}`, item));
  }
  if (Array.isArray(value)) {
    return value.flatMap(item => jsonValueProblems(label, item));
  }
  const isPlain = value === null || typeof value === 'string' || typeof value === 'boolean';
  if (isPlain || isNumber(value)) {
    return [];
  }
  return [checkSentence('json_value', {label, value: jsonOf(value)})];
}

// A label such as "columns.fills" as its section and its key, or the key '' for a section.
function labelParts(label) {
  const dot = label.indexOf('.');
  if (dot < 0) {
    return [label, ''];
  }
  return [label.slice(0, dot), label.slice(dot + 1)];
}

// A copy of `runFile`, an object, holding each key a Run file gained later at its default
// where it has none, as run_file.py fills them, so a Run file written before them reads as one
// that names each at its default. A section or a hypothesis that isn't an object is left as it
// is, for the check to say why.
function withLaterKeys(runFile) {
  const filled = structuredClone(runFile);
  for (const [section, value] of Object.entries(LATER_KEYS.sections)) {
    if (!hasKey(filled, section)) {
      filled[section] = structuredClone(value);
    }
  }
  for (const [section, defaults] of Object.entries(LATER_KEYS.section_keys)) {
    if (!isObject(filled[section])) {
      continue;
    }
    for (const [key, value] of Object.entries(defaults)) {
      if (!hasKey(filled[section], key)) {
        filled[section][key] = structuredClone(value);
      }
    }
  }
  const objective = filled.objective;
  if (isObject(objective)) {
    fillItemDefaults(objective.hypotheses, LATER_KEYS.hypothesis);
  }
  fillItemDefaults(filled.graphs, LATER_KEYS.graph_request);
  fillItemDefaults(filled.proposals, LATER_KEYS.proposal);
  return filled;
}

function fillItemDefaults(items, defaults) {
  if (Array.isArray(items)) {
    for (const item of items.filter(isObject)) {
      for (const [key, value] of Object.entries(defaults)) {
        if (!hasKey(item, key)) {
          item[key] = value;
        }
      }
    }
  }
}

// The default of the later key `label` names, such as "graphs" or "columns.fills".
function laterDefault(label) {
  const [section, key] = labelParts(label);
  if (key === '') {
    return LATER_KEYS.sections[section];
  }
  return LATER_KEYS.section_keys[section][key];
}

// Every reason `runFile` isn't a valid Run file, as run_file.problems_in_run_file says each.
function problemsInRunFile(runFile) {
  if (!isObject(runFile)) {
    return [checkSentence('not_a_run_file', {value: jsonOf(runFile)})];
  }
  runFile = withLaterKeys(runFile);
  const problems = ORDERS.sections.filter(section => !hasKey(runFile, section)).map(
    section => checkSentence('section_missing', {section}));
  const sections = listed(ORDERS.sections, 'and');
  problems.push(...Object.keys(runFile).filter(key => !ORDERS.sections.includes(key)).map(
    key => checkSentence('not_a_section', {key, sections})));
  const sectionProblems = {
    workflow: workflowProblems, objective: objectiveProblems, inputs: inputsProblems,
    links: linksProblems, columns: columnsProblems, split: splitProblems,
    suite: suiteProblems, combinations: combinationsProblems, effects: effectsProblems,
    periods: periodsProblems,
    experiment: experimentProblems, forecast: forecastProblems,
    cleaning_scripts: cleaningScriptsProblems, quality_rules: qualityRulesProblems,
    graphs: graphsProblems, compare_with: compareWithProblems, analysis: analysisProblems,
    report: reportProblems, proposals: proposalsProblems, decisions: decisionsProblems,
  };
  for (const [section, problemsOfSection] of Object.entries(sectionProblems)) {
    if (hasKey(runFile, section)) {
      problems.push(...problemsOfSection(runFile[section]));
      problems.push(...readInProblems(runFile, section));
    }
  }
  return problems;
}

// Every warning about a valid `runFile`, as run_file.warnings_in_run_file says each: a value
// outside the range the run works best in, a model both suite.only
// and suite.add name, a graph asked for twice, more Graph requests than a Report draws. A Run
// file with problems has none.
function warningsInRunFile(runFile) {
  if (problemsInRunFile(runFile).length > 0) {
    return [];
  }
  const filled = withLaterKeys(runFile);
  const warnings = outsideRangeWarnings('objective.confidence', filled.objective.confidence,
    'confidence_outside');
  const suite = filled.suite;
  warnings.push(...outsideRangeWarnings('suite.leaderboard', suite.leaderboard,
    'leaderboard_outside'));
  for (const key of WINNER_THRESHOLDS) {
    warnings.push(...outsideRangeWarnings(`suite.${key}`, suite[key],
      'winner_threshold_outside'));
  }
  if (Array.isArray(suite.only)) {
    const fitted = modelsFittedBy(suite.add, suite.only);
    const inBoth = suite.only.filter(name => suite.add.includes(name) && fitted.includes(name));
    warnings.push(...inBoth.map(name => checkSentence('only_and_add', {name})));
  }
  warnings.push(...settingsWarnings(suite));
  warnings.push(...searchWarnings(suite));
  for (const warning of costsWarnings(filled.objective.costs)) {
    warnings.push(warning);
  }
  warnings.push(...suite.add.filter(limitsCrossed).map(
    name => checkSentence('capability_limits', {name: jsonOf(name)})));
  warnings.push(...targetsWarnings(filled.objective.targets));
  warnings.push(...columnsWarnings(filled.columns));
  warnings.push(...experimentWarnings(filled.experiment));
  warnings.push(...outsideRangeWarnings('forecast.horizon', filled.forecast.horizon,
    'setting_outside'));
  if (filled.workflow === 'prepare') {
    for (const {name, operation, parameters} of filled.combinations) {
      if (ALLOWED_VALUES.training_operations.includes(operation)
          || parameters?.positive_training === true) {
        warnings.push(checkSentence('training_combination', {name, operation}));
      }
    }
  }
  return [...warnings, ...graphsWarnings(filled.graphs)];
}

// Whether `name` is a capability request with its lower limit above its upper.
function limitsCrossed(name) {
  if (!name.startsWith('capability:')) {
    return false;
  }
  const [lower, upper] = capabilityLimits(name);
  return lower !== null && upper !== null && lower > upper;
}

// A valid capability:<column>:<LSL>:<USL>[:<target>] request's lower and upper limits and its
// target, each null where it names none, as run_file.capability_limits reads them.
function capabilityLimits(name) {
  const [, , lower, upper, target = ''] = name.split(':');
  return [numberOrNull(lower), numberOrNull(upper), numberOrNull(target)];
}

// The number a capability request's part spells, or null where it is empty.
function numberOrNull(part) {
  if (part === '') {
    return null;
  }
  return Number(part.trim().replaceAll('_', ''));
}

function targetsWarnings(targets) {
  const warnings = [];
  targets.forEach((target, index) => {
    if (hasKey(target, 'smallest_difference') && target.smallest_difference <= 0) {
      warnings.push(checkSentence('smallest_difference_at_most_zero',
        {label: `objective.targets item ${index + 1}`,
          value: jsonOf(target.smallest_difference)}));
    }
  });
  return warnings;
}

function columnsWarnings(columns) {
  const names = columns.locations.map(location => location.name);
  const warnings = repeated(names).map(name => checkSentence('location_twice', {name}));
  const most = RUN_FILE.most_kept_levels;
  for (const [column, levels] of Object.entries(columns.keep_levels)) {
    if (levels.length > most) {
      warnings.push(checkSentence('keep_levels_most', {column, count: levels.length, most}));
    }
  }
  const features = columns.features;
  if (hasKey(features, 'terms')) {
    warnings.push(...outsideRangeWarnings('columns.features.terms', features.terms,
      'setting_outside'));
  }
  if (hasKey(features, 'radius_km') && features.radius_km <= 0) {
    warnings.push(checkSentence('radius_at_most_zero', {value: jsonOf(features.radius_km)}));
  }
  const label = 'columns.features.location_clusters';
  const [low, high] = RANGES[label];
  for (const [name, count] of Object.entries(features.location_clusters ?? {})) {
    if (!names.includes(name)) {
      warnings.push(checkSentence('clusters_location', {name}));
    }
    if (!(low <= count && count <= high)) {
      warnings.push(checkSentence('setting_outside',
        {label: `${label}.${name}`, value: jsonOf(count), low, high}));
    }
  }
  return warnings;
}

function experimentWarnings(experiment) {
  const shares = experiment.planned_shares;
  if (shares === null) {
    return [];
  }
  let total = 0;
  for (const share of Object.values(shares)) {
    total += share;
  }
  if (Math.abs(total - 1) <= RUN_FILE.shares_tolerance) {
    return [];
  }
  return [checkSentence('planned_shares_sum')];
}

function searchWarnings(suite) {
  const warnings = outsideRangeWarnings('suite.interactions', suite.interactions,
    'suite_interactions_outside');
  warnings.push(...outsideRangeWarnings('suite.interaction_models', suite.interaction_models,
    'suite_interactions_outside'));
  warnings.push(...outsideRangeWarnings('suite.coverage', suite.coverage,
    'suite_coverage_outside'));
  const most = RUN_FILE.interaction_memory_threshold;
  if (suite.interactions > most) {
    warnings.push(checkSentence('interactions_memory', {value: suite.interactions, most}));
  }
  for (const key of ['only', 'add']) {
    if (Array.isArray(suite[key])) {
      for (const row of RULES.models.rows) {
        if (row.tier === 'out' && suite[key].includes(row.name)) {
          warnings.push(checkSentence('out_model',
            {key, name: row.name, reason: row.out_reason}));
        }
      }
    }
  }
  return warnings;
}

function costsWarnings(costs) {
  const warnings = [];
  for (const [target, matrix] of Object.entries(costs)) {
    if (target === 'units') {
      continue;
    }
    const classes = new Set(Object.keys(matrix));
    const rows = new Map();
    let supplied = 0;
    for (const [actual, row] of Object.entries(matrix)) {
      const columns = Object.keys(row);
      rows.set(actual, columns.length);
      supplied += columns.length;
      for (const decided of columns) {
        classes.add(decided);
      }
    }
    const count = classes.size ** 2 - supplied;
    if (count === 0) {
      continue;
    }
    const label = `objective.costs.${costClassName(target)}`;
    const most = RUN_FILE.most_cost_examples;
    const examples = missingCostExamples(matrix, classes, rows, most);
    if (count <= most) {
      for (const example of examples) {
        warnings.push(checkSentence('costs_missing', {label: `${label}.${example}`}));
      }
    } else {
      warnings.push(checkSentence('costs_missing_summary',
        {label, count, examples: joinedAsList(examples, 'and')}));
    }
  }
  return warnings;
}

// Collect the first few missing cells in order, skipping full rows.
function missingCostExamples(matrix, classes, rows, most) {
  const examples = [];
  for (const actual of classes) {
    if (rows.get(actual) === classes.size) {
      continue;
    }
    const row = rows.has(actual) ? matrix[actual] : {};
    for (const decided of classes) {
      if (!hasKey(row, decided)) {
        examples.push(`${costClassName(actual)}.${costClassName(decided)}`);
        if (examples.length === most) {
          return examples;
        }
      }
    }
  }
  return examples;
}

// The warning `name` when `value`, the option `label`, is outside its range.
function outsideRangeWarnings(label, value, name) {
  const [low, high] = RANGES[label];
  if (low <= value && value <= high) {
    return [];
  }
  return [checkSentence(name,
    {label, value: jsonOf(value), low: jsonOf(low), high: jsonOf(high)})];
}

// A warning for each Graph request that asks for the same graph as an earlier one (its parts
// in any order), and one when there are more than a Report draws.
function graphsWarnings(graphs) {
  const warnings = [];
  const firstAsked = new Map();
  graphs.forEach((request, index) => {
    const model = fittedGraphModelName(request.model);
    const parts = graphRequestParts(request, model);
    const asked = JSON.stringify([request.kind, request.y, request.x, request.group,
      [...parts].sort(), request.table, model]);
    if (firstAsked.has(asked)) {
      warnings.push(checkSentence('graph_twice', {first: firstAsked.get(asked),
        second: index + 1}));
    } else {
      firstAsked.set(asked, index + 1);
    }
  });
  if (graphs.length > RUN_FILE.most_graphs) {
    warnings.push(checkSentence('past_most_graphs',
      {count: graphs.length, most: RUN_FILE.most_graphs}));
  }
  return warnings;
}

// Why a key of `section` that only some Workflows read isn't at its default in a Run file of
// another Workflow.
function readInProblems(runFile, section) {
  const workflow = runFile.workflow;
  if (!ALLOWED_VALUES.workflows.includes(workflow)) {
    return [];
  }
  const problems = [];
  for (const [label, workflows] of Object.entries(READ_IN)) {
    const [heldIn, key] = labelParts(label);
    if (heldIn !== section || workflows.includes(workflow)) {
      continue;
    }
    const fallback = laterDefault(label);
    let value = runFile[section];
    if (key !== '' && isObject(value)) {
      value = value[key];
    } else if (key !== '') {
      value = fallback;
    }
    if (jsonOf(value) !== jsonOf(fallback)) {
      problems.push(checkSentence('only_in', {label, workflow,
        workflows: listed(workflows, 'and'), empty: jsonOf(fallback)}));
    }
  }
  return problems;
}

function workflowProblems(workflow) {
  return oneOfProblems('workflow', workflow, ALLOWED_VALUES.workflows);
}

function objectiveProblems(objective) {
  const problems = objectProblems('objective', objective, ORDERS.section_keys.objective);
  if (problems.length > 0) {
    return problems;
  }
  if (typeof objective.question !== 'string') {
    problems.push(checkSentence('question', {value: jsonOf(objective.question)}));
  }
  const confidence = objective.confidence;
  if (!(isNumber(confidence) && confidence > 0 && confidence < 1)) {
    problems.push(checkSentence('confidence', {value: jsonOf(confidence)}));
  }
  problems.push(...itemsProblems('objective.targets', objective.targets,
    EXAMPLES['objective.targets']));
  problems.push(...itemsProblems('objective.hypotheses', objective.hypotheses,
    EXAMPLES['objective.hypotheses']));
  if (problems.length > 0) {
    return problems;
  }
  const offered = new Map();
  objective.targets.forEach((target, index) => {
    problems.push(...targetProblems(`objective.targets item ${index + 1}`, target));
    if (isObject(target) && isText(target.target) && !offered.has(target.target)) {
      offered.set(target.target, target.predictors);
    }
  });
  problems.push(...repeated(valuesUnder('target', objective.targets)).map(
    name => checkSentence('target_listed_twice', {name})));
  objective.hypotheses.forEach((hypothesis, index) => {
    problems.push(...hypothesisProblems(`objective.hypotheses item ${index + 1}`, hypothesis,
      offered));
  });
  return [...problems, ...costsProblems(objective.costs, [...offered.keys()])];
}

function costsProblems(costs, targets) {
  if (!isObject(costs)) {
    return [checkSentence('costs_row', {label: 'objective.costs', value: jsonOf(costs)})];
  }
  const problems = [];
  for (const [target, matrix] of Object.entries(costs)) {
    const name = costClassName(target);
    const label = `objective.costs.${name}`;
    if (target === 'units') {
      if (targets.includes('units')) {
        problems.push(checkSentence('costs_reserved', {}));
      }
      if (!isText(matrix)) {
        problems.push(checkSentence('costs_units', {label, value: jsonOf(matrix)}));
      }
    } else if (!targets.includes(name)) {
      const names = targets.length > 0 ? listed(targets, 'and') : 'none';
      problems.push(checkSentence('costs_target', {name: jsonOf(name), targets: names}));
    } else {
      problems.push(...costMatrixProblems(label, matrix));
    }
  }
  return problems;
}

function costMatrixProblems(label, matrix) {
  if (!isObject(matrix)) {
    return [checkSentence('costs_row', {label, value: jsonOf(matrix)})];
  }
  const problems = [];
  for (const [actual, row] of Object.entries(matrix)) {
    const rowLabel = `${label}.${costClassName(actual)}`;
    if (!isObject(row)) {
      problems.push(checkSentence('costs_row', {label: rowLabel, value: jsonOf(row)}));
      continue;
    }
    for (const [decided, value] of Object.entries(row)) {
      if (!(isNumber(value) || isText(value))) {
        const cellLabel = `${rowLabel}.${costClassName(decided)}`;
        problems.push(checkSentence('costs_cell', {label: cellLabel, value: jsonOf(value)}));
      }
    }
  }
  return problems;
}

function costClassName(name) {
  const unmarked = name.slice(KEPT_PLACE.length);
  return name.startsWith(KEPT_PLACE) && /^[0-9]+$/.test(unmarked) ? unmarked : name;
}

function targetProblems(label, target) {
  let problems = objectProblems(label, target, ORDERS.target, ORDERS.optional_target);
  if (problems.length > 0) {
    return problems;
  }
  if (isObject(target.target)) {
    problems = timeToEventProblems(label, target.target);
  } else if (!isText(target.target)) {
    return [checkSentence('target_column', {label, value: jsonOf(target.target)})];
  }
  if (hasKey(target, 'units') && !isText(target.units)) {
    return [checkSentence('units', {label, value: jsonOf(target.units)})];
  }
  problems.push(...targetOptionProblems(label, target));
  if (problems.length > 0) {
    return problems;
  }
  problems = namesProblems(`${label}.predictors`, target.predictors,
    EXAMPLES['objective.targets.predictors']);
  if (problems.length === 0 && target.predictors.length === 0) {
    problems.push(checkSentence('no_predictor', {label, target: target.target}));
  }
  if (problems.length === 0 && target.predictors.includes(target.target)) {
    problems.push(checkSentence('predictor_of_itself', {label, target: target.target}));
  }
  return problems;
}

function targetOptionProblems(label, target) {
  const problems = [];
  if (hasKey(target, 'better')) {
    problems.push(...oneOfProblems(`${label}.better`, target.better, ALLOWED_VALUES.better));
  }
  if (hasKey(target, 'smallest_difference')) {
    problems.push(...numberProblems(`${label}.smallest_difference`,
      target.smallest_difference));
  }
  if (hasKey(target, 'spread_by')) {
    problems.push(...columnNameProblems(`${label}.spread_by`, target.spread_by));
  }
  return problems;
}

// Why a Target's target object isn't a time-to-event Target of either shape.
function timeToEventProblems(label, target) {
  let shape = ORDERS.duration_event;
  if (hasKey(target, 'start')) {
    shape = ORDERS.start_end;
  }
  const columns = shape.filter(key => key !== 'censor_date');
  const keys = Object.keys(target);
  const named = keys.filter(key => key !== 'censor_date');
  if (named.length !== columns.length || !columns.every(key => named.includes(key))
      || keys.some(key => !shape.includes(key))
      || !columns.every(key => isText(target[key]))) {
    return [checkSentence('time_to_event', {label, value: jsonOf(target)})];
  }
  if (hasKey(target, 'censor_date') && !isDate(target.censor_date)) {
    return [checkSentence('censor_date', {label, value: jsonOf(target.censor_date)})];
  }
  return [];
}

function hypothesisProblems(label, hypothesis, offered) {
  const problems = objectProblems(label, hypothesis, ORDERS.hypothesis);
  if (problems.length > 0) {
    return problems;
  }
  if (!isText(hypothesis.claim)) {
    problems.push(checkSentence('claim', {label}));
  }
  problems.push(...oneOfProblems(`${label}.direction`, hypothesis.direction,
    ALLOWED_VALUES.directions));
  problems.push(...namesProblems(`${label}.predictors`, hypothesis.predictors,
    EXAMPLES['objective.hypotheses.predictors']));
  const target = hypothesis.target;
  if (typeof target !== 'string' || !offered.has(target)) {
    return [...problems, checkSentence('hypothesis_target', {label, value: jsonOf(target)})];
  }
  if (problems.length > 0 || !Array.isArray(offered.get(target))) {
    return problems;
  }
  return hypothesis.predictors.filter(name => !offered.get(target).includes(name)).map(
    name => checkSentence('predictor_not_offered', {label, name, target}));
}

function inputsProblems(inputs) {
  const problems = objectProblems('inputs', inputs, ORDERS.section_keys.inputs);
  if (problems.length > 0) {
    return problems;
  }
  for (const key of ORDERS.input) {
    problems.push(...namesProblems(`inputs.${key}`, inputs[key], EXAMPLES.inputs));
  }
  if (problems.length > 0) {
    return problems;
  }
  for (const [key, [pattern, example]] of Object.entries(RUN_FILE.version_names)) {
    problems.push(...inputs[key].filter(name => !matchesWhole(pattern, name)).map(
      name => checkSentence('not_an_exact_version', {key, name, example})));
  }
  return problems;
}

function linksProblems(links) {
  const problems = objectProblems('links', links, ORDERS.section_keys.links);
  if (problems.length > 0) {
    return problems;
  }
  problems.push(...nameOrNullProblems('links.cutoff_column', links.cutoff_column));
  const label = 'links.datasets';
  const listed = itemsProblems(label, links.datasets, EXAMPLES[label]);
  if (listed.length > 0) {
    return [...problems, ...listed];
  }
  links.datasets.forEach((link, index) => {
    problems.push(...linkProblems(`${label} item ${index + 1}`, link));
  });
  return [...problems, ...repeated(valuesUnder('dataset', links.datasets)).map(
    name => checkSentence('listed_twice', {label, name}))];
}

// Why `link`, the item `label` of links.datasets, doesn't say how one Clean dataset is linked
// to the Target's.
function linkProblems(label, link) {
  const problems = objectProblems(label, link, ORDERS.link);
  if (problems.length > 0) {
    return problems;
  }
  const [pattern, example] = RUN_FILE.version_names.clean_datasets;
  if (!isText(link.dataset) || !matchesWhole(pattern, link.dataset)) {
    problems.push(checkSentence('link_dataset',
      {label: `${label}.dataset`, example, value: jsonOf(link.dataset)}));
  }
  if (Array.isArray(link.keys) && link.keys.length === 0) {
    problems.push(checkSentence('link_no_keys', {label: `${label}.keys`}));
  } else if (link.keys !== null) {
    problems.push(...namesProblems(`${label}.keys`, link.keys,
      EXAMPLES['links.datasets.keys']));
  }
  problems.push(...nameOrNullProblems(`${label}.known_at`, link.known_at));
  if (typeof link.fixed !== 'boolean') {
    problems.push(checkSentence('true_or_false',
      {label: `${label}.fixed`, value: jsonOf(link.fixed)}));
  }
  return problems;
}

function columnsProblems(columns) {
  const problems = objectProblems('columns', columns, ORDERS.section_keys.columns);
  if (problems.length > 0) {
    return problems;
  }
  problems.push(...namesProblems('columns.grouping_columns', columns.grouping_columns,
    EXAMPLES['columns.grouping_columns']));
  problems.push(...namesProblems('columns.period_columns', columns.period_columns,
    EXAMPLES['columns.period_columns']));
  problems.push(...itemsProblems('columns.kinds', columns.kinds, EXAMPLES['columns.kinds']));
  if (problems.length > 0) {
    return problems;
  }
  columns.kinds.forEach((kind, index) => {
    const label = `columns.kinds item ${index + 1}`;
    const found = objectProblems(label, kind, ORDERS.kind);
    if (found.length === 0 && !isText(kind.column)) {
      found.push(checkSentence('kind_column', {label, value: jsonOf(kind.column)}));
    }
    if (found.length === 0) {
      found.push(...oneOfProblems(`${label}.kind`, kind.kind, ALLOWED_VALUES.kinds));
    }
    problems.push(...found);
  });
  problems.push(...repeated(valuesUnder('column', columns.kinds)).map(
    name => checkSentence('tagged_twice', {name})));
  return [...problems, ...fillsProblems(columns.fills), ...featuresProblems(columns.features),
    ...locationsProblems(columns.locations), ...keepLevelsProblems(columns.keep_levels),
    ...knownTimesProblems(columns.known_times)];
}

function knownTimesProblems(knownTimes) {
  const label = 'columns.known_times';
  const problems = itemsProblems(label, knownTimes, EXAMPLES[label]);
  if (problems.length > 0) {
    return problems;
  }
  knownTimes.forEach((known, index) => {
    problems.push(...knownTimeProblems(`${label} item ${index + 1}`, known));
  });
  return [...problems, ...repeated(valuesUnder('column', knownTimes)).map(
    name => checkSentence('listed_twice', {label, name}))];
}

// Why `known`, the item `label` of columns.known_times, doesn't say in one way when one
// column's values were known.
function knownTimeProblems(label, known) {
  const problems = objectProblems(label, known, ORDERS.known_time);
  if (problems.length > 0) {
    return problems;
  }
  if (!isText(known.column)) {
    problems.push(checkSentence('kind_column', {label, value: jsonOf(known.column)}));
  }
  problems.push(...nameOrNullProblems(`${label}.known_at`, known.known_at));
  if (typeof known.before_outcome !== 'boolean') {
    problems.push(checkSentence('true_or_false',
      {label: `${label}.before_outcome`, value: jsonOf(known.before_outcome)}));
  }
  if (problems.length === 0 && (known.known_at !== null) === known.before_outcome) {
    problems.push(checkSentence('known_time_once', {label, column: known.column}));
  }
  return problems;
}

function locationsProblems(locations) {
  const label = 'columns.locations';
  const problems = itemsProblems(label, locations, EXAMPLES[label]);
  if (problems.length > 0) {
    return problems;
  }
  locations.forEach((location, index) => {
    const item = `${label} item ${index + 1}`;
    const found = objectProblems(item, location, ORDERS.location);
    if (found.length === 0) {
      if (!isText(location.name)) {
        found.push(checkSentence('location_name', {label: item, value: jsonOf(location.name)}));
      }
      for (const key of ['lat', 'lon']) {
        found.push(...columnNameProblems(`${item}.${key}`, location[key]));
      }
    }
    problems.push(...found);
  });
  return problems;
}

function keepLevelsProblems(keepLevels) {
  const label = 'columns.keep_levels';
  if (!isObject(keepLevels)) {
    return [checkSentence('keep_levels', {label, value: jsonOf(keepLevels)})];
  }
  return Object.entries(keepLevels).filter(
    ([, levels]) => !(Array.isArray(levels) && levels.every(isText))).map(
    ([column, levels]) => checkSentence('keep_levels',
      {label: `${label}.${column}`, value: jsonOf(levels)}));
}

function featuresProblems(features) {
  const label = 'columns.features';
  const problems = objectProblems(label, features, ORDERS.features, ORDERS.features);
  if (problems.length > 0) {
    return problems;
  }
  const pairs = features.date_pairs;
  if (hasKey(features, 'date_pairs') && !isDatePairs(pairs)) {
    problems.push(checkSentence('feature_date_pairs', {value: jsonOf(pairs)}));
  }
  if (hasKey(features, 'holidays')) {
    const holidays = features.holidays;
    if (!(isText(holidays) && matchesRunFilePattern(holidays, 'holiday_file_pattern'))) {
      problems.push(checkSentence('holiday_file', {value: jsonOf(holidays)}));
    }
  }
  for (const key of ['lags', 'word_pairs', 'tfidf']) {
    if (hasKey(features, key)) {
      const path = `${label}.${key}`;
      problems.push(...namesProblems(path, features[key], EXAMPLES[path]));
    }
  }
  if (hasKey(features, 'terms')) {
    const path = `${label}.terms`;
    problems.push(...wholeNumberProblems(path, features.terms, LEAST[path]));
  }
  if (hasKey(features, 'radius_km')) {
    problems.push(...numberProblems(`${label}.radius_km`, features.radius_km));
  }
  if (hasKey(features, 'location_clusters')) {
    problems.push(...locationClustersProblems(features.location_clusters));
  }
  return problems;
}

function locationClustersProblems(clusters) {
  const label = 'columns.features.location_clusters';
  if (!isObject(clusters)) {
    return [checkSentence('location_clusters', {value: jsonOf(clusters)})];
  }
  return Object.entries(clusters).flatMap(
    ([name, count]) => wholeNumberProblems(`${label}.${name}`, count, LEAST[label]));
}

function isDatePairs(value) {
  return Array.isArray(value) && value.every(
    pair => Array.isArray(pair) && pair.length === 2 && pair.every(isText));
}

function fillsProblems(fills) {
  if (!isObject(fills)) {
    return [checkSentence('fills', {value: jsonOf(fills)})];
  }
  const problems = [];
  for (const [column, fill] of Object.entries(fills)) {
    if (isText(column)) {
      problems.push(...oneOfProblems(`columns.fills."${column}"`, fill, ALLOWED_VALUES.fills));
    } else {
      problems.push(checkSentence('fill_column', {value: jsonOf(column)}));
    }
  }
  return problems;
}

function splitProblems(split) {
  const problems = objectProblems('split', split, ORDERS.section_keys.split);
  if (problems.length > 0) {
    return problems;
  }
  problems.push(...oneOfProblems('split.method', split.method, ALLOWED_VALUES.split_methods));
  problems.push(...oneOfProblems('split.cycle', split.cycle, ALLOWED_VALUES.cycles));
  problems.push(...oneOfProblems('split.block', split.block, ALLOWED_VALUES.blocks));
  problems.push(...wholeNumberProblems('split.min_cycles_forward', split.min_cycles_forward,
    LEAST['split.min_cycles_forward']));
  problems.push(...wholeNumberProblems('split.buffer_days', split.buffer_days,
    LEAST['split.buffer_days'], true));
  problems.push(...wholeNumberProblems('split.held_out_run', split.held_out_run,
    LEAST['split.held_out_run']));
  problems.push(...wholeNumberProblems('split.min_stratum_blocks', split.min_stratum_blocks,
    LEAST['split.min_stratum_blocks']));
  problems.push(...wholeNumberProblems('split.seed', split.seed, LEAST['split.seed'], true));
  for (const key of ['date_column', 'unit_key', 'partition_column']) {
    problems.push(...nameOrNullProblems(`split.${key}`, split[key]));
  }
  if (typeof split.hold_out_units !== 'boolean') {
    problems.push(checkSentence('true_or_false',
      {label: 'split.hold_out_units', value: jsonOf(split.hold_out_units)}));
  }
  if (split.strata !== null) {
    problems.push(...namesProblems('split.strata', split.strata, EXAMPLES['split.strata']));
  }
  problems.push(...sharesProblems(split.shares));
  problems.push(...splitObjectProblems(split));
  if (problems.length > 0) {
    return problems;
  }
  return splitMethodProblems(split);
}

function sharesProblems(shares) {
  const isThreeNumbers = Array.isArray(shares) && shares.length === ORDERS.parts.length
    && shares.every(share => isNumber(share) && share > 0);
  if (isThreeNumbers) {
    const total = shares.reduce((sum, share) => sum + share, 0);
    if (Math.abs(total - 1) <= RUN_FILE.shares_tolerance) {
      return [];
    }
  }
  return [checkSentence('shares', {value: jsonOf(shares)})];
}

function splitObjectProblems(split) {
  const problems = [];
  if (split.floors !== null) {
    problems.push(...objectProblems('split.floors', split.floors, ORDERS.floors));
    if (problems.length === 0) {
      for (const key of ORDERS.floors) {
        problems.push(...wholeNumberProblems(`split.floors.${key}`, split.floors[key],
          LEAST['split.floors']));
      }
    }
  }
  if (split.rebalance !== null) {
    problems.push(...rebalanceProblems(split.rebalance));
  }
  if (split.cluster_strata !== null) {
    problems.push(...clusterStrataProblems(split.cluster_strata));
  }
  if (split.partition_map !== null) {
    problems.push(...partitionMapProblems(split.partition_map));
  }
  return problems;
}

function rebalanceProblems(rebalance) {
  const problems = objectProblems('split.rebalance', rebalance, ORDERS.rebalance);
  if (problems.length > 0) {
    return problems;
  }
  problems.push(...wholeNumberProblems('split.rebalance.max_draws', rebalance.max_draws,
    LEAST['split.rebalance.max_draws']));
  if (typeof rebalance.floors_met !== 'boolean') {
    problems.push(checkSentence('true_or_false',
      {label: 'split.rebalance.floors_met', value: jsonOf(rebalance.floors_met)}));
  }
  for (const key of ['max_abs_smd', 'max_share_gap']) {
    if (!(isNumber(rebalance[key]) && rebalance[key] > 0)) {
      problems.push(checkSentence('number_above_zero',
        {label: `split.rebalance.${key}`, value: jsonOf(rebalance[key])}));
    }
  }
  return problems;
}

function clusterStrataProblems(clusterStrata) {
  const problems = objectProblems('split.cluster_strata', clusterStrata,
    ORDERS.cluster_strata);
  if (problems.length > 0) {
    return problems;
  }
  problems.push(...wholeNumberProblems('split.cluster_strata.k', clusterStrata.k,
    LEAST['split.cluster_strata.k']));
  problems.push(...namesProblems('split.cluster_strata.predictors', clusterStrata.predictors,
    EXAMPLES['split.cluster_strata.predictors']));
  if (problems.length === 0 && clusterStrata.predictors.length === 0) {
    problems.push(checkSentence('no_cluster_predictor'));
  }
  return problems;
}

function partitionMapProblems(partitionMap) {
  const problems = objectProblems('split.partition_map', partitionMap, ORDERS.parts);
  if (problems.length > 0) {
    return problems;
  }
  for (const part of ORDERS.parts) {
    problems.push(...namesProblems(`split.partition_map.${part}`, partitionMap[part],
      EXAMPLES['split.partition_map']));
    if (problems.length === 0 && partitionMap[part].length === 0) {
      problems.push(checkSentence('part_without_values', {part}));
    }
  }
  if (problems.length > 0) {
    return problems;
  }
  const everyValue = ORDERS.parts.flatMap(part => partitionMap[part]);
  return repeated(everyValue).map(value => checkSentence('value_in_two_parts', {value}));
}

function splitMethodProblems(split) {
  const method = split.method;
  const problems = [];
  if (ALLOWED_VALUES.time_split_methods.includes(method) && split.date_column === null) {
    problems.push(checkSentence('needs_date_column', {method}));
  }
  const hasUnitKeyOrDate = split.unit_key !== null || split.date_column !== null;
  if (method === 'stratified_random' && hasUnitKeyOrDate) {
    problems.push(checkSentence('stratified_random'));
  }
  const hasPartition = split.partition_column !== null && split.partition_map !== null;
  if (method === 'column' && !hasPartition) {
    problems.push(checkSentence('column_needs_partition'));
  }
  const hasAnyPartition = split.partition_column !== null || split.partition_map !== null;
  if (method !== 'column' && hasAnyPartition) {
    problems.push(checkSentence('partition_only_for_column', {method}));
  }
  if (split.hold_out_units && split.unit_key === null) {
    problems.push(checkSentence('hold_out_needs_unit_key'));
  }
  return problems;
}

const WINNER_SHARES = ['winner_min_first_share', 'winner_max_lead_share',
  'winner_small_bin_share'];
const WINNER_THRESHOLDS = [...WINNER_SHARES, 'winner_min_distinct'];

function suiteProblems(suite) {
  const problems = objectProblems('suite', suite, ORDERS.section_keys.suite);
  if (problems.length > 0) {
    return problems;
  }
  problems.push(...namesProblems('suite.add', suite.add, EXAMPLES['suite.add']),
    ...onlyProblems(suite.only), ...settingsProblems(suite.settings));
  for (const key of WINNER_SHARES) {
    if (!isNumber(suite[key])) {
      problems.push(checkSentence('winner_threshold_number', {
        label: `suite.${key}`, value: jsonOf(suite[key])
      }));
    }
  }
  for (const key of ['leaderboard', 'winner_min_distinct']) {
    problems.push(...wholeNumberProblems(`suite.${key}`, suite[key], LEAST[`suite.${key}`]));
  }
  return [...problems, ...searchProblems(suite)];
}

function searchProblems(suite) {
  const problems = oneOfProblems('suite.search', suite.search, ALLOWED_VALUES.search);
  problems.push(...oneOfProblems('suite.rounds', suite.rounds, ALLOWED_VALUES.rounds));
  problems.push(...pinProblems(suite.pin));
  if (suite.budget !== null && !isBudget(suite.budget)) {
    problems.push(checkSentence('budget_minutes', {value: jsonOf(suite.budget)}));
  }
  if (suite.fit_weights !== null) {
    problems.push(...oneOfProblems('suite.fit_weights', suite.fit_weights,
      ALLOWED_VALUES.fit_weights));
  }
  for (const key of ['interactions', 'interaction_models']) {
    if (!isWholeNumber(suite[key])) {
      problems.push(checkSentence('whole_number_type', {label: `suite.${key}`,
        value: jsonOf(suite[key])}));
    }
  }
  if (!isNumber(suite.coverage)) {
    problems.push(checkSentence('number', {label: 'suite.coverage',
      value: jsonOf(suite.coverage)}));
  }
  if (!isText(suite.routing)) {
    problems.push(checkSentence('routing', {value: jsonOf(suite.routing)}));
  }
  if (Array.isArray(suite.add)) {
    for (const name of suite.add.filter(isText)) {
      problems.push(...suiteAddNameProblems(name));
    }
  }
  return problems;
}

function matchesRunFilePattern(value, key) {
  const matched = new RegExp(`^(?:${RUN_FILE[key]})$`).exec(value);
  return matched !== null && matched[0] === value;
}

function isBudget(value) {
  if (typeof value !== 'string' || !matchesRunFilePattern(value, 'budget_pattern')) {
    return false;
  }
  const minutes = Number(value.split(' ')[0]);
  return Number.isFinite(minutes) && minutes > 0;
}

function pinProblems(pin) {
  if (!isObject(pin)) {
    return [checkSentence('needs_object', {label: 'suite.pin', keys: 'model names',
      value: jsonOf(pin)})];
  }
  const stages = Object.keys(ALLOWED_VALUES.pin);
  const problems = [];
  for (const [model, settings] of Object.entries(pin)) {
    const label = `suite.pin.${model}`;
    if (!ALLOWED_VALUES.models.includes(model)) {
      problems.push(checkSentence('not_a_model', {label, name: model,
        models: listed(ALLOWED_VALUES.models, 'and')}));
      continue;
    }
    const found = objectProblems(label, settings, stages, stages);
    problems.push(...found);
    if (found.length === 0) {
      problems.push(...pinChoiceProblems(label, model, settings));
    }
  }
  return problems;
}

function pinChoiceProblems(label, model, settings) {
  const problems = [];
  const byModel = ALLOWED_VALUES.pin_by_model;
  const ownChoices = hasKey(byModel, model) ? byModel[model] : {};
  for (const [stage, value] of Object.entries(settings)) {
    const own = hasKey(ownChoices, stage) ? ownChoices[stage] : [];
    const allowed = [...ALLOWED_VALUES.pin[stage], ...own];
    if (allowed.includes(value)) continue;
    if (stage === 'preparation' && !hasKey(ownChoices, stage)) {
      const able = Object.keys(byModel).filter(name => hasKey(byModel[name], stage));
      problems.push(checkSentence('pin_preparation', {label: `${label}.${stage}`, model,
        models: listed(able, 'and'), value: jsonOf(value)}));
    } else {
      const choices = joinedAsList(allowed.map(choice => jsonOf(choice)), 'or');
      problems.push(checkSentence('pin_choice', {label: `${label}.${stage}`, choices,
        value: jsonOf(value)}));
    }
  }
  return problems;
}

function suiteAddNameProblems(name) {
  const [technique, ...parts] = name.split(':');
  const argument = parts.join(':');
  const models = ALLOWED_VALUES.models;
  const runRules = ALLOWED_VALUES.run_rules;
  const techniques = ALLOWED_VALUES.named_techniques;
  const forms = ALLOWED_VALUES.suite_add_arguments;
  if (models.includes(name) || runRules.includes(name) || techniques.includes(name)) {
    return [];
  }
  if (techniques.includes(technique)) {
    return [checkSentence('named_technique_no_argument', {name: jsonOf(name),
      technique: jsonOf(technique)})];
  }
  if (technique === 'without_years') {
    return matchesRunFilePattern(argument, 'years_pattern')
      ? [] : [checkSentence('named_years', {name: jsonOf(name)})];
  }
  if (technique === 'learning_curve') {
    return models.includes(argument) ? [] : [checkSentence('learning_curve_model',
      {name: jsonOf(name), models: listed(models, 'and')})];
  }
  if (hasKey(forms, technique) && takesSuiteArguments(parts, forms[technique])) {
    return [];
  }
  const requests = ['without_years:<years>', 'learning_curve:<model>'];
  for (const [request, form] of Object.entries(forms)) {
    let example = request + form.columns.map(column => `:<${column}>`).join('');
    if (hasKey(form, 'number')) {
      example += `:<${form.number}>`;
    }
    example += (form.limits ?? []).map(limit => `:<${limit}>`).join('');
    if (hasKey(form, 'optional_number')) {
      example += `[:<${form.optional_number}>]`;
    }
    if (hasKey(form, 'option')) {
      example += `[:${form.option}]`;
    }
    requests.push(example);
  }
  return [checkSentence('suite_add_name', {name: jsonOf(name), models: listed(models, 'or'),
    run_rules: listed(runRules, 'or'), techniques: listed(techniques, 'or'),
    requests: listed(requests, 'or')})];
}

function takesSuiteArguments(parts, form) {
  const count = form.columns.length;
  if (parts.length < count || !parts.slice(0, count).every(isText)) {
    return false;
  }
  const rest = parts.slice(count);
  if (hasKey(form, 'number')) {
    return rest.length === 1 && isSuiteNumberText(rest[0]);
  }
  if (hasKey(form, 'limits')) {
    const limits = rest.slice(0, 2);
    const extra = rest.slice(2);
    return limits.length === 2 && !(limits[0] === '' && limits[1] === '')
      && limits.every(limit => limit === '' || isSuiteNumberText(limit))
      && extra.length <= 1 && extra.every(isSuiteNumberText);
  }
  return rest.length === 0 || (rest.length === 1 && rest[0] === form.option);
}

// The finite decimal spellings Python's float() reads, including grouped and Unicode digits.
function isSuiteNumberText(text) {
  const normalized = text.trim().replace(/[^\x00-\x7f]/gu, character => {
    if (!/\p{Nd}/u.test(character)) {
      return character;
    }
    const point = character.codePointAt(0);
    let start = point;
    while (/\p{Nd}/u.test(String.fromCodePoint(start - 1))) {
      start -= 1;
    }
    return String((point - start) % 10);
  });
  const digits = '[0-9](?:_?[0-9])*';
  const decimal = new RegExp(`^[+-]?(?:${digits}(?:\\.(?:${digits})?)?|\\.${digits})`
    + `(?:[eE][+-]?${digits})?$`);
  return decimal.test(normalized) && Number.isFinite(Number(normalized.replaceAll('_', '')));
}

function onlyProblems(only) {
  if (only === null || only === 'best') {
    return [];
  }
  if (!Array.isArray(only)) {
    return [checkSentence('only', {value: jsonOf(only)})];
  }
  const problems = namesProblems('suite.only', only, EXAMPLES['suite.only']);
  if (problems.length > 0) {
    return problems;
  }
  if (only.length === 0) {
    return [checkSentence('only_names_none')];
  }
  const models = listed(ALLOWED_VALUES.models, 'and');
  return only.filter(name => !ALLOWED_VALUES.models.includes(name)).map(
    name => checkSentence('not_a_model', {label: 'suite.only', name, models}));
}

function settingsProblems(settings) {
  if (!isObject(settings)) {
    return [checkSentence('settings', {value: jsonOf(settings)})];
  }
  const problems = [];
  for (const [model, values] of Object.entries(settings)) {
    const label = `suite.settings.${model}`;
    if (model === LIBRARY.sample_rows) {
      problems.push(...settingKindProblems(label, settingWithRangeOf(model, model), values));
      continue;
    }
    if (!isObject(values)) {
      problems.push(checkSentence('model_settings', {label, value: jsonOf(values)}));
      continue;
    }
    if (!hasKey(LIBRARY.settings, model)) {
      problems.push(noSettingsProblem(label, model));
      continue;
    }
    for (const [setting, value] of Object.entries(values)) {
      const isSetting = typeof value === 'string' || typeof value === 'boolean'
        || isNumber(value);
      if (!isSetting) {
        problems.push(checkSentence('setting_value',
          {label: `${label}.${setting}`, value: jsonOf(value)}));
      } else if (!hasKey(LIBRARY.settings[model], setting)) {
        const names = listed(Object.keys(LIBRARY.settings[model]), 'and');
        problems.push(`${label}.${setting}: "${setting}" isn't a setting of "${model}"; its `
          + `settings are ${names}.`);
      } else {
        problems.push(...settingKindProblems(`${label}.${setting}`,
          settingWithRangeOf(model, setting), value));
      }
    }
  }
  return problems;
}

// The vetted setting `name` of `model` (`sample_rows` for the shared sample limit),
// with its range in words (`range`): "0.01 to 100", or the words of a range the
// data sets.
function settingWithRangeOf(model, name) {
  const setting = LIBRARY.settings[model][name];
  const fromData = LIBRARY.ranges_from_data[model] ?? {};
  if (hasKey(fromData, name)) {
    return {...setting, range: fromData[name]};
  }
  return {...setting, range: `${numberText(setting.low)} to ${numberText(setting.high)}`};
}

// Why `model` can't be given settings: it isn't a model, or it has none.
function noSettingsProblem(label, model) {
  const withSettings = listed(Object.keys(LIBRARY.settings).filter(
    name => name !== LIBRARY.sample_rows), 'and');
  let whose = `"${model}" isn't a model`;
  if (modelRow(model) !== undefined) {
    whose = `"${model}" has no settings to change`;
  }
  return `${label}: ${whose}. The models with settings are ${withSettings}; `
    + `"${LIBRARY.sample_rows}", written beside them, sets an upper limit on Training rows `
    + 'for sampled fits.';
}

// Why `value` isn't of the kind `setting` takes: a whole number, a number, or its default's
// text or a number; never true or false.
function settingKindProblems(label, setting, value) {
  let kind = 'a number';
  if (setting.whole_number) {
    if (isWholeNumber(value)) {
      return [];
    }
    kind = 'a whole number';
  } else if (typeof setting.default === 'string') {
    if (value === setting.default || isNumber(value)) {
      return [];
    }
    kind = `${valueText(setting.default)} or a number`;
  } else if (isNumber(value)) {
    return [];
  }
  return [`${label}: needs ${kind}, not ${jsonOf(value)}. Its default is `
    + `${valueText(setting.default)}; its range is ${setting.range}.`];
}

// A setting's value as a sentence writes it: a number as numberText writes it, text in quotes.
function valueText(value) {
  if (typeof value === 'string') {
    return `"${value}"`;
  }
  return numberText(value);
}

// The row of the Model library named `name`, or undefined where none is.
function modelRow(name) {
  return MODEL_ROWS.find(row => row.name === name);
}

// The models a run may fit, from suite.add (`add`) and suite.only (`only`), in the Model
// library's order, as run_file.models_fitted_by gives them: where `only` lists models, those
// and the models added; otherwise every always-run and proposed model and the models added.
// Never an out model.
function modelsFittedBy(add, only) {
  const named = new Set(add);
  if (Array.isArray(only)) {
    only.forEach(name => named.add(name));
  } else {
    MODEL_ROWS.filter(row => row.tier === TIERS.always_run || row.tier === TIERS.proposed)
      .forEach(row => named.add(row.name));
  }
  return MODEL_ROWS.filter(row => named.has(row.name) && row.tier !== TIERS.out).map(
    row => row.name);
}

// A warning for each setting of the valid `suite` outside its range, naming the range and
// what it trades, and for each model it sets that this run doesn't fit.
function settingsWarnings(suite) {
  const fitted = modelsFittedBy(suite.add, suite.only);
  const warnings = [];
  for (const [model, values] of Object.entries(suite.settings)) {
    const label = `suite.settings.${model}`;
    if (model === LIBRARY.sample_rows) {
      warnings.push(...settingRangeWarnings(label, settingWithRangeOf(model, model), values));
      continue;
    }
    if (!fitted.includes(model)) {
      let leavesOut = `"${model}" runs only where suite.add or suite.only names it`;
      if (Array.isArray(suite.only)) {
        leavesOut = `suite.only leaves "${model}" out of this run`;
      }
      warnings.push(`${label}: ${leavesOut}, so its settings change nothing; name it there `
        + 'to fit it, or take its settings out.');
    }
    for (const [setting, value] of Object.entries(values)) {
      warnings.push(...settingRangeWarnings(`${label}.${setting}`,
        settingWithRangeOf(model, setting), value));
    }
  }
  return warnings;
}

// The warning for a value of `setting` outside its fixed range, naming the range and what a
// larger or smaller value trades; none inside it, for text, or for a range the data sets.
function settingRangeWarnings(label, setting, value) {
  if (setting.low === null || typeof value === 'string'
      || (setting.low <= value && value <= setting.high)) {
    return [];
  }
  const use = label === 'suite.settings.approximate_kernel_svm.components'
    ? checkSentence('kernel_column_warning') : 'The run uses it as written.';
  return [`${label}: ${numberText(value)} is outside ${setting.range}, the range `
    + `it runs best in: ${setting.trades}. ${use}`];
}

function combinationsProblems(combinations) {
  const problems = itemsProblems('combinations', combinations, EXAMPLES.combinations);
  if (problems.length > 0) {
    return problems;
  }
  combinations.forEach((combination, index) => {
    problems.push(...combinationProblems(`combinations item ${index + 1}`, combination));
  });
  problems.push(...repeated(valuesUnder('name', combinations)).map(
    name => checkSentence('combination_named_twice', {name})));
  return problems;
}

function combinationProblems(label, combination) {
  const problems = objectProblems(label, combination, ORDERS.combination, ['parameters']);
  if (problems.length > 0) {
    return problems;
  }
  if (!isText(combination.name)) {
    problems.push(checkSentence('combination_name', {label}));
  }
  problems.push(...oneOfProblems(`${label}.operation`, combination.operation,
    ALLOWED_VALUES.operations));
  problems.push(...namesProblems(`${label}.columns`, combination.columns,
    EXAMPLES['combinations.columns']));
  if (problems.length > 0) {
    return problems;
  }
  const operation = combination.operation;
  const count = combination.columns.length;
  const takesTwo = ALLOWED_VALUES.two_column_operations.includes(operation);
  if (takesTwo && count !== 2) {
    problems.push(checkSentence('two_columns_exactly', {label, operation, count}));
  }
  if (!takesTwo && operation !== 'fitted tree rule' && count < 2) {
    problems.push(checkSentence('two_columns_or_more', {label, operation, count}));
  }
  problems.push(...interactionParameterProblems(label, combination));
  return problems;
}

function interactionParameterProblems(label, combination) {
  const parameters = hasKey(combination, 'parameters') ? combination.parameters : {};
  const keys = ['target', 'decision_id'];
  const operation = combination.operation;
  if (operation === 'centered product') keys.push('centers');
  if (operation === 'fitted tree rule') keys.push('conditions', 'use_prepared_inputs');
  if (operation === 'ratio') keys.push('positive_training');
  // A slope or a deviation is of its first column alone. The second is the category.
  let numbers = [];
  if (operation === 'centered product') numbers = combination.columns;
  if (['slope by level', 'deviation from group'].includes(operation)) {
    numbers = combination.columns.slice(0, 1);
  }
  if (numbers.length) keys.push('straightened');
  const problems = objectProblems(label + '.parameters', parameters, keys, keys);
  if (problems.length) return problems;
  const textKeys = ['target', 'decision_id'];
  if (textKeys.some(key => hasKey(parameters, key) && !isText(parameters[key]))) {
    problems.push(checkSentence('interaction_parameter_operation', {label}));
  }
  const positive = parameters.positive_training;
  if (hasKey(parameters, 'positive_training') && typeof positive !== 'boolean') {
    problems.push(checkSentence('interaction_parameter_operation', {label}));
  }
  if (operation === 'centered product') {
    const centers = parameters.centers;
    if (!Array.isArray(centers) || centers.length !== 2 || !centers.every(isNumber)) {
      problems.push(checkSentence('interaction_centers', {label}));
    }
  }
  if (operation === 'fitted tree rule') {
    problems.push(...fittedRuleProblems(label, combination.columns, parameters));
  }
  if (hasKey(parameters, 'straightened') && !arePowers(parameters.straightened, numbers)) {
    problems.push(checkSentence('interaction_straightened', {label}));
  }
  return problems;
}

// Whether `powers` gives one or more of the columns `numbers` a power transform.
function arePowers(powers, numbers) {
  const keys = ORDERS.interaction_power;
  return isObject(powers) && Object.keys(powers).length > 0
    && Object.entries(powers).every(([name, power]) => numbers.includes(name)
      && isObject(power) && Object.keys(power).length === keys.length
      && keys.every(key => hasKey(power, key))
      && ['box_cox', 'yeo_johnson'].includes(power.transform) && isNumber(power.lambda));
}

function fittedRuleProblems(label, keys, parameters) {
  const conditions = parameters.conditions;
  if (!Array.isArray(conditions) || conditions.length < 1 || conditions.length > 2
      || !conditions.every(isObject)) {
    return [checkSentence('interaction_conditions', {label})];
  }
  const names = conditions.map(condition => condition.column);
  if (!names.every(isText) || !names.every(name => keys.includes(name))
      || !keys.every(key => names.includes(key))) {
    return [checkSentence('interaction_conditions', {label})];
  }
  if (typeof parameters.use_prepared_inputs !== 'boolean' || !conditions.every(isRuleBranch)) {
    return [checkSentence('interaction_branch', {label})];
  }
  return [];
}

function isRuleBranch(condition) {
  const required = ORDERS.interaction_condition.filter(key => key !== 'category_levels');
  const keys = Object.keys(condition).filter(key => key !== 'category_levels');
  if (keys.length !== required.length || !required.every(key => hasKey(condition, key))) {
    return false;
  }
  const {left, missing_left, threshold, left_codes, known_codes} = condition;
  if (typeof left !== 'boolean' || typeof missing_left !== 'boolean') return false;
  if (!Array.isArray(left_codes) || !Array.isArray(known_codes)) return false;
  if (![...left_codes, ...known_codes].every(code => Number.isSafeInteger(code) && code >= 0)) {
    return false;
  }
  if (threshold === null) {
    const hasKnownCodes = known_codes.length
      && left_codes.every(code => known_codes.includes(code));
    if (!hasKnownCodes) return false;
    if (hasKey(condition, 'category_levels')) {
      const levels = condition.category_levels;
      return Array.isArray(levels) && levels.every(name => typeof name === 'string')
        && new Set(levels).size === levels.length && Math.max(...known_codes) < levels.length;
    }
    return true;
  }
  return isNumber(threshold) && left_codes.length === 0 && known_codes.length === 0
    && !hasKey(condition, 'category_levels');
}

function orderedCombination(combination) {
  const ordered = keysInOrder(combination, ORDERS.combination);
  if (hasKey(ordered, 'parameters')) {
    ordered.parameters = keysInOrder(ordered.parameters, ORDERS.interaction_parameters);
    if (hasKey(ordered.parameters, 'conditions')) {
      ordered.parameters.conditions = ordered.parameters.conditions.map(
        condition => keysInOrder(condition, ORDERS.interaction_condition));
    }
    if (hasKey(ordered.parameters, 'straightened')) {
      const powers = keysInOrder(ordered.parameters.straightened, ordered.columns);
      ordered.parameters.straightened = Object.fromEntries(Object.entries(powers).map(
        ([name, power]) => [name, keysInOrder(power, ORDERS.interaction_power)]));
    }
  }
  return ordered;
}

function effectsProblems(effects) {
  const problems = objectProblems('effects', effects, ORDERS.section_keys.effects);
  if (problems.length > 0) {
    return problems;
  }
  problems.push(...nameOrNullProblems('effects.outcome_time_column',
    effects.outcome_time_column));
  problems.push(...wholeNumberProblems('effects.follow_up_days', effects.follow_up_days,
    LEAST['effects.follow_up_days'], true));
  problems.push(...wholeNumberProblems('effects.keyless_lag_days', effects.keyless_lag_days,
    LEAST['effects.keyless_lag_days']));
  const limit = effects.search_time_limit_minutes;
  if (!(isNumber(limit) && limit > 0)) {
    problems.push(checkSentence('search_time_limit', {value: jsonOf(limit)}));
  }
  return [...problems, ...whatIfProblems(effects.what_if)];
}

function whatIfProblems(questions) {
  const label = 'effects.what_if';
  const problems = itemsProblems(label, questions, EXAMPLES[label]);
  if (problems.length > 0) {
    return problems;
  }
  questions.forEach((question, index) => {
    const item = `${label} item ${index + 1}`;
    const found = objectProblems(item, question, ORDERS.what_if);
    if (found.length === 0) {
      if (!isText(question.node)) {
        found.push(checkSentence('what_if_node', {label: item, value: jsonOf(question.node)}));
      }
      if (!(isNumber(question.value) || isText(question.value))) {
        found.push(checkSentence('what_if_value',
          {label: item, value: jsonOf(question.value)}));
      }
    }
    problems.push(...found);
  });
  return problems;
}

function periodsProblems(periods) {
  const problems = objectProblems('periods', periods, ORDERS.section_keys.periods);
  if (problems.length > 0) {
    return problems;
  }
  return oneOfProblems('periods.grain', periods.grain, ALLOWED_VALUES.grains);
}

function experimentProblems(experiment) {
  const problems = objectProblems('experiment', experiment,
    ORDERS.section_keys.experiment);
  if (problems.length > 0) {
    return problems;
  }
  for (const key of ['factors', 'balance_columns']) {
    const label = `experiment.${key}`;
    problems.push(...namesProblems(label, experiment[key], EXAMPLES[label]));
  }
  const shares = experiment.planned_shares;
  if (shares !== null && !(isObject(shares) && Object.values(shares).every(isNumber))) {
    problems.push(checkSentence('planned_shares', {value: jsonOf(shares)}));
  }
  for (const key of ['randomized_by', 'compliance']) {
    problems.push(...nameOrNullProblems(`experiment.${key}`, experiment[key]));
  }
  const threeWay = experiment.three_way;
  if (!(Array.isArray(threeWay) && threeWay.every(
    item => Array.isArray(item) && item.length === 3 && item.every(isText)))) {
    problems.push(checkSentence('three_way', {value: jsonOf(threeWay)}));
  }
  return problems;
}

function forecastProblems(forecast) {
  const problems = objectProblems('forecast', forecast, ORDERS.section_keys.forecast);
  if (problems.length > 0) {
    return problems;
  }
  for (const key of ['date', 'group']) {
    problems.push(...nameOrNullProblems(`forecast.${key}`, forecast[key]));
  }
  const label = 'forecast.measures';
  const found = itemsProblems(label, forecast.measures, EXAMPLES[label]);
  if (found.length === 0) {
    forecast.measures.forEach((measure, index) => {
      const item = `${label} item ${index + 1}`;
      const checked = objectProblems(item, measure, ORDERS.forecast_measure);
      if (checked.length === 0) {
        checked.push(...columnNameProblems(`${item}.measure`, measure.measure));
        checked.push(...oneOfProblems(`${item}.how`, measure.how,
          ALLOWED_VALUES.forecast_how));
      }
      found.push(...checked);
    });
  }
  problems.push(...found);
  return [...problems, ...wholeNumberProblems('forecast.horizon', forecast.horizon,
    LEAST['forecast.horizon'])];
}

function cleaningScriptsProblems(cleaningScripts) {
  const problems = namesProblems('cleaning_scripts', cleaningScripts,
    EXAMPLES.cleaning_scripts);
  if (problems.length > 0) {
    return problems;
  }
  const scriptName = new RegExp(`^(?:${RUN_FILE.cleaning_script_name})$`);
  const sources = [];
  for (const name of cleaningScripts) {
    const matched = scriptName.exec(name);
    if (matched === null) {
      problems.push(checkSentence('not_a_cleaning_script', {name}));
    } else {
      sources.push(matched[1]);
    }
  }
  problems.push(...repeated(sources).map(
    source => checkSentence('two_scripts_for_source', {source})));
  return problems;
}

function qualityRulesProblems(qualityRules) {
  const problems = itemsProblems('quality_rules', qualityRules, EXAMPLES.quality_rules);
  if (problems.length > 0) {
    return problems;
  }
  qualityRules.forEach((rule, index) => {
    const label = `quality_rules item ${index + 1}`;
    const found = objectProblems(label, rule, ORDERS.quality_rule);
    if (found.length === 0) {
      if (!isText(rule.rule)) {
        found.push(checkSentence('quality_rule', {label}));
      }
      found.push(...oneOfProblems(`${label}.if_failing`, rule.if_failing,
        ALLOWED_VALUES.if_failing));
    }
    problems.push(...found);
  });
  return problems;
}

function graphsProblems(graphs) {
  const problems = itemsProblems('graphs', graphs, EXAMPLES.graphs);
  if (problems.length > 0) {
    return problems;
  }
  graphs.forEach((request, index) => {
    problems.push(...graphRequestProblems(`graphs item ${index + 1}`, request));
  });
  return problems;
}

function graphRequestProblems(label, request) {
  const problems = objectProblems(label, request, ORDERS.graph_request);
  if (problems.length > 0) {
    return problems;
  }
  if (!isText(request.kind)) {
    problems.push(checkSentence('graph_kind', {label, value: jsonOf(request.kind)}));
  }
  for (const key of ['y', 'x', 'group']) {
    problems.push(...nameOrNullProblems(`${label}.${key}`, request[key]));
  }
  const table = request.table;
  if (!(table === null || (isText(table) && table.startsWith(DATA.patterns.table_prefix)))) {
    problems.push(checkSentence('graph_table', {label, value: jsonOf(table)}));
  }
  if (request.kind === ALLOWED_VALUES.model_graph_kind) {
    if (fittedGraphModelName(request.model) === null || !isText(request.y)
        || !isText(request.x) || request.group !== null || table !== null) {
      problems.push(checkSentence('graph_model_fields', {label}));
    }
  } else if (request.model !== null) {
    problems.push(checkSentence('graph_model_only', {label}));
  }
  return [...problems, ...graphPartsProblems(label, request.parts)];
}

function graphPartsProblems(label, parts) {
  const problems = namesProblems(`${label}.parts`, parts, EXAMPLES['graphs.parts']);
  if (problems.length > 0) {
    return problems;
  }
  if (parts.length === 0) {
    return [checkSentence('no_part', {label})];
  }
  if (parts.some(part => PARTS_NO_GRAPH_DRAWS.includes(part))) {
    return [checkSentence('confirmation_part', {label})];
  }
  return parts.flatMap(
    part => oneOfProblems(`${label}.parts`, part, ALLOWED_VALUES.graph_parts));
}

function compareWithProblems(compareWith) {
  if (compareWith === null || isText(compareWith)) {
    return [];
  }
  return [checkSentence('compare_with', {value: jsonOf(compareWith)})];
}

function analysisProblems(analysis) {
  const problems = objectProblems('analysis', analysis, ORDERS.section_keys.analysis);
  if (problems.length > 0) {
    return problems;
  }
  for (const key of ['explore', 'describe']) {
    problems.push(...oneOfProblems(`analysis.${key}`, analysis[key], ALLOWED_VALUES[key]));
  }
  if (typeof analysis.compare_preparation !== 'boolean') {
    problems.push(checkSentence('true_or_false',
      {label: 'analysis.compare_preparation', value: jsonOf(analysis.compare_preparation)}));
  }
  return problems;
}

function reportProblems(report) {
  const problems = objectProblems('report', report, ORDERS.section_keys.report);
  if (problems.length > 0) {
    return problems;
  }
  for (const key of ['topics', 'export_topics']) {
    const topics = report[key];
    if (topics === null) {
      continue;
    }
    const label = `report.${key}`;
    const topicProblems = namesProblems(label, topics, EXAMPLES['report.topics']);
    problems.push(...topicProblems);
    if (topicProblems.length === 0) {
      for (const topic of topics) {
        problems.push(...oneOfProblems(label, topic, DATA.report_topics));
      }
    }
  }
  const bounds = RUN_FILE.report_bounds;
  const least = bounds.least_page_mib;
  const pageProblems = wholeNumberProblems(
    'report.preferred_page_mib', report.preferred_page_mib, least);
  pageProblems.push(...wholeNumberProblems(
    'report.warning_page_mib', report.warning_page_mib, least));
  problems.push(...pageProblems);
  if (pageProblems.length === 0 && report.warning_page_mib < report.preferred_page_mib) {
    problems.push(checkSentence('page_order'));
  }
  const share = report.memory_share;
  const above = bounds.memory_share_above;
  const most = bounds.most_memory_share;
  if (!(isNumber(share) && share > above && share <= most)) {
    problems.push(checkSentence('memory_share', {above, most}));
  }
  if (typeof report.reader_notes !== 'boolean') {
    problems.push(checkSentence('true_or_false',
      {label: 'report.reader_notes', value: jsonOf(report.reader_notes)}));
  }
  return problems;
}

function proposalsProblems(proposals) {
  const problems = itemsProblems('proposals', proposals, EXAMPLES.proposals);
  if (problems.length > 0) {
    return problems;
  }
  proposals.forEach((proposal, index) => {
    problems.push(...proposalProblems(`proposals item ${index + 1}`, proposal));
  });
  problems.push(...repeated(valuesUnder('id', proposals)).map(
    id => checkSentence('proposal_id_twice', {proposal_id: id})));
  return problems;
}

function proposalProblems(label, proposal) {
  const problems = objectProblems(label, proposal, ORDERS.proposal);
  if (problems.length > 0) {
    return problems;
  }
  if (typeof proposal.no_longer_made !== 'boolean') {
    problems.push(checkSentence('true_or_false',
      {label: `${label}.no_longer_made`, value: jsonOf(proposal.no_longer_made)}));
  }
  if (!isProposalId(proposal.id)) {
    problems.push(checkSentence('not_a_proposal_id',
      {label: `${label}.id`, value: jsonOf(proposal.id)}));
  }
  if (!isText(proposal.step)) {
    problems.push(checkSentence('step', {label}));
  }
  for (const key of ['columns', 'artifact_ids', 'refuse', 'warn']) {
    problems.push(...textsProblems(`${label}.${key}`, proposal[key]));
  }
  if (typeof proposal.evidence !== 'string') {
    problems.push(checkSentence('evidence', {label}));
  }
  if (!isObject(proposal.change)) {
    problems.push(checkSentence('change', {label}));
  } else {
    problems.push(...jsonValueProblems(`${label}.change`, proposal.change));
  }
  return problems;
}

function decisionsProblems(decisions) {
  if (!isObject(decisions)) {
    return [checkSentence('decisions_object', {value: jsonOf(decisions)})];
  }
  const problems = [];
  for (const [proposalId, decision] of Object.entries(decisions)) {
    if (!isProposalId(proposalId)) {
      problems.push(checkSentence('not_a_proposal_id',
        {label: 'decisions', value: jsonOf(proposalId)}));
    }
    problems.push(...decisionProblems(`decisions."${proposalId}"`, decision));
  }
  return problems;
}

function decisionProblems(label, decision) {
  const problems = objectProblems(label, decision, ORDERS.decision);
  if (problems.length > 0) {
    return problems;
  }
  problems.push(...oneOfProblems(`${label}.answer`, decision.answer, ALLOWED_VALUES.answers));
  if (typeof decision.reason !== 'string') {
    problems.push(checkSentence('reason', {label}));
  }
  if (!isDate(decision.date)) {
    problems.push(checkSentence('date', {label, value: jsonOf(decision.date)}));
  }
  for (const key of ['made_in_bulk', 'stale']) {
    if (typeof decision[key] !== 'boolean') {
      problems.push(checkSentence('true_or_false',
        {label: `${label}.${key}`, value: jsonOf(decision[key])}));
    }
  }
  const isChange = decision.answer === 'change';
  if (isChange && decision.new_value === null) {
    problems.push(checkSentence('change_needs_value', {label}));
  }
  if (!isChange && decision.new_value !== null) {
    problems.push(checkSentence('value_only_for_change', {label}));
  }
  problems.push(...jsonValueProblems(`${label}.new_value`, decision.new_value));
  return problems;
}
"""

# The edit: the Run file in its fixed order, its text and hash as run_file.py writes them,
# and the Decision an answer writes.
EDIT_SCRIPT = r"""
// --- The edit: the fixed order, the text, the hash, a Decision ------------------------

// A copy of `entry` holding `keys` (an optional one may be left out), in that order.
function keysInOrder(entry, keys) {
  return Object.fromEntries(keys.filter(key => hasKey(entry, key)).map(
    key => [key, entry[key]]));
}

// A valid `runFile` with its sections, and the keys of every object in them, in the fixed
// order, as run_file.py orders them, each key it gained later at its default where it has
// none. A Proposal's change, a Decision's new value, and the columns of columns.fills and the
// models of suite.settings keep the order they came in.
function inFixedOrder(runFile) {
  runFile = withLaterKeys(runFile);
  const ordered = Object.fromEntries(ORDERS.sections.map(section => {
    if (hasKey(ORDERS.section_keys, section)) {
      return [section, keysInOrder(runFile[section], ORDERS.section_keys[section])];
    }
    return [section, runFile[section]];
  }));
  const objective = ordered.objective;
  objective.targets = objective.targets.map(target => {
    const ordered = keysInOrder(target, ORDERS.target);
    if (isObject(ordered.target)) {
      ordered.target = keysInOrder(ordered.target,
        [...ORDERS.start_end, ...ORDERS.duration_event]);
    }
    return ordered;
  });
  objective.hypotheses = objective.hypotheses.map(
    hypothesis => keysInOrder(hypothesis, ORDERS.hypothesis));
  ordered.links.datasets = ordered.links.datasets.map(
    link => keysInOrder(link, ORDERS.link));
  ordered.columns.kinds = ordered.columns.kinds.map(kind => keysInOrder(kind, ORDERS.kind));
  ordered.columns.features = keysInOrder(ordered.columns.features, ORDERS.features);
  ordered.columns.locations = ordered.columns.locations.map(
    location => keysInOrder(location, ORDERS.location));
  ordered.columns.known_times = ordered.columns.known_times.map(
    known => keysInOrder(known, ORDERS.known_time));
  ordered.forecast.measures = ordered.forecast.measures.map(
    measure => keysInOrder(measure, ORDERS.forecast_measure));
  ordered.effects.what_if = ordered.effects.what_if.map(
    item => keysInOrder(item, ORDERS.what_if));
  const stages = Object.keys(ALLOWED_VALUES.pin);
  ordered.suite.pin = Object.fromEntries(Object.entries(ordered.suite.pin).map(
    ([model, choices]) => [model, keysInOrder(choices, stages)]));
  ordered.combinations = ordered.combinations.map(orderedCombination);
  ordered.quality_rules = ordered.quality_rules.map(
    rule => keysInOrder(rule, ORDERS.quality_rule));
  ordered.graphs = ordered.graphs.map(request => keysInOrder(request, ORDERS.graph_request));
  const splitObjects = {cluster_strata: ORDERS.cluster_strata, floors: ORDERS.floors,
    rebalance: ORDERS.rebalance, partition_map: ORDERS.parts};
  for (const [key, keys] of Object.entries(splitObjects)) {
    if (ordered.split[key] !== null) {
      ordered.split[key] = keysInOrder(ordered.split[key], keys);
    }
  }
  ordered.proposals = ordered.proposals.map(proposal => keysInOrder(proposal, ORDERS.proposal));
  ordered.decisions = Object.fromEntries(Object.entries(ordered.decisions).map(
    ([proposalId, decision]) => [proposalId, keysInOrder(decision, ORDERS.decision)]));
  return ordered;
}

// A valid `runFile`'s text, exactly as run_file.write_run_file writes it.
function runFileText(runFile) {
  return JSON.stringify(inFixedOrder(runFile), null, 2) + '\n';
}

// A key JavaScript's objects move first, whatever order it came in, is a whole number, such
// as a column named "2024" in columns.fills; Python keeps every key in its place. So the Run
// file the page hashes is read with each such key marked by KEPT_PLACE, which keeps it in its
// place, and the mark is taken out of the text hashed.
const KEPT_PLACE = '\uE000';
// A JSON string, and the colon after it where it is a key.
const JSON_STRING = /"((?:[^"\\]|\\.)*)"(\s*:)?/g;

// The JSON `text` read with each whole-number key marked, so every key keeps its place.
function parsedKeepingKeyOrder(text) {
  return JSON.parse(text.replace(JSON_STRING, (whole, inside, colon) => {
    if (colon !== undefined && /^[0-9]+$/.test(inside)) {
      return `"${KEPT_PLACE}${inside}"${colon}`;
    }
    return whole;
  }));
}

// JSON `text` written from values `parsedKeepingKeyOrder` read, its marks taken out.
function withoutKeptPlaceMarks(text) {
  return text.split(`"${KEPT_PLACE}`).join('"');
}

// The hash of a valid `runFile`, read by `parsedKeepingKeyOrder`, as run_file.hash_of
// computes it: the SHA-256 of its text as UTF-8, in hex.
function hashOf(runFile) {
  return sha256Hex(new TextEncoder().encode(withoutKeptPlaceMarks(runFileText(runFile))));
}

// SHA-256 (FIPS 180-4), written out here because a browser offers its own only to some
// pages, and may not to a page opened from a file. The first 32 bits of the fractional parts
// of the cube roots of the first 64 primes, and of the square roots of the first 8.
const SHA_256_ROUND_CONSTANTS = [
  0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4,
  0xab1c5ed5, 0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe,
  0x9bdc06a7, 0xc19bf174, 0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f,
  0x4a7484aa, 0x5cb0a9dc, 0x76f988da, 0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7,
  0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967, 0x27b70a85, 0x2e1b2138, 0x4d2c6dfc,
  0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b,
  0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070, 0x19a4c116,
  0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
  0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7,
  0xc67178f2,
];
const SHA_256_START = [0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f,
  0x9b05688c, 0x1f83d9ab, 0x5be0cd19];

// `word`, a 32-bit word, turned right by `bits`.
function rotated(word, bits) {
  return (word >>> bits) | (word << (32 - bits));
}

// The SHA-256 of `bytes`, a Uint8Array, in hex.
function sha256Hex(bytes) {
  // The message, a 1 bit, 0 bits to a whole number of 64-byte blocks less 8 bytes, and the
  // message's length in bits in those 8 bytes.
  const padded = new Uint8Array(Math.ceil((bytes.length + 9) / 64) * 64);
  padded.set(bytes);
  padded[bytes.length] = 0x80;
  const view = new DataView(padded.buffer);
  view.setUint32(padded.length - 8, Math.floor(bytes.length / 2 ** 29));
  view.setUint32(padded.length - 4, (bytes.length * 8) >>> 0);
  const hash = SHA_256_START.slice();
  const words = new Uint32Array(64);
  for (let block = 0; block < padded.length; block += 64) {
    for (let t = 0; t < 16; t += 1) {
      words[t] = view.getUint32(block + t * 4);
    }
    for (let t = 16; t < 64; t += 1) {
      const sigma0 = rotated(words[t - 15], 7) ^ rotated(words[t - 15], 18)
        ^ (words[t - 15] >>> 3);
      const sigma1 = rotated(words[t - 2], 17) ^ rotated(words[t - 2], 19)
        ^ (words[t - 2] >>> 10);
      words[t] = words[t - 16] + sigma0 + words[t - 7] + sigma1;
    }
    let [a, b, c, d, e, f, g, h] = hash;
    for (let t = 0; t < 64; t += 1) {
      // FIPS 180-4's Ch and Maj.
      const ch = (e & f) ^ (~e & g);
      const maj = (a & b) ^ (a & c) ^ (b & c);
      const sum1 = rotated(e, 6) ^ rotated(e, 11) ^ rotated(e, 25);
      const sum0 = rotated(a, 2) ^ rotated(a, 13) ^ rotated(a, 22);
      const first = (h + sum1 + ch + SHA_256_ROUND_CONSTANTS[t] + words[t]) >>> 0;
      const second = (sum0 + maj) >>> 0;
      h = g;
      g = f;
      f = e;
      e = (d + first) >>> 0;
      d = c;
      c = b;
      b = a;
      a = (first + second) >>> 0;
    }
    [a, b, c, d, e, f, g, h].forEach((word, index) => {
      hash[index] = (hash[index] + word) >>> 0;
    });
  }
  return hash.map(word => word.toString(16).padStart(8, '0')).join('');
}

// The text of run.edit.json: the hash of the Run file the Dashboard opened, and the whole
// proposed Run file, `runFile`, in the fixed order; and the Causal graphs `graphs` drawn in a
// run's take-away Dashboard, where there are any, each its file's values.
function editText(baseHash, runFile, graphs) {
  const edit = {base_hash: baseHash, run_file: inFixedOrder(runFile)};
  if (graphs.length > 0) {
    edit.causal_graphs = graphs.map(graphValuesOf);
  }
  return JSON.stringify(edit, null, 2) + '\n';
}

// The Decision an answer writes on `day`: "accept", "change" with `newValue`, or "reject",
// with `reason`. It is made in the Dashboard, so neither made in bulk nor stale.
function decisionOf(answer, newValue, reason, day) {
  let value = null;
  if (answer === 'change') {
    value = newValue;
  }
  return {answer: answer, reason: reason, date: day, new_value: value, made_in_bulk: false,
    stale: false};
}

// `original`, the Decision the Run file held, where `made` answers the same, with the same
// value and reason, and `original` isn't stale; otherwise `made`. So an answer changed and
// changed back keeps its first date.
function decisionToWrite(original, made) {
  if (original === null || original.stale) {
    return made;
  }
  const isSame = original.answer === made.answer && original.reason === made.reason
    && JSON.stringify(original.new_value) === JSON.stringify(made.new_value);
  if (isSame) {
    return original;
  }
  return made;
}

// Today, written as 2026-12-03, by this computer's clock.
function today() {
  const now = new Date();
  const month = String(now.getMonth() + 1).padStart(2, '0');
  const day = String(now.getDate()).padStart(2, '0');
  return `${now.getFullYear()}-${month}-${day}`;
}
"""

# The page: opening a Run file, drawing the panels, the list of problems, saving the edit.
PANELS_SCRIPT = r"""
// --- The page: opening, the panels, the problems, saving -------------------------------

// What is open: the Run file's name, the Run file as opened and as edited, the hash of the
// opened one, by Proposal id a new value that isn't JSON yet, and by the key a box edits what
// it holds that the Run file can't yet (a column named twice).
const current = {fileName: '', original: null, edited: null, baseHash: '',
  newValueProblems: {}, typingProblems: {}};
// Each kind of field a panel names, and the function that draws it.
const FIELD_ELEMENTS = {
  object: objectField, rows: rowsField, object_or_null: optionalObjectField,
  names_or_null: optionalNamesField, shares: sharesField, one_of: oneOfField,
  flag: flagField, names: namesField, notes: notesField, decisions: decisionsField,
  text: textField, text_or_left_out: optionalTextField, name_or_null: textField,
  number_or_left_out: optionalTextField, target: targetField,
  whole: textField, whole_or_null: textField, number: textField, pairs: pairsField,
  model_library: modelLibraryField, methods_to_add: methodsToAddField,
  library_settings: librarySettingsField, choices: choicesField,
  graph_requests: graphRequestsField, json: jsonField, budget: budgetField,
};
const NUMBER_TEXT = /^-?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][-+]?[0-9]+)?$/;
const ARTIFACT_ID = new RegExp(`^(?:${DATA.patterns.artifact_id})$`);
const RUN_FOLDER = new RegExp(`^(?:${DATA.patterns.run_folder})$`);
const ANSWER_WORDS = {'': 'No Decision yet (the run waits for one)', accept: 'Accept',
  change: 'Change it', reject: 'Reject'};
let idCount = 0;

function nextId() {
  idCount += 1;
  return `field-${idCount}`;
}

// `control` with its label, the Run file key it edits (`path`, as the check's sentences name
// it) and its help, in a block.
function labelled(field, control, path) {
  control.id = nextId();
  const label = make('label', {htmlFor: control.id, className: 'field-label'},
    [field.label, make('code', {className: 'path'}, [path])]);
  return make('div', {className: 'field'}, [label, ...helpFor(control, field.help), control]);
}

// A checkbox with its label after it, and its help.
function checkboxLabelled(checkbox, labelText, helpText) {
  checkbox.id = nextId();
  const label = make('label', {htmlFor: checkbox.id, className: 'field-label'},
    [' ' + labelText]);
  return make('div', {className: 'field check'},
    [checkbox, label, ...helpFor(checkbox, helpText)]);
}

// The help under a control, named as its description, or nothing where there is none.
function helpFor(control, helpText) {
  if (helpText === '') {
    return [];
  }
  const help = make('p', {className: 'help', id: nextId()}, [helpText]);
  control.setAttribute('aria-describedby', help.id);
  return [help];
}

// A group's legend: its label, and the Run file key it edits.
function legendOf(label, path) {
  return make('legend', {}, [label, make('code', {className: 'path'}, [path])]);
}

function fieldElement(holder, field, path) {
  return FIELD_ELEMENTS[field.kind](holder, field, path);
}

function shownText(value) {
  if (value === null) {
    return '';
  }
  return String(value);
}

// What the person typed in a one-line box, as the Run file holds it for a field of `kind`:
// text as typed; nothing (null) for an empty box where a field may be empty; a number where
// one was typed; and otherwise the text as typed, so the check says what the field needs.
function typedValue(text, kind) {
  const trimmed = text.trim();
  if (kind === 'text') {
    return text;
  }
  if (trimmed === '' && kind.endsWith('_or_null')) {
    return null;
  }
  if (kind === 'name_or_null' || !NUMBER_TEXT.test(trimmed)) {
    return text;
  }
  return Number(trimmed);
}

// The names in a box of one name per line, with empty lines left out.
function namesOf(text) {
  return text.split('\n').map(line => line.trim()).filter(line => line !== '');
}

function textField(holder, field, path) {
  const box = make('input', {type: 'text', value: shownText(holder[field.key])}, []);
  box.addEventListener('input', () => {
    holder[field.key] = typedValue(box.value, field.kind);
    refreshProblems();
  });
  return labelled(field, box, path);
}

// A one-line box for a key that may be left out, such as a Target's units: an empty box
// leaves the key out of the Run file.
function optionalTextField(holder, field, path) {
  let shown = '';
  if (hasKey(holder, field.key)) {
    shown = shownText(holder[field.key]);
  }
  const box = make('input', {type: 'text', value: shown}, []);
  box.addEventListener('input', () => {
    if (box.value.trim() === '') {
      delete holder[field.key];
    } else if (field.kind === 'number_or_left_out') {
      holder[field.key] = typedValue(box.value, 'number');
    } else {
      holder[field.key] = box.value;
    }
    refreshProblems();
  });
  return labelled(field, box, path);
}

// A one-line box for a Target: its column's name, or a time-to-event Target's columns as
// JSON in braces, such as {"duration": "days_open", "event": "churned"}.
function targetField(holder, field, path) {
  let shown = shownText(holder[field.key]);
  if (isObject(holder[field.key])) {
    shown = withoutKeptPlaceMarks(JSON.stringify(holder[field.key]));
  }
  const box = make('input', {type: 'text', value: shown}, []);
  box.addEventListener('input', () => {
    delete current.typingProblems[path];
    if (box.value.trim().startsWith('{')) {
      try {
        holder[field.key] = parsedKeepingKeyOrder(box.value);
      } catch {
        current.typingProblems[path] = `${path}: enter valid JSON, using the example above.`;
      }
    } else {
      holder[field.key] = box.value;
    }
    refreshProblems();
  });
  return labelled(field, box, path);
}

function notesField(holder, field, path) {
  const box = make('textarea', {rows: 2, value: holder[field.key]}, []);
  box.addEventListener('input', () => {
    holder[field.key] = box.value;
    refreshProblems();
  });
  return labelled(field, box, path);
}

// A small editable JSON value, with any typing error shown before the edit can be saved.
function jsonField(holder, field, path) {
  const shown = hasKey(holder, field.key)
    ? withoutKeptPlaceMarks(JSON.stringify(holder[field.key], null, 2)) : '';
  const box = make('textarea', {rows: 4, value: shown}, []);
  box.addEventListener('input', () => {
    delete current.typingProblems[path];
    try {
      if (field.optional && box.value.trim() === '') {
        delete holder[field.key];
      } else {
        holder[field.key] = parsedKeepingKeyOrder(box.value);
      }
    } catch {
      current.typingProblems[path] = `${path}: enter valid JSON, using the example above.`;
    }
    refreshProblems();
  });
  return labelled(field, box, path);
}

function budgetField(holder, field, path) {
  const box = make('input', {type: 'text', value: shownText(holder[field.key])}, []);
  const conversion = make('output', {className: 'help'}, []);
  const showConversion = () => {
    conversion.textContent = '';
    if (isBudget(holder[field.key])) {
      const hours = Number(holder[field.key].split(' ')[0]) / 60;
      const words = hours.toLocaleString('en', {maximumSignificantDigits: 4});
      conversion.textContent = ` (${words} ${hours === 1 ? 'hour' : 'hours'})`;
    }
  };
  box.addEventListener('input', () => {
    holder[field.key] = box.value.trim() === '' ? null : box.value.trim();
    showConversion();
    refreshProblems();
  });
  showConversion();
  const block = labelled(field, box, path);
  conversion.htmlFor = box.id;
  block.append(conversion);
  return block;
}

function namesField(holder, field, path) {
  const box = make('textarea', {rows: 3, value: holder[field.key].join('\n')}, []);
  box.addEventListener('input', () => {
    holder[field.key] = namesOf(box.value);
    refreshProblems();
  });
  return labelled(field, box, path);
}

function oneOfField(holder, field, path) {
  const options = ALLOWED_VALUES[field.allowed].map(
    value => make('option', {value: value, textContent: value}, []));
  const box = make('select', {}, options);
  if (field.nullable) {
    box.prepend(make('option', {value: '', textContent: 'None'}, []));
  }
  box.value = holder[field.key] ?? '';
  box.addEventListener('change', () => {
    holder[field.key] = field.nullable && box.value === '' ? null : box.value;
    refreshProblems();
  });
  return labelled(field, box, path);
}

function flagField(holder, field, path) {
  const box = make('input', {type: 'checkbox', checked: holder[field.key]}, []);
  box.addEventListener('change', () => {
    holder[field.key] = box.checked;
    refreshProblems();
  });
  return checkboxLabelled(box, `${field.label} (${path})`, field.help);
}

function sharesField(holder, field, path) {
  const boxes = ORDERS.parts.map((part, index) => {
    const box = make('input', {type: 'text', className: 'share',
      value: shownText(holder[field.key][index])}, []);
    box.addEventListener('input', () => {
      holder[field.key][index] = typedValue(box.value, 'number');
      refreshProblems();
    });
    const partName = part[0].toUpperCase() + part.slice(1);
    return make('label', {}, [partName, box]);
  });
  const legend = legendOf(field.label, path);
  return make('fieldset', {}, [legend, make('p', {className: 'help'}, [field.help]), ...boxes]);
}

// An object's fields, each but one that names the Workflows reading it and not this run's.
function objectField(holder, field, path) {
  const inner = holder[field.key];
  const shown = field.fields.filter(
    each => !hasKey(each, 'workflows') || each.workflows.includes(current.edited.workflow));
  return make('div', {}, shown.map(each => fieldElement(inner, each, `${path}.${each.key}`)));
}

// An object of names each with one of the allowed values, such as the columns' fills: a row
// for each, with a button that removes it, and a button that adds a new row. The object is
// written again from the rows, in their order, on every edit.
function pairsField(holder, field, path) {
  const pairs = Object.entries(holder[field.key]);
  const rows = make('div', {}, []);
  const add = make('button', {type: 'button', textContent: field.add_label}, []);
  const write = () => {
    holder[field.key] = Object.fromEntries(pairs);
    delete current.typingProblems[path];
    const twice = repeated(pairs.map(pair => pair[0]));
    if (twice.length > 0) {
      current.typingProblems[path] = `${path}: "${twice[0]}" is named more than once, and `
        + 'the Run file keeps only the last; name each once.';
    }
    refreshProblems();
  };
  const draw = () => {
    rows.replaceChildren(...pairs.map((pair, index) => {
      const name = make('input', {type: 'text', value: pair[0]}, []);
      name.addEventListener('input', () => {
        pair[0] = name.value;
        write();
      });
      const options = ALLOWED_VALUES[field.allowed].map(
        value => make('option', {value: value, textContent: value}, []));
      const choice = make('select', {}, options);
      choice.value = pair[1];
      choice.addEventListener('change', () => {
        pair[1] = choice.value;
        write();
      });
      const remove = make('button', {type: 'button', textContent: field.remove_label}, []);
      remove.addEventListener('click', () => {
        pairs.splice(index, 1);
        draw();
        write();
        add.focus();
      });
      return make('div', {className: 'row'}, [
        labelled({label: field.key_label, help: ''}, name, path),
        labelled({label: field.value_label, help: ''}, choice, path), remove]);
    }));
  };
  add.addEventListener('click', () => {
    pairs.push(['', field.new_value]);
    draw();
    write();
  });
  draw();
  const legend = legendOf(field.label, path);
  return make('fieldset', {}, [legend, make('p', {className: 'help'}, [field.help]), rows,
    add]);
}

// A list of some of the allowed values, such as the parts a graph draws: a box ticked for
// each, the list kept in the allowed values' order.
function choicesField(holder, field, path) {
  const allowed = ALLOWED_VALUES[field.allowed];
  const boxes = allowed.map(value => {
    const box = make('input', {type: 'checkbox', checked: holder[field.key].includes(value)},
      []);
    box.addEventListener('change', () => {
      holder[field.key] = allowed.filter((each, index) => boxes[index].checked);
      refreshProblems();
    });
    return box;
  });
  const labels = boxes.map(
    (box, index) => make('label', {className: 'answer'}, [box, ' ' + allowed[index]]));
  const legend = legendOf(field.label, path);
  return make('fieldset', {}, [legend, make('p', {className: 'help'}, [field.help]),
    ...labels]);
}

// An object that may be null, such as the Split's floors: a box ticked for the object, whose
// fields show under it; unticked, null. Ticked again, it shows what it held before.
function optionalObjectField(holder, field, path) {
  let objectBefore = holder[field.key];
  if (objectBefore === null) {
    objectBefore = structuredClone(field.new);
  }
  const toggle = make('input', {type: 'checkbox', checked: holder[field.key] !== null}, []);
  const contents = make('div', {}, []);
  const draw = () => {
    if (holder[field.key] === null) {
      contents.replaceChildren();
      return;
    }
    contents.replaceChildren(...field.fields.map(
      each => fieldElement(holder[field.key], each, `${path}.${each.key}`)));
  };
  toggle.addEventListener('change', () => {
    if (toggle.checked) {
      holder[field.key] = objectBefore;
    } else {
      objectBefore = holder[field.key];
      holder[field.key] = null;
    }
    draw();
    refreshProblems();
  });
  draw();
  const legend = legendOf(field.label, path);
  return make('fieldset', {}, [legend, checkboxLabelled(toggle, field.toggle_label,
    field.help), contents]);
}

// A list of names that may be null, such as the Split's strata: a box ticked for null,
// unticked for the list.
function optionalNamesField(holder, field, path) {
  let namesBefore = holder[field.key];
  if (namesBefore === null) {
    namesBefore = [];
  }
  const toggle = make('input', {type: 'checkbox', checked: holder[field.key] === null}, []);
  const contents = make('div', {}, []);
  const names = {key: field.key, label: field.names_label, help: field.names_help};
  const draw = () => {
    if (holder[field.key] === null) {
      contents.replaceChildren();
      return;
    }
    contents.replaceChildren(namesField(holder, names, path));
  };
  toggle.addEventListener('change', () => {
    if (toggle.checked) {
      namesBefore = holder[field.key];
      holder[field.key] = null;
    } else {
      holder[field.key] = namesBefore;
    }
    draw();
    refreshProblems();
  });
  draw();
  const legend = legendOf(field.label, path);
  return make('fieldset', {}, [legend, checkboxLabelled(toggle, field.toggle_label,
    field.help), contents]);
}

// A list of objects, such as the Targets: each row with its fields and a button that
// removes it, and a button that adds a new row.
function rowsField(holder, field, path) {
  const rows = make('div', {}, []);
  const add = make('button', {type: 'button', textContent: field.add_label}, []);
  const draw = () => {
    rows.replaceChildren(...holder[field.key].map((item, index) => {
      const rowPath = `${path} item ${index + 1}`;
      const remove = make('button', {type: 'button', textContent: field.remove_label}, []);
      remove.addEventListener('click', () => {
        holder[field.key].splice(index, 1);
        draw();
        refreshProblems();
        add.focus();
      });
      const name = make('p', {className: 'row-name'}, [rowPath]);
      const fields = field.fields.map(
        each => fieldElement(item, each, `${rowPath}.${each.key}`));
      return make('div', {className: 'row'}, [name, ...fields, remove]);
    }));
  };
  add.addEventListener('click', () => {
    holder[field.key].push(structuredClone(field.new));
    draw();
    refreshProblems();
  });
  draw();
  const legend = legendOf(field.label, path);
  const help = make('p', {className: 'help'}, [field.help]);
  return make('fieldset', {}, [legend, help, rows, add]);
}

// --- Proposals and Decisions --------------------------------------------------------------

function decisionsField(holder) {
  if (holder.proposals.length === 0) {
    return make('p', {className: 'help'}, ['No Proposals yet. As the run makes each one, it '
      + 'writes it here and waits for your Decision.']);
  }
  return make('div', {}, holder.proposals.map(
    (proposal, index) => proposalElement(holder.decisions, proposal, index)));
}

// One Proposal: what it would change, its evidence and Artifacts, its own checks, and the
// controls that answer it.
function proposalElement(decisions, proposal, index) {
  let original = null;
  if (hasKey(current.original.decisions, proposal.id)) {
    original = current.original.decisions[proposal.id];
  }
  let columns = 'none';
  if (proposal.columns.length > 0) {
    columns = proposal.columns.join(', ');
  }
  const parts = [
    make('h3', {}, [proposal.id]),
    make('p', {className: 'help'}, [`Made by the step ${proposal.step}. Columns: ${columns}.`]),
    make('p', {}, [proposal.evidence]),
    make('p', {}, ['What it would change, as the Toolbox writes it: ',
      make('code', {}, [jsonOf(proposal.change)])]),
    artifactsElement(proposal.artifact_ids),
    ...proposal.refuse.map(sentence => make('p', {className: 'check-line'},
      ['Refused, so it can\'t be accepted as it is: ' + sentence])),
    ...proposal.warn.map(sentence => make('p', {className: 'check-line'},
      ['Warning, so its Decision needs a reason: ' + sentence])),
  ];
  if (original !== null && original.stale) {
    parts.push(make('p', {className: 'stale'}, ['Asked again: this Proposal has changed '
      + `since it was answered "${original.answer}", so that Decision no longer counts. `
      + 'Answer it again.']));
  }
  if (proposal.step === GRAPH.search_step) {
    parts.push(foundGraphElement(proposal));
  }
  if (proposal.id.startsWith('interaction:')) {
    parts.push(make('p', {className: 'help'}, ['Accept to save the fitted recipe under '
      + 'Combination Predictors. Write a separate combination to use a different recipe.']));
  }
  parts.push(answerElement(decisions, proposal, original, index));
  return make('article', {className: 'proposal'}, parts);
}

// The button that draws the graph the search found in the Causal graph's panel, to save it.
function foundGraphElement(proposal) {
  const draw = make('button', {type: 'button', textContent: 'Draw this graph to save it'},
    []);
  draw.addEventListener('click', () => drawFoundGraph(proposal));
  return make('p', {className: 'help'}, ['To use the graph the search found, open the '
    + "Causal graphs in the Causal graph's panel first, so its Nodes keep their attached "
    + 'data, then draw it there and save it. Its notes are kept as the search wrote them: '
    + 'a later effects run knows a searched graph by them. ', draw]);
}

function artifactsElement(artifactIds) {
  if (artifactIds.length === 0) {
    return make('p', {className: 'help'}, ['No Artifact is named as its evidence.']);
  }
  const links = artifactIds.flatMap((artifactId, index) => {
    if (index === 0) {
      return [artifactLink(artifactId)];
    }
    return [', ', artifactLink(artifactId)];
  });
  const hint = make('span', {className: 'help'}, [' (each opens once the run\'s folder is '
    + 'named under "Open a Run file")']);
  return make('p', {}, ['Evidence in the Data packet: ', ...links, hint]);
}

// A link to the Artifact `artifactId`'s file in the run's Data packet, which opens once the
// run's folder is named. A graph opens as its picture, a table or a test result as its data.
function artifactLink(artifactId) {
  const match = ARTIFACT_ID.exec(artifactId);
  if (match === null) {
    return make('span', {}, [artifactId]);
  }
  const link = make('a', {className: 'artifact', target: '_blank', rel: 'noopener',
    textContent: artifactId}, []);
  const prefix = match.groups.prefix;
  link.dataset.packetPath = `${prefix}/`;
  if (hasKey(DATA.artifact_suffixes, prefix)) {
    link.dataset.packetPath = `${prefix}/${match.groups.name}${DATA.artifact_suffixes[prefix]}`;
  }
  return link;
}

// The controls that answer a Proposal, and what each answer writes in the decisions.
function answerElement(decisions, proposal, original, index) {
  const label = `decisions."${proposal.id}"`;
  let chosen = '';
  if (original !== null) {
    chosen = original.answer;
  }
  if (original !== null && original.stale) {
    chosen = null;
  }
  const answers = ALLOWED_VALUES.answers.filter(answer =>
    answer !== 'change' || !proposal.id.startsWith('interaction:'));
  const radios = ['', ...answers].map(answer => make('input', {type: 'radio',
    name: `answer-${index}`, value: answer, checked: answer === chosen,
    disabled: answer === 'accept' && proposal.refuse.length > 0}, []));
  const answerLabels = radios.map(radio => make('label', {className: 'answer'},
    [radio, ' ' + ANSWER_WORDS[radio.value]]));
  let startingValue = proposal.change;
  if (original !== null && original.answer === 'change') {
    startingValue = original.new_value;
  }
  const valueBox = make('textarea', {rows: 4,
    value: JSON.stringify(startingValue, null, 2)}, []);
  const valueField = labelled({label: 'The value to use instead', help: 'Written as JSON. It '
    + 'starts as the Proposal\'s own change: edit what should differ.'}, valueBox,
  `${label}.new_value`);
  valueField.hidden = chosen !== 'change';
  let startingReason = '';
  if (original !== null) {
    startingReason = original.reason;
  }
  const reasonBox = make('input', {type: 'text', value: startingReason}, []);
  const reasonField = labelled({label: 'Reason', help: 'Why you decided so, in your words.'},
    reasonBox, `${label}.reason`);
  const decide = () => {
    const checked = radios.find(radio => radio.checked);
    if (checked === undefined) {
      return;
    }
    valueField.hidden = checked.value !== 'change';
    writeDecision(decisions, proposal, original, checked.value, valueBox.value,
      reasonBox.value);
    refreshProblems();
  };
  for (const control of [...radios, valueBox, reasonBox]) {
    control.addEventListener('input', decide);
  }
  const legend = legendOf('Your Decision', `${label}.answer`);
  return make('div', {}, [make('fieldset', {}, [legend, ...answerLabels]), valueField,
    reasonField]);
}

// Write in `decisions` what `answer` to `proposal` says: no Decision for "", or the Decision
// made, or `original` itself where it answers the same.
function writeDecision(decisions, proposal, original, answer, valueText, reason) {
  delete current.newValueProblems[proposal.id];
  if (answer === '') {
    delete decisions[proposal.id];
    return;
  }
  let newValue = null;
  if (answer === 'change') {
    try {
      newValue = JSON.parse(valueText);
    } catch (error) {
      current.newValueProblems[proposal.id] = `decisions."${proposal.id}".new_value: isn't `
        + `JSON yet (${error.message}). Write the value as JSON, such as {"type": "date"}.`;
    }
  }
  decisions[proposal.id] = decisionToWrite(original, decisionOf(answer, newValue, reason,
    today()));
}

// The problems only the Dashboard checks: a new value that isn't JSON yet, a column whose
// fill is named twice, and an answer a Proposal's own checks don't allow: one that refuses
// can't be accepted, and one that warns needs a reason.
function dashboardProblems(runFile) {
  const problems = [...Object.values(current.newValueProblems),
    ...Object.values(current.typingProblems)];
  for (const proposal of runFile.proposals) {
    if (!hasKey(runFile.decisions, proposal.id)) {
      continue;
    }
    const decision = runFile.decisions[proposal.id];
    const label = `decisions."${proposal.id}"`;
    if (decision.answer === 'accept' && proposal.refuse.length > 0) {
      problems.push(`${label}.answer: this Proposal refuses (${proposal.refuse.join(' ')}), so `
        + 'it can\'t be accepted as it is; change it or reject it.');
    }
    if (proposal.warn.length > 0 && !isText(decision.reason)) {
      problems.push(`${label}.reason: this Proposal warns (${proposal.warn.join(' ')}), so `
        + 'its Decision needs a reason.');
    }
  }
  return problems;
}

// --- Opening, the problems, saving ---------------------------------------------------------

function showOpened(message, problems) {
  document.getElementById('open-message').textContent = message;
  document.getElementById('open-problems').replaceChildren(
    ...problems.map(problem => make('li', {}, [problem])));
}

function closeRunFile() {
  current.edited = null;
  document.getElementById('panels').replaceChildren();
  document.getElementById('save-panel').hidden = true;
  document.getElementById('plan-panel').hidden = true;
}

// Open the Run file the file `fileName` holds as `text`, if it is one whose edit could be
// applied: one the person picked, or the one a run's take-away Dashboard embeds.
function openRunFile(fileName, text) {
  closeRunFile();
  let parsed = null;
  try {
    parsed = JSON.parse(text);
  } catch (error) {
    showOpened(`${fileName} isn't JSON (${error.message}), so it isn't a Run file. Choose the `
      + 'run\'s run.json.', []);
    return;
  }
  if (isObject(parsed) && hasKey(parsed, 'base_hash') && hasKey(parsed, 'run_file')) {
    showOpened(`${fileName} is an edit the Dashboard saved, not a Run file. Choose the run's `
      + 'run.json.', []);
    return;
  }
  const problems = problemsInRunFile(parsed);
  if (problems.length > 0) {
    showOpened(`${fileName} isn't a valid Run file, so no edit of it could be applied. Fix `
      + 'each of these in the file, then open it again:', problems);
    return;
  }
  current.fileName = fileName;
  current.original = inFixedOrder(parsed);
  current.edited = structuredClone(current.original);
  current.baseHash = hashOf(parsedKeepingKeyOrder(text));
  current.newValueProblems = {};
  current.typingProblems = {};
  showOpened(openedMessage(fileName, current.original.workflow), []);
  drawPanels();
}

// What the page says on opening a Run file of `workflow`: the parts shown, and those not
// shown because the Workflow doesn't read them, each kept as it was.
function openedMessage(fileName, workflow) {
  const shown = DATA.sections_of_workflows[workflow];
  const notShown = DATA.panels.filter(panel => !shown.includes(panel.section));
  let message = `Opened ${fileName}, a Run file of the ${workflow} Workflow. Below are the `
    + `parts of it that ${workflow} uses.`;
  if (notShown.length > 0) {
    const titles = notShown.map(panel => panel.title).join(', ');
    message += ` Not shown, since ${workflow} doesn't read them, and kept as they were: `
      + `${titles}. Each is edited in a run of a Workflow that reads it.`;
  }
  if (notShown.some(panel => panel.section === 'split')) {
    message += ' The Split is made by the prepare run that made the Clean dataset.';
  }
  return message;
}

function drawPanels() {
  document.getElementById('save-panel').hidden = false;
  document.getElementById('save-message').textContent = '';
  const planPanel = document.getElementById('plan-panel');
  planPanel.hidden = !PLAN_RULES.workflows.includes(current.edited.workflow);
  if (!planPanel.hidden) {
    snippet.predictors = new Set(current.edited.objective.targets.flatMap(
      target => target.predictors));
    madePlanTable.fileName = '';
    madePlanTable.rows = [];
    drawPlanMade();
    drawSnippetColumns();
  }
  drawRunFilePanels();
}

// Draw a panel for each section of the open Run file its Workflow reads, from the Run file as
// it is now edited, then check it.
function drawRunFilePanels() {
  const workflow = current.edited.workflow;
  const shown = DATA.sections_of_workflows[workflow];
  library.refreshers = [];
  graphRequests.refreshers = [];
  const panels = DATA.panels.filter(panel => shown.includes(panel.section)).map(panel => {
    const {title, intro} = {...panel, ...(panel.in_workflow || {})[workflow]};
    return make('section', {className: 'panel'}, [make('h2', {}, [title]),
      make('p', {className: 'intro'}, [intro]),
      fieldElement(current.edited, panel.field, panel.section)]);
  });
  document.getElementById('panels').replaceChildren(...panels);
  updateArtifactLinks();
  refreshProblems();
}

// Check the edited Run file again, list what to fix, and allow saving only when nothing is;
// list what is worth a look though it saves; then draw the Model library and the Run plan
// again from it.
function refreshProblems() {
  const checkProblems = problemsInRunFile(current.edited);
  const problems = [...checkProblems, ...dashboardProblems(current.edited)];
  document.getElementById('problems').replaceChildren(
    ...problems.map(problem => make('li', {}, [problem])));
  let warnings = [];
  if (problems.length === 0) {
    warnings = warningsInRunFile(current.edited);
  }
  document.getElementById('warnings').replaceChildren(
    ...warnings.map(warning => make('li', {}, [warning])));
  let warningsSummary = '';
  if (warnings.length > 0) {
    warningsSummary = 'Worth a look, though the edit saves as it is:';
  }
  document.getElementById('warnings-summary').textContent = warningsSummary;
  let summary = 'Fix each of these before saving the edit:';
  if (problems.length === 0) {
    summary = 'Nothing to fix: the edit is ready to save.';
  }
  if (problems.length === 0 && runFileText(current.edited) === runFileText(current.original)) {
    summary = 'Nothing to fix, and nothing changed yet.';
  }
  document.getElementById('problems-summary').textContent = summary;
  document.getElementById('save-edit').disabled = problems.length > 0;
  library.refreshers.forEach(refresh => refresh(checkProblems.length === 0));
  graphRequests.refreshers.forEach(refresh => refresh());
  if (!document.getElementById('plan-panel').hidden) {
    refreshRunPlan();
  }
}

// Point each Artifact link at its file in the named run's Data packet, or at nothing until a
// run's folder is named.
function updateArtifactLinks() {
  if (isTakeAway()) {
    for (const link of document.querySelectorAll('a.artifact')) {
      link.href = `${DATA.packet_folder}/${link.dataset.packetPath}`;
    }
    document.getElementById('run-folder-message').textContent = 'Each Artifact opens from '
      + `${DATA.packet_folder}/ beside this page, when you carry the run's folder with it.`;
    return;
  }
  const folder = document.getElementById('run-folder').value.trim();
  const isRunFolder = RUN_FOLDER.test(folder) && !/[\\/]/.test(folder);
  for (const link of document.querySelectorAll('a.artifact')) {
    if (isRunFolder) {
      link.href = `${folder}/${DATA.packet_folder}/${link.dataset.packetPath}`;
    } else {
      link.removeAttribute('href');
    }
  }
  let message = 'Until the folder is named, the Artifacts show as names only.';
  if (folder !== '' && !isRunFolder) {
    message = `"${folder}" isn't a run's folder name, such as run-explore-orders-1.`;
  }
  if (isRunFolder) {
    message = `Each Artifact opens from ${folder}/${DATA.packet_folder}/ in a new tab: a `
      + "graph as its picture; a table or a test result as its data, which a browser may "
      + "save to downloads instead.";
  }
  document.getElementById('run-folder-message').textContent = message;
}

// Save `text` as the file `fileName`, where the browser saves downloads.
function downloadText(fileName, text) {
  const address = URL.createObjectURL(new Blob([text], {type: 'application/json'}));
  const link = make('a', {href: address, download: fileName}, []);
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(address), 1000);
}

function saveEdit() {
  downloadText('run.edit.json', editText(current.baseHash, current.edited,
    drawing.keptForEdit));
  let message = `Saved run.edit.json, an edit of ${current.fileName}.`;
  if (drawing.keptForEdit.length > 0) {
    message += ' It holds the Causal graphs you kept for it too, which run.apply_edit '
      + 'writes into the Study.';
  }
  document.getElementById('save-message').textContent = message;
}

function startRunFileEditing() {
  document.getElementById('run-file-picker').addEventListener('change', event => {
    if (event.target.files.length > 0) {
      const file = event.target.files[0];
      file.text().then(text => openRunFile(file.name, text));
    }
  });
  document.getElementById('run-folder').addEventListener('input', updateArtifactLinks);
  document.getElementById('save-edit').addEventListener('click', saveEdit);
  updateArtifactLinks();
}
"""

# The Causal graph's rules: graph.py's check and its file's reader and writer in JavaScript,
# rule for rule and sentence for sentence, so the page refuses a graph where the Toolbox would.
LIBRARY_SCRIPT = r"""
// --- The Model library: each model's stated cost, as costs.py works it out ---------------

// The stated costs of rules.json: each size a cost may read, and each method's terms.
const COSTS = RULES.costs;

// One kind of a method's work, expanding any terms borrowed from a base method.
function methodTerms(model, kind) {
  return COSTS.methods[model][kind].flatMap(term => {
    if (!hasKey(term, 'from_method')) {
      return [term];
    }
    const names = term.sizes ?? {};
    return COSTS.methods[term.from_method][kind].map(part => {
      const powers = Object.fromEntries(Object.entries(part.powers)
        .map(([size, power]) => [names[size] ?? size, power]));
      const renamed = {coefficient: (term.coefficient ?? 1) * part.coefficient, powers};
      if (hasKey(part, 'log')) {
        renamed.log = names[part.log] ?? part.log;
      }
      return renamed;
    });
  });
}

// The run's `sizes` with each size they leave out filled in from its default, or from its
// rule once every size the rule reads is filled, in the costs' order, as costs.py fills them.
function filledSizes(sizes) {
  const filled = {...sizes};
  for (const [name, size] of Object.entries(COSTS.sizes)) {
    if (hasKey(filled, name)) {
      continue;
    }
    if (hasKey(size, 'default')) {
      filled[name] = size.default;
      continue;
    }
    const others = size.least_of ?? size.sum_of ?? [];
    if (others.length === 0 || !others.every(other => hasKey(filled, other))) {
      continue;
    }
    const values = others.map(other => filled[other]);
    filled[name] = values.reduce((sum, value) => sum + value, 0);
    if (hasKey(size, 'least_of')) {
      filled[name] = Math.min(...values);
    }
  }
  return filled;
}

// One term's value: its coefficient times each size to its power, and times the log (base 2,
// at least 1) of the size its `log` names. A size `sizes` doesn't hold makes it NaN.
function termValue(term, sizes) {
  let value = term.coefficient;
  for (const [name, power] of Object.entries(term.powers)) {
    value *= sizes[name] ** power;
  }
  if (hasKey(term, 'log')) {
    value *= Math.max(1, Math.log2(sizes[term.log]));
  }
  return value;
}

function sumOfTerms(terms, sizes) {
  return terms.reduce((sum, term) => sum + termValue(term, sizes), 0);
}

// The run's `sizes` with `model`'s settings among suite.settings `settings` each filling the
// size it stands for: sample_rows its own, each of the model's own its size, and its leaves
// its trees' depth too.
function withSettings(model, sizes, settings) {
  const filled = {...sizes};
  if (hasKey(settings, LIBRARY.sample_rows)) {
    filled[LIBRARY.sample_rows] = settings[LIBRARY.sample_rows];
  }
  const own = settings[model] ?? {};
  for (const [setting, size] of Object.entries(LIBRARY.setting_sizes[model] ?? {})) {
    if (hasKey(own, setting)) {
      filled[size] = own[setting];
    }
  }
  if (hasKey(LIBRARY.depth_sizes, model) && hasKey(own, 'leaves')) {
    filled[LIBRARY.depth_sizes[model]] = Math.ceil(Math.log2(Math.max(2, own.leaves)));
  }
  return filled;
}

// The stated cost of the model row `model` at the run's `sizes`, by their names in the
// costs' sizes, with suite.settings `settings` filled in, as costs.model_cost_of works it out:
// its operations, and its memory in bytes.
function modelCostOf(model, sizes, settings) {
  const filled = filledSizes(withSettings(model, sizes, settings));
  return {operations: sumOfTerms(methodTerms(model, 'time'), filled),
    memoryBytes: sumOfTerms(methodTerms(model, 'memory'), filled)};
}

// The settings that would lower the stated memory of `model` most at the run's `sizes` with
// `settings` filled in, as suite.settings names them, as costs.settings_to_lower names them:
// those read by the largest part of its memory that reads a setting at all.
function settingsToLower(model, sizes, settings) {
  const filled = filledSizes(withSettings(model, sizes, settings));
  const named = settingNamesBySize(model);
  const terms = methodTerms(model, 'memory').sort(
    (first, second) => termValue(second, filled) - termValue(first, filled));
  for (const term of terms) {
    const read = ruleSizesOf(term).filter(size => hasKey(named, size)).map(size => named[size]);
    if (read.length > 0) {
      return [...new Set(read)];
    }
  }
  return [];
}

// Each size `model`'s settings fill, with the setting's name as suite.settings names it.
function settingNamesBySize(model) {
  const named = {[LIBRARY.sample_rows]: LIBRARY.sample_rows};
  for (const [setting, size] of Object.entries(LIBRARY.setting_sizes[model] ?? {})) {
    named[size] = `${model}.${setting}`;
  }
  if (hasKey(LIBRARY.depth_sizes, model)) {
    named[LIBRARY.depth_sizes[model]] = `${model}.leaves`;
  }
  return named;
}

// Each size a term reads, and each size those are worked out from, in turn.
function ruleSizesOf(term) {
  const sizes = Object.keys(term.powers);
  if (hasKey(term, 'log')) {
    sizes.push(term.log);
  }
  // As costs.py reads it: each size pushed is read in turn, its own sizes pushed after it.
  for (const size of sizes) {
    const rule = COSTS.sizes[size];
    for (const other of rule.least_of ?? rule.sum_of ?? []) {
      if (!sizes.includes(other)) {
        sizes.push(other);
      }
    }
  }
  return sizes;
}

// A warning for each model the Run file `runFile` may fit whose stated memory at the run's
// `sizes` passes 600 MB or 1 GB, kept to the models that read one of `targetTypes` where they
// are given, as run_plan.memory_warnings_of warns: each names the settings to lower.
function memoryWarnings(runFile, sizes, targetTypes) {
  const suite = runFile.suite;
  const warnings = [];
  for (const name of modelsFittedBy(suite.add, suite.only)) {
    const row = modelRow(name);
    if (targetTypes !== null && !row.target_types.some(type => targetTypes.includes(type))) {
      continue;
    }
    const memory = modelCostOf(name, sizes, suite.settings).memoryBytes;
    const passed = LIBRARY.memory_warnings.filter(([limit]) => memory > limit);
    if (passed.length > 0) {
      warnings.push(memoryWarning(row, memory, passed[0][1],
        settingsToLower(name, sizes, suite.settings)));
    }
  }
  return warnings;
}

// The warning that the model `row` would hold `memory` bytes, past `limit`, naming the
// settings `toLower`, or fewer Predictors where no setting lowers it.
function memoryWarning(row, memory, limit, toLower) {
  let lower = 'offer fewer Predictors';
  if (toLower.length > 0) {
    const named = joinedAsList(toLower.map(setting => `suite.settings.${setting}`), 'or');
    lower = `lower ${named} in the Run file`;
  }
  return `${row.title} would hold about ${megabytesText(memory)} MB at this run's sizes, past `
    + `${limit}: ${lower} to lower it. The run fits it as the Run file sets it.`;
}

// `bytes` in whole megabytes (MiB), as a sentence writes them: "2,747".
function megabytesText(bytes) {
  return numberText(roundedAsPython(bytes / LIBRARY.mebibyte));
}

// --- The Model library panel -------------------------------------------------------------

// The run's sizes and each model's cost for each Target at them, which a run's take-away
// Dashboard embeds (null in the Toolbox's own Dashboard), and what each edit draws again.
const library = {run: null, refreshers: []};

// The panel's own sentence `name`, filled from `values`.
function librarySentence(name, values) {
  return filledSentence(LIBRARY.sentences, name, values, 'Model library');
}

// Whether `name` is a model the Model library offers: a row of it that isn't out.
function isOfferedModel(name) {
  const row = modelRow(name);
  return row !== undefined && row.tier !== TIERS.out;
}

// The switch's choice `only` stands at: 'null' for "The defaults", 'names' for "Only the
// ticked models" and 'best' for "The best of each family from the latest run".
function choiceOf(only) {
  if (only === null) {
    return 'null';
  }
  if (only === 'best') {
    return 'best';
  }
  return 'names';
}

// The models ticked in `suite`, in the Model library's order: the models suite.add names,
// with, where suite.only lists models, those, and otherwise every always-run model.
function tickedIn(suite) {
  const ticked = suite.add.filter(isOfferedModel);
  if (Array.isArray(suite.only)) {
    ticked.push(...suite.only);
  } else {
    ticked.push(...MODEL_ROWS.filter(row => row.tier === TIERS.always_run).map(
      row => row.name));
  }
  return MODEL_ROWS.map(row => row.name).filter(
    name => isOfferedModel(name) && ticked.includes(name));
}

// suite.add and suite.only as the switch's `choice` writes them with the models `ticked`:
// "The defaults" names each ticked model the run doesn't always fit in suite.add, after the
// tests and charts it names; "Only the ticked models" lists them in suite.only, each once,
// and takes them out of suite.add; "The best of each family" writes "best", suite.add keeping
// its tests and charts.
function switchedSuite(suite, choice, ticked) {
  const testsAndCharts = suite.add.filter(name => !isOfferedModel(name));
  const inOrder = MODEL_ROWS.map(row => row.name).filter(name => ticked.includes(name));
  if (choice === 'names') {
    return {add: testsAndCharts, only: inOrder};
  }
  if (choice === 'best') {
    return {add: testsAndCharts, only: 'best'};
  }
  const added = inOrder.filter(name => modelRow(name).tier !== TIERS.always_run);
  return {add: [...testsAndCharts, ...added], only: null};
}

// The type prepare gave the Target `target`, from the Clean datasets read, or null.
function targetTypeOf(target) {
  const prepared = preparedTypeOf(current.edited, target);
  if (prepared === null) {
    return null;
  }
  return prepared.type;
}

// Whether the model `row` fits each Target of the open Run file, in sentences, with its work
// and memory at suite.settings `settings` where a run's take-away Dashboard knows its sizes.
function fitsText(row, settings) {
  const targets = planRolesOf(current.edited).targets;
  if (targets.length === 0) {
    return 'Whether it fits shows once the Objective names a Target.';
  }
  return targets.map(target => {
    const type = targetTypeOf(target);
    if (type === null) {
      return `Whether it fits ${target} shows once the columns.json of the Clean dataset `
        + `holding ${target} is read above.`;
    }
    if (!row.target_types.includes(type)) {
      return `Doesn't fit ${target}: ${target} is ${LIBRARY.type_words[type] ?? type}.`;
    }
    return `Fits ${target}${costText(row.name, target, settings)}.`;
  }).join(' ');
}

// The work and memory of the model `name` for the Target `target` at suite.settings
// `settings`, where a run's take-away Dashboard knows the Target's sizes: its time at the
// models step's seconds per operation in this Workflow's earlier runs, or else its share of
// the work of the models fitted for the Target; empty where the sizes aren't known.
function costText(name, target, settings) {
  const entry = (library.run?.targets ?? []).find(each => each.target === target);
  if (entry === undefined || !hasKey(entry.models, name)) {
    return '';
  }
  const cost = modelCostOf(name, entry.sizes, settings);
  const memory = `about ${megabytesText(cost.memoryBytes)} MB`;
  const perOperation = library.run.seconds_per_operation;
  if (perOperation !== null) {
    return `: about ${timeText(cost.operations * perOperation)}, and ${memory}`;
  }
  const suite = current.edited.suite;
  const otherModels = modelsFittedBy(suite.add, suite.only).filter(
    each => each !== name && hasKey(entry.models, each));
  const total = otherModels.reduce(
    (sum, each) => sum + modelCostOf(each, entry.sizes, settings).operations, cost.operations);
  if (!(total > 0)) {
    return `: ${memory}`;
  }
  const share = roundedTenthAsPython(100 * (cost.operations / total)).toFixed(1);
  return `: about ${share}% of the work of the models fitted for ${target}, and ${memory}`;
}

// `seconds` in minutes, or in seconds below a minute, with a decimal below ten units.
function timeText(seconds) {
  let unit = 1;
  let noun = 'second';
  if (seconds >= 60) {
    unit = 60;
    noun = 'minute';
  }
  const amount = seconds / unit;
  const count = amount < 10 ? roundedTenthAsPython(amount) : roundedAsPython(amount);
  if (count === 1) {
    return `1 ${noun}`;
  }
  return `${numberText(count)} ${noun}s`;
}

// What the panel warns of beside the check, for the valid suite `suite`: each model you
// ticked that fits none of the run's Targets (an always-run one under "The defaults" fits
// only the Targets it reads, unasked), each ticked proposed model, each model suite.add and
// suite.only both name, and, in a run's take-away Dashboard, each model whose memory passes
// 600 MB or 1 GB at the run's sizes.
function libraryWarnings(suite) {
  const warnings = [];
  const choice = choiceOf(suite.only);
  if (choice !== 'best') {
    const types = planRolesOf(current.edited).targets.map(targetTypeOf);
    const typesKnown = types.length > 0 && !types.includes(null);
    for (const row of tickedIn(suite).map(modelRow)) {
      const isDefault = choice === 'null' && row.tier === TIERS.always_run;
      if (typesKnown && !isDefault && !row.target_types.some(type => types.includes(type))) {
        warnings.push(librarySentence('fits_no_target', {title: row.title}));
      }
      if (row.tier === TIERS.proposed) {
        warnings.push(librarySentence('proposed_ticked', {title: row.title}));
      }
    }
  }
  if (Array.isArray(suite.only)) {
    warnings.push(...suite.only.filter(name => isOfferedModel(name) && suite.add.includes(name))
      .map(name => librarySentence('listed_twice', {title: modelRow(name).title})));
  }
  for (const entry of library.run?.targets ?? []) {
    let types = null;
    if (targetTypeOf(entry.target) !== null) {
      types = [targetTypeOf(entry.target)];
    }
    warnings.push(...memoryWarnings(current.edited, entry.sizes, types).filter(
      warning => !warnings.includes(warning)));
  }
  return warnings;
}

// The Model library: the switch of three; each model's row, with a box to tick it, whether it
// fits each Target and, in a run's take-away Dashboard, its work and memory, and its settings;
// what the panel warns of; and the models not offered, with why. It edits suite.only, the
// models of suite.add and their settings, and never refuses: what it or the check warns of is
// written as asked.
function modelLibraryField(holder, field, path) {
  let remembered = tickedIn(holder);
  const group = nextId();
  const choices = field.choices.map(([choice, words]) => {
    const radio = make('input', {type: 'radio', name: group, value: choice,
      checked: choice === choiceOf(holder.only)}, []);
    radio.addEventListener('change', () => {
      let ticked = tickedIn(holder);
      if (choiceOf(holder.only) === 'best') {
        ticked = remembered;
      }
      if (choice === 'best') {
        remembered = ticked;
      }
      Object.assign(holder, switchedSuite(holder, choice, ticked));
      refreshProblems();
    });
    return make('label', {className: 'answer'}, [radio, ' ' + words]);
  });
  let sizesNote = '';
  if (library.run === null) {
    sizesNote = 'Each model\'s work and memory at a run\'s sizes show in the Dashboard each '
      + 'run writes into its folder.';
  }
  const warnings = make('ul', {className: 'warnings'}, []);
  const rows = MODEL_ROWS.filter(row => row.tier !== TIERS.out).map(
    row => libraryRow(holder, row));
  library.refreshers.push(isValid => {
    rows.forEach(row => row.refresh(isValid));
    let shown = [];
    if (isValid) {
      shown = libraryWarnings(holder);
    }
    warnings.replaceChildren(...shown.map(warning => make('li', {}, [warning])));
  });
  return make('fieldset', {}, [legendOf(field.label, path),
    make('p', {className: 'help'}, [field.help]), ...choices,
    make('p', {className: 'help'}, [sizesNote]), warnings,
    ...rows.map(row => row.element), notOfferedList()]);
}

// One model's row of the Model library, `row`, in the suite `holder`: its box, ticked as the
// suite fits it, whether it fits each Target, and a Settings button that opens its settings,
// shown for a ticked or always-run model that has any. Its `refresh` draws it again from the
// suite, with what fits shown while the Run file `isValid`.
function libraryRow(holder, row) {
  const box = make('input', {type: 'checkbox'}, []);
  box.addEventListener('change', () => {
    const ticked = tickedIn(holder).filter(name => name !== row.name);
    if (box.checked) {
      ticked.push(row.name);
    }
    Object.assign(holder, switchedSuite(holder, choiceOf(holder.only), ticked));
    refreshProblems();
  });
  const fits = make('p', {className: 'row-name'}, []);
  const settings = make('div', {}, []);
  const button = make('button', {type: 'button', hidden: true}, ['Settings']);
  button.setAttribute('aria-expanded', 'false');
  button.addEventListener('click', () => {
    const opening = settings.childElementCount === 0;
    button.setAttribute('aria-expanded', String(opening));
    settings.replaceChildren();
    if (opening) {
      settings.append(...Object.keys(LIBRARY.settings[row.name]).map(
        name => settingBox(holder, row.name, name)));
    }
  });
  const refresh = isValid => {
    const choice = choiceOf(holder.only);
    box.checked = tickedIn(holder).includes(row.name);
    box.disabled = choice === 'best' || (choice === 'null' && row.tier === TIERS.always_run);
    button.hidden = !hasKey(LIBRARY.settings, row.name)
      || !(box.checked || row.tier === TIERS.always_run);
    let text = 'Whether it fits each Target shows again once the Run file has nothing to fix.';
    if (isValid) {
      text = fitsText(row, holder.settings);
    }
    fits.textContent = text;
  };
  const help = `${row.purpose} Its tier, ${row.tier}: ${TIER_MEANINGS[row.tier]}. `
    + `In the Run file: ${row.name}.`;
  const element = make('div', {className: 'row'}, [checkboxLabelled(box, row.title, help),
    fits, button, settings]);
  return {element, refresh};
}

// A box for the vetted setting `name` of `model` in the suite `suite`'s settings (`sample_rows`
// for the shared sample limit), with its default, range and what it
// trades. Left empty, the setting stays at its default; a value outside its range is kept,
// and the check warns of it.
function settingBox(suite, model, name) {
  const setting = settingWithRangeOf(model, name);
  const isShared = model === LIBRARY.sample_rows;
  let path = `suite.settings.${model}.${name}`;
  let held = suite.settings[model];
  if (isShared) {
    path = `suite.settings.${name}`;
    held = suite.settings;
  }
  let shown = '';
  if (isObject(held) && hasKey(held, name)) {
    shown = shownText(held[name]);
  }
  const box = make('input', {type: 'text', value: shown,
    placeholder: valueText(setting.default)}, []);
  box.addEventListener('input', () => {
    let own = suite.settings;
    if (!isShared) {
      own = suite.settings[model];
      if (!isObject(own)) {
        own = {};
      }
    }
    delete own[name];
    if (box.value.trim() !== '') {
      own[name] = typedValue(box.value, 'number');
    }
    if (!isShared) {
      suite.settings[model] = own;
      if (Object.keys(own).length === 0) {
        delete suite.settings[model];
      }
    }
    refreshProblems();
  });
  const atDefault = setting.shown.replace('{value}', valueText(setting.default));
  let range = `It runs best from ${setting.range}`;
  if (hasKey(LIBRARY.ranges_from_data[model] ?? {}, name)) {
    range = `Its range is ${setting.range}`;
  }
  const help = `Left empty, it is ${atDefault}. ${range}; ${setting.trades}.`;
  return labelled({label: name, help}, box, path);
}

// The out rows of the Model library, in a closed list: each with why it is out, and what to
// run instead.
function notOfferedList() {
  const items = MODEL_ROWS.filter(row => row.tier === TIERS.out).map(
    row => make('li', {}, [`${row.title}: ${row.out_reason}. Run instead: `
      + LIBRARY.instead[row.name]]));
  return make('details', {}, [make('summary', {}, ['Not offered: the models the Toolbox never '
    + 'runs, with why']), make('ul', {}, items)]);
}

// The tests, charts and techniques suite.add names, one per line. The models it names are
// ticked in the Model library, which writes them after these.
function methodsToAddField(holder, field, path) {
  const box = make('textarea', {rows: 3,
    value: holder[field.key].filter(name => !isOfferedModel(name)).join('\n')}, []);
  box.addEventListener('input', () => {
    holder[field.key] = [...namesOf(box.value), ...holder[field.key].filter(isOfferedModel)];
    refreshProblems();
  });
  const help = current.edited.workflow === 'describe' ? field.describe_help : field.help;
  return labelled({...field, help}, box, path);
}

// suite.settings beside the Model library's rows: the box of sample_rows, and each entry no
// box edits (a model with no settings, a name that isn't a model, a value that isn't an object
// of settings, a setting a model hasn't), with a button to take it out.
function librarySettingsField(holder, field, path) {
  const unshown = make('ul', {className: 'warnings'}, []);
  library.refreshers.push(() => {
    unshown.replaceChildren(...unshownSettings(holder.settings).map(([model, name]) => {
      let label = `suite.settings.${model}`;
      let value = holder.settings[model];
      if (name !== null) {
        label = `${label}.${name}`;
        value = value[name];
      }
      const takeOut = make('button', {type: 'button'}, ['Take it out']);
      takeOut.addEventListener('click', () => {
        if (name === null) {
          delete holder.settings[model];
        } else {
          delete holder.settings[model][name];
        }
        refreshProblems();
      });
      return make('li', {}, [`${label}: ${jsonOf(value)}, which no box above edits. `,
        takeOut]);
    }));
  });
  return make('fieldset', {}, [legendOf(field.label, path),
    make('p', {className: 'help'}, [field.help]),
    settingBox(holder, LIBRARY.sample_rows, LIBRARY.sample_rows), unshown]);
}

// Each entry of suite.settings `settings` no box of the panel edits, as [model, setting]: a
// whole entry (setting null) for a model with no settings, a name that isn't a model, or a
// value that isn't an object; and each setting a model hasn't.
function unshownSettings(settings) {
  if (!isObject(settings)) {
    return [];
  }
  const unshown = [];
  for (const [model, values] of Object.entries(settings)) {
    if (model === LIBRARY.sample_rows) {
      continue;
    }
    if (!hasKey(LIBRARY.settings, model) || !isObject(values)) {
      unshown.push([model, null]);
      continue;
    }
    unshown.push(...Object.keys(values).filter(name => !hasKey(LIBRARY.settings[model], name))
      .map(name => [model, name]));
  }
  return unshown;
}
"""

# The "Graphs you asked for" panel: a Graph request picked from the Graph menu, its id computed
# by the rule data's request_id, as graph_menu.py computes it.
GRAPH_REQUESTS_SCRIPT = r"""
// --- Graphs you asked for: a Graph request picked from the Graph menu ---------------------

const GRAPH_MENU = RULES.graph_menu;
const GRAPH_REQUESTS = DATA.graph_requests;
// The run tables a run's take-away Dashboard offers, each {id, title}: those of its Data packet
// a Graph menu kind draws from, none before go() makes any; and what draws the panel again as
// the Run file and the Clean datasets read change.
const graphRequests = {runTables: [], fittedModels: {}, refreshers: []};

// The panel's own sentence `name`, filled from `values`.
function graphRequestSentence(name, values) {
  return filledSentence(GRAPH_REQUESTS.sentences, name, values, 'Graphs you asked for');
}

// The Graph menu's kind `name`, or undefined for a name off the menu.
function menuKind(name) {
  return GRAPH_MENU.kinds.find(kind => kind.name === name);
}

// The kinds of the Graph menu, in its order, drawn from a `y` column of the menu type `yType`
// by an `x` column of the type `xType` (null for no `x`), as graph_menu.kinds_that_fit gives
// them.
function kindsThatFit(yType, xType) {
  return GRAPH_MENU.kinds.filter(kind => kind.table === null && kind.y === yType
    && (kind.x === xType || (xType === null && kind.x_optional === true)))
    .map(kind => kind.name);
}

// The kinds of the Graph menu, in its order, drawn from the Data packet table `tableId`, as
// graph_menu.kinds_drawn_from gives them.
function kindsDrawnFrom(tableId) {
  return GRAPH_MENU.kinds.filter(kind => kind.table !== null
    && (tableId === kind.table || tableId.startsWith(`${kind.table}-`))).map(kind => kind.name);
}

// `text` as an Artifact id's name holds it, as artifacts.id_name_of writes it: each run of
// anything but letters, digits, _, . and - made one -, and none at either end, with a number
// after a name that has a letter that isn't one of A to Z, accented or not.
function idNameOf(text) {
  let name = text.replace(/[^A-Za-z0-9_.-]+/g, '-');
  const letters = Array.from(text);
  if (letters.some(letter => /[\p{L}\p{N}]/u.test(letter)
      && letter.normalize('NFKD').codePointAt(0) > 127)) {
    let number = 2166136261;
    letters.forEach(letter => {
      number = Math.imul(number ^ letter.codePointAt(0), 16777619) >>> 0;
    });
    name += `-${number.toString(16).padStart(8, '0')}`;
  }
  return name.replace(/^-+|-+$/g, '');
}

// The Leaderboard fit name. A bare model name selects its full fit, as in run.model().
function fittedGraphModelName(model) {
  if (!isText(model)) {
    return null;
  }
  const sets = ALLOWED_VALUES.model_predictor_sets;
  if (ALLOWED_VALUES.models.includes(model)) {
    return `${model} (${sets[0]})`;
  }
  const cut = model.indexOf(' (');
  if (cut < 0 || !ALLOWED_VALUES.models.includes(model.slice(0, cut))) {
    return null;
  }
  return sets.some(set => model.slice(cut) === ` (${set})`) ? model : null;
}

// A model curve uses Validation even where the request includes Training as well.
function graphRequestParts(request, model) {
  if (model !== null && request.parts.includes('validation')) {
    return ['validation'];
  }
  return request.parts;
}

// The Artifact id of the Graph request `request`, which the check passes, as
// graph_menu.request_of makes it from the rule data's request_id: its prefix and the kind,
// then each piece the request names in the rule's order, after the word the rule puts before
// it; a run table's id without its prefix, and the part drawn only where one is.
function graphRequestIdOf(request) {
  const rule = GRAPH_MENU.request_id;
  let table = null;
  if (request.table) {
    table = request.table;
    if (table.startsWith(rule.table_prefix)) {
      table = table.slice(rule.table_prefix.length);
    }
  }
  const model = fittedGraphModelName(request.model);
  const parts = graphRequestParts(request, model);
  let onePart = null;
  if (new Set(parts).size === 1) {
    onePart = parts[0];
  }
  const pieces = {kind: request.kind, table: table, y: request.y, x: request.x,
    group: request.group, model: model, part: onePart};
  const [first, ...rest] = rule.order;
  const words = [];
  for (const slot of rest) {
    if (pieces[slot]) {
      words.push(rule.word_before[slot] ?? '', String(pieces[slot]));
    }
  }
  return [rule.prefix + idNameOf(String(pieces[first])),
    ...words.filter(word => word !== '').map(idNameOf)].join('-');
}

// The id of the Run file's Graph request `request`, or null where the check refuses it.
function graphRequestIdOrNull(request) {
  if (graphRequestProblems('graphs item', request).length > 0) {
    return null;
  }
  return graphRequestIdOf(request);
}

// The columns a Graph request may name, each {name, type}, its Graph menu type, each once:
// those of the Clean datasets read, as the type prepare gave each, the datasets the Run file
// names first.
function graphColumns() {
  const names = new Set([...cleanDatasets.values()].flat().map(column => column.name));
  return [...names].map(name => {
    const type = preparedTypeOf(current.edited, name).type;
    return {name, type: GRAPH_REQUESTS.menu_types[type] ?? 'category',
      boolean: type === 'boolean'};
  });
}

// The Graph request `pick` makes, its keys those of `newRequest`, or null before a kind is
// picked: from a run table, the table; from columns, its y, and its x and group where its kind
// takes them.
function pickedRequest(newRequest, pick) {
  const kind = menuKind(pick.kind);
  if (kind === undefined) {
    return null;
  }
  const request = {...structuredClone(newRequest), kind: kind.name, parts: [...pick.parts]};
  if (pick.source === 'table') {
    request.table = pick.table;
    return request;
  }
  request.y = pick.y;
  if (kind.x !== null) {
    request.x = pick.x;
  }
  if (kind.group && pick.group !== '') {
    request.group = pick.group;
  }
  if (kind.name === ALLOWED_VALUES.model_graph_kind) {
    request.model = pick.model;
    request.parts = ['validation'];
  }
  return request;
}

// A <select> of `options`, each [value, words], at `value`, marked `name` so the picker keeps
// the keyboard on it as it draws again, calling `chosen` with each value chosen.
function pickSelect(name, options, value, chosen) {
  const select = make('select', {}, options.map(
    ([optionValue, words]) => make('option', {value: optionValue, textContent: words,
      selected: optionValue === value}, [])));
  select.dataset.pick = name;
  select.addEventListener('change', () => chosen(select.value));
  return select;
}

// Radio buttons, one for each of `options` ([value, words, more...]), the one at `value`
// checked, marked `name`, calling `chosen` with each value chosen; `labelOf` makes each
// button's label from the button and its option.
function pickRadios(name, options, value, chosen, labelOf) {
  const group = nextId();
  return options.map(option => {
    const radio = make('input', {type: 'radio', name: group,
      checked: JSON.stringify(option[0]) === JSON.stringify(value)}, []);
    radio.dataset.pick = `${name}:${JSON.stringify(option[0])}`;
    radio.addEventListener('change', () => chosen(option[0]));
    return labelOf(radio, option);
  });
}

// A kind's sketch, the outline of its graph, the same whatever the data.
function sketchOf(name) {
  return svgElement('svg', {viewBox: '0 0 40 28', class: 'sketch', 'aria-hidden': 'true'},
    [svgElement('path', {d: GRAPH_REQUESTS.sketches[name]}, [])]);
}

// `control` under a small label `words`, in a block.
function pickLabelled(words, control) {
  control.id = nextId();
  return make('div', {className: 'field'},
    [make('label', {htmlFor: control.id, className: 'field-label'}, [words]), control]);
}

// Keeps `pick`'s kind where `kinds`, those offered, include it; else makes it the first.
function keepKindAmong(pick, kinds) {
  if (!kinds.includes(pick.kind)) {
    pick.kind = kinds[0] ?? '';
  }
}

// A column of a Graph request's picker, as its options show it: its name and its type.
function columnWords(column) {
  return `${column.name} (${column.type})`;
}

// A radio button `radio` labelled with its option's words.
function answerLabel(radio, [, words]) {
  return make('label', {className: 'answer'}, [radio, ' ' + words]);
}

// What the picker offers drawn from a run table: the kinds drawn from `pick`'s table, its
// table and kind kept among those offered, and a select of the tables by title; `choose(key)`
// sets `pick[key]` to each value chosen.
function tableOffer(pick, choose) {
  if (!graphRequests.runTables.some(table => table.id === pick.table)) {
    pick.table = graphRequests.runTables[0].id;
  }
  const kinds = kindsDrawnFrom(pick.table);
  keepKindAmong(pick, kinds);
  const tables = graphRequests.runTables.map(table => [table.id, table.title]);
  return {kinds: kinds, controls: [pickLabelled('Run table', pickSelect('table', tables,
    pick.table, choose('table')))]};
}

// What the picker offers drawn from columns: the kinds that fit `pick`'s y and x, its
// columns and kind kept among those offered, and selects of the y, x and group, a group only
// where the kind takes one, with what a group of many levels draws, and why none is offered
// where no kind fits; `choose(key)` sets `pick[key]` to each value chosen.
function columnsOffer(pick, choose) {
  const columns = graphColumns();
  if (columns.length === 0) {
    const note = 'The columns show once a Clean dataset\'s columns.json is chosen in the Clean '
      + 'datasets\' columns panel.';
    keepKindAmong(pick, []);
    return {kinds: [], controls: [make('p', {className: 'help'}, [note])]};
  }
  const typeOf = new Map(columns.map(column => [column.name, column.type]));
  if (!typeOf.has(pick.y)) {
    pick.y = columns[0].name;
  }
  if (!typeOf.has(pick.x) || pick.x === pick.y) {
    pick.x = '';
  }
  const named = columns.filter(column => column.name !== pick.y).map(
    column => [column.name, columnWords(column)]);
  const controls = [
    pickLabelled('The column it draws (y)', pickSelect('y', columns.map(
      column => [column.name, columnWords(column)]), pick.y, choose('y'))),
    pickLabelled('Drawn against (x), if any', pickSelect('x', [['', 'None'], ...named], pick.x,
      choose('x')))];
  let xType = null;
  if (pick.x !== '') {
    xType = typeOf.get(pick.x);
  }
  const models = hasKey(graphRequests.fittedModels, pick.y)
    ? graphRequests.fittedModels[pick.y] : [];
  const modelCurve = ALLOWED_VALUES.model_graph_kind;
  const target = columns.find(column => column.name === pick.y);
  const curveKind = menuKind(modelCurve);
  const yType = target.type;
  const offersCurve = curveKind !== undefined && xType === curveKind.x
    && (yType === 'number' || target.boolean) && models.length > 0;
  const ordinaryKinds = kindsThatFit(yType, xType);
  const kinds = GRAPH_MENU.kinds.filter(kind => ordinaryKinds.includes(kind.name)
    || (kind.name === modelCurve && offersCurve)).map(kind => kind.name);
  keepKindAmong(pick, kinds);
  if (kinds.length === 0) {
    controls.push(make('p', {className: 'help'}, [sentenceOf('graph_menu', 'no_kind_fits'),
      ' A measure, or a category to count, goes in y; a date, or the category a measure is '
      + 'split by, goes in x.']));
  }
  if (kinds.includes(pick.kind) && menuKind(pick.kind).group) {
    const groups = columns.filter(column => column.type === 'category'
      && column.name !== pick.y && column.name !== pick.x).map(column => column.name);
    const required = menuKind(pick.kind).group_required === true;
    if (!groups.includes(pick.group)) {
      pick.group = required && groups.length > 0 ? groups[0] : '';
    }
    const none = required ? [] : [['', 'None']];
    controls.push(pickLabelled('Grouped by (a category)', pickSelect('group',
      [...none, ...groups.map(group => [group, group])], pick.group, choose('group'))));
    if (pick.group !== '' && !required) {
      controls.push(make('p', {className: 'help'}, [graphRequestSentence('top_and_other',
        {most: GRAPH_MENU.most_group_levels, top: GRAPH_MENU.most_group_levels - 1})]));
    }
  }
  if (pick.kind === modelCurve) {
    if (!models.includes(pick.model)) {
      pick.model = models[0];
    }
    controls.push(pickLabelled('Model fitted for this Target', pickSelect('model',
      models.map(model => [model, model]), pick.model, choose('model'))));
    controls.push(make('p', {className: 'help'},
      ['Full and pruned are different Predictor lists on the Leaderboard.']));
  } else if (current.edited.workflow === 'explore' && models.length === 0) {
    controls.push(make('p', {className: 'help'}, [
      'For a model curve, finish Explore and open its take-away Dashboard. Choose a Target '
      + 'as y and a number Predictor from its Model card as x.']));
  }
  return {kinds: kinds, controls: controls};
}

// What the picker offers for `pick`, from its run table or its columns: the kinds offered and
// the controls for them; `redraw` draws the picker again after a choice.
function offerOf(pick, redraw) {
  const choose = key => value => {
    pick[key] = value;
    redraw();
  };
  if (pick.source === 'table') {
    return tableOffer(pick, choose);
  }
  return columnsOffer(pick, choose);
}

// The Graph requests panel: the requests the Run file holds, each by its id with a button
// that removes it; a picker of what a new one draws from, the kinds that fit it, each with its
// sketch, and the parts it draws; and Add, which writes it into graphs. It never refuses: a
// request asked for already is kept once, and one past the most a Report draws is added,
// each with a warning.
function graphRequestsField(holder, field, path) {
  const pick = {source: GRAPH_REQUESTS.sources[0][0], table: '', y: '', x: '', group: '',
    model: '', kind: '', parts: [...field.new.parts]};
  const list = make('ul', {}, []);
  const picker = make('div', {}, []);
  const said = make('ul', {className: 'warnings'}, []);
  const add = make('button', {type: 'button', textContent: field.add_label}, []);
  const say = sentences => said.replaceChildren(
    ...sentences.map(sentence => make('li', {}, [sentence])));
  const drawList = () => {
    list.replaceChildren(...holder[field.key].map((request, index) => {
      const remove = make('button', {type: 'button', textContent: field.remove_label}, []);
      remove.addEventListener('click', () => {
        const removedId = graphRequestIdOrNull(request);
        holder[field.key].splice(index, 1);
        if (removedId === null) {
          say([`Removed ${path} item ${index + 1}, which had no id yet.`]);
        } else {
          say([graphRequestSentence('note_stays', {artifact_id: removedId})]);
        }
        refreshProblems();
        add.focus();
      });
      const id = graphRequestIdOrNull(request);
      let words = `${path} item ${index + 1}: its id shows once the Run file check passes `
        + 'it; Save the edit lists what the check finds.';
      if (id !== null) {
        words = `${id}: ${menuKind(request.kind)?.title ?? request.kind}`;
      }
      return make('li', {}, [make('code', {}, [words]), ' ', remove]);
    }));
  };
  const drawPicker = () => {
    const focused = document.activeElement?.dataset?.pick;
    const sources = GRAPH_REQUESTS.sources.filter(
      ([source]) => source !== 'table' || graphRequests.runTables.length > 0);
    if (sources.length === 1) {
      pick.source = sources[0][0];
    }
    const sourceRadios = pickRadios('source', sources, pick.source, source => {
      pick.source = source;
      drawPicker();
    }, answerLabel);
    let tablesNote = '';
    if (graphRequests.runTables.length === 0) {
      tablesNote = 'A run table, such as a calibration table, can be picked in a run\'s '
        + 'take-away Dashboard, the copy of this page the run writes into its folder, once the '
        + 'run has made one a graph draws from.';
    }
    const offer = offerOf(pick, drawPicker);
    const kindRadios = pickRadios('kind', offer.kinds.map(name => [name]), pick.kind, name => {
      pick.kind = name;
      drawPicker();
    }, (radio, [name]) => make('label', {className: 'kind-choice'}, [radio, sketchOf(name),
      menuKind(name).title,
      make('span', {className: 'help'}, [` ${menuKind(name).purpose}`])]));
    const partControl = pick.kind === ALLOWED_VALUES.model_graph_kind
      ? make('p', {className: 'help'}, ['A model curve uses the fitted model’s Validation '
        + 'rows.'])
      : make('fieldset', {}, [make('legend', {}, ['Parts of the Split drawn']),
        ...pickRadios('parts', GRAPH_REQUESTS.parts, pick.parts,
          parts => { pick.parts = parts; }, answerLabel),
        make('p', {className: 'help'}, ['The Confirmation part is opened only to confirm, so '
          + 'no graph draws it.'])]);
    picker.replaceChildren(make('div', {className: 'field'}, sourceRadios),
      make('p', {className: 'help'}, [tablesNote]), ...offer.controls,
      make('fieldset', {}, [make('legend', {}, ['Kind of graph']), ...kindRadios]),
      partControl);
    add.disabled = pickedRequest(field.new, pick) === null;
    if (focused !== undefined) {
      [...picker.querySelectorAll('[data-pick]')].find(
        control => control.dataset.pick === focused)?.focus();
    }
  };
  add.addEventListener('click', () => {
    const request = pickedRequest(field.new, pick);
    const id = graphRequestIdOf(request);
    if (holder[field.key].some(asked => graphRequestIdOrNull(asked) === id)) {
      say([graphRequestSentence('kept_once', {artifact_id: id})]);
      return;
    }
    holder[field.key].push(request);
    let sentences = [];
    if (holder[field.key].length > RUN_FILE.most_graphs) {
      sentences = [graphRequestSentence('past_most',
        {count: holder[field.key].length, most: RUN_FILE.most_graphs})];
    }
    say(sentences);
    refreshProblems();
  });
  graphRequests.refreshers.push(() => {
    drawList();
    drawPicker();
  });
  return make('fieldset', {}, [legendOf(field.label, path),
    make('p', {className: 'help'}, [field.help]), list, picker, add, said]);
}
"""

GRAPH_RULES_SCRIPT = r"""
// --- The Causal graph: graph.py's rules, sentence for sentence ---------------------------

// What a Causal graph's file name starts with, before its version's number.
const GRAPH_FILE_START = 'causal-graph-';

// The names of `graph`'s Nodes, in its order: left to right, the earliest first.
function nodeNamesOf(graph) {
  return graph.nodes.map(node => node.name);
}

// Every column attached to `node`, each once, in the order its datasets list them.
function columnsOf(node) {
  const found = [];
  for (const dataset of node.datasets) {
    for (const column of dataset.columns) {
      if (!found.includes(column)) {
        found.push(column);
      }
    }
  }
  return found;
}

// The name of each column an effects run can make from the events of the Node `name`, by what
// it holds, as graph.event_columns_of gives them.
function eventColumnsOf(name) {
  return Object.fromEntries(Object.entries(GRAPH_RULES.event_columns).map(
    ([holds, pattern]) => [holds, pattern.replace('{node}', () => name)]));
}

// Each Node's parents, the Nodes with an edge into it, by Node name.
function parentsOf(graph) {
  const parents = new Map(graph.nodes.map(node => [node.name, new Set()]));
  for (const edge of graph.edges) {
    parents.get(edge.effect).add(edge.cause);
  }
  return parents;
}

// A loop in the graph's edges as the Nodes along it, the first Node again at the end, such as
// ['A', 'B', 'A']; empty where there is none. As graph.py finds one: Nodes with no cause left
// are taken away until none is; every Node still left has a cause still left, so walking from
// cause to cause must come back to a Node.
function loopIn(graph) {
  const parents = parentsOf(graph);
  const left = nodeNamesOf(graph);
  let takenOne = true;
  while (takenOne) {
    takenOne = false;
    for (const name of [...left]) {
      if (![...parents.get(name)].some(parent => left.includes(parent))) {
        left.splice(left.indexOf(name), 1);
        takenOne = true;
      }
    }
  }
  if (left.length === 0) {
    return [];
  }
  const walk = [left[0]];
  for (;;) {
    const cause = left.find(name => parents.get(walk[walk.length - 1]).has(name));
    if (walk.includes(cause)) {
      return [cause, ...walk.slice(walk.indexOf(cause)).reverse()];
    }
    walk.push(cause);
  }
}

// The Causal graph rules' sentence `name`, filled from `values`.
function graphSentence(name, values = {}) {
  return sentenceOf('graph', name, values);
}

// Why graph.py would refuse `version` as a Causal graph's version name; '' where it wouldn't.
function versionRefusal(version) {
  if (matchesWhole(GRAPH_RULES.version_pattern, version)) {
    return '';
  }
  return graphSentence('version_name', {version});
}

// Why graph.check_causal_graph would refuse `graph` saved as `version`, in its words, naming
// the first thing it finds in the order it looks; '' where it wouldn't.
function graphRefusal(graph, version) {
  const badVersion = versionRefusal(version);
  if (badVersion !== '') {
    return badVersion;
  }
  if (graph.nodes.length === 0) {
    return graphSentence('no_node', {version});
  }
  const names = nodeNamesOf(graph);
  const twice = names.find(name => names.indexOf(name) !== names.lastIndexOf(name));
  if (twice !== undefined) {
    return graphSentence('node_twice', {version, name: twice});
  }
  const edgeRefusal = edgesRefusal(graph.edges, names, version);
  if (edgeRefusal !== '') {
    return edgeRefusal;
  }
  const target = graph.nodes[graph.nodes.length - 1];
  if (!target.can_be_measured) {
    return graphSentence('last_node_unmeasured', {version, name: target.name});
  }
  for (const node of graph.nodes) {
    const refusal = nodeRefusal(node, version)
      || eventColumnsRefusal(node, version, node === target);
    if (refusal !== '') {
      return refusal;
    }
  }
  return loopRefusal(graph, version);
}

// Why graph.py would refuse one of `edges` between the Nodes `names`: an edge drawn twice, one
// to or from a Node not drawn, or one out of the last Node; '' where it wouldn't.
function edgesRefusal(edges, names, version) {
  for (const {cause, effect} of edges) {
    const times = edges.filter(edge => edge.cause === cause && edge.effect === effect).length;
    if (times > 1) {
      return graphSentence('edge_twice', {version, cause, effect});
    }
    const notDrawn = [cause, effect].find(end => !names.includes(end));
    if (notDrawn !== undefined) {
      return graphSentence('edge_to_no_node', {version, cause, effect, end: notDrawn});
    }
    if (cause === names[names.length - 1]) {
      return graphSentence('edge_from_last_node', {version, cause, effect});
    }
  }
  return '';
}

// Why graph.py would refuse `node`: datasets on a Node that can't be measured, no columns on
// one that can, or an exposure or a column recorded before them that it doesn't hold.
function nodeRefusal(node, version) {
  if (!node.can_be_measured && node.datasets.length > 0) {
    return graphSentence('unmeasured_with_datasets', {version, name: node.name});
  }
  const columns = columnsOf(node);
  if (node.can_be_measured && columns.length === 0) {
    return graphSentence('no_columns', {version, name: node.name});
  }
  const listed = [[node.exposures, graphSentence('as_exposure')],
    [node.recorded_before_exposure, graphSentence('as_recorded_before')]];
  for (const [names, asWhat] of listed) {
    const notHeld = names.find(column => !columns.includes(column));
    if (notHeld !== undefined) {
      return graphSentence('column_not_held',
        {version, name: node.name, column: notHeld, as_what: asWhat});
    }
  }
  return '';
}

// Why graph.py would refuse a column made from `node`'s events: on the last Node (`isLast`),
// beside a dataset with no Unit key, or its count and whether any happened both named; ''
// where it wouldn't.
function eventColumnsRefusal(node, version, isLast) {
  const made = eventColumnsOf(node.name);
  const named = columnsOf(node).filter(column => Object.values(made).includes(column));
  if (named.length === 0) {
    return '';
  }
  if (isLast) {
    return graphSentence('event_column_on_last_node',
      {version, name: node.name, column: named[0]});
  }
  const keyless = node.datasets.find(dataset => dataset.unit_key === null);
  if (keyless !== undefined) {
    return graphSentence('event_column_no_unit_key',
      {version, name: node.name, column: named[0], dataset: keyless.dataset});
  }
  if (named.includes(made.count) && named.includes(made.happened)) {
    return graphSentence('event_columns_both',
      {version, name: node.name, count: made.count, happened: made.happened});
  }
  return '';
}

// Why an effects run would refuse a Node of `graph` that names its duration without exactly
// two date columns attached; '' where it wouldn't, or where the dataset's columns.json isn't
// read, so its dates aren't known. graph.py still opens such a graph.
function durationRefusal(graph) {
  for (const node of graph.nodes) {
    const duration = eventColumnsOf(node.name).duration;
    const columns = columnsOf(node);
    const read = cleanDatasets.get(node.datasets[0]?.dataset);
    if (read === undefined || !columns.includes(duration)) {
      continue;
    }
    const dates = columns.filter(name => read.some(column => column.name === name
      && GRAPH_REQUESTS.menu_types[column.type] === 'date'));
    if (dates.length !== 2) {
      return filledSentence(DATA.graph, 'duration_dates',
        {name: node.name, duration: duration, held: dates.join(', ') || 'none'},
        'Causal graph');
    }
  }
  return '';
}

// What the page couldn't check of `graph`: the first Node naming its duration on a dataset
// whose columns.json isn't read; '' where there is none.
function durationUnread(graph) {
  for (const node of graph.nodes) {
    const dataset = node.datasets[0]?.dataset;
    if (cleanDatasets.get(dataset) === undefined
        && columnsOf(node).includes(eventColumnsOf(node.name).duration)) {
      return filledSentence(DATA.graph, 'duration_unread', {name: node.name, dataset},
        'Causal graph');
    }
  }
  return '';
}

// Why graph.py would refuse `graph` for a loop, naming the loop as graph.py walks it; '' where
// it has none.
function loopRefusal(graph, version) {
  const loop = loopIn(graph);
  if (loop.length === 0) {
    return '';
  }
  return graphSentence('loop', {version, loop: loop.join(' → ')});
}

// Why graph.py would refuse `graph`, saved as `version`, with an edge from `cause` to
// `effect` drawn: that edge drawn twice, to or from a Node not drawn, out of the last Node,
// or closing a loop; '' where it wouldn't. Only the rules on edges and loops are asked here:
// a Node is drawn before its data is attached, so the rules on Nodes wait for the save.
function newEdgeRefusal(graph, version, cause, effect) {
  const edges = [...graph.edges, {cause: cause, effect: effect}];
  const sameEdges = edges.filter(edge => edge.cause === cause && edge.effect === effect);
  const refusal = edgesRefusal(sameEdges, nodeNamesOf(graph), version);
  if (refusal !== '') {
    return refusal;
  }
  return loopRefusal({nodes: graph.nodes, edges: edges}, version);
}

// What the reader of a graph's file throws where graph.py refuses the file, in its words.
class GraphFileRefused extends Error {}

function refuseFile(source, what) {
  const again = graphSentence('again');
  throw new GraphFileRefused(graphSentence('file_refused', {source, what, again}));
}

// `value`, refused unless it is a JSON object holding exactly `keys`.
function checkedObject(value, keys, what, source) {
  const holdsExactly = isObject(value) && Object.keys(value).length === keys.length
    && keys.every(key => hasKey(value, key));
  if (!holdsExactly) {
    refuseFile(source, graphSentence('must_be_object', {what, keys: keys.join(', ')}));
  }
  return value;
}

// `value`, refused unless it is a list.
function checkedList(value, what, source) {
  if (!Array.isArray(value)) {
    refuseFile(source, graphSentence('must_be_list', {what}));
  }
  return value;
}

// `value`, refused unless it is text.
function checkedText(value, what, source) {
  if (typeof value !== 'string') {
    refuseFile(source, graphSentence('must_be_text', {what}));
  }
  return value;
}

// `value`, refused unless it is a list of texts.
function checkedTexts(value, what, source) {
  for (const each of checkedList(value, what, source)) {
    checkedText(each, graphSentence('each_of', {what}), source);
  }
  return value;
}

// The graph a file's JSON `values` hold, read as graph.py reads them, in the same order;
// throws GraphFileRefused for values of the wrong shape. PARTS names each part as a refusal
// says it.
function graphFromValues(values, source) {
  const parts = GRAPH_RULES.parts;
  const keys = GRAPH_RULES.keys;
  const graphValues = checkedObject(values, keys.graph, parts.file, source);
  const nodes = checkedList(graphValues.nodes, parts.nodes, source).map(
    each => nodeFromValues(each, source));
  const edges = checkedList(graphValues.edges, parts.edges, source).map(each => {
    const edge = checkedObject(each, keys.edge, parts.edge, source);
    return {cause: checkedText(edge.cause, parts.cause, source),
      effect: checkedText(edge.effect, parts.effect, source)};
  });
  const notes = checkedText(graphValues.notes, parts.notes, source);
  return {nodes: nodes, edges: edges, notes: notes};
}

function nodeFromValues(values, source) {
  const parts = GRAPH_RULES.parts;
  const keys = GRAPH_RULES.keys;
  const node = checkedObject(values, keys.node, parts.node, source);
  if (typeof node.can_be_measured !== 'boolean') {
    refuseFile(source, graphSentence('must_be_true_or_false'));
  }
  const datasets = checkedList(node.datasets, parts.datasets, source).map(each => {
    const dataset = checkedObject(each, keys.dataset, parts.dataset, source);
    if (dataset.unit_key !== null) {
      checkedText(dataset.unit_key, parts.unit_key, source);
    }
    return {dataset: checkedText(dataset.dataset, parts.dataset_name, source),
      columns: checkedTexts(dataset.columns, parts.dataset_columns, source),
      unit_key: dataset.unit_key};
  });
  return {name: checkedText(node.name, parts.node_name, source),
    can_be_measured: node.can_be_measured, datasets: datasets,
    exposures: checkedTexts(node.exposures, parts.exposures, source),
    recorded_before_exposure: checkedTexts(node.recorded_before_exposure,
      parts.recorded_before_exposure, source),
    notes: checkedText(node.notes, parts.node_notes, source)};
}

// The Causal graph `version` a file's `text` holds, read as graph.read_causal_graph reads it:
// {graph, refusal}, the graph null where its shape is refused, and the refusal '' where
// graph.py would read the file.
function graphFromFile(text, version) {
  if (versionRefusal(version) !== '') {
    return {graph: null, refusal: versionRefusal(version)};
  }
  let values = null;
  try {
    values = JSON.parse(text);
  } catch (error) {
    return {graph: null,
      refusal: graphSentence('not_json', {version, again: graphSentence('again')})};
  }
  try {
    const graph = graphFromValues(values, `${version}.json`);
    return {graph: graph, refusal: graphRefusal(graph, version)};
  } catch (thrown) {
    if (!(thrown instanceof GraphFileRefused)) {
      throw thrown;
    }
    return {graph: null, refusal: thrown.message};
  }
}

// The text of `graph`'s file, as graph.causal_graph_text writes it: its keys in graph.py's
// order, JSON indented by two spaces, and a newline.
function graphText(graph) {
  return JSON.stringify(graphValuesOf(graph), null, 2) + '\n';
}

// The values of `graph`'s file, its keys in graph.py's order.
function graphValuesOf(graph) {
  const nodes = graph.nodes.map(node => {
    const ordered = keysInOrder(node, GRAPH_RULES.keys.node);
    ordered.datasets = node.datasets.map(
      dataset => keysInOrder(dataset, GRAPH_RULES.keys.dataset));
    return ordered;
  });
  const values = {nodes: nodes, edges: graph.edges.map(edge => keysInOrder(edge,
    GRAPH_RULES.keys.edge)), notes: graph.notes};
  return keysInOrder(values, GRAPH_RULES.keys.graph);
}

// The version name of the graph saved as number `number`, such as causal-graph-2.
function graphVersionOf(number) {
  return `${GRAPH_FILE_START}${number}`;
}

// The name of the file the graph saved as number `number` is written to.
function graphFileName(number) {
  return `${graphVersionOf(number)}.json`;
}

// The number of the version `version`, such as 2 for causal-graph-2; 0 for a name that isn't
// a version's.
function versionNumberOf(version) {
  if (versionRefusal(version) !== '') {
    return 0;
  }
  return Number(version.slice(GRAPH_FILE_START.length));
}
"""

# The Clean datasets' columns, read from the columns.json the Toolbox writes in each one.
DATASETS_SCRIPT = r"""
// --- Clean datasets' columns -------------------------------------------------------------

// The Clean datasets whose columns.json the person read, by name: each column's name and type,
// in the dataset's order, the Split's part column left out.
const cleanDatasets = new Map();

// The columns a Clean dataset's columns.json `text` lists, each {name, type}, the Split's
// part column left out, with why it can't be read as one: {columns, problem}.
function cleanDatasetColumnsOf(text) {
  let index = null;
  try {
    index = JSON.parse(text);
  } catch (error) {
    return {columns: [], problem: `isn't JSON (${error.message}).`};
  }
  const isColumnList = isObject(index) && index.kind === CLEAN_DATASET.kind
    && Array.isArray(index.columns)
    && index.columns.every(
      entry => isObject(entry) && isText(entry.name) && isText(entry.type));
  if (!isColumnList) {
    return {columns: [], problem: "isn't a Clean dataset's columns.json, the list of its "
      + 'columns the Toolbox writes in its folder.'};
  }
  return {columns: columnsShown(index.columns), problem: ''};
}

// Each column of `entries`, {name, type}, in their order, the Split's part column left out.
function columnsShown(entries) {
  return entries.filter(entry => entry.name !== CLEAN_DATASET.part_column).map(
    entry => ({name: entry.name, type: entry.type}));
}

// Read the columns.json `file` as the columns of the Clean dataset named in its box.
async function readCleanDataset(file) {
  const name = document.getElementById('dataset-name').value.trim();
  const message = document.getElementById('dataset-message');
  if (!matchesWhole(CLEAN_DATASET.name_pattern, name) || /[\\/]/.test(name)) {
    message.textContent = `Name the Clean dataset's folder first, such as clean-orders-3: `
      + `"${name}" isn't a Clean dataset's name.`;
    return;
  }
  const read = cleanDatasetColumnsOf(await file.text());
  if (read.problem !== '') {
    message.textContent = `${file.name} ${read.problem} Choose the columns.json in ${name}.`;
    return;
  }
  cleanDatasets.set(name, read.columns);
  message.textContent = `Read the ${read.columns.length} columns of ${name}.`;
  drawCleanDatasetList();
  drawNodePanel();
  graphRequests.refreshers.forEach(refresh => refresh());
  if (!document.getElementById('plan-panel').hidden) {
    drawSnippetColumns();
  }
}

function drawCleanDatasetList() {
  const items = [...cleanDatasets].map(([name, columns]) => {
    const names = columns.map(column => column.name);
    let shown = names.slice(0, 8).join(', ');
    if (names.length > 8) {
      shown += `, and ${names.length - 8} more`;
    }
    return make('li', {}, [`${name}: ${shown}`]);
  });
  document.getElementById('dataset-list').replaceChildren(...items);
}

function startCleanDatasets() {
  document.getElementById('dataset-picker').addEventListener('change', async event => {
    if (event.target.files.length > 0) {
      await readCleanDataset(event.target.files[0]);
      event.target.value = '';
    }
  });
}
"""

# The Run plan: a CSV snippet read, the roles its columns are given in the Run file, the
# plan's shape as run_plan.py plans it from the Run file alone, and the plan the run made.
PLAN_SCRIPT = r"""
// --- The Run plan ------------------------------------------------------------------------

// The snippet read: its columns' names and its rows, which stay in the page; the columns
// ticked as Predictors, offered to a Target ticked later; and, for each control drawn for a
// column, the function that sets it from the Run file again.
const snippet = {columns: [], rows: [], predictors: new Set(), refreshers: []};
// The roles a column can be given, and their names on the page.
const ROLES = [['target', 'Target'], ['predictor', 'Predictor'],
  ['grouping', 'Grouping column'], ['period', 'Period column']];
// The table of the Run plan the run made, once the person picks it: its file and its rows.
const madePlanTable = {fileName: '', rows: []};

// The rows of a CSV `text`, each a list of its values: a value in double quotes may hold a
// comma, a line end, or a double quote written twice. A blank line is no row.
function csvRows(text) {
  const rows = [];
  let row = [];
  let value = '';
  let isQuoted = false;
  let isBlankLine = true;
  for (let index = 0; index < text.length; index += 1) {
    const character = text[index];
    const isLineEnd = character === '\n' || character === '\r';
    if (isQuoted && character === '"' && text[index + 1] === '"') {
      value += '"';
      index += 1;
    } else if (character === '"') {
      isQuoted = !isQuoted;
    } else if (isQuoted || (character !== ',' && !isLineEnd)) {
      value += character;
    } else if (character === ',') {
      row.push(value);
      value = '';
    } else {
      if (character === '\r' && text[index + 1] === '\n') {
        index += 1;
      }
      if (!isBlankLine) {
        rows.push([...row, value]);
      }
      row = [];
      value = '';
      isBlankLine = true;
      continue;
    }
    isBlankLine = false;
  }
  if (!isBlankLine) {
    rows.push([...row, value]);
  }
  return rows;
}

// What a CSV snippet's `text` holds: its header's column names, and up to the snippet's rows
// of values. `isWhole` is false where `text` is only the start of a file, whose last line may
// be cut short, so it is left out.
function snippetOf(text, isWhole) {
  let rows = csvRows(text.replace(/^\uFEFF/, ''));
  if (!isWhole && rows.length > 2) {
    rows = rows.slice(0, -1);
  }
  if (rows.length === 0) {
    return {columns: [], rows: []};
  }
  return {columns: rows[0], rows: rows.slice(1, 1 + PLAN.snippet_rows)};
}

// Whether `column` plays `role` in `runFile`: a Target, a Predictor offered for a Target, a
// Grouping column or a Period column.
function hasRole(runFile, column, role) {
  const targets = runFile.objective.targets;
  if (role === 'target') {
    return targets.some(target => target.target === column);
  }
  if (role === 'predictor') {
    return targets.some(target => target.predictors.includes(column));
  }
  if (role === 'grouping') {
    return runFile.columns.grouping_columns.includes(column);
  }
  return runFile.columns.period_columns.includes(column);
}

// Give `column` the role `role` in `runFile`, or take it away where `isOn` is false. A new
// Target is offered `predictors`, but itself; a new Predictor is offered for every Target but
// itself. Only the column's name is written, never a value of it.
function setRole(runFile, column, role, isOn, predictors) {
  const objective = runFile.objective;
  if (role === 'target' && !isOn) {
    objective.targets = objective.targets.filter(target => target.target !== column);
  } else if (role === 'target' && !hasRole(runFile, column, 'target')) {
    objective.targets.push({target: column,
      predictors: predictors.filter(name => name !== column), notes: ''});
  } else if (role === 'predictor') {
    for (const target of objective.targets) {
      target.predictors = target.predictors.filter(name => name !== column);
      if (isOn && target.target !== column) {
        target.predictors.push(column);
      }
    }
  } else if (role === 'grouping' || role === 'period') {
    const key = `${role}_columns`;
    runFile.columns[key] = runFile.columns[key].filter(name => name !== column);
    if (isOn) {
      runFile.columns[key].push(column);
    }
  }
}

// Tag `column` in `runFile` with `kind`, "category", "number" or "date", as a hint for
// prepare's Proposals; or take its tag away, for ''.
function setKind(runFile, column, kind) {
  const kinds = runFile.columns.kinds.filter(tagged => tagged.column !== column);
  if (kind !== '') {
    kinds.push({column: column, kind: kind});
  }
  runFile.columns.kinds = kinds;
}

// The type prepare gave `column`, from the Clean datasets read, those `runFile` names first:
// {type, dataset}, or null where none of them holds it.
function preparedTypeOf(runFile, column) {
  const named = runFile.inputs.clean_datasets.filter(name => cleanDatasets.has(name));
  const others = [...cleanDatasets.keys()].filter(name => !named.includes(name));
  for (const name of [...named, ...others]) {
    const entry = cleanDatasets.get(name).find(each => each.name === column);
    if (entry !== undefined) {
      return {type: entry.type, dataset: name};
    }
  }
  return null;
}

// --- The plan's shape: run_plan.py's plan from the Run file alone, sentence for sentence --

// The column roles `runFile` names, as run_plan.py reads them: its Targets, each once in
// order; its Grouping and Period columns; and each column's tagged kind, the last tag kept.
function planRolesOf(runFile) {
  const targets = [];
  for (const target of runFile.objective.targets) {
    if (!targets.includes(target.target)) {
      targets.push(target.target);
    }
  }
  const kinds = new Map(runFile.columns.kinds.map(tagged => [tagged.column, tagged.kind]));
  const hasPeriodSet = runFile.inputs.derived_sets.some(
    name => name.startsWith(`${PLAN.period_set_kind}-`));
  return {targets: targets, grouping: runFile.columns.grouping_columns,
    periods: runFile.columns.period_columns, kinds: kinds, hasPeriodSet: hasPeriodSet};
}

// The sections of the Report of a run of `workflow`, in its order: each Target, then by each
// Grouping column, each Period column, and each Grouping column within each Period column;
// only the kinds of section run_plan.MAKES names for the Workflow.
function planSectionsOf(roles, workflow) {
  const makes = PLAN_RULES.makes[workflow];
  let periods = roles.periods;
  let groupings = roles.grouping;
  if (workflow === 'explore') {
    periods = roles.hasPeriodSet
      ? periods.filter(name => roles.kinds.get(name) !== 'date') : [];
    groupings = groupings.filter(name => !periods.includes(name));
  }
  const sections = [];
  for (const target of roles.targets) {
    sections.push({target: target, grouping: null, period: null});
    for (const grouping of groupings) {
      sections.push({target: target, grouping: grouping, period: null});
    }
    for (const period of periods) {
      sections.push({target: target, grouping: null, period: period});
    }
    if (hasKey(makes, 'grouping and period')) {
      for (const grouping of groupings) {
        for (const period of periods) {
          sections.push({target: target, grouping: grouping, period: period});
        }
      }
    }
  }
  return sections.filter(section => hasKey(makes, sectionKindOf(section)));
}

// A section's name, as the Report's contents show it: "revenue", "revenue by site",
// "revenue by site within period".
function sectionNameOf(section) {
  if (section.grouping !== null && section.period !== null) {
    return `${section.target} by ${section.grouping} within ${section.period}`;
  }
  if (section.grouping !== null) {
    return `${section.target} by ${section.grouping}`;
  }
  if (section.period !== null) {
    return `${section.target} by ${section.period}`;
  }
  return section.target;
}

// Which kind of section it is, as run_plan.MAKES names each.
function sectionKindOf(section) {
  if (section.grouping !== null && section.period !== null) {
    return 'grouping and period';
  }
  if (section.grouping !== null) {
    return 'grouping';
  }
  if (section.period !== null) {
    return 'period';
  }
  return 'target';
}

// Whether `column`'s name marks it as an identifier, as column_types.is_identifier reads a
// name.
function isIdentifierName(column) {
  return PLAN.identifier_name_patterns.some(
    ([pattern, flags]) => new RegExp(pattern, flags).test(column));
}

// The plan's shape for `runFile` in a run of `workflow`, as run_plan.run_plan_result plans it
// with no Clean dataset named: each section's name and what it makes, and the checks the Run
// file alone allows, each a sentence: {sections, refuse, warn}.
function shapeOnlyPlan(runFile, workflow) {
  const roles = planRolesOf(runFile);
  const sections = planSectionsOf(roles, workflow).map(
    section => [sectionNameOf(section), PLAN_RULES.makes[workflow][sectionKindOf(section)]]);
  const refuse = [];
  const warn = [];
  for (const column of roles.grouping) {
    if (roles.targets.includes(column)) {
      refuse.push(sentenceOf('run_plan', 'target_grouping', {column}));
    } else if (roles.kinds.get(column) === 'number') {
      const values = sentenceOf('run_plan', 'each_value');
      warn.push(sentenceOf('run_plan', 'number_grouping', {column, values}));
    } else if (isIdentifierName(column)) {
      warn.push(sentenceOf('run_plan', 'identifier_name', {column}));
    }
  }
  for (const column of roles.periods) {
    const kind = roles.kinds.get(column);
    if (kind === 'category' || kind === 'number') {
      const whatItIs = sentenceOf('run_plan', 'tagged', {kind});
      refuse.push(sentenceOf('run_plan', 'period_refused', {column, what_it_is: whatItIs}));
    }
  }
  return {sections: sections, refuse: refuse, warn: warn};
}

// --- The Run plan panel ------------------------------------------------------------------

// Read a CSV file's snippet: only its start, where it is larger than that.
async function readSnippetFile(file) {
  const text = await file.slice(0, PLAN.snippet_bytes).text();
  showSnippet(snippetOf(text, file.size <= PLAN.snippet_bytes), file.name);
}

// Show what a snippet `read` from `source` holds, its columns each with its type or tag, its
// roles and its example values. Its rows stay in the page.
function showSnippet(read, source) {
  snippet.columns = read.columns;
  snippet.rows = read.rows;
  snippet.predictors = new Set(current.edited.objective.targets.flatMap(
    target => target.predictors));
  let message = `Read ${source}: ${read.columns.length} columns, and ${read.rows.length} `
    + 'rows shown as example values. Tick each column\'s roles below; only column names, '
    + 'their roles and the kinds you tag go into the Run file.';
  if (read.columns.length === 0) {
    message = `${source} holds no header row, so there are no columns to read.`;
  }
  const twice = repeated(read.columns);
  if (twice.length > 0) {
    message += ` The header names ${listed(twice, 'and')} more than once: give each column `
      + 'its own name in the data.';
  }
  document.getElementById('snippet-message').textContent = message;
  drawSnippetColumns();
}

// Draw the snippet's columns: one row each, with its type or tag, its roles and its example
// values.
function drawSnippetColumns() {
  snippet.refreshers = [];
  const holder = document.getElementById('snippet-columns');
  if (snippet.columns.length === 0) {
    holder.replaceChildren();
    return;
  }
  const headings = ['Column', 'Type, or a kind you tag', ...ROLES.map(([, words]) => words),
    'Example values'];
  const head = make('tr', {}, headings.map(heading => make('th', {scope: 'col'}, [heading])));
  const rows = snippet.columns.map((column, index) => make('tr', {}, [
    make('th', {scope: 'row'}, [column]),
    make('td', {}, [typeElement(column)]),
    ...ROLES.map(([role, words]) => make('td', {}, [roleBox(column, role, words)])),
    make('td', {className: 'examples'}, [examplesOf(index)])]));
  const help = make('p', {className: 'help'}, ['A column ticked as a Predictor is a '
    + 'Predictor of every Target but itself; ticked before any Target, it waits here until you '
    + 'tick one. Where no Clean dataset read above holds a column, tag its kind (category, '
    + 'number or date) as a hint, until the prepare Workflow types it.']);
  holder.replaceChildren(help, make('table', {className: 'plan-table'},
    [make('thead', {}, [head]), make('tbody', {}, rows)]));
  refreshRunPlan();
}

// The type prepare gave `column`, or, where no Clean dataset read holds it, a tag to choose.
function typeElement(column) {
  const prepared = preparedTypeOf(current.edited, column);
  if (prepared !== null) {
    return make('span', {}, [`${prepared.type}, as prepare typed it in ${prepared.dataset}`]);
  }
  const options = [make('option', {value: '', textContent: 'No kind tagged'}, []),
    ...ALLOWED_VALUES.kinds.map(kind => make('option', {value: kind, textContent: kind}, []))];
  const box = make('select', {}, options);
  box.setAttribute('aria-label', `The kind you tag ${column} with`);
  box.addEventListener('change', () => {
    setKind(current.edited, column, box.value);
    drawRunFilePanels();
  });
  snippet.refreshers.push(() => {
    const tagged = current.edited.columns.kinds.find(each => each.column === column);
    box.value = '';
    if (tagged !== undefined) {
      box.value = tagged.kind;
    }
  });
  return box;
}

// The box that gives `column` the role `role`, named `words` on the page.
function roleBox(column, role, words) {
  const box = make('input', {type: 'checkbox'}, []);
  box.setAttribute('aria-label', `${column}: ${words}`);
  box.addEventListener('change', () => {
    if (role === 'predictor' && box.checked) {
      snippet.predictors.add(column);
    } else if (role === 'predictor') {
      snippet.predictors.delete(column);
    }
    setRole(current.edited, column, role, box.checked, [...snippet.predictors]);
    drawRunFilePanels();
  });
  snippet.refreshers.push(() => {
    box.checked = hasRole(current.edited, column, role);
    if (role === 'predictor' && current.edited.objective.targets.length === 0) {
      box.checked = snippet.predictors.has(column);
    }
  });
  return box;
}

// The example values of the snippet's column number `index`, an empty one shown as such.
function examplesOf(index) {
  const values = snippet.rows.filter(row => index < row.length).map(row => {
    if (row[index] === '') {
      return '(empty)';
    }
    return row[index];
  });
  return values.join(' · ');
}

// Set each control of the snippet's columns from the Run file again, and draw the plan's
// shape again: called on every edit.
function refreshRunPlan() {
  for (const refresh of snippet.refreshers) {
    refresh();
  }
  drawPlanShape();
}

// A plan's refusals and warnings, each a line saying what it means for the Decision.
function checkLines(refuse, warn, everyCheck) {
  const lines = [
    ...refuse.map(sentence => make('p', {className: 'check-line'},
      ['Refused, so the run can\'t go ahead with this plan: ' + sentence])),
    ...warn.map(sentence => make('p', {className: 'check-line'},
      ['Warning, so the Run plan\'s Decision needs your reason: ' + sentence]))];
  if (lines.length === 0) {
    return [make('p', {}, [`${everyCheck} passed.`])];
  }
  return lines;
}

function drawPlanShape() {
  const holder = document.getElementById('plan-shape');
  const runFile = current.edited;
  const problems = [...objectiveProblems(runFile.objective), ...inputsProblems(runFile.inputs),
    ...columnsProblems(runFile.columns)];
  if (problems.length > 0) {
    holder.replaceChildren(make('p', {className: 'help'}, ['The plan\'s shape shows once the '
      + 'Objective, the Inputs and the Columns have nothing to fix: see the list under "Save '
      + 'the edit".']));
    return;
  }
  const plan = shapeOnlyPlan(runFile, runFile.workflow);
  let counts = 'This is the Run plan the run will make, worked out here from the Run file '
    + 'alone. With no Clean dataset named in the Inputs yet, it has no counts.';
  if (runFile.inputs.clean_datasets.length > 0) {
    counts = `The run's own Run plan counts each section's rows, Units and groups in `
      + `${runFile.inputs.clean_datasets.join(', ')}, and checks each column's values too.`;
  }
  const parts = [make('p', {className: 'help'}, [counts])];
  if (plan.sections.length === 0) {
    parts.push(make('p', {}, ['No Target is named yet, so the plan has no sections: tick a '
      + 'column as a Target above, or name one under Objective.']));
  } else {
    parts.push(planTable(['Section', 'What it makes'], plan.sections, []),
      make('p', {className: 'help'}, [PLAN.shape_caption]));
  }
  parts.push(...checkLines(plan.refuse, plan.warn, 'Every check the Run file alone can run'));
  holder.replaceChildren(...parts);
}

// A table with `headings` over `rows` of text, the columns numbered in `numbers` set as
// numbers.
function planTable(headings, rows, numbers) {
  const head = make('tr', {}, headings.map(heading => make('th', {scope: 'col'}, [heading])));
  const body = rows.map(row => make('tr', {}, row.map((value, index) => {
    if (numbers.includes(index)) {
      return make('td', {className: 'num'}, [value]);
    }
    return make('td', {}, [value]);
  })));
  return make('table', {className: 'plan-table'},
    [make('thead', {}, [head]), make('tbody', {}, body)]);
}

// Draw the Run plan the run made, if it has: its evidence and checks, and its table with its
// counts once the person picks the table's file. Drawn when a Run file opens, since only the
// Toolbox writes a Proposal.
function drawPlanMade() {
  const holder = document.getElementById('plan-made');
  const proposal = current.edited.proposals.find(each => each.id === PLAN.proposal_id);
  if (proposal === undefined) {
    holder.replaceChildren(make('p', {className: 'help'}, ['The run hasn\'t made its Run plan '
      + 'yet. run.go() makes it first, then waits for your Decision on it, under Proposals '
      + 'and Decisions.']));
    return;
  }
  const picker = make('input', {type: 'file', accept: '.csv,text/csv'}, []);
  picker.addEventListener('change', async () => {
    if (picker.files.length > 0) {
      readMadePlanTable(picker.files[0].name, await picker.files[0].text());
    }
  });
  const parts = [make('p', {}, [proposal.evidence]),
    ...checkLines(proposal.refuse, proposal.warn, 'Every check'),
    make('p', {className: 'help'}, ['Answer it under Proposals and Decisions.']),
    labelled({label: 'Its table, of each section\'s counts', help: 'Choose '
      + 'packet/table/run-plan.csv in the run\'s folder to see the counts here.'}, picker,
    PLAN.table_id),
    make('p', {className: 'help', id: 'plan-table-message'}, [madePlanTable.fileName])];
  if (madePlanTable.rows.length > 0) {
    parts.push(madePlanTableElement(proposal));
  }
  holder.replaceChildren(...parts);
}

// Read the file `fileName`, whose text is `text`, as the table of the Run plan the run made.
function readMadePlanTable(fileName, text) {
  const rows = csvRows(text.replace(/^\uFEFF/, ''));
  if (rows.length === 0 || rows[0].join(',') !== PLAN.table_columns.join(',')) {
    madePlanTable.fileName = `${fileName} isn't the Run plan's table: its header isn't `
      + `${PLAN.table_columns.join(', ')}. Choose packet/table/run-plan.csv in the run's `
      + 'folder.';
    madePlanTable.rows = [];
  } else {
    madePlanTable.fileName = `Read ${fileName}.`;
    madePlanTable.rows = rows.slice(1);
  }
  drawPlanMade();
}

// The table of the Run plan the run made, with its caption: from the Run file alone where it
// named no Clean dataset, and otherwise counted.
function madePlanTableElement(proposal) {
  let caption = PLAN.counted_captions[current.edited.workflow];
  const named = proposal.change.clean_datasets;
  if (Array.isArray(named) && named.length === 0) {
    caption = PLAN.shape_caption;
  } else if (current.edited.workflow === 'explore') {
    const period = PLAN.table_columns.indexOf('period_column');
    if (madePlanTable.rows.some(row => row[period] !== '')) {
      caption += PLAN.period_fits_caption;
    }
  }
  const numbers = PLAN_RULES.counts.map(count => PLAN.table_columns.indexOf(count));
  return make('div', {}, [make('p', {}, [make('b', {}, ['The Run plan\'s table.']), ' ',
    caption]), planTable(PLAN.table_columns, madePlanTable.rows, numbers)]);
}

function startRunPlan() {
  document.getElementById('snippet-picker').addEventListener('change', async event => {
    if (event.target.files.length > 0) {
      await readSnippetFile(event.target.files[0]);
      event.target.value = '';
    }
  });
  document.getElementById('read-snippet').addEventListener('click', () => {
    const pasted = document.getElementById('snippet-text').value;
    showSnippet(snippetOf(pasted.slice(0, PLAN.snippet_bytes),
      pasted.length <= PLAN.snippet_bytes), 'the pasted lines');
  });
}
"""

# The Causal graph's panel: the drawing, its side panel, the edges, opening and saving.
GRAPH_PANEL_SCRIPT = r"""
// --- The Causal graph's panel ------------------------------------------------------------

// The graph being drawn, in its file's shape; the latest version opened, which a save comes
// after; the chosen Node, whose side panel shows; and an edge being dragged: the Node it
// starts at, where the pointer went down, and whether it has moved since.
const drawing = {graph: {nodes: [], edges: [], notes: ''}, latestOpened: 0, chosen: null,
  dragFrom: null, dragStart: null, dragMoved: false, keptForEdit: []};
// The drawing's sizes, in its own units: each Node's box, the gap between two, the margin,
// the drawing's least width and its height, and how far an edge between Nodes further apart
// arcs, for each Node it passes. The boxes' width, gap and margin, and the longest name a box
// shows, are the Report's (charts_findings.py), so the Report draws the same layout.
const NODE_WIDTH = 170;
const NODE_HEIGHT = 48;
const NODE_GAP = 30;
const DRAWING_MARGIN = 16;
const DRAWING_LEAST_WIDTH = 480;
const DRAWING_HEIGHT = 260;
const NODE_TOP = (DRAWING_HEIGHT - NODE_HEIGHT) / 2;
const ARC_RISE = 36;
const ARROW_LENGTH = 9;
// The most characters of a Node's name its box shows; the whole name is its title.
const LONGEST_LABEL = 22;
// How far, in the drawing's units, the pointer moves before a press on a Node is a drag.
const DRAG_DISTANCE = 4;

// The left edge of the Node in place `index`, left to right.
function nodeLeft(index) {
  return DRAWING_MARGIN + index * (NODE_WIDTH + NODE_GAP);
}

// The version the graph will be saved as, from its box: {number, problem}, the problem ''
// where it can be saved as that version.
function versionToSave() {
  const text = document.getElementById('graph-version').value.trim();
  const next = drawing.latestOpened + 1;
  if (!/^[1-9][0-9]*$/.test(text)) {
    return {number: next, problem: `Write the version as a whole number, such as `
      + `${next}.`};
  }
  const number = Number(text);
  if (number <= drawing.latestOpened) {
    return {number: number, problem: `The Study holds versions up to `
      + `${graphVersionOf(drawing.latestOpened)}, the latest you opened, and a version is `
      + `never written over: save as ${next} or later.`};
  }
  return {number: number, problem: ''};
}

// Draw the graph again, list its edges, and say whether it can be saved.
function refreshGraph() {
  drawGraph();
  drawEdges();
  const version = versionToSave();
  let refusal = version.problem;
  if (refusal === '') {
    refusal = graphRefusal(drawing.graph, graphVersionOf(version.number));
  }
  let message = `Nothing to fix: ready to save as ${graphFileName(version.number)}.`;
  if (refusal !== '') {
    message = 'The Toolbox would refuse to save this graph: ' + refusal;
  } else {
    refusal = durationRefusal(drawing.graph);
    if (refusal !== '') {
      message = 'An effects run would refuse this graph: ' + refusal;
    } else {
      message = [message, durationUnread(drawing.graph)].join(' ').trim();
    }
  }
  document.getElementById('graph-check').textContent = message;
  document.getElementById('save-graph').disabled = refusal !== '';
}

function drawGraph() {
  const graph = drawing.graph;
  const width = Math.max(DRAWING_LEAST_WIDTH, nodeLeft(graph.nodes.length) - NODE_GAP
    + DRAWING_MARGIN);
  const svg = document.getElementById('graph-drawing');
  svg.setAttribute('viewBox', `0 0 ${width} ${DRAWING_HEIGHT}`);
  if (graph.nodes.length === 0) {
    svg.replaceChildren(svgElement('text', {class: 'empty-note', x: DRAWING_MARGIN,
      y: DRAWING_HEIGHT / 2}, ['No Node yet: add one above.']));
    return;
  }
  const edges = graph.edges.flatMap(edge => edgeMarks(graph, edge));
  const nodes = graph.nodes.map((node, index) => nodeMark(graph, node, index));
  svg.replaceChildren(...edges, ...nodes);
}

// What a Node's box says under its name: whether it holds the Target, can't be measured, has
// no data yet or no Unit key, or how many columns measure it.
function nodeNoteOf(graph, node, index) {
  const columns = columnsOf(node).length;
  if (index === graph.nodes.length - 1) {
    return "the Target's Node";
  }
  if (!node.can_be_measured) {
    return "can't be measured";
  }
  if (columns === 0) {
    return 'no data attached yet';
  }
  if (node.datasets.every(dataset => dataset.unit_key === null)) {
    return 'no Unit key';
  }
  if (columns === 1) {
    return '1 column';
  }
  return `${columns} columns`;
}

// A Node's box in the drawing, at its place in time order, which can be chosen and dragged.
function nodeMark(graph, node, index) {
  const classes = ['node'];
  if (index === graph.nodes.length - 1) {
    classes.push('target');
  }
  if (!node.can_be_measured) {
    classes.push('unmeasured');
  }
  const isKeyless = node.can_be_measured && node.datasets.length > 0
    && node.datasets.every(dataset => dataset.unit_key === null);
  if (isKeyless) {
    classes.push('keyless');
  }
  if (node.name === drawing.chosen) {
    classes.push('lit');
  }
  let label = node.name;
  if (label.length > LONGEST_LABEL) {
    label = label.slice(0, LONGEST_LABEL - 1) + '…';
  }
  const note = nodeNoteOf(graph, node, index);
  const mark = svgElement('g', {class: classes.join(' '), tabindex: 0, role: 'button',
    transform: `translate(${nodeLeft(index)} ${NODE_TOP})`,
    'aria-label': `${node.name}, Node ${index + 1} of ${graph.nodes.length}, ${note}`}, [
    svgElement('title', {}, [node.name]),
    svgElement('rect', {width: NODE_WIDTH, height: NODE_HEIGHT, rx: 6}, []),
    svgElement('text', {x: 8, y: 20}, [label]),
    svgElement('text', {class: 'findings', x: 8, y: 38}, [note])]);
  mark.dataset.node = node.name;
  mark.addEventListener('pointerdown', event => startDrag(event, node.name));
  mark.addEventListener('keydown', event => {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      chooseNode(node.name, true);
    }
  });
  return mark;
}

// Where an edge from the Node in place `fromIndex` to the one in `toIndex` runs: its start,
// the point it bends towards, and its end. An edge between neighbours is straight; a longer
// one arcs over the Nodes when it runs forward in time and under them when it runs back,
// higher the further it goes.
function edgeLine(fromIndex, toIndex) {
  const direction = Math.sign(toIndex - fromIndex);
  const span = Math.abs(toIndex - fromIndex);
  const fromX = nodeLeft(fromIndex) + NODE_WIDTH / 2;
  const toX = nodeLeft(toIndex) + NODE_WIDTH / 2;
  if (span === 1) {
    const middle = NODE_TOP + NODE_HEIGHT / 2;
    const start = {x: fromX + direction * NODE_WIDTH / 2, y: middle};
    const end = {x: toX - direction * NODE_WIDTH / 2, y: middle};
    return {start: start, bend: {x: (start.x + end.x) / 2, y: middle}, end: end};
  }
  let side = -1;
  let y = NODE_TOP;
  if (direction < 0) {
    side = 1;
    y = NODE_TOP + NODE_HEIGHT;
  }
  const rise = Math.min(ARC_RISE * span, 2 * (NODE_TOP - 8));
  const start = {x: fromX + direction * 12, y: y};
  const end = {x: toX - direction * 12, y: y};
  return {start: start, bend: {x: (start.x + end.x) / 2, y: y + side * rise}, end: end};
}

// An edge's line and its arrowhead, pointing at the Node it ends at.
function edgeMarks(graph, edge) {
  const names = nodeNamesOf(graph);
  const line = edgeLine(names.indexOf(edge.cause), names.indexOf(edge.effect));
  const {start, bend, end} = line;
  const length = Math.hypot(end.x - bend.x, end.y - bend.y);
  const along = {x: (end.x - bend.x) / length, y: (end.y - bend.y) / length};
  const base = {x: end.x - along.x * ARROW_LENGTH, y: end.y - along.y * ARROW_LENGTH};
  const half = ARROW_LENGTH / 2;
  const arrow = `M${end.x} ${end.y} L${base.x - along.y * half} ${base.y + along.x * half} `
    + `L${base.x + along.y * half} ${base.y - along.x * half} Z`;
  const title = svgElement('title', {}, [`From ${edge.cause} to ${edge.effect}`]);
  return [svgElement('path', {class: 'edge',
    d: `M${start.x} ${start.y} Q${bend.x} ${bend.y} ${end.x} ${end.y}`}, [title]),
  svgElement('path', {class: 'arrowhead', d: arrow}, [])];
}

// --- Choosing, dragging and drawing edges --------------------------------------------------

// Choose the Node `name`, whose side panel then shows; `fromKeyboard` keeps the keyboard on it.
function chooseNode(name, fromKeyboard) {
  drawing.chosen = name;
  drawGraph();
  drawNodePanel();
  if (fromKeyboard) {
    const mark = [...document.querySelectorAll('#graph-drawing .node')].find(
      each => each.dataset.node === name);
    mark.focus();
  }
}

// Where the pointer of `event` is, in the drawing's units.
function pointInDrawing(event) {
  const svg = document.getElementById('graph-drawing');
  return new DOMPoint(event.clientX, event.clientY).matrixTransform(
    svg.getScreenCTM().inverse());
}

function startDrag(event, name) {
  if (event.button !== 0) {
    return;
  }
  event.preventDefault();
  drawing.dragFrom = name;
  drawing.dragStart = pointInDrawing(event);
  drawing.dragMoved = false;
}

// Draw the edge being dragged, from its Node to the pointer.
function moveDrag(event) {
  if (drawing.dragFrom === null) {
    return;
  }
  const point = pointInDrawing(event);
  const distance = Math.hypot(point.x - drawing.dragStart.x, point.y - drawing.dragStart.y);
  if (distance > DRAG_DISTANCE) {
    drawing.dragMoved = true;
  }
  if (!drawing.dragMoved) {
    return;
  }
  const index = nodeNamesOf(drawing.graph).indexOf(drawing.dragFrom);
  const fromX = nodeLeft(index) + NODE_WIDTH / 2;
  const fromY = NODE_TOP + NODE_HEIGHT / 2;
  let line = document.getElementById('drag-line');
  if (line === null) {
    line = svgElement('path', {id: 'drag-line', class: 'edge drag'}, []);
    document.getElementById('graph-drawing').append(line);
  }
  line.setAttribute('d', `M${fromX} ${fromY} L${point.x} ${point.y}`);
}

function stopDrag() {
  drawing.dragFrom = null;
  const line = document.getElementById('drag-line');
  if (line !== null) {
    line.remove();
  }
}

// End a press on a Node: dropped on another Node, it draws an edge from the first; let go
// where it started, it chooses the Node.
function endDrag(event) {
  if (drawing.dragFrom === null) {
    return;
  }
  const from = drawing.dragFrom;
  stopDrag();
  const mark = event.target.closest('.node');
  if (mark === null) {
    return;
  }
  const to = mark.dataset.node;
  if (to === from && !drawing.dragMoved) {
    chooseNode(from, false);
  } else if (to !== from) {
    drawEdge(from, to);
  }
}

function showGraphMessage(message) {
  document.getElementById('graph-message').textContent = message;
}

// Draw the edge from `cause` to `effect`, unless the Toolbox would refuse it.
function drawEdge(cause, effect) {
  const version = graphVersionOf(versionToSave().number);
  const refusal = newEdgeRefusal(drawing.graph, version, cause, effect);
  if (refusal !== '') {
    showGraphMessage(`The edge from "${cause}" to "${effect}" isn't drawn, since the Toolbox `
      + `would refuse it: ${refusal}`);
    return;
  }
  drawing.graph.edges.push({cause: cause, effect: effect});
  showGraphMessage(`Drew the edge from "${cause}" to "${effect}".`);
  refreshGraph();
}

// List each edge with a button that removes it, and offer every Node in the boxes that
// draw one.
function drawEdges() {
  const items = drawing.graph.edges.map((edge, index) => {
    const remove = make('button', {type: 'button', textContent: 'Remove'}, []);
    remove.setAttribute('aria-label', `Remove the edge from ${edge.cause} to ${edge.effect}`);
    remove.addEventListener('click', () => {
      drawing.graph.edges.splice(index, 1);
      showGraphMessage(`Removed the edge from "${edge.cause}" to "${edge.effect}".`);
      refreshGraph();
      document.getElementById('add-edge').focus();
    });
    return make('li', {}, [`From "${edge.cause}" to "${edge.effect}" `, remove]);
  });
  document.getElementById('graph-edges').replaceChildren(...items);
  for (const id of ['edge-cause', 'edge-effect']) {
    const box = document.getElementById(id);
    const before = box.value;
    box.replaceChildren(...nodeNamesOf(drawing.graph).map(
      name => make('option', {value: name, textContent: name}, [])));
    if (nodeNamesOf(drawing.graph).includes(before)) {
      box.value = before;
    }
  }
}

// --- The Nodes ---------------------------------------------------------------------------

// Why `name` can't name a Node, other than the Node `except`: '' where it can.
function nodeNameProblem(name, except) {
  if (name === '') {
    return 'Name the Node first, such as "Staffing".';
  }
  if (nodeNamesOf(drawing.graph).some(each => each === name && each !== except)) {
    return `There is a Node named "${name}" already: give each Node its own name.`;
  }
  return '';
}

function addNode() {
  const box = document.getElementById('new-node-name');
  const name = box.value.trim();
  const problem = nodeNameProblem(name, null);
  if (problem !== '') {
    showGraphMessage(problem);
    return;
  }
  drawing.graph.nodes.push({name: name, can_be_measured: true, datasets: [], exposures: [],
    recorded_before_exposure: [], notes: ''});
  box.value = '';
  showGraphMessage(`Added "${name}" at the right-hand end. Attach its data in the side panel.`);
  drawing.chosen = name;
  redrawGraphAndPanel();
}

// Draw the graph the search found, `proposal`'s change, in the panel, to be saved as the
// version it names: each Node as the graph drawn here holds it, its data attached, or with
// none where it holds no such Node; the edges found; and the notes the search wrote, whole.
function drawFoundGraph(proposal) {
  const drawn = new Map(drawing.graph.nodes.map(node => [node.name, node]));
  const unattached = proposal.change.nodes.filter(name => !drawn.has(name));
  drawing.graph = {
    nodes: proposal.change.nodes.map(name => foundNode(drawn, name)),
    edges: proposal.change.edges.map(edge => ({cause: edge.cause, effect: edge.effect})),
    notes: proposal.change.notes};
  drawing.chosen = null;
  document.getElementById('graph-notes').value = drawing.graph.notes;
  const number = versionNumberOf(proposal.change.version);
  if (number > drawing.latestOpened) {
    document.getElementById('graph-version').value = String(number);
  }
  let message = 'Drew the graph the search found, with its notes as the search wrote them.';
  if (unattached.length > 0) {
    message += ` Attach the data of ${unattached.join(', ')} in the side panel: the graph `
      + 'drawn here had no such Node.';
  }
  showGraphMessage(message);
  redrawGraphAndPanel();
}

// The Node `name` of a found graph: a copy of the one `drawn` holds, or a new one with no
// data attached.
function foundNode(drawn, name) {
  if (drawn.has(name)) {
    return JSON.parse(JSON.stringify(drawn.get(name)));
  }
  return {name: name, can_be_measured: true, datasets: [], exposures: [],
    recorded_before_exposure: [], notes: ''};
}

// Draw everything that shows the graph again, after a change to its Nodes.
function redrawGraphAndPanel() {
  refreshGraph();
  drawNodePanel();
}

function chosenNode() {
  return drawing.graph.nodes.find(node => node.name === drawing.chosen);
}

// Draw the side panel of the chosen Node, keeping the keyboard on the control it was on.
function drawNodePanel() {
  const panel = document.getElementById('node-panel');
  let focusKey = '';
  if (panel.contains(document.activeElement)) {
    focusKey = document.activeElement.dataset.focusKey;
  }
  const node = chosenNode();
  if (node === undefined) {
    panel.replaceChildren(make('p', {className: 'help'}, ['Choose a Node in the drawing to '
      + 'attach its data here: click it, or press Enter on it.']));
    return;
  }
  panel.replaceChildren(make('h3', {}, [node.name]), ...placeParts(node),
    measuredField(node), ...node.datasets.map((dataset, index) => datasetField(node, dataset,
      index)), ...attachParts(node), ...listedFields(node), nodeNotesField(node),
    keyed(make('button', {type: 'button', textContent: 'Remove this Node and its edges'}, []),
      'remove-node', () => removeNode(node)));
  const focused = [...panel.querySelectorAll('[data-focus-key]')].find(
    control => control.dataset.focusKey === focusKey);
  if (focused !== undefined) {
    focused.focus();
  }
}

// `control`, marked with `focusKey` so a redraw keeps the keyboard on it, and given `action`
// to run when it is clicked, if any.
function keyed(control, focusKey, action) {
  control.dataset.focusKey = focusKey;
  if (action !== null) {
    control.addEventListener('click', action);
  }
  return control;
}

// Where the Node sits in time order, its name, and the buttons that move it.
function placeParts(node) {
  const names = nodeNamesOf(drawing.graph);
  const index = names.indexOf(node.name);
  let place = `Node ${index + 1} of ${names.length}, left to right in time order.`;
  if (index === names.length - 1) {
    place += ' The last Node holds the Target.';
  }
  const nameBox = make('input', {type: 'text', value: node.name}, []);
  const rename = keyed(make('button', {type: 'button', textContent: 'Rename'}, []),
    'rename', () => renameNode(node, nameBox.value.trim()));
  const earlier = keyed(make('button', {type: 'button', textContent: 'Move earlier (left)',
    disabled: index === 0}, []), 'earlier', () => moveNode(index, -1));
  const later = keyed(make('button', {type: 'button', textContent: 'Move later (right)',
    disabled: index === names.length - 1}, []), 'later', () => moveNode(index, 1));
  return [make('p', {className: 'help'}, [place]),
    labelled({label: 'Name', help: ''}, nameBox, 'name'), rename, ' ', earlier, ' ', later];
}

function renameNode(node, name) {
  const problem = nodeNameProblem(name, node.name);
  if (problem !== '') {
    showGraphMessage(problem);
    return;
  }
  for (const edge of drawing.graph.edges) {
    if (edge.cause === node.name) {
      edge.cause = name;
    }
    if (edge.effect === node.name) {
      edge.effect = name;
    }
  }
  renameEventColumns(node, name);
  showGraphMessage(`Renamed "${node.name}" to "${name}".`);
  node.name = name;
  drawing.chosen = name;
  redrawGraphAndPanel();
}

// Give each column made from `node`'s events its name under the Node's new name, `name`,
// wherever the Node lists it.
function renameEventColumns(node, name) {
  const renamed = eventColumnsOf(name);
  const newNames = new Map(Object.entries(eventColumnsOf(node.name)).map(
    ([holds, column]) => [column, renamed[holds]]));
  const inNewNames = columns => columns.map(column => newNames.get(column) ?? column);
  for (const dataset of node.datasets) {
    dataset.columns = inNewNames(dataset.columns);
  }
  node.exposures = inNewNames(node.exposures);
  node.recorded_before_exposure = inNewNames(node.recorded_before_exposure);
}

// Move the Node in place `index` one place earlier (`step` -1) or later (1) in time order.
function moveNode(index, step) {
  const nodes = drawing.graph.nodes;
  [nodes[index], nodes[index + step]] = [nodes[index + step], nodes[index]];
  redrawGraphAndPanel();
}

function removeNode(node) {
  drawing.graph.nodes = drawing.graph.nodes.filter(each => each !== node);
  drawing.graph.edges = drawing.graph.edges.filter(
    edge => edge.cause !== node.name && edge.effect !== node.name);
  drawing.chosen = null;
  showGraphMessage(`Removed "${node.name}" and its edges.`);
  redrawGraphAndPanel();
  document.getElementById('new-node-name').focus();
}

// A box ticked where `node` can be measured.
function measuredField(node) {
  const box = keyed(make('input', {type: 'checkbox', checked: node.can_be_measured}, []),
    'measured', null);
  box.addEventListener('change', () => {
    node.can_be_measured = box.checked;
    redrawGraphAndPanel();
  });
  return checkboxLabelled(box, 'It can be measured (can_be_measured)', 'Untick it for a '
    + 'business quantity no Clean dataset measures, such as market conditions: it is drawn '
    + 'with no dataset attached. The Toolbox still reads its edges.');
}

// The columns of the Clean dataset `name` a Node may attach: those read from its
// columns.json, then any the graph attaches that it doesn't list.
function attachableColumnsOf(name, attached) {
  let columns = [];
  if (cleanDatasets.has(name)) {
    columns = cleanDatasets.get(name).map(column => column.name);
  }
  return [...columns, ...attached.filter(column => !columns.includes(column))];
}

// The columns made from `node`'s events that `dataset`'s boxes offer: each one it names
// already, and, on a Node with a Unit key that isn't the last, its count, whether any happened
// and, where the dataset isn't known to hold fewer than two date columns, the hours there.
function eventColumnsOffered(node, dataset) {
  const isLast = drawing.graph.nodes[drawing.graph.nodes.length - 1] === node;
  const read = cleanDatasets.get(dataset.dataset);
  const hasStartAndEnd = read === undefined
    || read.filter(column => GRAPH_REQUESTS.menu_types[column.type] === 'date').length >= 2;
  return Object.entries(eventColumnsOf(node.name)).filter(
    ([holds, column]) => dataset.columns.includes(column)
      || (dataset.unit_key !== null && !isLast && (holds !== 'duration' || hasStartAndEnd))
  ).map(([, column]) => column);
}

// The boxes that name what an effects run makes from `node`'s events in `dataset`, `boxOf`
// making each; none where nothing is offered.
function eventColumnParts(offered, boxOf) {
  if (offered.length === 0) {
    return [];
  }
  return [make('p', {className: 'help'}, ['An effects run can also read each Unit\'s events '
    + 'here: how many there were (count), whether there were any '
    + '(happened), or the hours from the first start to the last end, the time between events '
    + 'included (duration). Only events known before the Unit\'s outcome count: its time is '
    + 'the outcome time column that the Run file names, else the date that prepare split the '
    + 'Target\'s dataset on. An event of the outcome\'s own day also counts where one of '
    + 'the two has only a date, with no hour, and the Report warns of it. '
    + 'Tick count or happened, not both. To estimate the influence of '
    + 'the one you tick here, tick it below too, under Columns to estimate the influence of.']),
  make('p', {className: 'help'}, ['For the duration, also tick the start and the end above, '
    + 'and no other date. Every column of this Node then leaves out an event that hadn\'t '
    + 'ended before the outcome, even one that started before it.']),
  ...offered.map(boxOf)];
}

// One dataset attached to `node`: a box for each of its columns, its Unit key, a box for each
// column that can be made from its events, and a button that detaches it.
function datasetField(node, dataset, index) {
  const made = Object.values(eventColumnsOf(node.name));
  const columns = attachableColumnsOf(dataset.dataset,
    dataset.columns.filter(column => !made.includes(column)));
  const offered = eventColumnsOffered(node, dataset);
  const boxOf = column => {
    const isAttached = dataset.columns.includes(column);
    const box = keyed(make('input', {type: 'checkbox', checked: isAttached}, []),
      `column-${index}-${column}`, null);
    box.addEventListener('change', () => {
      dataset.columns = columnsTicked([...columns, ...offered], dataset.columns, column,
        box.checked);
      keepListedColumns(node);
      redrawGraphAndPanel();
    });
    return make('label', {className: 'inline-label'}, [box, ' ' + column]);
  };
  const unitKey = keyed(make('select', {}, [make('option', {value: '', textContent: 'No Unit '
    + 'key'}, []), ...columns.map(column => make('option', {value: column, textContent: column},
    []))]), `unit-key-${index}`, null);
  unitKey.value = '';
  if (dataset.unit_key !== null) {
    unitKey.value = dataset.unit_key;
  }
  unitKey.addEventListener('change', () => {
    dataset.unit_key = null;
    if (unitKey.value !== '') {
      dataset.unit_key = unitKey.value;
    }
    redrawGraphAndPanel();
  });
  const detach = keyed(make('button', {type: 'button', textContent: 'Detach this dataset'},
    []), `detach-${index}`, () => {
    node.datasets.splice(index, 1);
    keepListedColumns(node);
    redrawGraphAndPanel();
  });
  let help = 'The columns of it that measure this Node.';
  if (!cleanDatasets.has(dataset.dataset)) {
    help += ` Read ${dataset.dataset}'s columns.json above to tick others.`;
  }
  return make('fieldset', {}, [legendOf(dataset.dataset, 'datasets'),
    make('p', {className: 'help'}, [help]), ...columns.map(boxOf),
    labelled({label: 'Unit key', help: 'The column that names each Unit in this dataset, such '
      + 'as an order number.'}, unitKey, 'unit_key'), ...eventColumnParts(offered, boxOf),
    detach]);
}

// The columns of `columns` ticked once `column`'s box is ticked (`isTicked`) or not, the rest
// as `ticked` were, in the order of `columns`.
function columnsTicked(columns, ticked, column, isTicked) {
  return columns.filter(each => {
    if (each === column) {
      return isTicked;
    }
    return ticked.includes(each);
  });
}

// Keep in `node`'s exposures and its columns recorded before them only the columns it still
// holds.
function keepListedColumns(node) {
  const columns = columnsOf(node);
  node.exposures = node.exposures.filter(column => columns.includes(column));
  node.recorded_before_exposure = node.recorded_before_exposure.filter(
    column => columns.includes(column));
}

// The controls that attach a Clean dataset read above to `node`.
function attachParts(node) {
  if (!node.can_be_measured) {
    return [];
  }
  const names = [...cleanDatasets.keys()];
  if (names.length === 0) {
    return [make('p', {className: 'help'}, ['To attach data, read a Clean dataset\'s '
      + 'columns.json above, under Clean datasets\' columns.'])];
  }
  const box = keyed(make('select', {}, names.map(
    name => make('option', {value: name, textContent: name}, []))), 'attach-dataset', null);
  const attach = keyed(make('button', {type: 'button', textContent: 'Attach'}, []), 'attach',
    () => {
      node.datasets.push({dataset: box.value, columns: [], unit_key: null});
      redrawGraphAndPanel();
    });
  return [labelled({label: 'Attach a Clean dataset', help: 'Then tick the columns of it that '
    + 'measure this Node.'}, box, 'datasets'), attach];
}

// The boxes that mark `node`'s columns as exposures, and as recorded before them.
function listedFields(node) {
  const columns = columnsOf(node);
  if (columns.length === 0) {
    return [];
  }
  const lists = [['exposures', 'Columns to estimate the influence of', 'An effects run '
    + 'estimates how much each ticked column moves the Target, one at a time.'],
  ['recorded_before_exposure', 'Columns recorded before those', 'Tick this Node\'s columns '
    + 'known to be recorded before the ones ticked above: the run holds them fixed (controls '
    + 'for them) while it estimates. It leaves this Node\'s other columns out, since the graph '
    + 'can\'t say which came first.']];
  return lists.map(([key, label, help]) => {
    const boxes = columns.map(column => {
      const box = keyed(make('input', {type: 'checkbox', checked: node[key].includes(column)},
        []), `${key}-${column}`, null);
      box.addEventListener('change', () => {
        node[key] = columnsTicked(columns, node[key], column, box.checked);
        redrawGraphAndPanel();
      });
      return make('label', {className: 'inline-label'}, [box, ' ' + column]);
    });
    return make('fieldset', {}, [legendOf(label, key), make('p', {className: 'help'}, [help]),
      ...boxes]);
  });
}

function nodeNotesField(node) {
  const box = make('textarea', {rows: 2, value: node.notes}, []);
  box.addEventListener('input', () => {
    node.notes = box.value;
  });
  return labelled({label: 'Notes', help: 'Anything worth keeping with this Node, in your '
    + 'words.'}, box, 'notes');
}

// --- Opening and saving ------------------------------------------------------------------

// Open the graph files `files` the person chose.
async function openGraphFiles(files) {
  const opened = [];
  for (const file of files) {
    const version = file.name.replace(/\.json$/, '');
    opened.push({fileName: file.name, number: versionNumberOf(version),
      read: graphFromFile(await file.text(), version)});
  }
  openGraphs(opened);
}

// Open the graph files `opened`, each {fileName, number, read}, its number that of its version
// and `read` what graphFromFile reads: the latest version among them is drawn, and a save
// comes after it. A file graph.py would refuse is listed with its reason.
function openGraphs(opened) {
  const refused = opened.filter(each => each.read.refusal !== '');
  document.getElementById('graph-open-problems').replaceChildren(...refused.map(
    each => make('li', {}, [`${each.fileName}: ${each.read.refusal}`])));
  const latest = Math.max(0, ...opened.map(each => each.number));
  const message = document.getElementById('graph-open-message');
  if (latest === 0) {
    message.textContent = "None of these is a Causal graph's file, named "
      + 'causal-graph-<n>.json; each is listed below with why.';
    return;
  }
  // The next version follows the latest file chosen, opened or not, so none is saved over.
  drawing.latestOpened = latest;
  document.getElementById('graph-version').value = String(latest + 1);
  const newest = opened.find(each => each.number === latest);
  if (newest.read.refusal !== '') {
    message.textContent = `${newest.fileName}, the latest, can't be opened; it is listed below `
      + 'with why. Fix it, or draw the graph again here and save it as '
      + `${graphFileName(latest + 1)}.`;
    refreshGraph();
    return;
  }
  drawing.graph = newest.read.graph;
  drawing.chosen = null;
  document.getElementById('graph-notes').value = drawing.graph.notes;
  message.textContent = `Opened ${newest.fileName}, the latest of the ${opened.length} chosen. `
    + `Your changes are saved as ${graphFileName(latest + 1)}, leaving ${newest.fileName} `
    + 'as it is.';
  showGraphMessage('');
  redrawGraphAndPanel();
}

function saveGraph() {
  const version = versionToSave();
  if (version.problem !== '' || graphRefusal(drawing.graph,
    graphVersionOf(version.number)) !== '' || durationRefusal(drawing.graph) !== '') {
    return;
  }
  const message = document.getElementById('graph-save-message');
  if (isTakeAway()) {
    // Away from the Study, the graph goes back in the edit, which writes it as the Study's
    // next version.
    drawing.keptForEdit.push(structuredClone(drawing.graph));
    message.textContent = 'Kept this graph for run.edit.json, with any you kept before: '
      + 'save the edit (under Save the edit, below), and run.apply_edit writes each into the '
      + 'Study as its next version and says which: to use one in an effects run, name the '
      + 'version it gives under Inputs, in Causal graphs.';
  } else {
    const fileName = graphFileName(version.number);
    downloadText(fileName, graphText(drawing.graph));
    message.textContent = `Saved ${fileName} where your `
      + 'browser saves downloads. Move it into the Study\'s folder, beside dashboard.html, '
      + 'keeping its name: if your browser added a number to it, such as (1), remove it. '
      + `To use it in an effects run, name ${graphVersionOf(version.number)} `
      + `under Inputs, in Causal graphs. Changes from here are saved as `
      + `${graphFileName(version.number + 1)}.`;
  }
  drawing.latestOpened = version.number;
  document.getElementById('graph-version').value = String(version.number + 1);
  refreshGraph();
}

function startGraphPanel() {
  document.getElementById('graph-picker').addEventListener('change', async event => {
    if (event.target.files.length > 0) {
      await openGraphFiles([...event.target.files]);
      event.target.value = '';
    }
  });
  document.getElementById('add-node').addEventListener('click', addNode);
  document.getElementById('new-node-name').addEventListener('keydown', event => {
    if (event.key === 'Enter') {
      addNode();
    }
  });
  document.getElementById('add-edge').addEventListener('click', () => {
    const cause = document.getElementById('edge-cause').value;
    const effect = document.getElementById('edge-effect').value;
    if (cause !== '' && effect !== '') {
      drawEdge(cause, effect);
    }
  });
  document.getElementById('graph-notes').addEventListener('input', event => {
    drawing.graph.notes = event.target.value;
  });
  document.getElementById('graph-version').addEventListener('input', refreshGraph);
  document.getElementById('save-graph').addEventListener('click', saveGraph);
  const svg = document.getElementById('graph-drawing');
  svg.addEventListener('pointermove', moveDrag);
  svg.addEventListener('pointerup', endDrag);
  svg.addEventListener('pointerleave', stopDrag);
  document.getElementById('graph-version').value = '1';
  redrawGraphAndPanel();
}
"""

# Starting the page: each part listens for what the person does.
START_SCRIPT = r"""
// --- Starting ----------------------------------------------------------------------------

function startDashboard() {
  startRunFileEditing();
  startCleanDatasets();
  startRunPlan();
  startGraphPanel();
}

// --- The take-away: a run's own Dashboard, its inputs inside --------------------------------

// Whether this page is a run's take-away Dashboard, which embeds the run's inputs.
function isTakeAway() {
  return document.getElementById(DATA.take_away_inputs_id) !== null;
}

// Open what a run's take-away Dashboard embeds as if each was picked: each Clean dataset's
// columns, the Study's Causal graphs, the Run file, and the Run plan's table. The pickers stay
// for anything else.
function openTakeAway() {
  const text = document.getElementById(DATA.take_away_inputs_id).textContent;
  const inputs = JSON.parse(text);
  library.run = inputs.model_library ?? null;
  graphRequests.runTables = inputs.run_tables ?? [];
  graphRequests.fittedModels = inputs.fitted_models ?? {};
  for (const dataset of inputs.clean_datasets) {
    cleanDatasets.set(dataset.name, columnsShown(dataset.columns));
  }
  drawCleanDatasetList();
  if (inputs.causal_graphs.length > 0) {
    openGraphs(inputs.causal_graphs.map(each => ({fileName: `${each.version}.json`,
      number: versionNumberOf(each.version),
      read: graphFromFile(JSON.stringify(each.values), each.version)})));
  }
  // The Run file's text as the run wrote it, each key in its place, which its hash needs.
  const runFileText = withoutKeptPlaceMarks(JSON.stringify(
    parsedKeepingKeyOrder(text).run_file, null, 2));
  openRunFile('run.json', runFileText);
  if (inputs.run_plan_table !== null && current.edited !== null
      && !document.getElementById('plan-panel').hidden) {
    readMadePlanTable('the run\'s Run plan table', inputs.run_plan_table);
  }
  document.getElementById('take-away-message').textContent = 'This is the run\'s own '
    + 'Dashboard, written by the run with its Run file, the Study\'s Clean datasets\' '
    + 'columns and Causal graphs, and its Run plan\'s counts inside, as they were when the run '
    + 'last wrote it. It holds no row of the data. Save your edit here, carry run.edit.json '
    + 'back to the Study\'s computer, and apply it with run.apply_edit.';
}

if (document.getElementById('run-file-picker') !== null) {
  startDashboard();
  if (isTakeAway()) {
    openTakeAway();
  }
}
"""


def sections_of_workflows() -> dict[str, list[str]]:
    """Panels in Run file order for each Workflow, including the Report settings
    shared by all Workflows and the editable sections its steps and Report read."""
    shown = {}
    for workflow in workflows.WORKFLOWS.values():
        reads = {read.partition(".")[0] for read in workflow.report_reads}
        reads.add("report")
        for step in workflow.steps:
            reads |= {read.partition(".")[0] for read in step.reads}
        shown[workflow.name] = [section for section in run_file.SECTIONS
                                if section in reads and section not in NOT_EDITED]
    return shown


def dashboard_data() -> dict[str, object]:
    """What the page embeds for its script, each part read from the Toolbox's own modules:
    the rule data of `rules.json` whole, the keys of a Proposal and of a Decision (from their
    records), the patterns of an Artifact's id and a run's folder, what a Graph request's
    table begins with, and what each panel draws from beyond the rule data, the Model
    library's and the "Graphs you asked for" panel's among them."""
    record_keys = {"proposal": run_file.PROPOSAL_KEYS, "decision": run_file.DECISION_KEYS}
    patterns = {
        # JavaScript names a group (?<name>...), where Python writes (?P<name>...).
        "artifact_id": artifacts.ARTIFACT_ID.pattern.replace("(?P<", "(?<"),
        "run_folder": run_file.RUN_FOLDER_PATTERN.pattern,
        "table_prefix": run_file.TABLE_PREFIX,
    }
    return {"rules": rules.RULES, "record_keys": record_keys, "patterns": patterns,
            "report_topics": list(run_file.TOPICS),
            "panels": PANELS, "sections_of_workflows": sections_of_workflows(),
            "artifact_suffixes": ARTIFACT_SUFFIXES, "packet_folder": PACKET_FOLDER,
            "graph": graph_data(), "clean_dataset": clean_dataset_data(),
            "run_plan": run_plan_data(), "model_library": model_library_data(),
            "graph_requests": graph_requests_data(),
            "take_away_inputs_id": TAKE_AWAY_INPUTS_ID}


def graph_data() -> dict[str, object]:
    """What the Causal graph's panel embeds from `steps_effects.py`, beyond the graph rules
    `rules.json` holds: the graph search's step, whose Proposal the panel draws to save, how a
    searched graph's notes open, which a later effects run knows it by, why a run refuses a
    duration without its two dates, and what to say where the page can't check that."""
    return {"search_step": steps_effects.graph_search.__name__,
            "searched_notes": steps_effects.SEARCHED_GRAPH_NOTES,
            "duration_dates": steps_effects.DURATION_DATES,
            "duration_unread": steps_effects.DURATION_UNREAD}


def clean_dataset_data() -> dict[str, object]:
    """What the page embeds to read a Clean dataset's `columns.json`: a Clean dataset's name
    pattern, the kind its `columns.json` says it is, and the Split's part column, which no
    Node attaches and the Run plan doesn't show."""
    return {"name_pattern": clean_dataset.CLEAN_NAME.pattern,
            "kind": clean_dataset.CLEAN_KIND, "part_column": clean_dataset.PART_COLUMN}


def run_plan_data() -> dict[str, object]:
    """What the Run plan panel embeds from `run_plan.py`, beyond the Run plan's shape
    `rules.json` holds: its Proposal's and its table's ids, the table's columns, its captions
    (from the Run file alone, and counted, by Workflow), and how a name marks an identifier;
    and how many of a snippet's rows it shows, and of its file's bytes it reads."""
    shape = run_plan.run_plan_result(StepInputs(run_file=SHAPE_RUN_FILE), "explore")
    table = shape.artifacts[0]
    # The counted caption is the one text the plan's table carries that no plan from the Run
    # file alone shows, so it is read from run_plan.py's own function for it.
    counted_captions = {workflow: run_plan.counted_caption(workflow)
                        for workflow in run_plan.WORKFLOWS}
    return {"proposal_id": run_file.RUN_PLAN_ID, "table_id": run_plan.PLAN_ARTIFACT_ID,
            "table_columns": list(table.data.columns),
            "shape_caption": table.caption, "counted_captions": counted_captions,
            "identifier_name_patterns": IDENTIFIER_NAME_PATTERNS,
            "period_set_kind": run_plan.PERIOD_SET_KIND,
            "period_fits_caption": run_plan.PERIOD_FITS_CAPTION,
            "snippet_rows": SNIPPET_ROWS, "snippet_bytes": SNIPPET_BYTES}


def model_library_data() -> dict[str, object]:
    """What the suite panel's Model library embeds beyond the Model library's rows and the
    stated costs `rules.json` holds: the size each setting fills in a stated cost
    (`costs.py`), each vetted setting with its default, range and what it trades, the words of
    a range the data sets, the memory past which a model is warned of (`run_plan.py`), the
    words of a Target's type, the tiers, what to run instead of each out row, and the panel's
    own sentences."""
    sample_rows = run_file.SAMPLE_ROWS_SETTING
    held = {model: settings for model, settings in run_file.SETTINGS.items() if settings}
    held[sample_rows.name] = {sample_rows.name: sample_rows}
    settings = {}
    ranges_from_data = {}
    for model, model_settings in held.items():
        settings[model] = {}
        for name, setting in model_settings.items():
            settings[model][name] = {"default": setting.default, "low": setting.low,
                                     "high": setting.high,
                                     "whole_number": setting.takes_whole_number,
                                     "shown": setting.shown, "trades": setting.trades}
            if setting.range_from_data is not None:
                ranges_from_data.setdefault(model, {})[name] = setting.range_from_data
    tiers = {"always_run": run_file.ALWAYS_RUN, "proposed": run_file.PROPOSED,
             "run_when_named": run_file.RUN_WHEN_NAMED, "out": run_file.OUT}
    instead = {row.name: row.alternative for row in suite_models.MODELS
               if row.tier == run_file.OUT}
    return {"setting_sizes": costs.SETTING_SIZES, "depth_sizes": costs.DEPTH_SIZES,
            "sample_rows": sample_rows.name, "settings": settings,
            "ranges_from_data": ranges_from_data,
            "memory_warnings": [[limit, words] for limit, words in run_plan.MEMORY_WARNINGS],
            "mebibyte": run_plan.MEBIBYTE, "type_words": report_explore_shared.TYPE_WORDS,
            "tiers": tiers, "instead": instead, "sentences": LIBRARY_SENTENCES}


def graph_requests_data() -> dict[str, object]:
    """What the "Graphs you asked for" panel embeds besides the Graph menu, which comes from
    `rules.json`: what a request draws from, the parts it may draw, each kind's sketch in the
    menu's order, the Graph menu type (`graph_menu.py`) of each column type a Clean dataset's
    `columns.json` may give, and the panel's own sentences."""
    index_types = (*cache.MEASURE_TYPES, *cache.DATE_TYPES, *cache.CODED_TYPES)
    return {"sources": GRAPH_SOURCES, "parts": GRAPH_PART_CHOICES,
            "sketches": {kind.name: GRAPH_SKETCHES[kind.name] for kind in graph_menu.MENU},
            "menu_types": {column_type: graph_menu.menu_type_of(column_type)
                           for column_type in index_types},
            "sentences": GRAPH_SENTENCES}


def dashboard_page() -> str:
    """The Dashboard's page, whole, as `dashboard.html` holds it."""
    data = ('<script type="application/json" id="dashboard-data">'
            f"{page.json_in_script(dashboard_data())}</script>")
    return page.page(TITLE, f"{BODY}\n{data}", [DASHBOARD_CSS, page.CAUSAL_GRAPH_CSS],
                     [CHECK_SCRIPT, EDIT_SCRIPT, PANELS_SCRIPT, LIBRARY_SCRIPT, DATASETS_SCRIPT,
                      PLAN_SCRIPT, GRAPH_REQUESTS_SCRIPT, GRAPH_RULES_SCRIPT,
                      GRAPH_PANEL_SCRIPT, START_SCRIPT])


def write_dashboard(path: Path = PAGE_PATH) -> None:
    """Write the Dashboard's page to `path`, the Toolbox's `dashboard.html` unless named."""
    path.write_text(dashboard_page(), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    write_dashboard()
