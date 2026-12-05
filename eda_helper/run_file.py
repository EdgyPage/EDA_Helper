"""The one reader and writer of a run's Run file, `run.json`, and of the edit the
Dashboard saves, `run.edit.json`: its sections, the check that says every reason a Run
file isn't valid, its hash, and which Decisions went stale.

**The format.** A Run file is JSON: indented by two spaces, its sections and each section's
keys in one fixed order, and a `notes` field wherever a person would write a comment.
Python's standard library and plain JavaScript both read and write it with nothing added.
Its text is exactly what JavaScript's `JSON.stringify(run_file, null, 2)` writes, and a
newline, so the Dashboard computes the same hash from the same content.

**The sections**, in their order. Every input is a list, even of one.

- `workflow`: "prepare", "explore", "effects" or "periods".
- `objective`: the `question` in one sentence; the `targets`, each with the `predictors` offered
  for it and, if you name them, its `units`, such as "dollars", which explore's and effects'
  Reports write beside the Target's numbers (left out, explore writes "in revenue's units" and
  effects the bare number); the declared `hypotheses`, each a `claim` about one Target and the
  Predictors it names, written before the run sees its results; and `notes`.
- `inputs`: what the run reads, each Study item by its exact version, such as
  "clean-orders-3", never "latest": `clean_datasets`, `raw_data_sources` (file names in
  `raw/`), `batch_folders` (the Batch folders, subfolders of `raw/`, each read as one
  batch), `derived_sets` and `causal_graphs`.
- `columns`: the `grouping_columns`; the `period_columns`; and `kinds`, the kind each
  column was tagged with in the Dashboard (category, number or date), a hint only, since
  prepare's Proposals make the final call. Column names and roles only: never a row of data.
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
- `suite`: `add` names methods to run beyond the defaults; it only adds, never skips.
- `combinations`: new Predictors, each a `name`, an `operation` ("ratio" or "difference" of
  two columns, in order; "product" or "sum" of two or more) and its `columns`.
- `effects`: the `outcome_time_column`, the time each Unit's outcome is recorded at;
  `follow_up_days`, how many days after a Unit starts its outcome is counted, null for no
  limit; `keyless_lag_days`, the days between a Unit passing a Node with no Unit key and
  the day whose value it takes, 0; and `search_time_limit_minutes` for the graph search, 10.
- `periods`: the `grain`, "week" (weeks starting Monday) or "day".
- `cleaning_scripts`: the Cleaning scripts the run uses, by their file names in the Study's
  `cleaning/` folder: the Raw data source and the script's number, such as "orders-1.py".
  One per Raw data source.
- `proposals`: written by the Toolbox, never by hand: each Proposal's `id`, `step`,
  `columns`, `change`, `evidence`, `artifact_ids` and its `refuse` and `warn` checks.
- `decisions`: the person's, keyed by Proposal id. Each holds the `answer` ("accept",
  "reject", or "change" with the value to use in `new_value`), the `reason`, the `date`,
  `made_in_bulk` (true when `accept_all` wrote it) and `stale` (true when its Proposal has
  since changed, so it is asked again). `run.decide` writes one: an answer that is neither
  "accept" nor "reject" is written as "change" with that value.

**The edit.** `run.edit.json` holds `base_hash`, the hash of the Run file the Dashboard
opened, and `run_file`, the whole proposed Run file. `read_edit` refuses one whose base no
longer matches, and `changes_between` says what it changes, section by section.
`write_run_file` never overwrites a Run file: the old one is kept in the run's `history/`
folder, which holds the Run file's earlier versions (a Predictor's steps are its Lineage,
kept elsewhere).

Decided in v1 tickets 14, 16, 17, 19, 20, 21, 23 and 31; the Split's options are research
v1-26's (§13), less twinning, which waits until after v1.
"""

from __future__ import annotations

import dataclasses
import datetime
import hashlib
import json
import math
import re
import shutil
from decimal import Decimal
from pathlib import Path

from .records import Decision, Proposal
from .refusals import refuse
from .wording import joined_as_list

WORKFLOWS = ("prepare", "explore", "effects", "periods")
# Each section, in its fixed order.
SECTIONS = ("workflow", "objective", "inputs", "columns", "split", "suite", "combinations",
            "effects", "periods", "cleaning_scripts", "proposals", "decisions")

# The keys of each section that is an object, in their fixed order; `starting_run_file`
# writes them in this order, and the check holds every Run file to them.
OBJECTIVE_KEYS = ("question", "targets", "hypotheses", "notes")
INPUT_KEYS = ("clean_datasets", "raw_data_sources", "batch_folders", "derived_sets",
              "causal_graphs")
INPUTS_KEYS = (*INPUT_KEYS, "notes")
COLUMNS_KEYS = ("grouping_columns", "period_columns", "kinds", "notes")
SPLIT_KEYS = ("method", "shares", "date_column", "cycle", "min_cycles_forward", "block",
              "buffer_days", "held_out_run", "unit_key", "hold_out_units", "strata",
              "cluster_strata", "min_stratum_blocks", "floors", "seed", "rebalance",
              "partition_column", "partition_map", "notes")
