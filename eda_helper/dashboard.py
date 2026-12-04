"""The Dashboard: the one offline page, `dashboard.html`, that edits a run's Run file for
every Workflow. `dashboard_page` builds it from the page module and its own CSS and script
pieces; the page is committed, and `new_study` copies it into each Study. Rebuild it with
`.venv/Scripts/python -m eda_helper.dashboard`; a test holds the committed page to what this
builds.

What the page does, in plain JavaScript with nothing to install and nothing fetched:

- it opens `run.json` with a file picker and refuses one that isn't a valid Run file, since
  no edit of it could be applied;
- it shows a panel for each section the run's Workflow reads (from `workflows.py`) and edits
  everything in it but code: every section but `workflow` and `proposals`, which only the
  Toolbox writes. The Proposals panel answers each Proposal (accept, change or reject, with a
  reason), shown with its evidence and a link to each Artifact in the run's Data packet;
- it checks every edit with the rules of `run_file.problems_in_run_file`, ported sentence for
  sentence, and two rules of a Proposal's own checks (v1-31 Q129): one that refuses can't be
  accepted, and one that warns needs a reason;
- it saves `run.edit.json`: the whole proposed Run file, its keys in the fixed order, and the
  hash of the Run file it opened, computed as `run_file.hash_of` computes it (the SHA-256 of
  `JSON.stringify(run_file, null, 2)` and a newline, which ticket 05 matched byte for byte).

The key orders, the values each option may take, the check's patterns and which sections each
Workflow reads are read here from the Toolbox's own modules and embedded in the page, so the
page and the Python never hold two copies. Ticket 39 adds the Causal graph and the Run plan.

Decided in v1 ticket 19 (Q57-Q59, and one Dashboard page for every Workflow) and v1-14 Q99;
built by build ticket 34, reading R1 of the build map.
"""

from __future__ import annotations

from pathlib import Path

from . import artifacts, page, run_file, study, workflows

TITLE = "The Dashboard"
PAGE_PATH = Path(__file__).parent / "dashboard.html"
# The sections the Dashboard never edits: a run keeps its Workflow, and only the Toolbox
# writes Proposals (ticket 05's read_edit refuses an edit that changes either).
NOT_EDITED = ("workflow", "proposals")
# The folder of a run that holds its Data packet (v1-23 Q46, ticket 32).
PACKET_FOLDER = "packet"
# The file a Citation of an Artifact opens, by its id's prefix (ticket 06): a graph's SVG, a
# table's CSV, a test result's JSON. The page can't look inside the packet, so for any other
# prefix it links the packet's folder of that name.
ARTIFACT_SUFFIXES = {"graph": ".svg", "table": ".csv", "test": ".json"}
# A new run's Run file, whose split options a box newly ticked starts from.
STARTING_SPLIT = run_file.starting_run_file("prepare")["split"]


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
          fields=[field("target", "Target", "text", "The Target's column name."),
                  field("predictors", "Predictors offered", "names",
                        "One column name per line."),
                  notes_field()]),
    field("hypotheses", "Declared hypotheses", "rows",
          "Claims about a Target, written before the run sees its results. Only these can "
          "be primary findings.",
          add_label="Add a hypothesis", remove_label="Remove this hypothesis",
          new={"target": "", "predictors": [], "claim": "", "notes": ""},
          fields=[field("target", "Target", "text", "One of the Targets above."),
                  field("predictors", "Predictors it names", "names",
                        "Each one offered for that Target, one per line."),
                  field("claim", "Claim", "text", "The hypothesis, in one sentence."),
                  notes_field()]),
    notes_field(),
])

INPUTS_FIELD = field("inputs", "Inputs", "object", fields=[
    field("clean_datasets", "Clean datasets", "names",
          "Each by its exact version, such as clean-orders-3. One per line."),
    field("raw_data_sources", "Raw data sources", "names",
          "File names in the Study's raw/ folder, such as orders.zip. One per line."),
    field("split_folders", "Split folders", "names",
          "Subfolders of data, each read as one batch; not the Split's three parts. One per "
          "line."),
    field("derived_sets", "Derived sets", "names",
          "Sets of columns an earlier run made, each by its exact version, such as "
          "periods-weekly-2. One per line."),
    field("causal_graphs", "Causal graphs", "names",
          "Each by its exact version, such as causal-graph-2. One per line."),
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
          "none."),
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

SUITE_FIELD = field("suite", "The suite", "object", fields=[
    field("add", "Methods to add", "names",
          "By name, one per line. Naming a method only adds it to the defaults; nothing here "
          "leaves one out."),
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
                  '"ratio" and "difference" take two columns, in order: the first divided '
                  'by, or less, the second. "product" and "sum" take two or more.',
                  allowed="operations"),
            field("columns", "Columns", "names", "One column name per line, in order."),
            notes_field()])

EFFECTS_FIELD = field("effects", "The effects Workflow", "object", fields=[
    field("outcome_time_column", "Outcome time column", "name_or_null",
          "The time each Unit's outcome is recorded at. Leave it empty for none."),
    field("follow_up_days", "Follow-up days", "whole_or_null",
          "How many days after a Unit starts its outcome is counted. Leave it empty for no "
          "limit."),
    field("keyless_lag_days", "Days of lag at a Node with no Unit key", "whole",
          "The days between a Unit passing such a Node and the day whose value it takes."),
    field("search_time_limit_minutes", "Time limit of the graph search, in minutes",
          "number", "How long the search of the data for a Causal graph may run."),
    notes_field(),
])