SUITE_KEYS = ("add", "notes")
EFFECTS_KEYS = ("outcome_time_column", "follow_up_days", "keyless_lag_days",
                "search_time_limit_minutes", "notes")
PERIODS_KEYS = ("grain", "notes")
SECTION_KEYS = {"objective": OBJECTIVE_KEYS, "inputs": INPUTS_KEYS, "columns": COLUMNS_KEYS,
                "split": SPLIT_KEYS, "suite": SUITE_KEYS, "effects": EFFECTS_KEYS,
                "periods": PERIODS_KEYS}
# The keys of each object inside a section, in their fixed order.
TARGET_KEYS = ("target", "predictors", "units", "notes")
# The keys of a Target that may be left out: its units, where the person names none.
OPTIONAL_TARGET_KEYS = ("units",)
HYPOTHESIS_KEYS = ("target", "predictors", "claim", "notes")
KIND_KEYS = ("column", "kind")
COMBINATION_KEYS = ("name", "operation", "columns", "notes")
FLOORS_KEYS = ("rows", "units")
REBALANCE_KEYS = ("max_draws", "floors_met", "max_abs_smd", "max_share_gap")
CLUSTER_STRATA_KEYS = ("k", "predictors")
# The three parts of a Split, as `partition_map` names them.
PARTS = ("training", "validation", "confirmation")
PROPOSAL_KEYS = tuple(field.name for field in dataclasses.fields(Proposal))
DECISION_KEYS = tuple(field.name for field in dataclasses.fields(Decision)
                      if field.name != "proposal_id")

# The values each option of a fixed few may take.
SPLIT_METHODS = ("auto", "forward_cycles", "blocked_season", "units_within_segments",
                 "stratified_random", "column")
TIME_SPLIT_METHODS = ("forward_cycles", "blocked_season")
CYCLES = ("year",)
BLOCKS = ("day", "week", "month")
KINDS = ("category", "number", "date")
OPERATIONS = ("ratio", "product", "difference", "sum")
# The operations that take exactly two columns, in order: the first divided by, or less,
# the second.
TWO_COLUMN_OPERATIONS = ("ratio", "difference")
GRAINS = ("week", "day")
ANSWERS = ("accept", "change", "reject")

# The largest whole number JavaScript holds exactly; a larger one would change in the Dashboard.
LARGEST_WHOLE_NUMBER = 2**53 - 1
# How far three shares may add up away from 1, for the rounding of decimals.
SHARES_TOLERANCE = 1e-9

# An exact version of a Study item, by its kind in `inputs` (v1-23 Q46).
VERSION_NAMES = {
    "clean_datasets": (re.compile(r"clean-.+-[1-9][0-9]*"), "clean-orders-3"),
    "derived_sets": (re.compile(r".+-.+-[1-9][0-9]*"), "periods-weekly-2"),
    "causal_graphs": (re.compile(r"causal-graph-[1-9][0-9]*"), "causal-graph-2"),
}
# A Cleaning script's file name, `<raw source>-<n>.py` (gap G2).
CLEANING_SCRIPT_NAME = re.compile(r"(.+)-[1-9][0-9]*\.py")
HISTORY_FOLDER = "history"


def starting_run_file(workflow: str) -> dict[str, object]:
    """A new run's Run file for `workflow`, every section in order at its default: nothing
    named yet, the Split `auto`, the graph search's time limit 10 minutes, weekly Periods."""
    if workflow not in WORKFLOWS:
        refuse(f'"{workflow}" isn\'t a Workflow; use "prepare", "explore", "effects" or '
               '"periods".')
    return {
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
    }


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


def target_units_of(objective: dict[str, object]) -> dict[str, str]:
    """The units the Objective names for each Target that names them, such as
    {"order_value": "dollars"}; a Target that names none is left out."""
    return {str(entry["target"]): str(entry["units"]) for entry in objective["targets"]
            if "units" in entry}


def read_edit(edit_path: Path, run_path: Path) -> dict[str, object]:
    """The proposed Run file in the edit at `edit_path`, such as `run.edit.json`, for the
    Run file at `run_path`, in the fixed order.

    Refused if the Run file has changed since the Dashboard opened it (the edit's base hash
    no longer matches), so no change is lost; if the proposed Run file isn't valid, with every
    reason; or if it changes the run's Workflow or the Proposals, which the Toolbox writes.
    """
    edit = _json_read(edit_path)
    if not (isinstance(edit, dict) and set(edit) == {"base_hash", "run_file"}):
        refuse(f"{edit_path.name} isn't an edit the Dashboard saved: an edit holds exactly "
               f'"base_hash" and "run_file". Save the edit from the Dashboard again.')
    current = read_run_file(run_path)
    if edit["base_hash"] != hash_of(current):
        refuse(f"{run_path.name} has changed since the Dashboard opened it, so applying "
               f"{edit_path.name} could undo that change. Open {run_path.name} in the "
               f"Dashboard again, and redo the edit.")
    proposed = edit["run_file"]
    check_run_file(proposed, f"The Run file in {edit_path.name}")
    if proposed["workflow"] != current["workflow"]:
        refuse(f'{edit_path.name} changes workflow from "{current["workflow"]}" to '
               f'"{proposed["workflow"]}", but a run keeps its Workflow. To run another '
               f"Workflow, start a new run with the Study's new_run.")
    if proposed["proposals"] != current["proposals"]:
        refuse(f"{edit_path.name} changes proposals, which only the Toolbox writes. Answer a "
               f"Proposal in decisions instead.")
    return _in_fixed_order(proposed)


def changes_between(old: dict[str, object], new: dict[str, object]) -> dict[str, list[str]]:
    """What changes from the Run file `old` to `new`, by section, in the fixed order: for a
    section that is an object, one line per key that changes, such as
    'seed: was null, now 7'; for a list, one line with the whole list before and after. A
    section that doesn't change isn't listed."""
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


def mark_stale_decisions(run_file: dict[str, object], new_proposals: list[Proposal]) -> None:
    """Mark stale each Decision in `run_file` whose Proposal, made again in `new_proposals`,
    now proposes a different change from the one in `run_file`'s Proposals, so it is asked
    again (v1-14 Q96). New evidence that leaves the change as it was leaves the Decision as it
    was; a stale Decision stays stale until it is made again. `new_proposals` are the
    records a step returned; `run_file`'s `proposals` are the same, as JSON objects."""
    old_changes = {proposal["id"]: proposal["change"] for proposal in run_file["proposals"]}
    decisions = run_file["decisions"]
    for proposal in new_proposals:
        if proposal.id not in decisions or proposal.id not in old_changes:
            continue
        if _json_round_trip(proposal.change) != _json_round_trip(old_changes[proposal.id]):
            decisions[proposal.id]["stale"] = True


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
    kept = re.compile(re.escape(path.stem) + r"-([0-9]+)\.json")
    last = 0
    for old in history.iterdir():
        matched = kept.fullmatch(old.name)
        if matched is not None:
            last = max(last, int(matched.group(1)))
    shutil.copyfile(path, history / f"{path.stem}-{last + 1}.json")


def _in_fixed_order(run_file: dict[str, object]) -> dict[str, object]:
    """A valid `run_file` with its sections, and the keys of every object in them, in the
    fixed order. A Proposal's `change` and a Decision's `new_value` are the Toolbox's or the
    person's own JSON, kept in the order they were given."""
    ordered = {}
    for section in SECTIONS:
        value = run_file[section]
        if section in SECTION_KEYS:
            value = _keys_in_order(value, SECTION_KEYS[section])
        ordered[section] = value
    objective = ordered["objective"]
    objective["targets"] = [_keys_in_order(target, TARGET_KEYS)
                            for target in objective["targets"]]
    objective["hypotheses"] = [_keys_in_order(hypothesis, HYPOTHESIS_KEYS)
                               for hypothesis in objective["hypotheses"]]
    ordered["columns"]["kinds"] = [_keys_in_order(kind, KIND_KEYS)
                                   for kind in ordered["columns"]["kinds"]]
    ordered["combinations"] = [_keys_in_order(combination, COMBINATION_KEYS)
                               for combination in ordered["combinations"]]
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
        return "{\n" + ",\n".join(items) + "\n" + indent + "}"
    if isinstance(value, list) and value:
        items = [inner + _json_text(item, inner) for item in value]
        return "[\n" + ",\n".join(items) + "\n" + indent + "]"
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
        text = digits + "0" * (point - len(digits))
    elif 0 < point <= 21:
        text = digits[:point] + "." + digits[point:]
    elif -6 < point <= 0:
        text = "0." + "0" * -point + digits
    else:
        mantissa = digits[0]
        if len(digits) > 1:
            mantissa = digits[0] + "." + digits[1:]
        text = f"{mantissa}e{point - 1:+d}"
    if sign:
        return "-" + text
    return text


# --- The check ----------------------------------------------------------------------------

def problems_in_run_file(run_file: object) -> list[str]:
    """Every reason `run_file` isn't a valid Run file, each a plain sentence that starts with
    the section it is about and says what to write instead; none when it is valid.

    It checks the shape and the values a Run file may hold, not whether a run is ready: a new
    run's Run file, with no Target named yet, is valid.
    """
    if not isinstance(run_file, dict):
        return [f"The Run file needs to be a JSON object of sections, {{...}}, not "
                f"{_json_of(run_file)}."]
    problems = [f"{section}: missing. Every Run file holds every section, even when empty; "
                f"copy it back from the run's history/ folder." for section in SECTIONS
                if section not in run_file]
    sections = _quoted_list(SECTIONS, "and")
    problems += [f"{key}: not a Run file section. The sections are {sections}."
                 for key in run_file if key not in SECTIONS]
    section_problems = {
        "workflow": _workflow_problems, "objective": _objective_problems,
        "inputs": _inputs_problems, "columns": _columns_problems, "split": _split_problems,
        "suite": _suite_problems, "combinations": _combinations_problems,
        "effects": _effects_problems, "periods": _periods_problems,
        "cleaning_scripts": _cleaning_scripts_problems, "proposals": _proposals_problems,
        "decisions": _decisions_problems,
    }
    for section, problems_of_section in section_problems.items():
        if section in run_file:
            problems += problems_of_section(run_file[section])
    return problems