PERIODS_FIELD = field("periods", "Periods", "object", fields=[
    field("grain", "Grain", "one_of", '"week" (weeks starting Monday) or "day".',
          allowed="grains"),
    notes_field(),
])

CLEANING_SCRIPTS_FIELD = field(
    "cleaning_scripts", "Cleaning scripts", "names",
    "By their file names in the Study's cleaning/ folder: the Raw data source and the "
    "script's number, such as orders-1.py. One per Raw data source, one per line.")

DECISIONS_FIELD = field("decisions", "Decisions", "decisions")

# Each panel, in the Run file's section order: the section it edits, its heading, the
# sentence under the heading, and the field that edits it.
PANELS: list[dict[str, object]] = [
    {"section": "objective", "title": "Objective",
     "intro": "The question this run answers, its Targets with the Predictors offered for "
              "each, and any hypotheses declared before the run sees its results.",
     "field": OBJECTIVE_FIELD},
    {"section": "inputs", "title": "Inputs",
     "intro": 'What the run reads, each Study item by its exact version, never "latest".',
     "field": INPUTS_FIELD},
    {"section": "columns", "title": "Columns",
     "intro": "Column names and their roles only: never a row of data.",
     "field": COLUMNS_FIELD},
    {"section": "split", "title": "The Split",
     "intro": "How the data is divided into the Training, Validation and Confirmation parts "
              "before any Analysis: models are fitted on the first, judged on the second, "
              "and the third is opened only to confirm.",
     "field": SPLIT_FIELD},
    {"section": "suite", "title": "The suite",
     "intro": "The methods the run uses beyond its defaults.",
     "field": SUITE_FIELD},
    {"section": "combinations", "title": "Combination Predictors",
     "intro": "New Predictors, each a ratio, difference, product or sum of columns.",
     "field": COMBINATIONS_FIELD},
    {"section": "effects", "title": "The effects Workflow",
     "intro": "How the run follows each Unit to its outcome, and how long the search of the "
              "data for a Causal graph may run.",
     "field": EFFECTS_FIELD},
    {"section": "periods", "title": "Periods",
     "intro": "How finely the run measures time when it looks for Periods.",
     "field": PERIODS_FIELD},
    {"section": "cleaning_scripts", "title": "Cleaning scripts",
     "intro": "The Cleaning scripts the run uses on its Raw data.",
     "field": CLEANING_SCRIPTS_FIELD},
    {"section": "decisions", "title": "Proposals and Decisions",
     "intro": "Each change the Toolbox proposes, with its evidence. Nothing changes until a "
              "Decision accepts it. Accept it as it is, change it by giving the value to use "
              "instead, or reject it, with your reason. A Proposal left with no Decision "
              "keeps the run waiting at its step.",
     "field": DECISIONS_FIELD},
]

KEY_ORDERS = {
    "sections": run_file.SECTIONS, "section_keys": run_file.SECTION_KEYS,
    "input": run_file.INPUT_KEYS, "target": run_file.TARGET_KEYS,
    "hypothesis": run_file.HYPOTHESIS_KEYS, "kind": run_file.KIND_KEYS,
    "combination": run_file.COMBINATION_KEYS, "floors": run_file.FLOORS_KEYS,
    "rebalance": run_file.REBALANCE_KEYS, "cluster_strata": run_file.CLUSTER_STRATA_KEYS,
    "parts": run_file.PARTS, "proposal": run_file.PROPOSAL_KEYS,
    "decision": run_file.DECISION_KEYS,
}

ALLOWED_VALUES = {
    "workflows": run_file.WORKFLOWS, "split_methods": run_file.SPLIT_METHODS,
    "time_split_methods": run_file.TIME_SPLIT_METHODS, "cycles": run_file.CYCLES,
    "blocks": run_file.BLOCKS, "kinds": run_file.KINDS, "operations": run_file.OPERATIONS,
    "two_column_operations": run_file.TWO_COLUMN_OPERATIONS, "grains": run_file.GRAINS,
    "answers": run_file.ANSWERS,
}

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
.proposal{margin:12px 0;padding:8px 0 4px;border-top:1px solid var(--rule)}
.proposal h3{margin:4px 0}
.proposal code{white-space:pre-wrap}
.check-line{margin:4px 0;padding-left:6px;border-left:3px solid var(--open-edge)}
.stale{font-weight:600}
.answer{margin-right:18px}"""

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
<p id="open-message" role="status"></p>
<ul id="open-problems" class="problems"></ul>
<div class="field"><label class="field-label" for="run-folder">The run's folder</label>
<p class="help" id="run-folder-help">The name of the folder run.json is in, such as \
run-explore-orders-1. A browser doesn't tell a page where a file it opened came from, so name \
the folder here to open each Proposal's Artifacts from the run's Data packet.</p>
<input type="text" id="run-folder" aria-describedby="run-folder-help">
<p id="run-folder-message" class="help" role="status"></p></div>
</section>
<div id="panels"></div>
<section class="panel" id="save-panel" aria-labelledby="save-heading" hidden>
<h2 id="save-heading">Save the edit</h2>
<p id="problems-summary" role="status"></p>
<ul id="problems" class="problems"></ul>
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
</main>"""