def check_run_file(run_file: object, source: str) -> None:
    """Refuse `run_file`, from `source` (such as "run.json"), with every reason it isn't a
    valid Run file."""
    problems = problems_in_run_file(run_file)
    if problems:
        reasons = "\n".join(f"- {problem}" for problem in problems)
        refuse(f"{source} isn't a valid Run file. Fix each of these in it, then do again "
               f"what you did:\n{reasons}")


def _workflow_problems(workflow: object) -> list[str]:
    """Why `workflow` isn't one of the four Workflows."""
    return _one_of_problems("workflow", workflow, WORKFLOWS)


def _objective_problems(objective: object) -> list[str]:
    """Why `objective` isn't an Objective: the question, the Targets each with the
    Predictors offered for it, and declared hypotheses about those Targets."""
    problems = _object_problems("objective", objective, OBJECTIVE_KEYS)
    if problems:
        return problems
    if not isinstance(objective["question"], str):
        problems.append(f"objective.question: needs the question in one sentence, in quotes, "
                        f"not {_json_of(objective['question'])}.")
    problems += _items_problems("objective.targets", objective["targets"],
                                '[{"target": "revenue", "predictors": ["site"], "notes": ""}]')
    problems += _items_problems("objective.hypotheses", objective["hypotheses"],
                                '[{"target": "revenue", "predictors": ["site"], '
                                '"claim": "...", "notes": ""}]')
    if problems:
        return problems
    offered = {}
    for number, target in enumerate(objective["targets"], start=1):
        problems += _target_problems(f"objective.targets item {number}", target)
        if isinstance(target, dict) and _is_text(target.get("target")):
            offered.setdefault(target["target"], target.get("predictors"))
    names = _values_under("target", objective["targets"])
    problems += [f'objective.targets: "{name}" is listed more than once; list each Target '
                 f"once, with every Predictor offered for it." for name in _repeated(names)]
    for number, hypothesis in enumerate(objective["hypotheses"], start=1):
        problems += _hypothesis_problems(f"objective.hypotheses item {number}", hypothesis,
                                         offered)
    return problems


def _target_problems(label: str, target: object) -> list[str]:
    """Why `target` isn't one Target with the Predictors offered for it."""
    problems = _object_problems(label, target, TARGET_KEYS, optional=OPTIONAL_TARGET_KEYS)
    if problems:
        return problems
    if not _is_text(target["target"]):
        return [f"{label}: target needs the Target's column name, not "
                f"{_json_of(target['target'])}."]
    if "units" in target and not _is_text(target["units"]):
        return [f"{label}.units: needs the Target's units in words, such as \"dollars\" or "
                f"\"minutes\", not {_json_of(target['units'])}; leave units out where it has "
                "none."]
    problems = _names_problems(f"{label}.predictors", target["predictors"], '["site", "staff"]')
    if not problems and not target["predictors"]:
        problems.append(f'{label}.predictors: offers no Predictor for "{target["target"]}"; '
                        f"name at least one column to explain it.")
    if not problems and target["target"] in target["predictors"]:
        problems.append(f'{label}.predictors: "{target["target"]}" is offered as a Predictor '
                        f"of itself; take it out of its own list.")
    return problems


def _hypothesis_problems(label: str, hypothesis: object,
                         offered: dict[str, object]) -> list[str]:
    """Why `hypothesis` isn't a declared hypothesis about one of the Objective's Targets,
    naming only Predictors offered for that Target (`offered`, by Target)."""
    problems = _object_problems(label, hypothesis, HYPOTHESIS_KEYS)
    if problems:
        return problems
    if not _is_text(hypothesis["claim"]):
        problems.append(f"{label}: claim needs the hypothesis in one sentence, written before "
                        f"the run sees its results.")
    problems += _names_problems(f"{label}.predictors", hypothesis["predictors"], '["staff"]')
    target = hypothesis["target"]
    if not isinstance(target, str) or target not in offered:
        return [*problems, f"{label}: target {_json_of(target)} isn't one of the Objective's "
                           f"Targets; a declared hypothesis is about one of them."]
    if problems or not isinstance(offered[target], list):
        return problems
    return [f'{label}.predictors: "{name}" isn\'t offered as a Predictor for "{target}"; '
            f"offer it in objective.targets, or take it out of the hypothesis."
            for name in hypothesis["predictors"] if name not in offered[target]]


def _inputs_problems(inputs: object) -> list[str]:
    """Why `inputs` doesn't name what the run reads, each Study item by its exact version."""
    problems = _object_problems("inputs", inputs, INPUTS_KEYS)
    if problems:
        return problems
    for key in INPUT_KEYS:
        problems += _names_problems(f"inputs.{key}", inputs[key], '["orders.zip"]')
    if problems:
        return problems
    for key, (pattern, example) in VERSION_NAMES.items():
        problems += [f'inputs.{key}: "{name}" doesn\'t name an exact version; name it as the '
                     f'Study does, such as "{example}", never "latest".'
                     for name in inputs[key] if not pattern.fullmatch(name)]
    return problems


def _columns_problems(columns: object) -> list[str]:
    """Why `columns` doesn't name the Grouping columns, the Period columns and each column's
    kind, by column name alone."""
    problems = _object_problems("columns", columns, COLUMNS_KEYS)
    if problems:
        return problems
    problems += _names_problems("columns.grouping_columns", columns["grouping_columns"],
                                '["site"]')
    problems += _names_problems("columns.period_columns", columns["period_columns"],
                                '["order_date"]')
    problems += _items_problems("columns.kinds", columns["kinds"],
                                '[{"column": "site", "kind": "category"}]')
    if problems:
        return problems
    for number, kind in enumerate(columns["kinds"], start=1):
        label = f"columns.kinds item {number}"
        found = _object_problems(label, kind, KIND_KEYS)
        if not found and not _is_text(kind["column"]):
            found.append(f"{label}: column needs a column name, not "
                         f"{_json_of(kind['column'])}.")
        if not found:
            found += _one_of_problems(f"{label}.kind", kind["kind"], KINDS)
        problems += found
    tagged = _values_under("column", columns["kinds"])
    problems += [f'columns.kinds: "{name}" is tagged more than once; give each column one '
                 f"kind." for name in _repeated(tagged)]
    return problems


def _split_problems(split: object) -> list[str]:
    """Why `split` isn't a set of the Split's options (research v1-26 §13, less twinning)."""
    problems = _object_problems("split", split, SPLIT_KEYS)
    if problems:
        return problems
    problems += _one_of_problems("split.method", split["method"], SPLIT_METHODS)
    problems += _one_of_problems("split.cycle", split["cycle"], CYCLES)
    problems += _one_of_problems("split.block", split["block"], BLOCKS)
    problems += _whole_number_problems("split.min_cycles_forward",
                                       split["min_cycles_forward"], 3)
    problems += _whole_number_problems("split.buffer_days", split["buffer_days"], 0,
                                       null_allowed=True)
    problems += _whole_number_problems("split.held_out_run", split["held_out_run"], 1)
    problems += _whole_number_problems("split.min_stratum_blocks",
                                       split["min_stratum_blocks"], 1)
    problems += _whole_number_problems("split.seed", split["seed"], 0, null_allowed=True)
    for key in ("date_column", "unit_key", "partition_column"):
        problems += _name_or_null_problems(f"split.{key}", split[key])
    if not isinstance(split["hold_out_units"], bool):
        problems.append(f"split.hold_out_units: needs true or false, not "
                        f"{_json_of(split['hold_out_units'])}.")
    if split["strata"] is not None:
        problems += _names_problems("split.strata", split["strata"], '["site"]')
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
    return [f"split.shares: needs three shares above 0 that add to 1, for the Training, "
            f"Validation and Confirmation parts, such as [0.6, 0.2, 0.2], not "
            f"{_json_of(shares)}."]


def _split_object_problems(split: dict[str, object]) -> list[str]:
    """Why the Split's `floors`, `rebalance`, `cluster_strata` or `partition_map`, each null
    or an object, isn't what it should be."""
    problems = []
    if split["floors"] is not None:
        problems += _object_problems("split.floors", split["floors"], FLOORS_KEYS)
        if not problems:
            for key in FLOORS_KEYS:
                problems += _whole_number_problems(f"split.floors.{key}", split["floors"][key],
                                                   1)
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
    problems += _whole_number_problems("split.rebalance.max_draws", rebalance["max_draws"], 1)
    if not isinstance(rebalance["floors_met"], bool):
        problems.append(f"split.rebalance.floors_met: needs true or false, not "
                        f"{_json_of(rebalance['floors_met'])}.")
    for key in ("max_abs_smd", "max_share_gap"):
        if not (_is_json_number(rebalance[key]) and rebalance[key] > 0):
            problems.append(f"split.rebalance.{key}: needs a number above 0, not "
                            f"{_json_of(rebalance[key])}.")
    return problems


def _cluster_strata_problems(cluster_strata: object) -> list[str]:
    """Why `cluster_strata` isn't a number of clusters and the Predictors they are found
    from."""
    problems = _object_problems("split.cluster_strata", cluster_strata, CLUSTER_STRATA_KEYS)
    if problems:
        return problems
    problems += _whole_number_problems("split.cluster_strata.k", cluster_strata["k"], 2)
    problems += _names_problems("split.cluster_strata.predictors",
                                cluster_strata["predictors"], '["staff", "orders"]')
    if not problems and not cluster_strata["predictors"]:
        problems.append("split.cluster_strata.predictors: names no Predictor; name the "
                        "columns the clusters are found from, or set cluster_strata to null.")
    return problems