# The check: run_file.problems_in_run_file in JavaScript, rule for rule and sentence for
# sentence, so the page names each problem as the Workflow notebook would.
CHECK_SCRIPT = r"""
// The Dashboard's script: plain JavaScript that a browser runs as written, with nothing
// to install and nothing fetched. It opens a Run file the person picks, shows the parts of it
// the run's Workflow uses, checks each edit as the Toolbox's run_file.py does, and saves the
// edit as run.edit.json. Text from the Run file is added to the page as text, never as markup.

// What dashboard.py embeds, read from the Toolbox's own Python: the Run file's key orders,
// the values each option may take, the check's rules, and the panels to draw.
const DATA = JSON.parse(document.getElementById('dashboard-data').textContent);
const ORDERS = DATA.orders;
const ALLOWED_VALUES = DATA.allowed_values;
const RULES = DATA.rules;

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
  return Number.isInteger(value) && Math.abs(value) <= RULES.largest_whole_number;
}

// Whether `value` is a number that Python reads back unchanged. A whole number is written in
// digits, so it must be one JavaScript holds exactly; from 1e21 up, JavaScript writes it with
// an exponent, which Python reads as a decimal number.
function isNumber(value) {
  if (typeof value !== 'number' || !Number.isFinite(value)) {
    return false;
  }
  const size = Math.abs(value);
  return !Number.isInteger(value) || size <= RULES.largest_whole_number || size >= 1e21;
}

// Whether `value` is a Proposal id: text, never digits alone, which JavaScript would move to
// the front of the decisions.
function isProposalId(value) {
  return isText(value) && !/^\p{Nd}+$/u.test(value);
}

// Whether `value` is a day written as 2026-12-03.
function isDate(value) {
  if (typeof value !== 'string' || !/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(value)) {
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
  const quoted = names.map(name => '"' + name + '"');
  if (quoted.length === 1) {
    return quoted[0];
  }
  return quoted.slice(0, -1).join(', ') + ' ' + joiner + ' ' + quoted[quoted.length - 1];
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

function objectProblems(label, value, keys) {
  if (!isObject(value)) {
    return [`${label}: needs an object holding ${listed(keys, 'and')}, not ${jsonOf(value)}.`];
  }
  const problems = [];
  const missing = keys.filter(key => !hasKey(value, key));
  if (missing.length > 0) {
    problems.push(`${label}: missing ${listed(missing, 'and')}.`);
  }
  const unknown = Object.keys(value).filter(key => !keys.includes(key));
  if (unknown.length > 0) {
    let verb = "isn't";
    if (unknown.length > 1) {
      verb = "aren't";
    }
    problems.push(`${label}: ${listed(unknown, 'and')} ${verb} part of it; it holds only `
      + `${listed(keys, 'and')}.`);
  }
  if (keys.includes('notes') && hasKey(value, 'notes') && typeof value.notes !== 'string') {
    problems.push(`${label}.notes: needs text in quotes, even empty: "".`);
  }
  return problems;
}

function itemsProblems(label, value, example) {
  if (Array.isArray(value)) {
    return [];
  }
  return [`${label}: needs a list, even of one, such as ${example}, not ${jsonOf(value)}.`];
}

function namesProblems(label, value, example) {
  const problems = itemsProblems(label, value, example);
  if (problems.length > 0) {
    return problems;
  }
  const notNames = value.filter(item => !isText(item)).map(
    item => `${label}: ${jsonOf(item)} isn't a name; each item is a name in quotes.`);
  const twice = repeated(value).map(name => `${label}: "${name}" is listed more than once.`);
  return [...notNames, ...twice];
}

function textsProblems(label, value) {
  if (Array.isArray(value) && value.every(item => typeof item === 'string')) {
    return [];
  }
  return [`${label}: needs a list of text in quotes, even empty: [], not ${jsonOf(value)}.`];
}

function oneOfProblems(label, value, allowed) {
  if (typeof value === 'string' && allowed.includes(value)) {
    return [];
  }
  return [`${label}: ${jsonOf(value)} isn't one of ${listed(allowed, 'or')}.`];
}

function wholeNumberProblems(label, value, least, nullAllowed = false) {
  if (value === null && nullAllowed) {
    return [];
  }
  if (isWholeNumber(value) && value >= least) {
    return [];
  }
  let needs = `a whole number, ${least} or more`;
  if (nullAllowed) {
    needs = `${needs}, or null`;
  }
  return [`${label}: needs ${needs}, not ${jsonOf(value)}.`];
}

function nameOrNullProblems(label, value) {
  if (value === null || isText(value)) {
    return [];
  }
  return [`${label}: needs a column name in quotes, or null, not ${jsonOf(value)}.`];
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
  return [`${label}: ${jsonOf(value)} isn't a value a Run file can hold: text, a number, `
    + 'true, false, null, or a list or object of them.'];
}

// Every reason `runFile` isn't a valid Run file, as run_file.problems_in_run_file says each.
function problemsInRunFile(runFile) {
  if (!isObject(runFile)) {
    return ['The Run file needs to be a JSON object of sections, {...}, not '
      + `${jsonOf(runFile)}.`];
  }
  const problems = ORDERS.sections.filter(section => !hasKey(runFile, section)).map(
    section => `${section}: missing. Every Run file holds every section, even when empty; `
      + "copy it back from the run's history/ folder.");
  problems.push(...Object.keys(runFile).filter(key => !ORDERS.sections.includes(key)).map(
    key => `${key}: not a Run file section. The sections are `
      + `${listed(ORDERS.sections, 'and')}.`));
  const sectionProblems = {
    workflow: workflowProblems, objective: objectiveProblems, inputs: inputsProblems,
    columns: columnsProblems, split: splitProblems, suite: suiteProblems,
    combinations: combinationsProblems, effects: effectsProblems, periods: periodsProblems,
    cleaning_scripts: cleaningScriptsProblems, proposals: proposalsProblems,
    decisions: decisionsProblems,
  };
  for (const [section, problemsOfSection] of Object.entries(sectionProblems)) {
    if (hasKey(runFile, section)) {
      problems.push(...problemsOfSection(runFile[section]));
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
    problems.push('objective.question: needs the question in one sentence, in quotes, not '
      + `${jsonOf(objective.question)}.`);
  }
  problems.push(...itemsProblems('objective.targets', objective.targets,
    '[{"target": "revenue", "predictors": ["site"], "notes": ""}]'));
  problems.push(...itemsProblems('objective.hypotheses', objective.hypotheses,
    '[{"target": "revenue", "predictors": ["site"], "claim": "...", "notes": ""}]'));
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
    name => `objective.targets: "${name}" is listed more than once; list each Target once, `
      + 'with every Predictor offered for it.'));
  objective.hypotheses.forEach((hypothesis, index) => {
    problems.push(...hypothesisProblems(`objective.hypotheses item ${index + 1}`, hypothesis,
      offered));
  });
  return problems;
}

function targetProblems(label, target) {
  let problems = objectProblems(label, target, ORDERS.target);
  if (problems.length > 0) {
    return problems;
  }
  if (!isText(target.target)) {
    return [`${label}: target needs the Target's column name, not ${jsonOf(target.target)}.`];
  }
  problems = namesProblems(`${label}.predictors`, target.predictors, '["site", "staff"]');
  if (problems.length === 0 && target.predictors.length === 0) {
    problems.push(`${label}.predictors: offers no Predictor for "${target.target}"; name at `
      + 'least one column to explain it.');
  }
  if (problems.length === 0 && target.predictors.includes(target.target)) {
    problems.push(`${label}.predictors: "${target.target}" is offered as a Predictor of `
      + 'itself; take it out of its own list.');
  }
  return problems;
}

function hypothesisProblems(label, hypothesis, offered) {
  const problems = objectProblems(label, hypothesis, ORDERS.hypothesis);
  if (problems.length > 0) {
    return problems;
  }
  if (!isText(hypothesis.claim)) {
    problems.push(`${label}: claim needs the hypothesis in one sentence, written before the `
      + 'run sees its results.');
  }
  problems.push(...namesProblems(`${label}.predictors`, hypothesis.predictors, '["staff"]'));
  const target = hypothesis.target;
  if (typeof target !== 'string' || !offered.has(target)) {
    return [...problems, `${label}: target ${jsonOf(target)} isn't one of the Objective's `
      + 'Targets; a declared hypothesis is about one of them.'];
  }
  if (problems.length > 0 || !Array.isArray(offered.get(target))) {
    return problems;
  }
  return hypothesis.predictors.filter(name => !offered.get(target).includes(name)).map(
    name => `${label}.predictors: "${name}" isn't offered as a Predictor for "${target}"; `
      + 'offer it in objective.targets, or take it out of the hypothesis.');
}

function inputsProblems(inputs) {
  const problems = objectProblems('inputs', inputs, ORDERS.section_keys.inputs);
  if (problems.length > 0) {
    return problems;
  }
  for (const key of ORDERS.input) {
    problems.push(...namesProblems(`inputs.${key}`, inputs[key], '["orders.zip"]'));
  }
  if (problems.length > 0) {
    return problems;
  }
  for (const [key, [pattern, example]] of Object.entries(RULES.version_names)) {
    problems.push(...inputs[key].filter(name => !matchesWhole(pattern, name)).map(
      name => `inputs.${key}: "${name}" doesn't name an exact version; name it as the Study `
        + `does, such as "${example}", never "latest".`));
  }
  return problems;
}

function columnsProblems(columns) {
  const problems = objectProblems('columns', columns, ORDERS.section_keys.columns);
  if (problems.length > 0) {
    return problems;
  }
  problems.push(...namesProblems('columns.grouping_columns', columns.grouping_columns,
    '["site"]'));
  problems.push(...namesProblems('columns.period_columns', columns.period_columns,
    '["order_date"]'));
  problems.push(...itemsProblems('columns.kinds', columns.kinds,
    '[{"column": "site", "kind": "category"}]'));
  if (problems.length > 0) {
    return problems;
  }
  columns.kinds.forEach((kind, index) => {
    const label = `columns.kinds item ${index + 1}`;
    const found = objectProblems(label, kind, ORDERS.kind);
    if (found.length === 0 && !isText(kind.column)) {
      found.push(`${label}: column needs a column name, not ${jsonOf(kind.column)}.`);
    }
    if (found.length === 0) {
      found.push(...oneOfProblems(`${label}.kind`, kind.kind, ALLOWED_VALUES.kinds));
    }
    problems.push(...found);
  });
  problems.push(...repeated(valuesUnder('column', columns.kinds)).map(
    name => `columns.kinds: "${name}" is tagged more than once; give each column one kind.`));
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
    3));
  problems.push(...wholeNumberProblems('split.buffer_days', split.buffer_days, 0, true));
  problems.push(...wholeNumberProblems('split.held_out_run', split.held_out_run, 1));
  problems.push(...wholeNumberProblems('split.min_stratum_blocks', split.min_stratum_blocks,
    1));
  problems.push(...wholeNumberProblems('split.seed', split.seed, 0, true));
  for (const key of ['date_column', 'unit_key', 'partition_column']) {
    problems.push(...nameOrNullProblems(`split.${key}`, split[key]));
  }
  if (typeof split.hold_out_units !== 'boolean') {
    problems.push('split.hold_out_units: needs true or false, not '
      + `${jsonOf(split.hold_out_units)}.`);
  }
  if (split.strata !== null) {
    problems.push(...namesProblems('split.strata', split.strata, '["site"]'));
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
    if (Math.abs(total - 1) <= RULES.shares_tolerance) {
      return [];
    }
  }
  return ['split.shares: needs three shares above 0 that add to 1, for the Training, '
    + 'Validation and Confirmation parts, such as [0.6, 0.2, 0.2], not '
    + `${jsonOf(shares)}.`];
}

function splitObjectProblems(split) {
  const problems = [];
  if (split.floors !== null) {
    problems.push(...objectProblems('split.floors', split.floors, ORDERS.floors));
    if (problems.length === 0) {
      for (const key of ORDERS.floors) {
        problems.push(...wholeNumberProblems(`split.floors.${key}`, split.floors[key], 1));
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
  problems.push(...wholeNumberProblems('split.rebalance.max_draws', rebalance.max_draws, 1));
  if (typeof rebalance.floors_met !== 'boolean') {
    problems.push('split.rebalance.floors_met: needs true or false, not '
      + `${jsonOf(rebalance.floors_met)}.`);
  }
  for (const key of ['max_abs_smd', 'max_share_gap']) {
    if (!(isNumber(rebalance[key]) && rebalance[key] > 0)) {
      problems.push(`split.rebalance.${key}: needs a number above 0, not `
        + `${jsonOf(rebalance[key])}.`);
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
  problems.push(...wholeNumberProblems('split.cluster_strata.k', clusterStrata.k, 2));
  problems.push(...namesProblems('split.cluster_strata.predictors', clusterStrata.predictors,
    '["staff", "orders"]'));
  if (problems.length === 0 && clusterStrata.predictors.length === 0) {
    problems.push('split.cluster_strata.predictors: names no Predictor; name the columns the '
      + 'clusters are found from, or set cluster_strata to null.');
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
      '["2025"]'));
    if (problems.length === 0 && partitionMap[part].length === 0) {
      problems.push(`split.partition_map.${part}: sends no value to the ${part} part; each `
        + 'part needs at least one.');
    }
  }
  if (problems.length > 0) {
    return problems;
  }
  const everyValue = ORDERS.parts.flatMap(part => partitionMap[part]);
  return repeated(everyValue).map(value => `split.partition_map: "${value}" is sent to more `
    + 'than one part; send each value to one.');
}

function splitMethodProblems(split) {
  const method = split.method;
  const problems = [];
  if (ALLOWED_VALUES.time_split_methods.includes(method) && split.date_column === null) {
    problems.push(`split.date_column: method "${method}" cuts by time, so it needs the date `
      + 'column to cut on.');
  }
  const hasUnitKeyOrDate = split.unit_key !== null || split.date_column !== null;
  if (method === 'stratified_random' && hasUnitKeyOrDate) {
    problems.push('split.method: "stratified_random" draws single rows, at random within '
      + 'each stratum, so it is only for data with no unit_key and no date_column: otherwise '
      + "one Unit's rows, or the rows of one block of time, would land in different parts. "
      + 'Use "auto".');
  }
  const hasPartition = split.partition_column !== null && split.partition_map !== null;
  if (method === 'column' && !hasPartition) {
    problems.push('split.method: "column" needs partition_column, the column whose values '
      + 'decide the parts, and partition_map, which values go to which part.');
  }
  const hasAnyPartition = split.partition_column !== null || split.partition_map !== null;
  if (method !== 'column' && hasAnyPartition) {
    problems.push('split.partition_column: is only used by method "column", not '
      + `"${method}"; set partition_column and partition_map to null, or the method to `
      + '"column".');
  }
  if (split.hold_out_units && split.unit_key === null) {
    problems.push('split.hold_out_units: needs the unit_key, the column that names each '
      + 'Unit, to keep Units out of the Training part.');
  }
  return problems;
}

function suiteProblems(suite) {
  const problems = objectProblems('suite', suite, ORDERS.section_keys.suite);
  if (problems.length > 0) {
    return problems;
  }
  return namesProblems('suite.add', suite.add, '["naive_bayes"]');
}

function combinationsProblems(combinations) {
  const problems = itemsProblems('combinations', combinations,
    '[{"name": "revenue_per_order", "operation": "ratio", "columns": ["revenue", "orders"], '
    + '"notes": ""}]');
  if (problems.length > 0) {
    return problems;
  }
  combinations.forEach((combination, index) => {
    problems.push(...combinationProblems(`combinations item ${index + 1}`, combination));
  });
  problems.push(...repeated(valuesUnder('name', combinations)).map(
    name => `combinations: "${name}" is the name of more than one combination; give each `
      + 'its own.'));
  return problems;
}

function combinationProblems(label, combination) {
  const problems = objectProblems(label, combination, ORDERS.combination);
  if (problems.length > 0) {
    return problems;
  }
  if (!isText(combination.name)) {
    problems.push(`${label}: name needs the new Predictor's name, such as `
      + '"revenue_per_order".');
  }
  problems.push(...oneOfProblems(`${label}.operation`, combination.operation,
    ALLOWED_VALUES.operations));
  problems.push(...namesProblems(`${label}.columns`, combination.columns,
    '["revenue", "orders"]'));
  if (problems.length > 0) {
    return problems;
  }
  const operation = combination.operation;
  const count = combination.columns.length;
  const takesTwo = ALLOWED_VALUES.two_column_operations.includes(operation);
  if (takesTwo && count !== 2) {
    problems.push(`${label}.columns: a ${operation} takes exactly two columns, in order, not `
      + `${count}.`);
  }
  if (!takesTwo && count < 2) {
    problems.push(`${label}.columns: a ${operation} takes two columns or more, not ${count}.`);
  }
  return problems;
}

function effectsProblems(effects) {
  const problems = objectProblems('effects', effects, ORDERS.section_keys.effects);
  if (problems.length > 0) {
    return problems;
  }
  problems.push(...nameOrNullProblems('effects.outcome_time_column',
    effects.outcome_time_column));
  problems.push(...wholeNumberProblems('effects.follow_up_days', effects.follow_up_days, 1,
    true));
  problems.push(...wholeNumberProblems('effects.keyless_lag_days', effects.keyless_lag_days,
    0));
  const limit = effects.search_time_limit_minutes;
  if (!(isNumber(limit) && limit > 0)) {
    problems.push('effects.search_time_limit_minutes: needs a number of minutes above 0, '
      + `such as 10, not ${jsonOf(limit)}.`);
  }
  return problems;
}

function periodsProblems(periods) {
  const problems = objectProblems('periods', periods, ORDERS.section_keys.periods);
  if (problems.length > 0) {
    return problems;
  }
  return oneOfProblems('periods.grain', periods.grain, ALLOWED_VALUES.grains);
}

function cleaningScriptsProblems(cleaningScripts) {
  const problems = namesProblems('cleaning_scripts', cleaningScripts, '["orders-1.py"]');
  if (problems.length > 0) {
    return problems;
  }
  const scriptName = new RegExp('^(?:' + RULES.cleaning_script_name + ')$');
  const sources = [];
  for (const name of cleaningScripts) {
    const matched = scriptName.exec(name);
    if (matched === null) {
      problems.push(`cleaning_scripts: "${name}" isn't a Cleaning script's name; name the `
        + 'file in cleaning/, and here, for its Raw data source and the script\'s number, '
        + 'such as "orders-1.py".');
    } else {
      sources.push(matched[1]);
    }
  }
  problems.push(...repeated(sources).map(
    source => 'cleaning_scripts: more than one script for the Raw data source '
      + `"${source}"; a run uses one script per source.`));
  return problems;
}

function proposalsProblems(proposals) {
  const problems = itemsProblems('proposals', proposals, '[]');
  if (problems.length > 0) {
    return problems;
  }
  proposals.forEach((proposal, index) => {
    problems.push(...proposalProblems(`proposals item ${index + 1}`, proposal));
  });
  problems.push(...repeated(valuesUnder('id', proposals)).map(
    id => `proposals: the id "${id}" is used more than once; each Proposal has its own.`));
  return problems;
}

function proposalProblems(label, proposal) {
  const problems = objectProblems(label, proposal, ORDERS.proposal);
  if (problems.length > 0) {
    return problems;
  }
  if (!isProposalId(proposal.id)) {
    problems.push(`${label}.id: ${jsonOf(proposal.id)} isn't a Proposal id, such as `
      + '"type:order_date".');
  }
  if (!isText(proposal.step)) {
    problems.push(`${label}.step: needs the name of the step that made it.`);
  }
  for (const key of ['columns', 'artifact_ids', 'refuse', 'warn']) {
    problems.push(...textsProblems(`${label}.${key}`, proposal[key]));
  }
  if (typeof proposal.evidence !== 'string') {
    problems.push(`${label}.evidence: needs a sentence, in quotes.`);
  }
  if (!isObject(proposal.change)) {
    problems.push(`${label}.change: needs an object saying what would change, such as `
      + '{"type": "date"}. Only the Toolbox writes proposals: copy them back from the run\'s '
      + 'history/ folder.');
  } else {
    problems.push(...jsonValueProblems(`${label}.change`, proposal.change));
  }
  return problems;
}

function decisionsProblems(decisions) {
  if (!isObject(decisions)) {
    return ['decisions: needs an object keyed by Proposal id, such as '
      + '{"type:order_date": {"answer": "accept", ...}}, not '
      + `${jsonOf(decisions)}.`];
  }
  const problems = [];
  for (const [proposalId, decision] of Object.entries(decisions)) {
    if (!isProposalId(proposalId)) {
      problems.push(`decisions: ${jsonOf(proposalId)} isn't a Proposal id, such as `
        + '"type:order_date".');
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
    problems.push(`${label}.reason: needs the reason in quotes, or "" for none.`);
  }
  if (!isDate(decision.date)) {
    problems.push(`${label}.date: needs the day it was made, such as "2026-12-03", not `
      + `${jsonOf(decision.date)}.`);
  }
  for (const key of ['made_in_bulk', 'stale']) {
    if (typeof decision[key] !== 'boolean') {
      problems.push(`${label}.${key}: needs true or false, not ${jsonOf(decision[key])}.`);
    }
  }
  const isChange = decision.answer === 'change';
  if (isChange && decision.new_value === null) {
    problems.push(`${label}.new_value: an answer of "change" needs the value to use instead.`);
  }
  if (!isChange && decision.new_value !== null) {
    problems.push(`${label}.new_value: is only for an answer of "change"; set it to null, or `
      + 'the answer to "change".');
  }
  problems.push(...jsonValueProblems(`${label}.new_value`, decision.new_value));
  return problems;
}
"""