def _partition_map_problems(partition_map: object) -> list[str]:
    """Why `partition_map` doesn't send the values of the partition column to the three
    parts, each value to one part."""
    problems = _object_problems("split.partition_map", partition_map, PARTS)
    if problems:
        return problems
    for part in PARTS:
        problems += _names_problems(f"split.partition_map.{part}", partition_map[part],
                                    '["2025"]')
        if not problems and not partition_map[part]:
            problems.append(f"split.partition_map.{part}: sends no value to the {part} part; "
                            f"each part needs at least one.")
    if problems:
        return problems
    every_value = []
    for part in PARTS:
        every_value += partition_map[part]
    return [f'split.partition_map: "{value}" is sent to more than one part; send each value '
            f"to one." for value in _repeated(every_value)]


def _split_method_problems(split: dict[str, object]) -> list[str]:
    """Why the Split's method doesn't fit its other options."""
    method = split["method"]
    problems = []
    if method in TIME_SPLIT_METHODS and split["date_column"] is None:
        problems.append(f'split.date_column: method "{method}" cuts by time, so it needs the '
                        f"date column to cut on.")
    has_unit_key_or_date = split["unit_key"] is not None or split["date_column"] is not None
    if method == "stratified_random" and has_unit_key_or_date:
        problems.append('split.method: "stratified_random" draws single rows, at random within '
                        "each stratum, so it is only for data with no unit_key and no "
                        "date_column: otherwise one Unit's rows, or the rows of one block of "
                        'time, would land in different parts. Use "auto".')
    has_partition = split["partition_column"] is not None and split["partition_map"] is not None
    if method == "column" and not has_partition:
        problems.append('split.method: "column" needs partition_column, the column whose '
                        "values decide the parts, and partition_map, which values go to "
                        "which part.")
    has_any_partition = (split["partition_column"] is not None
                         or split["partition_map"] is not None)
    if method != "column" and has_any_partition:
        problems.append(f'split.partition_column: is only used by method "column", not '
                        f'"{method}"; set partition_column and partition_map to null, or '
                        f'the method to "column".')
    if split["hold_out_units"] and split["unit_key"] is None:
        problems.append("split.hold_out_units: needs the unit_key, the column that names "
                        "each Unit, to keep Units out of the Training part.")
    return problems


def _suite_problems(suite: object) -> list[str]:
    """Why `suite` doesn't name the methods it adds."""
    problems = _object_problems("suite", suite, SUITE_KEYS)
    if problems:
        return problems
    return _names_problems("suite.add", suite["add"], '["naive_bayes"]')


def _combinations_problems(combinations: object) -> list[str]:
    """Why `combinations` aren't Predictors each made from columns by one operation."""
    problems = _items_problems("combinations", combinations,
                               '[{"name": "revenue_per_order", "operation": "ratio", '
                               '"columns": ["revenue", "orders"], "notes": ""}]')
    if problems:
        return problems
    for number, combination in enumerate(combinations, start=1):
        problems += _combination_problems(f"combinations item {number}", combination)
    names = _values_under("name", combinations)
    problems += [f'combinations: "{name}" is the name of more than one combination; give '
                 f"each its own." for name in _repeated(names)]
    return problems


def _combination_problems(label: str, combination: object) -> list[str]:
    """Why `combination` isn't one Predictor made from columns by one operation."""
    problems = _object_problems(label, combination, COMBINATION_KEYS)
    if problems:
        return problems
    if not _is_text(combination["name"]):
        problems.append(f"{label}: name needs the new Predictor's name, such as "
                        f'"revenue_per_order".')
    problems += _one_of_problems(f"{label}.operation", combination["operation"], OPERATIONS)
    problems += _names_problems(f"{label}.columns", combination["columns"],
                                '["revenue", "orders"]')
    if problems:
        return problems
    operation = combination["operation"]
    count = len(combination["columns"])
    if operation in TWO_COLUMN_OPERATIONS and count != 2:
        problems.append(f"{label}.columns: a {operation} takes exactly two columns, in order, "
                        f"not {count}.")
    if operation not in TWO_COLUMN_OPERATIONS and count < 2:
        problems.append(f"{label}.columns: a {operation} takes two columns or more, not "
                        f"{count}.")
    return problems


def _effects_problems(effects: object) -> list[str]:
    """Why `effects` isn't the effects Workflow's options."""
    problems = _object_problems("effects", effects, EFFECTS_KEYS)
    if problems:
        return problems
    problems += _name_or_null_problems("effects.outcome_time_column",
                                       effects["outcome_time_column"])
    problems += _whole_number_problems("effects.follow_up_days", effects["follow_up_days"], 1,
                                       null_allowed=True)
    problems += _whole_number_problems("effects.keyless_lag_days", effects["keyless_lag_days"],
                                       0)
    limit = effects["search_time_limit_minutes"]
    if not (_is_json_number(limit) and limit > 0):
        problems.append(f"effects.search_time_limit_minutes: needs a number of minutes above "
                        f"0, such as 10, not {_json_of(limit)}.")
    return problems


def _periods_problems(periods: object) -> list[str]:
    """Why `periods` isn't the periods Workflow's grain."""
    problems = _object_problems("periods", periods, PERIODS_KEYS)
    if problems:
        return problems
    return _one_of_problems("periods.grain", periods["grain"], GRAINS)


def _cleaning_scripts_problems(cleaning_scripts: object) -> list[str]:
    """Why `cleaning_scripts` aren't the Cleaning scripts' file names, one per Raw data
    source."""
    problems = _names_problems("cleaning_scripts", cleaning_scripts, '["orders-1.py"]')
    if problems:
        return problems
    sources = []
    for name in cleaning_scripts:
        matched = CLEANING_SCRIPT_NAME.fullmatch(name)
        if matched is None:
            problems.append(f'cleaning_scripts: "{name}" isn\'t a Cleaning script\'s name; '
                            f"name the file in cleaning/, and here, for its Raw data source "
                            f'and the script\'s number, such as "orders-1.py".')
        else:
            sources.append(matched.group(1))
    problems += [f'cleaning_scripts: more than one script for the Raw data source "{source}"; '
                 f"a run uses one script per source." for source in _repeated(sources)]
    return problems


def _proposals_problems(proposals: object) -> list[str]:
    """Why `proposals` aren't the Proposals the Toolbox wrote."""
    problems = _items_problems("proposals", proposals, "[]")
    if problems:
        return problems
    for number, proposal in enumerate(proposals, start=1):
        problems += _proposal_problems(f"proposals item {number}", proposal)
    ids = _values_under("id", proposals)
    problems += [f'proposals: the id "{proposal_id}" is used more than once; each Proposal '
                 f"has its own." for proposal_id in _repeated(ids)]
    return problems


def _proposal_problems(label: str, proposal: object) -> list[str]:
    """Why `proposal` isn't one Proposal, as `records.Proposal` holds it."""
    problems = _object_problems(label, proposal, PROPOSAL_KEYS)
    if problems:
        return problems
    if not _is_proposal_id(proposal["id"]):
        problems.append(f"{label}.id: {_json_of(proposal['id'])} isn't a Proposal id, such as "
                        f'"type:order_date".')
    if not _is_text(proposal["step"]):
        problems.append(f"{label}.step: needs the name of the step that made it.")
    for key in ("columns", "artifact_ids", "refuse", "warn"):
        problems += _texts_problems(f"{label}.{key}", proposal[key])
    if not isinstance(proposal["evidence"], str):
        problems.append(f"{label}.evidence: needs a sentence, in quotes.")
    if not isinstance(proposal["change"], dict):
        problems.append(f"{label}.change: needs an object saying what would change, such as "
                        f'{{"type": "date"}}. Only the Toolbox writes proposals: copy them '
                        f"back from the run's history/ folder.")
    else:
        problems += _json_value_problems(f"{label}.change", proposal["change"])
    return problems


def _decisions_problems(decisions: object) -> list[str]:
    """Why `decisions` aren't the person's Decisions, keyed by Proposal id."""
    if not isinstance(decisions, dict):
        return [f"decisions: needs an object keyed by Proposal id, such as "
                f'{{"type:order_date": {{"answer": "accept", ...}}}}, not '
                f"{_json_of(decisions)}."]
    problems = []
    for proposal_id, decision in decisions.items():
        if not _is_proposal_id(proposal_id):
            problems.append(f"decisions: {_json_of(proposal_id)} isn't a Proposal id, such as "
                            f'"type:order_date".')
        problems += _decision_problems(f'decisions."{proposal_id}"', decision)
    return problems


def _decision_problems(label: str, decision: object) -> list[str]:
    """Why `decision` isn't one Decision, as `records.Decision` holds it."""
    problems = _object_problems(label, decision, DECISION_KEYS)
    if problems:
        return problems
    problems += _one_of_problems(f"{label}.answer", decision["answer"], ANSWERS)
    if not isinstance(decision["reason"], str):
        problems.append(f"{label}.reason: needs the reason in quotes, or \"\" for none.")
    if not _is_date(decision["date"]):
        problems.append(f"{label}.date: needs the day it was made, such as \"2026-12-03\", "
                        f"not {_json_of(decision['date'])}.")
    for key in ("made_in_bulk", "stale"):
        if not isinstance(decision[key], bool):
            problems.append(f"{label}.{key}: needs true or false, not "
                            f"{_json_of(decision[key])}.")
    is_change = decision["answer"] == "change"
    if is_change and decision["new_value"] is None:
        problems.append(f'{label}.new_value: an answer of "change" needs the value to use '
                        f"instead.")
    if not is_change and decision["new_value"] is not None:
        problems.append(f'{label}.new_value: is only for an answer of "change"; set it to '
                        f"null, or the answer to \"change\".")
    problems += _json_value_problems(f"{label}.new_value", decision["new_value"])
    return problems