# The edit: the Run file in its fixed order, its text and hash as run_file.py writes them,
# and the Decision an answer writes.
EDIT_SCRIPT = r"""
// --- The edit: the fixed order, the text, the hash, a Decision ------------------------

// A copy of `entry` holding `keys`, in that order.
function keysInOrder(entry, keys) {
  return Object.fromEntries(keys.map(key => [key, entry[key]]));
}

// A valid `runFile` with its sections, and the keys of every object in them, in the fixed
// order, as run_file.py orders them. A Proposal's change and a Decision's new value keep the
// order they came in.
function inFixedOrder(runFile) {
  const ordered = Object.fromEntries(ORDERS.sections.map(section => {
    if (hasKey(ORDERS.section_keys, section)) {
      return [section, keysInOrder(runFile[section], ORDERS.section_keys[section])];
    }
    return [section, runFile[section]];
  }));
  const objective = ordered.objective;
  objective.targets = objective.targets.map(target => keysInOrder(target, ORDERS.target));
  objective.hypotheses = objective.hypotheses.map(
    hypothesis => keysInOrder(hypothesis, ORDERS.hypothesis));
  ordered.columns.kinds = ordered.columns.kinds.map(kind => keysInOrder(kind, ORDERS.kind));
  ordered.combinations = ordered.combinations.map(
    combination => keysInOrder(combination, ORDERS.combination));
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

// The hash of a valid `runFile`, as run_file.hash_of computes it: the SHA-256 of its text
// as UTF-8, in hex.
function hashOf(runFile) {
  return sha256Hex(new TextEncoder().encode(runFileText(runFile)));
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
// proposed Run file, `runFile`, in the fixed order.
function editText(baseHash, runFile) {
  const edit = {base_hash: baseHash, run_file: inFixedOrder(runFile)};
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
// opened one, and, by Proposal id, a new value that isn't JSON yet.
const current = {fileName: '', original: null, edited: null, baseHash: '',
  newValueProblems: {}};
// Each kind of field a panel names, and the function that draws it.
const FIELD_ELEMENTS = {
  object: objectField, rows: rowsField, object_or_null: optionalObjectField,
  names_or_null: optionalNamesField, shares: sharesField, one_of: oneOfField,
  flag: flagField, names: namesField, notes: notesField, decisions: decisionsField,
  text: textField, name_or_null: textField, whole: textField, whole_or_null: textField,
  number: textField,
};
const NUMBER_TEXT = /^-?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][-+]?[0-9]+)?$/;
const ARTIFACT_ID = new RegExp('^(?:' + RULES.artifact_id + ')$');
const RUN_FOLDER = new RegExp('^(?:' + RULES.run_folder + ')$');
const ANSWER_WORDS = {'': 'No Decision yet (the run waits for one)', accept: 'Accept',
  change: 'Change it', reject: 'Reject'};
let idCount = 0;

// A new element: `tag`, with `properties` set on it (such as className or textContent), and
// `children` added, each an element or text. Text is added as text, never as markup.
function make(tag, properties, children) {
  const element = Object.assign(document.createElement(tag), properties);
  element.append(...children);
  return element;
}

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

function notesField(holder, field, path) {
  const box = make('textarea', {rows: 2, value: holder[field.key]}, []);
  box.addEventListener('input', () => {
    holder[field.key] = box.value;
    refreshProblems();
  });
  return labelled(field, box, path);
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
  box.value = holder[field.key];
  box.addEventListener('change', () => {
    holder[field.key] = box.value;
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

function objectField(holder, field, path) {
  const inner = holder[field.key];
  return make('div', {}, field.fields.map(
    each => fieldElement(inner, each, `${path}.${each.key}`)));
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
  parts.push(answerElement(decisions, proposal, original, index));
  return make('article', {className: 'proposal'}, parts);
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
  const radios = ['', ...ALLOWED_VALUES.answers].map(answer => make('input', {type: 'radio',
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

// The problems only the Dashboard checks: a new value that isn't JSON yet, and an answer a
// Proposal's own checks don't allow: one that refuses can't be accepted, and one that warns
// needs a reason.
function dashboardProblems(runFile) {
  const problems = Object.values(current.newValueProblems);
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
}

// Open the Run file `file` the person picked, if it is one whose edit could be applied.
async function openRunFile(file) {
  closeRunFile();
  const text = await file.text();
  let parsed = null;
  try {
    parsed = JSON.parse(text);
  } catch (error) {
    showOpened(`${file.name} isn't JSON (${error.message}), so it isn't a Run file. Choose the `
      + 'run\'s run.json.', []);
    return;
  }
  if (isObject(parsed) && hasKey(parsed, 'base_hash') && hasKey(parsed, 'run_file')) {
    showOpened(`${file.name} is an edit the Dashboard saved, not a Run file. Choose the run's `
      + 'run.json.', []);
    return;
  }
  const problems = problemsInRunFile(parsed);
  if (problems.length > 0) {
    showOpened(`${file.name} isn't a valid Run file, so no edit of it could be applied. Fix `
      + 'each of these in the file, then open it again:', problems);
    return;
  }
  current.fileName = file.name;
  current.original = inFixedOrder(parsed);
  current.edited = structuredClone(current.original);
  current.baseHash = hashOf(current.original);
  current.newValueProblems = {};
  showOpened(openedMessage(file.name, current.original.workflow), []);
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
  const shown = DATA.sections_of_workflows[current.edited.workflow];
  const panels = DATA.panels.filter(panel => shown.includes(panel.section)).map(
    panel => make('section', {className: 'panel'}, [make('h2', {}, [panel.title]),
      make('p', {className: 'intro'}, [panel.intro]),
      fieldElement(current.edited, panel.field, panel.section)]));
  document.getElementById('panels').replaceChildren(...panels);
  document.getElementById('save-panel').hidden = false;
  document.getElementById('save-message').textContent = '';
  updateArtifactLinks();
  refreshProblems();
}

// Check the edited Run file again, list what to fix, and allow saving only when nothing is.
function refreshProblems() {
  const problems = [...problemsInRunFile(current.edited), ...dashboardProblems(current.edited)];
  document.getElementById('problems').replaceChildren(
    ...problems.map(problem => make('li', {}, [problem])));
  let summary = 'Fix each of these before saving the edit:';
  if (problems.length === 0) {
    summary = 'Nothing to fix: the edit is ready to save.';
  }
  if (problems.length === 0 && runFileText(current.edited) === runFileText(current.original)) {
    summary = 'Nothing to fix, and nothing changed yet.';
  }
  document.getElementById('problems-summary').textContent = summary;
  document.getElementById('save-edit').disabled = problems.length > 0;
}

// Point each Artifact link at its file in the named run's Data packet, or at nothing until a
// run's folder is named.
function updateArtifactLinks() {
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

function saveEdit() {
  const text = editText(current.baseHash, current.edited);
  const address = URL.createObjectURL(new Blob([text], {type: 'application/json'}));
  const link = make('a', {href: address, download: 'run.edit.json'}, []);
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(address), 1000);
  document.getElementById('save-message').textContent = `Saved run.edit.json, an edit of `
    + `${current.fileName}.`;
}

function startDashboard() {
  document.getElementById('run-file-picker').addEventListener('change', event => {
    if (event.target.files.length > 0) {
      openRunFile(event.target.files[0]);
    }
  });
  document.getElementById('run-folder').addEventListener('input', updateArtifactLinks);
  document.getElementById('save-edit').addEventListener('click', saveEdit);
  updateArtifactLinks();
}

if (document.getElementById('run-file-picker') !== null) {
  startDashboard();
}
"""