# --- The check's helpers ------------------------------------------------------------------

def _object_problems(label: str, value: object, keys: tuple[str, ...], *,
                     optional: tuple[str, ...] = ()) -> list[str]:
    """Why `value` isn't an object holding exactly `keys`, with text in its `notes`; a key in
    `optional` may be left out."""
    if not isinstance(value, dict):
        return [f"{label}: needs an object holding {_quoted_list(keys, 'and')}, not "
                f"{_json_of(value)}."]
    problems = []
    missing = [key for key in keys if key not in value and key not in optional]
    if missing:
        problems.append(f"{label}: missing {_quoted_list(missing, 'and')}.")
    unknown = [key for key in value if key not in keys]
    if unknown:
        verb = "isn't"
        if len(unknown) > 1:
            verb = "aren't"
        problems.append(f"{label}: {_quoted_list(unknown, 'and')} {verb} part of it; it holds "
                        f"only {_quoted_list(keys, 'and')}.")
    if "notes" in keys and "notes" in value and not isinstance(value["notes"], str):
        problems.append(f'{label}.notes: needs text in quotes, even empty: "".')
    return problems


def _items_problems(label: str, value: object, example: str) -> list[str]:
    """Why `value` isn't a list, even of one, such as `example`."""
    if isinstance(value, list):
        return []
    return [f"{label}: needs a list, even of one, such as {example}, not {_json_of(value)}."]


def _names_problems(label: str, value: object, example: str) -> list[str]:
    """Why `value` isn't a list of names, each once, such as `example`."""
    problems = _items_problems(label, value, example)
    if problems:
        return problems
    problems = [f"{label}: {_json_of(item)} isn't a name; each item is a name in "
                f"quotes." for item in value if not _is_text(item)]
    problems += [f'{label}: "{name}" is listed more than once.' for name in _repeated(value)]
    return problems


def _texts_problems(label: str, value: object) -> list[str]:
    """Why `value` isn't a list of text, which may be empty."""
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return []
    return [f"{label}: needs a list of text in quotes, even empty: [], not {_json_of(value)}."]


def _one_of_problems(label: str, value: object, allowed: tuple[str, ...]) -> list[str]:
    """Why `value` isn't one of the `allowed` values."""
    if value in allowed and isinstance(value, str):
        return []
    return [f"{label}: {_json_of(value)} isn't one of {_quoted_list(allowed, 'or')}."]


def _whole_number_problems(label: str, value: object, least: int, *,
                           null_allowed: bool = False) -> list[str]:
    """Why `value` isn't a whole number of at least `least` (or null, where allowed)."""
    if value is None and null_allowed:
        return []
    if _is_whole_number(value) and value >= least:
        return []
    needs = f"a whole number, {least} or more"
    if null_allowed:
        needs = f"{needs}, or null"
    return [f"{label}: needs {needs}, not {_json_of(value)}."]


def _name_or_null_problems(label: str, value: object) -> list[str]:
    """Why `value` isn't a column name or null."""
    if value is None or _is_text(value):
        return []
    return [f"{label}: needs a column name in quotes, or null, not {_json_of(value)}."]


def _json_value_problems(label: str, value: object) -> list[str]:
    """Why `value` isn't something JSON writes and JavaScript reads back unchanged: text, a
    finite number (a whole one no larger than JavaScript holds exactly), true or false, null,
    or lists and objects of them."""
    if isinstance(value, dict):
        problems = [f"{label}: the key {_json_of(key)} isn't text." for key in value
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
    return [f"{label}: {_json_of(value)} isn't a value a Run file can hold: text, a number, "
            f"true, false, null, or a list or object of them."]


def _is_text(value: object) -> bool:
    """Whether `value` is text with something in it."""
    return isinstance(value, str) and value.strip() != ""


def _is_whole_number(value: object) -> bool:
    """Whether `value` is a whole number JavaScript holds exactly (true and false are not)."""
    return (isinstance(value, int) and not isinstance(value, bool)
            and abs(value) <= LARGEST_WHOLE_NUMBER)


def _is_json_number(value: object) -> bool:
    """Whether `value` is a finite number JavaScript holds exactly (true and false are not)."""
    if isinstance(value, float):
        return math.isfinite(value)
    return _is_whole_number(value)


def _is_proposal_id(value: object) -> bool:
    """Whether `value` is a Proposal id: text, never digits alone, which JavaScript would
    move to the front of the `decisions` object and so change the Run file's order."""
    return _is_text(value) and not value.isdigit()


def _is_date(value: object) -> bool:
    """Whether `value` is a day written as 2026-12-03."""
    if not (isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value)):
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
    try:
        return json.dumps(value, ensure_ascii=False)
    except (TypeError, ValueError):
        return repr(value)