def sections_of_workflows() -> dict[str, list[str]]:
    """The Run file sections each Workflow's steps and Report read, by Workflow, in the Run
    file's order, less those the Dashboard never edits: the panels a run of it shows."""
    shown = {}
    for workflow in workflows.WORKFLOWS.values():
        reads = set(workflow.report_reads)
        for step in workflow.steps:
            reads |= set(step.reads)
        shown[workflow.name] = [section for section in run_file.SECTIONS
                                if section in reads and section not in NOT_EDITED]
    return shown


def dashboard_data() -> dict[str, object]:
    """What the page embeds for its script, each part read from the Toolbox's own modules."""
    rules = {
        "largest_whole_number": run_file.LARGEST_WHOLE_NUMBER,
        "shares_tolerance": run_file.SHARES_TOLERANCE,
        "version_names": {key: [pattern.pattern, example]
                          for key, (pattern, example) in run_file.VERSION_NAMES.items()},
        "cleaning_script_name": run_file.CLEANING_SCRIPT_NAME.pattern,
        # JavaScript names a group (?<name>...), where Python writes (?P<name>...).
        "artifact_id": artifacts.ARTIFACT_ID.pattern.replace("(?P<", "(?<"),
        "run_folder": study.RUN_FOLDER_PATTERN.pattern,
    }
    return {"orders": KEY_ORDERS, "allowed_values": ALLOWED_VALUES, "rules": rules,
            "panels": PANELS, "sections_of_workflows": sections_of_workflows(),
            "artifact_suffixes": ARTIFACT_SUFFIXES, "packet_folder": PACKET_FOLDER}


def dashboard_page() -> str:
    """The Dashboard's page, whole, as `dashboard.html` holds it."""
    data = ('<script type="application/json" id="dashboard-data">'
            f"{page.json_in_script(dashboard_data())}</script>")
    return page.page(TITLE, f"{BODY}\n{data}", [DASHBOARD_CSS],
                     [CHECK_SCRIPT, EDIT_SCRIPT, PANELS_SCRIPT])


def write_dashboard(path: Path = PAGE_PATH) -> None:
    """Write the Dashboard's page to `path`, the Toolbox's `dashboard.html` unless named."""
    path.write_text(dashboard_page(), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    write_dashboard()
